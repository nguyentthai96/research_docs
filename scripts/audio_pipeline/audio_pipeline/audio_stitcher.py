"""Two-pass FFmpeg -16 LUFS normalization and pause-aware multi-voice stitching."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

SAMPLE_RATE = 48_000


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


def normalize_utterance_two_pass(wav: np.ndarray, sr: int = SAMPLE_RATE, target_lufs: float = -16.0) -> np.ndarray:
    """Normalize mono utterance to target LUFS (TP=-1.5 dBFS) via two-pass ffmpeg loudnorm."""
    wav = np.asarray(wav, dtype=np.float32).flatten()
    if wav.size == 0 or float(np.max(np.abs(wav))) < 1e-6:
        return wav

    # Very short clips (<0.55s) cannot feed loudnorm integrated EBU R128 gating reliably; peak-limit cleanly
    if wav.size < int(0.55 * sr):
        peak = float(np.max(np.abs(wav)))
        target_peak = 10.0 ** (-3.0 / 20.0)
        return (wav * min(2.0, target_peak / peak)).astype(np.float32)

    with tempfile.TemporaryDirectory(prefix="loudnorm_") as tmp:
        in_wav = Path(tmp) / "in.wav"
        out_wav = Path(tmp) / "out.wav"
        sf.write(str(in_wav), wav, sr, subtype="FLOAT")

        # Pass 1: measure true integrated loudness & peak
        p1 = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-i", str(in_wav),
                "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
        )
        m = re.search(r"\{[\s\S]*\"input_i\"[\s\S]*?\}", p1.stderr)
        if m:
            stats = json.loads(m.group(0))
            in_i = stats.get("input_i", "-24.0")
            in_tp = stats.get("input_tp", "-2.0")
            in_lra = stats.get("input_lra", "7.0")
            in_thresh = stats.get("input_thresh", "-34.0")
            offset = stats.get("target_offset", "0.0")
            af_pass2 = (
                f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:linear=true:"
                f"measured_I={in_i}:measured_TP={in_tp}:measured_LRA={in_lra}:"
                f"measured_thresh={in_thresh}:offset={offset}"
            )
        else:
            af_pass2 = f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"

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
            return np.asarray(norm_wav, dtype=np.float32).flatten()

    # Fallback safe peak clamp (-1.5 dBFS) if ffmpeg loudnorm errored unexpectedly
    peak = float(np.max(np.abs(wav)))
    ceil_amp = 10.0 ** (-1.5 / 20.0)
    return np.clip(wav * min(1.5, ceil_amp / peak), -ceil_amp, ceil_amp).astype(np.float32)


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


def pause_ms_between(
    prev_type: str | None,
    prev_speaker: str | None,
    next_type: str,
    next_speaker: str,
    next_toc_depth: int | None = None,
) -> int:
    """Compute structural pause duration matching natural podcast / section / TOC pacing."""
    if prev_speaker is None:
        return 0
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
    if prev_speaker != next_speaker:
        return 650
    if next_type == "heading":
        return 750
    return 450


def stitch_part_audio(
    utterances: list[tuple[str, str | None, str, str, str, str, str, np.ndarray]],
    out_wav_path: Path,
    sr: int = SAMPLE_RATE,
    toc_depths: dict[str, int] | None = None,
    toc_rate: float = 1.20,
) -> tuple[list[StitchedSegment], int]:
    """Normalize, apply TOC smart-speed/trim when applicable, and concatenate into 48kHz WAV."""
    chunks: list[np.ndarray] = []
    segments: list[StitchedSegment] = []
    cursor_samples = 0
    prev_type: str | None = None
    prev_speaker: str | None = None
    toc_depth_map = toc_depths or {}

    for cue_id, block_id, cue_type, speaker, voice_name, raw_text, tts_text, raw_wav in utterances:
        gap_ms = pause_ms_between(
            prev_type,
            prev_speaker,
            cue_type,
            speaker,
            next_toc_depth=toc_depth_map.get(cue_id),
        )
        if gap_ms > 0:
            gap_samples = int(sr * gap_ms / 1000.0)
            chunks.append(np.zeros(gap_samples, dtype=np.float32))
            cursor_samples += gap_samples

        norm_wav = normalize_utterance_two_pass(raw_wav, sr=sr)
        if cue_type == "toc":
            norm_wav = trim_utterance_silence(norm_wav, sr=sr, pad_ms=22.0)
            norm_wav = tempo_scale_wav(norm_wav, sr=sr, rate=toc_rate)
        elif cue_type == "intro_dialogue":
            norm_wav = trim_utterance_silence(norm_wav, sr=sr, pad_ms=30.0)

        start_ms = int(round(cursor_samples * 1000.0 / sr))
        chunks.append(norm_wav)
        cursor_samples += len(norm_wav)
        end_ms = int(round(cursor_samples * 1000.0 / sr))

        preview = raw_text[:120] + ("..." if len(raw_text) > 120 else "")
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
                raw_audio_48k=norm_wav,
            )
        )
        prev_type = cue_type
        prev_speaker = speaker

    full_wav = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
    out_wav_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav_path), full_wav, sr, subtype="PCM_16")
    total_ms = int(round(len(full_wav) * 1000.0 / sr))
    return segments, total_ms
