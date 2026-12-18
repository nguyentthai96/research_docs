---
type: proposal
change: vietnamese-bilingual-tts-streaming
date: 2026-12-17
classification: EXTEND-SPLIT
transaction_flow: command
---

# Proposal: Vietnamese–English Bilingual Pre-baked TTS & Wasm Streaming Player (`../research_docs/`)

## 1. What & Why

### Problem Statement
Kho tài liệu nghiên cứu `../research_docs/` (VitePress `^1.6.4`, GitHub Pages `/research_docs/`) hiện có **80 bài viết Markdown** (`228,667` từ prose ≈ `24.59 giờ` audio, bài dài nhất `papers/06_cluster_aware_anomaly.md` tới `22,413` từ ≈ `144.6 phút`). Kiến trúc TTS hiện tại trong `../research_docs/.vitepress/tts/` và `TTSPlayer.vue` tồn tại 5 hạn chế cốt lõi cho nhu cầu tự học bài kỹ thuật dài và nghiên cứu song ngữ phi thương mại:

1. **Giật, ngắt quãng & phụ thuộc server live**: `TTSPlayer.vue` (`L227-357`) đọc từng đoạn ngắn qua `EdgeTTSEngine` (`server/edge-tts-proxy.mjs`) hoặc WebSpeech, gây khựng giữa các đoạn và hoàn toàn không đọc mượt khi offline proxy hoặc build tĩnh GitHub Pages.
2. **Đọc sai thuật ngữ tiếng Anh & thiếu mở rộng ngữ cảnh**: Bộ tiền xử lý TS hiện tại (`tech-dictionary.ts`, `bilingual-handler.ts`, `normalizer.ts`) chưa tận dụng LLM/ngữ cảnh để phân biệt các từ mơ hồ (ví dụ `120 TPS`, định lý `CAP`, `O(n log n)`) và chưa gắn `<en>...</en>` đồng bộ với acoustic/G2P model song ngữ hiện đại.
3. **Đọc đều đều, dễ buồn ngủ với bài lý thuyết dài**: Đọc 1 giọng đơn điệu suốt `30–145 phút` gây mệt mỏi; thiếu đoạn dẫn nhập Podcast 2 giọng (~20–30s) khái quát vấn đề và luân phiên giọng Nam/Nữ theo cấu trúc bài (`Heading`/`Warning`/`Summary` vs `Body`/`Example`).
4. **Không tua nhanh tức thì & méo cao độ**: Chưa có Ogg Opus + Seek Index để lazy-load theo HTTP `Range` (`206 Partial Content`), chưa dùng Wasm Worker + `AudioWorklet` + `@soundtouchjs/audio-worklet` giữ nguyên cao độ ở tốc độ `0.75x–2.0x`, và chưa tách phần `<= 30 phút` cho `10/80` bài viết quá dài.
5. **Lỗ hổng cấu hình & thiếu thực nghiệm phần cứng**: File `.env` và `.env.production` đã có trong `../research_docs/` nhưng `.gitignore` chưa chặn `.env*`; đồng thời cần chứng thực trên `GTX 1650 (4 GB VRAM)` + `i7-9750H (no VNNI)` (đã thực hiện xong qua Spike 0).

### Proposed Solution
Áp dụng kiến trúc **`EXTEND-SPLIT`** gồm 2 track kết hợp qua chuẩn hợp đồng **`audio-manifest.json` Schema v2.1** (tài liệu đặc tả đặt trong change này để review trước khi chuyển sang `../research_docs/` triển khai):

- **Track 1 — `offline-bilingual-tts-pipeline` (Python 3.12 `uv` CLI)**:
  - Đọc Markdown AST 80 bài trong `../research_docs/`, gắn `blockId`, chia bài `> 30 phút` tại ranh giới `H2` thành `parts[]` (`101` parts tổng cộng).
  - Dùng **Primary LLM (OpenAI-compatible API cấu hình qua `.env`) + Contextual Tech Glossary dùng chung (`shared/tts-glossary.json`) + backward small NLP fallback** để sinh kịch bản `intro_dialogue` 2 giọng (~20–30s đầu bài, `blockId: null`), chuẩn hóa ký hiệu/toán theo ngữ cảnh và bọc `<en>...</en>`.
  - Chạy **tuần tự giải phóng VRAM** trên `GTX 1650`: `VieNeu-TTS-v3-Turbo` (48 kHz, Apache 2.0, `sea-g2p`, luân phiên giọng Nam trầm `Anh Khôi` ↔ Nữ `Mai Anh`, Spike 0 đo `RTF 0.181`, peak `1.21 GiB` reserved; fallback CPU ONNX `fp32` `RTF 0.804`) → `free_cuda()` → **`torchaudio MMS_FA`** theo chunk ≤ 25s (`RTF 0.033`, `116/116` tokens Việt–Anh; loại `Qwen3-ForcedAligner-0.6B` vì Spike 0 xác nhận OOM `3.38 GB` & thiếu tiếng Việt) → two-pass `ffmpeg loudnorm` `-16.0 LUFS` → đóng gói Ogg Opus `24/32 kbps` VBR (`~176.3 KB/phút` ≈ `~254 MB` ở `24 kbps`) + `seek.json` + `timestamps.json` + `audio-manifest.json` v2.1.
- **Track 2 — `wasm-opus-streaming-player` (VitePress + TypeScript + Wasm)**:
  - Cài VitePress Markdown plugin gắn `data-tts-block` đồng nhất với Python AST.
  - Mở rộng `TTSPlayer.vue` ưu tiên **Pre-baked Opus Streaming** (`RangeStreamer` chỉ tải Header + 15–30s đầu, prefetch lookahead, Web Worker `ogg-opus-decoder`, `AudioWorklet` + `@soundtouchjs/audio-worklet`, hỗ trợ `parts[]` selector, badge `intro_dialogue`, click-to-seek DOM, `TTSCache` LRU) và tự động fallback về `EngineRouter` sẵn có nếu bài chưa pre-bake.

---

## 2. Scope

### In Scope (18 FRs)

| Priority | FRs | Phạm vi |
|----------|-----|---------|
| P0 (Critical) | FR-001, FR-002, FR-003, FR-004 | Markdown AST & H2 split `<= 30m`, Primary OpenAI-compatible LLM preprocessing, `intro_dialogue` 2 giọng, Backward NLP fallback & shared `tts-glossary.json` |
| P0 (Critical) | FR-005, FR-006, FR-007, FR-008 | `VieNeu-TTS-v3-Turbo` multi-voice structural alternation, Sequential 4GB VRAM + ONNX `fp32` CPU fallback, `MMS_FA` bilingual alignment, Two-pass `-16.0 LUFS` normalization |
| P0 (Critical) | FR-009, FR-010, FR-016 | Ogg Opus (`24/32k`) + `seek.json` + `timestamps.json` + `audio-manifest.json` v2.1 (`parts[]`, `baseUrl` R2/Git), bảo mật `.gitignore` `.env*` & `.env.example` |
| P0 (Critical) | FR-011, FR-012, FR-013, FR-014 | VitePress `data-tts-block` plugin, `RangeStreamer` lazy split download, `ogg-opus-decoder` Worker + `AudioWorklet` + `@soundtouchjs/audio-worklet`, nâng cấp `TTSPlayer.vue` + fallback `EngineRouter` |
| P1 (High) | FR-015, FR-017, FR-018 | Di chuyển/đóng gói gọn về `../research_docs/`, IndexedDB LRU Range cache & 206 fallback resilience, VitePress SSR Worker build verification (Node 24) |

### Out of Scope
- Tạo video MP4/HLS hình ảnh (chỉ xử lý audio streaming Ogg Opus; giữ gọn dung lượng và kiến trúc nhẹ).
- Đọc tự động các khối fenced code block hoặc công thức LaTeX thô không có tóm tắt ngữ nghĩa (chỉ tóm tắt ngắn gọn nếu có heading/chú thích hoặc mở rộng inline math đã quy chuẩn).
- Thương mại hóa hoặc xây dựng hệ thống tài khoản/thanh toán Cloudflare R2 Auth (sử dụng public read-only bucket nếu bật `baseUrl` CDN).
- Thay thế hoàn toàn `EngineRouter` cũ (vẫn giữ làm live fallback khi trang mới chưa kịp chạy batch pre-bake).

---

## 3. Files Affected

| File (Relative Path from workspace root) | FRs | Action |
|------------------------------------------|-----|--------|
| `../research_docs/.gitignore` | FR-016 | MODIFY — Bổ sung `.env`, `.env.*`, `!.env.example` |
| `../research_docs/.env.example` | FR-002, FR-016 | NEW — Template `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `AUDIO_CDN_BASE_URL` |
| `../research_docs/shared/tts-glossary.json` | FR-002, FR-004 | NEW (EXTRACT từ `tech-dictionary.ts` / `bilingual-handler.ts`) — Từ điển ngữ cảnh dùng chung TS ↔ Python |
| `../research_docs/scripts/audio_pipeline/{pyproject.toml,cli.py,markdown_ast.py,glossary.py,preprocessor.py,intro_generator.py,nlp_fallback.py,tts_engine.py,aligner.py,audio_stitcher.py,opus_packager.py}` | FR-001..010, FR-015 | NEW — Offline Python 3.12 (`uv`) multi-stage pipeline & tests |
| `../research_docs/.vitepress/plugins/tts-block-ids.ts` | FR-011 | NEW — VitePress Markdown plugin gắn `data-tts-block` |
| `../research_docs/.vitepress/config.mts` | FR-011, FR-018 | MODIFY — Đăng ký plugin `tts-block-ids` & Vite Worker/SSR build config |
| `../research_docs/.vitepress/tts/types.ts` | FR-010, FR-012 | MODIFY — Schema v2.1 interfaces (`AudioManifestV21`, `AudioPartEntry`, `SeekIndex`, `TimestampCue`) |
| `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` | FR-017 | MODIFY — Mở rộng LRU cache cho Opus byte ranges & manifest/seek JSON |
| `../research_docs/.vitepress/tts/preprocessing/{tech-dictionary.ts,bilingual-handler.ts}` | FR-004 | MODIFY — Import dữ liệu từ `shared/tts-glossary.json` thay vì duplicate |
| `../research_docs/.vitepress/tts/streaming/{range-streamer.ts,opus-worker.ts,worklet-player.ts,ring-buffer-worklet.ts}` | FR-012, FR-013, FR-017 | NEW — Client Wasm Ogg Opus HTTP Range streaming + SoundTouch pitch-preserving playback |
| `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | FR-014 | MODIFY — UI Pre-baked Mode, `Part 1..N` selector, badge `intro_dialogue`, click-to-seek, fallback `EngineRouter` |
| `../research_docs/package.json` | FR-013, FR-018 | MODIFY — Thêm `ogg-opus-decoder`, `@soundtouchjs/audio-worklet`, scripts `audio:build` |
| `../research_docs/public/audio/audio-manifest.json` | FR-010, FR-015 | NEW — Manifest v2.1 đầu ra cho các bài đã pre-bake |
