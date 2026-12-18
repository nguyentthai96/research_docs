---
type: technical_spec
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
target_repo: ../research_docs
status: phase_6_complete
---

# Đặc tả kỹ thuật: Bilingual Vietnamese–English TTS & Client Wasm Streaming

> Technical specification chi tiết cho `../research_docs` — thiết kế sẵn sàng để AI Agent triển khai ngay ở giai đoạn kế tiếp mà không cần đoán kiến trúc.

---

## 1. Tổng quan hệ thống (System Overview)

### 1.1 Kiến trúc tổng thể

Hệ thống gồm **2 phân hệ tách biệt (Offline Generation ↔ Client Streaming)**:
1. **Offline Pre-Generation Pipeline (Python CLI trên Mac M1 / PC GPU)**: Biến đổi bài viết Markdown → Chuẩn hóa song ngữ Anh–Việt (`PolyNorm` + `<en>...</en>`) → Tổng hợp 48 kHz qua `VieNeu-TTS-v3-Turbo` → Khớp mốc chữ qua `Qwen3-ForcedAligner-0.6B` / `MMS-FA` → Nén 1 luồng **Ogg Opus (24–32 kbps)** liên tục kèm chỉ mục **Ogg Page (`seek-index.json`)**.
2. **Client JS + WebAssembly Streaming Player (VitePress `.vitepress/tts/`)**: Tải phân mảnh qua **HTTP `Range`** theo sliding window → Giải mã liên tục trong Web Worker bằng **`ogg-opus-decoder` (Wasm 114.9 KiB)** → Giữ cao độ qua **`@soundtouchjs/audio-worklet` (WSOLA)** trong `AudioWorklet` → Tô sáng đồng bộ DOM theo `timestamps.json`.

```mermaid
graph TB
    subgraph LocalMachine["🖥️ Offline Pre-Gen Pipeline (Mac M1 16-24GB / PC NVIDIA GPU)"]
        MD["📄 Markdown Docs<br/>(../research_docs/*.md)"] --> Parser["1. Markdown AST Parser<br/>(Deterministic blockId)"]
        Parser --> TN["2. Dual-Stage TN + &lt;en&gt; Tagging<br/>(PolyNorm LLM + Edit Guardrail)"]
        TN --> Chunker["3. Clause Chunker<br/>(Preserve &lt;en&gt;, Add Pause Cues)"]
        Chunker --> TTS["4. VieNeu-TTS v3-Turbo<br/>(sea-g2p + ONNX fp32/MPS / CUDA + Master Prompt)"]
        TTS --> DSP["5. Room-Tone Stitcher<br/>(Raised-cosine + -16 LUFS)"]
        DSP --> Aligner["6. Forced Aligner<br/>(Qwen3-FA-0.6B / MMS-FA)"]
        DSP --> OpusEnc["7. Continuous Ogg-Opus Encoder<br/>(24-32 kbps + Ogg Page Indexer)"]
    end

    subgraph StaticStorage["🌐 Hybrid Static Storage"]
        OpusEnc --> Assets[("public/audio/ (GitHub Pages)<br/>hoặc Cloudflare R2 CDN<br/>.opus + .seek.json + .timestamps.json")]
        Aligner --> Assets
    end

    subgraph ClientBrowser["🎧 VitePress Browser Client (Chrome / Safari iOS 16-18+ / Firefox)"]
        Assets -->|"HTTP 206 Range<br/>(Sliding Prefetch N=2-3)"| Fetcher["RangeStreamFetcher<br/>(+ AbortController)"]
        Fetcher <--> IDB[("IndexedDB LRU Cache<br/>150 MB Cap")]
        Fetcher --> Worker["Web Worker:<br/>ogg-opus-decoder (Wasm ~115 KiB)"]
        Worker -->|"Transferable Float32Array PCM"| Worklet["AudioWorklet Pipeline:<br/>RingBufferNode -> SoundTouchNode"]
        Worklet -->|"hoặc Native <audio> (Safari 18.4+ BG)"| Speaker["🔊 AudioContext / MediaSession"]
        Assets -->|"timestamps.json"| Sync["DOM Highlighter<br/>(.tts-reading + Smart Scroll)"]
    end
```

### 1.2 Technology Stack

| Layer | Technology | Version / Spec | Ghi chú |
|-------|-----------|----------------|---------|
| **Local TTS Engine** | `vieneu` (`VieNeu-TTS-v3-Turbo` / `v3-Nano`) + `sea-g2p` | Apache 2.0 (48 kHz / 24 kHz) | Mac M1: ONNX `fp32` torch-free / PyTorch MPS (`int8` chỉ dùng cho x86 AVX-512/AVX-VNNI); PC GPU: PyTorch + CUDA Graphs |
| **Text Normalization** | Local/API LLM (`PolyNorm` pattern) + Regex Guardrail | JSON schema + difflib verify | Fallback sang deterministic normalizer nếu fail guardrail |
| **Forced Aligner** | `Qwen3-ForcedAligner-0.6B` (Primary) / `torchaudio MMS_FA` (Fallback) | PyTorch MPS/CUDA/CPU | Hỗ trợ mixed-script Việt–Anh |
| **Audio Packaging** | `ffmpeg` (`libopus`) + Python `mutagen` / Ogg Page Parser | Ogg Opus VBR 24–32 kbps @ 48 kHz | 1 continuous stream/bài, index mỗi ~20–30 giây |
| **Client Wasm Decoder** | `ogg-opus-decoder` (`eshaz/wasm-audio-decoders`) | ~114.9 KiB minified inline Wasm (MIT) | Web Worker, **không cần `SharedArrayBuffer`** |
| **Client DSP & Audio** | Web Audio API (`AudioWorkletNode`) + `@soundtouchjs/audio-worklet` (MPL-2.0) | WSOLA time-stretching | Giữ cao độ 0.5x–2.0x; hỗ trợ resample 44.1kHz nếu OS không cấp 48kHz; fallback `<audio>` cho Safari 18.4+ background |
| **Client Cache** | IndexedDB (`TTSCache` nâng cấp sang `SegmentCache`) | `navigator.storage.estimate()` | LRU cap 150 MB, lưu chunk nén `.opus` |
| **Frontend Host** | VitePress `^1.6.4` + Vue 3 + TypeScript | GitHub Pages / Cloudflare R2 | Static build (`../research_docs/.vitepress/dist`) |

### 1.3 Dependencies & Integrations

| Dependency | Type | Purpose | Interface |
|-----------|------|---------|-----------|
| `../research_docs/.vitepress/tts/preprocessing/text-extractor.ts` | Internal | Chia block văn bản trên DOM VitePress | Đồng bộ quy tắc tạo `blockId` giữa DOM & CLI Markdown parser |
| `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` | Internal | Cache audio tại trình duyệt | Nâng cấp schema lưu compressed Ogg segments |
| `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | Internal | Giao diện người dùng player | Kết nối `WasmStreamPlayer` engine mới |
| Cloudflare R2 / GitHub Pages | External | Phục vụ file tĩnh & HTTP `206` Range | HTTP GET + CORS (`Range`, `Content-Range`, `Accept-Ranges`) |

---

## 2. Lược đồ dữ liệu (Data Schema)

> Vì `../research_docs` là hệ thống static site không dùng RDBMS server-side, dữ liệu được chuẩn hóa dưới dạng **JSON Schemas tĩnh** (trong repo/CDN) và **IndexedDB Object Stores** (trên trình duyệt).

### 2.1 Entity-Relationship Diagram

```mermaid
erDiagram
    AUDIO_MANIFEST {
        string version
        string defaultBaseUrl
        timestamp generatedAt
    }
    ARTICLE_AUDIO_ENTRY {
        string slug PK
        string contentHash
        string storage "local | r2"
        string baseUrl
        string opusUrl
        string seekIndexUrl
        string timestampsUrl
        string voiceId
        int bitrateKbps
        float durationSec
        int totalBytes
        int totalSegments
    }
    SEEK_INDEX {
        string slug FK
        int sampleRate "48000"
        int preSkipSamples
        int headerEndByte
        string headerBase64 "OpusHead + OpusTags"
        int totalSegments
    }
    SEEK_SEGMENT {
        int index PK
        float startTimeSec
        float endTimeSec
        int startByte
        int endByte
        bigint granulePos
    }
    TIMESTAMPS_MAP {
        string slug FK
        float durationSec
    }
    TIMESTAMP_CUE {
        int cueId PK
        string blockId "DOM anchor hash"
        string type "heading | paragraph | list_item"
        float startTimeSec
        float endTimeSec
        string displayText
        json words "Optional [[text,s,e]]"
    }
    GENERATION_REPORT {
        string slug PK
        timestamp runAt
        string backend
        float rtf
        int warningsCount
        json failedChunks
    }
    IDB_AUDIO_SEGMENT_CACHE {
        string cacheKey PK "slug:contentHash:segIdx"
        string slug
        int segmentIndex
        arraybuffer opusBytes
        int sizeBytes
        timestamp lastAccessedAt
    }

    AUDIO_MANIFEST ||--o{ ARTICLE_AUDIO_ENTRY : "indexes"
    ARTICLE_AUDIO_ENTRY ||--|| SEEK_INDEX : "has byte map"
    SEEK_INDEX ||--|{ SEEK_SEGMENT : "contains"
    ARTICLE_AUDIO_ENTRY ||--|| TIMESTAMPS_MAP : "has text sync"
    TIMESTAMPS_MAP ||--|{ TIMESTAMP_CUE : "contains"
    ARTICLE_AUDIO_ENTRY ||--o| GENERATION_REPORT : "audited by"
    ARTICLE_AUDIO_ENTRY ||--o{ IDB_AUDIO_SEGMENT_CACHE : "cached in browser"
```

### 2.2 Chi tiết JSON Schemas & IndexedDB Stores

#### File 1: `audio-manifest.json`
| Field | Type | Constraint | Default | Mô tả |
|-------|------|-----------|---------|--------|
| `version` | `string` | Required | `"2.0"` | Phiên bản schema manifest |
| `defaultBaseUrl` | `string` | Required | `"/research_docs/audio/"` | URL gốc mặc định khi entry không ghi đè |
| `generatedAt` | `string` | ISO-8601 UTC | - | Thời điểm cập nhật manifest gần nhất |
| `articles` | `Record<string, ArticleAudioEntry>` | Required | `{}` | Map theo `page.filePath` (bỏ `.md`, vd `"guides/redis_deep_dive"`, tương thích VitePress `rewrites`) |
| `articles[slug].contentHash` | `string` | Required, 16 hex | - | SHA-256 phần prose để phát hiện bài cần re-generate |
| `articles[slug].storage` | `"local" \| "r2"` | Required | `"local"` | Nơi lưu file audio vật lý |
| `articles[slug].baseUrl` | `string \| null` | Optional | `null` | Override CDN URL riêng cho từng bài (hybrid tiering) |
| `articles[slug].opusUrl` | `string` | Required | `"<flat-slug>.opus"` | Đường dẫn tương đối tới file `.opus` |
| `articles[slug].seekIndexUrl` | `string` | Required | `"<flat-slug>.seek.json"` | Đường dẫn tương đối tới file `.seek.json` |
| `articles[slug].timestampsUrl` | `string` | Required | `"<flat-slug>.timestamps.json"` | Đường dẫn tương đối tới file `.timestamps.json` |
| `articles[slug].voiceId` | `string` | Required | - | ID giọng đọc/prompt sử dụng (vd `"hoaimy-bilingual-v1"`) |
| `articles[slug].bitrateKbps` | `number` | Required | `24` | Bitrate nén Opus (24 hoặc 32) |
| `articles[slug].durationSec` | `number` | Required, > 0 | - | Tổng thời lượng audio (giây) |
| `articles[slug].totalBytes` | `number` | Required, > 0 | - | Tổng dung lượng file `.opus` (bytes) |
| `articles[slug].totalSegments` | `number` | Required, > 0 | - | Tổng số Ogg-Page segments |

#### File 2: `<slug>.seek.json`
| Field | Type | Constraint | Mô tả |
|-------|------|-----------|--------|
| `slug` | `string` | Required | Slug bài viết (vd `"guides/redis_deep_dive"`) |
| `sampleRate` | `number` | Fixed `48000` | Chuẩn mẫu nội bộ của Opus |
| `preSkipSamples` | `number` | Required (thường `312`) | Số sample priming cần bỏ ở đầu luồng |
| `headerEndByte` | `number` | Required | Vị trí byte kết thúc 2 page đầu (`OpusHead` + `OpusTags`) |
| `headerBase64` | `string` | Required | Nội dung Base64 của `0..headerEndByte` (~150–400 bytes), nạp ngay vào Worker để không tốn HTTP request lấy header lúc seek |
| `totalSegments` | `number` | Required, > 0 | Số lượng phần tử trong `segments[]` |
| `segments` | `SeekSegment[]` | Required | Danh sách segment theo biên Ogg Page (mỗi ~20–30 giây) |
| `segments[i].index` | `int` | `0..N-1` | Thứ tự segment |
| `segments[i].startByte` / `endByte` | `int` | Inclusive HTTP `Range` | Dải byte tương ứng (`Range: bytes={startByte}-{endByte}`) |
| `segments[i].startTimeSec` / `endTimeSec` | `float` | Monotonic | Thời gian chính xác từ `granulePos / 48000` |
| `segments[i].granulePos` | `number` | Integer >= 0 | Opus granule position kết thúc segment tại 48 kHz |

#### File 3: `<slug>.timestamps.json`
| Field | Type | Constraint | Mô tả |
|-------|------|-----------|--------|
| `slug` | `string` | Required | Slug bài viết |
| `durationSec` | `float` | Required, > 0 | Tổng thời lượng audio đồng bộ |
| `cues` | `TimestampCue[]` | Required | Danh sách mốc câu/đoạn để tô sáng DOM |
| `cues[i].cueId` | `int` | Sequential `0..M-1` | Định danh cue tăng dần |
| `cues[i].blockId` | `string` | Required | Hash `fnv1a(tag + ":" + normalizeWhitespace(rawText).slice(0, 64))` tính **trước** bước đổi `"Mục "` và `mergeShortSegments` |
| `cues[i].type` | `"heading" \| "paragraph" \| "list_item"` | Required | Loại khối DOM mục tiêu |
| `cues[i].startTimeSec` / `endTimeSec` | `float` | Required | Mốc bắt đầu & kết thúc của câu/đoạn từ Forced Aligner |
| `cues[i].displayText` | `string` | Required | Đoạn text hiển thị gốc trên DOM (chỉ dùng so khớp, không `v-html`) |
| `cues[i].words` | `Array<[string, number, number]>` | Optional | Tuple `[text, tStart, tEnd]` ánh xạ về từ gốc nếu bật highlight từng từ |

#### File 4: `generation_report.json` (Local CLI Audit)
| Field | Type | Constraint | Mô tả |
|-------|------|-----------|--------|
| `slug`, `runAt`, `backend`, `rtf` | `string` / `float` | Required | Metadata lần chạy `pnpm tts:generate` (vd `onnx-fp32-m1`, `cuda`) |
| `warningsCount`, `failedChunks` | `int` / `array` | Required | Danh sách chunk fail sanity check sau 2 lần retry (phục vụ `UC-001 EF-001`) |

#### IndexedDB Store: `tts-opus-segments` (DB `research-docs-audio-v2`)
| Column / KeyPath | Type | Index | Mô tả |
|------------------|------|-------|--------|
| `cacheKey` (PK) | `string` | Unique | `${slug}:${contentHash}:${segmentIndex}` |
| `slug` | `string` | `idx_slug` | Slug bài viết phục vụ xóa cache theo từng bài |
| `segmentIndex` | `int` | - | Chỉ số segment |
| `opusBytes` | `ArrayBuffer` | - | Dữ liệu byte nén thô của segment (chỉ ~60–120 KB/chunk) |
| `sizeBytes` | `number` | - | Kích thước phục vụ tính LRU quota |
| `lastAccessedAt` | `number` | `idx_last_accessed` | Epoch ms phục vụ xóa 20% entries cũ nhất khi vượt 150 MB |

---

## 3. Luồng dữ liệu (Data Flow)

### 3.1 Data Flow Diagram — Level 0 (Context)

```mermaid
graph LR
    Author["👤 Content Author"] -->|"1. Markdown + Master Voice"| GenCLI["⚙️ Offline Pre-gen CLI"]
    GenCLI -->|"2. .opus + .seek.json + .timestamps.json"| RepoStorage[("📦 Git Repo / R2 Bucket")]
    RepoStorage -->|"3. Metadata + HTTP 206 Byte Ranges"| WebPlayer["🎧 Client Wasm Streaming Player"]
    Reader["👤 Reader"] -->|"4. Play / Seek / Speed / Click-to-Read"| WebPlayer
    WebPlayer -->|"5. Gapless Audio + DOM Highlight"| Reader
```

### 3.2 Data Flow Diagram — Level 1 (Client Wasm Streaming & Sliding Window)

```mermaid
graph TB
    subgraph Network["1. Transport & Cache"]
        M["audio-manifest.json + seek.json"] --> Scheduler["Prefetch Scheduler<br/>(Lookahead N=2-3 segments)"]
        Scheduler -->|"Cache Hit"| IDB[("IndexedDB SegmentCache")]
        Scheduler -->|"Cache Miss: Range bytes=a-b"| CDN["GitHub Pages / R2 CDN"]
        CDN -->|"Store compressed"| IDB
    end

    subgraph Decode["2. Web Worker (Off-Main-Thread)"]
        IDB -->|"Compressed Ogg Pages"| Parser["Header Injector<br/>(Prepends OpusHead+OpusTags on Seek)"]
        Parser --> Wasm["ogg-opus-decoder (Wasm ~115 KiB)<br/>Continuous State"]
    end

    subgraph AudioOut["3. AudioWorklet Pipeline (Real-time Thread, No SharedArrayBuffer)"]
        Wasm -->|"MessagePort Transferable Float32Array"| RingBuf["Worklet Circular RingBuffer<br/>(Max 3 decoded segments, 48kHz->ctxRate)"]
        RingBuf --> WSOLA["SoundTouch WSOLA WorkletNode<br/>(Tempo 0.5x-2.0x, Pitch=1.0)"]
        WSOLA --> Out["AudioContext Output"]
    end

    subgraph SyncUI["4. UI Synchronization"]
        Out -->|"Sample Clock (elapsedSec)"| BSearch["Binary Search timestamps.json"]
        BSearch --> Highlight["Apply .tts-reading + Smart Scroll"]
    end
```

### 3.3 Data Transformation Rules

| # | Input | Process | Output | Validation Rules |
|---|-------|---------|--------|-----------------|
| 1 | Raw Markdown (`.md`) | Strip fenced code blocks, Mermaid, `<script>`, bare URLs; trích text theo cấu trúc heading/paragraph/list | `DisplayBlock[]` với `blockId` | `blockId = fnv1a(tag + ":" + normalizeWhitespace(rawText).slice(0, 64))` tính **trước** chuẩn hóa `"Mục "` / merge |
| 2 | `DisplayBlock.text` | Dual-Stage TN (`PolyNorm` LLM + Regex Guardrail): chuyển `1M` → `một triệu`, `>= 99.9%` → `lớn hơn hoặc bằng...`, bọc `<en>Kubernetes</en>`; giữ `spanMap` ánh xạ `spokenRange ↔ displayCharRange` | `NormalizedSpan[]` + `spanMap` | Số lượng con số & entity bảo toàn 100%; nếu fail fallback regex |
| 3 | Chuỗi chunk `.wav` (48 kHz) | Trim dead hallucinated silence ngoài breath tail, chèn room-tone `-60 dBFS` (200ms comma / 400ms sentence / 750ms heading), crossfade 20ms, chuẩn hóa `-16 LUFS` | `master.wav` → `ffmpeg -c:a libopus -b:a 24k -vbr on` | Single `OpusHead` packet, true-peak ≤ `-1.0 dBTP` |
| 4 | Ogg Page binary stream | Quét marker `OggS`, đọc header `granule_position`, gom nhóm các pages đạt ngưỡng ~25 giây/segment | `SeekSegment[]` | `seg[k].endByte + 1 === seg[k+1].startByte`; không lỗ hổng byte |
| 5 | Segment `ArrayBuffer` | Đẩy vào `OggOpusDecoder.decode()` trong Worker; khi seek bỏ `skipSamples` đầu tiên; nếu `audioCtx.sampleRate !== 48000` (vd iOS 44.1kHz) thực hiện resample sang `targetSampleRate` trong Worker | `Float32Array` PCM (`targetSampleRate`) | Giải phóng tham chiếu segment cũ ngay sau khi Worklet tiêu thụ hết |

---

## 4. Luồng xử lý (Processing Steps)

### 4.1 Sequence Diagram — UC-002 & UC-003 (Play, Lazy Prefetch & Seek O(1))

```mermaid
sequenceDiagram
    actor Reader
    participant UI as TTSPlayer.vue
    participant Net as RangeFetcher + IDB
    participant Worker as Wasm Decoder Worker
    participant Worklet as AudioWorklet (WSOLA)

    Reader->>UI: Click Play (tại bài viết)
    UI->>Net: Fetch <slug>.seek.json & <slug>.timestamps.json
    Net-->>UI: SeekIndex (headerBase64, segments[]) + Cues
    UI->>Worker: INIT(headerBytes, targetSampleRate) [Load ogg-opus-decoder.wasm]
    UI->>Net: requestSegment(idx=0, Range bytes=headerEnd+1 .. seg0.endByte)
    Note over Net: Song song enqueue prefetch idx=1, 2
    Net-->>Worker: DECODE_SEGMENT(idx=0, opusBytes)
    Worker->>Worker: decode(header + seg[0]) -> Float32Array PCM
    Worker-->>Worklet: PCM_DECODED(pcm.buffer, [pcm.buffer]) [Zero-copy]
    Worklet-->>Reader: Phát âm thanh tức thì (TTFA < 600ms)

    loop Trong khi đang phát Segment k
        UI->>Net: Đảm bảo seg[k+1], seg[k+2] đã sẵn trong IDB/Queue
        Net-->>Worker: DECODE_SEGMENT(idx=k+1) vào cùng decoder instance (0ms gap)
        Worker-->>Worklet: Nạp thêm PCM vào RingBuffer
        UI->>UI: requestAnimationFrame -> Binary Search cues -> Highlight .tts-reading
    end

    Reader->>UI: Kéo Seekbar tới t = 45:10 (hoặc Click đoạn văn)
    UI->>Net: abortPending() [AbortController]
    UI->>Worklet: flushBuffer()
    UI->>UI: Binary Search SeekIndex -> tìm seg[m] & skipSamples
    UI->>Worker: RESET_FOR_SEEK(headerBytes)
    UI->>Net: requestSegment(idx=m) + prefetch(m+1, m+2)
    Net-->>Worker: DECODE_SEGMENT(idx=m, opusBytes, skipSamples)
    Worker->>Worker: decode -> slice(skipSamples) -> PCM
    Worker-->>Worklet: PCM_DECODED(pcm.buffer, [pcm.buffer])
    Worklet-->>Reader: Phát ngay tại 45:10 (< 500ms)
```

### 4.2 Bảng Step xử lý chi tiết

#### UC-001 (Offline Pipeline CLI)

| Step | Component | Action | Input | Output | Error Handling | Ghi chú |
|------|-----------|--------|-------|--------|---------------|---------|
| 1 | `cli.py` | Quét `.md` & kiểm tra SHA-256 | File path, `audio-manifest.json` | Danh sách bài dirty | Skip nếu trùng hash | Hỗ trợ `--force` |
| 2 | `markdown_parser.py` | Phân tách AST bỏ code/Mermaid/table noise | Markdown content | `DisplayBlock[]` | Log nếu bài rỗng | Tạo `blockId` đồng bộ DOM |
| 3 | `text_normalizer.py` | LLM `PolyNorm` + `<en>` tagging + Guardrail | `DisplayBlock[]` | `NormalizedSpan[]` | Fallback regex normalizer | Cache kết quả TN theo hash |
| 4 | `tts_synthesizer.py` | Chunking mệnh đề + `VieNeu-TTS-v3-Turbo` + sanity check | `NormalizedSpan[]`, `master_prompt.wav` | Chunks `.wav` (48kHz) | Retry max 2x bằng split nhỏ hơn; log fail vào `generation_report.json` | Checkpoint từng chunk ra `.tts-cache/` |
| 5 | `audio_stitcher.py` | Trim halo silence + chèn room-tone `-60 dBFS` + `-16 LUFS` | Chunks `.wav` | `master.wav` | Abort nếu clipping | Dùng `pyloudnorm` / `ffmpeg` |
| 6 | `forced_aligner.py` | Căn chỉnh `Qwen3-ForcedAligner-0.6B` / `MMS-FA` + chiếu qua `spanMap` về `displayText` | `master.wav`, `NormalizedSpan[]`, `spanMap` | `<slug>.timestamps.json` | Fallback `MMS_FA` nếu thiếu VRAM | Tính offset theo `blockId` |
| 7 | `opus_packager.py` | Encode `libopus` 24–32k + parser Ogg Page | `master.wav` | `.opus`, `.seek.json` | Check < 90 MB limit | 1 `OpusHead` duy nhất |

### 4.3 State Machine (Client Streaming Player)

```mermaid
stateDiagram-v2
    [*] --> IDLE : Mount TTSPlayer
    IDLE --> LOADING_META : User click Play / Click-to-read
    LOADING_META --> BUFFERING : SeekIndex & Worker ready
    LOADING_META --> LEGACY_FALLBACK : No entry in audio-manifest.json
    LOADING_META --> ERROR : Manifest fetch failed
    BUFFERING --> PLAYING : First PCM chunk pushed to AudioWorklet
    PLAYING --> BUFFERING : RingBuffer underrun (network lag)
    PLAYING --> PAUSED : User click Pause / Space / iOS interrupted
    PAUSED --> PLAYING : User click Play / Space / audioCtx.resume()
    PLAYING --> SEEKING : User scrub seekbar / click paragraph
    PAUSED --> SEEKING : User scrub seekbar / click paragraph
    SEEKING --> BUFFERING : Flush worklet + Fetch target segment
    BUFFERING --> ERROR : 3 retries exhausted
    ERROR --> BUFFERING : User click Retry / window.online
    PLAYING --> ENDED : Last sample played
    ENDED --> IDLE : Reset to 00:00
    PLAYING --> IDLE : Stop / Route change
    PAUSED --> IDLE : Stop / Route change
```

| Transition | From | To | Trigger | Guard Condition | Side Effect |
|-----------|------|-----|---------|----------------|------------|
| Start | `IDLE` | `LOADING_META` | Click Play | Manifest có slug bài | Tạo `AudioContext({ sampleRate: 48000 })` (fallback lấy `ctx.sampleRate`) trong user gesture & lazy-load Wasm Worker |
| Ready to Play | `BUFFERING` | `PLAYING` | Worker trả chunk đầu tiên | `AudioContext.state === 'running'` | Bắt đầu `requestAnimationFrame` sync highlight & đăng ký `navigator.mediaSession` |
| iOS Interrupt | `PLAYING` | `PAUSED` | `audioCtx.onstatechange === 'interrupted'` | Safari iOS bị cuộc gọi / chuyển nền | Tạm dừng đồng hồ phát; nếu bật Safari 18.4+ Background Mode, chuyển sang `<audio src="...opus">` tại `elapsedSec` |
| Network Underrun | `PLAYING` | `BUFFERING` | Worklet báo hết mẫu | Chưa đến cuối bài | Worklet xuất silence `0.0`, UI hiện spinner |
| Scrub / Jump | `PLAYING`/`PAUSED` | `SEEKING` | Seekbar change (debounced 150ms) | `0 <= t <= duration` | `abortController.abort()`, Worklet flush, reset Worker với `headerBase64` |

---

## 5. Luồng màn hình (Screen Flow)

### 5.1 Screen Map (Tích hợp trong VitePress)

```mermaid
graph TD
    DocPage["📄 VitePress Article Page (.vp-doc)"] -->|"Tích hợp dưới/trên trang"| PlayerBar["SCR-001: Sticky Wasm Streaming Bar"]
    DocPage -->|"Hover/Click đoạn văn"| QuickPlay["SCR-002: Inline 'Nghe từ đây' Button"]
    QuickPlay -->|"Trigger UC-003"| PlayerBar
    PlayerBar -->|"Click ⚙ Settings"| SettingsDrawer["SCR-003: Settings & Diagnostics Panel"]
    PlayerBar -->|"Click mục lục audio / cue"| OutlineJump["SCR-004: Heading Jump Popover"]
```

### 5.2 Chi tiết từng Screen / UI State

| Screen ID | Tên | Mục đích | Data hiển thị | User Actions | Navigation |
|-----------|-----|----------|--------------|-------------|-----------|
| `SCR-001` | Sticky Streaming Bar | Điều khiển phát, hiển thị tiến trình thực & seekbar | `currentTime / duration`, `% buffered`, tên heading đang đọc, engine badge (`🎧 HD Opus 24k`) | Play/Pause, Seekbar scrub, Skip ±15s hoặc Prev/Next heading, Speed `0.5x–2.0x`, Minimize | Mở `SCR-003` hoặc `SCR-004` |
| `SCR-002` | Article DOM Highlight & Click-to-Read | Theo dõi chữ đang đọc & nhảy nhanh | CSS highlight `.tts-reading`, nút nổi `"🎯 Quay lại câu đang đọc"` khi user cuộn đi | Click đoạn văn bất kỳ để nghe từ đoạn đó | Điều khiển `SCR-001` seek |
| `SCR-003` | Settings & Cache Panel | Quản lý cache & kiểm soát chất lượng | Dung lượng IndexedDB (`XX MB / 150 MB`), nút bật/tắt Auto-scroll, chọn Storage/Fallback/iOS Background Mode | Xóa cache bài/toàn bộ, Bật/Tắt Auto-scroll, tải file `.opus` offline | Đóng về `SCR-001` |
| `SCR-004` | Heading Jump Popover | Mục lục các tiêu đề kèm mốc thời gian | Danh sách heading trích từ `timestamps.json` (`type === 'heading'`) kèm `startTimeSec` | Chọn một mục tiêu đề để nhảy tức thì | Trigger `UC-003` seek & đóng popover về `SCR-001` |

### 5.3 Wireframe Description (text-based)

```text
SCR-001 + SCR-003 (Expanded Settings):
┌─────────────────────────────────────────────────────────────────────────────┐
│ ⚙ Cài đặt Audio Streaming                                              [×] │
│  • Nguồn phát:   [ 🎧 Pre-gen HD Opus (CDN/Static) ▼ ]                      │
│  • Auto-scroll:  [✓] Tự động cuộn theo câu đang đọc                         │
│  • Cache cục bộ: 42.6 MB / 150 MB (14 bài đã lưu đoạn)    [ Xóa Cache ]     │
│  • Phím tắt:     [Space] Phát/Dừng · [←/→] Tua ±15s · [Esc] Thoát           │
├─────────────────────────────────────────────────────────────────────────────┤
│ ▁▃▅▇▃▁   [ ⏸ ]  [ ↺15s ]  [ ↻15s ]  [ ⏹ ]    12:08 / 28:45                 │
│          [═══════●────────────░░░░░░░──────────] (Buffered 45% | Played 42%)│
│          📖 Mục 2.2: Cơ chế Backpressure & Rate Limiting       [1.25x ▼][⚙]  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Asset & Streaming Contract Specification (Static / Hybrid CDN)

> Không sử dụng REST server động; mọi giao tiếp mạng dùng Static HTTP GET + `206 Partial Content` Range requests.

### 6.1 Endpoint / Asset Map

| # | Method | Path Pattern | Description | Cache-Control | Response |
|---|--------|-------------|-------------|---------------|----------|
| 1 | `GET` | `<base>/audio-manifest.json` | Danh mục các bài viết có audio & URL config | `public, max-age=300` | JSON `ArticleAudioManifest` |
| 2 | `GET` | `<base>/<slug>.seek.json` | Bảng byte offsets & `headerBase64` | `public, max-age=86400, immutable` (theo hash) | JSON `SeekIndex` |
| 3 | `GET` | `<base>/<slug>.timestamps.json` | Bảng tọa độ thời gian khớp DOM `blockId` | `public, max-age=86400, immutable` | JSON `TimestampsMap` |
| 4 | `GET` | `<base>/<slug>.opus` (kèm header `Range: bytes=start-end`) | Luồng dữ liệu Ogg Opus liên tục | `public, max-age=31536000, immutable` | `206 Partial Content` (`audio/ogg`) |

### 6.2 Request / Response chi tiết cho 4 Endpoints

#### 1. `GET /research_docs/audio/audio-manifest.json`
```json
{
  "version": "2.0",
  "defaultBaseUrl": "/research_docs/audio/",
  "generatedAt": "2026-12-17T08:00:00Z",
  "articles": {
    "guides/redis_deep_dive": {
      "contentHash": "a1b2c3d4e5f60718",
      "storage": "local",
      "baseUrl": null,
      "opusUrl": "guides-redis_deep_dive.opus",
      "seekIndexUrl": "guides-redis_deep_dive.seek.json",
      "timestampsUrl": "guides-redis_deep_dive.timestamps.json",
      "voiceId": "hoaimy-bilingual-v1",
      "bitrateKbps": 24,
      "durationSec": 1725.4,
      "totalBytes": 5176200,
      "totalSegments": 69
    }
  }
}
```

#### 2. `GET /research_docs/audio/guides-redis_deep_dive.seek.json`
```json
{
  "slug": "guides/redis_deep_dive",
  "sampleRate": 48000,
  "preSkipSamples": 312,
  "headerEndByte": 247,
  "headerBase64": "T2dnUwACAAAAAAAA...",
  "totalSegments": 69,
  "segments": [
    { "index": 0, "startTimeSec": 0.0, "endTimeSec": 25.02, "startByte": 248, "endByte": 74119, "granulePos": 1201272 },
    { "index": 1, "startTimeSec": 25.02, "endTimeSec": 50.14, "startByte": 74120, "endByte": 152840, "granulePos": 2407032 }
  ]
}
```

#### 3. `GET /research_docs/audio/guides-redis_deep_dive.timestamps.json`
```json
{
  "slug": "guides/redis_deep_dive",
  "durationSec": 1725.4,
  "cues": [
    {
      "cueId": 0,
      "blockId": "h2_8f31a2b9",
      "type": "heading",
      "startTimeSec": 0.0,
      "endTimeSec": 2.45,
      "displayText": "1.1 Kiến trúc Single-Threaded Event Loop của Redis"
    },
    {
      "cueId": 1,
      "blockId": "p_4d19c0e2",
      "type": "paragraph",
      "startTimeSec": 3.20,
      "endTimeSec": 11.84,
      "displayText": "Redis xử lý hàng trăm nghìn request mỗi giây nhờ I/O Multiplexing qua epoll hoặc kqueue."
    }
  ]
}
```

#### 4. `GET /research_docs/audio/guides-redis_deep_dive.opus` (HTTP Range Request — Segment 1)
```http
GET /research_docs/audio/guides-redis_deep_dive.opus HTTP/1.1
Range: bytes=74120-152840
```

**Response (`206 Partial Content`):**
```http
HTTP/1.1 206 Partial Content
Content-Type: audio/ogg
Content-Range: bytes 74120-152840/5176200
Content-Length: 78721
Accept-Ranges: bytes
Access-Control-Allow-Origin: *
Access-Control-Expose-Headers: Content-Range, Accept-Ranges, Content-Length
```

**Xử lý lỗi HTTP:**
| HTTP Status | Nguyên nhân | Client Handling |
|-------------|-------------|-----------------|
| `200 OK` (bỏ qua `Range`) | Proxy trung gian không hỗ trợ Range | Đọc qua `response.body.getReader()` (`ReadableStream`) đẩy dần vào Ogg Page parser trong Worker |
| `416 Range Not Satisfiable` | `seek.json` lệch với file `.opus` mới | Hủy cache metadata `seek.json`, tải lại manifest mới nhất (cache-bust `?v=hash`) |
| `429` / `5xx` / Network Error | Throttle GitHub Pages / mất mạng | Exponential backoff + jitter (`500ms, 1500ms, 3000ms`), giữ Worklet im lặng sạch |

### 6.3 Worker Message Protocol (Main Thread ↔ `opus-decoder.worker.ts`)

```typescript
// Main -> Worker
type WorkerInbound =
  | { type: 'INIT'; headerBytes: ArrayBuffer; targetSampleRate: number }
  | { type: 'DECODE_SEGMENT'; segmentIndex: number; opusBytes: ArrayBuffer; skipSamples?: number }
  | { type: 'RESET_FOR_SEEK'; headerBytes: ArrayBuffer }
  | { type: 'DISPOSE' };

// Worker -> Main (Transferable ArrayBuffer zero-copy; ogg-opus-decoder returns channelData: Float32Array[])
type WorkerOutbound =
  | { type: 'READY' }
  | { type: 'PCM_DECODED'; segmentIndex: number; pcm: Float32Array; sampleRate: number }
  | { type: 'ERROR'; segmentIndex: number; message: string };
```
*(Ghi chú: `OggOpusDecoder.decode()` trả về `channelData: Float32Array[]` ở `48000 Hz`. Worker lấy kênh mono `channelData[0]` (hoặc downmix), cắt `skipSamples` khi seek, resample nếu `targetSampleRate !== 48000`, rồi transfer buffer `pcm.buffer` sang Main/Worklet).*

---

## 7. Security & CORS Considerations

### 7.1 Cloudflare R2 CORS Configuration (Bắt buộc nếu bật R2)
- Khai báo chính xác `AllowedOrigins` (`https://<user>.github.io`, `http://localhost:5173`), `AllowedMethods: ["GET", "HEAD"]`, `AllowedHeaders: ["Range", "Content-Type"]`, `ExposeHeaders: ["Content-Range", "Accept-Ranges", "Content-Length", "ETag"]`.
- **Chặn GitHub Releases URL**: Module `resolveAudioAssetUrl` phải validate từ chối URL chứa `github.com/.../releases/download` vì `302 Redirect` sang S3 sẽ bị trình duyệt chặn CORS.

### 7.2 XSS & Input Sanitization
- Dữ liệu `displayText` trong `timestamps.json` **không bao giờ** render qua `v-html` hoặc `innerHTML`; chỉ dùng để so khớp text node với DOM hiện hữu của VitePress và bật/tắt CSS class `.tts-reading`.
- CLI Offline (`pnpm tts:generate`) không truyền raw text vào shell string (`subprocess` phải dùng list args hoặc Python API trực tiếp, tránh command injection giống rủi ro cũ).

### 7.3 No `SharedArrayBuffer` Dependency
- Không yêu cầu `COOP` / `COEP` headers (vốn không cấu hình natively trên GitHub Pages). Giao tiếp Worker ↔ Main ↔ AudioWorklet dùng hoàn toàn `MessagePort` với **Transferable `ArrayBuffer`** (zero-copy ownership transfer).

---

## 8. Performance Requirements

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Time to First Audio (TTFA, Cache Miss, 4G) | **< 600 ms** | Performance mark từ click Play → AudioWorklet node nhận frame PCM đầu |
| Seek Latency (O(1) Range) | **< 500 ms** | Từ release seekbar → phát sample mới |
| Client Peak RAM (Bài 2.5 giờ) | **< 60 MB** | Chrome DevTools Memory Heap Snapshot |
| Wasm Decoder Bundle (Lazy-loaded) | **~115 KiB** (`ogg-opus-decoder`) | Vite build chunk analyzer |
| Local Pre-gen Speed (PC NVIDIA GPU) | **RTF ≤ 0.03** (< 45 phút cho cả 80 bài) | CLI benchmark timer |
| Local Pre-gen Speed (Mac M1 ONNX `fp32`/MPS) | **RTF ≤ 0.8** (bài 20 phút xong trong ≤ 16 phút; cần đo Spike bước đầu) | CLI benchmark timer |
| Storage Efficiency (80 bài `../research_docs`) | **~253 MB @24kbps** (hoặc **~90 MB** cho 31 bài `guides/`) | `pnpm tts:storage-check` |

---

## 9. Agent Implementation Notes

> **Section này dành cho AI Agent** — liệt kê chính xác kiến trúc code cần tạo trong repo mục tiêu `../research_docs` khi triển khai tính năng. *(Lưu ý: chỉ triển khai khi user chuyển sang giai đoạn code; không viết code trong pha research này).*

### 9.1 Modules & Files to Create / Refactor (trong `../research_docs`)

#### A. Offline Pre-generation CLI (`tools/tts-pipeline/`)

| # | File | Type | Trách nhiệm chính |
|---|------|------|-------------------|
| 1 | `tools/tts-pipeline/pyproject.toml` | Config | Quản lý deps: `vieneu`, `sea-g2p`, `torch`/`torchaudio`, `qwen-asr` (optional `Qwen3-ForcedAligner`), `pyloudnorm`, `numpy`, `soundfile` |
| 2 | `tools/tts-pipeline/src/markdown_parser.py` | Module | Parse Markdown thành `DisplayBlock[]` với thuật toán tính `blockId` khớp 100% với `text-extractor.ts` |
| 3 | `tools/tts-pipeline/src/text_normalizer.py` | Module | Dual-stage TN (`PolyNorm` LLM prompt + regex fallback + difflib guardrail), gắn thẻ `<en>...</en>` quanh từ/cụm tiếng Anh |
| 4 | `tools/tts-pipeline/src/clause_chunker.py` | Module | Chia câu tôn trọng biên mệnh đề ≤ 220 ký tự, bảo toàn nguyên vẹn `<en>...</en>`, sinh metadata pause (200/400/750 ms) |
| 5 | `tools/tts-pipeline/src/tts_synthesizer.py` | Module | Adapter chạy `VieNeu-TTS-v3-Turbo` (auto-detect CUDA / Mac M1 ONNX `fp32` hoặc MPS / x86 VNNI `int8`), dùng `master_prompt.wav`, kiểm tra duration sanity, checkpoint `.tts-cache/` & ghi `generation_report.json` |
| 6 | `tools/tts-pipeline/src/audio_stitcher.py` | Module | Ghép chunks bằng `-60 dBFS` room-tone + 20ms raised-cosine fade + chuẩn hóa `-16 LUFS` |
| 7 | `tools/tts-pipeline/src/forced_aligner.py` | Module | Chạy `Qwen3-ForcedAligner-0.6B` (hoặc `MMS_FA`), ánh xạ qua `spanMap` về `DisplayBlock.blockId` → `<slug>.timestamps.json` |
| 8 | `tools/tts-pipeline/src/opus_packager.py` | Module | Gọi `ffmpeg` nén continuous Ogg Opus 24–32 kbps + parser nhị phân quét marker `OggS` xuất `headerBase64` & `seek-index.json` mỗi ~25s |
| 9 | `tools/tts-pipeline/src/cli.py` | CLI Entry | Subcommands: `generate`, `verify-cdn`, `storage-check`, `sync-r2` (gắn qua `package.json` scripts `tts:generate`, `tts:storage-check`, `tts:sync-r2`, `tts:verify-cdn`) |

#### B. Client Wasm Streaming Engine (`../research_docs/.vitepress/tts/`)

| # | File | Type | Trách nhiệm chính |
|---|------|------|-------------------|
| 1 | `.vitepress/tts/streaming/types.ts` | Types | Định nghĩa `ArticleAudioManifest`, `SeekIndex`, `TimestampCue`, `WorkerInbound/Outbound` |
| 2 | `.vitepress/tts/streaming/storage-resolver.ts` | Helper | Resolve asset URL theo thứ tự `entry.baseUrl → VITE_AUDIO_CDN_URL → defaultBaseUrl`, chặn URL GitHub Releases |
| 3 | `.vitepress/tts/streaming/range-fetcher.ts` | Service | HTTP `Range` fetcher với `AbortController`, exponential backoff + jitter, fallback `ReadableStream` nếu server trả `200 OK` |
| 4 | `.vitepress/tts/streaming/segment-cache.ts` | Cache | Nâng cấp IndexedDB cache lưu `ArrayBuffer` theo `slug:contentHash:segIdx`, check `navigator.storage.estimate()`, LRU 150 MB |
| 5 | `.vitepress/tts/streaming/opus-decoder.worker.ts` | Web Worker | Lazy import `ogg-opus-decoder`, giữ 1 instance `OggOpusDecoder` liên tục, xử lý `headerBase64`, `skipSamples` & resample nếu `targetSampleRate !== 48000` |
| 6 | `.vitepress/tts/streaming/pcm-ringbuffer.worklet.js` | AudioWorklet | File JS thuần/pre-bundled (tránh Vite bare import error) nhận Transferable `Float32Array` qua `MessagePort`, phát mượt không click, xuất silence `0.0` khi underrun, đếm chính xác sample đã tiêu thụ |
| 7 | `.vitepress/tts/streaming/wasm-stream-player.ts` | Controller | Kết nối Prefetch Sliding Window (`N=2`), Worker, chain `RingBufferNode -> @soundtouchjs/audio-worklet`, tính `elapsedSec` theo sample clock + WSOLA tempo, O(1) Binary Seek, Safari 18.4+ `<audio>` fallback & Media Session API |
| 8 | `.vitepress/tts/preprocessing/text-extractor.ts` | Update | Gán `data-tts-block-id` ổn định lên DOM element **trước** bước chuẩn hóa `"Mục "` và `mergeShortSegments` để khớp 100% với CLI `markdown_parser.py` |
| 9 | `.vitepress/theme/components/TTSPlayer.vue` | Update | Tích hợp `WasmStreamPlayer` (lazy init trong `onMounted` để an toàn SSR), dùng `page.filePath` (xử lý `rewrites`), thêm seekbar, `SCR-004` heading popover, ±15s, click-to-read và Smart Auto-scroll override |

### 9.2 Pattern References
- **VitePress SSG Safety & Worklet Bundling**:
  - Toàn bộ code `AudioContext` / `Worker` / `IndexedDB` phải khởi tạo bên trong `onMounted()` hoặc khi user click Play (không chạy top-level khi VitePress render SSR).
  - Dùng `page.filePath` (bỏ đuôi `.md`) làm key lookup trong `audio-manifest.json` để khớp chính xác với các route có `rewrites` trong `.vitepress/config.mts` (như `guides/README.md` → `guides/index.md`).
  - Với `AudioWorklet`: không truyền file `.ts` có bare imports trực tiếp vào `audioCtx.audioWorklet.addModule()`. Đặt `pcm-ringbuffer.worklet.js` dạng JS module thuần dùng `?url` import (hoặc copy sang `public/worklets/`), và nạp `@soundtouchjs/audio-worklet` processor qua đường dẫn pre-built (`@soundtouchjs/audio-worklet/processor` hoặc plugin copy bundle), nối thành chuỗi `ringBufferNode.connect(soundTouchNode).connect(audioCtx.destination)`.
  - Với Web Worker: `new Worker(new URL('./opus-decoder.worker.ts', import.meta.url), { type: 'module' })` kết hợp cấu hình `vite: { worker: { format: 'es' } }` trong `.vitepress/config.mts`.
- **Đồng bộ `elapsedSec` dưới WSOLA Speed**: `RingBufferNode` báo số *source samples* đã phát (`sourceSamplesConsumed`); do đó `elapsedSec = seekOffsetSec + sourceSamplesConsumed / targetSampleRate` luôn chính xác tuyệt đối bất kể tốc độ `0.5x–2.0x`!
- **Tái sử dụng**: Kế thừa cấu trúc keyboard shortcuts (`Space`, `←`, `→`, `Esc`, `M`) và UI CSS theme của `TTSPlayer.vue` hiện hữu.

### 9.3 Test Cases (high-level)

| # | Test | Type | Scenario | Expected |
|---|------|------|----------|----------|
| 1 | Markdown & DOM `blockId` parity | Unit (Py + Vitest) | Chạy cùng file `.md` qua `markdown_parser.py` và DOM render qua `text-extractor.ts` | 100% `blockId` của heading/paragraph khớp nhau |
| 2 | TN Guardrail Integrity | Unit (Py) | Input chứa số thập phân, phần trăm, code `O(n log n)`, thuật ngữ `Backpressure` | Không mất số liệu; `<en>Backpressure</en>` được bọc đúng |
| 3 | Continuous Ogg Page Seek Index | Integration (Py) | Nén file 5 phút, parse `OggS` pages, tách và nối lại header + segment bất kỳ | `ogg-opus-decoder` giải mã thành công không lỗi CRC, `duration` khớp |
| 4 | Zero-Gap Continuity | Integration (Web Audio) | Giải mã liên tiếp Segment 0 → Segment 1 bằng cùng Worker instance | Không có sample `0.0` đột biến hoặc bước nhảy biên độ > threshold tại ranh giới |
| 5 | Sliding Window & Abort Seek | Unit (Vitest) | Trigger `seek(2700s)` trong khi đang tải Segment 2 & 3 | Request Segment 2 & 3 bị `AbortError` ngay; Worker reset header và phát Segment đích |
| 6 | Cross-Browser & Safari E2E | E2E (Playwright) | Mở trang bài viết trên Chromium & WebKit, bấm Play, đổi speed 1.5x, tua thanh progress, kiểm tra Console & Memory | Không có lỗi console/CORS, `.tts-reading` dịch chuyển đúng theo tiến độ |

---

> **Traceability**: Research Brief → Business Analysis → **Technical Spec** → Implementation  
> **Ready for**: `/wf_pre_openspec` hoặc `/wf_openspec` tại `../research_docs` hoặc triển khai từng phase từ Section 9.
