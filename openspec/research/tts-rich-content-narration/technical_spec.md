---
type: technical_spec
feature: tts-rich-content-narration
date: "2026-12-22"
target_repo: .
status: phase_6_revised_round3
---

# Đặc Tả Kỹ Thuật: Tiền Xử Lý, Phân Loại AST & Thuyết Minh Nội Dung Phức Tạp (`tts-rich-content-narration`)

> Đặc tả kỹ thuật hoàn chỉnh cho `research_docs` (`PIPELINE_VERSION = "v2.3"`, `schemaVersion = "2.1"` — Revised post-Skeptic `#13`, Constraint Guardian `#17`, & User Advocate `#21`). Sử dụng **100% Pure-Python + `mdit-py-plugins` (`dollarmath`, `container`) + `beautifulsoup4`** (`0.0 MiB` VRAM thêm), đồng bộ `1:1` DOM parity trên **`81/81` bài**, bảo toàn `PROMPT_VERSION = "v2.0"` & Track B, an toàn XSS/prompt-injection/VRAM/RSS, và tối ưu tải nhận thức cho tai người nghe. *(Không viết code hay sửa `.md` gốc trong pha research).*

---

## 1. Tổng Quan Kiến Trúc Hệ Thống (System Architecture)

### 1.1 Kiến Trúc End-to-End (Pure-Python `v2.3` ↔ VitePress DOM & Player)

```mermaid
graph TB
    subgraph Source["1. Scope 81 Bài & Pre-AST Parsing (1:1 Boundary Parity)"]
        MD["📄 81 Tệp .md<br/>(EXCLUDE_DIRS + 'openspec')"] --> PrePass["Pre-AST Guard<br/>Strip \\x00, Safe $currency shield<br/>(NO Python-only $$ split!)"]
        PrePass --> AST["MarkdownIt('gfm-like') + dollarmath + container<br/>(NO tasklists_plugin, NO tabs plugin)<br/>+ github-alerts & math_inline sync"]
    end

    subgraph ParityAndHygiene["2. Pre-Skip Dual-ID & Post-AST Hygiene"]
        AST --> ProseIDs["b-NNNN-&lt;fnv1a_hex6&gt;<br/>(h1–h4, p, callout, GFM table seed)"]
        AST --> RichIDs["r-NNNN-&lt;fnv1a_hex6&gt; [Gán TRƯỚC SKIP]<br/>(fence, code_block, balanced html_block,<br/>math_block, image_group, h5/h6, custom caption)"]
        ProseIDs --> PostClean["Post-AST Hygiene (trên raw_text_for_tts)<br/>LaTeXML, 1 1 1, html.unescape, sup, Table[1] vs [35],<br/>::: tabs -> 'Lộ trình tiếp theo:', $$&lt;tail&gt; split"]
    end

    subgraph GatingAndIR["3. Deterministic Classifier & Listener-First IR (<=3,500c)"]
        PostClean -->|"p / h1-h4 / callout (b-NNNN)"| BodyPP["BilingualPreprocessor<br/>PROMPT_VERSION='v2.0'<br/>.cache/audio_pipeline/llm/ (2,603 entries)"]
        PostClean -->|"GFM table_open"| Gate["Pure-Python 5-Way Classifier<br/>(BoxChecklist -> BoxTable -> ASCII Dir/Decision/SDP -> CLI -> Code -> Prompt)"]
        RichIDs --> Gate
        Gate -->|"SKIP_OR_COLLAPSE"| Drop["Bỏ khỏi luồng audio"]
        Gate -->|"Non-Skip"| IRExtract["bs4 XSS Sanitize + IR Extractors (try/except, <=3,500c)<br/>Translate ⭐🔥✅❌●◐○, Expand Headers, # Comments, Non-Echo ImageIR"]
    end

    subgraph NarrationAndVerify["4. Guarded Narration, Spoken Templates & Cache rich_v1"]
        Gate -->|"READ_VERBATIM_CLEAN"| CleanPrompt["Pure-Python Prompt/Checklist Cleaner + BilingualPreprocessor<br/>(Upper/lower placeholders, [SEEN], 1-sent JSON collapse, entry/exit signposts)"]
        IRExtract --> Narrator["RichBilingualNarrator (rich_v1, VI + &lt;en&gt;)<br/>&lt;untrusted_document_data&gt;, batch<=4, max_workers=2, 3-trip"]
        Narrator --> Verify["RichVerificationGate + sanitize_vieneu_tts_text()<br/>(Contradiction, Directive-leak, Anti-multi-dot, &lt;=200c stripped-&lt;en&gt;)"]
        CleanPrompt --> Verify
        Verify -->|"method=='llm'"| RichCache[(".cache/audio_pipeline/rich/<br/>model_tag + method=='llm' guard")]
        Verify -->|"Fail / --no-llm"| Fallback["deterministic_rich_fallback(IR) [Gist-first VI+&lt;en&gt;]<br/>-> sanitize_vieneu_tts_text() + <=200c clause split"]
    end

    subgraph SynthesisAndClient["5. Voice/Pause Map, 135/145 WPM Budget & Safe Player UX"]
        BodyPP -->|"Chỉ cấp b-NNNN prose sạch"| Vocab["Track B VocabExtractor (vocab_v1)"]
        RichCache --> Budget["Role/Pause Map (650/750/300ms) + 135/145 WPM + 0.75m Part-0<br/>Split <=28.0m -> Track B <=28.5m -> Post-stitch <=1,800,000ms"]
        Fallback --> Budget
        Vocab --> Budget
        Budget --> TTS["VieNeu GPU (<=3,500 MiB) -> unload (_fused/_graphs + cuda.sync)<br/>-> Kokoro CPU -> Stitch (RSS <=1.5 GiB) -> MMS_FA (Body only)"]
        TTS --> Assets["public/audio/... (schemaVersion='2.1', PIPELINE='v2.3')"]
        Assets --> VP["VitePress: tts-block-ids.ts (openspec/** excluded)<br/>.tts-rich-block[data-tts-block='r-NNNN'] ngoài &lt;Suspense&gt;"]
        VP --> Player["TTSPlayer.vue (rich badges, block:'nearest', outline, no v-html)<br/>+ text-extractor.ts (no mjx-assistive-mml, qualified thead)"]
    end
```

### 1.2 Ngăn Xếp Công Nghệ, Ngưỡng Tài Nguyên & Bất Biến

| Tầng | Công nghệ / Cấu hình | Giới hạn & Bất biến cứng |
|---|---|---|
| **Corpus Discovery & Exclude** | `cli.py:35` `EXCLUDE_DIRS` + `.vitepress/config.mts:13` `srcExclude` | Thêm **`"openspec"`** (`EXCLUDE_DIRS`) và **`'openspec/**'`** (`srcExclude`) → quét chính xác **`81`** bài `.md`. |
| **AST & HTML Parsing** | `markdown-it-py>=3.0.0`, `mdit-py-plugins>=0.4.0` (`dollarmath`, `container`), `beautifulsoup4>=4.12.0` | **Cấm bật `tasklists_plugin` và `tabs` plugin** (giữ `100%` parity với VitePress). `0.0 MiB` VRAM. |
| **LLM Proxy & Cost Budget** | `openai>=1.50.0` (`max_retries=0`, `timeout <= 45.0s`, `max_workers <= 2`, `batch_size <= 4`) | Bắt **`APITimeoutError` trước `APIConnectionError`**, trip `_circuit_open = True` sau **`3` lỗi liên tiếp**. `MAX_IR_CHARS = 3,500`. Toàn kho `--all`: `~900–1,150` requests (`~350K–520K` in / `~160K–240K` out), cache vĩnh viễn tại `.cache/audio_pipeline/rich/`. |
| **GPU & CPU Synthesis (`VieNeu`)** | `vieneu==3.8.7` (`CUDA`, `max_batch_size <= 8`, `max_chars=256`, `max_new_frames=300`) | **Đỉnh VRAM `<= 3,500 MiB`** trên GTX 1650 (`3.63 GiB` usable). `VieNeuSynthesizer.unload()` clear `_batch_engine._fused` & `_graphs`, `del _tts`, **`torch.cuda.synchronize()`** trước `free_cuda()`. Độ dài câu **bóc thẻ `<en>`/`</en>` `<= 200` ký tự**. CPU `fp32` fallback (`batch_size=1`, `0.0 MiB` VRAM, `~4–8 GB` host RAM, `RTF ~0.5–1.5x` — nhiều giờ nếu chạy toàn kho) **chỉ dùng cho `--article` đơn lẻ**, không dùng cho `--all`. |
| **Stitcher, Aligner, Checkpoint & Budget** | `audio_stitcher.py`, `ffmpeg` two-pass `loudnorm`, `torchaudio MMS_FA`, `cli.py` staging | **Python RSS `<= 1.5 GiB`/part**: giải phóng bằng `raw_audio_rows.clear()`, gán `raw_audio_48k = np.empty(0, dtype=np.float32)` cho rich cues (skip `MMS_FA`), `del chunks, full_wav` + `gc.collect()` sau `encode_wav_to_opus()`. Temp disk `< 300 MB`; post-stitch assert **`total_part_ms <= 1_800_000`**. Mục tiêu runtime `--all` (`81` bài): `~25–45` phút (~`11,500` utterances / ~`23,000` `ffmpeg loudnorm`). **Crash recovery đa-part (`cli.py:300-444`)**: `audio-manifest.json` chỉ commit **nguyên tử theo bài** (`os.replace`) sau khi đủ `Part 0..K-1`, kết hợp **Per-Part Staging Checkpoint** tại `.cache/audio_pipeline/parts/<slug>/<content_hash>/part-<idx>.meta.json` để `--resume` tái sử dụng thẳng `part-XX.{opus,seek.json,timestamps.json}` hợp lệ (`sha256`, `v2.3`, `include_vocab`, `part_plan_hash`, `<= 1_800_000 ms`) mà không tổng hợp lại GPU. `MMS_FA` chỉ chạy trên `body`/`heading`/`callout`/`toc` (rich cues `words=[]`). |
| **JS Test Runner & Client** | `Node v26.14.0` (`node --test`), `.vitepress/plugins/tts-block-ids.ts`, `TTSPlayer.vue`, `text-extractor.ts` | Dùng **`node --test`** sẵn có (không thêm `vitest`). Giữ `schemaVersion === '2.1'`. |

---

## 2. Lược Đồ Dữ Liệu & Mở Rộng Schema `v2.1` (Data Schema / ERD)

### 2.1 Entity-Relationship Diagram

```mermaid
erDiagram
    ARTICLE_BLOCK {
        string block_id PK "b-NNNN-<hex6> | r-NNNN-<hex6> (pre-skip)"
        string block_type "h1..h6 | p | callout | table | fence | code_block | html_block | math_block | image_group"
        string speaker "male_host | female_narrator | en_coach"
        string hash_source "Unmodified AST seed matching VitePress DOM"
        string raw_text "Post-AST cleaned text"
        json raw_payload "Unmodified source payload (bs4 XSS sanitized)"
        string gating_action "SKIP_OR_COLLAPSE | READ_VERBATIM_CLEAN | VERBALIZE_STRUCTURED | SUMMARIZE_GIST | CONTEXTUAL_NARRATE"
        string element_subtype "incl. ascii_directory_tree vs ascii_decision_tree"
        int estimated_words "Post-sanitize words excluding <en> tags (135 rich / 145 body)"
    }

    RICH_CACHE_ENTRY {
        string cache_key PK "sha256(rich_v1|subtype|gating|glossary|model_tag|payload|heading_ctx)"
        string model_tag "cfg.model if use_llm else 'rich_fallback'"
        json ir_snapshot "Truncated <=3500c, icons translated, sanitized"
        json sub_cues "Stripped-<en> <=200c/sentence; <=140w per cue (or sub-heading split)"
        string method "llm | rich_fallback"
        json verification_report "contradiction_free, directive_free, anti_multidot_ok, glyph_free, en_valid"
    }

    TIMESTAMP_CUE {
        string cueId PK "cue-0001..cue-XXXX"
        string blockId FK "Validated /^[br]-\\d{4}-[0-9a-f]{6}$/ | null"
        string type "CueType (Schema v2.1 compatible)"
        string speaker "male_host | female_narrator | en_coach"
        string voiceName
        int startMs
        int endMs
        string textPreview
        json richMeta "Optional {elementSubtype, gatingAction, subCueIndex, subCueTotal}"
        json words "Empty [] for rich/intro/vocab"
        json vocab
    }

    AUDIO_MANIFEST_V21 {
        string schemaVersion "Fixed '2.1'"
        string preprocessingVersion "'v2.3'"
        int totalDurationMs
        int partCount
    }

    ARTICLE_BLOCK ||--o| RICH_CACHE_ENTRY : "cached via"
    ARTICLE_BLOCK ||--o{ TIMESTAMP_CUE : "1 (or K sub-heading) cues"
    AUDIO_MANIFEST_V21 ||--|{ TIMESTAMP_CUE : "indexes"
```

### 2.2 Chi Tiết `TableIR`, `DiagramIR`, `CodeCliIR`, `AsciiIR`, `ImageIR`, `MathIR` (`MAX_IR_CHARS = 3,500`)

1. **`TableIR`**:
   - **Icon Pre-Translation (chạy TRƯỚC `sanitizer` để không mất dữ liệu)**:
     - `⭐` × $k$ (`1..5`) → `"{k} trên 5 sao"` (nếu ở cột/dòng `Phức tạp` thì ghi `"độ phức tạp mức {k} trên 5 sao"`).
     - `🔥` × $k$ (`1..3`) → `"tần suất mức {k} trên 3"` (`🔥🔥🔥` → `"tần suất cao mức 3 trên 3"`, `🔥` → `"tần suất thấp mức 1 trên 3"`).
     - `✅` / `🟢` → `"hỗ trợ"` / `"khuyến nghị"`; `❌` / `🔴` → `"không hỗ trợ"` / `"tránh dùng"`; `🟡` / `⚠️` → `"trung bình"` / `"lưu ý"`.
     - `●` / `◐` / `○` → `"kết hợp kinh điển"` / `"thường gặp"` / `"ít kết hợp"` (khớp `**Chú thích**` liền kề).
   - **Header Expansion**: Tự động giải viết tắt cột từ nhãn hàng tương ứng trong ma trận (`Sing.` → `Singleton`, `FM` → `Factory Method`, `AF` → `Abstract Factory`, `Build` → `Builder`, `Proto` → `Prototype`...).
   - **Extrema-Based Sampling (`> 5` rows)**: Không cắt mù quáng 5 dòng đầu + dòng cuối! Chọn tối đa 5 dòng từ tập **`computed_extrema` + đại diện từng phân tầng** (winner, runner-up, median, baseline yếu nhất) và luôn lưu **`total_rows`** để báo đúng quy mô thực tế.
   - **5 `winner_mode`**: `numeric_winner` (kèm polarity `min` cho Cost/Latency/RAM/WER/Loss/Overhead vs `max` cho Accuracy/F1/AUROC/Score/TPS/QPS), `situational_tradeoff`, `synergy_matrix`, `hub_navigation`, `lookup_reference`.
   - Thêm `preceding_heading: str | None` để bỏ mở đầu lặp khi vừa đọc heading trùng nghĩa.
2. **`DiagramIR` & `AsciiIR`**:
   - `MermaidExtractor` (9 dialects): giữ `note_dividers` (`Note over`), `par` (kể cả không `and`), `alt`/`else`/`opt`/`loop` gắn theo **vị trí bước tuần tự thực tế**, mở rộng `&` fan-out, gom `> 4` subgraph thành $\le 4$ cụm tầng (`preceding_heading` truyền vào để bỏ mở đầu thừa sau `### Class Diagram`).
   - `AsciiIR`: tách rạch ròi **`ascii_directory_tree`** (chứa `/` hoặc đuôi tệp `.py`/`.ts`/`.md`/`.json`) vs **`ascii_decision_tree`** (`├──` kèm `?`/`→`/tên khái niệm); `ascii_protocol_anatomy` (`190L` SDP) chia đủ **5 nhóm chức năng** (`Session`, `Audio`, `Video`, `Data Channel`, và `ICE Candidates` ở `L234-240`).
3. **`CodeCliIR`**: Trích `language`, `symbols`, `commands_and_flags`, `comments_highlights` (bao gồm cả **`# === OPTION ... ===`, `# === Verify ... ===`, và `# ❌`/`# ✅`**), `slides` (`carousel`), `preceding_heading`.
4. **`ImageIR` & `MathIR`**: `ImageIR` đánh dấu `caption_immediately_follows: bool`; `MathIR` lưu riêng `raw_latex` (phần biểu thức `$$...$$`), `host_language` (`"vi"` vs `"en"`), `conceptual_context`, `semantic_role`, và `trailing_prose` (hậu tố văn bản bám sau `$$` đóng trong cùng `math_block r-NNNN`, vd. `Figure 8:`, `where $\alpha...`, `TABLE II/V:`, đã qua Post-AST hygiene).

---

## 3. Luồng Dữ Liệu Tiền Xử Lý & Bảo Toàn Parity `81/81` (Data Flow)

### 3.1 Quy Tắc Biến Đổi Từng Bước

| Bước | Xử lý kỹ thuật | Guardrail |
|---|---|---|
| **1. Scope & Raw Read** | `EXCLUDE_DIRS` thêm `"openspec"` → thu `81` bài. Tính `contentHash` trên raw bytes, khử `\x00` trong RAM, tách YAML frontmatter. | Không sửa `.md` gốc. |
| **2. Safe Pre-AST Currency Shield** | Bọc tạm tiền tệ (`$25-60`, `~\$20`, `$0 — $5`, `$4/1M ... $0.05`) chỉ khi **không** chứa toán tử toán học trước `$` đóng cùng dòng (`$28 \times 28$` an toàn). **Không** tách `$$(?=\S)` ở đây. | Giữ nguyên ranh giới `math_block` của `markdown-it-mathjax3`. |
| **3. Unified AST & Parity** | `MarkdownIt("gfm-like")` + `dollarmath_plugin` + `container_plugin` (**NO `tasklists_plugin`, NO `tabs`**) + đồng bộ `github-alerts`+list & `math_inline`. | Khớp `81/81` bài với `vitepress.createMarkdownRenderer`. |
| **4. Pre-Skip Dual-ID (`b-NNNN` + `r-NNNN`)** | `b-NNNN`: `h1–h4`, `p`, `callout`, GFM `table_open` (table giữ `hash_source` cũ). `r-NNNN` (gán **TRƯỚC `SKIP_OR_COLLAPSE`**): `fence`, `code_block`, balanced `html_block` (bỏ thẻ `<div>`/`</div>` lẻ), `math_block`, `image_group`, `h5`/`h6`, custom `.custom-block-title`. | 18/19 pre-bake giữ nguyên; `vietnamese-tts-research` sửa `github-alerts` & rebuild `v2.3`. |
| **5. Post-AST Hygiene (trên `raw_text_for_tts`)** | (1) Tách `$$<tail>` **bên trong** `math_block r-NNNN` thành `MathIR.raw_latex` + `MathIR.trailing_prose`, đồng thời chạy chuỗi vệ sinh bên dưới lên chính `trailing_prose` đó;<br>(2) Khử LaTeXML SRE & `^\s*(\d{1,2})\s+\1\s+\1\b`;<br>(3) `html.unescape()` & `10<sup>6</sup>` → `"10 mũ 6"`;<br>(4) **Chuẩn hóa `[n]`**: giữ & thêm cách sau `Table`/`Figure`/`Fig.`/`Eq.`/`Theorem`/`Lemma`/`Section`/`Algorithm` (`Figure[2]` → `"Figure 2"`), xóa trích dẫn đứng độc lập (`[35]`, `[9, 12]`);<br>(5) **`::: tabs` (`index.md:127-163`)**: đổi `== <Tab Title>` → `". Lộ trình tiếp theo: <Tab Title>. "`, bỏ `::: tabs`/`:::`;<br>(6) Chuyển `<div class="tip custom-block">` lẻ thành prefix `"Mẹo hữu ích."` cho `<p>` đầu tiên bên trong;<br>(7) Trên **prose `b-NNNN`** (chỉ sửa `raw_text_for_tts`, **giữ nguyên `hash_source`** để bảo toàn parity như `b-0053-065907` ở `rea_practical_implementation_playbook.md:264`), mở rộng `[UPPER_VAR]` (`[DÁN_MÃ_PSEUDOCODE_HOẶC_VBA_VÀO_ĐÂY]` → `"mục điền dán mã pseudocode hoặc V B A vào đây"`). | Không chạm `hash_source`; bảo toàn 100% `2,603` cache `v2.0` & parity `b-0053`. |
| **6. Gating, XSS Sanitize & IR** | `b-NNNN` prose → `v2.0` cache & cấp riêng cho `VocabExtractor`. `table` + `r-NNNN` → `Pure-Python Classifier` → `bs4` XSS clean + `IR Extractors` (`try/except`, `<= 3,500` chars). | `VocabExtractor` không nhận `r-NNNN`. |
| **7. Narration, Voice/Pause, Checkpoint & `135/145 WPM`** | Chính sách ngôn ngữ nhất quán (Mục 5.2); `READ_VERBATIM_CLEAN` qua Pure-Python cleaner; rich khác qua `RichNarrator` (`rich_v1`) + `RichVerificationGate` + `sanitize_vieneu_tts_text()`; gán vai/pause; đếm từ sạch thẻ `<en>` ở `135/145 WPM + pauses + 0.75m Part-0` → `<=28.0m`/`<=28.5m` → post-stitch `<=1,800,000 ms`; ghi staging checkpoint từng part trước khi atomic commit `audio-manifest.json`. | `VieNeu` `<=3,500 MiB`; RSS `<=1.5 GiB`; rich `words=[]`; `--resume` bỏ qua part đạt chuẩn. |

### 3.2 Bảng Khắc Phục Toàn Bộ `15/81` Lỗi Parity Python (`markdown_ast.py`) ↔ VitePress DOM (`tts-block-ids.ts`)

| # | Lỗi / Sai lệch đã xác định | Quy tắc đồng bộ Python (`markdown-it-py`) | Quy tắc đồng bộ VitePress DOM (`tts-block-ids.ts`) | Kết quả kiểm định |
|---|---|---|---|---|
| **1** | `github-alerts` (`> [!NOTE]`/`[!TIP]`/`[!WARNING]`/`[!IMPORTANT]`/`[!CAUTION]`) & danh sách bên trong | Bật `github-alerts` plugin (`alert_open` → `callout`), tách từng list item bên trong container giống hành vi alert block. | Khớp trực tiếp phần tử `.github-alert` và các `<p>`/`<li>` bên trong container (`vietnamese-tts-research` chạy lại `v2.3`). | Khớp 100%; sửa bài `vietnamese-tts-research`. |
| **2** | `tasklists_plugin` & `::: tabs` | **TẮT** `tasklists_plugin` và **TẮT** `tabs` plugin trong `markdown-it-py` (không dùng `tasklists`/`tabs` ngoài VitePress config). | VitePress không bật `markdown-it-task-lists`; `::: tabs` sinh `<p>`/`<table>` thường nên khớp 1:1 `b-NNNN`, dấu `==` làm sạch ở Post-AST. | Loại toàn bộ nhiễu `tasklists` & tab block ID. |
| **3** | `math_block` (`$$`) & pre-AST `$$(?=\S)` | Dùng `dollarmath_plugin` khớp chuẩn **line-boundary `$$`** của `markdown-it-mathjax3`; **cấm** tách `$$(?=\S)` trước khi parse AST; tách `$$<tail>` sang `MathIR.trailing_prose` ở Post-AST. | Bọc `<mjx-container display="true">` trong `.tts-rich-block[data-tts-block="r-..."]`; text đuôi dính trên cùng block thuộc `r-NNNN`. | Khớp `r-NNNN` ở `papers/04, 05, 07`. |
| **4** | `.custom-block-title` (`::: info`/`tip`/`warning`) | Không phát sinh `b-NNNN` riêng cho dòng title container; gán `r-NNNN` (hoặc `SKIP` title trùng container) theo quy tắc container. | Khớp lớp `.custom-block-title` bên trong `.custom-block` bằng `r-NNNN` thay vì coi là `b-NNNN` đoạn văn. | Xử lý triệt để lệch ID trên `12` bài dùng container. |
| **5** | `math_inline` chứa dấu `_` (`$w_1, w_2$`) & tiền tệ | Đồng bộ parser `dollarmath` với `markdown-it-mathjax3` (nhận `_` trong `$...$` inline không biến thành `<em>`); bọc cặp `$` an toàn với Safe Currency Shield (`$0 — $5`, `~\$20`). | Giữ nguyên token toán nội tuyến của `markdown-it-mathjax3` trước khi render `<mjx-container>` inline trong đoạn `b-NNNN`. | Khớp nội dung & `hash_source` prose chứa biến toán. |
| **6** | Thực thể `&amp;` & inline `<text>` (`html_inline`) | Giữ nguyên dạng thô trước Post-AST cho `hash_source` (chỉ `html.unescape()` ở Post-AST trên `raw_text_for_tts`); không để `<text>` inline ngắt sai token thành đoạn mới. | Hash `textContent` chuẩn theo DOM token của VitePress; các node `<text>` inline nằm cùng đoạn cha `b-NNNN`. | Khắc phục `3` bài lệch hash/count trước đây. |
| **7** | `linkify` & thẻ `<div>`/`</div>` HTML lẻ | Đặt **`linkify: False`** khớp cấu hình `.vitepress/config.mts` hiện tại; **bỏ qua** thẻ `<div>`/`</div>` mở/đóng lẻ không cặp khi gán `r-NNNN` (và chuyển `<div class="tip custom-block">` lẻ thành prefix `"Mẹo hữu ích."` ở Post-AST). | URL trần không bị tách bất đối xứng; `<div>`/`</div>` HTML mồ côi không tạo `.tts-rich-block` giả lệch chỉ số `r-NNNN`. | Đạt kiểm định cross-runtime **`81/81` bài**. |

---

## 4. Sequence Diagram: Gating, Security, Voice Contrast & Budget

```mermaid
sequenceDiagram
    actor CLI as Pipeline CLI (v2.3)
    participant AST as markdown_ast.py + Post-AST Hygiene
    participant Gate as Pure-Python Classifier + IR (try/except)
    participant Cache as RichCache (.cache/audio_pipeline/rich/)
    participant LLM as Guarded LLM Proxy (<=45s, 3-trip)
    participant Verifier as RichVerificationGate + Sanitizer
    participant Audio as VieNeu GPU -> Kokoro -> Stitch -> MMS_FA

    CLI->>AST: parse_markdown_file(md_path) [81 files, pre-skip r-NNNN, [n]/tabs hygiene]
    AST-->>CLI: blocks (b-NNNN + r-NNNN)
    CLI->>CLI: Feed strictly clean b-NNNN prose -> VocabExtractor

    loop Mỗi rich block (table + r-NNNN)
        CLI->>Gate: classify_deterministic() -> bs4 XSS clean + IR (<=3,500c, icons mapped)
        alt SKIP_OR_COLLAPSE
            Gate-->>CLI: Skip
        else READ_VERBATIM_CLEAN
            CLI->>Verifier: Pure-Py placeholder/JSON/signpost cleaner + BilingualPreprocessor + clause <=200c
        else VERBALIZE_STRUCTURED / SUMMARIZE_GIST / CONTEXTUAL_NARRATE
            CLI->>Cache: Lookup sha256(rich_v1|subtype|ir|model_tag|heading_ctx)
            alt Cache HIT and (not use_llm or cached.method == "llm")
                Cache-->>CLI: verified tts_text
            else Cache MISS or stale fallback under use_llm
                alt use_llm and not circuit_open
                    CLI->>LLM: <untrusted_document_data> IR + P1..P7 (batch<=4, max_workers=2)
                    LLM-->>CLI: JSON tts_text (VI + <en>)
                    CLI->>Verifier: Contradiction + directive-leak + anti-multidot + <=200c stripped-<en> + sanitize
                    alt PASS
                        Verifier->>Cache: Write (method="llm")
                    else FAIL -> 1 strict retry -> fallback
                        CLI->>Gate: deterministic_rich_fallback(IR) -> sanitize + checks (NO LLM cache write)
                    end
                else --no-llm / circuit_open
                    CLI->>Gate: deterministic_rich_fallback(IR) -> sanitize + checks
                end
            end
        end
    end

    CLI->>CLI: Assign speaker (male_host/female_narrator) + pause (650/750/300ms)
    CLI->>CLI: Budget stripped-<en> words @ 135/145 WPM + pauses + 0.75m Part-0 -> <=28.0m / <=28.5m
    CLI->>Audio: VieNeu (<=3,500 MiB) -> unload(_fused/_graphs + cuda.sync) -> Kokoro -> Stitch (RSS <=1.5 GiB, <=1,800,000ms)
    Audio->>Audio: MMS_FA GPU (Body/Heading/Callout/TOC ONLY; Rich words=[])
```

---

## 5. Bộ Phân Loại, Chính Sách Ngôn Ngữ, Hợp Đồng Lời Thoại & Kiểm Chứng

### 5.1 Bộ Phân Loại Pure-Python (`Rule A..G`) & `try/except` Isolation
- Áp dụng đúng thứ tự ưu tiên `Rule A..G` đã chốt (`SKIP` [r-NNNN trước skip] → Explicit tags → Boxed Checklist `□` → Boxed Table `[╦╬╩┬┼┴]` → ASCII [`chart_ascii`, `ascii_sequence`, `ascii_protocol_anatomy`, `ascii_directory_tree` vs `ascii_decision_tree`, `ascii_verdict_box`/`ascii_box_arch`] → CLI `re.MULTILINE` → Code `ast.parse`/lexer → Narrative Prompt cả uppercase `\[[A-ZÀ-Ỹ_0-9]{3,}\]`, lowercase có khoảng trắng/gạch nối **`\[[a-z]+[\s_-][a-z\s_-]{2,}\]`** [tránh khớp nhầm tag đơn như `[main]`/`[info]`], lẫn dấu hiệu prompt thực dụng & lựa chọn ngoặc vuông hỗn hợp như `Yêu cầu viết lại` / `\[[A-Za-zÀ-Ỹà-ỹ][^\]]*[\s/_-][^\]]{2,}\]` bao phủ `rea_practical_implementation_playbook.md:265-274` → Default).
- Mọi extractor chạy trong `try/except` từng block & regex tuyến tính an toàn ReDoS.

### 5.2 Chính Sách Ngôn Ngữ & Hợp Đồng Lời Thoại Cụ Thể (`P1..P7` + `deterministic_rich_fallback`)

- **Chính sách ngôn ngữ thống nhất cho bài `languageMix == "en"` (`papers/02..08`)**:
  - Mọi lời thoại thuyết minh khối độc lập (`P1..P7`: bảng, biểu đồ, sơ đồ, code, CLI, ảnh, display `$$...$$`) **luôn nói bằng tiếng Việt giải thích kết hợp thẻ `<en>...</en>`**, khớp 100% với giọng giới thiệu `intro_dialogue` và phần giải thích `vocab_glossary` dành cho người học Việt Nam.
  - Ngoại lệ duy nhất là **inline `$...$` nằm bên trong câu tiếng Anh gốc**: phát bằng ClearSpeak tiếng Anh bọc trong `<en>...</en>` (vd. `"<en>twenty eight by twenty eight</en>"`, `"<en>x sub u</en>"`) để không ngắt ngang câu tiếng Anh của `Mai Anh`.

- **Mẫu Lời Thoại Chuẩn (`P1..P7` & Offline `deterministic_rich_fallback(IR)`)**:
  1. **`P1: Table Narrator` + Fallback**:
     - *`numeric_winner`*: `"Bảng đánh giá {total_rows} phương pháp theo {criteria}. {winner} dẫn đầu ở {metric} với {val}, vượt {runner_up} đạt {val2}."` *(Bỏ câu mở đầu `"Bảng..."` nếu `preceding_heading` trùng nghĩa).*
     - *`situational_tradeoff`*: `"Bảng so sánh {criteria}. {optA} phù hợp khi {caseA}, trong khi {optB} vượt trội cho {caseB}."`
     - *`synergy_matrix` (`24` cột)*: `"Ma trận tương thích giữa các <en>design pattern</en> trên tổng cộng {total_rows} hàng tiêu biểu. Nhóm kết hợp kinh điển nổi bật nhất gồm {top_pairs}..."`
     - *`hub_navigation` (`46` bảng)*: `"Chuyên mục tổng hợp {total_rows} tài liệu trọng tâm xoay quanh {top_topics}."` *(Không đọc tên cột hay thời gian đọc).*
     - *`lookup_reference` (`<= 4` dòng, 2 cột)*: Đọc tự nhiên liên tiếp từng cặp **`"{key}: {value}"`** theo ngữ cảnh bảng không nói *"Bảng gồm..."* (ví dụ minh họa cho bảng thuộc tính mẫu thiết kế: *"Về ý nghĩa, {v1}. Độ phức tạp ở mức {v2}, tần suất sử dụng {v3}, phạm vi {v4}."*).
     - *`Fallback (P1)`*: Dùng `headers`, `total_rows`, `computed_extrema` & legend để tạo câu gist hoàn chỉnh (cấm `"Bảng gồm N dòng về C1, C2..."` cũ).
  2. **`P2: Chart Narrator` + Fallback (`L1 → L3 → L2`)**:
     - `"Biểu đồ {chart_type} đối chiếu {x_axis} và {y_axis}. Xu hướng chung cho thấy {macro_trend}. Nổi bật nhất là {highest_name} đạt {highest_val}, vùng tối ưu thuộc về {sweet_spot}."`
     - *`Fallback (P2)`*: Nêu loại biểu đồ, trục đo, và đỉnh/đáy trích từ `ChartIR.extrema`.
  3. **`P3: Sequence & Branching Narrator` + Fallback (Inline Chronological)**:
     - *`sequenceDiagram`*: `"Lược đồ tuần tự gồm {participants_ltr}. Bước một, {sender} gửi {msg} tới {receiver}. Song song với đó, hệ thống đồng thời {par_actions}. Tại bước {step_k}, luồng rẽ hai nhánh: nhánh một nếu {cond1} thì {out1}; quay lại bước {step_k}, ở nhánh hai nếu {cond2} thì {out2}."`
     - *Pure Decision Flowchart / Tree (`<= 2` tầng lồng)*: `"Lưu đồ lựa chọn gồm {n_branches} hướng chính: nếu {cond1} thì chọn {target1}; nếu {cond2} thì đi tiếp tới kiểm tra {sub_cond} để chọn {target2}."`
     - *`Fallback (P3)`*: Liệt kê bên tham gia, số bước chính và từng điều kiện nhánh trích từ `DiagramIR`.
  4. **`P4: General Diagram, Code & CLI Narrator` + Fallback**:
     - *General Diagram*: `"{title_or_layer_intro} gồm {n_groups} cụm chính: {group_names}. Dữ liệu luân chuyển từ {src} qua {mid} tới {dst}."`
     - *Code (`2–4` câu)*: `"Đoạn mã <en>{lang}</en> minh họa {role_in_section}, nhận đầu vào {inputs} để {core_logic} và trả về {outputs}. Lưu ý trong mã nguồn cảnh báo tránh {anti_pattern_comment}."` (với `carousel`: đối chiếu Slide 1 vs Slide 2).
     - *CLI (`2–3` câu)*: `"Lệnh <en>{tool}</en> giúp {intent}, mở cổng {digit_by_digit_ports_outside_en} và kích hoạt {key_flags_meaning} để {effect}."` *(Cổng `7474` đọc `"bảy bốn bảy bốn"`, không đọc `"bảy nghìn..."`; không đọc multi-dot `"chấm"` trong `<en>`).*
     - *`Fallback (P4)`*: Gọi tên ngôn ngữ/công cụ, các hàm/lớp/lệnh chính trích từ `CodeCliIR.symbols` & `commands_and_flags` và comment `#` quan trọng.
  5. **`P5 / P6: ASCII Trees, Boxes & 5-Level SDP Anatomy` + Fallback**:
     - *`ascii_directory_tree`*: `"Cấu trúc thư mục gốc {root} gồm {n} nhánh chính: thư mục {dir1} chứa {files1}; thư mục {dir2} quản lý {files2}."`
     - *`ascii_decision_tree`*: `"Sơ đồ phân nhánh lựa chọn theo {n} tình huống: nếu cần {cond1} thì dùng {res1}; nếu {cond2} thì chuyển sang {res2}."` *(Cấm tuyệt đối từ `"cây thư mục"`).*
     - *`190L` SDP Anatomy (`5` phần)*: `"Cấu trúc gói tin <en>S D P</en> chia thành năm phần: phần phiên kết nối chứa thông tin định danh và chứng chỉ <en>D T L S</en>; phần âm thanh dùng bộ mã hóa <en>Opus</en>; phần hình ảnh hỗ trợ ba lớp phân giải đồng thời cùng cơ chế phản hồi tắc nghẽn; kênh dữ liệu dùng giao thức <en>S C T P</en>; và phần ứng viên <en>I C E</en> liệt kê địa chỉ mạng kết nối."` *(Tách ở biên phần nếu `> 140` từ).*
  6. **`P7: Image Anchor & Math Narrator` + Fallback**:
     - *`ImageIR`*: Khi `caption_immediately_follows == True`, phát duy nhất neo không lặp số: `"Hình minh họa kèm chú thích ngay sau đây."` (hoặc `"Cụm bốn đồ thị kèm chú thích ngay sau đây."`). Khi không có caption dưới, đọc câu tham chiếu gần nhất.
     - *Display `$$...$$` & `trailing_prose`*: Mở đầu bằng **1 mệnh đề vai trò ngữ nghĩa** rồi mới đọc ClearSpeak: `"Công thức tính {semantic_role}: {clearspeak_vi}."` *(Fallback regex dịch `\frac`, `\sum`, `\mathbf`, chữ Hy Lạp, chỉ số dưới/trên sang tiếng Việt sạch)*. Nếu `MathIR.trailing_prose` khác rỗng (vd. `Figure 8: ... $A$ ...` ở `papers/04:274`, `where $\alpha...` ở `papers/04:786`, `TABLE II:` ở `papers/05:160`, `TABLE V:` ở `papers/07:829`), **bắt buộc nối tiếp ngay sau câu công thức** sau khi qua Post-AST hygiene (`[n]`, LaTeXML, entities) và ClearSpeak nội tuyến `$...$` đúng chính sách ngôn ngữ bài (`host_language == "en"` dùng ClearSpeak tiếng Anh bọc `<en>...</en>`; bài `"vi"` dùng ClearSpeak tiếng Việt) → đưa qua `BilingualPreprocessor`/`sanitize_vieneu_tts_text()`, tuyệt đối không cắt bỏ.
  7. **`READ_VERBATIM_CLEAN` (Pure-Python Prompt/Checklist Cleaner)**:
     - Mở đầu: `"Sau đây là nội dung <en>prompt</en> mẫu:"` (hoặc `"Danh sách kiểm tra gồm các mục sau:"`) ... Kết thúc: `"Hết phần <en>prompt</en> mẫu."` (hoặc `"Hết danh sách kiểm tra."`).
     - Chuẩn hóa `[UPPER_VAR]` (`[ĐƯỜNG_DẪN_TARGET]` → `"mục điền đường dẫn <en>target</en>"`), lowercase multi-word placeholder **`\[[a-z]+[\s_-][a-z\s_-]{2,}\]`** (`[feature name]` → `"mục điền <en>feature name</en>"`, bỏ qua `[main]`/`[info]`), và lựa chọn hỗn hợp `[TypeScript / Java Spring Boot]` → `"lựa chọn <en>TypeScript</en> hoặc <en>Java Spring Boot</en>"`; giữ `[SEEN]`/`[INFERRED]`/`[UNKNOWN]` thành `"nhãn <en>Seen</en>"`, `"nhãn <en>Inferred</en>"`, `"nhãn <en>Unknown</en>"`.
     - Thu gọn JSON `{...}` / bảng Markdown nhúng thành 1 câu liệt kê tên trường chính; chèn dấu `.` + ngắt nghỉ tại tiêu đề nhóm viết hoa (`ENCAPSULATION.`, `ABSTRACTION.`, ...).

### 5.3 `RichVerificationGate` & Kiểm Soát Bảo Mật
- **Câu sạch thẻ `<= 200` chars**: Tính `len(re.sub(r"</?en>", "", sent)) <= 200`. Nếu vượt, tách tại dấu `,`/`;`/từ nối **bên ngoài `<en>...</en>`** thành các câu ngắn (không bao giờ chèn dấu `.` cắt ngang bên trong `<en>`).
- **Anti-Multi-Dot Guard**: Từ chối nếu `rich_summary` chứa `>= 2` cụm `"chấm"` trong 1 thẻ `<en>` (bắt buộc diễn giải khái niệm thay vì đọc chuỗi property kiểu `spring chấm json chấm trusted chấm packages`).
- **Contradiction, Completeness & Directive-Leak Guard**: Giữ nguyên kiểm tra không mâu thuẫn số liệu (`±5%`), bắt buộc không làm rụng `MathIR.trailing_prose` nếu có, bỏ `0.45x`, chặn `As an AI`/`Ignore previous`/raw glyphs/URL.
- **4 Kiểm soát Security**: `bs4` strip `<script>`/`<style>`/`on*`/`javascript:`; `<untrusted_document_data>` XML framing + Pure-Python `READ_VERBATIM_CLEAN`; client cấm `v-html` & validate regex `/^[br]-\d{4}-[0-9a-f]{6}$/`; cache cấm lưu `api_key`/`base_url`/user home path.

---

## 6. Vai Giọng, Nhịp Nghỉ, DOM Parity & Player UX (`TTSPlayer.vue` & `text-extractor.ts`)

### 6.1 Bản Đồ Giọng Đọc & Khoảng Nghỉ (`audio_stitcher.py` & `cli.py`)

| `CueType` | `speaker` (`voice_name`) | `pause_ms` trước/sau | Hành vi `TTSPlayer.vue` & `skipForward` |
|---|---|---|---|
| `table`, `image` | `female_narrator` ("Mai Anh") | **`750 ms`** vào/ra | Badge `📋 Bảng biểu` / `🖼️ Hình ảnh`; giữ 1 cue nếu `<= 140w`. |
| `script_narrative` | `female_narrator` ("Mai Anh") | **`750 ms`** vào/ra | Badge `📜 Kịch bản / Prompt`; nếu `> 140w` tách tại sub-heading. |
| `diagram`, `chart`, `ascii_diagram` | `male_host` ("Anh Khôi") | **`750 ms`** vào/ra | Badge `🔀 Sơ đồ` / `📊 Biểu đồ` / `📐 Cấu trúc ASCII`; tách sub-cue `300 ms` nếu `> 140w`. |
| `code_summary`, `script_cli`, `math` | `male_host` ("Anh Khôi") | **`650 ms`** (đổi giọng từ `female_narrator`) | Badge `💻 Tóm tắt Code` / `🖥️ Giải thích CLI` / `📐 Công thức`. |

### 6.2 `tts-block-ids.ts`, `TTSPlayer.vue` & `text-extractor.ts` UX Fixes

1. **`tts-block-ids.ts`**: Bọc `.tts-rich-block[data-tts-block="r-..."]` **ngoài** `<Suspense>` của `withMermaid` và `<mjx-container>`; gán `r-NNNN` **trước** `SKIP`.
2. **`TTSPlayer.vue`**:
   - Mở rộng `formatSpeakerLabel` & `activeRolePill` hiển thị rich badge + `(subCueIndex + 1)/subCueTotal` (no `v-html`).
   - Cho phép click-to-seek trên `.tts-rich-block` ngoại trừ `a, button, .copy, input, select` và active text selection.
   - **Fix Scroll & Layout Shift (`.tts-reading`)**: Khi `el.classList.contains('tts-rich-block')` hoặc `el.scrollHeight > 220`: dùng `scrollIntoView({ behavior: 'smooth', block: 'nearest' })` (giữ tiêu đề đầu bảng/sơ đồ luôn nhìn thấy); trong `custom.css` & `TTSPlayer.vue:1647`, dùng **`outline: 2px solid var(--vp-c-brand-1); outline-offset: 4px;`** thay cho `padding-left: 12px` / `margin-left: -15px` trên `.tts-rich-block.tts-reading` để bảng và SVG không bị đẩy lệch ngang!
3. **`text-extractor.ts` (Live Fallback)**:
   - Thêm `'mjx-assistive-mml'`, `'math'` vào `FILTER_REJECT` (`L24`).
   - Khi gặp `<table>`: xây dựng **qualified column summary** từ các cấp `<thead>` (vd. `Method, TwiBot-20 (Acc, F1), TwiBot-22 (Acc, F1)`, tối đa 4 nhóm) thay vì đọc hàng `<tr>` cuối của `<thead>`.
   - `cleanText()` strip `[ ]`, `::: tabs ==`, LaTeXML SRE; trên **`.tts-rich-block` phi bảng (`pre`, `mermaid`, `svg`, `img`)** phát thông báo 3–5 từ ngắn (**không áp dụng lên `<table>`**, vì `<table>` giữ lại để đọc qualified `<thead>` summary) + `TTSPlayer.vue` hiện ghi chú `"Chế độ đọc trực tiếp — tóm lược/bỏ qua mã nguồn & sơ đồ"`.

---

## 7. Agent Implementation Notes & Verification Matrix

> Thực hiện trong giai đoạn implement code sau khi Arbiter chốt log; **không sửa code/MD trong pha research này**.

- **Dependencies (`scripts/audio_pipeline/pyproject.toml`)**: Chỉ thêm `mdit-py-plugins>=0.4.0` và `beautifulsoup4>=4.12.0`.
- **Modules Tạo / Sửa Đổi & Vai Trò Cụ Thể (`11` nhóm — Tự Chứa)**:

| Nhóm Module / File | Thao tác | Trách nhiệm & Thay đổi cụ thể |
|---|---|---|
| **1. `scripts/audio_pipeline/audio_pipeline/cli.py` & `.vitepress/config.mts`** | Sửa | Thêm `"openspec"` vào `EXCLUDE_DIRS` & `'openspec/**'` vào `srcExclude`; điều phối pipeline `v2.3`; gán vai/pause `CueType`; lọc `VocabExtractor` chỉ nhận `b-NNNN` prose sạch; thực thi **article-atomic commit** cho `audio-manifest.json` + **Per-Part Staging Checkpoint** (`.cache/audio_pipeline/parts/<slug>/<content_hash>/part-<idx>.meta.json`) để `--resume` kiểm `v2.3`/`include_vocab`/`sha256`/`part_plan_hash` và tái sử dụng thẳng part đạt chuẩn. |
| **2. `scripts/audio_pipeline/audio_pipeline/tts_engine.py`** | Sửa | Bổ sung `VieNeuSynthesizer.unload()` clear `_batch_engine._fused` & `_graphs`, `del _tts`, gọi **`torch.cuda.synchronize()`** trước `free_cuda()` (`<= 3,500 MiB`); tách câu `<= 200` ký tự sạch `<en>` trước synthesis; giữ CPU `fp32` fallback (`batch_size=1`, `~4–8 GB` RAM) chỉ cho `--article` lẻ. |
| **3. `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`** | Sửa | Phân tuyến `speaker` & `pause_ms` (`750/650/300 ms`); tính budget `135/145 WPM + pauses + 0.75m Part-0` (`<= 28.0m`/`<= 28.5m`); assert post-stitch **`total_part_ms <= 1_800_000`**; dọn RSS `<= 1.5 GiB` (`raw_audio_rows.clear()`, `raw_audio_48k = np.empty(0, float32)` cho rich cues, `del chunks, full_wav` + `gc.collect()`). |
| **4. `scripts/audio_pipeline/audio_pipeline/models.py`** | Sửa | Giữ `schemaVersion = "2.1"`, nâng `PIPELINE_VERSION = "v2.3"`; mở rộng `CueType` cho 9 rich types & trường `blockId` (`r-...`), `subCueIndex`, `subCueTotal`, `words=[]`. |
| **5. `scripts/audio_pipeline/audio_pipeline/markdown_ast.py`** | Sửa | Khắc phục đủ 7 lỗi parity Python ↔ VitePress DOM (Bảng §3.2); gán Dual-ID `b-NNNN`/`r-NNNN` **trước** `SKIP`; chạy Post-AST hygiene (`$$<tail>`, LaTeXML, `1 1 1`, `<sup>`, `[n]`/`Figure[2]`, `::: tabs`, `<div class="tip">`, `[UPPER_VAR]` trên `b-NNNN` không chạm `hash_source`). |
| **6. `scripts/audio_pipeline/audio_pipeline/rich_classifier.py`** | Tạo mới | Bộ phân loại Pure-Python `Rule A..G` bọc `try/except` từng block & regex tuyến tính an toàn ReDoS (tách `ascii_directory_tree` vs `ascii_decision_tree`, SDP `190L`, boxed table/checklist, `CLI re.MULTILINE`, `Rule F` siết `\[[a-z]+[\s_-][a-z\s_-]{2,}\]` + prompt thực dụng). |
| **7. `scripts/audio_pipeline/audio_pipeline/ir_extractors.py`** | Tạo mới | Trích xuất IR `<= 3,500` chars bọc `try/except` & `bs4` strip XSS (`TableIR` 2D `rowspan`/`colspan` + 5 `winner_mode` + icon/acronym, `MermaidIR` 9 dialects, `CodeCliIR` + `carousel` + `#`, `AsciiIR`, `ImageIR`, `MathIR` + `trailing_prose`). |
| **8. `scripts/audio_pipeline/audio_pipeline/math_verbalizer.py` & `rich_narrator.py`** | Tạo mới | `math_verbalizer.py` chuyển ClearSpeak regex (`vi`/`en`) + `semantic_role` + `trailing_prose`; `rich_narrator.py` quản lý cache `.cache/audio_pipeline/rich/` (`rich_v1`, `model_tag`, `method=="llm"`, `should_cache`), timeout `<=45s` / 3-trip circuit breaker, templates `P1..P7`, `deterministic_rich_fallback(IR)`, `READ_VERBATIM_CLEAN`, `RichVerificationGate`. |
| **9. `scripts/audio_pipeline/audio_pipeline/sanitizer.py` & `preprocessor.py`** | Sửa | Giữ nguyên **`PROMPT_VERSION = "v2.0"`** cho prose `b-NNNN` (`2,603` cache nguyên vẹn); tái sử dụng `sanitize_vieneu_tts_text()` kèm Anti-Multi-Dot Guard (`>=2` `"chấm"` trong `<en>`) & đọc từng chữ số ngoài `<en>`. |
| **10. `.vitepress/` (`tts-block-ids.ts`, `types.ts`, `TTSPlayer.vue`, `custom.css`, `text-extractor.ts`)** | Sửa | Đồng bộ `.tts-rich-block[data-tts-block="r-..."]` ngoài `<Suspense>` & `<mjx-container>`, rich badges + `(subCueIndex+1)/subCueTotal`, click-to-seek an toàn, `block: 'nearest'` + `outline`, live fallback qualified `<thead>` & 3–5 từ cho non-table `.tts-rich-block`. |
| **11. `scripts/audio_pipeline/tests/` (`test_pipeline.py`, `test_integration_live.py`, test `node --test`)** | Sửa / Thêm | Cập nhật assert `v2.3` tại `test_pipeline.py:410` & `test_integration_live.py:165`; bổ sung parity test `81/81` bài qua `node --test`, unit test `Rule A..G`, `trailing_prose`, `RichVerificationGate`, và crash recovery per-part checkpoint. |

- **Verification Matrix (`pytest` + `node --test`)**:
  1. `81/81` parity test (`pytest` + `node --test` vs `createMarkdownRenderer`);
  2. Precedence (`Rule A..G` + `[main]`/`[info]` negative test + `playbook.md:261-274`), `bs4` XSS strip, prompt-injection leak, anti-multi-dot, & `<= 200` chars stripped-`<en>` test;
  3. Table icon translation (`⭐🔥✅❌●◐○`), `computed_extrema` sampling, `hub`/`lookup` `{key}: {value}` templates, `en` paper language consistency, `ImageIR` non-echo, `MathIR.trailing_prose` (`Figure 8:`, `where $\alpha...`, `TABLE II/V`), `READ_VERBATIM_CLEAN` placeholders/JSON/`[SEEN]`, SDP 5-level, digit-by-digit ports;
  4. `135/145 WPM` + pauses budget `<= 1,800,000 ms`, `VocabExtractor` clean `b-NNNN` scope, VRAM `<= 3,500 MiB`, RSS `<= 1.5 GiB` cleanup, atomic manifest + per-part staging checkpoint `--resume` (`v2.3`+vocab+`sha256`+`part_plan_hash`), cập nhật `test_pipeline.py:410` & `test_integration_live.py:165`;
  5. `node --test` cho `text-extractor.ts` (`mjx-assistive-mml`, qualified `<thead>` trên `papers/02:695-722`) & `TTSPlayer.vue` (`blockId` regex, no `v-html`, `block: 'nearest'`).

---

> **Traceability**: [comparison_analysis.md](./comparison_analysis.md) → [business_analysis.md](./business_analysis.md) → **Technical Spec** → [brainstorm_decision_log.md](./brainstorm_decision_log.md)
