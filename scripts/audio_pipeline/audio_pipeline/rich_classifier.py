"""Deterministic 5-branch rich-content classifier (Rule A..G) and ComplexityScorer (0..100)."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from typing import Any, Optional

from .models import ArticleBlock, RichAction, RichDepthMode

# ReDoS-safe linear patterns
_RE_EXPLICIT_TAG = re.compile(r"<!--\s*tts:(skip|verbatim|summarize|verbalize|contextual)\s*-->", re.IGNORECASE)
_RE_CHECKLIST_LINE = re.compile(r"^\s*(?:[-*+]\s*)?(?:\[\s*[xX ]?\s*\]|[□☐☑✓])\s+", re.MULTILINE)
_RE_BOX_TABLE = re.compile(r"[╦╬╩┬┼┴╠╣]")
_RE_ASCII_BAR = re.compile(r"(?:[█▓▒░▇▅▃]{2,}|(?:\|[^|\n]{1,30}[=#*]{3,}))")
_RE_ASCII_TREE = re.compile(r"(?:├──|└──|│\s{2,})")
_RE_ASCII_SEQ = re.compile(r"(?:─{2,}[>►]|<[─]{2,})")
_RE_ASCII_PROTOCOL = re.compile(r"(?:\b0\s+1\s+2\s+3\b|\+-{3,}\+|\b(?:Bit|Byte|Header|Payload|SDP|TCP|UDP|RTP|Frame)\b)", re.IGNORECASE)
_RE_DECISION_CUES = re.compile(r"(?:\?|\b(?:YES|NO|TRUE|FALSE|IF|ELSE|RECOMMEND|CHỌN|NẾU|THÌ)\b|-->|==>)", re.IGNORECASE)
_RE_CLI_CMD_LINE = re.compile(
    r"^\s*(?:\$\s*)?(?:npm|npx|pnpm|yarn|uv|pip|pip3|python|python3|pytest|node|git|docker|kubectl|curl|wget|"
    r"ffmpeg|cargo|go|make|chmod|mkdir|cd|ls|cp|mv|rm|cat|grep|rg|sed|awk|psql|redis-cli|systemctl|export|"
    r"sudo|hf|openspec|vitepress)\b"
)
_RE_PROMPT_UPPER = re.compile(r"\[[A-ZÀ-Ỹ_0-9]{3,}\]")
_RE_PROMPT_LOWER_PHRASE = re.compile(r"\[[a-z]+[\s_-][a-z\s_-]{2,}\]")
_RE_PROMPT_MIXED_CHOICES = re.compile(r"\[[A-Za-zÀ-Ỹà-ỹ][^\]]{1,80}[\s/_-][^\]]{2,}\](?!\()")
_RE_PROMPT_KEYWORDS = re.compile(
    r"(?:Yêu cầu viết lại|Hãy đóng vai|Vai trò:|Nhiệm vụ:|Định dạng đầu ra:|You[’']re an expert|Please act as|#Text to correct:)",
    re.IGNORECASE,
)
_RE_BADGE_OR_LOGO = re.compile(r"(?:img\.shields\.io|badge\.svg|public/logo\.svg|/logo\.svg)", re.IGNORECASE)
_RE_HTML_COMMENT = re.compile(r"\A\s*<!--[\s\S]*-->\s*\Z")
_RE_CODE_TOKENS = re.compile(r"^\s*(?:def |async def |class |function |export |import |from |const |let |var |SELECT |CREATE TABLE|fn |pub fn |package )", re.MULTILINE)
_RE_MERMAID_CHART_TYPES = re.compile(r"^\s*(?:xychart-beta|xychart|pie|quadrantChart)\b", re.IGNORECASE | re.MULTILINE)

_CLI_FENCE_LANGS = frozenset({"bash", "sh", "shell", "zsh", "powershell", "ps1", "cmd", "console", "terminal"})
_CODE_FENCE_LANGS = frozenset({
    "python", "py", "typescript", "ts", "javascript", "js", "jsx", "tsx",
    "rust", "rs", "go", "golang", "java", "kotlin", "c", "cpp", "csharp", "cs",
    "sql", "json", "yaml", "yml", "toml", "css", "scss", "html", "vue", "xml",
    "graphql", "cypher", "proto", "protobuf", "dockerfile", "ini", "nginx",
})
_TEXTUAL_FENCE_LANGS = frozenset({"", "text", "txt", "markdown", "md", "prompt", "carousel"})


@dataclass(frozen=True)
class ClassificationResult:
    """Deterministic classification output for one non-prose block or table."""

    block_id: str
    action: RichAction
    cue_type: str  # table | chart | diagram | code_summary | script_narrative | script_cli | ascii_diagram | image | math | skip
    subtype: str = ""
    rule_matched: str = "Rule G"
    error_note: Optional[str] = None


@dataclass(frozen=True)
class ComplexityAssessment:
    """0..100 structural complexity score mapping to Adaptive Tier 1..3 narration bounds."""

    score: int
    tier: int  # 1, 2, or 3
    min_words: int
    max_words: int
    sub_cue_count: int
    target_sub_cue_words: int


def _is_valid_python_ast(text: str) -> bool:
    if len(text) > 25_000 or text.count("\n") > 600:
        return False
    try:
        tree = ast.parse(text)
        return any(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Assign))
            for node in tree.body
        )
    except SyntaxError:
        return False


def _cli_line_ratio(text: str) -> float:
    non_empty = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not non_empty:
        return 0.0
    hits = sum(1 for ln in non_empty if _RE_CLI_CMD_LINE.match(ln))
    return hits / len(non_empty)


def _has_prompt_markers(text: str) -> bool:
    if _RE_PROMPT_UPPER.search(text) or _RE_PROMPT_LOWER_PHRASE.search(text) or _RE_PROMPT_KEYWORDS.search(text):
        return True
    # Avoid confusing JSON arrays, numeric citations [12], or isolated code brackets
    for m in _RE_PROMPT_MIXED_CHOICES.finditer(text):
        inner = m.group(0)[1:-1].strip()
        if re.fullmatch(r"[\d,\s-]+", inner):
            continue
        if any(sep in inner for sep in (" ", "/", "—", "_")) and len(inner) >= 5:
            return True
    return False


def classify_rich_block(block: ArticleBlock) -> ClassificationResult:
    """Classify one table or r-NNNN block deterministically into 1 of 5 actions under try/except isolation."""
    try:
        raw = (block.raw_source if block.raw_source is not None else block.raw_text) or ""
        info_lang = (block.rich_category or "").strip().lower()
        btype = block.block_type

        # 0. Pre-check explicit HTML override comments
        m_tag = _RE_EXPLICIT_TAG.search(raw)
        if m_tag:
            verb = m_tag.group(1).lower()
            mapping: dict[str, RichAction] = {
                "skip": "SKIP_OR_COLLAPSE",
                "verbatim": "READ_VERBATIM_CLEAN",
                "summarize": "SUMMARIZE_GIST",
                "verbalize": "VERBALIZE_STRUCTURED",
                "contextual": "CONTEXTUAL_NARRATE",
            }
            act = mapping[verb]
            ctype = "skip" if act == "SKIP_OR_COLLAPSE" else (info_lang or btype)
            return ClassificationResult(block.block_id, act, ctype, subtype="explicit_tag", rule_matched="ExplicitTag")

        # 1. SKIP_OR_COLLAPSE structural guards
        stripped = raw.strip()
        if not stripped or _RE_HTML_COMMENT.match(stripped):
            return ClassificationResult(block.block_id, "SKIP_OR_COLLAPSE", "skip", subtype="empty_or_comment", rule_matched="SKIP")
        if btype == "image_group" and _RE_BADGE_OR_LOGO.search(stripped) and not re.search(r"!\[[^\]\n]{8,}\]", stripped):
            return ClassificationResult(block.block_id, "SKIP_OR_COLLAPSE", "skip", subtype="badge_or_logo", rule_matched="SKIP")
        if btype == "custom_block_title":
            if stripped.upper() in {"NOTE", "TIP", "INFO", "WARNING", "CAUTION", "DANGER", "DETAILS", ""}:
                return ClassificationResult(block.block_id, "SKIP_OR_COLLAPSE", "skip", subtype="generic_title", rule_matched="SKIP")
            return ClassificationResult(block.block_id, "READ_VERBATIM_CLEAN", "script_narrative", subtype="custom_block_title", rule_matched="CustomTitle")
        if btype in ("h5", "h6"):
            return ClassificationResult(block.block_id, "READ_VERBATIM_CLEAN", "script_narrative", subtype=btype, rule_matched="SubHeading")
        if btype == "math_block":
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "math", subtype="display_math", rule_matched="MathBlock")
        if btype == "image_group":
            return ClassificationResult(block.block_id, "CONTEXTUAL_NARRATE", "image", subtype="figure", rule_matched="ImageGroup")
        if btype == "table":
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "table", subtype="gfm_table", rule_matched="Table")
        if btype == "html_block":
            if "<table" in stripped.lower():
                return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "table", subtype="html_table", rule_matched="HtmlTable")
            if "<svg" in stripped.lower() or "<img" in stripped.lower():
                if _RE_BADGE_OR_LOGO.search(stripped):
                    return ClassificationResult(block.block_id, "SKIP_OR_COLLAPSE", "skip", subtype="html_badge", rule_matched="SKIP")
                return ClassificationResult(block.block_id, "CONTEXTUAL_NARRATE", "image", subtype="html_visual", rule_matched="HtmlVisual")
            if _has_prompt_markers(stripped):
                return ClassificationResult(block.block_id, "READ_VERBATIM_CLEAN", "script_narrative", subtype="html_prompt", rule_matched="Rule F")
            return ClassificationResult(block.block_id, "SKIP_OR_COLLAPSE", "skip", subtype="html_wrapper", rule_matched="SKIP")

        # Mermaid / Chart fences take priority before Rule A..G
        if info_lang in ("mermaid", "mmd"):
            if _RE_MERMAID_CHART_TYPES.search(stripped):
                return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "chart", subtype="mermaid_chart", rule_matched="MermaidChart")
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "diagram", subtype="mermaid", rule_matched="Mermaid")
        if info_lang in ("vega", "vega-lite", "chart", "echarts"):
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "chart", subtype=info_lang, rule_matched="ChartFence")

        # Rule A: Boxed checklists -> READ_VERBATIM_CLEAN
        chk_hits = len(_RE_CHECKLIST_LINE.findall(stripped))
        if chk_hits >= 2 or (chk_hits >= 1 and any(ch in stripped for ch in "┌└│═─")):
            return ClassificationResult(block.block_id, "READ_VERBATIM_CLEAN", "script_narrative", subtype="boxed_checklist", rule_matched="Rule A")

        # Rule B: Boxed Unicode tables [╦╬╩┬┼┴] -> VERBALIZE_STRUCTURED
        if len(_RE_BOX_TABLE.findall(stripped)) >= 2:
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "table", subtype="unicode_box_table", rule_matched="Rule B")

        # Rule C: ASCII charts / sequence / protocol / directory_tree vs decision_tree / verdict box
        has_box_chars = bool(re.search(r"[\u2500-\u259F]", stripped))
        if _RE_ASCII_BAR.search(stripped):
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "chart", subtype="chart_ascii", rule_matched="Rule C")
        if _RE_ASCII_PROTOCOL.search(stripped) and (has_box_chars or "+-" in stripped):
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "ascii_diagram", subtype="ascii_protocol", rule_matched="Rule C")
        if _RE_ASCII_SEQ.search(stripped) and ("│" in stripped or "|" in stripped or "-->" in stripped):
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "ascii_diagram", subtype="ascii_sequence", rule_matched="Rule C")
        if _RE_ASCII_TREE.search(stripped):
            if _RE_DECISION_CUES.search(stripped):
                return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "ascii_diagram", subtype="ascii_decision_tree", rule_matched="Rule C")
            return ClassificationResult(block.block_id, "SUMMARIZE_GIST", "ascii_diagram", subtype="ascii_directory_tree", rule_matched="Rule C")
        if has_box_chars and any(c in stripped for c in ("┌", "╔", "═", "║", "▼", "►")):
            if _RE_DECISION_CUES.search(stripped):
                return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "ascii_diagram", subtype="ascii_decision_tree", rule_matched="Rule C")
            return ClassificationResult(block.block_id, "VERBALIZE_STRUCTURED", "ascii_diagram", subtype="ascii_verdict_box", rule_matched="Rule C")

        # Rule D: CLI command blocks (tagged or >=40% command lines)
        if info_lang in _CLI_FENCE_LANGS or _cli_line_ratio(stripped) >= 0.40:
            line_count = len([ln for ln in stripped.splitlines() if ln.strip()])
            action: RichAction = "VERBALIZE_STRUCTURED" if line_count <= 12 else "SUMMARIZE_GIST"
            return ClassificationResult(block.block_id, action, "script_cli", subtype=info_lang or "cli", rule_matched="Rule D")

        # Rule E: Code fences or syntactically valid code BEFORE Rule F narrative prompts unless textual
        if info_lang in _CODE_FENCE_LANGS:
            return ClassificationResult(block.block_id, "SUMMARIZE_GIST", "code_summary", subtype=info_lang, rule_matched="Rule E")

        # Rule F: Narrative prompt templates (checked for textual / unlabeled fences)
        if info_lang in _TEXTUAL_FENCE_LANGS and _has_prompt_markers(stripped):
            return ClassificationResult(block.block_id, "READ_VERBATIM_CLEAN", "script_narrative", subtype="narrative_prompt", rule_matched="Rule F")

        if _is_valid_python_ast(stripped) or _RE_CODE_TOKENS.search(stripped):
            return ClassificationResult(block.block_id, "SUMMARIZE_GIST", "code_summary", subtype=info_lang or "code", rule_matched="Rule E")

        # Rule G: Default fallback for remaining fences / indented code blocks
        line_count = len([ln for ln in stripped.splitlines() if ln.strip()])
        if line_count <= 2 and len(stripped) < 40:
            return ClassificationResult(block.block_id, "SKIP_OR_COLLAPSE", "skip", subtype="trivial_fragment", rule_matched="Rule G")
        return ClassificationResult(block.block_id, "SUMMARIZE_GIST", "code_summary", subtype=info_lang or "block", rule_matched="Rule G")
    except Exception as exc:
        # Fault isolation per block so malformed Markdown/HTML never aborts an article
        return ClassificationResult(
            block_id=block.block_id,
            action="SKIP_OR_COLLAPSE",
            cue_type="skip",
            subtype="classifier_error",
            rule_matched="ErrorFallback",
            error_note=f"{type(exc).__name__}",
        )


def score_complexity(
    classification: ClassificationResult,
    metrics: dict[str, Any],
    *,
    depth_mode: RichDepthMode = "balanced",
) -> ComplexityAssessment:
    """Compute bounded 0..100 complexity score and resolve Tier 1..3 narration targets."""
    if classification.action in ("SKIP_OR_COLLAPSE", "READ_VERBATIM_CLEAN"):
        words = max(10, int(metrics.get("word_count", 40)))
        return ComplexityAssessment(
            score=0 if classification.action == "SKIP_OR_COLLAPSE" else 50,
            tier=1,
            min_words=min(25, words),
            max_words=words if classification.action == "READ_VERBATIM_CLEAN" else 0,
            sub_cue_count=1,
            target_sub_cue_words=min(140, words),
        )

    ctype = classification.cue_type
    subtype = classification.subtype
    score = 35

    if ctype == "table":
        rows = int(metrics.get("rows", 1))
        cols = int(metrics.get("cols", 1))
        span_cells = int(metrics.get("span_cells", 0))
        has_ablation = bool(metrics.get("has_ablation_or_deltas", False))
        oom_count = int(metrics.get("oom_or_missing_markers", 0))
        ctx_nums = int(metrics.get("context_numbers_count", 0))
        winner_mode = str(metrics.get("winner_mode", ""))
        numeric_cells = int(metrics.get("numeric_cells", 0))
        if winner_mode == "hub_navigation" or (rows <= 4 and cols <= 3 and numeric_cells == 0 and span_cells == 0):
            score = 15
        else:
            score = min(
                100,
                rows * 4
                + cols * 5
                + span_cells * 6
                + (20 if has_ablation else 0)
                + (15 if oom_count > 0 else 0)
                + (10 if ctx_nums > 0 else 0),
            )
    elif ctype == "diagram":
        nodes = int(metrics.get("nodes", 1))
        edges = int(metrics.get("edges", 0))
        subgraphs = int(metrics.get("subgraphs", 0))
        max_depth = int(metrics.get("max_branch_depth", 0))
        has_seq_blocks = bool(metrics.get("has_alt_par_loop", False))
        diag_kind = str(metrics.get("diagram_type", ""))
        score = min(
            100,
            nodes * 4
            + edges * 2
            + subgraphs * 12
            + (15 if max_depth >= 2 or has_seq_blocks else 0)
            + (12 if diag_kind in ("sequenceDiagram", "flowchart", "graph") and nodes >= 8 else 0),
        )
    elif ctype == "chart":
        series = int(metrics.get("series_count", 1))
        points = int(metrics.get("data_points", 1))
        has_extrema = bool(metrics.get("has_extrema_or_reversal", False))
        score = min(100, series * 12 + points * 3 + (15 if has_extrema else 0))
    elif ctype == "script_cli":
        cmd_lines = int(metrics.get("command_lines", 1))
        flags = int(metrics.get("flag_count", 0))
        has_verify = bool(metrics.get("has_verify_or_destructive_op", False))
        if cmd_lines <= 4 and flags <= 3 and not has_verify:
            score = min(34, cmd_lines * 5 + flags * 4)
        else:
            score = min(100, cmd_lines * 6 + flags * 5 + (20 if has_verify else 0))
    elif ctype == "code_summary":
        loc = int(metrics.get("code_loc", 1))
        symbols = int(metrics.get("symbol_count", 1))
        is_complex = bool(metrics.get("is_class_or_async", False))
        score = min(100, loc * 2 + symbols * 4 + (12 if is_complex else 0))
    elif ctype == "ascii_diagram":
        line_count = int(metrics.get("line_count", 1))
        branches = int(metrics.get("branch_count", 0))
        depth = int(metrics.get("depth", 1))
        entries = int(metrics.get("entries", line_count))
        if subtype == "ascii_directory_tree":
            score = 25 if (entries <= 12 and depth <= 2) else min(65, 25 + entries + depth * 4)
        else:
            score = min(
                100,
                line_count * 2
                + branches * 6
                + (30 if subtype in ("ascii_protocol", "ascii_decision_tree") else 0),
            )
    elif ctype == "image":
        has_detailed_alt = bool(metrics.get("has_detailed_alt_or_caption", False))
        ctx_nums = int(metrics.get("context_numbers_count", 0))
        score = min(100, 35 + (25 if has_detailed_alt else 0) + (15 if ctx_nums > 0 else 0))
    elif ctype == "math":
        raw_len = int(metrics.get("raw_latex_len", 20))
        op_count = int(metrics.get("operator_count", 1))
        has_bounds = bool(metrics.get("has_bounds_or_fraction", False))
        if raw_len <= 40 and op_count <= 1 and not has_bounds:
            score = 25
        else:
            score = min(100, 35 + op_count * 6 + (15 if has_bounds else 0))

    if score <= 34:
        tier, min_w, max_w, sub_cues, target_sub = 1, 25, 90, 1, 90
    elif score <= 69:
        min_w = 40 if ctype == "image" else 130
        max_w = 240
        tier = 2
        sub_cues = 2 if max_w >= 200 and not bool(metrics.get("compact_image", False)) else 1
        target_sub = 120
    else:
        max_w = 550 if (metrics.get("is_very_dense", False) or int(metrics.get("subgraphs", 0)) >= 5 or subtype == "ascii_protocol") else 450
        tier, min_w, sub_cues, target_sub = 3, 250, min(4, max(2, round(max_w / 135))), 135

    if depth_mode == "exhaustive" and score >= 35:
        min_w = 500
        max_w = 900
        sub_cues = min(6, max(3, round(max_w / 150)))
        target_sub = 150

    return ComplexityAssessment(
        score=score,
        tier=tier,
        min_words=min_w,
        max_words=max_w,
        sub_cue_count=sub_cues,
        target_sub_cue_words=target_sub,
    )
