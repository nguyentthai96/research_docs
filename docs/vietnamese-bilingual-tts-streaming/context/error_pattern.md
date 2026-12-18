# Error Handling Patterns — vietnamese-bilingual-tts-streaming

> **Scope**: Cơ chế bắt lỗi, fallback, retry và thông báo lỗi đang được dùng trong `../research_docs/`.

## 1. Engine & Router Error Handling (Client TypeScript)

| Pattern | Implementation | Location |
|---------|----------------|----------|
| **Availability Probe Guard** | `isAvailable()` bọc `try/catch` trả về `boolean` (`false` khi timeout hoặc thiếu Web API / server offline), không ném exception làm gãy router | `engines/edge-tts.ts:L16-32`, `engines/vieneu.ts:L14-25`, `engines/kokoro-js.ts:L13`, `engines/piper-wasm.ts:L12` |
| **Init Circuit-Breaker (`initFailed`)** | `KokoroJSEngine` và `PiperWASMEngine` đặt cờ `this.initFailed = true`, reset `this.initPromise = null`, log `console.warn(...)` và re-throw `err` để `selectEngine()` loại khỏi danh sách lần sau | `engines/kokoro-js.ts:L47-51`, `engines/piper-wasm.ts:L37-41` |
| **Fallback Loop** | `EngineRouter.synthesize()` lặp qua danh sách engine đã chấm điểm; nếu engine `i` throw trong `catch (err)` sẽ log warning và thử engine `i+1`; chỉ throw `new Error('All TTS engines failed')` khi toàn bộ đều hỏng | `engine-router.ts:L59-85` |
| **HTTP Non-OK Mapping** | Throw `new Error(\`<engine> error: ${response.status} ${response.statusText}\`)` khi `!response.ok` | `engines/edge-tts.ts:L51`, `engines/vieneu.ts:L41` |

## 2. UI State Error Handling (`TTSPlayer.vue`)

- Dùng union state `PlaybackState = 'idle' | 'loading' | 'playing' | 'paused' | 'error'` (`types.ts:L39`).
- Khi không tìm thấy DOM bài viết hoặc không có `TextSegment`, `play()` throw explicit Vietnamese errors (`'Không tìm thấy nội dung bài viết'`, `'Không có nội dung để đọc'` — `TTSPlayer.vue:L168,174`) rồi bắt ở `catch (err)` (`L179`, `L290`) để cập nhật UI status error.
- Autoplay error từ `audioElement.play()` bị nuốt nhẹ bằng `.catch(() => { ... })` (`TTSPlayer.vue:L351`) do browser autoplay policy.

## 3. Server / Edge Proxy Error Payloads

| Layer | HTTP Status | Response Body | File |
|-------|-------------|---------------|------|
| **Input Validation** | `400 Bad Request` | `{ "error": "Text is required" }` / `{ "error": "Text too long (max 5000 chars)" }` | `api/tts.ts:L49-52`, `server/edge-tts-proxy.{ts,mjs}:L71-80,177-186` |
| **Route Not Found** | `404 Not Found` | `{ "error": "Not found" }` | `api/tts.ts:L96`, `server/edge-tts-proxy.{ts,mjs}:L102,246` |
| **Synthesis / Internal Failure** | `500 Internal Server Error` | `{ "error": err.message \|\| "TTS synthesis failed" }` | `api/tts.ts:L89-92`, `server/edge-tts-proxy.{ts,mjs}:L95-97,233-242` |
| **Retry & Request Deduplication** | Exponential-linear backoff | `edge-tts-proxy.mjs` retry 3 lần với delay `1500 * attempt` ms (`L64-85`), gộp request trùng key qua `pendingRequests` (`L206-237`) | `server/edge-tts-proxy.mjs:L64-85,206-237` |

## 4. Custom Error Hierarchy & Missing Patterns

- **NOT DETECTED**: Không có custom `Error` subclass (ví dụ `AudioRangeFetchError`, `ManifestValidationError`, `LlmPreprocessError`) trong `../research_docs/`.
- **Gaps cần bổ sung trong implementation mới**:
  1. **HTTP `206`/`416`/`404` & Worker Crash Recovery**: Player Wasm mới cần xử lý graceful fallback sang `EngineRouter` nếu pre-baked `.opus` hoặc `audio-manifest.json` chưa có / lỗi mạng, và phục hồi khi `ogg-opus-decoder` Worker hoặc `AudioWorklet` gặp lỗi decode.
  2. **Python Offline Pipeline Fault Tolerance**: Cần checkpoint per-part / per-chunk (`--resume`), timeout/retry có jitter cho OpenAI-compatible LLM, fallback sang NLP cục bộ khi API key/endpoint offline, và tự dọn VRAM GPU (`del model; torch.cuda.empty_cache()`) trong `finally` giữa các phase.
