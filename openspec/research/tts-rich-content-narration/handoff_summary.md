---
type: research_handoff
feature: tts-rich-content-narration
date: "2026-12-22"
target_repo: .
recommendation: lean_pure_python_ir_and_listener_first_bilingual_narrator
research_dir: openspec/research/tts-rich-content-narration/
status: complete
---

# Research Handoff: `tts-rich-content-narration`

> Tài liệu bàn giao (Bridge Document — `/wf_feature_research` Phase 7) tổng hợp toàn bộ kết quả nghiên cứu, quyết định kiến trúc đã chốt qua 3 vòng phản biện + Arbitration (`APPROVED`), kiểm định độc lập (Iteration 1), và lộ trình triển khai cho tính năng **Thuyết minh Nội dung Phức tạp & Tiền xử lý Lọc LLM** trên kho `research_docs`.

---

## Metadata

| Mục | Nội dung |
|---|---|
| **Feature** | `tts-rich-content-narration` |
| **Target System** | `research_docs` (VitePress `^1.6.4`, **`81` bài `.md` mục tiêu**, `61,461` dòng, `3,176,924` bytes; `19` bài pre-baked) |
| **Ngày hoàn thành** | 2026-12-22 |
| **Recommendation** | **Lean Pure-Python AST/IR (`mdit-py-plugins` scoped + `beautifulsoup4`) + Listener-First Bilingual LLM Narrator (`Option A`: `9.54 / 10`)** |
| **Pipeline & Schema Versioning** | `PIPELINE_VERSION = "v2.3"`, `schemaVersion = "2.1"`, `PROMPT_VERSION = "v2.0"` (giữ nguyên `2,603` body cache), Track B `vocab_v1` (`am_adam`, `0.95x`) |
| **Research Directory** | `openspec/research/tts-rich-content-narration/` (**10** Markdown artifacts) |
| **Arbitration & Validation** | Arbiter Disposition: **`APPROVED`** (`34/34` objections, `5/5` REVs, `3/3` OQs) · Validation Iteration 2: **`PASS`** (`0` critical fails, `0` WARNs) |

---

## 1. Recommendation

Áp dụng kiến trúc **Lean Hybrid Adopt + Pure-Python Deterministic IR & Listener-First Bilingual Narrator (`Option A`, `9.54/10` so với `Option B` Heavy OSS `7.75/10` và `Option C` Template-Only `7.60/10`)**:
1. **Mở rộng AST tại chỗ (`0.0 MiB` VRAM thêm)**: Dùng `markdown-it-py>=3.0.0` + **`mdit-py-plugins>=0.4.0`** (chỉ bật `dollarmath_plugin` & `container_plugin`, **cấm** `tasklists_plugin` & `tabs`) + **`beautifulsoup4>=4.12.0`** (lọc XSS `<script>`/`on*`/`javascript:` và giải lưới bảng HTML `rowspan`/`colspan`), thêm `"openspec"` vào `EXCLUDE_DIRS` & `'openspec/**'` vào `srcExclude`, khắc phục đủ **7 lỗi parity (`81/81` bài)** với `vitepress.createMarkdownRenderer`, gán Dual-ID **`b-NNNN` + `r-NNNN`** trước bước lọc bỏ, và chạy **Post-AST Hygiene** trên `raw_text_for_tts` mà không đổi `hash_source`.
2. **Phân loại xác định 5 nhánh & Typed IR (`<= 3,500` chars/block)**: `rich_classifier.py` (`Rule A..G` bọc `try/except`, ReDoS-safe) tách rạch ròi **`READ_VERBATIM_CLEAN`** (narrative/prompt scripts & boxed checklists `□`) khỏi **`VERBALIZE_STRUCTURED`** (tables, charts, diagrams, sequence/branching, ASCII, display math), **`SUMMARIZE_GIST`** (code samples & CLI scripts), **`CONTEXTUAL_NARRATE`** (images & callouts), và **`SKIP_OR_COLLAPSE`**.
3. **Thuyết minh tối ưu tai người nghe (Listener-First `P1..P7` + `deterministic_rich_fallback`)**: Tuân theo chuẩn W3C WAI, DIAGRAM Center, Lundgard & Satyanarayan (`L1 → L3 → L2`), MIT Olli SND, và giới hạn trí nhớ làm việc Cowan $4 \pm 1$; tách cache riêng tại **`.cache/audio_pipeline/rich/` (`rich_v1`)** để bảo toàn **100% `2,603` cache entry `PROMPT_VERSION = "v2.0"`**; kiểm định qua `RichVerificationGate` (`<= 200` chars sạch thẻ `<en>`, chống mâu thuẫn số `±5%`, chống `>= 2` `"chấm"` trong `<en>`, chống directive leak) & `sanitize_vieneu_tts_text()`.

---

## 2. Key Findings & Output Metrics

| Hạng mục | Số liệu & Phát hiện Cốt lõi | Tài liệu nguồn |
|---|---|---|
| **Corpus Audit (`81` `.md` files)** | `8,322` `ArticleBlock` hiện hành; bỏ sót `1,287` fences (`160` Mermaid, `553` unlabeled, `574` labeled) + `1` indented + `37` `html_block` (`32` HTML tables + `5` `<div>`) + `16` weak-alt images; nén cụt `612` GFM tables; phát hiện `100` `$$...$$`, `2,768` LaTeXML SRE, `21` bẫy tiền tệ, `19` `h5`/`h6`, `8` byte NUL, `15/81` bài lệch DOM parity, và check `0.45x` (`preprocessor.py:120`). | [research_brief.md](./research_brief.md), [corpus_scan_report.md](./corpus_scan_report.md) |
| **Open Source Evaluation** | **13** dự án OSS đánh giá (`20/20` URL `200 OK`): áp dụng **`mdit-py-plugins`** (`8.65`, scoped runtime) + pattern Typed IR từ `Docling`/`Unstructured`, Overview-First từ `Olli`, hai pha IR→Transcript từ `Open Notebook`, ClearSpeak từ `MathCAT`/`SRE`; loại 4 phụ thuộc nặng YAGNI (`py-tree-sitter`, Rust `MathCATForPython`, Node `mermaid` DOMPurify crash `144/160`, CUDA `DePlot`). | [opensource_findings.md](./opensource_findings.md) |
| **Web Research (SOTA & Standards)** | **5 iterations**, **21 queries**, **24 canonical sources (`S1..S24`, `26` unique `https://` URLs) + 1 ACL 2026 PDF** (`46` unique `https://` URLs across OS/Web/Comparison + `1` ACL PDF, `0` permanent 404s): xác lập nguyên lý Cowan $4 \pm 1$, Sweller Transient Info, LogicNLG/StructText/SCOPE numeric grounding, `L1 → L3 → L2`, ClearSpeak, và 5-way LLM gating. | [web_research.md](./web_research.md) |
| **Comparison & Arbitration** | **3 vòng phản biện + Arbiter (`APPROVED`)**: xử lý đủ **`34/34` phản biện** (`[SKP-01..14]`, `[CG-01..09]`, `[UA-01..11]`), **`5/5` REVs** (`REV-01..05`), **`3/3` Open Questions** (`OQ #1..#3`). Ngân sách LLM toàn kho `--all`: `~900–1,150` requests (`~350K–520K` in / `~160K–240K` out), ~`5.5–6.0` dev-days. | [comparison_analysis.md](./comparison_analysis.md), [brainstorm_decision_log.md](./brainstorm_decision_log.md) |
| **Phase 7 Validation (Iter 2)** | **`PASS`** (`0` critical fails, `0` WARNs — đã đóng `WARN-SRC-01` & `WARN-CON-01` từ Iteration 1 tại `#33`/`#34`). `0` home paths, `0` secrets, `git status` sạch (`?? openspec/`). | [validation_report.md](./validation_report.md) |

---

## 3. Use Cases & Contracts Identified

| UC-ID | Tên Use Case | Tóm tắt Scope | Priority |
|---|---|---|---|
| **UC-001** | AST Parity `81/81`, Post-AST Hygiene & Gating 5 Nhánh | Exclude `openspec`, `dollarmath`+`container` (NO `tasklists`/`tabs`), đồng bộ `github-alerts`+list & 7 parity fixes, Dual-ID `b-NNNN`/`r-NNNN` pre-skip, Post-AST hygiene (`[n]`, `index.md` tabs, `LaTeXML`, `<sup>`, `$$<tail>`), classifier `Rule A..G`. | High |
| **UC-002** | Typed IR (`<=3,500c`), Thuyết minh Việt–`<en>` & Kiểm định | `bs4` XSS strip, `TableIR` (5 `winner_mode`, `computed_extrema`, dịch `⭐🔥✅❌●◐○`), `DiagramIR` (inline `alt`/`par`, `&`, `<=2` branch depth), `CodeCliIR` (`#` comments, `carousel`), `AsciiIR` (directory vs decision, 5-level SDP), `ImageIR` (non-echo), `MathIR` (`trailing_prose`), `READ_VERBATIM_CLEAN` & `rich_v1` cache. | High |
| **UC-003** | Phân vai/Pause, Budget `<= 30m` (`135/145 WPM`), VRAM/RSS & `v2.1` | `VocabExtractor` chỉ nhận `b-NNNN`; vai `male_host`/`female_narrator` + pause `750/650/300 ms`; budget `135/145 WPM + pauses + 0.75m Part-0` (`<=28.0m`/`<=28.5m`, assert `<=1,800,000 ms`); `VieNeu.unload()` (`<=3,500 MiB`); stitcher `RSS <= 1.5 GiB`; rich `words=[]`; atomic manifest + per-part staging checkpoint `--resume`. | High |
| **UC-004** | Rich Badges, Highlight Không Giật & Live Fallback Sạch | `.tts-rich-block[data-tts-block="r-NNNN"]` ngoài `<Suspense>`, `TTSPlayer.vue` rich badges + `(subCueIndex+1)/subCueTotal` (cấm `v-html`, check regex `blockId`), click-to-seek an toàn, `block:'nearest'` + `outline`, `text-extractor.ts` loại `mjx-assistive-mml`/`math` & đọc qualified `<thead>` + brief notice non-table. | High |

---

## 4. Technical Highlights & Invariants

| Aspect | Decision / Specification |
|---|---|
| **Architecture & Modules (`11` groups)** | Sửa `cli.py`, `.vitepress/config.mts`, `tts_engine.py`, `audio_stitcher.py`, `models.py`, `markdown_ast.py`, `sanitizer.py`, `preprocessor.py`, `.vitepress/` (`tts-block-ids.ts`, `types.ts`, `TTSPlayer.vue`, `custom.css`, `text-extractor.ts`), `tests/` (`test_pipeline.py:410`, `test_integration_live.py:165`, `node --test`); Tạo mới **`rich_classifier.py`**, **`ir_extractors.py`**, **`math_verbalizer.py`**, **`rich_narrator.py`**. |
| **CueType & Schema (`v2.1`)** | Thêm **9 rich `CueType`s** (`table`, `image`, `script_narrative`, `diagram`, `chart`, `ascii_diagram`, `code_summary`, `script_cli`, `math`) cùng **6 `CueType`s** cũ (`15` total) trên `schemaVersion = "2.1"`, `PIPELINE_VERSION = "v2.3"`. |
| **Hardware & Runtime** | GTX 1650 (`3.63 GiB` usable): `<= 3,500 MiB` VRAM, stitcher `RSS <= 1.5 GiB`, `--all` ~`25–45m` (`~11,500` utterances); Python `>=3.12,<3.14` (`mdit-py-plugins>=0.4.0`, `beautifulsoup4>=4.12.0`), JS test `Node v26.14.0` (`node --test`). |
| **Protected Invariants** | `0` sửa `.md` gốc; bảo toàn `100%` `PROMPT_VERSION = "v2.0"` (`2,603` entries); bảo toàn Track B (`am_adam`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`, `VocabExtractor` strictly `b-NNNN`); chỉ rebuild bài `vietnamese-tts-research` lên `v2.3` sau khi sửa `github-alerts`+list (18/19 pre-bake giữ parity `b-NNNN`). |
| **Implementation Reminders** | (1) Đồng bộ `RE_CALLOUT_PREFIX` (`markdown_ast.py:23`) thêm `DANGER|INFO|DETAILS` khớp `business_analysis.md:39,74`; (2) Bổ sung `\u2500-\u259F` vào `RE_DECORATIVE_SYMBOLS` (`sanitizer.py:11-13`) & xử lý mũi tên ngữ cảnh hậu-cache giữ nguyên `v2.0`. |

---

## 5. Ready For Next Workflow

| Workflow | Command / Action | Mục đích |
|---|---|---|
| **OpenSpec Proposal & Tasks** | Tạo OpenSpec change (`proposal.md`, `design.md`, `tasks.md`, `specs/`) từ `openspec/research/tts-rich-content-narration/` | Chia 3 pha thực thi (`Phase A` AST/Parity/Classifier `2.0d` → `Phase B` IR/Narrator/Gate/Budget `2.0–2.5d` → `Phase C` VitePress/Player/Tests/Rebuild `1.5d`). |
| **Verification Before Rollout** | Chạy `pytest` + `node --test` parity `81/81` bài + `--dry-run-plan` kiểm `<= 28.0m`/`<= 28.5m` trước khi chạy `--all` | Xác nhận 100% parity `81/81`, memory/VRAM guard, và atomic staging `--resume` trên `papers/06`, `papers/02`, `guides/tts-research/vietnamese-tts-research`. |

---

## 6. Research Artifacts (`10` Files)

| File | Phase | Nội dung chính |
|---|---|---|
| [research_brief.md](./research_brief.md) | 1 | Scope, 8+ keywords, audit từng dòng codebase `v2.2`, tech constraints & gap matrix |
| [corpus_scan_report.md](./corpus_scan_report.md) | 1b | Quét định lượng `81/81` bài (`61,461` dòng), edge cases & ma trận tiêu chí gating |
| [opensource_findings.md](./opensource_findings.md) | 2 | Đánh giá **13** dự án OSS (`20` URLs), scoring matrix & 6 architectural patterns |
| [web_research.md](./web_research.md) | 3 | **5 iterations**, **21 queries**, **24** nguồn chuẩn quốc tế/SOTA (`S1..S24`), quy tắc CLT & gating |
| [comparison_analysis.md](./comparison_analysis.md) | 4 | Ma trận so sánh 13 OSS + 9 nhóm nội dung + `Option A` (`9.54/10`) & ngân sách LLM |
| [business_analysis.md](./business_analysis.md) | 5 | `UC-001..004`, gating `Rule A..G`, hợp đồng lời thoại Việt–`<en>`, `FR-001..006`, `BR-001..008` |
| [technical_spec.md](./technical_spec.md) | 6 | Kiến trúc `v2.3`, 6 IR schemas, bảng 7 parity fixes (`81/81`), `P1..P7`, `RichVerificationGate`, 11 module groups |
| [brainstorm_decision_log.md](./brainstorm_decision_log.md) | 4–6 | Understanding Lock, `DEC-01..12`, `34/34` objections, `REV-01..05`, `OQ #1..#3`, Arbiter `APPROVED` |
| [validation_report.md](./validation_report.md) | 7 | Kiểm định độc lập Iteration 1 → 2 (`PASS` 5/5 checks: Source, Consistency, Completeness, Feasibility, Gap Coverage) |
| [handoff_summary.md](./handoff_summary.md) | 7 | Tài liệu bàn giao & lộ trình chuyển sang OpenSpec / implementation |

---

## 7. Review Status Summary

| Check | Status | Notes |
|---|:---:|---|
| **Source Verification** | **✅ PASS** | `45/46` unique `https://` URLs (`+ 1` ACL 2026 PDF) trả HTTP `200`/`203` (`1` W3C `403` bot-gate verified via `search_web`); `0` permanent 404s; `74/74` existing repo paths verified (`3` new planned modules); `0` home paths/secrets; đã sửa 4 inline `[S22]` links ở Iter 2. |
| **Consistency** | **✅ PASS** | `34/34` objections, `5/5` REVs, `3/3` OQs, `9/9` rich `CueType`s, `v2.0`/`v2.1`/`v2.3`/Track B đồng bộ 100%; tổng điểm `Option A (9.540)`, `Option B (7.750)`, `Option C (7.600)` chính xác tuyệt đối ở Iter 2. |
| **Completeness** | **✅ PASS** | Đủ Phase 1–6 checklists, toàn bộ 8+ nhóm nội dung yêu cầu, tiêu chí lọc LLM 5 nhánh & fallback. |
| **Feasibility** | **✅ PASS** | Khớp GTX 1650 `3.63 GiB`, `<= 1.5 GiB` RSS, pure-Python deps, `Node v26.14.0` `node --test`, `<= 30m`/part & `git status` sạch. |
| **Gap Coverage** | **✅ PASS** | 100% khoảng trống Wave 1 được giải quyết; kèm 2 ghi chú triển khai chi tiết (`RE_CALLOUT_PREFIX` & `\u2500-\u259F`). |

---

> **Generated by**: `review-validator` (`/wf_feature_research` Phase 7)  
> **Next step**: Khởi tạo OpenSpec proposal & implementation tasks dựa trên `openspec/research/tts-rich-content-narration/`.
