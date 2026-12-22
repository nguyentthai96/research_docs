"""Markdown AST extraction, deterministic blockId hashing, and <=30m H2 splitting.

Block extraction and ID assignment here mirror `.vitepress/plugins/tts-block-ids.ts`
so `timestamps.json` cues map 1:1 to rendered `[data-tts-block]` DOM nodes.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path
from typing import Optional

from markdown_it import MarkdownIt

from .models import ArticleBlock, BlockRole, PartPlan, SpeakerRole
from .sanitizer import strip_decorative_symbols

WORDS_PER_MINUTE = 155.0
MAX_PART_MINUTES = 28.0  # Reserve ~2m headroom under 30m cap for intro dialogue & pauses
RE_FRONTMATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.DOTALL)
RE_CALLOUT_PREFIX = re.compile(r"^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*", re.IGNORECASE)
RE_CONTAINER_OPEN = re.compile(r"^:::\s*(note|tip|info|warning|danger|details|caution)\b(.*)$", re.IGNORECASE)
RE_CONTAINER_CLOSE = re.compile(r"^:::\s*$")
RE_SUMMARY_KEYWORDS = re.compile(
    r"^(tóm tắt|abstract|tổng quan|overview|phạm vi|kết luận|executive summary|key takeaways)\b",
    re.IGNORECASE,
)
RE_TOC_HEADING = re.compile(r"^(?:mục\s+lục|table\s+of\s+contents)\b", re.IGNORECASE)
RE_TOC_SUBNUMBER = re.compile(r"^\d+\.\d+(?:\.\d+)*\b")
RE_URL = re.compile(r"https?://\S+")
RE_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
RE_INLINE_CODE = re.compile(r"`([^`]+)`")


def fnv1a_hex6(text: str) -> str:
    """Compute cross-language deterministic 6-hex FNV-1a digest matching JS plugin."""
    h = 0x811C9DC5
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"[:6]


def slugify_heading(text: str) -> str:
    """Convert heading text into ASCII-friendly slug for part h2Range metadata."""
    s = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "section"


def normalize_block_text(raw: str) -> str:
    """Clean markdown artifacts and normalize whitespace before hashing/counting."""
    txt = RE_MD_LINK.sub(r"\1", raw)
    txt = RE_INLINE_CODE.sub(r"\1", txt)
    txt = RE_URL.sub(" ", txt)
    txt = re.sub(r"[*_~]+", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def strip_frontmatter(md_text: str) -> tuple[Optional[str], str]:
    """Strip YAML frontmatter and extract optional title field."""
    title: Optional[str] = None
    m = RE_FRONTMATTER.match(md_text)
    if m:
        fm = m.group(0)
        tm = re.search(r"^title:\s*['\"]?(.+?)['\"]?\s*$", fm, re.MULTILINE)
        if tm:
            title = tm.group(1).strip()
        return title, md_text[m.end() :]
    return None, md_text


def _strip_vitepress_containers(md_body: str) -> list[tuple[str, str]]:
    """Preprocess custom `::: warning` VitePress containers while tagging lines safely."""
    lines: list[tuple[str, str]] = []
    current_callout: Optional[str] = None
    in_fence = False
    for line in md_body.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            lines.append(("fence", line))
            continue
        if in_fence:
            lines.append(("fence", line))
            continue
        m_open = RE_CONTAINER_OPEN.match(stripped)
        if m_open:
            current_callout = m_open.group(1).lower()
            caption = m_open.group(2).strip()
            if caption:
                lines.append((current_callout, f"[!{current_callout.upper()}] {caption}"))
            continue
        if RE_CONTAINER_CLOSE.match(stripped) and current_callout is not None:
            current_callout = None
            continue
        lines.append((current_callout or "normal", line))
    return lines


def _extract_inline_text(tokens: list, start_idx: int, close_type: str) -> tuple[str, int]:
    """Collect inline text between open/close tokens without descending into code fences."""
    parts: list[str] = []
    i = start_idx + 1
    while i < len(tokens):
        tok = tokens[i]
        if tok.type == close_type:
            break
        if tok.type == "inline":
            if tok.children:
                for child in tok.children:
                    if child.type in ("text", "code_inline"):
                        parts.append(child.content)
                    elif child.type in ("softbreak", "hardbreak"):
                        parts.append(" ")
            else:
                parts.append(tok.content)
        i += 1
    return normalize_block_text(" ".join(parts)), i


def _assign_role_and_speaker(
    block_type: str,
    text: str,
    callout_kind: Optional[str],
    after_summary_heading: bool,
) -> tuple[BlockRole, SpeakerRole]:
    """Assign Hybrid A+C structural speaker role: Male (heading/summary/warning) vs Female (body/tip)."""
    if block_type in ("h1", "h2", "h3", "h4"):
        return "heading", "male_host"
    if callout_kind in ("WARNING", "IMPORTANT", "CAUTION", "DANGER"):
        return "callout_warning", "male_host"
    if callout_kind in ("TIP", "NOTE", "INFO", "DETAILS"):
        return "callout_tip", "female_narrator"
    if after_summary_heading:
        return "summary", "male_host"
    if block_type == "table":
        return "table", "female_narrator"
    return "body", "female_narrator"


def parse_markdown_file(md_path: Path) -> tuple[str, str, list[ArticleBlock]]:
    """Parse Markdown file into ordered prose ArticleBlocks matching VitePress DOM rules."""
    raw_content = md_path.read_text(encoding="utf-8", errors="ignore")
    content_hash = "sha256:" + hashlib.sha256(raw_content.encode("utf-8")).hexdigest()[:16]
    fm_title, body = strip_frontmatter(raw_content)

    # Track container lines while passing clean CommonMark/GFM to markdown-it-py
    annotated_lines = _strip_vitepress_containers(body)
    clean_body = "\n".join(line for _, line in annotated_lines)

    md = MarkdownIt("gfm-like", {"linkify": False})
    tokens = md.parse(clean_body)

    blocks: list[ArticleBlock] = []
    article_title = fm_title or md_path.stem
    current_h2: Optional[str] = None
    current_h3: Optional[str] = None
    after_summary_heading = False
    in_toc_section = False
    list_stack: list[str] = []
    blockquote_depth = 0
    active_bq_callout: Optional[str] = None
    idx = 0
    t_i = 0

    while t_i < len(tokens):
        tok = tokens[t_i]

        if tok.type in ("fence", "code_block", "html_block"):
            t_i += 1
            continue

        if tok.type in ("bullet_list_open", "ordered_list_open"):
            list_stack.append(tok.type)
            t_i += 1
            continue
        if tok.type in ("bullet_list_close", "ordered_list_close"):
            if list_stack:
                list_stack.pop()
            t_i += 1
            continue

        if tok.type == "blockquote_open":
            blockquote_depth += 1
            t_i += 1
            continue
        if tok.type == "blockquote_close":
            blockquote_depth = max(0, blockquote_depth - 1)
            if blockquote_depth == 0:
                active_bq_callout = None
            t_i += 1
            continue

        if tok.type == "heading_open":
            level = int(tok.tag[1]) if tok.tag.startswith("h") else 2
            text, end_i = _extract_inline_text(tokens, t_i, "heading_close")
            t_i = end_i + 1
            if not text or level > 4:
                continue
            if level == 1 and not fm_title:
                article_title = text
            slug = slugify_heading(text)
            heading_core = re.sub(r"^[^\wÀ-ỹ]+", "", strip_decorative_symbols(text), flags=re.UNICODE).strip()
            if level == 1:
                in_toc_section = False
            elif level == 2:
                current_h2 = slug
                current_h3 = None
                in_toc_section = bool(RE_TOC_HEADING.match(heading_core))
            elif level == 3:
                current_h3 = slug
            after_summary_heading = bool(RE_SUMMARY_KEYWORDS.match(re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", text)))
            idx += 1
            role, speaker = _assign_role_and_speaker(tok.tag, text, None, False)
            blocks.append(
                ArticleBlock(
                    block_id=f"b-{idx:04d}-{fnv1a_hex6(text)}",
                    block_type=tok.tag,
                    role=role,
                    speaker=speaker,
                    raw_text=text,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    estimated_words=len(text.split()),
                )
            )
            continue

        if tok.type == "paragraph_open":
            text, end_i = _extract_inline_text(tokens, t_i, "paragraph_close")
            t_i = end_i + 1
            if not text:
                continue
            hash_source = text
            callout_kind: Optional[str] = active_bq_callout
            m_call = RE_CALLOUT_PREFIX.match(text)
            if m_call:
                callout_kind = m_call.group(1).upper()
                if blockquote_depth > 0:
                    active_bq_callout = callout_kind
                prefix_label = {
                    "WARNING": "Cảnh báo.",
                    "IMPORTANT": "Lưu ý quan trọng.",
                    "CAUTION": "Cẩn trọng.",
                    "TIP": "Mẹo hữu ích.",
                    "NOTE": "Ghi chú.",
                }.get(callout_kind, "")
                rest = text[m_call.end() :].strip()
                hash_source = rest
                text = f"{prefix_label} {rest}".strip() if prefix_label else rest
            if not text:
                continue

            # Ignore pure LaTeX / symbol-only lines without prose words
            if not re.search(r"[a-zA-ZÀ-ỹ]{2,}", text):
                continue

            idx += 1
            b_type = "callout" if callout_kind else "p"
            is_toc_item = in_toc_section and bool(list_stack) and not callout_kind
            if is_toc_item:
                toc_depth = 1 if (len(list_stack) >= 2 or RE_TOC_SUBNUMBER.match(text)) else 0
                role: BlockRole = "body"
                speaker: SpeakerRole = "female_narrator"
            else:
                toc_depth = None
                role, speaker = _assign_role_and_speaker(b_type, text, callout_kind, after_summary_heading)
            after_summary_heading = False
            blocks.append(
                ArticleBlock(
                    block_id=f"b-{idx:04d}-{fnv1a_hex6(hash_source)}",
                    block_type=b_type,
                    role=role,
                    speaker=speaker,
                    raw_text=text,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    callout_kind=callout_kind,
                    estimated_words=len(text.split()),
                    is_toc=is_toc_item,
                    toc_depth=toc_depth,
                )
            )
            continue

        if tok.type == "table_open":
            header_cols: list[str] = []
            row_count = 0
            j = t_i + 1
            in_thead = False
            while j < len(tokens) and tokens[j].type != "table_close":
                tt = tokens[j]
                if tt.type == "thead_open":
                    in_thead = True
                elif tt.type == "thead_close":
                    in_thead = False
                elif tt.type == "tr_open" and not in_thead:
                    row_count += 1
                elif tt.type == "inline" and in_thead and tt.content:
                    header_cols.append(normalize_block_text(tt.content))
                j += 1
            t_i = j + 1
            cols_desc = ", ".join(c for c in header_cols[:4] if c)
            summary_txt = (
                f"Bảng so sánh gồm {row_count} dòng về {cols_desc}."
                if cols_desc
                else f"Bảng dữ liệu gồm {row_count} dòng."
            )
            idx += 1
            role, speaker = _assign_role_and_speaker("table", summary_txt, None, False)
            blocks.append(
                ArticleBlock(
                    block_id=f"b-{idx:04d}-{fnv1a_hex6(summary_txt)}",
                    block_type="table",
                    role=role,
                    speaker=speaker,
                    raw_text=summary_txt,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    estimated_words=len(summary_txt.split()),
                )
            )
            continue

        t_i += 1

    return article_title, content_hash, blocks


def is_toc_heading_text(text: str) -> bool:
    """Return True when a heading title represents a Table of Contents section."""
    heading_core = re.sub(r"^[^\wÀ-ỹ]+", "", strip_decorative_symbols(text), flags=re.UNICODE).strip()
    return bool(RE_TOC_HEADING.match(heading_core))


def extract_article_outline(blocks: list[ArticleBlock]) -> tuple[int, list[str], bool]:
    """Return `(section_count, clean_section_titles, has_toc_section)` excluding Mục Lục."""
    has_toc = any(b.is_toc or (b.block_type == "h2" and is_toc_heading_text(b.raw_text)) for b in blocks)
    h2_titles = [
        strip_decorative_symbols(b.raw_text)
        for b in blocks
        if b.block_type == "h2" and not is_toc_heading_text(b.raw_text)
    ]
    if not h2_titles:
        h2_titles = [
            strip_decorative_symbols(b.raw_text)
            for b in blocks
            if b.block_type == "h3" and not is_toc_heading_text(b.raw_text)
        ]
    h2_titles = [t for t in h2_titles if t]
    return len(h2_titles), h2_titles, has_toc


def split_blocks_into_parts(
    article_title: str,
    blocks: list[ArticleBlock],
    max_part_minutes: float = MAX_PART_MINUTES,
) -> list[PartPlan]:
    """Split article blocks cleanly at H2 (or H3 fallback) boundaries so each part <= max_part_minutes."""
    if not blocks:
        return [PartPlan(part_index=0, title=article_title, start_h2_slug=None, end_h2_slug=None, estimated_minutes=0.0)]

    total_words = sum(b.estimated_words for b in blocks)
    total_mins = total_words / WORDS_PER_MINUTE
    if total_mins <= max_part_minutes:
        return [
            PartPlan(
                part_index=0,
                title=article_title,
                start_h2_slug=blocks[0].h2_slug,
                end_h2_slug=blocks[-1].h2_slug,
                estimated_minutes=round(total_mins, 2),
                blocks=blocks,
            )
        ]

    # Group blocks by H2 section first
    sections: list[list[ArticleBlock]] = []
    cur: list[ArticleBlock] = []
    for b in blocks:
        if b.block_type == "h2" and cur:
            sections.append(cur)
            cur = [b]
        else:
            cur.append(b)
    if cur:
        sections.append(cur)

    # Sub-split oversized single H2 sections at H3 boundaries (or paragraphs if needed)
    atomic_groups: list[list[ArticleBlock]] = []
    for sec in sections:
        sec_mins = sum(b.estimated_words for b in sec) / WORDS_PER_MINUTE
        if sec_mins <= max_part_minutes:
            atomic_groups.append(sec)
            continue
        sub: list[ArticleBlock] = []
        sub_words = 0
        for b in sec:
            b_mins = b.estimated_words / WORDS_PER_MINUTE
            can_split_h3 = b.block_type == "h3" and sub and (sub_words / WORDS_PER_MINUTE) >= 5.0
            must_split_para = (sub_words + b.estimated_words) / WORDS_PER_MINUTE > max_part_minutes and sub
            if can_split_h3 or must_split_para:
                atomic_groups.append(sub)
                sub = [b]
                sub_words = b.estimated_words
            else:
                sub.append(b)
                sub_words += b.estimated_words
        if sub:
            atomic_groups.append(sub)

    parts: list[PartPlan] = []
    buf: list[ArticleBlock] = []
    buf_words = 0
    for grp in atomic_groups:
        grp_words = sum(b.estimated_words for b in grp)
        if buf and (buf_words + grp_words) / WORDS_PER_MINUTE > max_part_minutes:
            parts.append(_build_part_plan(len(parts), article_title, buf, buf_words))
            buf = list(grp)
            buf_words = grp_words
        else:
            buf.extend(grp)
            buf_words += grp_words
    if buf:
        parts.append(_build_part_plan(len(parts), article_title, buf, buf_words))

    return parts


def _build_part_plan(idx: int, article_title: str, blocks: list[ArticleBlock], total_words: int) -> PartPlan:
    first_heading = next((b.raw_text for b in blocks if b.block_type in ("h2", "h3")), None)
    part_title = f"Phần {idx + 1}: {first_heading}" if first_heading else f"Phần {idx + 1}: {article_title}"
    return PartPlan(
        part_index=idx,
        title=part_title,
        start_h2_slug=next((b.h2_slug for b in blocks if b.h2_slug), None),
        end_h2_slug=next((b.h2_slug for b in reversed(blocks) if b.h2_slug), None),
        estimated_minutes=round(total_words / WORDS_PER_MINUTE, 2),
        blocks=blocks,
    )
