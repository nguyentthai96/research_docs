"""Two-voice podcast intro_dialogue generator (~20-30s opening conversation)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from .glossary import GlossaryBundle
from .markdown_ast import extract_article_outline
from .models import ArticleBlock, SpeakerRole
from .nlp_fallback import normalize_bilingual_fallback
from .preprocessor import PreprocessConfig
from .sanitizer import _int_to_vi, sanitize_vieneu_tts_text, strip_decorative_symbols

INTRO_SYSTEM_PROMPT = """Bạn viết kịch bản mở đầu podcast kỹ thuật song ngữ Việt–Anh (~25–35 giây khi đọc, tổng khoảng 70–105 từ).
Yêu cầu bắt buộc:
- Gồm đúng 4 lượt thoại luân phiên giữa male_host ("Anh Khôi") và female_narrator ("Mai Anh").
- Phải nêu rõ ràng tổng số mục chính (`sectionCount`, không đếm Mục Lục) bằng chữ tiếng Việt (ví dụ: "bài viết gồm mười hai mục chính", nếu `sectionCount == 0` thì giới thiệu tổng quan bài viết).
- Tóm tắt ngắn gọn phần chính của mục lục theo quy tắc thích nghi:
  * Nếu `sectionCount <= 6`: điểm nhanh nội dung hầu hết các mục trong `outlineSections`.
  * Nếu `sectionCount >= 7`: tổng hợp thành 3 đến 4 cụm chủ đề trọng tâm mạch lạc (KHÔNG liệt kê khô khan từng dòng danh sách dài).
- Bọc thuật ngữ tiếng Anh trong thẻ <en>...</en>, không dùng emoji hay ký hiệu trang trí, và viết toàn bộ con số bằng chữ tiếng Việt.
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
    """Generate or load cached 2-voice podcast intro turns (~25-35s) with outline summary."""
    section_count, outline_titles, has_toc_section = extract_article_outline(blocks)
    cache_key = hashlib.sha256(
        f"intro_v3|{content_hash}|{section_count}|{cfg.model if cfg.use_llm else 'tpl'}".encode("utf-8")
    ).hexdigest()
    cpath = cfg.cache_dir / f"intro_{cache_key}.json"
    if cpath.exists():
        try:
            raw_list = json.loads(cpath.read_text(encoding="utf-8"))
            cached_turns = [IntroTurn(**item) for item in raw_list]
            if not cfg.use_llm or (cached_turns and all(t.preprocessed_by == "llm" for t in cached_turns)):
                return cached_turns
        except Exception:
            pass

    preview_snippets = " ".join(strip_decorative_symbols(b.raw_text) for b in blocks[:5] if not b.is_toc)[:600]
    clean_title_input = strip_decorative_symbols(title)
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
                                "content": json.dumps(
                                    {
                                        "title": clean_title_input,
                                        "sectionCount": section_count,
                                        "hasTocSection": has_toc_section,
                                        "outlineSections": outline_titles[:24],
                                        "excerpt": preview_snippets,
                                    },
                                    ensure_ascii=False,
                                ),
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


def _clean_outline_label(raw: str) -> str:
    """Strip leading numbering like `1.` or `2.3` from outline heading for spoken summary."""
    return re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", strip_decorative_symbols(raw)).strip()


def _fallback_intro_turns(
    title: str,
    blocks: list[ArticleBlock],
    glossary: GlossaryBundle,
    male_voice: str,
    female_voice: str,
) -> list[IntroTurn]:
    """Deterministic bilingual podcast opening with adaptive section count and outline summary."""
    section_count, outline_titles, has_toc = extract_article_outline(blocks)
    clean_title = sanitize_vieneu_tts_text(normalize_bilingual_fallback(strip_decorative_symbols(title), glossary), glossary)
    cleaned_topics = [_clean_outline_label(t) for t in outline_titles if _clean_outline_label(t)]

    if section_count > 0:
        count_phrase = f"Bài viết gồm {_int_to_vi(section_count)} mục chính"
        if section_count <= 6:
            sample = cleaned_topics
        else:
            step = max(1, len(cleaned_topics) // 3)
            picked = [cleaned_topics[0]]
            if step < len(cleaned_topics):
                picked.append(cleaned_topics[step])
            if len(cleaned_topics) >= 3:
                picked.append(cleaned_topics[-1])
            sample = list(dict.fromkeys(picked))
        topic_text = ", ".join(sample[:5]) if sample else "các khái niệm và kiến trúc cốt lõi"
        topic_tts = sanitize_vieneu_tts_text(normalize_bilingual_fallback(topic_text, glossary), glossary)
    else:
        count_phrase = "Bài viết hệ thống hóa trọn vẹn chủ đề này"
        topic_tts = "các khái niệm cốt lõi và ứng dụng thực tế"

    t1_raw = f"Chào bạn, mình là {male_voice}. Hôm nay chúng ta cùng khám phá tài liệu {strip_decorative_symbols(title)}."
    t1_tts = sanitize_vieneu_tts_text(
        f"Chào bạn, mình là {male_voice}. Hôm nay chúng ta cùng khám phá tài liệu {clean_title}.",
        glossary,
    )
    t2_raw = f"Mình là {female_voice}. {count_phrase} để bạn nắm trọn bức tranh tổng thể."
    t2_tts = sanitize_vieneu_tts_text(
        f"Mình là {female_voice}. {count_phrase} để bạn nắm trọn bức tranh tổng thể.",
        glossary,
    )
    t3_raw = f"Trọng tâm nội dung sẽ đi qua {topic_tts}."
    t3_tts = sanitize_vieneu_tts_text(
        f"Trọng tâm nội dung sẽ đi qua {topic_tts}, từ nền tảng đến kinh nghiệm thực tế.",
        glossary,
    )
    t4_raw = (
        "Cùng lướt nhanh qua mục lục và bắt đầu ngay nhé!"
        if has_toc
        else "Hãy cùng bắt đầu từng phần chi tiết ngay nhé!"
    )
    t4_tts = t4_raw
    return [
        IntroTurn("male_host", male_voice, t1_raw, t1_tts, "nlp_fallback"),
        IntroTurn("female_narrator", female_voice, t2_raw, t2_tts, "nlp_fallback"),
        IntroTurn("male_host", male_voice, t3_raw, t3_tts, "nlp_fallback"),
        IntroTurn("female_narrator", female_voice, t4_raw, t4_tts, "nlp_fallback"),
    ]
