<!-- self-contained: true -->
<!-- pipeline: wf_openspec_apply -->
<!-- locked_profile: { flow: "Command", factory: "N/A", feature_type: "EXTEND", transaction_flow: "Offline CLI v2.3 + Client Range Streaming" } -->
<!-- context_loaded: true -->
<!-- reuse_rules_loaded: true -->

# Implementation Tasks: `tts-rich-content-narration` (`v2.3-Deep+Smooth`)

> Self-contained execution checklist ordered by strict dependency layers (`EXTRACT` → `Phase A` → `Phase B` → `Phase C` → `Verification & Single Rebuild`).
> **Permanent Invariants**: Never modify source `.md` files; preserve `PROMPT_VERSION = "v2.0"` (`2,603` body LLM cache entries); keep `schemaVersion = "2.1"` and Track B (`am_adam`, `0.95x`, `kokoro-onnx>=0.6.1`, `vocab_v1`, `1100/750/400/1050/850 ms`) strictly isolated to `b-NNNN` prose; keep `0` absolute user-home paths or credentials in any artifact or cache file.

## 1. Dependencies & Shared Infrastructure Extraction (`[EXTRACT]`)

- [x] 1.1 Add pure-Python AST and HTML sanitization packages (`mdit-py-plugins>=0.4.0`, `beautifulsoup4>=4.12.0`)
  - **File**: `scripts/audio_pipeline/pyproject.toml` (`L8-L19`)
  - **FR / NFR**: `FR-002`, `FR-005`, `NFR-005`, `NFR-008`
  - **Action**: Add `"mdit-py-plugins>=0.4.0"` and `"beautifulsoup4>=4.12.0"` to `project.dependencies` (reusing existing `scipy>=1.14.0`, `numpy>=2.0.0`, `markdown-it-py>=3.0.0`). Install in `.venv` via `uv sync` or `pip install --no-build-isolation -e scripts/audio_pipeline`.
  - **Verify**: `cd scripts/audio_pipeline && .venv/bin/python -c "import bs4, mdit_py_plugins, scipy; print('ok')"`
- [x] 1.2 `[EXTRACT]` Extract shared OpenAI JSON retry/circuit-breaker helper and secret-scrubbing atomic JSON writer
  - **File**: `[NEW]` `scripts/audio_pipeline/audio_pipeline/io_and_llm.py`
  - **FR / NFR**: `FR-008`, `FR-013`, `FR-014`, `NFR-004`, `NFR-008`
  - **Dependencies**: None
  - **Pattern**: Consolidates `_strip_json_fences` and `_invoke_chat_json` from `preprocessor.py:L113-170` + `vocab_extractor.py:L402-446` and `.json.tmp` atomic writes from `opus_packager.py:L164-166`.
  - **Action**: Implement `strip_json_fences(content: str) -> str`, `scrub_sensitive_metadata(payload: Any) -> Any` (stripping `api_key`, `base_url`, `sk-*` tokens, internal URLs, and user home-directory path prefixes), `atomic_write_json(path: Path, payload: Any, scrub: bool = True) -> None` (`.json.tmp` + `fsync` + `os.replace()`), and `invoke_chat_json(...)` catching `APITimeoutError` **before** `APIConnectionError` to advance to `fallback_model` before counting toward a 3-strike circuit breaker.
  - **Verify**: Unit-test interrupted writes leave zero `.tmp` corruptions, `api_key`/home-path strings never persist, and mocked `APITimeoutError` switches to `fallback_model` cleanly.
- [x] 1.3 Refactor existing callers to adopt `io_and_llm.py` without changing `v2.0` or `vocab_v1` cache keys
  - **File**: `scripts/audio_pipeline/audio_pipeline/preprocessor.py` (`L22`, `L113-241`), `scripts/audio_pipeline/audio_pipeline/vocab_extractor.py` (`L402-446`, `L772-821`), `scripts/audio_pipeline/audio_pipeline/opus_packager.py` (`L33-167`)
  - **FR / NFR**: `FR-008`, `FR-010`, `FR-013`, `FR-014`, `NFR-006`
  - **Dependencies**: `1.2`
  - **Action**: Delegate JSON fence stripping, LLM JSON invocation (`APITimeoutError` fix at `preprocessor.py:L157`), and atomic JSON cache writes (`preprocessor._write_cache`, `vocab_extractor`, `opus_packager.update_audio_manifest`) to `io_and_llm.py`. Keep `PROMPT_VERSION = "v2.0"` (`preprocessor.py:L22`) and `_cache_path()` hashes byte-identical. Also lower `parse_ogg_opus_seek_index()` default `bucket_seconds` in `opus_packager.py:L33` from `12.0` to `4.0`.
  - **Verify**: Verify `.cache/audio_pipeline/llm/` SHA hash keys remain unchanged on sample prompts and existing `test_pipeline.py` unit checks stay green.
- [x] 1.4 Extend shared Schema `v2.1` DTO contracts across Python and TypeScript
  - **File**: `scripts/audio_pipeline/audio_pipeline/models.py` (`L8-262`), `.vitepress/tts/types.ts` (`L139-176`)
  - **FR / NFR**: `FR-009`, `FR-010`, `FR-011`, `NFR-006`
  - **Dependencies**: None
  - **Action**: Extend `CueType` (`"table" | "chart" | "diagram" | "code_summary" | "script_narrative" | "script_cli" | "ascii_diagram" | "image" | "math"`), `BlockRole`, and `TimestampCue` / `ArticleBlock` in both `models.py` and `types.ts` with optional `subCueIndex?: number`, `subCueTotal?: number`, `richMeta?: RichMeta` (`schemaVersion` stays `"2.1"`, `ArticleManifestEntry.preprocessing_version = "v2.3"`). Preserve backward compatibility when reading legacy manifests without rich fields.
  - **Verify**: `cd scripts/audio_pipeline && .venv/bin/python -c "from audio_pipeline.models import TimestampCue, ArticleManifestEntry; e = ArticleManifestEntry(slug='x', title='t', content_hash='h'); assert e.preprocessing_version == 'v2.3'"`

## 2. Phase A — Corpus Exclusion, 81/81 AST Parity, GFM Repair & `Rule A..G` Classifier

- [x] 2.1 Exclude `openspec/` in Python and VitePress, scrub `\x00` in RAM, and verify 81-article discovery
  - **File**: `scripts/audio_pipeline/audio_pipeline/cli.py` (`L33-46`), `.vitepress/config.mts` (`L13`)
  - **FR / NFR**: `FR-001`, `NFR-008`
  - **Dependencies**: None
  - **Action**: Add `"openspec"` to `EXCLUDE_DIRS` (`cli.py:L35`) and `'openspec/**'` to `srcExclude` (`.vitepress/config.mts:L13`). Compute `contentHash` on raw file bytes, then scrub `\x00` bytes in RAM (`papers/02_twibot22_benchmark.md`) prior to Markdown parsing without writing source `.md` files.
  - **Verify**: Python discovery finds `81` articles with zero `git diff` on source `.md` files.
- [x] 2.2 Synchronize all 7 AST DOM parity rules, full callout prefixes, pre-skip Dual-IDs, Post-ID GFM column repair, and Post-AST hygiene
  - **File**: `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` (`L20-445`), `.vitepress/plugins/tts-block-ids.ts` (`L8-192`)
  - **FR / NFR**: `FR-002`, `FR-003`, `NFR-005`, `NFR-008`
  - **Dependencies**: `1.1`, `1.4`, `2.1`
  - **Action**:
    - Sync `MarkdownIt("gfm-like", {"linkify": False})` with `dollarmath_plugin` + `container_plugin` (`note|tip|info|warning|danger|details|caution`), disable `tasklists`/`tabs`, preserve Safe Pre-AST Currency Shield (never split `$$(?=\S)` pre-AST), update `RE_CALLOUT_PREFIX` (`NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER|INFO|DETAILS`), and implement all 7 parity rules (`github-alerts`+list, `tasklists`/`tabs`, `math_block`, `.custom-block-title`, `math_inline` with `_`, `&amp;` & `<text>` `html_inline`, `linkify: False` & stray `<div>`/`</div>` strip).
    - Emit `b-NNNN-<hex6>` (`prose`/`heading`/`callout`/`table`) and `r-NNNN-<hex6>` (`fence`, `code_block`, balanced `html_block`, `math_block`, `image_group`, `h5`/`h6`, `.custom-block-title`) sequentially **before** `SKIP_OR_COLLAPSE`.
    - Post-ID GFM repair (`papers/06:254-277`, `b-0102-76ec19`, `b-0104-fa43ab`): after ID hashing, inspect raw `tok.map` whenever `body_pipe_cols > header_pipe_cols`, attach recovered columns to Python `ArticleBlock`/`TableIR` metadata, and in `tts-block-ids.ts` inject `<th colspan="2">` + trailing `<td>` cells into rendered `<table>` tokens without altering `data-tts-block`.
    - Wrap `<Suspense>` Mermaid containers and `<mjx-container>` display equations in `.tts-rich-block[data-tts-block="r-NNNN-..."]`.
    - Apply Post-AST Hygiene solely to `raw_text_for_tts` (leaving `hash_source` unchanged): split `$$<tail>` to `MathIR.trailing_prose`, strip LaTeXML SRE & `^\s*(\d{1,2})\s+\1\s+\1\b`, run `html.unescape()`, map `10<sup>6</sup>` → `"10 mũ 6"`, preserve `Table[1]`/`Eq.[12]`/`Figure[2]` while stripping `[35]`, normalize `== <Tab Title>` (`index.md`) to `". Lộ trình tiếp theo: <Tab Title>. "`, prefix `<div class="tip custom-block">` with `"Mẹo hữu ích."`, and expand `[UPPER_VAR]` inside `b-NNNN` prose (`b-0053`).
  - **Verify**: Create and run `node --test scripts/audio_pipeline/tests/test_ast_parity.mjs` against `vitepress.createMarkdownRenderer` verifying `81/81` parity, unchanged `b-NNNN` IDs on the 18 legacy pre-baked articles, and 7 columns preserved on `papers/06` (`b-0102-76ec19`, `b-0104-fa43ab`).
- [x] 2.3 Implement 5-branch `Rule A..G` classifier and `ComplexityScorer` (`0..100`, Tiers 1–3)
  - **File**: `[NEW]` `scripts/audio_pipeline/audio_pipeline/rich_classifier.py`
  - **FR / NFR**: `FR-004`, `NFR-001`, `NFR-009`
  - **Dependencies**: `1.4`, `2.2`
  - **Action**: Implement linear ReDoS-safe patterns wrapped in per-block `try/except` with exact precedence (`SKIP_OR_COLLAPSE` on `YAML`/`hr`/`[[toc]]`/badges/`public/logo.svg`/indented TOC → explicit overrides → `Rule A` boxed checklist → `Rule B` `[╦╬╩┬┼┴]` → `Rule C` ASCII `ascii_directory_tree` vs `ascii_decision_tree` vs bar/sequence/protocol → `Rule D` CLI `re.MULTILINE >= 40%` → `Rule E` code `ast.parse`/lexer → `Rule F` narrative prompt markers `[A-ZÀ-Ỹ_0-9]{3,}`, `\[[a-z]+[\s_-][a-z\s_-]{2,}\]`, `Yêu cầu viết lại`, mixed choice brackets → `Rule G` default). Implement exact resolved `ComplexityScorer` formula (`0..100`) mapping `Tier 1 [0..34]` (`25–90w`), `Tier 2 [35..69]` (`130–240w`, `40–90w` compact `ImageIR`), and `Tier 3 [70..100]` (`250–450w/550w`, `2–4` sub-cues; `--rich-depth exhaustive` promotes `>=35` to `500–900w`).
  - **Verify**: Unit tests verify `Rule A..G` ordering, ReDoS safety on pathological inputs, `try/except` isolation, and deterministic `ComplexityScorer` outputs across `P1..P7` fixtures.

## 3. Phase B1 — XSS-Safe `PreAggregatedIR <= 9,000c`, ClearSpeak Math, `P1..P7` Narrator & Verification Gate

- [x] 3.1 Build XSS-clean `PreAggregatedIR` extractors with `MAX_IR_CHARS = 9,000` (`batch_size=1 > 5,500c`)
  - **File**: `[NEW]` `scripts/audio_pipeline/audio_pipeline/ir_extractors.py`
  - **FR / NFR**: `FR-005`, `NFR-004`, `NFR-008`, `NFR-009`
  - **Dependencies**: `1.1`, `1.4`, `2.2`, `2.3`
  - **Action**: Sanitize HTML via `beautifulsoup4` stripping `<script>`, `<style>`, `<iframe>`, `<!--...-->`, `on*`, and `javascript:`/`data:` URIs. Implement extractors for `TableIR` (2D `rowspan`/`colspan` grid + GFM column repair merge + `**Chú thích**` + icon repeat translation `✅✅✅` → `"hỗ trợ tối đa"`, `⭐⭐⭐½` → `"3,5 trên 5 sao"` pre-sanitizer + header expansion `Sing.` → `Singleton` + all groups/top-2/OOM `-` vs `/`/`computed_extrema` + ablation deltas + 5 `winner_mode`s), `ChartIR`, `DiagramIR` (9 Mermaid dialects, `Note over`, inline `alt`/`par`/`opt`/`loop`, `&` fan-out, compacted `>4` subgraphs), `CodeCliIR` (`#` verify comments, `❌/✅`, `carousel`), `AsciiIR` (directory vs decision vs 5-group SDP), `ImageIR` (`caption_immediately_follows`), `MathIR` (`raw_latex` + `trailing_prose`), plus sentence-distilled `surrounding_context` (`<= 350–450c` numeric/reference sentences). Enforce `<= 9,000` char budget and annotate oversize `> 5,500c` items for `batch_size = 1`.
  - **Verify**: Unit tests confirm `0%` XSS leakage on injection vectors, accurate `rowspan`/`colspan` & `papers/06` column recovery, icon repeat strings, and `<= 9,000c` IR bounds across all 81 articles.
- [x] 3.2 Implement deterministic Vietnamese & EN ClearSpeak `math_verbalizer.py`
  - **File**: `[NEW]` `scripts/audio_pipeline/audio_pipeline/math_verbalizer.py`
  - **FR / NFR**: `FR-007`, `NFR-007`, `NFR-009`
  - **Dependencies**: `1.4`, `3.1`
  - **Action**: Implement deterministic LaTeX/MathML symbol verbalizer (`\frac`, `\sum`, `\int`, `\prod`, `\sqrt`, `\mathbb`, subscripts/superscripts, inequalities, Greek letters) switching to English ClearSpeak for inline `$...$` inside `languageMix == "en"` sentences while keeping Vietnamese + `<en>` explanations for display `$$...$$` (`P7` single role intro clause + clean chaining to `MathIR.trailing_prose`). Output zero raw LaTeX tokens (`\frac`, `\sum`, `_`, `^`).
  - **Verify**: Test suite verifies mathematical accuracy, clause lengths `<= 190` stripped chars, and `en` vs `vi` inline/display language policy.
- [x] 3.3 Implement `READ_VERBATIM_CLEAN` narrative cleaner, adaptive `P1..P7` narrator, `RichVerificationGate`, `rich_v1` cache & fallback
  - **File**: `[NEW]` `scripts/audio_pipeline/audio_pipeline/rich_narrator.py`
  - **FR / NFR**: `FR-006`, `FR-007`, `FR-008`, `FR-014`, `NFR-004`, `NFR-006`, `NFR-007`, `NFR-008`, `NFR-009`
  - **Dependencies**: `1.2`, `2.3`, `3.1`, `3.2`
  - **Action**:
    - For `READ_VERBATIM_CLEAN`: run Pure-Python cleaner (expand `[UPPER_VAR]`, `[lowercase phrase]`, mixed choice brackets, `[SEEN]`/`[INFERRED]`/`[UNKNOWN]`, collapse embedded JSON/Markdown mini-tables to 1 sentence, insert `"Hết phần prompt mẫu."`, split `>140w` checklists/prompts only at sub-headings) before `<en>` normalization (`PROMPT_VERSION = "v2.0"` untouched on body `b-NNNN`).
    - For rich IR blocks: wrap IR inside `<untrusted_document_data>` prompt fencing for `P1..P7` at Tier 1/2/3 (`--rich-depth` aware), force `batch_size = 1` when `len(ir_json) > 5,500`, cap general batch `<= 4` (`max_workers <= 2`, `timeout <= 45.0s`), call `io_and_llm.invoke_chat_json`, and cache cleanly under `.cache/audio_pipeline/rich/` (`rich_v1`, keyed by content hash + `model_tag` + `depth`). Ensure `--no-llm` / fallback never overwrites `method == "llm"` cache slots and always uses `atomic_write_json`.
    - Implement `deterministic_rich_fallback(IR)` and `RichVerificationGate` enforcing: (1) external-to-`<en>` sentence splitting `<= 200` stripped chars (`<= 190c` target), (2) numeric provenance union `raw_cells ∪ verified_derived_numbers ∪ grounded_context_numbers` (`±1%` primary / `±5%` derived/context, exempting structural ordinals `1..20`), (3) `0` `\u2500-\u259F`, `0` directive leaks, `0` duplicated `Figure N:` when `caption_immediately_follows`, no `"cây thư mục"` on `ascii_decision_tree`, `0` multi-dot identifiers in `<en>` on CLI commands, `<= 4` items/clause, per-digit port reading outside `<en>`, and `Tier 3` group coverage before `sanitize_vieneu_tts_text()`.
  - **Verify**: Mocked-LLM and `--no-llm` tests pass on `P1..P7` golden fixtures; hallucinated percentages, directive leaks, `>200c` clauses, and `--no-llm` overwrite attempts are blocked reliably.

## 4. Phase B2 — `S1+` Anchoring, Smooth DSP, Part Budgeting, VRAM/RSS & `--resume`

- [x] 4.1 Upgrade `sanitizer.py` and `tts_engine.py` for runtime Class-A unspacing, `<= 190c` GPU `infer_batch`, and clean CUDA `unload()`
  - **File**: `scripts/audio_pipeline/audio_pipeline/sanitizer.py` (`L11-94`, `L183-336`), `scripts/audio_pipeline/audio_pipeline/tts_engine.py` (`L81-107`)
  - **FR / NFR**: `FR-007`, `FR-010`, `NFR-001`, `NFR-006`, `NFR-007`
  - **Dependencies**: `1.4`
  - **Action**: Add `\u2500-\u259F` to `RE_DECORATIVE_SYMBOLS` in `sanitizer.py`. Add runtime `unspace_class_a_acronyms(text: str)` converting `>= 3`-char Class-A spaced tokens (`A P I`, `L L M`, `S Q L`, keeping Class-B spaced safely) right before VieNeu synthesis without modifying `v2.0` cache files. Update `VieNeuSynthesizer.synthesize()` to split punctuation clauses `<= 190` stripped chars, run `infer_batch` on GPU (`batch_size=1` CPU single-article), and update `unload()` to clear `_batch_engine._fused`/`_graphs`, run `gc.collect()`, `torch.cuda.synchronize()`, and `empty_cache()`.
  - **Verify**: Class-A unit tests confirm runtime unspacing leaves `.cache/audio_pipeline/llm/` untouched; CUDA unload mock/live test clears fused kernels cleanly within `<= 3,500 MiB`.
- [x] 4.2 Implement `scipy` BS.1770 in-RAM LUFS matching, `15 ms` raised-cosine fades, `-62 dBFS` room-tone, once-per-cue `LRA=6.5`, and strict pause ladder
  - **File**: `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py` (`L23-393`), `scripts/audio_pipeline/audio_pipeline/aligner.py` (`L21`)
  - **FR / NFR**: `FR-009`, `FR-010`, `NFR-002`, `NFR-003`
  - **Dependencies**: `1.4`, `4.1`
  - **Action**: Extend `pause_ms_between()` for `S1+` (`550 ms` cohesive continuity, `750 ms` speaker handoff, `150/380/580 ms` within-cue/sub-cue breaks, `750–800 ms` section transitions, plus untouched Track B `1100/750/400/1050/850 ms`). Trim `25 ms` outer chunk silences across all stitched chunks (`body`/`heading`/`callout`/`rich`), equalize chunk loudness in RAM with `scipy.signal.sosfilt` BS.1770 K-weighting, join via `15 ms` raised-cosine fades over deterministic `-62 dBFS` room-tone, run `ffmpeg` `alimiter + loudnorm(I=-16.0:TP=-1.5:LRA=6.5)` strictly **once per cue**, drop raw PCM arrays per part (`<= 1.5 GiB` RSS), assert `total_part_ms <= 1_800,000`, and also align `aligner.py:L21` regex with `DANGER|INFO|DETAILS` while skipping `MMS_FA` on rich/intro/vocab cues.
  - **Verify**: Python DSP test verifies `15 ms` fades, `-62 dBFS` room-tone floor, zero step discontinuities across synthetic quiet/loud chunks via `scipy` BS.1770, and `total_part_ms <= 1_800,000` assertion failure handling.
- [x] 4.3 Wire `cli.py` orchestration (`S1+` Guard, `b-NNNN` Vocab isolation, `135/145 WPM` budgeting, `--rich-depth`, `--dry-run-plan`, staging `--resume`)
  - **File**: `scripts/audio_pipeline/audio_pipeline/cli.py` (`L33-507`), `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` (`L359-445`)
  - **FR / NFR**: `FR-001`, `FR-008`, `FR-009`, `FR-010`, `FR-014`, `FR-015`, `NFR-001..009`
  - **Dependencies**: `1.3`, `2.1..2.3`, `3.1..3.3`, `4.1`, `4.2`
  - **Action**:
    - Wire `classify_and_score_blocks`, `PreAggregatedIR`, and `rich_narrator` into `cli.py` (`PIPELINE_VERSION = "v2.3"`), adding `--rich-depth {balanced,exhaustive}` (default `balanced`).
    - Pass **strictly `b-NNNN` clean prose** to `vocab_extractor.extract_vocab()`.
    - Apply `S1+` + Mid-Sentence Table Guard (strip trailing `Table N:` on `prev_block.raw_text_for_tts` before terminal punctuation check; `female_narrator` for mid-sentence/Tier 1/2/`$$`/images/`script_narrative`, `male_host` for intro/`H1`/`H2`/warning/vocab-intro/standalone `Tier 3 >= 250w`).
    - Update `split_blocks_into_parts()` and `apply_vocab_part_placement()` to calibrated `135.0 WPM` (rich) / `145.0 WPM` (prose) on stripped word counts + explicit `pause_ms` + `0.75m` Part-0 (`<= 28.0m` / `<= 28.5m`), splitting `> 140w` checklists/prompts only at sub-headings.
    - Implement `--dry-run-plan` telemetry printing 5-branch counts, tier distribution, `> 5,500c` single-batch counts, `> 9,000c` overflows, parity status, and per-part budget estimates (`FR-015`).
    - Encode `.opus` with `bucket_seconds = 4.0`, persist per-part atomic staging checkpoints in `.cache/audio_pipeline/parts/`, verify strict `--resume` (`preprocessingVersion == "v2.3"`, `include_vocab`, `rich_depth`, `part_plan_hash`, `.opus` `sha256`), and commit `audio-manifest.json` atomically.
  - **Verify**: Run `HF_HUB_OFFLINE=1 .venv/bin/python -m audio_pipeline.cli --dry-run-plan --all` and confirm `0` GPU use, all `81` articles planned, and every estimated part `<= 28.0m` (`<= 28.5m` with vocab).

## 5. Phase C — VitePress Rich UI, Backwards-Compatible `12s`/`4s` Worklet Player & Clean Live Fallback

- [x] 5.1 Upgrade `worklet-player.ts` and `ring-buffer-processor.js` for dual `12.0s`/`4.0s` seek, RFC 7845 pre-roll, `GainNode` de-click, cubic Hermite, and `SoundTouch` bypass/re-init
  - **File**: `.vitepress/tts/streaming/worklet-player.ts` (`L96-211`), `.vitepress/tts/streaming/ring-buffer-processor.js` (`L73-96`)
  - **FR / NFR**: `FR-011`, `NFR-006`, `NFR-009`
  - **Dependencies**: `1.4`
  - **Action**: Inspect manifest `seekIndex.bucketSeconds` dynamically (`12.0` legacy or `4.0` rebuilt). On `seekAndStream(targetMs)`, decode `>= 80 ms` (`3,840` samples) RFC 7845 pre-roll before trimming PCM cleanly at `targetMs`. Add `15 ms` master `GainNode` `setTargetAtTime` fade envelope on play/pause/seek/underrun. Upgrade sample interpolation in `ring-buffer-processor.js` to 4-point cubic Hermite. Bypass `SoundTouch` cleanly when `speed === 1.0`, and recreate/re-initialize `SoundTouchNode` inside the gain fade envelope on seek when `speed !== 1.0`. Preserve single `AudioContext` instance.
  - **Verify**: Unit tests verify `12.0s` & `4.0s` seek index resolution, `3,840`-sample pre-roll trim math, 4-point cubic Hermite accuracy, and `SoundTouch` bypass state transitions.
- [x] 5.2 Upgrade `TTSPlayer.vue`, `rich-ui-helpers.ts`, and `custom.css` for validated badges, safe click-to-seek, `outline` highlight, `block: 'nearest'`, Part `k+1` preload, and live indicator
  - **File**: `.vitepress/theme/components/TTSPlayer.vue` (`L146-1663`), `[NEW]` `.vitepress/tts/rich-ui-helpers.ts`, `.vitepress/theme/custom.css` (`L408-419`)
  - **FR / NFR**: `FR-011`, `FR-012`, `NFR-008`, `NFR-009`
  - **Dependencies**: `1.4`, `2.2`, `5.1`
  - **Action**: Validate `blockId` strictly against `/^[br]-\d{4}-[0-9a-f]{6}$/`; render rich `CueType` badges and `(subCueIndex + 1)/subCueTotal` via Vue text bindings only (`0` `v-html`). Enable `.tts-rich-block` click-to-seek while ignoring nested `a, button, .copy, input, select` and active text selection (`window.getSelection()`). Replace `.tts-reading` `padding-left: 12px; margin-left: -15px` with borderless/shift-free `outline` in both `TTSPlayer.vue` and `custom.css`. Use `scrollIntoView({ block: 'nearest' })` for rich blocks and blocks `> 220px` tall. Collapse `<= 140w` consolidated cues in single-step `skipForward`/`skipBackward`, trigger Part `k+1` manifest & first-chunk preload at `85%` duration, and surface live-fallback badge state.
  - **Verify**: Node/unit checks validate `blockId` regex rejection, `subCue` badge label formatting, zero `v-html` in `TTSPlayer.vue`, and `outline` CSS rules.
- [x] 5.3 Clean browser live fallback DOM extraction in `text-extractor.ts`
  - **File**: `.vitepress/tts/preprocessing/text-extractor.ts` (`L11-160`)
  - **FR / NFR**: `FR-012`, `NFR-009`
  - **Dependencies**: `2.2`, `5.2`
  - **Action**: Add `'mjx-assistive-mml'` and `'math'` to `FILTER_REJECT`. Replace repeated header concatenation on `<table>` with qualified `<thead>` column summaries (`<= 4` groups). Strip checkboxes `[ ]`, `::: tabs ==`, and LaTeXML SRE duplicates in `cleanText()`. Emit concise 3–5 word spoken notices on non-table `.tts-rich-block` (`pre`, `mermaid`, `svg`, `img`).
  - **Verify**: `.vitepress/tts/__tests__/rich-player.test.mjs` asserts `papers/02:695-722` HTML emits zero `"Prev., w/o G, Diff."` repetitions and zero duplicate `<mjx-assistive-mml>` formulas.

## 6. End-to-End Verification, Test Suite Updates, Single Pre-Baked Rebuild & Docs Build

- [x] 6.1 Update existing `papers/06` assertions and add comprehensive Python + Node test suites (`P1..P7`, `81/81` parity, DSP, Worklet)
  - **File**: `scripts/audio_pipeline/tests/test_pipeline.py` (`L410`), `scripts/audio_pipeline/tests/test_integration_live.py` (`L165`), `[NEW]` `scripts/audio_pipeline/tests/test_ast_parity.mjs`, `[NEW]` `scripts/audio_pipeline/tests/test_rich_pipeline.py`, `[NEW]` `.vitepress/tts/__tests__/rich-player.test.mjs`
  - **FR / NFR**: `FR-001..015`, `NFR-001..009`
  - **Dependencies**: `1.1..5.3`
  - **Action**: Update hardcoded `assert len(parts) == 6` on `papers/06` in `test_pipeline.py:L410` and `test_integration_live.py:L165` to match calibrated `135/145 WPM` counts and add explicit `duration_ms <= 1_800,000` assertions. Author `test_ast_parity.mjs` (`81/81` parity), `test_rich_pipeline.py` (`Rule A..G`, `ComplexityScorer` `P1..P7`, `PreAggregatedIR`, `MathVerbalizer`, `RichVerificationGate`, `S1+`, runtime Class-A unspacing, `scipy` BS.1770 LUFS, `io_and_llm` timeout/atomic security checks), and `.vitepress/tts/__tests__/rich-player.test.mjs`.
  - **Verify**: Run `.venv/bin/pytest`, `node --test scripts/audio_pipeline/tests/test_ast_parity.mjs`, and `node --test .vitepress/tts/__tests__/rich-player.test.mjs` with `100%` pass.
- [x] 6.2 Execute dry-run plan across all 81 articles, rebuild ONLY `guides/tts-research/vietnamese-tts-research` (`Decision A3`), and validate `npm run docs:build`
  - **File**: `public/audio/guides/tts-research/vietnamese-tts-research/**`, `public/audio/audio-manifest.json`
  - **FR / NFR**: `FR-001..015`, `NFR-001..009`
  - **Dependencies**: `6.1`
  - **Action**:
    1. Run `HF_HUB_OFFLINE=1 .venv/bin/python -m audio_pipeline.cli --dry-run-plan --all` from `scripts/audio_pipeline` (`0` budget warnings, `0` source `.md` edits, `0` `v2.0` cache invalidations).
    2. Rebuild strictly the single upfront article `guides/tts-research/vietnamese-tts-research.md` (`HF_HUB_OFFLINE=1 .venv/bin/python -m audio_pipeline.cli --article guides/tts-research/vietnamese-tts-research.md --include-vocab`) per Decision `A3`, verifying `preprocessingVersion == "v2.3"`, `bucketSeconds == 4.0`, `schemaVersion == "2.1"`, peak VRAM `<= 3,500 MiB`, Track B `am_adam` intact, and zero secrets/home paths in `.cache/audio_pipeline/{rich,parts}/`.
    3. Run `npm run docs:build` verifying clean VitePress compilation with zero broken routes or plugin errors.
  - **Verify**: Inspect updated manifest entry for `guides/tts-research/vietnamese-tts-research` + `git status` (`0` changes to source `.md` files or `.cache/audio_pipeline/llm/`) + `npm run docs:build` exit `0`.
