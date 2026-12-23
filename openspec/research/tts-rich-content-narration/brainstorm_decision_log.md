---
type: brainstorm_decision_log
feature: tts-rich-content-narration
date: "2026-12-22"
phase: phase_2_round3_complete
status: ready_for_arbitration
---

# Brainstorm Decision Log & Understanding Lock (`tts-rich-content-narration`)

> Nhật ký quyết định kiến trúc (`/multi-agent-brainstorming`) do **Primary Designer** duy trì, đã hoàn tất cập nhật qua cả **3 vòng phản biện liên ngành**: **Skeptic (`#13`)**, **Constraint Guardian (`#17`)**, và **User Advocate (`#21`)**. Mọi Open Questions đã được giải quyết dứt điểm, sẵn sàng cho **Integrator / Arbiter** chốt tổng hợp cuối cùng.

---

## 1. Understanding Lock (Khóa Hiểu Bài Toán & Bất Biến Hệ Thống)

### 1.1 Phạm Vi & Chuẩn Mực Toàn Kho (`81` Bài `.md`, `61,461` Dòng)
1. **Scope**: Đúng `81` bài tài liệu (`"openspec"` trong `EXCLUDE_DIRS` & `'openspec/**'` trong `srcExclude`).
2. **Tables (`612` GFM + `32` HTML + `95`-subset boxed ASCII)**: 5 `winner_mode`, lấy mẫu đại diện từ `computed_extrema`/tiers, dịch icon `⭐🔥✅❌●◐○` trước sanitizer, mở rộng tiêu đề viết tắt, `hub` 1–2 câu lộ trình, `lookup` $\le 4$ dòng đọc trực tiếp, ẩn mở đầu lặp khi có heading trùng nghĩa.
3. **Charts (`16`) & Diagrams (`157` Mermaid + `10` ASCII)**: Charts **L1 → L3 → L2**; Diagrams **Tóm tắt → $\le 4$ cụm tầng → Quan hệ** (hỗ trợ `&`, `>4` subgraph); Sequence giữ `alt`/`par`/`opt`/`loop` **inline đúng bước thời gian** kèm Rewind Cue; pure decision flowcharts duyệt theo nhánh ($\le 2$ tầng lồng).
4. **Images (`16` MD weak alt + `public/logo.svg`)**: Zero-VRAM non-echo anchor (*"Hình minh họa kèm chú thích ngay sau đây."*) khi `Figure N:` ở ngay dưới; bỏ `public/logo.svg` & badge.
5. **Code (`483`) & Scripts (`25`+boxed checklists vs `93` CLI)**: Code tóm 2–4 câu (giữ `#` option/verify comments, tránh multi-dot `"chấm"`). Narrative/Prompt/Boxed Checklist → **`READ_VERBATIM_CLEAN`** bằng Pure-Python cleaner (uppercase+lowercase placeholders, `[SEEN]`/`[INFERRED]`/`[UNKNOWN]`, tóm JSON/bảng mẫu nhúng, signposts vào/ra, pause theo nhóm). CLI → tóm mục đích, tác động & cổng đọc từng chữ số ngoài `<en>`.
6. **ASCII (`343` glyph blocks + `860` arrows)**: Tách **`ascii_directory_tree`** vs **`ascii_decision_tree`** (`0%` *"cây thư mục"* ở sơ đồ quyết định); `190L` SDP đọc đủ **5 nhóm chức năng** (kể cả `ICE Candidates`); `0%` `\u2500-\u259F`.
7. **Math, Language Policy, Parity `81/81` & Player UX**: Rich narration luôn nói tiếng Việt + `<en>` (khớp `intro_dialogue` & `vocab_glossary`), riêng inline `$...$` trong câu `en` giữ ClearSpeak tiếng Anh; `P7` mở đầu 1 mệnh đề vai trò công thức; giữ `Table[1]`/`Eq.[12]` & bỏ `[35]`; tab pause `index.md`; `TTSPlayer` phân vai `male_host`/`female_narrator` + pause `650/750/300 ms`, rich badges, `block:'nearest'` & `outline`; `text-extractor.ts` loại `mjx-assistive-mml`/`math` & đọc qualified `<thead>`; parity `81/81` hoàn chỉnh.

### 1.2 Các Bất Biến Cứng & Ngưỡng Tài Nguyên
- **Research-only**, bất biến `.md` gốc, zero secrets/home paths trong cache/docs.
- **Cache `v2.0` & `rich_v1`**: Giữ `PROMPT_VERSION = "v2.0"` (`2,603` entries); `rich_v1` khóa `model_tag` + `method == "llm"`, `APITimeoutError` trước `APIConnectionError` (`<=45s`, 3-trip), `bs4` XSS strip & `<untrusted_document_data>`.
- **Track B**: Giữ `am_adam`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`; `VocabExtractor` chỉ nhận `b-NNNN` clean prose.
- **Budget, VRAM, RSS & Schema**: `schemaVersion = "2.1"`, `PIPELINE_VERSION = "v2.3"`; `135/145 WPM + pauses + 0.75m Part-0` (`<=28.0m`/`<=28.5m`), post-stitch `<= 1,800,000 ms`; `VieNeu.unload()` dọn `_fused`/`_graphs` + `cuda.sync` (`<= 3,500 MiB`); stitcher RSS `<= 1.5 GiB`; câu sạch thẻ `<en>` `<= 200` chars; `words=[]` cho rich cues; `--resume` check `v2.3`+vocab+`sha256`.

---

## 2. Design Decisions (`DEC-01` .. `DEC-12` — Final Pre-Arbitration State)

- **DEC-01**: Lean Pure-Python Hybrid (`mdit-py-plugins` [`dollarmath`, `container` — **NO `tasklists`/`tabs`**] + `beautifulsoup4`) + `"openspec"` excluded (`cli.py:35`, `.vitepress/config.mts:13`).
- **DEC-02**: 100% Deterministic Pure-Python 5-Way Classifier (`Rule A..G`: Boxed Checklist → Boxed Table → ASCII [tách `ascii_directory_tree` vs `ascii_decision_tree` & 5-level SDP] → CLI → Code → Narrative Prompt) + `try/except` từng block & ReDoS-safe regex.
- **DEC-03**: `READ_VERBATIM_CLEAN` (Pure-Python placeholder/JSON/`[SEEN]` cleaner + signposts + checklist group pauses + `BilingualPreprocessor`) vs `SUMMARIZE_GIST` cho Code (`#` comments, anti-multi-dot) & CLI (digit-by-digit ports outside `<en>`).
- **DEC-04**: Listener-First IR (`TableIR` 5 `winner_mode`, `computed_extrema` sampling, dịch sẵn `⭐🔥✅❌●◐○`, `hub`/`lookup` gọn, ẩn intro lặp sau heading; `MermaidExtractor` 9 dialects với **inline chronological `alt`/`par`/`opt`/`loop`** + Rewind Cue + branch depth `<= 2`; `190L` SDP 5 nhóm chức năng).
- **DEC-05**: Zero-VRAM Non-Echo Image Anchor (omit `"số N"` khi `caption_immediately_follows == True`; bỏ `public/logo.svg` & badge).
- **DEC-06**: ASCII & Inline Arrows (`╔═╦═╗` → `TableAnalyzer`, `□` box → `READ_VERBATIM_CLEAN`, `0%` `\u2500-\u259F`, contextual arrows).
- **DEC-07**: Safe Currency Shield + Post-AST `$$<tail>` + Language-Consistent Math (`P7` mở đầu 1 mệnh đề vai trò công thức & nối tiếp `MathIR.trailing_prose` qua Post-AST hygiene + ClearSpeak nội tuyến đúng ngôn ngữ bài; inline `$...$` theo ngôn ngữ câu chứa; `Table[1]`/`Eq.[12]` giữ vs `[35]` bỏ).
- **DEC-08**: `81/81` Cross-Runtime Parity (`github-alerts`+list đồng bộ + rebuild `vietnamese-tts-research` `v2.3`, pre-skip `r-NNNN`, outer `<Suspense>` wrapper, không bọc `<div>`/`</div>` lẻ, Post-AST hygiene gồm tab pauses `index.md`).
- **DEC-09**: Guarded `rich_v1` Cache (`model_tag` + `method=="llm"`), Timeout/Circuit Guard, Concrete `P1..P7`/Fallback Templates + `en`-paper Language Policy (`VI + <en>` cho rich blocks), `<untrusted_document_data>`, & `RichVerificationGate` (câu sạch thẻ `<en>` `<= 200` chars, anti-multi-dot, contradiction check, bỏ `0.45x`).
- **DEC-10**: `schemaVersion = "2.1"` + `PIPELINE_VERSION = "v2.3"`, `CueType` mở rộng + `TTSPlayer.vue` UX (`formatSpeakerLabel` + `subCueIndex/Total`, click-to-seek an toàn, `block:'nearest'`, `outline`, cấm `v-html`, regex `blockId`).
- **DEC-11**: Speaker/Pause Map (`male_host` cho diagram/chart/code/CLI/ASCII/math; `female_narrator` cho table/image/narrative; `750/650/300 ms`), `135/145 WPM + pauses + 0.75m Part-0` (`<=1,800,000 ms`), `VocabExtractor` strictly `b-NNNN` prose, `VieNeu` VRAM `<=3,500 MiB` (CPU `fp32` `batch_size=1` chỉ cho `--article`), RSS `<=1.5 GiB` (clear arrays, `--all ~25–45m`), `words=[]`, article-atomic manifest + per-part staging checkpoint `--resume`, `node --test`.
- **DEC-12**: Live Fallback (`text-extractor.ts` loại `mjx-assistive-mml` & `math`, qualified `<thead>` column summary, clean `[ ]`/`tabs`/SRE, brief rich notice).

---

## 3. Resolution of All Open Questions (`0` Open Questions Remaining)

1. **OQ #1 (Resolved Round 2)**: Sửa đồng bộ `github-alerts`+list trên cả `markdown_ast.py` và `tts-block-ids.ts` để đạt `81/81` parity và rebuild `vietnamese-tts-research` lên `v2.3`.
2. **OQ #2 (Resolved Round 3 — `[UA-03]`)**: Giữ nguyên `1:1` DOM `blockId` parity (không gộp block), rút gọn `hub_navigation` thành 1–2 câu lộ trình, đọc trực tiếp `lookup_reference` ($\le 4$ dòng) không nói *"Bảng gồm..."*, và ẩn câu mở đầu lặp (*"Bảng/Sơ đồ/Đoạn mã sau..."*) khi ngay trước là heading trùng nghĩa.
3. **OQ #3 (Resolved Round 3 — `[UA-09]`)**: Giữ ngưỡng `<= 140` từ thành 1 cue liền mạch cho các khối cấu trúc để `skipForward`/`skipBackward` hoạt động trực quan; tách checklists/prompts `> 140` từ **chỉ tại ranh giới sub-heading/nhóm**; và đo độ dài câu `<= 200` chars trên văn bản **đã bỏ thẻ `<en>`**.

---

## 4. Peer Review Log

### 4.1 Review Round 1 — Skeptic (`#13`) — **Resolved**
> 14/14 objections `[SKP-01..SKP-14]` đã được tiếp thu & sửa đồng bộ across all 4 docs.

### 4.2 Review Round 2 — Constraint Guardian (`#17`) — **Resolved**
> 9/9 constraint gates `[CG-01..CG-09]` đã được tiếp thu & siết chặt across all 4 docs (bao gồm đóng Open Question #1).

### 4.3 Review Round 3 — User Advocate (`#21`) — **Resolved**

> **Trạng thái**: **Resolved & Revised** (11/11 UX/listener findings `[UA-01..UA-11]` đã được tiếp thu và cập nhật đầy đủ vào `comparison_analysis.md`, `business_analysis.md`, `technical_spec.md` và log này; đóng Open Questions #2 & #3).

| ID | Mục tiêu | Phản hồi từ Primary Designer | Thay đổi đã áp dụng |
|---|---|---|---|
| **[UA-01]** | `P1..P7` templates, fallback templates & ngôn ngữ bài `en` | **Accepted**. | Khôi phục đầy đủ spoken templates Việt–`<en>` cho `P1..P7` + `deterministic_rich_fallback(IR)` trong `technical_spec.md` §5.2; khóa chính sách bài `languageMix=="en"`: rich blocks dùng tiếng Việt + `<en>`, riêng inline `$...$` trong câu Anh dùng ClearSpeak tiếng Anh. |
| **[UA-02]** | Table sampling, 24-col headers & dịch icon `⭐🔥✅❌●◐○` | **Accepted**. Xác thực `01-creational-patterns.md:12-13` (`⭐`, `🔥🔥🔥`). | Sampling `>5` dòng lấy từ `computed_extrema`/tiers + luôn đọc `total_rows`; mở rộng viết tắt header (`Sing.`→`Singleton`); dịch deterministic `⭐🔥✅❌●◐○` bên trong `TableIR` **trước** `sanitizer`. |
| **[UA-03]** | `hub`/`lookup` boilerplate & ẩn intro lặp (OQ #2) | **Accepted**. | Chốt OQ #2: giữ 1:1 `blockId`, `hub` gọn 1–2 câu lộ trình, `lookup` `<=4` dòng bỏ `"Bảng gồm..."`, dùng `preceding_heading` ẩn câu mở đầu lặp. |
| **[UA-04]** | `P3` inline `alt`/`par` & decision tree nesting | **Accepted**. Xác thực `sdp:403-440` & `orm:862-877`. | Đổi `P3` sang giữ `alt`/`par`/`opt`/`loop` **inline đúng bước kích hoạt** kèm Rewind Cue; decision tree duyệt theo nhánh gốc, giới hạn lồng `<= 2` tầng. |
| **[UA-05]** | `190L` SDP `5` tầng & tách cây thư mục vs cây quyết định | **Accepted**. Xác thực `sdp:234-240` & `04-pattern-comparison:27-37`. | Tách `ascii_directory_tree` vs `ascii_decision_tree` (cấm `"cây thư mục"` cho decision tree); SDP `190L` bao phủ đủ **5 nhóm** (gồm `ICE Candidates`) theo chức năng, cấm `m=`/`a=`/hex. |
| **[UA-06]** | `READ_VERBATIM_CLEAN`: lowercase placeholders, `[SEEN]`, JSON, signposts, checklist pauses | **Accepted**. Xác thực `rag_kag:439`, `rea_research_report:285`, `04-oop:713`. | Hỗ trợ cả `[lowercase phrase]`, đọc `[SEEN]`/`[INFERRED]`/`[UNKNOWN]` thành `"nhãn Seen"`..., thu gọn JSON/MD table nhúng thành 1 câu, thêm signposts vào/ra & pause giữa nhóm checklist. |
| **[UA-07]** | `#` comments, cổng từng chữ số & anti-multi-dot (`P4`/`P5`) | **Accepted**. Xác thực `social_graph:98-117` & `handbook:323`. | Giữ `#` option/verify comments trong `CodeCliIR`; đọc cổng từng chữ số ngoài `<en>`; diễn giải multi-dot keys bằng tiếng Việt + check anti-multi-dot `>=2` `"chấm"` trong `<en>`. |
| **[UA-08]** | Speaker/pause map 9 rich `CueType`s & `ImageIR` echo | **Accepted**. | Định rõ `male_host` (diagram/chart/code/CLI/ASCII/math) vs `female_narrator` (table/image/narrative) + pause `750/650/300 ms`; `ImageIR` khi `caption_immediately_follows=True` bỏ `"số N"` tránh lặp `Figure N:`. |
| **[UA-09]** | `<=200c` sạch `<en>`, clause split, & `TTSPlayer.vue` UX (OQ #3) | **Accepted**. Xác thực `custom.css:408-419` & `TTSPlayer.vue:374,1647`. | Chốt OQ #3: giữ `<=140w` 1 cue (tách checklist/prompt `>140w` theo sub-heading); đo `<=200c` bỏ thẻ `<en>`, tách ở biên mệnh đề ngoài `<en>`; `TTSPlayer` rich badges + `(idx/total)`, click `.tts-rich-block`, `block:'nearest'`, `outline`. |
| **[UA-10]** | Live fallback multi-row `<thead>` & rich notice | **Accepted**. Xác thực `papers/02:695-722`. | `text-extractor.ts` tổng hợp qualified headers xuyên suốt `<thead>` (`<=4` nhóm), clean `[ ]`/`tabs`/SRE, phát brief notice 3–5 từ trên `.tts-rich-block`, thêm status badge ở `TTSPlayer.vue`. |
| **[UA-11]** | `[n]` citation rule, `P7` role anchor, & `index.md` tab pauses | **Accepted**. Xác thực `papers/06:112,301` & `index.md:127-163`. | Giữ `Table[1]`/`Eq.[12]` & xóa `[35]` độc lập; `P7` bắt buộc mở đầu 1 mệnh đề vai trò công thức; `index.md` đổi `== <Tab>` → `". Lộ trình tiếp theo: <Tab>. "`. |

### 4.4 Final Synthesis — Integrator / Arbiter (Quyết Định Hợp Nhất Cuối Cùng)

- **Ngày thẩm định cuối**: 2026-12-22
- **Arbiter Disposition**: **`APPROVED`** *(Đã tái thẩm định và xác thực **100% `REV-01..REV-05`** trên `technical_spec.md`, `business_analysis.md`, `comparison_analysis.md`, và `brainstorm_decision_log.md`; toàn bộ **34/34 phản biện** và **4/4 Exit Criteria** đều đạt chuẩn, không còn mâu thuẫn hay Open Question nào).*

#### A. Kiểm Tra Exit Criteria (`/multi-agent-brainstorming`)

| Tiêu chí Exit | Trạng thái | Bằng chứng xác thực |
|---|---|---|
| 1. Understanding Lock hoàn tất & được tôn trọng | **PASS** | §1.1–§1.2 khóa đúng `81` bài (`"openspec"` excluded), bất biến `.md` gốc, bảo toàn `PROMPT_VERSION="v2.0"` (`2,603` entries), `schemaVersion="2.1"`, và Track B. |
| 2. Đủ 3 reviewer tuần tự (`Skeptic` → `Constraint Guardian` → `User Advocate`) | **PASS** | Board `#13` (`SKP-01..14`), `#17` (`CG-01..09`), `#21` (`UA-01..11`) hoàn tất tuần tự kèm các vòng sửa (`#15`, `#19`, `#23`, `#27`) và vòng tái thẩm định Arbiter. |
| 3. Đủ 34 phản biện được phản ánh chính xác, không "chấp nhận hình thức" / chữ lỗi thời | **PASS (`34/34`)** | Zero dấu vết YAGNI cũ (`vitest`, `DePlot`, `MathCAT`, `tree-sitter`, `Node mermaid`, `tasklists_plugin`, `155.0 WPM`, `0.45x`, `accTitle`, `4-level SDP`, `Top 5 + cuối`); toàn bộ `REV-01..REV-05` đã được khâu đầy đủ vào `technical_spec.md` & `business_analysis.md`. |
| 4. Tất cả Open Questions (`OQ #1..#3`) đóng sạch & khớp `.agents/rules/tts-vocab-track-b.md` | **PASS** | `OQ #1` (`81/81` parity + rebuild `vietnamese-tts-research`), `OQ #2` (1:1 cue + gọn `hub`/`lookup` + ẩn intro lặp), `OQ #3` (`<=140w` / sub-heading + `<=200c` sạch `<en>`) thống nhất across all 4 docs; bảo toàn tuyệt đối `am_adam`, `0.95x`, `vocab_v1`, pauses Track B, `VocabExtractor` strictly `b-NNNN`, `<=28.5m`, zero `/home/` paths & secrets. |

#### B. Phán Quyết Từng Phản Biện (`34/34`: `SKP-01..14`, `CG-01..09`, `UA-01..11`)

| ID | Phán quyết Arbiter | Căn cứ xác thực cross-doc (Post-`REV-01..05`) |
|---|---|---|
| `[SKP-01]` | **Accepted & Verified** | Khôi phục đầy đủ bảng 7 quy tắc đồng bộ Python (`markdown_ast.py`) ↔ VitePress DOM (`tts-block-ids.ts`) tại `technical_spec.md:161-171` (§3.2) kèm test cross-runtime `81/81` (`node --test` + `pytest`). |
| `[SKP-02]` | **Accepted & Verified** | LaTeXML/entities/`<sup>` chuyển sang Post-AST (`technical_spec.md:157`); tắt `tabs` (`:66, :155`); cấm bọc `<div>`/`</div>` lẻ & chuyển `<div class="tip custom-block">` thành prefix `"Mẹo hữu ích."` cho `<p>` đầu tiên (`:156-157, :171`). |
| `[SKP-03]` | **Accepted & Verified** | Safe currency shield (`$28 \times 28$`, `~\$20`, `$0 — $5`) & `1 1 1` filter (`technical_spec.md:154, 157`; `.vitepress/dist/` xác nhận `$4/1M` trong `<td>` không kích hoạt MathJax). `REV-01` đã nối `MathIR.trailing_prose` (`:143, :157`) vào `P7` (`:264`) + `RichVerificationGate` (`:273`) + `business_analysis.md:158`. |
| `[SKP-04]` | **Accepted & Verified** | Boxed checklist (`Rule A`), `╔═╦═╗` (`Rule B`), `CLI re.MULTILINE` (`Rule D`), và JSON collapse (`[UA-06]`). `REV-03` đã mở rộng `[UPPER_VAR]` trên prose `b-NNNN` (`b-0053` `playbook.md:264`, giữ `hash_source`, `technical_spec.md:157`), siết lowercase placeholder `\[[a-z]+[\s_-][a-z\s_-]{2,}\]` (loại `[main]`/`[info]`), và bao phủ `Yêu cầu viết lại` / lựa chọn hỗn hợp `L265-274` (`:229, :267`; `business_analysis.md:80, 144`). |
| `[SKP-05]` | **Accepted & Verified** | Đã loại `py-tree-sitter`/`tree-sitter-bash` (YAGNI); dùng `ast.parse()` + Pure-Python lexer; `CodeCliIR` hỗ trợ `carousel` & `# ❌`/`# ✅` (`technical_spec.md:142, 318`). |
| `[SKP-06]` | **Accepted & Verified** | 5 `winner_mode` (polarity `min`/`max`, `situational_tradeoff`, `synergy_matrix` + `**Chú thích**`, `hub_navigation`, `lookup_reference`) + `bs4` lưới 2D `rowspan`/`colspan` + `<math>` (`technical_spec.md:130-138`). |
| `[SKP-07]` | **Accepted & Verified** | `RichVerificationGate` kiểm chống mâu thuẫn số liệu `±5%` thay vì từ chối hợp lệ các tổng đếm/làm tròn/chênh lệch (`technical_spec.md:273`). |
| `[SKP-08]` | **Accepted & Verified** | Đã loại Node `mermaid@11.17.2` (DOMPurify crash 144/160); dùng Pure-Python `MermaidExtractor` 9 dialects (`comparison_analysis.md:46`, `technical_spec.md:140`). |
| `[SKP-09]` | **Accepted & Verified** | Hỗ trợ `par` không `and`, `Note over`, `&` fan-out, gom `>4` subgraph, loại `accTitle`/`accDescr` (YAGNI), và nâng cấp SDP `190L` lên đủ 5 nhóm chức năng (`technical_spec.md:140-141, 261`). |
| `[SKP-10]` | **Accepted & Verified** | Dùng `135/145 WPM + pauses + 0.75m Part-0` (`<=28.0m`/`<=28.5m`), post-stitch `<= 1,800,000 ms`, bỏ split `55` từ, sửa `--resume`, và cập nhật `test_pipeline.py:410` & `test_integration_live.py:165` (`technical_spec.md:322, 328`). |
| `[SKP-11]` | **Accepted & Verified** | Bỏ `MmsForcedAligner` trên tất cả rich cues (`words=[]`); giữ ID tuần tự `cue-0001..cue-XXXX` (`technical_spec.md:69, 102, 221`). |
| `[SKP-12]` | **Accepted & Verified** | `FILTER_REJECT` thêm `mjx-assistive-mml`/`math`; `<table>` đọc qualified `<thead>` (`[UA-10]`); phát brief notice trên `.tts-rich-block` phi bảng (`technical_spec.md:296-299`). |
| `[SKP-13]` | **Accepted & Verified** | Đã loại Rust `MathCATForPython`, `latex2mathml`, và Pure-Python ClearSpeak MathML engine; dùng regex ClearSpeak + LLM `P7` (`comparison_analysis.md:44`, `technical_spec.md:264`). |
| `[SKP-14]` | **Accepted & Verified** | Đã loại CUDA `google/deplot`, `IMAGE_CACHE_ENTRY`, và Tier 2 classification cache (`comparison_analysis.md:50`, `technical_spec.md:143, 263`). |
| `[CG-01]` | **Accepted & Verified** | Tắt `tasklists_plugin` & cấm tách `$$(?=\S)` pre-AST (`technical_spec.md:22-23, 66, 154-155, 166-167`); `trailing_prose` xử lý khép kín theo `REV-01` (`:264`). |
| `[CG-02]` | **Accepted & Verified** | Thêm `"openspec"` vào `cli.py` `EXCLUDE_DIRS` & `'openspec/**'` vào `.vitepress/config.mts` `srcExclude` (`technical_spec.md:65, 312`). |
| `[CG-03]` | **Accepted & Verified** | Khóa `model_tag`, `method=="llm"` read guard, `should_cache`, `APITimeoutError` trước `APIConnectionError` (`<=45s`, 3-trip), và `deterministic_rich_fallback(IR)` qua `sanitize_vieneu_tts_text()` + checks (`technical_spec.md:45-46, 67, 94, 198-215`; `business_analysis.md:168`). |
| `[CG-04]` | **Accepted & Verified** | `135/145 WPM + pauses + 0.75m Part-0` (`<=28.0m`/`<=28.5m`), post-stitch `<=1,800,000 ms`, `VocabExtractor` strictly `b-NNNN`. `REV-02` chốt rõ **article-atomic `audio-manifest.json` commit (`os.replace`) + Per-Part Staging Checkpoint** (`.cache/audio_pipeline/parts/<slug>/<content_hash>/part-<idx>.meta.json`) cho `--resume` kiểm `v2.3`/`include_vocab`/`sha256`/`part_plan_hash` (`technical_spec.md:69, 159, 312`; `business_analysis.md:115, 171`). |
| `[CG-05]` | **Accepted & Verified** | `_fused`/`_graphs` clear + `torch.cuda.synchronize()`, `<=3,500 MiB` VRAM, `<=200c` sạch `<en>`, và `REV-04` khôi phục ghi chú CPU `fp32` (`batch_size=1`, `~4–8 GB` RAM, `RTF ~0.5–1.5x`, chỉ `--article` lẻ) (`technical_spec.md:68, 313`). |
| `[CG-06]` | **Accepted & Verified** | `RSS <= 1.5 GiB/part`, temp `< 300 MB`, và `REV-04` khôi phục cơ chế giải phóng mảng (`raw_audio_rows.clear()`, `raw_audio_48k = np.empty(0, float32)`, `del chunks, full_wav` + `gc.collect()`) cùng runtime `--all ~25–45` phút (`technical_spec.md:69, 314`). |
| `[CG-07]` | **Accepted & Verified** | Khóa `MAX_IR_CHARS=3,500`, `batch<=4`, `max_workers<=2`, và ngân sách `~900–1,150` reqs / `~350K–520K` in / `~160K–240K` out tokens (`technical_spec.md:67`, `comparison_analysis.md:93`). |
| `[CG-08]` | **Accepted & Verified** | Đủ 4 lớp: `bs4` strip `<script>`/`on*`/`javascript:`, `<untrusted_document_data>` + directive gate, client cấm `v-html` + `/^[br]-\d{4}-[0-9a-f]{6}$/`, zero secrets/home path trong cache (`technical_spec.md:274`). |
| `[CG-09]` | **Accepted & Verified** | `try/except` từng block + linear regex (`:230`), `node --test` (`:70, :325, :329`), `.tts-rich-block` ngoài `<Suspense>` & pre-skip `r-NNNN` (`:156, :291`), `OQ #1` (`github-alerts`+list), và `REV-04` khôi phục bảng 11 nhóm module tự chứa (`technical_spec.md:308-322`). |
| `[UA-01]` | **Accepted & Verified** | Khôi phục đầy đủ templates `P1..P7` + `deterministic_rich_fallback` và khóa chính sách ngôn ngữ bài `en` (`technical_spec.md:234-268`). |
| `[UA-02]` | **Accepted & Verified** | Sampling `>5` dòng từ `computed_extrema` + `total_rows`, mở rộng viết tắt header, dịch sẵn `⭐🔥✅❌●◐○` trước `sanitizer` (`technical_spec.md:130-137`). |
| `[UA-03]` | **Accepted & Verified (OQ #2)** | Giữ 1:1 `blockId`, gọn `hub_navigation` 1–2 câu, bỏ `"Bảng gồm..."` ở `lookup_reference` `<=4` dòng (`REV-05` ghi rõ mẫu tổng quát `"{key}: {value}"` & `"Về ý nghĩa..."` chỉ là ví dụ minh họa tại `:244`), ẩn mở đầu lặp khi `preceding_heading` trùng (`technical_spec.md:240-245`). |
| `[UA-04]` | **Accepted & Verified** | `sequenceDiagram` giữ `alt`/`par`/`opt`/`loop` inline theo trình tự + Rewind Cue; pure decision flowchart duyệt theo nhánh với depth `<=2` (`technical_spec.md:249-252`). |
| `[UA-05]` | **Accepted & Verified** | Tách `ascii_directory_tree` vs `ascii_decision_tree` (cấm `"cây thư mục"`); `190L` SDP đủ 5 phần chức năng không đọc `m=`/`a=`/hex (`technical_spec.md:141, 259-261`). |
| `[UA-06]` | **Accepted & Verified** | Hỗ trợ `[UPPER_VAR]` + lowercase multi-word placeholders (`REV-03` siết `\[[a-z]+[\s_-][a-z\s_-]{2,}\]`), `[SEEN]`/`[INFERRED]`/`[UNKNOWN]`, thu gọn JSON/MD table 1 câu, signposts vào/ra, pause theo nhóm checklist (`technical_spec.md:265-268`). |
| `[UA-07]` | **Accepted & Verified** | Giữ `#` option/verify comments, cổng đọc từng chữ số ngoài `<en>`, cấm chuỗi `>=2` `"chấm"` trong `<en>` (`technical_spec.md:142, 255-257, 272`). |
| `[UA-08]` | **Accepted & Verified** | Phân vai & pause map đầy đủ 9 rich `CueType` (`male_host`/`female_narrator`, `750/650/300 ms`); `ImageIR` không lặp `Figure N:` (`technical_spec.md:263, 282-287`). |
| `[UA-09]` | **Accepted & Verified (OQ #3)** | Đếm `<=200c` sạch thẻ `<en>`, tách mệnh đề ngoài `<en>`, giữ `<=140w` 1 cue (tách `>140w` theo sub-heading), `TTSPlayer.vue` badges + `(subCueIndex+1)/subCueTotal`, click-to-seek `.tts-rich-block`, `block:'nearest'`, `outline` thay `padding-left` (`technical_spec.md:271, 292-295`). |
| `[UA-10]` | **Accepted & Verified** | `text-extractor.ts` tổng hợp qualified `<thead>` (`<=4` nhóm), strip `[ ]`/`::: tabs ==`/SRE, `REV-05` khẳng định thông báo 3–5 từ chỉ áp dụng lên `.tts-rich-block` phi bảng (`pre`/`mermaid`/`svg`/`img`, không áp dụng lên `<table>`) + badge live fallback ở `TTSPlayer.vue` (`technical_spec.md:296-299`; `business_analysis.md:130`). |
| `[UA-11]` | **Accepted & Verified** | Chuẩn hóa `Table[1]`/`Eq.[12]` vs xóa `[35]`, `P7` mở đầu 1 mệnh đề vai trò công thức (+ `trailing_prose` theo `REV-01`), tab pauses cho `index.md` (`technical_spec.md:157, 264`). |

#### C. Xác Thực Khép Kín `REV-01` .. `REV-05` (`Verified & Closed`)

| Mã REV | Trạng thái | Đối chiếu hoàn tất |
|---|---|---|
| **`REV-01`** | **Closed** | `MathIR.trailing_prose` được tách tại `technical_spec.md:143, 157`, nối tiếp sau công thức trong `P7` (`:264`) kèm Post-AST hygiene + ClearSpeak `$...$` theo ngôn ngữ bài (`vi`/`en`), kiểm completeness ở `RichVerificationGate` (`:273`) và `business_analysis.md:158`. |
| **`REV-02`** | **Closed** | Article-atomic `audio-manifest.json` (`os.replace`) + Per-Part Staging Checkpoint (`.cache/audio_pipeline/parts/<slug>/<content_hash>/part-<idx>.meta.json`) & `--resume` (`v2.3`/`include_vocab`/`sha256`/`part_plan_hash`/`<= 1_800_000 ms`) khóa tại `technical_spec.md:69, 159, 312, 328` & `business_analysis.md:115, 171`. |
| **`REV-03`** | **Closed** | Xử lý `b-0053` (`rea_practical_implementation_playbook.md:264`) tại Post-AST prose hygiene giữ nguyên `hash_source` (`technical_spec.md:157`), siết regex lowercase `\[[a-z]+[\s_-][a-z\s_-]{2,}\]` loại `[main]`/`[info]`, và bao phủ `Yêu cầu viết lại` / lựa chọn hỗn hợp `L265-274` (`:229, :267`; `business_analysis.md:80, 144`). |
| **`REV-04`** | **Closed** | `technical_spec.md` đã tự chứa hoàn toàn: bảng 7 lỗi parity §3.2 (`:161-171`), CPU `fp32` RAM/runtime (`:68`), cơ chế dọn RSS `<= 1.5 GiB` + runtime `--all ~25–45m` (`:69`), và bảng 11 nhóm module (`:308-322`). |
| **`REV-05`** | **Closed** | `"{key}: {value}"` xác lập là quy tắc tổng quát `lookup_reference <= 4` dòng (`technical_spec.md:244`); thông báo live-fallback 3–5 từ giới hạn rõ trên `.tts-rich-block` phi bảng (`pre`/`mermaid`/`svg`/`img`), giữ nguyên `<table>` cho qualified `<thead>` (`technical_spec.md:299`; `business_analysis.md:130`). |

> **Kết luận chính thức**: Hồ sơ nghiên cứu & thiết kế kiến trúc **`tts-rich-content-narration`** (`comparison_analysis.md`, `business_analysis.md`, `technical_spec.md`, `brainstorm_decision_log.md`) đạt **`APPROVED`** và sẵn sàng chuyển sang pha lập kế hoạch triển khai (`/wf_feature_plan` / `openspec` proposal & tasks).
