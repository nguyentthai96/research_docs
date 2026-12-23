## Why

Across the 81 Markdown articles in `research_docs`, over 2,000 non-prose technical blocks (tables, Mermaid diagrams, charts, CLI workflows, code listings, ASCII architecture/decision trees, display equations, narrative prompts, and figures) are currently skipped (`fence`, `html_block`, `math_block`), compressed into naive 4-column stubs (`table`), misaligned with the VitePress DOM (`papers/06` GFM tables and MathML `<mjx-assistive-mml>`), or choppy across `VieNeu` chunk stitches and browser seeks. Upgrading to the `v2.3-Deep+Smooth` pipeline turns every structural and visual element into faithful, adaptive-depth bilingual narration with seamless `S1+` voice continuity, click-free DSP audio, and full UI/live-fallback parity while preserving all `2,603` existing `v2.0` body cache entries and Track B vocabulary rules.

## What Changes

- **AST Discovery, 81/81 Cross-Runtime Parity & Post-ID GFM Repair**:
  - Exclude `openspec/` in both Python (`EXCLUDE_DIRS`) and VitePress (`srcExclude`), scrub NUL bytes in RAM on all 81 source files (`0` source `.md` edits), and enforce 7 Markdown-It DOM parity rules plus full callout prefix coverage (`NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER|INFO|DETAILS`).
  - Emit Dual-IDs (`b-NNNN-<hex6>` and `r-NNNN-<hex6>`) **before** gating, repair GFM `body_cols > header_cols` tables from raw `tok.map` / DOM post-ID without altering block hashes (`papers/06:254-277`), and run Post-AST hygiene on `raw_text_for_tts`.
  - Introduce deterministic 5-branch `Rule A..G` classification and `ComplexityScorer` (`0..100`) routing every non-prose element to `SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN`, `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, or `CONTEXTUAL_NARRATE`.
- **Adaptive-Depth Pre-Aggregated IR, Math Verbalization & Safe LLM Narration**:
  - Sanitize HTML via `beautifulsoup4` (XSS strip) and construct tiered `PreAggregatedIR` (`<= 9,000` chars; `batch_size=1` above `5,500` chars) with 2D `rowspan`/`colspan` grid reconstruction, pre-computed extrema/deltas, emoji repeats (`✅✅✅`, `⭐⭐⭐½`), 9 Mermaid dialects, CLI flags/`#` annotations, directory vs decision/protocol ASCII distinction, image caption-proximity flags, and surrounding numeric context.
  - Verbalize display and inline math deterministically (`math_verbalizer.py`) and chain trailing prose cleanly; generate `P1..P7` narrations across 3 adaptive tiers (`25–90w`, `130–240w`, `250–450w` up to `550w` across `2–4` sub-cues, plus `--rich-depth exhaustive` `500–900w`) or `deterministic_rich_fallback(IR)` inside `<untrusted_document_data>` isolation.
  - Validate outputs with `RichVerificationGate` (`<= 200` stripped-`<en>` chars/clause, `±1%/±5%` numeric provenance allowlist, zero box-drawing glyphs `\u2500-\u259F`, zero directive leaks) and isolate results in `.cache/audio_pipeline/rich/` (`rich_v1`).
  - Extract duplicated OpenAI JSON invocation (`APITimeoutError` caught before `APIConnectionError`) and secret-scrubbing `.json.tmp` atomic writes into shared `io_and_llm.py`, preserving `PROMPT_VERSION = "v2.0"`.
- **Cohesive Voice Anchoring, Click-Free DSP, Part Budgeting & Telemetry**:
  - Restrict `VocabExtractor` strictly to `b-NNNN` clean prose so Track B (`am_adam`, `kokoro-onnx`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`) stays untouched; apply `S1+` Cohesive Anchoring with Mid-Sentence Table Guard (`Mai Anh` holds continuous prose, `Tier 1/2`, mid-sentence tables, and images; `Anh Khôi` handles intro, `H1/H2`, warning/danger, vocab intro, and standalone `Tier 3 >= 250w` blocks).
  - Unspace `>= 3`-char Class-A acronyms at synthesis runtime without altering `v2.0` cache; split synthesis clauses at `<= 190c` on GPU `infer_batch`; match loudness in RAM via `scipy` BS.1770 K-weighting; apply `15 ms` raised-cosine fades, `-62 dBFS` room-tone padding, and single-pass per-cue `ffmpeg loudnorm (LRA=6.5)`.
  - Calibrate duration budgeting (`135.0 WPM` rich / `145.0 WPM` prose + pauses + `0.75m` Part-0), sub-heading-only splits for `> 140w` lists/prompts, VRAM (`<= 3,500 MiB`) & RSS (`<= 1.5 GiB`) cleanup, hard `<= 1,800,000 ms` assertion, `MMS_FA` skip on rich cues, `4.0s` Opus seek buckets, `--dry-run-plan` gating/budget report (`FR-015`), and per-part staging `.cache/audio_pipeline/parts/` for strict `PIPELINE_VERSION = "v2.3"` `--resume`.
- **VitePress Rich Player UI, Backwards-Compatible Seek Worklet & Clean Live Fallback**:
  - Wrap Mermaid `<Suspense>` and `<mjx-container>` in `.tts-rich-block[data-tts-block="r-NNNN"]`; display rich badges + `(subCueIndex + 1)/subCueTotal` without `v-html` (`blockId` regex validated); add safe `.tts-rich-block` click-to-seek, `block: 'nearest'` scroll, `outline` highlight (zero layout shift), and single-step skip for `<= 140w` cues.
  - Upgrade streaming worklet backwards-compatibly for both legacy `12.0s` and new `4.0s` seek buckets with `>= 80 ms` RFC 7845 pre-roll, `15 ms` master `GainNode` de-click, 4-point cubic Hermite interpolation, `SoundTouch` `1.0x` bypass / seek re-init, and Part `k+1` preload at `85%`.
  - Clean browser live fallback (`FILTER_REJECT` `mjx-assistive-mml` & `math`, qualified `<thead>` summaries `<= 4` groups, cleaned symbols/SRE, 3–5 word notices for non-table rich blocks, live-fallback badge).
  - Rebuild **only** `guides/tts-research/vietnamese-tts-research` upfront to `v2.3`; update hardcoded `len(parts) == 6` assertions on `papers/06` tests to match calibrated `135/145 WPM` planning.

## Capabilities

### New Capabilities

- `ast-parity-and-gating`: Cross-runtime 81/81 AST discovery, NUL cleanup, 7 DOM parity rules, Dual-ID (`b-NNNN`/`r-NNNN`) pre-skip emission, post-ID GFM table repair, Post-AST hygiene, and deterministic 5-branch `Rule A..G` classification with `0..100` complexity scoring.
- `adaptive-rich-narration`: XSS-clean `PreAggregatedIR` extraction (`<= 9,000c`), deterministic math verbalization, 3-Tier adaptive (`25–90w`, `130–240w`, `250–450w/550w`, `--rich-depth exhaustive`) and clean verbatim narration inside `<untrusted_document_data>` isolation, `RichVerificationGate`, `rich_v1` caching, `APITimeoutError`-safe LLM invocation, and secret-scrubbed atomic JSON persistence.
- `smooth-audio-dsp-and-budgeting`: Track B `VocabExtractor` `b-NNNN` isolation, `S1+` Cohesive Anchoring with Mid-Sentence Table Guard, runtime Class-A acronym unspacing, smooth `<= 190c` GPU `infer_batch` + in-RAM BS.1770 LUFS + cosine fades + room-tone + once-per-cue `LRA=6.5` loudnorm, `135/145 WPM` duration budgeting, VRAM/RSS bounds, `4.0s` Opus seek indexing, `--dry-run-plan` reporting, and per-part `v2.3` staging checkpoints.
- `vitepress-rich-player-and-fallback`: `.tts-rich-block` DOM instrumentation, rich cue badges and sub-cue counters, safe click-to-seek and shift-free `outline`/`nearest` highlighting, backwards-compatible `12.0s`/`4.0s` seekable AudioWorklet (`GainNode` de-click, RFC 7845 pre-roll, cubic Hermite, `SoundTouch` bypass/re-init, Part `k+1` preload), and cleaned browser live fallback extraction.

### Modified Capabilities

_(None — `openspec/specs/` contains no baseline capability specifications prior to this change; backward compatibility with `schemaVersion = "2.1"`, `PROMPT_VERSION = "v2.0"`, `vocab_v1`, and legacy `12.0s` pre-baked audio bundles is preserved by contract across the four capabilities above.)_

## Impact

- **Python Pipeline (`scripts/audio_pipeline/`)**: Adds `mdit-py-plugins>=0.4.0` and `beautifulsoup4>=4.12.0` to `pyproject.toml`; extracts `io_and_llm.py`; creates `rich_classifier.py`, `ir_extractors.py`, `math_verbalizer.py`, `rich_narrator.py`; extends `models.py`, `markdown_ast.py`, `preprocessor.py`, `vocab_extractor.py`, `sanitizer.py`, `tts_engine.py`, `audio_stitcher.py`, `opus_packager.py`, `cli.py`.
- **VitePress & Browser Runtime (`.vitepress/`)**: Zero new npm packages; extends `config.mts`, `plugins/tts-block-ids.ts`, `tts/types.ts`, `tts/preprocessing/text-extractor.ts`, `tts/streaming/worklet-player.ts`, `tts/streaming/ring-buffer-processor.js`, `theme/components/TTSPlayer.vue`, and `theme/custom.css`.
- **Storage, Cache & Audio Assets**: Preserves all `2,603` files in `.cache/audio_pipeline/llm/` (`v2.0`) and `vocab_v1`; introduces `.cache/audio_pipeline/rich/` and `.cache/audio_pipeline/parts/`; keeps `public/audio/audio-manifest.json` at `schemaVersion = "2.1"` (`preprocessingVersion = "v2.3"` for rebuilt articles); rebuilds only `guides/tts-research/vietnamese-tts-research` immediately.
- **Verification & Hardware Footprint**: Keeps GTX 1650 peak VRAM `<= 3,500 MiB`, RSS `<= 1.5 GiB`/part, and hard part duration `<= 1,800,000 ms`; updates 2 `papers/06` part-count test assertions (`test_pipeline.py:L410`, `test_integration_live.py:L165`) and adds `81/81` AST DOM parity (`node --test`), `P1..P7` golden fixture, DSP, and worklet tests.
