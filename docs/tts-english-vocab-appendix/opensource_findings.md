---
type: opensource_findings
feature: tts-english-vocab-appendix
date: "2026-12-22"
target_tech_stack: "Python 3.12 (scripts/audio_pipeline) + Ubuntu Linux (i7-9750H non-VNNI + GTX 1650 4GB VRAM) + 48kHz Opus/VitePress"
status: phase_2_complete
---

# Kết quả tìm kiếm Open Source: Mô hình & Thư viện TTS `en-US` cho Phụ lục Từ vựng & Shadowing

> Đánh giá có hệ thống 8 dự án/hệ sinh thái TTS tiếng Anh Mỹ (`en-US`) mã nguồn mở & hybrid theo ma trận chấm điểm 7 tiêu chí (`SKILL.md` / `feature-research`) cho nhu cầu đọc phụ lục từ vựng ngắn + câu ví dụ chuẩn bản ngữ Mỹ (`0.90x–1.0x`), trước khi ghép với `VieNeu-TTS` đọc giải thích tiếng Việt trong `scripts/audio_pipeline/`.

---

## 1. Tổng quan tìm kiếm

| Mục | Nội dung |
|-----|----------|
| **Tính năng** | `tts-english-vocab-appendix` |
| **Ngày tìm kiếm** | 2026-12-22 |
| **Số dự án tìm thấy** | 10 dự án / biến thể chính (đánh giá chi tiết 8 dự án trọng điểm) |
| **Số dự án đánh giá chi tiết** | 8 dự án (`Kokoro-82M / kokoro-onnx`, `Piper / piper1-gpl`, `KittenTTS`, `Edge-TTS`, `Supertonic`, `Chatterbox`, `StyleTTS 2`, `MeloTTS`) |
| **Tech stack mục tiêu** | Python `>=3.12,<3.14` (`scripts/audio_pipeline/pyproject.toml`), `numpy>=2.0.0`, `transformers==4.57.6`, `torch==2.8.0` (CUDA optional), CPU Intel i7-9750H (không có AVX-VNNI), GPU GTX 1650 4GB VRAM; xuất ra 48 kHz float32/Opus ghép cùng `VieNeu-TTS-v3-Turbo` |

### Chiến lược tìm kiếm

| # | Query | Kết quả | Ghi chú |
|---|-------|---------|---------|
| 1 | `"kokoro-onnx" Kokoro-82M af_heart am_michael sample rate license GitHub PyPI` | Xác nhận `thewh1teagle/kokoro-onnx` (MIT) + `hexgrad/Kokoro-82M` (Apache 2.0), `VOICES.md`, 24 kHz | `kokoro-onnx==0.6.1` tương thích hoàn toàn `pyproject.toml`, torch-free |
| 2 | `"rhasspy/piper" OR "OHF-Voice/piper1-gpl" en_US-lessac-high ryan-high amy-medium libritts_r-medium` | Phát hiện `rhasspy/piper` đã archived (2025), nhánh sống là `OHF-Voice/piper1-gpl` (**GPL-3.0-or-later**) | Kiểm tra từng `MODEL_CARD`: 4 giọng `en_US` có 4 license/nguồn dataset khác nhau |
| 3 | `Chatterbox KittenTTS Supertonic MeloTTS StyleTTS2 license VRAM CPU sample rate` | Phát hiện `Chatterbox` **retired từ 08/2026** + xung đột dependency cứng; `Supertonic` **archived**; `MeloTTS` & `StyleTTS2` ngừng commit từ 2024 | Kiểm tra trực tiếp `requires_dist` trên PyPI JSON API |
| 4 | `"rany2/edge-tts" en-US-AndrewMultilingualNeural en-US-AvaNeural rate 24kHz LICENSE` | Xác nhận wrapper dùng **LGPL-3.0** + `srt.py` MIT; phụ thuộc mạng & token `Sec-MS-GEC` | Không dùng được offline, có rủi ro HTTP `403` / rate-limit |

---

## 2. Danh sách dự án tìm thấy

> Toàn bộ thông số sao GitHub, trạng thái `archived`, ngày `pushed_at`, phiên bản PyPI và license bên dưới được xác minh trực tiếp qua GitHub API, PyPI JSON API và Hugging Face API tại ngày **2026-12-22**.

| # | Tên dự án | URL | Stars / Downloads | Last Commit / Status | License (SPDX / Thực tế) | Sample Rate & Params | Đánh giá? |
|---|----------|-----|-------------------|----------------------|--------------------------|----------------------|-----------|
| 1 | **Kokoro-82M + `kokoro-onnx`** | https://github.com/thewh1teagle/kokoro-onnx / https://huggingface.co/hexgrad/Kokoro-82M | 3,002 (`kokoro-onnx`) + 10,958 (`hexgrad/kokoro`); >13.8M HF downloads | `2026-12-15` (Active) | **MIT** (`kokoro-onnx`) + **Apache-2.0** (`Kokoro-82M` weights) | **24 kHz**, 82M params (~325MB FP32 / ~163MB FP16 / ~92MB INT8) | ✅ Có |
| 2 | **Piper TTS (`OHF-Voice/piper1-gpl`)** | https://github.com/OHF-Voice/piper1-gpl / https://huggingface.co/rhasspy/piper-voices | 6,707 (`piper1-gpl`) + 11,347 (`rhasspy/piper` cũ) | `2026-12-21` (`piper1-gpl` Active; `rhasspy/piper` **Archived**) | **GPL-3.0-or-later** (`piper-tts` v1.9.2); Voice cards riêng (MIT / CC BY-NC-SA 4.0 / CC BY 4.0) | **22,050 Hz** (medium/high), ~16M–50M VITS ONNX | ✅ Có |
| 3 | **KittenTTS (`KittenML/KittenTTS`)** | https://github.com/KittenML/KittenTTS / https://huggingface.co/KittenML/kitten-tts-2-mini | 17,318 GH stars; >78k (`mini-0.8`) + >34k (`2-mini`) HF downloads | `2026-12-14` (Active) | **Apache-2.0** (`kittenml==0.9.9`) | **24 kHz**, 7.2M–82M ONNX (`int8`/`int4`) & 1.7B Ternary | ✅ Có |
| 4 | **Edge-TTS (`rany2/edge-tts`)** | https://github.com/rany2/edge-tts / https://pypi.org/project/edge-tts/ | 12,899 GH stars | `2026-12-17` (Active) | **LGPL-3.0** (`src/edge_tts/srt.py` MIT) + Backend cloud proprietary | **24 kHz** MP3 (`audio-24khz-*-mp3`), Cloud Microsoft Edge | ✅ Có |
| 5 | **Supertonic (`supertone-oss-archive/supertonic`)** | https://github.com/supertone-oss-archive/supertonic / https://huggingface.co/supertone-oss-archive/supertonic-3 | 13,753 GH stars; >10k HF downloads (`supertonic-2`) | `2026-09-09` (**Archived** — ngừng hỗ trợ) | Code **MIT**; Weights **OpenRAIL-M** | **44.1 kHz**, 66M (v2) / 99M (v3) ONNX Flow-Matching | ✅ Có |
| 6 | **Chatterbox (`resemble-ai/chatterbox`)** | https://github.com/resemble-ai/chatterbox / https://huggingface.co/ResembleAI/chatterbox-turbo | 29,103 GH stars; >4.36M HF downloads | `2026-11-04` (**Retired** từ 08/2026 theo README) | **MIT** (`chatterbox-tts==0.1.7`) | **24 kHz**, 350M (Turbo) / 500M (Multilingual) | ✅ Có |
| 7 | **StyleTTS 2 (`yl4579/StyleTTS2`)** | https://github.com/yl4579/StyleTTS2 | 6,396 GH stars | `2024-08-10` (Inactive) | **MIT** | **24 kHz**, ~140M+ PyTorch (style diffusion + WavLM) | ✅ Có |
| 8 | **MeloTTS (`myshell-ai/MeloTTS`)** | https://github.com/myshell-ai/MeloTTS | 7,750 GH stars | `2024-12-24` (Inactive) | **MIT** (`melotts==0.1.1`) | **44.1 kHz**, BERT-VITS2 CPU-friendly | ✅ Có |
| 9 | *Tham chiếu phụ:* **Pocket-TTS / Inflect-Nano-v1** | https://github.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/blob/main/results/benchmark_report.md | - | - | MIT (`Pocket-TTS`) | 100M (`Pocket-TTS` cloning, UTMOS 4.10) / 4.6M (`Inflect-Nano` buzzy, cap 14.93s) | ❌ Không chọn làm ứng viên chính (ngoài phạm vi `en-US` chuẩn shadowing đã định) |

---

## 3. Bảng đánh giá chi tiết các giọng & tham số Shadowing (`0.90x–1.0x`)

### 3.1 Chi tiết nhóm giọng mục tiêu `en-US`

| Engine | Giọng / Model ID | Giới tính & Grade / Quality | Tốc độ Shadowing (`0.90x–1.0x`) | Footprint CPU (i7-9750H, no VNNI) / 4GB VRAM | Ghi chú chất lượng & bản quyền |
|--------|------------------|-----------------------------|--------------------------------|-----------------------------------------------|--------------------------------|
| **Kokoro-82M** (`kokoro-onnx==0.6.1`) | `af_heart` | Nữ `en-US` — **Grade A** (Flagship) | `speed=0.90..1.0` trực tiếp | CPU ONNX FP32/FP16 (~163–325MB RAM, **0 MB VRAM**); UTMOS **4.44** | Tự nhiên hàng đầu, khuyên dùng mặc định; cần tránh `am_adam` (**Grade F+**) |
| **Kokoro-82M** (`kokoro-onnx==0.6.1`) | `af_bella` | Nữ `en-US` — **Grade A-** | `speed=0.90..1.0` trực tiếp | Như trên | Dữ liệu train nhiều giờ (`HH hours`), mượt, dễ nghe |
| **Kokoro-82M** (`kokoro-onnx==0.6.1`) | `am_michael` / `am_fenrir` / `am_puck` | Nam `en-US` — **Grade C+** | `speed=0.90..1.0` trực tiếp | Như trên | Tốt nhất trong nhóm giọng nam `en-US` của Kokoro (`am_michael` hơi gắt nếu xuống quá chậm ở từ đơn) |
| **Piper** (`piper-tts==1.9.2`) | `en_US-lessac-high` | Nữ `en-US` — High (22.05 kHz) | `SynthesisConfig(length_scale=1.08..1.11)` | CPU ONNX cực nhẹ (~50–100MB RAM, **0 MB VRAM**) | Model card ghi MIT; nguồn dữ liệu gốc Blizzard 2013 Lessac; rõ chữ, hơi robot hơn Kokoro |
| **Piper** (`piper-tts==1.9.2`) | `en_US-ryan-high` | Nam `en-US` — High (22.05 kHz) | `length_scale=1.08..1.11` | Như trên | **CC BY-NC-SA 4.0** (hạn chế phi thương mại từ dataset RyanSpeech) |
| **Piper** (`piper-tts==1.9.2`) | `en_US-amy-medium` | Nữ `en-US` — Medium (22.05 kHz) | `length_scale=1.08..1.11` | Như trên | Fine-tune từ Hi-Fi TTS reader 92 (Cori Samuel) qua Mycroft Mimic 3 |
| **Piper** (`piper-tts==1.9.2`) | `en_US-libritts_r-medium` | Đa giọng (904 speakers) — Medium (22.05 kHz) | `length_scale=1.08..1.11` | Như trên | **CC BY 4.0** (cho phép thương mại nếu ghi nguồn) |
| **Edge-TTS** (`edge-tts==7.4.2`) | `en-US-AndrewMultilingualNeural`, `en-US-AvaNeural` | Nam / Nữ `en-US` (24 kHz MP3) | `--rate=-10%` đến `+0%` | **0 MB** CPU/VRAM (cloud) | Giọng tự nhiên nhất (~4.5–4.7 MOS), nhưng phụ thuộc mạng & token `Sec-MS-GEC` |
| **Supertonic 3** (`supertonic==1.3.1`) | `F1..F5`, `M1..M5` (`lang="en"`) | 10 preset (44.1 kHz) | `speed=0.90..1.0` (`total_steps=5`) | CPU ONNX RTF **0.24–0.32** (UTMOS **4.32–4.37**) | Không tách dialect `en-US` riêng; G2P-free dễ lệch từ viết tắt IT; repo đã archived; OpenRAIL-M |
| **KittenTTS 2 Mini** (`kittenml==0.9.9`) | `Eleanor`, `Danny`, `Otis`, `Grace`... | 11 giọng `'en'` (24 kHz) | `speed=0.90..1.0` | CPU ONNX (`82.7 MB` int8 / `47.5 MB` int4) | Giọng mang persona kịch tính; không gắn nhãn `en-US` thuần; `pip install kittenml` kéo PyTorch trừ khi dùng `--no-deps` |
| **Chatterbox / Turbo** (`chatterbox-tts==0.1.7`) | Zero-shot voice cloning | English (24 kHz) | Khó kiểm soát tốc độ chuẩn hóa cố định | Turbo 350M sát ngưỡng 4GB VRAM; bản 0.5B dễ OOM; CPU rất chậm | **Hard dependency conflict** trên Python 3.12 với `pyproject.toml` (`numpy<2.0`, `transformers==5.2.0`, `torch==2.6.0`) |

---

## 4. Bảng đánh giá (Scoring Matrix)

### Tiêu chí đánh giá (chuẩn `feature-research/SKILL.md`)

| Tiêu chí | Trọng số | 1–3 (Low) | 4–6 (Med) | 7–10 (High) |
|----------|----------|-----------|-----------|-------------|
| **Feature completeness** | 20% | Thiếu giọng `en-US` / chỉnh speed | Đọc được `en-US`, thiếu kiểm soát prosody/IPA | Giọng `en-US` tự nhiên cao, chỉnh speed `0.90x–1.0x`, hỗ trợ IPA/pause |
| **Applicability** (phù hợp stack `research_docs`) | 15% | Xung đột PyPI / OOM 4GB VRAM / không offline | Chạy được nhưng phải vá dependency hoặc license hạn chế | Chạy mượt offline Python 3.12 CPU không AVX-VNNI, không xung đột `pyproject.toml`, license mở sạch |
| **Activity** | 15% | Archived / không commit 6+ tháng | Cập nhật thưa | Commit tích cực 2025–2026 |
| **Documentation** | 15% | Thiếu hướng dẫn | README cơ bản | Docs API, voice grades, benchmark đầy đủ |
| **Code quality** | 15% | Research script khó đóng gói | PyPI có vài lỗi/vướng cài đặt | Đóng gói PyPI/ONNX sạch, tách rời PyTorch |
| **Community** | 10% | < 100 stars | 100–1,000 stars | > 1,000 stars |
| **Popularity** | 10% | Ít người dùng | Đang tăng | Phổ biến rộng rãi trong cộng đồng TTS |

### Kết quả chấm điểm từng dự án

#### 1. Kokoro-82M + `kokoro-onnx`

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú (Evidence) |
|----------|------------|----------|----------------|---------------------|
| Feature completeness | 9.0 | 20% | 1.800 | 24 kHz, giọng `en-US` tách riêng (`af_heart` A, `af_bella` A-, `am_michael` C+), hỗ trợ `speed=0.90..1.0` & IPA `[word](/ipa/)`; thiếu word timestamps native |
| Applicability | 9.5 | 15% | 1.425 | `kokoro-onnx==0.6.1` (`numpy>=2.0.2`, `onnxruntime>=1.20.1`, `espeakng-loader`) tương thích 100% `scripts/audio_pipeline/pyproject.toml`; chạy CPU ONNX FP32/FP16 không cần AVX-VNNI và 0 MB VRAM; Apache 2.0 + MIT |
| Activity | 9.0 | 15% | 1.350 | `thewh1teagle/kokoro-onnx` cập nhật `2026-12-15` |
| Documentation | 8.5 | 15% | 1.275 | `VOICES.md`, `EVAL.md`, 28 file ví dụ trong `examples/` |
| Code quality | 9.0 | 15% | 1.350 | Pure ONNX Runtime (torch-free), tự nạp `espeakng-loader` |
| Community | 9.0 | 10% | 0.900 | ~10,958 stars (`hexgrad/kokoro`) + ~3,002 stars (`kokoro-onnx`) |
| Popularity | 9.5 | 10% | 0.950 | >13.8M lượt tải trên `hexgrad/Kokoro-82M` + >1.22M trên bản ONNX |
| **Tổng điểm** | | | **9.05 / 10** | |

#### 2. Piper TTS (`OHF-Voice/piper1-gpl`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú (Evidence) |
|----------|------------|----------|----------------|---------------------|
| Feature completeness | 7.0 | 20% | 1.400 | 22,050 Hz, đủ 4 giọng `en_US` chuẩn (`lessac-high`, `ryan-high`, `amy-medium`, `libritts_r-medium`), chỉnh tốc độ qua `length_scale`; prosody VITS hơi đều/robot hơn Kokoro |
| Applicability | 8.0 | 15% | 1.200 | `piper-tts==1.9.2` không xung đột dependency, siêu nhẹ CPU; **nhưng** runtime mới mang license **GPL-3.0-or-later** và `ryan-high` là **CC BY-NC-SA 4.0** |
| Activity | 9.0 | 15% | 1.350 | `OHF-Voice/piper1-gpl` cập nhật liên tục (`2026-12-21`) |
| Documentation | 8.5 | 15% | 1.275 | README, Python API `SynthesisConfig`, trang samples và từng `MODEL_CARD` rõ ràng |
| Code quality | 8.5 | 15% | 1.275 | ONNX Runtime thuần, nhúng sẵn `espeak-ng` |
| Community | 9.0 | 10% | 0.900 | ~6,707 stars (`piper1-gpl`) + ~11,347 stars (`rhasspy/piper` archived) |
| Popularity | 9.0 | 10% | 0.900 | Chuẩn mặc định trong Home Assistant / NVDA / edge TTS |
| **Tổng điểm** | | | **8.30 / 10** | |

#### 3. KittenTTS (`KittenML/KittenTTS`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú (Evidence) |
|----------|------------|----------|----------------|---------------------|
| Feature completeness | 7.5 | 20% | 1.500 | 24 kHz, QAT weight-only int8/int4 (Kitten-TTS 2), hỗ trợ `speed`; **nhưng** danh sách giọng `'en'` mang tính persona diễn xuất, chưa tách chuẩn `en-US` học thuật |
| Applicability | 7.0 | 15% | 1.050 | Apache 2.0, bản Mini ONNX (~82.7MB) chạy CPU tốt; tuy nhiên `pip install kittenml` kéo `torch>=2.6` + `spacy>=3.8` + `diffusers` trừ khi cài `--no-deps` |
| Activity | 9.5 | 15% | 1.425 | `pushed_at=2026-12-14`, ra mắt Kitten-TTS 2 rất nhanh |
| Documentation | 8.0 | 15% | 1.200 | Docs chi tiết trong `docs/onnx-models.md` và `docs/kitten-tts-2-tiny.md` |
| Code quality | 8.0 | 15% | 1.200 | Giải quyết lỗi dynamic int8 của bản 0.8 bằng QAT; tích hợp `misaki` + BART G2P |
| Community | 9.5 | 10% | 0.950 | ~17,318 GH stars |
| Popularity | 8.5 | 10% | 0.850 | >78k downloads (`mini-0.8`) & >34k downloads (`2-mini`) |
| **Tổng điểm** | | | **8.18 / 10** | *(exact: 8.175)* |

#### 4. Edge-TTS (`rany2/edge-tts`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú (Evidence) |
|----------|------------|----------|----------------|---------------------|
| Feature completeness | 8.5 | 20% | 1.700 | Giọng `en-US-AndrewMultilingualNeural` & `AvaNeural` (24 kHz) tự nhiên hàng đầu, chỉnh `--rate`, xuất timing; không hỗ trợ custom SSML |
| Applicability | 4.5 | 15% | 0.675 | **Không chạy được offline**; rủi ro `403` / `ConnectionClosedBeforeAudio` do token `Sec-MS-GEC`, rate-limit IP & vấn đề ToS; wrapper dùng **LGPL-3.0** |
| Activity | 9.0 | 15% | 1.350 | `pushed_at=2026-12-17`, vá token rất nhanh |
| Documentation | 8.0 | 15% | 1.200 | README và `TROUBLESHOOTING.md` giải thích kỹ lỗi kết nối |
| Code quality | 8.0 | 15% | 1.200 | Async Python gọn (`aiohttp`), ít dependencies |
| Community | 9.0 | 10% | 0.900 | ~12,899 GH stars |
| Popularity | 9.5 | 10% | 0.950 | Rất phổ biến làm giải pháp TTS miễn phí online |
| **Tổng điểm** | | | **7.98 / 10** | *(exact: 7.975)* |

#### 5. Supertonic (`supertone-oss-archive/supertonic`)

| Tiêu chí | Điểm (1-10) | Trọng số | Điểm × Trọng số | Ghi chú (Evidence) |
|----------|------------|----------|----------------|---------------------|
| Feature completeness | 7.5 | 20% | 1.500 | 44.1 kHz, UTMOS 4.32–4.37 ở 5-step (RTF 0.24 trên CPU), `speed`; nhưng G2P-free không có IPA override cho từ viết tắt kỹ thuật và thiếu tách biệt dialect `en-US` |
| Applicability | 7.0 | 15% | 1.050 | `supertonic==1.3.1` nhẹ dependencies, nhưng **OpenRAIL-M** cho weights và repo chính thức đã ngừng bảo trì |
| Activity | 3.0 | 15% | 0.450 | `archived=True` (`supertone-oss-archive`, `2026-09-09`) |
| Documentation | 8.5 | 15% | 1.275 | Paper `arXiv:2503.23108`, benchmark và SDK README chi tiết |
| Code quality | 8.5 | 15% | 1.275 | ONNX Runtime thuần, không cần `espeak-ng` |
| Community | 9.0 | 10% | 0.900 | ~13,753 GH stars |
| Popularity | 8.5 | 10% | 0.850 | Được quan tâm lớn nhưng chững lại sau khi archive |
| **Tổng điểm** | | | **7.30 / 10** | |

#### 6–8. Các mô hình còn lại (Tóm tắt chấm điểm)

- **Chatterbox (`resemble-ai/chatterbox`) — `6.58 / 10`** *(exact: 6.575)*: Feature `8.0`, Applicability `2.5` (retired 08/2026 + xung đột cứng `numpy<2.0`, `transformers==5.2.0`, `torch==2.6.0` + nặng 4GB VRAM/CPU), Activity `3.5`, Docs `7.5`, Code `7.0`, Community `9.5`, Popularity `9.5`.
- **StyleTTS 2 (`yl4579/StyleTTS2`) — `6.05 / 10`**: Feature `7.5`, Applicability `4.5` (PyTorch research repo chậm trên CPU, nặng hơn nhiều so với hậu duệ `Kokoro-82M` ONNX), Activity `2.0` (`2024-08-10`), Docs `6.5`, Code `6.0`, Community `8.5`, Popularity `8.5`.
- **MeloTTS (`myshell-ai/MeloTTS`) — `5.88 / 10`** *(exact: 5.875)*: Feature `6.5`, Applicability `4.0` (vướng `mecab-python3`/`unidic` trên Python 3.12), Activity `2.5` (`2024-12-24`), Docs `7.0`, Code `6.0`, Community `8.5`, Popularity `8.0`.

### Bảng tóm tắt điểm

| # | Dự án | Feature (20%) | Applicability (15%) | Activity (15%) | Docs (15%) | Code (15%) | Community (10%) | Popularity (10%) | **Tổng** |
|---|-------|---------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **Kokoro-82M + `kokoro-onnx`** | 9.0 | 9.5 | 9.0 | 8.5 | 9.0 | 9.0 | 9.5 | **9.05** |
| 2 | **Piper TTS (`piper1-gpl`)** | 7.0 | 8.0 | 9.0 | 8.5 | 8.5 | 9.0 | 9.0 | **8.30** |
| 3 | **KittenTTS (`KittenML`)** | 7.5 | 7.0 | 9.5 | 8.0 | 8.0 | 9.5 | 8.5 | **8.18** |
| 4 | **Edge-TTS (`rany2`)** | 8.5 | 4.5 | 9.0 | 8.0 | 8.0 | 9.0 | 9.5 | **7.98** |
| 5 | **Supertonic (`archive`)** | 7.5 | 7.0 | 3.0 | 8.5 | 8.5 | 9.0 | 8.5 | **7.30** |
| 6 | **Chatterbox (`resemble-ai`)** | 8.0 | 2.5 | 3.5 | 7.5 | 7.0 | 9.5 | 9.5 | **6.58** |
| 7 | **StyleTTS 2 (`yl4579`)** | 7.5 | 4.5 | 2.0 | 6.5 | 6.0 | 8.5 | 8.5 | **6.05** |
| 8 | **MeloTTS (`myshell-ai`)** | 6.5 | 4.0 | 2.5 | 7.0 | 6.0 | 8.5 | 8.0 | **5.88** |

---

## 5. Gap Analysis chi tiết (Top 5 ứng viên)

### 1. Kokoro-82M + `kokoro-onnx` — Gap Analysis

**Overall Score**: 9.05 / 10  
**URLs**: https://github.com/thewh1teagle/kokoro-onnx , https://huggingface.co/hexgrad/Kokoro-82M

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Giọng 100% `en-US` & Shadowing | ✅ | | `af_heart` (Grade A) & `af_bella` (Grade A-) tự nhiên top đầu (UTMOS 4.44), `speed=0.90..1.0` mượt | `am_michael` (Grade C+) kém mượt hơn nữ khi hạ speed; tránh `am_adam` (F+) |
| Từ đơn & Thuật ngữ kỹ thuật | ⚠️ | | Hỗ trợ override IPA `[word](/ipa/)` để sửa lỗi đọc từ hiếm | Chuỗi `tiny` không dấu câu bị giảm UTMOS (4.04) và dễ bị cắt đuôi âm cuối |
| Phần cứng i7-9750H (no VNNI) & 4GB VRAM | ✅ | | Chạy ONNX CPU FP32/FP16 độc lập VRAM (0 MB VRAM), không tranh GPU với `VieNeu-TTS` | Cần tránh bản INT8 nếu thấy sai lệch phổ âm (~0.916 spectral corr.) hoặc thiếu VNNI |
| Tích hợp `scripts/audio_pipeline/` | ✅ | | `kokoro-onnx==0.6.1` tương thích 100% `pyproject.toml`, **0 conflict** | Sample rate 24 kHz -> phải resample lên 48 kHz (`soxr`) trước khi ghép `VieNeu` |
| License | ✅ | | Apache 2.0 (weights) + MIT (`kokoro-onnx`) | - |

**Verdict**: **Adopt trực tiếp làm Primary `en-US` TTS Engine**  
**Recommendation**: Dùng `kokoro-onnx` (`kokoro-v1.0.onnx` FP32/FP16 tại `.cache/audio_pipeline/kokoro/`) với giọng `af_heart` (và `af_bella` / `am_michael` nếu test A/B đạt ASR cao) ở `speed=0.90–0.95`, kèm punctuation padding + resample 48 kHz.

---

### 2. Piper TTS (`OHF-Voice/piper1-gpl`) — Gap Analysis

**Overall Score**: 8.30 / 10  
**URLs**: https://github.com/OHF-Voice/piper1-gpl , https://huggingface.co/rhasspy/piper-voices

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Giọng `en-US` & Độ rõ | ⚠️ | | Rất ổn định phoneme, không ảo giác từ (`en_US-lessac-high`, `amy-medium`), `length_scale` chỉnh tốc độ dễ | Ngữ điệu VITS 22.05 kHz hơi phẳng/robot (`MOS ~3.3–3.7`), kém hấp dẫn khi shadowing dài |
| Phần cứng & Tốc độ CPU | ✅ | | Cực nhẹ (~50–100MB RAM), chạy cực nhanh trên CPU i7-9750H, 0 MB VRAM | Sample rate 22,050 Hz (thấp hơn 24 kHz của Kokoro) |
| Tích hợp & License | ⚠️ | | Không xung đột dependency PyPI (`onnxruntime`) | `piper1-gpl` dùng **GPL-3.0-or-later**; `ryan-high` dính **CC BY-NC-SA 4.0**; `rhasspy/piper` cũ đã archived |

**Verdict**: **Secondary Offline Fallback (hoặc Baseline so sánh A/B)**  
**Recommendation**: Dùng làm benchmark đối chứng cho `@en-benchmarker` (`en_US-lessac-high`) và dự phòng nếu cần công cụ siêu nhanh qua CLI tách rời khỏi mã nguồn chính.

---

### 3. KittenTTS (`KittenML/KittenTTS`) — Gap Analysis

**Overall Score**: 8.18 / 10  
**URLs**: https://github.com/KittenML/KittenTTS , https://huggingface.co/KittenML/kitten-tts-2-mini

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Giọng `en-US` chuẩn học thuật | | ❌ | 82M `mini` rất nhẹ (`82.7MB` int8), 24 kHz, QAT weight-only sạch hơn v0.8 | Chỉ tách mã ngôn ngữ chung `'en'` với giọng persona (`Eleanor`, `Otis`...), không phân rõ chuẩn `en-US` như `Kokoro` hay `Piper` |
| Tích hợp `scripts/audio_pipeline/` | ⚠️ | | Apache 2.0 hoàn chỉnh | `pip install kittenml` kéo PyTorch + `spacy` + `diffusers` trừ khi cài thủ công `--no-deps` |

**Verdict**: **Theo dõi (Watchlist), không ưu tiên thay Kokoro-82M**  
**Recommendation**: Tham khảo kỹ thuật **QAT weight-only int8** (tránh dynamic activation quantization) và kiến trúc `misaki` + BART G2P fallback; chưa chọn làm engine chính vì thiếu voice `en-US` trung tính chuyên biệt.

---

### 4. Edge-TTS (`rany2/edge-tts`) — Gap Analysis

**Overall Score**: 7.98 / 10  
**URLs**: https://github.com/rany2/edge-tts , https://github.com/rany2/edge-tts/blob/master/TROUBLESHOOTING.md

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Chất lượng giọng `en-US` | ✅ | | `en-US-AndrewMultilingualNeural` & `en-US-AvaNeural` tự nhiên top đầu, `--rate=-10%` | Không cho phép gửi custom SSML `<phoneme>` |
| Độ tin cậy Pipeline Offline | | ❌ | Miễn phí, 0 MB RAM/VRAM local | **Bắt buộc Internet**, dễ lỗi `403` / `ConnectionClosedBeforeAudio` (`Sec-MS-GEC`), rate-limit IP khi chạy batch, **LGPL-3.0** + rủi ro ToS |

**Verdict**: **Không phù hợp làm Primary Pipeline (Chỉ làm Reference/Gold A/B nếu cần)**  
**Recommendation**: Loại khỏi luồng pre-generation offline tự động của `research_docs`; có thể dùng làm mẫu đối chứng tai nghe khi benchmark độ tự nhiên.

---

### 5. Supertonic (`supertone-oss-archive/supertonic`) — Gap Analysis

**Overall Score**: 7.30 / 10  
**URLs**: https://github.com/supertone-oss-archive/supertonic , https://huggingface.co/supertone-oss-archive/supertonic-3

| Aspect | Có (✅) | Thiếu (❌) | Điểm mạnh | Điểm yếu |
|--------|:---:|:---:|-----------|----------|
| Tốc độ CPU & Sample Rate | ✅ | | 44.1 kHz native, G2P-free, RTF 0.24 ở 5-step (UTMOS 4.32–4.37) | Không có G2P/IPA override -> rủi ro đọc sai thuật ngữ viết tắt chuyên ngành & không tách dialect `en-US` riêng |
| Bảo trì & License | | ❌ | SDK PyPI gọn nhẹ | **Archived (`2026-09-09`, ngừng cập nhật vĩnh viễn)**; weights dùng **OpenRAIL-M** |

**Verdict**: **Không khuyến nghị làm nền tảng dài hạn**  
**Recommendation**: Bỏ qua cho production pipeline vì trạng thái archived và thiếu kiểm soát phát âm `en-US` / IPA cho thuật ngữ kỹ thuật.

---

## 6. Tổng hợp & Khuyến nghị

### Top projects xếp hạng

| Rank | Dự án | Tổng điểm | Verdict | Phù hợp nhất cho |
|------|-------|-----------|---------|------------------|
| 🥇 1 | **Kokoro-82M + `kokoro-onnx`** | **9.05 / 10** | **Adopt trực tiếp** | Primary `en-US` TTS Engine (`af_heart` Grade A / `af_bella` A- / `am_michael` C+) chạy ONNX CPU, Apache 2.0 + MIT |
| 🥈 2 | **Piper TTS (`OHF-Voice/piper1-gpl`)** | **8.30 / 10** | **Secondary Fallback** | Đối chứng A/B và fallback CPU tốc độ cao (`en_US-lessac-high`), lưu ý license GPL-3.0 |
| 🥉 3 | **KittenTTS (`KittenML/KittenTTS`)** | **8.18 / 10** | **Watchlist** | Tham khảo QAT int8 ONNX; giọng `'en'` chưa chuyên biệt `en-US` shadowing |
| 4 | **Edge-TTS (`rany2/edge-tts`)** | **7.98 / 10** | **Cloud Reference Only** | Tham chiếu chất lượng `AvaNeural` / `AndrewMultilingualNeural`, không dùng cho offline batch |
| 5 | **Supertonic (`supertone-oss-archive`)** | **7.30 / 10** | **Bỏ qua (Archived)** | Nghiên cứu tham khảo Flow-Matching 44.1 kHz |

### Recommendation tổng hợp

| Quyết định | Lý do | Evidence |
|-----------|-------|---------|
| **Primary Engine: `kokoro-onnx` + `Kokoro-82M` v1.0 (`af_heart` / `af_bella` / `am_michael`)** | Đáp ứng trọn vẹn: (1) 100% `en-US` chuẩn bản ngữ & tự nhiên cao nhất mảng local nhẹ (UTMOS 4.44); (2) Apache 2.0 + MIT; (3) đã có sẵn `kokoro-onnx==0.6.1` tương thích Python 3.12 (`scripts/audio_pipeline/pyproject.toml`) và chạy ONNX CPU FP32/FP16 mượt không cần AVX-VNNI, không chiếm 4GB VRAM của `VieNeu-TTS`; (4) chỉnh được `speed=0.90–0.95` & IPA override. | https://github.com/thewh1teagle/kokoro-onnx, https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md, https://github.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/blob/main/results/benchmark_report.md |
| **Secondary Fallback / A/B Reference: `piper-tts` (`en_US-lessac-high`)** | Dự phòng trường hợp một thuật ngữ gặp lỗi alignment hiếm hoặc cần benchmark đối chứng tốc độ CPU thuần, nhưng tránh chọn làm giọng chính vì prosody phẳng hơn và runtime mới dùng **GPL-3.0**. | https://github.com/OHF-Voice/piper1-gpl, https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/lessac/high/MODEL_CARD |
| **Loại bỏ khỏi ứng viên: `Chatterbox`, `Supertonic`, `MeloTTS`, `StyleTTS 2`, `Edge-TTS` (cho batch offline)** | `Chatterbox` đã retired 08/2026 & xung đột dependency cứng; `Supertonic` đã archived & OpenRAIL-M; `MeloTTS` & `StyleTTS 2` ngừng phát triển từ 2024; `Edge-TTS` đòi hỏi Internet & rủi ro `403`/rate-limit. | https://github.com/resemble-ai/chatterbox, https://github.com/supertone-oss-archive/supertonic, https://github.com/rany2/edge-tts/blob/master/TROUBLESHOOTING.md |

---

> **Sources**: Tất cả URLs đã kiểm chứng HTTP 200 tại thời điểm 2026-12-22.  
> **Next step**: Chuyển kết quả sang `@en-benchmarker` (đo thực nghiệm `af_heart`/`af_bella`/`am_michael` ở `0.90x–1.0x` vs `Piper` & ghép `VieNeu-TTS`) và `@verifier` kiểm định.
