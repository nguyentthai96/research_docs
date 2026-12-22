---
type: empirical_benchmark
feature: tts-english-vocab-appendix
date: "2026-12-22"
status: ready_for_review
---

# Báo Cáo Benchmark Thực Nghiệm Giọng Đọc `en-US` & Nhịp Shadowing (`vocab_glossary`)

> **Mục tiêu**: Kiểm chứng thực địa trên phần cứng đích của dự án (`Intel Core i7-9750H` không hỗ trợ AVX-VNNI + `NVIDIA GeForce GTX 1650` `4096 MiB` VRAM / `3661 MiB` khả dụng) để chọn engine phát âm tiếng Anh Mỹ (`100% en-US`) rõ nhất, tốc độ shadowing tối ưu, mức tiêu tốn `RTF`/`VRAM`, và độ mượt ghép nối `48 kHz / -16 LUFS` khi đi cùng **VieNeu-TTS-v3-Turbo** (`Mai Anh` / `Thiện Minh`) cho Phụ lục Từ vựng Kỹ thuật (`vocab_glossary`).

---

## 1. Tóm Tắt Điều Hành (Executive Summary)

1. **Giọng & Engine khuyến nghị số 1**: **`Kokoro-82M` (`kokoro-onnx==0.6.1`, giọng `af_heart`)** chạy 100% offline trên **CPU ONNX `fp32`**:
   - Đạt điểm nhận dạng **Whisper ASR cao nhất toàn bảng (`10/11 = 90.9%` exact match, `WER = 5.0%`, `CER = 0.7%`)** ở cả `speed=0.95` và `speed=1.00`, đồng thời giữ chất giọng tự nhiên hàng đầu (Grade A theo bảng xếp hạng gốc của Kokoro).
   - Tiêu tốn **`0.0 MiB` CUDA VRAM**, tốc độ **`RTF = 0.579`** (`1.73×` real-time trên CPU i7-9750H, thời gian load `0.853s`), hoàn toàn không tranh chấp `4 GB` VRAM với `VieNeu-TTS-v3-Turbo` (`858.0 MiB` reserved) và `MMS_FA`.
   - **Vượt cả Cloud Reference (`Edge-TTS en-US-AvaNeural`: `9/11 = 81.8%`, `WER = 10.0%`, `CER = 3.4%`)** trên tập từ vựng kỹ thuật rời rạc, và **vượt xa baseline `VieNeu-TTS <en>...</en>`** (`Mai Anh`: `1/11 = 9.1%`, `WER = 115.0%`; `Thiện Minh`: `3/11 = 27.3%`, `WER = 85.0%`).
2. **Phát hiện quan trọng về tốc độ Shadowing (`1.00x → 0.95x` thay vì `0.92x` hay `0.90x`)**:
   - Khi giảm `speed` của `Kokoro af_heart` xuống **`0.92x`** hoặc **`0.90x`**, độ rõ ASR giảm từ `10/11` (`CER 0.7%`) xuống **`9/11` (`81.8%`, `WER 25.0%`)** ở `0.92x` và **`8/11` (`72.7%`, `WER 30.0%`)** ở `0.90x` (từ `Facade` bị Whisper nghe nhầm thành `"If it's sad."`).
   - Do đó, nhịp shadowing 2 lượt tối ưu thực nghiệm cho `Kokoro af_heart` là: **`Pass 1 (1.00x tự nhiên) → 400 ms → Pass 2 (0.95x rõ nét, giữ nguyên 90.9% ASR) → 1,050 ms (khoảng lặng nhại lại) → VieNeu giải thích tiếng Việt → 850 ms`**.
3. **Phát hiện lỗ hổng chuẩn hóa âm lượng trên clip ngắn & giọng có crest factor cao (`audio_stitcher.py`)**:
   - Theo thiết kế hiện tại của `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py` (L41–44), các clip `< 0.55s` bỏ qua `loudnorm` và chỉ peak-limit `-3.0 dBFS`. Ngoài ra, với giọng nam `Kokoro am_michael` có biên độ đỉnh (crest factor) lớn, `ffmpeg loudnorm linear=true` với trần `TP=-1.5 dBFS` bị kìm gain khiến từ `"hallucination"` chỉ đạt `-22.4 LUFS` (`-22.05 dBFS` RMS), lệch tới **`7.38 dB` (`3.54 dB` TB)** khi chuyển sang `VieNeu Thiện Minh` (`-14.85 dBFS`).
   - **Khắc phục thực nghiệm**: Tiền xử lý bằng soft-limiter trong suốt + `loudnorm` có đệm im lặng `0.65s` khi `< 1.0s` (`alimiter=limit=0.84:attack=3:release=40:level=disabled,loudnorm=I=-16.0:TP=-1.5:LRA=11`) giúp giảm độ lệch `ΔRMS` giữa EN và VN xuống còn **`0.74–1.30 dB` TB (`≤ 2.10 dB` max)**, giữ nguyên **`10/11` ASR** không suy hao, và đạt `max_boundary_jump = 0.0`.
4. **Hành vi G2P trên ngoại lệ `Jaccard`**:
   - Cả `kokoro-onnx` và `piper-tts` dùng `espeak-ng` đều phát âm mặc định `Jaccard` theo trọng âm âm tiết đầu (`'dʒˈækɚd'`), khiến Whisper nghe thành `'Jackard.'` (Kokoro) hoặc `'Checkered.'` (Piper `lessac`). Truyền trực tiếp IPA `'dʒəkˈɑːɹd'` qua `kokoro.create(..., is_phonemes=True)` chỉnh đúng trọng âm âm tiết hai (Whisper ghi nhận `'Jakar.'` / `'Jakard.'`).

---

## 2. Môi Trường Đo & Tình Trạng Thư Viện (`scripts/audio_pipeline/.venv`)

### 2.1 Phần cứng & Thiết lập Offline
- **CPU**: `Intel(R) Core(TM) i7-9750H CPU @ 2.60GHz` (`12` luồng, AVX2, **không có AVX-VNNI** — bắt buộc dùng ONNX `fp32` khi chạy CPU fallback cho VieNeu).
- **GPU**: `NVIDIA GeForce GTX 1650` (`4096 MiB` VRAM tổng, `3661 MiB` trống trước khi chạy).
- **Chế độ Offline cho Hugging Face**: Toàn bộ bài test `VieNeu-TTS-v3-Turbo` và `openai/whisper-base` được chạy với biến môi trường `HF_HUB_OFFLINE=1` và `TRANSFORMERS_OFFLINE=1`.
- **Không chỉnh sửa mã nguồn dự án**: Không thay đổi `scripts/audio_pipeline/pyproject.toml`, `scripts/audio_pipeline/uv.lock`, hay bất kỳ file code nào trong `scripts/audio_pipeline/audio_pipeline/`.

### 2.2 Phiên bản Gói & Dung lượng Model

| Thành phần | Phiên bản chính xác | Nguồn / Vị trí | Trạng thái tương thích |
|---|---|---|---|
| `kokoro-onnx` | **`0.6.1`** | Đã cài sẵn trong `scripts/audio_pipeline/.venv`; weights tại `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx (325.5 MB), voices-v1.0.bin (28.2 MB)}` | Sẵn sàng, `24,000 Hz`, 20 giọng `en-US` (`11 af_*`, `9 am_*`) |
| `piper-tts` | **`1.9.2`** *(cùng `pathvalidate==3.3.1`)* | Cài sạch vào `.venv` qua `uv pip install`; 2 model tại `scratch/vocab_research/models/piper/{en_US-lessac-high.onnx (113.9 MB), en_US-ryan-high.onnx (120.8 MB)}` | Sẵn sàng, **0 xung đột** với `vieneu`/`onnxruntime`/`numpy`, `22,050 Hz` |
| `edge-tts` | **`7.4.2`** *(cùng `aiohttp==3.14.5`, `yarl==1.25.1`, `multidict==7.3.0`, `propcache==0.5.4`, `frozenlist==1.8.0`, `aiosignal==1.4.0`, `aiohappyeyeballs==2.7.1`, `tabulate==0.10.0`)* | Cài sạch vào `.venv` qua `uv pip install` | Sẵn sàng (cần Internet khi tổng hợp), **0 xung đột**, `24,000 Hz` MP3 |
| `vieneu` | **`3.8.7`** (`VieNeu-TTS-v3-Turbo`) | Đã cài sẵn; model HF local cache | Baseline `<en>` & giọng giải thích tiếng Việt (`Mai Anh`, `Thiện Minh`), `48,000 Hz` |
| Core runtime | `onnxruntime==1.32.0` (`CPUExecutionProvider`), `torch==2.8.0+cu128`, `transformers==4.57.6`, `soxr==1.2.0`, `soundfile==0.14.0`, `numpy==2.5.5` | Đã cài sẵn trong `scripts/audio_pipeline/.venv` | Tất cả phiên bản được giữ nguyên vẹn sau khi cài `piper-tts` và `edge-tts` |

---

## 3. Bộ Từ Vựng Kiểm Thử (11 Thuật Ngữ & Giải Thích Tiếng Việt Bám Bài Viết)

Nhóm **8 thuật ngữ cốt lõi** lấy trực tiếp từ `guides/rag_kag_evaluation_guide.md` và **3 thuật ngữ stress-test phát âm khó** (âm câm / gốc Pháp / cụm phụ âm) lấy từ các bài viết kỹ thuật khác trong kho:

| # | Thuật ngữ (`term`) | Nguồn bài viết (relative path) | Phiên âm tham chiếu (IPA) | Câu giải thích tiếng Việt (VieNeu đọc ngay sau) |
|---:|---|---|---|---|
| 1 | `Retrieved` | `guides/rag_kag_evaluation_guide.md` | `/rɪˈtriːvd/` | Được truy xuất; chỉ các đoạn văn bản mà hệ thống tìm kiếm lấy ra từ cơ sở dữ liệu để đưa vào ngữ cảnh cho mô hình ngôn ngữ. |
| 2 | `ground truth` | `guides/rag_kag_evaluation_guide.md` | `/ˈɡraʊnd truːθ/` | Đáp án chuẩn tham chiếu; là dữ liệu đã được con người xác minh dùng để đo độ bao phủ ngữ cảnh và độ chính xác câu trả lời. |
| 3 | `Recall at K` *(bài gốc: `Recall@K`)* | `guides/rag_kag_evaluation_guide.md` | `/ˈriːkɔːl æt keɪ/` | Độ bao phủ trong tốp ca kết quả đầu; đo tỷ lệ phần trăm tài liệu liên quan đã được hệ thống truy xuất thành công. |
| 4 | `Normalized Discounted Cumulative Gain` | `guides/rag_kag_evaluation_guide.md` | `/ˈnɔːrməlaɪzd dɪsˈkaʊntɪd ˈkjuːmjələtɪv ɡeɪn/` | Độ lợi tích lũy chiết khấu chuẩn hóa; đánh giá xem các tài liệu liên quan nhất có được xếp ở thứ hạng cao hay không. |
| 5 | `Mean Reciprocal Rank` | `guides/rag_kag_evaluation_guide.md` | `/miːn rɪˈsɪprəkəl ræŋk/` | Thứ hạng nghịch đảo trung bình; đo vị trí xuất hiện đầu tiên của kết quả liên quan trong danh sách truy xuất. |
| 6 | `Faithfulness` | `guides/rag_kag_evaluation_guide.md` | `/ˈfeɪθfəlnəs/` | Tính trung thực với ngữ cảnh; kiểm tra xem mọi luận điểm trong câu trả lời có được suy ra từ ngữ cảnh đã cung cấp hay không. |
| 7 | `Groundedness` | `guides/rag_kag_evaluation_guide.md` | `/ˈɡraʊndɪdnəs/` | Độ bám sát nguồn dữ liệu; tương đồng với tính trung thực, dùng để phát hiện suy diễn vượt ngoài tài liệu gốc. |
| 8 | `hallucination` | `guides/rag_kag_evaluation_guide.md` | `/həˌluːsɪˈneɪʃən/` | Hiện tượng ảo giác; xảy ra khi mô hình tự bịa đặt thông tin không hề có trong ngữ cảnh truy xuất. |
| 9 | `Edge deployment` | `guides/ai-research/face_analysis_deep_dive.md` | `/ɛdʒ dɪˈplɔɪmənt/` | Triển khai trên thiết bị biên; thường kết hợp định dạng tối ưu và lượng tử hóa để chạy cục bộ nhanh với bộ nhớ hạn chế. |
| 10 | `Facade` | `design-patterns/02-structural-patterns.md` | `/fəˈsɑːd/` | Mẫu thiết kế cấu trúc tạo ra một giao diện đơn giản hóa, giúp che giấu toàn bộ sự phức tạp của hệ thống con bên dưới. |
| 11 | `Jaccard` | `guides/ai-research/social_graph_neo4j_gds_deep_dive.md` | `/dʒəˈkɑːrd/` *(espeak: `/ˈdʒækɚd/`)* | Chỉ số tương đồng tập hợp; tính bằng tỷ lệ số phần tử giao nhau trên tổng số phần tử hợp nhất, thường dùng dự đoán liên kết trên đồ thị. |

---

## 4. Benchmark Hiệu Năng: Tốc Độ (`RTF`), Thời Gian Load & Peak VRAM

Phép đo thực hiện tuần tự bằng `scratch/vocab_research/run_benchmark.py` (`torch.cuda.reset_peak_memory_stats()` trước mỗi pha GPU và `free_cuda()` giữa VieNeu với Whisper):

| Engine / Vai trò | Thiết bị & Precision | Sample Rate | Cold Load | Số câu đo | Tổng Audio | Wall Time | **RTF** *(thấp = nhanh)* | Peak VRAM Allocated | Peak VRAM Reserved |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`piper-tts` (`1.9.2`)** | CPU ONNX (`i7-9750H`) | `22,050 Hz` | `0.382s` *(TB 2 model)* | `66` | `71.970s` | `12.561s` | **`0.1745`** *(5.73× real-time)* | **`0.0 MiB`** | **`0.0 MiB`** |
| **`kokoro-onnx` (`0.6.1`)** | CPU ONNX `fp32` (`i7-9750H`) | `24,000 Hz` | `0.853s` | `132` | `154.432s` | `89.419s` | **`0.5790`** *(1.73× real-time)* | **`0.0 MiB`** | **`0.0 MiB`** |
| **`edge-tts` (`7.4.2`)** | Cloud API (`concurrency=3`) + `ffmpeg` | `24,000 Hz` | `0.0s` *(cần mạng)* | `66` | `129.288s` | `76.374s` | **`0.5907`** *(tương đương mạng)* | **`0.0 MiB`** | **`0.0 MiB`** |
| **`VieNeu-TTS-v3-Turbo` (`<en>` EN)** | CUDA (`GTX 1650`, `bfloat16/auto`) | `48,000 Hz` | `4.726s` | `22` | `25.840s` | `5.429s` | **`0.2101`** *(4.76× real-time)* | `519.7 MiB` | `858.0 MiB` |
| **`VieNeu-TTS-v3-Turbo` (VN giải thích)** | CUDA (`GTX 1650`, `bfloat16/auto`) | `48,000 Hz` | *(dùng chung)* | `22` | `138.480s` | `26.981s` | **`0.1948`** *(5.13× real-time)* | `519.7 MiB` | `858.0 MiB` |
| **`VieNeu-TTS-v3-Turbo` (VN CPU Fallback)** | CPU ONNX `fp32` (`i7-9750H`) | `48,000 Hz` | `2.199s` | `4` | `27.760s` | `25.794s` | **`0.9292`** *(1.08× real-time)* | `0.0 MiB` | `0.0 MiB` |
| *Đo lường ASR:* **`openai/whisper-base`** | CUDA `float32` (`HF_HUB_OFFLINE=1`) | `16,000 Hz` | `0.337s` | — | — | — | — | `709.8 MiB` | `824.0 MiB` |

**Nhận xét tài nguyên**:
- Sau khi `free_cuda()` giải phóng `VieNeu-TTS`, VRAM PyTorch còn `384.7 MiB` (context + cache allocator), sau đó tải `openai/whisper-base` chỉ chạm đỉnh `824.0 MiB` reserved — rất thoải mái trong ngưỡng `3661 MiB` khả dụng của GTX 1650.
- Trong pipeline sản xuất thực tế, cả **`kokoro-onnx`** (`0.579 RTF`) và **`piper-tts`** (`0.1745 RTF`) chạy thuần **CPU (`0.0 MiB` VRAM)** nên không làm phình bộ nhớ GPU. Với 1 phụ lục gồm `18` thuật ngữ × `2` lượt đọc (~`45s` audio tiếng Anh), Kokoro CPU tốn chỉ `~26 giây` tổng hợp cho mỗi bài viết.

---

## 5. Kết Quả Đánh Giá Độ Rõ Phát Âm (`openai/whisper-base` Offline ASR)

Toàn bộ các đoạn audio tiếng Anh đơn lẻ được resample về `16 kHz` (`soxr HQ`), đệm `0.35s` im lặng đầu + `0.50s` im lặng cuối để tránh lỗi cắt cụt khung mel của Whisper trên từ đơn, và chấm điểm chuẩn hóa chữ thường / bỏ dấu câu (không nới lỏng quy tắc ghép từ hay biến thể số ít/nhiều).

### 5.1 Ma trận tổng hợp 29 cấu hình (`Engine × Voice × Speed`)

| Engine | Voice | Speed | Exact Match | **WER** | **CER** | Avg RTF | Các từ bị Whisper-base nhận sai |
|---|---|---:|---:|---:|---:|---:|---|
| **`kokoro`** | **`af_heart`** | **`0.95`** | **`10/11 (90.9%)`** | **`5.0%`** | **`0.7%`** | `0.597` | `Jaccard -> 'Jackard.'` |
| **`kokoro`** | **`af_heart`** | **`1.00`** | **`10/11 (90.9%)`** | **`5.0%`** | **`0.7%`** | `0.603` | `Jaccard -> 'Jackard.'` |
| `kokoro` | `af_heart` | `0.92` | `9/11 (81.8%)` | `25.0%` | `4.8%` | — | `Facade -> "If it's sad."`, `Jaccard -> 'Jackard.'` |
| `kokoro` | `af_heart` | `0.90` | `8/11 (72.7%)` | `30.0%` | `5.5%` | `0.602` | `ground truth -> 'A Ground Truth.'`, `Facade -> "If it's sad."`, `Jaccard -> 'Jackard.'` |
| **`kokoro`** | **`am_adam`** | **`0.90`** | **`10/11 (90.9%)`** | **`5.0%`** | **`2.1%`** | `0.658` | `Jaccard -> 'Jackod!'` |
| **`kokoro`** | **`am_adam`** | **`0.92`** | **`10/11 (90.9%)`** | **`5.0%`** | **`2.1%`** | — | `Jaccard -> 'Jackod!'` |
| **`kokoro`** | **`am_adam`** | **`0.95`** | **`10/11 (90.9%)`** | **`5.0%`** | **`2.1%`** | `0.657` | `Jaccard -> 'Jackod!'` |
| `kokoro` | `am_adam` | `1.00` | `10/11 (90.9%)` | `10.0%` | `2.1%` | `0.649` | `Jaccard -> 'Jack-Od'` |
| `kokoro` | `af_bella` | `0.90` | `9/11 (81.8%)` | `15.0%` | `4.1%` | `0.555` | `Facade -> 'For Saad.'`, `Jaccard -> 'Jackard.'` |
| `kokoro` | `af_bella` | `0.95` | `9/11 (81.8%)` | `15.0%` | `4.1%` | `0.504` | `Facade -> 'For Saad.'`, `Jaccard -> 'Jackard.'` |
| `kokoro` | `af_bella` | `1.00` | `9/11 (81.8%)` | `15.0%` | `5.5%` | `0.557` | `Facade -> 'For Sword.'`, `Jaccard -> 'Jackard.'` |
| `kokoro` | `am_michael` | `0.90` | `9/11 (81.8%)` | `10.0%` | `1.4%` | `0.558` | `Normalized... -> 'Normalize...'`, `Jaccard -> 'Jackard.'` |
| `kokoro` | `am_michael` | `0.92` | `9/11 (81.8%)` | `10.0%` | `1.4%` | — | `Normalized... -> 'Normalize...'`, `Jaccard -> 'Jackard.'` |
| `kokoro` | `am_michael` | `0.95` | `9/11 (81.8%)` | `10.0%` | `2.8%` | `0.606` | `Normalized... -> 'Normalize...'`, `Jaccard -> 'Jackered.'` |
| `kokoro` | `am_michael` | `1.00` | `9/11 (81.8%)` | `10.0%` | `1.4%` | `0.591` | `Normalized... -> 'Normalize...'`, `Jaccard -> 'Jackard.'` |
| **`piper`** | **`en_US-lessac-high`** | **`0.90`** | **`9/11 (81.8%)`** | **`10.0%`** | **`4.8%`** | **`0.172`** | `Normalized... -> 'Normalize...'`, `Jaccard -> 'Checkered.'` |
| `piper` | `en_US-lessac-high` | `0.95` | `8/11 (72.7%)` | `20.0%` | `9.7%` | `0.177` | `Normalized... -> 'Normalize...'`, `Facade -> 'For Sword.'`, `Jaccard -> 'Checkered.'` |
| `piper` | `en_US-lessac-high` | `1.00` | `8/11 (72.7%)` | `15.0%` | `5.5%` | `0.172` | `ground truth -> 'Round Truth'`, `Normalized... -> 'Normalize...'`, `Jaccard -> 'Checkered.'` |
| `piper` | `en_US-ryan-high` | `0.90` | `6/11 (54.5%)` | `50.0%` | `15.9%` | `0.178` | `Retrieved -> 'Rich Reef'`, `ground truth -> 'Round truth'`, `Faithfulness -> 'Faith on this.'`, `Facade -> "That's all."`, `Jaccard -> 'Jagger!'` |
| `piper` | `en_US-ryan-high` | `0.95` | `6/11 (54.5%)` | `50.0%` | `16.6%` | `0.180` | `Retrieved -> 'Ray Shreeves'`, `ground truth -> 'Round truth'`, `Faithfulness -> 'Faith on this.'`, `Facade -> "That's high."`, `Jaccard -> 'Jacker'` |
| `piper` | `en_US-ryan-high` | `1.00` | `6/11 (54.5%)` | `45.0%` | `14.5%` | `0.171` | `Retrieved -> 'Raise reads.'`, `ground truth -> "Brown's truth"`, `Normalized... -> 'Normalize...'`, `Facade -> "I'm sorry."`, `Jaccard -> 'Jacker'` |
| `edge` | `en-US-AvaNeural` | `0.90` | `9/11 (81.8%)` | `10.0%` | `3.4%` | `0.608` | `Recall at K -> 'Recall it K.'`, `Jaccard -> 'Jacket'` |
| `edge` | `en-US-AvaNeural` | `0.95` | `9/11 (81.8%)` | `10.0%` | `3.4%` | `0.577` | `Recall at K -> 'Recall it K.'`, `Jaccard -> 'Jacket'` |
| `edge` | `en-US-AvaNeural` | `1.00` | `9/11 (81.8%)` | `10.0%` | `3.4%` | `0.526` | `Recall at K -> 'Recall it K.'`, `Jaccard -> 'Jacket'` |
| `edge` | `en-US-AndrewNeural` | `0.90` | `7/11 (63.6%)` | `20.0%` | `5.5%` | `0.579` | `Recall at K -> 'Recall a K.'`, `Normalized...`, `Mean Reciprocal Rank -> 'mean reciprocal rake.'`, `Jaccard -> 'Jacket'` |
| `edge` | `en-US-AndrewNeural` | `0.95` | `8/11 (72.7%)` | `15.0%` | `5.5%` | `0.622` | `Normalized...`, `Groundedness -> 'Brownedness.'`, `Jaccard -> 'Jacket.'` |
| `edge` | `en-US-AndrewNeural` | `1.00` | `8/11 (72.7%)` | `15.0%` | `4.1%` | `0.681` | `Recall at K -> 'Recall a K.'`, `Normalized...`, `Jaccard -> 'Jacket.'` |
| `vieneu` | `Mai Anh` (`<en>`) | `1.00` | **`1/11 (9.1%)`** | **`115.0%`** | **`44.1%`** | `0.217` | Sai 10/11 từ (xem Bảng 5.2) |
| `vieneu` | `Thiện Minh` (`<en>`) | `1.00` | **`3/11 (27.3%)`** | **`85.0%`** | **`36.6%`** | `0.217` | Sai 8/11 từ (xem Bảng 5.2) |

### 5.2 Đối chiếu chi tiết từng thuật ngữ trên 7 cấu hình tiêu biểu

| Thuật ngữ | Kokoro `af_heart` (`0.95`) | Kokoro `am_adam` (`0.95`) | Kokoro `am_michael` (`0.95`) | Piper `lessac-high` (`0.90`) | Edge `AvaNeural` (`0.95`) | VieNeu `Mai Anh` (`<en>`) | VieNeu `Thiện Minh` (`<en>`) |
|---|---|---|---|---|---|---|---|
| `Retrieved` | ✅ `Retrieved.` | ✅ `Retrieved.` | ✅ `Retrieved.` | ✅ `Retrieved.` | ✅ `Retrieved.` | ❌ `Rechief.` | ❌ `Reachief.` |
| `ground truth` | ✅ `Ground truth.` | ✅ `Ground truth.` | ✅ `Ground truth.` | ✅ `Ground truth` | ✅ `Ground truth` | ❌ `Round two.` | ❌ `Pro2` |
| `Recall at K` | ✅ `Recall at K.` | ✅ `Recall at K.` | ✅ `Recall at K.` | ✅ `Recall at K.` | ❌ `Recall it K.` | ❌ `Rikon atkai.` | ✅ `Recall at K.` |
| `Normalized Discounted Cumulative Gain` | ✅ `Normalized, discounted...` | ✅ `Normalized discounted...` | ❌ `Normalize discounted...` | ❌ `Normalize discounted...` | ✅ `Normalized discounted...` | ❌ `Normalize discounted...` | ❌ `Normalize discounted...` |
| `Mean Reciprocal Rank` | ✅ `mean reciprocal rank.` | ✅ `mean reciprocal rank.` | ✅ `mean reciprocal rank.` | ✅ `mean reciprocal rank.` | ✅ `mean reciprocal rank.` | ✅ `mean reciprocal rank.` | ❌ `Min-ru-si-proko rang.` |
| `Faithfulness` | ✅ `Faithfulness.` | ✅ `Faithfulness.` | ✅ `Faithfulness.` | ✅ `Faithfulness` | ✅ `Faithfulness` | ❌ `Take phone loss.` | ❌ `Pay for this.` |
| `Groundedness` | ✅ `Groundedness.` | ✅ `Groundedness` | ✅ `Groundedness.` | ✅ `Groundedness` | ✅ `Groundedness` | ❌ `Don't let this` | ✅ `Groundedness` |
| `hallucination` | ✅ `Hallucination.` | ✅ `hallucination` | ✅ `Hallucination.` | ✅ `hallucination` | ✅ `hallucination` | ❌ `Hello, it's the nascent.` | ✅ `Hallucination` |
| `Edge deployment` | ✅ `Edge deployment.` | ✅ `Edge Deployment` | ✅ `Edge deployment.` | ✅ `Edge deployment.` | ✅ `Edge deployment.` | ❌ `H deployment.` | ❌ `SD Proimen` |
| `Facade` | ✅ `facade` | ✅ `facade` | ✅ `facade` | ✅ `facade` | ✅ `facade` | ❌ `Fussat?` | ❌ `Forza` |
| `Jaccard` | ❌ `Jackard.` | ❌ `Jackod!` | ❌ `Jackered.` | ❌ `Checkered.` | ❌ `Jacket` | ❌ `Check code.` | ❌ `Check code.` |

### 5.3 Phân tích chuyên sâu 4 phát hiện từ ASR

1. **Bằng chứng định lượng loại bỏ phương án dùng VieNeu `<en>` cho phụ lục từ vựng**:
   - Giọng song ngữ `VieNeu <en>...</en>` rất tốt trong câu văn tiếng Việt liền mạch, nhưng khi đọc **thuật ngữ đứng độc lập** phục vụ shadowing, cả `Mai Anh` (`9.1%` exact, `115.0%` WER) lẫn `Thiện Minh` (`27.3%` exact, `85.0%` WER) đều biến dạng mạnh phụ âm cuối và nguyên âm chuẩn Mỹ (`Retrieved -> "Rechief."`, `Faithfulness -> "Take phone loss." / "Pay for this."`, `Facade -> "Fussat?" / "Forza"`).
2. **Đánh đổi giữa Độ rõ (ASR) và Độ tự nhiên (Grade) ở giọng Nam (`am_adam` vs `am_michael`)**:
   - Trên Whisper ASR, `am_adam` đạt **`10/11 (90.9%, WER 5.0%)`** ổn định ở mọi tốc độ `0.90x–0.95x`, nhỉnh hơn `am_michael` (`9/11`, `WER 10.0%` do nuốt âm cuối `-d` trong `Normalized`). Tuy nhiên, theo bảng xếp hạng chất lượng âm sắc gốc của Kokoro (`VOICES.md`), `am_adam` chỉ đạt **Grade `F+`** (âm sắc khô, hơi máy) trong khi `am_michael` đạt **Grade `C+`** và `af_heart` đạt **Grade `A`**.
   - **Kết luận chọn giọng**: `af_heart` là lựa chọn không có nhược điểm (**Grade `A` + `90.9%` ASR + `0.7%` CER**). Nếu cần giọng nam dự phòng, cân nhắc giữa `am_adam` (rõ phụ âm cuối nhất cho học thuật) và `am_michael` (trầm ấm tự nhiên hơn); người dùng có thể nghe trực tiếp tại `scratch/vocab_research/compare_en_vocab.html`.
3. **Điểm gãy tốc độ của Kokoro vs Piper & Ghi chú kiểm tra lặp 2 lần**:
   - `Kokoro af_heart` đạt đỉnh tại `0.95x` & `1.00x`, bắt đầu trễ/méo âm đầu `/f/` của `Facade` ở `0.92x` (`"If it's sad."`) và `0.90x` (`"A Ground Truth."`). Ngược lại, `Piper en_US-lessac-high` hoạt động tốt nhất ở `0.90x` (`9/11`, `WER 10.0%`), còn ở `0.95x` `Facade` trượt thành `'For Sword.'`.
   - Khi chạy thêm phép thử lặp 2 lần liên tiếp `[0.95x → 420ms → 0.88x]` cho Whisper nhận dạng (`repeat_tests`), điểm khớp giảm xuống `6/11` (`Kokoro`) và `7/11` (`Piper`) chủ yếu do **hai nguyên nhân**: (i) Whisper decoder tự nén cụm dài lặp lại (`Normalized Discounted Cumulative Gain`, `Mean Reciprocal Rank`, `Faithfulness` chỉ được chép 1 lần), và (ii) tốc độ `0.88x` làm yếu âm đầu ở `Facade`. Vì vậy **không hạ Pass 2 xuống dưới `0.95x` đối với Kokoro**.
4. **Thử nghiệm sửa phát âm `Jaccard` bằng IPA (`is_phonemes=True`)**:
   - Phân tích G2P xác nhận `espeak-ng` của cả Kokoro và Piper chuyển `"Jaccard"` thành `'dʒˈækɚd'` (nhấn âm 1, thành âm gần `"Jack-erd"` / `"Checkered"`). Khi truyền trực tiếp IPA `'dʒəkˈɑːɹd'` vào `kokoro.create(..., is_phonemes=True)`, `af_heart` đọc ra `'Jakar.'` và `am_michael` đọc ra `'Jakard.'` — giữ đúng trọng âm âm tiết thứ hai `/ˈkɑːrd/`.

---

## 6. Kiểm Định Resample `48 kHz`, `-16 LUFS` & Độ Mượt Ghép Nối (`audio_stitcher.py`)

### 6.1 Khám phá sự cố lệch âm lượng kép khi ghép `en-US` ngắn với `VieNeu`
Khi đưa trực tiếp buffer từ `kokoro-onnx` (`24 kHz`) / `piper-tts` (`22.05 kHz`) sau khi resample lên `48,000 Hz` (`soxr.resample(..., quality="VHQ")`) vào hàm `normalize_utterance_two_pass()` hiện có của `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`, dữ liệu đo `ebur128` từng từ phát hiện **hai vấn đề thực tế**:

1. **Nhánh bỏ qua `< 0.55s` (`audio_stitcher.py` L41–44)**: Các từ đơn âm tiết ngắn sau `trim_utterance_silence()` (như `"Cache"` `0.51s`, `"Facade"` `0.63s` khi đọc nhanh) lọt vào nhánh fallback peak-limit `-3.0 dBFS` hoặc sát ngưỡng cửa sổ gating `400 ms` của EBU R128.
2. **Kìm gain do Crest Factor cao ở giọng nam (`am_michael`)**: Trên `"hallucination"` (`1.02s`), `am_michael` có xung đỉnh đầu từ lớn so với năng lượng trung bình; `ffmpeg loudnorm linear=true` giữ chặt `TP=-1.5 dBFS` nên không dám tăng gain, khiến âm lượng thực tế rớt xuống **`-22.4 LUFS` (`-22.05 dBFS` active RMS)**, tạo bước nhảy đột ngột **`7.38 dB`** khi nối ngay với `VieNeu Thiện Minh` (`-14.85 dBFS`).

### 6.2 Bảng đo độ chênh lệch âm lượng (`ΔRMS`) trước và sau khắc phục

| Cặp giọng (`EN-US` + `VieNeu`) | EN Legacy RMS | EN Sau Limiter+Padded | VieNeu RMS | `ΔRMS` TB *(Legacy → Mới)* | `ΔRMS` Max *(Legacy → Mới)* |
|---|---:|---:|---:|---:|---:|
| `kokoro:af_heart@0.95` + `Mai Anh` | `-16.75 dBFS` | `-15.68 dBFS` | `-14.85 dBFS` | `1.91 dB` → **`0.83 dB`** | `3.07 dB` → **`1.35 dB`** |
| `kokoro:am_adam@0.95` + `Thiện Minh` | `-17.01 dBFS` | `-15.80 dBFS` | `-14.85 dBFS` | `2.16 dB` → **`0.94 dB`** | `4.05 dB` → **`1.55 dB`** |
| `kokoro:am_michael@0.95` + `Thiện Minh` | `-18.40 dBFS` | `-16.15 dBFS` | `-14.85 dBFS` | `3.54 dB` → **`1.30 dB`** | `7.38 dB` → **`2.10 dB`** |
| `piper:en_US-lessac-high@0.90` + `Mai Anh` | `-15.99 dBFS` | `-15.24 dBFS` | `-14.85 dBFS` | `1.26 dB` → **`0.74 dB`** | `4.13 dB` → **`1.93 dB`** |

**Kiểm tra hồi quy sau tiền xử lý**:
- Chấm lại `openai/whisper-base` sau khi áp dụng `alimiter=limit=0.84:attack=3:release=40:level=disabled,loudnorm=I=-16.0:TP=-1.5:LRA=11` + đệm tạm `0.65s` cho clip `< 1.0s`:
  - `Kokoro af_heart`: **`10/11` exact (`90.9%`)** — bảo toàn nguyên vẹn độ rõ.
  - `Kokoro am_adam`: **`10/11` exact (`90.9%`)** — bảo toàn nguyên vẹn độ rõ.
- Áp dụng micro fade-in/out `5 ms` ở hai đầu mỗi clip trước khi nối khoảng lặng: **`max_boundary_jump = 0.0`** trên cả 4 file `.wav` xuất ra (không pop/click DC).

---

## 7. Hiện Vật Nghe Thử A/B & Công Cụ Kiểm Chứng (`scratch/vocab_research/`)

Toàn bộ mẫu audio chuẩn `48 kHz / 16-bit PCM mono` và trang nghe thử tương tác đã được tạo tại thư mục scratch:

| File trong `scratch/vocab_research/` | Nội dung & Mục đích kiểm chứng | Thời lượng | Kích thước | EBU R128 (`I` / `TP` / `Active RMS`) |
|---|---|---:|---:|---|
| **`compare_en_vocab.html`** | Trang HTML5 tương tác nghe A/B, bấm nhảy theo từng từ, highlight pha thời gian thực (`EN Pass 1` → `EN Pass 2` → `NHẠI LẠI NGAY` → `Giải thích VN`), nút tốc độ `0.85x/0.90x/1.00x`, bảng ASR & loudness | — | `45,725 bytes` | Kiểm tra cú pháp JS `node --check`: exit `0` |
| **`sample_A_kokoro_af_heart_shadowing.wav`** | **Khuyên dùng (Nữ + Nữ)**: `Kokoro af_heart` (`1.00x` → `400ms` → `0.95x` → `1,050ms` nghỉ shadowing) + `VieNeu Mai Anh` đọc giải thích đủ **11 từ** | `116.64s` | `11,197,004 bytes` | **`-16.5 LUFS`** / `-1.5 dBFS` / `-15.02 dBFS` |
| **`sample_B_kokoro_am_adam_shadowing.wav`** | **Đối chứng (Nam + Nam)**: `Kokoro am_adam` (`1.00x` → `400ms` → `0.95x` → `1,050ms` nghỉ shadowing) + `VieNeu Thiện Minh` đủ **11 từ** | `109.72s` | `10,532,684 bytes` | **`-16.7 LUFS`** / `-1.5 dBFS` / `-15.09 dBFS` |
| **`sample_C_4engine_ab_comparison.wav`** | **So sánh trực tiếp 4 Engine A/B/C/D** trên **6 từ khó** (`Retrieved`, `Recall at K`, `Normalized Discounted Cumulative Gain`, `hallucination`, `Facade`, `Jaccard`): `VieNeu <en>` → `Piper lessac` → `Kokoro af_heart` → `Edge AvaNeural` → `VieNeu VN` | `79.34s` | `7,616,684 bytes` | **`-16.5 LUFS`** / `-1.5 dBFS` / `-14.91 dBFS` |
| **`sample_D_piper_lessac_shadowing.wav`** | **Phương án CPU siêu nhẹ (VITS)**: `Piper en_US-lessac-high` (`1.00x` → `400ms` → `0.90x` → `1,050ms`) + `VieNeu Mai Anh` đủ **11 từ** | `115.88s` | `11,124,524 bytes` | **`-16.5 LUFS`** / `-1.5 dBFS` / `-14.90 dBFS` |
| `benchmark_results.json`, `run_benchmark.py`, `finalize_samples_and_audit.py`, `build_html.py` | Toàn bộ dữ liệu đo thô (286+33+22 lượt chạy) & script tái lập | — | `168 KB` (JSON) | 100% có thể tái chạy offline với `HF_HUB_OFFLINE=1` |

---

## 8. Khuyến Nghị Chốt Thông Số Cho Giai Đoạn Thực Thi (`openspec` / Implementation)

1. **Engine `en-US` mặc định**: Dùng **`kokoro-onnx` (`Kokoro-82M`)** với các file đã có sẵn ở `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}`, chạy trên **CPU (`CPUExecutionProvider`, `0 MiB` VRAM)**, cặp mặc định **`af_heart` + `Mai Anh`**. Không đưa `edge-tts` vào đường chạy chính (phụ thuộc mạng) và không dùng `VieNeu <en>` cho phụ lục từ vựng. Giữ `piper-tts` (`en_US-lessac-high` @ `0.90x`, RTF `0.172`) ở mức phương án dự phòng tốc độ cao nếu sau này cần build hàng loạt trên CPU yếu (lưu ý license GPL-3.0 của `piper1-gpl`).
2. **Nhịp Shadowing chuẩn (`VocabCueMeta`)**:
   - **Chế độ mặc định (2 lượt)**: `EN Pass 1 (speed=1.00)` → `400 ms` → `EN Pass 2 (speed=0.95)` → `1,050 ms` *(khoảng lặng người học nhại lại)* → `VieNeu giải thích tiếng Việt` → `850 ms` *(giữa 2 thuật ngữ)*.
   - **Lưu ý quan trọng**: Cập nhật tốc độ Pass 2 thành **`0.95x`** (thay vì `0.92x` hoặc `0.90x`) khi dùng `Kokoro af_heart` để giữ trọn độ rõ `90.9%` (`CER 0.7%`) trên các từ khó như `Facade`.
3. **Nâng cấp `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py` cho `vocab_glossary`**:
   - Resample buffer `24,000 Hz` của Kokoro lên `48,000 Hz` qua `soxr.resample(..., quality="VHQ")` (hoặc `"HQ"`).
   - Thay nhánh `< 0.55s` và bổ sung tiền xử lý `alimiter` + đệm im lặng tạm thời `0.65s` cho các clip `< 1.0s` trước `loudnorm`, cộng `fade_edges(5 ms)` để triệt tiêu bước nhảy âm lượng (đặc biệt nếu sau này bật tùy chọn giọng nam) và giữ `ΔRMS < 1.0 dB` với VieNeu.
4. **Hỗ trợ bảng IPA override tùy chọn cho `kokoro.create(..., is_phonemes=True)`**:
   - Cho phép `shared/tts-glossary.json` khai báo thêm từ điển `english_ipa_overrides` (ví dụ `"Jaccard": "dʒəkˈɑːɹd"`) cho những tên riêng/từ mượn tiếng Pháp mà `espeak-ng` đặt sai trọng âm mặc định.
