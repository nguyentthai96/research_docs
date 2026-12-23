"""Deterministic pre-input cleaning and post-LLM VieNeu-TTS <en> sanitizer."""

from __future__ import annotations

import re
import unicodedata

from .glossary import GlossaryBundle

# Unicode pictographs, emojis, dingbats, arrows, variation selectors, and box-drawing glyphs (\u2500-\u259F)
RE_DECORATIVE_SYMBOLS = re.compile(
    r"[\U0001F000-\U0001FAFF\u2500-\u259F\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\uFE00-\uFE0F\u200D⭐✅⚠️❌🥇🥈🥉🔲►▶▸•]+"
)

# >=3-char Class-A acronyms verified safe for runtime unspacing before VieNeu-TTS (preserves v2.0 cache)
CLASS_A_UNSPACE_SAFE = frozenset({
    "API", "TTS", "STT", "SDK", "CPU", "GPU", "LLM", "SQL", "HTTP", "HTTPS",
    "SSML", "ACL", "CAM", "WSOLA", "NAR", "TPS", "QPS", "RPS", "JSON", "YAML",
    "CUDA", "GRPC", "RAG", "KAG", "SDP", "TCP", "UDP", "RTP", "MCP", "EOF",
    "PDF", "CSV", "XML", "RPC", "OOM", "AUC", "ROC", "GNN", "MLP", "CNN",
    "RNN", "GAN", "VAE", "PCA", "KNN", "SVM", "BFS", "DFS", "LRU", "FIFO",
    "LIFO", "SIMD",
})
_RE_SPACED_LETTERS = re.compile(r"\b([A-Z](?:\s+[A-Z]){2,})\b")


def unspace_class_a_acronyms(text: str) -> str:
    """Merge >=3-char Class-A spaced acronyms inside <en> at synthesis runtime without mutating cache."""
    if not text:
        return text

    def _replace_en(m: re.Match[str]) -> str:
        inner = m.group(1)

        def _merge(sm: re.Match[str]) -> str:
            joined = sm.group(0).replace(" ", "")
            return joined if joined in CLASS_A_UNSPACE_SAFE else sm.group(0)

        return f"<en>{_RE_SPACED_LETTERS.sub(_merge, inner)}</en>"

    return re.sub(r"<en>(.*?)</en>", _replace_en, text, flags=re.IGNORECASE | re.DOTALL)

# Edge-TTS Vietnamese phonetic approximations that degrade VieNeu-TTS when leaked by LLM or old caches
EDGE_HACK_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\btê[-\s]+tê[-\s]+ét\b", re.IGNORECASE), "<en>T T S</en>"),
    (re.compile(r"\bây[-\s]+p[êi][-\s]+ai\b", re.IGNORECASE), "<en>A P I</en>"),
    (re.compile(r"\b[wo]át[-\s]+xơm\b|\bwoa[-\s]+dờm\b", re.IGNORECASE), "<en>WebAssembly</en>"),
    (re.compile(r"\bgê[-\s]+hai[-\s]+pê\b", re.IGNORECASE), "<en>G two P</en>"),
    (re.compile(r"\bét[-\s]+ét[-\s]+em[-\s]+eo\b", re.IGNORECASE), "<en>S S M L</en>"),
    (re.compile(r"\ben[-\s]+eo[-\s]+pê\b", re.IGNORECASE), "<en>N L P</en>"),
    (re.compile(r"\beo[-\s]+eo[-\s]+em\b", re.IGNORECASE), "<en>L L M</en>"),
    (re.compile(r"\bu[-\s]+ét\b", re.IGNORECASE), "<en>U X</en>"),
    (re.compile(r"\bu[-\s]+(?:ai|i)\b", re.IGNORECASE), "<en>U I</en>"),
    (re.compile(r"\bxê[-\s]+pê[-\s]+u\b", re.IGNORECASE), "<en>C P U</en>"),
    (re.compile(r"\bgê[-\s]+pê[-\s]+u\b", re.IGNORECASE), "<en>G P U</en>"),
    (re.compile(r"\bvê[-\s]+kép\b", re.IGNORECASE), "<en>W</en>"),
    (re.compile(r"\bvi[-\s]+ram\b", re.IGNORECASE), "<en>V RAM</en>"),
]

# File extensions & domain suffixes: split dot into natural Vietnamese "chấm ..."
RE_EXT_DOT = re.compile(
    r"(?<=[A-Za-z0-9_-])\.(vue|tsx|ts|mjs|jsx|js|py|md|mts|json|opus|onnx|yaml|yml|css|html|wav|ai|io|com|org)\b",
    re.IGNORECASE,
)

# Acronyms requiring spaced spelling inside <en>...</en> so sea-g2p does not read them as words
SPELLED_ACRONYMS: dict[str, str] = {
    "TTS": "T T S",
    "STT": "S T T",
    "API": "A P I",
    "SDK": "S D K",
    "CLI": "C L I",
    "CPU": "C P U",
    "GPU": "G P U",
    "NLP": "N L P",
    "LLM": "L L M",
    "SSML": "S S M L",
    "UI": "U I",
    "UX": "U X",
    "DOM": "D O M",
    "AST": "A S T",
    "CSS": "C S S",
    "HTML": "H T M L",
    "URL": "U R L",
    "URI": "U R I",
    "CDN": "C D N",
    "VPS": "V P S",
    "SLA": "S L A",
    "MVP": "M V P",
    "MIT": "M I T",
    "FPT": "F P T",
    "AI": "A I",
    "SOTA": "S O T A",
    "ONNX": "O N N X",
    "ASR": "A S R",
    "LACI": "L A C I",
    "ACL": "A C L",
    "EMNLP": "E M N L P",
    "CAM": "C A M",
    "WSOLA": "W S O L A",
    "NAR": "N A R",
    "SHA": "S H A",
    "RTF": "R T F",
    "PCM": "P C M",
    "IO": "I O",
    "IT": "I T",
    "ARM": "A R M",
    "NSW": "N S W",
    "HTTP": "H T T P",
    "HTTPS": "H T T P S",
    "TPS": "T P S",
    "QPS": "Q P S",
    "RPS": "R P S",
    "SRP": "S R P",
    "OCP": "O C P",
    "LSP": "L S P",
    "ISP": "I S P",
    "DIP": "D I P",
    "VUE": "vue",
    "MJS": "M J S",
    "TSX": "T S X",
    "JSX": "J S X",
    "TS": "T S",
    "JS": "J S",
    "PY": "P Y",
    "MD": "M D",
    "PDF": "P D F",
    "WASM": "WebAssembly",
    "VRAM": "V RAM",
}

PRESERVE_PASCALCASE = frozenset(
    {
        "JavaScript",
        "TypeScript",
        "WebAssembly",
        "WebSocket",
        "WebSockets",
        "VitePress",
        "VieNeu",
        "ViZipvoice",
        "GraphRAG",
        "OpenSPG",
        "OpenAI",
        "GitHub",
        "GitLab",
        "HuggingFace",
        "Cloudflare",
        "SoundTouch",
        "Playwright",
        "PyTorch",
        "TensorFlow",
        "DeepSeek",
        "LangChain",
        "LangGraph",
        "YouTube",
        "TikTok",
        "WhatsApp",
        "IndexedDB",
        "Transformers",
    }
)

VI_UNITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _int_to_vi(n: int) -> str:
    """Convert non-negative integer (< 10000) into natural Vietnamese words."""
    if n < 0:
        return "âm " + _int_to_vi(-n)
    if n < 10:
        return VI_UNITS[n]
    if n < 20:
        rem = n % 10
        if rem == 0:
            return "mười"
        return f"mười {'lăm' if rem == 5 else VI_UNITS[rem]}"
    if n < 100:
        tens, ones = divmod(n, 10)
        base = f"{VI_UNITS[tens]} mươi"
        if ones == 0:
            return base
        if ones == 1:
            return f"{base} mốt"
        if ones == 4:
            return f"{base} tư"
        if ones == 5:
            return f"{base} lăm"
        return f"{base} {VI_UNITS[ones]}"
    if n < 1000:
        hundreds, rem = divmod(n, 100)
        base = f"{VI_UNITS[hundreds]} trăm"
        if rem == 0:
            return base
        if rem < 10:
            return f"{base} lẻ {VI_UNITS[rem]}"
        return f"{base} {_int_to_vi(rem)}"
    if n < 10_000:
        thousands, rem = divmod(n, 1000)
        base = f"{VI_UNITS[thousands]} nghìn"
        if rem == 0:
            return base
        if rem < 100:
            if rem < 10:
                return f"{base} không trăm lẻ {VI_UNITS[rem]}"
            return f"{base} không trăm {_int_to_vi(rem)}"
        return f"{base} {_int_to_vi(rem)}"
    return " ".join(VI_UNITS[int(ch)] for ch in str(n))


def strip_decorative_symbols(text: str) -> str:
    """Remove emojis, pictographs, checkboxes, and symbol noise before LLM/TTS preprocessing."""
    cleaned = RE_DECORATIVE_SYMBOLS.sub(" ", text)
    cleaned = re.sub(r"^\s*\[x\]\s*", "Đã hoàn thành ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^\s*\[\s\]\s*", "", cleaned)
    cleaned = re.sub(r"\s*(?:->|→|=>)\s*", " sang ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _split_camel_token(tok: str) -> str:
    """Split unknown code identifiers (e.g. TTSPlayer, createObjectURL) while keeping known brands."""
    if tok in PRESERVE_PASCALCASE or len(tok) <= 3 or tok.isupper() or tok.islower():
        return tok
    parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", tok)
    parts = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", parts)
    return parts


def _expand_digits_in_en_segment(seg: str) -> str:
    """Expand ASCII digits inside <en>...</en> spans because sea-g2p skips digits within <en> tags."""
    seg = re.sub(r"\bG2P\b", "G two P", seg, flags=re.IGNORECASE)
    seg = re.sub(r"\bwav2vec2\b", "wav two vector two", seg, flags=re.IGNORECASE)
    seg = re.sub(r"\bB2B\b", "B two B", seg, flags=re.IGNORECASE)
    seg = re.sub(r"\bB2C\b", "B two C", seg, flags=re.IGNORECASE)
    seg = re.sub(r"\bK8s\b", "Kubernetes", seg, flags=re.IGNORECASE)
    seg = re.sub(r"\b([Vv])(\d+)\b", lambda m: f"@@CLOSE@@ phiên bản {_int_to_vi(int(m.group(2)))} @@OPEN@@", seg)
    seg = re.sub(
        r"\b(\d+)\.(\d+)([A-Za-z]*)\b",
        lambda m: f"@@CLOSE@@ {_int_to_vi(int(m.group(1)))} phẩy {_int_to_vi(int(m.group(2)))} @@OPEN@@{m.group(3)}",
        seg,
    )
    seg = re.sub(
        r"(\d+)",
        lambda m: (
            f"@@CLOSE@@ {_int_to_vi(int(m.group(1)))} @@OPEN@@"
            if len(m.group(1)) <= 4
            else f"@@CLOSE@@ {' '.join(VI_UNITS[int(c)] for c in m.group(1))} @@OPEN@@"
        ),
        seg,
    )
    return seg


def _clean_en_inner(inner: str, glossary: GlossaryBundle) -> str:
    """Normalize a single `<en>...</en>` span into crisp sea-g2p-compatible text."""
    s = strip_decorative_symbols(inner)
    if not s:
        return ""

    if s in glossary.vieneu_overrides:
        return glossary.vieneu_overrides[s]

    # Normalize slashes, underscores, hyphens BEFORE inserting @@OPEN@@/@@CLOSE@@ markers
    s = s.replace("/", " ").replace("_", " ")
    s = re.sub(r"(?<=\w)-(?=\w)", " ", s)

    def _ext_repl(m: re.Match[str]) -> str:
        ext = m.group(1)
        mapped = SPELLED_ACRONYMS.get(ext.upper(), ext)
        return f"@@CLOSE@@ chấm @@OPEN@@{mapped}"

    s = RE_EXT_DOT.sub(_ext_repl, s)
    s = re.sub(r"(?<!\d)\.(?!\d)", "@@CLOSE@@ chấm @@OPEN@@", s)

    s = _expand_digits_in_en_segment(s)
    s = s.replace("@@OPEN@@", "<en>").replace("@@CLOSE@@", "</en>")

    chunks = re.split(r"(</?en>)", f"<en>{s}</en>", flags=re.IGNORECASE)
    rebuilt: list[str] = []
    in_en = False
    for ch in chunks:
        low = ch.lower()
        if low == "<en>":
            in_en = True
            rebuilt.append(ch)
            continue
        if low == "</en>":
            in_en = False
            rebuilt.append(ch)
            continue
        if not in_en:
            rebuilt.append(ch)
            continue
        tokens_out: list[str] = []
        for raw_tok in ch.split():
            m_tok = re.match(r"^([^A-Za-zÀ-ỹ]*)([A-Za-zÀ-ỹ]+)([^A-Za-zÀ-ỹ]*)$", raw_tok)
            if not m_tok:
                tokens_out.append(raw_tok)
                continue
            prefix, word, suffix = m_tok.groups()
            for sub in _split_camel_token(word).split():
                if re.search(r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]", sub, re.IGNORECASE):
                    tokens_out.append(f"</en> {prefix}{sub}{suffix} <en>")
                elif sub.lower() == "tts":
                    tokens_out.append(f"{prefix}T T S{suffix}")
                elif sub.lower() == "ctx":
                    tokens_out.append(f"{prefix}context{suffix}")
                elif sub in SPELLED_ACRONYMS:
                    tokens_out.append(prefix + SPELLED_ACRONYMS[sub] + suffix)
                elif sub in glossary.vieneu_overrides and "</en>" not in glossary.vieneu_overrides[sub]:
                    ov = re.sub(r"</?en>", "", glossary.vieneu_overrides[sub])
                    tokens_out.append(prefix + ov + suffix)
                else:
                    tokens_out.append(prefix + sub + suffix)
                prefix = ""
        rebuilt.append(" ".join(tokens_out))
    return "".join(rebuilt)


def sanitize_vieneu_tts_text(text: str, glossary: GlossaryBundle) -> str:
    """Enforce zero Edge-TTS hacks, zero emojis, zero raw digits inside <en>, and clean acronyms."""
    if not text:
        return ""

    out = unicodedata.normalize("NFC", text)
    out = strip_decorative_symbols(out)

    # 1. Eliminate leaked Edge-TTS phonetic approximations
    for pat, repl in EDGE_HACK_REPLACEMENTS:
        out = pat.sub(repl, out)

    # 2. Wrap unwrapped uppercase acronyms outside <en>...</en> using VieNeu overrides
    segments = re.split(r"(<en>.*?</en>)", out, flags=re.IGNORECASE | re.DOTALL)
    normalized_segments: list[str] = []
    acronym_pat = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted(SPELLED_ACRONYMS, key=len, reverse=True)) + r")\b")

    for seg in segments:
        if seg.lower().startswith("<en>") and seg.lower().endswith("</en>"):
            inner = seg[4:-5]
            normalized_segments.append(_clean_en_inner(inner, glossary))
        else:
            # Also expand contextual K8s / G2P / uppercase acronyms outside <en>
            fixed = re.sub(r"\bK8s\b", "<en>Kubernetes</en>", seg, flags=re.IGNORECASE)
            fixed = re.sub(r"\bG2P\b", "<en>G two P</en>", fixed, flags=re.IGNORECASE)
            fixed = acronym_pat.sub(lambda m: f"<en>{SPELLED_ACRONYMS[m.group(1)]}</en>", fixed)
            normalized_segments.append(fixed)

    out = "".join(normalized_segments)
    while True:
        collapsed = re.sub(r"<en>\s*<en>", "<en>", out, flags=re.IGNORECASE)
        collapsed = re.sub(r"</en>\s*</en>", "</en>", collapsed, flags=re.IGNORECASE)
        if collapsed == out:
            break
        out = collapsed
    out = re.sub(r"<en>\s*</en>", " ", out, flags=re.IGNORECASE)
    # Merge directly adjacent `<en>a</en> <en>b</en>` when no Vietnamese between them -> cleaner prose
    out = re.sub(r"</en>\s+<en>", " ", out, flags=re.IGNORECASE)
    # Ensure spacing between </en> and adjacent alphanumeric letters
    out = re.sub(r"</en>([A-Za-zÀ-ỹ0-9])", r"</en> \1", out)
    out = re.sub(r"([A-Za-zÀ-ỹ0-9])<en>", r"\1 <en>", out)
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out
