---
type: research_brief
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
target_repo: ../research_docs
status: phase_1_complete
---

# Research Brief: Hệ thống Pre-generated Bilingual Vietnamese-English TTS & Wasm Chunked Streaming cho `research_docs`

> Tài liệu khởi đầu cho quá trình research tính năng — xác định scope, keywords, phân tích hiện trạng hệ thống mục tiêu (`../research_docs`) và đặt các câu hỏi nghiên cứu cốt lõi.

## 1. Thông tin chung

| Mục | Nội dung |
|-----|----------|
| **Tên tính năng** | `vietnamese-bilingual-tts-streaming` |
| **Ngày tạo** | 2026-12-17 |
| **Input source** | `idea` (mô tả tự do + interactive clarification) |
| **Target System** | Kho tài liệu kỹ thuật VitePress `../research_docs` (GitHub Pages / Hybrid CDN) |
| **Người yêu cầu** | Tech Lead / Owner hệ thống |

---

## Input từ người dùng

> Nghiên cứu các model AI TTS chạy trên **PC (CPU/GPU)** hoặc **macOS Apple Silicon (chip M1+, RAM 16–24GB)** thực hiện tác vụ đọc văn bản dài có **nhấn nhá, ngữ điệu tự nhiên và trơn tru**, tạo thành file audio để người xem nghe bài viết mà không phải đọc từng từ — áp dụng ngay cho source `research_docs` chứa bài viết công nghệ song ngữ **tiếng Anh và tiếng Việt**.
>
> Cần nghiên cứu các giải pháp đọc tiếng Việt SOTA, **các paper nghiên cứu chất lượng cao** và **kỹ thuật kết hợp đọc từ tiếng Anh chuẩn ngay trong câu văn tiếng Việt** (thay vì đọc bồi gượng gạo).
>
> Sau khi sinh audio chất lượng cao cho bài viết dài: lưu audio (split chunks + manifest) trong source git (hoặc kết hợp Object Storage/CDN ngoài khi quy mô vượt ngưỡng) và **stream về client bằng JavaScript / WebAssembly (Wasm)** — đảm bảo **lazy-load prefetch, split download, ghép audio mượt mà không bị giật hay ngắt quãng**, kèm đồng bộ highlight văn bản đang đọc.

## Phân tích sơ bộ

```
Bài toán không chỉ là "chọn một model TTS tiếng Việt", mà là một chuỗi 4 bài toán kỹ thuật liên kết chặt chẽ:
1. SOTA Bilingual Eng-Viet TTS trên Local Hardware (M1 Silicon MPS/MLX 16-24GB & PC GPU/CPU):
   - Model nào đạt MOS tự nhiên cao, có nhấn nhá/ngắt nghỉ thông minh trên văn bản dài?
   - Kỹ thuật nào giúp đọc đúng chuẩn âm vị tiếng Anh (code-switching) nằm xen giữa câu tiếng Việt thay vì từ điển phiên âm cứng?
2. Long-form Expressive Pipeline (Pre-generation offline):
   - Tách văn bản Markdown/HTML thông minh (bỏ code block/Mermaid/UI noise, giữ ngữ cảnh đoạn văn).
   - Chuẩn hóa ký hiệu công nghệ, công thức, giữ prosody nhất quán qua hàng trăm đoạn mà không bị vỡ tông/giật giọng khi nối.
   - Sinh kèm timestamp alignment (theo đoạn/câu) để đồng bộ highlight mượt trên giao diện.
3. Storage & Split Packaging cho GitHub Pages / Hybrid Storage:
   - Đo thực tế trong ../research_docs: 80 bài Markdown (~3.14 MB text, 228,667 từ prose sau lọc code/URL -> ~24.59 giờ audio).
   - Chọn codec/bitrate tối ưu (Opus/AAC/fMP4/MP3), kích thước chunk (20–100KB / 4–10 giây), hỗ trợ lưu trong git dưới ngưỡng an toàn hoặc chuyển đổi sang R2/GitHub Releases qua storage manifest abstraction.
4. Client JavaScript + WebAssembly (Wasm) Streaming Player:
   - Tách nhỏ file (split download), lazy-load & prefetch có kiểm soát (sliding window), giải mã & ghép nối không khe hở (gapless stitching via Wasm Opus/MP3 decoder + Web Audio API AudioWorklet / MSE) để nghe trơn tru mượt mà dù mạng chậm, không memory leak trên bài dài 2+ giờ.
```

---

## 2. Mô tả tính năng

### 2.1 Bối cảnh (Context)

Hệ thống `../research_docs` là kho tài liệu kỹ thuật chuyên sâu xây dựng bằng VitePress (deploy tĩnh lên GitHub Pages), hiện có **80 bài viết Markdown** với tổng cộng **228,667 từ nội dung prose** (sau lọc code blocks & URL), bài dài nhất lên tới 22,412 từ (tương đương ~2.4 giờ nghe, ~145 phút). Nội dung là tiếng Việt chuyên ngành công nghệ thông tin, chứa mật độ lớn thuật ngữ tiếng Anh xen kẽ (`Kubernetes`, `Throughput`, `Circuit Breaker`, `Backpressure`, `PostgreSQL`, `O(n log n)`, `WebAssembly`, v.v.).

Kiến trúc TTS hiện tại trong `../research_docs` dựa vào **real-time synthesis từng segment** qua proxy Python `edge-tts` (`server/edge-tts-proxy.mjs`) và một số stub chưa hoàn thiện (`kokoro-js`, `piper-wasm`, `vieneu`). Cách làm hiện tại bộc lộ 4 hạn chế cốt lõi:
1. **Phát âm tiếng Anh bị "bồi" và thiếu từ**: Edge-TTS voice tiếng Việt không code-switch tiếng Anh chuẩn, phải phụ thuộc từ điển replace cứng 390 từ trong `.vitepress/tts/preprocessing/bilingual-handler.ts` (ví dụ `Database` → `đa-ta-bây-s`). Từ mới ngoài từ điển bị đọc sai hoàn toàn.
2. **Nghe bị khựng và ngắt quãng giữa các đoạn**: `TTSPlayer.vue` tạo `new Audio(URL.createObjectURL(blob))` cho từng đoạn DOM riêng lẻ, chỉ preload tối đa 1 đoạn kế tiếp, gây khoảng lặng bất thường khi chuyển đoạn hoặc chờ mạng/proxy sinh real-time.
3. **Phụ thuộc proxy server bên ngoài (unofficial Microsoft Edge API)**: Khi deploy tĩnh thuần trên GitHub Pages, người dùng không có proxy chạy sẵn sẽ không nghe được; đồng thời Microsoft có thể rate-limit hoặc chặn endpoint bất kỳ lúc nào.
4. **Ngữ điệu đều đều trên tài liệu dài**: Thiếu kiểm soát prosody, nhịp thở, nhấn nhá theo cấu trúc heading/callout/emphasis và chưa có cơ chế pre-generate chất lượng cao bằng phần cứng local (PC GPU / Mac M1).

### 2.2 Mục tiêu (Objectives)

- [ ] **O-01 (Chất lượng giọng & Nhấn nhá)**: Tìm và đánh giá các model/pipeline TTS SOTA chạy offline trên Mac Apple Silicon M1+ (16–24GB RAM) và PC GPU/CPU cho giọng tiếng Việt tự nhiên, giàu ngữ điệu (prosody), nhấn nhá thu hút trên văn bản dài.
- [ ] **O-02 (Bilingual Code-Switching chuẩn)**: Nghiên cứu paper và giải pháp kỹ thuật xử lý xen kẽ từ/cụm từ tiếng Anh chuẩn bản ngữ (hoặc tự nhiên nhất) ngay trong câu tiếng Việt (Dual-G2P, IPA unification, Language-ID tagging, Multilingual Codec LM / Flow Matching, LLM-assisted text normalization).
- [ ] **O-03 (Pre-generation & Storage tối ưu)**: Thiết kế pipeline pre-generate hàng loạt bài viết trên local machine -> đóng gói split audio chunks + timestamp manifest tương thích lưu trong Git/GitHub Pages (kiểm soát dung lượng mục tiêu ~100MB cho tập ưu tiên hoặc nén Opus siêu nhẹ cho toàn bộ kho, có abstraction chuyển sang R2/GitHub Releases).
- [ ] **O-04 (Wasm/JS Gapless Streaming & Lazy Prefetch)**: Thiết kế client player sử dụng JavaScript + WebAssembly (giải mã/nối buffer mượt mà, split download, lazy prefetch sliding window, Web Audio API / MSE gapless playback, sync highlight DOM theo timestamp).

### 2.3 Phạm vi ban đầu (Initial Scope)

| In Scope | Out of Scope |
|----------|-------------|
| Nghiên cứu SOTA TTS models (open-source & papers 2024–2026) chạy trên PC CPU/GPU & Mac M1+ (16–24GB RAM) | Sinh video hình ảnh (MP4 có hình ảnh/avatar/slide) — đã xác nhận chỉ dùng Audio + sync highlight bài viết |
| Kỹ thuật code-switching Anh–Việt & text normalization cho tài liệu kỹ thuật | Chạy bắt buộc LLM/TTS nặng trực tiếp trên browser người xem (chỉ dùng Wasm cho decoding/stitching/buffering ở client; TTS Wasm chỉ là tùy chọn ngoài lề nếu cần tham khảo) |
| Kiến trúc split-chunk audio + manifest JSON lưu Git và hybrid Object Storage (R2/Releases) | Triển khai viết code thực tế vào `../research_docs` hoặc `apps/` (workflow này chỉ research & spec) |
| Kiến trúc Client Player JS/Wasm: split download, lazy prefetch, gapless audio stitching, seek & highlight | Billing/authentication cho người nghe |

---

## 3. Keywords & Search Terms

### 3.1 Primary Keywords
- `Vietnamese Text-to-Speech SOTA 2025 2026 open source`
- `Vietnamese English code-switching TTS bilingual speech synthesis`
- `MLX TTS Apple Silicon M1 Vietnamese F5-TTS VieNeu CosyVoice ZipVoice`
- `WebAssembly Opus audio decoder gapless streaming Web Audio API AudioWorklet`
- `HTTP Range requests split audio streaming chunked prefetch JavaScript`

### 3.2 Secondary Keywords
- `Dual G2P IPA Vietnamese English mixed text-to-speech paper`
- `Long-form TTS prosody consistency crossfade stitching`
- `Audio forced alignment word sentence timestamps WebVTT JSON`
- `F5-TTS Vietnamese` / `VieNeu-TTS` / `ZipVoice` / `CosyVoice2` / `Qwen3-TTS` / `Kokoro Vietnamese`
- `opus-decoder wasm` / `MediaSource Extensions Opus` / `HLS audio-only fMP4`

### 3.3 Domain-Specific Terms
- **Code-Switching TTS (CS-TTS)**: Khả năng tổng hợp tiếng nói chuyển đổi mượt mà giữa hai ngôn ngữ (tiếng Việt và tiếng Anh) trong cùng một câu phát ngôn mà không làm gãy âm sắc (timbre) hoặc nhịp điệu (prosody) của người nói.
- **G2P (Grapheme-to-Phoneme)**: Quá trình chuyển văn bản (chữ viết) thành chuỗi âm vị (IPA hoặc ARPAbet/X-SAMPA) để model acoustic phát âm chính xác, đặc biệt quan trọng với từ mượn/thuật ngữ tiếng Anh.
- **NSW (Non-Standard Words)**: Các từ không chuẩn trong văn bản thô như số, ngày tháng, ký hiệu toán học, viết tắt (`K8s`, `1M TPS`, `O(n log n)`).
- **Prosody (Ngữ điệu / Nhấn nhá)**: Cao độ (pitch), trường độ (duration), cường độ (energy) và khoảng nghỉ (pause) giúp giọng đọc có cảm xúc, phân biệt tiêu đề/nhấn mạnh thay vì đều đều.
- **RTF (Real-Time Factor)**: Tỉ lệ thời gian máy tính cần để sinh âm thanh chia cho thời lượng đoạn âm thanh đó (`RTF < 1.0` nghĩa là sinh nhanh hơn tốc độ phát thực).
- **Gapless Stitching (Ghép âm không khe hở)**: Kỹ thuật nối các chunk audio liên tiếp sao cho không có tiếng "click/pop" hay khoảng lặng bất thường tại ranh giới chunk, dựa vào sample-accurate scheduling hoặc overlap-add (OLA).

### 3.4 Search Queries (pre-defined)

| # | Query | Target | Priority |
|---|-------|--------|----------|
| 1 | `"VieNeu-TTS" OR "F5-TTS-Vietnamese" OR "ZipVoice" Vietnamese TTS GitHub` | Open Source | High |
| 2 | `"code-switching" "Vietnamese" "text-to-speech" paper arXiv Interspeech ICASSP` | Papers | High |
| 3 | `"CosyVoice" OR "Qwen3-TTS" OR "Kokoro" Vietnamese bilingual TTS Apple Silicon MLX` | Models & M1 | High |
| 4 | `WebAssembly Opus audio decoder streaming gapless AudioWorklet Web Audio API` | Client Wasm | High |
| 5 | `static site long audio chunked streaming HLS fMP4 vs HTTP range prefetch` | Streaming Arch | Medium |

---

## 4. Current System Analysis

> Kết quả khảo sát trực tiếp codebase mục tiêu tại `../research_docs` (kèm đối chiếu kiến trúc workspace `apps/` để đánh giá khả năng tái sử dụng nếu tích hợp về sau).

### 4.1 Related Features in Project (`../research_docs`)

| Feature | Module / File | Relevance | Notes |
|---------|---------------|-----------|-------|
| **TTS Player UI & Playback Loop** | `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | High | 1,108 dòng Vue 3; trích xuất DOM segments, phát từng `HTMLAudioElement` qua `URL.createObjectURL(blob)`, preload 1 segment kế tiếp, highlight `.tts-reading` |
| **Engine Router & Providers** | `../research_docs/.vitepress/tts/engine-router.ts` & `engines/*.ts` | High | Scoring router cho `edge-tts` (active qua proxy), `vieneu` (stub endpoint), `kokoro-js` (stub load `Kokoro-82M-v1.0-ONNX` tiếng Anh), `piper-wasm` (stub `vi_VN-vais1000-medium`) |
| **Vietnamese NLP Preprocessing** | `../research_docs/.vitepress/tts/preprocessing/*.ts` | High | `text-extractor.ts` (TreeWalker bỏ code/svg/mermaid), `tech-dictionary.ts` (~60 viết tắt), `bilingual-handler.ts` (390 từ phiên âm bồi Việt), `normalizer.ts`, `ssml-injector.ts` |
| **Client Cache Layer** | `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` | Medium | IndexedDB lưu Blob audio theo SHA-256 (`text|voice|speed`), giới hạn 200MB, LRU eviction 20% |
| **Backend Proxy & Serverless** | `../research_docs/server/edge-tts-proxy.mjs`, `tts_synthesize.py`, `api/tts.ts` | Medium | Node serial queue + Python `edge-tts`, và Vercel Edge Function dùng `edge-tts-universal` (không ổn định WS) |
| **Tài liệu nghiên cứu TTS cũ** | `../research_docs/guides/tts-research/*.md` | High | Đã có nghiên cứu ngày 2026-10-13 nhưng chủ yếu xoay quanh real-time `edge-tts` + từ điển phiên âm bồi |
| **CI/CD & Hosting** | `../research_docs/.github/workflows/deploy.yml`, `.vitepress/config.mts` | High | Build VitePress static (`base: '/research_docs/'`) deploy lên **GitHub Pages** |

### 4.2 Existing Code Patterns

- **Frontend Component Architecture**: VitePress Custom Theme (`Layout.vue`) nhúng `<TTSPlayer />` ở slot `#doc-after`. Logic giao tiếp engine qua interface `TTSEngine` (`isAvailable()`, `synthesize()`, `getVoices()`, `getEstimatedLatency()`).
- **DOM-coupled Segmentation**: `text-extractor.ts` quét DOM `.vp-doc` bằng `TreeWalker`, ghép các đoạn < 20 ký tự, gắn trực tiếp `HTMLElement` reference vào `TextSegment` để highlight `.tts-reading` và `scrollIntoView`.
- **Cache-aside Pattern**: Browser kiểm tra `preloadedAudio` (in-memory Map) → IndexedDB `TTSCache` → gọi engine synthesis.
- **Định lượng kho tài liệu thực tế (`../research_docs`)**:
  - Tổng số bài viết: **80 file `.md`** (~3.14 MB raw markdown).
  - Tổng lượng từ văn bản prose (sau loại code blocks & URL): **228,667 từ**.
  - Bài viết dài nhất: `papers/06_cluster_aware_anomaly.md` (**22,412 từ**, ~2.4 giờ nghe), `papers/07_gnn_comprehensive_survey.md` (**21,098 từ**).
  - Độ dài trung vị: **1,498 từ/bài** (~10 phút nghe); trung bình: **2,858 từ/bài** (~18.4 phút nghe).
  - Tổng thời lượng audio toàn kho ước tính (ở tốc độ đọc tự nhiên 155 từ/phút): **~24.6 giờ audio**.

### 4.3 Tech Stack Constraints

- **Target Site (`../research_docs`)**:
  - Static Site Generator: VitePress `^1.6.4` (Vite + Vue 3 + TypeScript).
  - Hosting chính: **GitHub Pages** (ràng buộc khuyến nghị GitHub Pages artifact ≤ 1 GB, kích thước file đơn trên GitHub ≤ 100 MB, không có server-side dynamic runtime như Python/GPU).
  - Có tùy chọn kết hợp CDN/Object Storage ngoài (GitHub Releases / Cloudflare R2) hoặc Vercel Functions (`vercel.json`).
  - Browser Support: Chrome/Edge/Firefox/Safari (Desktop + Mobile iOS/Android) — lưu ý **Safari iOS hạn chế `MediaSource` cho audio-only hoặc MSE Opus** (cần kiểm chứng trong Phase 3 khi thiết kế Wasm decoder + Web Audio API!).
- **Local Pre-generation Machine**:
  - MacBook Apple Silicon **M1+** (16–24GB Unified Memory, hỗ trợ MPS / MLX / CoreML / ONNX CPU).
  - PC **NVIDIA GPU** (CUDA, VRAM ≥ 8GB) hoặc **PC CPU** (x86_64 ONNX/llama.cpp).
- **Workspace hiện tại (`edumathmind`)**:
  - Monorepo pnpm (`apps/web`: Next.js 16 + Vinext + Cloudflare, `apps/api`: NestJS 12 + PostgreSQL + Redis). Trong phạm vi research này không sửa code của `edumathmind`; tài liệu research lưu tại `openspec/research/vietnamese-bilingual-tts-streaming/`.

### 4.4 Integration Points

| Integration Point | Type | Module/File | Notes |
|-------------------|------|-------------|-------|
| VitePress Build & Assets | Static Assets / Manifest | `../research_docs/public/audio/` (hoặc external CDN base URL) | Nạp manifest JSON + split chunks theo slug bài viết |
| VitePress Player UI | Vue Component | `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | Cần nâng cấp từ segment-by-segment blob player sang chunked streaming + timeline highlight |
| DOM Segment Anchor | Preprocessing / Alignment | `../research_docs/.vitepress/tts/preprocessing/text-extractor.ts` | Cần sinh ID ổn định cho từng segment/câu để offline pipeline tạo timestamp mapping chính xác với DOM runtime |
| Storage Abstraction | Config / Engine Router | `../research_docs/.vitepress/tts/engine-router.ts` & `.env` | Cho phép cấu hình linh hoạt local Git static path ↔ external R2/Releases CDN base URL |

---

## 5. Research Questions

### 5.1 Câu hỏi cần trả lời

- [ ] **Q1**: Model TTS open-source nào năm 2025–2026 là SOTA cho **tiếng Việt có nhấn nhá, ngữ điệu tự nhiên** trên bài viết dài, đồng thời chạy tốt trên **Mac M1 (MLX/MPS 16–24GB RAM)** và **PC NVIDIA GPU/CPU**?
- [ ] **Q2**: Đâu là kỹ thuật/paper SOTA để đọc **từ tiếng Anh chuẩn ngay trong câu văn tiếng Việt** (Code-Switching TTS) mà không cần hard-code từ điển phiên âm bồi như cách cũ? Có những pipeline nào kết hợp LLM/G2P/IPA hoặc model multilingual native (Qwen3-TTS, CosyVoice2/3, VieNeu-TTS, F5-TTS, ZipVoice, Fish Speech, XTTS, v.v.)?
- [ ] **Q3**: Làm thế nào để sinh audio cho bài viết rất dài (10,000–22,000 từ = 1–2.5 giờ) **trơn tru, không bị vỡ giọng/lệch tông/ngắt quãng giữa các đoạn**, và trích xuất chính xác **timestamps từng đoạn/câu** để đồng bộ highlight trên bài viết?
- [ ] **Q4**: Định dạng nén & chiến lược chia nhỏ audio nào tối ưu nhất để lưu trong source Git (~100MB mục tiêu hoặc hybrid với CDN/R2)? Một bài dài 2 giờ nặng bao nhiêu MB ở Opus 24/32/48kbps vs AAC vs MP3?
- [ ] **Q5**: Với **Client JavaScript + WebAssembly (Wasm)**, kiến trúc streaming nào đảm bảo **lazy-load prefetch trước, split download, ghép nối không giật (gapless playback)** và tương thích tốt trên mọi trình duyệt (kể cả Safari iOS/macOS)? Wasm nên đóng vai trò gì (Opus/MP3 Wasm decoding + AudioWorklet ring buffer vs FFmpeg.wasm vs MSE)?

### 5.2 Assumptions cần verify

- [ ] **A1**: Opus VBR 24–32 kbps (wideband/fullband mono) đạt chất lượng giọng nói trong trẻo gần như tương đương MP3 96–128 kbps nhưng dung lượng chỉ bằng 1/3–1/4, đủ chứa hàng trăm đoạn audio ngay trong Git hoặc dễ chuyển sang CDN. *(Cần kiểm chứng thông số codec & tương thích Safari).*
- [ ] **A2**: Safari/iOS không hỗ trợ `MediaSource` cho Ogg/Opus trực tiếp, do đó dùng **Wasm Opus Decoder (`opus-decoder` / `ogg-opus-decoder`) + Web Audio API (`AudioBufferSourceNode` / `AudioWorklet`)** hoặc **fMP4/HLS Opus/AAC** sẽ giải quyết triệt để cross-browser gapless streaming. *(Cần kiểm chứng hỗ trợ Safari mới nhất & MSE/AudioWorklet).*
- [ ] **A3**: Các model neural codec / zero-shot flow-matching mới (như VieNeu-TTS, F5-TTS-Vietnamese, CosyVoice2/3, ZipVoice, Qwen3-TTS) có thể code-switch Anh–Việt hoặc chạy trên Apple Silicon M1 thông qua PyTorch MPS hoặc Apple MLX. *(Cần kiểm chứng repo, model weights, benchmark RTF trên M1).*

---

## 6. Success Criteria

| Tiêu chí | Định nghĩa | Measurement |
|----------|-----------|-------------|
| Research coverage | Phủ đủ 3 trụ cột: Local SOTA TTS (M1/GPU), Papers Code-Switching Anh–Việt, Wasm Chunked Streaming | ≥ 12 unique verified URLs (repos, papers, docs) |
| Open source options | Đánh giá định lượng các TTS models & Wasm streaming libs | ≥ 6 OS projects được chấm điểm & gap analysis |
| Storage math accuracy | Tính toán cụ thể MB/bài và tổng MB/80 bài cho các codec/bitrate | Bảng dung lượng thực tế dựa trên 228,667 từ đo được |
| Business analysis | Đầy đủ Use Cases cho Creator (pre-gen pipeline) & Reader (streaming player) | ≥ 4 UCs đầy đủ basic/alt/exception flows + BRs |
| Technical spec | Agent-ready spec cho pipeline Python/MLX + Wasm Streaming Player | Đầy đủ diagrams, manifest schema, chunk format, code notes |

---

> **Next step**: Phase 2 (Open Source Discovery) + Phase 3 (Internet Research) chạy song song.
