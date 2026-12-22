"""Contextual English vocabulary extraction, normalization, and caching for vocab_glossary."""

from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Optional

from .glossary import GlossaryBundle
from .models import ArticleBlock, ContentBlock, VocabEntry
from .nlp_fallback import (
    MATH_REPLACEMENTS,
    VI_DIACRITICS,
    VI_UNACCENTED_WORDS,
    is_english_token,
    normalize_bilingual_fallback,
)
from .preprocessor import PreprocessConfig
from .sanitizer import sanitize_vieneu_tts_text, strip_decorative_symbols

VOCAB_PROMPT_VERSION = "vocab_v1"

RE_SKIP_SECTION = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:references|tham\s+khảo|tài\s+liệu\s+tham\s+khảo|nguồn|acknowledgements?|appendix)\b",
    re.IGNORECASE,
)
RE_LATEX_NOISE = re.compile(
    r"(?:\$\$?[^$]{1,250}\$\$?|"
    r"\\(?:bm|mathcal|tilde|hat|bar|frac|sum|min|max|exp|log|text|mathbb)\{[^}]{0,80}\}|"
    r"\b(?:start|end)_?(?:POST(?:SUPER|SUB)SCRIPT|ARG|CELL|ROW)\b|"
    r"\b(?:caligraphic|bold_?italic|overbold|blackboard|roman|subscript|superscript|italic)[A-Za-z0-9_]*\b|"
    r"\bplus-or-minus\b|https?://\S+)",
    re.IGNORECASE,
)
RE_MATHML_ARTIFACT = re.compile(
    r"(?:post(?:super|sub)script|bolditalic|caligraphic|blackboard|overbold|startarg|endarg|startcell|endcell|startrow|endrow|^italic[a-z]?$)",
    re.IGNORECASE,
)
RE_EN_CANDIDATE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9_-]*(?:@[A-Za-z0-9]+)?(?:\s+[A-Za-z0-9_-]+(?:@[A-Za-z0-9]+)?){0,3})\b"
)
RE_ACRONYM_PAIR = re.compile(r"\b([A-Z][A-Z0-9]{1,8}(?:@[A-Za-z0-9]+)?)\s*\(([^()]{4,70})\)")
RE_PAREN_EXPANSION = re.compile(r"([A-Za-z][A-Za-z0-9\s-]{3,55})\s*\(([A-Z][A-Z0-9]{1,8}(?:@[A-Za-z0-9]+)?)\)")
RE_CALLOUT_LABEL_STRIP = re.compile(
    r"^(?:Lưu ý quan trọng|Cảnh báo|Cẩn trọng|Mẹo hữu ích|Ghi chú)\.\s*",
    re.IGNORECASE,
)

# Acronyms that Kokoro-82M (espeak-ng) pronounces cleanly when spaced as letters
KOKORO_SPACED_ACRONYMS = frozenset(
    {
        "TTS", "STT", "API", "SDK", "CLI", "CPU", "GPU", "NLP", "LLM", "SSML",
        "UI", "UX", "DOM", "AST", "CSS", "HTML", "URL", "URI", "CDN", "VPS",
        "SLA", "MVP", "MIT", "AI", "SOTA", "ONNX", "ASR", "WSOLA", "SHA",
        "RTF", "PCM", "ARM", "HTTP", "HTTPS", "TPS", "QPS", "RPS", "MRR",
        "NDCG", "GCN", "NMF", "GNN", "OPFS", "NSW", "CI", "CD", "MVC", "ORM",
        "WAL", "DLQ", "CDC", "ACL", "RBAC", "ABAC", "OIDC", "PKCE", "HNSW",
        "RCE", "XSS", "CSRF", "SSRF", "ADR", "RFC", "RCA", "LRU", "LFU",
        "SQL", "JWT", "SSR", "SSG", "CSR", "ISR", "SPA", "PWA", "SSD", "IOPS",
        "PR", "MR", "DX", "VRAM", "E2E",
    }
)

# Stopwords and generic section/UI nouns excluded from fallback candidate ranking
GENERIC_EN_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "from", "that", "this", "these", "those", "into", "over",
        "under", "between", "through", "about", "after", "before", "when", "where", "which",
        "while", "using", "used", "based", "given", "both", "each", "more", "most", "some",
        "such", "only", "also", "other", "than", "then", "many", "much", "very", "well",
        "first", "second", "third", "best", "good", "high", "low", "new", "old", "same",
        "different", "main", "key", "core", "real", "full", "free", "open", "true", "false",
        "table", "figure", "section", "chapter", "part", "example", "examples", "case", "cases",
        "step", "steps", "phase", "note", "notes", "tip", "warning", "important", "caution",
        "summary", "overview", "conclusion", "introduction", "abstract", "related", "work",
        "result", "results", "analysis", "experiment", "experiments", "experimental", "method",
        "methods", "approach", "approaches", "paper", "study", "studies", "data", "dataset",
        "datasets", "system", "systems", "model", "models", "tool", "tools", "guide", "research",
        "value", "type", "name", "item", "list", "info", "details", "pros", "cons", "yes", "no",
        "how", "why", "what", "when", "best for", "anti pattern", "anti patterns", "setup",
        "time", "cost", "rate", "size", "level", "layer", "layers", "node", "nodes", "user",
        "users", "client", "server", "file", "files", "code", "output", "input", "query",
        "answer", "question", "context", "score", "metric", "metrics", "framework", "library",
        "platform", "object", "class", "interface", "abstract class", "vs", "etc",
        "spec", "follow", "follows", "following", "proposed", "show", "shows", "shown",
        "present", "presents", "presented", "evaluate", "evaluates", "evaluated", "compare",
        "compared", "comparing", "demonstrate", "demonstrates", "observe", "observes",
        "include", "includes", "including", "provide", "provides", "however", "therefore",
        "moreover", "furthermore", "specifically", "respectively", "number", "numbers",
        "single", "multiple", "several", "various", "certain", "general", "common", "similar",
        "traditional", "existing", "previous", "recent", "current", "modern", "standard",
        "default", "option", "options", "feature", "features", "process", "task", "tasks",
        "problem", "problems", "issue", "issues", "solution", "solutions", "way", "ways",
        "form", "order", "term", "terms", "set", "sets", "pair", "pairs", "group", "groups",
    }
)

# Concise domain-neutral fallback glosses for acronyms present in shared glossary
BUILTIN_VI_FALLBACK_GLOSSES: dict[str, str] = {
    "RAG": "Kỹ thuật truy xuất ngữ cảnh từ kho tri thức bên ngoài để bổ sung cho mô hình ngôn ngữ lớn.",
    "KAG": "Kiến trúc kết hợp đồ thị tri thức và suy luận logic để trả lời các câu hỏi phức tạp đa bước.",
    "RAGAS": "Bộ công cụ đánh giá tự động chất lượng truy xuất và sinh câu trả lời cho hệ thống RAG.",
    "MRR": "Thứ hạng nghịch đảo trung bình, đo vị trí xuất hiện đầu tiên của kết quả phù hợp.",
    "NDCG": "Độ lợi tích lũy chiết khấu chuẩn hóa, đánh giá mức độ ưu tiên xếp hạng tài liệu liên quan ở đầu danh sách.",
    "AUROC": "Diện tích dưới đường cong ROC, đo khả năng phân biệt tổng thể giữa mẫu thường và mẫu bất thường.",
    "AUPRC": "Diện tích dưới đường cong Precision-Recall, đặc biệt hữu ích khi dữ liệu mất cân bằng nhãn.",
    "Recall@K": "Độ bao phủ trong top K kết quả đầu, đo tỷ lệ tài liệu liên quan được truy xuất thành công.",
    "Precision@K": "Độ chính xác trong top K kết quả đầu, đo tỷ lệ tài liệu thực sự liên quan trên tổng số kết quả lấy ra.",
    "NDCG@K": "Thước đo chất lượng xếp hạng của top K kết quả truy xuất đầu tiên.",
    "TTS": "Công nghệ tổng hợp giọng nói nhân tạo từ văn bản đầu vào.",
    "STT": "Công nghệ nhận dạng và chuyển đổi giọng nói thành văn bản.",
    "G2P": "Mô đun chuyển đổi chuỗi chữ viết thành chuỗi âm vị để máy tổng hợp phát âm chuẩn.",
    "SSML": "Ngôn ngữ đánh dấu giúp kiểm soát ngắt nghỉ, tốc độ và ngữ điệu khi đọc tổng hợp.",
    "ONNX": "Định dạng trao đổi mô hình học máy chuẩn hóa giúp chạy suy luận tối ưu trên nhiều nền tảng.",
    "WASM": "Công nghệ biên dịch mã hiệu năng cao để chạy trực tiếp bên trong trình duyệt web.",
    "OPFS": "Hệ thống lưu trữ tệp riêng tư trên trình duyệt giúp đệm dữ liệu mô hình ngoại tuyến.",
    "RTF": "Hệ số thời gian thực, đo tỷ lệ giữa thời gian xử lý và độ dài đoạn âm thanh sinh ra.",
    "MOS": "Điểm ý kiến trung bình từ người nghe dùng để đánh giá độ tự nhiên của giọng nói tổng hợp.",
    "GCN": "Mạng nơ-ron tích chập trên đồ thị dùng để học biểu diễn của từng nút và cấu trúc lân cận.",
    "NMF": "Phương pháp phân rã ma trận không âm thường dùng để gom cụm và trích đặc trưng ẩn.",
    "API": "Giao diện lập trình ứng dụng cho phép các thành phần phần mềm giao tiếp với nhau.",
    "LLM": "Mô hình ngôn ngữ lớn được huấn luyện trên kho văn bản khổng lồ để hiểu và sinh ngôn ngữ.",
    "CI": "Quy trình tích hợp liên tục nhằm kiểm thử và xác minh thay đổi mã nguồn tự động.",
    "CD": "Quy trình triển khai liên tục giúp đưa bản cập nhật đã kiểm thử lên môi trường chạy thực tế.",
}

VOCAB_SYSTEM_PROMPT = """Bạn là chuyên gia ngôn ngữ học kỹ thuật Anh-Việt thiết kế phụ lục từ vựng luyện phát âm (shadowing) cho tài liệu kỹ thuật.
Nhiệm vụ: từ nội dung bài viết được cung cấp, trích xuất danh sách các thuật ngữ/cụm thuật ngữ tiếng Anh chuyên ngành quan trọng nhất để người đọc Việt Nam luyện nghe phát âm Mỹ (en-US) và hiểu nghĩa đúng theo ngữ cảnh bài viết.

Quy tắc bắt buộc:
1. Số lượng mục tiêu nằm trong khoảng `targetMin` đến `targetMax` thuật ngữ (trong biên 10-25).
2. Chỉ chọn thuật ngữ/cụm thuật ngữ kỹ thuật cốt lõi xuất hiện trong bài (khái niệm, metric, pattern, cơ chế kiến trúc, thuật toán). CẤM chọn tên biến code ví dụ, tên hàm, tên tác giả/hội nghị, hoặc từ chung chung như "table, example, user, file, setup, overview".
3. Khử trùng lặp tuyệt đối:
   - Gộp số ít/số nhiều hoặc biến thể ngữ pháp thành 1 mục duy nhất (ví dụ "Hallucination", không tách "hallucinate").
   - Nếu cặp viết tắt và tên đầy đủ xuất hiện cùng nhau (ví dụ "MRR (Mean Reciprocal Rank)"), chỉ tạo 1 mục đại diện thay vì tách 2 mục trùng nghĩa.
4. Chuẩn hóa `termTts` để engine en-US (Kokoro) phát âm chuẩn:
   - Chuyển ký hiệu `@K` / `@k` thành `" at K"` (ví dụ `term: "Recall@K"` -> `termTts: "Recall at K"`, `term: "Precision@K"` -> `termTts: "Precision at K"`, `term: "NDCG@K"` -> `termTts: "N D C G at K"`).
   - Chữ viết tắt đọc từng chữ dễ bị nuốt âm hãy tách dấu cách (`"MRR"` -> `"M R R"`, `"NDCG"` -> `"N D C G"`, `"GCN"` -> `"G C N"`). Giữ nguyên từ ghép đọc tự nhiên (`"RAG"`, `"KAG"`, `"RAGAS"`, `"AUROC"`, `"AUPRC"`, `"Faithfulness"`, `"Facade"`, `"Groundedness"`).
   - Thay gạch nối hoặc gạch chéo trong cụm tiếng Anh bằng dấu cách (`"Multi-hop reasoning"` -> `"Multi hop reasoning"`, `"CI/CD"` -> `"C I C D"`).
5. Tách rạch ròi `meaningVi` và `meaningViTts`:
   - `meaningVi`: 1 câu giải thích ngắn gọn bằng tiếng Việt (12-28 từ) bám sát đúng ngữ cảnh bài viết để HIỂN THỊ UI (sạch, tự nhiên, KHÔNG chứa thẻ `<en>`, KHÔNG dùng phiên âm bồi kiểu "tốp ca" hay "rép-li-ca"; dùng chữ chuẩn như "top K").
   - `meaningViTts`: phiên bản cho VieNeu-TTS đọc, giữ nguyên nội dung `meaningVi` nhưng bọc từ/chữ cái tiếng Anh quan trọng trong `<en>...</en>` (ví dụ `"Độ bao phủ trong <en>top K</en> kết quả đầu tiên..."`).
6. Chỉ trả về JSON hợp lệ dạng:
{"items": [{"term": "...", "termTts": "...", "partOfSpeech": "noun phrase|noun|acronym|verb|adjective", "meaningVi": "...", "meaningViTts": "..."}]}."""


def _is_skip_section_heading(text: str) -> bool:
    clean = strip_decorative_symbols(text).strip()
    return bool(RE_SKIP_SECTION.match(clean))


def _clean_prose_text(text: str) -> str:
    cleaned = strip_decorative_symbols(text)
    cleaned = RE_LATEX_NOISE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _dedup_key(term: str) -> str:
    low = term.lower().strip()
    low = re.sub(r"\([^)]*\)", "", low).strip()
    low = re.sub(r"[^a-z0-9@]+", " ", low).strip()
    tokens = low.split()
    if tokens:
        last = tokens[-1]
        if len(last) > 4 and last.endswith("ies"):
            tokens[-1] = last[:-3] + "y"
        elif len(last) > 4 and last.endswith("s") and not last.endswith(("ss", "us", "is")):
            tokens[-1] = last[:-1]
    return " ".join(tokens)


def _strip_outer_punct(text: str) -> str:
    s = text.strip(" .,;:!?\"'[]{}-")
    while s.startswith("(") and s.endswith(")"):
        s = s[1:-1].strip()
    if "(" in s and ")" not in s:
        s = s.split("(", 1)[0].strip()
    elif ")" in s and "(" not in s:
        s = s.rstrip(")").strip()
    return s


def _looks_like_acronym_expansion(acr: str, exp: str) -> bool:
    """Check whether `exp` is a genuine English expansion of acronym `acr`."""
    if VI_DIACRITICS.search(exp):
        return False
    exp_words = [w for w in re.split(r"[\s-]+", exp) if w]
    if len(exp_words) < 2 or len(exp_words) > 6:
        return False
    bare_acr = re.sub(r"@.*$", "", acr).upper()
    initials = "".join(w[0].upper() for w in exp_words if w[0].isalpha())
    if not bare_acr or not initials:
        return False
    if initials.startswith(bare_acr[:2]) or bare_acr[0] == initials[0]:
        return True
    return len(bare_acr) >= 3 and any(w.upper().startswith(bare_acr[:2]) for w in exp_words)


def normalize_term_tts(term: str, glossary: Optional[GlossaryBundle] = None) -> str:
    """Normalize display term into clean US-English text suitable for Kokoro-82M."""
    s = strip_decorative_symbols(term).strip()
    # Strip trailing parenthetical full form if compact spoken acronym is intended elsewhere
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s).strip() or s
    # Preserve normalized `@K` / `@N` suffix as spoken `at K`
    s = re.sub(r"([A-Za-z0-9])@([A-Za-z0-9]+)", r"\1 at \2", s)
    s = s.replace("/", " ")
    s = re.sub(r"(?<=\w)-(?=\w)", " ", s)
    s = re.sub(r"([a-z0-9])([A-Z][a-z])", r"\1 \2", s)

    tokens_out: list[str] = []
    for tok in s.split():
        clean_tok = tok.strip(".,;:!?\"'()[]{}")
        if not clean_tok:
            continue
        upper_tok = clean_tok.upper()
        if clean_tok == "G2P":
            tokens_out.append("G two P")
        elif clean_tok in KOKORO_SPACED_ACRONYMS:
            tokens_out.append(" ".join(clean_tok))
        elif glossary and clean_tok in glossary.english_ipa_overrides:
            # Keep raw token so IPA lookup in synthesize() still matches cleanly
            tokens_out.append(clean_tok)
        elif (
            clean_tok.isupper()
            and 2 <= len(clean_tok) <= 4
            and upper_tok not in {"RAG", "KAG", "TAM", "CARE", "YOLO", "BERT", "CUDA", "JSON", "YAML", "WASM", "SOTA"}
            and not re.search(r"[AEIOU]{1}", clean_tok[1:-1] if len(clean_tok) >= 3 else "")
        ):
            tokens_out.append(" ".join(clean_tok))
        else:
            tokens_out.append(clean_tok)
    return re.sub(r"\s+", " ", " ".join(tokens_out)).strip()


def resolve_ipa_override(term: str, term_tts: str, glossary: GlossaryBundle) -> Optional[str]:
    """Resolve optional IPA override via exact or case-insensitive standalone match."""
    if not glossary.english_ipa_overrides:
        return None
    ipa_map = glossary.english_ipa_overrides
    lower_map = {k.lower(): v for k, v in ipa_map.items()}
    for cand in (term, term_tts):
        cleaned = cand.strip(" .,:;!?\"'()[]{}")
        if not cleaned:
            continue
        if cleaned in ipa_map:
            return ipa_map[cleaned]
        if cleaned.lower() in lower_map:
            return lower_map[cleaned.lower()]
    return None


def _build_meaning_vi_tts(meaning_vi: str, meaning_vi_tts_hint: str, glossary: GlossaryBundle) -> str:
    """Produce clean VieNeu-TTS Vietnamese explanation with safe <en>...</en> spans."""
    raw = (meaning_vi_tts_hint or meaning_vi).strip()
    if not raw:
        return ""
    raw = re.sub(r"([A-Za-z0-9])@([A-Za-z0-9]+)", r"<en>\1 at \2</en>", raw)
    for pat, repl in MATH_REPLACEMENTS:
        raw = pat.sub(repl, raw)
    raw = re.sub(r"\s*%", " phần trăm", raw)

    # Wrap explicit uppercase top-K / standalone variable K/M/N and common EN words outside <en>
    extra_en_words = re.compile(
        r"\b(ground\s+truth|golden\s+dataset|multi[-\s]hop|vector\s+database|truth|dataset|prompt|context|graph|"
        r"chunks?|tokens?|embeddings?|baseline|retrieval|generation|faithfulness|groundedness|hallucination|"
        r"precision|recall|facade|adapter|bridge|composite|decorator|flyweight|proxy|wrapper|surrogate|subsystem)\b",
        re.IGNORECASE,
    )
    parts = re.split(r"(<en>.*?</en>)", raw, flags=re.IGNORECASE | re.DOTALL)
    has_existing_en = "<en>" in raw.lower()
    rebuilt: list[str] = []
    for part in parts:
        if part.lower().startswith("<en>") and part.lower().endswith("</en>"):
            rebuilt.append(part)
            continue
        sub = re.sub(r"\btop\s+[Kk]\b", "<en>top K</en>", part)
        sub = re.sub(r"(?<![A-Za-zÀ-ỹ])\b([KMN])\b(?![A-Za-zÀ-ỹ])", r"<en>\1</en>", sub)
        sub = extra_en_words.sub(lambda m: f"<en>{m.group(1)}</en>", sub)
        if has_existing_en:
            rebuilt.append(sub)
        else:
            # Split around newly inserted <en> spans before running fallback tagger
            sub_parts = re.split(r"(<en>.*?</en>)", sub, flags=re.IGNORECASE | re.DOTALL)
            rebuilt.append(
                " ".join(
                    sp if sp.lower().startswith("<en>") else normalize_bilingual_fallback(sp, glossary)
                    for sp in sub_parts
                    if sp
                )
            )

    combined = "".join(rebuilt) if has_existing_en else " ".join(rebuilt)
    return sanitize_vieneu_tts_text(combined, glossary)


class VocabExtractor:
    """Extract, normalize, deduplicate, and cache key English glossary terms per article."""

    def __init__(
        self,
        cfg: PreprocessConfig,
        glossary: GlossaryBundle,
        cache_dir: Optional[Path] = None,
    ) -> None:
        self.cfg = cfg
        self.glossary = glossary
        self.cache_dir = cache_dir if cache_dir is not None else (cfg.cache_dir.parent / "vocab")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._client: Any = None
        self._circuit_open = False
        self._lock = threading.Lock()
        self.llm_error_reason: Optional[str] = None
        if cfg.use_llm:
            from openai import OpenAI

            self._client = OpenAI(
                base_url=cfg.base_url,
                api_key=cfg.api_key,
                timeout=max(cfg.timeout_s, 120.0),
                max_retries=0,
            )

    def _cache_path(self, content_hash: str, language_mix: str) -> Path:
        model_tag = self.cfg.model if self.cfg.use_llm else "ast_fallback"
        key_src = f"{VOCAB_PROMPT_VERSION}|{content_hash}|{language_mix}|{self.glossary.glossary_hash}|{model_tag}"
        digest = hashlib.sha256(key_src.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json"

    @staticmethod
    def _filter_content_blocks(blocks: list[ArticleBlock]) -> list[ArticleBlock]:
        """Exclude TOC items and trailing References/Appendix sections."""
        filtered: list[ArticleBlock] = []
        skipping_section = False
        for blk in blocks:
            if blk.block_type == "h1":
                skipping_section = False
            elif blk.block_type == "h2":
                skipping_section = _is_skip_section_heading(blk.raw_text)
            if skipping_section or blk.is_toc:
                continue
            filtered.append(blk)
        return filtered

    @staticmethod
    def _target_bounds(blocks: list[ArticleBlock]) -> tuple[int, int]:
        words = sum(b.estimated_words for b in blocks)
        if words < 1000:
            return 10, 15
        if words <= 3000:
            return 15, 20
        return 20, 25

    @classmethod
    def _build_clean_digest(
        cls,
        title: str,
        blocks: list[ArticleBlock],
        max_chars: int = 14_000,
    ) -> tuple[str, list[ArticleBlock]]:
        filtered = cls._filter_content_blocks(blocks)
        lines: list[str] = [f"TITLE: {_clean_prose_text(title)}"]
        used_chars = len(lines[0])

        headings = [b for b in filtered if b.block_type in ("h2", "h3")]
        callouts_and_tables = [b for b in filtered if b.role.startswith("callout") or b.role == "summary" or b.block_type == "table"]
        body_blocks = [b for b in filtered if b not in headings and b not in callouts_and_tables]

        for blk in headings + callouts_and_tables:
            txt = _clean_prose_text(blk.raw_text)
            if not txt:
                continue
            tag = blk.block_type.upper()
            line = f"[{tag}] {txt}"
            if used_chars + len(line) + 1 > max_chars // 2:
                break
            lines.append(line)
            used_chars += len(line) + 1

        if body_blocks and used_chars < max_chars:
            step = max(1, len(body_blocks) // 45)
            sampled = body_blocks[::step]
            for blk in sampled:
                txt = _clean_prose_text(blk.raw_text)
                if len(txt) < 12:
                    continue
                sec_prefix = f"[{blk.h2_slug}] " if blk.h2_slug else ""
                line = f"{sec_prefix}{txt[:420]}"
                if used_chars + len(line) + 1 > max_chars:
                    break
                lines.append(line)
                used_chars += len(line) + 1

        return "\n".join(lines), filtered

    @staticmethod
    def _strip_json_fences(content: str) -> str:
        text = content.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
        return text

    def _invoke_chat_json(self, user_payload: str) -> Optional[dict[str, Any]]:
        if self._client is None or self._circuit_open:
            return None
        from openai import APIConnectionError, APITimeoutError, AuthenticationError, PermissionDeniedError

        candidates = list(dict.fromkeys(m for m in (self.cfg.model, self.cfg.fallback_model, self.cfg.batch_model) if m))
        for model_id in candidates:
            for attempt in range(self.cfg.max_retries + 1):
                try:
                    resp = self._client.chat.completions.create(
                        model=model_id,
                        temperature=0.2,
                        messages=[
                            {"role": "system", "content": VOCAB_SYSTEM_PROMPT},
                            {"role": "user", "content": user_payload},
                        ],
                    )
                    content = self._strip_json_fences(resp.choices[0].message.content or "")
                    parsed = json.loads(content)
                    if isinstance(parsed, dict):
                        return parsed
                except APITimeoutError as timeout_err:
                    # APITimeoutError subclasses APIConnectionError in openai SDK; advance cleanly to fallback model
                    with self._lock:
                        self.llm_error_reason = f"{type(timeout_err).__name__}: {timeout_err}"
                    break
                except (AuthenticationError, PermissionDeniedError, APIConnectionError) as fatal_err:
                    with self._lock:
                        self._circuit_open = True
                        self.llm_error_reason = f"{type(fatal_err).__name__}: {fatal_err}"
                    print(f"[VOCAB LLM CIRCUIT OPEN] {self.llm_error_reason} -> falling back cleanly")
                    return None
                except Exception as err:
                    with self._lock:
                        self.llm_error_reason = f"{type(err).__name__}: {err}"
                    if attempt < self.cfg.max_retries:
                        time.sleep(0.8 * (attempt + 1))
        return None

    def _normalize_and_dedup(self, raw_items: list[VocabEntry], max_items: int) -> list[VocabEntry]:
        seen_keys: set[str] = set()
        acronym_expansions: set[str] = set()
        deduped: list[VocabEntry] = []

        for item in raw_items:
            term = _strip_outer_punct(strip_decorative_symbols(item.term))
            if not term or len(term) < 2 or RE_MATHML_ARTIFACT.search(term):
                continue
            dkey = _dedup_key(term)
            if not dkey or dkey in seen_keys or dkey in GENERIC_EN_STOPWORDS:
                continue
            if dkey in acronym_expansions:
                continue

            m_pair = RE_ACRONYM_PAIR.match(term)
            if m_pair:
                acr_key = _dedup_key(m_pair.group(1))
                exp_key = _dedup_key(m_pair.group(2))
                if acr_key in seen_keys or exp_key in seen_keys:
                    continue
                acronym_expansions.update({acr_key, exp_key})
            else:
                bare = re.sub(r"@.*$", "", term).strip()
                known_exp = self.glossary.tech_dictionary.get(bare) or self.glossary.tech_dictionary.get(term)
                if known_exp and not VI_DIACRITICS.search(known_exp):
                    exp_key = _dedup_key(known_exp)
                    if exp_key in seen_keys:
                        continue
                    acronym_expansions.add(exp_key)
                reverse_acr = next(
                    (
                        k
                        for k, v in self.glossary.tech_dictionary.items()
                        if not VI_DIACRITICS.search(v) and _dedup_key(v) == dkey
                    ),
                    None,
                )
                if reverse_acr and _dedup_key(reverse_acr) in seen_keys:
                    continue

            term_tts = normalize_term_tts(item.term_tts or term, self.glossary)
            ipa = item.ipa or resolve_ipa_override(term, term_tts, self.glossary)
            meaning_vi = re.sub(r"</?en>", "", strip_decorative_symbols(item.meaning_vi)).strip()
            meaning_vi = re.sub(r"\s+", " ", meaning_vi).replace("?.", "?").replace("!.", "!")
            if not meaning_vi:
                continue
            meaning_vi_tts = _build_meaning_vi_tts(meaning_vi, item.meaning_vi_tts, self.glossary)

            seen_keys.add(dkey)
            deduped.append(
                VocabEntry(
                    term=term,
                    term_tts=term_tts,
                    ipa=ipa,
                    part_of_speech=item.part_of_speech or "noun phrase",
                    meaning_vi=meaning_vi,
                    meaning_vi_tts=meaning_vi_tts,
                )
            )
            if len(deduped) >= max_items:
                break

        return deduped

    def _llm_extract(
        self,
        title: str,
        slug: str,
        digest: str,
        language_mix: str,
        target_min: int,
        target_max: int,
    ) -> list[VocabEntry]:
        payload = json.dumps(
            {
                "title": strip_decorative_symbols(title),
                "slug": slug,
                "languageMix": language_mix,
                "targetMin": target_min,
                "targetMax": target_max,
                "digest": digest,
            },
            ensure_ascii=False,
        )
        parsed = self._invoke_chat_json(payload)
        if not parsed:
            return []
        rows = parsed.get("items", [])
        if not isinstance(rows, list):
            return []
        entries: list[VocabEntry] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            term = str(row.get("term", "")).strip()
            meaning_vi = str(row.get("meaningVi") or row.get("meaning_vi") or "").strip()
            if not term or not meaning_vi:
                continue
            entries.append(
                VocabEntry(
                    term=term,
                    term_tts=str(row.get("termTts") or row.get("term_tts") or term).strip(),
                    ipa=None,
                    part_of_speech=str(row.get("partOfSpeech") or row.get("part_of_speech") or "noun phrase").strip(),
                    meaning_vi=meaning_vi,
                    meaning_vi_tts=str(row.get("meaningViTts") or row.get("meaning_vi_tts") or "").strip(),
                )
            )
        return self._normalize_and_dedup(entries, max_items=target_max)

    @staticmethod
    def _clean_sentence_gloss(raw: str) -> Optional[str]:
        s = RE_CALLOUT_LABEL_STRIP.sub("", raw).strip(" .")
        s = re.sub(r"^(?:Đo gì|Ý nghĩa|Mục đích|Cách hoạt động)\s*:\s*", "", s, flags=re.IGNORECASE).strip(" .")
        if len(s) < 20 or len(s.split()) < 5:
            return None
        if re.match(r"^(?:Không|Có)\b(?:\s*\(|$)", s):
            return None
        if not VI_DIACRITICS.search(s):
            return None
        if s.endswith(("?", "!")):
            return s
        return f"{s}."

    def _extract_adjacent_vi_gloss(
        self,
        term: str,
        blocks: list[ArticleBlock],
    ) -> tuple[Optional[str], Optional[str]]:
        """Tier 1 & 3 helper: locate nearest Vietnamese explanation or H2 section anchor."""
        pat = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)
        h2_titles: dict[str, str] = {}
        for b in blocks:
            if b.block_type == "h2" and b.h2_slug:
                h2_titles[b.h2_slug] = _clean_prose_text(b.raw_text)

        first_h2_title: Optional[str] = None
        for idx, blk in enumerate(blocks):
            clean = _clean_prose_text(blk.raw_text)
            if not pat.search(clean):
                continue
            if first_h2_title is None and blk.h2_slug and blk.h2_slug in h2_titles:
                first_h2_title = h2_titles[blk.h2_slug]

            if blk.block_type == "table":
                continue

            # Pattern A: "<Term> ... : <Vietnamese explanation>"
            m_colon = re.search(rf"(?:^|\s){re.escape(term)}(?:\s*\([^)]*\))?\s*:\s*(.+)$", clean, re.IGNORECASE)
            if m_colon:
                cand = self._clean_sentence_gloss(m_colon.group(1))
                if cand and len(cand) <= 180:
                    return cand, first_h2_title

            # Pattern B: "Vietnamese phrase (Term)"
            m_vi_paren = re.search(rf"([A-Za-zÀ-ỹ\s,]{{10,90}})\(\s*{re.escape(term)}\s*\)", clean, re.IGNORECASE)
            if m_vi_paren:
                phrase = re.sub(r"^.*?(?:là|gọi là|bằng|trên|về)\s+", "", m_vi_paren.group(1).strip(), flags=re.IGNORECASE)
                cand = self._clean_sentence_gloss(f"{phrase[0].upper()}{phrase[1:]}" if phrase else "")
                if cand:
                    return cand, first_h2_title

            # Pattern C: Heading followed by matching bullet/body explanation
            if blk.block_type in ("h2", "h3", "h4"):
                for offset in range(1, 5):
                    if idx + offset >= len(blocks):
                        break
                    nxt_blk = blocks[idx + offset]
                    if nxt_blk.block_type in ("h1", "h2", "h3", "h4"):
                        break
                    if nxt_blk.block_type == "table":
                        continue
                    nxt = _clean_prose_text(nxt_blk.raw_text)
                    m_sub = re.match(rf"^\s*{re.escape(term)}(?:\s*\([^)]*\))?\s*:\s*(.+)$", nxt, re.IGNORECASE)
                    if m_sub:
                        cand = self._clean_sentence_gloss(m_sub.group(1))
                        if cand and len(cand) <= 200:
                            return cand, first_h2_title
                # Fallback to first non-sibling prose sentence immediately under heading
                if idx + 1 < len(blocks) and blocks[idx + 1].block_type not in ("h1", "h2", "h3", "h4", "table"):
                    nxt = _clean_prose_text(blocks[idx + 1].raw_text)
                    if not re.match(r"^[A-Za-z0-9@/_-]+\s*:", nxt):
                        first_sent = re.split(r"(?<=[.!?])\s+", nxt)[0]
                        cand = self._clean_sentence_gloss(first_sent)
                        if cand and len(cand) <= 210:
                            return cand, first_h2_title

            # Pattern D: Prose block directly defining the term in Vietnamese
            if blk.block_type in ("p", "callout") and 24 <= len(clean) <= 210:
                if not re.match(r"^[A-Za-z0-9@/_-]+\s*:", clean):
                    first_sent = re.split(r"(?<=[.!?])\s+", clean)[0]
                    cand = self._clean_sentence_gloss(first_sent)
                    if cand:
                        return cand, first_h2_title

        return None, first_h2_title

    def _fallback_extract(
        self,
        title: str,
        blocks: list[ArticleBlock],
        target_min: int,
        target_max: int,
    ) -> list[VocabEntry]:
        """3-tier deterministic AST/glossary fallback when offline or LLM unavailable."""
        filtered = self._filter_content_blocks(blocks)
        scores: Counter[str] = Counter()
        canonical_surface: dict[str, str] = {}

        def _register_candidate(raw_cand: str, weight: float) -> None:
            cand = _strip_outer_punct(raw_cand)
            if not cand or len(cand) < 2 or VI_DIACRITICS.search(cand):
                return
            if RE_MATHML_ARTIFACT.search(cand):
                return
            words = cand.split()
            # Trim leading/trailing unaccented Vietnamese words (e.g. "trong browser" -> "browser")
            while words and words[0].lower() in VI_UNACCENTED_WORDS and words[0].lower() not in self.glossary.english_words:
                words.pop(0)
            while words and words[-1].lower() in VI_UNACCENTED_WORDS and words[-1].lower() not in self.glossary.english_words:
                words.pop()
            if not words or len(words) > 4:
                return
            cand = " ".join(words)
            if any(RE_MATHML_ARTIFACT.search(w) for w in words):
                return
            # Reject equation/contraction single-letter fragments (e.g. "j a", "node u i", "t weakly...") or citations ("et al")
            if any(len(re.sub(r"[^A-Za-z]", "", w)) == 1 and w.islower() for w in words):
                return
            if re.search(r"\bet\s+al\b|^(?:as|in|for|of|to|on|by)\s+a\b", cand, re.IGNORECASE):
                return
            # Reject if any middle token is purely Vietnamese unaccented (not valid English)
            if any(
                w.lower() in VI_UNACCENTED_WORDS and w.lower() not in self.glossary.english_words and not w.isupper()
                for w in words
            ):
                return
            dkey = _dedup_key(cand)
            if not dkey or dkey in GENERIC_EN_STOPWORDS:
                return
            if all(w.lower() in VI_UNACCENTED_WORDS or w.lower() in GENERIC_EN_STOPWORDS for w in words):
                return
            has_signal = any(
                "@" in w
                or (w.isupper() and len(w) >= 2)
                or w in self.glossary.tech_dictionary
                or w.lower() in self.glossary.english_words
                or is_english_token(re.sub(r"@.*$", "", w), self.glossary)
                for w in words
            )
            if not has_signal:
                return
            if len(words) == 1 and cand.islower() and len(cand) < 5 and cand not in self.glossary.english_words:
                return
            scores[dkey] += weight
            prev = canonical_surface.get(dkey)
            if prev is None or (cand[0].isupper() and not prev[0].isupper()) or "@" in cand or ("(" in cand and "(" not in prev):
                canonical_surface[dkey] = cand

        for blk in filtered:
            clean = _clean_prose_text(blk.raw_text)
            if not clean:
                continue
            base_w = 4.0 if blk.block_type in ("h2", "h3", "h4") else (2.5 if blk.role.startswith("callout") else 1.0)

            for m_pair in RE_ACRONYM_PAIR.finditer(clean):
                acr, exp = m_pair.group(1).strip(), m_pair.group(2).strip()
                if _looks_like_acronym_expansion(acr, exp):
                    _register_candidate(f"{acr} ({exp})", base_w + 3.5)
                else:
                    _register_candidate(acr, base_w + 2.5)

            for m_pexp in RE_PAREN_EXPANSION.finditer(clean):
                exp, acr = m_pexp.group(1).strip(), m_pexp.group(2).strip()
                if _looks_like_acronym_expansion(acr, exp):
                    _register_candidate(f"{acr} ({exp})", base_w + 3.5)

            for m_cand in RE_EN_CANDIDATE.finditer(clean):
                _register_candidate(m_cand.group(1), base_w)

        ranked_keys = [k for k, _ in scores.most_common(target_max * 3)]
        candidates: list[VocabEntry] = []

        for dkey in ranked_keys:
            surface = canonical_surface[dkey]
            search_term = re.sub(r"\s*\([^)]*\)\s*$", "", surface).strip() or surface

            # Tier 1: adjacent Vietnamese explanation in article prose/headings
            vi_gloss, h2_anchor = self._extract_adjacent_vi_gloss(search_term, filtered)

            # Tier 2: shared glossary built-in or tech_dictionary expansion
            if not vi_gloss:
                bare_upper = re.sub(r"@.*$", "", search_term).strip().upper()
                vi_gloss = BUILTIN_VI_FALLBACK_GLOSSES.get(search_term) or BUILTIN_VI_FALLBACK_GLOSSES.get(bare_upper)
                if not vi_gloss:
                    td_val = self.glossary.tech_dictionary.get(search_term) or self.glossary.tech_dictionary.get(bare_upper)
                    if td_val:
                        if VI_DIACRITICS.search(td_val):
                            vi_gloss = f"Thuật ngữ viết tắt mang nghĩa {td_val}."
                        else:
                            vi_gloss = f"Thuật ngữ viết tắt của {td_val}, được dùng trong bài viết."

            # Tier 3: section-anchored gloss for pure-English articles when offline
            if not vi_gloss:
                sec_name = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", h2_anchor or _clean_prose_text(title)).strip()
                vi_gloss = f"Thuật ngữ kỹ thuật chuyên ngành được trình bày trong phần {sec_name}."

            pos = "acronym" if (search_term.isupper() and len(search_term) <= 6) else ("noun phrase" if " " in search_term else "noun")
            candidates.append(
                VocabEntry(
                    term=surface,
                    term_tts=normalize_term_tts(surface, self.glossary),
                    ipa=None,
                    part_of_speech=pos,
                    meaning_vi=vi_gloss,
                    meaning_vi_tts="",
                )
            )

        out = self._normalize_and_dedup(candidates, max_items=target_max)
        if len(out) < min(target_min, len(candidates)):
            return out[:target_max]
        return out

    def extract_vocab(
        self,
        title: str,
        slug: str,
        blocks: list[ContentBlock],
        content_hash: str,
        language_mix: str,
    ) -> tuple[list[VocabEntry], str]:
        """Extract 10-25 contextual English glossary terms using cache -> LLM -> 3-tier fallback."""
        cpath = self._cache_path(content_hash, language_mix)
        if cpath.exists():
            try:
                cached = json.loads(cpath.read_text(encoding="utf-8"))
                raw_terms = cached.get("terms", [])
                method = str(cached.get("generatedBy", "cache"))
                if raw_terms and (not self.cfg.use_llm or method == "llm"):
                    return [VocabEntry.from_dict(x) for x in raw_terms], method
            except Exception:
                pass

        digest, filtered_blocks = self._build_clean_digest(title, blocks)
        target_min, target_max = self._target_bounds(filtered_blocks)

        entries: list[VocabEntry] = []
        generated_by = "ast_fallback"
        if self.cfg.use_llm and not self._circuit_open:
            entries = self._llm_extract(title, slug, digest, language_mix, target_min, target_max)
            if len(entries) >= min(5, target_min):
                generated_by = "llm"
            else:
                entries = []

        if not entries:
            entries = self._fallback_extract(title, blocks, target_min, target_max)
            generated_by = "ast_fallback"

        # Never pollute the LLM cache slot when upstream proxy failed/offline
        should_cache = (generated_by == "llm") or (not self.cfg.use_llm)
        if should_cache and entries:
            payload = {
                "promptVersion": VOCAB_PROMPT_VERSION,
                "contentHash": content_hash,
                "languageMix": language_mix,
                "generatedBy": generated_by,
                "model": self.cfg.model if generated_by == "llm" else "ast_fallback",
                "terms": [e.to_dict() for e in entries],
            }
            cpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        return entries, generated_by
