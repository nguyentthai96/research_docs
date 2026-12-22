"""Shared glossary loader reading `shared/tts-glossary.json` (single source of truth)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GlossaryBundle:
    """Loaded glossary rules and hash for deterministic cache keys."""

    tech_dictionary: dict[str, str]
    vieneu_overrides: dict[str, str]
    english_words: set[str]
    contextual_rules: list[dict[str, Any]]
    glossary_hash: str
    english_ipa_overrides: dict[str, str] = field(default_factory=dict)


def default_glossary_path() -> Path:
    """Resolve `shared/tts-glossary.json` relative to repository layout."""
    # .../research_docs/scripts/audio_pipeline/audio_pipeline/glossary.py -> research_docs/shared/tts-glossary.json
    return Path(__file__).resolve().parents[3] / "shared" / "tts-glossary.json"


def load_glossary(path: Path | None = None) -> GlossaryBundle:
    """Load and parse shared technical & bilingual glossary JSON."""
    p = path or default_glossary_path()
    raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)
    tech_dict: dict[str, str] = data.get("tech_dictionary", {})
    vieneu_ov: dict[str, str] = data.get("vieneu_overrides", {})
    eng_map: dict[str, str] = data.get("english_pronunciation", {})
    eng_words = {k.lower() for k in eng_map.keys() if " " not in k and "-" not in k}
    rules: list[dict[str, Any]] = data.get("contextual_rules", [])
    ipa_ov: dict[str, str] = {
        str(k): str(v) for k, v in (data.get("english_ipa_overrides") or {}).items()
    }
    g_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return GlossaryBundle(
        tech_dictionary=tech_dict,
        vieneu_overrides=vieneu_ov,
        english_words=eng_words,
        contextual_rules=rules,
        glossary_hash=g_hash,
        english_ipa_overrides=ipa_ov,
    )
