"""OpenAI-compatible LLM text normalizer with SHA-256 block cache and NLP fallback."""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

from .glossary import GlossaryBundle
from .nlp_fallback import normalize_bilingual_fallback
from .sanitizer import sanitize_vieneu_tts_text, strip_decorative_symbols

PROMPT_VERSION = "v2.0"

SYSTEM_PROMPT = """Bạn là biên tập viên tiền xử lý văn bản kỹ thuật song ngữ Việt–Anh cho hệ thống đọc VieNeu-TTS.
Nhiệm vụ của bạn cho mỗi đoạn văn:
1. Bọc TẤT CẢ từ/cụm tiếng Anh kỹ thuật (như RAG, KAG, vector database, faithfulness, hallucination, Vietnamese Specific...) trong thẻ <en>...</en> nguyên vẹn ngữ nghĩa.
2. CẤM TUYỆT ĐỐI tự bịa phiên âm bồi tiếng Việt kiểu "tê-tê-ét, ây-pê-ai, wát-xơm, gê-hai-pê, ét-ét-em-eo, en-eo-pê, u-ét". VieNeu-TTS đọc chuẩn tiếng Anh qua thẻ <en>...</en>.
3. Chữ viết tắt đọc từng chữ cái phải tách dấu cách trong <en>...</en>: <en>T T S</en>, <en>A P I</en>, <en>U I</en>, <en>U X</en>, <en>D O M</en>, <en>O N N X</en>, <en>S O T A</en>, <en>N L P</en>, <en>S S M L</en>, <en>L L M</en>, <en>A I</en>.
4. KHÔNG ĐỂ CHỮ SỐ bên trong thẻ <en>...</en>: tách số ra ngoài bằng chữ tiếng Việt hoặc tiếng Anh ("82M" -> "tám mươi hai <en>M</en>", "G2P" -> "<en>G two P</en>", "H2" -> "<en>H</en> hai", "120 TPS" -> "một trăm hai mươi <en>T P S</en>", "2025–2026" -> "hai nghìn không trăm hai mươi lăm đến hai nghìn không trăm hai mươi sáu").
5. Tên file/đuôi mở rộng tách dấu chấm thành "chấm" ("TTSPlayer.vue" -> "<en>T T S Player</en> chấm <en>vue</en>", "FPT.AI" -> "<en>F P T</en> chấm <en>A I</en>"), bỏ ký tự nối gạch ngang trong cụm Anh ("Vietnamese-Specific" -> "<en>Vietnamese Specific</en>").
6. TUYỆT ĐỐI giữ nguyên ý nghĩa, không thêm bình luận thừa, không bỏ sót thông tin, chỉ trả về JSON hợp lệ dạng {"tts_text": "..."}."""

BATCH_SYSTEM_PROMPT = """Bạn là biên tập viên tiền xử lý văn bản kỹ thuật song ngữ Việt–Anh cho hệ thống đọc VieNeu-TTS.
Nhiệm vụ của bạn với MỖI phần tử trong danh sách `items`:
1. Bọc TẤT CẢ từ/cụm tiếng Anh kỹ thuật trong thẻ <en>...</en> nguyên vẹn ngữ nghĩa.
2. CẤM TUYỆT ĐỐI tự bịa phiên âm bồi tiếng Việt kiểu "tê-tê-ét, ây-pê-ai, wát-xơm, gê-hai-pê, ét-ét-em-eo, en-eo-pê, u-ét".
3. Chữ viết tắt đọc từng chữ cái phải tách dấu cách trong <en>...</en>: <en>T T S</en>, <en>A P I</en>, <en>U I</en>, <en>U X</en>, <en>D O M</en>, <en>O N N X</en>, <en>S O T A</en>, <en>N L P</en>, <en>S S M L</en>, <en>L L M</en>, <en>A I</en>.
4. KHÔNG ĐỂ CHỮ SỐ bên trong thẻ <en>...</en> ("82M" -> "tám mươi hai <en>M</en>", "G2P" -> "<en>G two P</en>", "120 TPS" -> "một trăm hai mươi <en>T P S</en>").
5. Tên file/đuôi mở rộng dùng "chấm" ("TTSPlayer.vue" -> "<en>T T S Player</en> chấm <en>vue</en>", "FPT.AI" -> "<en>F P T</en> chấm <en>A I</en>"), bỏ gạch nối thừa trong cụm tiếng Anh ("Vietnamese-Specific" -> "<en>Vietnamese Specific</en>").
6. TUYỆT ĐỐI giữ nguyên ý nghĩa, không bỏ sót item nào, giữ đúng `index` đầu vào.
7. Chỉ trả về JSON hợp lệ dạng: {"items": [{"index": 0, "tts_text": "..."}, ...]}."""


@dataclass
class PreprocessConfig:
    """OpenAI-compatible client configuration resolved from environment / .env."""

    base_url: str
    api_key: str
    model: str
    cache_dir: Path
    fallback_model: str = ""
    batch_model: str = ""
    use_llm: bool = True
    timeout_s: float = 45.0
    max_retries: int = 1

    @classmethod
    def from_env(cls, repo_root: Path, use_llm: bool = True) -> "PreprocessConfig":
        load_dotenv(repo_root / ".env", override=False)
        load_dotenv(repo_root / ".env.local", override=True)
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
        model = os.getenv("OPENAI_MODEL", "gemini-4-hydrogen-xhigh").strip()
        fallback_model = os.getenv("OPENAI_FALLBACK_MODEL", "").strip()
        batch_model = os.getenv("OPENAI_BATCH_MODEL", fallback_model or model).strip()
        cache_dir = repo_root / ".cache" / "audio_pipeline" / "llm"
        cache_dir.mkdir(parents=True, exist_ok=True)
        enabled = use_llm and bool(api_key) and "your-" not in api_key
        return cls(
            base_url=base_url,
            api_key=api_key,
            model=model,
            cache_dir=cache_dir,
            fallback_model=fallback_model,
            batch_model=batch_model,
            use_llm=enabled,
        )


class BilingualPreprocessor:
    """Contextual OpenAI-compatible text preprocessor with deterministic SHA cache & NLP fallback."""

    def __init__(self, cfg: PreprocessConfig, glossary: GlossaryBundle) -> None:
        self.cfg = cfg
        self.glossary = glossary
        self._client: Any = None
        self._circuit_open = False
        self._lock = threading.Lock()
        self.llm_error_reason: Optional[str] = None
        if cfg.use_llm:
            from openai import OpenAI

            # Disable hidden SDK retries so circuit-breaker/timeout bounds apply cleanly
            self._client = OpenAI(base_url=cfg.base_url, api_key=cfg.api_key, timeout=cfg.timeout_s, max_retries=0)

    def _cache_path(self, raw_text: str, role: str) -> Path:
        key_src = f"{PROMPT_VERSION}|{self.glossary.glossary_hash}|{role}|{self.cfg.model if self.cfg.use_llm else 'nlp'}|{raw_text}"
        digest = hashlib.sha256(key_src.encode("utf-8")).hexdigest()
        return self.cfg.cache_dir / f"{digest}.json"

    def _glossary_hints(self, raw_text: str, limit: int = 15) -> dict[str, Any]:
        hits: dict[str, str] = {}
        # Feed VieNeu native <en> hints rather than legacy Edge-TTS phonetic approximations
        for k, v in self.glossary.vieneu_overrides.items():
            if re.search(rf"\b{re.escape(k)}\b", raw_text):
                hits[k] = v
                if len(hits) >= limit:
                    break
        return hits

    @staticmethod
    def _strip_json_fences(content: str) -> str:
        text = content.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
        return text

    @staticmethod
    def _is_valid_tts_text(raw_text: str, tts_text: str) -> bool:
        return bool(tts_text) and len(tts_text) >= max(4, int(len(raw_text) * 0.45))

    def _invoke_chat_json(
        self,
        system_prompt: str,
        user_payload: str,
        *,
        models: Optional[list[str]] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[float] = None,
    ) -> Optional[Any]:
        """Call OpenAI-compatible chat completion and parse JSON payload with circuit breaker."""
        if self._client is None or self._circuit_open:
            return None
        from openai import APIConnectionError, AuthenticationError, PermissionDeniedError

        candidates = models if models is not None else [self.cfg.model, self.cfg.fallback_model]
        models_to_try = list(dict.fromkeys(m for m in candidates if m))
        for model_id in models_to_try:
            for attempt in range(self.cfg.max_retries + 1):
                try:
                    kwargs: dict[str, Any] = {
                        "model": model_id,
                        "temperature": 0.1,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_payload},
                        ],
                    }
                    if max_tokens is not None:
                        kwargs["max_tokens"] = max_tokens
                    if timeout is not None:
                        kwargs["timeout"] = timeout
                    resp = self._client.chat.completions.create(**kwargs)
                    content = self._strip_json_fences(resp.choices[0].message.content or "")
                    return json.loads(content)
                except (AuthenticationError, PermissionDeniedError, APIConnectionError) as fatal_err:
                    # Do not retry or cache fallback when upstream proxy rejects API credentials or is offline
                    with self._lock:
                        self._circuit_open = True
                        self.llm_error_reason = f"{type(fatal_err).__name__}: {fatal_err}"
                    print(f"[LLM CIRCUIT OPEN] {self.llm_error_reason} -> falling back cleanly")
                    return None
                except Exception as err:
                    with self._lock:
                        self.llm_error_reason = f"{type(err).__name__}: {err}"
                    if attempt < self.cfg.max_retries:
                        time.sleep(0.8 * (attempt + 1))
        return None

    def _call_llm(self, raw_text: str, role: str) -> Optional[str]:
        clean_in = strip_decorative_symbols(raw_text) or raw_text
        hints = self._glossary_hints(clean_in)
        user_payload = json.dumps(
            {"role": role, "glossary_hints": hints, "text": clean_in},
            ensure_ascii=False,
        )
        parsed = self._invoke_chat_json(SYSTEM_PROMPT, user_payload)
        if isinstance(parsed, dict):
            tts_text = str(parsed.get("tts_text", "")).strip()
            if self._is_valid_tts_text(clean_in, tts_text):
                return sanitize_vieneu_tts_text(tts_text, self.glossary)
        return None

    def _call_llm_batch(self, items: list[tuple[int, str, str]]) -> dict[int, str]:
        """Call OpenAI-compatible LLM once for a batch of `(idx, raw_text, role)` items."""
        if not items or self._circuit_open:
            return {}
        cleaned_items = [(idx, strip_decorative_symbols(raw) or raw, role) for idx, raw, role in items]
        combined_text = "\n".join(c for _, c, _ in cleaned_items)
        hints = self._glossary_hints(combined_text, limit=25)
        raw_by_idx = {idx: clean for idx, clean, _ in cleaned_items}
        user_payload = json.dumps(
            {
                "glossary_hints": hints,
                "items": [{"index": idx, "role": role, "text": clean} for idx, clean, role in cleaned_items],
            },
            ensure_ascii=False,
        )
        batch_candidates = [self.cfg.batch_model or self.cfg.fallback_model or self.cfg.model, self.cfg.model, self.cfg.fallback_model]
        parsed = self._invoke_chat_json(
            BATCH_SYSTEM_PROMPT,
            user_payload,
            models=batch_candidates,
            timeout=max(self.cfg.timeout_s, 45.0),
        )
        if parsed is None:
            return {}
        rows = parsed if isinstance(parsed, list) else (parsed.get("items", []) if isinstance(parsed, dict) else [])
        out: dict[int, str] = {}
        for row in rows:
            if not isinstance(row, dict) or "index" not in row:
                continue
            try:
                idx = int(row["index"])
            except (TypeError, ValueError):
                continue
            raw_text = raw_by_idx.get(idx)
            if raw_text is None:
                continue
            tts_text = str(row.get("tts_text", "")).strip()
            if self._is_valid_tts_text(raw_text, tts_text):
                out[idx] = sanitize_vieneu_tts_text(tts_text, self.glossary)
        return out

    def _read_cache(self, cpath: Path) -> Optional[tuple[str, str]]:
        if cpath.exists():
            try:
                cached = json.loads(cpath.read_text(encoding="utf-8"))
                if cached.get("tts_text"):
                    return str(cached["tts_text"]), str(cached.get("method", "cache"))
            except Exception:
                pass
        return None

    def _write_cache(self, cpath: Path, tts_text: str, method: str) -> None:
        cpath.write_text(
            json.dumps({"tts_text": tts_text, "method": method}, ensure_ascii=False),
            encoding="utf-8",
        )

    def process_blocks_batch(
        self,
        blocks: list[tuple[str, str]],
        batch_size: int = 8,
        max_batch_chars: int = 5000,
        max_workers: int = 2,
    ) -> list[tuple[str, str]]:
        """Normalize a sequence of `(raw_text, role)` pairs using cache -> concurrent batched LLM -> fallback."""
        results: list[Optional[tuple[str, str]]] = [None] * len(blocks)
        uncached_groups: dict[tuple[str, str], list[int]] = {}

        for idx, (raw_text, role) in enumerate(blocks):
            hit = self._read_cache(self._cache_path(raw_text, role))
            if hit is not None:
                results[idx] = hit
            else:
                uncached_groups.setdefault((raw_text, role), []).append(idx)

        unique_uncached = list(uncached_groups.keys())
        if unique_uncached and self.cfg.use_llm and not self._circuit_open:
            chunks: list[list[tuple[int, str, str]]] = []
            cursor = 0
            while cursor < len(unique_uncached):
                chunk: list[tuple[int, str, str]] = []
                char_budget = 0
                while cursor < len(unique_uncached) and len(chunk) < batch_size:
                    raw_text, role = unique_uncached[cursor]
                    if chunk and char_budget + len(raw_text) > max_batch_chars:
                        break
                    chunk.append((cursor, raw_text, role))
                    char_budget += len(raw_text)
                    cursor += 1
                chunks.append(chunk)

            merged_map: dict[int, str] = {}
            if len(chunks) == 1 or max_workers <= 1:
                for chunk in chunks:
                    if self._circuit_open:
                        break
                    merged_map.update(self._call_llm_batch(chunk))
            else:
                with ThreadPoolExecutor(max_workers=min(max_workers, len(chunks))) as pool:
                    futures = [pool.submit(self._call_llm_batch, c) for c in chunks]
                    for fut in as_completed(futures):
                        merged_map.update(fut.result())

            for chunk in chunks:
                for u_idx, raw_text, role in chunk:
                    tts_text = merged_map.get(u_idx)
                    if tts_text:
                        self._write_cache(self._cache_path(raw_text, role), tts_text, "llm")
                        for target_idx in uncached_groups[(raw_text, role)]:
                            results[target_idx] = (tts_text, "llm")

        # Fallback per unique missing item (single LLM retry if valid, else local NLP)
        for (raw_text, role), target_indices in uncached_groups.items():
            if results[target_indices[0]] is None:
                res = self.process_block(raw_text, role)
                for target_idx in target_indices:
                    results[target_idx] = res

        return [r for r in results if r is not None]

    def process_block(self, raw_text: str, role: str) -> tuple[str, str]:
        """Return `(tts_text, method_tag)` using cache -> LLM -> local NLP fallback."""
        cpath = self._cache_path(raw_text, role)
        hit = self._read_cache(cpath)
        if hit is not None:
            return hit

        tts_text = self._call_llm(raw_text, role)
        method = "llm"
        should_cache = True
        if not tts_text:
            tts_text = normalize_bilingual_fallback(raw_text, self.glossary)
            method = "nlp_fallback"
            # Avoid poisoning the LLM cache with fallback output after transient/auth API failures
            should_cache = not self.cfg.use_llm

        if should_cache:
            self._write_cache(cpath, tts_text, method)
        return tts_text, method
