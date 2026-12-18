# offline-bilingual-tts-pipeline Specification

## Purpose
Đặc tả hành vi yêu cầu cho pipeline Python 3.12 (`uv`) chạy offline trên `../research_docs/` để phân tích 80 bài Markdown (`228,667` từ prose), chia nhỏ bài `> 30 phút` thành `parts[]`, tiền xử lý song ngữ Việt–Anh kết hợp OpenAI-compatible LLM + Contextual Tech Glossary + NLP fallback, sinh intro đối thoại 2 giọng và thân bài luân phiên bằng `VieNeu-TTS-v3-Turbo`, căn timestamp bằng `torchaudio MMS_FA` trong giới hạn `4 GB VRAM` (`GTX 1650`), chuẩn hóa `-16.0 LUFS`, và đóng gói `.opus` + `seek.json` + `timestamps.json` + `audio-manifest.json` v2.1.

## Requirements

### Requirement: Phân Tích Markdown AST & Cắt Part `<= 30 Phút` Tại Ranh Giới H2 (FR-001)
Hệ thống SHALL trích xuất nội dung đọc được từ file `.md` (loại trừ frontmatter YAML, code blocks, URL trần, giữ lại `H1–H3`, `[!WARNING]`/`[!IMPORTANT]`/`[!TIP]`/`[!NOTE]` callout, paragraph, list items, tóm tắt bảng), gán `blockId` xác định theo thứ tự khối, và tự động tách bất kỳ bài viết nào có ước lượng thời lượng `> 30 phút` (`> 4,650 từ` ở `155 từ/phút`) tại ranh giới heading `H2` thành mảng `parts[]` sao cho mỗi part `<= 30 phút` (trường hợp 1 mục `H2` đơn lẻ vượt 30 phút thì cắt tiếp theo `H3`).

#### Scenario: Tách bài dài nhất `papers/06_cluster_aware_anomaly.md` (144.6 phút)
- **WHEN** CLI chạy phân tích `../research_docs/papers/06_cluster_aware_anomaly.md` (`22,413` từ)
- **THEN** parser tạo mảng `parts[]` gồm nhiều part (mỗi part `<= 30 phút`) cắt ngay trước ranh giới `## H2`, mỗi part giữ danh sách `blockId` liên tục không đứt giữa câu

#### Scenario: Bỏ qua khối code kỹ thuật trong bài viết thông thường
- **WHEN** bài `guides/rag_kag_evaluation_guide.md` chứa ASCII architecture flow / fenced code blocks
- **THEN** parser bỏ qua nội dung fenced code blocks khi đưa sang TTS và không gán cue đọc cho khối code đó

---

### Requirement: Tiền Xử Lý Song Ngữ Qua OpenAI-Compatible LLM, Contextual Tech Glossary & Backward NLP Fallback (FR-002, FR-004, FR-016)
Pipeline SHALL đọc cấu hình `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` từ `.env` (đã được bảo vệ bởi `.gitignore`) để gọi LLM chuẩn OpenAI làm nhiệm vụ: (1) chèn `<en>...</en>` cho từ/cụm tiếng Anh đúng ngữ cảnh, (2) mở rộng ký hiệu toán/viết tắt/số đọc (`O(n log n)`, `>=`, `P95`, `2025–2026`), (3) giải nghĩa từ viết tắt đa nghĩa bằng `../research_docs/shared/tts-glossary.json` (ví dụ `120 TPS` theo ngữ cảnh hệ thống thành `một trăm hai mươi <en>T P S</en>`; `CAP` thành `định lý <en>CAP</en>`). Khi thiếu API key hoặc request thất bại sau retry, hệ thống SHALL tự động fallback sang `nlp_fallback.py` (kế thừa từ điển `shared/tts-glossary.json` + quy tắc âm tiết tiếng Việt + LID cục bộ; nếu gọi `soe-vinorm` thì bắt buộc chạy trong subprocess tách biệt để tránh xung đột `onnxruntime<1.20.0` với `vieneu>=1.20.0`). Mọi kết quả preprocess SHALL được cache theo SHA-256 của block + version prompt/glossary.

#### Scenario: Chạy LLM bình thường và tái sử dụng cache SHA-256
- **WHEN** chạy pipeline lần đầu với `OPENAI_API_KEY` hợp lệ trên 1 bài viết, sau đó chỉnh sửa duy nhất 1 đoạn ở cuối bài và chạy lại
- **THEN** chỉ đoạn bị sửa gọi API LLM; các đoạn giữ nguyên đọc từ cache cục bộ với `0` API calls thừa

#### Scenario: Mất kết nối hoặc chưa cấu hình `OPENAI_API_KEY`
- **WHEN** `OPENAI_API_KEY` rỗng hoặc endpoint trả `429`/`5xx`/timeout quá ngưỡng
- **THEN** pipeline ghi log warning và tự động chuyển block sang `nlp_fallback.py` dùng `shared/tts-glossary.json` để tiếp tục tổng hợp không gián đoạn, đánh dấu `preprocessedBy: "nlp_fallback"` trong metadata run

#### Scenario: Bảo mật cấu hình `.env`
- **WHEN** kiểm tra `../research_docs/.gitignore` và logs CLI
- **THEN** `.gitignore` chứa `.env`, `.env.*`, `!.env.example`; toàn bộ log, JSON manifest và spec không chứa chuỗi API key thật

---

### Requirement: Sinh Intro Podcast Đối Thoại 2 Giọng Đầu Bài (`intro_dialogue`) (FR-003)
Ở `partIndex === 0` của mỗi bài viết, Primary LLM (hoặc template fallback từ tiêu đề + abstract nếu offline) SHALL sinh một đoạn dẫn nhập đối thoại 2 giọng (`male_host` ↔ `female_narrator`) dài khoảng `20–30 giây` (khoảng `45–75` từ tự nhiên tiếng Việt xen `<en>`), tóm lược ngắn gọn bài viết sắp nghe giải quyết vấn đề gì trước khi bước vào nội dung chính. Các lượt thoại này SHALL được ghi vào `timestamps.json` với `type: "intro_dialogue"` và `blockId: null`.

#### Scenario: Kiểm tra cue `intro_dialogue` ở Part đầu tiên
- **WHEN** hoàn tất đóng gói `part-00.timestamps.json` cho bài viết
- **THEN** các cue đầu tiên có `type: "intro_dialogue"`, `blockId: null`, luân phiên `speaker: "male_host"` và `"female_narrator"`, tổng thời lượng phần intro nằm trong khoảng `18,000–35,000 ms`

---

### Requirement: Tổng Hợp Đa Giọng Cấu Trúc Với `VieNeu-TTS-v3-Turbo` & Tuần Tự Hóa 4 GB VRAM (FR-005, FR-006)
Pipeline SHALL dùng `VieNeu-TTS-v3-Turbo` (48 kHz, Apache 2.0, `sea-g2p`) với quy tắc luân phiên giọng cấu trúc: `Heading H1–H3`, `Tóm tắt`, `[!WARNING]`, `[!IMPORTANT]` dùng giọng Nam trầm (mặc định `Anh Khôi` / `Minh Quân Pro`); `Body`, `Ví dụ`, `[!TIP]` dùng giọng Nữ truyền cảm (mặc định `Mai Anh` / `Ngọc Huyền`), chèn khoảng nghỉ `450ms` giữa 2 block cùng giọng và `650–800ms` khi đổi vai Nam ↔ Nữ. Trên GPU `4 GB VRAM` (`GTX 1650`), pipeline SHALL giới hạn `max_batch_size <= 8` và bắt buộc gọi `free_cuda()` giải phóng toàn bộ model TTS trước khi nạp Forced Aligner. Khi không có CUDA, fallback CPU ONNX SHALL sử dụng `precision="fp32"` (SHALL NOT dùng `precision="int8"` trên CPU thiếu AVX-VNNI như `i7-9750H`). Hỗ trợ cờ `--resume` bỏ qua parts đã hoàn chỉnh có checksum hợp lệ.

#### Scenario: Chạy tuần tự TTS → Free VRAM → Forced Aligner trên `GTX 1650` (4 GB VRAM)
- **WHEN** pipeline tổng hợp một part dài ~25–30 phút trên GPU `GTX 1650`
- **THEN** stage `VieNeu-TTS-v3-Turbo` duy trì peak VRAM `< 1.5 GiB`, đạt `RTF <= 0.25`, giải phóng hoàn toàn GPU memory (`torch.cuda.empty_cache()`) rồi mới tải `MMS_FA` mà không xảy ra `CUDA out of memory`

#### Scenario: Chạy fallback trên CPU `i7-9750H`
- **WHEN** người dùng chạy với `--device cpu` trên máy không AVX-VNNI
- **THEN** pipeline khởi tạo `Vieneu(mode="v3turbo", device="cpu", backend="onnx", precision="fp32")`, phát hiện thiếu `avx512_vnni`/`avx_vnni` và từ chối dùng `int8`

---

### Requirement: Căn Chỉnh Bilingual `MMS_FA`, Chuẩn Hóa Two-Pass `-16 LUFS` & Đóng Gói `Manifest v2.1` (FR-007, FR-008, FR-009, FR-010, FR-015)
Mỗi utterance sau TTS SHALL được chuẩn hóa độc lập về `-16.0 LUFS` (`TP = -1.5 dBFS`) qua two-pass `ffmpeg loudnorm` trước khi ghép để cân bằng độ lớn giữa giọng Nam và Nữ và tránh peak clipping. Căn chỉnh timestamps word-level SHALL dùng **`torchaudio.pipelines.MMS_FA`** (xử lý theo từng chunk `<= 25 giây` để giữ peak VRAM `< 2.7 GiB`, map từ tiếng Việt sang Latin không dấu cho recognizer nhưng khôi phục chữ gốc tiếng Việt/Anh vào `timestamps.json`). Đóng gói đầu ra thành `part-NN.opus` (`24 kbps` mặc định hoặc `32 kbps` VBR qua `libopus`), trích Ogg packet/page boundaries tạo `part-NN.seek.json`, `part-NN.timestamps.json`, và cập nhật `audio-manifest.json` Schema `v2.1` hỗ trợ `baseUrl` cấu hình được.

#### Scenario: Kiểm tra chất lượng âm lượng và căn chỉnh song ngữ trên file đã đóng gói
- **WHEN** pipeline hoàn thành `part-00` của một bài viết kỹ thuật song ngữ
- **THEN** loudness từng utterance đạt `-16.0 LUFS ± 0.5 LU`, true peak `<= -1.0 dBFS`, `part-00.timestamps.json` chứa đủ timestamp cho cả tiếng Việt lẫn thuật ngữ tiếng Anh, và `audio-manifest.json` đạt `schemaVersion: "2.1"` với thông tin `bytes`, `sha256`, `durationMs` chính xác
