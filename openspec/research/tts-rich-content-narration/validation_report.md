---
type: validation_report
feature: tts-rich-content-narration
date: "2026-12-22"
iteration: 2
status: pass
---

# Validation Report: `tts-rich-content-narration`

> Báo cáo kiểm định độc lập **Phase 7 (`/wf_feature_research` — Iteration 1 → Iteration 2)** đối chiếu toàn bộ 8 tài liệu nghiên cứu & đặc tả trong `openspec/research/tts-rich-content-narration/` cùng mã nguồn thực tế của `research_docs`, 81 bài viết `.md`, `.agents/rules/tts-vocab-track-b.md`, và xác thực HTTP trực tiếp các URL bên ngoài.

---

## Metadata

| Mục | Nội dung |
|---|---|
| **Feature** | `tts-rich-content-narration` |
| **Ngày kiểm định** | 2026-12-22 |
| **Iteration** | **2 / 2** (Đã sửa sạch `2` WARN từ Iteration 1 tại `#33` & `#34`) |
| **Số tài liệu đầu vào kiểm định** | **8** files (`research_brief.md`, `corpus_scan_report.md`, `opensource_findings.md`, `web_research.md`, `comparison_analysis.md`, `business_analysis.md`, `technical_spec.md`, `brainstorm_decision_log.md`) |
| **Kết quả tổng thể** | **✅ PASS (`0` CRITICAL FAILs, `0` WARNs)** |

---

## 1. Source Verification

**Status**: **✅ PASS** *(0 CRITICAL FAILs, 0 permanent 404s; đã đóng `WARN-SRC-01` tại Iteration 2)*

| Kiểm tra | Phạm vi | Kết quả | Bằng chứng xác thực |
|---|---|---|---|
| **External URLs — `opensource_findings.md`** | 13 OSS projects (`20` unique URLs) | **✅ PASS (`20/20`)** | 100% (`20/20`) URL GitHub / Hugging Face trả về **`HTTP 200 OK`** khi kiểm tra trực tiếp. |
| **External URLs — `web_research.md`** | 24 canonical sources `S1..S24` (`26` unique `https://` URLs) + 1 ACL 2026 PDF (`L62`) | **✅ PASS (`25/26` live + `1/26` bot-gated)** | • `24/26` URL trả **`HTTP 200 OK`** (gồm `S1`/`S2` redirect tới `poet.bornaccessible.org`, `S18` redirect tới `/core/books/abs/...`, `S21` `support.google.com/gemininotebook/answer/16212820?hl=en` trả `200 OK` + `<title>Generate Audio Overviews in Gemini Notebook</title>` qua `curl` browser UA, và cả **2/2** URL `S22` ElevenLabs trên toàn bộ `L58, L82, L127, L133, L144, L213` sau bản vá `#34` đều trả `200 OK` trực tiếp không redirect đăng nhập).<br>• `1/26` (`S19`: `pubmed.ncbi.nlm.nih.gov/11515286/`) trả **`HTTP 203`** (proxy-cached response; xác minh PMID `11515286` qua `search_web`, kèm `S20` `PMC2864034` trả `200 OK`).<br>• `1/26` (`S3`: `w3.org/WAI/tutorials/tables/caption-summary/`) trả **`HTTP 403 Forbidden`** cho CLI bot (đã ghi chú tại `web_research.md:33,62` và xác minh nội dung thật qua `search_web`).<br>• `L62` `aclanthology.org/2026.nlp4pi-1.24.pdf` trả **`HTTP 200 OK`**. |
| **External URLs — `comparison_analysis.md`** | `23` unique URLs (§6) | **✅ PASS (`23/23`)** | Khớp 100% tập URL đã xác thực ở `opensource_findings.md` & `web_research.md` (`21` `HTTP 200`, `1` `HTTP 203`, `1` `HTTP 403` W3C bot-gate đã xác minh qua `search_web`). |
| **Internal Repo Paths & Line Refs** | `77` unique repo paths across 8 files | **✅ PASS (`74/74` existing + `3` planned new)** | Spot-check toàn bộ 74 đường dẫn hiện hữu (`scripts/audio_pipeline/...`, `.vitepress/...`, `guides/...`, `papers/...`, `design-patterns/...`, `oop-principles/...`, `solid-principles/...`, `solar-energy/...`, `shared/tts-glossary.json`, `public/logo.svg`, `.env.example`, `index.md`) đều tồn tại, mọi số dòng nằm trong giới hạn tệp và khớp mã/trích dẫn thực tế (vd. `markdown_ast.py:174-176, 291-328`, `preprocessor.py:22, 120-121`, `test_pipeline.py:410`, `test_integration_live.py:165`, `custom.css:408-419`, `TTSPlayer.vue:374, 1647`, `playbook.md:260-274`, `papers/02:695-722`, `papers/04:274,786`, `papers/05:160`, `papers/07:829`, `index.md:127-163`). `3` đường dẫn chưa tồn tại tại `technical_spec.md:317-319` (`rich_classifier.py`, `ir_extractors.py`, `math_verbalizer.py` + `rich_narrator.py`) được ghi rõ là *"Tạo mới"*. |
| **Security, Home Paths & Placeholders** | Toàn bộ `8` file `.md` | **✅ PASS (`0` violations)** | `0` đường dẫn thư mục gốc người dùng tuyệt đối, `0` API key/secret thật, `0` placeholder khuôn mẫu chưa thay thế. |

---

## 2. Consistency

**Status**: **✅ PASS** *(Đã đóng `WARN-CON-01` tại Iteration 2; 100% ma trận quyết định & bất biến khớp tuyệt đối)*

| Kiểm tra chéo (Cross-Reference) | Đồng bộ? | Chi tiết & Bằng chứng |
|---|:---:|---|
| **34 Objections (`SKP-01..14`, `CG-01..09`, `UA-01..11`) + `REV-01..05` + `OQ #1..#3`** | **✅** | Khớp `34/34` phản biện, `5/5` REVs và `3/3` Open Questions đã đóng sạch xuyên suốt `brainstorm_decision_log.md`, `comparison_analysis.md`, `business_analysis.md`, và `technical_spec.md` (Arbiter `APPROVED`). |
| **`CueType` Taxonomy & Schema `v2.1`** | **✅** | `business_analysis.md` & `technical_spec.md` thống nhất 100% **9 rich `CueType`s** (`table`, `image`, `script_narrative`, `diagram`, `chart`, `ascii_diagram`, `code_summary`, `script_cli`, `math`) mở rộng tương thích ngược trên **6 `CueType`s** hiện tại trong `models.py:10` & `types.ts:139` (`15` tổng cộng), `schemaVersion = "2.1"`, `PIPELINE_VERSION = "v2.3"`. |
| **Cache, Corpus & Track B Invariants** | **✅** | Khớp across all docs: `81` bài mục tiêu (`61,461` dòng, `3,176,924` bytes, `19` pre-baked trong `public/audio/audio-manifest.json`), `PROMPT_VERSION = "v2.0"` giữ nguyên (`2,603` tệp `.json` xác thực trong `.cache/audio_pipeline/llm/`), cache tách biệt `.cache/audio_pipeline/rich/` (`rich_v1`) và `.cache/audio_pipeline/parts/`, Track B giữ nguyên `am_adam`, `kokoro-onnx>=0.6.1`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`, `VocabExtractor` chỉ nhận `b-NNNN` clean prose, `<= 28.5m`. |
| **Weighted Score Arithmetic (`opensource_findings.md` & `comparison_analysis.md`)** | **✅** | • `opensource_findings.md` §3.2 (`13` dự án): dùng chuẩn làm tròn half-up nhất quán (`Unstructured = 7.225 -> 7.23`, tương tự `8.875 -> 8.88`, `7.875 -> 7.88`, `7.825 -> 7.83`, `7.075 -> 7.08`, `6.875 -> 6.88`).<br>• `comparison_analysis.md` §5 (`L85–91`, đã kiểm chứng lại sau `#33`): **`Option A = 9.540` (`9.54 / 10`)**, **`Option B = 7.750` (`7.75 / 10`)**, **`Option C = 7.600` (`7.60 / 10`)** — khớp chính xác 100% theo trọng số `25% / 30% / 25% / 20%`. |

---

## 3. Completeness

**Status**: **✅ PASS** *(0 thiếu sót)*

| Hạng mục kiểm tra | Đạt? | Bằng chứng chi tiết |
|---|:---:|---|
| **Checklist Phase 1–6** | **✅** | Đủ 8 tài liệu nguồn (Brief, Corpus Scan, OSS Findings, Web Research, Comparison, BA, Tech Spec, Decision Log), đầy đủ UC (`UC-001..004`), FR (`FR-001..006`), NFR (`NFR-001..003`), BR (`BR-001..008`), Mermaid Architecture + ERD + Sequence, 11 nhóm module (`technical_spec.md` §7), Verification Matrix (`pytest` + `node --test`). |
| **Tables (tiêu chí, cột/dòng, so sánh, thắng cuộc)** | **✅** | `TableIR` (`612` GFM + `32` HTML `rowspan`/`colspan` + `95`-subset boxed `╔═╦═╗`), 5 `winner_mode`, sampling `> 5` dòng từ `computed_extrema` + `total_rows`, dịch `⭐🔥✅❌●◐○`, mở rộng header (`Sing.` → `Singleton`), gọn `hub`/`lookup` `"{key}: {value}"`, mẫu `P1`. |
| **Charts / Plots** | **✅** | `ChartIR` (`3` Mermaid `pie`/`gantt`/`quadrantChart` + `13` ASCII bar/radar/2D plots + ảnh đồ thị kèm caption) theo khung `L1 → L3 → L2`, cấm L4 và cấm đọc ký tự `██` hay tọa độ thô (`P2`). |
| **Diagrams + Sequence & Branching (`rẽ nhánh`)** | **✅** | `MermaidExtractor` (9 dialects, `&` fan-out, `> 4` subgraph gom `<= 4` tầng, ẩn intro lặp sau heading) + `P3` (`sequenceDiagram` tóm tắt trước → từng bước theo thứ tự thời gian kèm `alt`/`par`/`opt`/`loop` **inline đúng bước kích hoạt** + Rewind Cue; pure decision flowcharts duyệt theo nhánh, độ sâu lồng `<= 2`). |
| **Images** | **✅** | `ImageIR` (`16` MD weak alt + `0` HTML `<img>` + `1` `public/logo.svg`): zero-VRAM non-echo anchor (`caption_immediately_follows` tránh lặp `Figure N:`), loại badge & `logo.svg` (`P7`). |
| **Code Samples** | **✅** | `CodeCliIR` (`391` prog + `80` config/query + `1` `txt` + `8` untagged + `2` `carousel` + `1` indented TOC) dùng `ast.parse`/lexer Pure-Python, giữ `#` option/verify/`❌`/`✅`, tóm 2–4 câu mục đích/I-O/logic (`P4`), `carousel` đối chiếu 2 slide, chống `"chấm"` multi-dot trong `<en>`. |
| **Scripts (Narrative vs CLI/Code)** | **✅** | Phân tách rạch ròi `READ_VERBATIM_CLEAN` (`25` prompt/narrative/checklist + boxed checklists `Rule A`/`Rule F`: đọc đủ kèm `[UPPER_VAR]`/`[lowercase phrase]`/`[SEEN]`, tóm JSON 1 câu, signposts vào/ra, pause theo nhóm) vs `SUMMARIZE_GIST` (`script_cli` `93` CLI/bash/redis/cron `Rule D`: mô tả mục đích, flags & đọc cổng từng chữ số ngoài `<en>`). |
| **ASCII (Thành phần chính + Cấu trúc chi tiết)** | **✅** | `AsciiIR` (`339` box-drawing, `284` tree, `11` verdict, `3` anatomy incl. `190L` SDP): tách `ascii_directory_tree` vs `ascii_decision_tree` (cấm *"cây thư mục"* ở sơ đồ lựa chọn), `190L` SDP đủ 5 nhóm chức năng, `0%` `\u2500-\u259F` (`P5`/`P6`). |
| **Newly Discovered Elements & LLM Gating** | **✅** | Bao phủ đầy đủ `100` `$$...$$` (`MathIR.trailing_prose` `REV-01`), `750` `$...$` vs `21` bẫy tiền tệ, `2,768` LaTeXML SRE, `135` GH Alerts + `11` `:::` (`DANGER`/`INFO`/`DETAILS`) + `::: tabs`, `4` `<div class="tip custom-block">`, `363` checklists, `2,024` inline code, `1,185` `[n]` (`Table[1]`/`Eq.[12]` vs `[35]`), `19` `h5`/`h6`, `25` HTML entities, `8` NUL bytes (`papers/02`), `15/81` parity, bỏ check `0.45x`, cùng 5-way gating (`SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN`, `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, `CONTEXTUAL_NARRATE`). |

---

## 4. Feasibility

**Status**: **✅ PASS** *(0 blockers)*

| Hạng mục khả thi | Kiểm chứng thực tế | Ghi chú |
|---|---|---|
| **Hardware & VRAM (`<= 3,500 MiB`)** | **✅** | `nvidia-smi` xác thực **`NVIDIA GeForce GTX 1650` (`4,096 MiB` total, `3,661 MiB` free ≈ `3.63 GiB`)**. Kiến trúc Pure-Python thêm **`0.0 MiB` VRAM**; `VieNeu.unload()` clear `_fused`/`_graphs` + `torch.cuda.synchronize()` trước `MMS_FA`; `RSS <= 1.5 GiB` qua clear buffer; CPU `fp32` (`batch_size=1`, `~4–8 GB` RAM) giới hạn chỉ cho `--article` lẻ. |
| **Pure-Python Dependencies** | **✅** | `.venv` hiện có `markdown-it-py==4.4.0`, `vieneu==3.8.7`, `kokoro-onnx==0.6.1`, `soxr==1.2.0`, `torch==2.8.0`, `torchaudio==2.8.0`, `openai==3.72.0`, `transformers==4.57.6`; chỉ bổ sung đúng 2 gói thuần Python **`mdit-py-plugins>=0.4.0`** & **`beautifulsoup4>=4.12.0`** (đã loại bỏ C-ABI `py-tree-sitter`, Rust `MathCATForPython`, Node `mermaid` DOMPurify crash 144/160, và CUDA `DePlot`). |
| **Node Test Alignment (`package.json`)** | **✅** | `package.json` dùng `vitepress ^1.6.4` và không cài `vitest`; môi trường chạy **`Node v26.14.0`** hỗ trợ sẵn `node --test` (zero extra JS devDeps). |
| **Duration Budget (`<= 30m`) & Crash Recovery** | **✅** | Budget thống nhất `135/145 WPM + pauses + 0.75m Part-0` (`<= 28.0m` / `<= 28.5m` kèm Track B) + post-stitch assert `<= 1,800,000 ms`, cập nhật `test_pipeline.py:410` & `test_integration_live.py:165`; atomic commit `audio-manifest.json` + Per-Part Staging Checkpoint (`.cache/audio_pipeline/parts/`) cho `--resume`. |
| **Offline / Fallback & Git Cleanliness** | **✅** | Offline `deterministic_rich_fallback(IR)` + `RichVerificationGate` + `sanitize_vieneu_tts_text()` (cùng guard `should_cache` không làm bẩn cache LLM); `git status --short` chỉ có `?? openspec/`, **`0` sửa đổi code nguồn hay bài `.md`**. |

---

## 5. Gap Coverage

**Status**: **✅ PASS** *(100% gaps từ `research_brief.md` & `corpus_scan_report.md` được phủ bởi `business_analysis.md` & `technical_spec.md`; kèm 2 ghi chú chi tiết khi implement OpenSpec)*

| Khoảng trống từ Wave 1 (`research_brief` + `corpus_scan_report`) | Phủ trong BA & Tech Spec? | Cơ chế xử lý đích |
|---|:---:|---|
| Bỏ sót `1,287` fences (`160` Mermaid, `553` unlabeled, `574` labeled) + `1` indented + `37` `html_block` + `16` images | **✅** | `r-NNNN` Pre-Skip Dual-ID + `Rule A..G` 5-Way Classifier + `IR Extractors` + `P1..P7` + `READ_VERBATIM_CLEAN`. |
| Nén cụt `612` GFM tables (`"Bảng so sánh gồm N dòng..."`) & mất `32` HTML tables + `95` boxed ASCII tables | **✅** | `TableIR` (`bs4` 2D grid + `<math>`, 5 `winner_mode`, `computed_extrema` sampling, dịch icon trước sanitizer, mở rộng viết tắt). |
| Rò `100` `$$...$$`, `2,768` LaTeXML SRE + `414` hidden chars, `21` bẫy tiền tệ, `MathIR.trailing_prose`, `8` NUL bytes | **✅** | Safe Pre-AST Currency Shield (không tách `$$(?=\S)` pre-AST), Post-AST hygiene (`LaTeXML`, `1 1 1`, `$$<tail>`), `P7` semantic anchor + `trailing_prose` continuity. |
| Lệch DOM Parity `15/81` bài (`github-alerts`+list, `tasklists`/`tabs`, `math_block`, `.custom-block-title`, `math_inline`, `&amp;`, `linkify`, `<div>` lẻ) | **✅** | Bảng 7 quy tắc parity §3.2 (`81/81` cross-runtime test `pytest` + `node --test`), `.tts-rich-block` ngoài `<Suspense>`, rebuild `vietnamese-tts-research` `v2.3`. |
| Rò `::: danger/info/details` & `::: tabs` (`index.md`), mất `19` `h5/h6`, `[n]` citations, `10<sup>6</sup>`, `0.45x` length check | **✅** | Post-AST hygiene (`index.md` `== <Tab>` → ngắt lộ trình, `Table[1]`/`Eq.[12]` vs `[35]`, `<sup>`), hỗ trợ `h5`/`h6`, thay `0.45x` bằng `RichVerificationGate` (`<=200c` sạch `<en>`, anti-multi-dot). |
| UX `TTSPlayer.vue` & Live Fallback `text-extractor.ts` (`mjx-assistive-mml`, multi-row `<thead>`, `padding-left` giật bảng, `block:'center'`) | **✅** | `TTSPlayer.vue` rich badges + `(subCueIndex+1)/subCueTotal`, click `.tts-rich-block`, `block:'nearest'` + `outline`; `text-extractor.ts` reject `mjx-assistive-mml`/`math`, qualified `<thead>` summary, 3–5 từ cho non-table `.tts-rich-block`. |
| **Ghi chú chi tiết khi triển khai (`NOTE-GAP-01/02`)** | **ℹ️** | 1. **`RE_CALLOUT_PREFIX` (`markdown_ast.py:23`)**: `business_analysis.md:39, 74` đã yêu cầu bổ sung `DANGER|INFO|DETAILS`; cần bảo đảm Module #5 trong pha OpenSpec cập nhật regex dòng `:23` khớp `_assign_role_and_speaker` (`:135-138`).<br>2. **Box-drawing `RE_DECORATIVE_SYMBOLS` (`sanitizer.py:11-13`) & `860` mũi tên inline (`sanitizer.py:188`)**: cần bổ sung `\u2500-\u259F` vào `sanitizer.py` (khớp `RichVerificationGate` `glyph_free`) và tinh chỉnh mũi tên theo ngữ cảnh hậu-cache để giữ nguyên `PROMPT_VERSION = "v2.0"`. |

---

## Summary

| Check | Status | Issues Count |
|---|---|---:|
| **1. Source Verification** | **✅ PASS** | 0 |
| **2. Consistency** | **✅ PASS** | 0 |
| **3. Completeness** | **✅ PASS** | 0 |
| **4. Feasibility** | **✅ PASS** | 0 |
| **5. Gap Coverage** | **✅ PASS** | 0 (2 minor implementation notes) |
| **Overall (Iteration 2)** | **✅ PASS** | **0 CRITICAL FAILs / 0 WARNs** |

---

## Actions Taken (Iteration 1 → Iteration 2)

| Iteration | Issues Fixed | Remaining |
|---|---|---|
| **1 → 2** | 1. **`WARN-SRC-01` (`#34`)**: `@web-researcher` cập nhật 4 liên kết inline `[S22]` tại `web_research.md` (`L127, L133, L144, L213`) sang đường dẫn `/how-to-guides-for-elevenreader/...`; tái kiểm tra HTTP xác nhận **100%** URL ElevenLabs trả `200 OK` trực tiếp (`46` unique `https://` URLs hợp nhất + `1` ACL PDF, `0` 404).<br>2. **`WARN-CON-01` (`#33`)**: `@primary-designer` sửa phép tính tổng điểm có trọng số trong `comparison_analysis.md` §5 (`L91`): `Option B` `7.600 → 7.750` và `Option C` `7.550 → 7.600` (giữ nguyên `Option A = 9.540`); `git status --short` giữ nguyên chỉ `?? openspec/`. | **0** (Đạt **PASS** toàn diện 5/5 checks) |

---

> **Generated by**: `review-validator` (`/wf_feature_research` Phase 7)  
> **Next step**: Chuyển sang [handoff_summary.md](./handoff_summary.md) và triển khai OpenSpec (`/wf_feature_plan` / `openspec` proposal & tasks).
