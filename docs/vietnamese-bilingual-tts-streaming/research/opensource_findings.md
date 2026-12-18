---
type: opensource_findings
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
target_tech_stack: "Local Pre-gen (macOS M1 MLX/MPS/ONNX & PC CUDA/CPU) + VitePress Static + JS/Wasm Client"
status: phase_2_complete
---

# Kết quả tìm kiếm Open Source: Bilingual Vietnamese–English TTS & Client Wasm Audio Streaming

> Đánh giá toàn diện các dự án open source (2024–2026) cho hai lớp bài toán: (A) Sinh giọng đọc song ngữ Việt–Anh giàu ngữ điệu chạy local trên macOS M1 (16–24GB RAM) & PC GPU/CPU; (B) Giải mã & stream audio mượt mà bằng JavaScript/WebAssembly trên static site (`../research_docs`).

---

## 1. Tổng quan tìm kiếm

| Mục | Nội dung |
|-----|----------|
| **Tính năng** | `vietnamese-bilingual-tts-streaming` |
| **Ngày tìm kiếm** | 2026-12-17 |
| **Số dự án tìm thấy** | 18 dự án (12 TTS models/runtimes + 6 Client Wasm/Streaming libs) |
| **Số dự án đánh giá chi tiết** | 8 dự án trọng điểm (6 TTS/Runtimes + 2 Client Streaming/Wasm) |
| **Tech stack mục tiêu** | Pre-generation: Python (ONNX Runtime / PyTorch MPS / CUDA / Apple MLX); Client: TypeScript + Vue 3 (VitePress) + WebAssembly + Web Audio API / MSE |

### Chiến lược tìm kiếm

| # | Query | Kết quả | Ghi chú |
|---|-------|---------|---------|
| 1 | `"VieNeu-TTS" pnnbao-ump github huggingface mlx gguf code-switching` | Phát hiện [pnnbao97/VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) (~3,860 stars, v3-Turbo 48kHz, [sea-g2p](https://github.com/pnnbao97/sea-g2p), Apache 2.0) | Xác minh ONNX `fp32` (macOS ARM64/M1), `int8` (chỉ x86 VNNI) & CUDA Graphs |
| 2 | `"F5-TTS-Vietnamese" OR "EraX-F5-TTS" OR "f5-tts-mlx" vietnamese github` | Phát hiện [nguyenthienhy/F5-TTS-Vietnamese](https://github.com/nguyenthienhy/F5-TTS-Vietnamese), [EraX-AI/viF5TTS](https://github.com/EraX-AI/viF5TTS), [lucasnewman/f5-tts-mlx](https://github.com/lucasnewman/f5-tts-mlx) | Làm rõ rào cản license phi thương mại & cần convert weight sang MLX |
| 3 | `"ZipVoice" k2-fsa vietnamese TTS github huggingface` | Phát hiện [k2-fsa/ZipVoice](https://github.com/k2-fsa/ZipVoice), [iamdinhthuan/ViZipvoice](https://github.com/iamdinhthuan/ViZipvoice) (~7000h Vi+En), [hynt/ZipVoice-Vietnamese-2500h](https://huggingface.co/hynt/ZipVoice-Vietnamese-2500h) | Nhanh hơn DiT ~30× nhờ Zipformer + Flow Distillation (~123M) |
| 4 | `"Kokoro-Vietnamese" OR "viterbox-tts" OR "Blaizzy/mlx-audio" github` | Phát hiện [iamdinhthuan/Kokoro-Vietnamese](https://github.com/iamdinhthuan/Kokoro-Vietnamese) (82M, `vig2p`), [iamdinhthuan/viterbox-tts](https://github.com/iamdinhthuan/viterbox-tts) (~675M), [Neywa-Labs/mlx-audio](https://github.com/Neywa-Labs/mlx-audio) (~8.45k stars) | Làm rõ `Qwen3-TTS`, `CosyVoice 3` open-weights chưa có tiếng Việt native |
| 5 | `"eshaz/wasm-audio-decoders" "ogg-opus-decoder" "hls.js" "soundtouchjs" "ringbuf.js"` | Phát hiện bộ giải mã Wasm `ogg-opus-decoder` (~114.9 KiB), `opus-decoder` (~85.5 KiB), `@soundtouchjs/audio-worklet`, `hls.js` | Không cần `SharedArrayBuffer` trên GitHub Pages, chạy được mọi phiên bản Safari |

---

## 2. Danh sách dự án tìm thấy

### 2.1 Nhóm A — SOTA TTS Models & Runtimes (macOS M1 / PC GPU / CPU)

| # | Tên dự án | URL | Stars / Downloads | License | Kiến trúc & Params | Đánh giá? |
|---|----------|-----|-------------------|---------|-------------------|-----------|
| 1 | **VieNeu-TTS (`v3-Turbo` / `v3-Nano`)** | https://github.com/pnnbao97/VieNeu-TTS | ~3,860 GH stars; >2.6M HF downloads/tháng | **Apache 2.0** (v3 open) | Custom LM + `MOSS-Audio-Tokenizer-Nano` (48 kHz) + [sea-g2p](https://github.com/pnnbao97/sea-g2p); `v3-Turbo` (chưa công bố số params chính xác), `v3-Nano` (48M) | ✅ Có |
| 2 | **ViZipvoice** (`iamdinhthuan`) | https://github.com/iamdinhthuan/ViZipvoice | ~28 GH stars (nền [k2-fsa/ZipVoice](https://github.com/k2-fsa/ZipVoice) ~1,127 stars) | **Apache 2.0** (kèm khuyến nghị đạo đức chống mạo danh) | Zipformer + Flow Matching + `vocos-mel-24khz` + `soe-vinorm`; ~123M | ✅ Có |
| 3 | **Viterbox** (`viterbox-tts` / [HF dolly-vn/viterbox](https://huggingface.co/dolly-vn/viterbox)) | https://github.com/iamdinhthuan/viterbox-tts | ~127 GH stars | **CC BY-NC 4.0** (Phi thương mại) | Chatterbox Multilingual fine-tune (T3 520M + S3Gen 150M + VoiceEnc ~5M = ~675M, 24 kHz) | ✅ Có |
| 4 | **Kokoro-Vietnamese (`kokoro_vi`)** | https://github.com/iamdinhthuan/Kokoro-Vietnamese | ~127 GH stars; ~84+ HF likes | **Apache 2.0** | StyleTTS 2 + iSTFTNet (82M, 24 kHz) + `vig2p` + `soe-vinorm` | ✅ Có |
| 5 | **F5-TTS-Vietnamese** & **`f5-tts-mlx`** | https://github.com/nguyenthienhy/F5-TTS-Vietnamese & https://github.com/lucasnewman/f5-tts-mlx | ~194 & ~649 GH stars (gốc ~15.8k stars) | Code **MIT**; Checkpoints **CC-BY-NC-SA-4.0** | DiT Flow Matching + Vocos 24 kHz (~300M) | ✅ Có |
| 6 | **mlx-audio** (`Neywa-Labs` / `Blaizzy`) | https://github.com/Neywa-Labs/mlx-audio | ~8,450 GH stars | **MIT** (code) | Native Apple MLX toolkit (Kokoro, Chatterbox, Qwen3-TTS, F5-TTS, CosyVoice, Spark-TTS) | ✅ Có (Runtime) |
| 7 | **StyleTTS2-lite-vi** (`dangtr0408`) | https://github.com/dangtr0408/StyleTTS2-lite | ~46+ GH stars; ~29+ HF likes | Code **MIT**; Weights **CC-BY-NC-SA-4.0** | StyleTTS 2 rút gọn (~90M, 189 IPA tokens, tag `[en-us]{...}`) | ❌ Tham khảo phụ |
| 8 | **ZipVoice-Vietnamese-2500h** (`hynt`) | https://huggingface.co/hynt/ZipVoice-Vietnamese-2500h | ~35+ HF likes | **CC-BY-NC-SA-4.0** (Gated) | ZipVoice + `espeak-ng vi` (~123M) | ❌ Nhóm chung với ViZipvoice |
| 9 | **VietVoice-TTS** (`nguyenvulebinh`) | https://github.com/nguyenvulebinh/VietVoice-TTS | ~114+ GH stars | **MIT** | Modular Neural TTS + ONNX Runtime | ❌ Thiếu bằng chứng code-switching |
| 10 | **viXTTS** (`capleaf` / `thinhlpg`) | https://huggingface.co/capleaf/viXTTS | ~100+ HF likes; demo >500 stars | **CPML** (Phi thương mại) | XTTS-v2.0.3 AR Transformer (~1.88 GB weights, 24 kHz) | ❌ Thế hệ cũ, nặng & chậm trên CPU/Mac |
| 11 | **Qwen3-TTS / CosyVoice 3 / Fish Speech** | https://github.com/QwenLM/Qwen3-TTS ([HF Collection](https://huggingface.co/collections/Qwen/qwen3-tts)) / https://github.com/QwenAudio/CosyVoice / https://github.com/fishaudio/fish-speech | 420+ / ~24.7k / ~34.2k stars | Apache 2.0 / Research License | End-to-End Codec LM (0.5B–4B) | ❌ Loại làm primary (Qwen3 & CosyVoice 3 open-weights thiếu tiếng Việt native; Fish Speech lỗi tokenization tiếng Việt [Issue #1294](https://github.com/fishaudio/fish-speech/issues/1294)) |
| 12 | **IndexTTS2-VN / Vi-SparkTTS-0.5B** | https://huggingface.co/dinhthuan/index-tts-2-vietnamese / https://huggingface.co/DragonLineageAI/Vi-SparkTTS-0.5B | Dự án mới (~23+ likes) | Apache 2.0 / CC-BY-NC-ND-4.0 | 0.5B LLM + BigVGAN / BiCodec | ❌ Còn mới, chưa có benchmark chuẩn cho long-form CS |

### 2.2 Nhóm B — Client WebAssembly Audio Decoding, Pitch-Preserving DSP & Streaming

| # | Tên dự án | URL | Stars / Size | License | Vai trò | Đánh giá? |
|---|----------|-----|--------------|---------|---------|-----------|
| 13 | **eshaz/wasm-audio-decoders (`ogg-opus-decoder`)** | https://github.com/eshaz/wasm-audio-decoders | Inline Wasm **~114.9 KiB** (minified) | **MIT** | Giải mã Ogg Opus → PCM Float32 trong Web Worker, không cần `SharedArrayBuffer` | ✅ Có |
| 14 | **video-dev/hls.js** | https://github.com/video-dev/hls.js | ~17.1k GH stars; ~70–80 KB gzip | **Apache 2.0** | Streaming HLS `.m3u8` + `.m4s` AAC qua MSE / `ManagedMediaSource` | ✅ Có |
| 15 | **SoundTouchJS (`@soundtouchjs/audio-worklet`)** | https://github.com/cutterbl/SoundTouchJS | TypeScript WSOLA AudioWorklet (~321 GH stars) | **MPL-2.0** | Giữ nguyên cao độ (pitch) khi tua tốc độ 0.5x–2.0x trên Web Audio API | ❌ Tích hợp phụ trợ |
| 16 | **padenot/ringbuf.js** | https://github.com/padenot/ringbuf.js | Lock-free SPSC RingBuffer | **MPL-2.0 / MIT** | Truyền PCM zero-GC giữa Worker ↔ AudioWorklet khi có `SharedArrayBuffer` | ❌ Tùy chọn nâng cao |
| 17 | **gzuidhof/coi-serviceworker** | https://github.com/gzuidhof/coi-serviceworker | Service Worker ~2 KB | **MIT** | Bật COOP/COEP trên GitHub Pages nếu dùng `SharedArrayBuffer` | ❌ Không ưu tiên (tránh phức tạp SW reload) |
| 18 | **ffmpegwasm/ffmpeg.wasm** | https://github.com/ffmpegwasm/ffmpeg.wasm | ~15k+ GH stars; **~24–31+ MB Wasm** | **MIT** | Transcode/demux đa năng | ❌ Loại (quá nặng, dễ OOM trên mobile Safari) |

---

## 3. Bảng đánh giá (Scoring Matrix)

### Tiêu chí đánh giá

| Tiêu chí | Trọng số | 1-3 (Low) | 4-6 (Med) | 7-10 (High) |
|----------|----------|-----------|-----------|-------------|
| **Feature completeness** | 20% | Thiếu core features | Có tính năng cơ bản | Đầy đủ (prosody, CS Anh–Việt, chunking) |
| **Applicability** (phù hợp stack) | 15% | Không chạy được trên M1/PC hoặc static web | Chạy được nhưng phải vá/convert nhiều | Cắm chạy ngay trên Mac M1 & PC GPU/CPU |
| **Activity** | 15% | Không commit 6+ tháng | Cập nhật hàng tháng | Rất tích cực (2025–2026) |
| **Documentation** | 15% | Thiếu docs | Có README cơ bản | Docs đầy đủ, API/benchmark rõ |
| **Code quality** | 15% | Rời rạc, khó tái lập | Chạy ổn với vài script | Đóng gói chuẩn (PyPI/npm, typed, modular) |
| **Community** | 10% | < 100 stars | 100–1,000 stars | > 1,000 stars |
| **Popularity** | 10% | Ít người dùng | Đang tăng nhanh | Phổ biến rộng rãi |

### Kết quả đánh giá chi tiết Top 8 (6 TTS/Runtimes + 2 Client Streaming)

#### 1. VieNeu-TTS (`pnnbao97/VieNeu-TTS` — v3 Turbo / Nano)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 9.5 | 20% | 1.90 | 48 kHz Hi-Fi, `sea-g2p` song ngữ Việt–Anh tự nhiên, 23–25 giọng 3 miền, clone 3–5s, emotion tags, batch mode |
| Applicability | 8.5 | 15% | 1.28 | `pip install vieneu` ONNX `fp32` torch-free chạy trên Mac M1 ARM64 & PC CPU (`int8` chỉ dành cho x86 AVX-512/AVX-VNNI để tránh rè); CUDA Graphs trên PC GPU; Apache 2.0 |
| Activity | 9.5 | 15% | 1.43 | Phát triển cực mạnh 2025–2026 (v2 → v3 Turbo/Nano → OpenAI-compatible API) |
| Documentation | 8.5 | 15% | 1.28 | README chi tiết, có HF model cards, hướng dẫn ONNX/LMDeploy/SDK đầy đủ |
| Code quality | 8.5 | 15% | 1.28 | PyPI package chuẩn, API OpenAI `/v1/audio/speech`, hỗ trợ batch/streaming; thiếu built-in word timestamp |
| Community | 9.5 | 10% | 0.95 | ~3,860 GH stars |
| Popularity | 9.5 | 10% | 0.95 | >2.6M HF downloads/tháng; cộng đồng TTS Việt sử dụng rộng rãi nhất |
| **Tổng điểm** | | | **9.07 / 10** | *(exact: 9.05)* |

#### 2. ViZipvoice (`iamdinhthuan/ViZipvoice` + nền `k2-fsa/ZipVoice`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 8.0 | 20% | 1.60 | ~123M params, train ~6,500h Việt + ~500h Anh, zero-shot cloning sạch, Flow Distillation nhanh ~30× DiT |
| Applicability | 8.0 | 15% | 1.20 | Nhẹ, chạy PyTorch MPS trên M1 và GPU/CPU PC; Apache 2.0; char tokenizer (244 tokens) cần TN tốt cho từ Anh phức tạp |
| Activity | 8.5 | 15% | 1.28 | `k2-fsa/ZipVoice` & `ViZipvoice` mới nổi bật 2025–2026 |
| Documentation | 7.0 | 15% | 1.05 | Có README + HF Space demo; docs tinh chỉnh tiếng Anh-Việt và export ONNX cho bản VN còn ít |
| Code quality | 8.0 | 15% | 1.20 | Dựa trên codebase `k2-fsa` sạch và chuẩn mực |
| Community | 6.0 | 10% | 0.60 | Upstream `k2-fsa/ZipVoice` >1,100 stars; fork `ViZipvoice` ~27+ stars |
| Popularity | 6.5 | 10% | 0.65 | Tăng trưởng nhanh trong nhóm Flow Matching gọn nhẹ |
| **Tổng điểm** | | | **7.58 / 10** | *(exact: 7.575)* |

#### 3. Viterbox (`iamdinhthuan/viterbox-tts` / [dolly-vn/viterbox](https://huggingface.co/dolly-vn/viterbox))

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 8.5 | 20% | 1.70 | Expressive prosody cực tốt (`exaggeration`, `sentence_pause_ms`, `crossfade_ms`), auto long-form chunking, >3,000h VN |
| Applicability | 5.5 | 15% | 0.83 | **Rào cản lớn: CC BY-NC 4.0** (phi thương mại); ~675M params nặng hơn cho CPU/M1 MPS so với VieNeu ONNX |
| Activity | 8.0 | 15% | 1.20 | Mới phát triển trên nền Chatterbox Multilingual |
| Documentation | 7.5 | 15% | 1.13 | HF card & script ví dụ rõ các tham số prosody/chunking |
| Code quality | 7.5 | 15% | 1.13 | Wrapper rõ ràng, tích hợp sẵn crossfade và chia câu |
| Community | 5.5 | 10% | 0.55 | Upstream Chatterbox rất lớn; fork VN mới |
| Popularity | 6.0 | 10% | 0.60 | Được cộng đồng audiobook/storytelling VN quan tâm |
| **Tổng điểm** | | | **7.14 / 10** | |

#### 4. Kokoro-Vietnamese (`iamdinhthuan/Kokoro-Vietnamese`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 6.5 | 20% | 1.30 | 82M params, 14 giọng preset, không voice cloning, `vig2p` yếu khi đọc từ tiếng Anh xen kẽ câu Việt |
| Applicability | 8.0 | 15% | 1.20 | Apache 2.0, `kokoro_vi.onnx` chạy siêu nhanh trên mọi CPU (Mac M1, PC); không phù hợp nếu yêu cầu nhấn nhá diễn cảm & Eng-Viet chuẩn nguyên bản |
| Activity | 7.5 | 15% | 1.13 | Dựa trên StyleTTS2/Kokoro-82M ổn định |
| Documentation | 7.5 | 15% | 1.13 | Hướng dẫn sử dụng `vig2p` + ONNX khá rõ |
| Code quality | 7.5 | 15% | 1.13 | Kiến trúc gọn nhẹ, có Duration Predictor nội tại |
| Community | 7.0 | 10% | 0.70 | ~120+ GH stars, ~84+ HF likes |
| Popularity | 7.0 | 10% | 0.70 | Phổ biến cho bot/assistant nhẹ |
| **Tổng điểm** | | | **7.29 / 10** | |

#### 5. F5-TTS-Vietnamese & `f5-tts-mlx` (`nguyenthienhy` + `lucasnewman`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 7.5 | 20% | 1.50 | Cloning rất tự nhiên, nhưng dễ drift/ảo giác trên bài dài và nhiều bước DiT (~300M) |
| Applicability | 5.5 | 15% | 0.83 | `f5-tts-mlx` chạy native M1 rất mượt nhưng **phải tự convert weight VN**; checkpoint dính **CC-BY-NC-SA-4.0** |
| Activity | 7.5 | 15% | 1.13 | Upstream F5-TTS rất active; bản VN ổn định |
| Documentation | 7.0 | 15% | 1.05 | Hướng dẫn train/infer cơ bản, thiếu hướng dẫn port MLX chính thức cho tiếng Việt |
| Code quality | 7.5 | 15% | 1.13 | Sạch, nhưng chưa đóng gói unified CLI cho long-form tech docs |
| Community | 8.5 | 10% | 0.85 | F5-TTS gốc ~15.8k stars |
| Popularity | 8.0 | 10% | 0.80 | Rất phổ biến cho cloning 2024–2025 trước khi VieNeu/ZipVoice bùng nổ |
| **Tổng điểm** | | | **7.29 / 10** | |

#### 6. `eshaz/wasm-audio-decoders` (`ogg-opus-decoder`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 9.0 | 20% | 1.80 | Giải mã Ogg Opus + raw Opus tốc độ 50–200× realtime, có sẵn `OggOpusDecoderWebWorker`, hỗ trợ streaming chunk liên tục |
| Applicability | 9.5 | 15% | 1.43 | Chỉ **~114.9 KiB** minified inline Wasm; **không cần `SharedArrayBuffer`**, chạy 100% Chrome/Firefox/Safari iOS 16–18+ trên GitHub Pages |
| Activity | 8.5 | 15% | 1.28 | Duy trì ổn định, đã cập nhật Opus 1.5 (`opus-ml` option) |
| Documentation | 8.5 | 15% | 1.28 | README & API TypeScript cực kỳ rõ ràng |
| Code quality | 9.0 | 15% | 1.35 | Typed tốt, inline yEnc+gzip giúp VitePress bundle không lỗi path Wasm |
| Community | 8.0 | 10% | 0.80 | Standard de-facto cho Opus Wasm trên web |
| Popularity | 8.5 | 10% | 0.85 | Được dùng rộng rãi trong web audio/podcast players |
| **Tổng điểm** | | | **8.79 / 10** | |

#### 7. `video-dev/hls.js`

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 9.5 | 20% | 1.90 | Adaptive streaming, prefetch lookahead, sliding buffer eviction, auto retry |
| Applicability | 7.5 | 15% | 1.13 | Tốt nhất với AAC `.m4s` trên R2, nhưng tạo quá nhiều file nhỏ nếu lưu Git và dùng AAC tốn dung lượng gấp ~1.5–2× Opus |
| Activity | 9.5 | 15% | 1.43 | Phát triển liên tục, hỗ trợ Safari `ManagedMediaSource` (iOS 17.1+) |
| Documentation | 9.5 | 15% | 1.43 | Tài liệu chuẩn công nghiệp |
| Code quality | 9.5 | 15% | 1.43 | Rất trưởng thành, test coverage cao |
| Community | 9.5 | 10% | 0.95 | ~17.1k stars |
| Popularity | 9.5 | 10% | 0.95 | Tiêu chuẩn web streaming |
| **Tổng điểm** | | | **9.20 / 10** | *(sum của các mục làm tròn: 9.22)* |

#### 8. `Neywa-Labs/mlx-audio` (Runtime Toolkit cho Apple Silicon MLX)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú |
|----------|------------|----------|----------------|---------|
| Feature completeness | 7.5 | 20% | 1.50 | Đa kiến trúc (Kokoro, Chatterbox, Qwen3-TTS, F5-TTS, CosyVoice, Spark-TTS) + quant 3/4/6/8-bit; **thiếu preset checkpoint tiếng Việt sẵn** |
| Applicability | 5.0 | 15% | 0.75 | Chỉ chạy macOS Apple Silicon (không chạy PC GPU); cần tự viết adapter port trọng số VN (`viterbox`/`kokoro_vi`) |
| Activity | 9.5 | 15% | 1.43 | Cập nhật rất tích cực 2025–2026 |
| Documentation | 8.5 | 15% | 1.28 | Docs Python & Swift SDK rõ ràng |
| Code quality | 8.5 | 15% | 1.28 | Kiến trúc chuẩn, có studio UI & OpenAI API |
| Community | 9.5 | 10% | 0.95 | ~8,450 GH stars |
| Popularity | 9.0 | 10% | 0.90 | Chuẩn mực MLX audio trên Mac |
| **Tổng điểm** | | | **8.08 / 10** | *(Runtime tham chiếu cho Mac M1)* |

### Bảng tóm tắt điểm

| # | Dự án | Feature | Applicability | Activity | Docs | Code | Community | Popularity | **Tổng** |
|---|-------|---------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **video-dev/hls.js** | 9.5 | 7.5 | 9.5 | 9.5 | 9.5 | 9.5 | 9.5 | **9.20** |
| 2 | **VieNeu-TTS (`v3-Turbo`)** | 9.5 | 8.5 | 9.5 | 8.5 | 8.5 | 9.5 | 9.5 | **9.05** |
| 3 | **ogg-opus-decoder (Wasm)** | 9.0 | 9.5 | 8.5 | 8.5 | 9.0 | 8.0 | 8.5 | **8.78** |
| 4 | **Neywa-Labs/mlx-audio** *(Runtime)* | 7.5 | 5.0 | 9.5 | 8.5 | 8.5 | 9.5 | 9.0 | **8.08** |
| 5 | **ViZipvoice** | 8.0 | 8.0 | 8.5 | 7.0 | 8.0 | 6.0 | 6.5 | **7.58** |
| 6 | **Kokoro-Vietnamese** | 6.5 | 8.0 | 7.5 | 7.5 | 7.5 | 7.0 | 7.0 | **7.28** |
| 7 | **F5-TTS-VN / f5-tts-mlx** | 7.5 | 5.5 | 7.5 | 7.0 | 7.5 | 8.5 | 8.0 | **7.28** |
| 8 | **Viterbox** | 8.5 | 5.5 | 8.0 | 7.5 | 7.5 | 5.5 | 6.0 | **7.13** |

*(Lưu ý: Trọng số gốc chưa làm tròn: `9.20`, `9.05`, `8.78`, `8.08`, `7.58`, `7.28`, `7.28`, `7.13`. `hls.js` đạt điểm tổng cao nhất nhờ độ trưởng thành hệ sinh thái web, nhưng `ogg-opus-decoder` đạt `Applicability = 9.5` so với `7.5` cho bài toán lưu Opus trong Git/Static & Wasm decoding).*

---

## 4. Gap Analysis chi tiết

### VieNeu-TTS (`v3-Turbo` / `v3-Nano`) — Gap Analysis

**Overall Score**: 9.05 / 10  
**URL**: https://github.com/pnnbao97/VieNeu-TTS

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Giọng Việt & Prosody | ✅ | | 48 kHz Hi-Fi, 23–25 giọng 3 miền, tự nhiên khi đọc đoạn dài | Emotion tags (`[cười]`, `[thở dài]`) vẫn đang ở mức experimental |
| Code-Switching Anh–Việt | ✅ | | Huấn luyện trên ~10,000h song ngữ + `sea-g2p` hỗ trợ `<en>...</en>` | Với thuật ngữ viết tắt IT hiếm (`kubectl`, `CQRS`), vẫn cần bước Text Normalization trước khi đưa vào `sea-g2p` |
| Mac M1 & PC Hardware | ⚠️ | | Chạy ONNX `fp32` torch-free trên Mac M1 (và `int8` trên x86 CPU có AVX-512/AVX-VNNI), CUDA Graphs trên PC GPU | **Lưu ý cứng**: `int8` gây *garbled audio* trên CPU không có VNNI (gồm ARM64 Mac M1), nên M1 phải chạy `fp32` hoặc MPS; `v3-Nano` giảm chất lượng tiếng Anh/En-Vi |
| Word/Sentence Timestamps | | ❌ | Hỗ trợ streaming & batch | Chưa tự xuất JSON word-level timestamps -> phải ghép thêm Forced Aligner (`Qwen3-ForcedAligner-0.6B` hoặc `MMS-FA`) |
| Integration (`research_docs`) | ⚠️ | | OpenAI `/v1/audio/speech` API & Python SDK | Cần viết pipeline CLI đọc Markdown + chunking + encode Opus + aligner riêng |
| License | ✅ | | Apache 2.0 sạch cho open-source v3 Turbo | Cần tránh phụ thuộc bản v4 closed/hosted |

**Verdict**: Có thể dùng trực tiếp làm **Primary Offline TTS Generator**  
**Recommendation**: **Adopt trực tiếp** `VieNeu-TTS-v3-Turbo` (ONNX `fp32` / PyTorch MPS trên Mac M1; PyTorch CUDA trên PC GPU; `int8` chỉ trên x86 CPU có VNNI) kết hợp LLM/Deterministic Text Normalization & `<en>` tagging.

---

### ViZipvoice (`iamdinhthuan/ViZipvoice`) — Gap Analysis

**Overall Score**: 7.58 / 10  
**URL**: https://github.com/iamdinhthuan/ViZipvoice

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Tốc độ & Kích thước | ✅ | | ~123M params, Zipformer + Flow Distillation nhanh ~30× DiT | Chưa có gói export ONNX `sherpa-onnx` sẵn cho checkpoint tiếng Việt `ViZipvoice` |
| Code-Switching Anh–Việt | ⚠️ | | Train trên ~6,500h Việt + ~500h Anh | Tokenizer 244 ký tự (char-level) dễ đọc lệch các từ tiếng Anh có chính tả bất quy tắc |
| Long-form Stability | ⚠️ | | Zero-shot cloning sạch theo lượt thoại | Cần tự xây thuật toán chia câu + sliding prompt + crossfade ngoài |
| Mac M1 Support | ⚠️ | | Chạy PyTorch MPS | Không có bản MLX native |
| License | ✅ | | **Apache 2.0** (theo repo/README; có khuyến nghị đạo đức chống mạo danh) | Lưu ý tuân thủ kiểm tra nguồn gốc checkpoint pretrain khi thương mại hóa |

**Verdict**: Cần kiểm thử thêm & viết wrapper  
**Recommendation**: **Tham khảo / Secondary Backup** cho bài toán cloning tốc độ cao nếu muốn so sánh A/B với VieNeu-TTS.

---

### Viterbox (`iamdinhthuan/viterbox-tts`) — Gap Analysis

**Overall Score**: 7.13 / 10  
**URL**: https://github.com/iamdinhthuan/viterbox-tts

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Expressive Prosody | ✅ | | Tham số `exaggeration`, `sentence_pause_ms`, `crossfade_ms` kiểm soát nhịp thở & nhấn nhá rất hay | Nặng (~675M params), chậm hơn đáng kể trên CPU/MPS so với VieNeu ONNX |
| Code-Switching | ⚠️ | | Kế thừa nền 23 ngôn ngữ Chatterbox | Thiên mạnh về tiếng Việt thuần; từ tiếng Anh kỹ thuật dễ bị giảm tự nhiên |
| License | | ❌ | Dễ chạy thử | **CC BY-NC 4.0** (cấm thương mại hóa) |
| Long-form Chunking | ✅ | | Tự động chia câu và crossfade tích hợp sẵn | Cần aligner ngoài để lấy timestamps |

**Verdict**: Không phù hợp làm lõi chính nếu cần song ngữ kỹ thuật chuẩn & license mở  
**Recommendation**: **Tham khảo pattern** chia câu + `sentence_pause_ms` + `crossfade_ms` của Viterbox để áp dụng cho pipeline chunking của `VieNeu-TTS`.

---

### `Neywa-Labs/mlx-audio` — Gap Analysis (Apple Silicon Runtime)

**Overall Score**: 8.08 / 10  
**URL**: https://github.com/Neywa-Labs/mlx-audio

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Apple Silicon MLX Speed | ✅ | | Native MLX, quant 3/4/6/8-bit rất nhanh trên Mac M1 Unified Memory | Chỉ chạy macOS Apple Silicon (không hỗ trợ PC GPU/Linux) |
| Vietnamese Checkpoints | | ❌ | Hỗ trợ kiến trúc Kokoro, Chatterbox, F5-TTS, CosyVoice | Chưa có preset/checkpoint tiếng Việt official tích hợp sẵn |

**Verdict**: Chưa dùng out-of-the-box cho tiếng Việt  
**Recommendation**: **Theo dõi / Tương lai** — chỉ port `viterbox` hoặc `Kokoro-Vietnamese` sang `mlx-audio` nếu benchmark ONNX `fp32` của `VieNeu-TTS` trên Mac M1 không đủ nhanh.

---

### `eshaz/wasm-audio-decoders` (`ogg-opus-decoder`) — Gap Analysis

**Overall Score**: 8.78 / 10  
**URL**: https://github.com/eshaz/wasm-audio-decoders

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Wasm Opus Decoding | ✅ | | ~114.9 KiB inline Wasm, Web Worker tích hợp, giải mã 50–200× realtime | Không tự lo transport mạng/prefetch hay AudioContext scheduling |
| Cross-Browser (Safari) | ✅ | | Giải mã đồng nhất trên Safari 16–18+ & không cần `SharedArrayBuffer` | Khi phát qua `AudioContext` thay `<audio>`, mất native `preservesPitch` |
| Gapless Stitching | ✅ | | Duy trì 1 decoder instance liên tục giúp overlap-add Ogg Opus không khe hở | Đòi hỏi file audio nguồn phải encode liên tục trước khi cắt theo biên Ogg page |
| Memory Footprint | ✅ | | Chỉ giải mã từng chunk 15–30s theo sliding window (~5.8 MB PCM/chunk) | Phải tự giải phóng `AudioBuffer` đã phát |

**Verdict**: Phù hợp tuyệt đối cho yêu cầu Wasm ghép & decode audio mượt mà trên trình duyệt  
**Recommendation**: **Adopt trực tiếp** làm lõi Wasm Decoder trong Web Worker của `TTSPlayer.vue`, kết hợp `AudioWorklet` / `AudioBufferSourceNode` lookahead scheduler + `@soundtouchjs/audio-worklet` cho tốc độ 0.5x–2.0x.

---

### `video-dev/hls.js` — Gap Analysis

**Overall Score**: 9.20 / 10  
**URL**: https://github.com/video-dev/hls.js

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Streaming & Buffering | ✅ | | Tự động prefetch, seek O(1), quản lý bộ nhớ & retry hoàn chỉnh | Không chạy được **Opus** xuyên suốt Safari MSE/MMS (bắt buộc chuyển sang AAC 48–64 kbps, nặng gấp 1.5–2×) |
| Git Storage Friendly | | ❌ | Tương thích R2/CDN xuất sắc | Chia nhỏ hàng nghìn file `.m4s` (1,200 files/bài 2h) làm phình cây thư mục Git nếu lưu trực tiếp trong repo |
| Mobile Background Audio | ✅ | | Chạy qua `<audio>` nên giữ phát nền iOS & lock-screen Media Session tốt | Phụ thuộc `<audio>` native |

**Verdict**: Xuất sắc nếu chạy 100% qua Cloudflare R2 với AAC  
**Recommendation**: **Hybrid / Optional Tier 2** — ưu tiên Split/Chunked Ogg Opus + Wasm `ogg-opus-decoder` cho khả năng lưu trữ gọn trong Git (~250 MB toàn bộ 80 bài @ 24kbps) và linh hoạt chuyển lên R2; cân nhắc HLS AAC nếu ưu tiên hàng đầu là phát nền lock-screen iOS mà chấp nhận dung lượng lớn hơn và chỉ dùng R2.

---

## 5. Tổng hợp

### Top projects xếp hạng

| Rank | Dự án | Tổng điểm | Verdict | Phù hợp nhất cho |
|------|-------|-----------|---------|------------------|
| 🥇 1 | **video-dev/hls.js** | **9.20 / 10** | Hybrid / R2 Option | Streaming AAC chuẩn phát nền iOS khi hạ tầng media đặt hoàn toàn trên R2 CDN *(Applicability thấp hơn cho Git+Opus)* |
| 🥈 2 | **VieNeu-TTS (`v3-Turbo`)** | **9.05 / 10** | Adopt trực tiếp | Offline Pre-generation SOTA Việt–Anh trên Mac M1 (ONNX `fp32`/MPS) & PC GPU (CUDA), Apache 2.0 |
| 🥉 3 | **eshaz/wasm-audio-decoders (`ogg-opus-decoder`)** | **8.78 / 10** | Adopt trực tiếp | Wasm client decoding & gapless stitching cho Ogg Opus 24–32 kbps lưu Git hoặc R2 *(Applicability 9.5/10)* |
| 4 | **Neywa-Labs/mlx-audio** *(Runtime)* | **8.08 / 10** | Monitor / Custom Port | Runtime Apple Silicon MLX nếu tự port trọng số tiếng Việt trong tương lai |
| 5 | **ViZipvoice** | **7.58 / 10** | Secondary / Benchmark | Đối chiếu zero-shot voice cloning Flow Matching (~123M) |
| 6 | **Kokoro-Vietnamese** | **7.28 / 10** | Lightweight Fallback | TTS siêu nhẹ 82M khi chỉ đọc văn bản thuần Việt ít thuật ngữ Anh |

### Recommendation tổng hợp

| Quyết định | Lý do | Evidence |
|-----------|-------|---------|
| **Generator: Adopt `VieNeu-TTS-v3-Turbo` + `sea-g2p`** | Là mô hình open-source duy nhất hội tụ đủ: (1) Apache 2.0, (2) 48 kHz, (3) train song ngữ Việt–Anh từ đầu (~10,000h) + `<en>` tagging, (4) chạy ONNX `fp32`/MPS trên Mac M1 ARM64 (`int8` trên x86 VNNI) và CUDA Graphs trên PC GPU. | https://github.com/pnnbao97/VieNeu-TTS, https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo, https://github.com/pnnbao97/sea-g2p |
| **Client Wasm Player: Adopt `ogg-opus-decoder` + Web Audio / AudioWorklet (+ `@soundtouchjs/audio-worklet`)** | Cho phép nén Opus **24–32 kbps** (giảm 2× dung lượng so với AAC, toàn bộ 80 bài `../research_docs` chỉ ~253–338 MB — tập `guides/` chỉ ~90 MB), giải mã đồng nhất trên Safari/Chrome/Firefox không cần `SharedArrayBuffer`, ghép chunk không tiếng click, hỗ trợ tốc độ 0.5x–2.0x. | https://github.com/eshaz/wasm-audio-decoders, https://github.com/cutterbl/SoundTouchJS |
| **Fallback / R2 Scale Path: Hỗ trợ manifest abstraction để chuyển đổi sang R2 hoặc HLS AAC khi cần** | Giữ kiến trúc storage decoupled: khởi đầu có thể lưu Ogg Opus split chunks / Ranged `.opus` + `seek-index.json` cho nhóm bài ưu tiên trong Git (~100 MB) hoặc đẩy lên Cloudflare R2 miễn phí egress. | https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits, https://developers.cloudflare.com/r2/buckets/cors/ |

---

> **Sources**: Tất cả URLs đã kiểm chứng tại thời điểm 2026-12-17.  
> **Next step**: Comparison Analysis (`comparison_analysis.md`)
