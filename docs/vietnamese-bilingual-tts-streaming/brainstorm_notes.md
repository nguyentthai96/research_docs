---
type: brainstorm_notes
change: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
target_repo: ../research_docs
selected_direction: "Hybrid A+C: VieNeu-TTS-v3-Turbo Multi-Voice (Podcast Intro + Role-Alternating Body) + OpenAI-Compatible LLM + Backward Small NLP Fallback + <=30m Chapter Parts + Python Pipeline (Optional Rust/PyO3 DSP) + Wasm Opus Streaming"
pre_flow: "Batch Offline Pre-generation CLI -> Static/R2 Range Streaming"
pre_feature_type: "NEWBUILD (Pipeline & Streaming Core) + EXTEND (TTSPlayer.vue)"
status: complete
---

# Brainstorm Notes: `vietnamese-bilingual-tts-streaming`

> Tài liệu ghi nhận quá trình brainstorm chuyên sâu (Mode 3 — sau `/wf_feature_research`), đối chiếu phần cứng thực tế trên máy Ubuntu (`i7-9750H`, `GTX 1650 4GB`, `23GiB RAM`) và Mac M1, các quyết định thiết kế về Multi-Voice chống buồn ngủ, từ điển đọc theo ngữ cảnh, tách bài > 30 phút, và lựa chọn ngôn ngữ triển khai Python vs Rust cho `../research_docs`.

---

## 1. Thông tin & Bối cảnh (Context)

- **Nguồn tri thức nền tảng**: 8 file nghiên cứu từ `openspec/research/vietnamese-bilingual-tts-streaming/` (54/54 URLs xác thực `HTTP 200 OK`).
- **Kho tài liệu mục tiêu (`../research_docs`)**: 80 bài viết Markdown (~228,667 từ prose ≈ 24.59 giờ audio; bài dài nhất 22,412 từ ≈ 144.6 phút).
- **Mục đích sử dụng**: Nghiên cứu & tự học tập phi thương mại — ưu tiên **độ hay, mượt mà, nhấn nhá thu hút, chống buồn ngủ** cho bài viết lý thuyết dài, phát âm **tiếng Việt + tiếng Anh chuẩn âm tiết** và nghe không ngắt quãng trên trình duyệt.
- **Kết quả đo thực tế môi trường Ubuntu phát triển hiện tại**:
  - **OS / Tools**: Ubuntu 24.04.4 LTS, Python `3.12.3`, `uv`, `ffmpeg 6.1.1`, `ollama`, `rustc 1.99.0` / `cargo`, `node v26.14.0`, `pnpm`.
  - **CPU**: `Intel Core i7-9750H` (6C/12T), flags `avx2 fma` (**KHÔNG có `avx512_vnni` / `avx_vnni`** → không dùng ONNX `int8` trên CPU này vì thiếu VNNI sẽ gây vỡ âm; CPU fallback bắt buộc dùng `fp32`).
  - **GPU**: `NVIDIA GeForce GTX 1650` (**4,096 MiB VRAM**, Driver `595.99.02`, CUDA `13.2`).
  - **RAM / Disk**: `23 GiB` total (`~7.7 GiB` available), Disk trống `35 GB`.
- **Cảnh báo bảo mật phát hiện ở `../research_docs`**: `.gitignore` hiện tại **chưa ignore `.env` / `.env.*`**. Bắt buộc bổ sung `.env` vào `.gitignore` trước khi cấu hình `OPENAI_API_KEY` thực tế.

---

## 2. Câu hỏi & Quyết định đã thống nhất (Questions Asked & Answers)

- **Q1 (Kiểm tra phần cứng Ubuntu & Model TTS cho mục đích phi thương mại):**
  - *Phân tích*: Với **4 GB VRAM** của `GTX 1650`, `VieNeu-TTS-v3-Turbo` chỉ chiếm **~1.1 GB VRAM** (CUDA PyTorch) và cho âm thanh **48 kHz** + `sea-g2p` đọc song ngữ Việt–Anh mượt nhất. Trong khi đó `F5-TTS-VN` cần 4–5 GB VRAM (rất dễ `CUDA OOM` trên card 4GB nếu quên tắt auto-Whisper `ref_text`) và dễ bị drift trên văn bản dài; `ViZipvoice` nhẹ (~1–1.5 GB VRAM, 123M) nhưng character tokenizer dễ lệch từ IT tiếng Anh bất quy tắc.
  - *Kết luận*: Chọn **`VieNeu-TTS-v3-Turbo`** làm lõi chính (kèm Spike 0 test nghe đối chứng với `F5-TTS-VN` trên Mac M1/GPU và `ViZipvoice` nếu muốn kiểm nghiệm thực tế). Chạy tuần tự từng giai đoạn (Preprocess → TTS → Aligner) để không tràn 4 GB VRAM và ~7.8 GB RAM trống.

- **Q2 (Tách bài dài > 30 phút thành nhiều Audio Parts):**
  - *Đo đạc thực tế trên `../research_docs`*: Có **10 / 80 bài > 30 phút** (từ 30.6 đến 144.6 phút). Khi tự động cắt theo ranh giới **Heading `H2`** (mỗi phần ≤ 30 phút), toàn kho 80 bài cho ra **101 Audio Parts**.
  - *Quyết định*: Mỗi Part ≤ 30 phút đóng gói thành 1 luồng `.opus` (~5.2 MB @24kbps) + `.seek.json` + `.timestamps.json`, hiển thị theo mục lục các Phần trên `TTSPlayer.vue` để người nghe học dần từng phần và tự động chuyển tiếp mượt mà.

- **Q3 (Cơ chế tiền xử lý song ngữ, mở rộng viết tắt theo ngữ cảnh & Chống buồn ngủ):**
  - *Quyết định*:
    1. **Primary Preprocessor via OpenAI-Compatible API Server**: Kết nối chuẩn OpenAI SDK (`OPENAI_BASE_URL`, `OPENAI_API_KEY` từ `.env`, `OPENAI_MODEL` — hỗ trợ server Antigravity cục bộ lẫn Ollama/vLLM OpenAI `/v1`).
    2. **Contextual Tech Glossary (Từ điển đọc theo ngữ cảnh + LLM)**: Xây dựng bộ từ điển JSON có `context_hints` và `reading_mode` (ví dụ `"120 tps"` đọc rõ ngữ cảnh `"một trăm hai mươi tơ-pờ-ét"` hoặc `"120 giao dịch mỗi giây"`, `"CAP"` → `"định lý <en>C A P</en>"`, `"O(n log n)"` → văn nói rõ nghĩa). Dùng làm ngữ cảnh prompt cho Primary LLM VÀ lookup cho Backward Fallback.
    3. **Backward NLP Fallback (Model nhỏ độ chính xác cao khi API lỗi/offline)**: Kết hợp **`soe-vinorm`** + **Vietnamese Syllable Phonotactics** (loại từ không hợp lệ âm vị Việt) + **Small Contextual NLP (`underthesea` POS/NER hoặc `fastText` / Local Ollama 1.5B)** để phân giải các từ đồng hình giao thoa (`log`, `pin`, `ram`, `in`, `go`...).
    4. **Multi-Voice Podcast & Role-Alternating (Kết hợp Hướng A + C)**:
       - **Mở đầu mỗi bài / mỗi Part (~20–30 giây đầu)**: Primary LLM tự động viết kịch bản **đối thoại dẫn nhập 2 giọng Nam–Nữ** kiểu podcast (tóm tắt bài/phần sắp nghe giải quyết bài toán gì, tạo hứng thú chống buồn ngủ). Gán `type: "intro_dialogue"` (`blockId: null`) để không làm lệch DOM highlight.
       - **Thân bài (Luân phiên thuần cấu trúc)**: **Giọng Nam Trầm (`HOST_MALE`)** đọc Heading H1–H3, Tóm tắt có sẵn trong bài, `[!WARNING]`/`[!IMPORTANT]` và câu dẫn chuyển mục/bảng; **Giọng Nữ Truyền Cảm (`NARRATOR_FEMALE`)** đọc nội dung giải thích chi tiết, ví dụ, liệt kê, `[!TIP]`.
       - **Chống lệch tông & chống buồn ngủ (`MagpieTTS-LF`, `LACI`, `CAM`, `PauseSpeech`, `LP-TTS-Bench`)**: Chuẩn hóa **riêng từng giọng về `-16 LUFS` trước khi ghép**, chèn khoảng nghỉ chuyển vai **650–800 ms room-tone (`-60 dBFS`)**, nghỉ mệnh đề **180–250 ms**, dùng **Bilingual Master Prompts** giàu biến thiên cao độ (kiểu giảng viên/podcast), và LACI sanity check để retry nếu chunk bị nuốt chữ/tụt tông.

- **Q4 (Nơi lưu tài liệu OpenSpec & Lựa chọn Python vs Rust):**
  - *Vị trí lưu*: Tạo `brainstorm_notes.md` và hoàn thiện bộ tài liệu thiết kế/OpenSpec tại workspace hiện tại trước, sau khi hoàn tất sẽ **move toàn bộ sang repo `../research_docs`** (và toàn bộ code thực thi sẽ viết thẳng vào `../research_docs`).
  - *Python vs Rust*: Phân tích chi tiết tại Mục 4 bên dưới.

---

## 3. Các hướng đã cân nhắc (Approaches Considered)

### Approach 1: 1 Giọng Giảng Viên + Prosody Director (Hướng A)
- **Pros**: Đơn giản khi ghép âm (không phải match LUFS giữa 2 giọng), dùng 1 Master Prompt duy nhất.
- **Cons**: Nghe bài lý thuyết dài 30 phút vẫn dễ bị đều tai ở những đoạn liệt kê/chuyển mục dài.

### Approach 2: F5-TTS-VN trên Mac M1 (`f5-tts-mlx`) / Ubuntu GPU (Hướng B)
- **Pros**: Hơi thở và cảm xúc câu ngắn rất tự nhiên.
- **Cons**: Dễ OOM trên GTX 1650 4GB (đòi 4–5GB VRAM, đụng Whisper auto-ASR), yếu hơn `VieNeu-TTS` ở từ tiếng Anh kỹ thuật xen kẽ, dễ drift trên văn bản dài, cần tự convert weight sang MLX.

### Approach 3: Kết hợp Hướng A + C — `VieNeu-TTS-v3-Turbo` Multi-Voice + Hybrid LLM/NLP Preprocessor *(ĐƯỢC CHỌN)*
- **Pros**: Hội tụ 48 kHz + ~1.1 GB VRAM (chạy mượt GTX 1650 4GB & Mac M1 `fp32`/MPS) + song ngữ `<en>...</en>` chuẩn `sea-g2p` + đối thoại dẫn nhập 20–30s + luân phiên Nam/Nữ theo cấu trúc + tách Part ≤ 30 phút + fallback NLP nhỏ chính xác cao.
- **Cons**: Cần quản lý match `-16 LUFS` giữa 2 giọng, chèn turn-taking pause 650–800ms, và gắn `intro_dialogue` cue riêng khỏi DOM `blockId`.

---

## 4. Phân tích chuyên sâu: Python vs Rust cho ứng dụng sinh Audio

| Khía cạnh | **Pure Python (`uv` + `asyncio` + `numpy` + `ffmpeg`)** | **Pure Rust (`ort` / `candle` CLI)** | **Hybrid: Python Core + Optional Rust (`PyO3`/`maturin`)** *(Khuyến nghị)* |
|---|---|---|---|
| **Tốc độ Inference Neural (90–95% tổng thời gian)** | Gọi thẳng `VieNeu-TTS` CUDA Graphs / `Qwen3-FA` / `MMS-FA` (lõi đã là C++/CUDA kernels) | Phải tự port toàn bộ `VieNeu-TTS-v3-Turbo` + `MOSS-Audio-Tokenizer` + `sea-g2p` + Aligner sang Rust (`candle`/`ort`) | **Bằng 100% Pure Python CUDA**, không mất thời gian port & giữ nguyên độ chính xác gốc |
| **Tốc độ Tiền xử lý & I/O LLM (3–5% tổng thời gian)** | `httpx` asyncio gọi song song OpenAI-compatible API server dư sức bão hòa I/O | Tương đương (cùng chờ API response) | `httpx` async + caching JSON theo SHA-256 |
| **Audio Stitching DSP, Ogg Page Parser & Batch Orchestration (2–5% tổng thời gian)** | `numpy` vectorized + `pyloudnorm` + `ffmpeg` mất ~1–2s cho 30 phút audio | Siêu nhanh (~0.1–0.3s), zero-GIL, single binary | Bắt đầu 100% Python (`numpy` + `ffmpeg`); nếu cần tối ưu cực đại khâu parse Markdown/Ogg `OggS`/upload R2 song song thì tách Rust module qua `PyO3`/`maturin` hoặc binary CLI phụ trợ |
| **Bảo trì & Tương thích hệ sinh thái** | 🏆 **10/10** — `pip`/`uv` cài trực tiếp `vieneu`, `sea-g2p`, `soe-vinorm`, `underthesea`, `torchaudio` | ❌ **3/10** — Rất dễ gãy khi `pnnbao97` cập nhật model v3/v4 hoặc đổi tokenizer | 🏆 **9.5/10** — Giữ 100% model Python chính chủ, tách Rust đúng chỗ CPU-bound nếu đo thấy cần |

**Khuyến nghị ngôn ngữ triển khai:**
- **Dùng Python 3.12 (`uv`) làm lõi chính toàn bộ pipeline `tools/tts-pipeline/`** vì 90–95% thời gian sinh audio nằm trong GPU/ONNX C++ kernels của `VieNeu-TTS` và `Forced Aligner` (viết lại vòng gọi bằng Rust *không* làm model GPU chạy nhanh hơn, nhưng lại tốn nhiều tuần tự port `sea-g2p` và `MOSS-Audio-Tokenizer-Nano` với rủi ro sai lệch âm vị).
- Kết hợp tối ưu hiệu năng thực chất bằng: (1) **Disk/SQLite Prompt & Audio Chunk Cache** (hash từng block để sửa 1 đoạn chỉ gen lại đúng đoạn đó); (2) **Async Concurrent Prefetch LLM** (`asyncio` + semaphore gọi OpenAI-compatible API trong lúc chuẩn bị); (3) **Vectorized `numpy` + `ffmpeg` pipe** cho DSP/LUFS/Opus; (4) Tùy chọn viết **1 crate Rust nhỏ (`PyO3`/`maturin` hoặc CLI `tts-cdn-sync`)** nếu muốn xử lý cực nhanh khâu quét 80 file Markdown, parse Ogg Page binary và upload song song lên R2.

---

## 5. Kiến trúc chi tiết đã chốt (Selected Direction)

```text
  ../research_docs/
  ├── .gitignore                          # BẮT BUỘC bổ sung: .env, .env.*, !.env.example, .tts-cache/
  ├── .env.example                        # OPENAI_BASE_URL, OPENAI_API_KEY=..., OPENAI_MODEL=...
  ├── tools/tts-pipeline/                 # Python 3.12 (uv) Offline Generator
  │   ├── config/
  │   │   ├── tech_glossary.json          # Contextual IT glossary (reading_mode, context_hints, <en> rules)
  │   │   └── voices.yaml                 # Voice A (HOST_MALE) & Voice B (NARRATOR_FEMALE) + master prompts
  │   └── src/
  │       ├── chapter_splitter.py         # Tách bài >30 phút tại H2 thành Parts (101 parts / 80 bài)
  │       ├── llm_preprocessor.py         # OpenAI-compatible API + Intro 2-voice script + Contextual TN
  │       ├── nlp_fallback.py             # soe-vinorm + Syllable Phonotactics + underthesea/small LID
  │       ├── tts_multi_voice.py          # VieNeu-TTS v3-Turbo (CUDA GTX 1650 / Mac M1 fp32) + LACI check
  │       ├── stitcher_aligner.py         # Per-voice -16 LUFS normalize -> 650-800ms turn pause -> MMS-FA/Qwen3-FA
  │       └── opus_packager.py            # Continuous Ogg Opus 24-32kbps + OggS seek-index + manifest v2.1
  └── .vitepress/
      ├── tts/streaming/                  # Wasm Player (ogg-opus-decoder + AudioWorklet + SoundTouch + Part queue)
      └── theme/components/TTSPlayer.vue    # Hỗ trợ Parts <=30m, Intro badge, Click-to-read, Smart Auto-scroll
```

---

## 6. Pre-classifications (preliminary)

- **Feature type**: `NEWBUILD` (Pipeline `tools/tts-pipeline/` + Wasm Streaming Engine) & `EXTEND` (`TTSPlayer.vue`, `text-extractor.ts`, `indexeddb-cache.ts`).
- **Flow type**: `Batch Offline Generation (CLI)` + `Static/Range Streaming (Client Wasm)`.
- **Affected modules (tại `../research_docs`)**:
  - `.gitignore`, `.env.example`, `package.json`
  - `tools/tts-pipeline/**`
  - `.vitepress/config.mts`, `.vitepress/theme/components/TTSPlayer.vue`, `.vitepress/tts/**`
  - `public/audio/**` (hoặc Cloudflare R2)

---

## 7. Open Questions for Design Phase (`/wf_openspec`)

- [RESOLVED] **Ngôn ngữ sinh audio**: Chọn **Python 3.12 (`uv`)** làm core (tránh rủi ro port `VieNeu-TTS`/`sea-g2p` sang Rust), có thể thêm module Rust/PyO3 cho binary Ogg/sync sau nếu cần.
- [RESOLVED] **Cấu trúc Multi-Voice**: Kết hợp **Podcast Intro 2 giọng (20–30s)** sinh bởi Primary LLM + **Luân phiên thuần cấu trúc** (Nam Heading/Warning/Summary ↔ Nữ Body/Ví dụ/Tip) + **Tách Part ≤ 30 phút theo H2**.
- [RESOLVED] **Vị trí tài liệu & code**: Tiếp tục hoàn thiện tài liệu brainstorm/OpenSpec trước, sau đó move toàn bộ về `../research_docs` và ghi toàn bộ code triển khai vào `../research_docs`.
- [OPEN] **Spike 0 (Trước khi code hàng loạt)**: Cần đo benchmark thực tế tốc độ (RTF) và VRAM peak của `VieNeu-TTS-v3-Turbo` + `MMS-FA` (so với `Qwen3-ForcedAligner-0.6B` trên 4 GB VRAM) trên chính `GTX 1650` Ubuntu này, đồng thời nghe thử A/B 1 mẫu Intro đối thoại 2 giọng + 1 đoạn thân bài song ngữ.
- [OPEN] **Schema nâng cấp `audio-manifest.json` v2.1**: Bổ sung cấu trúc `parts[]` cho các bài > 30 phút (10/80 bài) và cue `type: "intro_dialogue"` (`blockId: null`) vào `technical_spec` trong pha `/wf_openspec`.
