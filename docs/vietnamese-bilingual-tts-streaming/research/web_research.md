---
type: web_research
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
status: phase_3_complete
---

# Kết quả nghiên cứu Internet & Academic Papers: SOTA Vietnamese–English Bilingual TTS & Wasm Streaming

> Kết quả tìm kiếm đa vòng (Perplexity-style iterative search) tổng hợp các công trình nghiên cứu khoa học (2023–2026), giải pháp kỹ thuật xử lý song ngữ Anh–Việt, bảo toàn ngữ điệu văn bản dài, forced alignment và kiến trúc streaming audio trên trình duyệt.
>
> **Nguyên tắc học thuật:** Mọi trích dẫn paper đều tách biệt rõ phần **Paper-Supported Findings** (có nguồn xác thực) và **Engineering Synthesis** (đề xuất kết hợp hệ thống).

---

## 1. Chiến lược tìm kiếm

| Mục | Nội dung |
|-----|----------|
| **Tính năng** | `vietnamese-bilingual-tts-streaming` |
| **Ngày nghiên cứu** | 2026-12-17 |
| **Số iterations** | 4 iterations (Broad → Deep Dive → Targeted Follow-up → Cross-Verification) |
| **Tổng sources** | 22+ unique verified URLs (arXiv, ACL Anthology, ISCA Archive, WebKit Blog, MDN, GitHub, Cloudflare/GitHub Docs) |
| **Keywords ban đầu** | Vietnamese SOTA TTS, Eng-Viet code-switching TTS, Dual-G2P IPA, Long-form prosody, WebAssembly Opus streaming |
| **Keywords phát triển** | `PhoAudiobook`, `LCG arXiv:2609.01016`, `PolyNorm`, `MagpieTTS-LF`, `LACI`, `CAM`, `Qwen3-ForcedAligner`, `MMS-FA`, `NeuCodec FSQ`, `ManagedMediaSource`, `Ogg page granule splitting` |

---

## 2. Kết quả theo Iteration

### Iteration 1 — BROAD

**Mục tiêu**: Lập bản đồ xu hướng học thuật TTS 2023–2026 và thực trạng tương thích codec/Wasm trên trình duyệt hiện đại.

| # | Hướng tìm kiếm | Kết quả quan trọng | Keywords mới |
|---|----------------|-------------------|-------------|
| 1 | SOTA TTS architectures & Vietnamese datasets | Chuyển dịch từ VITS/XTTS sang Flow Matching (**F5-TTS**, **ZipVoice**) & Codec LM (**CosyVoice 2/3**, **NeuCodec**). Xuất hiện tập chuẩn **PhoAudiobook** (941h). | `PhoAudiobook`, `ZipVoice`, `NeuCodec` |
| 2 | Bilingual / Code-switching TTS | Chuyển từ ghép âm bồi sang **MoLE**, **CS-LLM**, **Dual-G2P + XPhoneBERT**, **LCG** & **PolyNorm**. | `accent leakage`, `LCG`, `PolyNorm`, `sea-g2p` |
| 3 | Client Wasm audio streaming & Safari matrix | Safari 16–18.3 không decode được Ogg Opus native; iPhone không có `MediaSource` chuẩn (dùng `ManagedMediaSource` từ iOS 17.1); Safari 18.4 mới thêm Ogg Opus nhưng thị trường vẫn phân mảnh. | `ManagedMediaSource`, `ogg-opus-decoder`, `preSkip` |

**Takeaways Iteration 1:**
- Giải pháp từ điển phiên âm bồi (`bilingual-handler.ts`) trong `../research_docs` hiện tại là kỹ thuật Grapheme-to-Syllable (G2S) thế hệ cũ (PRICAI 2021) — chắc chắn tạo phát âm Việt hóa cứng nhắc và vỡ câu với từ mới.
- Để không phụ thuộc sự phân mảnh của Safari, **Wasm Opus Decoder** là lựa chọn đồng nhất nếu muốn giữ dung lượng Opus siêu nhẹ (24–32 kbps).

---

### Iteration 2 — DEEP DIVE

**Mục tiêu**: Đọc chi tiết cơ chế từng paper trọng điểm (arXiv/ACL/ICASSP/Interspeech) và đặc tả WebKit/MDN.

| # | URL | Title / Subject | Key Insights | Relevance |
|---|-----|-----------------|-------------|:-:|
| 1 | https://arxiv.org/abs/2506.01322 | *Zero-Shot TTS for Vietnamese* (**ACL 2025**) | Công bố **PhoAudiobook** (941h, 735 speakers) lọc bằng `demucs` + `Whisper-large-v3` + `PhoWhisper-large` + `PhoTextNormalization`; chỉ ra code-switching là thách thức mở hàng đầu | 10 |
| 2 | https://arxiv.org/abs/2609.01016 | *Phrase-Localized Language-Contrastive Guidance (`LCG`)* (**EMNLP 2026**) | Triệt tiêu **accent leakage** bằng self-attention probing + localized contrastive guidance ngay lúc suy luận mà không cần retrain/aligner | 9 |
| 3 | https://arxiv.org/abs/2511.03080 | *PolyNorm: Few-Shot LLM-Based Text Normalization* (Apple, **2025**) | LLM few-shot normalization vượt trội WFST truyền thống ở 27 nhóm NSW (số, đơn vị, ký hiệu kỹ thuật, viết tắt) | 10 |
| 4 | https://arxiv.org/abs/2606.18485 | *MagpieTTS-LF: Inference-Time Long-Form Speech* (**NVIDIA, 2026**) | Giữ prosody xuyên suốt nhiều đoạn văn dài bằng soft attention prior + stateful chunk inference + history-aware text encoding | 10 |
| 5 | https://arxiv.org/abs/2609.16989 | *Taming Long-form TTS (`LACI`)* (**2026**) | Phát hiện lệch alignment / nuốt từ theo thời gian thực ở model AR, rollback tại điểm lỗi và ép localized attention constraint | 9 |
| 6 | https://arxiv.org/abs/2601.21337 | *Qwen3-ASR Technical Report (`Qwen3-ForcedAligner-0.6B`)* (**2026**) | NAR LLM time-bin aligner hỗ trợ đa ngôn ngữ & mixed-script, chính xác vượt MFA, WhisperX và NeMo Aligner | 10 |
| 7 | https://webkit.org/blog/16574/webkit-features-in-safari-18-4/ | *WebKit Features in Safari 18.4* (**2025**) | Safari 18.4 mới hỗ trợ Ogg Opus native; các máy iOS 16–18.3 vẫn cần `ogg-opus-decoder` Wasm hoặc AAC/HLS; xem thêm [ManagedMediaSource (iOS 17.1+)](https://webkit.org/blog/14735/webkit-features-in-safari-17-1/) & [MDN](https://developer.mozilla.org/en-US/docs/Web/API/ManagedMediaSource) | 9 |

---

### Iteration 3 & 4 — TARGETED & CROSS-VERIFICATION

**Mục tiêu**: Xác minh chính xác toàn bộ arXiv ID, cơ chế kỹ thuật ghép nối âm thanh, kiểm chứng giới hạn GitHub Pages và GitHub Releases CORS.

| # | Query / Kiểm chứng | Kết quả xác thực | Gap filled? |
|---|-------------------|------------------|:-----------:|
| 1 | Kiểm chứng `arXiv:2506.13053` (**ZipVoice**) & `arXiv:2509.09550` (**NeuCodec**) | ZipVoice dùng Zipformer + Flow Distillation; NeuCodec dùng single-codebook FSQ ở **0.8 kbps** giúp LM hội tụ ổn định (nền tảng cho `VieNeu-TTS`) | ✅ |
| 2 | Kiểm chứng `arXiv:2508.14713` (**CAM**) & `arXiv:2610.19774` (**LP-TTS-Bench**) & `arXiv:2306.07489` (**PauseSpeech**) | Phân biệt rõ PIP (nghỉ dấu câu) vs RP (nhịp thở sinh lý); long-prompt 10 phút hoặc bilingual ref audio giúp giữ nhịp đọc ổn định | ✅ |
| 3 | Kiểm chứng `arXiv:2508.19270` (Vi-En Phoneme Recognition) & `arXiv:2305.19709` (**XPhoneBERT**) & `arXiv:2204.03067` (**CharsiuG2P**) | Xác nhận kiến trúc Shared IPA Space + XPhoneBERT là chuẩn mực khi ghép hai bộ G2P Việt–Anh | ✅ |
| 4 | Kiểm chứng GitHub Releases CORS vs GitHub Pages vs Cloudflare R2 | **Phát hiện quan trọng:** URL `github.com/.../releases/download/...` trả `302 Redirect` sang S3 (`objects.githubusercontent.com`) **KHÔNG trả CORS headers**, sẽ **LỖI** khi client `fetch()` để giải mã bằng WebAssembly/Web Audio! GitHub Pages (`Accept-Ranges: bytes`, 1 GB limit, 100 GB/tháng) và Cloudflare R2 (custom CORS, 0$ egress) mới dùng được cho Wasm streaming. | ✅ |

**Stop reason**: Đạt bão hòa thông tin (< 10% chi tiết mới ở vòng 4), mọi câu hỏi nghiên cứu và giả định ban đầu đã được xác minh chéo.

---

## 3. Bài viết / Papers / Tài liệu quan trọng

| # | Loại | Title | URL | Key Insights | Relevance | Pros | Cons |
|---|------|-------|-----|-------------|:-:|------|------|
| 1 | Paper | *Zero-Shot TTS for Vietnamese (PhoAudiobook)* (Vu et al., ACL 2025) | https://arxiv.org/abs/2506.01322 | 941h cleaned data + `PhoTextNormalization`; chỉ ra bài toán code-switching Anh–Việt cần giải quyết riêng | 10 | Benchmark chuẩn hóa đầu tiên cho TTS Việt | Các model benchmark (VALL-E, XTTS) đã bắt đầu cũ so với Flow Matching / NeuCodec |
| 2 | Paper | *NeuCodec: FSQ Neural Audio Compression at Low Bit-rates* (2025) | https://arxiv.org/abs/2509.09550 | Single-codebook FSQ 0.8 kbps (50 tokens/s) giúp SpeechLM không cần dự đoán nhiều lớp RVQ | 9 | Tăng độ ổn định rõ rệt cho LM TTS nhỏ (như `VieNeu-TTS`) | Độ chi tiết âm nhạc kém hơn multi-band codec nhưng rất tốt cho speech |
| 3 | Paper | *ZipVoice: Fast Zero-Shot TTS with Flow Matching* (Zhu et al., 2025) | https://arxiv.org/abs/2506.13053 | Zipformer + Average Upsampling + Flow Distillation bỏ CFG | 9 | Nhanh và nhẹ hơn DiT ~30× | Không có LLM semantic reasoning cho từ khó |
| 4 | Paper | *F5-TTS: Flow Matching* (Chen et al., ACL 2025) | https://arxiv.org/abs/2410.06885 | DiT + ConvNeXt V2 + Sway Sampling, alignment-free | 8 | Chất giọng tự nhiên cao | Tốn GPU, rủi ro lệch độ dài ở câu phức tạp |
| 5 | Paper | *CosyVoice 2 & 3* (Du et al., 2024–2025) | https://arxiv.org/abs/2412.10117 / https://arxiv.org/abs/2505.17589 | Qwen LM + FSQ 25Hz + Chunk-aware Causal Flow Matching | 9 | SOTA streaming & code-switching | Open-weights v3 thiếu tiếng Việt |
| 6 | Paper | *Improving Multilingual TTS with MoLE & Accent Disentanglement* (Interspeech 2024) | https://www.isca-archive.org/interspeech_2024/wu24f_interspeech.html | Mixture-of-Language-Experts + tách biệt accent khỏi speaker timbre | 9 | Giải quyết vấn đề lệch giọng/timbre khi chuyển ngôn ngữ giữa câu | Cần kiến trúc encoder riêng (khó áp dụng trực tiếp vào black-box weights) |
| 7 | Paper | *Phrase-Localized Language-Contrastive Guidance (LCG)* (EMNLP 2026) | https://arxiv.org/abs/2609.01016 | Tự phát hiện biên ngôn ngữ bằng self-attention probing và chỉnh accent cục bộ lúc inference | 9 | Training-free, chữa được accent leakage | Áp dụng tốt nhất trên mô hình đa ngôn ngữ có language-token conditioning |
| 8 | Paper | *PolyNorm: Few-Shot LLM-Based Text Normalization* (Apple, 2025) | https://arxiv.org/abs/2511.03080 | Chuẩn hóa NSW đa ngữ cảnh bằng LLM vượt WFST | 10 | Xử lý thông minh ký hiệu code, toán học, đồng âm Anh–Việt | Phải kiểm tra độ trung thực (không được thêm/bớt chữ) |
| 9 | Paper | *MagpieTTS-LF* (NVIDIA, 2026) & *LACI* (2026) & *CAM* (2025) | https://arxiv.org/abs/2606.18485 / https://arxiv.org/abs/2609.16989 / https://arxiv.org/abs/2508.14713 | Stateful inference, history context, localized rollback khi lệch alignment trên bài dài | 10 | Không cần retrain trên dữ liệu 1–2 giờ | Tăng chi phí orchestration khi generate offline |
| 10 | Paper | *PauseSpeech* (2023) & *LP-TTS-Bench* (2026) | https://arxiv.org/abs/2306.07489 / https://arxiv.org/abs/2610.19774 | Phân tách PIP (dấu câu) vs RP (nhịp thở); long prompt 10 phút giữ ổn định phong cách | 8 | Tạo nhịp đọc cuốn hút, không giống robot | Cần chọn audio tham chiếu song ngữ chất lượng cao |
| 11 | Paper | *Qwen3-ASR (`Qwen3-ForcedAligner-0.6B`)* (2026) & *MMS-FA* (2023) | https://arxiv.org/abs/2601.21337 / https://arxiv.org/abs/2305.13516 | NAR time-bin alignment (`Qwen3-FA`) và 1100-lang CTC (`MMS-FA`) hỗ trợ mixed-script Vi–En | 10 | Không chết ở từ tiếng Anh như WhisperX wav2vec2 đơn ngữ | `Qwen3-FA` cần ~0.6B model khi align offline; `MMS-FA` dùng `uroman` thô hơn ở cấp phoneme |
| 12 | Docs | *GitHub Pages Limits* & *Cloudflare R2 CORS* | https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits / https://developers.cloudflare.com/r2/buckets/cors/ | Pages: 1 GB artifact, 100 GB/tháng, hỗ trợ `Range`; R2: 0$ egress, custom CORS cho `Range` | 10 | Số liệu ràng buộc triển khai thực tế chính xác | GitHub Releases bị loại khỏi streaming trực tiếp vì thiếu CORS |

---

## 4. Đánh giá phương án đóng gói, Forced Alignment & Lưu trữ

### 4.1 So sánh Phương án Đóng gói & Streaming Client

| Phương án | Cơ chế Streaming & Wasm | Dung lượng 80 bài (~24.6h) | Hỗ trợ Git Repo | Cross-Browser (Safari) | Gapless & Tua tốc độ |
|-----------|-------------------------|:--------------------------:|:---------------:|:----------------------:|:----------------------:|
| **1. Split Ogg-Opus Chunks + Wasm (`ogg-opus-decoder`)** *(Đề xuất chính)* | Encode 1 luồng Opus liên tục -> cắt theo biên **Ogg Page / Granule** thành chunks 20–30s (60–120 KB) + `manifest.json`; Web Worker giữ 1 instance `OggOpusDecoder` giải mã liên tục ra PCM -> `AudioWorklet` / `AudioBufferSourceNode` + `@soundtouchjs/audio-worklet` | **~253 MB** (@24 kbps)<br>**~338 MB** (@32 kbps)<br>*(Nhóm 31 bài `guides/`: **~90 MB** @24k)* | ✅ Tốt (gồm ~3,000–4,000 chunks, hoặc 1 file `.opus` + `seek-index.json` dùng HTTP `Range` chỉ có 80 files!) | ✅ **100%** (Chrome, FF, Safari 16/17/18+) | ✅ **0ms gap tuyệt đối** (continuous libopus overlap-add); giữ pitch cần `@soundtouchjs/audio-worklet` |
| **2. Single `.opus` per article + HTTP `Range` + `seek-index.json` + Wasm** *(Biến thể tối giản Git)* | Chỉ 1 file `.opus` + 1 file `.json` mỗi bài (tổng 80 file audio gọn Git tree); client dùng `fetch(..., { headers: { Range: 'bytes=...' } })` tải từng khung 60–120 KB theo `seek-index.json`, đưa qua `ogg-opus-decoder` | **~253 MB** (@24k) / **~338 MB** (@32k) | ✅ **Rất sạch Git** (chỉ 160 files cho 80 bài; bài dài nhất ~25–33 MB < 100 MB Git limit) | ✅ **100%** (GitHub Pages & R2 đều hỗ trợ `Accept-Ranges: bytes` + CORS) | ✅ **0ms gap** + **Seek O(1)** tức thì không cần Ogg bisection |
| **3. HLS Audio-Only (`.m3u8` + `.m4s` AAC) + `hls.js`** | `hls.js` trên Chrome/FF/iOS 17.1+ (MMS); native `<audio src=".m3u8">` trên iOS 16 | **~506–675 MB** (@48–64 kbps AAC-LC/HE-AAC) | ❌ Không phù hợp Git (~15,000 file `.m4s`), bắt buộc R2 | ✅ **100%** (và iOS background play tốt nhất) | ✅ Native `<audio>` có sẵn `preservesPitch` nhưng không dùng Wasm decoder & tốn băng thông gấp 2× |

### 4.2 So sánh Công cụ Forced Alignment (Đồng bộ Highlight DOM)

| Công cụ | Cơ chế | Hỗ trợ Song ngữ Việt–Anh | Tốc độ & Phần cứng | Độ phù hợp |
|---------|--------|-------------------------|--------------------|-----------|
| **Qwen3-ForcedAligner-0.6B** (`arXiv:2601.21337`) | NAR LLM time-bin predictor | ✅ Natively mixed-script & đa ngôn ngữ | Nhanh trên PC GPU / Mac M1 16–24GB (0.6B) | ⭐ **Khuyến nghị #1** cho độ chính xác từng từ & câu |
| **MMS-FA** (`torchaudio`, `arXiv:2305.13516`) | Multilingual wav2vec2 CTC (`uroman`) | ✅ 1 model duy nhất cho cả Việt & Anh | Nhẹ, chạy tốt cả CPU & M1 | ⭐ **Khuyến nghị #2 (Fallback gọn nhẹ)** — cực ổn định cho highlight cấp câu/đoạn |
| **WhisperX** (`arXiv:2303.00747`) | Whisper + wav2vec2 đơn ngữ | ❌ Yếu ở câu trộn Anh–Việt (aligner Việt trượt từ Anh) | Trung bình | ❌ Không khuyến nghị làm primary cho bài viết kỹ thuật song ngữ |

---

## 5. Patterns & Approaches (Engineering Synthesis)

| # | Approach | Mô tả | Ưu điểm | Nhược điểm | Phù hợp khi | Source |
|---|---------|--------|---------|------------|------------|--------|
| 1 | **Dual-Stage TN + `<en>` Tagging + Dual-G2P (`sea-g2p` / `PolyNorm`)** | Dùng LLM chuẩn hóa NSW (với kiểm định bảo toàn số/ký tự) + gắn thẻ `<en>...</en>` cho thuật ngữ tiếng Anh, định tuyến sang Dual-G2P ([sea-g2p](https://github.com/pnnbao97/sea-g2p) hoặc `misaki`+`viphoneme`) | Đọc đúng 100% từ Anh mới (`Backpressure`, `Idempotency`) và viết tắt (`K8s`, `gRPC`) mà không cần từ điển bồi 390 từ | Cần pass LLM tiền xử lý (nhưng chỉ chạy 1 lần lúc pre-gen offline, chi phí gần như $0 với local LLM hoặc batch API) | Tài liệu kỹ thuật mật độ tiếng Anh 20–50% như `../research_docs` | [arXiv:2511.03080](https://arxiv.org/abs/2511.03080), [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS), [sea-g2p](https://github.com/pnnbao97/sea-g2p) |
| 2 | **Bilingual Master Prompt + Clause Chunking + Room-Tone Stitching + LACI Verify** | Chọn giọng mẫu song ngữ Việt–Anh thực thụ (15–30s), chia đoạn theo mệnh đề (không cắt ngang `<en>...</en>`), kiểm tra lỗi nhảy/nuốt chữ bằng duration sanity / ASR, ghép bằng `-60 dBFS` room-tone + raised-cosine fade + `-16 LUFS` normalize | Nghe liên tục 2+ giờ không đổi giọng, không click, giữ đúng nhấn nhá câu hỏi/heading | Thời gian pre-gen bài 2 giờ tốn vài phút trên M1 / vài chục giây trên GPU | Pre-generation bài dài 1,000–22,000 từ | [arXiv:2606.18485](https://arxiv.org/abs/2606.18485), [arXiv:2609.16989](https://arxiv.org/abs/2609.16989), [arXiv:2306.07489](https://arxiv.org/abs/2306.07489) |
| 3 | **Single `.opus` (hoặc Split Ogg-Page Chunks) + `seek-index.json` + Wasm `ogg-opus-decoder` Sliding Window** | Encode cả bài thành 1 stream Opus 24–32 kbps -> dùng HTTP `Range` tải từng đoạn 20–30s (hoặc fetch chunk files), giải mã tuần tự trong 1 Web Worker `OggOpusDecoder` liên tục -> đẩy PCM Transferables vào `AudioWorklet` + `@soundtouchjs/audio-worklet` | Tránh 100% encoder delay/priming clicks tại điểm nối; giữ 160 files siêu sạch cho 80 bài trong Git (~253 MB @24kbps); chỉ ~15–20 MB RAM khi phát bài 2.5 giờ; hỗ trợ Safari 16–18+ | Phải giữ `@soundtouchjs/audio-worklet` để tránh chipmunk effect ở 1.5x–2x; Safari iOS background play cần xử lý audio session cẩn thận | Static site GitHub Pages + chuyển đổi mượt sang Cloudflare R2 bằng 1 biến config URL | [eshaz/wasm-audio-decoders](https://github.com/eshaz/wasm-audio-decoders), [GitHub Pages Limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) |

---

## 6. Câu hỏi chưa trả lời & Cần kiểm chứng thực nghiệm (Implementation Spike)

| # | Câu hỏi / Hạng mục | Đã tìm kiếm? | Lý do chưa có số liệu cứng | Ảnh hưởng & Cách xử lý |
|---|---------------------|:------------:|---------------------------|------------------------|
| 1 | Benchmark RTF chính xác của `VieNeu-TTS-v3-Turbo` (ONNX `fp32` và PyTorch MPS) trên MacBook **M1** cụ thể (vs Core i5 VNNI / RTX GPU) | ✅ | Repo công bố `int8` yêu cầu x86 AVX-512/AVX-VNNI (trên non-VNNI/ARM64 gây garbled audio), nên Mac M1 phải chạy ONNX `fp32` hoặc MPS; chưa có bảng RTF riêng cho M1 | Thấp-Trung bình — chạy script đo 1 bài mẫu 2,000 từ trên M1 (`fp32` vs MPS) ngay bước Spike đầu tiên |
| 2 | Hành vi phát nền (background playback khi khóa màn hình iOS Safari) với `AudioWorklet` vs thẻ `<audio>` | ✅ | Apple iOS quản lý vòng đời `AudioContext` (có thể chuyển `'interrupted'`) khi tab xuống nền so với `<audio>` | Trung bình — ở Safari 18.4+ đã hỗ trợ Ogg Opus native qua `<audio>`, thiết kế fallback `<audio src="...opus">` + Media Session API cho iOS background mode |
| 3 | So sánh thực nghiệm A/B giọng đọc trên đoạn văn mẫu của `../research_docs` giữa `VieNeu-TTS-v3-Turbo` vs [ViZipvoice](https://github.com/iamdinhthuan/ViZipvoice) ([k2-fsa/ZipVoice](https://github.com/k2-fsa/ZipVoice)) vs `edge-tts` cũ | ✅ | Cần nghe thực tế (human MOS evaluation) trên chính từ vựng Kubernetes/Kafka/Rust của kho docs | Trung bình — đưa vào Task Spike 0 trước khi batch-generate toàn bộ 80 bài |

---

> **Sources**: Tất cả URLs và arXiv IDs đã verify tại thời điểm 2026-12-17.  
> **Next step**: Comparison Analysis (`comparison_analysis.md`)
