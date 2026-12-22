"""Backward local NLP fallback for bilingual <en> tagging & Vietnamese math expansion."""

from __future__ import annotations

import re

from .glossary import GlossaryBundle
from .sanitizer import sanitize_vieneu_tts_text, strip_decorative_symbols

VI_DIACRITICS = re.compile(r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]", re.IGNORECASE)

# Common valid unaccented Vietnamese words to prevent misclassifying them as English
VI_UNACCENTED_WORDS = frozenset(
    {
        "ai", "an", "anh", "ba", "ban", "bao", "bay", "be", "ben", "bi", "biet", "binh", "bo", "bon",
        "buoc", "cac", "cai", "can", "cao", "cap", "cau", "cay", "cha", "cham", "chan", "chat", "chay",
        "che", "chi", "chia", "chiec", "chinh", "cho", "chon", "chu", "chua", "chuc", "chung", "chuyen",
        "co", "con", "cong", "cua", "cuc", "cung", "cuoi", "da", "dai", "dan", "dang", "danh", "dao",
        "dat", "dau", "day", "de", "dem", "den", "di", "dia", "diem", "dien", "dieu", "dinh", "do",
        "doc", "doi", "don", "dong", "du", "dua", "dung", "duoc", "duoi", "duong", "em", "giai", "giam",
        "gian", "giao", "giap", "giay", "gio", "gioi", "giong", "giu", "giua", "giup", "goi", "gom",
        "gop", "hai", "han", "hang", "hay", "he", "het", "hien", "hieu", "hinh", "hoa", "hoac", "hoan",
        "hoc", "hoi", "hon", "hop", "huong", "it", "ke", "kem", "ket", "kha", "khac", "khai", "kham",
        "khi", "kho", "khoa", "khoan", "khoang", "khong", "kieu", "kim", "kinh", "ky", "la", "lai", "lam",
        "lan", "lap", "lau", "lay", "le", "len", "lich", "lien", "lieu", "linh", "lo", "loai", "loi",
        "lon", "lop", "lu", "lua", "luat", "luc", "luon", "luong", "luot", "luu", "ly", "ma", "mai",
        "man", "mang", "manh", "mat", "mau", "may", "me", "men", "met", "mien", "minh", "mo", "moi",
        "mon", "mong", "mot", "mua", "muc", "mui", "muon", "muoi", "my", "na", "nam", "nan", "nang",
        "nao", "nay", "ne", "nen", "neu", "nga", "ngan", "ngang", "ngay", "nghe", "nghi", "nghia", "ngo",
        "ngoai", "ngon", "ngu", "ngung", "nguoi", "nguon", "nha", "nhan", "nhanh", "nhap", "nhat", "nhau",
        "nhe", "nhieu", "nhin", "nhom", "nhu", "nhung", "nien", "no", "noi", "non", "nong", "nuoc", "o",
        "on", "ong", "pha", "phai", "phan", "phap", "phat", "phep", "phi", "phia", "phim", "pho", "phong",
        "phu", "phuc", "phut", "qua", "quan", "quanh", "quay", "quen", "quoc", "quyen", "ra", "rang",
        "rat", "re", "ren", "rieng", "ro", "roi", "rong", "ru", "rut", "sa", "sach", "sai", "san", "sang",
        "sao", "sat", "sau", "se", "sen", "si", "sinh", "so", "song", "su", "sua", "suc", "sung", "suot",
        "ta", "tac", "tai", "tam", "tan", "tang", "tao", "tap", "tat", "tay", "te", "ten", "thach", "thai",
        "tham", "than", "thang", "thanh", "thao", "thap", "that", "thay", "the", "them", "theo", "thep",
        "thi", "thich", "thien", "thiet", "thieu", "thinh", "tho", "thoi", "thong", "thu", "thua", "thuan",
        "thuat", "thuc", "thue", "thui", "thung", "thuoc", "thuong", "thuy", "ti", "tia", "tich", "tien",
        "tiep", "tiet", "tieu", "tim", "tin", "tinh", "to", "toa", "toan", "toc", "toi", "ton", "tong",
        "tot", "tra", "trai", "tram", "tran", "trang", "tranh", "trao", "tre", "tren", "tri", "trien",
        "trieu", "trinh", "tro", "tron", "trong", "tru", "truc", "trung", "truoc", "truyen", "tu", "tua",
        "tuan", "tuoi", "tuong", "tuy", "tuyen", "ung", "uu", "va", "vai", "van", "vang", "vao", "vat",
        "vay", "ve", "vi", "vic", "vien", "viet", "vinh", "vo", "voi", "vong", "vu", "vua", "vung",
        "vuot", "xa", "xac", "xai", "xam", "xanh", "xay", "xe", "xem", "xen", "xep", "xet", "xin", "xong",
        "xu", "xua", "xuan", "xuat", "xuc", "xung", "xuong", "y", "yeu",
    }
)

MATH_REPLACEMENTS = [
    (re.compile(r"\bO\(1\)"), "<en>O</en> lớn một"),
    (re.compile(r"\bO\(n\s*log\s*n\)", re.IGNORECASE), "<en>O</en> lớn nờ lốc nờ"),
    (re.compile(r"\bO\(log\s*n\)", re.IGNORECASE), "<en>O</en> lớn lốc nờ"),
    (re.compile(r"\bO\(n\^2\)|O\(n²\)", re.IGNORECASE), "<en>O</en> lớn nờ bình phương"),
    (re.compile(r"\bO\(n\)", re.IGNORECASE), "<en>O</en> lớn nờ"),
    (re.compile(r"\bP(50|75|90|95|99(?:\.9)?)\b"), lambda m: f"<en>P</en> {m.group(1)}"),
    (re.compile(r">="), " lớn hơn hoặc bằng "),
    (re.compile(r"<="), " nhỏ hơn hoặc bằng "),
    (re.compile(r"->|→|=>"), ", dẫn đến "),
    (re.compile(r"(\d+(?:[.,]\d+)?)\s*%"), lambda m: f"{m.group(1).replace('.', ' phẩy ')} phần trăm"),
    (re.compile(r"\b(\d{4})\s*[–-]\s*(\d{4})\b"), r"\1 đến \2"),
]

# Contextual English tech words recognized reliably even without LLM
SPELLING_ACRONYMS = frozenset(
    {"TPS", "QPS", "RPS", "API", "SDK", "CLI", "CPU", "GPU", "VRAM", "RAM", "SSD", "RTF", "LLM", "NLP", "TTS", "STT", "SQL"}
)
ENGLISH_WORD_PATTERN = re.compile(r"\b([A-Za-z][A-Za-z0-9_-]*)\b")


def is_english_token(token: str, glossary: GlossaryBundle) -> bool:
    """Heuristically classify whether an unescaped word is English rather than Vietnamese."""
    if not token or VI_DIACRITICS.search(token):
        return False
    low = token.lower()
    # Acronyms / all-caps >= 2 chars except common roman numerals / Vietnamese abbreviations
    if token.isupper() and len(token) >= 2:
        return True
    if low in VI_UNACCENTED_WORDS:
        return False
    if low in glossary.english_words or token in glossary.tech_dictionary:
        return True
    # English phonotactic tells: f, j, w, z, sh, ch-, -tion, -ing, -ment, consonant clusters
    if re.search(r"[fjwz]|tion$|ment$|ness$|ing$|ed$|ize$|ity$|graph|vector|chunk|query|cache", low):
        return True
    # Non-Vietnamese clusters (str, spr, thr, cl, pl, br, dr, cr, fl, gr, pr, tr? tr is vi)
    if re.match(r"^(bl|br|cl|cr|dr|fl|fr|gl|gr|pl|pr|sc|sk|sl|sm|sn|sp|st|sw)", low):
        return True
    return False


def _apply_contextual_glossary(text: str, glossary: GlossaryBundle) -> str:
    """Apply contextual rules (e.g., 120 TPS, CAP theorem) before general tagging."""
    low = text.lower()
    # CAP disambiguation: English acronym when near distributed/theorem context
    if re.search(r"\bCAP\b", text):
        if any(k in low for k in ("theorem", "định lý", "consistency", "availability", "partition", "phân tán")):
            text = re.sub(r"\bđịnh lý\s+CAP\b", "định lý <en>CAP</en>", text, flags=re.IGNORECASE)
            text = re.sub(r"(?<!<en>)\bCAP\b(?!</en>)", "<en>CAP</en>", text)

    # TPS disambiguation: spaced <en>T P S</en>
    text = re.sub(r"\bTPS\b", "<en>T P S</en>", text)
    text = re.sub(r"\bK8s\b", "<en>Kubernetes</en>", text, flags=re.IGNORECASE)
    return text


def normalize_bilingual_fallback(text: str, glossary: GlossaryBundle) -> str:
    """Deterministic local normalizer producing VieNeu-friendly <en>...</en> prose."""
    out = strip_decorative_symbols(text)
    out = _apply_contextual_glossary(out, glossary)

    for pat, repl in MATH_REPLACEMENTS:
        out = pat.sub(repl, out)

    # Avoid double-tagging inside existing <en>...</en> spans
    parts = re.split(r"(<en>.*?</en>)", out, flags=re.IGNORECASE | re.DOTALL)
    rebuilt: list[str] = []
    for part in parts:
        if part.lower().startswith("<en>"):
            rebuilt.append(part)
            continue

        def _tag_word(m: re.Match[str]) -> str:
            tok = m.group(1)
            if tok in SPELLING_ACRONYMS:
                return f"<en>{' '.join(tok)}</en>"
            if tok in glossary.tech_dictionary and len(tok) <= 5 and tok.isupper():
                return f"<en>{tok}</en>"
            if is_english_token(tok, glossary):
                return f"<en>{tok}</en>"
            return tok

        tagged = ENGLISH_WORD_PATTERN.sub(_tag_word, part)
        # Merge adjacent single-word <en>A</en> <en>B</en> spans for smoother English prosody
        while True:
            merged = re.sub(r"</en>\s+<en>", " ", tagged)
            if merged == tagged:
                break
            tagged = merged
        rebuilt.append(tagged)

    final = " ".join(rebuilt)
    return sanitize_vieneu_tts_text(final, glossary)
