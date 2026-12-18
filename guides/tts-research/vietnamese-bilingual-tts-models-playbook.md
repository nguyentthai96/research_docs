---
title: "📘 Kinh Nghiệm Đánh Giá Model TTS Song Ngữ Việt–Anh & Wasm Streaming (2024–2026)"
description: "Tài liệu học tập và chia sẻ kinh nghiệm thực chiến: kiểm chứng phần cứng Ubuntu GTX 1650 & Mac M1, tranh biện VieNeu-TTS v3-Turbo vs F5-TTS-VN vs ViZipvoice, kỹ thuật chống buồn ngủ cho bài dài và kiến trúc WebAssembly streaming."
---

# 📘 Kinh Nghiệm Đánh Giá Model TTS Song Ngữ Việt–Anh & Wasm Streaming

> **Mục đích tài liệu:** Ghi lại toàn bộ bài học kỹ thuật, phép đo phần cứng thực tế và phân tích đánh đổi (trade-offs) khi chuyển đổi hệ thống đọc tài liệu từ *real-time proxy* sang *local pre-generation + WebAssembly streaming* cho kho bài viết kỹ thuật song ngữ Anh–Việt (`research_docs`).
>
> **Ngày tổng hợp:** 2026-12-17

---

## 📑 Mục Lục

1. [🎯 Tại Sao Phải Nâng Cấp Từ Kiến Trúc Cũ?](#1--tại-sao-phải-nâng-cấp-từ-kiến-trúc-cũ)
2. [🖥️ Kiểm Chứng Phần Cứng Thực Tế & Những Cạm Bẫy Triển Khai Local](#2-️-kiểm-chứng-phần-cứng-thực-tế--những-cạm-bẫy-triển-khai-local)
3. [⚔️ Debate Chuyên Sâu: VieNeu-TTS v3-Turbo vs F5-TTS-VN vs ViZipvoice](#3-️-debate-chuyên-sâu-vieneu-tts-v3-turbo-vs-f5-tts-vn-vs-vizipvoice)
4. [🧠 Kỹ Thuật Tiền Xử Lý Song Ngữ & "Chống Buồn Ngủ" Cho Bài Dài](#4--kỹ-thuật-tiền-xử-lý-song-ngữ--chống-buồn-ngủ-cho-bài-dài)
5. [✂️ Chia Phần ≤ 30 Phút & Bài Toán Dung Lượng Lưu Trữ Git / CDN](#5-️-chia-phần--30-phút--bài-toán-dung-lượng-lưu-trữ-git--cdn)
6. [🌐 Client WebAssembly Streaming, Ghép Âm 0ms Gap & Bẫy Trình Duyệt](#6--client-webassembly-streaming-ghép-âm-0ms-gap--bẫy-trình-duyệt)
7. [🧭 Bảng Tóm Tắt Quyết Định Nhanh (Cheat Sheet)](#7--bảng-tóm-tắt-quyết-định-nhanh-cheat-sheet)
8. [📚 Nguồn Tham Khảo Đã Kiểm Chứng](#8--nguồn-tham-khảo-đã-kiểm-chứng)

---

## 1. 🎯 Tại Sao Phải Nâng Cấp Từ Kiến Trúc Cũ?

Ở giai đoạn đầu, hệ thống TTS của `research_docs` sử dụng **proxy Python `edge-tts`** kết hợp từ điển phiên âm bồi 390 từ (`.vitepress/tts/preprocessing/bilingual-handler.ts`) và phát từng đoạn DOM bằng `new Audio(URL.createObjectURL(blob))`. Khi sử dụng thực tế cho các bài nghiên cứu dài, kiến trúc đó bộc lộ 4 bài học giới hạn rõ rệt:

| Vấn đề của V1 (`edge-tts` + DOM Blob) | Tác động thực tế khi nghe | Hướng giải quyết ở V2 (Pre-gen + Wasm Stream) |
|---|---|---|
| **Phiên âm bồi cứng** (`Database` → `đa-ta-bây-s`) | Từ IT mới ngoài từ điển 390 từ bị đọc sai; không tự nhiên với cụm từ tiếng Anh phức tạp | Dùng **Local LLM** gắn thẻ `<en>...</en>` + model huấn luyện song ngữ chuẩn (`sea-g2p`) |
| **Phát rời rạc từng đoạn DOM** | Tạo `new Audio()` mỗi câu gây khựng/khoảng lặng bất thường khi chuyển đoạn | Mã hóa **1 luồng Ogg Opus liên tục**, giải mã bằng **1 Wasm decoder instance duy nhất** (`0ms gap`) |
| **Phụ thuộc proxy server bên ngoài** | GitHub Pages tĩnh không nghe được khi không bật proxy; rủi ro bị Microsoft chặn/rate-limit | **Pre-generate sẵn** trên máy cá nhân (PC GPU / Mac M1), lưu dạng static chunks/range |
| **Giọng đọc đều đều, dễ buồn ngủ** | Nghe bài lý thuyết dài 30–145 phút rất nhanh chán và mất tập trung | **Prosody Director** + Master Prompt giảng viên + tách **Parts ≤ 30 phút** theo Heading `H2` |

---

## 2. 🖥️ Kiểm Chứng Phần Cứng Thực Tế & Những Cạm Bẫy Triển Khai Local

Một sai lầm phổ biến khi đọc tài liệu model AI là chỉ nhìn thông số công bố mà không kiểm tra **tập lệnh CPU, kiến trúc GPU và VRAM thực tế**. Dưới đây là kết quả đo đạc và bài học thực chiến trên hai nền tảng chính.

### 2.1 Thực trạng trên máy Ubuntu Laptop/PC phổ thông (`i7-9750H` + `GTX 1650 4GB`)

| Thành phần | Thông số đo thực tế | Đánh giá & Bài học triển khai |
|---|---|---|
| **OS & Toolchain** | Ubuntu 24.04.4 LTS, Python `3.12.3`, `uv`, `ffmpeg 6.1.1`, `ollama` | Đủ công cụ nền; nên dùng `uv` tạo `.venv` riêng thay vì cài `torch`/`vieneu` lên Python global. |
| **GPU** | **NVIDIA GeForce GTX 1650 (4,096 MiB = 4 GB VRAM)**, Driver `595.99.02`, CUDA `13.2` | **Chạy rất tốt `VieNeu-TTS-v3-Turbo`** ở PyTorch CUDA (chỉ tốn **~1.1 GB VRAM**). *Lưu ý:* GTX 1650 thuộc kiến trúc Turing SM 7.5 — ưu tiên `fp16`/`fp32`, tránh ép `bfloat16`. |
| **CPU** | `Intel Core i7-9750H @ 2.60GHz` (6C/12T), flags `avx2 fma` (**KHÔNG có `avx512_vnni` / `avx_vnni`**) | ⚠️ **Cạm bẫy #1 (ONNX `int8`)**: Tài liệu `VieNeu-TTS` cảnh báo `precision="int8"` yêu cầu CPU có tập lệnh **VNNI** (`AVX-512 VNNI` / `AVX-VNNI`). Trên CPU thiếu VNNI, `int8` gây **rè/vỡ âm (garbled audio)** → bắt buộc dùng `fp32` nếu chạy CPU. |
| **RAM & Disk** | RAM `23 GiB` (khả dụng **~7.7–7.8 GiB**), Disk trống `35 GB` | ⚠️ **Cạm bẫy #2 (Chạy song song tràn VRAM/RAM)**: Không được load đồng thời Local LLM + TTS + Aligner trong 4 GB VRAM. Phải chạy **tuần tự theo pha** và giải phóng VRAM giữa các pha. |

> [!CAUTION]
> **Cạm bẫy Whisper Auto-ASR làm tràn 4 GB VRAM trên `F5-TTS`:**
> Khi dùng các dòng zero-shot flow-matching như `F5-TTS-VN`, nếu bạn truyền audio mẫu (`ref_audio`) mà **quên truyền văn bản mẫu (`ref_text`)**, thư viện sẽ tự động load thêm model ASR (`Whisper-large-v3`) để chép lời. Tổng VRAM sẽ vọt qua **6 GB+** và gây crash **`CUDA Out of Memory`** ngay lập tức trên card 4 GB như GTX 1650!

### 2.2 Thực trạng trên macOS Apple Silicon (`M1 / M2 / M3`, RAM `16–24 GB`)

- **Cạm bẫy `int8` trên ARM64:** Apple Silicon M1 dùng kiến trúc ARM64 nên cũng **không có tập lệnh x86 VNNI**. Khi chạy `VieNeu-TTS` ONNX torch-free trên Mac M1, cần chạy ở chế độ **`fp32` mặc định** hoặc **PyTorch MPS** (kiểm thử Spike đo RTF thực tế trước khi chạy batch lớn).
- **Hệ sinh thái Apple MLX ([`Neywa-Labs/mlx-audio`](https://github.com/Neywa-Labs/mlx-audio) & [`lucasnewman/f5-tts-mlx`](https://github.com/lucasnewman/f5-tts-mlx)):**
  - `mlx-audio` (~8.45k stars, MIT) chạy cực nhanh trên Unified Memory của Mac M1 với lượng tử hóa 3/4/6/8-bit, **nhưng hiện chưa có checkpoint/preset tiếng Việt đóng gói sẵn**.
  - Để chạy `F5-TTS-Vietnamese` bằng `f5-tts-mlx`, kỹ sư phải tự viết bước chuyển đổi `state_dict` `.pt` sang định dạng MLX kèm đúng file `vocab.txt` tiếng Việt và chỉnh tham số `CFG ~2.0` để tránh rớt dấu thanh.

### 2.3 Thực tế "Hype vs Reality" ở các Global Open-Weight Models (2025–2026)

Khi khảo sát để tránh chọn nhầm mô hình theo xu hướng chung, cần ghi nhớ kết quả kiểm chứng thực tế:
- **`Qwen3-TTS`** ([GitHub](https://github.com/QwenLM/Qwen3-TTS) / [HF Collection](https://huggingface.co/collections/Qwen/qwen3-tts)): Chỉ hỗ trợ **10 ngôn ngữ** (ZH, EN, JA, KO, DE, FR, RU, PT, ES, IT) — **chưa hỗ trợ tiếng Việt native**.
- **`CosyVoice 3`** ([GitHub](https://github.com/QwenAudio/CosyVoice)): Bản open-weights (`Fun-CosyVoice3-0.5B-2512`) chưa có tiếng Việt (tiếng Việt mới nằm ở bản cloud thương mại); cộng đồng mới chỉ có bản fine-tune cũ trên CosyVoice 2.
- **`Fish Speech` / `OpenAudio`** ([GitHub Issue #1294](https://github.com/fishaudio/fish-speech/issues/1294)): Dù quảng bá hỗ trợ rộng đa ngôn ngữ nhưng gặp vấn đề tokenization và phát âm thiếu ổn định với tiếng Việt nếu chưa fine-tune chuyên sâu.
- **`Kokoro-Vietnamese`** ([GitHub](https://github.com/iamdinhthuan/Kokoro-Vietnamese)): Siêu nhẹ (~82M params, Apache 2.0, có sẵn `kokoro_vi.onnx` và Duration Predictor), nhưng **không có zero-shot cloning** và bộ `vig2p` thiên về tiếng Việt nên đọc từ tiếng Anh xen kẽ bị "Việt hóa".
- **`Viterbox`** ([GitHub](https://github.com/iamdinhthuan/viterbox-tts) / [HF `dolly-vn/viterbox`](https://huggingface.co/dolly-vn/viterbox)): Fine-tune từ Chatterbox (~675M params) trên >3,000h tiếng Việt, chỉnh nhấn nhá rất hay (`exaggeration`, `sentence_pause_ms`, `crossfade_ms`), nhưng nặng (~675M), **CC BY-NC 4.0** (phi thương mại) và song ngữ Anh–Việt kém chuyên biệt hơn `VieNeu-TTS`.

---

## 3. ⚔️ Debate Chuyên Sâu: `VieNeu-TTS v3-Turbo` vs `F5-TTS-VN` vs `ViZipvoice`

Khi mục tiêu sử dụng là **nghiên cứu và tự học tập phi thương mại**, rào cản bản quyền `CC BY-NC` không còn là yếu tố loại trừ. Cuộc tranh biện tập trung hoàn toàn vào **độ hay, độ mượt mà, khả năng phát âm song ngữ Anh–Việt trong bài dài và tính ổn định trên phần cứng thực tế (`GTX 1650 4GB` + `Mac M1`)**.

### 3.1 Ma trận so sánh 3 ứng viên hàng đầu

| Tiêu chí | 🏆 `VieNeu-TTS-v3-Turbo` | `F5-TTS-VN` (`hynt` / `EraX` / `f5-tts-mlx`) | `ViZipvoice` (`iamdinhthuan/ViZipvoice`) |
|---|---|---|---|
| **Kho lưu trữ** | [`pnnbao97/VieNeu-TTS`](https://github.com/pnnbao97/VieNeu-TTS) | [`nguyenthienhy/F5-TTS-Vietnamese`](https://github.com/nguyenthienhy/F5-TTS-Vietnamese) / [`EraX-AI/viF5TTS`](https://github.com/EraX-AI/viF5TTS) | [`iamdinhthuan/ViZipvoice`](https://github.com/iamdinhthuan/ViZipvoice) (nền [`k2-fsa/ZipVoice`](https://github.com/k2-fsa/ZipVoice)) |
| **Kiến trúc & Codec** | Original custom LM + `MOSS-Audio-Tokenizer-Nano` + [`sea-g2p`](https://github.com/pnnbao97/sea-g2p) | DiT Flow Matching + Vocos (`~300M` params) | Zipformer + Distilled Flow Matching + Vocos (`~123M` params) |
| **Chất lượng & Tần số mẫu** | **48 kHz Hi-Fi** — âm trường rộng, trong trẻo, nghe tai nghe lâu ít bị chói/mệt | **24 kHz** — ấm áp, giữ cực tốt hơi thở và vi biểu cảm tự nhiên của giọng mẫu | **24 kHz** — giọng sạch, gọn nhưng đôi lúc hơi mỏng/đều hơn 2 đối thủ |
| **Code-Switching Anh–Việt** | 🏆 **Xuất sắc nhất**: Train ~10,000h song ngữ + thẻ tường minh `<en>...</en>` qua `sea-g2p` | ⚠️ **Trung bình–Khá**: Các bản fine-tune VN thiên mạnh về tiếng Việt; từ IT lạ dễ bị Việt hóa nhẹ hoặc kéo dài âm | ⚠️ **Khá**: Có ~500h tiếng Anh trong 7,000h train, nhưng dùng `SimpleTokenizer` 244 ký tự (char-level) nên dễ vấp từ Anh viết khác đọc |
| **Nhấn nhá & Bài viết dài** | 🏆 **Rất ổn định + Chủ động**: 23–25 giọng 3 miền, clone 3–5s, inline tags (`[cười]`, `[thở dài]`, `[hắng giọng]`) | 🥈 **Hay nhất ở câu ngắn–vừa**, hơi thở rất "đời"; nhưng **dễ drift/lặp/méo cuối câu** ở văn bản dài nếu không cắt < 135 ký tự/chunk | 🥉 **Ổn định nhưng ít cao trào** — phụ thuộc mạnh vào mức độ diễn cảm của audio tham chiếu |
| **GTX 1650 (4 GB VRAM)** | ✅ **Dư dả (~1.1 GB peak VRAM)** | ❌/⚠️ **Sát trần (4–5 GB VRAM)** — dễ OOM nếu thiếu `ref_text` hoặc chạy chung trình duyệt | ✅ **Nhẹ (~1–1.5 GB VRAM)**, RTF nhanh (~0.07–0.10) |
| **Mac Apple Silicon M1** | ✅ ONNX `fp32` / PyTorch MPS | ✅ Rất nhanh nếu port sang `f5-tts-mlx` *(tốn công convert weight + vocab)* | ✅ PyTorch MPS (tiềm năng ONNX qua `sherpa-onnx`) |
| **License** | **Apache 2.0** (thân thiện cả thương mại lẫn nghiên cứu) | Code MIT / Weights **CC-BY-NC-SA-4.0** (chỉ phi thương mại) | **Apache 2.0** (kèm khuyến nghị đạo đức chống giả mạo) |

### 3.2 Kết luận tranh biện (Trade-off Verdict)

```
              Độ chuẩn Song ngữ Anh-Việt & 48kHz Hi-Fi
                                ▲
                                │        ★ VieNeu-TTS v3-Turbo
                                │          (48kHz, 1.1GB VRAM, <en> tags)
                                │
                                │   ● ViZipvoice
                                │     (123M, nhanh, char-level)
   ◄────────────────────────────┼────────────────────────────►
   Dễ drift ở bài dài           │             Ổn định bài dài 1-2h
                                │
         ● F5-TTS-VN            │
           (Ấm & rất "đời"      │
            ở câu ngắn, 4-5GB)  │
                                ▼
                  Thuần Việt biểu cảm (Micro-inflection)
```

- **Chọn `F5-TTS-VN` khi:** Bạn cần đọc **truyện ngắn, blog tâm sự, văn học thuần Việt** với độ dài trung bình, ưu tiên sắc thái hơi thở tự nhiên của giọng người thật và máy có GPU ≥ 6–8 GB VRAM (hoặc Mac M1 chạy `f5-tts-mlx`).
- **Chọn `ViZipvoice` khi:** Bạn cần một mô hình **Flow Matching siêu gọn (~123M)** để thử nghiệm nghiên cứu zero-shot cloning tốc độ cao hoặc nhúng edge device, với lượng từ tiếng Anh không quá dày đặc.
- **Chọn `VieNeu-TTS-v3-Turbo` khi:** Bài toán là **tài liệu công nghệ dài 30–145 phút trộn 30–50% thuật ngữ tiếng Anh** (`Kubernetes`, `Backpressure`, `Circuit Breaker`, `O(n log n)`) và cần chạy mượt trên cả **GTX 1650 4GB VRAM** lẫn **Mac M1**, đạt chất lượng âm thanh **48 kHz** nghe bền bỉ không mệt tai.

> [!TIP]
> **Kinh nghiệm thực chiến trước khi chạy batch 80 bài:** Luôn chạy một **Spike đối chứng A/B (10–15 câu mẫu)** lấy từ chính bài viết khó nhất (nhiều ký hiệu toán học & thuật ngữ Anh) trên cả `VieNeu-TTS-v3-Turbo` và `ViZipvoice` (hoặc `F5-TTS-VN` với chunk < 135 ký tự) để tự nghe thẩm định bằng tai trước khi generate toàn bộ kho.

---

## 4. 🧠 Kỹ Thuật Tiền Xử Lý Song Ngữ & "Chống Buồn Ngủ" Cho Bài Dài

Chất lượng bài nghe dài 30 phút không chỉ nằm ở model TTS mà phụ thuộc **50% vào khâu tiền xử lý văn bản, điều phối ngữ điệu và ghép âm thanh**.

### 4.1 Giải quyết bài toán Song ngữ Anh–Việt (Code-Switching)

Trong câu *"Hệ thống dùng **Kubernetes** để kiểm soát **Backpressure**, ghi **log** và giữ **Throughput** ổn định"*, tiếng Việt là ngôn ngữ đơn âm tiết có **6 thanh điệu**, còn tiếng Anh là ngôn ngữ trọng âm có **cụm phụ âm cuối** (`/ks/`, `/st/`, `/θ/`). Các nghiên cứu SOTA chỉ ra 3 cơ chế cốt lõi để tránh lỗi *"accent leakage"* (nói tiếng Anh theo dấu thanh tiếng Việt):

1. **Dual-Stage Text Normalization theo mẫu `PolyNorm` ([`arXiv:2511.03080`](https://arxiv.org/abs/2511.03080)) + Guardrail:**
   - Dùng một **Local LLM nhỏ** (như `qwen2.5:3b` hoặc `qwen3:4b` Q4_K_M trên **Ollama** — chỉ chiếm ~2.2–2.7 GB VRAM, chạy trước rồi `keep_alive: 0` để nhả sạch VRAM cho TTS) để:
     * Phân biệt từ đồng hình Anh–Việt theo ngữ cảnh (`log` trong *"ghi log"* → `<en>log</en>`, *"hàm log(n)"* → *"lô-ga-rít cơ số..."*; tương tự với `pin`, `ram`, `go`, `in`, `load`).
     * Chuyển đổi ký hiệu/viết tắt IT thành dạng đọc tự nhiên: `K8s` → `<en>Kubernetes</en>`, `>= 99.9%` → *"lớn hơn hoặc bằng chín mươi chín phẩy chín phần trăm"*, `O(n log n)` → văn nói tự nhiên.
     * Bọc thẻ tường minh **`<en>...</en>`** quanh từ/cụm tiếng Anh để `sea-g2p` (hoặc Dual-G2P `misaki` + `viphoneme` theo kiến trúc [`XPhoneBERT`](https://arxiv.org/abs/2305.19709)) phát âm chuẩn âm tiết tiếng Anh ngay trong câu tiếng Việt.
   - **Guardrail bắt buộc:** Chạy kiểm tra đối chiếu (`difflib` + kiểm tra toàn vẹn con số) để đảm bảo Local LLM **không tự ý bịa thêm chữ hoặc làm rơi số liệu kỹ thuật**; nếu vi phạm thì fallback về regex normalizer cho đoạn đó.
2. **Master Reference Prompt Song Ngữ ([`LP-TTS-Bench`, `arXiv:2610.19774`](https://arxiv.org/abs/2610.19774)):**
   - Khi clone giọng, đoạn audio mẫu (`15–30 giây`) **bắt buộc phải chứa cả giọng đọc tiếng Việt lẫn vài từ tiếng Anh chuẩn của cùng một người nói**. Nếu nạp audio mẫu thuần Việt, model zero-shot sẽ cố suy đoán âm vị tiếng Anh bằng đặc trưng dây thanh tiếng Việt → làm giọng bị méo khi chuyển sang từ tiếng Anh.

### 4.2 Bốn kỹ thuật "Thổi Hồn" Chống Giọng Là Là Gây Buồn Ngủ

Tài liệu kỹ thuật khô khan nghe rất dễ buồn ngủ nếu TTS đọc theo kiểu "phát thanh viên đọc đều từ đầu đến cuối". Để giọng đọc thu hút như một giảng viên hoặc podcast công nghệ:

```text
[1] Local LLM "Prosody Director" (Ollama 3B-4B Q4 -> UNLOAD VRAM)
     ├── Bọc <en>...</en> & chuẩn hóa toán/viết tắt (kèm Numeric Guardrail)
     ├── Chuyển bảng/bullet khô khan -> câu dẫn văn nói tự nhiên
     └── Chèn cấu trúc ngắt nhịp mệnh đề (15-25 từ) & tín hiệu chuyển mục
          │
          ▼
[2] VieNeu-TTS v3-Turbo (GTX 1650 CUDA ~1.1GB VRAM)
     ├── Master Prompt: giọng Podcast/Giảng viên năng lượng cao (không dùng giọng đọc tin phẳng)
     ├── Structural Conditioning:
     │     • Heading H2/H3: đọc chậm nhẹ (-6%), nhấn rõ đầu mục + nghỉ 750ms
     │     • Callout ([!WARNING], [!TIP]): thêm câu dẫn ("Lưu ý quan trọng:")
     └── LACI Sanity Check: kiểm tra tỉ lệ thời lượng/âm tiết -> retry tối đa 2x nếu nuốt chữ
          │
          ▼
[3] PauseSpeech & Room-Tone Stitching (Audio DSP)
     ├── Giữ nguyên breath tail tự nhiên (~150-200ms), KHÔNG cắt VAD sát 0ms
     ├── Khoảng nghỉ dùng Room-Tone (-60 dBFS) thay vì digital zero (tránh "cúp micro")
     │     • Nghỉ mệnh đề: 180-250ms | Cuối câu: 350-450ms | Chuyển Heading: 750ms
     └── Crossfade raised-cosine 20ms + Chuẩn hóa âm lượng -16 LUFS
```

1. **Structural Conditioning & Tùy chọn 2 Giọng Luân Phiên:** Ngoài việc hạ nhẹ tốc độ ở tiêu đề và thêm câu dẫn chuyển ý (*"Bây giờ hãy đi sâu vào..."*), có thể dùng **2 giọng của `VieNeu-TTS`** trong cùng một bài (ví dụ: Giọng Nam trầm đọc *Heading & Tóm tắt mục* — Giọng Nữ truyền cảm đọc *Phân tích chi tiết*) để tạo nhịp đổi tai tự nhiên mỗi 3–5 phút.
2. **Kiểm soát nhịp thở (`PauseSpeech`, [`arXiv:2306.07489`](https://arxiv.org/abs/2306.07489)) & Room-Tone `-60 dBFS`:** Tuyệt đối không dùng thuật toán cắt khoảng lặng (VAD trim) sát về `0 ms` vì sẽ làm mất hơi thở cuối câu, khiến câu văn bị "tụt" và máy móc. Giữa các câu dùng **room-tone `-60 dBFS`** thay cho giá trị `0.0` tuyệt đối để âm thanh liền mạch như phòng thu.
3. **Giữ mạch ngữ điệu & chống lặp/tụt tông trên bài dài ([`MagpieTTS-LF`](https://arxiv.org/abs/2606.18485), [`LACI`](https://arxiv.org/abs/2609.16989), [`CAM`](https://arxiv.org/abs/2508.14713)):** Luôn ghim cố định 1 Master Prompt để timbre không trôi sau 30 phút; chạy kiểm tra độ dài thực tế so với ước lượng âm tiết (`LACI-style sanity check`) cho từng chunk để tự động chia nhỏ và sinh lại ngay những câu bị nuốt chữ hoặc kéo dài bất thường.
4. **Forced Alignment chuẩn song ngữ để Highlight DOM:** Không dùng `WhisperX` thuần đơn ngữ (vì wav2vec2 tiếng Việt sẽ trượt nhịp ở các cụm tiếng Anh). Dùng **[`Qwen3-ForcedAligner-0.6B`](https://arxiv.org/abs/2601.21337)** (NAR LLM hỗ trợ mixed-script) hoặc **[`MMS-FA`](https://arxiv.org/abs/2305.13516)** (1,100 ngôn ngữ trong 1 CTC model) chạy ở pha riêng sau khi unload TTS, sau đó chiếu ngược về `displayText` gốc trên DOM VitePress.

---

## 5. ✂️ Chia Phần ≤ 30 Phút & Bài Toán Dung Lượng Lưu Trữ Git / CDN

Qua đo đạc trực tiếp trên toàn bộ **80 bài Markdown** trong `research_docs` (loại bỏ fenced code blocks và URL trần):
- **Tổng lượng từ prose:** **228,667 từ** (tốc độ đọc tự nhiên ~155 từ/phút → **~24.59 giờ audio**).
- **Bài dài nhất:** `papers/06_cluster_aware_anomaly.md` (**22,412 từ ≈ 144.6 phút**).
- **Độ dài trung vị:** **1,498 từ/bài** (~10 phút nghe).

### 5.1 Quy tắc tách Part ≤ 30 phút theo ranh giới Heading `H2`

Thay vì ép một bài nghiên cứu 2.4 giờ thành một file audio khổng lồ:
- **70 / 80 bài** có thời lượng **≤ 30 phút** → giữ nguyên **1 file `.opus` / bài**.
- **10 / 80 bài** dài **> 30 phút** (từ 30.6 phút đến 144.6 phút) → tự động nhóm các mục **Heading `H2`** liên tiếp sao cho mỗi phần không vượt quá **30 phút**, tạo thành **101 Audio Parts** trên toàn bộ 80 bài!
  - Ví dụ: bài dài nhất 144.6 phút sẽ tách thành **5 Parts** (~28–30 phút/Part), người nghe có thể chọn nghe dần theo chương trên thanh player hoặc để player tự động chuyển tiếp khi hết phần.
  - Lợi ích kỹ thuật: mỗi Part tối đa 30 phút nén Opus 24 kbps chỉ nặng **~5.2 MB**, tránh rủi ro tụt chất lượng khi xử lý file khổng lồ và giúp quản lý dung lượng Git cực kỳ linh hoạt.

### 5.2 So sánh Codec & Dung lượng thực tế toàn kho (24.59 giờ)

| Codec & Bitrate (Mono Speech) | 1 Part dài 30 phút | Bài dài nhất (145 phút) | Nhóm `guides/` (31 bài, 8.71h) | Toàn kho 80 bài (24.59h) | Khả năng lưu GitHub Pages (< 1 GB) |
|---|---:|---:|---:|---:|---|
| **Opus @ 16 kbps VBR** | ~3.5 MB | 16.55 MB | ~60 MB | **168.8 MB** | ✅ Rất nhẹ, gọn trong Git |
| **Opus @ 24 kbps VBR** *(Khuyến nghị)* | **~5.2 MB** | **24.82 MB** | **89.7 MB** | **253.2 MB** | ✅ Tối ưu: `guides/` ~90 MB, cả 80 bài ~253 MB |
| **Opus @ 32 kbps VBR** *(Fullband Speech)* | ~6.9 MB | 33.09 MB | 119.6 MB | **337.7 MB** | ✅ Rất trong trẻo, vẫn an toàn dưới 1 GB |
| **AAC @ 48 kbps** (HLS / M4A) | ~10.3 MB | 49.64 MB | 179.4 MB | 506.5 MB | ⚠️ Nặng gấp ~2× Opus; nên đẩy CDN nếu dùng HLS |
| **MP3 @ 128 kbps** | ~27.5 MB | **132.38 MB** | 478.4 MB | **1,350.7 MB** | ❌ Vượt trần **100 MB/file** GitHub & **1 GB** Pages |

> [!WARNING]
> **Bẫy hạ tầng khi lưu trữ ngoài (External CDN):**
> Tuyệt đối **không** lưu file audio trên **GitHub Releases** để trình duyệt dùng `fetch()` giải mã bằng Wasm! URL của GitHub Releases trả về `302 Redirect` sang S3 (`objects.githubusercontent.com`) **không kèm CORS headers**, khiến `fetch()` kèm header `Range` bị trình duyệt chặn ngay lập tức. Thay vào đó, chỉ dùng **GitHub Pages static** (`Accept-Ranges: bytes`, giữ tổng dung lượng hợp lý) hoặc **Cloudflare R2** (egress `$0`, cấu hình CORS policy cho phép `Range` và expose `Content-Range`, `Accept-Ranges`).

---

## 6. 🌐 Client WebAssembly Streaming, Ghép Âm 0ms Gap & Bẫy Trình Duyệt

### 6.1 Tại sao dùng Wasm `ogg-opus-decoder` thay vì `<audio>` thuần hay `ffmpeg.wasm`?

| Tiêu chí | `<audio src="...opus">` thuần | `ffmpeg.wasm` | ✅ `ogg-opus-decoder` ([`eshaz/wasm-audio-decoders`](https://github.com/eshaz/wasm-audio-decoders)) |
|---|---|---|---|
| **Kích thước tải về** | 0 KB | ~24–31 MB uncompressed (quá nặng, dễ OOM mobile) | **~114.9 KiB** minified inline Wasm (chỉ lazy-load khi bấm Play) |
| **Safari iOS 16 – 18.3** | ❌ **Lỗi `EncodingError`** (Safari trước bản **18.4** [03/2025] không hỗ trợ Ogg Opus native) | ⚠️ Nặng RAM | ✅ **100% đồng nhất** trên Chrome, Firefox, Edge, Safari 16–18+ |
| **`SharedArrayBuffer`** | Không cần | Bản `-mt` bắt buộc cần (lỗi trên GitHub Pages vì thiếu COOP/COEP) | ✅ **Không cần** (chạy Worker thuần + `Transferable ArrayBuffer`) |
| **Tốc độ giải mã** | Native | Chậm khởi tạo | **~50–200× realtime** |

### 6.2 Ba nguyên tắc để ghép nối âm thanh mượt mà không một tiếng "click"

1. **Encode 1 luồng Opus liên tục trước, đánh chỉ mục Ogg Page sau:**
   - Không bao giờ cắt wav thành từng file nhỏ rồi nén `.opus` riêng lẻ, vì mỗi file Opus độc lập đều chèn `Pre-skip` priming (~312 samples) và lệch pha MDCT ở ranh giới → gây tiếng *click/pop* khi nối.
   - Đúng chuẩn: Nén cả Part (≤ 30 phút) thành **1 file `.opus` duy nhất**, rồi quét marker `OggS` để tạo file `<part>.seek.json` đánh dấu byte range mỗi ~25 giây (~75 KB/segment).
2. **Duy trì 1 instance `OggOpusDecoder` liên tục trong Web Worker + Bơm `headerBase64` khi Seek:**
   - Khi nghe tuần tự từ Segment `k` sang `k+1`, đẩy byte của Segment `k+1` vào **cùng một decoder instance** đang chạy để `libopus` tự overlap-add mượt mà (`0ms gap`).
   - Khi người dùng kéo thanh tua (Seek O(1) qua HTTP `Range: bytes=start-end`), reset decoder và **bơm sẵn 2 packet đầu (`OpusHead` + `OpusTags` lưu sẵn trong `headerBase64`)** rồi mới nạp byte range tại vị trí đích.
3. **Sliding Window RAM & Pitch-Preserving DSP (`@soundtouchjs/audio-worklet`):**
   - Một giờ audio PCM Float32 @ 48 kHz tốn tới ~691 MB RAM (`2.4h` > 1.6 GB!). Vì vậy trình duyệt chỉ giải mã theo cửa sổ trượt tối đa **2–3 segments PCM (~15–20 MB RAM)** và giải phóng ngay segment đã phát xong; phần nén giữ trong IndexedDB (cap 150 MB LRU, có kiểm tra `navigator.storage.estimate()`).
   - Dùng chuỗi `RingBufferWorkletNode -> SoundTouchWorkletNode` ([`cutterbl/SoundTouchJS`](https://github.com/cutterbl/SoundTouchJS), license **MPL-2.0**, thuật toán WSOLA) để tua tốc độ `0.5x–2.0x` mà **không bị méo cao độ giọng (chipmunk effect)** — khắc phục hạn chế của `AudioBufferSourceNode` vốn không có `preservesPitch`.
   - **Xử lý đặc thù iOS Safari:** Tự kiểm tra `audioCtx.sampleRate` (vì iOS/Bluetooth hay ép `44.1 kHz` thay vì `48 kHz`, cần resample trong Worker để tránh chậm/trầm tiếng 8.8%), bắt sự kiện `state === 'interrupted'` và cung cấp tùy chọn fallback sang thẻ `<audio src="...opus">` native trên **Safari 18.4+** kèm `Media Session API` khi người dùng tắt màn hình nghe nền.

---

## 7. 🧭 Bảng Tóm Tắt Quyết Định Nhanh (Cheat Sheet)

| Bài toán / Câu hỏi | Lựa chọn chuẩn hóa | Ghi chú triển khai |
|---|---|---|
| **TTS Generator chính** | `VieNeu-TTS-v3-Turbo` (Apache 2.0, 48 kHz, `sea-g2p`) | Ubuntu GTX 1650 dùng **CUDA** (~1.1 GB VRAM); Mac M1 dùng **ONNX `fp32` / MPS**; **cấm `int8`** trên CPU không có VNNI (`i7-9750H`, `M1`) |
| **Nhận diện Anh–Việt & Chống buồn ngủ** | Local LLM `Ollama` (`qwen2.5:3b` / `qwen3:4b` Q4) + Guardrail | Chạy tuần tự trước TTS rồi unload VRAM (`keep_alive: 0`); bọc `<en>...</en>`, thêm câu dẫn mục & nhịp `PauseSpeech` |
| **Đối chứng A/B (nếu cần)** | `ViZipvoice` (~123M) & `F5-TTS-VN` (`f5-tts-mlx` trên M1) | Nhớ luôn truyền `ref_text` cho `F5-TTS` để tránh Whisper OOM trên card 4 GB |
| **Tách bài dài & Lưu trữ** | Tách ≤ 30 phút/Part theo `H2` (101 parts / 80 bài) + Ogg Opus 24 kbps | Lưu trực tiếp Git (`guides/` ~90 MB, tổng ~253 MB) và chuyển Cloudflare R2 qua manifest `baseUrl` |
| **Client Wasm & Highlight** | `ogg-opus-decoder` (115 KiB) + `AudioWorklet` + `SoundTouchJS` + `Qwen3-FA` / `MMS-FA` | Không cần `SharedArrayBuffer`, chạy mọi trình duyệt kể cả Safari 16–18+ |

---

## 8. 📚 Nguồn Tham Khảo Đã Kiểm Chứng

### Open Source Repositories & Tools
- **VieNeu-TTS** & **sea-g2p**: https://github.com/pnnbao97/VieNeu-TTS | https://github.com/pnnbao97/sea-g2p | https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo
- **F5-TTS-Vietnamese**, **viF5TTS** & **f5-tts-mlx**: https://github.com/nguyenthienhy/F5-TTS-Vietnamese | https://github.com/EraX-AI/viF5TTS | https://github.com/lucasnewman/f5-tts-mlx
- **ViZipvoice** & **ZipVoice**: https://github.com/iamdinhthuan/ViZipvoice | https://github.com/k2-fsa/ZipVoice
- **Kokoro-Vietnamese** & **Viterbox**: https://github.com/iamdinhthuan/Kokoro-Vietnamese | https://github.com/iamdinhthuan/viterbox-tts | https://huggingface.co/dolly-vn/viterbox
- **Apple Silicon MLX Audio**: https://github.com/Neywa-Labs/mlx-audio
- **WebAssembly Audio Decoding & DSP**: https://github.com/eshaz/wasm-audio-decoders (`ogg-opus-decoder`) | https://github.com/cutterbl/SoundTouchJS (`@soundtouchjs/audio-worklet`) | https://github.com/video-dev/hls.js

### Academic Papers (2023–2026)
- *Zero-Shot Text-to-Speech for Vietnamese (PhoAudiobook)* — ACL 2025: https://arxiv.org/abs/2506.01322
- *F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching* — ACL 2025: https://arxiv.org/abs/2410.06885
- *ZipVoice: Fast and High-Quality Zero-Shot TTS with Flow Matching* — 2025: https://arxiv.org/abs/2506.13053
- *NeuCodec: FSQ Neural Audio Compression at Low Bit-rates* — 2025: https://arxiv.org/abs/2509.09550
- *Improving Multilingual TTS with Mixture-of-Language-Experts and Accent Disentanglement* — Interspeech 2024: https://www.isca-archive.org/interspeech_2024/wu24f_interspeech.html
- *Phrase-Localized Language-Contrastive Guidance (`LCG`)* — EMNLP 2026: https://arxiv.org/abs/2609.01016
- *PolyNorm: Few-Shot LLM-Based Text Normalization for TTS* — 2025: https://arxiv.org/abs/2511.03080
- *MagpieTTS-LF: Inference-Time Long-Form Speech Generation* — 2026: https://arxiv.org/abs/2606.18485
- *Taming Long-form Text-to-Speech (`LACI`)* — 2026: https://arxiv.org/abs/2609.16989
- *Long-Context Speech Synthesis with Context-Aware Memory (`CAM`)* — 2025: https://arxiv.org/abs/2508.14713
- *PauseSpeech: Pause-based Prosody Modeling* — 2023: https://arxiv.org/abs/2306.07489
- *Long-Prompt Zero-Shot TTS (`LP-TTS-Bench`)* — 2026: https://arxiv.org/abs/2610.19774
- *Qwen3-ASR (`Qwen3-ForcedAligner-0.6B`)* & *MMS-FA* — 2026 / 2023: https://arxiv.org/abs/2601.21337 | https://arxiv.org/abs/2305.13516
- *XPhoneBERT* — Interspeech 2023: https://arxiv.org/abs/2305.19709

### WebKit, MDN & Hosting Docs
- Safari 17.1 (`ManagedMediaSource`) & Safari 18.4 (`Ogg Opus`): https://webkit.org/blog/14735/webkit-features-in-safari-17-1/ | https://webkit.org/blog/16574/webkit-features-in-safari-18-4/ | https://developer.mozilla.org/en-US/docs/Web/API/ManagedMediaSource
- GitHub Pages Limits & Cloudflare R2 CORS: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits | https://developers.cloudflare.com/r2/buckets/cors/
