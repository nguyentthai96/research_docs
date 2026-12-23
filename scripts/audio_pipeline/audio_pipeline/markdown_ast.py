"""Markdown AST extraction, Dual-ID hashing (b-NNNN / r-NNNN), Post-AST hygiene, and <=28.0m splitting.

Block extraction and ID assignment here mirror `.vitepress/plugins/tts-block-ids.ts`
so `timestamps.json` cues map 1:1 to rendered `[data-tts-block]` DOM nodes across 81/81 articles.
"""

from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from pathlib import Path
from typing import Optional

from markdown_it import MarkdownIt
from mdit_py_plugins.container import container_plugin

from .models import ArticleBlock, BlockRole, PartPlan, SpeakerRole
from .sanitizer import strip_decorative_symbols

PROSE_WPM = 145.0
RICH_WPM = 135.0
WORDS_PER_MINUTE = PROSE_WPM
PART0_INTRO_OVERHEAD_MINUTES = 0.75
MAX_PART_MINUTES = 28.0  # Headroom under 1,800,000 ms hard cap

RE_FRONTMATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.DOTALL)
RE_CALLOUT_PREFIX = re.compile(r"^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER|INFO|DETAILS)\]\s*", re.IGNORECASE)
RE_SUMMARY_KEYWORDS = re.compile(
    r"^(tóm tắt|abstract|tổng quan|overview|phạm vi|kết luận|executive summary|key takeaways)\b",
    re.IGNORECASE,
)
RE_TOC_HEADING = re.compile(r"^(?:mục\s+lục|table\s+of\s+contents)\b", re.IGNORECASE)
RE_TOC_SUBNUMBER = re.compile(r"^\d+\.\d+(?:\.\d+)*\b")
RE_URL = re.compile(r"https?://\S+")
RE_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
RE_INLINE_CODE = re.compile(r"`([^`]+)`")
RE_ORPHAN_HTML_TAG = re.compile(r"^\s*(?:<!--[\s\S]*-->|</?[a-zA-Z0-9]+\b[^>]*\/?>)\s*$")
RE_DIV_TIP_OPEN = re.compile(r'<div\b[^>]*class=["\'][^"\']*\b(?:tip|custom-block)\b[^"\']*["\'][^>]*>', re.IGNORECASE)
RE_DIV_CLOSE = re.compile(r"^\s*</div>\s*$", re.IGNORECASE)
RE_CURLY_ATTR_INLINE = re.compile(r"^\s*(?:<[a-zA-Z]+>\s*)?\{[a-zA-Z0-9_-]+\}(?:\s*</[a-zA-Z]+>)?\s*$")
RE_CURLY_TRAILING_ATTR = re.compile(r"\{[^{}]+\}\s*$")
RE_LETTERS = re.compile(r"[a-zA-ZÀ-ỹ]{2,}")

# Safe currency token guard (avoids breaking `$25-60`, `~$20`, `$0 — $5`, `$4/1M ... $0.05` on math_inline)
_CURRENCY_SENTINEL = "\uE000"
_RE_CURRENCY_TOKEN = re.compile(
    r"(?<![\\$])\$(?=\s*\d+(?:[.,]\d+)?(?:\s*(?:[-–—/]|to|per)\s*\$?\d|\s*(?:k|K|m|M|b|B|%|/|USD|VND|triệu|tỷ)?(?:\s|$|[.,;!?)])))"
)

# Post-AST Hygiene patterns (applied ONLY to raw_text_for_tts / trailing_prose, never hash_source)
RE_LATEXML_SRE = re.compile(
    r"\b(?:italic|bold|bold_italic|caligraphic|blackboard|script|sans_serif|fraktur)_[A-Za-z0-9α-ωΑ-Ω]+\b|"
    r"\b(?:start|end)_POST(?:SUB|SUPER)SCRIPT\b",
)
RE_TRIPLE_NUM_STUTTER = re.compile(r"^\s*(\d{1,2})\s+\1\s+\1\b")
RE_SUP_EXP = re.compile(r"(\d+)\s*<sup>\s*([^<]{1,12})\s*</sup>", re.IGNORECASE)
RE_HTML_TAGS_SIMPLE = re.compile(r"</?(?:sup|sub|span|small|kbd|mark)\b[^>]*>", re.IGNORECASE)
RE_STRUCTURAL_BRACKET_REF = re.compile(
    r"\b(Table|Tables|Figure|Figures|Fig\.|Eq\.|Eqs\.|Theorem|Lemma|Section|Algorithm|Listing|Listings)\s*\[(\d+)\]",
    re.IGNORECASE,
)
RE_STANDALONE_BRACKET_CITE = re.compile(r"\s*\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]")
RE_TABS_OPEN = re.compile(r"^\s*:::\s*tabs\b.*$", re.MULTILINE)
RE_TABS_CLOSE = re.compile(r"^\s*:::\s*$", re.MULTILINE)
RE_TABS_ITEM = re.compile(r"^\s*==\s+(.+?)\s*$", re.MULTILINE)
RE_PROSE_UPPER_VAR = re.compile(r"\[([A-ZÀ-Ỹ][A-ZÀ-Ỹ_0-9]{2,})\]")
RE_TRAILING_TABLE_CAPTION = re.compile(r"(?:\s+(?:Table|Bảng)\s+\d+(?:\.\d+)*\s*[:.]?\s*)$", re.IGNORECASE)
RE_SENTENCE_END = re.compile(r"[.!?…]\s*$")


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


def _protect_currency_for_ast(body: str) -> str:
    """Guard standalone currency `$` amounts pre-AST without touching `$$` math blocks."""
    out_lines: list[str] = []
    in_fence = False
    for line in body.splitlines(keepends=True):
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence or "$$" in line:
            out_lines.append(line)
            continue
        # Only shield '$' lines lacking LaTeX math commands/operators so $x + y$, $a_b$ remain math_inline
        if "$" in line and not re.search(r"\\(?:frac|sum|int|alpha|beta|gamma|mathbf|bm|mathbb|[A-Za-z]+)|[_^{}]", line):
            line = _RE_CURRENCY_TOKEN.sub(_CURRENCY_SENTINEL, line)
        out_lines.append(line)
    return "".join(out_lines)


def _restore_currency(text: str) -> str:
    return text.replace(_CURRENCY_SENTINEL, "$")


def _is_valid_mathjax_delim(src: str, pos: int, max_pos: int) -> tuple[bool, bool]:
    can_open = True
    can_close = True
    prev_ch = src[pos - 1] if pos > 0 else ""
    next_ch = src[pos + 1] if pos + 1 < max_pos else ""
    if prev_ch in (" ", "\t") or ("0" <= next_ch <= "9"):
        can_close = False
    if next_ch in (" ", "\t"):
        can_open = False
    return can_open, can_close


def _mathjax3_inline(state, silent: bool) -> bool:
    """Python equivalent of markdown-it-mathjax3 math_inline tokenizer."""
    if state.src[state.pos] != "$":
        return False
    can_open, _ = _is_valid_mathjax_delim(state.src, state.pos, state.posMax)
    if not can_open:
        if not silent:
            state.pending += "$"
        state.pos += 1
        return True
    start = state.pos + 1
    match = start
    src = state.src
    while True:
        idx = src.find("$", match, state.posMax)
        if idx == -1:
            if not silent:
                state.pending += "$"
            state.pos = start
            return True
        pos = idx - 1
        while pos >= start and src[pos] == "\\":
            pos -= 1
        if (idx - pos) % 2 == 1:
            match = idx
            break
        match = idx + 1
    if match - start == 0:
        if not silent:
            state.pending += "$$"
        state.pos = start + 1
        return True
    _, can_close = _is_valid_mathjax_delim(src, match, state.posMax)
    if not can_close:
        if not silent:
            state.pending += "$"
        state.pos = start
        return True
    if not silent:
        tok = state.push("math_inline", "math", 0)
        tok.markup = "$"
        tok.content = src[start:match]
    state.pos = match + 1
    return True


def _mathjax3_block(state, start: int, end: int, silent: bool) -> bool:
    """Python equivalent of markdown-it-mathjax3 math_block tokenizer."""
    pos = state.bMarks[start] + state.tShift[start]
    max_pos = state.eMarks[start]
    if pos + 2 > max_pos or state.src[pos : pos + 2] != "$$":
        return False
    pos += 2
    first_line = state.src[pos:max_pos]
    if silent:
        return True
    found = False
    last_line = ""
    if first_line.strip().endswith("$$"):
        first_line = first_line.strip()[:-2]
        found = True
    nxt = start
    while not found:
        nxt += 1
        if nxt >= end:
            break
        p = state.bMarks[nxt] + state.tShift[nxt]
        m = state.eMarks[nxt]
        if p < m and state.tShift[nxt] < state.blkIndent:
            break
        line_str = state.src[p:m]
        if line_str.strip().endswith("$$"):
            last_pos = state.src.rfind("$$", 0, m)
            last_line = state.src[p:last_pos]
            found = True
    state.line = nxt + 1
    tok = state.push("math_block", "math", 0)
    tok.block = True
    middle = state.getLines(start + 1, nxt, state.tShift[start], True) if nxt > start + 1 else ""
    tok.content = (first_line + "\n" if first_line.strip() else "") + middle + (last_line if last_line.strip() else "")
    tok.map = [start, state.line]
    tok.markup = "$$"
    return True


def apply_post_ast_hygiene(text: str, *, is_prose_b_block: bool = True, inject_tip_prefix: bool = False) -> str:
    """Normalize TTS-only prose/trailing text without ever altering hash_source."""
    out = _restore_currency(text)
    out = RE_TABS_OPEN.sub("", out)
    out = RE_TABS_CLOSE.sub("", out)
    out = RE_TABS_ITEM.sub(r". Lộ trình tiếp theo: \1. ", out)
    out = RE_SUP_EXP.sub(r"\1 mũ \2", out)
    out = RE_HTML_TAGS_SIMPLE.sub("", out)
    out = html.unescape(out)
    out = RE_LATEXML_SRE.sub(" ", out)
    out = RE_TRIPLE_NUM_STUTTER.sub(r"\1", out)
    out = RE_STRUCTURAL_BRACKET_REF.sub(r"\1 \2", out)
    out = RE_STANDALONE_BRACKET_CITE.sub("", out)
    if is_prose_b_block:
        def _expand_var(m: re.Match[str]) -> str:
            inner = re.sub(r"[_]+", " ", m.group(1)).strip().lower()
            return f"mục điền {inner}"

        out = RE_PROSE_UPPER_VAR.sub(_expand_var, out)
    if inject_tip_prefix and not out.lower().startswith("mẹo hữu ích"):
        out = f"Mẹo hữu ích. {out}".strip()
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def _extract_inline_text(tokens: list, start_idx: int, close_type: str) -> tuple[str, str, str, bool, int]:
    """Return `(hash_text, full_text_with_math, raw_inline_content, is_image_only, close_idx)`."""
    hash_parts: list[str] = []
    full_parts: list[str] = []
    raw_inline = ""
    has_image = False
    i = start_idx + 1
    while i < len(tokens):
        tok = tokens[i]
        if tok.type == close_type:
            break
        if tok.type == "inline":
            raw_inline = tok.content or ""
            if tok.children:
                last_text_idx = max(
                    (idx_c for idx_c, c in enumerate(tok.children) if c.type == "text"),
                    default=-1,
                )
                for idx_c, child in enumerate(tok.children):
                    if child.type == "text":
                        txt_c = child.content
                        if idx_c == last_text_idx:
                            txt_c = RE_CURLY_TRAILING_ATTR.sub("", txt_c)
                        hash_parts.append(txt_c)
                        full_parts.append(txt_c)
                    elif child.type == "code_inline":
                        hash_parts.append(child.content)
                        full_parts.append(child.content)
                    elif child.type == "math_inline":
                        # VitePress tts-block-ids omits math_inline from hash_source, while TTS preserves math
                        full_parts.append(f"${child.content}$")
                    elif child.type == "image":
                        has_image = True
                    elif child.type in ("softbreak", "hardbreak"):
                        hash_parts.append(" ")
                        full_parts.append(" ")
            else:
                hash_parts.append(tok.content)
                full_parts.append(tok.content)
        i += 1

    raw_restored = _restore_currency(raw_inline)
    if "start_POSTSUBSCRIPT" in raw_restored or "start_POSTSUPERSCRIPT" in raw_restored:
        hash_str = normalize_block_text(raw_restored)
    else:
        hash_str = _restore_currency(normalize_block_text(" ".join(hash_parts)))
    full_str = _restore_currency(normalize_block_text(" ".join(full_parts)))
    image_only = has_image and not RE_LETTERS.search(hash_str)
    return hash_str, full_str, raw_restored, image_only, i


def _assign_role_and_speaker(
    block_type: str,
    text: str,
    callout_kind: Optional[str],
    after_summary_heading: bool,
) -> tuple[BlockRole, SpeakerRole]:
    """Assign Hybrid A+C default structural speaker role."""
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


def _split_md_pipe_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _sentence_distilled_context(blocks: list[ArticleBlock], idx: int, window_back: int = 2, window_fwd: int = 2) -> str:
    """Distill nearby numeric / table / figure sentences (<= 450 chars) for grounded L4 insights."""
    selected: list[str] = []
    start = max(0, idx - window_back)
    end = min(len(blocks), idx + window_fwd + 1)
    for j in range(start, end):
        if j == idx:
            continue
        cand = blocks[j]
        if cand.is_rich or cand.block_type == "table":
            continue
        src = (cand.raw_text_for_tts or cand.raw_text or "").strip()
        for sent in re.split(r"(?<=[.!?])\s+", src):
            if re.search(r"(?:\d+(?:\.\d+)?%?|Table|Figure|Fig\.|Eq\.|nhiều hơn|gấp|tốt nhất|cao nhất|thấp nhất)", sent, re.I):
                if sum(len(s) for s in selected) + len(sent) <= 450:
                    selected.append(sent.strip())
    return " ".join(selected)


def parse_markdown_file(md_path: Path) -> tuple[str, str, list[ArticleBlock]]:
    """Parse Markdown into synchronized prose (b-NNNN) + pre-skip rich (r-NNNN) ArticleBlocks."""
    raw_bytes = md_path.read_bytes()
    content_hash = "sha256:" + hashlib.sha256(raw_bytes).hexdigest()[:16]
    raw_content = raw_bytes.decode("utf-8", errors="ignore").replace("\x00", "")
    fm_title, body = strip_frontmatter(raw_content)

    shielded_body = _protect_currency_for_ast(body)
    body_lines = shielded_body.splitlines()

    md = MarkdownIt("gfm-like", {"linkify": False})
    md.inline.ruler.after("escape", "math_inline", _mathjax3_inline)
    md.block.ruler.after("blockquote", "math_block", _mathjax3_block, {"alt": ["paragraph", "reference", "blockquote", "list"]})
    for kind in ("note", "tip", "info", "warning", "danger", "details", "caution"):
        container_plugin(md, kind)
    tokens = md.parse(shielded_body)

    blocks: list[ArticleBlock] = []
    article_title = fm_title or md_path.stem
    current_h2: Optional[str] = None
    current_h3: Optional[str] = None
    current_heading_text: Optional[str] = None
    after_summary_heading = False
    in_toc_section = False
    list_stack: list[str] = []
    container_stack: list[str] = []
    blockquote_depth = 0
    active_bq_callout: Optional[str] = None
    orphan_div_tip_pending = False
    idx = 0
    r_idx = 0
    t_i = 0

    while t_i < len(tokens):
        tok = tokens[t_i]

        if tok.type.startswith("container_") and tok.type.endswith("_open"):
            c_kind = tok.type[len("container_") : -len("_open")].upper()
            container_stack.append(c_kind)
            # Check custom container title matching `.custom-block-title`
            raw_info = (tok.info or "").strip()
            parts_info = raw_info.split(None, 1)
            if len(parts_info) == 2 and parts_info[1].strip():
                title_txt = normalize_block_text(parts_info[1].strip())
                if title_txt:
                    r_idx += 1
                    blocks.append(
                        ArticleBlock(
                            block_id=f"r-{r_idx:04d}-{fnv1a_hex6(title_txt)}",
                            block_type="custom_block_title",
                            role="rich_verbatim",
                            speaker="female_narrator",
                            raw_text=title_txt,
                            h2_slug=current_h2,
                            h3_slug=current_h3,
                            callout_kind=c_kind,
                            estimated_words=len(title_txt.split()),
                            is_rich=True,
                            raw_text_for_tts=apply_post_ast_hygiene(title_txt, is_prose_b_block=False),
                            raw_source=title_txt,
                            preceding_heading=current_heading_text,
                        )
                    )
            t_i += 1
            continue

        if tok.type.startswith("container_") and tok.type.endswith("_close"):
            if container_stack:
                container_stack.pop()
            t_i += 1
            continue

        if tok.type in ("fence", "code_block", "math_block"):
            raw_block_content = _restore_currency(tok.content or "")
            r_idx += 1
            btype = tok.type
            lang = (tok.info or "").strip().split()[0] if (tok.type == "fence" and tok.info) else ""
            blocks.append(
                ArticleBlock(
                    block_id=f"r-{r_idx:04d}-{fnv1a_hex6(raw_block_content)}",
                    block_type=btype,
                    role="math" if btype == "math_block" else "rich_summary",
                    speaker="male_host" if btype == "math_block" else "female_narrator",
                    raw_text=raw_block_content,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    estimated_words=max(5, len(raw_block_content.split())),
                    is_rich=True,
                    rich_category="math" if btype == "math_block" else lang,
                    raw_text_for_tts=raw_block_content,
                    raw_source=raw_block_content,
                    preceding_heading=current_heading_text,
                )
            )
            t_i += 1
            continue

        if tok.type == "html_block":
            html_raw = _restore_currency(tok.content or "")
            if RE_DIV_TIP_OPEN.search(html_raw) and RE_ORPHAN_HTML_TAG.match(html_raw):
                orphan_div_tip_pending = True
                t_i += 1
                continue
            if RE_DIV_CLOSE.match(html_raw):
                orphan_div_tip_pending = False
                t_i += 1
                continue
            if not RE_ORPHAN_HTML_TAG.match(html_raw):
                r_idx += 1
                blocks.append(
                    ArticleBlock(
                        block_id=f"r-{r_idx:04d}-{fnv1a_hex6(html_raw.strip())}",
                        block_type="html_block",
                        role="rich_structured",
                        speaker="female_narrator",
                        raw_text=html_raw.strip(),
                        h2_slug=current_h2,
                        h3_slug=current_h3,
                        estimated_words=max(5, len(html_raw.split())),
                        is_rich=True,
                        rich_category="html",
                        raw_text_for_tts=html_raw.strip(),
                        raw_source=html_raw.strip(),
                        preceding_heading=current_heading_text,
                    )
                )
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
            hash_text, full_text, _, _, end_i = _extract_inline_text(tokens, t_i, "heading_close")
            t_i = end_i + 1
            if not hash_text:
                continue
            if level > 4:
                r_idx += 1
                clean_h = apply_post_ast_hygiene(full_text, is_prose_b_block=False)
                blocks.append(
                    ArticleBlock(
                        block_id=f"r-{r_idx:04d}-{fnv1a_hex6(hash_text)}",
                        block_type=tok.tag,
                        role="rich_verbatim",
                        speaker="female_narrator",
                        raw_text=full_text,
                        h2_slug=current_h2,
                        h3_slug=current_h3,
                        estimated_words=len(clean_h.split()),
                        is_rich=True,
                        raw_text_for_tts=clean_h,
                        raw_source=full_text,
                        preceding_heading=current_heading_text,
                    )
                )
                continue
            if level == 1 and not fm_title:
                article_title = hash_text
            current_heading_text = hash_text
            slug = slugify_heading(hash_text)
            heading_core = re.sub(r"^[^\wÀ-ỹ]+", "", strip_decorative_symbols(hash_text), flags=re.UNICODE).strip()
            if level == 1:
                in_toc_section = False
            elif level == 2:
                current_h2 = slug
                current_h3 = None
                in_toc_section = bool(RE_TOC_HEADING.match(heading_core))
            elif level == 3:
                current_h3 = slug
            after_summary_heading = bool(RE_SUMMARY_KEYWORDS.match(re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", hash_text)))
            idx += 1
            role, speaker = _assign_role_and_speaker(tok.tag, full_text, None, False)
            clean_tts = apply_post_ast_hygiene(full_text, is_prose_b_block=True)
            blocks.append(
                ArticleBlock(
                    block_id=f"b-{idx:04d}-{fnv1a_hex6(hash_text)}",
                    block_type=tok.tag,
                    role=role,
                    speaker=speaker,
                    raw_text=clean_tts,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    estimated_words=len(clean_tts.split()),
                    raw_text_for_tts=clean_tts,
                    raw_source=hash_text,
                    preceding_heading=current_heading_text,
                )
            )
            continue

        if tok.type == "paragraph_open":
            hash_text, full_text, raw_inline, image_only, end_i = _extract_inline_text(tokens, t_i, "paragraph_close")
            t_i = end_i + 1
            if image_only:
                r_idx += 1
                blocks.append(
                    ArticleBlock(
                        block_id=f"r-{r_idx:04d}-{fnv1a_hex6(raw_inline.strip())}",
                        block_type="image_group",
                        role="image",
                        speaker="female_narrator",
                        raw_text=raw_inline.strip(),
                        h2_slug=current_h2,
                        h3_slug=current_h3,
                        estimated_words=15,
                        is_rich=True,
                        rich_category="image",
                        raw_text_for_tts=raw_inline.strip(),
                        raw_source=raw_inline.strip(),
                        preceding_heading=current_heading_text,
                    )
                )
                continue

            if RE_CURLY_ATTR_INLINE.match(raw_inline):
                continue

            if not hash_text:
                continue

            hash_source = hash_text
            tts_body = full_text
            callout_kind: Optional[str] = container_stack[-1] if container_stack else active_bq_callout
            m_call = RE_CALLOUT_PREFIX.match(hash_text)
            if m_call:
                callout_kind = m_call.group(1).upper()
                if blockquote_depth > 0:
                    active_bq_callout = callout_kind
                prefix_label = {
                    "WARNING": "Cảnh báo.",
                    "IMPORTANT": "Lưu ý quan trọng.",
                    "CAUTION": "Cẩn trọng.",
                    "DANGER": "Nguy hiểm.",
                    "INFO": "Thông tin.",
                    "DETAILS": "Chi tiết.",
                    "TIP": "Mẹo hữu ích.",
                    "NOTE": "Ghi chú.",
                }.get(callout_kind, "")
                rest_hash = hash_text[m_call.end() :].strip()
                if not rest_hash:
                    continue
                hash_source = rest_hash
                m_call_full = RE_CALLOUT_PREFIX.match(full_text)
                rest_full = full_text[m_call_full.end() :].strip() if m_call_full else rest_hash
                tts_body = f"{prefix_label} {rest_full}".strip() if prefix_label else rest_full
            if not tts_body:
                continue

            if not RE_LETTERS.search(hash_source):
                continue

            idx += 1
            b_type = "callout" if callout_kind else "p"
            is_toc_item = in_toc_section and bool(list_stack) and not callout_kind
            if is_toc_item:
                toc_depth = 1 if (len(list_stack) >= 2 or RE_TOC_SUBNUMBER.match(tts_body)) else 0
                role: BlockRole = "body"
                speaker: SpeakerRole = "female_narrator"
            else:
                toc_depth = None
                role, speaker = _assign_role_and_speaker(b_type, tts_body, callout_kind, after_summary_heading)
            after_summary_heading = False
            inject_tip = orphan_div_tip_pending
            orphan_div_tip_pending = False
            clean_tts = apply_post_ast_hygiene(tts_body, is_prose_b_block=True, inject_tip_prefix=inject_tip)
            blocks.append(
                ArticleBlock(
                    block_id=f"b-{idx:04d}-{fnv1a_hex6(hash_source)}",
                    block_type=b_type,
                    role=role,
                    speaker=speaker,
                    raw_text=clean_tts,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    callout_kind=callout_kind,
                    estimated_words=len(clean_tts.split()),
                    is_toc=is_toc_item,
                    toc_depth=toc_depth,
                    raw_text_for_tts=clean_tts,
                    raw_source=hash_source,
                    preceding_heading=current_heading_text,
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
                    header_cols.append(_restore_currency(normalize_block_text(tt.content)))
                j += 1
            cols_desc = ", ".join(c for c in header_cols[:4] if c)
            summary_txt = (
                f"Bảng so sánh gồm {row_count} dòng về {cols_desc}."
                if cols_desc
                else f"Bảng dữ liệu gồm {row_count} dòng."
            )
            idx += 1
            role, speaker = _assign_role_and_speaker("table", summary_txt, None, False)

            # Post-ID GFM column repair using raw token map when body_pipe_cols > header_pipe_cols (papers/06)
            raw_table_md: Optional[str] = None
            if tok.map and len(tok.map) == 2:
                raw_slice = [_restore_currency(ln) for ln in body_lines[tok.map[0] : tok.map[1]]]
                if len(raw_slice) >= 3:
                    hdr_cols_pipe = len(_split_md_pipe_row(raw_slice[0]))
                    max_body_pipe = max(
                        (len(_split_md_pipe_row(ln)) for ln in raw_slice[2:] if "|" in ln),
                        default=hdr_cols_pipe,
                    )
                    if max_body_pipe > hdr_cols_pipe:
                        raw_table_md = "\n".join(raw_slice)
                if raw_table_md is None:
                    raw_table_md = "\n".join(raw_slice)

            # Check S1+ Mid-Sentence Table Guard against preceding block
            mid_sent = False
            if blocks:
                prev_b = blocks[-1]
                prev_cleaned = RE_TRAILING_TABLE_CAPTION.sub("", prev_b.raw_text_for_tts or prev_b.raw_text or "").strip()
                if prev_cleaned and not RE_SENTENCE_END.search(prev_cleaned):
                    mid_sent = True

            blocks.append(
                ArticleBlock(
                    block_id=f"b-{idx:04d}-{fnv1a_hex6(summary_txt)}",
                    block_type="table",
                    role=role,
                    speaker=speaker,
                    raw_text=summary_txt,
                    h2_slug=current_h2,
                    h3_slug=current_h3,
                    estimated_words=max(10, len(summary_txt.split())),
                    is_rich=True,
                    rich_category="table",
                    raw_text_for_tts=summary_txt,
                    raw_source=raw_table_md or summary_txt,
                    repaired_table_markdown=raw_table_md,
                    preceding_heading=current_heading_text,
                    mid_sentence_continuation=mid_sent,
                )
            )
            t_i = j + 1
            continue

        t_i += 1

    # Second pass: populate distilled surrounding_context for rich/table blocks
    for i, blk in enumerate(blocks):
        if blk.is_rich or blk.block_type == "table":
            blk.surrounding_context = _sentence_distilled_context(blocks, i)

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


def stripped_word_count(text: str) -> int:
    """Count spoken words after stripping `<en>...</en>` markup tags."""
    clean = re.sub(r"</?en>", " ", text, flags=re.IGNORECASE)
    return len(clean.split())


def estimate_block_minutes(block: ArticleBlock, extra_pause_ms: float = 550.0) -> float:
    """Estimate spoken + pause duration in minutes at calibrated 135/145 WPM."""
    wpm = RICH_WPM if (block.is_rich or block.block_type == "table") else PROSE_WPM
    if block.is_toc:
        wpm = PROSE_WPM * 1.20
    return (max(0, block.estimated_words) / wpm) + (extra_pause_ms / 60_000.0)


def split_blocks_into_parts(
    article_title: str,
    blocks: list[ArticleBlock],
    max_part_minutes: float = MAX_PART_MINUTES,
) -> list[PartPlan]:
    """Split article blocks cleanly at H2 (or H3 fallback) boundaries so each part <= max_part_minutes."""
    if not blocks:
        return [PartPlan(part_index=0, title=article_title, start_h2_slug=None, end_h2_slug=None, estimated_minutes=0.0)]

    total_mins = PART0_INTRO_OVERHEAD_MINUTES + sum(estimate_block_minutes(b) for b in blocks)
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

    atomic_groups: list[list[ArticleBlock]] = []
    for sec in sections:
        sec_mins = sum(estimate_block_minutes(b) for b in sec)
        if sec_mins <= max_part_minutes - 0.75:
            atomic_groups.append(sec)
            continue
        sub: list[ArticleBlock] = []
        sub_mins = 0.0
        for b in sec:
            bm = estimate_block_minutes(b)
            can_split_h3 = b.block_type == "h3" and sub and sub_mins >= 5.0
            must_split_para = (sub_mins + bm) > (max_part_minutes - 0.75) and sub
            if can_split_h3 or must_split_para:
                atomic_groups.append(sub)
                sub = [b]
                sub_mins = bm
            else:
                sub.append(b)
                sub_mins += bm
        if sub:
            atomic_groups.append(sub)

    parts: list[PartPlan] = []
    buf: list[ArticleBlock] = []
    buf_mins = PART0_INTRO_OVERHEAD_MINUTES
    for grp in atomic_groups:
        grp_mins = sum(estimate_block_minutes(b) for b in grp)
        if buf and (buf_mins + grp_mins) > max_part_minutes:
            parts.append(_build_part_plan(len(parts), article_title, buf, buf_mins))
            buf = list(grp)
            buf_mins = grp_mins
        else:
            buf.extend(grp)
            buf_mins += grp_mins
    if buf:
        parts.append(_build_part_plan(len(parts), article_title, buf, buf_mins))

    return parts


def _build_part_plan(idx: int, article_title: str, blocks: list[ArticleBlock], est_minutes: float) -> PartPlan:
    first_heading = next((b.raw_text for b in blocks if b.block_type in ("h2", "h3")), None)
    part_title = f"Phần {idx + 1}: {first_heading}" if first_heading else f"Phần {idx + 1}: {article_title}"
    return PartPlan(
        part_index=idx,
        title=part_title,
        start_h2_slug=next((b.h2_slug for b in blocks if b.h2_slug), None),
        end_h2_slug=next((b.h2_slug for b in reversed(blocks) if b.h2_slug), None),
        estimated_minutes=round(est_minutes, 2),
        blocks=blocks,
    )
