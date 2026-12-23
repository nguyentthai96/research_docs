"""Chunked torchaudio MMS_FA forced aligner for bilingual Vietnamese-English speech."""

from __future__ import annotations

import re
import unicodedata
from typing import Optional

import numpy as np

from .tts_engine import free_cuda
from .models import AlignedWord

MMS_ALLOWED = set("abcdefghijklmnopqrstuvwxyz'")
TARGET_SR = 16_000
MAX_ALIGN_CHUNK_S = 24.0


def strip_markup_words(text: str) -> list[str]:
    """Extract readable bilingual display words without <en> markup tags."""
    cleaned = re.sub(r"</?en>", " ", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\[!?(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER|INFO|DETAILS)\]", " ", cleaned, flags=re.IGNORECASE)
    tokens: list[str] = []
    # Split compound hyphenated/slashed phrases (e.g. Vietnamese-Specific) so MMS_FA scores each word cleanly
    for raw in re.split(r"[\s/—–\-]+", cleaned):
        trimmed = raw.strip(".,;:!?\"'()[]{}*_~")
        if trimmed and any(ch.isalnum() for ch in trimmed):
            tokens.append(trimmed)
    return tokens


def to_mms_roman(word: str) -> str:
    """Transliterate Vietnamese/English word into lowercase MMS_FA vocabulary (`a-z'`)."""
    s = word.lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return "".join(ch for ch in s if ch in MMS_ALLOWED)


class MmsForcedAligner:
    """Chunked CTC forced aligner keeping Wav2Vec2 peak VRAM safe on 4GB GPUs."""

    def __init__(self, device: str = "auto") -> None:
        import torch
        import torchaudio

        resolved = device.lower()
        if resolved == "auto":
            resolved = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = resolved
        self._bundle = torchaudio.pipelines.MMS_FA
        self._model = self._bundle.get_model(with_star=True).to(resolved)
        self._tokenizer = self._bundle.get_tokenizer()
        self._aligner = self._bundle.get_aligner()

    def align_utterance(
        self,
        wav_48k: np.ndarray,
        text: str,
        sample_rate: int = 48_000,
    ) -> list[AlignedWord]:
        """Align a single utterance (<= ~25s recommended; splits proportionally if longer)."""
        import torch
        import torchaudio

        if self._model is None or wav_48k.size == 0:
            return []

        display_tokens = strip_markup_words(text)
        roman_pairs: list[tuple[str, str]] = []
        for tok in display_tokens:
            rom = to_mms_roman(tok)
            if rom:
                roman_pairs.append((tok, rom))

        if not roman_pairs:
            return []

        dur_s = len(wav_48k) / float(sample_rate)
        if dur_s <= MAX_ALIGN_CHUNK_S:
            return self._align_slice(wav_48k, sample_rate, roman_pairs, 0, torch, torchaudio)

        # Partition long utterances cleanly into proportional chunks <= MAX_ALIGN_CHUNK_S
        n_chunks = int(np.ceil(dur_s / MAX_ALIGN_CHUNK_S))
        out: list[AlignedWord] = []
        total_samples = len(wav_48k)
        total_tokens = len(roman_pairs)
        for ci in range(n_chunks):
            s_idx = int(ci * total_samples / n_chunks)
            e_idx = int((ci + 1) * total_samples / n_chunks)
            t_s = int(ci * total_tokens / n_chunks)
            t_e = int((ci + 1) * total_tokens / n_chunks)
            sub_pairs = roman_pairs[t_s:t_e]
            if not sub_pairs or e_idx <= s_idx:
                continue
            offset_ms = int((s_idx / float(sample_rate)) * 1000.0)
            out.extend(self._align_slice(wav_48k[s_idx:e_idx], sample_rate, sub_pairs, offset_ms, torch, torchaudio))
        return out

    def _align_slice(
        self,
        wav_slice: np.ndarray,
        sample_rate: int,
        pairs: list[tuple[str, str]],
        offset_ms: int,
        torch: object,
        torchaudio: object,
    ) -> list[AlignedWord]:
        wav_t = torch.from_numpy(wav_slice.astype(np.float32)).unsqueeze(0)
        wav_16k = torchaudio.functional.resample(wav_t, sample_rate, TARGET_SR).to(self.device)
        roman_tokens = [rom for _, rom in pairs]
        try:
            with torch.inference_mode():
                emission, _ = self._model(wav_16k)
                spans = self._aligner(emission[0], self._tokenizer(roman_tokens))
            slice_dur_s = len(wav_slice) / float(sample_rate)
            ratio = slice_dur_s / max(1, int(emission.shape[1]))
            words: list[AlignedWord] = []
            for (orig_tok, _), sp_list in zip(pairs, spans):
                if not sp_list:
                    continue
                s_ms = offset_ms + int(sp_list[0].start * ratio * 1000.0)
                e_ms = offset_ms + int(sp_list[-1].end * ratio * 1000.0)
                score = sum(sp.score for sp in sp_list) / len(sp_list)
                words.append(AlignedWord(text=orig_tok, start_ms=s_ms, end_ms=e_ms, score=float(score)))
            return words
        except Exception:
            return []
        finally:
            free_cuda(wav_16k)

    def unload(self) -> None:
        """Free MMS_FA weights from VRAM."""
        m = self._model
        self._model = None
        free_cuda(m)
