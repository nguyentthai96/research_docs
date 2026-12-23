# Error Handling Pattern — tts-rich-content-narration

_Generated: 2026-12-23_

## LLM Circuit-Breaker & Offline Fallback Patterns (Python)

- **`VocabExtractor._invoke_chat_json()`** — `scripts/audio_pipeline/audio_pipeline/vocab_extractor.py:L411-L445`:
  - Catches `APITimeoutError` **before** `APIConnectionError` (comment at L430 notes `APITimeoutError` subclasses `APIConnectionError` in `openai` SDK) to advance to `fallback_model` instead of opening circuit immediately.
  - Catches `(AuthenticationError, PermissionDeniedError, APIConnectionError)` to trip `self._circuit_open = True` under `self._lock` and degrade cleanly to 3-tier deterministic AST/glossary fallback without writing fallback output into LLM cache slots.
- **`BilingualPreprocessor._invoke_chat_json()`** — `scripts/audio_pipeline/audio_pipeline/preprocessor.py:L135-L170`:
  - Catches `(AuthenticationError, PermissionDeniedError, APIConnectionError)` at L157 (does **not** currently catch `APITimeoutError` separately before `APIConnectionError`) and trips `self._circuit_open = True`, falling back to `normalize_bilingual_fallback()` without caching fallback over LLM slots.
  - `_is_valid_tts_text()` (`preprocessor.py:L120-L121`) enforces `len(tts_text) >= max(4, int(len(raw_text) * 0.45))`, which rejects concise rich summaries if applied unmodified.
- **`generate_intro_dialogue()`** — `scripts/audio_pipeline/audio_pipeline/intro_generator.py:L40-L125`:
  - Wraps LLM JSON call in `try/except`, falling back to `_fallback_intro_turns()` (L137).

## Audio Synthesis, CUDA VRAM & FFmpeg Guard Patterns (Python)

- **`VieNeuSynthesizer`** — `scripts/audio_pipeline/audio_pipeline/tts_engine.py:L85, L104-L107`:
  - Raises `RuntimeError("VieNeuSynthesizer has already been unloaded.")` if called after `unload()`.
  - `cli.py:L305-L327` & `L371-L396` wrap GPU synthesis and `MmsForcedAligner` in `try ... finally: synth.unload()` / `aligner.unload()` calling `free_cuda()` (`gc.collect()`, `torch.cuda.empty_cache()`, `torch.cuda.ipc_collect()`).
- **`KokoroEnSynthesizer`** — `scripts/audio_pipeline/audio_pipeline/en_tts_engine.py:L41-L45, L88`:
  - Raises `RuntimeError` on empty download artifact (cleaning temp file) and falls back cleanly on missing cache under `HF_HUB_OFFLINE=1`.
- **`audio_stitcher.py`** (`L143-L147`):
  - Falls back to safe `-1.5 dBFS` peak clamp + `fade_edges(5ms)` if `ffmpeg` 2-pass `loudnorm` fails.
- **`opus_packager.py`** (`L45`):
  - Raises `ValueError(f"Invalid OggS framing at byte {pos} in {opus_path}")` on malformed Ogg Opus container framing.
- **`cli.py` Resume & Manifest** (`L95, L185`):
  - `can_resume_article()` returns `False` inside `except Exception:` (checks `.exists()` only, no `.opus` `sha256` verification); `update_audio_manifest()` (`opus_packager.py:L164-L166`) writes `.json.tmp` and swaps atomically via `.replace()`.

## Client Range Streaming & Player Error Patterns (TypeScript / Vue)

- **`loadAudioManifest()`** — `.vitepress/tts/streaming/range-streamer.ts:L26-L42`: Returns `null` on non-OK HTTP or network failure so player falls back to live synthesis.
- **`RangeStreamer.fetchByteRange()`** — `.vitepress/tts/streaming/range-streamer.ts:L127-L160`: Handles HTTP `206` vs `200` (slices full buffer if proxy strips `Range`), throws `Error(\`HTTP Range fetch failed with status ${res.status}\`)` on other statuses.
- **`PrebakedStreamController` & `TTSPlayer.vue`** — `.vitepress/tts/streaming/worklet-player.ts:L180`, `.vitepress/theme/components/TTSPlayer.vue:L168, L174, L365-L390`:
  - `sendWorker()` rejects with `new Error('Worker not initialized')`; `onError` and `catch` in `TTSPlayer.vue:L365, L389` disable `prebakedMode.value = false` and fall through to `EngineRouter` (`types.ts:L39` `PlaybackState = 'error'`).
  - `KokoroJSEngine` / `PiperWASMEngine` set `initFailed = true` (`kokoro-js.ts:L47-L51`, `piper-wasm.ts:L37-L41`).

## Custom Error Classes & Error Code Formats

- **NOT DETECTED**: No custom Python `Exception` subclasses, no Java `RuntimeException`, no structured `ErrorCode` / `ERROR_*` enum constants detected in `scripts/audio_pipeline/` or `.vitepress/tts/`. Built-in `RuntimeError`, `ValueError`, TypeScript `Error`, and `openai` SDK exception classes are used directly.
