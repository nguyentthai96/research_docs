---
type: comparison_analysis
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
status: phase_4_complete
---

# Phân tích so sánh: SOTA Bilingual TTS & Client Wasm Streaming cho `../research_docs`

> Tổng hợp kết quả từ Open Source Discovery (`opensource_findings.md`) + Internet & Academic Research (`web_research.md`) + Current System Analysis (`research_brief.md`) → Đề xuất kiến trúc mục tiêu tối ưu cho phần cứng local (Mac M1 16–24GB & PC GPU/CPU), lưu trữ Git/R2 và client JS/Wasm.

---

## 1. Tóm tắt (Executive Summary)

| Mục | Nội dung |
|-----|----------|
| **Tính năng** | `vietnamese-bilingual-tts-streaming` |
| **Ngày phân tích** | 2026-12-17 |
| **Recommendation** | **Hybrid Adopt + Custom Pipeline**: **Adopt `VieNeu-TTS-v3-Turbo`** (pre-gen offline trên Mac M1 ONNX `fp32`/MPS hoặc PC CUDA; `int8` cho x86 VNNI) + **Custom Dual-Stage Text Normalization (`PolyNorm` pattern + `<en>` tagging + `sea-g2p`) & `Qwen3-ForcedAligner` / `MMS-FA`** + **Adopt `ogg-opus-decoder` (Wasm 114.9 KiB) & `@soundtouchjs/audio-worklet`** stream từ **Ogg Opus 24–32 kbps (`seek-index.json` + HTTP `Range`)** |
| **Rationale** | Giải quyết triệt để cả 4 nút thắt của `../research_docs`: (1) bỏ proxy ngoài & phát âm bồi, đọc chuẩn song ngữ Việt–Anh tự nhiên với nhấn nhá dài mượt mà; (2) giữ tổng dung lượng toàn kho 80 bài (~24.6 giờ) chỉ **~253 MB @24 kbps** (hoặc nhóm `guides/` ~90 MB vừa khít mức ~100 MB lưu trực tiếp Git) và chuyển mượt sang Cloudflare R2 khi cần; (3) giải mã Wasm đồng nhất trên cả Safari iOS/macOS, Chrome, Firefox với buffer lazy-prefetch & 0ms gapless stitching. |
| **Confidence** | **HIGH** — Mọi thành phần lõi (`VieNeu-TTS` Apache 2.0, `ogg-opus-decoder`, `Accept-Ranges` của GitHub Pages, giới hạn Safari `ManagedMediaSource`/Ogg Opus) đều đã được kiểm chứng từ nguồn gốc; chỉ còn 1 bước Spike đo RTF thực tế `VieNeu-TTS-v3-Turbo` trên chip M1 cụ thể. |

---

## 2. Ma trận so sánh (Comparison Matrix)

### 2.1 So sánh Giải pháp Tổng hợp TTS (Pre-generation trên Mac M1 & PC GPU/CPU)

| # | Giải pháp | Loại | Cách giải quyết bài toán | Ưu điểm | Nhược điểm | Phù hợp project? | Score |
|---|----------|------|--------------------------|---------|------------|:-:|:---:|
| 1 | **VieNeu-TTS (`v3-Turbo` / `v3-Nano`)** | Open Source (Apache 2.0) | Native Vietnamese-English LM + `MOSS-Audio-Tokenizer-Nano` (48 kHz) + `sea-g2p` (`<en>...</en>`) | Train song ngữ Việt–Anh ~10,000h; ONNX `fp32`/MPS trên Mac M1 (`int8` trên x86 VNNI) & CUDA Graphs trên PC GPU; Apache 2.0 sạch; có batch/long-form & emotion tags | Chưa có Apple MLX port chính thức cho v3 Turbo; chưa tự xuất word timestamps (cần `Qwen3-FA` / `MMS-FA` hậu kỳ); `v3-Nano` giảm chất lượng En-Vi | ✅ | **9.05** |
| 2 | **ViZipvoice (`iamdinhthuan/ViZipvoice`)** | Open Source (**Apache 2.0**) | Zipformer + Flow Matching distilled (~123M) train 6,500h Việt + 500h Anh | Siêu gọn (~123M), nhanh ~30× DiT; cloning zero-shot tốt; có dữ liệu tiếng Anh pha trộn | Tokenizer 244 ký tự dễ đọc lệch thuật ngữ Anh bất quy tắc nếu thiếu TN; cần tự xây ONNX/MLX export | ⚠️ | **7.58** |
| 3 | **Kokoro-Vietnamese (`kokoro_vi`)** | Open Source (Apache 2.0) | StyleTTS 2 + iSTFTNet (82M) + `vig2p` + ONNX CPU | Siêu nhanh trên mọi CPU/Mac M1; có Duration Predictor để suy ra timestamps; Apache 2.0 | **Không voice cloning**; `vig2p` yếu code-switching Anh–Việt; ngữ điệu thiên hướng tin tức đều hơn kể chuyện | ⚠️ | **7.28** |
| 4 | **F5-TTS-VN + `f5-tts-mlx`** | Open Source (Code MIT / Weights CC-BY-NC) | DiT Flow Matching (~300M) port sang Apple MLX (`f5-tts-mlx`) | Chạy native MLX trên Mac M1 cực nhanh; cloning sắc thái hơi thở rất tự nhiên | Phải tự convert weight `.pt` sang MLX; dễ trôi ngữ điệu (drift) trên văn bản dài 1–2h; **weights phi thương mại (NC)** | ⚠️ | **7.28** |
| 5 | **Viterbox ([HF dolly-vn/viterbox](https://huggingface.co/dolly-vn/viterbox))** | Open Source (CC BY-NC 4.0) | Fine-tune Chatterbox Multilingual (~675M) >3,000h VN | Biểu cảm cực tốt (`exaggeration`, `sentence_pause_ms`, `crossfade_ms`), sẵn long-form chunking | Nặng (~675M) chạy chậm trên M1/CPU; thiên Việt thuần; **CC BY-NC 4.0 cấm thương mại** | ❌ (Tham khảo pattern) | **7.13** |
| 6 | **Hệ thống hiện tại (`edge-tts` proxy + 390-term phonetic dict)** | Cloud Unofficial | Real-time gọi Python `edge-tts` từng đoạn DOM qua proxy port 3100 | $0 chi phí, không cần lưu file | Chết khi static GitHub Pages không chạy proxy; phát âm bồi (`đa-ta-bây-s`); ngắt quãng giữa đoạn; rủi ro MS chặn API | ❌ (Cần thay thế) | N/A |

### 2.2 So sánh Giải pháp Đóng gói & Client JS/Wasm Streaming

| # | Phương án Streaming | Cơ chế Client | Dung lượng 80 bài (`../research_docs`) | Lưu trong Git? | Safari iOS 16–18+ | Gapless & Tua 0.5x–2x |
|---|---------------------|---------------|---------------------------------------|:-:|:---:|:---:|
| **A** | **Single Continuous Ogg-Opus + `seek-index.json` + HTTP `Range` + Wasm (`ogg-opus-decoder`)** *(Đề xuất chính)* | Client fetch byte range 20–30s theo `seek-index.json` → 1 Worker `OggOpusDecoder` (~115 KiB) giải mã liên tục → `AudioWorklet` / `AudioBufferSourceNode` + `@soundtouchjs/audio-worklet` | **~253 MB** (@24 kbps)<br>**~338 MB** (@32 kbps)<br>*(Nhóm `guides/`: **~90 MB** @24k)* | ✅ **Rất gọn** (chỉ 160 files cho 80 bài; bài dài nhất ~25–33 MB < 100 MB limit) | ✅ **100%** (không cần SAB, không lỗi Safari < 18.4) | ✅ **0ms gap**; giữ pitch qua `@soundtouchjs/audio-worklet` |
| **B** | **Split Discrete Ogg-Opus Chunks (cắt theo Ogg Page) + Wasm** | Tương tự A nhưng mỗi chunk 20–30s là 1 file tĩnh `.ogg` riêng thay vì byte range trên 1 file | **~255–340 MB** (nhỉnh hơn 1–2% do lặp page headers) | ⚠️ **Tạm ổn nhưng phình cây Git** (~3,000–4,500 files nhỏ cho 80 bài) | ✅ **100%** | ✅ **0ms gap** nếu cắt từ 1 luồng liên tục & giữ 1 decoder |
| **C** | **HLS Audio-Only (`.m3u8` + `.m4s` AAC 48–64k) + `hls.js`** | `hls.js` (~75 KB gzip) qua MSE/MMS; iOS 16 dùng native `<audio>` | **~506–675 MB** | ❌ **Không phù hợp Git** (~15,000 files `.m4s`), bắt buộc dùng Cloudflare R2 | ✅ **100%** (hỗ trợ phát nền lock-screen iOS tốt nhất) | ✅ Native `preservesPitch`, nhưng **không dùng Wasm decoder** & nặng gấp ~2× Opus |
| **D** | **Segment-by-segment MP3 `new Audio(Blob)` (Hiện tại)** | Fetch/synth từng đoạn DOM, tạo `new Audio()` mới mỗi đoạn | ~675–1,350 MB (@64–128k) | ❌ Quá nặng & vỡ luồng | ✅ | ❌ Khựng/giật giữa mỗi đoạn DOM |

### 2.3 Định lượng Dung lượng Thực tế cho `../research_docs` (80 bài viết, 228,667 từ prose)

> Đo thực tế từ codebase `../research_docs` (tốc độ đọc tự nhiên có nhấn nhá & khoảng nghỉ ~155 từ/phút → tổng **24.59 giờ** audio; bài dài nhất `papers/06_cluster_aware_anomaly.md` = **22,412 từ ≈ 145 phút**; bài trung vị = **1,498 từ ≈ 10 phút**).

| Codec & Bitrate | Nhóm `guides/` (31 bài, 8.71h) | Toàn kho 80 bài (24.59h) | Bài dài nhất (145 phút) | Bài trung vị (10 phút) | Phù hợp ngưỡng ~100MB Git / 1GB Pages? |
|:---|:---:|:---:|:---:|:---:|:---|
| **Opus @ 16 kbps VBR** (Speech Narrow/Wideband) | ~60 MB | **168.8 MB** | 16.55 MB | 1.11 MB | ✅ Lưu trọn 80 bài trong Git (~17% giới hạn Pages) |
| **Opus @ 24 kbps VBR** *(Khuyến nghị cân bằng)* | **89.7 MB** | **253.2 MB** | 24.82 MB | 1.66 MB | ✅ Nhóm `guides/` ~90 MB; toàn bộ 80 bài ~253 MB rất an toàn trong Git |
| **Opus @ 32 kbps VBR** *(Điểm ngọt Fullband Speech)* | 119.6 MB | **337.7 MB** | 33.09 MB | 2.21 MB | ✅ Lưu tốt trong Git (~34% giới hạn Pages) hoặc R2 |
| **AAC @ 48 kbps** (M4A/HLS) | 179.4 MB | 506.5 MB | 49.64 MB | 3.32 MB | ⚠️ Nặng gấp 2× Opus; nên dùng R2 nếu chọn HLS AAC |
| **MP3 @ 128 kbps** (Truyền thống) | 478.4 MB | **1,350.7 MB** | **132.38 MB** (>100MB/file) | 8.85 MB | ❌ **Vượt giới hạn 1GB GitHub Pages & 100MB/file GitHub** |

---

## 3. So sánh theo tính năng (Feature Matrix)

| Feature | Hiện tại (`edge-tts`) | `VieNeu-TTS` + Wasm Opus Range *(Đề xuất)* | `ViZipvoice` + Wasm | `HLS AAC` (R2 only) | Cần cho project? |
|---------|:---:|:---:|:---:|:---:|:---:|
| Chạy offline 100% trên Mac M1 (16–24GB) & PC GPU | ❌ | ✅ (ONNX `fp32`/MPS trên M1; CUDA trên GPU) | ⚠️ (PyTorch MPS/CUDA) | N/A (chỉ streaming) | ⭐ Must |
| Giọng tiếng Việt giàu nhấn nhá, tự nhiên 48 kHz | ⚠️ (Cloud 24k) | ✅ (48 kHz, prosody tự nhiên) | ⚠️ (24 kHz) | Tùy generator | ⭐ Must |
| Đọc từ tiếng Anh chuẩn trong câu Việt (không đọc bồi) | ❌ | ✅ (`sea-g2p` + `<en>` + TN) | ⚠️ (dữ liệu 500h En, char-level) | Tùy generator | ⭐ Must |
| Văn bản dài 2+ giờ không lệch giọng / nuốt chữ | ❌ | ✅ (Clause chunking + Room-tone + Sanity check) | ⚠️ | Tùy generator | ⭐ Must |
| Split download & lazy prefetch trước trên trình duyệt | ⚠️ (chỉ 1 đoạn sau) | ✅ (Sliding window N=2–3 chunks @ 60–120KB) | ✅ | ✅ | ⭐ Must |
| Ghép âm mượt mà không khựng/click bằng Wasm | ❌ (`new Audio()` rời) | ✅ (`ogg-opus-decoder` liên tục + `AudioWorklet`) | ✅ | ✅ (MSE/MMS native) | ⭐ Must |
| Đồng bộ highlight từng câu/đoạn trên DOM VitePress | ✅ (thô theo đoạn DOM) | ✅ (Chính xác theo timestamp từ `Qwen3-FA`/`MMS-FA`) | ⚠️ | ✅ (WebVTT / JSON) | ⭐ Must |
| Lưu trực tiếp trong Git (~100–340 MB) & chuyển R2 dễ | ❌ | ✅ (Opus 24–32k + `baseUrl` config) | ✅ | ❌ (chỉ R2) | ⭐ Must |
| Giữ nguyên cao độ khi tua tốc độ 0.5x–2.0x | ✅ | ✅ (qua `@soundtouchjs/audio-worklet`) | ✅ | ✅ (native `<audio>`) | Nice to have |
| Hỗ trợ Offline Cache (IndexedDB) với LRU | ✅ | ✅ (chunk-level cache + `storage.estimate()`) | ✅ | ⚠️ (khó hơn với `.m4s`) | Nice to have |

<!-- Legend: ✅ Có đầy đủ | ⚠️ Có nhưng hạn chế | ❌ Không có | ❓ Cần build thêm -->

### Priority breakdown

| Priority | Tổng features | Coverage của Kiến trúc Đề xuất |
|----------|:---:|:---:|
| ⭐ Must | 8 | **100% (8/8)** |
| Nice to have | 2 | **100% (2/2)** |

---

## 4. Gap Analysis tổng hợp

### 4.1 Requirement vs Available Solutions

| Requirement | Source | `VieNeu-TTS` (Raw) | `ogg-opus-decoder` (Raw) | Giải pháp đề xuất (Full Pipeline) | Gap? |
|-------------|--------|:---:|:---:|:---:|:---:|
| Chuẩn hóa số/ký hiệu IT (`K8s`, `O(n log n)`, `>= 99.9%`) & gắn thẻ `<en>` tự động | UC-001 | ⚠️ (chỉ có rule cơ bản) | ❌ | ✅ **LLM/Deterministic Dual-Stage TN (`PolyNorm` pattern)** | Đã lấp bằng stage pre-process |
| Sinh audio 2+ giờ không lỗi AR drift / ngắt quãng | UC-001 | ⚠️ (có batch, thiếu kiểm định lỗi & room-tone) | ❌ | ✅ **Syntactic Chunking + Duration/ASR Sanity Check + Room-Tone Stitching (-16 LUFS)** | Đã lấp bằng orchestrator Python |
| Xuất timestamp map khớp từ hiển thị DOM ↔ audio | UC-001, UC-003 | ❌ | ❌ | ✅ **Dual-Text Offset Map + `Qwen3-ForcedAligner-0.6B` / `MMS-FA`** | Đã lấp bằng Forced Aligner |
| Split download theo HTTP `Range` & giải mã liên tục trong Wasm | UC-002 | ❌ | ⚠️ (chỉ decode Ogg buffer) | ✅ **Continuous Opus Stream → Ogg Page `seek-index.json` + Range Fetcher + Worker `OggOpusDecoder`** | Đã lấp bằng Streaming Engine |
| Giữ nguyên pitch khi đổi tốc độ 0.5x–2.0x trên Web Audio API | UC-002 | ❌ | ❌ | ✅ **`@soundtouchjs/audio-worklet` (WSOLA)** | Đã lấp bằng AudioWorklet DSP |
| Đổi Storage từ Git Static sang Cloudflare R2 không sửa UI | UC-004 | ❌ | ❌ | ✅ **`audio-manifest.json` với `storage` & `baseUrl` / `VITE_AUDIO_CDN_URL`** | Đã lấp bằng Storage Adapter |

### 4.2 Current System (`../research_docs`) vs Target System

| Aspect | Current System (`../research_docs` hiện tại) | Target System (Kiến trúc đề xuất) | Gap | Impact |
|--------|---------------------------------------------|-------------------------------------|-----|--------|
| **TTS Engine** | Proxy Python `edge-tts` chạy real-time tại port 3100 | Offline batch pre-gen bằng `VieNeu-TTS-v3-Turbo` (Mac M1 ONNX `fp32`/MPS hoặc PC CUDA; `int8` cho x86 VNNI) | Thay đổi hoàn toàn từ runtime synthesis sang pre-generation pipeline | **HIGH** |
| **Xử lý song ngữ Anh–Việt** | Từ điển thay thế 390 từ phiên âm bồi cứng (`bilingual-handler.ts`) | Dual-Stage TN (`PolyNorm` + `<en>...</en>`) + `sea-g2p` phát âm Anh chuẩn trong câu Việt | Loại bỏ phiên âm bồi, đọc được mọi thuật ngữ IT mới | **HIGH** |
| **Lưu trữ & Định dạng** | Cache IndexedDB tạm ở browser; không lưu file trong repo | Continuous `.opus` (24–32 kbps) + `seek-index.json` + `timestamps.json` trong `public/audio/` hoặc R2 | Bổ sung build/ingest pipeline & manifest schema | **HIGH** |
| **Network & Buffering** | Fetch/synth 1 đoạn hiện tại + preload 1 đoạn kế tiếp (`Map<number, Blob>`) | Split HTTP `Range` requests theo Ogg-Page chunks (20–30s / ~60–120 KB), sliding prefetch 2–3 chunks + `AbortController` | Chống giật tuyệt đối trên mạng chậm, giảm RAM cho bài 2.5 giờ | **HIGH** |
| **Audio Stitching & Playback** | `new Audio(URL.createObjectURL(blob))` cho từng đoạn rời rạc | 1 continuous `OggOpusDecoder` Wasm Worker + `AudioWorklet` RingBuffer + `@soundtouchjs/audio-worklet` | Xóa bỏ hoàn toàn khoảng khựng và tiếng pop khi nối đoạn | **HIGH** |
| **DOM Highlighting** | Gắn trực tiếp vào block `TextSegment` lúc chạy | Mapping `display_char_offset` ↔ `spoken_timestamp` từ `Qwen3-FA` / `MMS-FA` | Highlight mượt tới cấp câu (hoặc từ), giữ nguyên code/Markdown gốc | **MED** |

### 4.3 Custom Build vs Reuse

| Factor | Custom Build hoàn toàn | Reuse SOTA Open Source + Custom Orchestration *(Đề xuất)* | Winner |
|--------|:---:|:---:|:---:|
| Thời gian triển khai | Rất lâu (tự train TTS + viết Opus decoder là bất khả thi trong scope dự án) | Nhanh (3–5 ngày cho CLI pipeline + Wasm Streaming Player) | **Reuse + Custom Glue** |
| Chi phí bảo trì | Rất cao | Thấp (`VieNeu-TTS` & `ogg-opus-decoder` đã đóng gói chuẩn) | **Reuse + Custom Glue** |
| Chất lượng giọng & Wasm | Không thể tự đạt 48 kHz SOTA | SOTA 48 kHz song ngữ + Wasm 115 KiB đã kiểm chứng production | **Reuse + Custom Glue** |
| Tương thích kiến trúc `../research_docs` | Tùy ý | Kế thừa trực tiếp `TTSPlayer.vue` UI & `TTSCache` IndexedDB hiện có | **Reuse + Custom Glue** |

---

## 5. Recommendation chi tiết

### Decision Matrix (Chọn Bộ Stack Kiến trúc Tổng thể)

| Tiêu chí | Trọng số | **Option 1: VieNeu-TTS + Ogg Opus Range + Wasm (`ogg-opus-decoder`)** | **Option 2: VieNeu-TTS + HLS AAC (`.m3u8`/`.m4s`) trên R2** | **Option 3: Kokoro-Vi / Piper Wasm Client-only** |
|----------|----------|:---:|:---:|:---:|
| Chất lượng giọng & Song ngữ Anh–Việt | 30% | **9.5** | **9.5** | 6.0 |
| Mượt mà / Lazy Split Streaming / Wasm | 25% | **9.5** | 8.5 (không Wasm, tốn 2× BW) | 5.0 (tải model 85MB, chậm) |
| Tương thích Git (~100–300MB) & R2 Migration | 20% | **9.5** (160 files, ~253MB @24k) | 4.0 (~15,000 files `.m4s`, ~506MB) | **10.0** (0 MB audio, chỉ model) |
| Chạy được Mac M1 (16–24GB) & PC GPU | 15% | **9.0** | **9.0** | 8.5 |
| Độ phức tạp cài đặt & bảo trì | 10% | 7.5 (cần `AudioWorklet` + WSOLA) | **8.5** (`hls.js` lo sẵn) | 7.0 |
| **Tổng điểm (weighted)** | | **9.23 / 10** | **7.98 / 10** | **7.03 / 10** |

*(Giá trị exact trước làm tròn: Option 1 = `9.225`, Option 2 = `7.975`, Option 3 = `7.025`).*

### Reasoning

**Recommended approach**: **Hybrid Adopt + Custom Pipeline (Option 1 làm Primary, giữ Adapter Fallback sang R2 / HLS nếu mở rộng)**

**Lý do:**
1. **Đáp ứng đồng thời Mac M1 và PC GPU với chất lượng SOTA Việt–Anh**: `VieNeu-TTS-v3-Turbo` (Apache 2.0) là mô hình mở duy nhất huấn luyện song ngữ Việt–Anh quy mô lớn (~10,000h) có `sea-g2p` hỗ trợ thẻ `<en>...</en>`, chạy được ONNX `fp32` torch-free / PyTorch MPS trên Mac M1 (`int8` trên x86 CPU có AVX-512/AVX-VNNI) và CUDA Graphs trên PC GPU. Kết hợp thêm bước tiền xử lý theo mẫu `PolyNorm` (`arXiv:2511.03080`) giúp đọc đúng 100% thuật ngữ IT (`Kubernetes`, `Throughput`, `O(n log n)`) thay thế hoàn toàn từ điển phiên âm bồi cũ.
2. **Tối ưu tuyệt đối cho GitHub Pages & bài viết dài 2 giờ bằng Continuous Ogg-Opus + `seek-index.json`**: Đóng gói mỗi bài thành **1 file `.opus` duy nhất (24–32 kbps)** được mã hóa liên tục rồi đánh chỉ mục theo từng biên **Ogg Page (mỗi ~20–30 giây = 60–120 KB)** giúp: (a) giữ cây thư mục Git cực sạch (160 files cho 80 bài thay vì hàng nghìn chunk rời); (b) đạt dung lượng **~90 MB cho 31 bài `guides/`** và **~253 MB cho toàn bộ 80 bài** ở 24 kbps (an toàn tuyệt đối dưới giới hạn 1 GB của GitHub Pages); (c) chỉ cần đổi 1 biến `baseUrl` để đẩy toàn bộ file audio lên Cloudflare R2 miễn phí egress bất kỳ lúc nào.
3. **Wasm Decoder giải quyết triệt để lỗi Safari & ghép nối không tiếng click**: Thư viện `ogg-opus-decoder` (114.9 KiB, `eshaz/wasm-audio-decoders`) chạy trong Web Worker **không cần `SharedArrayBuffer`** nên hoạt động trên GitHub Pages lẫn Safari iOS 16–18+ (vốn không decode Ogg Opus native trước 18.4). Duy trì **1 instance decoder liên tục** khi phát tuần tự đảm bảo `libopus` overlap-add triệt tiêu 100% tiếng click/pop tại điểm nối chunk, kết hợp sliding prefetch window ($N = 2\text{–}3$ chunks) giữ RAM luôn ở mức **~15–25 MB** ngay cả với bài viết dài 2.5 giờ.

**Trade-offs chấp nhận:**
- *AudioWorklet & WSOLA (`@soundtouchjs/audio-worklet`) thay cho `<audio>` thuần*: Chấp nhận thêm độ phức tạp nhỏ ở tầng AudioWorklet (~150 LOC) để đổi lấy khả năng dùng Opus 24–32 kbps (giảm 50% dung lượng lưu trữ) và tính nhất quán trên mọi trình duyệt mà không phải phụ thuộc `preservesPitch` của `<audio>`.
- *Hậu kiểm Forced Alignment (`Qwen3-ForcedAligner-0.6B` / `MMS-FA`)*: Chấp nhận chạy thêm 1 bước align offline trên máy local (~vài giây/bài) để bù đắp việc `VieNeu-TTS` không tự xuất word timestamps, đổi lại độ chính xác highlight DOM rất cao ngay cả với câu trộn Anh–Việt.
- *Lưu ý iOS Background Audio*: Với Safari 18.4+ đã hỗ trợ Ogg Opus native, player có thể bật chế độ optional fallback sang `<audio src="...opus">` trên Safari 18.4+ khi người dùng khóa màn hình lâu nếu thấy `AudioContext` bị iOS suspend.

### Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|:-----------:|:------:|------------|
| Tốc độ pre-gen trên Mac M1 (ONNX `fp32` / MPS) chậm hơn kỳ vọng cho 24.6 giờ audio | MED | MED | Kiểm thử Spike trước giữa `VieNeu-TTS-v3-Turbo` (ONNX `fp32` vs MPS; tuyệt đối không dùng `int8` trên M1 ARM64) hoặc chạy trên PC CUDA GPU cho batch toàn bộ 80 bài (RTF ~0.01–0.02 → xong cả 24.6h trong < 30 phút!). |
| LLM Text Normalization thêm/bớt từ sai nguyên bản gốc | LOW | HIGH | Áp dụng deterministic guardrails: chỉ dùng LLM để mở rộng số/ký hiệu & gắn thẻ `<en>...</en>`, chạy difflib verification kiểm tra không sinh thêm câu ngoài ngữ cảnh, fallback về regex normalizer cho vùng không đổi. |
| GitHub Pages vượt ngưỡng băng thông 100 GB/tháng hoặc repo lớn dần | LOW | MED | Thiết kế `audio-manifest.json` tách `baseUrl` / `storage`; cấu hình build-time env `VITE_AUDIO_CDN_URL` để trỏ thẳng sang Cloudflare R2 custom domain (0$ egress, custom `Range` CORS) trong 1 lần deploy. |
| Safari iOS cũ (< 17) bị ITP xóa IndexedDB cache hoặc hạn chế RAM | MED | LOW | Giới hạn Decoded PCM Window tối đa 2–3 chunks (~15 MB), coi IndexedDB chỉ là warm cache (fallback fetch Range ngay nếu bị xóa) và dùng `navigator.storage.estimate()` trước khi ghi cache. |
| `AudioWorklet` bị suspend khi user tắt màn hình iPhone | MED | MED | Tích hợp Media Session API + phát hiện Safari 18.4+ native Ogg Opus cho `<audio>` fallback mode hoặc cung cấp nút chuyển "Background Mode (iOS)". |

### Cost / Effort Estimate (Coarse)

| Approach | Effort (developer-days) | Complexity | Long-term Infra Cost |
|----------|:-----------------------:|:----------:|:--------------------:|
| **Option 1 (Đề xuất): Local Pre-gen Pipeline + Continuous Ogg Opus + Wasm Player** | **6–9 ngày** (3–4d Python pipeline + 3–5d Wasm Streaming Player) | MED-HIGH | **$0/tháng** (GitHub Pages / Cloudflare R2 Free Tier 10GB storage + 0$ egress) |
| Option 2: HLS AAC + `hls.js` + Cloudflare R2 | 5–7 ngày | MED | **$0–$0.5/tháng** (R2 storage, tốn gấp 2× dung lượng) |

---

## 6. Data Sources

| # | Artifact | Vai trò |
|---|---------|---------|
| 1 | [research_brief.md](./research_brief.md) | Scope, keywords, đo đạc thực tế 80 bài `../research_docs` |
| 2 | [opensource_findings.md](./opensource_findings.md) | Đánh giá 18 dự án OS (8 dự án chấm điểm & gap analysis chi tiết) |
| 3 | [web_research.md](./web_research.md) | 12+ papers & specs về Code-Switching, Long-form Prosody, Forced Alignment & Wasm Streaming |

---

> **Next step**: Business Analysis (`business_analysis.md`)
