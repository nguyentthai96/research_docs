"""Data contracts for offline TTS synthesis, alignment, and Schema v2.1 manifests."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Optional

SpeakerRole = Literal["male_host", "female_narrator", "en_coach"]
BlockRole = Literal["heading", "callout_warning", "callout_tip", "summary", "body", "table"]
CueType = Literal["intro_dialogue", "heading", "callout", "toc", "body", "vocab_glossary"]


@dataclass
class ArticleBlock:
    """Single readable prose block extracted from Markdown AST."""

    block_id: str
    block_type: str  # h1, h2, h3, h4, p, callout, table
    role: BlockRole
    speaker: SpeakerRole
    raw_text: str
    h2_slug: Optional[str] = None
    h3_slug: Optional[str] = None
    callout_kind: Optional[str] = None
    estimated_words: int = 0
    is_toc: bool = False
    toc_depth: Optional[int] = None


ContentBlock = ArticleBlock


@dataclass
class VocabEntry:
    """Extracted English technical term and article-grounded Vietnamese explanation."""

    term: str
    term_tts: str
    ipa: Optional[str] = None
    part_of_speech: str = "noun phrase"
    meaning_vi: str = ""
    meaning_vi_tts: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "term": self.term,
            "termTts": self.term_tts,
            "ipa": self.ipa,
            "partOfSpeech": self.part_of_speech,
            "meaningVi": self.meaning_vi,
            "meaningViTts": self.meaning_vi_tts,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VocabEntry":
        raw_ipa = data.get("ipa")
        ipa = str(raw_ipa).strip() if raw_ipa else None
        return cls(
            term=str(data.get("term", "")).strip(),
            term_tts=str(data.get("termTts") or data.get("term_tts") or data.get("term", "")).strip(),
            ipa=ipa,
            part_of_speech=str(data.get("partOfSpeech") or data.get("part_of_speech") or "noun phrase").strip(),
            meaning_vi=str(data.get("meaningVi") or data.get("meaning_vi") or "").strip(),
            meaning_vi_tts=str(
                data.get("meaningViTts")
                or data.get("meaning_vi_tts")
                or data.get("meaningVi")
                or data.get("meaning_vi")
                or ""
            ).strip(),
        )


@dataclass
class VocabCueMeta:
    """Sub-cue shadowing phase timings and display metadata for a vocab_glossary cue."""

    term: str
    term_tts: str
    ipa: Optional[str] = None
    part_of_speech: str = ""
    meaning_vi: str = ""
    en_pass1_end_ms: int = 0
    en_pass2_start_ms: int = 0
    en_pass2_end_ms: int = 0
    vi_start_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "term": self.term,
            "termTts": self.term_tts,
            "ipa": self.ipa,
            "partOfSpeech": self.part_of_speech,
            "meaningVi": self.meaning_vi,
            "enPass1EndMs": self.en_pass1_end_ms,
            "enPass2StartMs": self.en_pass2_start_ms,
            "enPass2EndMs": self.en_pass2_end_ms,
            "viStartMs": self.vi_start_ms,
        }


@dataclass
class PartPlan:
    """Audio partition bounded under 30 minutes at H2/H3 section boundaries."""

    part_index: int
    title: str
    start_h2_slug: Optional[str]
    end_h2_slug: Optional[str]
    estimated_minutes: float
    blocks: list[ArticleBlock] = field(default_factory=list)


@dataclass
class UtteranceSpec:
    """Normalized synthesis unit ready for VieNeu-TTS-v3-Turbo."""

    cue_id: str
    block_id: Optional[str]
    cue_type: CueType
    speaker: SpeakerRole
    voice_name: str
    raw_text: str
    tts_text: str
    preprocessed_by: str  # llm | nlp_fallback | glossary_rule
    toc_depth: Optional[int] = None
    vocab_entry: Optional[VocabEntry] = None


@dataclass
class AlignedWord:
    """Word-level forced alignment span mapped back to original bilingual token."""

    text: str
    start_ms: int
    end_ms: int
    score: Optional[float] = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "text": self.text,
            "startMs": self.start_ms,
            "endMs": self.end_ms,
        }
        if self.score is not None:
            out["score"] = round(self.score, 3)
        return out


@dataclass
class TimestampCue:
    """Schema v2.1 cue entry linking audio interval to DOM blockId (or null for intro)."""

    cue_id: str
    block_id: Optional[str]
    cue_type: CueType
    speaker: SpeakerRole
    voice_name: str
    start_ms: int
    end_ms: int
    text_preview: str
    words: list[AlignedWord] = field(default_factory=list)
    vocab: Optional[VocabCueMeta] = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "cueId": self.cue_id,
            "blockId": self.block_id,
            "type": self.cue_type,
            "speaker": self.speaker,
            "voiceName": self.voice_name,
            "startMs": self.start_ms,
            "endMs": self.end_ms,
            "textPreview": self.text_preview,
        }
        if self.words:
            payload["words"] = [w.to_dict() for w in self.words]
        if self.vocab is not None:
            payload["vocab"] = self.vocab.to_dict()
        return payload


@dataclass
class SeekPoint:
    """Ogg Opus page bucket boundary for client HTTP Range seeking."""

    time_ms: int
    byte_offset: int
    byte_length: int
    granule_pos: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "timeMs": self.time_ms,
            "byteOffset": self.byte_offset,
            "byteLength": self.byte_length,
            "granulePos": self.granule_pos,
        }


@dataclass
class AudioPartMeta:
    """Single playable part inside an article entry of audio-manifest.json v2.1."""

    part_index: int
    title: str
    h2_start_slug: Optional[str]
    h2_end_slug: Optional[str]
    has_intro_dialogue: bool
    audio_url: str
    seek_index_url: str
    timestamps_url: str
    duration_ms: int
    bytes: int
    sha256: str
    has_vocab_glossary: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "partIndex": self.part_index,
            "title": self.title,
            "h2Range": {
                "startSlug": self.h2_start_slug,
                "endSlug": self.h2_end_slug,
            },
            "hasIntroDialogue": self.has_intro_dialogue,
            "hasVocabGlossary": self.has_vocab_glossary,
            "audioUrl": self.audio_url,
            "seekIndexUrl": self.seek_index_url,
            "timestampsUrl": self.timestamps_url,
            "durationMs": self.duration_ms,
            "bytes": self.bytes,
            "sha256": self.sha256,
        }


@dataclass
class ArticleManifestEntry:
    """Per-article entry supporting single or multi-part (>30 min) audio."""

    slug: str
    title: str
    content_hash: str
    language_mix: str
    total_duration_ms: int
    parts: list[AudioPartMeta] = field(default_factory=list)
    preprocessed_by: str = "nlp_fallback"
    preprocessing_version: str = "v2.2"
    vocab_term_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "contentHash": self.content_hash,
            "languageMix": self.language_mix,
            "preprocessedBy": self.preprocessed_by,
            "preprocessingVersion": self.preprocessing_version,
            "totalDurationMs": self.total_duration_ms,
            "partCount": len(self.parts),
            "vocabTermCount": self.vocab_term_count,
            "parts": [p.to_dict() for p in self.parts],
        }


def to_clean_dict(obj: Any) -> Any:
    """Convert dataclasses recursively when serializing debug payloads."""
    return asdict(obj)
