"""VieNeu-TTS-v3-Turbo synthesis engine with 4GB VRAM guard, <=190c batching, and CPU fp32 safety."""

from __future__ import annotations

import gc
import platform
import re
from pathlib import Path
from typing import Any, Optional

import numpy as np

from .audio_stitcher import match_lufs_bs1770_in_ram, stitch_clause_wavs, trim_utterance_silence
from .sanitizer import unspace_class_a_acronyms

SAMPLE_RATE = 48_000


def cpu_supports_vnni() -> bool:
    """Return True only when host CPU advertises AVX-VNNI / AVX512-VNNI instructions."""
    if platform.system() != "Linux":
        return False
    cpuinfo = Path("/proc/cpuinfo")
    if not cpuinfo.exists():
        return False
    txt = cpuinfo.read_text(encoding="utf-8", errors="ignore").lower()
    return "avx_vnni" in txt or "avx512_vnni" in txt


def free_cuda(*objs: Any) -> None:
    """Release CUDA models and reclaim PyTorch cache between sequential GPU stages."""
    for obj in objs:
        try:
            del obj
        except Exception:
            pass
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
    except Exception:
        pass


class VieNeuSynthesizer:
    """Wrapper over VieNeu-TTS-v3-Turbo supporting sequential GPU batching & CPU ONNX fp32."""

    def __init__(self, device: str = "auto", max_batch_size: int = 8) -> None:
        import torch
        from vieneu import Vieneu

        resolved = device.lower()
        if resolved == "auto":
            resolved = "cuda" if torch.cuda.is_available() else "cpu"

        self.device = resolved
        if resolved == "cuda":
            self._tts = Vieneu(
                mode="v3turbo",
                device="cuda",
                dtype="auto",
                max_batch_size=min(8, max(1, max_batch_size)),
            )
            self._available_voices = {v[1] for v in self._tts.list_preset_voices()}
        else:
            # Never pass precision="int8" when CPU lacks VNNI (garbled output on i7-9750H)
            self._tts = Vieneu(
                mode="v3turbo",
                device="cpu",
                backend="onnx",
                precision="fp32",
            )
            self._available_voices = {v[1] for v in self._tts.list_preset_voices()}

    def _resolve_voice(self, preferred: str, speaker_role: str) -> str:
        """Resolve canonical or alias voice name safely."""
        if hasattr(self._tts, "resolve_voice_name") and self._tts.resolve_voice_name(preferred):
            return preferred
        if preferred in self._available_voices:
            return preferred
        return "Mai Anh" if speaker_role == "female_narrator" else "Thiện Minh"

    @staticmethod
    def split_synthesis_clauses(text: str, max_stripped_chars: int = 190) -> list[str]:
        """Split bilingual text at punctuation boundaries outside `<en>` tags keeping clauses <= 190c."""
        if not text:
            return []
        raw_sents = [s.strip() for s in re.split(r"(?<=[.!?;:…])\s+", text.strip()) if s.strip()]
        clauses: list[str] = []
        buf: list[str] = []
        buf_stripped_len = 0

        def _flush() -> None:
            nonlocal buf, buf_stripped_len
            if buf:
                clauses.append(" ".join(buf))
                buf = []
                buf_stripped_len = 0

        for sent in raw_sents:
            stripped = re.sub(r"</?en>", "", sent, flags=re.IGNORECASE).strip()
            if len(stripped) <= max_stripped_chars:
                if buf and buf_stripped_len + 1 + len(stripped) <= max_stripped_chars:
                    buf.append(sent)
                    buf_stripped_len += 1 + len(stripped)
                else:
                    _flush()
                    buf = [sent]
                    buf_stripped_len = len(stripped)
            else:
                _flush()
                toks = re.findall(r"<en>.*?</en>|\S+", sent, flags=re.IGNORECASE | re.DOTALL)
                sub_buf: list[str] = []
                sub_len = 0
                for tok in toks:
                    t_len = len(re.sub(r"</?en>", "", tok, flags=re.IGNORECASE))
                    if sub_buf and sub_len + 1 + t_len > max_stripped_chars:
                        clauses.append(" ".join(sub_buf))
                        sub_buf = [tok]
                        sub_len = t_len
                    else:
                        sub_buf.append(tok)
                        sub_len += (1 if sub_len > 0 else 0) + t_len
                if sub_buf:
                    clauses.append(" ".join(sub_buf))
        _flush()
        return [c for c in clauses if c.strip()]

    def synthesize(self, text: str, voice_name: str, speaker_role: str) -> np.ndarray:
        """Unspace safe Class-A acronyms at runtime, synthesize <=190c clauses, and stitch cleanly in RAM."""
        if self._tts is None:
            raise RuntimeError("VieNeuSynthesizer has already been unloaded.")
        resolved_voice = self._resolve_voice(voice_name, speaker_role)
        runtime_text = unspace_class_a_acronyms(text)
        clauses = self.split_synthesis_clauses(runtime_text, max_stripped_chars=190)
        if not clauses:
            return np.zeros(0, dtype=np.float32)

        batch_sz = 8 if self.device == "cuda" else 1
        if len(clauses) == 1:
            wav = self._tts.infer(
                clauses[0],
                voice=resolved_voice,
                batch_size=batch_sz,
                apply_watermark=False,
            )
            return np.asarray(wav, dtype=np.float32).flatten()

        clause_wavs: list[np.ndarray]
        if self.device == "cuda" and hasattr(self._tts, "infer_batch"):
            try:
                batch_out = self._tts.infer_batch(
                    clauses,
                    voice=resolved_voice,
                    batch_size=min(batch_sz, len(clauses)),
                    apply_watermark=False,
                )
                clause_wavs = [np.asarray(w, dtype=np.float32).flatten() for w in batch_out]
            except Exception:
                clause_wavs = [
                    np.asarray(
                        self._tts.infer(c, voice=resolved_voice, batch_size=batch_sz, apply_watermark=False),
                        dtype=np.float32,
                    ).flatten()
                    for c in clauses
                ]
        else:
            clause_wavs = [
                np.asarray(
                    self._tts.infer(c, voice=resolved_voice, batch_size=batch_sz, apply_watermark=False),
                    dtype=np.float32,
                ).flatten()
                for c in clauses
            ]

        trimmed = [trim_utterance_silence(w, pad_ms=25.0) for w in clause_wavs if w.size > 0]
        if not trimmed:
            return np.zeros(0, dtype=np.float32)
        matched = match_lufs_bs1770_in_ram(trimmed, target_lufs=-16.0)
        return stitch_clause_wavs(matched, pause_ms=150.0, fade_ms=15.0)

    def peak_vram_mb(self) -> float:
        """Return peak CUDA reserved VRAM in MiB (0.0 on CPU)."""
        import torch

        if self.device != "cuda" or not torch.cuda.is_available():
            return 0.0
        return round(torch.cuda.max_memory_reserved() / (1024**2), 1)

    def unload(self) -> None:
        """Unload VieNeu model, fused kernels/graphs, and synchronize CUDA before Forced Aligner."""
        tts = getattr(self, "_tts", None)
        if tts is not None:
            be = getattr(tts, "_batch_engine", None)
            if be is not None:
                for attr in ("_fused", "_graphs", "graphs", "kv_cache"):
                    if hasattr(be, attr):
                        setattr(be, attr, None)
        self._tts = None
        free_cuda(tts)
        try:
            import torch

            if torch.cuda.is_available():
                torch.cuda.synchronize()
                torch.cuda.empty_cache()
        except Exception:
            pass
