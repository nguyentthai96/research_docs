"""Two-voice podcast intro_dialogue generator (~20-30s opening conversation)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from .glossary import GlossaryBundle
from .models import ArticleBlock, SpeakerRole
from .nlp_fallback import normalize_bilingual_fallback
from .preprocessor import PreprocessConfig
from .sanitizer import sanitize_vieneu_tts_text, strip_decorative_symbols

INTRO_SYSTEM_PROMPT = """Bạn viết kịch bản mở đầu podcast kỹ thuật song ngữ Việt–Anh (~20–30 giây khi đọc, tổng 50–70 từ).
Yêu cầu:
- Gồm đúng 3 hoặc 4 lượt thoại luân phiên giữa male_host ("Anh Khôi") và female_narrator ("Mai Anh").
- Giới thiệu tự nhiên bài viết sắp nghe nói về vấn đề gì và giá trị cốt lõi người nghe sẽ nhận được.
- Bọc thuật ngữ tiếng Anh trong thẻ <en>...</en> và chuyển số đọc sang chữ tiếng Việt.
- Trả về JSON thuần: {"turns": [{"speaker": "male_host", "tts_text": "..."}, ...]}."""


@dataclass
class IntroTurn:
    """Single spoken turn of the two-voice intro dialogue (`blockId: null`)."""

    speaker: SpeakerRole
    voice_name: str
    raw_text: str
    tts_text: str
    preprocessed_by: str


def generate_intro_dialogue(
    title: str,
    blocks: list[ArticleBlock],
    content_hash: str,
    cfg: PreprocessConfig,
    glossary: GlossaryBundle,
    male_voice: str = "Anh Khôi",
    female_voice: str = "Mai Anh",
) -> list[IntroTurn]:
    """Generate or load cached 2-voice podcast intro turns (~20-30s) for Part 0."""
    cache_key = hashlib.sha256(f"intro_v2|{content_hash}|{cfg.model if cfg.use_llm else 'tpl'}".encode("utf-8")).hexdigest()
    cpath = cfg.cache_dir / f"intro_{cache_key}.json"
    if cpath.exists():
        try:
            raw_list = json.loads(cpath.read_text(encoding="utf-8"))
            cached_turns = [IntroTurn(**item) for item in raw_list]
            if not cfg.use_llm or (cached_turns and all(t.preprocessed_by == "llm" for t in cached_turns)):
                return cached_turns
        except Exception:
            pass

    preview_snippets = " ".join(strip_decorative_symbols(b.raw_text) for b in blocks[:4])[:600]
    turns: list[IntroTurn] = []

    used_llm = False
    if cfg.use_llm:
        try:
            from openai import OpenAI

            client: Any = OpenAI(base_url=cfg.base_url, api_key=cfg.api_key, timeout=max(cfg.timeout_s, 120.0), max_retries=0)
            for model_id in list(dict.fromkeys(m for m in (cfg.model, cfg.fallback_model) if m)):
                try:
                    resp = client.chat.completions.create(
                        model=model_id,
                        temperature=0.35,
                        messages=[
                            {"role": "system", "content": INTRO_SYSTEM_PROMPT},
                            {
                                "role": "user",
                                "content": json.dumps({"title": title, "excerpt": preview_snippets}, ensure_ascii=False),
                            },
                        ],
                    )
                    content = (resp.choices[0].message.content or "").strip()
                    if content.startswith("```"):
                        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.DOTALL).strip()
                    data = json.loads(content)
                    raw_turns = data.get("turns", [])
                    turns = []
                    for item in raw_turns[:4]:
                        sp: SpeakerRole = "female_narrator" if item.get("speaker") == "female_narrator" else "male_host"
                        txt = str(item.get("tts_text", "")).strip()
                        if txt:
                            clean_tts = sanitize_vieneu_tts_text(txt, glossary)
                            turns.append(
                                IntroTurn(
                                    speaker=sp,
                                    voice_name=female_voice if sp == "female_narrator" else male_voice,
                                    raw_text=re.sub(r"</?en>", "", clean_tts),
                                    tts_text=clean_tts,
                                    preprocessed_by="llm",
                                )
                            )
                    used_llm = len(turns) >= 2
                    if used_llm:
                        break
                except Exception:
                    turns = []
        except Exception:
            turns = []

    if len(turns) < 2:
        turns = _fallback_intro_turns(title, blocks, glossary, male_voice, female_voice)

    if used_llm or not cfg.use_llm:
        cpath.write_text(json.dumps([t.__dict__ for t in turns], ensure_ascii=False, indent=2), encoding="utf-8")
    return turns


def _fallback_intro_turns(
    title: str,
    blocks: list[ArticleBlock],
    glossary: GlossaryBundle,
    male_voice: str,
    female_voice: str,
) -> list[IntroTurn]:
    """Deterministic bilingual podcast opening when LLM is disabled or unavailable."""
    clean_title = normalize_bilingual_fallback(title, glossary)
    h2_topics = [b.raw_text for b in blocks if b.block_type == "h2"][:2]
    topic_hint = (
        normalize_bilingual_fallback(" và ".join(h2_topics), glossary)
        if h2_topics
        else "các khái niệm cốt lõi và đánh đổi kiến trúc thực tế"
    )
    t1_raw = f"Bài viết {title}."
    t1_tts = f"Tóm tắt kỹ thuật, chúng ta tìm hiểu về {clean_title}."
    t2_raw = f"Bài này tập chung phân tích sâu vào {h2_topics[0] if h2_topics else 'nguyên lý hệ thống'}, giúp bạn nắm chắc cách vận hành thực tế."
    t2_tts = f"Phân tích sâu vào {topic_hint}, giúp bạn nắm chắc cách vận hành thực tế."
    t3_raw = "Đúng vậy, ngay bây giờ từng bước chi tiết nội dung tài liệu nhé."
    t3_tts = t3_raw
    return [
        IntroTurn("male_host", male_voice, t1_raw, t1_tts, "nlp_fallback"),
        IntroTurn("female_narrator", female_voice, t2_raw, t2_tts, "nlp_fallback"),
        IntroTurn("male_host", male_voice, t3_raw, t3_tts, "nlp_fallback"),
    ]
