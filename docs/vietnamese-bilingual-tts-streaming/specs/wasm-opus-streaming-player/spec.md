# wasm-opus-streaming-player Specification

## Purpose
Đặc tả hành vi yêu cầu cho phần frontend VitePress (`../research_docs/.vitepress/`): gắn thuộc tính `data-tts-block` khớp 1:1 với AST của offline pipeline, nạp `audio-manifest.json` Schema v2.1, stream từng phần tệp Ogg Opus qua HTTP `Range` (`206`) theo `seek.json`, giải mã không giật trong Web Worker (`ogg-opus-decoder` Wasm) + `AudioWorklet` + `@soundtouchjs/audio-worklet` (giữ nguyên cao độ 0.75x–2.0x), hỗ trợ `parts[]` và `intro_dialogue` (`blockId: null`), và fallback mượt về `EngineRouter` cũ.

## Requirements

### Requirement: VitePress Markdown Plugin Gắn `data-tts-block` Đồng Bộ AST (FR-011, FR-018)
`../research_docs/.vitepress/config.mts` SHALL đăng ký Markdown-it plugin `tts-block-ids` để tự động chèn thuộc tính `data-tts-block="<blockId>"` vào mọi block HTML đọc được (`h1..h3`, `p`, `blockquote`, `custom-container`, `li`) theo đúng quy tắc đánh số và loại trừ code/frontmatter của `markdown_ast.py`. Cấu hình Vite SHALL đảm bảo Worker & `ogg-opus-decoder` build sạch qua VitePress SSG (`npm run docs:build` trên Node 24 với `base: '/research_docs/'`) không lỗi SSR.

#### Scenario: Khớp 100% `blockId` giữa `timestamps.json` và HTML VitePress build
- **WHEN** build trang `guides/rag_kag_evaluation_guide.md` bằng `npm run docs:build` và đối chiếu với `part-00.timestamps.json`
- **THEN** mọi cue trong `timestamps.json` có `blockId !== null` đều tìm thấy duy nhất một phần tử `[data-tts-block="<blockId>"]` trong DOM `.vp-doc`

#### Scenario: SSR Build trên GitHub Actions (Node 24)
- **WHEN** chạy `npm run docs:build` trong môi trường Node 24 không có `window`/`AudioWorklet`
- **THEN** quá trình SSG hoàn tất với exit code `0` mà không ném `ReferenceError: window is not defined` hoặc lỗi bundle Web Worker dưới prefix `/research_docs/`

---

### Requirement: Lazy HTTP Range Streaming, Seek Index & Split Prefetch Queue (FR-012, FR-017)
Khi phát audio pre-baked, `RangeStreamer` SHALL thực hiện quy trình lazy loading theo byte offset từ `part-NN.seek.json`:
1. Fetch trước phần header (`bytes=0-<initByteEnd>`) + bucket đầu tiên (`~15–30 giây`), bắt đầu giải mã phát ngay không chờ tải hết file.
2. Trong khi phát, duy trì prefetch lookahead tối thiểu `>= 10 giây` phía trước vị trí đang phát qua `Range: bytes=start-end`, sử dụng `IndexedDB` LRU cache (`TTSCache`) để không tải lại dải byte đã tải.
3. Khi người dùng tua hoặc bấm vào đoạn văn trên trang, tra nhanh `timeMs` → `byteOffset` từ `seek.json`, hủy prefetch cũ qua `AbortController`, fetch đúng bucket đích và tiếp tục phát.
4. Nếu server không hỗ trợ HTTP `206` (trả `200 Full Content`) hoặc trả `416`/`404` / lỗi mạng, module SHALL có fallback an toàn sang full-blob streaming hoặc chuyển mượt sang `EngineRouter` (`EdgeTTSEngine` / `WebSpeechEngine`).

#### Scenario: Khởi chạy phát một part dài 28 phút (~3 MB Opus)
- **WHEN** người dùng bấm nút Play trên trang `papers/06_cluster_aware_anomaly` Part 1
- **THEN** trình duyệt chỉ gửi request JSON manifest/seek/timestamps + HTTP `206 Range` cho header & 15–30s đầu (< 150 KB), bắt đầu phát trong `< 400ms` (băng thông chuẩn) và không tải toàn bộ file trước khi phát

#### Scenario: Tua tức thì vào giữa bài hoặc click vào một đoạn bất kỳ
- **WHEN** người dùng kéo thanh seek đến phút thứ 18 hoặc click vào đoạn `[data-tts-block="b-042"]`
- **THEN** player tra `seek.json` tìm byte offset tương ứng `timestamps.json`, hủy request cũ và nạp đúng Ogg segment tại phút 18 mà không cần tải các byte ở phút 1–17

---

### Requirement: Wasm Worker Decode & Pitch-Preserving `AudioWorklet` Playback (FR-013)
`TTSPlayer.vue` phiên bản nâng cấp SHALL sử dụng Web Worker (`ogg-opus-decoder`) để giải mã trang Ogg Opus sang Float32 PCM 48 kHz ở luồng nền (không khóa UI scroll/click), đẩy qua RingBuffer vào `AudioWorklet` tích hợp `@soundtouchjs/audio-worklet` để điều chỉnh tốc độ `0.75x – 2.0x` theo thời gian thực mà giữ nguyên cao độ giọng đọc. Khi tạm dừng (`pause`), `AudioContext.suspend()` giải phóng CPU và đồng bộ chính xác đồng hồ thời gian thực.

#### Scenario: Đổi tốc độ nghe từ `1.0x` lên `1.5x` khi đang phát
- **WHEN** người dùng thay đổi tốc độ từ `1.0x` sang `1.5x` trong khi audio đang chạy
- **THEN** AudioWorklet cập nhật `tempo = 1.5` ngay lập tức, không bị khựng âm, không méo giọng chipmunk, và highlight DOM tiếp tục bám sát tốc độ mới

---

### Requirement: Giao Diện `TTSPlayer.vue` Hỗ Trợ `parts[]`, `intro_dialogue` & Live Fallback (FR-014, FR-017)
`TTSPlayer.vue` SHALL hỗ trợ:
- Tự động kiểm tra `audio-manifest.json` v2.1 khi `page.relativePath` đổi; nếu có pre-baked audio, hiển thị badge chế độ **HD Pre-baked**, selector **`Part 1 / N`** (nếu bài `> 30 phút` có `partCount > 1`), và nút **"Nghe bài viết"** hoặc chuyển sang phần tiếp theo tự động khi hết part hiện tại.
- Khi đang phát cue `type === "intro_dialogue"` (`blockId: null`), player SHALL hiển thị nhãn trạng thái `"Đang phát: Giới thiệu Podcast (2 giọng)"` trên thanh player và **SHALL NOT** cuộn hay gắn nhầm highlight vào heading đầu trang; khi chuyển sang cue thân bài có `blockId`, thực hiện highlight mượt `[data-tts-block]` và auto-scroll (khi người dùng không tự cuộn manual).
- Nếu bài viết chưa có trong `audio-manifest.json`, player SHALL giữ nguyên quy trình fallback `extractReadableText` → `EngineRouter` sẵn có mà không làm hỏng trải nghiệm cũ.

#### Scenario: Bài viết chưa có audio pre-baked trong manifest
- **WHEN** người dùng mở một bài markdown mới thêm chưa chạy offline CLI
- **THEN** player nhận miss từ `audio-manifest.json` và âm thầm chuyển về chế độ `EngineRouter` (hiển thị các engine fallback `Edge-TTS` / `Web Speech` như hiện tại)

#### Scenario: Đọc hết `intro_dialogue` chuyển vào `Heading` đầu bài
- **WHEN** playback vượt qua `endMs` của cue `intro_dialogue` (`blockId: null`) sang cue `heading` (`blockId: "b-001"`)
- **THEN** nhãn badge chuyển từ Intro Podcast sang nội dung bài, element `[data-tts-block="b-001"]` được highlight `.tts-active-segment` và cuộn nhẹ vào vùng nhìn
