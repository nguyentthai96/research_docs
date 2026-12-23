"""XSS-safe PreAggregatedIR extractors (<= 9,000 chars) for all rich content categories."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from bs4 import BeautifulSoup, Comment

from .markdown_ast import apply_post_ast_hygiene
from .models import ArticleBlock
from .rich_classifier import ClassificationResult

MAX_IR_CHARS = 9_000
SINGLE_BATCH_THRESHOLD_CHARS = 5_500

_LOWER_IS_BETTER_HINTS = re.compile(
    r"\b(?:latency|time|wer|cer|rtf|loss|error|err|vram|memory|mem|ram|cost|size|params|flops|p95|p99|ms|sec|s)\b",
    re.IGNORECASE,
)
_HEADER_ABBREVS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bSing\.", re.I), "Singleton"),
    (re.compile(r"\bPerf\.", re.I), "Performance"),
    (re.compile(r"\bPrev\.", re.I), "Previous"),
    (re.compile(r"\bMem\.", re.I), "Memory"),
    (re.compile(r"\bLat\.", re.I), "Latency"),
    (re.compile(r"\bAcc\.", re.I), "Accuracy"),
    (re.compile(r"\bAvg\.", re.I), "Average"),
]
_RE_NUM = re.compile(r"(?<![A-Za-z_])[-+]?\d+(?:[.,]\d+)?%?")
_RE_HALF_STAR = re.compile(r"(⭐+)\s*(?:½|0\.5|\.5)")
_RE_REPEAT_CHECK = re.compile(r"✅{2,}")


def normalize_table_icons(text: str) -> str:
    """Translate repeated table rating icons/stars/checkmarks before decorative stripping."""
    out = _RE_HALF_STAR.sub(lambda m: f"{len(m.group(1)) + 0.5:g} trên 5 sao".replace(".", ","), text)
    out = re.sub(r"⭐{2,}", lambda m: f"{len(m.group(0))} trên 5 sao", out)
    out = out.replace("⭐", "1 sao")
    out = _RE_REPEAT_CHECK.sub("hỗ trợ tối đa", out)
    out = out.replace("✅", "có")
    out = out.replace("❌", "không")
    out = out.replace("🔥", "hiệu năng rất cao")
    out = out.replace("●", "đầy đủ").replace("◐", "một phần").replace("○", "chưa hỗ trợ")
    return re.sub(r"\s+", " ", out).strip()


def sanitize_html_fragment(raw_html: str) -> BeautifulSoup:
    """Parse HTML fragment via BeautifulSoup while stripping executable XSS vectors."""
    soup = BeautifulSoup(raw_html, "html.parser")
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    for tag in soup.find_all(["script", "style", "iframe", "object", "embed", "noscript"]):
        tag.decompose()
    for el in soup.find_all(True):
        for attr in list(el.attrs):
            low = attr.lower()
            val = el.attrs[attr]
            val_str = " ".join(val) if isinstance(val, list) else str(val)
            if low.startswith("on") or (low in ("href", "src", "xlink:href", "action") and re.match(r"^\s*(?:javascript|data):", val_str, re.I)):
                del el.attrs[attr]
    return soup


def _expand_header(h: str) -> str:
    out = normalize_table_icons(h)
    for pat, repl in _HEADER_ABBREVS:
        out = pat.sub(repl, out)
    return out


def _extract_numeric_tokens(text: str) -> list[str]:
    return [m.group(0).rstrip(".") for m in _RE_NUM.finditer(text)]


@dataclass
class PreAggregatedIR:
    """Normalized, sanitized, pre-computed Intermediate Representation ready for LLM/Fallback."""

    block_id: str
    cue_type: str
    subtype: str
    payload: dict[str, Any]
    metrics: dict[str, Any]
    raw_cell_numbers: set[str] = field(default_factory=set)
    verified_derived_numbers: set[str] = field(default_factory=set)
    grounded_context_numbers: set[str] = field(default_factory=set)
    requires_single_batch: bool = False
    serialized_chars: int = 0

    def to_compact_json(self) -> str:
        return json.dumps(self.payload, ensure_ascii=False, separators=(",", ":"))


def _split_pipe_cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _parse_num_float(cell: str) -> Optional[float]:
    clean = cell.replace(",", "").replace("%", "").strip()
    # Ignore variance ± ranges cleanly by picking primary mean
    clean = re.split(r"\s*[±]\s*", clean)[0].strip()
    m = re.match(r"^[-+]?\d+(?:\.\d+)?$", clean)
    return float(m.group(0)) if m else None


def _build_table_ir(block: ArticleBlock, cls: ClassificationResult) -> tuple[dict[str, Any], dict[str, Any], set[str], set[str]]:
    raw = (block.repaired_table_markdown or block.raw_source or block.raw_text or "").strip()
    headers: list[str] = []
    rows: list[list[str]] = []
    legend_note = ""
    span_cells = 0

    if "<table" in raw.lower():
        soup = sanitize_html_fragment(raw)
        tbl = soup.find("table")
        if tbl:
            # Build 2D grid resolving rowspan/colspan
            grid: list[list[Optional[str]]] = []
            trs = tbl.find_all("tr")
            thead_rows = len(tbl.thead.find_all("tr")) if tbl.thead else (1 if trs and trs[0].find("th") else 0)
            for r_idx, tr in enumerate(trs):
                while len(grid) <= r_idx:
                    grid.append([])
                c_idx = 0
                for cell in tr.find_all(["th", "td"], recursive=False):
                    while c_idx < len(grid[r_idx]) and grid[r_idx][c_idx] is not None:
                        c_idx += 1
                    rs = int(cell.get("rowspan") or 1)
                    cs = int(cell.get("colspan") or 1)
                    if rs > 1 or cs > 1:
                        span_cells += 1
                    # Strip hidden MathJax/LaTeXML clutter while extracting text
                    for mml in cell.find_all(["mjx-assistive-mml"]):
                        mml.decompose()
                    txt = normalize_table_icons(cell.get_text(" ", strip=True))
                    for dr in range(rs):
                        while len(grid) <= r_idx + dr:
                            grid.append([])
                        for dc in range(cs):
                            while len(grid[r_idx + dr]) <= c_idx + dc:
                                grid[r_idx + dr].append(None)
                            grid[r_idx + dr][c_idx + dc] = txt
                    c_idx += cs
            str_grid = [[cell or "" for cell in row] for row in grid]
            if thead_rows > 0 and str_grid:
                col_n = max(len(r) for r in str_grid)
                for c in range(col_n):
                    parts = []
                    for r_h in range(min(thead_rows, len(str_grid))):
                        val = str_grid[r_h][c] if c < len(str_grid[r_h]) else ""
                        if val and val not in parts:
                            parts.append(val)
                    headers.append(_expand_header(" / ".join(parts)))
                rows = str_grid[thead_rows:]
            elif str_grid:
                headers = [_expand_header(c) for c in str_grid[0]]
                rows = str_grid[1:]
    elif cls.subtype == "unicode_box_table":
        lines = [ln for ln in raw.splitlines() if ln.strip() and not re.match(r"^[┌┐└┘├┤┬┴┼═─╔╗╚╝╠╣╦╩╬\s]+$", ln)]
        parsed = [[normalize_table_icons(c.strip()) for c in re.split(r"[│║]", ln) if c.strip()] for ln in lines]
        if parsed:
            headers = [_expand_header(h) for h in parsed[0]]
            rows = parsed[1:]
    else:
        lines = [ln for ln in raw.splitlines() if "|" in ln]
        if len(lines) >= 2:
            top_hdr = [_expand_header(c) for c in _split_pipe_cells(lines[0])]
            body_start = 2 if (len(lines) >= 2 and re.match(r"^\|?\s*:?-{2,}:?\s*(?:\||$)", lines[1])) else 1
            raw_rows = [[normalize_table_icons(c) for c in _split_pipe_cells(ln)] for ln in lines[body_start:]]
            max_cols = max((len(r) for r in raw_rows), default=len(top_hdr))
            is_padded_sub = bool(
                raw_rows
                and max_cols > len(top_hdr)
                and len(raw_rows[0]) in (max_cols, max_cols - 1)
                and all(_parse_num_float(x) is None for x in raw_rows[0])
            )
            if is_padded_sub:
                # Multi-tier header (papers/06: CERT/IMDB/DBLP + AUPRC/AUROC subheader)
                sub = ([""] + raw_rows[0]) if len(raw_rows[0]) == max_cols - 1 else raw_rows[0]
                span = (max_cols - 1) // max(1, len(top_hdr) - 1) if len(top_hdr) > 1 else 1
                combined_hdrs = [top_hdr[0]]
                for c_i in range(1, max_cols):
                    parent_idx = 1 + ((c_i - 1) // max(1, span))
                    parent = top_hdr[parent_idx] if parent_idx < len(top_hdr) else top_hdr[-1]
                    combined_hdrs.append(f"{parent} {_expand_header(sub[c_i])}".strip())
                headers = combined_hdrs
                rows = raw_rows[1:]
            else:
                headers = top_hdr
                rows = raw_rows

    if rows and any("chú thích" in " ".join(r).lower() for r in rows[-1:]):
        legend_note = " ".join(rows[-1])
        rows = rows[:-1]

    raw_nums: set[str] = set()
    for h in headers:
        raw_nums.update(_extract_numeric_tokens(h))
    for r in rows:
        for c in r:
            raw_nums.update(_extract_numeric_tokens(c))

    # Pre-compute column extrema, OOM/missing counts, ablation deltas, and method groups
    n_cols = max(len(headers), max((len(r) for r in rows), default=0))
    oom_markers = 0
    numeric_cells = 0
    ablation_deltas: list[dict[str, Any]] = []
    computed_extrema: list[dict[str, Any]] = []
    derived_nums: set[str] = set()

    for r in rows:
        for c in r:
            if c.strip() in ("-", "OOM", "TLE"):
                oom_markers += 1
            elif _parse_num_float(c) is not None:
                numeric_cells += 1

    extrema_row_indices: set[int] = set()
    for col_i in range(1, n_cols):
        col_name = headers[col_i] if col_i < len(headers) else f"Col {col_i}"
        vals: list[tuple[float, int, str]] = []
        for r_i, r in enumerate(rows):
            if col_i < len(r):
                v = _parse_num_float(r[col_i])
                if v is not None:
                    vals.append((v, r_i, r[0] if r else f"Row {r_i+1}"))
        if not vals:
            continue
        lower_better = bool(_LOWER_IS_BETTER_HINTS.search(col_name))
        sorted_vals = sorted(vals, key=lambda x: x[0], reverse=not lower_better)
        top2 = [{"row": lbl, "value": rows[ri][col_i], "num": v} for v, ri, lbl in sorted_vals[:2]]
        worst = {"row": sorted_vals[-1][2], "value": rows[sorted_vals[-1][1]][col_i], "num": sorted_vals[-1][0]}
        for v, ri, _ in sorted_vals[:2]:
            extrema_row_indices.add(ri)
        extrema_row_indices.add(sorted_vals[-1][1])
        computed_extrema.append({
            "column": col_name,
            "polarity": "lower_is_better" if lower_better else "higher_is_better",
            "top2": top2,
            "worst": worst,
        })

    # Compute ablation deltas if w/o / Diff / Base rows exist
    has_ablation = any(re.search(r"\b(?:w/o|without|ablation|full|diff|base)\b", (r[0] if r else ""), re.I) for r in rows)
    if has_ablation and len(rows) >= 2:
        full_row = next((r for r in rows if re.search(r"\b(?:full|ours|care|botrgcn)\b", (r[0] if r else ""), re.I)), rows[0])
        for r in rows:
            if r is full_row or not r:
                continue
            if re.search(r"\b(?:w/o|without|no |minus)\b", r[0], re.I):
                for col_i in range(1, min(len(full_row), len(r))):
                    vf = _parse_num_float(full_row[col_i])
                    va = _parse_num_float(r[col_i])
                    if vf is not None and va is not None and vf != 0:
                        diff = round(va - vf, 4)
                        pct = round((diff / abs(vf)) * 100.0, 1)
                        ablation_deltas.append({"variant": r[0], "metric": headers[col_i] if col_i < len(headers) else str(col_i), "delta": diff, "pct": pct})
                        derived_nums.add(str(diff))
                        derived_nums.add(f"{pct}%")
                        derived_nums.add(str(pct))

    # Determine winner_mode
    row_labels = [r[0] for r in rows if r and r[0]]
    all_text_flat = " ".join(" ".join(r) for r in rows).lower()
    if any(k in " ".join(headers).lower() for k in ("link", "điều hướng", "hướng dẫn", "tài liệu", "chuyên đề")) and numeric_cells == 0:
        winner_mode = "hub_navigation"
    elif numeric_cells >= max(3, len(rows)):
        winner_mode = "numeric_winner"
    elif any(k in all_text_flat for k in ("trade-off", "ưu điểm", "nhược điểm", "khi nào", "use case", "phù hợp")):
        winner_mode = "situational_tradeoff"
    elif any(k in " ".join(headers).lower() for k in ("synergy", "kết hợp", "tương hợp", "ma trận")):
        winner_mode = "synergy_matrix"
    else:
        winner_mode = "lookup_reference"

    # Representative row sampling (keeps extrema, ablation, OOM, first/last rows + method groups)
    if len(rows) <= 8:
        sampled_rows = rows
    else:
        keep_idxs = set(extrema_row_indices)
        keep_idxs.add(0)
        keep_idxs.add(len(rows) - 1)
        for idx_r, r in enumerate(rows):
            if any(c.strip() in ("-", "OOM") for c in r) or re.search(r"\b(?:w/o|without|diff)\b", (r[0] if r else ""), re.I):
                keep_idxs.add(idx_r)
        sampled_rows = [rows[i] for i in sorted(keep_idxs)[:12]]

    payload = {
        "kind": "table",
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "totalRows": len(rows),
        "totalCols": n_cols,
        "headers": headers,
        "rowGroups": row_labels[:30],
        "winnerMode": winner_mode,
        "computedExtrema": computed_extrema[:8],
        "ablationDeltas": ablation_deltas[:8],
        "oomMarkerCount": oom_markers,
        "sampledRows": sampled_rows,
        "legend": legend_note,
        "surroundingContext": block.surrounding_context or "",
    }
    metrics = {
        "rows": len(rows),
        "cols": n_cols,
        "span_cells": span_cells,
        "has_ablation_or_deltas": bool(ablation_deltas) or has_ablation,
        "oom_or_missing_markers": oom_markers,
        "context_numbers_count": len(_extract_numeric_tokens(block.surrounding_context or "")),
        "winner_mode": winner_mode,
        "numeric_cells": numeric_cells,
        "is_very_dense": (len(rows) >= 8 and n_cols >= 5) or len(ablation_deltas) >= 2,
    }
    return payload, metrics, raw_nums, derived_nums


def _build_diagram_ir(block: ArticleBlock, cls: ClassificationResult) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    raw = (block.raw_source or block.raw_text or "").strip()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith("%%")]
    header = lines[0] if lines else "flowchart"
    diag_type = header.split()[0] if header else "flowchart"

    subgraphs: list[str] = []
    steps: list[dict[str, Any]] = []
    notes: list[str] = []
    active_control: list[str] = []
    nodes_set: set[str] = set()
    edge_count = 0
    max_branch_depth = 0
    has_alt_par_loop = False

    for ln in lines[1:]:
        if ln.lower().startswith("subgraph "):
            subgraphs.append(ln[9:].strip())
            continue
        if ln.lower() == "end":
            if active_control:
                active_control.pop()
            continue
        m_ctrl = re.match(r"^(alt|else|opt|par|and|loop|critical)\b\s*(.*)$", ln, re.I)
        if m_ctrl:
            has_alt_par_loop = True
            kind_c = m_ctrl.group(1).lower()
            cond = m_ctrl.group(2).strip()
            if kind_c in ("else", "and") and active_control:
                active_control[-1] = f"{kind_c}: {cond}".strip(": ")
            else:
                active_control.append(f"{kind_c}: {cond}".strip(": "))
                max_branch_depth = max(max_branch_depth, len(active_control))
            continue
        if re.match(r"^Note\s+(?:over|left of|right of)\b", ln, re.I):
            notes.append(ln)
            continue
        if "-->" in ln or "->>" in ln or "-->>" in ln or "-.->" in ln or "==>" in ln:
            # Expand '&' fan-out cleanly (A & B --> C)
            expanded_ln = re.sub(r"\s*&\s*", ", ", ln)
            edge_count += 1
            for tok in re.findall(r"\b[A-Za-z][A-Za-z0-9_-]{1,24}\b", expanded_ln):
                if tok.lower() not in ("participant", "actor", "end", "note", "over"):
                    nodes_set.add(tok)
            steps.append({"step": expanded_ln, "branch": " > ".join(active_control) if active_control else ""})

    # Handle indentation-based / non-arrow Mermaid dialects (mindmap, timeline, gitGraph, journey)
    if edge_count == 0 and len(lines) > 1:
        top_branches: list[str] = []
        base_indent: Optional[int] = None
        for raw_ln in raw.splitlines()[1:]:
            if not raw_ln.strip() or raw_ln.strip().startswith("%%"):
                continue
            indent = len(raw_ln) - len(raw_ln.lstrip())
            clean_lbl = re.sub(r"<br\s*/?>", " ", raw_ln.strip(), flags=re.I)
            clean_lbl = re.sub(r"^(?:root\(\(|\(\(|[\[\(\{]+)|(?:\)\)|[\]\)\}]+)$", "", clean_lbl).strip()
            clean_lbl = re.sub(r"\s+", " ", clean_lbl)
            if not clean_lbl:
                continue
            nodes_set.add(clean_lbl[:40])
            if base_indent is None and indent > 0:
                base_indent = indent
            if base_indent is not None and indent <= base_indent + 2:
                top_branches.append(clean_lbl)
                subgraphs.append(clean_lbl)
            else:
                parent_br = top_branches[-1] if top_branches else ""
                steps.append({"step": clean_lbl, "branch": parent_br})

    # Compact >4 subgraphs into grouped clusters while retaining all subgraph names
    compacted_subgraphs = subgraphs if len(subgraphs) <= 4 else subgraphs[:4] + [f"+{len(subgraphs) - 4} cụm khác: {', '.join(subgraphs[4:10])}"]
    payload = {
        "kind": "diagram",
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "diagramType": diag_type,
        "subgraphs": compacted_subgraphs,
        "allSubgraphCount": len(subgraphs),
        "notes": notes[:8],
        "steps": steps[:24],
        "nodeSample": sorted(nodes_set)[:24],
        "surroundingContext": block.surrounding_context or "",
    }
    raw_nums = set(_extract_numeric_tokens(raw))
    metrics = {
        "nodes": max(len(nodes_set), len(steps)),
        "edges": edge_count,
        "subgraphs": len(subgraphs),
        "max_branch_depth": max_branch_depth,
        "has_alt_par_loop": has_alt_par_loop,
        "diagram_type": diag_type,
        "is_very_dense": len(subgraphs) >= 5 or len(steps) >= 10,
    }
    return payload, metrics, raw_nums


def _build_chart_ir(block: ArticleBlock, cls: ClassificationResult) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    raw = (block.raw_source or block.raw_text or "").strip()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    clean_lines = [re.sub(r"[█▓▒░▇▅▃]+", "", ln).strip() for ln in lines]
    nums = _extract_numeric_tokens(raw)
    payload = {
        "kind": "chart",
        "subtype": cls.subtype,
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "lines": [c for c in clean_lines if c][:24],
        "surroundingContext": block.surrounding_context or "",
    }
    metrics = {
        "series_count": max(1, sum(1 for ln in clean_lines if re.match(r"^(?:bar|line|pie|series)\b", ln, re.I))),
        "data_points": max(1, len(nums)),
        "has_extrema_or_reversal": len(nums) >= 4,
    }
    return payload, metrics, set(nums)


def _build_code_cli_ir(block: ArticleBlock, cls: ClassificationResult) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    raw = (block.raw_source or block.raw_text or "").strip()
    lines = raw.splitlines()
    raw_nums = set(_extract_numeric_tokens(raw))
    symbols: list[str] = []
    if cls.cue_type == "code_summary":
        try:
            tree = ast.parse(raw)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    symbols.append(node.name)
        except SyntaxError:
            symbols = re.findall(r"\b(?:class|def|function|interface|type)\s+([A-Za-z_][A-Za-z0-9_]*)", raw)[:12]
        payload = {
            "kind": "code_summary",
            "language": cls.subtype,
            "blockId": block.block_id,
            "precedingHeading": block.preceding_heading or "",
            "symbols": symbols[:12],
            "loc": len(lines),
            "snippet": "\n".join(lines[:35]),
            "surroundingContext": block.surrounding_context or "",
        }
        metrics = {
            "code_loc": len(lines),
            "symbol_count": len(symbols),
            "is_class_or_async": bool(re.search(r"\b(?:class |async def |Promise|async function)\b", raw)),
        }
        return payload, metrics, raw_nums

    # script_cli: retain `#` verify comments, ❌/✅ markers, flags, and ports
    cmd_lines = [ln.strip() for ln in lines if ln.strip()]
    flags = sorted(set(re.findall(r"--?[A-Za-z0-9][A-Za-z0-9_-]*", raw)))
    ports = re.findall(r":(\d{2,5})\b", raw)
    has_verify = any(k in raw.lower() for k in ("verify", "✅", "❌", "rm -rf", "drop ", "sudo "))
    payload = {
        "kind": "script_cli",
        "language": cls.subtype,
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "commands": cmd_lines[:30],
        "flags": flags[:15],
        "ports": ports,
        "surroundingContext": block.surrounding_context or "",
    }
    metrics = {
        "command_lines": sum(1 for ln in cmd_lines if not ln.startswith("#")),
        "flag_count": len(flags),
        "has_verify_or_destructive_op": has_verify,
    }
    return payload, metrics, raw_nums


def _build_ascii_ir(block: ArticleBlock, cls: ClassificationResult) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    raw = (block.raw_source or block.raw_text or "").strip()
    lines = [re.sub(r"[\u2500-\u259F]+", " ", ln).strip() for ln in raw.splitlines()]
    clean_lines = [re.sub(r"\s+", " ", ln).strip() for ln in lines if re.sub(r"\s+", "", ln)]
    branches = sum(1 for ln in raw.splitlines() if any(ch in ln for ch in ("├─", "└─", "-->", "?") ) or re.search(r"\b(?:YES|NO|Nếu|Chọn)\b", ln, re.I))
    payload = {
        "kind": "ascii_diagram",
        "asciiSubtype": cls.subtype,
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "cleanLines": clean_lines[:45],
        "totalLines": len(lines),
        "surroundingContext": block.surrounding_context or "",
    }
    metrics = {
        "line_count": len(lines),
        "branch_count": branches,
        "depth": max((ln.count("│") + 1 for ln in raw.splitlines()), default=1),
        "entries": len(clean_lines),
        "is_very_dense": len(lines) >= 60 or cls.subtype == "ascii_protocol",
    }
    return payload, metrics, set(_extract_numeric_tokens(raw))


def _build_image_ir(block: ArticleBlock, next_block: Optional[ArticleBlock]) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    raw = (block.raw_source or block.raw_text or "").strip()
    alt_m = re.search(r"!\[([^\]]*)\]\(([^)]+)\)", raw)
    alt = alt_m.group(1).strip() if alt_m else BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
    src = alt_m.group(2).strip() if alt_m else ""
    next_txt = ((next_block.raw_text_for_tts or next_block.raw_text) if next_block else "").strip()
    caption_follows = bool(re.match(r"^(?:Figure|Fig\.|Hình|Ảnh|Sơ đồ)\s*\d*[:.]", next_txt, re.I))
    ctx = block.surrounding_context or ""
    nums = set(_extract_numeric_tokens(alt + " " + ctx))
    payload = {
        "kind": "image",
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "alt": alt,
        "srcHint": src.split("/")[-1][:80] if src else "",
        "captionImmediatelyFollows": caption_follows,
        "nextCaptionPreview": next_txt[:220] if caption_follows else "",
        "surroundingContext": ctx,
    }
    metrics = {
        "has_detailed_alt_or_caption": len(alt.split()) >= 5 or caption_follows,
        "context_numbers_count": len(_extract_numeric_tokens(ctx)),
        "compact_image": not caption_follows and len(alt.split()) <= 15,
    }
    return payload, metrics, nums


def _build_math_ir(block: ArticleBlock, language_mix: str) -> tuple[dict[str, Any], dict[str, Any], set[str]]:
    raw = (block.raw_source or block.raw_text or "").strip()
    # Split trailing prose stuck after closing `$$` inside same math_block (FR-003)
    trailing_prose = ""
    raw_latex = raw
    m_tail = re.search(r"\$\$\s*([^\n]+)$", raw)
    if m_tail:
        trailing_prose = apply_post_ast_hygiene(m_tail.group(1).strip(), is_prose_b_block=False)
        raw_latex = raw[: m_tail.start()].strip()

    ops = len(re.findall(r"(?:\\(?:frac|sum|int|prod|sqrt|times|cdot|in|forall|exists|le|ge)|[=+<>*/-])", raw_latex))
    has_bounds = bool(re.search(r"(?:\\(?:frac|sum|int|prod)|_\{|\^\{)", raw_latex))
    payload = {
        "kind": "math",
        "blockId": block.block_id,
        "precedingHeading": block.preceding_heading or "",
        "rawLatex": raw_latex,
        "trailingProse": trailing_prose,
        "hostLanguage": language_mix,
        "surroundingContext": block.surrounding_context or "",
    }
    metrics = {
        "raw_latex_len": len(raw_latex),
        "operator_count": ops,
        "has_bounds_or_fraction": has_bounds,
    }
    nums = set(_extract_numeric_tokens(raw_latex + " " + trailing_prose))
    return payload, metrics, nums


def extract_preaggregated_ir(
    block: ArticleBlock,
    cls: ClassificationResult,
    *,
    next_block: Optional[ArticleBlock] = None,
    language_mix: str = "vi-en",
) -> PreAggregatedIR:
    """Build XSS-clean PreAggregatedIR bounded <= 9,000 serialized chars with provenance allowlists."""
    raw_nums: set[str] = set()
    derived_nums: set[str] = set()
    ctx_nums = set(_extract_numeric_tokens(block.surrounding_context or ""))
    ctx_nums.update(_extract_numeric_tokens(block.preceding_heading or ""))

    if cls.cue_type == "table":
        payload, metrics, raw_nums, derived_nums = _build_table_ir(block, cls)
    elif cls.cue_type == "diagram":
        payload, metrics, raw_nums = _build_diagram_ir(block, cls)
    elif cls.cue_type == "chart":
        payload, metrics, raw_nums = _build_chart_ir(block, cls)
    elif cls.cue_type in ("code_summary", "script_cli"):
        payload, metrics, raw_nums = _build_code_cli_ir(block, cls)
    elif cls.cue_type == "ascii_diagram":
        payload, metrics, raw_nums = _build_ascii_ir(block, cls)
    elif cls.cue_type == "image":
        payload, metrics, raw_nums = _build_image_ir(block, next_block)
    elif cls.cue_type == "math":
        payload, metrics, raw_nums = _build_math_ir(block, language_mix)
    else:
        payload = {
            "kind": cls.cue_type,
            "blockId": block.block_id,
            "text": (block.raw_text_for_tts or block.raw_text or "")[:MAX_IR_CHARS - 200],
            "surroundingContext": block.surrounding_context or "",
        }
        metrics = {"word_count": len((block.raw_text or "").split())}
        raw_nums = set(_extract_numeric_tokens(block.raw_text or ""))

    # Enforce strict <= MAX_IR_CHARS (9,000c) while preserving extrema, group headers, and context
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if len(serialized) > MAX_IR_CHARS:
        for trim_key in ("sampledRows", "steps", "cleanLines", "commands", "snippet", "rawLatex", "text"):
            if trim_key in payload and isinstance(payload[trim_key], list):
                while len(payload[trim_key]) > 2 and len(json.dumps(payload, ensure_ascii=False, separators=(",", ":"))) > MAX_IR_CHARS:
                    payload[trim_key].pop()
            elif trim_key in payload and isinstance(payload[trim_key], str):
                excess = len(json.dumps(payload, ensure_ascii=False, separators=(",", ":"))) - MAX_IR_CHARS
                if excess > 0:
                    payload[trim_key] = payload[trim_key][: max(80, len(payload[trim_key]) - excess - 20)]
        serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    return PreAggregatedIR(
        block_id=block.block_id,
        cue_type=cls.cue_type,
        subtype=cls.subtype,
        payload=payload,
        metrics=metrics,
        raw_cell_numbers=raw_nums,
        verified_derived_numbers=derived_nums,
        grounded_context_numbers=ctx_nums,
        requires_single_batch=len(serialized) > SINGLE_BATCH_THRESHOLD_CHARS,
        serialized_chars=len(serialized),
    )
