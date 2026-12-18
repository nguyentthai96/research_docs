---
type: business_analysis
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
status: phase_5_complete
---

# Tài liệu phân tích nghiệp vụ: Bilingual Vietnamese–English TTS Pre-Generation & Wasm Streaming Player

> Phân tích nghiệp vụ chi tiết cho hệ thống sinh giọng đọc song ngữ Việt–Anh trên máy cá nhân (Mac M1 / PC GPU) và phát audio streaming mượt mà bằng WebAssembly trên trang tài liệu tĩnh `../research_docs`.

---

## 1. Tổng quan (Overview)

### 1.1 Bối cảnh nghiệp vụ (Business Context)

Kho tài liệu `../research_docs` gồm 80 bài viết chuyên sâu về kiến trúc phần mềm và AI (~228,667 từ văn bản prose, bài dài nhất tới ~2.4 giờ nghe) được viết bằng tiếng Việt nhưng chứa mật độ thuật ngữ tiếng Anh chuyên ngành rất cao (30–50%). Độc giả thường có nhu cầu **nghe bài viết như podcast/audiobook** khi đang di chuyển hoặc làm việc khác mà không phải đọc từng chữ trên màn hình.

Hệ thống TTS cũ phụ thuộc vào proxy `edge-tts` thời gian thực và từ điển phiên âm bồi 390 từ, gây 3 nỗi đau trực tiếp: (1) trang GitHub Pages tĩnh không nghe được nếu thiếu server proxy; (2) phát âm tiếng Anh bị "bồi" hoặc sai với từ mới; (3) phát rời rạc từng đoạn DOM gây ngắt quãng, khựng giữa các câu và không giữ giọng nhất quán trên bài dài hàng giờ.

### 1.2 Mục tiêu (Objectives)

| # | Mục tiêu | KPI đo lường | Độ ưu tiên |
|---|---------|-------------|-----------|
| O-01 | Chất lượng giọng đọc tự nhiên, có nhấn nhá và phát âm Anh–Việt chuẩn trên bài dài 1–2.5 giờ | Tỉ lệ phát âm đúng thuật ngữ IT ≥ 95%; 0 điểm vỡ tông/lặp từ qua sanity check | High |
| O-02 | Độc giả nghe được ngay trên GitHub Pages tĩnh không cần backend proxy | 100% bài đã pre-gen phát được trên static site mà không cần `edge-tts-proxy` | High |
| O-03 | Streaming mượt mà không giật, thời gian bắt đầu phát tức thì & RAM ổn định | Time-to-First-Audio (TTFA) < 600 ms trên mạng 4G; 0 click/gap giữa chunk; RAM client < 60 MB cho bài 2.5h | High |
| O-04 | Đóng gói gọn nhẹ, sẵn sàng lưu Git (~100 MB cho tập ưu tiên / ~253 MB toàn kho @24kbps) hoặc chuyển R2 | Bài dài nhất < 35 MB (< 100 MB giới hạn file GitHub); đổi Git ↔ R2 chỉ bằng 1 biến config | High |
| O-05 | Đồng bộ highlight văn bản theo giọng đọc để theo dõi trực quan | Độ lệch highlight cấp câu ≤ ±300 ms | Medium |

### 1.3 Phạm vi (Scope)

| In Scope | Out of Scope |
|----------|-------------|
| CLI Pre-generation chạy local trên macOS M1+ (16–24GB RAM) & PC NVIDIA GPU/CPU | Render file video MP4/WebM có hình ảnh/avatar |
| Dual-stage Text Normalization + `<en>` tagging + `VieNeu-TTS-v3-Turbo` + Forced Alignment | Huấn luyện (fine-tune) model TTS mới từ đầu bằng dữ liệu thu âm mới |
| Đóng gói `.opus` liên tục + `seek-index.json` + `timestamps.json` + `audio-manifest.json` | Quản lý tài khoản, phân quyền, thanh toán (tài liệu công khai) |
| Wasm Streaming Player (`ogg-opus-decoder` Worker + `AudioWorklet` + `@soundtouchjs/audio-worklet` + IndexedDB LRU) tích hợp vào `TTSPlayer.vue` | Chạy TTS neural inference 100% trên trình duyệt cho mọi bài mới |

### 1.4 Stakeholders & Actors

| Actor | Loại | Mô tả | Tương tác chính |
|-------|------|--------|----------------|
| **Content Author / Maintainer** | Primary | Tác giả/người quản trị repo `../research_docs`, sở hữu Mac M1 hoặc PC GPU | Chạy CLI pre-gen audio cho bài mới/sửa đổi, nghe kiểm tra, commit lên Git hoặc sync lên Cloudflare R2 |
| **Reader (Độc giả)** | Primary | Lập trình viên/kỹ sư đọc và nghe bài viết trên trình duyệt Desktop & Mobile | Nhấn Play/Pause, chọn tốc độ 0.5x–2.0x, tua (seek) theo thanh tiến trình hoặc click đoạn văn để nhảy tới đọc tại chỗ |
| **Local Inference Runtime** | System | `VieNeu-TTS` (`sea-g2p` + ONNX/CUDA), LLM TN (`PolyNorm`), `Qwen3-ForcedAligner` / `MMS-FA`, `ffmpeg/libopus` | Xử lý NLP, sinh audio 48 kHz, chuẩn hóa `-16 LUFS`, nén Opus & xuất index/timestamps |
| **Static Storage / CDN** | External System | GitHub Pages (`Accept-Ranges: bytes`) hoặc Cloudflare R2 (custom CORS) | Phục vụ file `audio-manifest.json`, `.opus` qua HTTP `Range`, `seek-index.json` & `timestamps.json` |

---

## 2. Use Case Diagram (tổng quan)

```mermaid
graph LR
    Author["👤 Content Author<br/>(Mac M1 / PC GPU)"] --> UC1["UC-001: Pre-generate & Đóng gói<br/>Audio Song ngữ Bài dài"]
    Author --> UC4["UC-004: Cấu hình Storage Hybrid<br/>(Git Static ↔ Cloudflare R2)"]

    Reader["👤 Reader<br/>(Browser Desktop/Mobile)"] --> UC2["UC-002: Nghe Audio Streaming<br/>Wasm & Lazy Split Prefetch"]
    Reader --> UC3["UC-003: Seek O(1), Đổi Tốc độ<br/>& Sync Highlight DOM"]

    UC1 -.->|"include"| UC1A["Chuẩn hóa TN & Tag &lt;en&gt;"]
    UC1 -.->|"include"| UC1B["Forced Alignment & Seek Index"]
    UC2 -.->|"include"| UC2A["Nạp Chunk từ IndexedDB / Range"]
    UC2 -.->|"extend"| UC3

    Storage[("🌐 GitHub Pages / R2 CDN")] --- UC2
    Storage --- UC4
```

---

## 3. Danh sách Use Case (Use Case Index)

| UC-ID | Tên Use Case | Actor | Nhóm chức năng | Độ ưu tiên | Trạng thái |
|-------|-------------|-------|----------------|-----------|-----------|
| UC-001 | Sinh và Đóng gói Audio Song ngữ Bài viết dài trên Local | Content Author | Offline Pre-gen CLI | High | Draft |
| UC-002 | Phát Audio Streaming Mượt mà qua Wasm & Lazy Range Prefetch | Reader | Client Wasm Player | High | Draft |
| UC-003 | Tua Tức thì (Seek O(1)), Đổi Tốc độ & Sync Highlight Văn bản | Reader | Client Player UX | High | Draft |
| UC-004 | Đồng bộ & Chuyển đổi Hybrid Storage (Git Static ↔ Cloudflare R2) | Content Author | Storage & Deploy | Medium | Draft |

---

## 4. Đặc tả Use Case chi tiết

### UC-001: Sinh và Đóng gói Audio Song ngữ Bài viết dài trên Local

#### 4.1 Thông tin chung

| Mục | Nội dung |
|-----|----------|
| **Mã** | UC-001 |
| **Tên** | Sinh và đóng gói audio song ngữ Việt–Anh trên máy local |
| **Mô tả ngữ nghĩa** | Tạo sẵn bản thu âm chất lượng phòng thu (giàu nhấn nhá, đọc chuẩn từ tiếng Anh xen kẽ câu tiếng Việt, không ngắt quãng trên bài 1–2.5 giờ) kèm bảng chỉ mục byte (`seek-index.json`) và mốc thời gian chữ (`timestamps.json`), giúp site tĩnh phát ngay lập tức với chi phí hạ tầng $0. |
| **Actor** | Content Author (chạy CLI trên Mac M1 16–24GB hoặc PC NVIDIA GPU) |
| **Trigger** | Author thêm/sửa bài viết `.md` trong `../research_docs` và chạy lệnh CLI `pnpm tts:generate` (`tools/tts-pipeline`) |
| **Độ ưu tiên** | High |
| **Tần suất** | Theo đợt cập nhật tài liệu (batch hoặc incremental theo hash bài viết) |
| **Nhóm chức năng** | Offline Pre-generation Pipeline |

#### 4.2 Điều kiện

| Loại | Mô tả |
|------|--------|
| **Pre-conditions** | Máy cài sẵn Python runtime + `VieNeu-TTS-v3-Turbo` (ONNX `fp32`/MPS trên Mac M1; PyTorch CUDA trên PC GPU; `int8` chỉ dùng cho x86 CPU có AVX-512/AVX-VNNI), `ffmpeg`/`opusenc`, model aligner (`Qwen3-ForcedAligner-0.6B` hoặc `MMS-FA`), và file audio mẫu giọng song ngữ chuẩn (`master_prompt.wav` 15–30s + transcript). |
| **Post-conditions (Success)** | Thư mục output chứa: `<slug>.opus` (24–32 kbps continuous stream), `<slug>.seek.json`, `<slug>.timestamps.json`, và cập nhật `audio-manifest.json` với `contentHash` mới. |
| **Post-conditions (Failure)** | Không ghi đè file output cũ; log chi tiết chunk/câu gây lỗi vào file trạng thái để chạy resume không phải làm lại từ đầu. |
| **Invariants** | Tổng nội dung phát âm không được bỏ sót câu prose hoặc thêm văn bản ngoài nội dung bài viết gốc; mỗi chunk đều gắn `blockId` khớp với DOM extractor. |

#### 4.3 Luồng chính (Basic Flow)

| Step | Actor Action | System Response | Data | Ghi chú |
|------|-------------|----------------|------|---------|
| 1 | Author chạy `pnpm tts:generate --target guides/system-scaling.md --voice hoaimy-bilingual --bitrate 24k` | CLI kiểm tra `sha256` nội dung bài với `audio-manifest.json`; xác định bài cần sinh mới | `articleSlug`, `sha256` | Incremental skip nếu không đổi |
| 2 | — | Parser tách Markdown bỏ code block, Mermaid, URL trần; tạo danh sách `DisplayBlock[]` giữ `blockId` & `charOffset` | `DisplayBlock[]` | Khớp cấu trúc DOM `.vp-doc` |
| 3 | — | Dual-Stage Normalizer chạy quy tắc + LLM chuẩn hóa số/đơn vị/ký hiệu (`K8s`, `>= 99.9%`, `O(n log n)`) và bọc `<en>...</en>` quanh thuật ngữ tiếng Anh | `NormalizedSpan[]` | Kiểm định edit-safety không bịa chữ |
| 4 | — | Clause Chunker gom câu tôn trọng biên mệnh đề (≤ 220 ký tự, không cắt giữa `<en>...</en>`), chèn thẻ khoảng nghỉ ngữ nghĩa (comma 200ms, sentence 400ms, heading 750ms) | `SynthesisChunk[]` | Duy trì độ ổn định prosody |
| 5 | — | `VieNeu-TTS-v3-Turbo` (dùng cùng `master_prompt.wav` cố định) tổng hợp từng chunk kèm sanity check tỷ lệ thời lượng/âm tiết; nối bằng `-60 dBFS` room-tone + raised-cosine fade + `-16 LUFS` | `master_48khz.wav` | Lặp lại tối đa 2 lần nếu chunk lỗi |
| 6 | — | Forced Aligner (`Qwen3-FA` / `MMS-FA`) đối chiếu audio tổng hợp với `NormalizedSpan[]` để xuất `[t_start, t_end]` cho từng câu và từ hiển thị | `<slug>.timestamps.json` | Không bị trôi thời gian tích lũy |
| 7 | — | Encoder nén 1 luồng liên tục thành `<slug>.opus` (VBR 24–32 kbps), parse cấu trúc Ogg Pages để tạo danh sách byte ranges (~20–30s/segment) | `<slug>.opus`, `<slug>.seek.json` | Tránh encoder delay tại điểm nối |
| 8 | Author kiểm tra báo cáo tổng hợp CLI | CLI ghi cập nhật `audio-manifest.json` và hiển thị dung lượng (MB), thời lượng (phút) và cảnh báo (nếu có) | `audio-manifest.json` | Sẵn sàng commit hoặc upload R2 |

#### 4.4 Luồng thay thế (Alternative Flows)

##### AF-001: Chạy chế độ nhẹ trên máy CPU yếu (chỉ dùng cho bản nháp / bài thuần Việt)
- **Trigger**: Tại Step 1 khi truyền `--backend onnx-nano` (trên máy thiếu GPU hoặc cần tốc độ preview nhanh).
- **Steps**:
  1. Pipeline chọn `VieNeu-TTS-v3-Nano` (48M) và `MMS-FA` thay cho `Qwen3-FA-0.6B`. *(Lưu ý: `v3-Nano` giảm chất lượng phát âm tiếng Anh / En-Vi, không khuyến nghị cho bản phát hành song ngữ chính thức; trên Mac M1 vẫn ưu tiên `v3-Turbo` `fp32`/MPS).*
  2. Giảm batch size xuống 1 để giữ RAM < 4 GB.
- **Rejoin**: Tiếp tục bình thường tại Step 6.

##### AF-002: Resume tiến trình bị gián đoạn giữa bài viết dài 2.5 giờ
- **Trigger**: Tại Step 5 khi phát hiện thư mục `.tts-cache/<slug>/<sha256>/` đã lưu sẵn một phần các chunk `.wav` hợp lệ.
- **Steps**:
  1. CLI đọc checkpoint các chunk đã vượt qua sanity check.
  2. Chỉ chạy TTS cho các chunk còn thiếu rồi tiếp tục bước ghép & align.
- **Rejoin**: Tiếp tục tại Step 6.

#### 4.5 Luồng ngoại lệ (Exception Flows)

##### EF-001: Chunk TTS bị ảo giác (nuốt chữ / lặp từ / im lặng kéo dài)
- **Trigger**: Tại Step 5 khi duration thực tế lệch > ±45% so với ước lượng âm tiết hoặc ASR spot-check phát hiện từ bị thiếu.
- **Error**: `ERR_TTS_SANITY_CHECK_FAILED`
- **Handling**:
  1. Tự động tách nhỏ chunk đó tại dấu phẩy gần nhất hoặc điều chỉnh nhẹ `temperature` và retry tối đa 2 lần.
  2. Nếu vẫn lỗi, đánh dấu `warning` trong báo cáo CLI kèm `chunkIndex` để Author kiểm tra lại text input.
- **Post-condition**: Không im lặng bỏ qua lỗi; log vào `generation_report.json`.

##### EF-002: LLM Normalizer làm thay đổi nghĩa hoặc mất số liệu kỹ thuật
- **Trigger**: Tại Step 3 khi bộ kiểm tra bảo toàn số & từ khóa phát hiện con số trong văn bản gốc biến mất sau bước LLM TN.
- **Error**: `ERR_TN_GUARDRAIL_VIOLATION`
- **Handling**:
  1. Hủy kết quả LLM cho đoạn đó.
  2. Fallback sang Deterministic Regex Normalizer + Dictionary `<en>` tagging cho đoạn bị lỗi.
- **Post-condition**: Đảm bảo 100% tính trung thực nội dung kỹ thuật.

#### 4.6 Quy tắc nghiệp vụ (Business Rules)

| BR-ID | Quy tắc | Mô tả chi tiết | Validation |
|-------|---------|----------------|-----------|
| BR-001 | Bảo toàn nguyên vẹn thuật ngữ `<en>` | Không bao giờ tách đôi cụm từ nằm trong thẻ `<en>...</en>` khi chia chunk câu | Regex/AST guard trong Chunker |
| BR-002 | Mã hóa Opus liên tục duy nhất | Một bài viết phải được encode thành 1 luồng Ogg Opus liên tục trước khi cắt/đánh index byte range để `Pre-skip` chỉ nằm ở page đầu | Kiểm tra duy nhất 1 `OpusHead` packet/file |
| BR-003 | Chuẩn âm lượng đồng nhất | Toàn bộ file audio phải chuẩn hóa đạt `-16 LUFS` (±1 LU), true-peak ≤ `-1.0 dBTP` | Đo qua `ffmpeg loudnorm` pass 2 |
| BR-004 | Giới hạn kích thước file GitHub | Mọi file audio đơn lẻ đầu ra bắt buộc < 90 MB (an toàn dưới ngưỡng 100 MB của GitHub) | Kiểm tra kích thước trước khi ghi manifest |

#### 4.7 Yêu cầu phi chức năng (cho UC này)

| Loại | Yêu cầu | Target |
|------|---------|--------|
| Resource | RAM tối đa khi chạy trên Mac M1 (16GB) | ≤ 8 GB peak RAM (ONNX + Aligner chạy tuần tự, không giữ song song) |
| Reliability | Khả năng chạy tiếp khi ngắt giữa chừng | 100% resumable theo chunk hash |
| Determinism | Tính lặp lại của anchor text | `blockId` khớp 100% giữa CLI Markdown parser và VitePress DOM extractor |

#### 4.8 Mockup / CLI Output Description

```text
$ pnpm tts:generate --target papers/06_cluster_aware_anomaly.md --bitrate 24k
[1/5] Hashing & Parsing... 22,412 prose words (418 blocks)
[2/5] Dual-Stage TN + <en> tagging... 1,842 English spans tagged (2 guardrails fallback)
[3/5] VieNeu-TTS v3-Turbo (CUDA)... 312/312 chunks OK (0 retries, RTF 0.018)
[4/5] Forced Alignment (Qwen3-FA)... 418 blocks aligned (144m 32s audio)
[5/5] Encoding Ogg Opus 24kbps + Seek Index...
      Output: public/audio/papers-06_cluster_aware_anomaly.opus (25.1 MB, 290 segments)
      Manifest updated: public/audio/audio-manifest.json
```

---

### UC-002: Phát Audio Streaming Mượt mà qua Wasm & Lazy Range Prefetch

#### 4.1 Thông tin chung

| Mục | Nội dung |
|-----|----------|
| **Mã** | UC-002 |
| **Tên** | Phát audio streaming mượt mà bằng WebAssembly và tải phân mảnh |
| **Mô tả ngữ nghĩa** | Cho phép độc giả nhấn Play là nghe ngay trong dưới nửa giây mà không phải tải toàn bộ file 25 MB, âm thanh nối liên tục không khe hở trên mọi trình duyệt (kể cả Safari iOS) và không làm đầy RAM thiết bị. |
| **Actor** | Reader |
| **Trigger** | Reader nhấn nút Play (hoặc phím `Space`) trên thanh `TTSPlayer` ở bài viết có sẵn pre-gen audio |
| **Độ ưu tiên** | High |
| **Tần suất** | On-demand mỗi lần đọc bài |
| **Nhóm chức năng** | Client Wasm Streaming Player |

#### 4.2 Điều kiện

| Loại | Mô tả |
|------|--------|
| **Pre-conditions** | Trang hiện tại có entry hợp lệ trong `audio-manifest.json`; trình duyệt hỗ trợ WebAssembly & Web Audio API. |
| **Post-conditions (Success)** | Âm thanh phát trơn tru liên tục qua `AudioWorklet` (hoặc `AudioBufferSourceNode`), các chunk kế tiếp được prefetch sẵn trong hàng đợi, RAM duy trì ổn định dưới 60 MB. |
| **Post-conditions (Failure)** | Hiển thị trạng thái lỗi rõ ràng kèm nút Retry tại đoạn hiện tại, không treo UI VitePress. |
| **Invariants** | Tổng số chunk PCM giữ trong RAM tại mọi thời điểm ≤ 3 chunks (~18 MB); `AbortController` hủy mọi request cũ khi đổi trang hoặc dừng. |

#### 4.3 Luồng chính (Basic Flow)

| Step | Actor Action | System Response | Data | Ghi chú |
|------|-------------|----------------|------|---------|
| 1 | Reader mở trang bài viết | `TTSPlayer` tải nhẹ metadata `audio-manifest.json`; hiển thị thời lượng ước tính & badge "🎧 HD Audio" | `ArticleAudioEntry` | Chỉ vài KB, không tải file audio trước khi user bấm Play |
| 2 | Reader nhấn Play (hoặc `Space`) | Khởi tạo `AudioContext` (trong user gesture) + Web Worker nạp `ogg-opus-decoder` Wasm (~115 KiB) | `AudioContext`, `Worker` | Lazy-load module Wasm chỉ khi bấm Play |
| 3 | — | Player tải `<slug>.seek.json` + `<slug>.timestamps.json`, kiểm tra IndexedDB cho Segment 0; nếu miss thì gửi HTTP `Range: bytes=<headerEnd+1>-<seg0_end>` (vì `headerBase64` đã nằm sẵn trong `seek.json`) | `Segment[0]` | TTFA < 600 ms |
| 4 | — | Worker chạy `OggOpusDecoder` liên tục giải mã Segment 0 ra `Float32Array` PCM → đẩy zero-copy (Transferables) sang `AudioWorklet` RingBuffer → phát âm thanh tức thì | `Float32Array` PCM | 0ms gap khi nối segment tiếp theo |
| 5 | Reader tiếp tục nghe | Scheduler ngầm kích hoạt lazy prefetch **Lookahead Window = 2 segments** (`Segment[k+1]`, `Segment[k+2]` qua `Range` requests), lưu bản nén vào IndexedDB và đưa vào Worker giải mã sẵn ngay trước khi buffer cạn | `Segment[k+1..k+2]` | Bảo đảm mạng chậm không gây khựng |
| 6 | — | Khi một segment phát xong qua ranh giới trong RingBuffer, player giải phóng buffer PCM cũ và trượt cửa sổ prefetch lên trước | `currentSegmentIndex++` | RAM ổn định kể cả bài 2.5 giờ |

#### 4.4 Luồng thay thế (Alternative Flows)

##### AF-001: Bài viết chưa có Pre-generated Audio trong manifest
- **Trigger**: Tại Step 1 khi `audio-manifest.json` chưa có `slug` của bài hiện tại.
- **Steps**:
  1. Player kiểm tra xem có cấu hình Fallback Engine (`edge-tts` proxy hoặc `kokoro-js` / `piper-wasm`) hay không.
  2. Nếu có → chuyển sang `EngineRouter` cũ; nếu không → hiển thị trạng thái "Chưa có bản thu âm cho bài viết này" gọn gàng.
- **Rejoin**: Kết thúc luồng streaming pre-gen.

##### AF-002: Server/CDN không trả HTTP `206 Partial Content` hoặc người dùng bật iOS Background Mode
- **Trigger**: Tại Step 3 nếu response trả HTTP `200 OK` thay vì `206` cho header `Range`, hoặc trình duyệt là Safari 18.4+ iOS khi khóa màn hình.
- **Steps**:
  1. Nếu server trả `200 OK` cho request `Range`: đọc luồng `response.body.getReader()` theo streaming chunks (`ReadableStream`), đẩy dần bytes vào parser Ogg Page trong Worker thay vì đợi tải hết 100% file.
  2. Nếu là Safari 18.4+ và bật chế độ Background Mode: player chuyển luồng phát sang thẻ `<audio src="...opus">` native kết hợp Media Session API để iOS không tạm ngưng phát khi tắt màn hình.
- **Rejoin**: Tiếp tục tại Step 4.

#### 4.5 Luồng ngoại lệ (Exception Flows)

##### EF-001: Mạng chập chờn hoặc mất kết nối giữa chừng khi tải Segment K
- **Trigger**: Tại Step 5 khi `fetch` Range bị timeout hoặc HTTP 429/5xx.
- **Error**: `ERR_SEGMENT_FETCH_FAILED`
- **Handling**:
  1. Thực hiện retry với exponential backoff + jitter (`500ms`, `1500ms`, `3000ms`), tối đa 3 lần.
  2. Nếu buffer cạn trước khi tải xong, `AudioWorklet` phát im lặng sạch (zero samples) và chuyển UI sang badge `"⏳ Đang đệm mạng..."` (buffering), không phát tiếng rè hay reset tiến độ.
  3. Lắng nghe sự kiện `window.online` để tự nối lại ngay khi có mạng.
- **Post-condition**: Tiếp tục phát đúng vị trí cũ khi tải lại được segment.

##### EF-002: Lỗi khởi tạo Wasm / `AudioContext` bị chặn Autoplay
- **Trigger**: Tại Step 2 khi browser block `AudioContext.resume()` hoặc Wasm fail load.
- **Error**: `ERR_AUDIO_INIT_BLOCKED`
- **Handling**:
  1. Hiển thị nút rõ ràng `"Nhấn để tiếp tục phát âm thanh"` (khôi phục trạng thái `paused`).
- **Post-condition**: Trạng thái player an toàn tại vị trí `00:00`.

#### 4.6 Quy tắc nghiệp vụ (Business Rules)

| BR-ID | Quy tắc | Mô tả chi tiết | Validation |
|-------|---------|----------------|-----------|
| BR-005 | Mandatory Opus Header Injection khi Seek | Mọi lần giải mã bất kỳ vị trí nào đều phải truyền 2 page đầu (`OpusHead` + `OpusTags`) vào instance decoder mới khởi tạo trước khi đẩy byte range đích | Check `headerBytes` được cache riêng ở đầu session |
| BR-006 | Sliding Window RAM Cap | Không giữ quá 3 segments PCM đã giải mã (~18 MB) và 3 segments nén prefetch trong RAM | Assert `pcmQueue.length <= 3` |
| BR-007 | Zero-Leak Page Navigation | Khi chuyển route VitePress hoặc unmount component, lập tức gọi `abortController.abort()`, `worker.terminate()` hoặc reset, và `audioCtx.close()` | Kiểm tra cleanup trên `watch(page.filePath)` |

#### 4.7 Yêu cầu phi chức năng (cho UC này)

| Loại | Yêu cầu | Target |
|------|---------|--------|
| Performance | Time to First Audio (TTFA) | < 600 ms (kết nối 4G, cache miss); < 100 ms (cache hit) |
| Bundle Size | Tổng JS + Wasm payload thêm vào VitePress | `ogg-opus-decoder` (~115 KiB) + Worklets (~30 KB) chỉ lazy-load khi user tương tác |
| Memory | RAM sử dụng tối đa khi nghe hết bài 2.5 giờ | < 60 MB tăng thêm trên trình duyệt |
| Reliability | Chống giật trên mạng dao động | Buffer dự phòng ≥ 40–60 giây phía trước (2 segments) |

#### 4.8 Mockup / Wireframe Description

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ ▁▃▆█▄▂▅▇  [ ▶ ] [ ⏮ ] [ ⏭ ] [ ⏹ ]   04:12 / 28:45  [▬▬▬●───────────] 15%  │
│           Đang đọc: Mục 2.1 Kiến trúc Backpressure...      🎧 HD Opus 24k  │
│           Tốc độ: [ 1.25x ▼ ]   [ ⚙ ] [ ⬇ ]                                │
└────────────────────────────────────────────────────────────────────────────┘
```

---

### UC-003: Tua Tức thì (Seek O(1)), Đổi Tốc độ & Sync Highlight Văn bản

#### 4.1 Thông tin chung

| Mục | Nội dung |
|-----|----------|
| **Mã** | UC-003 |
| **Tên** | Tua vị trí O(1), điều chỉnh tốc độ giữ cao độ và đồng bộ highlight văn bản |
| **Mô tả ngữ nghĩa** | Độc giả có thể kéo thanh tua tới bất kỳ phút nào trong bài dài 2 giờ hoặc click thẳng vào một đoạn văn trên bài viết để nghe ngay tại đó, tăng tốc độ lên 1.5x–2.0x mà giọng không bị méo (chipmunk), và luôn thấy câu đang đọc được tô sáng cuộn mượt theo. |
| **Actor** | Reader |
| **Trigger** | Reader kéo thanh seekbar, nhấn vào một đoạn văn bản (click-to-read), bấm phím `←`/`→`, hoặc đổi tốc độ đọc |
| **Độ ưu tiên** | High |
| **Tần suất** | Thường xuyên trong quá trình nghe tài liệu kỹ thuật |
| **Nhóm chức năng** | Client Player UX |

#### 4.2 Điều kiện

| Loại | Mô tả |
|------|--------|
| **Pre-conditions** | Đã tải `seek-index.json` và `timestamps.json` của bài viết hiện tại. |
| **Post-conditions (Success)** | Phát đúng vị trí thời gian mới trong < 500 ms, `OggOpusDecoder` được reset sạch + nạp header trước khi feed segment mới, DOM cuộn nhẹ đến câu đang đọc mà không giật trang. |
| **Post-conditions (Failure)** | Nếu segment đích chưa tải kịp, giữ nguyên trạng thái buffering tại mốc thời gian mục tiêu mà không phát nhầm audio vị trí cũ. |
| **Invariants** | Tổng thời gian đồng hồ (`elapsedTime`) luôn tính chính xác theo số sample thực tế đã phát qua `AudioWorklet` nhân với hệ số tốc độ WSOLA (hoặc đồng bộ sample index). |

#### 4.3 Luồng chính (Basic Flow)

| Step | Actor Action | System Response | Data | Ghi chú |
|------|-------------|----------------|------|---------|
| 1 | Reader kéo thanh tua tới `t = 45:10` (hoặc click vào 1 đoạn văn trong `.vp-doc`) | Nếu click đoạn văn, tra cứu `blockId` trong `timestamps.json` để lấy `targetTimeSec` | `targetTimeSec` | O(log N) binary search |
| 2 | — | Player hủy toàn bộ request `fetch` prefetch cũ qua `AbortController`, xóa sạch queue trong `AudioWorklet` | `abortSignal` | Tránh audio cũ tràn ra loa |
| 3 | — | Tra `seek-index.json` bằng Binary Search tìm `Segment[m]` chứa `targetTimeSec` và `exactSkipSamples` bên trong segment đó | `segmentIndex`, `byteRange`, `skipSamples` | Seek O(1) network round-trip |
| 4 | — | Player khởi tạo mới `OggOpusDecoder` trong Worker, nạp 2 header pages (`OpusHead` + `OpusTags`) rồi fetch `Range` của `Segment[m]` | `OpusHead`, `Segment[m]` | Đúng chuẩn Ogg granule alignment |
| 5 | — | Worker giải mã `Segment[m]`, cắt bỏ phần pre-roll (`skipSamples`) trước `targetTimeSec`, đẩy phần còn lại vào `AudioWorklet` và kích hoạt prefetch `Segment[m+1..m+2]` | `PCM slice` | Chính xác từng mili-giây |
| 6 | Reader đổi tốc độ sang `1.5x` | Cập nhật hệ số tempo cho `@soundtouchjs/audio-worklet` (thuật toán WSOLA) theo thời gian thực không cần gọi lại server hay hủy buffer đang chạy | `tempo = 1.5`, `pitch = 1.0` | Không bị méo giọng |
| 7 | — | Vòng lặp `requestAnimationFrame` đối chiếu `currentPlaybackTime` với `timestamps.json`, tô sáng class `.tts-reading` vào câu/đoạn tương ứng và `scrollIntoView` nếu người dùng bật Auto-scroll | `activeCueId` | Có nút khóa/mở Auto-scroll khi user tự cuộn |

#### 4.4 Luồng thay thế (Alternative Flows)

##### AF-001: Tua tới vị trí đã nằm sẵn trong RAM hoặc IndexedDB
- **Trigger**: Tại Step 4 khi `Segment[m]` đã có trong IndexedDB cache.
- **Steps**:
  1. Đọc `ArrayBuffer` trực tiếp từ IndexedDB (< 15 ms), không gửi HTTP `Range` request.
  2. Reset decoder + nạp header + giải mã & phát ngay.
- **Rejoin**: Tiếp tục tại Step 6.

#### 4.5 Luồng ngoại lệ (Exception Flows)

##### EF-001: Reader kéo thanh tua liên tục nhiều lần trong vài trăm ms (Rapid Scrubbing)
- **Trigger**: Tại Step 1 khi sự kiện `input/seek` phát liên tiếp dưới 150 ms.
- **Error**: `WARN_RAPID_SEEK_DEBOUNCE`
- **Handling**:
  1. Áp dụng debounce 150 ms cho thao tác fetch mạng; chỉ cập nhật preview thời gian và tên mục heading trên UI trong lúc kéo.
  2. Chỉ hủy `AbortController` và tải `Range` mới khi thao tác kéo dừng hoặc nhả chuột.
- **Post-condition**: Tránh bão HTTP Range requests và lag decoder.

#### 4.6 Quy tắc nghiệp vụ (Business Rules)

| BR-ID | Quy tắc | Mô tả chi tiết | Validation |
|-------|---------|----------------|-----------|
| BR-008 | Smart Auto-Scroll Override | Nếu Reader chủ động cuộn chuột lên/xuống đọc phần khác của bài viết, tạm dừng auto-scroll theo TTS trong 5 giây (hoặc hiện nút "Quay lại vị trí đang đọc") | Lắng nghe `wheel`/`touchmove` event |
| BR-009 | Pitch Preservation | Tốc độ đọc hỗ trợ `[0.5, 0.75, 1.0, 1.25, 1.5, 2.0]` luôn giữ nguyên cao độ giọng (`pitch = 1.0`) qua WSOLA | Test audio ở `0.5x`, `1.5x` và `2.0x` |

#### 4.7 Yêu cầu phi chức năng (cho UC này)

| Loại | Yêu cầu | Target |
|------|---------|--------|
| Latency | Seek latency (với cache miss trên 4G) | ≤ 500 ms |
| Accuracy | Độ trễ đồng bộ highlight câu | ≤ ±300 ms so với audio đang phát |

#### 4.8 Mockup / Wireframe Description

```text
  Mục 2.1 Kiến trúc Backpressure
  ┌─────────────────────────────────────────────────────────────────────┐
  │ ▌ Khi Producer gửi dữ liệu nhanh hơn khả năng xử lý của Consumer,   │  ← .tts-reading (highlight)
  │ ▌ hệ thống cần cơ chế Backpressure để tránh tràn bộ nhớ.            │
  └─────────────────────────────────────────────────────────────────────┘
                                [ 🎯 Cuộn tới câu đang đọc ]  (hiện khi user cuộn đi chỗ khác)
```

---

### UC-004: Đồng bộ & Chuyển đổi Hybrid Storage (Git Static ↔ Cloudflare R2)

#### 4.1 Thông tin chung

| Mục | Nội dung |
|-----|----------|
| **Mã** | UC-004 |
| **Tên** | Quản trị lưu trữ Hybrid giữa Git Repository và Cloudflare R2 CDN |
| **Mô tả ngữ nghĩa** | Cho phép khởi đầu nhanh bằng cách lưu trực tiếp audio bài viết quan trọng ngay trong thư mục source `../research_docs/public/audio/` (deploy kèm GitHub Pages, ~100 MB), và chuyển đổi mượt sang Cloudflare R2 (hoặc chia tier: bài nặng lên R2, bài nhẹ giữ Git) mà không phải sửa code frontend khi số bài viết tăng lên. |
| **Actor** | Content Author |
| **Trigger** | Author cấu hình biến môi trường / `audio-manifest.json` hoặc chạy script kiểm tra ngân sách dung lượng Git trước khi push |
| **Độ ưu tiên** | Medium |
| **Tần suất** | Khi mở rộng kho bài viết hoặc deploy production |
| **Nhóm chức năng** | Storage & Deployment |

#### 4.2 Điều kiện

| Loại | Mô tả |
|------|--------|
| **Pre-conditions** | Đã sinh các file `.opus`, `.seek.json`, `.timestamps.json` và `audio-manifest.json`. |
| **Post-conditions (Success)** | Build VitePress giữ nguyên site size dưới giới hạn GitHub Pages (1 GB); mọi link audio giải quyết đúng về Git static path (`/research_docs/audio/...`) hoặc R2 custom domain (`https://audio.example.com/...`) với CORS `Range` hợp lệ. |
| **Post-conditions (Failure)** | Pre-push / CI check cảnh báo và chặn build nếu tổng dung lượng `public/audio/` vượt ngưỡng cấu hình (mặc định 300 MB hoặc 100 MB theo policy repo). |
| **Invariants** | Frontend player không hard-code URL GitHub Pages hay R2; mọi URL đều resolve qua `resolveAudioAssetUrl(entry, config)`. |

#### 4.3 Luồng chính (Basic Flow)

| Step | Actor Action | System Response | Data | Ghi chú |
|------|-------------|----------------|------|---------|
| 1 | Author chạy `pnpm tts:storage-check` | Script quét `public/audio/` + `audio-manifest.json`, tính tổng MB hiện tại so với ngưỡng cảnh báo (vd: 100 MB / 300 MB) | `totalMB`, `perArticleMB` | Kiểm soát phình repo Git |
| 2 | — | Với chế độ Git Static: giữ các bài trong ngân sách nằm tại `public/audio/`; VitePress copy sang `.vitepress/dist/audio/` khi build GitHub Pages | Static files | Deploy tự động qua Actions |
| 3 | Khi tổng dung lượng vượt ngưỡng (hoặc Author chọn R2 mode) | Author chạy `pnpm tts:sync-r2` để upload `.opus` lên Cloudflare R2 bucket và cập nhật trường `storage: "r2"` + `baseUrl` trong `audio-manifest.json` (hoặc `VITE_AUDIO_CDN_URL`) | `audio-manifest.json` | Git chỉ còn lưu JSON vài trăm KB |
| 4 | Client truy cập trang VitePress | `TTSPlayer` đọc `entry.baseUrl || env.VITE_AUDIO_CDN_URL || defaultBaseUrl` để dựng URL tải `.opus`, `.seek.json`, `.timestamps.json` | Resolved URLs | Chuyển đổi không downtime |

#### 4.4 Luồng thay thế (Alternative Flows)

##### AF-001: Chế độ Split-Tier (Hybrid từng bài)
- **Trigger**: Author muốn giữ 31 bài `guides/` (~90 MB) trong Git và đẩy 18 bài `papers/` dài (~126 MB) lên R2.
- **Steps**:
  1. Đánh dấu `storage: "r2"` và `baseUrl: "https://audio.example.com/"` riêng ở cấp entry trong `audio-manifest.json` cho nhóm `papers/`, bỏ qua file `.opus` tương ứng khỏi Git (`.gitignore`).
  2. Nhóm `guides/` giữ `storage: "local"` và `baseUrl: null` để phục vụ thẳng từ GitHub Pages qua `defaultBaseUrl`.
- **Rejoin**: Kết thúc tại Step 4.

#### 4.5 Luồng ngoại lệ (Exception Flows)

##### EF-001: Lỗi CORS `Range` / `Content-Range` khi trỏ sang Cloudflare R2
- **Trigger**: Tại Step 4 khi browser gửi preflight `OPTIONS` kèm header `Range` tới R2 nhưng Bucket chưa khai báo `ExposeHeaders: ["Content-Range", "Accept-Ranges"]`.
- **Error**: `ERR_R2_CORS_PREFLIGHT_FAILED`
- **Handling**:
  1. Script `pnpm tts:verify-cdn` test thử một `Range: bytes=0-1023` với `Origin` của GitHub Pages trước khi publish.
  2. Nếu fail, in ra mẫu JSON CORS policy chuẩn của R2 để Author cấu hình và nhắc purge Cloudflare cache.
- **Post-condition**: Không phát sinh lỗi CORS khi người dùng truy cập thực tế.

#### 4.6 Quy tắc nghiệp vụ (Business Rules)

| BR-ID | Quy tắc | Mô tả chi tiết | Validation |
|-------|---------|----------------|-----------|
| BR-010 | Cấm dùng GitHub Releases cho Wasm `fetch()` | Không trỏ `baseUrl` / `VITE_AUDIO_CDN_URL` về `github.com/.../releases/download/...` vì redirect sang S3 không có CORS headers | Regex block trong `resolveAudioAssetUrl` / `tts:verify-cdn` |
| BR-011 | Ngưỡng cảnh báo repo size | Cảnh báo khi `public/audio/` > 100 MB (mục tiêu tinh gọn) và chặn nếu > 500 MB (tránh chạm trần 1 GB của GitHub Pages) | Script check trong CI / pre-commit |

#### 4.7 Yêu cầu phi chức năng (cho UC này)

| Loại | Yêu cầu | Target |
|------|---------|--------|
| Cost | Chi phí băng thông (Egress) | $0/tháng trên GitHub Pages (<100 GB/tháng) và $0/tháng trên Cloudflare R2 |
| Portability | Thời gian chuyển đổi Git → R2 | < 15 phút chạy script sync & cập nhật env |

#### 4.8 Mockup / Configuration Description

```json
// audio-manifest.json (hybrid example)
{
  "version": "2.0",
  "defaultBaseUrl": "/research_docs/audio/",
  "articles": {
    "guides/system-scaling-performance-guide": { "storage": "local", "sizeBytes": 2840120 },
    "papers/06_cluster_aware_anomaly": { "storage": "r2", "baseUrl": "https://audio.research-docs.dev/", "sizeBytes": 26012000 }
  }
}
```

---

## 5. Ma trận truy xuất (Traceability Matrix)

| UC-ID | FR-ID | NFR-ID | BR-ID | Screen / CLI | API / Asset Endpoint | Data Entity |
|-------|-------|--------|-------|--------------|---------------------|-------------|
| UC-001 | FR-001, FR-002, FR-003, FR-004 | NFR-001, NFR-005 | BR-001, BR-002, BR-003, BR-004 | `CLI pnpm tts:generate` | Local FS / Python CLI | `ArticleAudioManifest`, `SeekIndex`, `TimestampCue`, `GenerationReport` |
| UC-002 | FR-005, FR-006, FR-007 | NFR-002, NFR-003, NFR-004 | BR-005, BR-006, BR-007 | `SCR-001` (`TTSPlayer` Bar) | `GET <base>/<slug>.opus` (`206 Partial Content`), `GET <base>/<slug>.seek.json` | `SeekIndex`, `CacheSegmentEntry` |
| UC-003 | FR-008, FR-009, FR-010 | NFR-002, NFR-006 | BR-008, BR-009 | `SCR-001`, `SCR-002` (Article DOM) | `GET <base>/<slug>.timestamps.json` | `TimestampCue`, `SeekIndex` |
| UC-004 | FR-011, FR-012 | NFR-007 | BR-010, BR-011 | `CLI tts:sync-r2`, `SCR-003` (Settings) | `GET <base>/audio-manifest.json` | `ArticleAudioManifest` |

---

## 6. Yêu cầu chức năng tổng hợp (Functional Requirements)

| FR-ID | Tên | Mô tả | UC liên quan | Độ ưu tiên |
|-------|-----|--------|-------------|-----------|
| FR-001 | Dual-Stage Text Normalization & `<en>` Tagging | Hệ thống phải chuẩn hóa số/viết tắt/toán học IT và gắn thẻ `<en>...</en>` tự động cho thuật ngữ tiếng Anh, có kiểm định bảo toàn nội dung gốc | UC-001 | High |
| FR-002 | Long-Form Bilingual TTS Synthesis & Sanity Check | Hệ thống phải sinh audio bằng `VieNeu-TTS-v3-Turbo` (hỗ trợ Mac M1 ONNX/MPS & PC CUDA) theo chunk mệnh đề có master prompt cố định, sanity check & ghép nối room-tone `-16 LUFS` | UC-001 | High |
| FR-003 | Continuous Ogg Opus Encoding & Seek Index Generation | Hệ thống phải nén 1 luồng Ogg Opus liên tục (24–32 kbps) và xuất bảng byte offsets `seek-index.json` mỗi ~20–30s theo ranh giới Ogg page | UC-001 | High |
| FR-004 | Forced Alignment Timestamp Extraction | Hệ thống phải chạy `Qwen3-ForcedAligner` / `MMS-FA` ánh xạ về `blockId` và ký tự hiển thị gốc để xuất `<slug>.timestamps.json` | UC-001 | High |
| FR-005 | Lazy Split Range Fetcher & Lookahead Queue | Trình phát phải tải trước 2–3 segments phía trước qua HTTP `Range` (hoặc `ReadableStream` fallback), có `AbortController` và retry backoff | UC-002 | High |
| FR-006 | Continuous Wasm Opus Decoder Worker | Trình phát phải chạy `ogg-opus-decoder` trong Web Worker, giữ 1 decoder instance liên tục cho các segment kế tiếp để triệt tiêu click/gap | UC-002 | High |
| FR-007 | AudioWorklet RingBuffer & Sliding Window Eviction | Trình phát phải phát PCM qua `AudioWorklet` (hoặc fallback `AudioBufferSourceNode` / `<audio>` native trên Safari 18.4+ background mode) và giải phóng buffer cũ ngay khi phát xong | UC-002 | High |
| FR-008 | O(1) Binary Seek & Click-to-Read | Người dùng có thể kéo thanh tua hoặc nhấn vào đoạn văn bất kỳ trên bài viết để nhảy thẳng đến segment tương ứng | UC-003 | High |
| FR-009 | Pitch-Preserving Speed Control (0.5x–2.0x) | Người dùng có thể đổi tốc độ phát (`0.5x, 0.75x, 1.0x, 1.25x, 1.5x, 2.0x`) mượt mà không bị méo cao độ nhờ `@soundtouchjs/audio-worklet` (WSOLA) | UC-003 | Medium |
| FR-010 | Real-time Text Highlight & Smart Auto-scroll | Giao diện phải tô sáng câu/đoạn đang đọc khớp với audio và tạm nhường quyền cuộn khi người dùng tự kéo trang | UC-003 | High |
| FR-011 | Hybrid Storage Abstraction & Manifest | Manifest phải hỗ trợ resolve URL động theo bài viết giữa Git Static (`/audio/`) và Cloudflare R2 (`baseUrl` / `VITE_AUDIO_CDN_URL`) | UC-004 | High |
| FR-012 | Client IndexedDB LRU Cache cho Compressed Segments | Trình duyệt lưu cache từng segment nén Ogg Opus vào IndexedDB (cap 150–200 MB, kiểm tra `storage.estimate()`) để seek lại tức thì | UC-002, UC-004 | Medium |

---

## 7. Yêu cầu phi chức năng tổng hợp (Non-Functional Requirements)

| NFR-ID | Loại | Yêu cầu | Target | Measurement |
|--------|------|---------|--------|-------------|
| NFR-001 | Compatibility (Local) | Chạy offline trên cả macOS M1+ (16–24GB RAM) và PC NVIDIA GPU/CPU | RTF < 0.8 (M1 ONNX `fp32`/MPS), < 0.05 (GPU); Peak RAM ≤ 8 GB | CLI benchmark log |
| NFR-002 | Latency (Client) | Time-to-First-Audio (TTFA) và Seek time | TTFA < 600 ms (4G), Seek < 500 ms | Performance timeline test |
| NFR-003 | Memory (Client) | Không rò rỉ bộ nhớ trên bài viết 2.5 giờ | Peak RAM tăng thêm < 60 MB suốt phiên nghe | Chrome DevTools Heap snapshot |
| NFR-004 | Cross-Browser | Hỗ trợ đồng nhất trên Chrome, Firefox, Edge, Safari macOS & iOS 16–18+ | 100% pass audio playback không cần `SharedArrayBuffer` | Playwright WebKit/Chromium E2E |
| NFR-005 | Storage Efficiency | Giữ gọn dung lượng lưu trữ audio trong Git | ~90 MB cho 31 bài `guides/` / ~253 MB cho toàn kho 80 bài (@24kbps Opus) | File size audit script |
| NFR-006 | Audio Quality | Không click, không khựng, âm lượng chuẩn, giữ pitch | `-16 LUFS` ± 1 LU, 0 gap giữa segment, pitch shift 0% khi đổi speed | Audio waveform inspection |
| NFR-007 | Infra Cost | Chi phí vận hành tĩnh | $0/tháng trên GitHub Pages & Cloudflare R2 Free Tier | Billing / Quota monitor |

---

## 8. Thuật ngữ nghiệp vụ (Glossary)

| Thuật ngữ | Định nghĩa | Context sử dụng |
|-----------|-----------|-----------------|
| **Ogg Page / Granule Position** | Đơn vị khung đóng gói vật lý của container Ogg chứa số sample PCM tích lũy (`granulepos`), cho phép cắt/truy xuất chính xác theo byte range | Dùng tạo `seek-index.json` |
| **OpusHead / OpusTags** | 2 packet đầu tiên bắt buộc của một luồng Ogg Opus khai báo tần số mẫu (48 kHz), số kênh và `Pre-skip` encoder delay | Nạp vào đầu decoder khi seek |
| **WSOLA** | Thuật toán Waveform Similarity Overlap-Add giúp thay đổi tốc độ phát (time-stretching) mà không làm biến đổi cao độ giọng (pitch) | `@soundtouchjs/audio-worklet` |
| **Room-Tone** | Nhiễu nền phòng thu cực nhỏ (~`-60 dBFS`) thay cho số `0.0` tuyệt đối tại khoảng lặng giữa các câu để tránh cảm giác bị "cúp micro" đột ngột | Ghép nối audio bài dài |
| **Forced Alignment** | Kỹ thuật căn chỉnh bản văn bản đã biết trước với file âm thanh để lấy mốc thời gian từng từ/câu chính xác | `Qwen3-ForcedAligner` / `MMS-FA` |

---

## 9. Phụ lục (Appendix)

### 9.1 Research References
- [research_brief.md](./research_brief.md)
- [opensource_findings.md](./opensource_findings.md)
- [web_research.md](./web_research.md)
- [comparison_analysis.md](./comparison_analysis.md)

### 9.2 Open Questions
- [ ] OQ-001: Trong kho `../research_docs`, tác giả muốn chọn giọng đọc mặc định nào của `VieNeu-TTS-v3-Turbo` (nữ miền Bắc / nam miền Bắc / nữ miền Nam / clone giọng mẫu riêng có khả năng đọc song ngữ tốt nhất)?
- [ ] OQ-002: Có ưu tiên pre-generate trước 31 bài `guides/` (~90 MB để commit thẳng vào Git đúng mức ~100 MB) rồi mới mở rộng sang `papers/` lên Cloudflare R2 hay làm toàn bộ?

### 9.3 Assumptions
- ⚠️ AS-001: Giả định thiết bị build audio (Mac M1 16–24GB hoặc PC GPU) có thể cài đặt Python 3.10+ và tải trọng số từ Hugging Face về chạy offline.
- ⚠️ AS-002: Giả định GitHub Pages tiếp tục hỗ trợ `Accept-Ranges: bytes` và CORS `Access-Control-Allow-Origin: *` cho static files như hiện hành; nếu thay đổi, hệ thống chuyển sang R2 bằng 1 biến env.

---

> **Next step**: Technical Specification (`technical_spec.md`)  
> **Traceability**: Research Brief → Business Analysis → Technical Spec
