# Integration Test Report — vietnamese-bilingual-tts-streaming

_Updated on 2026-12-22 (`v2.0` Bilingual Sanitizer & Re-synthesis)_
_Target Project: `../research_docs/` (VitePress `^1.6.4`, Python 3.12 `uv`)_
_LLM Upstream (Used for Cached Semantic `<en>` Tagging): `http://127.0.0.1:8045/v1` (`OPENAI_MODEL=gemini-4-hydrogen-xhigh`, `OPENAI_BATCH_MODEL=gemini-4-hydrogen-low`)_
_HTTP Streaming Server Verified: `http://127.0.0.1:4173/research_docs/` (`vitepress preview`)_

## Summary

| Metric | Value |
|--------|-------|
| Pytest Suite (Latest Run) | `12 passed, 2 skipped` (`5.05s`; `test_it01`/`test_it01b` skipped vì proxy `127.0.0.1:8045` đang offline) |
| Live LLM Preprocessed Articles (`preprocessedBy: "llm"`, `preprocessingVersion: "v2.0"`) | 6 / 6 (`55.25` phút audio tổng · `9.31 MiB` / `9,763,988` bytes Opus @ 48 kHz) |
| VitePress Production Build (`docs:build`) | PASS (`64.48s`) |
| Browser Console (Playwright `v2.0` Verification) | `0` Errors, `0` Warnings |

---

## Test Results

### IT-01 — OpenAI-Compatible Live Endpoint (`http://127.0.0.1:8045/v1`) & Circuit Breaker

- **Live Dual-Tier Verification (`test_it01_env_local_loaded_and_live_llm_succeeds`, `test_it01b_invalid_token_circuit_breaker`)**:
  - Đã PASS thực tế ở phiên tích hợp trước khi máy khởi động lại; ở lần chạy pytest mới nhất sau nâng cấp `v2.0`, 2 test live được đánh dấu `SKIPPED` tự động do cổng `127.0.0.1:8045` đang offline.
  - _Kinh nghiệm vận hành proxy `xhigh`_: Vì model `-xhigh` dùng nhiều `reasoning_tokens` nên bỏ giới hạn `max_tokens` (tránh `finish=length` rỗng), tắt SDK auto-retry (`max_retries=0` trên `OpenAI(...)`) và tách `OPENAI_BATCH_MODEL=gemini-4-hydrogen-low` (`~3.5s/batch`) cho batch body trong khi giữ `gemini-4-hydrogen-xhigh` cho `intro_dialogue`.
  - Bổ sung bắt `APIConnectionError` vào circuit breaker trong `scripts/audio_pipeline/audio_pipeline/preprocessor.py`.

---

### IT-01B — Deterministic `v2.0` Bilingual Sanitizer & Glossary Separation (`test_sanitizer_strips_icons_edge_hacks_digits_and_acronyms`)

- **Audit phát âm trên `guides/tts-research/vietnamese-tts-research` (166 blocks)**:
  1. Emoji `🧠` trong `"2.5 🧠 Vietnamese-Specific"` được `sea_g2p.Normalizer` tự loại bỏ (benchmark GPU không crash), nhưng cụm gạch nối `"Vietnamese-Specific"` làm giảm điểm alignment MMS-FA (`0.435` → tăng lên `0.542`/`0.640` sau khi tách) và từ `"SOTA"` đọc dính âm `"sô-đa"`.
  2. Nguyên nhân gốc lớn nhất: `shared/tts-glossary.json` (`tech_dictionary` dành cho Edge-TTS tiếng Việt như `"TTS": "tê-tê-ét"`, `"WASM": "wát-xơm"`, `"API": "ây-pê-ai"`, `"G2P": "gê-hai-pê"`, `"SSML": "ét-ét-em-eo"`, `"NLP": "en-eo-pê"`, `"UX": "u-ét"`) bị bơm vào `glossary_hints` của LLM khiến 53 blocks trong 4 bài TTS đọc lệch sang phiên âm bồi tiếng Việt hoặc âm ngoại lai lỗi qua `sea-g2p`.
  3. Từ viết tắt không cách âm trong `<en>` (`DOM`, `UI`, `UX`, `ONNX`, `SOTA`, `LACI`, `ACL`, `ASR`, `EMNLP`, `CAM`, `IT`, `WSOLA`), chữ số trong `<en>` (`82M`, `G2P`, `0.6B`, `Float32`, `wav2vec2`, `K8s`, `F5`, `H2`, `R2`), và tên file chứa dấu chấm (`TTSPlayer.vue`, `FPT.AI`) gây phát âm sai.
- **Biện pháp đã kiểm chứng**:
  - Tách map `vieneu_overrides` riêng trong `shared/tts-glossary.json` (`schemaVersion: "1.1"`), giữ nguyên `tech_dictionary` và `english_pronunciation` cho Edge-TTS fallback trên trình duyệt.
  - Bổ sung `scripts/audio_pipeline/audio_pipeline/sanitizer.py` (`PROMPT_VERSION = "v2.0"`) loại bỏ icon trang trí, khử Edge-TTS hacks, tách chữ viết tắt thành ký tự rời, đọc chữ số trong `<en>` sang tiếng Việt tự nhiên, chuyển `.vue/.ts/.js/.mjs/.py/.ai` thành `chấm ...`, tách gạch nối/CamelCase, và đồng bộ `strip_markup_words` trong `aligner.py` + `TTSPlayer.vue`.
  - Sau migrate toàn bộ `558` blocks + `6` intros `v2.0`: `hacks=0`, `icons=0`, `dots_hyph=0`, `unspaced_acr=0`. ✅ PASS (`pytest`: `test_sanitizer_strips_icons_edge_hacks_digits_and_acronyms`).

---

### IT-02 — Unreachable LLM Endpoint Timeout Fallback (`test_it02_unreachable_llm_timeout_fallback`)

- **Request**: `http://127.0.0.1:19999/v1` (`timeout=1.0s`).
- **Response**: Degrade sạch về `nlp_fallback`, giữ `<en>latency</en>`. ✅ PASS

---

### IT-03 — Invalid Inputs & Corrupted Ogg Framing (`test_it03_invalid_inputs_and_corrupted_ogg_error`)

- Missing markdown article raises `FileNotFoundError`; malformed Ogg stream raises `ValueError("Invalid OggS framing...")`. ✅ PASS

---

### IT-04 — Real GPU Synthesis (`GTX 1650`) & Manifest `v2.1` Integrity (`v2.0` Audio)

- **Execution (`--article ... --resume --bitrate 24 --device cuda`)** cho toàn bộ 6 bài sau nâng cấp sanitizer `v2.0`:

| Slug | `preprocessedBy` | `preprocessingVersion` | Duration | Opus Size | Cues |
|---|---:|---:|---:|---:|---:|
| `guides/tts-research` | `llm` | `v2.0` | `152.0s` | `434.4 KB` | `32` |
| `guides/tts-research/tts-hybrid-architecture` | `llm` | `v2.0` | `566.9s` | `1591.4 KB` | `137` |
| `guides/tts-research/vietnamese-tts-research` | `llm` | `v2.0` | `808.4s` | `2304.4 KB` | `170` |
| `guides/tts-research/vietnamese-bilingual-tts-models-playbook` | `llm` | `v2.0` | `1205.9s` | `3575.2 KB` | `119` |
| `guides/rag_kag_evaluation_guide` | `llm` | `v2.0` | `473.4s` | `1323.0 KB` | `110` |
| `solid-principles` | `llm` | `v2.0` | `108.5s` | `306.8 KB` | `22` |

- **`test_it04_prebaked_manifest_and_ffprobe_integrity`**: ✅ PASS (trong tổ hợp `12 passed, 2 skipped` · `5.05s`).
  - `schemaVersion == "2.1"`, SHA-256 & byte size khớp 100%, `ffprobe` xác nhận `opus` @ `48000 Hz`, mọi `partIndex == 0` có `intro_dialogue` >= 2 turns với `blockId === null`.

---

### IT-05 — Multi-Part `> 30 Phút` Split Contract & Corpus Dry-Run

- `81` bài Markdown chia thành `105` parts, mỗi part `<= 27.92 phút` (`< 30m`), `papers/06_cluster_aware_anomaly.md` chia `6` parts hợp lệ Schema `v2.1`. ✅ PASS

---

### IT-06 — Live HTTP Range Server Assertions

- `200 OK` cho `audio-manifest.json`, `seek.json`, `timestamps.json`, và `206 Partial Content` theo từng byte bucket của `part-00.opus` (cùng `416` out-of-range & `404` missing asset). ✅ PASS

---

### IT-07 — Playwright Chromium Real Playback (`v2.0` Verification)

- **Fixes Resolved Prior & Preserved**:
  1. **Vite Worklet Inlining (`Unable to load a worklet's module`)**: Cấu hình `vite.build.assetsInlineLimit` không inline `*processor*` để xuất ra file `.js` độc lập trong `assets/`.
  2. **Vue SSR Hydration Mismatch**: Bọc `<SidebarToggle />`, `<SidebarAutoCollapse />` và `<TTSPlayer />` trong `<ClientOnly>` tại `.vitepress/theme/Layout.vue`.
- **Re-verified on Rebuilt `v2.0` Site (`docs:build` `64.48s` → `docs:preview`)**: ✅ PASS
  - Kiểm thử trực tiếp `guides/tts-research/vietnamese-tts-research`: player khởi động Intro Podcast 2 giọng (`Anh Khôi & Mai Anh`), stream `[206] Partial Content` cho `part-00.opus` (`808.4s` / `13:28`), `0 Errors, 0 Warnings` trên console.
  - Seek trực tiếp vào block `[data-tts-block="b-0011-75d991"]` (`2.5 🧠 Vietnamese-Specific: Công Nghệ & Thư Viện Tối Ưu Giọng Việt`), player chuyển chính xác sang `🎧 Nữ · Nội dung (1:08 / 13:28)` · `🎧 VieNeu HD Opus`.
  - Kiểm tra responsive trên desktop (`1920px`, không overflow ngang) và mobile (`375x812`, player gọn `312px` trong viewport, `0 Errors, 0 Warnings`).

---

## Environment & Git Hygiene

- `.env.local` chứa credentials được `.gitignore` chặn tuyệt đối (`git check-ignore` verified).
- `.cache/audio_pipeline/` và `scripts/audio_pipeline/.venv/` bị loại trừ khỏi Git.
- Không còn file tạm `.playwright-mcp/` hay secret `sk-` rò rỉ trong docs/source.
