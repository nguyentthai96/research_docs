# Pre-OpenSpec: vietnamese-bilingual-tts-streaming

> **Type**: EXTEND-SPLIT
> **Flow**: Command
> **Source**: Research (`openspec/research/vietnamese-bilingual-tts-streaming/`) + Brainstorm (`openspec/changes/vietnamese-bilingual-tts-streaming/brainstorm_notes.md`) + Spike 0 Empirical Benchmark (`GTX 1650` & `i7-9750H`)
> **Classification Evidence**: `../research_docs/.vitepress/tts/types.ts` (L3–67), `../research_docs/.vitepress/tts/engine-router.ts` (L14–125), `../research_docs/.vitepress/tts/preprocessing/` (4 modules), `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` (L9–132), `../research_docs/.vitepress/theme/components/TTSPlayer.vue` (L1–1108), `../research_docs/server/tts_synthesize.py` (L11), `../research_docs/.vitepress/config.mts` (L6, L50)
> **Archive**: N/A (không có change nào trong `openspec/changes/archive/` liên quan đến TTS/audio của `../research_docs/`)
> **Quality Score**: 95/100

## 📋 Feature Summary

Nâng cấp hệ thống đọc văn bản cho 80 bài viết kỹ thuật song ngữ Việt–Anh của `../research_docs` (`228,667` từ prose ≈ `24.59` giờ audio) từ kiến trúc live synthesis từng đoạn sang kiến trúc **Pre-baked Multi-Voice Audio + Client Wasm HTTP Range Streaming** (phi thương mại, phục vụ nghiên cứu và tự học):

1. **Sub-system 1 — Offline Bilingual TTS & Alignment Pipeline (Python 3.12 `uv`)**:
   - Đọc trực tiếp Markdown trong `../research_docs`, dùng **Primary LLM (OpenAI-compatible API cấu hình qua `.env`) + Contextual Tech Glossary + backward small NLP fallback** để tách song ngữ `<en>...</en>`, mở rộng ký hiệu/toán theo ngữ cảnh (`120 TPS`, `CAP`, `O(n log n)`), và tự động viết **Intro Podcast đối thoại 2 giọng (~20–30 giây)** ở đầu bài.
   - Tổng hợp **VieNeu-TTS-v3-Turbo (Apache 2.0, 48 kHz, `sea-g2p`)** với luân phiên giọng **Nam trầm (`Heading`/`Tóm tắt`/`[!WARNING]`/`[!IMPORTANT]`) ↔ Nữ truyền cảm (`Body`/`Ví dụ`/`[!TIP]`)**, chuẩn hóa `-16.0 LUFS`, căn timestamp word-level bằng **`torchaudio MMS_FA`** (đã chứng minh qua Spike 0 vượt trội `Qwen3-ForcedAligner-0.6B` cả về hỗ trợ tiếng Việt lẫn giới hạn `4 GB VRAM`), đóng gói **Ogg Opus (24–32 kbps)** kèm **`seek-index.json`**, **`timestamps.json`** và **`audio-manifest.json` v2.1** (hỗ trợ `parts[]` `<= 30 phút` cho 10 bài dài → tổng `101` parts, và cue `type: "intro_dialogue"` có `blockId: null`).
2. **Sub-system 2 — VitePress Markdown Block Plugin & Client Wasm Streaming Player (TypeScript/Vue 3)**:
   - Gắn `data-tts-block` vào DOM VitePress khớp 1:1 với Markdown AST; nâng cấp `TTSPlayer.vue` bằng Web Worker `ogg-opus-decoder` + HTTP `Range` (`206`) theo `seek-index.json` + prefetch buffer + `AudioWorklet` + `@soundtouchjs/audio-worklet` giữ nguyên cao độ khi đổi tốc độ `0.75x–2.0x`, hỗ trợ chuyển `parts[]` và fallback mượt về `EngineRouter` hiện có.

| Metric | Giá trị |
|--------|---------|
| Số FR | 18 (`IDEA`: 15, `ENRICHED`: 3 — giới hạn `<= ceil(15 * 0.20) = 3`) |
| Số NFR | 9 |
| Issues | 0 blocking (`Spike 0` đã hoàn thành & xác minh thực địa) |
| Open Questions | 0 (`Spike 0` + Schema v2.1 đã được chốt và thực nghiệm xong) |
| **Quality Score** | **95/100** |

---

## 1. Actors

- **Author / Researcher (`Tác giả`)**: Người chạy CLI Python offline trên Ubuntu (`GTX 1650` GPU hoặc CPU fallback) để sinh audio/manifest cho toàn bộ hoặc từng bài mới trong `../research_docs`, kiểm duyệt `intro_dialogue` và contextual glossary.
- **OpenAI-Compatible LLM Service**: Endpoint LLM tùy biến qua `.env` (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`) thực hiện chuẩn hóa văn bản kỹ thuật, gắn `<en>...</en>` và sinh kịch bản đối thoại dẫn nhập ~20–30 giây.
- **Offline Audio Pipeline CLI (Python 3.12 `uv`)**: Tiến trình xử lý tuần tự theo stage để tối ưu 4 GB VRAM (`Markdown AST → Preprocess → VieNeu-TTS-v3-Turbo → Free VRAM → MMS_FA → Two-pass Loudnorm -16 LUFS → Opus + Seek Index + Manifest v2.1`).
- **Reader / Learner (`Người nghe`)**: Người học đọc tài liệu trên VitePress (`GitHub Pages /research_docs/` hoặc local preview), thao tác phát/tạm dừng, chuyển phần `Part 1..N`, đổi tốc độ `0.75x–2.0x`, bấm vào đoạn văn để tua tức thì không giật.
- **VitePress Static / Edge Host**: Máy chủ tĩnh hỗ trợ HTTP `Accept-Ranges: bytes` (`206 Partial Content`, GitHub Pages hoặc Cloudflare R2 via `baseUrl`), phục vụ `.opus`, `seek-index.json`, `timestamps.json` và `audio-manifest.json`.

---

## 2. Functional Requirements

### Sub-system A: Offline Preprocessing, LLM & Bilingual Disambiguation
- **FR-001 [IDEA]**: Bộ phân tích Markdown AST phải tách nội dung prose (loại bỏ frontmatter YAML, fenced code block, công thức thuần ký hiệu, giữ lại `Heading H1–H3`, `Callout [!WARNING]/[!IMPORTANT]/[!TIP]`, `Paragraph`, `List`, và tóm tắt bảng), gán `blockId` ổn định và chia tự động các bài `> 30 phút` (hiện `10/80` bài, dài nhất `144.6` phút) tại ranh giới `H2` thành mảng `parts[]` sao cho mỗi part `<= 30 phút` (dự kiến `101` parts cho `80` bài).
- **FR-002 [IDEA]**: Tích hợp **Primary LLM chuẩn OpenAI-compatible API** (đọc `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` từ `.env`) để tiền xử lý văn bản trước khi đưa vào TTS: (a) gắn thẻ `<en>...</en>` cho thuật ngữ tiếng Anh đúng ngữ cảnh, (b) mở rộng từ viết tắt/toán (`O(n log n)`, `P95`, `>=`, ký hiệu phiên bản), (c) tra & giải nghĩa **Contextual Tech Glossary** theo ngữ cảnh câu (ví dụ `120 TPS` đọc `tê pê ét` hoặc `giao dịch mỗi giây`; `CAP` đọc `định lý <en>CAP</en>`), kèm cache theo SHA-256 nội dung block để không gọi lại LLM nếu block không đổi.
- **FR-003 [IDEA]**: Primary LLM tự động sinh kịch bản **Intro Podcast đối thoại 2 giọng (`intro_dialogue`)** dài khoảng `20–30 giây` ở đầu mỗi bài (hoặc Part 1) theo phong cách 2 host trao đổi tự nhiên giới thiệu bài viết sắp nghe giải quyết vấn đề gì; đánh dấu cue mở đầu trong `timestamps.json` với `type: "intro_dialogue"` và `blockId: null`.
- **FR-004 [IDEA]**: Xây dựng **Backward Small NLP Fallback & Contextual Tech Glossary**: khi không cấu hình LLM hoặc API gặp sự cố/hết quota, pipeline tự động fallback về bộ xử lý NLP cục bộ nhẹ kế thừa `TECH_DICTIONARY` (`../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts`), `bilingual-handler.ts`, `normalizer.ts` kết hợp từ điển ngữ cảnh YAML/JSON và nhận dạng âm tiết tiếng Việt + LID cục bộ; nếu dùng `soe-vinorm` phải chạy qua worker/env tách biệt vì xung đột phiên bản với `vieneu` (`soe-vinorm` khóa `onnxruntime<1.20.0`, trong khi `vieneu` yêu cầu `onnxruntime>=1.20.0`).

### Sub-system B: Multi-Voice Synthesis, Alignment, Normalization & Packaging
- **FR-005 [IDEA]**: Tổng hợp giọng nói bằng **`VieNeu-TTS-v3-Turbo` (Apache 2.0, 48 kHz, `sea-g2p`)** với kịch bản **luân phiên thuần cấu trúc (Hybrid A+C)**: `intro_dialogue` dùng 2 vai `male_host` (ví dụ `Anh Khôi` / `Minh Quân Pro`) ↔ `female_narrator` (`Mai Anh` / `Ngọc Huyền`); thân bài gán giọng Nam trầm cho `Heading H1–H3`, `Tóm tắt`, `[!WARNING]`/`[!IMPORTANT]` và giọng Nữ truyền cảm cho `Body`, `Ví dụ`, `[!TIP]`, chèn khoảng nghỉ `450ms` giữa cùng giọng và `650–800ms` khi chuyển vai/mục để giữ nhịp sinh động, chống buồn ngủ cho tài liệu dài.
- **FR-006 [IDEA]**: Pipeline Python phải chạy **tuần tự giải phóng VRAM (`GTX 1650 4 GB VRAM`)**: giữ `max_batch_size <= 8`, thực thi `Preprocess → VieNeu CUDA (bfloat16/float16, Spike 0 peak ~0.89–1.23 GB, RTF ~0.18–0.22) → free_cuda() → Forced Aligner`; hỗ trợ fallback **CPU ONNX `fp32`** (`Spike 0 RTF ~0.804`, **cấm tuyệt đối `precision="int8"`** trên CPU không có AVX-VNNI như `i7-9750H`), cùng cơ chế checkpoint `--resume` từng part.
- **FR-007 [IDEA]**: Căn chỉnh word-level timestamps cho audio song ngữ Việt–Anh bằng **`torchaudio.pipelines.MMS_FA` trên CUDA** thông qua hàm chuyển đổi token tiếng Việt sang chữ Latin không dấu khớp bảng ký tự `MMS_FA` (`a–z`, `'`) nhưng giữ nguyên map về từ gốc tiếng Việt/Anh và `blockId`. Xử lý căn chỉnh theo từng block/chunk để giữ peak VRAM `< 2.7 GiB` (tránh mở rộng `O(T^2)` trên file dài). *Quyết định kiến trúc từ Spike 0*: loại bỏ `Qwen3-ForcedAligner-0.6B` vì không hỗ trợ tiếng Việt và bị OOM (`3.38 GB`) trên GTX 1650.
- **FR-008 [IDEA]**: Chuẩn hóa âm lượng **riêng cho từng utterance/turn trước khi ghép** về mức `-16.0 LUFS` với true-peak ceiling `-1.5 dBFS` (sử dụng `ffmpeg` two-pass `loudnorm` hoặc `pyloudnorm` + soft-limiter) nhằm đồng bộ độ lớn giữa giọng Nam và giọng Nữ và loại bỏ cảnh báo clipping transient đo được ở Spike 0.
- **FR-009 [IDEA]**: Mã hóa mỗi part thành **Ogg Opus (mặc định `24 kbps` VBR hoặc cấu hình `32 kbps`, 48 kHz)** bằng `ffmpeg libopus`, phân tích Ogg page/granule header để tạo **`seek-index.json`** (`initByteEnd`, mảng `[timeMs, byteOffset, byteLength]`) và **`timestamps.json`** (cues gồm `intro_dialogue` + các `blockId` + word timestamps).
- **FR-010 [IDEA]**: Sinh **`audio-manifest.json` Schema v2.1** chuẩn hóa cho cả 80 bài (`24.59h` tổng), hỗ trợ `baseUrl` cấu hình linh hoạt (đọc trực tiếp `/research_docs/audio/` trong Git hoặc Cloudflare R2 cho các part/repo vượt ngưỡng dung lượng), chứa `articles[slug]` với `totalDurationMs`, `partCount`, mảng `parts[]` (`partIndex`, `title`, `h2Range`, `audioUrl`, `seekIndexUrl`, `timestampsUrl`, `durationMs`, `bytes`, `sha256`).

### Sub-system C: VitePress Integration & Wasm Client Streaming Player
- **FR-011 [IDEA]**: Bổ sung **VitePress Markdown/Remark plugin** gắn thuộc tính `data-tts-block="<blockId>"` vào các phần tử `H1–H3`, `p`, `blockquote`/`custom-container`, `li` khi build HTML, đảm bảo ID khớp chính xác 100% với AST parser của Python pipeline.
- **FR-012 [IDEA]**: Xây dựng trình quản lý **HTTP Range Streaming & Lazy Split Prefetch**: khi người dùng nhấn Play, player chỉ fetch `audio-manifest.json`, `seek-index.json`, `timestamps.json` và tải **Ogg Header (`OpusHead`/`OpusTags`) + 15–30 giây audio đầu tiên** qua HTTP `Range: bytes=start-end`; tự động prefetch chunk kế tiếp trước khi buffer cạn (`>= 10s` lookahead), hỗ trợ tua (`seek`) đến bất kỳ `timeMs` / đoạn văn nào bằng 1 HTTP Range request theo `seek-index.json` và tự động chuyển tiếp sang `Part N+1` nếu bài > 30 phút.
- **FR-013 [IDEA]**: Xây dựng pipeline giải mã & phát audio phía client không giật: dùng **Web Worker chạy `ogg-opus-decoder` (Wasm)** decode các Ogg Opus pages thành Float32 PCM 48 kHz, đẩy qua **RingBuffer Shared/Transferable** vào **`AudioWorklet`** kết hợp **`@soundtouchjs/audio-worklet`** để thay đổi tốc độ nghe (`0.75x – 2.0x`) theo thời gian thực mà giữ nguyên cao độ tự nhiên của giọng đọc.
- **FR-014 [IDEA]**: Nâng cấp **`TTSPlayer.vue`** (`../research_docs/.vitepress/theme/components/TTSPlayer.vue`): ưu tiên **Pre-baked Opus Streaming** khi bài có trong `audio-manifest.json`, fallback liền mạch về `EngineRouter` (`EdgeTTSEngine` / `VieNeuEngine` / `PiperWASMEngine` / `WebSpeechEngine`) nếu chưa có audio; hiển thị badge trạng thái `"Đoạn dẫn nhập 2 giọng"` khi cue hiện tại có `blockId: null`, danh sách chọn `Part 1..N` cho bài > 30 phút, và tính năng click-to-seek + auto-highlight + auto-scroll mượt theo `data-tts-block`.
- **FR-015 [IDEA]**: Đảm bảo toàn bộ mã nguồn ứng dụng & tài liệu sau khi duyệt OpenSpec có thể đóng gói/di chuyển gọn vào **`../research_docs/`** (tách sạch folder tài liệu đặc tả và mã nguồn thực thi).

### Enriched Functional Requirements
- **FR-016 [ENRICHED]**: Khắc phục lỗ hổng bảo mật ở `../research_docs/.gitignore`: bổ sung `.env`, `.env.*`, `!.env.example` (hiện tại `.env` đã tồn tại trên đĩa nhưng `.gitignore` chưa ignore) và cung cấp `.env.example` mẫu với placeholder `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `AUDIO_CDN_BASE_URL`.
- **FR-017 [ENRICHED]**: Tăng khả năng chịu lỗi trình duyệt & cache: mở rộng `TTSCache` (`../research_docs/.vitepress/tts/cache/indexeddb-cache.ts`) hoặc tạo store cache byte-range Opus/manifest theo LRU trong `cacheMaxSizeMB`, tự động xử lý HTTP `206` không được hỗ trợ / `416` / Web Worker error bằng fallback sang full download hoặc live `EngineRouter`.
- **FR-018 [ENRICHED]**: Đảm bảo tương thích VitePress SSR build (`npm run docs:build` trong `.github/workflows/deploy.yml`, Node 24, `base: '/research_docs/'`): cấu hình `vite.worker` và `ssr.noExternal` trong `../research_docs/.vitepress/config.mts` để không lỗi SSR khi import `ogg-opus-decoder` / `AudioWorklet` ở môi trường browser-only (`typeof window !== 'undefined'`).

---

## 3. Non-functional Requirements

| NFR-ID | Category | Requirement | Target |
|--------|----------|-------------|--------|
| NFR-001 | Local GPU Memory Budget | Peak VRAM ở mọi stage khi chạy tuần tự trên `GTX 1650` desktop (`3.63 GiB` CUDA usable) | TTS `< 1.5 GiB` (đo được `1.21 GiB` reserved); `MMS_FA` `< 3.0 GiB` (đo được `2.71 GiB` reserved với clip dài, chunked `< 2.0 GiB`) |
| NFR-002 | Synthesis Throughput | Tốc độ sinh audio hàng loạt 80 bài (`24.59h` audio) trên GTX 1650 | `RTF <= 0.25` (đo được `0.181` → ~`4.45h` toàn bộ 80 bài) |
| NFR-003 | CPU Portability | Hỗ trợ chạy fallback CPU trên Intel đời cũ không AVX-VNNI (`i7-9750H`) và Apple M1 | ONNX `fp32` `RTF < 1.0` (đo được `0.804`); tuyệt đối không ép `int8` nếu thiếu VNNI |
| NFR-004 | Streaming Startup & Seek Latency | Thời gian từ lúc bấm Play/Tua đến lúc phát âm thanh đầu tiên qua HTTP Range + Wasm | Time-to-First-Audio `< 400ms` (trên băng thông >= 10 Mbps), seek `< 250ms` |
| NFR-005 | Storage Footprint | Tổng dung lượng audio nén cho `24.59h` nội dung | `~254–260 MB` ở Ogg Opus `24 kbps` VBR (đo được `176.3 KB/min`) hoặc `~333 MB` ở `32 kbps`; kiểm soát ngưỡng GitHub Pages (`< 1 GB`) hoặc offload qua `baseUrl` (R2) |
| NFR-006 | Audio Loudness & Consistency | Độ đồng đều âm lượng giữa 2 giọng (`intro_dialogue` & thân bài) và không rè méo | `-16.0 LUFS ± 0.5 LU`, True Peak `<= -1.0 dBFS`, `0` clipped samples |
| NFR-007 | Bilingual Pronunciation & Pitch | Đọc đúng thuật ngữ tiếng Anh xen tiếng Việt, không méo tiếng khi tua nhanh | `>= 95%` thuật ngữ trong Glossary/LLM được bọc `<en>...</en>`, AudioWorklet giữ cao độ 0.75x–2.0x |
| NFR-008 | Part Duration Bound | Giới hạn độ dài mỗi tệp audio stream cho bài dài để tránh tải nặng | `100%` parts `<= 30 phút` (`101` parts trên `80` bài, cắt sạch tại ranh giới `H2`) |
| NFR-009 | Security & Secret Hygiene | Không lộ API key LLM hoặc tuyệt đối không ghi đè/rò rỉ `.env` vào Git & Spec | `0` API keys trong repo, specs, hoặc logs |

---

## 4. Deduplicated & Consolidated

- Hợp nhất toàn bộ đặc tả từ `openspec/research/vietnamese-bilingual-tts-streaming/` và các chốt thảo luận trong `brainstorm_notes.md`:
  - Giữ **VieNeu-TTS-v3-Turbo (Apache 2.0, 48 kHz, `sea-g2p`)** làm engine chính duy nhất cho offline batch synthesis (đã chứng minh vượt trội `F5-TTS-VN` về độ ổn định 4 GB VRAM và ngang ngửa `ViZipvoice` với lợi thế natively built-in `<en>...</en>` + 25 preset voices).
  - Loại bỏ phương án dual-aligner / `Qwen3-ForcedAligner-0.6B` sau **Spike 0**: chứng minh thực tế `Qwen3-ForcedAligner-0.6B` thiếu tiếng Việt và văng `CUDA out of memory` (`3.38 GB` trên GTX 1650), chuẩn hóa về **duy nhất `torchaudio MMS_FA` theo chunk** (`RTF 0.033`, hỗ trợ 116/116 token Việt–Anh).
  - Thống nhất giữ `EngineRouter` (`../research_docs/.vitepress/tts/engine-router.ts`) làm lớp fallback live cho các bài chưa generate hoặc lỗi stream thay vì xóa bỏ hệ thống cũ.

---

## 5. Enriched Domain Requirements

- **FR-016 (`.gitignore` hardening)**: Phát hiện trực tiếp tại thư mục gốc `../research_docs/` đã tồn tại `.env` và `.env.production` trong khi `.gitignore` chưa chặn `.env*` — bắt buộc bổ sung trước khi thêm cấu hình `OPENAI_API_KEY`.
- **FR-017 (IndexedDB & Range Error Resilience)**: `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` hiện chỉ cache segment WAV/MP3 nhỏ; cần cơ chế LRU riêng cho manifest/seek-index/opus chunks và xử lý trường hợp proxy/CDN stripping header `Accept-Ranges` hoặc trả `416`.
- **FR-018 (VitePress SSR Guard & Worker Bundling)**: `../research_docs/.vitepress/config.mts` (L50) hiện dùng `ssr.noExternal` cho các gói TTS cũ; mọi code `AudioWorklet` / `Worker` / `ogg-opus-decoder` phải được bọc guard client-side để `vitepress build` SSG trong CI GitHub Actions Node 24 không crash lúc render tĩnh.

---

## 6. Assumptions

- ⚠️ Assumption: Người dùng có sẵn OpenAI-compatible LLM endpoint ổn định (qua `.env`) khi chạy batch cho 80 bài; nếu endpoint bị gián đoạn giữa chừng, checkpoint + backward small NLP fallback đảm bảo pipeline vẫn hoàn thành không hỏng dữ liệu.
- ⚠️ Assumption: GitHub Pages tiếp tục hỗ trợ `Accept-Ranges: bytes` (`206 Partial Content`) cho file `.opus` tĩnh trong `public/audio/`; nếu sau này tổng audio `> 500–800 MB` (nhiều bài mới hoặc tăng bitrate), chuyển `baseUrl` trong `audio-manifest.json` v2.1 trỏ sang Cloudflare R2 có bật CORS `GET`/`Range`.
- ⚠️ Assumption: Các thiết bị đọc của người dùng là trình duyệt hiện đại (Chromium/Firefox/Safari >= 16.4) hỗ trợ `AudioWorklet` và `WebAssembly`.

---

## 7. Quality Score

| Tiêu chí | Điểm | Notes |
|----------|:----:|-------|
| Clarity | 24/25 | Tách rõ 2 sub-systems, xác định rõ tên voices, bitrate, LUFS, schema v2.1 |
| Completeness | 24/25 | Bao phủ cả 80 bài, 10 bài `> 30m` → 101 parts, `intro_dialogue`, fallback NLP, VitePress SSR & `.gitignore` |
| Consistency | 24/25 | Thống nhất kết quả thực đo Spike 0 (`MMS_FA` thay `Qwen3`, ONNX `fp32` thay `int8`, sequential VRAM release) |
| Testability | 23/25 | Đã có metric Spike 0 (`RTF`, `VRAM`, `LUFS`, `bytes/min`), kiểm thử build Node 24 + Playwright UI verification |
| **Tổng** | **95/100** | Đạt chuẩn đi thẳng vào `/wf_openspec` |

---

## 8. Issues & Risks

- 🟢 **Resolved by Spike 0 — `Qwen3-ForcedAligner-0.6B` không khả dụng**: Không hỗ trợ tiếng Việt và OOM (`3.38 GB` allocated) trên GTX 1650 `3.63 GiB`. Đã chốt dùng **`torchaudio MMS_FA`** (`RTF 0.033`, `116/116` tokens).
- 🟡 **Python Dependency Conflict (`soe-vinorm` vs `vieneu`)**: PyPI metadata cho thấy `soe-vinorm 0.3.2` ghim `onnxruntime<1.20.0` và `numpy<2.0.0`, xung đột trực tiếp với `vieneu 3.8.7` (`onnxruntime>=1.20.0`). **Giải pháp**: Dùng regex/phonotactics + từ điển + LLM làm đường chính, hoặc chạy `soe-vinorm` qua subprocess `uv` tách riêng nếu cần ở chế độ backward NLP.
- 🟡 **`MMS_FA` VRAM Spike trên Audio Dài**: Ở Spike 0, clip `36.09s` làm peak VRAM của `MMS_FA` đạt `2,628.8 MiB` (`2,772 MiB` reserved) do `Wav2Vec2` attention. **Giải pháp**: Căn chỉnh `MMS_FA` theo từng block utterance (`<= 25–30s`) thay vì cả file `30 phút` để giữ peak VRAM `< 2.2 GiB`.
- 🟡 **Peak Clipping khi ghép `-16 LUFS` 1 pha**: `pyloudnorm` xuất hiện cảnh báo `Possible clipped samples` trước khi soft-limit `0.891` (-1.0 dBFS), làm LUFS thực sau ghép đạt `-17.66 LUFS`. **Giải pháp**: Chuyển bước chuẩn hóa sang `ffmpeg loudnorm` 2-pass (`I=-16:TP=-1.5:LRA=11`) hoặc soft-clipping `tanh`/limiter trước chuẩn hóa cuối.
- 🟡 **Git Repo Bloat khi lưu 254–333 MB `.opus` trong Git**: Dù nằm dưới giới hạn GitHub Pages 1 GB, clone lịch sử Git sẽ nặng dần. **Giải pháp**: Hỗ trợ ngay field `baseUrl` trong `audio-manifest.json` v2.1 để đặt `.opus` vào R2 hoặc giữ repo sạch bằng `24 kbps` VBR (~254 MB).

---

## 9. Open Questions

- Không còn câu hỏi mở chặn pha `/wf_openspec` (cả **Spike 0** lẫn **Schema nâng cấp `audio-manifest.json` v2.1** đã được xác nhận và kiểm chứng thực nghiệm).

---

## 10. DETECTED SCOPE
<!-- STRUCTURED_MARKER: DO NOT MODIFY section name or sub-headers -->

### 10.1 Domain
Offline Bilingual TTS Audio Pipeline & VitePress Wasm Audio Streaming (`../research_docs/.vitepress/tts/`, `../research_docs/.vitepress/theme/`, `../research_docs/.vitepress/config.mts`, `../research_docs/server/`, `../research_docs/api/`)

### 10.2 Flow Type
Command

### 10.3 Candidate Services
- `EngineRouter` & `TTSEngine` implementations: `../research_docs/.vitepress/tts/engine-router.ts`, `../research_docs/.vitepress/tts/types.ts`, `../research_docs/.vitepress/tts/engines/*.ts`
- `TextPreprocessor` (`TECH_DICTIONARY`, `bilingual-handler`, `normalizer`, `text-extractor`): `../research_docs/.vitepress/tts/preprocessing/*.ts`
- `TTSCache` (IndexedDB): `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts`
- `TTSPlayer` & VitePress Theme: `../research_docs/.vitepress/theme/components/TTSPlayer.vue`, `../research_docs/.vitepress/theme/Layout.vue`, `../research_docs/.vitepress/config.mts`
- `ServerProxy / OfflinePythonPipeline` (`server/` mới cho batch pipeline): `../research_docs/server/tts_synthesize.py`, `../research_docs/server/edge-tts-proxy.mjs`

### Detection Evidence
- `../research_docs/.vitepress/tts/types.ts` L3–67 (`TTSEngine`, `TTSRequest`, `TTSResult`, `TTSConfig`, `TextSegment`, `TTSCacheEntry`)
- `../research_docs/.vitepress/tts/engine-router.ts` L14–125 (`EngineRouter`, fallback ranking)
- `../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts` L4–194 (`TECH_DICTIONARY`, `expandAbbreviations`)
- `../research_docs/.vitepress/tts/preprocessing/bilingual-handler.ts` L436–502 (`handleBilingualText`)
- `../research_docs/.vitepress/theme/components/TTSPlayer.vue` L1–437 (`play`, `readSegment`, `playAudio`, `highlightSegment`)
- `../research_docs/.vitepress/config.mts` L6, L50 (`base: '/research_docs/'`, `ssr.noExternal`)
- `../research_docs/package.json` L8–32 (`vitepress ^1.6.4`, `@realtimex/piper-tts-web`, `edge-tts-universal`)
- `../research_docs/.github/workflows/deploy.yml` L1–45 (Node 24 CI `npm run docs:build` → GitHub Pages)

### 10.4 External Integrations
- OpenAI-compatible LLM Endpoint (`.env`: `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`)
- HuggingFace Local Models (`pnnbao-ump/VieNeu-TTS-v3-Turbo`, `OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano`, `torchaudio MMS_FA`)
- GitHub Pages Static Hosting / Optional Cloudflare R2 Storage (`Accept-Ranges: bytes` / `206 Partial Content`)
- Browser Web APIs (`Web Worker`, `AudioWorklet`, `IndexedDB`, `ogg-opus-decoder`, `@soundtouchjs/audio-worklet`)

### 10.5 Required Modules
- `audio-pipeline` (Python 3.12 `uv` CLI + Markdown AST + LLM/NLP Preprocessor + VieNeu TTS + MMS_FA + Opus Seek-Index Builder)
- `vitepress-tts-block-plugin` (Markdown `data-tts-block` renderer plugin)
- `wasm-opus-player` (`RangeStreamer` + `OpusDecoderWorker` + `RingBufferAudioWorklet` + `@soundtouchjs/audio-worklet`)
- `tts-player-ui` (nâng cấp `TTSPlayer.vue` hỗ trợ `parts[]`, `intro_dialogue`, click-to-seek, fallback `EngineRouter`)

---

## 11. Transaction Flow Detail

### Flow 1 — Offline Batch Audio Generation (`Command`)
| Step | Actor | Action | System |
|------|-------|--------|--------|
| 1 | Author | Chạy CLI Python sinh audio cho 1 bài hoặc toàn bộ 80 bài `.md` | Parse Markdown AST, gắn `blockId`, chia bài `> 30 phút` tại ranh giới `H2` thành `parts[]` (`101` parts) |
| 2 | Pipeline → LLM / NLP | Gửi văn bản block + Glossary tới OpenAI-compatible API (hoặc fallback NLP nhỏ) | Sinh `<en>...</en>` tags, mở rộng viết tắt ngữ cảnh (`120 TPS`, `CAP`), sinh `intro_dialogue` 2 giọng (~20–30s) |
| 3 | Pipeline (GPU/ONNX) | Chạy `VieNeu-TTS-v3-Turbo` theo giọng cấu trúc (`Nam` ↔ `Nữ`), `batch_size <= 8` | Xuất audio 48 kHz từng utterance, chuẩn hóa `-16.0 LUFS`, rồi giải phóng VRAM (`free_cuda()`) |
| 4 | Pipeline (Align & Pack) | Chạy `torchaudio MMS_FA` theo block + ghép im lặng 450–800ms + `ffmpeg libopus` | Xuất `.opus` (`24/32 kbps`), `seek-index.json`, `timestamps.json` (`blockId: null` cho intro), và cập nhật `audio-manifest.json` v2.1 |

### Flow 2 — Client Wasm HTTP Range Streaming (`Query`)
| Step | Actor | Action | System |
|------|-------|--------|--------|
| 1 | Reader | Mở bài viết trên VitePress và bấm nút Play (hoặc chọn `Part N`) | Player đọc `audio-manifest.json` v2.1, `seek-index.json`, `timestamps.json` (fallback `EngineRouter` nếu chưa có) |
| 2 | Wasm Player | Yêu cầu Ogg Header + `15–30s` đầu tiên qua HTTP `Range` | Web Worker `ogg-opus-decoder` giải mã ra PCM 48 kHz đẩy vào `AudioWorklet` + `@soundtouchjs/audio-worklet` |
| 3 | Reader / Sync | Nghe tiếp hoặc tua nhanh (`0.75x–2.0x`) / click vào đoạn văn bất kỳ | Worker prefetch range kế tiếp hoặc tính `byteOffset` từ `seek-index.json`; UI hiển thị badge `intro_dialogue` hoặc highlight `[data-tts-block]` tương ứng |

---

## 12. Traceability Matrix

| FR-ID | Source | Spec Section | Affected File / Component | Status |
|-------|--------|-------------|--------------------------|--------|
| FR-001 | Brainstorm / Corpus | Markdown AST & H2 `<=30m` Split | `../research_docs/scripts/audio_pipeline/markdown_ast.py` (new) | Mapped |
| FR-002 | User Req #3–4 | LLM + Contextual Tech Glossary | `../research_docs/scripts/audio_pipeline/preprocessor.py`, `glossary.yaml` | Mapped |
| FR-003 | User Req #4–5 | 2-Voice `intro_dialogue` Generator | `../research_docs/scripts/audio_pipeline/intro_generator.py` | Mapped |
| FR-004 | User Req #3 | Backward Small NLP Fallback | `../research_docs/scripts/audio_pipeline/nlp_fallback.py` (kế thừa `tech-dictionary.ts`) | Mapped |
| FR-005 | Brainstorm / Spike 0 | `VieNeu-TTS-v3-Turbo` Multi-Voice | `../research_docs/scripts/audio_pipeline/tts_engine.py` | Mapped |
| FR-006 | Spike 0 Telemetry | Sequential 4GB VRAM + ONNX `fp32` Fallback | `../research_docs/scripts/audio_pipeline/runner.py` | Mapped |
| FR-007 | Spike 0 Decision | `torchaudio MMS_FA` Bilingual Alignment | `../research_docs/scripts/audio_pipeline/aligner.py` | Mapped |
| FR-008 | Brainstorm / Spike 0 | Per-turn `-16.0 LUFS` Two-Pass Normalization | `../research_docs/scripts/audio_pipeline/audio_stitcher.py` | Mapped |
| FR-009..010 | User Req #5 / Tech Spec | Opus + `seek-index` + `timestamps` + `manifest v2.1` | `../research_docs/scripts/audio_pipeline/opus_packager.py`, `public/audio/` | Mapped |
| FR-011 | Tech Spec | VitePress `data-tts-block` Plugin | `../research_docs/.vitepress/config.mts`, `.vitepress/plugins/tts-block-ids.ts` | Mapped |
| FR-012..013 | User Req #1 / Tech Spec | Range Streamer + Opus Worker + AudioWorklet + SoundTouch | `../research_docs/.vitepress/tts/streaming/*` (new) | Mapped |
| FR-014 | Research / Brainstorm | `TTSPlayer.vue` v2.1 (`parts[]`, `intro_dialogue`, fallback) | `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | Mapped |
| FR-015 | User Req #4 | Migration & Consolidation | Toàn bộ change tập trung dưới `../research_docs/` sau `/wf_openspec` | Mapped |
| FR-016..018 | Pre-OpenSpec Enriched | `.gitignore` `.env`, Cache LRU Range, VitePress SSR Guard | `../research_docs/.gitignore`, `.env.example`, `indexeddb-cache.ts`, `config.mts` | Mapped |

---

## 13. Suggested Split & Phased Execution Plan

Vì tính chất `EXTEND-SPLIT` đi qua hai runtime tách biệt (Python GPU/CLI offline & TypeScript/Wasm/VitePress frontend), quá trình `/wf_openspec` nên tách specification và tasks thành **2 Change / Sub-phases nối tiếp** cùng dùng chung một hợp đồng **`audio-manifest.json` Schema v2.1**:

1. **Change / Track 1 — `offline-bilingual-tts-pipeline` (Python `uv` + Spike 0 hardened)**:
   - Thiết lập cấu trúc CLI `audio-pipeline`, `.gitignore`/`.env.example`, Markdown AST + H2 `<=30m` splitter, LLM + Contextual Glossary + backward NLP fallback, `VieNeu-TTS-v3-Turbo` sequential VRAM + `MMS_FA` chunked aligner + two-pass `-16 LUFS` + Ogg Opus `seek-index.json` / `timestamps.json` / `audio-manifest.json` v2.1, kèm unit/golden test trên `guides/rag_kag_evaluation_guide.md` và `papers/06_cluster_aware_anomaly.md`.
2. **Change / Track 2 — `wasm-opus-streaming-player` (VitePress + Wasm Worker + UI)**:
   - Cài đặt VitePress remark/markdown-it plugin `data-tts-block`, `RangeFetcher`, Web Worker `ogg-opus-decoder`, `AudioWorklet` + `@soundtouchjs/audio-worklet`, nâng cấp `TTSPlayer.vue` (chọn Part 1..N, badge `intro_dialogue` `blockId: null`, highlight/seek theo `timestamps.json`, fallback `EngineRouter`), verify `npm run docs:build` và kiểm thử Playwright trình duyệt thực tế.
