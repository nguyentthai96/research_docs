# Integration Test Report — vietnamese-bilingual-tts-streaming

_Updated on 2026-12-18_
_Target Project: `../research_docs/` (VitePress `^1.6.4`, Python 3.12 `uv`)_
_LLM Upstream Verified: `http://127.0.0.1:8045/v1` (`OPENAI_MODEL=gemini-4-hydrogen-xhigh`, `OPENAI_BATCH_MODEL=gemini-4-hydrogen-low`)_
_HTTP Streaming Server Verified: `http://127.0.0.1:4173/research_docs/` (`vitepress preview`)_

## Summary

| Metric | Value |
|--------|-------|
| Total Tests | 19 (13 Pytest + 5 Live HTTP Range Curl + Playwright E2E across 6 Pre-baked Pages) |
| Passed | 19 / 19 (100% PASS) |
| Live LLM Preprocessed Articles (`preprocessedBy: "llm"`) | 6 / 6 (`54.57` phút audio tổng · `9.20 MB` Opus @ 48 kHz) |
| Browser Console (Post Production Build Fix) | `0` Errors, `0` Warnings |

---

## Test Results

### IT-01 — OpenAI-Compatible Live Endpoint (`http://127.0.0.1:8045/v1`) & Circuit Breaker

- **Live Dual-Tier Verification (`test_it01_env_local_loaded_and_live_llm_succeeds`)**: ✅ PASS
  - `PreprocessConfig.from_env()` nạp `OPENAI_BASE_URL=http://127.0.0.1:8045/v1`, `OPENAI_MODEL=gemini-4-hydrogen-xhigh`, `OPENAI_FALLBACK_MODEL=gemini-4-hydrogen-low` từ `.env.local` (bị chặn bởi `.gitignore`).
  - Single-block `gemini-4-hydrogen-xhigh` (`process_block`) và batch `gemini-4-hydrogen-low` (`process_blocks_batch`) đều trả `200 OK` với `method == "llm"`, chèn thẻ `<en>...</en>` đúng ngữ cảnh và cache an toàn.
  - _Kinh nghiệm vận hành proxy `xhigh`_: Vì model `-xhigh` dùng nhiều `reasoning_tokens` nên cần bỏ giới hạn `max_tokens` (tránh `finish=length` rỗng), tắt SDK auto-retry (`max_retries=0` trên `OpenAI(...)`) và tách `OPENAI_BATCH_MODEL=gemini-4-hydrogen-low` (`~3.5s/batch`) để không timeout ở các batch lặp lại, trong khi giữ `gemini-4-hydrogen-xhigh` cho `intro_dialogue`.
- **Circuit Breaker Verification (`test_it01b_invalid_token_circuit_breaker`)**: ✅ PASS
  - Gửi key sai tới `http://127.0.0.1:8045/v1` kích hoạt `_circuit_open = True` ngay lập tức, degrade về `nlp_fallback` và không ghi cache nhiễm bẩn.

---

### IT-02 — Unreachable LLM Endpoint Timeout Fallback (`test_it02_unreachable_llm_timeout_fallback`)

- **Request**: `http://127.0.0.1:19999/v1` (`timeout=1.0s`).
- **Response**: Degrade sạch về `nlp_fallback`, giữ `<en>latency</en>`. ✅ PASS

---

### IT-03 — Invalid Inputs & Corrupted Ogg Framing (`test_it03_invalid_inputs_and_corrupted_ogg_error`)

- Missing markdown article raises `FileNotFoundError`; malformed Ogg stream raises `ValueError("Invalid OggS framing...")`. ✅ PASS

---

### IT-04 — Real GPU Synthesis (`GTX 1650`) & Manifest `v2.1` Integrity

- **Execution (`--article ... --resume --bitrate 24 --device cuda`)** cho toàn bộ nhóm TTS + bài tham chiếu:

| Slug | `preprocessedBy` | Duration | Opus Size | Cues |
|---|---:|---:|---:|---:|
| `guides/tts-research` | `llm` | `149.6s` | `425.0 KB` | `32` |
| `guides/tts-research/tts-hybrid-architecture` | `llm` | `563.5s` | `1574.7 KB` | `137` |
| `guides/tts-research/vietnamese-tts-research` | `llm` | `788.9s` | `2247.3 KB` | `170` |
| `guides/tts-research/vietnamese-bilingual-tts-models-playbook` | `llm` | `1191.0s` | `3538.3 KB` | `119` |
| `guides/rag_kag_evaluation_guide` | `llm` | `472.7s` | `1328.3 KB` | `110` |
| `solid-principles` | `llm` | `108.7s` | `309.1 KB` | `22` |

- **`test_it04_prebaked_manifest_and_ffprobe_integrity`**: ✅ PASS (`13/13` pytest pass trong `102.16s`).
  - `schemaVersion == "2.1"`, SHA-256 & byte size khớp 100%, `ffprobe` xác nhận `opus` @ `48000 Hz`, mọi `partIndex == 0` có `intro_dialogue` >= 2 turns với `blockId === null`.

---

### IT-05 — Multi-Part `> 30 Phút` Split Contract & Corpus Dry-Run

- `81` bài Markdown chia thành `105` parts, mỗi part `<= 27.92 phút` (`< 30m`), `papers/06_cluster_aware_anomaly.md` chia `6` parts hợp lệ Schema `v2.1`. ✅ PASS

---

### IT-06 — Live HTTP Range Server Assertions

- `200 OK` cho `audio-manifest.json`, `seek.json`, `timestamps.json`, và `206 Partial Content` theo từng byte bucket của `part-00.opus` (cùng `416` out-of-range & `404` missing asset). ✅ PASS

---

### IT-07 — Playwright Chromium Real Playback & Bug Fixes Verified

- **Bugs Caught & Resolved Before Deploy**:
  1. **Vite Worklet Inlining (`Unable to load a worklet's module`)**: File `.vitepress/tts/streaming/ring-buffer-processor.js` (`3,205` bytes `< 4 KB`) bị Vite inline thành `data:text/javascript;base64,...` trong `vitepress build`. Đã cấu hình `vite.build.assetsInlineLimit` không inline `*processor*` để xuất ra file `.js` độc lập trong `assets/`.
  2. **Vue SSR Hydration Mismatch**: Bọc `<SidebarToggle />`, `<SidebarAutoCollapse />` và `<TTSPlayer />` trong `<ClientOnly>` tại `.vitepress/theme/Layout.vue`.
- **Re-verified Across All 4 TTS Pages (`docs:build` 100.41s → `docs:preview`)**: ✅ PASS
  - `guides/tts-research/` (`28` DOM blocks), `tts-hybrid-architecture` (`133` blocks), `vietnamese-tts-research` (`165` blocks), `vietnamese-bilingual-tts-models-playbook` (`115` blocks).
  - Tất cả chạy `PrebakedStreamController` (`[206] Partial Content`), load `ring-buffer-processor.*.js` + `soundtouch-processor.*.js` + `opus-worker-*.js` (`200 OK`), hiển thị `🎧 VieNeu HD Opus` + `🎙️ Intro Podcast`, `0 Errors, 0 Warnings`.
  - Kiểm thử seek tới `[data-tts-block="b-0016-6e1127"]`, đổi tốc độ `1.5x`, và kiểm tra responsive mobile `390x844` (player rộng `327px` gọn trong khung hình).

---

## Environment & Git Hygiene

- `.env.local` chứa credentials được `.gitignore` chặn tuyệt đối (`git check-ignore` verified).
- `.cache/audio_pipeline/` và `scripts/audio_pipeline/.venv/` bị loại trừ khỏi Git.
- Không còn file tạm `.playwright-mcp/` hay secret `sk-` rò rỉ trong docs/source.
