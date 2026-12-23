---
type: research_brief
feature: tts-rich-content-narration
date: "2026-12-22"
target_repo: .
status: phase_1_complete
---

# Research Brief: Tối Ưu Hóa Đọc & Diễn Giải Nội Dung Phức Tạp (`tts-rich-content-narration`)

> Tài liệu Phase 1 (`/wf_feature_research`) cho bài toán nâng cấp pipeline TTS song ngữ Việt–Anh của kho `research_docs` nhằm xử lý và thuyết minh tự nhiên các thành phần Markdown phi tuyến tính / giàu cấu trúc trước khi tổng hợp giọng nói.

---

## 1. Thông Tin Chung

| Mục | Nội dung |
|-----|----------|
| **Tên tính năng** | `tts-rich-content-narration` |
| **Ngày tạo** | 2026-12-22 |
| **Input source** | Yêu cầu nghiên cứu tối ưu hóa đọc các thành phần tài liệu khó trong pipeline TTS hiện tại |
| **Target System** | Kho tài liệu VitePress `research_docs` (`81` bài `.md` mục tiêu) + Python offline pipeline (`scripts/audio_pipeline/`) + Client Wasm Player (`.vitepress/tts/`, `.vitepress/theme/components/TTSPlayer.vue`) |
| **Phiên bản pipeline hiện hành** | `schemaVersion = "2.1"`, `PROMPT_VERSION = "v2.0"`, `PIPELINE_VERSION = "v2.2"` (19/81 bài đã pre-bake trong `public/audio/audio-manifest.json`) |

## Input Từ Người Dùng

> Tối ưu hóa cách pipeline TTS song ngữ (Việt + Anh) đọc các thành phần Markdown khó / phi tuyến tính:
> - **Bảng (Tables)**: cần nêu rõ tiêu chí, cột/dòng biểu diễn gì, so sánh cái gì, mục nổi bật / thắng cuộc.
> - **Biểu đồ / Trực quan hóa dữ liệu (Charts / Plots)**: tóm tắt + chỉ số chính / xu hướng / kết quả nổi bật.
> - **Sơ đồ (Diagrams)**: tóm tắt + thành phần + quan hệ; đặc biệt **Sequence diagram & nhánh rẽ (`rẽ nhánh`)**: tóm tắt trước, rồi chi tiết theo từng bước có thứ tự, và mô tả rõ các nhánh chính.
> - **Hình ảnh (Images)**: Markdown images, HTML `<img>`, SVG, alt text yếu hoặc thiếu chú thích.
> - **Code mẫu (Code samples)**: tóm tắt đặc điểm, vai trò, logic chính thay vì bỏ qua im lặng hoặc đọc cú pháp thô.
> - **Scripts**: phân biệt rạch ròi **narrative / prompt / content scripts** (đọc đầy đủ nội dung) vs **tool / CLI / shell scripts** (mô tả mục đích, tác dụng, flags/lệnh chính).
> - **ASCII diagrams / trees / box drawings**: mô tả các thành phần chính và nội dung/cấu trúc chi tiết.
> - **Các thành phần thể hiện kém khác** phát hiện được trong codebase & corpus + **bộ tiêu chí tiền xử lý & lọc bằng LLM** trước bước đọc TTS.

## Phân Tích Sơ Bộ

```text
Pipeline hiện tại (v2.2) giải quyết tốt văn xuôi Việt–Anh, Mục Lục (toc 1.20x), Intro 2 giọng (intro_v3),
và Phụ lục Từ vựng Track B (vocab_glossary), NHƯNG gần như "mù" trước nội dung phi tuyến tính:

1. Toàn bộ 1,287 fenced blocks (160 mermaid, 553 unlabeled ASCII/charts/prompts, 574 code/CLI/config),
   1 indented code_block, 37 html_block (HTML <table>, custom div), và 16 inline images bị BỎ QUA 100%.
2. Toàn bộ 612 Markdown tables bị nén thành 1 câu cụt cố định ("Bảng so sánh gồm N dòng về C1, C2, C3, C4."),
   mất sạch giá trị ô, xu hướng, tiêu chí thắng/thua và gây lặp câu y hệt nhau (vd. 9 bảng Pattern giống hệt).
3. Công thức toán (100 đoạn $$...$$), arXiv MathML noise (start_POSTSUBSCRIPT, caligraphic_O, italic_*),
   tiêu đề h5/h6 (19 mục), inline HTML (<sup>), và code_inline dày đặc đi thẳng vào văn xuôi hoặc bị cắt.
4. Phát hiện sẵn 3 điểm lệch DOM Parity giữa Python markdown_ast.py và VitePress tts-block-ids.ts:
   - Container có caption (::: warning Tiêu đề): Python gộp tiêu đề vào paragraph, DOM tách .custom-block-title.
   - Math block $$...$$ có chữ cái: Python giữ thành block `p`, VitePress math:true biến thành math_block.
   - Email/URL trần: VitePress linkify:true tách inline children làm lệch khoảng trắng khi băm fnv1a_hex6.
5. Ràng buộc cứng cần tôn trọng: không sửa .md gốc, bảo toàn cache thân bài v2.0 khi có thể (hoặc cô lập
   cache tầng rich-content), giữ schemaVersion = "2.1", phần <= 30m, và ngân sách/latency LLM hợp lý.
```

---

## 2. Feature Overview & Research Scope

### 2.1 Bối Cảnh (Context)

Kho `research_docs` gồm **81 bài Markdown** (`guides/`, `papers/`, `design-patterns/`, `oop-principles/`, `solid-principles/`, `solar-energy/`, `index.md`, `research_skills_sota.md`), sinh ra **8,322 `ArticleBlock`** hiện hữu trên AST (`4,569 p`, `2,856 h1–h4`, `612 table`, `285 callout`), nhưng đang bỏ rơi hoặc bóp méo một lượng lớn tri thức kỹ thuật cốt lõi nằm trong các khối phi tuyến tính.

Khi nghe bài viết bằng audio mà thiếu các thành phần này:
- Người nghe nghe tiêu đề *"2.2 Quy Trình Vận Hành 3 Bước"* hoặc *"10.3 Xếp Hạng Final"* nhưng khối Mermaid/ASCII/Chart ngay bên dưới bị bỏ qua hoàn toàn → **đứt gãy mạch hiểu**.
- Ngược lại, mọi bảng so sánh đều chỉ đọc *"Bảng so sánh gồm 8 dòng về Công cụ, Loại, Best for, Production Monitoring."* → người nghe biết có bảng nhưng **không biết công cụ nào thắng, trade-off là gì**.
- Các khối ` ```markdown ` chứa kịch bản/prompt thực hành (vd. `guides/rea-research/rea_practical_implementation_playbook.md`) bị bỏ qua như code C++/Java vì AST không phân biệt **script nội dung cần đọc** với **code/CLI cần tóm tắt**.
- Ở các bài paper arXiv (`papers/02_twibot22_benchmark.md`, `03_sybilgat_2024.md`, `04_graph_clustering_survey.md`, `06_cluster_aware_anomaly.md`), chuỗi ký tự scrape MathML (`start_POSTSUBSCRIPT`, `caligraphic_O`) và bảng HTML `<table border="1">` làm vỡ giọng đọc hoặc mất toàn bộ bảng benchmark.

### 2.2 Mục Tiêu (Objectives)

- **O-01 (Phân loại & Gating tiền xử lý bằng LLM / Heuristic)**: Thiết kế tầng phân loại thông minh (AST classifier + LLM gating criteria) để quyết định cho từng block phi tuyến tính: *đọc đầy đủ* (narrative/prompt scripts), *diễn giải theo mẫu cấu trúc* (tables, charts, diagrams, sequence/branching, ASCII), *tóm tắt vai trò/logic* (code, CLI scripts), *mô tả ngữ cảnh* (images), hay *làm sạch/lược bỏ* (MathML scrape noise, decorative boxes, URL trần).
- **O-02 (Mẫu lời thoại tối ưu tải nhận thức khi nghe — Audio-First Verbalization)**: Định nghĩa cấu trúc lời thoại tiếng Việt tự nhiên kết hợp `<en>...</en>` cho từng loại thành phần: kết luận/tổng quan trước (gist-first), tiêu chí & người thắng trong bảng/chart, tuần tự theo bước + mô tả rẽ nhánh rõ ràng trong sequence/flowchart, đọc trọn vẹn kịch bản văn bản vs tóm tắt ý định/flag trong CLI.
- **O-03 (Bảo toàn Đồng bộ DOM, Cache & Schema `v2.1`)**: Đảm bảo mọi block mới được đọc hoặc tóm tắt đều ánh xạ an toàn với `data-tts-block` trên VitePress (bao gồm khắc phục các lệch parity hiện tại), không phá `PROMPT_VERSION = "v2.0"` của đoạn văn xuôi thuần, không vượt trần `<= 30 phút/part`, và tương thích `schemaVersion = "2.1"`.
- **O-04 (Chiến lược VLM/OCR/AST cho Hình ảnh & Sơ đồ)**: Đánh giá chi phí/khả thi của xử lý ảnh (`16` inline images + potential SVG/HTML img) và phân tích AST/DSL có cấu trúc cho Mermaid (`160` blocks), ASCII (`553` unlabeled fences), HTML tables (`37` `html_block`), và LaTeX/MathML.

### 2.3 Phạm Vi Nghiên Cứu (Research Scope)

| Nhóm Nội Dung | In Scope (Trong phạm vi nghiên cứu) | Out of Scope (Ngoài phạm vi) |
|---|---|---|
| **1. Tables** | Bảng GFM (`612` tables) và HTML `<table border="1">` trong `papers/` (`html_block`): nhận diện loại bảng (so sánh, benchmark, ma trận quyết định, metadata thuộc tính), đọc tiêu chí, xu hướng & mục nổi bật/thắng cuộc. | Đọc nguyên văn từng ô theo hàng ngang không ngữ cảnh như screen-reader cổ điển với bảng >3 cột. |
| **2. Charts / Plots** | Biểu đồ Mermaid (`pie`, `quadrantChart`), biểu đồ thanh/radar ASCII (`███`, `░░░`), và ảnh biểu đồ thực nghiệm (`parameter_*.jpg`). | Tạo biểu đồ mới hay chỉnh sửa số liệu bài gốc. |
| **3. Diagrams (General, Sequence, Branching)** | Mermaid `graph`/`flowchart` (104), `classDiagram` (34), `sequenceDiagram` (16), `mindmap` (2), `stateDiagram-v2` (1), `gantt` (1) và sơ đồ luồng ASCII: quy tắc *tóm tắt trước → từng bước có thứ tự → mô tả các nhánh chính*. | Render lại đồ họa Mermaid trên UI ngoài highlight block hiện có. |
| **4. Images** | Markdown `![alt](src)` (`16` occurrences), HTML `<img>` nếu có, chiến lược caption-context + VLM/multimodal LLM description fallback khi alt text yếu (`"Image 1: Refer to caption"`). | Huấn luyện mô hình vision cục bộ nặng trên GPU 4GB. |
| **5. Code Samples** | `java` (131), `python` (71), `rust` (51), `kotlin` (49), `typescript`/`javascript`/`jsx` (87), `sql`/`cypher`/`graphql` (31), `yaml`/`json`/`xml`/`toml`/`properties` (45), `carousel` (2), `code_block` (1): tóm tắt mục đích, vai trò, input/output & logic chính. | Đọc từng dấu ngoặc nhọn, dấu chấm phẩy hay tên biến cục bộ không có ý nghĩa kiến trúc. |
| **6. Scripts (Narrative vs CLI/Code)** | Phân biệt rạch ròi: (a) **Narrative / prompt / kịch bản** (như ` ```markdown ` prompt template, text script) → đọc đầy đủ; (b) **CLI / tool / shell commands** (`bash` 39, `redis` 47, `dockerfile` 1, inline commands) → giải thích mục đích lệnh, tác động và flag quan trọng. | Thực thi shell command trong bài viết. |
| **7. ASCII Diagrams & Trees** | `553` fenced blocks không nhãn (`<empty>`) + `1` `txt` + `1` `text`: sơ đồ hộp (`┌─┐`), cây thư mục (`├──`, `└──`), luồng mũi tên (`──▶`), sơ đồ kiến trúc tầng → nêu thành phần chính & cấu trúc phân cấp/kết nối chi tiết. | Đọc từng ký tự vẽ khung box-drawing. |
| **8. Newly Discovered Elements** | Math `$$...$$` (`100` paragraphs) & arXiv MathML noise (`start_POSTSUBSCRIPT`, `caligraphic_O`), VitePress `:::` có caption (`11`), `h5`/`h6` (`19`), checklists (`243` dòng `- [ ]`), inline HTML `<sup>`/`<text>` (`96`), dense `code_inline` (`2,024`), `carousel` (`2`), DOM parity bugs (`linkify`, `math:true`, `.custom-block-title`). | Sửa trực tiếp nội dung `.md` bài viết gốc hoặc cài `soe-vinorm` vào `.venv` chính. |

---

## 3. Keywords & Search Queries

### 3.1 Primary Keywords
1. `accessible table linearization screen reader summarization TTS`
2. `Mermaid diagram sequence flowchart natural language description LLM`
3. `chart to text data visualization audio description accessibility`
4. `code summarization for blind developers screen reader audio`
5. `ASCII art directory tree box drawing verbalization LLM`
6. `document to podcast LLM content filtering gating markdown AST`
7. `cognitive load audio narration gist first progressive disclosure`
8. `LaTeX MathML speech verbalization Speech Rule Engine Vietnamese`

### 3.2 Secondary Keywords
- `W3C WAI tables diagrams alt text accessibility guidelines`
- `Diagram Center image description guidelines charts graphs`
- `NotebookLM Audio Overviews technical document narration`
- `StructJumper tree-based code navigation audio accessibility`
- `HTML table rowspan colspan semantic linearization`
- `bilingual Vietnamese English code-switching technical TTS normalization`

### 3.3 Domain-Specific Terms
- **Gist-First / Progressive Disclosure**: Nguyên tắc trình bày tóm tắt mục đích & kết luận tổng thể trước khi đi vào chi tiết từng bước hoặc nhánh, giúp người nghe xây khung tư duy (mental model) mà không quá tải trí nhớ làm việc (working memory).
- **Content Gating / Pre-classification**: Bước phân loại block trước khi gọi TTS/LLM để quyết định chiến lược (`read_verbatim` vs `structured_summary` vs `narrative_walkthrough` vs `skip_noise`).
- **DOM Parity (`blockId` 1:1 Sync)**: Sự khớp tuyệt đối về số thứ tự `b-NNNN-<fnv1a_hex6>` giữa Python `markdown_ast.py` và VitePress `tts-block-ids.ts` để click-to-seek và highlight `.tts-reading` không bị lệch đoạn.
- **MathML Scrape Artifacts**: Chuỗi văn bản lỗi phát sinh khi trích arXiv HTML thành Markdown (vd. `start_POSTSUBSCRIPT`, `caligraphic_O`, `italic_H`, `blackboard_P`), lặp lại công thức nhiều lần dưới dạng chữ thô.
- **Narrative Script vs Command Script**: Sự phân biệt giữa block chứa kịch bản văn xuôi / prompt mẫu (đọc nguyên văn) và block chứa câu lệnh công cụ / CLI / Docker / SQL (tóm tắt mục đích, hiệu ứng và tham số cốt lõi).

### 3.4 Search Queries (Pre-defined)

| # | Query | Target | Priority |
|---|-------|--------|----------|
| 1 | `"W3C" OR "Diagram Center" guidelines describing complex tables charts flowcharts diagrams audio` | Accessibility Standards | High |
| 2 | `"sequence diagram" OR "flowchart" OR "mermaid" to natural language text summarization LLM` | Diagrams & Branching | High |
| 3 | `"code summarization" OR "CLI command" audio narration blind developers screen reader` | Code & CLI Scripts | High |
| 4 | `"table-to-text" OR "chart-to-text" LLM cognitive load comparison benchmarks` | Tables & Charts | High |
| 5 | `"Podcastfy" OR "Docling" OR "MarkItDown" markdown code tables diagrams extraction` | Open Source Tools | High |
| 6 | `"MathJax" "Speech Rule Engine" OR "MathSpeak" LaTeX verbalization offline Python` | Math / LaTeX | Medium |

---

## 4. Current System Analysis

### 4.1 Related Features in Project

| Feature | Module / File | Relevance | Notes |
|---|---|---|---|
| **Python Markdown AST & Splitter** | `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` | **High** | Dùng `MarkdownIt("gfm-like", {"linkify": False})` tách `ArticleBlock`, gán vai Nam/Nữ, tạo `blockId`, chia part `<= 28.0m` tại `H2`/`H3`. |
| **LLM Preprocessor & Cache** | `scripts/audio_pipeline/audio_pipeline/preprocessor.py` | **High** | Chuẩn hóa từng block sang `<en>...</en>` qua OpenAI-compatible proxy (`PROMPT_VERSION = "v2.0"`), batch `8` items / `5000` chars, circuit breaker. |
| **Deterministic Sanitizer** | `scripts/audio_pipeline/audio_pipeline/sanitizer.py` | **High** | Xóa emoji/biểu tượng, khử phiên âm bồi Edge-TTS, mở rộng số `< 10000`, tách CamelCase & acronym trong `<en>`. |
| **Local NLP Fallback** | `scripts/audio_pipeline/audio_pipeline/nlp_fallback.py` | **High** | Chạy offline khi tắt/lỗi LLM; chỉ mở rộng 5 mẫu Big-O cơ bản, `%`, `P95`, `->` và gắn `<en>` theo từ điển/heuristic. |
| **Podcast Intro & Outline** | `scripts/audio_pipeline/audio_pipeline/intro_generator.py` | **Medium** | Sinh 4 lượt thoại `intro_dialogue` (`intro_v3`) dựa trên `sectionCount` & `outlineSections`; mẫu tốt cho prompt tóm tắt có kiểm soát. |
| **Vocab Extractor & Noise Filter** | `scripts/audio_pipeline/audio_pipeline/vocab_extractor.py` | **High** | Đã có `RE_LATEX_NOISE`, `RE_MATHML_ARTIFACT`, `RE_SKIP_SECTION` và `_build_clean_digest()` (`<= 14k` chars) — thân bài chưa tái sử dụng bộ lọc này. |
| **Pipeline Orchestrator & Models** | `scripts/audio_pipeline/audio_pipeline/cli.py`, `models.py` | **High** | Điều phối `v2.2`: AST → Vocab → Preprocessor → VieNeu GPU → Kokoro CPU → Stitcher → `MmsForcedAligner` GPU → Opus/Manifest `v2.1`. |
| **Audio Stitcher & Aligner** | `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`, `aligner.py` | **Medium** | Chuẩn hóa `-16 LUFS` (`alimiter` + 2-pass `loudnorm`), khoảng nghỉ theo role/type, `MmsForcedAligner` căn chỉnh `a-z'` theo chunk `<= 24s`. |
| **VitePress DOM Block Plugin** | `.vitepress/plugins/tts-block-ids.ts`, `.vitepress/config.mts` | **High** | Gắn `data-tts-block` lên HTML lúc build SSG (`math: true`, `withMermaid`). Phải khớp `1:1` với `markdown_ast.py`. |
| **Client Player & Live Fallback** | `.vitepress/theme/components/TTSPlayer.vue`, `.vitepress/tts/preprocessing/text-extractor.ts`, `.vitepress/tts/types.ts`, `.vitepress/tts/streaming/range-streamer.ts` | **High** | Phát Opus Range Stream (`schemaVersion === '2.1'`), highlight `[data-tts-block]`, click-to-seek; live fallback dùng `TreeWalker` bỏ `code/pre/svg/img` và đọc bảng từng ô `td/th`. |

---

### 4.2 Existing Code Patterns (Line-by-Line Audit Across Element Types)

Kết quả quét đối chiếu toàn bộ `81` bài Markdown với `markdown_ast.py`, `tts-block-ids.ts`, `preprocessor.py`, `sanitizer.py`, `nlp_fallback.py` và `public/audio/`:

#### A. Bảng biểu (`table_open`: 612 bảng GFM; `html_block` chứa `<table`: các bảng HTML trong `papers/`)
- **Markdown GFM Tables — TRUNCATED SEVERELY**:
  - `scripts/audio_pipeline/audio_pipeline/markdown_ast.py:291-328` (`parse_markdown_file`): Khi gặp `table_open`, vòng lặp chỉ đọc `tt.content` của `inline` bên trong `thead_open..thead_close` (L298-305), đếm số `tr_open` ngoài `thead` (L302-303), cắt tối đa **4 cột đầu** (`header_cols[:4]`, L308), và thay thế toàn bộ bảng bằng 1 câu cứng:
    `f"Bảng so sánh gồm {row_count} dòng về {cols_desc}."` (L310) hoặc `f"Bảng dữ liệu gồm {row_count} dòng."` (L312).
  - `scripts/audio_pipeline/audio_pipeline/markdown_ast.py:141-142`: `_assign_role_and_speaker` gán `role = "table"`, `speaker = "female_narrator"`.
  - `scripts/audio_pipeline/audio_pipeline/cli.py:241-245`: ánh xạ `blk.role == "table"` về `cue_type = "body"` (không có `CueType = "table"` trong `models.py:10`).
  - **Bằng chứng thực tế trong `public/audio/`**: Ở `public/audio/design-patterns/01-creational-patterns/part-00.timestamps.json`, 9 bảng thuộc tính khác nhau bị biến thành **cùng một chuỗi y hệt**: `"Bảng so sánh gồm 4 dòng về Thuộc tính, Giá trị."`. Ở `public/audio/guides/rag_kag_evaluation_guide/part-00.timestamps.json` (`cue-0078`, `cue-0092`), bảng benchmark F1 (`Dataset, RAG (F1), KAG (F1), Cải thiện`) và bảng `❌ Anti-Pattern, ✅ Nên làm` mất sạch số liệu/nội dung, và emoji `❌`/`✅` còn sót trong `textPreview` trước khi `preprocessor.py` gọi `strip_decorative_symbols`.
  - **Lưu ý DOM Parity**: `.vitepress/plugins/tts-block-ids.ts:69-79` và `:164-187` tính `data-tts-block` trên `<table>` bằng đúng `fnv1aHex6(summaryTxt)` giống Python (`markdown_ast.py:318`). Nếu thay `summary_txt` bằng diễn giải chi tiết ở Python mà không tách riêng `hash_source` (hoặc giữ nguyên thuật toán `hash_source` trên `<table>`), `blockId` sẽ lệch `100%` với DOM!
- **HTML Tables (`html_block`) — SKIPPED 100%**:
  - `markdown_ast.py:174-176` và `tts-block-ids.ts:92-95` bỏ qua hoàn toàn `tok.type == "html_block"`. Trong `papers/02_twibot22_benchmark.md:84-810`, 3 bảng benchmark HTML phức tạp (`rowspan="3"`, `colspan="6"`, so sánh TwiBot-20 vs TwiBot-22) bị nuốt im lặng hoàn toàn.
- **Live Browser Fallback (`.vitepress/tts/preprocessing/text-extractor.ts`) — MANGLED**:
  - `text-extractor.ts:91-94` tách mỗi `td`, `th` thành paragraph riêng, và `mergeShortSegments` (`L154-181`) gộp các ô `< 20` ký tự bừa bãi mà không gắn tên cột/hàng.

#### B. Biểu đồ & Trực quan hóa dữ liệu (Charts / Plots)
- **Mermaid Charts (`pie`, `quadrantChart`) — SKIPPED 100%**:
  - `guides/rag_database_implementation_guide.md:972-979` (`mermaid pie`) và `guides/tts-research/vietnamese-tts-research.md:338-358` (`mermaid quadrantChart`) được `markdown-it-py` parse thành `tok.type == "fence"` (`info="mermaid"`) và bị bỏ qua tại `markdown_ast.py:174-176` lẫn `tts-block-ids.ts:92-95`.
- **ASCII Bar Charts / Radar Charts (`<empty>` fence) — SKIPPED 100%**:
  - Tổng cộng `11` block có ký tự thanh khối `█▓▒░▆▇▅▄▃▂▁` (vd. `guides/orm_comparison_analysis.md:846-854` bảng xếp hạng `#1 Drizzle ORM 130/150 pts ⭐ WINNER`, `guides/realtime/ot_crdt_deep_dive.md:1492-1512` radar chart, `papers/ANALYSIS_zookeeper_spring_ecosystem_1B_TPS.md:211-227` throughput bars) bị bỏ qua ở `markdown_ast.py:174-176`.
- **Image Plots — SKIPPED 100%**:
  - `papers/06_cluster_aware_anomaly.md:302-309` chứa 8 ảnh đồ thị nhạy cảm tham số (`parameter_Amazon.jpg`, `parameter_cluster_imdb.jpg`...) bị bỏ qua trong `_extract_inline_text` (`markdown_ast.py:115-119`).

#### C. Sơ đồ, Sequence Diagrams & Branching Flows (160 `mermaid` blocks + ASCII flows)
- **Mermaid Diagrams (`graph`: 66, `flowchart`: 38, `classDiagram`: 34, `sequenceDiagram`: 16, `mindmap`: 2, `stateDiagram-v2`: 1, `gantt`: 1) — SKIPPED 100%**:
  - Ví dụ `guides/rea-research/rea_practical_implementation_playbook.md:21-42` (`graph TD` rẽ nhánh) và `:64-77` (`sequenceDiagram` 3 participants `Dev` → `Agent` → `CLI`). Tất cả đều là `tok.type == "fence"` (`info="mermaid"`), bị bỏ qua tại `markdown_ast.py:174-176` và `tts-block-ids.ts:92-95`.
  - Trong `.vitepress/config.mts:5-63`, VitePress render chúng thành `<div class="mermaid"><svg>...</svg></div>`, và `text-extractor.ts:24-26` loại bỏ thẻ `svg` nên live fallback cũng bỏ qua.
- **Branching / Flow ASCII Diagrams — SKIPPED 100%**:
  - `design-patterns/04-pattern-comparison.md:26-269` và `design-patterns/01-creational-patterns.md:550-558` dùng cây quyết định rẽ nhánh (`Cần tạo object? ├── ... → Factory Method`) nằm trong fence rỗng (`info=""`), bị bỏ qua 100%.

#### D. Hình ảnh (Images: `16` `inline` image tokens; SVG/HTML `<img>`)
- **Markdown Images (`![alt](url)`) — SKIPPED 100%**:
  - `markdown_ast.py:115-119` (`_extract_inline_text`) và `.vitepress/plugins/tts-block-ids.ts:51-56` (`extractInlineText`) chỉ lấy `child.type in ("text", "code_inline")` và `softbreak`/`hardbreak`. Token con `child.type == "image"` bị phớt lờ hoàn toàn (ngay cả `alt` text cũng không được đọc).
  - Một đoạn văn chỉ chứa ảnh `![Image 1: Refer to caption](https://arxiv.org/...)` (vd. `papers/03_sybilgat_2024.md:255`, `papers/06_cluster_aware_anomaly.md:113`) trả về chuỗi rỗng `""` và bị bỏ qua tại `markdown_ast.py:237-238`.
  - Live fallback `text-extractor.ts:26` loại thẻ `img` và `svg`.

#### E. Code Samples & Cấu hình (Code fences + `code_block` + `carousel`)
- **Fenced Code & Config (`574+` blocks: `java` 131, `python` 71, `rust` 51, `kotlin` 49, `ts/js/jsx` 87, `cypher/sql/graphql` 31, `yaml/json/xml/properties/toml` 45, `markdown` 13, `carousel` 2, `nginx` 2, `csv/c/css` 3) + 1 indented `code_block` — SKIPPED 100%**:
  - Bị bỏ qua toàn bộ tại `markdown_ast.py:174-176` và `tts-block-ids.ts:92-95`.
  - `TTSPlayer.vue:149` chặn sự kiện click-to-seek trên `code, pre`.
  - Đặc biệt, 2 block ` ````carousel ` (`guides/orm_comparison_analysis.md:946-1007`, `guides/orm_drizzle_vs_prisma_verdict.md:509-583`) bị `markdown-it-py` hiểu là `fence` (`info="carousel"`) chứa code Prisma/Drizzle bên trong nên cũng bị bỏ qua hoàn toàn.

#### F. Scripts: Narrative / Prompt Scripts vs Tool / CLI Scripts
- **Unlabeled / Markdown / Text Script Fences — SKIPPED BLINDLY**:
  - Hiện tại `markdown_ast.py:174-176` không có cơ chế phân biệt ngữ nghĩa bên trong `tok.type == "fence"`:
    - Các block **narrative / prompt script** (` ```markdown ` chứa lời thoại/hướng dẫn như `guides/rea-research/rea_practical_implementation_playbook.md:81-94`, `:96-105`, `:131-142`... và một số `<empty>`/`text` fences) bị bỏ qua như code Python/Java dù đây là **văn bản cần đọc đầy đủ** để người nghe hiểu prompt/kịch bản mẫu!
    - Các block **CLI / tool script** (`bash` 39 blocks như `docker run ...`, `pip install ...`, `redis` 47 blocks, `dockerfile` 1 block) cũng bị bỏ qua im lặng thay vì tóm tắt mục đích lệnh và các flag/tham số chính.
  - Ngược lại, nếu chuyển thẳng `bash` hay `markdown` thô vào `preprocessor.py` / `sanitizer.py`:
    - `sanitizer.py:188` biến `->` thành `" sang "`, `:237-238` đổi `/` và `-` trong `<en>` thành khoảng trắng (phá vỡ flag CLI kiểu `--max-batch-size` hoặc đường dẫn `/api/tts` nếu bọc `<en>`).
    - `nlp_fallback.py:68` (`ENGLISH_WORD_PATTERN`) tách từ theo dấu chấm/gạch chéo/hai chấm nên làm nát câu lệnh.

#### G. ASCII Diagrams, Cây Thư Mục & Box Drawings (`553` `<empty>` fences + `txt`/`text`)
- **ASCII Boxes, Trees & Flow Arrows — SKIPPED 100%**:
  - Hầu hết `553` fenced blocks không gắn nhãn ngôn ngữ (`<empty>`) là sơ đồ hộp kiến trúc (`┌──┬──┐`, `│`), cây thư mục/quyết định (`├──`, `└──`), hoặc luồng dữ liệu (`──▶`). Tất cả bị bỏ qua ở `markdown_ast.py:174-176`.
  - Lưu ý nếu không lọc trước khi vào `sanitizer.py`: `RE_DECORATIVE_SYMBOLS` (`sanitizer.py:11-13`) chỉ khớp các block `\u2600-\u27BF`, `\u2300-\u23FF`, `\u2B00-\u2BFF` và một số ký tự lẻ, **CHƯA bao gồm khối Unicode Box Drawing (`U+2500–U+257F`) và Block Elements (`U+2580–U+259F`)** như `┌ ─ │ └ ├ █ ░`!

#### H. Các Thành Phần Bị Xử Lý Kém / Lệch Parity Khác (Newly Discovered)
1. **LaTeX Display/Inline Math & arXiv MathML Scrape Artifacts — MANGLED / DESYNCED**:
   - Toàn kho có **`100` paragraphs chứa `$$...$$`** (nhiều công thức ma trận trong `papers/04_graph_clustering_survey.md:52-68`).
   - `markdown_ast.py:259-261` chỉ bỏ qua paragraph khi `!re.search(r"[a-zA-ZÀ-ỹ]{2,}", text)`. Mọi khối `$$...$$` có `\text{if }`, `\frac{...}` hay `$$\mathbf{D}^{-1/2}...$$**LAPLACIAN MATRIX**` đều lọt qua và được gửi thẳng làm khối `p` cho LLM/VieNeu đọc nguyên chuỗi LaTeX!
   - Trong khi đó, `.vitepress/config.mts:66` bật `markdown: { math: true }` (`markdown-it-mathjax3`), biến `$$...$$` thành `math_block` (không phải `paragraph_open`). Kết quả đo thực tế trên `papers/04_graph_clustering_survey.md`: **Python tạo 405 blocks vs DOM chỉ có 333 `data-tts-block`** (lệch ngay từ `b-0021`)!
   - Ngoài ra, các bài paper arXiv (`papers/03_sybilgat_2024.md:33,68,116`, `06_cluster_aware_anomaly.md`) chứa chuỗi MathML thô (`start_POSTSUBSCRIPT`, `caligraphic_O`, `italic_H`, `blackboard_P`). `vocab_extractor.py:32-43` có `RE_LATEX_NOISE` & `RE_MATHML_ARTIFACT` để lọc, nhưng **`markdown_ast.py`, `preprocessor.py`, `nlp_fallback.py` không lọc** nên đưa thẳng rác MathML vào audio thân bài.
2. **VitePress Containers `:::` có Caption & HTML Custom Blocks — DESYNCED / SKIPPED**:
   - `_strip_vitepress_containers()` (`markdown_ast.py:91-97`) khi gặp `::: warning Hệ quả quan trọng` (11 blocks trong corpus, vd. `guides/redis_deep_dive.md:96`) tạo ra dòng `[!WARNING] Hệ quả quan trọng` nối liền với đoạn bên dưới thành 1 block `callout`, trong khi VitePress tạo `<p class="custom-block-title">Hệ quả quan trọng</p>` và bị `tts-block-ids.ts:134` bỏ qua (`cls.includes('custom-block-title')`)! Đo thực tế trên `guides/redis_deep_dive.md`: **Python 159 blocks vs DOM 156 blocks** (lệch từ `b-0018`).
   - Còn các callout viết bằng HTML thô `<div class="tip custom-block">` (`guides/tts-research/README.md:11-38`, nằm trong `37` `html_block`) bị cả Python và DOM bỏ qua.
3. **Linkify & Inline Splitting Drift — DESYNCED**:
   - `markdown_ast.py:156` khởi tạo `MarkdownIt("gfm-like", {"linkify": False})`, trong khi VitePress bật `linkify: true`. Trên `papers/02_twibot22_benchmark.md:27`, email `qhzheng@xjtu.edu.cn;` bị VitePress tách thành `text` + `link_open` + `text` + `link_close` + `text`, rồi `extractInlineText` (`tts-block-ids.ts:64`) nối bằng `parts.join(' ')` sinh khoảng trắng trước `;`, làm hash `b-0008-21b417` lệch với DOM `b-0008-f42864`.
4. **Headings H5/H6 (`19` occurrences) — SKIPPED**:
   - `markdown_ast.py:203` (`if not text or level > 4: continue`) và `tts-block-ids.ts:124` bỏ qua `h5`/`h6`, làm mất các tiêu đề quan trọng như `###### Abstract` và `##### Structure-based methods` trong `papers/03_sybilgat_2024.md:11,29,49`.
5. **Inline Code (`2,024` tokens), Inline HTML (`96` `<sup>`/`<text>`), Checklists (`243` dòng), Symbol-Only Paras (`5` dòng)**:
   - `normalize_block_text()` (`markdown_ast.py:57`) bóc backtick `` `...` `` sớm trước khi đến `preprocessor.py`, làm LLM mất tín hiệu phân biệt danh từ tiếng Anh với code identifier / CLI flag / expression dày đặc (vd. `` `docker run -p 6333:6333` `` hay `` `streamController.seek()` ``).
   - `<sup>1</sup>` (`inline` `html_inline`) bị bỏ tag nhưng giữ chữ số bên trong rồi nối khoảng trắng (`10<sup>6</sup>` → `10 6`).
   - Checklists `- [ ] ...` (`243` dòng, vd. `guides/ai-research/ai_agent_frameworks_deep_dive.md:1417`) bị `sanitizer.py:187` xóa trắng `[ ]` (mất ngữ nghĩa "mục cần kiểm tra"), còn `[x]` đổi thành `"Đã hoàn thành "` chỉ khi nằm ở đầu chuỗi.
   - `5` đoạn ký hiệu đơn (`(2025)`, `(1)`, `∎`) bị bỏ qua đúng tại `markdown_ast.py:260`.
6. **Ràng buộc Length Validator trong `preprocessor.py:120-121`**:
   - `_is_valid_tts_text(raw_text, tts_text)` yêu cầu `len(tts_text) >= max(4, int(len(raw_text) * 0.45))`. Nếu gửi một bảng lớn hoặc code block 3,000 ký tự qua `process_block()` để LLM tóm tắt thành 250 ký tự (~15s đọc), hàm kiểm tra `0.45` sẽ **từ chối kết quả LLM hợp lệ** và rơi xuống `nlp_fallback`!

---

### 4.3 Tech Stack & Constraints

| Thành phần | Công nghệ / Thông số Hiện tại | Ràng buộc Kiến trúc & Vận hành |
|---|---|---|
| **Python Runtime & Parser** | Python `>=3.12,<3.14`, `markdown-it-py==4.4.0` (`gfm-like`), `mdit-py-plugins` *chưa cài* | Không dùng `soe-vinorm` chung `.venv` (xung đột `onnxruntime<1.20.0` vs `1.32.0`). |
| **TTS Thân bài (VI + `<en>`)** | `vieneu==3.8.7` (`VieNeu-TTS-v3-Turbo`, `48 kHz`, `sea-g2p==0.11.0`, `transformers==4.57.6`) | Chạy CUDA `max_batch_size<=8` (`~1.2 GiB` VRAM trên GTX 1650 `3.63 GiB` usable) hoặc CPU ONNX `fp32` (cấm `int8` trên CPU không AVX-VNNI). Không đọc được chữ số bên trong `<en>...</en>` (`sanitizer.py:203`). |
| **TTS Phụ lục EN-US** | `kokoro-onnx==0.6.1` (`am_adam`, `CPUExecutionProvider`, `24kHz` → `soxr==1.2.0` `48kHz`) | Dành riêng cho `vocab_glossary`; `0.0 MiB` VRAM; không parse inline `[word](/ipa/)`. |
| **Forced Alignment** | `torchaudio==2.8.0` (`MMS_FA`, `torch==2.8.0`) | Chạy **sau `free_cuda()`**; chỉ nhận ký tự Latin `a-z'` (`MMS_ALLOWED`), chunk `<= 24.0s`. Đang bỏ qua `intro_dialogue` & `vocab_glossary`. |
| **Audio Stitching & Packaging** | Two-pass FFmpeg `alimiter` + `loudnorm` (`-16.0 LUFS`, `TP=-1.5 dBFS`), `libopus` `24/32 kbps` VBR | Khoảng nghỉ chuẩn (`450/650/750/850/1100 ms`), pad `0.65s` cho clip `< 1.0s`, mỗi part bắt buộc `<= 30 phút` (`MAX_PART_MINUTES = 28.0`, `MAX_COMBINED_VOCAB_PART_MINUTES = 28.5`). |
| **LLM Proxy & Budget** | `openai==3.72.0` → OpenAI-compatible proxy (`OPENAI_BASE_URL`, `OPENAI_MODEL`), batch `8` / `5000` chars | Có circuit breaker (`AuthenticationError`/`PermissionDeniedError`/`APIConnectionError`). Không được ghi đè kết quả fallback offline vào slot cache LLM. |
| **Cache & Versioning Invariants** | `.cache/audio_pipeline/{llm,vocab,kokoro}/`; `PROMPT_VERSION = "v2.0"`, `VOCAB_PROMPT_VERSION = "vocab_v1"`, `PIPELINE_VERSION = "v2.2"` | **BẮT BUỘC bảo toàn cache thân bài `v2.0`** (tránh tốn chi phí & thời gian gọi lại LLM cho `>2,600` block văn xuôi đã cache); thêm cache riêng cho rich-content (vd. `.cache/audio_pipeline/rich/`). |
| **VitePress & Streaming Schema** | VitePress `^1.6.4` (`withMermaid`, `markdown-it-mathjax3`, `base: '/research_docs/'`), `ogg-opus-decoder`, `@soundtouchjs/audio-worklet` | `range-streamer.ts:34` và `test_integration_live.py:129` kiểm tra cứng **`schemaVersion === '2.1'`** (chỉ mở rộng tương thích ngược các field/enum optional). Không sửa nội dung `.md` bài viết gốc. |

---

### 4.4 Integration Points & Gap Matrix

#### Integration Points

| Integration Point | Type | Module / File | Impact & Notes |
|---|---|---|---|
| **Rich AST Extraction** | Python AST | `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` | Cần trích xuất thêm metadata/raw payload cho `table`, `fence` (`mermaid`, `code`, `bash`, `markdown`, `<empty>`), `html_block`, `image`, `math`, `h5/h6` nhưng **bảo toàn `hash_source` / `block_id` 1:1** với DOM. |
| **DOM Block Tagging** | VitePress Plugin | `.vitepress/plugins/tts-block-ids.ts` | Cần gắn `data-tts-block` lên container render của `fence`/Mermaid/code, `html_block`, `image`/figure, `math_block`, và đồng bộ cách xử lý `.custom-block-title`, `linkify`, `h5/h6` (hoặc giữ chiến lược tách cue `blockId` an toàn). |
| **Rich Content Classifier & Narrator** | Preprocessor (New/Ext) | `scripts/audio_pipeline/audio_pipeline/preprocessor.py` (+ module mới) | Gating phân loại element → prompt chuyên biệt từng loại → xuất `<en>...</en>` + đi qua `sanitize_vieneu_tts_text()`; tách cache key độc lập khỏi `v2.0` body cache; không dùng `_is_valid_tts_text` ngưỡng `0.45` cho các dạng tóm tắt nén. |
| **Offline Deterministic Fallback** | Fallback | `scripts/audio_pipeline/audio_pipeline/nlp_fallback.py` | Cần tóm tắt/mô tả xác định theo AST cho table (top cols/rows), mermaid (participant/nodes/edges), CLI/code (ngôn ngữ/số dòng/lệnh chính), ASCII tree, MathML cleanup khi mất mạng/tắt LLM. |
| **Data Contracts & Player UI** | Schema & Vue UI | `models.py`, `.vitepress/tts/types.ts`, `TTSPlayer.vue`, `text-extractor.ts` | Mở rộng `CueType` tương thích ngược `schemaVersion: '2.1'` (vd. `table`, `diagram`, `chart`, `image`, `code_summary`, `script_cli`), cập nhật nhãn UI & live fallback `text-extractor.ts`. |
| **CLI & Part Duration Budgeting** | Orchestrator | `scripts/audio_pipeline/audio_pipeline/cli.py`, `audio_stitcher.py` | Cập nhật `estimated_words` cho rich content sau khi diễn giải để `split_blocks_into_parts()` và `apply_vocab_part_placement()` không vượt trần `30m/part`; tinh chỉnh khoảng nghỉ trước/sau khối mô tả. |

#### Element Gap Matrix

| Element Type | Corpus Scope | Current Pipeline Behavior | Failure Mode (Audio / UX) | Optimization Opportunity |
|---|---|---|---|---|
| **Tables (GFM & HTML)** | `612` GFM + HTML `<table>` | GFM: rút còn 1 câu cố định (`Bảng so sánh gồm N dòng về C1..C4`); HTML: **bỏ qua 100%**; Live fallback: đọc rời từng ô `td/th`. | Mất toàn bộ số liệu, tiêu chí, bên thắng cuộc; lặp câu y hệt nhau qua nhiều bảng; bảng benchmark HTML biến mất hoàn toàn. | Parser trích cấu trúc cột/hàng + LLM tóm tắt theo mẫu: *Mục đích bảng → Tiêu chí chính → So sánh/Xu hướng → Kết quả nổi bật/Winner*; tách `hash_source` để giữ DOM parity. |
| **Charts / Plots** | Mermaid `pie`/`quadrantChart` + `11` ASCII bars/radars + ảnh biểu đồ | **Bỏ qua 100%** (`fence` / `image`). | Nghe giới thiệu *"Xếp hạng final"* rồi im lặng, mất số điểm/xếp hạng/xu hướng trực quan. | Parse dữ liệu trục/tỉ lệ/điểm từ Mermaid/ASCII/context → đọc tóm tắt mục đích + chỉ số đỉnh/đáy/xu hướng/winner. |
| **Diagrams (General, Sequence, Branching)** | `160` Mermaid (`66 graph`, `38 flowchart`, `34 classDiagram`, `16 sequenceDiagram`, `2 mindmap`, `1 state`, `1 gantt`) | **Bỏ qua 100%** (`fence`), `svg` bị `text-extractor.ts` loại bỏ. | Thiếu mô hình kiến trúc, trình tự tương tác giữa các actor và logic rẽ nhánh `if/else` cốt lõi. | Phân tích đồ thị/AST Mermaid: **Tóm tắt 1 câu trước** → *Sequence*: đọc tuần tự bước 1..N giữa các actor; *Branching*: mô tả từng nhánh điều kiện rõ ràng; *Class/Arch*: thành phần & quan hệ chính. |
| **Images** | `16` Markdown `![alt](src)` (+ potential HTML `<img>` / SVG) | `_extract_inline_text` bỏ qua `image` child; đoạn chỉ chứa ảnh bị loại. | Mất ngữ cảnh hình minh họa, đặc biệt các ảnh `Image 1: Refer to caption` trong paper. | Kết hợp caption/context quanh ảnh + alt text (hoặc VLM caption cache offline) để chèn mô tả ngắn gọn, bỏ qua ảnh thuần trang trí/badge. |
| **Code Samples** | `~530` code/config/query fences + `1` `code_block` + `2` `carousel` | **Bỏ qua 100%**. | Người nghe mất mạch chuyển từ lý thuyết sang ví dụ cài đặt thực tế (vd. pattern Java/TS, SQL schema, config YAML). | AST/heuristic nhận diện ngôn ngữ & cấu trúc (class/function/query) + LLM tóm tắt ngắn gọn: ngôn ngữ, vai trò, input/output & logic trọng tâm (cấm đọc dấu ngoặc/cú pháp thô). |
| **Scripts (Narrative vs CLI)** | `~39` `bash` + `47` `redis` + `1` `dockerfile` + `13` `markdown` + `text`/`txt` prompt scripts | **Bỏ qua 100%** đồng loạt mọi `fence`, kể cả kịch bản/prompt văn bản thuần (` ```markdown `). | Prompt mẫu / kịch bản hội thoại bị câm nín; lệnh CLI (`docker`, `pip`, `redis`) không được giải thích công dụng. | **Bộ phân loại 2 nhánh**: (1) *Narrative/Prompt Script* → đọc đầy đủ sau khi chuẩn hóa song ngữ; (2) *CLI/Tool Script* → mô tả mục đích lệnh, tác động và flags chính. |
| **ASCII Diagrams & Trees** | Phần lớn `553` `<empty>` fences (`┌─│`, `├──`, `──▶`) | **Bỏ qua 100%**. | Kiến trúc phân tầng, cây thư mục dự án, decision tree mất hoàn toàn khi nghe. | Nhận diện ký tự vẽ khung/cây/mũi tên → trích cấu trúc phân cấp/luồng → mô tả thành phần chính + chi tiết nội dung từng nhánh/tầng. |
| **Math, MathML Noise & Parity Drift** | `100` `$$...$$`, arXiv MathML, `11` `:::` có caption, `19` `h5/h6`, `243` checklists, `96` `<sup>`, `2,024` `code_inline` | Math/MathML lọt vào `p` thành rác âm thanh (`start_POSTSUBSCRIPT`); `:::` có caption & `math_block` & `linkify` gây lệch `blockId` Python↔DOM; `h5/h6` bị bỏ; checklist mất `[ ]`. | Đọc vẹt ký tự LaTeX/MathML vô nghĩa; click/highlight lệch đoạn trên web; mất `###### Abstract`; inline code dày làm vỡ nhịp đọc. | Lọc sạch arXiv MathML ở pre-pass; diễn giải `$$...$$` thành lời; sửa parity `tts-block-ids.ts` ↔ `markdown_ast.py`; bật đọc `h5/h6`, checklist semantic và xử lý `code_inline` thông minh. |

---

## 5. Research Questions & Assumptions

### 5.1 Câu Hỏi Cần Trả Lời Qua Phase 2–4
- [ ] **Q1 (LLM Classification & Gating Criteria)**: Bộ tiêu chí định tuyến (deterministic AST rules + LLM JSON classifier) nào chính xác nhất để phân biệt *Unlabeled Fence* (ASCII art vs Narrative/Prompt script vs CLI command vs Raw log/data) và quyết định khi nào cần *skip* vs *summarize* vs *read verbatim*?
- [ ] **Q2 (Audio Cognitive Load & Information Ordering)**: Chuẩn Accessibility (W3C WAI, Diagram Center, DAISY) và nghiên cứu SOTA khuyến nghị thứ tự thông tin (gist-first, max items/table rows trước khi tóm tắt nhóm, độ dài tối đa cho 1 cue code/diagram) thế nào để người nghe không bị quá tải trí nhớ?
- [ ] **Q3 (Structured Extraction Trước LLM)**: Có công cụ/pattern mã nguồn mở nào (Mermaid parser, SQL/Python/TS AST, HTML table `rowspan`/`colspan` grid resolver, SRE/MathJax verbalizer, Docling/MarkItDown patterns) giúp chuyển cấu trúc thô thành IR sạch trước khi LLM viết lời thoại để giảm hallucination?
- [ ] **Q4 (DOM Parity & Schema `v2.1` Backward Compatibility)**: Làm sao gắn `data-tts-block` cho `fence`/Mermaid/HTML table/`image`/`math_block` trong VitePress và sửa 3 lỗi parity hiện có (`custom-block-title`, `math_block`, `linkify`) mà không làm hỏng `audio-manifest.json` của 19 bài đã pre-bake hoặc có lộ trình `--resume` nâng cấp sạch (`PIPELINE_VERSION = "v2.3"`)?
- [ ] **Q5 (Image & Plot Captioning Offline/Low-Cost)**: Với `16` ảnh trên kho (chủ yếu ảnh kiến trúc/đồ thị paper), nên xử lý bằng VLM API có cache tĩnh một lần + fallback từ caption/text lân cận, hay cơ chế nào không làm nặng pipeline local?

### 5.2 Assumptions Cần Verify
- [ ] **A1**: Chuyển bảng/biểu đồ/diagram/code qua một lớp **Intermediate Representation (IR) có cấu trúc** (trích bảng ô chuẩn hóa, danh sách node/edge/branch Mermaid, phân loại script) rồi mới gọi LLM viết lời thoại tiếng Việt `<en>...</en>` sẽ giảm mạnh hallucination số liệu và tiết kiệm token so với ném raw Markdown vào LLM.
- [ ] **A2**: Giữ `PROMPT_VERSION = "v2.0"` cho các block văn xuôi `p`/`heading`/`callout` thông thường và tạo cache tách biệt `.cache/audio_pipeline/rich/` (hoặc `RICH_PROMPT_VERSION = "rich_v1"`) cho phép tái sử dụng toàn bộ `2,603` cache entry văn xuôi hiện có trong `.cache/audio_pipeline/llm/`.
- [ ] **A3**: Mọi chuỗi diễn giải rich content sau LLM đều phải đi qua `sanitize_vieneu_tts_text()` (không số trần trong `<en>`, không phiên âm bồi, acronym đọc chữ cái có dấu cách) và tương thích giới hạn `<= 24s` chunk của `MmsForcedAligner` (hoặc chia câu nhỏ / gắn cue theo `blockId` của phần tử cha).

---

## 6. Success Criteria

| Tiêu chí | Định nghĩa | Measurement |
|---|---|---|
| **Element Taxonomy & Coverage** | Bao phủ đủ 8 nhóm nội dung mục tiêu (Tables, Charts, Diagrams/Sequence/Branching, Images, Code, Scripts [Narrative vs CLI], ASCII, Math/Callouts/Parity) | Đầy đủ chiến lược & mẫu lời thoại cho 8/8 nhóm |
| **LLM Gating & Verbalization Rules** | Có bộ tiêu chí phân loại tiền xử lý rõ ràng (khi nào đọc đủ, tóm tắt, mô tả cấu trúc, hoặc lọc bỏ) | Spec gating rules + JSON schema xác định được |
| **Open Source & Standards Grounding** | Đánh giá công cụ/chuẩn quốc tế có URL kiểm chứng thực tế | ≥ 4–6 OS projects + ≥ 5 verified standards/SOTA sources |
| **Architecture & Invariant Safety** | Tôn trọng `schemaVersion = "2.1"`, `PROMPT_VERSION = "v2.0"` body cache, `<= 30m/part`, `fnv1a_hex6` DOM parity, 4GB VRAM guard | Zero breaking changes trên player & manifest hiện hành |
| **Actionable Spec Readiness** | Đủ chi tiết để chuyển tiếp sang Phase 5–6 (`business_analysis.md`, `technical_spec.md`) và OpenSpec | Mapping rõ tới từng module Python & VitePress |

---

> **Next step**: Chờ tổng hợp kết quả từ `@corpus-scanner`, `@opensource-analyst`, và `@web-researcher` cho Phase 4 (`comparison_analysis.md`).
