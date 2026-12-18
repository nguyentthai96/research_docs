---
type: srs
change: vietnamese-bilingual-tts-streaming
date: 2026-12-17
classification: EXTEND-SPLIT
version: "1.0"
---

# Software Requirements Specification (SRS) — vietnamese-bilingual-tts-streaming

> **Change**: `vietnamese-bilingual-tts-streaming` · **Type**: `EXTEND-SPLIT` · **Flow**: `Command` (Offline CLI) + `Query` (Client Stream) · **Target**: `../research_docs/` (80 bài MD, `228,667` từ, VitePress `^1.6.4`)

---

## 1. Functional Requirements Chi Tiết

### 1.1 Track 1 — Offline Preprocessing, LLM & Glossary (FR-001 – FR-004, FR-016)
- **FR-001**: `markdown_ast.py` MUST đọc `.md` từ `../research_docs/` (bỏ frontmatter YAML, fenced code blocks, công thức thuần ký hiệu, URL trần), gán `blockId` xác định theo thứ tự block và chia các bài `> 30 phút` (`> 4,650 từ` @ `155 wpm`) tại ranh giới `H2` (fallback `H3` nếu 1 mục `H2` vượt 30 phút) thành mảng `parts[]` để đạt ~`101` parts trên `80` bài.
- **FR-002**: `preprocessor.py` MUST hỗ trợ kết nối Primary LLM qua chuẩn OpenAI-compatible HTTP client sử dụng `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` nạp từ `.env`; thực hiện gắn thẻ `<en>...</en>`, mở rộng toán/viết tắt (`O(n log n)`, `P95`, số đọc tiếng Việt), giải nghĩa ngữ cảnh dựa trên `../research_docs/shared/tts-glossary.json` (`120 TPS`, `CAP`), và cache theo SHA-256 block.
- **FR-003**: `intro_generator.py` MUST tự động sinh kịch bản `intro_dialogue` dài `20–30 giây` (`3–4` lượt thoại 2 giọng `male_host` / `female_narrator`) cho `partIndex === 0` của mỗi bài viết, đánh dấu `type: "intro_dialogue"` và `blockId: null` trong `timestamps.json`.
- **FR-004**: `nlp_fallback.py` MUST cung cấp đường chạy dự phòng không cần LLM (kế thừa từ `shared/tts-glossary.json` + regex viết tắt + nhận diện âm tiết tiếng Việt/tiếng Anh). `soe-vinorm` MUST NOT cài chung vào `.venv` của `vieneu` do xung đột `onnxruntime<1.20.0` vs `>=1.20.0` (chỉ chạy qua subprocess riêng nếu được bật).
- **FR-016**: `../research_docs/.gitignore` MUST bổ sung `.env`, `.env.*`, `!.env.example` và `../research_docs/.env.example` MUST liệt kê đầy đủ key placeholder mà không chứa secret thật.

### 1.2 Track 1 — Multi-Voice TTS, Alignment, Loudnorm & Manifest v2.1 (FR-005 – FR-010, FR-015)
- **FR-005**: `tts_engine.py` MUST dùng `VieNeu-TTS-v3-Turbo` (48 kHz, Apache 2.0, `sea-g2p`) với giọng Nam trầm (`Anh Khôi` / `Minh Quân Pro`) cho `Heading H1–H3`, `Tóm tắt`, `[!WARNING]`, `[!IMPORTANT]` và giọng Nữ (`Mai Anh` / `Ngọc Huyền`) cho `Body`, `Ví dụ`, `[!TIP]`; chèn silence `450ms` (cùng vai), `650–800ms` (chuyển vai/mục), `900ms` (sau `intro_dialogue`).
- **FR-006**: Pipeline MUST hỗ trợ chạy tuần tự bảo vệ 4 GB VRAM (`max_batch_size <= 8` → `free_cuda()` xóa model + `torch.cuda.empty_cache()` trước khi nạp aligner), fallback CPU ONNX `precision="fp32"` (tuyệt đối không bật `int8` khi CPU thiếu AVX-VNNI), và hỗ trợ `--resume` per-part checksum.
- **FR-007**: `aligner.py` MUST sử dụng `torchaudio.pipelines.MMS_FA` trên chunk `<= 25s` với ánh xạ token tiếng Việt không dấu Latin (`a–z`, `'`) và khôi phục về từ gốc Việt–Anh trong `timestamps.json`. (Loại bỏ `Qwen3-ForcedAligner-0.6B` theo kết quả Spike 0).
- **FR-008**: `audio_stitcher.py` MUST chuẩn hóa mỗi utterance trước ghép về `-16.0 LUFS` (`TP = -1.5 dBFS`) qua two-pass `ffmpeg loudnorm` để cân bằng âm lượng Nam–Nữ không clipping.
- **FR-009**: `opus_packager.py` MUST nén sang Ogg Opus (`24 kbps` hoặc `32 kbps` VBR, 48 kHz), phân tích Ogg page granules để ghi `part-NN.seek.json` (có `initByteEnd` + `points[]`) và `part-NN.timestamps.json`.
- **FR-010**: `opus_packager.py` MUST cập nhật `public/audio/audio-manifest.json` Schema `v2.1` hỗ trợ `baseUrl` cấu hình được (Git static hoặc R2) và `parts[]` cho bài `> 30 phút`.
- **FR-015**: Toàn bộ mã nguồn mới của ứng dụng MUST đặt gọn trong `../research_docs/` (`scripts/audio_pipeline/`, `shared/`, `.vitepress/`) khi tiến hành pha implement.

### 1.3 Track 2 — VitePress Integration & Wasm Client Streaming (FR-011 – FR-014, FR-017 – FR-018)
- **FR-011**: `../research_docs/.vitepress/plugins/tts-block-ids.ts` MUST gắn `data-tts-block` lên DOM HTML tại build time khớp chính xác `blockId` của `markdown_ast.py`.
- **FR-012**: `RangeStreamer` MUST chỉ fetch `manifest` + `seek.json` + `timestamps.json` + `initByteEnd` + `15–30s` đầu tiên via HTTP `Range: bytes=...`, prefetch lookahead `>= 10s`, hỗ trợ seek tức thì theo `seek.json`, auto-next sang `Part N+1`, và xử lý graceful khi server không trả `206`.
- **FR-013**: `OpusDecoderWorker` (`ogg-opus-decoder`) + `AudioWorklet` RingBuffer + `@soundtouchjs/audio-worklet` MUST giải mã off-main-thread và thay đổi tốc độ `0.75x – 2.0x` không méo cao độ.
- **FR-014**: `TTSPlayer.vue` MUST ưu tiên Pre-baked Opus Streaming khi trang có trong `audio-manifest.json`, hiển thị selector `Part 1 / N`, badge riêng cho `intro_dialogue` (`blockId: null` không scroll/highlight), click-to-seek DOM, và tự động fallback về `EngineRouter` sẵn có khi miss manifest hoặc lỗi stream.
- **FR-017**: `indexeddb-cache.ts` MUST lưu cache có giới hạn `cacheMaxSizeMB` (LRU eviction) cho `seek.json` / `timestamps.json` / Opus byte chunks với cơ chế dọn an toàn khi quota đầy.
- **FR-018**: `../research_docs/.vitepress/config.mts` MUST cấu hình build Vite/Worker và bảo vệ toàn bộ code Web Audio/Worker phía sau client guard để `npm run docs:build` (Node 24, `base: '/research_docs/'`) pass hoàn toàn.

---

## 2. Non-Functional Requirements

| NFR-ID | Category | Target | Verification |
|--------|----------|--------|--------------|
| NFR-001 | Local VRAM Peak | TTS `< 1.5 GiB` reserved; `MMS_FA` chunked `< 2.7 GiB` reserved trên GTX 1650 (`3.63 GiB` usable) | Telemetry log Spike 0 & `nvidia-smi` / `max_memory_reserved()` |
| NFR-002 | Offline Batch RTF | CUDA GTX 1650 `RTF <= 0.25` (80 bài `24.59h` xong trong `<= 6h`; đo được `RTF 0.181` ≈ `4.45h`) | Benchmark CLI metrics log |
| NFR-003 | CPU Fallback Portability | CPU ONNX `fp32` `RTF < 1.0` trên `i7-9750H` (đo được `0.804`) và MacOS M1; không lỗi garbled `int8` | Smoke test `--device cpu` |
| NFR-004 | Streaming TTFA & Seek | Phát chunk đầu `< 400ms`, tua bất kỳ đoạn nào `< 250ms` không reload file | Playwright / Network timing trace (HTTP `206`) |
| NFR-005 | Storage Footprint | `24 kbps` VBR `~176–190 KB/phút` (`~254–275 MB` toàn bộ 80 bài); hỗ trợ offload R2 via `baseUrl` | Kiểm tra dung lượng `public/audio/` sau build |
| NFR-006 | Loudness & Signal Quality | `-16.0 LUFS ± 0.5 LU`, True Peak `<= -1.0 dBFS`, 0 clipped samples | `ffmpeg loudnorm` report & WAV peak inspect |
| NFR-007 | Pitch & Bilingual Clarity | AudioWorklet đổi tốc độ `0.75x–2.0x` không méo tiếng; thuật ngữ glossary bọc `<en>...</en>` `>= 95%` | A/B audio inspection & glossary unit test |
| NFR-008 | Part Duration Bound | `100%` parts trên 80 bài `<= 30 phút` (cắt sạch ở `H2`/`H3`) | Unit test kiểm toàn bộ 80 file `.md` |
| NFR-009 | Security & Build | 0 API keys trong Git/manifest/logs; `npm run docs:build` pass trên Node 24 | `rg` audit & VitePress build CI check |
