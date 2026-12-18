"""VieNeu-TTS-v3-Turbo synthesis engine with 4GB VRAM guard & CPU ONNX fp32 safety."""

from __future__ import annotations

import gc
import platform
from pathlib import Path
from typing import Any, Optional

import numpy as np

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

    def synthesize(self, text: str, voice_name: str, speaker_role: str) -> np.ndarray:
        """Synthesize a single normalized (<en>...</en> aware) utterance to 48kHz float32."""
        if self._tts is None:
            raise RuntimeError("VieNeuSynthesizer has already been unloaded.")
        resolved_voice = self._resolve_voice(voice_name, speaker_role)
        wav = self._tts.infer(
            text,
            voice=resolved_voice,
            batch_size=8 if self.device == "cuda" else 1,
            apply_watermark=False,
        )
        return np.asarray(wav, dtype=np.float32).flatten()

    def peak_vram_mb(self) -> float:
        """Return peak CUDA reserved VRAM in MiB (0.0 on CPU)."""
        import torch

        if self.device != "cuda" or not torch.cuda.is_available():
            return 0.0
        return round(torch.cuda.max_memory_reserved() / (1024**2), 1)

    def unload(self) -> None:
        """Unload VieNeu model from VRAM prior to running the Forced Aligner stage."""
        tts = getattr(self, "_tts", None)
        self._tts = None
        free_cuda(tts)
