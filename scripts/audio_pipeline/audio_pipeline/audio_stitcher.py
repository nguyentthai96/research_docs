"""Two-pass FFmpeg -16 LUFS normalization and pause-aware multi-voice stitching."""

from __future__ import annotations

import gc
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

import numpy as np
import soundfile as sf
from scipy.signal import sosfilt

if TYPE_CHECKING:
    from .models import VocabCueMeta

SAMPLE_RATE = 48_000
MAX_PART_DURATION_MS = 1_800_000
ROOM_TONE_AMPLITUDE = 10.0 ** (-62.0 / 20.0)

# ITU-R BS.1770-4 K-weighting cascaded biquad filters for 48,000 Hz mono PCM
_BS1770_SOS_48K = np.array(
    [
        [1.53512485958697, -2.69169618940638, 1.19839281085285, 1.0, -1.69065929318241, 0.73248077421585],
        [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621],
    ],
    dtype=np.float64,
)


@dataclass
class StitchedSegment:
    """Recorded sample/millisecond placement of one utterance inside the stitched part WAV."""

    cue_id: str
    block_id: str | None
    cue_type: str
    speaker: str
    voice_name: str
    start_ms: int
    end_ms: int
    spoken_text: str
    text_preview: str
    raw_audio_48k: np.ndarray
    vocab_meta: Optional[VocabCueMeta] = None


def fade_edges(wav: np.ndarray, sr: int = SAMPLE_RATE, ms: float = 15.0) -> np.ndarray:
    """Apply smooth raised-cosine edge fades to eliminate boundary clicks."""
    wav = np.asarray(wav, dtype=np.float32).flatten()
    if wav.size <= 4 or ms <= 0.0:
        return wav
    n = min(wav.size // 4, int(round(ms * sr / 1000.0)))
    if n <= 1:
        return wav
    out = wav.copy()
    t = np.linspace(0.0, np.pi, n, dtype=np.float32)
    ramp = 0.5 * (1.0 - np.cos(t))
    out[:n] *= ramp
    out[-n:] *= ramp[::-1]
    return out


def make_room_tone(samples: int, seed: int = 42, amplitude: float = ROOM_TONE_AMPLITUDE) -> np.ndarray:
    """Generate deterministic -62 dBFS subtle room-tone buffer avoiding abrupt digital silence dropouts."""
    if samples <= 0:
        return np.zeros(0, dtype=np.float32)
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(samples).astype(np.float32)
    # Soft 1-pole low-pass tint for warm room ambience without hiss
    for i in range(1, min(samples, 4)):
        noise[i] = 0.5 * noise[i] + 0.5 * noise[i - 1]
    # Fast vectorized IIR-like smoothing using simple box filter
    if samples >= 8:
        kernel = np.ones(5, dtype=np.float32) / 5.0
        noise = np.convolve(noise, kernel, mode="same").astype(np.float32)
    peak = float(np.max(np.abs(noise))) or 1.0
    return fade_edges((noise / peak * amplitude).astype(np.float32), ms=4.0)


def measure_bs1770_lufs(wav: np.ndarray, sr: int = SAMPLE_RATE) -> float:
    """Measure integrated ITU-R BS.1770-4 K-weighted loudness cleanly in RAM."""
    arr = np.asarray(wav, dtype=np.float64).flatten()
    if arr.size < 64 or float(np.max(np.abs(arr))) < 1e-7:
        return -70.0
    filtered = sosfilt(_BS1770_SOS_48K, arr)
    block = int(0.40 * sr)
    step = int(0.10 * sr)
    if filtered.size <= block:
        ms = float(np.mean(filtered**2))
        return float(-0.691 + 10.0 * np.log10(max(1e-12, ms)))
    powers = [
        float(np.mean(filtered[i : i + block] ** 2))
        for i in range(0, filtered.size - block + 1, step)
    ]
    lufs_blocks = [float(-0.691 + 10.0 * np.log10(max(1e-12, p))) for p in powers]
    above_abs = [p for p, lu in zip(powers, lufs_blocks) if lu > -70.0]
    if not above_abs:
        return -70.0
    gamma_a = float(-0.691 + 10.0 * np.log10(max(1e-12, float(np.mean(above_abs)))))
    above_rel = [p for p, lu in zip(powers, lufs_blocks) if lu > gamma_a - 10.0]
    gated = above_rel if above_rel else above_abs
    return float(-0.691 + 10.0 * np.log10(max(1e-12, float(np.mean(gated)))))


def match_lufs_bs1770_in_ram(chunks: list[np.ndarray], target_lufs: float = -16.0, sr: int = SAMPLE_RATE) -> list[np.ndarray]:
    """Equalize chunk loudness uniformly in RAM using BS.1770 K-weighting (0 extra subprocesses)."""
    ceil_amp = 10.0 ** (-1.5 / 20.0)
    matched: list[np.ndarray] = []
    for chunk in chunks:
        arr = np.asarray(chunk, dtype=np.float32).flatten()
        if arr.size == 0 or float(np.max(np.abs(arr))) < 1e-6:
            matched.append(arr)
            continue
        cur_lufs = measure_bs1770_lufs(arr, sr=sr)
        gain_db = np.clip(target_lufs - cur_lufs, -18.0, 22.0)
        gain = float(10.0 ** (gain_db / 20.0))
        scaled = (arr * gain).astype(np.float32)
        pk = float(np.max(np.abs(scaled)))
        if pk > ceil_amp:
            scaled = (scaled * (ceil_amp / pk)).astype(np.float32)
        matched.append(scaled)
    return matched


def stitch_clause_wavs(
    chunks: list[np.ndarray],
    pause_ms: float = 150.0,
    fade_ms: float = 15.0,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """Concatenate balanced clause buffers with raised-cosine fades and -62 dBFS room-tone pauses."""
    valid = [fade_edges(c, sr=sr, ms=fade_ms) for c in chunks if c.size > 0]
    if not valid:
        return np.zeros(0, dtype=np.float32)
    if len(valid) == 1:
        return valid[0]
    gap_n = int(round(pause_ms * sr / 1000.0))
    pieces: list[np.ndarray] = []
    for idx_c, chunk in enumerate(valid):
        if idx_c > 0 and gap_n > 0:
            pieces.append(make_room_tone(gap_n, seed=100 + idx_c))
        pieces.append(chunk)
    return np.concatenate(pieces).astype(np.float32)


def _active_rms(wav: np.ndarray, sr: int, thresh: float = 0.008) -> float:
    """Estimate active speech RMS across 10ms frames, falling back to full-clip RMS."""
    win = max(1, int(0.01 * sr))
    if wav.size <= win:
        return float(np.sqrt(np.mean(wav**2)))
    frames = [
        float(np.sqrt(np.mean(wav[i : i + win] ** 2)))
        for i in range(0, wav.size - win + 1, win)
    ]
    active = [r for r in frames if r > thresh]
    if active:
        return float(np.sqrt(np.mean(np.square(active))))
    return float(np.sqrt(np.mean(wav**2)))


def normalize_utterance_two_pass(
    wav: np.ndarray,
    sr: int = SAMPLE_RATE,
    target_lufs: float = -16.0,
    lra: float = 6.5,
    fade_ms: float = 15.0,
) -> np.ndarray:
    """Normalize mono utterance to target LUFS (TP=-1.5 dBFS) via pre-conditioned two-pass ffmpeg loudnorm."""
    wav = np.asarray(wav, dtype=np.float32).flatten()
    if wav.size == 0 or float(np.max(np.abs(wav))) < 1e-6:
        return wav

    # Pre-scale high-crest speech toward target RMS so alimiter softly controls peaks instead of starving loudnorm gain
    work = wav
    rms = _active_rms(work, sr)
    if rms > 1e-6:
        target_rms = 10.0 ** (target_lufs / 20.0)
        work = (work * min(12.0, target_rms / rms)).astype(np.float32)

    orig_len = work.size
    short_pad = orig_len < int(1.0 * sr)
    pad_n = int(0.65 * sr) if short_pad else 0
    if short_pad:
        pad_zeros = np.zeros(pad_n, dtype=np.float32)
        work = np.concatenate([pad_zeros, work, pad_zeros])

    pre_af = "alimiter=limit=0.84:attack=3:release=40:level=disabled"

    with tempfile.TemporaryDirectory(prefix="loudnorm_") as tmp:
        in_wav = Path(tmp) / "in.wav"
        out_wav = Path(tmp) / "out.wav"
        sf.write(str(in_wav), work, sr, subtype="FLOAT")

        # Pass 1: measure true integrated loudness & peak after transparent peak limiting
        p1 = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-i", str(in_wav),
                "-af", f"{pre_af},loudnorm=I={target_lufs}:TP=-1.5:LRA={lra}:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
        )
        m = re.search(r"\{[\s\S]*\"input_i\"[\s\S]*?\}", p1.stderr)
        stats: dict[str, Any] = json.loads(m.group(0)) if m else {}
        in_i = str(stats.get("input_i", "-inf"))
        in_tp = str(stats.get("input_tp", "-inf"))
        if stats and in_i != "-inf" and in_tp != "-inf":
            in_lra = stats.get("input_lra", "7.0")
            in_thresh = stats.get("input_thresh", "-34.0")
            offset = stats.get("target_offset", "0.0")
            af_pass2 = (
                f"{pre_af},loudnorm=I={target_lufs}:TP=-1.5:LRA={lra}:linear=true:"
                f"measured_I={in_i}:measured_TP={in_tp}:measured_LRA={in_lra}:"
                f"measured_thresh={in_thresh}:offset={offset}"
            )
        else:
            af_pass2 = f"{pre_af},loudnorm=I={target_lufs}:TP=-1.5:LRA={lra}"

        p2 = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(in_wav),
                "-af", af_pass2,
                "-ar", str(sr), "-ac", "1", "-c:a", "pcm_f32le",
                str(out_wav),
            ],
            capture_output=True,
            text=True,
        )
        if p2.returncode == 0 and out_wav.exists():
            norm_wav, _ = sf.read(str(out_wav), dtype="float32")
            out_arr = np.asarray(norm_wav, dtype=np.float32).flatten()
            if short_pad and out_arr.size >= pad_n + orig_len:
                out_arr = out_arr[pad_n : pad_n + orig_len]
            elif short_pad and out_arr.size > orig_len:
                trim_left = (out_arr.size - orig_len) // 2
                out_arr = out_arr[trim_left : trim_left + orig_len]
            return fade_edges(out_arr, sr=sr, ms=fade_ms)

    # Fallback safe peak clamp (-1.5 dBFS) if ffmpeg loudnorm errored unexpectedly
    peak = float(np.max(np.abs(wav)))
    ceil_amp = 10.0 ** (-1.5 / 20.0)
    clamped = np.clip(wav * min(1.5, ceil_amp / peak), -ceil_amp, ceil_amp).astype(np.float32)
    return fade_edges(clamped, sr=sr, ms=fade_ms)


def trim_utterance_silence(
    wav: np.ndarray,
    sr: int = SAMPLE_RATE,
    thresh: float = 0.008,
    pad_ms: float = 22.0,
) -> np.ndarray:
    """Trim excess leading/trailing dead air while preserving crisp consonant onset/release."""
    wav = np.asarray(wav, dtype=np.float32).flatten()
    if wav.size < int(0.12 * sr):
        return wav
    win = max(1, int(0.01 * sr))
    pad = int(round(pad_ms * sr / 1000.0))
    active = [
        i
        for i in range(0, max(1, wav.size - win), win)
        if float(np.sqrt(np.mean(wav[i : i + win] ** 2))) > thresh
    ]
    if not active:
        return wav
    start = max(0, active[0] - pad)
    end = min(wav.size, active[-1] + win + pad)
    if end - start < int(0.12 * sr):
        return wav
    return wav[start:end].astype(np.float32)


def tempo_scale_wav(wav: np.ndarray, sr: int = SAMPLE_RATE, rate: float = 1.20) -> np.ndarray:
    """Adjust speech rate using pitch-preserving FFmpeg atempo (WSOLA) filter."""
    wav = np.asarray(wav, dtype=np.float32).flatten()
    if wav.size == 0 or abs(rate - 1.0) < 0.01:
        return wav
    with tempfile.TemporaryDirectory(prefix="tempo_") as tmp:
        in_wav = Path(tmp) / "in.wav"
        out_wav = Path(tmp) / "out.wav"
        sf.write(str(in_wav), wav, sr, subtype="FLOAT")
        res = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(in_wav),
                "-filter:a", f"atempo={rate:.3f}",
                "-ar", str(sr), "-ac", "1", "-c:a", "pcm_f32le",
                str(out_wav),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and out_wav.exists():
            scaled, _ = sf.read(str(out_wav), dtype="float32")
            return np.asarray(scaled, dtype=np.float32).flatten()
    return wav


_RICH_CUE_TYPES = frozenset({
    "table", "chart", "diagram", "code_summary", "script_narrative", "script_cli", "ascii_diagram", "image", "math",
})


def pause_ms_between(
    prev_type: str | None,
    prev_speaker: str | None,
    next_type: str,
    next_speaker: str,
    next_toc_depth: int | None = None,
    is_sub_cue_continuation: bool = False,
) -> int:
    """Compute structural pause duration matching S1+ cohesive continuity, TOC, and Track B rules."""
    if prev_speaker is None:
        return 0
    if prev_type != "vocab_glossary" and next_type == "vocab_glossary":
        return 1100
    if prev_type == "vocab_glossary" and next_type == "vocab_glossary":
        if prev_speaker == "male_host" and next_speaker == "en_coach":
            return 750
        return 850
    if prev_type == "vocab_glossary" and next_type != "vocab_glossary":
        return 850
    if prev_type == "intro_dialogue" and next_type != "intro_dialogue":
        return 850
    if prev_type == "intro_dialogue" and next_type == "intro_dialogue":
        return 550 if prev_speaker != next_speaker else 350
    if prev_type == "heading" and next_type == "toc":
        return 220
    if prev_type == "toc" and next_type == "toc":
        return 85 if next_toc_depth == 1 else 210
    if prev_type == "toc" and next_type != "toc":
        return 650
    if is_sub_cue_continuation:
        return 300 if next_type == "script_narrative" else 580
    if prev_speaker != next_speaker:
        return 750 if (next_speaker == "male_host" and next_type in _RICH_CUE_TYPES) else 650
    if next_type == "heading":
        return 750
    if next_type in _RICH_CUE_TYPES or prev_type in _RICH_CUE_TYPES:
        return 550
    return 450


def stitch_vocab_item(
    wav_en_1: np.ndarray,
    wav_en_2: np.ndarray,
    wav_vi: np.ndarray,
    sr: int = SAMPLE_RATE,
) -> tuple[np.ndarray, int, int, int, int]:
    """Normalize, trim, and stitch Track B shadowing cycle `[EN 1.00x -> 400ms -> EN 0.95x -> 1050ms -> VI]`."""
    n_en1 = normalize_utterance_two_pass(trim_utterance_silence(wav_en_1, sr=sr, pad_ms=25.0), sr=sr, lra=11.0, fade_ms=5.0)
    n_en2 = normalize_utterance_two_pass(trim_utterance_silence(wav_en_2, sr=sr, pad_ms=25.0), sr=sr, lra=11.0, fade_ms=5.0)
    n_vi = normalize_utterance_two_pass(trim_utterance_silence(wav_vi, sr=sr, pad_ms=25.0), sr=sr, lra=11.0, fade_ms=5.0)

    gap_12_samples = int(round(0.400 * sr))
    gap_2v_samples = int(round(1.050 * sr))
    gap_12 = np.zeros(gap_12_samples, dtype=np.float32)
    gap_2v = np.zeros(gap_2v_samples, dtype=np.float32)

    combined = np.concatenate([n_en1, gap_12, n_en2, gap_2v, n_vi]).astype(np.float32)

    en1_end_samples = n_en1.size
    en2_start_samples = en1_end_samples + gap_12_samples
    en2_end_samples = en2_start_samples + n_en2.size
    vi_start_samples = en2_end_samples + gap_2v_samples

    return (
        combined,
        int(round(en1_end_samples * 1000.0 / sr)),
        int(round(en2_start_samples * 1000.0 / sr)),
        int(round(en2_end_samples * 1000.0 / sr)),
        int(round(vi_start_samples * 1000.0 / sr)),
    )


def _build_vocab_cue_meta(
    vocab_entry: Any,
    start_ms: int,
    rel_en1_end_ms: int,
    rel_en2_start_ms: int,
    rel_en2_end_ms: int,
    rel_vi_start_ms: int,
) -> Any:
    """Build VocabCueMeta with absolute part timestamps from a VocabEntry or mapping."""
    if isinstance(vocab_entry, dict):
        term = str(vocab_entry.get("term", ""))
        term_tts = str(vocab_entry.get("term_tts") or vocab_entry.get("termTts") or term)
        ipa = vocab_entry.get("ipa")
        pos = str(vocab_entry.get("part_of_speech") or vocab_entry.get("partOfSpeech") or "")
        meaning_vi = str(vocab_entry.get("meaning_vi") or vocab_entry.get("meaningVi") or "")
    else:
        term = str(getattr(vocab_entry, "term", ""))
        term_tts = str(getattr(vocab_entry, "term_tts", term))
        ipa = getattr(vocab_entry, "ipa", None)
        pos = str(getattr(vocab_entry, "part_of_speech", ""))
        meaning_vi = str(getattr(vocab_entry, "meaning_vi", ""))

    kwargs = {
        "term": term,
        "term_tts": term_tts,
        "ipa": ipa,
        "part_of_speech": pos,
        "meaning_vi": meaning_vi,
        "en_pass1_end_ms": start_ms + rel_en1_end_ms,
        "en_pass2_start_ms": start_ms + rel_en2_start_ms,
        "en_pass2_end_ms": start_ms + rel_en2_end_ms,
        "vi_start_ms": start_ms + rel_vi_start_ms,
    }
    try:
        from .models import VocabCueMeta  # type: ignore[attr-defined]

        return VocabCueMeta(**kwargs)
    except (ImportError, AttributeError):
        # Graceful fallback if models.py is updated concurrently in parallel workflow
        return kwargs


def stitch_part_audio(
    utterances: list[tuple[str, str | None, str, str, str, str, str, np.ndarray]],
    out_wav_path: Path,
    sr: int = SAMPLE_RATE,
    toc_depths: dict[str, int] | None = None,
    toc_rate: float = 1.20,
    vocab_subclips: dict[str, tuple[Any, np.ndarray, np.ndarray, np.ndarray]] | None = None,
    sub_cue_continuations: set[str] | None = None,
    skip_alignment_types: set[str] | None = None,
) -> tuple[list[StitchedSegment], int]:
    """Normalize (once per cue), add -62 dBFS room-tone pauses, assert <= 30m cap, and write 48kHz WAV."""
    chunks: list[np.ndarray] = []
    segments: list[StitchedSegment] = []
    cursor_samples = 0
    prev_type: str | None = None
    prev_speaker: str | None = None
    toc_depth_map = toc_depths or {}
    vocab_map = vocab_subclips or {}
    cont_set = sub_cue_continuations or set()
    no_align_set = skip_alignment_types if skip_alignment_types is not None else (_RICH_CUE_TYPES | {"intro_dialogue", "vocab_glossary"})

    for u_idx, (cue_id, block_id, cue_type, speaker, voice_name, raw_text, tts_text, raw_wav) in enumerate(utterances):
        gap_ms = pause_ms_between(
            prev_type,
            prev_speaker,
            cue_type,
            speaker,
            next_toc_depth=toc_depth_map.get(cue_id),
            is_sub_cue_continuation=(cue_id in cont_set),
        )
        if gap_ms > 0:
            gap_samples = int(sr * gap_ms / 1000.0)
            chunks.append(make_room_tone(gap_samples, seed=1000 + u_idx))
            cursor_samples += gap_samples

        start_ms = int(round(cursor_samples * 1000.0 / sr))
        vocab_meta: Optional[VocabCueMeta] = None

        if cue_id in vocab_map:
            vocab_entry, wav_en_1, wav_en_2, wav_vi = vocab_map[cue_id]
            norm_wav, r_en1_end, r_en2_start, r_en2_end, r_vi_start = stitch_vocab_item(
                wav_en_1,
                wav_en_2,
                wav_vi,
                sr=sr,
            )
            vocab_meta = _build_vocab_cue_meta(
                vocab_entry,
                start_ms,
                r_en1_end,
                r_en2_start,
                r_en2_end,
                r_vi_start,
            )
        else:
            trimmed = trim_utterance_silence(raw_wav, sr=sr, pad_ms=25.0)
            norm_wav = normalize_utterance_two_pass(trimmed, sr=sr, lra=6.5, fade_ms=15.0)
            if cue_type == "toc":
                norm_wav = tempo_scale_wav(norm_wav, sr=sr, rate=toc_rate)

        chunks.append(norm_wav)
        cursor_samples += len(norm_wav)
        end_ms = int(round(cursor_samples * 1000.0 / sr))

        preview = raw_text[:120] + ("..." if len(raw_text) > 120 else "")
        stored_pcm = np.empty(0, dtype=np.float32) if cue_type in no_align_set else norm_wav
        segments.append(
            StitchedSegment(
                cue_id=cue_id,
                block_id=block_id,
                cue_type=cue_type,
                speaker=speaker,
                voice_name=voice_name,
                start_ms=start_ms,
                end_ms=end_ms,
                spoken_text=tts_text,
                text_preview=preview,
                raw_audio_48k=stored_pcm,
                vocab_meta=vocab_meta,
            )
        )
        prev_type = cue_type
        prev_speaker = speaker

    full_wav = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
    chunks.clear()
    out_wav_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav_path), full_wav, sr, subtype="PCM_16")
    total_ms = int(round(len(full_wav) * 1000.0 / sr))
    del full_wav
    gc.collect()
    if total_ms > MAX_PART_DURATION_MS:
        raise RuntimeError(f"Part WAV exceeded 30-minute hard ceiling ({total_ms} ms > {MAX_PART_DURATION_MS} ms)")
    return segments, total_ms
