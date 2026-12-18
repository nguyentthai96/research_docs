---
type: research_handoff
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
target_repo: ../research_docs
recommendation: hybrid_adopt_and_custom_pipeline
research_dir: openspec/research/vietnamese-bilingual-tts-streaming/
status: complete
---

# Research Handoff: `vietnamese-bilingual-tts-streaming`

> Bridge document — tóm tắt kết quả nghiên cứu SOTA TTS song ngữ Việt–Anh chạy trên Mac M1 / PC GPU và kiến trúc WebAssembly split-range streaming cho `../research_docs`.

---

## Metadata

| Mục | Nội dung |
|-----|----------|
| **Feature** | `vietnamese-bilingual-tts-streaming` |
| **Target System** | `../research_docs` (VitePress `^1.6.4`, 80 bài Markdown, 228,667 từ prose) |
| **Ngày hoàn thành** | 2026-12-17 |
| **Recommendation** | **Hybrid Adopt + Custom Pipeline** (`VieNeu-TTS-v3-Turbo` + `PolyNorm`/`sea-g2p` + `Qwen3-FA`/`MMS-FA` + Continuous Ogg Opus + `ogg-opus-decoder` Wasm) |
| **Research directory** | `openspec/research/vietnamese-bilingual-tts-streaming/` |
| **Status** | complete |

---

## 1. Recommendation

**Adopt `VieNeu-TTS-v3-Turbo` (Apache 2.0)** kết hợp pipeline **Dual-Stage Text Normalization (`PolyNorm` pattern + `<en>...</en>` tagging)** và **Forced Alignment (`Qwen3-ForcedAligner-0.6B` / `MMS-FA`)** để pre-generate audio 48 kHz giàu ngữ điệu ngay trên PC GPU hoặc Mac M1 (`fp32`/MPS), đóng gói thành **1 luồng Ogg Opus 24–32 kbps liên tục kèm `seek-index.json`** (~90 MB cho 31 bài `guides/` lưu gọn trong Git; ~253 MB toàn kho 80 bài hoặc chuyển mượt sang Cloudflare R2 qua `baseUrl`). Ở phía trình duyệt, **adopt `ogg-opus-decoder` (Wasm 114.9 KiB, MIT, không cần `SharedArrayBuffer`) + `AudioWorklet` + `@soundtouchjs/audio-worklet` (MPL-2.0)** để tải phân mảnh qua HTTP `Range` (sliding prefetch 2–3 segments) và ghép nối mượt mà `0ms gap` trên mọi trình duyệt kể cả Safari iOS 16–18+.

---

## 2. Key Findings

| Category | Finding | Source |
|----------|---------|-------|
| **Open Source (TTS & Wasm)** | 18 dự án khảo sát; Top đánh giá: `hls.js` (9.20/10 — R2 AAC option), `VieNeu-TTS v3-Turbo` (9.05/10 — Adopt primary), `ogg-opus-decoder` (8.78/10 — Adopt Wasm client, Applicability 9.5/10), `Neywa-Labs/mlx-audio` (8.08/10 — Runtime tham chiếu), `ViZipvoice` (7.58/10 — Secondary Flow Matching). Phát hiện giới hạn cứng: `int8` của `VieNeu-TTS` đòi x86 AVX-VNNI (trên M1 ARM64 phải dùng `fp32`/MPS). | [opensource_findings.md](./opensource_findings.md) |
| **Web Research & Papers** | 22+ nguồn/54 URLs xác minh `200 OK`: *PhoAudiobook* (`arXiv:2506.01322`), *LCG* (`arXiv:2609.01016` — trị accent leakage), *PolyNorm* (`arXiv:2511.03080` — LLM TN), *MagpieTTS-LF* (`arXiv:2606.18485`), *LACI* (`arXiv:2609.16989`), *CAM* (`arXiv:2508.14713`), *Qwen3-ForcedAligner* (`arXiv:2601.21337`), WebKit Safari 17.1–18.4 specs, GitHub Pages (1GB) vs R2 CORS vs GitHub Releases (chặn CORS). | [web_research.md](./web_research.md) |
| **Gap Coverage** | 100% các khoảng trống của `../research_docs` hiện tại (phiên âm bồi 390 từ, ngắt quãng `new Audio(Blob)`, phụ thuộc proxy, thiếu sync câu, M1 hardware, Safari iOS `44.1kHz`/`interrupted`/background play) đều đã có giải pháp đặc tả. | [comparison_analysis.md](./comparison_analysis.md) |
| **Current System** | `../research_docs` có 80 file `.md` (228,667 từ prose ≈ **24.59 giờ** audio; bài dài nhất 22,412 từ ≈ **2.4 giờ**). MP3 128k sẽ tốn 1.35 GB (> 1 GB Pages), còn Opus 24k chỉ **~253 MB** toàn kho (~90 MB nhóm `guides/`). | [research_brief.md](./research_brief.md) |

---

## 3. Use Cases Identified

| UC ID | Tên | Mô tả ngắn | Priority |
|-------|-----|------------|----------|
| UC-001 | Sinh & Đóng gói Audio Song ngữ trên Local | Parse `.md`, Dual-Stage TN + `<en>`, tổng hợp `VieNeu-TTS` + room-tone `-16 LUFS`, chạy Forced Aligner & nén continuous Ogg Opus + `seek.json` | Must |
| UC-002 | Phát Streaming Mượt mà qua Wasm & Lazy Range Prefetch | Lazy-load `ogg-opus-decoder` Worker, tải trước 2–3 segments qua HTTP `Range` (`AbortController`), giải mã liên tục 0ms gap qua `AudioWorklet` | Must |
| UC-003 | Tua O(1), Đổi Tốc độ 0.5x–2.0x & Sync Highlight DOM | Binary search `seek.json` + header injection (< 500ms), giữ cao độ qua `@soundtouchjs/audio-worklet`, tô sáng & Smart Auto-scroll | Must |
| UC-004 | Hybrid Storage (Git Static ↔ Cloudflare R2) & Cache | Kiểm soát dung lượng Git, resolve động `baseUrl` / `VITE_AUDIO_CDN_URL`, IndexedDB LRU cache 150 MB | Should |

---

## 4. Technical Highlights

| Aspect | Decision / Finding |
|--------|-------------------|
| **Architecture** | Offline Pre-gen Python CLI (`tools/tts-pipeline/`) → Static Ogg Opus + JSON Manifests → Client VitePress Wasm Worker + `AudioWorklet` Pipeline |
| **Data Model** | 4 JSON schemas (`audio-manifest.json`, `<slug>.seek.json`, `<slug>.timestamps.json`, `generation_report.json`) + 1 IndexedDB store (`tts-opus-segments`) |
| **Static/Range Contracts** | 4 HTTP GET patterns (kèm `206 Partial Content` Range requests + `ReadableStream` fallback + `416`/`429` handling) & Typed Worker Message Protocol |
| **Key Dependencies** | Python: `vieneu`, `sea-g2p`, `qwen-asr` / `torchaudio`, `pyloudnorm`, `ffmpeg`; JS: `ogg-opus-decoder` (~115 KiB), `@soundtouchjs/audio-worklet` |
| **Risk Areas** | Cần 1 bước **Spike đo RTF thực tế của `VieNeu-TTS-v3-Turbo` ONNX `fp32`/MPS trên Mac M1** trước khi chạy batch 80 bài; tuân thủ bundle `?url` cho `AudioWorklet` trên VitePress |

---

## 5. Ready for

| Workflow | Command | Khi nào dùng |
|----------|---------|-------------|
| Brainstorm (deep thinking) | `/wf_brainstorm_openspec vietnamese-bilingual-tts-streaming --from-research` | Muốn thảo luận sâu thêm về giọng mẫu (`master_prompt.wav`) hoặc chiến lược chia tier Git/R2 |
| URD Analysis | `/wf_pre_openspec vietnamese-bilingual-tts-streaming` | Muốn chuẩn hóa URD trước khi lên kế hoạch code |
| OpenSpec (direct) | `/wf_openspec vietnamese-bilingual-tts-streaming` | Đã rõ mọi thiết kế, sẵn sàng tạo change proposal & triển khai ngay vào `../research_docs` |

---

## 6. Research Artifacts

| File | Phase | Content |
|------|-------|---------|
| [research_brief.md](./research_brief.md) | 1 | Scope, keywords, phân tích hiện trạng & đo đạc 80 bài `../research_docs` |
| [opensource_findings.md](./opensource_findings.md) | 2 | Đánh giá 18 dự án OS (8 dự án chấm điểm & gap analysis chi tiết) |
| [web_research.md](./web_research.md) | 3 | 12+ công trình SOTA (2023–2026), WebKit/Safari matrix & streaming architecture |
| [comparison_analysis.md](./comparison_analysis.md) | 4 | Ma trận so sánh, tính toán MB/bitrate thực tế & khuyến nghị tổng thể |
| [business_analysis.md](./business_analysis.md) | 5 | 4 Use Cases chi tiết, FR/NFR, Business Rules & Traceability Matrix |
| [technical_spec.md](./technical_spec.md) | 6 | Kiến trúc chi tiết, JSON/IDB Schemas, Worker/Worklet Protocol & Agent Implementation Notes |
| [validation_report.md](./validation_report.md) | 7 | Kết quả kiểm định chất lượng vòng 2 (54/54 URLs `200 OK`, PASS toàn bộ) |

---

## 7. Review Status

| Check | Status | Notes |
|-------|:---:|-------|
| Source Verification | **✅ PASS** | 54/54 real URLs verified `HTTP 200 OK`; licenses & model facts verified |
| Consistency | **✅ PASS** | BA ↔ Tech Spec ↔ Comparison arithmetic aligned 100% |
| Completeness | **✅ PASS** | Full UCs, ERD/Schemas, 4 API/JSON examples, 8 OS evaluations, `SCR-001..004` |
| Feasibility | **✅ PASS** | Khớp phần cứng Mac M1 (`fp32`/MPS) & PC GPU, VitePress SSR/Worklet & Safari iOS |
| Gap Coverage | **✅ PASS** | 100% gaps từ `comparison_analysis.md` đã được giải quyết trong `technical_spec.md` |

---

> **Generated by**: `wf_feature_research` workflow  
> **Next step**: Chọn một workflow ở Mục 5 hoặc bắt đầu triển khai Task Spike đo RTF trên Mac M1/PC GPU trong `../research_docs`.
