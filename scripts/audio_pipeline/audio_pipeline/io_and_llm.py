"""Shared OpenAI-compatible JSON invocation, circuit breaking, and secret-free atomic persistence."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

_SENSITIVE_KEY_TOKENS = (
    "api_key",
    "apikey",
    "base_url",
    "baseurl",
    "authorization",
    "secret",
    "access_token",
    "refresh_token",
)
_RE_API_SECRET = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")
_RE_HOME_PATH = re.compile(r"(?:/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+)")


def strip_json_fences(content: str) -> str:
    """Remove outer Markdown code fences from LLM JSON responses."""
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
    return text


def _scrub_string(value: str) -> str:
    cleaned = _RE_API_SECRET.sub("[REDACTED_KEY]", value)
    cleaned = _RE_HOME_PATH.sub("<USER_HOME>", cleaned)
    return cleaned


def scrub_sensitive_metadata(payload: Any) -> Any:
    """Recursively remove credential fields, secret tokens, and user-home paths before persistence."""
    if isinstance(payload, dict):
        sanitized: dict[str, Any] = {}
        for k, v in payload.items():
            key_lower = str(k).lower()
            if any(tok in key_lower for tok in _SENSITIVE_KEY_TOKENS):
                continue
            sanitized[k] = scrub_sensitive_metadata(v)
        return sanitized
    if isinstance(payload, list):
        return [scrub_sensitive_metadata(item) for item in payload]
    if isinstance(payload, str):
        return _scrub_string(payload)
    return payload


def atomic_write_json(
    path: Path,
    payload: Any,
    *,
    scrub: bool = True,
    indent: Optional[int] = 2,
    trailing_newline: bool = True,
) -> None:
    """Atomically write JSON via same-directory temp file, fsync, and os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = scrub_sensitive_metadata(payload) if scrub else payload
    serialized = json.dumps(data, ensure_ascii=False, indent=indent)
    if trailing_newline:
        serialized += "\n"
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        with tmp_path.open("w", encoding="utf-8") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def invoke_chat_json(
    client: Any,
    *,
    system_prompt: str,
    user_payload: str,
    models: list[str],
    temperature: float = 0.1,
    max_retries: int = 1,
    max_tokens: Optional[int] = None,
    timeout: Optional[float] = None,
    lock: Optional[threading.Lock] = None,
    is_circuit_open: Optional[Callable[[], bool]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_circuit_open: Optional[Callable[[str], None]] = None,
    fatal_on_connection_error: bool = True,
    consecutive_failure_limit: int = 3,
    log_prefix: str = "[LLM CIRCUIT OPEN]",
) -> Optional[Any]:
    """Invoke OpenAI-compatible chat JSON endpoint with APITimeoutError priority and circuit breaking."""
    if client is None or (is_circuit_open is not None and is_circuit_open()):
        return None

    from openai import APIConnectionError, APITimeoutError, AuthenticationError, PermissionDeniedError

    def _record_error(msg: str) -> None:
        if on_error is not None:
            if lock is not None:
                with lock:
                    on_error(msg)
            else:
                on_error(msg)

    def _trip_circuit(msg: str) -> None:
        if on_circuit_open is not None:
            if lock is not None:
                with lock:
                    on_circuit_open(msg)
            else:
                on_circuit_open(msg)
        print(f"{log_prefix} {msg} -> falling back cleanly")

    models_to_try = list(dict.fromkeys(m for m in models if m))
    consecutive_failures = 0

    for model_id in models_to_try:
        for attempt in range(max_retries + 1):
            if is_circuit_open is not None and is_circuit_open():
                return None
            try:
                kwargs: dict[str, Any] = {
                    "model": model_id,
                    "temperature": temperature,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_payload},
                    ],
                }
                if max_tokens is not None:
                    kwargs["max_tokens"] = max_tokens
                if timeout is not None:
                    kwargs["timeout"] = timeout
                resp = client.chat.completions.create(**kwargs)
                content = strip_json_fences(resp.choices[0].message.content or "")
                return json.loads(content)
            except APITimeoutError as timeout_err:
                # APITimeoutError subclasses APIConnectionError in openai SDK; advance cleanly to fallback model first
                msg = f"{type(timeout_err).__name__}: {_scrub_string(str(timeout_err))}"
                _record_error(msg)
                consecutive_failures += 1
                if consecutive_failure_limit > 0 and consecutive_failures >= consecutive_failure_limit:
                    _trip_circuit(msg)
                    return None
                break
            except (AuthenticationError, PermissionDeniedError) as auth_err:
                msg = f"{type(auth_err).__name__}: {_scrub_string(str(auth_err))}"
                _trip_circuit(msg)
                return None
            except APIConnectionError as conn_err:
                msg = f"{type(conn_err).__name__}: {_scrub_string(str(conn_err))}"
                _record_error(msg)
                consecutive_failures += 1
                if fatal_on_connection_error or (
                    consecutive_failure_limit > 0 and consecutive_failures >= consecutive_failure_limit
                ):
                    _trip_circuit(msg)
                    return None
                break
            except Exception as err:
                msg = f"{type(err).__name__}: {_scrub_string(str(err))}"
                _record_error(msg)
                consecutive_failures += 1
                if attempt < max_retries:
                    time.sleep(0.8 * (attempt + 1))
                elif consecutive_failure_limit > 0 and consecutive_failures >= consecutive_failure_limit:
                    _trip_circuit(msg)
                    return None
    return None
