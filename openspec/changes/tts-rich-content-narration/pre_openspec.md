# Pre-OpenSpec: tts-rich-content-narration

> **Type**: EXTEND *(EXTEND-SPLIT: mở rộng pipeline Python `scripts/audio_pipeline/` + VitePress `.vitepress/` qua hợp đồng chung `schemaVersion = "2.1"` và tách 4 module Python mới)*
> **Flow**: Command
> **Source**: Research (`openspec/research/tts-rich-content-narration/{handoff_summary,business_analysis,technical_spec,comparison_analysis,brainstorm_decision_log,corpus_scan_report,research_brief,validation_report}.md`)
> **Classification Evidence**: `scripts/audio_pipeline/audio_pipeline/{cli.py,markdown_ast.py,preprocessor.py,sanitizer.py,models.py}`, `.vitepress/plugins/tts-block-ids.ts`, `.vitepress/tts/{types.ts,preprocessing/text-extractor.ts}`, `.vitepress/theme/components/TTSPlayer.vue`
> **Archive**: N/A (`openspec/changes/archive/` chưa tồn tại; tham chiếu tiền lệ cùng miền tại `docs/vietnamese-bilingual-tts-streaming/` và `docs/tts-english-vocab-appendix/` cùng `.agents/rules/tts-vocab-track-b.md`)
> **Quality Score**: 94/100

## 📋 Feature Summary

Nâng cấp hệ thống tiền xử lý AST, lọc phân loại xác định trước giai đoạn LLM, thuyết minh song ngữ Việt–`<en>` và đồng bộ trình phát VitePress cho **`81` bài tài liệu Markdown** (`61,461` dòng, `3,176,924` bytes) trong `research_docs` (`PIPELINE_VERSION = "v2.3"`, giữ `schemaVersion = "2.1"`):

1. **AST Parity `81/81`, Post-AST Hygiene & Gating 5 Nhánh (`Pure-Python`)**: Bổ sung `mdit-py-plugins>=0.4.0` (`dollarmath`, `container` — **cấm** `tasklists_plugin` & `tabs`) và `beautifulsoup4>=4.12.0` (`0.0 MiB` VRAM thêm), loại `"openspec"` khỏi vùng quét (`EXCLUDE_DIRS`, `srcExclude`), khắc phục đủ `7` sai lệch DOM parity trên `15/81` bài, gán Dual-ID `b-NNNN`/`r-NNNN` trước khi lọc bỏ, và phân loại tất cả khối phi tuyến tính vào 5 nhánh (`SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN`, `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, `CONTEXTUAL_NARRATE`).
2. **Thuyết Minh Tối Ưu Tai Người Nghe (`P1..P7`) & Bảo Toàn Bất Biến**: Chuẩn hóa cách đọc bảng biểu (`612` GFM + `32` HTML + `95`-subset ASCII `╔═╦═╗`: nêu tiêu chí, cột/hàng, dịch `⭐🔥✅❌●◐○`, sampling `computed_extrema`, 5 `winner_mode`), biểu đồ (`L1→L3→L2`), lược đồ & biểu đồ tuần tự/rẽ nhánh (giữ `alt`/`par` inline theo bước thời gian + Rewind Cue, decision tree $\le 2$ tầng), ảnh (không lặp `Figure N:`), code mẫu, scripts (**đọc đầy đủ** script nội dung/checklist vs **tóm ý nghĩa & cổng từng chữ số** ở script CLI/lệnh công cụ), ASCII (tách cây thư mục vs cây quyết định, đủ 5 tầng SDP `190L`), và toán học (`$$` + `trailing_prose`). Bảo toàn `100%` cache `PROMPT_VERSION = "v2.0"` (`2,603` entries) và Track B (`am_adam`, `0.95x`, `vocab_v1`, `VocabExtractor` chỉ nhận `b-NNNN`).
3. **Kiểm Định, Tài Nguyên & Player UX (`<= 30m`, `<= 3,500 MiB` VRAM, `<= 1.5 GiB` RSS)**: Cô lập cache `.cache/audio_pipeline/rich/` (`rich_v1`), kiểm tra `RichVerificationGate`, áp dụng tốc độ thực đo `135/145 WPM + pauses + 0.75m Part-0`, staging checkpoint từng part cho `--resume`, cập nhật `TTSPlayer.vue` (rich badges, click-to-seek `.tts-rich-block`, `block: 'nearest'`, `outline`) và làm sạch live fallback `text-extractor.ts`.

| Metric | Giá trị |
|--------|---------|
| Số FR | 15 (`URD`: 12, `ENRICHED`: 3 — giới hạn `<= min(5, ceil(12 × 0.20)) = 3`) |
| Số NFR | 9 |
| Issues | 4 (`0` 🔴, `3` 🟡, `1` 🟢) |
| Open Questions | 0 (`OQ #1..#3` đã chốt trong `brainstorm_decision_log.md`) |
| **Quality Score** | **94/100** |

---

## 1. Actors

- **Content Maintainer (`Người vận hành CLI`)**: Chạy `scripts/audio_pipeline/audio_pipeline/cli.py` (GPU GTX 1650 `3.63 GiB` hoặc CPU `fp32` cho `--article` lẻ) để phân tích AST, chạy gating, tiền xử lý, sinh audio Opus và cập nhật `public/audio/audio-manifest.json`.
- **OpenAI-Compatible LLM Service**: Endpoint cấu hình qua `.env` (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_FALLBACK_MODEL`) sinh lời thoại thuyết minh `P1..P7` Việt–`<en>` với khung bảo vệ `<untrusted_document_data>` (có cơ chế circuit-breaker & fallback offline).
- **Offline Audio Pipeline (`v2.3`)**: Hệ thống Python 3.12 (`markdown_ast.py`, `rich_classifier.py`, `ir_extractors.py`, `math_verbalizer.py`, `rich_narrator.py`, `preprocessor.py`, `sanitizer.py`, `vocab_extractor.py`, `tts_engine.py`, `en_tts_engine.py`, `audio_stitcher.py`, `aligner.py`, `opus_packager.py`).
- **Reader / Listener (`Người nghe`)**: Đọc/nghe bài viết trên VitePress (`TTSPlayer.vue`), tương tác rich badges, bấm vào `.tts-rich-block` để tua, xem highlight không giật trang hoặc nghe chế độ live fallback sạch (`text-extractor.ts`).
- **VitePress Build & Static Assets**: Plugin build-time `.vitepress/plugins/tts-block-ids.ts` và `.vitepress/config.mts` gắn `data-tts-block` (`b-NNNN` / `r-NNNN`) khớp `1:1` với Python AST trên `81/81` bài.

---

## 2. Functional Requirements

### FR-001: Loại trừ thư mục openspec [URD]
- **Actor**: Offline Audio Pipeline (`cli.py`, `.vitepress/config.mts`)
- **Action**: Hệ thống phải bổ sung `"openspec"` vào `EXCLUDE_DIRS` (`cli.py:L35`) và `'openspec/**'` vào `srcExclude` (`.vitepress/config.mts:L13`) khi khám phá tài liệu để quét đúng `81` tệp `.md`, giữ nguyên `100%` tệp `.md` nguồn, tính `contentHash` trên raw bytes và khử byte `\x00` trong RAM trước khi phân tích.
- **Validation**: `discover_markdown_articles()` trả về đúng `81` tệp; `git diff` trên mọi bài `.md` gốc bằng `0`; `papers/02_twibot22_benchmark.md` không còn `\x00`.

### FR-002: Đồng bộ parity AST 81/81 [URD]
- **Actor**: AST Parser (`markdown_ast.py`, `tts-block-ids.ts`)
- **Action**: Hệ thống phải chạy Safe Pre-AST Currency Shield (không tách `$$(?=\S)` pre-AST để giữ ranh giới `math_block` của `markdown-it-mathjax3`), dùng `MarkdownIt("gfm-like", {"linkify": False})` kèm `mdit-py-plugins` (`dollarmath_plugin` và `container_plugin` hỗ trợ `note|tip|info|warning|danger|details|caution`), **tắt** `tasklists_plugin` và `tabs` plugin, đồng thời đồng bộ đủ `7` quy tắc Python ↔ VitePress DOM (`github-alerts`+list, `tasklists`/`tabs`, `math_block`, `.custom-block-title`, `math_inline` chứa `_`, `&amp;` & `<text>` `html_inline`, `linkify: False` & bỏ thẻ `<div>`/`</div>` lẻ) khi dựng token cây bài viết.
- **Validation**: Kiểm thử chéo `pytest` + `node --test` đối chiếu `vitepress.createMarkdownRenderer` đạt khớp `81/81` bài; `18/19` bài pre-bake giữ nguyên hoàn toàn `b-NNNN`, riêng `guides/tts-research/vietnamese-tts-research` đồng bộ `github-alerts`+list để rebuild lên `v2.3`.

### FR-003: Gán Dual-ID và Post-AST Hygiene [URD]
- **Actor**: AST Parser (`markdown_ast.py`, `tts-block-ids.ts`)
- **Action**: Hệ thống phải gán `b-NNNN-<hex6>` (khối prose/heading/callout/table seed cũ) và `r-NNNN-<hex6>` (`fence`, `code_block`, balanced `html_block`, `math_block`, `image_group`, `h5`/`h6`, `.custom-block-title`) **trước** bước `SKIP_OR_COLLAPSE`, rồi chạy Post-AST Hygiene trên `raw_text_for_tts` (không thay đổi `hash_source`) khi chuẩn bị text đầu vào.
- **Validation**: Post-AST thực hiện đủ: tách `$$<tail>` sang `MathIR.trailing_prose`, khử LaTeXML/SRE & `^\s*(\d{1,2})\s+\1\s+\1\b`, `html.unescape()`, `10<sup>6</sup>` → `"10 mũ 6"`, chuẩn hóa `[n]` (giữ `Table[1]`/`Eq.[12]`/`Figure[2]`, xóa trích dẫn độc lập `[35]`), chuyển `== <Tab Title>` ở `index.md` thành `". Lộ trình tiếp theo: <Tab Title>. "`, chuyển `<div class="tip custom-block">` lẻ thành prefix `"Mẹo hữu ích."`, mở rộng `[UPPER_VAR]` trên prose `b-NNNN` (như `b-0053`) giữ nguyên `hash_source`.

### FR-004: Phân loại xác định 5 nhánh [URD]
- **Actor**: Rich Classifier (`rich_classifier.py`)
- **Action**: Hệ thống phải phân loại mọi khối `table` và `r-NNNN` bằng bộ quy tắc Pure-Python `Rule A..G` bọc `try/except` từng block và regex tuyến tính an toàn ReDoS vào đúng 1 trong 5 hành động (`SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN`, `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, `CONTEXTUAL_NARRATE`) khi kết thúc bước Post-AST.
- **Validation**: Precedence tuân thủ chặt: `SKIP` (`YAML`/`hr`/`[[toc]]`/badge/`public/logo.svg`/indented TOC) → Explicit tags → **Rule A** (boxed checklist `□`/`- [ ]` → `READ_VERBATIM_CLEAN`) → **Rule B** (boxed table `[╦╬╩┬┼┴]` → `VERBALIZE_STRUCTURED`) → **Rule C** (ASCII bar/sequence/protocol/tách rạch ròi `ascii_directory_tree` vs `ascii_decision_tree`/verdict box) → **Rule D** (CLI `re.MULTILINE` $\ge 40\%$) → **Rule E** (Code `ast.parse`/lexer) → **Rule F** (Narrative prompt gồm uppercase `[A-ZÀ-Ỹ_0-9]{3,}`, lowercase có khoảng trắng/gạch nối `\[[a-z]+[\s_-][a-z\s_-]{2,}\]`, `Yêu cầu viết lại`, lựa chọn ngoặc vuông hỗn hợp) → **Rule G** (Default).

### FR-005: Trích xuất IR và lọc XSS [URD]
- **Actor**: IR Extractors (`ir_extractors.py`)
- **Action**: Hệ thống phải làm sạch HTML qua `beautifulsoup4` (strip `<script>`, `<style>`, `<iframe>`, `<!--...-->`, `on*`, `javascript:`/`data:`) và dựng Typed IR (`TableIR`, `ChartIR`, `DiagramIR`, `CodeCliIR`, `AsciiIR`, `ImageIR`, `MathIR`) giới hạn `MAX_IR_CHARS = 3,500` trong `try/except` từng block khi khối không thuộc `SKIP_OR_COLLAPSE`.
- **Validation**: `TableIR` giải lưới 2D `rowspan`/`colspan` + `<math>`, ghép `**Chú thích**`, dịch sẵn `⭐🔥✅❌●◐○` **trước** `sanitizer`, mở rộng viết tắt header (`Sing.` → `Singleton`), lấy mẫu bảng `>5` dòng từ `computed_extrema` + `total_rows`, gán 5 `winner_mode` (`numeric_winner` xét `min`/`max` polarity, `situational_tradeoff`, `synergy_matrix`, `hub_navigation`, `lookup_reference`); `DiagramIR` hỗ trợ 9 dialect Mermaid, `Note over`, `par`/`alt` theo bước, `&` fan-out, gom `>4` subgraph; `CodeCliIR` giữ `#` option/verify & `❌/✅`, `carousel`; `AsciiIR` phân tách directory vs decision & đủ 5 nhóm SDP; `ImageIR` gắn `caption_immediately_follows`; `MathIR` tách riêng `raw_latex` & `trailing_prose`.

### FR-006: Đọc nguyên văn script nội dung [URD]
- **Actor**: Narrative Cleaner & Preprocessor (`rich_narrator.py`, `preprocessor.py`)
- **Action**: Hệ thống phải xử lý mọi block `READ_VERBATIM_CLEAN` qua Pure-Python cleaner (chuẩn hóa `[UPPER_VAR]`, `[lowercase phrase]`, lựa chọn hỗn hợp, `[SEEN]`/`[INFERRED]`/`[UNKNOWN]`, thu gọn JSON/bảng Markdown nhúng thành 1 câu, chèn câu mở/kết *"Hết phần prompt mẫu."* và ngắt nghỉ theo nhóm tiêu đề checklist) trước khi chuẩn hóa song ngữ Việt–`<en>` qua `BilingualPreprocessor` (không đổi `PROMPT_VERSION = "v2.0"` trên `b-NNNN`) khi tiền xử lý kịch bản tường thuật và danh sách kiểm tra.
- **Validation**: Không còn raw JSON, raw dấu ngoặc placeholder hay bỏ sót bước nội dung trên `25` prompt/narrative và các boxed checklists; giữ nguyên `100%` `2,603` cache entry `v2.0`.

### FR-007: Thuyết minh và kiểm định rich [URD]
- **Actor**: Rich Narrator & Verifier (`rich_narrator.py`, `math_verbalizer.py`, `sanitizer.py`)
- **Action**: Hệ thống phải sinh lời thoại Việt–`<en>` theo khuôn mẫu `P1..P7` (hoặc `deterministic_rich_fallback(IR)` khi offline/lỗi) và chạy qua `RichVerificationGate` + `sanitize_vieneu_tts_text()` khi tạo `tts_text` cho `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST` và `CONTEXTUAL_NARRATE`.
- **Validation**:
  - `Tables`: nêu quy mô + tiêu chí, người thắng theo `winner_mode`, gọn `hub`/`lookup` (`"{key}: {value}"`), ẩn mở đầu lặp theo `preceding_heading`.
  - `Charts`: `L1 → L3 → L2`, cấm `██` và L4.
  - `Sequence/Branching`: tóm tắt trước → bước tuần tự với `alt`/`par`/`opt`/`loop` **inline đúng bước kích hoạt** + Rewind Cue; decision tree duyệt theo nhánh $\le 2$ tầng.
  - `Images`: không lặp `Figure N:` khi `caption_immediately_follows == True`.
  - `Code/CLI`: tóm 2–4 câu mục đích/logic/I-O (`Code`) và mục đích/tác động/cổng từng chữ số ngoài `<en>` (`CLI`), không đọc `"chấm"` multi-dot $\ge 2$ lần trong `<en>`.
  - `ASCII`: `0%` `\u2500-\u259F`, không dùng *"cây thư mục"* cho `ascii_decision_tree`, SDP đủ 5 nhóm.
  - `Math & Language Policy`: bài `languageMix == "en"` luôn thuyết minh rich bằng tiếng Việt + `<en>`, riêng inline `$...$` trong câu `en` dùng ClearSpeak tiếng Anh; `P7` mở đầu 1 mệnh đề vai trò + nối tiếp `MathIR.trailing_prose`.
  - `RichVerificationGate`: câu sạch thẻ `<en>` $\le 200$ chars (tách ngoài `<en>`), chặn mâu thuẫn số `±5%`, chặn `<untrusted_document_data>` directive leak/XSS, bỏ check `0.45x`.

### FR-008: Cô lập cache và mạch LLM [URD]
- **Actor**: Rich Narrator (`rich_narrator.py`)
- **Action**: Hệ thống phải lưu kết quả LLM thuyết minh rich blocks tại thư mục cache tách biệt `.cache/audio_pipeline/rich/` (`rich_v1`), bọc input trong `<untrusted_document_data>`, khóa `model_tag`, kiểm tra `method == "llm"` khi `use_llm=True` và áp dụng circuit-breaker (`timeout <= 45.0s`, `batch_size <= 4`, `max_workers <= 2`, 3 lỗi liên tiếp mở mạch) khi gọi LLM.
- **Validation**: Cache thân bài `2,603` files trong `.cache/audio_pipeline/llm/` không đổi SHA; chạy `--no-llm` không ghi đè slot của `method == "llm"`; `APITimeoutError` thử model dự phòng trước khi trip `_circuit_open`.

### FR-009: Cô lập Vocab và gán vai [URD]
- **Actor**: Pipeline Orchestrator & Stitcher (`cli.py`, `audio_stitcher.py`)
- **Action**: Hệ thống phải chỉ truyền **strictly `b-NNNN` clean prose** cho `VocabExtractor`, gán vai `male_host`/`female_narrator` cho `9` rich `CueType`s mới (`male_host`: `diagram`, `chart`, `code_summary`, `script_cli`, `ascii_diagram`, `math`; `female_narrator`: `table`, `image`, `script_narrative`) và áp dụng khoảng nghỉ `pause_ms_between()` (`750 ms` / `650 ms` / `300 ms`) khi chuẩn bị `UtteranceSpec`.
- **Validation**: Track B (`am_adam`, `kokoro-onnx>=0.6.1`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`) giữ nguyên 100%; `VocabExtractor` không nhận `r-NNNN` làm ô nhiễm tập từ vựng.

### FR-010: Hoạch định Part, VRAM/RSS và --resume [URD]
- **Actor**: Pipeline Orchestrator, Engine & Stitcher (`cli.py`, `tts_engine.py`, `audio_stitcher.py`, `models.py`)
- **Action**: Hệ thống phải tính thời lượng theo tốc độ thực đo `135.0 WPM` (rich) / `145.0 WPM` (prose) trên số từ sạch thẻ `<en>` cộng `pause_ms` và `0.75m` Part-0 cho cả `split_blocks_into_parts()` (`<= 28.0m`) và `apply_vocab_part_placement()` (`<= 28.5m`), tách checklist/prompt `>140` từ chỉ tại ranh giới sub-heading, giải phóng VRAM (`_fused`/`_graphs` clear + `torch.cuda.synchronize()`, đỉnh $\le 3,500\text{ MiB}$) và RSS ($\le 1.5\text{ GiB}$), bỏ qua `MMS_FA` trên rich cues (`words=[]`), khẳng định `total_part_ms <= 1_800,000` sau stitch, và ghi Per-Part Staging Checkpoint trước khi atomic commit `audio-manifest.json` (`schemaVersion = "2.1"`, `PIPELINE_VERSION = "v2.3"`) khi đóng gói audio.
- **Validation**: `81/81` bài có mọi part `<= 1,800,000 ms`; `--resume` kiểm `preprocessingVersion == "v2.3"`, `include_vocab`, `part_plan_hash` và `.opus` `sha256` từ `.cache/audio_pipeline/parts/`; CPU `fp32` `batch_size=1` giới hạn cho `--article` lẻ.

### FR-011: Hiển thị badges và highlight UI [URD]
- **Actor**: VitePress Plugin & Player UI (`tts-block-ids.ts`, `types.ts`, `TTSPlayer.vue`, `custom.css`)
- **Action**: Hệ thống phải bọc `.tts-rich-block[data-tts-block="r-NNNN"]` bên ngoài `<Suspense>` của `withMermaid` và `<mjx-container>`, mở rộng `TTSPlayer.vue` hiển thị badge + `(subCueIndex + 1)/subCueTotal` cho 9 rich `CueType`s (không dùng `v-html`, kiểm regex `blockId` `/^[br]-\d{4}-[0-9a-f]{6}$/`), cho phép click-to-seek trên `.tts-rich-block` (trừ `a, button, .copy, input, select` và active text selection), dùng `scrollIntoView({ block: 'nearest' })` cho khối rich/cao `>220px` và thay `padding-left` bằng `outline` khi phát pre-baked stream.
- **Validation**: Biểu đồ/bảng rộng không bị xô lệch ngang khi `.tts-reading` bật; tiêu đề đầu bảng/sơ đồ không bị che khuất khi scroll; `skipForward`/`skipBackward` bỏ qua cả khối `<=140` từ trong 1 lần bấm.

### FR-012: Làm sạch live fallback trình duyệt [URD]
- **Actor**: Browser Text Extractor & Player (`text-extractor.ts`, `TTSPlayer.vue`)
- **Action**: Hệ thống phải thêm `'mjx-assistive-mml'` và `'math'` vào `FILTER_REJECT`, tổng hợp qualified column summary xuyên suốt `<thead>` ($\le 4$ nhóm) cho `<table>`, lọc `[ ]`/`::: tabs ==`/LaTeXML SRE trong `cleanText()`, phát thông báo 3–5 từ ngắn trên `.tts-rich-block` phi bảng (`pre`, `mermaid`, `svg`, `img`), và hiển thị trạng thái chế độ đọc trực tiếp trên `TTSPlayer.vue` khi không dùng stream Opus.
- **Validation**: `papers/02_twibot22_benchmark.md:695-722` không lặp `"Prev., w/o G, Diff."` 4 lần; không đọc rác MathML `<mjx-assistive-mml>`.

### FR-013: Sửa thứ tự bắt lỗi timeout [ENRICHED]
- **Actor**: Bilingual Preprocessor (`preprocessor.py`)
- **Action**: Hệ thống phải bắt `APITimeoutError` **trước** `APIConnectionError` trong `BilingualPreprocessor._invoke_chat_json()` (`preprocessor.py:L157`) tương tự `VocabExtractor._invoke_chat_json()` (`vocab_extractor.py:L429`) khi gọi LLM thân bài hoặc `READ_VERBATIM_CLEAN`.
- **Validation**: Timeout ở model chính chuyển sang `fallback_model` thay vì mở `_circuit_open` sớm.

### FR-014: Ghi atomic cache sạch dữ liệu [ENRICHED]
- **Actor**: Cache & Staging Writers (`rich_narrator.py`, `cli.py`)
- **Action**: Hệ thống phải ghi mọi tệp cache `.cache/audio_pipeline/rich/` và staging `.cache/audio_pipeline/parts/` qua tệp tạm + `os.replace()` và lọc bỏ hoàn toàn `api_key`, `base_url` hoặc đường dẫn tuyệt đối thư mục người dùng khi lưu metadata.
- **Validation**: Ngắt đột ngột giữa chừng không để lại JSON rỗng/hỏng; grep toàn bộ `.cache/audio_pipeline/{rich,parts}/` không có `sk-`, URL proxy nội bộ hay đường dẫn home.

### FR-015: Thống kê gating ở dry-run-plan [ENRICHED]
- **Actor**: CLI Planner (`cli.py`)
- **Action**: Hệ thống phải xuất báo cáo phân bố 5 nhánh gating, số block vượt `MAX_IR_CHARS`, kết quả parity & dự báo phân bổ part (`135/145 WPM + pauses + 0.75m Part-0`) khi chạy chế độ `--dry-run-plan` trước khi tổng hợp GPU.
- **Validation**: Chạy `--dry-run-plan` hoàn tất nhanh (`0` GPU) trên toàn bộ `81` bài và cảnh báo sớm nếu bất kỳ part ước tính nào vượt ngưỡng `28.0m` / `28.5m`.

---

## 3. Non-functional Requirements

| NFR-ID | Category | Requirement | Target |
|---|---|---|---|
| **NFR-001** | GPU VRAM Ceiling | Tổng đỉnh VRAM tuần tự trên `GTX 1650` (`3.63 GiB` usable), clear `_fused`/`_graphs` + `cuda.synchronize()` giữa các stage | `<= 3,500 MiB` (`0.0 MiB` thêm từ Pure-Python AST/IR) |
| **NFR-002** | Host Memory & Disk | Python RSS mỗi part qua giải phóng `raw_audio_rows`/`raw_audio_48k`/`chunks`/`full_wav` + thư mục tạm | `<= 1.5 GiB` RSS/part; `< 300 MB` temp disk; CPU `fp32` (`~4–8 GB` RAM) chỉ cho `--article` |
| **NFR-003** | Duration Hard Cap | Thời lượng thực tế mỗi part sau ghép (tính ở `135/145 WPM + pauses + 0.75m Part-0`) | `<= 28.0m` (hoạch định), `<= 28.5m` (kèm Track B), assert cứng `<= 1,800,000 ms` |
| **NFR-004** | LLM Cost & Latency | Ngân sách gọi LLM toàn kho `--all` (`batch<=4`, `max_workers<=2`, `MAX_IR_CHARS=3,500`, `timeout<=45s`, 3-trip) | `~900–1,150` requests (`~350K–520K` in / `~160K–240K` out); `--all` audio runtime `~25–45` phút |
| **NFR-005** | Cross-Runtime Parity | Khớp `b-NNNN` & `r-NNNN` giữa Python `markdown_ast.py` và VitePress `tts-block-ids.ts` | `81/81` bài khớp `100%` (kiểm bằng `pytest` + `node --test`) |
| **NFR-006** | Cache & Schema Preservation | Bảo toàn dữ liệu `v2.0` và tương thích ngược trình phát `v2.1` | `0` vô hiệu hóa `2,603` cache `v2.0`; giữ `schemaVersion = "2.1"` & Track B nguyên vẹn |
| **NFR-007** | Synthesis Punctuation Bound | Giới hạn câu sau khi bóc `<en>`/`</en>` để tránh chạm `max_new_frames = 300` của `VieNeu` | `100%` câu sạch `<en>` `<= 200` ký tự |
| **NFR-008** | Security & Privacy | Làm sạch HTML/XSS, chống prompt-injection, validate DOM & ẩn thông tin nhạy cảm | `0%` `<script>`/`on*`, `0%` directive leak, `0` `v-html`, `0` secrets/home paths |
| **NFR-009** | Listener Cognitive Load | Tải nhận thức & độ rõ âm thanh theo chuẩn W3C/Olli/Cowan $4 \pm 1$ | $\le 3$–$4$ mục/mệnh đề; `0%` `\u2500-\u259F`/LaTeXML/lỗi lặp `Figure N:` |

---

## 4. Deduplicated & Consolidated

- Hợp nhất toàn bộ kết quả 8 tài liệu nghiên cứu và 3 vòng phản biện (`/multi-agent-brainstorming` `APPROVED` với `34/34` objections, `5/5` REVs, `3/3` OQs):
  - **Loại bỏ 4 phương án YAGNI nặng**: Không cài `py-tree-sitter` C-ABI, Node `mermaid@11.17.2` (lỗi `DOMPurify.addHook` trên `144/160` sơ đồ), Rust `MathCATForPython` + engine ClearSpeak MathML tự viết, hay CUDA `google/deplot` VLM + `IMAGE_CACHE_ENTRY`; không chạy `MMS_FA` trên rich cues (`words=[]`); không bật `tasklists_plugin` hay `tabs` plugin trong Python; không dùng `vitest` (dùng `Node v26` `node --test`).
  - **Hợp nhất nguồn sự thật dữ liệu**: Giữ `schemaVersion = "2.1"` (`types.ts` & `models.py`), nâng `PIPELINE_VERSION = "v2.3"`, cô lập cache `.cache/audio_pipeline/rich/` (`rich_v1`) và `.cache/audio_pipeline/parts/` khỏi `.cache/audio_pipeline/llm/` (`PROMPT_VERSION = "v2.0"`) và `.cache/audio_pipeline/vocab/` (`vocab_v1`).

---

## 5. Enriched Domain Requirements

- **FR-013 (`preprocessor.py:L157` `APITimeoutError` order)**: Phát hiện qua đối chiếu chéo `vocab_extractor.py:L429` và `preprocessor.py:L157` — sửa đồng bộ thứ tự `except APITimeoutError` để tránh lỗi mạch sớm khi model chính chậm phản hồi.
- **FR-014 (Atomic cache/staging write & zero-secret metadata)**: Áp dụng mô hình `.tmp` + `.replace()` hiện có ở `opus_packager.py:L164-L166` cho toàn bộ cache mới (`rich_v1`, `parts/`) và khóa kiểm tra không rò khóa API/đường dẫn home.
- **FR-015 (`--dry-run-plan` rich audit)**: Mở rộng hành vi sẵn có tại `cli.py:L469` để kiểm tra toàn bộ `81` bài mà không cần GPU trước khi tổng hợp thực tế.

### External Integrations (from Step 2d)

| Hệ thống | Mục đích | Ghi chú |
|---|---|---|
| OpenAI-compatible LLM Proxy | Sinh lời thoại Việt–`<en>` (`P1..P7`) và `READ_VERBATIM_CLEAN` qua `.env` | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_FALLBACK_MODEL`; bắt `APITimeoutError` trước `APIConnectionError`, `3-trip` circuit-breaker |
| `VieNeu-TTS-v3-Turbo` (CUDA / ONNX `fp32`) | Tổng hợp tiếng Việt + `<en>` cho `male_host` ("Anh Khôi") & `female_narrator` ("Mai Anh") | Đỉnh `<= 3,500 MiB` trên GTX 1650; `unload()` clear `_fused`/`_graphs` + `cuda.synchronize()` |
| `Kokoro-82M` (`kokoro-onnx` CPU) | Giữ nguyên cho Track B `vocab_glossary` (`am_adam`, `0.95x`, `soxr` `24k→48k`) | `0.0 MiB` VRAM, chạy với `HF_HUB_OFFLINE=1` |
| `torchaudio.pipelines.MMS_FA` | Forced alignment `words[]` cho `body`/`heading`/`callout`/`toc` | Bỏ qua rich cues, intro và vocab |
| `ffmpeg` (`libopus`, `loudnorm`, `atempo`) | Chuẩn hóa `-16.0 LUFS` (2-pass + `alimiter`) và đóng gói `.opus` `24/32 kbps` | Giải phóng mảng PCM sau encode để giữ `RSS <= 1.5 GiB` |
| VitePress Build & Browser Runtime | Gắn `data-tts-block`, HTTP `206` Range stream (`RangeStreamer`, `opus-worker.ts`, `AudioWorklet`) & fallback `EngineRouter` | Node `v26` + `vitepress ^1.6.4`, không thêm JS devDeps |

---

## 6. Assumptions

- ⚠️ Assumption: Các bài `pre-baked` trong `public/audio/audio-manifest.json` (`19` bài hiện hữu) vẫn giữ tương thích client; chỉ `guides/tts-research/vietnamese-tts-research` cần rebuild lên `v2.3` ngay sau khi sửa `github-alerts`+list để khép kín `81/81` parity (các bài còn lại cập nhật dần khi chạy `--all` hoặc `--article`).
- ⚠️ Assumption: Proxy LLM do người dùng cấu hình tuân thủ chuẩn OpenAI JSON response (hoặc khi proxy offline/rate-limit, `deterministic_rich_fallback(IR)` tự động tiếp quản hoàn toàn mà không làm hỏng pipeline hay ghi đè cache LLM).
- ⚠️ Assumption: Chạy toàn bộ `81` bài có sử dụng GPU NVIDIA (`GTX 1650` `3.63 GiB` trở lên); chế độ CPU `fp32` (`batch_size=1`) chỉ phù hợp chạy thử nghiệm `--article` đơn lẻ.

---

## 7. Quality Score

| Tiêu chí | Điểm | Deduction |
|---|---:|---|
| Rõ ràng (Clarity) | 24/25 | FR-007: Lời thoại mẫu `P1..P7` đa biến thể (`5 winner_mode`, `9 dialects`) cần gắn chặt test snapshot khi triển khai thực tế để tránh lệch văn phong. |
| Đầy đủ (Completeness) | 24/25 | FR-002 / FR-007: `validation_report.md` chỉ rõ 2 chi tiết còn nằm ở bản ghi nhớ triển khai (`RE_CALLOUT_PREFIX` thiếu `DANGER\|INFO\|DETAILS` tại `markdown_ast.py:23` và `\u2500-\u259F` + mũi tên ngữ cảnh tại `sanitizer.py:11-13,188`). |
| Nhất quán (Consistency) | 23/25 | FR-010 / FR-013: `test_pipeline.py:410` và `test_integration_live.py:165` hiện hardcode `assert len(parts) == 6` ở `155.0 WPM`; `preprocessor.py:157` thiếu `except APITimeoutError` so với `vocab_extractor.py:429`. |
| Kiểm thử được (Testability) | 23/25 | FR-011: `package.json` chưa cài `vitest`, cần tổ chức test TS/DOM theo `node --test` (Node v26) và giả lập `Range`/`AudioWorklet` cho `TTSPlayer.vue`. |
| **Tổng** | **94/100** | |

### Chi tiết trừ điểm

| # | Tiêu chí | Điểm trừ | FR | Lý do (trích URD / Codebase) | Cách cải thiện |
|---|---|---:|---|---|---|
| 1 | Clarity | -1 | FR-007 | `technical_spec.md §5.2` mô tả khung `P1..P7` nhưng output LLM phụ thuộc prompt tuning trên đa dạng dialect thực tế | Bổ sung golden fixtures kiểm đầu ra cho từng `winner_mode` và `sequenceDiagram` ở pha implement |
| 2 | Completeness | -1 | FR-002, FR-007 | `validation_report.md NOTE-GAP-01/02`: `markdown_ast.py:23` thiếu `DANGER\|INFO\|DETAILS`; `sanitizer.py:11-13` thiếu `\u2500-\u259F` | Đưa trực tiếp 2 sửa đổi này vào task đầu tiên của `Phase A` trong OpenSpec |
| 3 | Consistency | -2 | FR-010, FR-013 | `test_pipeline.py:410` & `test_integration_live.py:165` khóa `len(parts) == 6` theo `155 WPM`; `preprocessor.py:157` chưa tách `APITimeoutError` | Cập nhật assertion theo budget `135/145 WPM + pauses` và đồng bộ `except APITimeoutError` |
| 4 | Testability | -2 | FR-011 | `package.json` không có JS test runner riêng; kiểm thử `TTSPlayer.vue` DOM highlight & `text-extractor.ts` cần harness Node/browser | Viết suite `node --test` cho `tts-block-ids.ts` + `text-extractor.ts` và verify build + browser DOM |

---

## 8. Issues & Risks

- 🟡 **Mismatch `RE_CALLOUT_PREFIX` & Box-Drawing Sanitizer (`NOTE-GAP-01/02`)** — FR-002, FR-007: `markdown_ast.py:L23` mới nhận `NOTE|TIP|IMPORTANT|WARNING|CAUTION` trong khi `_assign_role_and_speaker` (`L135-138`) đã hỗ trợ `DANGER|INFO|DETAILS`; `sanitizer.py:L11-13` cần bổ sung `\u2500-\u259F`.
- 🟡 **Hardcoded `len(parts) == 6` trong Integration Tests** — FR-010: `scripts/audio_pipeline/tests/test_pipeline.py:L410` và `test_integration_live.py:L165` đang giả định `155.0 WPM` cho `papers/06_cluster_aware_anomaly.md`; khi bổ sung bảng HTML, `$$` và tốc độ thực `135/145 WPM`, số part của `papers/06` sẽ thay đổi và cần cập nhật kiểm thử cùng bất biến `total_part_ms <= 1_800,000`.
- 🟡 **`preprocessor.py:L157` thiếu `except APITimeoutError` trước `APIConnectionError`** — FR-013: Cần đồng bộ mẫu bắt lỗi từ `vocab_extractor.py:L429` để tránh mở circuit-breaker khi mới timeout model chính.
- 🟢 **External W3C URL Bot-Gate (`S3`)** — FR-007: Chỉ ảnh hưởng kiểm tra liên kết web khi nghiên cứu (`403` cho bot CLI, đã xác thực qua `search_web`), **không** ảnh hưởng runtime offline `HF_HUB_OFFLINE=1`.

| # | Loại | Mức độ | Mô tả | FR | Đề xuất |
|---|---|---|---|---|---|
| 1 | Incomplete | 🟡 Warning | `RE_CALLOUT_PREFIX` thiếu `DANGER\|INFO\|DETAILS`; `RE_DECORATIVE_SYMBOLS` thiếu `\u2500-\u259F` | FR-002, FR-007 | Đồng bộ ngay trong OpenSpec `Phase A` |
| 2 | Conflict | 🟡 Warning | `test_pipeline.py:410` & `test_integration_live.py:165` hardcode `len(parts) == 6` | FR-010 | Cập nhật kỳ vọng số part và assert `<= 1,800,000 ms` |
| 3 | Risk | 🟡 Warning | `preprocessor.py:157` bắt `APIConnectionError` nuốt `APITimeoutError` | FR-013 | Thêm nhánh `except APITimeoutError` trước `APIConnectionError` |
| 4 | Info | 🟢 Info | `1` URL tài liệu W3C `S3` chặn CLI bot (`403`) | FR-007 | Không cần action runtime; đã verify trong `validation_report.md` |

---

## 9. Open Questions

- Không có câu hỏi mở (`OQ #1..#3` đã được giải quyết hoàn chỉnh trong `openspec/research/tts-rich-content-narration/brainstorm_decision_log.md`).

---

## 10. DETECTED SCOPE

<!-- STRUCTURED_MARKER: DO NOT MODIFY section name or sub-headers -->

### 10.1 Domain
Offline Bilingual TTS Audio Pipeline & VitePress Streaming Player (`scripts/audio_pipeline/`, `.vitepress/plugins/`, `.vitepress/tts/`, `.vitepress/theme/`, `.vitepress/config.mts`, `shared/`)

### 10.2 Flow Type
Command

### 10.3 Candidate Services
- `audio_pipeline` (Python CLI, AST, Preprocessor, Sanitizer, Vocab, Engines, Stitcher, Aligner, Packager): `scripts/audio_pipeline/audio_pipeline/*.py`, `scripts/audio_pipeline/pyproject.toml`, `scripts/audio_pipeline/tests/*.py`
- `vitepress-tts-block-ids` & Build Config: `.vitepress/plugins/tts-block-ids.ts`, `.vitepress/config.mts`
- `vitepress-tts-core` (Types, Live Text Extractor, Streaming, Cache): `.vitepress/tts/types.ts`, `.vitepress/tts/preprocessing/text-extractor.ts`, `.vitepress/tts/streaming/*.ts,js`, `.vitepress/tts/cache/indexeddb-cache.ts`
- `vitepress-tts-player-ui`: `.vitepress/theme/components/TTSPlayer.vue`, `.vitepress/theme/custom.css`
- `shared-tts-glossary`: `shared/tts-glossary.json`

### Detection Evidence
- Keyword `tts_block_ids` / `fnv1a` → `.vitepress/plugins/tts-block-ids.ts:L23, L67` & `scripts/audio_pipeline/audio_pipeline/markdown_ast.py:L37`
- Keyword `PROMPT_VERSION` / `BilingualPreprocessor` → `scripts/audio_pipeline/audio_pipeline/preprocessor.py:L22, L81`
- Keyword `CueType` / `schemaVersion` → `scripts/audio_pipeline/audio_pipeline/models.py:L10` & `.vitepress/tts/types.ts:L72, L139`
- Keyword `extractReadableText` / `TTSPlayer` → `.vitepress/tts/preprocessing/text-extractor.ts:L11` & `.vitepress/theme/components/TTSPlayer.vue:L146, L196, L365, L1647`
- Keyword `VieNeuSynthesizer` / `stitch_part_audio` → `scripts/audio_pipeline/audio_pipeline/tts_engine.py:L44` & `audio_stitcher.py:L311`

### 10.4 External Integrations
- OpenAI-compatible LLM Endpoint (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_FALLBACK_MODEL`)
- Local Offline Neural TTS & Aligner (`VieNeu-TTS-v3-Turbo`, `kokoro-onnx`, `torchaudio MMS_FA`)
- FFmpeg CLI (`libopus`, two-pass `loudnorm`, `alimiter`, `atempo`)
- VitePress Build (`vitepress ^1.6.4`, `vitepress-plugin-mermaid`, `markdown-it-mathjax3`) & Browser APIs (`Web Worker`, `AudioWorklet`, `IndexedDB`, `HTTP Range 206`)

### 10.5 Required Modules
- `scripts/audio_pipeline/audio_pipeline/` *(modify existing modules + add 4 Pure-Python modules: `rich_classifier.py`, `ir_extractors.py`, `math_verbalizer.py`, `rich_narrator.py`)*
- `.vitepress/plugins/tts-block-ids.ts` & `.vitepress/config.mts` *(modify parity & `srcExclude`)*
- `.vitepress/tts/types.ts` & `.vitepress/tts/preprocessing/text-extractor.ts` *(modify Schema `v2.1` types & live fallback extraction)*
- `.vitepress/theme/components/TTSPlayer.vue` & `.vitepress/theme/custom.css` *(modify rich badges, click-to-seek, `block:'nearest'`, `outline`)*

---

## 11. Transaction Flow Detail

| Step | Actor | Action | System |
|---|---|---|---|
| 1 | Maintainer | Khởi chạy `cli.py` cho `--article`, `--all` hoặc `--dry-run-plan` | Lọc đúng `81` tệp (bỏ `openspec/`), khử `\x00`, chạy Safe Pre-AST Currency Shield, parse `MarkdownIt` khớp DOM `81/81`, gán Dual-ID `b-NNNN` + `r-NNNN` pre-skip, chạy Post-AST hygiene |
| 2 | Pipeline (`rich_classifier`) | Phân loại mọi `table` và `r-NNNN` bằng `Rule A..G` (`try/except`) | Tách `SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN` (narrative/prompt/boxed checklist), `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, `CONTEXTUAL_NARRATE` |
| 3 | Pipeline (`ir_extractors`) | Strip XSS qua `bs4` và dựng Typed IR (`<= 3,500` chars) | Trích `TableIR` (2D grid + icon map + `computed_extrema`), `DiagramIR`, `CodeCliIR`, `AsciiIR`, `ImageIR`, `MathIR` (`trailing_prose`) |
| 4 | Pipeline → LLM / Verifier | Đọc `b-NNNN` qua `v2.0`, `READ_VERBATIM_CLEAN` qua Pure-Py cleaner, rich qua `rich_v1` / LLM (`<untrusted_document_data>`) / fallback | Kiểm định qua `RichVerificationGate` (câu sạch `<en>` `<= 200c`, chống mâu thuẫn `±5%`, anti-multi-dot, directive leak) + `sanitize_vieneu_tts_text()` |
| 5 | Pipeline (Audio & Pack) | Chỉ cấp `b-NNNN` cho `VocabExtractor`, gán vai/pause `750/650/300 ms`, tính budget `135/145 WPM` | Chạy `VieNeu` GPU (`<= 3,500 MiB`) → `unload()` → `Kokoro` CPU → `Stitch` (`RSS <= 1.5 GiB`, assert `<= 1,800,000 ms`) → `MMS_FA` (`body` only) → Opus + Staging Checkpoint + Atomic Manifest `v2.1`/`v2.3` |
| 6 | Reader (VitePress) | Mở trang và nhấn Play / click `.tts-rich-block` / chuyển sang live fallback | Stream Opus hiện rich badges + `(subCueIndex/Total)` + scroll `block:'nearest'` + `outline`; hoặc nếu lỗi stream dùng `text-extractor.ts` sạch (`qualified <thead>`, no `mjx-assistive-mml`) |

---

## 12. Traceability Matrix

| FR-ID | URD Ref (`openspec/research/...`) | Spec Section (`technical_spec.md`) | Affected File / Class (`[MODIFY]` / `[ADD]` / `[REUSE]`) | Status |
|---|---|---|---|---|
| **FR-001** | `UC-001`, `BR-001` | §1.2, §3.1 Step 1 | `[MODIFY]` `cli.py` (`EXCLUDE_DIRS`), `.vitepress/config.mts` (`srcExclude`) | Mapped |
| **FR-002** | `UC-001`, `FR-001`, `BR-001/002` | §3.1 Steps 2–3, §3.2 | `[MODIFY]` `markdown_ast.py`, `.vitepress/plugins/tts-block-ids.ts` | Mapped |
| **FR-003** | `UC-001`, `FR-001`, `REV-01`, `REV-03` | §3.1 Steps 4–5 | `[MODIFY]` `markdown_ast.py`, `.vitepress/plugins/tts-block-ids.ts` | Mapped |
| **FR-004** | `UC-001`, `FR-002` | §5.1 (`Rule A..G`) | `[ADD]` `scripts/audio_pipeline/audio_pipeline/rich_classifier.py` | Mapped |
| **FR-005** | `UC-002`, `FR-003`, `BR-008` | §2.2, §7 Module #7 | `[ADD]` `scripts/audio_pipeline/audio_pipeline/ir_extractors.py` | Mapped |
| **FR-006** | `UC-002`, `FR-004`, `REV-03` | §5.2 (`READ_VERBATIM_CLEAN`) | `[ADD]` `rich_narrator.py` + `[REUSE]` `preprocessor.py` (`BilingualPreprocessor` `v2.0`) | Mapped |
| **FR-007** | `UC-002`, `FR-004`, `BR-004`, `REV-01`, `REV-05` | §5.2 (`P1..P7`), §5.3 | `[ADD]` `math_verbalizer.py`, `rich_narrator.py`; `[MODIFY]` `sanitizer.py` | Mapped |
| **FR-008** | `UC-002`, `BR-003`, `BR-008` | §1.2, §2.1, §4 | `[ADD]` `rich_narrator.py` (`.cache/audio_pipeline/rich/`) | Mapped |
| **FR-009** | `UC-003`, `FR-005`, `BR-005/007` | §6.1, §7 Modules #1, #3 | `[MODIFY]` `cli.py`, `audio_stitcher.py` (`pause_ms_between`); `[REUSE]` `vocab_extractor.py`, `en_tts_engine.py` | Mapped |
| **FR-010** | `UC-003`, `FR-005`, `BR-006`, `REV-02`, `REV-04` | §1.2, §2.1, §7 Modules #1–4, #11 | `[MODIFY]` `cli.py`, `tts_engine.py`, `audio_stitcher.py`, `models.py`, `tests/test_pipeline.py`, `tests/test_integration_live.py`; `[REUSE]` `aligner.py`, `opus_packager.py` | Mapped |
| **FR-011** | `UC-004`, `FR-006`, `BR-007/008` | §6.2, §7 Module #10 | `[MODIFY]` `tts-block-ids.ts`, `.vitepress/tts/types.ts`, `TTSPlayer.vue`, `custom.css` | Mapped |
| **FR-012** | `UC-004`, `FR-006`, `REV-05` | §6.2.2, §7 Module #10 | `[MODIFY]` `.vitepress/tts/preprocessing/text-extractor.ts`, `TTSPlayer.vue` | Mapped |
| **FR-013** | Enriched (Code Scan `preprocessor.py:157`) | §1.2 (`APITimeoutError` order) | `[MODIFY]` `scripts/audio_pipeline/audio_pipeline/preprocessor.py` | Mapped |
| **FR-014** | Enriched (`opus_packager.py:164` pattern) | §2.1, §5.3 | `[ADD]` `rich_narrator.py`; `[MODIFY]` `cli.py` | Mapped |
| **FR-015** | Enriched (`cli.py:469` `--dry-run-plan`) | §7 Verification Matrix | `[MODIFY]` `scripts/audio_pipeline/audio_pipeline/cli.py` | Mapped |

---

## 13. Agent Notes (Tổng hợp bổ sung)

### Observations
- Codebase Python `audio_pipeline` có tính mô-đun rất sạch (dùng `@dataclass` + hàm thuần, không kế thừa phức tạp), trong khi phía TypeScript đã có sẵn interface `TTSEngine` và Schema `v2.1` tương thích ngược (`models.py` ↔ `types.ts`).
- `GitNexus` không lập chỉ mục `research_docs` (chỉ index các repo Java/TS khác), nên toàn bộ Phase B được kiểm chứng bằng grep trực tiếp trên từng file thật — phát hiện chính xác 2 điểm lệch nhỏ cần sửa ở `preprocessor.py:L157` (`APITimeoutError`) và `markdown_ast.py:L23` (`RE_CALLOUT_PREFIX`).

### Related Features / Precedents
- `docs/vietnamese-bilingual-tts-streaming/` (`Schema v2.1`, `VieNeu-TTS-v3-Turbo`, `MMS_FA`, `RangeStreamer`, `TTSPlayer.vue`)
- `docs/tts-toc-pacing-and-outline-intro/` (`toc` 1.20x pacing, `intro_v3`)
- `docs/tts-english-vocab-appendix/` (`Track B`, `am_adam`, `Kokoro-82M`, `0.65s`-pad + `alimiter + loudnorm`, `vocab_v1`, `.agents/rules/tts-vocab-track-b.md`)

### Integration Notes
- `scripts/audio_pipeline/pyproject.toml` cần thêm đúng 2 gói thuần Python (`mdit-py-plugins>=0.4.0`, `beautifulsoup4>=4.12.0`).
- `package.json` giữ nguyên `0` thư viện test JS mới; các bài kiểm thử DOM parity (`81/81`), `text-extractor.ts` và `TTSPlayer.vue` helpers chạy trực tiếp bằng `Node v26.14.0` (`node --test`).

### Suggested Approach
1. Triển khai theo đúng 3 pha đã bàn giao trong `openspec/research/tts-rich-content-narration/handoff_summary.md`:
   - **Phase A (`AST/Parity/Hygiene/Classifier`)**: sửa `cli.py` `EXCLUDE_DIRS`, `.vitepress/config.mts` `srcExclude`, `markdown_ast.py` (`7` quy tắc parity + `RE_CALLOUT_PREFIX`), `tts-block-ids.ts`, và thêm `rich_classifier.py` + kiểm `node --test` `81/81` parity.
   - **Phase B (`IR/Narrator/Gate/Budget`)**: thêm `ir_extractors.py`, `math_verbalizer.py`, `rich_narrator.py`, cập nhật `preprocessor.py:L157`, `sanitizer.py` (`\u2500-\u259F`), `models.py`, `tts_engine.py` (`unload()`), `audio_stitcher.py` (`135/145 WPM`, `RSS`), `cli.py` (staging `--resume`, `VocabExtractor` strictly `b-NNNN`), và chạy `--dry-run-plan` trên `81/81` bài.
   - **Phase C (`Player UX/Tests/Rebuild`)**: cập nhật `types.ts`, `TTSPlayer.vue`, `custom.css`, `text-extractor.ts`, cập nhật `test_pipeline.py:L410` & `test_integration_live.py:L165`, rebuild `guides/tts-research/vietnamese-tts-research` lên `v2.3` và verify `npm run docs:build`.

### Context from Confluence Images
N/A
