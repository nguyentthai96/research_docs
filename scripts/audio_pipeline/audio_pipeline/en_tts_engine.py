"""Kokoro-82M US-English (`en-US`) CPU ONNX synthesizer for Track B vocab shadowing."""

from __future__ import annotations

import gc
import os
import re
import urllib.request
from pathlib import Path
from typing import Any, Optional

import numpy as np
import soxr

SAMPLE_RATE = 48_000
KOKORO_NATIVE_SR = 24_000
KOKORO_RELEASE_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
KOKORO_MODEL_FILE = "kokoro-v1.0.onnx"
KOKORO_VOICES_FILE = "voices-v1.0.bin"

# Strip emojis, pictographs, and decorative markdown characters without altering English symbols into Vietnamese
_RE_DECORATIVE = re.compile(
    r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\uFE00-\uFE0F\u200D⭐✅⚠️❌🥇🥈🥉🔲►▶▸•`*_~]+"
)


def default_kokoro_cache_dir() -> Path:
    """Resolve `.cache/audio_pipeline/kokoro` relative to repository layout."""
    return Path(__file__).resolve().parents[3] / ".cache" / "audio_pipeline" / "kokoro"


def _download_if_missing(dest: Path, url: str) -> None:
    """Download a Kokoro release artifact atomically only when missing or empty."""
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_suffix(dest.suffix + ".tmp")
    try:
        urllib.request.urlretrieve(url, str(tmp_path))
        if not tmp_path.exists() or tmp_path.stat().st_size == 0:
            raise RuntimeError(f"Downloaded empty artifact from {url}")
        tmp_path.replace(dest)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _clean_en_text(text: str) -> str:
    """Normalize raw English vocabulary text for Kokoro phonemization."""
    cleaned = _RE_DECORATIVE.sub(" ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


class KokoroEnSynthesizer:
    """Lazy-loaded CPU ONNX Kokoro-82M synthesizer outputting 48kHz mono float32."""

    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        default_voice: Optional[str] = None,
        lang: str = "en-us",
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir is not None else default_kokoro_cache_dir()
        env_voice = os.getenv("TTS_EN_VOICE", "").strip()
        self.default_voice = (default_voice or env_voice or "am_adam").strip() or "am_adam"
        self.lang = lang
        self._kokoro: Any = None
        self._available_voices: set[str] = set()
        self._vocab_chars: set[str] = set()

    def _ensure_loaded(self) -> None:
        """Download weights if absent and initialize Kokoro on CPUExecutionProvider."""
        if self._kokoro is not None:
            return

        model_path = self.cache_dir / KOKORO_MODEL_FILE
        voices_path = self.cache_dir / KOKORO_VOICES_FILE
        _download_if_missing(model_path, f"{KOKORO_RELEASE_BASE}/{KOKORO_MODEL_FILE}")
        _download_if_missing(voices_path, f"{KOKORO_RELEASE_BASE}/{KOKORO_VOICES_FILE}")

        import kokoro_onnx

        prev_provider = os.environ.get("ONNX_PROVIDER")
        os.environ["ONNX_PROVIDER"] = "CPUExecutionProvider"
        try:
            self._kokoro = kokoro_onnx.Kokoro(str(model_path), str(voices_path))
        finally:
            if prev_provider is None:
                os.environ.pop("ONNX_PROVIDER", None)
            else:
                os.environ["ONNX_PROVIDER"] = prev_provider

        self._available_voices = set(self._kokoro.get_voices())
        self._vocab_chars = set(self._kokoro.tokenizer.vocab.keys())

    def _resolve_voice(self, preferred: Optional[str]) -> str:
        """Resolve requested US voice with safe Track B `am_adam` fallback."""
        candidate = (preferred or self.default_voice).strip() or "am_adam"
        if candidate in self._available_voices:
            return candidate
        if "am_adam" in self._available_voices:
            return "am_adam"
        if "af_heart" in self._available_voices:
            return "af_heart"
        return next(iter(sorted(self._available_voices)))

    def _filter_ipa(self, ipa: str) -> str:
        """Filter IPA string strictly against Kokoro's tokenizer vocabulary."""
        return "".join(ch for ch in ipa if ch in self._vocab_chars).strip()

    def _resolve_ipa(
        self,
        clean_text: str,
        ipa_override: Optional[str],
        ipa_map: Optional[dict[str, str]],
    ) -> Optional[str]:
        """Resolve direct IPA override or standalone word-token match via `ipa_map`."""
        if ipa_override:
            filtered = self._filter_ipa(ipa_override)
            return filtered or None
        if not ipa_map:
            return None

        lower_map = {k.strip().lower(): v for k, v in ipa_map.items() if k.strip() and v.strip()}
        exact = lower_map.get(clean_text.lower())
        if exact:
            filtered = self._filter_ipa(exact)
            return filtered or None

        # Splice IPA for standalone matching tokens inside multi-word technical phrases
        words_pattern = re.compile(
            r"\b(" + "|".join(re.escape(k) for k in sorted(lower_map.keys(), key=len, reverse=True)) + r")\b",
            re.IGNORECASE,
        )
        if not words_pattern.search(clean_text):
            return None

        parts = words_pattern.split(clean_text)
        phoneme_chunks: list[str] = []
        for idx, part in enumerate(parts):
            seg = part.strip()
            if not seg:
                continue
            if idx % 2 == 1:
                phoneme_chunks.append(lower_map[seg.lower()])
            else:
                phoneme_chunks.append(self._kokoro.tokenizer.phonemize(seg, lang=self.lang))

        combined = self._filter_ipa(" ".join(c for c in phoneme_chunks if c))
        return combined or None

    def synthesize(
        self,
        text: str,
        *,
        speed: float = 1.0,
        voice: Optional[str] = None,
        ipa_override: Optional[str] = None,
        ipa_map: Optional[dict[str, str]] = None,
    ) -> np.ndarray:
        """Synthesize English term/phrase to 48kHz mono float32 (`0.0 MiB` VRAM)."""
        clean_text = _clean_en_text(text)
        if not clean_text and not ipa_override:
            return np.zeros(0, dtype=np.float32)

        self._ensure_loaded()
        resolved_voice = self._resolve_voice(voice)
        safe_speed = max(0.5, min(2.0, float(speed)))

        resolved_ipa = self._resolve_ipa(clean_text, ipa_override, ipa_map)
        if resolved_ipa:
            wav, sr = self._kokoro.create(
                resolved_ipa,
                voice=resolved_voice,
                speed=safe_speed,
                lang=self.lang,
                is_phonemes=True,
            )
        else:
            wav, sr = self._kokoro.create(
                clean_text,
                voice=resolved_voice,
                speed=safe_speed,
                lang=self.lang,
                is_phonemes=False,
            )

        wav_f32 = np.asarray(wav, dtype=np.float32).flatten()
        if wav_f32.size == 0:
            return wav_f32
        if int(sr) != SAMPLE_RATE:
            wav_f32 = soxr.resample(wav_f32, int(sr), SAMPLE_RATE, quality="VHQ").astype(np.float32)
        return np.asarray(wav_f32, dtype=np.float32).flatten()

    def unload(self) -> None:
        """Release Kokoro ONNX session and voice embeddings from CPU memory."""
        self._kokoro = None
        self._available_voices.clear()
        self._vocab_chars.clear()
        gc.collect()
