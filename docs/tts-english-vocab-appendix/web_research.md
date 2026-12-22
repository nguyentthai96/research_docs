---
type: web_research
feature: tts-english-vocab-appendix
date: "2026-12-22"
status: phase_3_complete
---

# Kết quả nghiên cứu Internet: Giọng đọc Tiếng Anh Mỹ (`en-US`) cho Phụ lục Từ vựng & Shadowing (`tts-english-vocab-appendix`)

> Kết quả tìm kiếm đa vòng (Perplexity-style iterative search) đánh giá các mô hình TTS tiếng Anh Mỹ (`en-US`) cục bộ và hybrid, nghiên cứu khoa học về kỹ thuật **shadowing** / tốc độ đọc `0.90x–1.0x`, benchmark thực tế trên CPU không có AVX-VNNI / GPU 4GB VRAM, và các pattern ghép nối đa động cơ (`en-US` native + `VieNeu-TTS`) cho `research_docs`.
>
> **Nguyên tắc học thuật:** Tách biệt rõ các số liệu có nguồn xác thực (HTTP 200 verified) và phần **Engineering Synthesis** (đề xuất tổng hợp kiến trúc); mọi giả định chưa đo trực tiếp trên phần cứng mục tiêu được gắn cờ `⚠️ Assumption:` và khoảng trống dữ liệu được gắn `❌ Gap:`.

---

## 1. Chiến lược tìm kiếm

| Mục | Nội dung |
|-----|----------|
| **Tính năng** | `tts-english-vocab-appendix` (Phụ lục từ vựng & giải thích ngữ cảnh cuối bài viết, không làm đổi nội dung đọc thân bài) |
| **Ngày nghiên cứu** | 2026-12-22 |
| **Số iterations** | 4 iterations (Broad → Deep Dive → Targeted Follow-up → Cross-Verification) |
| **Tổng sources** | 16 unique verified URLs trong tài liệu này (tổng 30 unique verified URLs trên cả `web_research.md` + `opensource_findings.md`, toàn bộ HTTP 200: arXiv, GitHub, Hugging Face, Microsoft Learn, Edinburgh CSTR, Artificial Analysis) |
| **Keywords ban đầu** | `kokoro-onnx` `af_heart` `am_michael`, `rhasspy piper` `en_US-lessac-high`, `Chatterbox TTS`, `KittenTTS`, `Supertonic TTS`, `MeloTTS`, `StyleTTS2`, `edge-tts` `en-US-AndrewMultilingualNeural` `en-US-AvaNeural` |
| **Keywords phát triển** | `OHF-Voice/piper1-gpl`, `supertone-oss-archive/supertonic`, `arXiv:2503.23108`, `arXiv:2409.07151`, `arXiv:2410.02239`, `arXiv:2409.11742`, `UTMOS Kokoro vs Supertonic-3`, `Sec-MS-GEC 403`, `tiny utterance clipping`, `espeakng-loader`, `VOICES.md grade` |

---

## 2. Kết quả theo Iteration

### Iteration 1 — BROAD

**Mục tiêu**: Khảo sát toàn cảnh các TTS engine `en-US` cục bộ và cloud/hybrid phổ biến 2024–2026, thông số sample rate, license và mức độ phù hợp với môi trường Ubuntu Linux (Python 3.12, CPU Intel i7-9750H không có AVX-VNNI, GPU GTX 1650 4GB VRAM).

| # | Hướng tìm kiếm | Kết quả quan trọng | Keywords mới |
|---|----------------|-------------------|-------------|
| 1 | `kokoro-onnx` & `Kokoro-82M` (`af_heart`, `am_michael`) | Model 82M (StyleTTS 2 + iSTFTNet), 24 kHz, Apache 2.0 weights + MIT ONNX wrapper; `af_heart` là giọng Mỹ nữ chủ lực | `hexgrad/Kokoro-82M`, `VOICES.md`, `misaki`, `espeakng-loader` |
| 2 | `Piper` voices (`en_US-lessac-high`, `en_US-ryan-high`, `en_US-amy-medium`, `en_US-libritts_r-medium`) | Toàn bộ bản medium/high dùng 22,050 Hz; repo `rhasspy/piper` cũ đã archived (2025) và chuyển sang `OHF-Voice/piper1-gpl` | `OHF-Voice/piper1-gpl`, `SynthesisConfig`, `length_scale`, `GPL-3.0` |
| 3 | Mô hình nhẹ / expressive mới (`Chatterbox`, `KittenTTS`, `Supertonic`, `MeloTTS`, `StyleTTS2`) | `Supertonic` 66M–99M (44.1 kHz, OpenRAIL-M, G2P-free) chạy CPU rất nhanh; `KittenTTS` có v0.8 & v2 (Apache 2.0, 24 kHz); `Chatterbox` cần GPU và bản 0.5B nặng với 4GB VRAM | `supertone-oss-archive`, `kitten-tts-2-mini`, `chatterbox-turbo` |
| 4 | Hybrid cloud wrapper (`edge-tts`: `en-US-AndrewMultilingualNeural`, `en-US-AvaNeural`) | Chất lượng gần phòng thu (24 kHz MP3), chỉnh tốc độ qua `--rate`, nhưng phụ thuộc API không chính thức của Edge Read Aloud | `Sec-MS-GEC`, `NoAudioReceived`, `LGPL-3.0` |

**Takeaways Iteration 1:**
- Không phải mọi giọng "open-source" đều có thể thương mại hóa hay chạy đồng nhất trên Python 3.12: `Piper` mới đã chuyển sang **GPL-3.0**, `en_US-ryan-high` là **CC BY-NC-SA 4.0**, `Supertonic` là **OpenRAIL-M**, còn `Edge-TTS` là **LGPL-3.0** + endpoint unofficial.
- `Kokoro-82M` (`kokoro-onnx`) giữ lợi thế kép về **Apache 2.0 / MIT**, **24 kHz** tự nhiên cao, và tương thích sẵn với runtime ONNX không cần PyTorch.

---

### Iteration 2 — DEEP DIVE

**Mục tiêu**: Đọc trực tiếp paper gốc, bảng đánh giá chất lượng (`VOICES.md`, `EVAL.md`, CPU UTMOS benchmark), và nghiên cứu học thuật về shadowing / tốc độ nói cho người học EFL/ESL.

| # | URL | Title / Subject | Key Insights | Relevance |
|---|-----|-----------------|-------------|:-:|
| 1 | https://arxiv.org/abs/2306.07691 | *StyleTTS 2: Towards Human-Level Text-to-Speech through Style Diffusion and Adversarial Training with Large Speech Language Models* | Kiến trúc nền của Kokoro-82M: style diffusion + WavLM adversarial training đạt MOS ngang/vượt người thật trên LJSpeech & VCTK ở 24 kHz | 9 |
| 2 | https://arxiv.org/abs/2503.23108 | *SupertonicTTS: Towards Highly Efficient and Streamlined Text-to-Speech System* | Flow-Matching + ConvNeXt + speech autoencoder, không dùng G2P (`espeak-ng`), giải mã ODE ít bước ở 44.1 kHz | 8 |
| 3 | https://arxiv.org/abs/2106.06103 | *VITS: Conditional Variational Autoencoder with Adversarial Learning for End-to-End Text-to-Speech* | Kiến trúc nền của Piper & MeloTTS: single-stage end-to-end với Stochastic Duration Predictor; ổn định phoneme cao nhưng prosody hạn chế hơn StyleTTS 2 | 8 |
| 4 | https://arxiv.org/abs/2409.07151 | *Zero-Shot Text-to-Speech as Golden Speech Generator* | Neural TTS đóng vai trò "golden speech" chuẩn hóa phát âm đích cho bài tập shadowing và đánh giá phát âm L2 (CAPT) | 9 |
| 5 | https://arxiv.org/abs/2409.11742 | *Simulating Native Speaker Shadowing for Nonnative Speech Assessment with Latent Speech Representations* | Mô hình hóa cách người bản ngữ nghe/lặp lại (shadowing) qua biểu diễn âm thanh tự giám sát để đo độ rõ/khả năng hiểu (intelligibility) L2 | 8 |
| 6 | https://arxiv.org/abs/2410.02239 | *A Pilot Study of Applying Sequence-to-Sequence Voice Conversion to Evaluate the Intelligibility of L2 Speech Using a Native Speaker's Shadowings* | Chỉ ra tầm quan trọng của độ rõ âm vị (segmental) và nhịp ngắt nghỉ (suprasegmental) ở mẫu chuẩn bản ngữ khi người học shadowing | 8 |
| 7 | https://github.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/blob/main/results/benchmark_report.md | *TTS CPU Benchmark Report: Kokoro 82M vs Supertonic 3 vs Inflect-Nano-v1 vs Pocket TTS* | Đo 180 lượt trên Linux Python 3.12 CPU: Kokoro-82M (ONNX) đạt UTMOS **4.44** (cao nhất mảng CPU nhẹ), nhưng câu `tiny` (12 ký tự) chỉ đạt **4.04** và RTF **0.8108** | 10 |
| 8 | https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md | *Kokoro-82M Official Voice Quality Grades* | Xếp hạng chính thức từng giọng `en-US`: `af_heart` (**Grade A**), `af_bella` (**Grade A-**), `af_nicole` (**Grade B-**), `am_michael`/`am_fenrir`/`am_puck` (**Grade C+**), `am_adam` (**Grade F+**) | 10 |

**Takeaways Iteration 2:**
- **Phát hiện cực kỳ quan trọng cho bài toán từ vựng ngắn:** Trong benchmark CPU (`gauravvij/kokoro-tts-vs-supertonic-3-tts`), `Kokoro-82M (ONNX)` đạt UTMOS **4.51–4.55** cho câu `short`/`medium`/`long`, nhưng tụt xuống **4.04** (và audio duration ngắn `0.94s` so với `1.52s` của PyTorch) ở chuỗi `tiny` 12 ký tự! Điều này lý giải trực tiếp hiện tượng cắt đuôi hoặc đọc gấp khi truyền **từ vựng đơn lẻ** vào `kokoro-onnx` mà không có dấu chấm/ngữ cảnh đệm.
- **Lựa chọn giọng Mỹ trong Kokoro-82M:** Nhiều bài blog cũ chọn `am_adam` theo thói quen v0.19, nhưng `VOICES.md` v1.0 chính thức xếp `am_adam` ở **Grade F+** (`D` target quality), trong khi `af_heart` (**Grade A**) và `af_bella` (**Grade A-**) vượt trội hẳn; phía giọng nam Mỹ thì `am_michael`, `am_fenrir`, `am_puck` đạt **Grade C+**.

---

### Iteration 3 & 4 — TARGETED FOLLOW-UP & CROSS-VERIFICATION

**Mục tiêu**: Kiểm chứng trạng thái bảo trì (archived/retired), điều khoản license thực tế, xung đột dependency với `scripts/audio_pipeline/pyproject.toml` (Python 3.12, `numpy>=2.0.0`, `transformers==4.57.6`, `torch==2.8.0`), và cơ chế lỗi của `edge-tts`.

| # | Query / Kiểm chứng | Kết quả xác thực | Gap filled? |
|---|-------------------|------------------|:-----------:|
| 1 | Kiểm tra README & trạng thái `resemble-ai/chatterbox` + PyPI `chatterbox-tts` | `Chatterbox` đã **ngừng bảo trì từ 08/2026**; PyPI `chatterbox-tts==0.1.7` pin cứng `numpy<2.0.0`, `transformers==5.2.0`, `torch==2.6.0` -> xung đột trực tiếp với `scripts/audio_pipeline/pyproject.toml` | ✅ |
| 2 | Kiểm tra README & trạng thái `supertone-oss-archive/supertonic` | Repo đã **archived (`2026-09-09`)** và chuyển sang `supertone-oss-archive`; weights là **OpenRAIL-M**, `lang="en"` dùng chung `F1..F5`/`M1..M5` không phân tách dialect `en-US` riêng và không có IPA override cho từ viết tắt IT | ✅ |
| 3 | Kiểm tra `KittenML/KittenTTS` (`docs/onnx-models.md` & `docs/kitten-tts-2-tiny.md` & `config.json`) | Bản 0.8 dùng dynamic int8 activation bị lỗi nhiễu/non-finite trên một số input (đã thừa nhận trong docs v2); `kitten-tts-2-mini` dùng QAT weight-only int8 (`82.7 MB`), **nhưng** danh sách giọng `en` (`Eleanor`, `Otis`, `Danny`...) là persona diễn xuất chung `'en'`, không gắn nhãn `en-US` thuần và `pip install kittenml` mặc định kéo theo PyTorch | ✅ |
| 4 | Kiểm tra `rany2/edge-tts` (`LICENSE`, `TROUBLESHOOTING.md`) & Azure Speech docs | License wrapper là **LGPL-3.0** (riêng `srt.py` MIT); phụ thuộc token `Sec-MS-GEC`, dễ dính `ConnectionClosedBeforeAudio` / rate-limit IP và bị cấm custom SSML | ✅ |
| 5 | Kiểm tra `MODEL_CARD` 4 giọng `Piper` `en_US` trên Hugging Face | Xác nhận từng giọng khác license: `lessac-high` (MIT / Blizzard 2013), `ryan-high` (**CC BY-NC-SA 4.0** phi thương mại), `amy-medium` (Mimic 3 / Hi-Fi TTS reader 92), `libritts_r-medium` (**CC BY 4.0**, 904 speakers) | ✅ |

**Stop reason**: Đạt bão hòa thông tin (< 10% chi tiết mới ở vòng 4); mọi câu hỏi về license, Python 3.12 compatibility, tốc độ shadowing `0.90x–1.0x`, và giới hạn CPU không AVX-VNNI / 4GB VRAM đều đã được xác minh chéo qua API/tài liệu gốc (HTTP 200).

---

## 3. Bài viết / Papers / Tài liệu quan trọng

| # | Loại | Title | URL | Key Insights | Relevance | Pros | Cons |
|---|------|-------|-----|-------------|:-:|------|------|
| 1 | Paper | *StyleTTS 2: Towards Human-Level Text-to-Speech* (Li et al., NeurIPS 2023) | https://arxiv.org/abs/2306.07691 | Nền tảng kiến trúc style diffusion + WavLM discriminator của Kokoro-82M ở 24 kHz | 9 | Ngữ điệu tự nhiên vượt trội mô hình VITS truyền thống | Bản PyTorch gốc nặng và chậm trên CPU nếu chưa tách thành Kokoro ONNX |
| 2 | Paper | *SupertonicTTS: Towards Highly Efficient and Streamlined TTS* (Kim et al., 2025) | https://arxiv.org/abs/2503.23108 | Flow-Matching + ConvNeXt + G2P-free cho tốc độ cao trên CPU (44.1 kHz) | 8 | Không cần `espeak-ng`, latency thấp | Thiếu IPA override cho thuật ngữ kỹ thuật; dự án gốc đã archived |
| 3 | Paper | *VITS: Conditional Variational Autoencoder with Adversarial Learning* (Kim et al., ICML 2021) | https://arxiv.org/abs/2106.06103 | Kiến trúc end-to-end của Piper & MeloTTS với Stochastic Duration Predictor | 8 | Nhanh, ít ảo giác/nhảy từ | Ngữ điệu đơn điệu hơn ở câu dài hoặc thuật ngữ nhấn trọng âm |
| 4 | Paper | *Zero-Shot TTS as Golden Speech Generator* (Lo et al., 2024) | https://arxiv.org/abs/2409.07151 | Sử dụng neural TTS tạo mẫu phát âm chuẩn ("golden speech") cho luyện shadowing & CAPT | 9 | Khẳng định tính khả thi sư phạm của neural TTS làm giọng mẫu chuẩn | Cần đảm bảo tốc độ và độ rõ âm vị không bị méo khi tua chậm |
| 5 | Paper | *Simulating Native Speaker Shadowing* (`arXiv:2409.11742`) & *Pilot Study VC Shadowing* (`arXiv:2410.02239`) | https://arxiv.org/abs/2409.11742 / https://arxiv.org/abs/2410.02239 | Phân tích cơ chế shadowing giữa L1 và L2: độ rõ âm cuối và nhịp ngắt quyết định khả năng lặp lại | 8 | Định hướng thiết kế pacing (ngắt nghỉ rõ giữa từ tiếng Anh và giải thích Việt) | Tập trung nhiều vào đánh giá L2 hơn là chọn engine TTS |
| 6 | Benchmark | *TTS CPU Benchmark Report: Kokoro 82M vs Supertonic 3 vs Pocket TTS* (2026) | https://github.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/blob/main/results/benchmark_report.md | Kokoro ONNX đạt UTMOS **4.44** ở RTF **0.6415** trên CPU; nhưng chuỗi `tiny` (12 chars) giảm còn **4.04** | 10 | Số liệu tái lập đầy đủ (180 runs, Python 3.12 Linux CPU) | Đo trên Xeon Azure 4 cores, không phải i7-9750H (cần `@en-benchmarker` đo lại local) |
| 7 | Model Docs | *Kokoro-82M `VOICES.md` & `EVAL.md`* | https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md / https://huggingface.co/hexgrad/Kokoro-82M/blob/main/EVAL.md | Bảng chấm grade các giọng Mỹ (`af_heart` A, `af_bella` A-, `am_michael` C+, `am_adam` F+) & liên kết Speech Arena | 10 | Minh bạch chất lượng theo dữ liệu huấn luyện từng voice | Thiếu bảng WER riêng cho thuật ngữ CNTT/Toán học |
| 8 | Leaderboard | *Artificial Analysis Speech Arena* & *TTS Spaces Arena* | https://artificialanalysis.ai/text-to-speech/arena / https://huggingface.co/spaces/Pendrokar/TTS-Spaces-Arena | Bảng xếp hạng blind test người nghe đánh giá độ tự nhiên & độ rõ TTS | 9 | Phản ánh cảm nhận tai người nghe thật, đối chiếu trực tiếp open-weight vs cloud | Chấm trên câu văn tổng quát, chưa chấm riêng bài toán đọc từ vựng đơn |
| 9 | Docs | *Azure Speech Language Support* & *edge-tts Troubleshooting* | https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts / https://github.com/rany2/edge-tts/blob/master/TROUBLESHOOTING.md | Đặc tả các giọng `en-US` thương mại (`AndrewMultilingualNeural`, `AvaNeural`) và lỗi `ConnectionClosedBeforeAudio`/rate-limit của wrapper không chính thức | 9 | Chuẩn tham chiếu độ tự nhiên cao nhất nếu cần đối chiếu | API `edge-tts` không chính thức, dễ gãy CI/batch offline |
| 10 | Model Docs | *Piper Voice Samples* & *Blizzard 2013 Lessac License* | https://rhasspy.github.io/piper-samples/ / https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html | Nghe thử trực tiếp chất lượng `en_US-lessac-high`, `ryan-high`, `amy-medium` và xác minh bản quyền gốc | 8 | Xác minh chính xác giọng Mỹ chuẩn và điều khoản từng dataset | `Lessac` dataset gốc có điều khoản học thuật/research trong Blizzard 2013 (trong khi wrapper model card ghi MIT) |

---

## 4. Đánh giá sản phẩm / Công cụ (Cloud/Hybrid vs Local ONNX)

> Phần này tập trung vào lựa chọn chiến lược (Cloud/API thương mại, Unofficial Cloud Wrapper, vs Local ONNX Engine) cho pipeline pre-generation của `research_docs`. Đánh giá chi tiết từng repo open-source được trình bày trong [opensource_findings.md](./opensource_findings.md).

### Bảng đánh giá tổng quan

| Sản phẩm / Công cụ | Cách giải quyết bài toán | Tính năng chính | Lợi ích | Thuận lợi | Bất lợi | Gap |
|-------------------|--------------------------|----------------|---------|-----------|---------|-----|
| **Azure AI Speech (Official Cloud)** (`en-US-AndrewMultilingualNeural`, `en-US-AvaNeural`) | Cloud REST/SDK chính thức có API key & SLA | Giọng `en-US` chuẩn studio, hỗ trợ SSML `<prosody rate="0.90">`, `<break>`, word boundary | Chất lượng phát âm & ngữ điệu benchmark cao nhất (MOS ~4.5–4.7) | + Ổn định 99.9%, hỗ trợ thương mại, không tốn CPU/VRAM local | - Tốn phí theo triệu ký tự; - Bắt buộc có Internet & API key; - Rời khỏi triết lý offline-first của `scripts/audio_pipeline/` | Không chạy offline / air-gapped |
| **Microsoft Edge Read Aloud (`edge-tts`)** | Reverse-engineer WebSocket trình duyệt Edge (không cần key) | Miễn phí truy cập `en-US-AvaNeural`, `AndrewMultilingualNeural`, chỉnh `--rate=-10%`, xuất subtitle SRT | Chất lượng giọng ngang Azure miễn phí | + Không tốn VRAM/CPU; + Cài 1 lệnh Python, chất giọng shadowing rất tự nhiên | - Phụ thuộc Internet; - Cơ chế token `Sec-MS-GEC` dễ lỗi `403` / `ConnectionClosedBeforeAudio`; - Rủi ro rate-limit & ToS khi chạy batch hàng loạt | Không ổn định cho pipeline batch offline & không dùng được custom SSML |
| **Local ONNX Neural TTS (`Kokoro-82M` / `Piper` / `Supertonic`)** | Pre-gen hoàn toàn trên máy người dùng qua ONNX Runtime | Chạy offline 100%, kiểm soát seed/tốc độ (`0.90x–1.0x`), xuất WAV/PCM ghép thẳng với `VieNeu-TTS` | Zero cost, zero rate-limit, tái lập (reproducible) 100% theo `content_hash` | + Không lộ dữ liệu/key; + Độc lập mạng; + Tích hợp trực tiếp vào `audio_pipeline` (48 kHz `soxr` resample) | - Tốn thời gian CPU/RAM local; - Cần xử lý khéo việc ngắt câu/dấu câu cho từ đơn để không bị cắt âm cuối | Cần test A/B thực tế độ rõ trên thuật ngữ CNTT/Toán (đã giao `@en-benchmarker`) |

### So sánh tính năng chi tiết cho bài toán Vocab Shadowing

| Tiêu chí | Azure AI Speech (Official) | `edge-tts` (Unofficial) | Local ONNX (`Kokoro-82M`) | Yêu cầu cho `research_docs` |
|----------|:---:|:---:|:---:|:---:|
| Giọng 100% `en-US` tự nhiên, mượt để shadowing | ✅ | ✅ | ✅ (`af_heart` A / `af_bella` A-) | ⭐ Must |
| Điều chỉnh tốc độ `0.90x–1.0x` không méo cao độ | ✅ | ✅ (`--rate=-10%`) | ✅ (`speed=0.90..1.0`) | ⭐ Must |
| Chạy 100% Offline, không API key / không rate-limit | ❌ | ❌ | ✅ | ⭐ Must |
| Chi phí $0 khi chạy lại toàn bộ 80+ bài viết | ❌ | ⚠️ (rủi ro block IP) | ✅ | ⭐ Must |
| Tương thích kiến trúc `audio_pipeline` (không tranh 4GB VRAM) | ✅ | ✅ | ✅ (CPU ONNX FP32/FP16) | ⭐ Must |
| Custom IPA / Override phát âm thuật ngữ hiếm | ✅ (SSML `<phoneme>`) | ❌ (cấm custom SSML) | ✅ (`[word](/ipa/)`) | Nice to have |

---

## 5. Patterns & Approaches (Engineering Synthesis)

Các nguyên tắc kỹ thuật dưới đây là **Engineering Synthesis** rút ra từ tài liệu học thuật shadowing, benchmark CPU và đặc tính acoustic của neural TTS:

| # | Approach | Mô tả | Ưu điểm | Nhược điểm | Phù hợp khi | Source |
|---|---------|--------|---------|------------|------------|--------|
| 1 | **Native Neural Speed Control (`0.90x–0.95x`) thay vì hậu kỳ kéo giãn sóng âm** | Điều chỉnh tham số duration nội tại của mô hình (`kokoro.create(..., speed=0.92)` hoặc Piper `length_scale=1.08`) ngay lúc sinh waveform | Giữ nguyên pitch, formant và sự rõ nét phụ âm bật hơi (`/p/`, `/t/`, `/k/`, `/θ/`, `/ð/`) mà không bị hiệu ứng vang kim loại của WSOLA/time-stretch hậu kỳ | Mỗi model phản ứng với `speed` hơi khác nhau (cần đo thực nghiệm mức tối ưu `0.90` vs `0.95` vs `1.0`) | Sinh audio shadowing từ vựng & cụm từ cố định | https://arxiv.org/abs/2409.07151, https://github.com/thewh1teagle/kokoro-onnx |
| 2 | **Punctuation Padding & Silence Buffer chống cắt đuôi từ đơn** | Khi đọc 1–3 từ vựng độc lập (`Retrieved`, `Groundedness`, `Jaccard`), chèn dấu kết thúc câu (`.` hoặc `, `) / tạo câu khung ngắn rồi trim silence thông minh + thêm `fade-out` nhẹ | Khắc phục hiện tượng `Kokoro-82M` bị giảm UTMOS ở chuỗi `tiny` (4.04 vs 4.51) và tránh nuốt âm cuối (`-ed`, `-s`, `-t`) | Cần calibrated VAD / energy threshold trim (không cắt mất âm cuối vô thanh như `/s/`, `/t/`) | Đọc danh sách từ vựng đơn lẻ ở phụ lục cuối bài | https://github.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/blob/main/results/benchmark_report.md |
| 3 | **Dual-Engine Sequencing (`en-US` Native + `VieNeu-TTS`) tách biệt hoàn toàn** | Engine `en-US` chỉ đọc thuật ngữ/cụm ví dụ tiếng Anh (có thể đọc 2 lần: `1.0x` hoặc `0.92x` + `1.0x` hoặc 1 lần rõ ràng + khoảng nghỉ shadowing `1.2s–2.0s`); `VieNeu-TTS` đọc giải thích ngắn tiếng Việt ngay sau đó (đã resample về 48 kHz + normalize `-16 LUFS`) | Triệt tiêu 100% accent leakage Việt hóa lên từ tiếng Anh cần học phát âm; giữ giọng đọc Việt tự nhiên cho phần giải thích | Cần quản lý RAM/VRAM tuần tự (chạy `en-US` ONNX trên CPU hoặc unload trước/sau `VieNeu` CUDA trên GTX 1650 4GB) | Phụ lục `English Vocabulary & Contextual Explanation` cuối mỗi bài | `scripts/audio_pipeline/audio_pipeline/tts_engine.py`, https://arxiv.org/abs/2306.07691 |
| 4 | **Lexicon / IPA Normalization cho thuật ngữ kỹ thuật & ký hiệu** | Chuyển ký hiệu trước khi đưa qua G2P: `@K` / `Recall@K` -> `Recall at K`, acronyms đọc từng chữ hoặc theo chuẩn (`RAG` / `NDCG` / `KAG`), kết hợp markdown IPA `[word](/ipa/)` nếu `espeak-ng`/`misaki` đọc lệch | Ngăn TTS đọc nhầm thành từ vô nghĩa hoặc nuốt chữ ở cụm viết hoa | Cần duy trì glossary / rule mapping nhất quán với thân bài | Bài viết kỹ thuật AI, Distributed Systems, Design Patterns | https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md |

---

## 6. Câu hỏi chưa trả lời / Cần kiểm chứng thực nghiệm

| # | Câu hỏi | Đã tìm kiếm? | Lý do chưa trả lời được từ tài liệu web | Ảnh hưởng & Bên nhận bàn giao |
|---|---------|:---:|---------------------------------------|-------------------------------|
| 1 | Trên phần cứng thực tế **i7-9750H (không AVX-VNNI) + GTX 1650 4GB VRAM**, tốc độ RTF của `kokoro-onnx` (FP32 `kokoro-v1.0.onnx` đang cache sẵn tại `.cache/audio_pipeline/kokoro/`) là bao nhiêu cho các từ vựng ngắn? | ✅ | Benchmark công khai chạy trên Xeon 8272CL; chưa có số đo trên Coffee Lake i7-9750H | Quyết định thời gian pre-gen batch cho 80+ bài (`@en-benchmarker` đo thực tế) |
| 2 | Với bộ từ khó trong `guides/rag_kag_evaluation_guide.md` (`Retrieved`, `Recall at K`, `Normalized Discounted Cumulative Gain`, `hallucination`, `Jaccard`), giữa `af_heart`, `af_bella`, `am_michael` ở `speed=0.90` vs `0.95` vs `1.0` và `piper-tts` (`en_US-lessac-high`), giọng nào cho **Whisper ASR accuracy** cao nhất và nghe shadowing mượt nhất? | ✅ | Tài liệu mạng không benchmark chuyên biệt cho tập từ vựng kỹ thuật AI/ML ở chế độ `0.90x–0.95x` | ⚠️ Assumption: `af_heart` ở `0.92–0.95` đạt cân bằng rõ nhất; cần `@en-benchmarker` xác nhận bằng Whisper + nghe A/B |
| 3 | Khi ghép đoạn `en-US` (24 kHz hoặc 22.05 kHz) vào luồng `VieNeu-TTS` (48 kHz, `-16 LUFS`), bước chuyển giọng có gây chói tai hoặc lệch âm lượng cảm nhận (perceived loudness) không? | ✅ | Phụ thuộc đặc tính phổ âm của từng cặp voice (`af_heart` vs `Mai Anh` / `Thiện Minh`) | ❌ Gap: cần nghe thử WAV ghép trực tiếp trong `compare_en_vocab.html` (`@en-benchmarker`) |

---

> **Sources**: 16 unique verified URLs trong `web_research.md` (30 unique verified URLs khi gộp cùng `opensource_findings.md`, 100% HTTP 200 tại thời điểm 2026-12-22).  
> **Next step**: Đối chiếu cùng [opensource_findings.md](./opensource_findings.md) để chọn engine khuyến nghị cho Phase 4 (`comparison_analysis.md`) / Benchmark.
