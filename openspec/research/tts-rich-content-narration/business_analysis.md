---
type: business_analysis
feature: tts-rich-content-narration
date: "2026-12-22"
status: phase_5_revised_round3
---

# Phân Tích Nghiệp Vụ & Bộ Tiêu Chí Lọc LLM: Thuyết Minh Nội Dung Phức Tạp cho TTS Song Ngữ (`tts-rich-content-narration`)

> Tài liệu Phase 5 (`/wf_feature_research` — Revised post-Skeptic `#13`, Constraint Guardian `#17` & User Advocate `#21`) đặc tả nhu cầu nghiệp vụ, luồng xử lý, **bộ tiêu chí phân loại/gating Pure-Python**, **hợp đồng lời thoại Việt–`<en>` cụ thể cho người nghe**, **kiểm soát bảo mật/hiệu năng**, và quy tắc bất biến đối với `81` bài tài liệu trong `research_docs`.

---

## 1. Tổng Quan Nghiệp Vụ (Business Overview)

### 1.1 Bối Cảnh & Vấn Đề Cốt Lõi

Pipeline TTS hiện hành (`PIPELINE_VERSION = "v2.2"`, `schemaVersion = "2.1"`) chỉ đọc văn xuôi (`4,569 p`), `h1–h4` (`2,856`), mục lục (`toc` 1.20x), `intro_v3` và phụ lục từ vựng Track B (`vocab_glossary`). Trên **`81` bài Markdown mục tiêu** (`61,461` dòng — loại `openspec/` khỏi `EXCLUDE_DIRS` & `srcExclude`), hệ thống bỏ qua hoặc làm hỏng khối tri thức phi tuyến tính:
- **644 bảng biểu** (`612` GFM + `32` HTML `<table>` tới `36×11`, `rowspan`/`colspan` tới `13`/`7`, chứa `<math>`) + `95`-subset bảng vẽ hộp `╔═╦═╗`: bảng GFM bị nén cứng thành 1 câu 4 cột đầu (và mất `⭐`, `🔥` nếu bị sanitizer xóa sớm); bảng HTML/ASCII mất 100%.
- **16 biểu đồ/đồ thị** (`3` Mermaid + `13` ASCII) và **157 sơ đồ Mermaid** (gồm `16` `sequenceDiagram` với `alt`/`par`/`Note` và `83` nhánh `{}`/`-->|...|`, `&` fan-out, tới `6` subgraphs) mất 100%.
- **16 hình ảnh Markdown** (100% alt yếu `"Image N: Refer to caption"` kèm `Figure N:` ngay dưới), **~483 khối code/config/carousel/indented**, **118 khối scripts** (`25` prompt/narrative/checklist + boxed checklists vs `93` CLI/bash/redis/cron), và **343 khối ASCII art/tree/box** (gồm `190L` SDP `5` tầng) mất 100%.
- **Toán học, nhiễu kỹ thuật, `15/81` parity drift & UX Player**: `100` `$$...$$`, `750` `$...$` vs `21` bẫy tiền tệ, `2,768` rác LaTeXML/SRE, `github-alerts` (`> [!TIP]` + list trên `vietnamese-tts-research.md:375`), `&amp;`, `math_inline` `_`, `<text>`, `.custom-block-title`, `math_block`, `linkify`, `<div class="tip custom-block">`, `::: tabs` (dồn 5 lộ trình `index.md` thành 1 đoạn không ngắt), `Table[1]`/`[35]`, `19` `h5`/`h6`, `8` byte NUL, `<mjx-assistive-mml>` & lặp leaf `<thead>` trên live fallback, `scrollIntoView('center')` + `padding-left` giật bảng trên `TTSPlayer.vue`, và check `0.45x` (`preprocessor.py:121`).

### 1.2 Mục Tiêu Nghiệp Vụ & KPI

| Mã | Mục tiêu | Tiêu chuẩn đo lường (KPI) | Độ ưu tiên |
|---|---|---|---|
| **O-01** | Bao phủ thuyết minh có chọn lọc đúng `81/81` bài tài liệu | `discover_markdown_articles()` = `81` tệp (loại `openspec`); 100% block phi tuyến tính định tuyến vào 5 hành động gating. | High |
| **O-02** | Bảo toàn độ trung thực, lấy mẫu đại diện & thứ tự luồng | 0% sai số hoặc gán nhầm người thắng; bảng `>5` dòng lấy mẫu theo `computed_extrema`/tiers; icon `⭐🔥✅❌●◐○` dịch trước sanitizer; `sequenceDiagram` giữ `alt`/`par` đúng bước kích hoạt. | High |
| **O-03** | Trải nghiệm nghe rõ ràng, phân tách rạch ròi Scripts & Chống nhiễu | Chính sách ngôn ngữ nhất quán cho bài `en`; `hub`/`lookup` bỏ rào đón thừa; prompt/boxed checklist đọc đủ kèm signposts vào/ra & tóm JSON nhúng; CLI đọc cổng từng chữ số ngoài `<en>`; `0%` XSS/directive leak. | High |
| **O-04** | Tối ưu tải nhận thức, phát âm `VieNeu` & UX `TTSPlayer.vue` | Cowan $4 \pm 1$ chunks; câu sạch thẻ `<en>` $\le 200$ chars; phân vai Nam/Nữ + pause `650–750 ms`; không lặp `Figure N:`; click-to-seek `.tts-rich-block` + `block: 'nearest'` + `outline` không giật trang. | High |
| **O-05** | Bảo toàn bất biến hạ tầng (`v2.0`, `v2.1`, `<= 30m`, VRAM/RSS, `81/81` parity) | `0` vô hiệu hóa `2,603` cache `v2.0`; part `<= 1,800,000 ms` ở `135/145 WPM + pauses`; VRAM `<= 3,500 MiB`; RSS `<= 1.5 GiB`; `81/81` bài khớp DOM parity. | High |

### 1.3 Phạm Vi & Các Bên Liên Quan

| In Scope | Out of Scope |
|---|---|
| Pure-Python AST/IR, gating 5 nhánh xác định, thuyết minh Việt–`<en>` trên đúng `81` bài `.md` (loại `openspec/`). | Sửa tệp `.md` gốc, đổi `PROMPT_VERSION = "v2.0"`, hoặc đưa tài liệu `openspec/` vào luồng audio. |
| Sửa `15/81` parity (`github-alerts`+list, `&amp;`, `math_inline`, `<text>`, `.custom-block-title`, `math_block`, `linkify`), Post-AST hygiene (`LaTeXML`, `<sup>`, `[n]`, `::: tabs`), hỗ trợ `h5`/`h6`, `DANGER`/`INFO`/`DETAILS`. | Bật `tasklists_plugin` hay `tabs` plugin trong Python, tách `$$(?=\S)` pre-AST, cài Rust `MathCAT`/Node `mermaid`/`tree-sitter` C-ABI/CUDA `DePlot`. |
| Giữ `schemaVersion = "2.1"` (`CueType` + `r-NNNN`), cập nhật `TTSPlayer.vue` & `text-extractor.ts` (qualified `<thead>`, `<mjx-assistive-mml>`, rich notice), cô lập `VocabExtractor` (`b-NNNN` prose only). | Chạy `MMS_FA` (`words[]`) trên rich cues, gộp/xóa `blockId` giữa các phần tử liền nhau, hoặc lưu secret/home path vào cache. |

---

## 2. Sơ Đồ & Danh Mục Use Cases

```mermaid
graph LR
    Maintainer["👤 Content Maintainer<br/>(Offline CLI v2.3)"] --> UC1["UC-001: Phân Tích AST 81/81, Post-AST Hygiene<br/>& Gating 5 Nhánh Pure-Python"]
    Maintainer --> UC2["UC-002: Tạo Structured IR (<=3500c + Icon Map),<br/>Thuyết Minh Việt-<en> & Kiểm Định Bảo Mật"]
    Maintainer --> UC3["UC-003: Phân Vai/Pause, Budget <=30m (135/145 WPM),<br/>VRAM/RSS & Xuất v2.1"]
    Reader["👤 Reader / Listener<br/>(VitePress Browser)"] --> UC4["UC-004: Nghe Rich Content, Rich Badges, Highlight<br/>Không Giật & Live Fallback Sạch"]

    UC1 -.->|"b-NNNN + r-NNNN (pre-skip)"| UC2
    UC2 -.->|"tts_text <en> (câu sạch thẻ <=200c)"| UC3
    UC3 -.->|"manifest v2.1 + v2.3 + sha256"| UC4
```

| UC-ID | Tên Use Case | Actor | Nhóm chức năng | Độ ưu tiên |
|---|---|---|---|---|
| **UC-001** | Phân tích AST 1:1 (`81/81` bài), Post-AST Hygiene (`[n]`, `tabs`, `LaTeXML`) & Gating 5 nhánh | Content Maintainer | AST Parity & Gating | High |
| **UC-002** | Trích xuất IR (`bs4` XSS clean, icon map, `computed_extrema` sampling), Thuyết minh & Kiểm định | Content Maintainer | Rich Narration & Security | High |
| **UC-003** | Phân vai Nam/Nữ, Pause `650–750 ms`, Budget $\le 30\text{m}$ (`135/145 WPM`), VRAM/RSS & `v2.1` | Content Maintainer | Audio Pacing & Resource | High |
| **UC-004** | Rich Badges, Click-to-Seek `.tts-rich-block`, `block:'nearest'`/`outline` & Live Fallback sạch | Reader / Listener | VitePress Player UX | High |

---

## 3. Đặc Tả Chi Tiết Các Use Cases

### UC-001: Phân tích AST 1:1 (`81/81`), Post-AST Hygiene & Gating 5 nhánh

**Luồng chính (Basic Flow)**:
1. `discover_markdown_articles()` bỏ `EXCLUDE_DIRS` (gồm `"openspec"`) → thu đúng `81` tệp `.md`. Tính `contentHash` trên raw bytes, khử `\x00` trong RAM, tách YAML frontmatter.
2. Chạy **Pre-AST Safe Currency Shield** (chỉ bọc tiền tệ không có toán tử LaTeX trước `$` đóng cùng dòng — giữ nguyên `$28 \times 28$`, hỗ trợ `~\$20`, `$0 — $5`, `$4/1M ... $0.05`). Không tách `$$(?=\S)` pre-AST.
3. Parse bằng `MarkdownIt("gfm-like")` + `dollarmath_plugin` + `container_plugin` (`note,tip,info,warning,danger,details,caution` — **không bật `tasklists_plugin` hay `tabs`**) + đồng bộ `github-alerts`+list & `math_inline`.
4. Gán `b-NNNN` (khối cũ) và `r-NNNN` (`fence`, `code_block`, balanced `html_block` — bỏ thẻ `<div>`/`</div>` lẻ, `math_block`, `image_group`, `h5`/`h6`, custom `.custom-block-title`) **trước** bước `SKIP_OR_COLLAPSE`.
5. Chạy **Post-AST Hygiene** trên `raw_text_for_tts` (không đổi `hash_source`):
   - Khử LaTeXML SRE & `^\s*(\d{1,2})\s+\1\s+\1\b`; `html.unescape` prose; `10<sup>6</sup>` → `"10 mũ 6"`.
   - **Chuẩn hóa `[n]` (`1,185` tokens)**: Giữ & thêm dấu cách với cụm `Table[1]`, `Eq.[12]`, `Figure[2]`, `Theorem[3.4]` → `"Figure 2"`; xóa cụm trích dẫn số đứng độc lập (`[35]`, `[9, 12]`).
   - **Tách `::: tabs` có khoảng ngắt (`index.md:127-163`)**: Đổi `== <Tab Title>` thành `". Lộ trình tiếp theo: <Tab Title>. "` để 5 lộ trình không dính thành một khối thở dốc; bỏ thẻ `::: tabs` / `:::`.
   - Chuyển `<div class="tip custom-block">` thành prefix `"Mẹo hữu ích."` cho `<p>` đầu tiên bên trong; tách `$$<tail>` bên trong `math_block` `r-NNNN`; trên prose `b-NNNN` (chỉ sửa `raw_text_for_tts`, giữ nguyên `hash_source`), mở rộng placeholder `[UPPER_VAR]` (như `b-0053-065907` `[DÁN_MÃ_PSEUDOCODE_HOẶC_VBA_VÀO_ĐÂY]` ở `rea_practical_implementation_playbook.md:264`) thành `"mục điền ..."`.
6. Chạy **Pure-Python Deterministic Classifier** gán `gating_action` & `element_subtype`.

---

### UC-002: Trích xuất IR, Thuyết minh Việt–`<en>` & Kiểm định Bảo mật/Số liệu

**Luồng chính (Basic Flow)**:
1. **Extractor tạo Typed IR (`try/except` cô lập từng block, `MAX_IR_CHARS = 3,500`)**:
   - `bs4` strip `<script>`, `<style>`, `<iframe>`, `<!--...-->`, `on*`, `javascript:`/`data:`.
   - **`TableIR`**: Dựng lưới 2D (`rowspan`/`colspan` + `<math>`), ghép `**Chú thích**` dưới bảng; **dịch trước biểu tượng** (`⭐×k` → `"k trên 5 sao"`, `🔥×k` → `"tần suất mức k trên 3"`, `✅/❌`, `●/◐/○`), mở rộng tiêu đề viết tắt (`Sing.` → `<en>Singleton</en>`); phân loại `winner_mode` (`numeric_winner`, `situational_tradeoff`, `synergy_matrix`, `hub_navigation`, `lookup_reference`); với bảng `>5` dòng, chọn 5 dòng đại diện từ **`computed_extrema` + các phân tầng** thay vì 5 dòng đầu mù quáng!
   - **`ChartIR`**, **`DiagramIR`** (9 dialect Mermaid, `&` fan-out, `par` không `and`, `Note`, gom `>4` subgraph), **`CodeCliIR`** (`ast`+lexer, giữ cả `#` option/verify comments & `❌/✅`), **`AsciiIR`** (tách `ascii_directory_tree` vs `ascii_decision_tree`, 5 phần SDP), **`ImageIR`** (`caption_immediately_follows`), **`MathIR`**.
2. **Chính sách ngôn ngữ bài `en` (`languageMix == "en"`, `papers/02..08`)**:
   - Mọi rich narration (`table`, `chart`, `diagram`, `code_summary`, `script_cli`, `ascii_diagram`, `display_math $$`, `image` anchor) **luôn nói tiếng Việt giải thích kết hợp `<en>...</en>`**, đồng nhất với `intro_dialogue` & `vocab_glossary` tiếng Việt!
   - Riêng **inline `$...$` nằm trong câu tiếng Anh nguyên bản** (`papers/02..08`) đọc bằng ClearSpeak tiếng Anh trong `<en>...</en>` để không gãy câu tiếng Anh giữa chừng.
3. **Định tuyến sinh lời thoại**:
   - `READ_VERBATIM_CLEAN` (`25` prompt/narrative + boxed checklists): chuẩn hóa Pure-Python (chuyển cả `[UPPER_VAR]` lẫn `[lowercase phrase]` thành `"mục điền ..."`, giữ `[SEEN]`/`[INFERRED]`/`[UNKNOWN]` thành `"nhãn Seen"`..., tóm gọn schema JSON/bảng mẫu nhúng thành 1 câu liệt kê trường, chèn signposts vào/ra & ngắt nhịp ở tiêu đề nhóm checklist) + `BilingualPreprocessor` (chống prompt-injection).
   - Các rich blocks khác: tra `.cache/audio_pipeline/rich/` (`model_tag` + `method == "llm"` check khi `use_llm=True`). Nếu MISS & `use_llm`, gọi LLM bọc `<untrusted_document_data>` (`batch<=4`, `max_workers=2`, `APITimeoutError` trước `APIConnectionError`, `<=45s`, 3-trip).
4. **Kiểm định `RichVerificationGate` & Fallback**:
   - Chạy `sanitize_vieneu_tts_text()` (cho **cả** LLM lẫn `deterministic_rich_fallback(IR)`!).
   - Kiểm tra câu **sau khi bóc thẻ `<en>`/`</en>`** bắt buộc `<= 200` ký tự (tách ở biên mệnh đề ngoài `<en>` nếu vượt ngưỡng, không bao giờ chèn dấu `.` vào giữa `<en>`).
   - Chặn mâu thuẫn số liệu, chặn prompt-injection/raw glyph/URL, và chặn cụm multi-dot `"chấm"` (`>= 2` lần trong 1 `<en>` span của rich summary).

---

### UC-003: Phân vai, Pause `650–750 ms`, Budget $\le 30\text{m}$ (`135/145 WPM`) & Xuất `v2.1`

**Luồng chính (Basic Flow)**:
1. `VocabExtractor` chỉ nhận **strictly `b-NNNN` clean prose**.
2. Gán vai giọng & nhịp nghỉ cho rich cues:
   - **`male_host` ("Anh Khôi")**: `diagram`, `chart`, `code_summary`, `script_cli`, `ascii_diagram`, `math` (tạo tương phản rõ với `female_narrator` thân bài).
   - **`female_narrator` ("Mai Anh")**: `table`, `image`, `script_narrative`.
   - **`pause_ms_between()`**: **`750 ms`** vào/ra các khối cấu trúc (`table`, `chart`, `diagram`, `ascii_diagram`, `script_narrative`) kể cả khi cùng giọng; **`650 ms`** khi đổi giọng vào `code_summary`/`script_cli`/`math`; **`300 ms`** giữa các sub-cue tách từ cùng 1 `blockId`.
3. Đếm từ hậu-`sanitize` (bỏ thẻ `<en>`): dùng `135.0 WPM` (rich) / `145.0 WPM` (prose) + `pause_ms` + `0.75m` Part-0 intro trong cả `split_blocks_into_parts()` (`<= 28.0m`) và `apply_vocab_part_placement()` (`<= 28.5m`).
4. Giữ rich block `<= 140` từ thành **1 cue liền mạch**; các checklist/prompt/SDP `> 140` từ tách **chỉ tại biên sub-heading / nhóm chức năng** (`<= 140` từ/sub-cue).
5. `VieNeu` GPU (`<= 3,500 MiB`; CPU `fp32` `batch_size=1` chỉ cho `--article` lẻ) → `unload()` (`_fused`/`_graphs` clear + `cuda.synchronize()`) → `Kokoro` CPU → Stitch (`RSS <= 1.5 GiB` qua clear buffers, post-stitch assert `total_part_ms <= 1_800,000`) → `MMS_FA` (chỉ `body`/`heading`/`callout`/`toc`; rich `words=[]`) → Opus + Per-Part Staging Checkpoint (`.cache/audio_pipeline/parts/`) + commit nguyên tử `audio-manifest.json` sau đủ `Part 0..K-1` + `--resume` tái sử dụng part đạt chuẩn (`v2.3` + `include_vocab` + `sha256` + `part_plan_hash`).

---

### UC-004: Rich Badges, Highlight Không Giật & Live Fallback Sạch

**Luồng chính (Basic Flow)**:
1. `ttsBlockIdsPlugin` gắn `b-NNNN` + `.tts-rich-block[data-tts-block="r-NNNN"]` ngoài `<Suspense>`.
2. `TTSPlayer.vue`:
   - Mở rộng `formatSpeakerLabel` & `activeRolePill` cho 9 rich `CueType` + chỉ số `(subCueIndex + 1)/subCueTotal` (chỉ dùng text/Vue binding, **cấm `v-html`**, validate `blockId` regex `/^[br]-\d{4}-[0-9a-f]{6}$/`).
   - Cho phép click-to-seek trên `.tts-rich-block` trừ `a, button, .copy, input, select` và active text selection.
   - Khi highlight `.tts-rich-block` hoặc khối cao `> 220px`: dùng `scrollIntoView({ behavior: 'smooth', block: 'nearest' })` (không giấu tiêu đề đầu bảng/sơ đồ) và dùng `outline`/`box-shadow` thay vì `padding-left: 12px` / `margin-left: -15px` (không xô lệch bảng/Mermaid rộng).
3. Live Fallback (`text-extractor.ts` + `TTSPlayer.vue`):
   - `FILTER_REJECT` thêm `'mjx-assistive-mml'`, `'math'`.
   - `<table>`: trích **qualified top-level + leaf column summary** xuyên suốt `<thead>` (vd. `Method, TwiBot-20 (Acc, F1), TwiBot-22 (Acc, F1)`, tối đa 4 nhóm) + số dòng `<tbody>` (sửa triệt để lỗi đọc lặp `"Prev., w/o G, Diff."` 4 lần ở hàng cuối `<thead>`).
   - `cleanText()` strip `[ ]`, `::: tabs ==`, LaTeXML SRE; trên **`.tts-rich-block` phi bảng (`pre`, `mermaid`, `svg`, `img`)** phát thông báo 3–5 từ ngắn (**không áp dụng lên `<table>`**, vì `<table>` đọc qualified `<thead>` summary) + `TTSPlayer` hiện badge `"Chế độ đọc trực tiếp — tóm lược/bỏ qua mã nguồn & sơ đồ"`.

---

## 4. Bộ Tiêu Chí Phân Loại Gating 5 Nhánh (`rich_classifier.py`)

1. **Pre-Filter (`SKIP_OR_COLLAPSE`)**: YAML, `hr`, `[[toc]]`, badge, `public/logo.svg`, `<div>`/`</div>` lẻ, indented TOC (`papers/06:27-32`, đếm `r-NNNN` trước skip).
2. **Explicit Tags**: `mermaid` → `VERBALIZE_STRUCTURED`; `carousel` → `SUMMARIZE_GIST`; `bash`/`sh`/`zsh`/`powershell`/`redis`/`dockerfile`/`txt`(`requirements`) → `SUMMARIZE_GIST` (`cli_script`); lập trình/config/query → `SUMMARIZE_GIST` (`code_sample`); `markdown`/`md` → `READ_VERBATIM_CLEAN` (`narrative_script`).
3. **Unlabeled / `text` Fences (`Rule A..G`)**:
   - **Rule A (Boxed Checklist — Ưu tiên #1)**: Gỡ tạm viền `[╔═╗║╚╠╣┌─┐│└├┤]`; $\ge 3$ dòng `□` hoặc `- [ ]`/`- [x]` → **`READ_VERBATIM_CLEAN` (`narrative_checklist`)**.
   - **Rule B (Boxed ASCII Table — Ưu tiên #2)**: Chứa `[╦╬╩┬┼┴]` phân cột đều → **`VERBALIZE_STRUCTURED` (`table_ascii`)**.
   - **Rule C (ASCII Visuals)**: `[\u2580-\u259F]`/`▲` → `chart_ascii`; lifeline `│` + mũi tên → `ascii_sequence`; chú thích `└─` trên gói tin → `ascii_protocol_anatomy`; `├──`/`└──` → tách **`ascii_directory_tree`** (có `/` hoặc `.py`/`.ts`/`.md`/`.json`) vs **`ascii_decision_tree`** (có `?`/`→`/khái niệm); hộp chữ → `ascii_verdict_box` / `ascii_box_arch`.
   - **Rule D (CLI `re.MULTILINE`)**: $\ge 40\%$ dòng CLI/Redis/HTTP/Cron → `SUMMARIZE_GIST` (`cli_script`).
   - **Rule E (Code)**: `ast.parse()` ($\ge 2$ nodes) hoặc cú pháp lập trình → `SUMMARIZE_GIST` (`code_sample`).
   - **Rule F (Narrative Prompt)**: Khớp `[System Prompt]`, `Bạn là`, `Nhiệm vụ:`, `Yêu cầu:`, `Yêu cầu viết lại`, `Role:`, `Task:`, `\[[A-ZÀ-Ỹ_0-9]{3,}\]`, lowercase multi-word **`\[[a-z]+[\s_-][a-z\s_-]{2,}\]`** *(tránh khớp nhầm tag log đơn như `[main]`/`[info]`)*, hoặc lựa chọn ngoặc vuông hỗn hợp `\[[A-Za-zÀ-Ỹà-ỹ][^\]]*[\s/_-][^\]]{2,}\]` *(như `rea_practical_implementation_playbook.md:265-274`)* → `READ_VERBATIM_CLEAN`.
   - **Rule G (Default)**: Chuỗi mũi tên ngắn → `linear_arrow_flow`; văn xuôi tự nhiên → `READ_VERBATIM_CLEAN`; còn lại → `SUMMARIZE_GIST`.

---

## 5. Hợp Đồng Lời Thoại & UX Nghe Cho Từng Thành Phần

1. **Tables (`612` GFM + `32` HTML + `table_ascii`)**: Nêu tổng số dòng/đối tượng + tiêu chí chính; dịch sẵn `⭐🔥✅❌●◐○`; mở rộng header viết tắt (`Sing.` → `<en>Singleton</en>`); thích nghi 5 `winner_mode` (với `hub_navigation` chỉ nói 1–2 câu lộ trình; với `lookup_reference` $\le 4$ dòng đọc tự nhiên không nói *"Bảng gồm..."*; ẩn câu mở đầu *"Bảng sau..."* khi ngay trước là heading trùng nghĩa; bảng `>5` dòng lấy mẫu theo `computed_extrema`).
2. **Charts (`3` Mermaid + `13` ASCII)**: **L1 → L3 → L2** bằng tiếng Việt + `<en>`, cấm L4 & cấm đọc `██`/`[0.08, 0.88]`.
3. **Diagrams Chung**: Tóm tắt → gom $\le 4$ cụm tầng → quan hệ chính (mở `&` fan-out, ẩn *"Sơ đồ này..."* sau `### Class Diagram`).
4. **Sequence & Branching**: Với `sequenceDiagram`, giữ **`alt`/`par`/`opt`/`loop` inline tại đúng bước thời gian xảy ra** kèm neo quay lại rõ ràng; với pure decision flowchart, duyệt theo từng nhánh gốc và giới hạn lồng nhau $\le 2$ tầng trước kết quả.
5. **Images (`16` MD weak alt + `public/logo.svg`)**: Bỏ URL, `"Image N: Refer to caption"`, `public/logo.svg`. Nếu `Figure N:` nằm ngay dưới → chỉ phát *"Hình minh họa kèm chú thích ngay sau đây."* (hoặc *"Cụm bốn đồ thị kèm chú thích ngay sau đây."*) để **không đọc trùng `Figure N:`**.
6. **Code Samples & Scripts (`Narrative` vs `CLI`)**: Code tóm 2–4 câu (trích cả `#` option/verify & `❌/✅`, tránh chuỗi multi-dot `"chấm"` trong `<en>`). Narrative prompt/boxed checklist **đọc đầy đủ** bằng Pure-Python cleaner (hỗ trợ `[feature name]`, `[SEEN]`/`[INFERRED]`/`[UNKNOWN]`, tóm JSON/bảng mẫu nhúng 1 câu, có câu mở/kết *"Hết phần prompt mẫu."* và pause theo nhóm). CLI tóm 2–3 câu mục đích, tác động & đọc cổng từng chữ số ngoài `<en>`.
7. **ASCII Trees & `190L` SDP**: `0%` `\u2500-\u259F`; phân biệt rạch ròi cây thư mục vs sơ đồ lựa chọn tình huống (`0%` *"cây thư mục"* ở decision tree); SDP đọc đủ **5 phần chức năng** (bao gồm `ICE Candidates`), cấm `m=`/`a=`/hex.
8. **Math, `trailing_prose`, `[n]` & `::: tabs`**: `P7` mở đầu bằng 1 mệnh đề vai trò công thức rồi mới đọc ClearSpeak; **nếu `MathIR.trailing_prose` khác rỗng sau `$$`** (như `Figure 8: ... $A$ ...` ở `papers/04:274`, `where $\alpha...` ở `papers/04:786`, `TABLE II/V:` ở `papers/05:160`, `07:829`), nối tiếp ngay sau câu công thức sau khi qua Post-AST hygiene & ClearSpeak `$...$` nội tuyến đúng chính sách ngôn ngữ (`"en"` dùng ClearSpeak tiếng Anh `<en>`, `"vi"` dùng tiếng Việt); inline `$...$` trong bài `en` dùng ClearSpeak tiếng Anh; giữ `Table[1]`/`Eq.[12]` & xóa `[35]`; `index.md` `== <Tab>` tạo ngắt nhịp lộ trình rõ ràng.

---

## 6. Quy Tắc Nghiệp Vụ, An Ninh & Tài Nguyên (`BR-001` .. `BR-008`)

| BR-ID | Quy tắc cốt lõi | Validation |
|---|---|---|
| **BR-001** | Không sửa `.md` gốc; `"openspec"` trong `EXCLUDE_DIRS` & `'openspec/**'` trong `srcExclude`; tắt `tasklists_plugin` & `tabs`; giữ `PROMPT_VERSION = "v2.0"` (`2,603` entries); Post-AST hygiene (`[n]`, `tabs`, `LaTeXML`, `<sup>`, `$$<tail>`). | `81` files; `81/81` parity; cache `v2.0` sha256 không đổi. |
| **BR-002** | `b-NNNN` giữ nguyên; `r-NNNN` gán **trước skip**; cấm bọc `<div>`/`</div>` lẻ; sửa đồng bộ `github-alerts`+list (rebuild `vietnamese-tts-research` `v2.3`). | `81/81` parity pass (`pytest` + `node --test`). |
| **BR-003** | Cache `rich_v1` khóa `model_tag`, `use_llm=True` chỉ hit `method == "llm"`, `should_cache = (method == "llm") or (not use_llm)`; `APITimeoutError` trước `APIConnectionError` (`<=45s`, 3-trip). | Cache poisoning & timeout tests. |
| **BR-004** | Gỡ `0.45x`; `RichVerificationGate` kiểm: câu sạch thẻ `<en>` $\le 200$ chars (tách mệnh đề ngoài `<en>`), 0% glyph/directive leak, chống mâu thuẫn số liệu, không lạm dụng multi-dot `"chấm"`, fallback qua `sanitize_vieneu_tts_text()`. | Unit tests bảng/câu dài/fallback. |
| **BR-005** | `<en>...</en>` 0 chữ số, acronym tách dấu cách; `VocabExtractor` chỉ nhận `b-NNNN` clean prose; language policy nhất quán cho bài `en`. | Post-sanitizer & `VocabExtractor` tests. |
| **BR-006** | Phân vai Nam/Nữ + pause `650–750 ms` (`300 ms` sub-cue); budget `135/145 WPM + pauses + 0.75m Part-0` (`<=28.0m`/`<=28.5m`), assert `total_part_ms <= 1_800,000`; `VieNeu.unload()` dọn `_fused`/`_graphs` + `cuda.sync` (`<=3,500 MiB`; CPU `fp32` `batch_size=1` chỉ cho `--article`); stitcher RSS `<=1.5 GiB` qua giải phóng mảng âm thanh; bỏ `MMS_FA` trên rich cues (`words=[]`); crash recovery đa-part qua **article-atomic manifest commit + per-part staging checkpoint** (`--resume` check `v2.3`+vocab+`sha256`+`part_plan_hash`). | Dry-run `81/81`, VRAM/RSS/duration & crash-resume checks. |
| **BR-007** | Giữ `schemaVersion = "2.1"` & nguyên cấu hình Track B (`am_adam`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`). | `test_integration_live.py` & `range-streamer.ts`. |
| **BR-008** | `bs4` XSS strip (`<script>`, `on*`, `javascript:`); `<untrusted_document_data>` + Pure-Python `READ_VERBATIM_CLEAN` + directive gate; client cấm `v-html`, regex check `blockId`, `block:'nearest'`/`outline`; cấm ghi secret/key/home path vào cache. | Security & UI tests. |

---

## 7. Yêu Cầu Chức Năng, Phi Chức Năng & Ma Trận Truy Xuất

| ID | Tên | Mô tả | Độ ưu tiên |
|---|---|---|---|
| **FR-001** | `81/81` Parity, Exclude Guard & Post-AST Hygiene | `openspec` excluded, `dollarmath`+`container` (không `tasklists`/`tabs`), `github-alerts`+list sync, pre-skip `r-NNNN`, Post-AST hygiene (`LaTeXML`, `<sup>`, `[n]` disambiguation, `index.md` tab pauses, `$$<tail>`). | High |
| **FR-002** | Pure-Python 5-Way Classifier & Try/Except Isolation | Phân loại `Rule A..G` (tách `ascii_directory_tree` vs `ascii_decision_tree`), `try/except` từng block, ReDoS-safe. | High |
| **FR-003** | Pure-Python Listener-First IR (`<=3,500` chars) + XSS Clean | `TableIR` (dịch sẵn `⭐🔥✅❌●◐○`, sampling theo `computed_extrema`, mở rộng viết tắt), `DiagramIR` (inline `alt`/`par` + `&` + 5-level SDP), `CodeCliIR` (`#` comments), `ImageIR` (non-echo anchor), `MathIR`. | High |
| **FR-004** | Guarded Narrator, Concrete `P1..P7`/Fallbacks & `rich_v1` Cache | Templates Việt–`<en>` cụ thể + chính sách ngôn ngữ bài `en`, `<untrusted_document_data>`, câu sạch `<en>` $\le 200$ chars, `Pure-Python READ_VERBATIM_CLEAN` (lowercase placeholders, `[SEEN]`, tóm JSON, signposts), anti-multi-dot gate, `rich_v1` isolation. | High |
| **FR-005** | Voice/Pause Map, `135/145 WPM` Budget & Resource Cleanup | Vai `male_host`/`female_narrator`, pause `650/750/300 ms`, `VocabExtractor` chỉ nhận `b-NNNN`, budget `<=28.0m`/`28.5m` + post-stitch `<=1,800,000 ms`, dọn VRAM/RSS, `words=[]`, `--resume` `v2.3`. | High |
| **FR-006** | Safe `TTSPlayer.vue` UX & Qualified `text-extractor.ts` | `.tts-rich-block` ngoài `<Suspense>`, rich badges + `(idx/total)`, click-to-seek an toàn, `block:'nearest'` + `outline`, `text-extractor.ts` loại `mjx-assistive-mml`/`math` & đọc qualified `<thead>` + brief notice. | High |

**Ma trận truy xuất tóm tắt**: Mọi UC (`UC-001..004`), FR (`FR-001..006`), NFR (`NFR-001..003`: `<=3,500 MiB` VRAM, `<=1.5 GiB` RSS, `~900–1,150` LLM calls, `0%` XSS/glyph/parity drift), và BR (`BR-001..008`) ánh xạ 1:1 tới 11 module cập nhật/tạo mới trong [technical_spec.md](./technical_spec.md) §7.1.

---

> **Next step**: Technical Specification ([technical_spec.md](./technical_spec.md))
