---
type: comparison_analysis
feature: tts-rich-content-narration
date: "2026-12-22"
status: phase_4_revised_round3
---

# Phân Tích So Sánh: Tiền Xử Lý, Phân Loại AST & Thuyết Minh Nội Dung Phức Tạp cho TTS Song Ngữ (`tts-rich-content-narration`)

> Tổng hợp kết quả đối chiếu từ hiện trạng kho `research_docs` ([corpus_scan_report.md](./corpus_scan_report.md)), đánh giá 13 hệ sinh thái mã nguồn mở ([opensource_findings.md](./opensource_findings.md)) và 24 nguồn chuẩn quốc tế / nghiên cứu SOTA ([web_research.md](./web_research.md)), đã hoàn thiện sau **3 vòng thẩm định liên ngành**: **Skeptic (`#13`)**, **Constraint Guardian (`#17`)**, và **User Advocate (`#21`)**, đề xuất kiến trúc **Lean Pure-Python Build-vs-Adopt Hybrid (`v2.3` trên nền `schemaVersion = "2.1"`)**.

---

## 1. Tóm Tắt Điều Hành (Executive Summary)

| Hạng mục | Nội dung |
|---|---|
| **Tính năng** | `tts-rich-content-narration` |
| **Ngày cập nhật** | 2026-12-22 (Revised post-Skeptic #13, Constraint Guardian #17, User Advocate #21) |
| **Chiến lược khuyến nghị** | **Lean Hybrid Adopt + Pure-Python Deterministic IR & Listener-First Bilingual Narrator (Option A)**: Mở rộng `markdown-it-py` tại chỗ bằng **`mdit-py-plugins`** (`dollarmath_plugin`, `container_plugin` — **không bật `tasklists_plugin` hay `tabs`**) + **`beautifulsoup4`** (làm sạch HTML `<script>`/`on*` và giải bảng `rowspan`/`colspan`) → chạy **Pure-Python 5-Way AST Classifier** & **IR Extractors có `try/except` cô lập từng block** (`MAX_IR_CHARS = 3,500`, dịch sẵn biểu tượng `⭐🔥✅❌●◐○` & mở rộng tiêu đề viết tắt trước khi `sanitizer` xóa icon) → gọi **Bilingual LLM Narrator** (khóa `untrusted_document_data` XML framing, timeout `<=45s`, 3-trip circuit breaker, khuôn mẫu tường minh Việt–`<en>` **Olli / Lundgard & Satyanarayan / DIAGRAM Center**, inline branch ordering, chính sách ngôn ngữ nhất quán cho bài `en`, và câu `<= 200` ký tự sạch thẻ `<en>`) → kiểm chứng chống mâu thuẫn số liệu, chống prompt-injection & `sanitize_vieneu_tts_text()` → lưu cache cô lập tại `.cache/audio_pipeline/rich/` (giữ nguyên `100%` cache thân bài `PROMPT_VERSION = "v2.0"`). |
| **Lý do cốt lõi** | (1) **Tối ưu cho tai người nghe (Listener-First UX)**: Bảng `hub_navigation` gọn thành lộ trình 1–2 câu, bảng `lookup_reference` `<=4` dòng đọc trực tiếp không rào đón máy móc, trình tự `sequenceDiagram` giữ nhánh `alt`/`par` đúng điểm kích hoạt kèm câu quay lại, 5 tầng SDP đọc theo chức năng, số cổng đọc từng chữ số ngoài `<en>`, và phân vai `male_host` vs `female_narrator` + nhịp nghỉ `650–750 ms` tạo ranh giới âm thanh rõ ràng. (2) **100% Pure-Python (`0.0 MiB` VRAM thêm, `<= 3,500 MiB` tổng VRAM, `<= 1.5 GiB` RSS)**: bỏ 4 phụ thuộc nặng YAGNI nhưng giữ trọn pattern SOTA. (3) **An toàn & Đồng bộ `81/81` bài** (thêm `"openspec"` vào `EXCLUDE_DIRS` & `srcExclude`, sửa `github-alerts`+list, giữ `b-NNNN` cũ và bọc `.tts-rich-block[data-tts-block="r-NNNN"]` ngoài `<Suspense>`). |
| **Độ tin cậy (Confidence)** | **HIGH** — Xác thực trực tiếp trên `81` bài `.md` (`61,461` dòng), `19` bài pre-bake, `.vitepress/dist/` HTML render thực tế, `custom.css`/`TTSPlayer.vue`, `2,603` cache entry `v2.0`, telemetry WPM (`104–147 WPM`), `13` repo OSS và `24` URL SOTA. |

---

## 2. Ma Trận So Sánh Hệ Sinh Thái OSS & Mô Hình SOTA

### 2.1 Trọng Số & Tiêu Chí Đánh Giá

| Tiêu chí | Trọng số | Ý nghĩa đối với `research_docs` |
|---|---:|---|
| **Element Fidelity (Độ trung thực cấu trúc)** | **25%** | Bảo toàn tiêu chí & xu hướng/người thắng (`TableAnalyzer` 5 `winner_mode`, sampling từ `computed_extrema`, dịch `⭐🔥✅❌●◐○`), thứ tự bước & nhánh inline `alt`/`par`/`Note` (`160` Mermaid), 5 tầng SDP & tách cây thư mục vs cây quyết định (`343` ASCII), code/CLI & toán học. |
| **Gating & Preprocessing Friendliness** | **20%** | Phân biệt xác định *narrative/prompt/boxed checklist* (đọc đủ + signposts + tóm JSON nhúng) vs *CLI/tool script* (mục đích, flags, cổng đọc từng chữ số) vs *code* vs *ASCII* vs *rác LaTeXML/URL/[n]*. |
| **Bilingual VI/EN & Listener UX** | **15%** | Tiếng Việt + `<en>...</en>` tự nhiên (chính sách ngôn ngữ thống nhất cho `en` papers, tránh multi-dot `"chấm"`, câu sạch thẻ `<= 200` chars tránh chạm `max_new_frames=300`, phân vai âm thanh & pause rõ ràng). |
| **Local / Offline, Security & Low-VRAM** | **15%** | Đỉnh VRAM `<= 3,500 MiB`, stitcher RSS `<= 1.5 GiB`, 0 phụ thuộc Rust/Node/CUDA phụ, an toàn XSS/prompt-injection/no-secrets, tái lập `HF_HUB_OFFLINE=1`. |
| **Pipeline Integration Fit (`81/81` Parity + `v2.0` + `v2.1`)** | **15%** | Khớp 100% `vitepress.createMarkdownRenderer` trên `81/81` bài, giữ `PROMPT_VERSION = "v2.0"`, giữ `schemaVersion = "2.1"`, cô lập `VocabExtractor` (`b-NNNN` prose only). |
| **License & Maintainability** | **10%** | Giấy phép mở sạch (`MIT` / `Apache-2.0` / `BSD-3-Clause`), `try/except` cô lập từng block và test suite dùng `pytest` + `node --test`. |

### 2.2 Bảng Chấm Điểm 13 Dự Án OSS & Quyết Định Adopt vs Pattern-Only

| Hạng | Công cụ / Hệ sinh thái | Fidelity (25%) | Gating (20%) | VI/EN & UX (15%) | Offline/Sec (15%) | Fit (15%) | License (10%) | **Tổng điểm** | Quyết định Kiến trúc (`v2.3`) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **`py-tree-sitter` + `tree-sitter-bash`** (MIT) | 8.5 | 9.5 | 7.5 | 10.0 | 8.5 | 9.5 | **8.88 / 10** | **PATTERN ONLY (Trimmed YAGNI)**: Dùng Python `ast` stdlib + lexer Pure-Python cho 8 code + 6 CLI thiếu nhãn. |
| 2 | **`MathCAT` + `latex2mathml`** (MIT) | 9.5 | 8.0 | 9.5 | 9.5 | 6.5 | 9.0 | **8.70 / 10** | **PATTERN ONLY (Trimmed YAGNI)**: Học văn phong ClearSpeak, dùng regex nhẹ + LLM mở đầu mục đích cho `100` `$$`. |
| 3 | **`mdit-py-plugins`** (MIT) | 6.5 | 9.0 | 8.5 | 10.0 | 10.0 | 9.5 | **8.65 / 10** | **ADOPT (Scoped Runtime)**: Chỉ bật `dollarmath_plugin` & `container_plugin` (cấm `tasklists_plugin` & `tabs`). |
| 4 | **`mermaid-js` / `mermaid-parser-py`** (MIT) | 8.0 | 8.5 | 7.5 | 9.0 | 6.0 | 8.0 | **7.88 / 10** | **PATTERN ONLY (Node Runtime Dropped)**: Pure-Python `MermaidExtractor` cho 9 dialect (kèm inline `alt`/`par`/`Note` & `&` fan-out). |
| 5 | **`docling-project/docling`** (MIT) | 9.0 | 8.5 | 6.5 | 7.0 | 6.0 | 9.5 | **7.83 / 10** | **ADOPT PATTERN**: Typed IR (`DoclingDocument`), không dùng ML/VLM nặng. |
| 6 | **`Speech-Rule-Engine` (`SRE`)** (Apache-2.0) | 9.0 | 7.5 | 4.5 | 9.0 | 4.5 | 9.0 | **7.35 / 10** | **REFERENCE ONLY**: Chuẩn ClearSpeak tham khảo. |
| 7 | **`Unstructured` (`partition_md`)** (Apache-2.0) | 7.0 | 7.5 | 6.5 | 8.0 | 6.0 | 9.0 | **7.23 / 10** | **ADOPT PATTERN**: Tách `hash_source` + payload bảng HTML via `beautifulsoup4` (kèm XSS sanitize). |
| 8 | **`google/deplot` (`pix2struct`)** (Apache-2.0) | 7.5 | 7.5 | 4.0 | 8.5 | 7.0 | 8.0 | **7.10 / 10** | **DROPPED (YAGNI)**: `16/16` ảnh đã có `Figure N:` + số liệu ngay dưới. |
| 9 | **`umwelt-data/olli`** (BSD-3-Clause) | 7.5 | 8.0 | 5.5 | 9.0 | 4.5 | 7.5 | **7.08 / 10** | **ADOPT PATTERN**: Khuôn mẫu **Overview → Axes/Structure → Trends/Extrema → Details**. |
| 10 | **`lfnovo/open-notebook`** (MIT) | 6.5 | 8.0 | 6.0 | 8.0 | 4.0 | 9.5 | **6.88 / 10** | **ADOPT PATTERN**: Tách pha trích xuất IR khỏi pha tổng hợp lời thoại theo vai. |
| 11 | **`microsoft/markitdown`** (MIT) | 5.5 | 6.5 | 6.0 | 8.5 | 5.0 | 9.5 | **6.55 / 10** | **REJECT**: Ngược chiều bài toán. |
| 12 | **`souzatharsis/podcastfy`** (Apache-2.0) | 5.5 | 6.5 | 5.5 | 7.0 | 4.0 | 8.5 | **6.00 / 10** | **REJECT**: Phá hủy `blockId` và mất độ chính xác. |
| 13 | **`santinic/audiblez`** (MIT) | 3.5 | 3.0 | 4.0 | 9.5 | 4.0 | 9.0 | **5.00 / 10** | **CAUTIONARY BASELINE**: Minh họa lỗi đọc thô cú pháp. |

---

## 3. So Sánh Khả Năng Xử Lý Theo Từng Nhóm Thành Phần (Feature & Listener UX Coverage)

| Nhóm thành phần | Pipeline `v2.2` (Hiện tại) | Screen Reader (`ElevenReader`/`Audiblez`) | Podcast LLM (`NotebookLM`/`Podcastfy`) | **Kiến Trúc Đề Xuất v2.3 (Listener-First + Pure-Python IR)** |
|---|---|---|---|---|
| **1. Tables** (`612` GFM + `32` HTML + `95`-subset boxed `table_ascii`) | GFM cắt 4 cột đầu; HTML bỏ qua 100%. | Đọc từng ô gây quá tải Cowan $4 \pm 1$. | Hay bỏ sót hoặc hoán đổi cột (`LogicNLG`). | **HTML Sanitized Grid (`bs4`) + `TableAnalyzer` (5 `winner_mode`, sample theo `computed_extrema`, dịch sẵn `⭐🔥✅❌●◐○`, mở rộng `Sing.`, bỏ boilerplate ở `hub`/`lookup`, ẩn mở đầu lặp khi có heading trùng)**. |
| **2. Charts / Plots** (`3` Mermaid + `13` ASCII) | **Bỏ qua 100%**. | Đọc `"full block"` `██` hoặc `[0.08, 0.88]`. | Chỉ nhắc ý chung. | **L1 → L3 → L2** (Việt + `<en>`, đỉnh/đáy/Sweet Spot/winner); cấm L4 & cấm đọc `██`. |
| **3. Diagrams Chung** (`104` `graph`/`flowchart` + `34` `class` + `2` `mindmap` + `1` `state`) | **Bỏ qua 100%**. | Bỏ `<svg>` hoặc đọc hex `#27ae60`. | Mất cấu trúc tầng & quan hệ lớp. | **Pure-Python `MermaidExtractor`** (mở `&` fan-out, gom `> 4` subgraph thành $\le 4$ tầng, ẩn mở đầu lặp sau `### Class Diagram`) → **Gist + Thành phần + Quan hệ**. |
| **4. Sequence & Branching** (`16` `sequenceDiagram` + `83` nhánh + `10` ASCII) | **Bỏ qua 100%**. | Đọc thô `->>` / `-->>`. | Đảo thứ tự bước / mất `else`/`par`. | **Inline Chronological Branching**: `alt`/`par`/`opt`/`loop` đọc đúng tại bước kích hoạt kèm Rewind Cue rõ ràng; decision tree duyệt theo nhánh cha ($\le 2$ tầng lồng). |
| **5. Images & SVGs** (`16` MD weak alt + `public/logo.svg`) | **Bỏ qua 100%**. | Đọc `"Image 1: Refer to caption"` + URL. | Cần VLM đắt tiền. | **Non-Duplicating Context Anchor**: Neo ngắn không lặp số hiệu *"Hình minh họa kèm chú thích ngay sau đây."* khi ngay dưới đã có `Figure N:`. |
| **6. Code Samples** (`391`+`80`+`8`+`2` `carousel`+`1`) | **Bỏ qua 100%**. | Đọc dấu `{ }`, `;`. | Mất tên pattern/I-O. | **Pure-Python `ast`/lexer (`#` option/verify comments, tránh multi-dot `"chấm"`, `MAX_IR_CHARS=3,500`) + `SUMMARIZE_GIST` (2–4 câu)**; `carousel` đối chiếu 2 slide; `indented` TOC skip. |
| **7. Scripts (Narrative vs CLI)** (`25`+boxed checklists vs `93` CLI) | **Đánh đồng & bỏ qua 100%**. | Đọc `--flag`, `\`, `/dev/null`. | Tóm tắt lướt prompt. | **`READ_VERBATIM_CLEAN`** (lowercase+uppercase placeholders, `[SEEN]`/`[INFERRED]`/`[UNKNOWN]`, tóm JSON/bảng nhúng 1 câu, signposts vào/ra, pause theo nhóm checklist) vs **`SUMMARIZE_GIST` CLI** (cổng đọc từng chữ số ngoài `<en>`). |
| **8. ASCII Trees, Boxes & SDP** (`339` box, `284` tree, `11` verdict, `3` anatomy, `860` arrows) | **Bỏ qua 100%**. | *"Vertical pipe reading"*. | Lẫn cột `TRƯỚC \| SAU`. | Tách **cây thư mục** vs **cây quyết định/khái niệm** (`0%` `"cây thư mục"` cho decision tree!); `190L` SDP tóm **5 tầng chức năng** không đọc `m=`/`a=`/hex; `0%` `\u2500-\u259F`. |
| **9. Math, Parity, Security & Player UX** (`15/81` parity, `TTSPlayer.vue`, `text-extractor.ts`) | Rò LaTeXML, lệch 15 bài, `0.45x`, `padding-left` giật bảng, `<thead>` lặp. | Đọc thô LaTeX & `[38]`. | Không đồng bộ DOM VitePress. | **Parity 81/81**; giữ `Table[1]`/`Eq.[12]` vs bỏ `[35]`; `P7` mở đầu 1 mệnh đề vai trò công thức; tab pause `index.md`; `TTSPlayer` rich badges + `block: 'nearest'` + `outline`; `text-extractor` qualified `<thead>` + `mjx-assistive-mml`. |

---

## 4. Phân Tích Khoảng Trống & Tổng Hợp Cải Tiến Liên Ngành

1. **Từ Skeptic (`#13`)**: Loại bỏ 4 phụ thuộc nặng YAGNI (`py-tree-sitter` C-ABI, Node `mermaid`, Rust `MathCAT`, CUDA `DePlot`), mở rộng parity `81/81`, thiết lập precedence chống cướp nhánh (boxed checklist → `╔═╦═╗` table → ASCII → CLI → code → prompt), 5 `winner_mode`, contradiction guard và `135 WPM`.
2. **Từ Constraint Guardian (`#17`)**: Tắt `tasklists_plugin` & Python-only Pre-AST `$$` split (`CG-01`), thêm `"openspec"` vào `EXCLUDE_DIRS`/`srcExclude` (`CG-02`), khóa cache `rich_v1` + `APITimeoutError` + fallback sanitization (`CG-03`), budget `135/145 WPM + pause_ms + 0.75m Part-0` + post-stitch `<= 1,800,000 ms` + `VocabExtractor` chỉ nhận `b-NNNN` prose (`CG-04`), dọn VRAM `_fused`/`_graphs` & RSS `<= 1.5 GiB` (`CG-05/06`), `MAX_IR_CHARS=3,500` & token budget (`CG-07`), 4 lớp security XSS/prompt-injection/privacy (`CG-08`), `try/except` + `node --test` + `<Suspense>` wrapper + sửa `github-alerts`+list (`CG-09`).
3. **Từ User Advocate (`#21`)**: Khôi phục spoken templates cụ thể `P1..P7` + fallback & chính sách ngôn ngữ bài `en` (`UA-01`), sửa sampling theo `computed_extrema` & dịch trước icon `⭐🔥✅❌●◐○` (`UA-02`), rút gọn `hub`/`lookup` & ẩn intro lặp sau heading (`UA-03`), inline `alt`/`par` đúng thứ tự & depth $\le 2$ (`UA-04`), tách directory vs decision tree & đủ 5 nhóm SDP (`UA-05`), lowercase placeholders + `[SEEN]` + tóm JSON nhúng + signposts vào/ra (`UA-06`), `#` comments + cổng đọc từng chữ số + tránh multi-dot `"chấm"` (`UA-07`), phân vai `male_host`/`female_narrator` + pause `650–750 ms` + bỏ số hiệu trùng ở `ImageIR` (`UA-08`), đếm `<=200c` sạch thẻ `<en>` + UX `TTSPlayer.vue` (`block: 'nearest'`, `outline`) (`UA-09`), qualified `<thead>` & live notice (`UA-10`), `Table[1]` vs `[35]`, role anchor `P7` & tab pause `index.md` (`UA-11`).

---

## 5. Đề Xuất Build-vs-Adopt & Ma Trận Lựa Chọn Kiến Trúc

| Tiêu chí quyết định | Trọng số | **Option A (Đề xuất): Pure-Python AST/IR (`mdit-py-plugins` scoped + `bs4`) + Listener-First Guarded LLM** | **Option B: Heavy OSS Toolchain (`Node Mermaid` + `Rust MathCAT` + `tree-sitter` + `CUDA DePlot`)** | **Option C: Deterministic Template-Only (0 LLM cho Rich Content)** |
|---|---:|---:|---:|---:|
| **Ổn định, Bảo mật & Phần cứng (`<=3.5 GiB` VRAM, `<=1.5 GiB` RSS)** | **25%** | **9.6** | **4.8** | **9.7** |
| **Độ trung thực cấu trúc & Kiểm định số liệu** | **30%** | **9.4** | **9.0** | **7.5** |
| **Chất lượng nghe tự nhiên, Tải nhận thức & Player UX** | **25%** | **9.6** (hoàn thiện 11/11 tiêu chí User Advocate) | **9.0** | **4.5** |
| **Parity `81/81`, Bảo toàn Cache `v2.0` & Budget `135/145 WPM`** | **20%** | **9.6** | **8.0** | **9.0** |
| **Tổng điểm (Weighted Total)** | **100%** | **9.54 / 10** *(9.540)* | **7.75 / 10** *(7.750)* | **7.60 / 10** *(7.600)* |

**Ngân sách LLM (`--all`, cache vĩnh viễn tại `.cache/audio_pipeline/rich/`)**: `~900–1,150` requests (`MAX_IR_CHARS=3,500`, `batch<=4`, `max_workers=2`) → `~350K–520K` input + `~160K–240K` output tokens. **Effort ước tính**: ~5.5–6.0 dev-days (`Phase A` 2.0d + `Phase B` 2.0–2.5d + `Phase C` 1.5d).

---

## 6. Tài Liệu Tham Chiếu Đã Xác Thực

- **Nội bộ Wave 1**: [research_brief.md](./research_brief.md), [corpus_scan_report.md](./corpus_scan_report.md), [opensource_findings.md](./opensource_findings.md), [web_research.md](./web_research.md).
- **OSS & SOTA Standards**: `mdit-py-plugins` (https://github.com/executablebooks/mdit-py-plugins), `py-tree-sitter` (https://github.com/tree-sitter/py-tree-sitter), `MathCAT` (https://github.com/daisy/MathCAT), `mermaid` (https://github.com/mermaid-js/mermaid), `docling` (https://github.com/docling-project/docling), `unstructured` (https://github.com/Unstructured-IO/unstructured), `olli` (https://github.com/umwelt-data/olli), `open-notebook` (https://github.com/lfnovo/open-notebook); DIAGRAM Center (https://poet.diagramcenter.org/how.html · https://poet.diagramcenter.org/when.html), W3C WAI (https://www.w3.org/WAI/tutorials/tables/caption-summary/), DAISY (https://daisy.org/activities/projects/math-accessibility/), ClearSpeak (https://www.ets.org/research/policy_research_reports/publications/report/2016/jwog.html), Lundgard & Satyanarayan (https://arxiv.org/abs/2110.04406), MIT Olli SND (https://vis.mit.edu/pubs/rich-screen-reader-vis-experiences/), StructJumper (https://milnel2.github.io/files/StructJumper.pdf), LogicNLG (https://aclanthology.org/2021.acl-long.115.pdf), StructText (https://arxiv.org/abs/2507.21340), SCOPE (https://arxiv.org/abs/2502.13674), Sweller (https://www.cambridge.org/core/books/cambridge-handbook-of-multimedia-learning/transient-information-principle-in-multimedia-learning/670D96C3B9520320CE558AA855A49EE9), Cowan 4±1 (https://pmc.ncbi.nlm.nih.gov/articles/PMC2864034/), Admonitions (https://albrittonanalytics.com/features/admonitions/), Markdown A11y (https://github.com/github/awesome-copilot/blob/main/agents/markdown-accessibility-assistant.agent.md).

---

> **Next step**: Business Analysis ([business_analysis.md](./business_analysis.md))
