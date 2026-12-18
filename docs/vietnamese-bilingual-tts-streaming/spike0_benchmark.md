# Spike 0 Empirical Report — vietnamese-bilingual-tts-streaming

> **Mục tiêu**: Kiểm chứng thực địa trên máy Ubuntu hiện tại (`NVIDIA GeForce GTX 1650` `4096 MiB` VRAM / `3715.7 MiB` CUDA usable dưới Xorg, `Intel Core i7-9750H`, `23 GiB RAM`, không AVX-VNNI) về tốc độ (RTF), peak VRAM, khả năng tương thích Forced Aligner và chất lượng A/B audio thực tế trước khi viết spec & code hàng loạt.

## 1. Benchmark Summary Table (Observed Measurements)

| Stage / Model | Device / Precision | Load Time | Synth / Align Wall Time | Audio Duration | RTF | Peak VRAM Allocated | Peak VRAM Reserved | Kết quả |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **`VieNeu-TTS-v3-Turbo`** (`dtype="auto"`) | CUDA (`bfloat16`) | `27.19s` *(cold)* | `1.13s` | `5.68s` | **`0.198`** | `441.4 MiB` | `664.0 MiB` | **PASS** (5.0× real-time) |
| **`VieNeu-TTS-v3-Turbo`** (`dtype="float16"`) | CUDA (`float16`) | `5.66s` *(warm)* | `1.21s` | `5.60s` | **`0.216`** | `680.0 MiB` | `828.0 MiB` | **PASS** (4.6× real-time) |
| **`VieNeu-TTS-v3-Turbo`** (A/B Multi-voice batch=8) | CUDA (`float16`) | — | `13.27s` | **`73.26s`** | **`0.181`** | `890.7 MiB` | `1234.0 MiB` | **PASS** (5.5× real-time; 80 bài ≈ `4.45h`) |
| **`VieNeu-TTS-v3-Turbo`** (CPU Fallback) | CPU ONNX `fp32` | `25.38s` *(cold)* | `4.76s` | `5.92s` | **`0.804`** | `0` | `0` | **PASS** (1.24× real-time; không dùng `int8` do thiếu VNNI) |
| **`torchaudio MMS_FA`** (Chunked bilingual) | CUDA (`fp32`) | `37.36s` *(download)* | `1.191s` | `36.09s` | **`0.033`** | `2628.8 MiB` | `2772.0 MiB` | **PASS** (`116/116` tokens Việt+Anh khớp, nên chạy chunk `<=25–30s`) |
| **`Qwen3-ForcedAligner-0.6B`** | CUDA (`float16`) | — | — | — | — | `3376.6 MiB` | `3488.0 MiB` | **FAIL (OOM + No VI)** — văng `CUDA out of memory` (vượt `3.63 GiB`) & chỉ hỗ trợ 11 ngôn ngữ (không có tiếng Việt) |

## 2. Ogg Opus Packaging & Loudness Findings

- Nguồn A/B tổng hợp (`73.26s` = `36.27s` *Intro đối thoại 2 giọng* `Anh Khôi` & `Mai Anh` + `900ms` + `36.09s` *Thân bài luân phiên Heading/Callout/Body* trích từ `../research_docs/guides/rag_kag_evaluation_guide.md`):
  - **Ogg Opus `24 kbps` VBR**: `220,428 bytes` (`~216 KB`, tốc độ **`176.3 KB/phút`**) → Chiếu trên `24.59 giờ` (80 bài) ≈ **`~254 MB`**.
  - **Ogg Opus `32 kbps` VBR**: `289,058 bytes` (`~283 KB`, tốc độ **`231.2 KB/phút`**) → Chiếu trên `24.59 giờ` (80 bài) ≈ **`~333 MB`**.
- **Phát hiện về Loudness & Clipping**: `pyloudnorm` một pha hướng tới `-16.0 LUFS` phát sinh cảnh báo `Possible clipped samples in output` trước khi soft-limit `-1.0 dBFS` (`0.891`), khiến integrated LUFS toàn file có khoảng nghỉ 450–900ms đo lại ở `-17.66 LUFS`. Cần dùng **two-pass `ffmpeg loudnorm=I=-16:TP=-1.5:LRA=11`** cho từng utterance trước ghép.
- **Phát hiện xung đột gói Python**: `soe-vinorm 0.3.2` ghim `onnxruntime<1.20.0` và `numpy<2.0.0`, trong khi `vieneu 3.8.7` yêu cầu `onnxruntime>=1.20.0` (`1.32.0` đã cài). Không cài chung vào cùng `.venv` (dùng regex/phonotactics + từ điển + LLM, hoặc tách `soe-vinorm` qua subprocess riêng nếu bật fallback).

## 3. Architectural Conclusions Locked into `pre_openspec.md`

1. Chốt **chạy tuần tự (`Preprocess → VieNeu TTS batch<=8 → free_cuda() → MMS_FA theo chunk ≤ 25s → two-pass FFmpeg loudnorm → Opus`)** để nằm gọn dưới ngưỡng `3.63 GiB` CUDA VRAM trên GTX 1650 desktop.
2. Loại bỏ hoàn toàn **`Qwen3-ForcedAligner-0.6B`**; dùng **`torchaudio MMS_FA`** kèm bộ chuyển đổi không dấu Latin giữ map word 1:1 cho cả tiếng Việt và tiếng Anh.
3. Chốt **`Schema v2.1`** (`parts[]` `<= 30 phút` cắt tại `H2` + `type: "intro_dialogue"` có `blockId: null`).
