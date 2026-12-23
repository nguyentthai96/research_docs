"""Deterministic Vietnamese and English ClearSpeak math verbalizer (`MathIR` & inline `$...$`)."""

from __future__ import annotations

import re
from typing import Optional

_GREEK_AND_SYMBOLS_VI: list[tuple[str, str]] = [
    (r"\\alpha", "an pha"),
    (r"\\beta", "bê ta"),
    (r"\\gamma", "gam ma"),
    (r"\\delta", "đen ta"),
    (r"\\epsilon|\\varepsilon", "ép xi lon"),
    (r"\\theta", "thê ta"),
    (r"\\lambda", "lam đa"),
    (r"\\mu", "muy"),
    (r"\\sigma", "xích ma"),
    (r"\\phi|\\varphi", "phi"),
    (r"\\omega", "ô mê ga"),
    (r"\\pi", "pi"),
    (r"\\ell", "l"),
    (r"\\mathbb\{R\}", "không gian số thực <en>R</en>"),
    (r"\\mathbb\{N\}", "tập số tự nhiên <en>N</en>"),
    (r"\\mathbb\{Z\}", "tập số nguyên <en>Z</en>"),
    (r"\\mathcal\{([A-Za-z])\}", r"<en>\1</en>"),
    (r"\\(?:mathbf|bm|boldsymbol|text|mathrm)\{([^{}]+)\}", r"\1"),
    (r"\\times", " nhân "),
    (r"\\cdot", " nhân "),
    (r"\\in", " thuộc "),
    (r"\\notin", " không thuộc "),
    (r"\\subseteq|\\subset", " là tập con của "),
    (r"\\forall", " với mọi "),
    (r"\\exists", " tồn tại "),
    (r"\\leq|\\le", " nhỏ hơn hoặc bằng "),
    (r"\\geq|\\ge", " lớn hơn hoặc bằng "),
    (r"\\neq|\\ne", " khác "),
    (r"\\approx", " xấp xỉ "),
    (r"\\infty", " vô cùng "),
    (r"\\rightarrow|\\to", " suy ra "),
    (r"\\leftarrow", " từ "),
    (r"\\bigoplus", " tổng hợp "),
    (r"\\left|\\right|\\big|\\Big", ""),
    (r"\\log", " lốc "),
    (r"\\exp", " hàm mũ "),
    (r"\\min", " nhỏ nhất "),
    (r"\\max", " lớn nhất "),
    (r"\\arg\\max", " điểm đạt cực đại "),
    (r"\\arg\\min", " điểm đạt cực tiểu "),
]

_GREEK_AND_SYMBOLS_EN: list[tuple[str, str]] = [
    (r"\\alpha", "alpha"),
    (r"\\beta", "beta"),
    (r"\\gamma", "gamma"),
    (r"\\delta", "delta"),
    (r"\\epsilon|\\varepsilon", "epsilon"),
    (r"\\theta", "theta"),
    (r"\\lambda", "lambda"),
    (r"\\mu", "mu"),
    (r"\\sigma", "sigma"),
    (r"\\phi|\\varphi", "phi"),
    (r"\\omega", "omega"),
    (r"\\pi", "pi"),
    (r"\\mathbb\{R\}", "real space R"),
    (r"\\mathcal\{([A-Za-z])\}", r"\1"),
    (r"\\(?:mathbf|bm|boldsymbol|text|mathrm)\{([^{}]+)\}", r"\1"),
    (r"\\times", " by "),
    (r"\\cdot", " dot "),
    (r"\\in", " in "),
    (r"\\forall", " for all "),
    (r"\\exists", " there exists "),
    (r"\\leq|\\le", " less than or equal to "),
    (r"\\geq|\\ge", " greater than or equal to "),
    (r"\\neq|\\ne", " not equal to "),
    (r"\\approx", " approximately "),
    (r"\\infty", " infinity "),
    (r"\\rightarrow|\\to", " maps to "),
    (r"\\left|\\right|\\big|\\Big", ""),
    (r"\\log", " log "),
    (r"\\exp", " exp "),
]


def _replace_fracs(expr: str, en: bool = False) -> str:
    pattern = re.compile(r"\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}")
    for _ in range(4):
        new_expr = pattern.sub(
            lambda m: f"{m.group(1)} over {m.group(2)}" if en else f"tỷ số giữa {m.group(1)} và {m.group(2)}",
            expr,
        )
        if new_expr == expr:
            break
        expr = new_expr
    return expr


def _replace_roots_and_big_ops(expr: str, en: bool = False) -> str:
    expr = re.sub(
        r"\\sqrt\{([^{}]+)\}",
        lambda m: f"square root of {m.group(1)}" if en else f"căn bậc hai của {m.group(1)}",
        expr,
    )
    expr = re.sub(
        r"\\sum_\{([^{}]+)\}\^\{([^{}]+)\}",
        lambda m: f"sum from {m.group(1)} to {m.group(2)} of " if en else f"tổng chạy từ {m.group(1)} đến {m.group(2)} của ",
        expr,
    )
    expr = re.sub(
        r"\\sum_\{([^{}]+)\}",
        lambda m: f"sum over {m.group(1)} of " if en else f"tổng theo {m.group(1)} của ",
        expr,
    )
    expr = re.sub(r"\\sum\b", "sum of " if en else "tổng của ", expr)
    expr = re.sub(
        r"\\int_\{([^{}]+)\}\^\{([^{}]+)\}",
        lambda m: f"integral from {m.group(1)} to {m.group(2)} of " if en else f"tích phân từ {m.group(1)} đến {m.group(2)} của ",
        expr,
    )
    expr = re.sub(
        r"\\prod_\{([^{}]+)\}\^\{([^{}]+)\}",
        lambda m: f"product from {m.group(1)} to {m.group(2)} of " if en else f"tích từ {m.group(1)} đến {m.group(2)} của ",
        expr,
    )
    return expr


def _clean_scripts_and_latex_noise(expr: str, en: bool = False) -> str:
    expr = re.sub(r"\\begin\{[a-z*]+\}|\\end\{[a-z*]+\}", " ", expr)
    expr = expr.replace("\\\\", ", ").replace("&", " ")
    # Expand subscripts & superscripts cleanly without raw '_' or '^'
    expr = re.sub(
        r"\^\{([^{}]+)\}",
        lambda m: (" squared" if m.group(1).strip() == "2" else f" to the power of {m.group(1)}")
        if en
        else (" bình phương" if m.group(1).strip() == "2" else f" mũ {m.group(1)}"),
        expr,
    )
    expr = re.sub(
        r"\^([A-Za-z0-9])",
        lambda m: (" squared" if m.group(1) == "2" else f" to the power of {m.group(1)}")
        if en
        else (" bình phương" if m.group(1) == "2" else f" mũ {m.group(1)}"),
        expr,
    )
    expr = re.sub(r"_\{([^{}]+)\}", lambda m: f" sub {m.group(1)}" if en else f" chỉ số {m.group(1)}", expr)
    expr = re.sub(r"_([A-Za-z0-9])", lambda m: f" sub {m.group(1)}" if en else f" chỉ số {m.group(1)}", expr)
    expr = re.sub(r"\\([A-Za-z]+)", r" \1 ", expr)
    expr = re.sub(r"[{}_^$\\]", " ", expr)
    expr = re.sub(r"\s*=\s*", " equals " if en else " bằng ", expr)
    expr = re.sub(r"\s*\+\s*", " plus " if en else " cộng ", expr)
    expr = re.sub(r"(?<=\S)\s*-\s*(?=\S)", " minus " if en else " trừ ", expr)
    expr = re.sub(r"\s*<\s*", " less than " if en else " nhỏ hơn ", expr)
    expr = re.sub(r"\s*>\s*", " greater than " if en else " lớn hơn ", expr)
    expr = re.sub(r"\s+", " ", expr).strip()
    return expr


def verbalize_inline_math(raw_latex: str, *, language_mix: str = "vi-en") -> str:
    """Convert inline `$...$` expression into natural ClearSpeak (EN inside EN prose, VI otherwise)."""
    expr = raw_latex.strip().strip("$").strip()
    if not expr:
        return ""
    use_en = language_mix == "en"
    expr = _replace_fracs(expr, en=use_en)
    expr = _replace_roots_and_big_ops(expr, en=use_en)
    for pat, repl in (_GREEK_AND_SYMBOLS_EN if use_en else _GREEK_AND_SYMBOLS_VI):
        expr = re.sub(pat, repl, expr)
    cleaned = _clean_scripts_and_latex_noise(expr, en=use_en)
    if not cleaned:
        return ""
    if use_en and re.fullmatch(r"[A-Za-z ,'-]+", cleaned):
        return f"<en>{cleaned}</en>"
    return cleaned


def replace_inline_math_in_text(text: str, *, language_mix: str = "vi-en") -> str:
    """Replace inline `$...$` spans cleanly using article language policy."""
    def _sub(m: re.Match[str]) -> str:
        spoken = verbalize_inline_math(m.group(1), language_mix=language_mix)
        return f" {spoken} " if spoken else " "

    out = re.sub(r"(?<!\$)\$(?!\$)([^$\n]{1,180})(?<!\$)\$(?!\$)", _sub, text)
    return re.sub(r"\s+", " ", out).strip()


def verbalize_math_block(
    raw_latex: str,
    *,
    semantic_role: str = "",
    trailing_prose: str = "",
    equation_label: str = "",
    language_mix: str = "vi-en",
) -> str:
    """Verbalize display `$$...$$` always in Vietnamese + `<en>` terms, chaining cleanly to trailing_prose."""
    expr = raw_latex.strip().strip("$").strip()
    expr = _replace_fracs(expr, en=False)
    expr = _replace_roots_and_big_ops(expr, en=False)
    for pat, repl in _GREEK_AND_SYMBOLS_VI:
        expr = re.sub(pat, repl, expr)
    spoken_expr = _clean_scripts_and_latex_noise(expr, en=False)

    lead = equation_label.strip().rstrip(":.")
    role_clause = semantic_role.strip().rstrip(".")
    if lead and role_clause:
        intro = f"{lead}, biểu diễn {role_clause}:"
    elif role_clause:
        intro = f"Công thức này biểu diễn {role_clause}:"
    elif lead:
        intro = f"{lead} được xác định như sau:"
    else:
        intro = "Công thức toán học được xác định như sau:"

    parts = [intro]
    if spoken_expr:
        parts.append(f"{spoken_expr.rstrip('.')}.")

    trail = replace_inline_math_in_text(trailing_prose.strip(), language_mix=language_mix)
    if trail:
        parts.append(trail.rstrip(".") + ".")

    out = " ".join(parts)
    # Keep stripped-<en> clauses comfortably within <= 190 chars
    return _bound_sentence_lengths(out, max_stripped_chars=185)


def _bound_sentence_lengths(text: str, max_stripped_chars: int = 185) -> str:
    """Insert sentence boundaries outside `<en>...</en>` tags whenever stripped length exceeds cap."""
    out: list[str] = []
    for sent in re.split(r"(?<=[.!?…])\s+", text.strip()):
        if not sent:
            continue
        stripped = re.sub(r"</?en>", "", sent, flags=re.IGNORECASE)
        if len(stripped) <= max_stripped_chars:
            out.append(sent)
            continue
        # Walk token spans preserving <en>...</en> atomic blocks
        tokens = re.findall(r"<en>.*?</en>|\S+", sent, flags=re.IGNORECASE | re.DOTALL)
        buf: list[str] = []
        buf_len = 0
        for tok in tokens:
            tok_stripped_len = len(re.sub(r"</?en>", "", tok, flags=re.IGNORECASE))
            if buf and buf_len + 1 + tok_stripped_len > max_stripped_chars:
                chunk = " ".join(buf).rstrip(",;:")
                if not re.search(r"[.!?…]$", chunk):
                    chunk += "."
                out.append(chunk)
                buf = [tok]
                buf_len = tok_stripped_len
            else:
                buf.append(tok)
                buf_len += (1 if buf_len > 0 else 0) + tok_stripped_len
        if buf:
            chunk = " ".join(buf)
            if not re.search(r"[.!?…]$", chunk):
                chunk += "."
            out.append(chunk)
    return " ".join(out).strip()
