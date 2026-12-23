# Impact Analysis: `tts-rich-content-narration` (`v2.3-Deep+Smooth`)

> **Scope & Profile**: `EXTEND` (`EXTEND-SPLIT` across `scripts/audio_pipeline/` Python offline pipeline + `.vitepress/` Markdown-It plugin, TypeScript streaming/fallback engine, and Vue player UI) | **Flow Type**: `Command` | **Factory**: N/A (Python `@dataclass`/pure helpers + TypeScript `TTSEngine` interface)
> **GitNexus Status**: Workspace is not indexed in GitNexus (`research_docs` absent from `list_repos`); dependency graph, symbol signatures, and blast radius below were verified directly from source inspection and cross-file grep (`GREP_FALLBACK`).
> **Permanent Invariants Respected**: `.agents/rules/tts-vocab-track-b.md` — `PROMPT_VERSION = "v2.0"` preserved (`2,603` LLM cache files untouched), `schemaVersion = "2.1"` backwards-compatible (`PIPELINE_VERSION = "v2.3"`), `vocab_v1` / Track B (`am_adam`, `kokoro-onnx>=0.6.1`, `0.95x`, `1100/750/400/1050/850 ms`) strictly isolated to `b-NNNN` prose, and zero absolute user-home paths or credentials in any artifact.

---

## 1. Core Files (Modify / New / Reuse)

| Role | Target File (Relative Link) | Line Anchor / Action | Purpose in Change |
|---|---|---|---|
| `[MODIFY]` | [pyproject.toml](../../../scripts/audio_pipeline/pyproject.toml#L8-L19) | `L8-L19` | Add pure-Python deps `mdit-py-plugins>=0.4.0` and `beautifulsoup4>=4.12.0` (uses existing `scipy>=1.14.0`, `numpy>=2.0.0`). |
| `[NEW]` | `scripts/audio_pipeline/audio_pipeline/io_and_llm.py` | **EXTRACT** new shared module | Extract duplicated `strip_json_fences`, `invoke_chat_json` (with `APITimeoutError` before `APIConnectionError` + fallback model + 3-strike circuit breaker), and secret-scrubbing `atomic_write_json` (`.json.tmp` + `os.replace()`). |
| `[NEW]` | `scripts/audio_pipeline/audio_pipeline/rich_classifier.py` | New module (`Rule A..G`) | Deterministic 5-branch classifier (`SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN`, `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, `CONTEXTUAL_NARRATE`) with `ComplexityScorer` (`0..100`, Tiers 1–3) wrapped in per-block `try/except` and ReDoS-safe regexes. |
| `[NEW]` | `scripts/audio_pipeline/audio_pipeline/ir_extractors.py` | New module (`bs4` + `ast.parse`) | XSS-clean HTML sanitizer + `PreAggregatedIR` (`<= 9,000c` tiered budget) for `TableIR` (2D grid + `tok.map` GFM column repair + icon repeats + `computed_extrema`), `ChartIR`, `DiagramIR`, `CodeCliIR`, `AsciiIR`, `ImageIR`, `MathIR`. |
| `[NEW]` | `scripts/audio_pipeline/audio_pipeline/math_verbalizer.py` | New module (Vietnamese ClearSpeak) | Deterministic LaTeX/Unicode math verbalizer (`\frac`, `\sum`, `\int`, `\mathbb`, `\sqrt`, `10<sup>6</sup>`, operators, inline EN ClearSpeak for `languageMix == "en"`) + `MathIR.trailing_prose` chaining. |
| `[NEW]` | `scripts/audio_pipeline/audio_pipeline/rich_narrator.py` | New module (`P1..P7` + Gate) | Narrative/checklist `READ_VERBATIM_CLEAN` cleaner, adaptive `Tier 1/2/3` (`25–90w`, `130–240w`, `250–450w/550w`, `--rich-depth exhaustive` `500–900w`) generator with `<untrusted_document_data>` isolation, `RichVerificationGate` provenance allowlist, `rich_v1` cache, and `deterministic_rich_fallback(IR)`. |
| `[MODIFY]` | [models.py](../../../scripts/audio_pipeline/audio_pipeline/models.py#L8-L262) | `L8-L28`, `L151-L180`, `L202-L262` | Add 9 rich `CueType`s, `RichAction`/`RichTier`/`RichMeta` DTO, optional `subCueIndex`/`subCueTotal`/`richMeta` on `TimestampCue` while keeping `schemaVersion = "2.1"` backwards-compatible and setting `ArticleManifestEntry.preprocessing_version = "v2.3"`. |
| `[MODIFY]` | [markdown_ast.py](../../../scripts/audio_pipeline/audio_pipeline/markdown_ast.py#L20-L445) | `L20-L74`, `L146-L332`, `L359-L445` | Scrub `\x00` in RAM, Safe Pre-AST Currency Shield, enable `dollarmath_plugin` + `container_plugin` (`note\|tip\|info\|warning\|danger\|details\|caution`), fix `RE_CALLOUT_PREFIX`, implement 7 DOM-parity rules, assign `b-NNNN`/`r-NNNN` pre-skip, repair `body_cols > header_cols` GFM tables from raw `tok.map`, apply Post-AST hygiene without changing `hash_source`, split `>140w` lists/prompts only at sub-headings, budget at `135/145 WPM + pauses + 0.75m`. |
| `[MODIFY]` | [preprocessor.py](../../../scripts/audio_pipeline/audio_pipeline/preprocessor.py#L22-L241) | `L113-L241` | Preserve `PROMPT_VERSION = "v2.0"` intact; delegate `_strip_json_fences`, `_invoke_chat_json` (fixing `L157` missing `APITimeoutError` before `APIConnectionError`), and `_write_cache` to `io_and_llm.py`. |
| `[MODIFY]` | [vocab_extractor.py](../../../scripts/audio_pipeline/audio_pipeline/vocab_extractor.py#L402-L446) | `L402-L446`, `L772-L821` | Delegate `_strip_json_fences` / `_invoke_chat_json` and atomic JSON writes to `io_and_llm.py`; continue strict `b-NNNN` input filtering (`cli.py` contract). |
| `[MODIFY]` | [opus_packager.py](../../../scripts/audio_pipeline/audio_pipeline/opus_packager.py#L33-L167) | `L33-L112`, `L136-L167` | Lower default `bucket_seconds` from `12.0` to `4.0`; delegate `manifest.json.tmp` atomic write pattern to `io_and_llm.atomic_write_json`. |
| `[MODIFY]` | [sanitizer.py](../../../scripts/audio_pipeline/audio_pipeline/sanitizer.py#L11-L336) | `L11-L94`, `L183-L336` | Add `\u2500-\u259F` box-drawing glyphs to `RE_DECORATIVE_SYMBOLS`; add runtime `unspace_class_a_acronyms()` (`>=3`-char Class-A tokens like `A P I` → `API` only post-cache before VieNeu synthesis, leaving `2,603` `v2.0` cache keys untouched). |
| `[MODIFY]` | [tts_engine.py](../../../scripts/audio_pipeline/audio_pipeline/tts_engine.py#L44-L107) | `L81-L107` | Clause-split `<= 190` stripped chars on `VieNeuSynthesizer` using `infer_batch` on GPU (`batch_size=1` CPU), call runtime Class-A unspacer, and flush `_batch_engine._fused`/`_graphs` + `torch.cuda.synchronize()` in `unload()`. |
| `[MODIFY]` | [audio_stitcher.py](../../../scripts/audio_pipeline/audio_pipeline/audio_stitcher.py#L23-L393) | `L23-L235`, `L311-L393` | Extend `pause_ms_between()` (`150/380/580/750 ms`), add `scipy.signal.sosfilt` BS.1770 K-weighted LUFS matching (`6.97 ms`), `15 ms` raised-cosine fades, `-62 dBFS` deterministic room-tone pad, single-pass per-cue `ffmpeg` `alimiter` + `loudnorm(I=-16,TP=-1.5,LRA=6.5)`, RSS cleanup, and hard assert `total_part_ms <= 1_800_000`. |
| `[MODIFY]` | [cli.py](../../../scripts/audio_pipeline/audio_pipeline/cli.py#L33-L507) | `L33-L507` | Exclude `"openspec"`, add `--rich-depth {balanced,exhaustive}`, apply `S1+` Mid-Sentence Table Guard, feed strictly `b-NNNN` to `VocabExtractor`, run `--dry-run-plan` telemetry (`FR-015`), enforce `batch_size=1` when `len(ir_json) > 5,500`, skip `MMS_FA` on rich cues, use `4.0s` seek buckets, write per-part staging checkpoints (`.cache/audio_pipeline/parts/`), and upgrade `can_resume_article()` for `PIPELINE_VERSION = "v2.3"`. |
| `[MODIFY]` | [config.mts](../../../.vitepress/config.mts#L13) | `L13` | Add `'openspec/**'` to `srcExclude` so VitePress docs build ignores spec artifacts (`81` articles scanned). |
| `[MODIFY]` | [tts-block-ids.ts](../../../.vitepress/plugins/tts-block-ids.ts#L8-L192) | `L8-L192` | Sync all 7 AST rules, `RE_CALLOUT_PREFIX` (`DANGER\|INFO\|DETAILS`), `.custom-block-title`, wrap Mermaid `<Suspense>` & `<mjx-container>` in `.tts-rich-block[data-tts-block="r-NNNN"]`, and run Post-ID GFM `body_cols > header_cols` DOM table column repair (`papers/06`) without altering `data-tts-block` hashes. |
| `[MODIFY]` | [types.ts](../../../.vitepress/tts/types.ts#L139-L176) | `L139-L176` | Extend `CueType` union with 9 rich types; add optional `subCueIndex`, `subCueTotal`, `richMeta` to `TimestampCue` (`schemaVersion` remains `"2.1"`). |
| `[MODIFY]` | [text-extractor.ts](../../../.vitepress/tts/preprocessing/text-extractor.ts#L11-L160) | `L11-L160` | Add `'mjx-assistive-mml'` and `'math'` to `FILTER_REJECT`, build qualified `<thead>` column summaries (`<= 4` groups), strip `[ ]`/`::: tabs ==`/LaTeXML SRE artifacts in `cleanText()`, emit 3–5 word spoken announcements on non-table `.tts-rich-block`. |
| `[MODIFY]` | [worklet-player.ts](../../../.vitepress/tts/streaming/worklet-player.ts#L96-L211) & [ring-buffer-processor.js](../../../.vitepress/tts/streaming/ring-buffer-processor.js#L73-L96) | `L96-L211` / `L73-L96` | Support both `12.0s` legacy and `4.0s` new seek buckets, decode `>= 80 ms` (`3,840` samples) RFC 7845 pre-roll before trimming PCM at `targetMs`, add `15 ms` master `GainNode` `setTargetAtTime` de-click, upgrade linear interpolation to 4-point cubic Hermite, bypass `SoundTouch` at `1.0x`, and re-initialize `SoundTouch` when seeking with `speed != 1.0`. |
| `[MODIFY]` | [TTSPlayer.vue](../../../.vitepress/theme/components/TTSPlayer.vue#L146-L1663) & [custom.css](../../../.vitepress/theme/custom.css#L408-L419) | UI / CSS / Preload | Render safe rich badges + `(subCueIndex + 1)/subCueTotal` (`blockId` regex validated, zero `v-html`), click-to-seek on `.tts-rich-block` (guarding controls & text selection), `block: 'nearest'` scroll on tall/rich blocks, `outline` highlight instead of `padding-left`, single-step skip for `<= 140w` cues, Part `k+1` preload at `85%`, and live-fallback status indicator. |
| `[MODIFY]` / `[NEW]` | [test_pipeline.py](../../../scripts/audio_pipeline/tests/test_pipeline.py#L410), [test_integration_live.py](../../../scripts/audio_pipeline/tests/test_integration_live.py#L165), `test_ast_parity.mjs`, `test_rich_pipeline.py`, `.vitepress/tts/__tests__/rich-player.test.mjs` | Test suites | Update `papers/06` hardcoded `len(parts) == 6` assertions + assert `duration_ms <= 1_800_000`; add `81/81` Python↔VitePress DOM parity test (`node --test`), `P1..P7` golden fixtures, DSP/worklet unit tests. |
| `[REBUILD 1 ARTICLE]` | `public/audio/guides/tts-research/vietnamese-tts-research/**`, `public/audio/audio-manifest.json` | Single pre-baked rebuild | Per Decision `A3`, rebuild ONLY `vietnamese-tts-research` upfront to `v2.3`; remaining 18 pre-baked articles stay legacy `v2.2`/`12.0s` until incrementally rebuilt. |

---

## 2. Call Tree (End-to-End Flows)

### 2A. Offline Pipeline Flow (`scripts/audio_pipeline/audio_pipeline/cli.py`)

```text
main() [cli.py:L448]
 ├── discover_markdown_articles() [cli.py:L38] (excludes "openspec", scrubs \x00 in RAM)
 ├── parse_markdown_file() [markdown_ast.py:L146]
 │     ├── Safe Pre-AST Currency Shield + MarkdownIt("gfm-like", dollarmath + container)
 │     ├── Assign Dual-ID pre-skip: b-NNNN-<hex6> / r-NNNN-<hex6>
 │     ├── Post-ID GFM column repair from raw tok.map (fixes papers/06 cols 5..7)
 │     └── Post-AST Hygiene (math_block tail, SRE, 10<sup>6</sup>, [UPPER_VAR], raw_text_for_tts)
 ├── rich_classifier.classify_and_score_blocks() [NEW: rich_classifier.py]
 │     ├── Rule A..G -> SKIP | READ_VERBATIM_CLEAN | VERBALIZE_STRUCTURED | SUMMARIZE_GIST | CONTEXTUAL_NARRATE
 │     └── ComplexityScorer (0..100) -> Tier 1 (25-90w) | Tier 2 (130-240w) | Tier 3 (250-450/550w)
 ├── S1+ Cohesive Anchoring & Mid-Sentence Table Guard [cli.py / rich_classifier.py]
 │     └── Strip glued "Table N:" on raw_text_for_tts -> select male_host vs female_narrator
 ├── split_blocks_into_parts() [135/145 WPM + pauses + 0.75m Part-0 <= 28.0m]
 ├── vocab_extractor.extract_vocab() [REUSE: strictly b-NNNN clean blocks] -> io_and_llm.invoke_chat_json()
 ├── apply_vocab_part_placement() [<= 28.5m] -> --dry-run-plan report & exit if flag set (FR-015)
 ├── can_resume_article() [verifies PIPELINE_VERSION=="v2.3", include_vocab, part_plan_hash, sha256]
 ├── BilingualPreprocessor.process_blocks_batch() [PROMPT_VERSION="v2.0" intact] -> io_and_llm.invoke_chat_json()
 └── rich_narrator.narrate_rich_blocks() [NEW: rich_narrator.py]
       ├── READ_VERBATIM_CLEAN cleaner (non-v2.0 or rich scripts)
       ├── ir_extractors.build_preaggregated_ir() [NEW, <=9,000c; batch_size=1 >5,500c]
       ├── math_verbalizer.verbalize_math() [NEW, ClearSpeak + trailing_prose]
       ├── io_and_llm.invoke_chat_json() [<untrusted_document_data>, 3-strike breaker] -> rich_v1 cache
       ├── deterministic_rich_fallback(IR) [offline / gate failure fallback]
       ├── RichVerificationGate + sanitizer.sanitize_vieneu_tts_text() + strip <=200c check
       └── Per-Part Execution Loop:
             ├── VieNeuSynthesizer [<=190c clause split + infer_batch + runtime Class-A unspace] -> unload()
             ├── KokoroEnSynthesizer [Track B am_adam 0.95x, CPU 0 MiB VRAM]
             ├── audio_stitcher.stitch_part_audio() [scipy BS.1770 LUFS -> 15ms cosine fade -> -62dBFS room-tone -> once/cue ffmpeg LRA=6.5]
             ├── assert total_part_ms <= 1_800_000 -> MmsForcedAligner (body/heading/callout/toc ONLY)
             ├── opus_packager.encode_wav_to_opus() + parse_ogg_opus_seek_index(bucket_seconds=4.0)
             └── io_and_llm.atomic_write_json() -> staging .cache/audio_pipeline/parts/ & audio-manifest.json
```

### 2B. VitePress Build & Browser Runtime Flow

```text
VitePress Build [config.mts: srcExclude += 'openspec/**']
 └── ttsBlockIdsPlugin() [.vitepress/plugins/tts-block-ids.ts]
       ├── 7 AST parity rules + RE_CALLOUT_PREFIX synced with Python
       ├── Emit data-tts-block="b-NNNN-..." / "r-NNNN-..." pre-skip
       ├── Wrap Mermaid <Suspense> & <mjx-container> in .tts-rich-block
       └── Post-ID GFM table repair (body_cols > header_cols -> colspan + missing <td>)

Browser Playback [TTSPlayer.vue]
 ├── Click .tts-rich-block (not interactive child / text selection) -> seekToBlock(blockId)
 ├── Pre-baked Stream [range-streamer.ts -> worklet-player.ts -> ring-buffer-processor.js]
 │     ├── Handles BOTH 12.0s legacy and 4.0s new seekIndex buckets
 │     ├── seekAndStream(targetMs): fetch 80ms RFC 7845 pre-roll -> trim -> 15ms GainNode fade-in
 │     ├── Play/Pause/Underrun: GainNode ramp + SoundTouch bypass@1.0x / seek re-init + 4-pt Hermite
 │     ├── syncPrebakedHighlight(): badge + (subCueIndex+1)/subCueTotal + block:'nearest' + outline
 │     └── 85% progress -> Preload Part k+1 manifest & initial byte chunk
 └── Live Fallback [text-extractor.ts -> EngineRouter]
       ├── FILTER_REJECT += mjx-assistive-mml, math; qualified <thead> summary (<=4 groups)
       └── Emit short 3-5w spoken notice for non-table .tts-rich-block + live-mode badge in UI
```

---

## 3. Blast Radius (4 Layers)

| Layer | Impacted Components & Files | Risk / Breakage Analysis | Mitigation / Verification |
|---|---|---|---|
| **1. Data & Storage Contracts** | `.cache/audio_pipeline/llm/` (`2,603` `v2.0` files), `.cache/audio_pipeline/rich/` (`rich_v1`), `.cache/audio_pipeline/vocab/`, `.cache/audio_pipeline/parts/` (new staging), `public/audio/audio-manifest.json` (`schemaVersion = "2.1"`, `PIPELINE_VERSION = "v2.3"`), `models.py` ↔ `.vitepress/tts/types.ts` | High if `PROMPT_VERSION` changes or cache writes are non-atomic or contain secrets (`FR-008`, `FR-014`). Medium on legacy vs new `.opus` seek buckets (`12.0s` vs `4.0s`). | Keep `PROMPT_VERSION = "v2.0"` and `vocab_v1` keys identical; isolate `rich_v1`; write all JSON via `io_and_llm.atomic_write_json`; keep `schemaVersion = "2.1"` backwards-compatible (`subCueIndex`/`subCueTotal`/`richMeta` optional). |
| **2. AST, Build & Pre-Baked Corpus** | `markdown_ast.py`, `tts-block-ids.ts`, `config.mts`, `81` target `.md` files (`0` source edits), `19` pre-baked audio bundles | Fixing `papers/06` GFM tables during AST tokenization would shift `b-NNNN` IDs on pre-baked articles. Hardcoded `assert len(parts) == 6` in `test_pipeline.py:410` & `test_integration_live.py:165` will break under calibrated `135/145 WPM` budget (`7+1` parts). | Apply GFM column repair strictly **after** `b-NNNN` hash emission (`b-0102-76ec19`); rebuild ONLY `guides/tts-research/vietnamese-tts-research` upfront (`A3`); update the 2 `papers/06` part-count test assertions explicitly. |
| **3. Offline Audio & GPU Runtime** | `cli.py`, `tts_engine.py`, `sanitizer.py`, `audio_stitcher.py`, `opus_packager.py`, `preprocessor.py`, `vocab_extractor.py`, `rich_narrator.py` | GTX 1650 `3.63 GiB` OOM or RSS `> 1.5 GiB` on long Tier 3 cues (`250–550w`); `<= 200c` VieNeu cutoff; `APITimeoutError` trip before fallback. | Enforce `<= 190c` clause splitting (`infer_batch`), flush `_fused`/`_graphs` + `cuda.synchronize()` in `unload()`, clear PCM arrays after Opus encode, assert `<= 1,800,000 ms`, fix `APITimeoutError` order in shared `io_and_llm.invoke_chat_json`. |
| **4. Browser UI & Audio Worklet** | `worklet-player.ts`, `ring-buffer-processor.js`, `TTSPlayer.vue`, `custom.css`, `text-extractor.ts` | Click-to-seek regressions on Mermaid links/copy buttons; layout shifts when `.tts-reading` uses `padding-left`; click artifacts or pitch wobble from `@soundtouchjs/audio-worklet` lack of `clear` on seek. | Guard `.tts-rich-block` click selector (`a, button, .copy, input, select` + text selection); swap `padding-left` → `outline`; apply `15 ms` `GainNode` fades, `80 ms` pre-roll, cubic Hermite, and `SoundTouch` bypass/re-init verified across `12.0s` & `4.0s` streams. |

---

## 4. Reuse Map (`REUSE` / `EXTEND` / `EXTRACT` / `NEW`)

| Classification | Symbol / Module | Current Location | Action & Rationale |
|---|---|---|---|
| **REUSE** | `VocabExtractor`, `KokoroEnSynthesizer`, Track B timings | `vocab_extractor.py`, `en_tts_engine.py`, `audio_stitcher.py` | Keep `am_adam`, `kokoro-onnx>=0.6.1`, `0.95x`, `vocab_v1`, `1100/750/400/1050/850 ms`; only restrict input to `b-NNNN`. |
| **REUSE** | `BilingualPreprocessor` `v2.0` prompt & cache key (`_cache_path`) | `preprocessor.py:L22, L97` | Keep `PROMPT_VERSION = "v2.0"` and cache hashing untouched (`0` invalidations of `2,603` files). |
| **REUSE** | `MmsForcedAligner` & `RangeStreamer` | `aligner.py`, `range-streamer.ts` | Skip rich/intro/vocab cues in `MMS_FA`; keep HTTP `206/200` streaming + `loadAudioManifest()`. |
| **REUSE** | `GlossaryBundle` / `shared/tts-glossary.json` | `glossary.py`, `shared/tts-glossary.json` | Keep unified lexicon (`vieneu_overrides`, `tech_dictionary`, `english_ipa_overrides`). |
| **EXTRACT** *(Rule: `>=80%` match / `>=3` places)* | `_strip_json_fences`, `_invoke_chat_json`, atomic `.json.tmp + os.replace()` writer | Duplicated across `preprocessor.py:L113-170, L226-241`, `vocab_extractor.py:L402-446, L780-810`, `opus_packager.py:L164-166`, plus new `rich_narrator.py` & `cli.py` staging (`5` call sites) | **Extract to `io_and_llm.py`**: unifies OpenAI chat JSON invocation (`APITimeoutError` before `APIConnectionError`, fallback model, 3-strike circuit breaker) + `atomic_write_json` (scrubs `api_key`, `base_url`, home paths). Impact: `<= 5` callers (`3` existing + `2` new) -> **Low/Safe impact**, preserves `v2.0` & `vocab_v1` cache schemas. |
| **EXTEND** | `markdown_ast.py` & `tts-block-ids.ts` | `markdown_ast.py`, `.vitepress/plugins/tts-block-ids.ts` | Add `EXCLUDE_DIRS` `"openspec"`, 7 parity rules, `RE_CALLOUT_PREFIX`, Dual-ID pre-skip, post-ID GFM column repair, Post-AST hygiene, `135/145 WPM` budgeting. |
| **EXTEND** | `models.py` & `.vitepress/tts/types.ts` | `models.py`, `.vitepress/tts/types.ts` | Add 9 rich `CueType`s, `subCueIndex`, `subCueTotal`, optional `richMeta` (`schemaVersion` stays `"2.1"`, `PIPELINE_VERSION = "v2.3"`). |
| **EXTEND** | `sanitizer.py`, `tts_engine.py`, `audio_stitcher.py`, `opus_packager.py`, `cli.py` | `scripts/audio_pipeline/audio_pipeline/` | Box-drawing strip, runtime Class-A unspacing, `<= 190c` GPU `infer_batch`, `_fused`/`_graphs` `unload()`, `scipy` BS.1770 LUFS, `15 ms` cosine fades, `-62 dBFS` room-tone, once/cue `LRA=6.5`, `4.0s` seek buckets, `S1+` Mid-Sentence Table Guard, `--rich-depth`, `--dry-run-plan`, staging `--resume`. |
| **EXTEND** | `text-extractor.ts`, `worklet-player.ts`, `ring-buffer-processor.js`, `TTSPlayer.vue`, `custom.css` | `.vitepress/` | `mjx-assistive-mml` filter, `<thead>` summary, dual `12s`/`4s` seek + `80 ms` pre-roll + `15 ms` `GainNode` + cubic Hermite + `SoundTouch` bypass/re-init + Part `k+1` preload, rich UI badges + click-to-seek + `block:'nearest'` + `outline`. |
| **NEW** | `rich_classifier.py`, `ir_extractors.py`, `math_verbalizer.py`, `rich_narrator.py` | `scripts/audio_pipeline/audio_pipeline/` | 4 clean Pure-Python modules implementing `Rule A..G` + `ComplexityScorer`, XSS-clean `PreAggregatedIR` (`<= 9,000c`), ClearSpeak math verbalizer, `Tier 1/2/3` narrator + `RichVerificationGate` + offline fallback. |

---

## 5. Context Snapshot

### Exact Signatures & Config Keys Used in Design/Tasks
- **Python Environment & Dependencies (`scripts/audio_pipeline/pyproject.toml`)**: `python >=3.12,<3.14`; add `"mdit-py-plugins>=0.4.0"`, `"beautifulsoup4>=4.12.0"`; run CLI with `HF_HUB_OFFLINE=1 .venv/bin/python -m audio_pipeline.cli ...`.
- **Node Environment (`package.json`)**: `node v26.14.0` (`node --test`), `vitepress ^1.6.4`, `markdown-it-mathjax3 ^4.3.2`, `vitepress-plugin-mermaid ^2.0.17`, `@soundtouchjs/audio-worklet ^2.1.1`, `ogg-opus-decoder ^1.7.5` (`0` new npm dependencies added).
- **Config / Environment Keys (`.env.example`)**: `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_FALLBACK_MODEL`, `AUDIO_CDN_BASE_URL`, `TTS_EN_ENGINE=kokoro`, `TTS_EN_VOICE=am_adam`; new CLI flags `--rich-depth {balanced,exhaustive}` (default `balanced`) and existing `--dry-run-plan`, `--resume`, `--article`, `--all`, `--no-llm`, `--include-vocab`.
- **Key Error & Verification Contracts**:
  - LLM invocation catches `APITimeoutError` *before* `APIConnectionError` (because `APITimeoutError` subclasses `APIConnectionError` in the OpenAI SDK), advances cleanly to `fallback_model`, and trips 3-strike `_circuit_open` to `deterministic_rich_fallback(IR)`.
  - Rich cues bypass `0.45x` prose ratio check (`preprocessor.py:L120`) and instead enforce `RichVerificationGate`: clause length `<= 200` stripped chars, provenance union `raw_cells ∪ verified_derived_numbers ∪ grounded_context_numbers` (`±1%` raw / `±5%` derived/context), zero `\u2500-\u259F`, zero XSS/prompt-injection directives, and `Tier 3` group coverage.
  - `schemaVersion` remains `"2.1"`; `ArticleManifestEntry.preprocessing_version` updates to `"v2.3"`; strict `--resume` validates `preprocessingVersion == "v2.3"`, `include_vocab`, `rich_depth`, `part_plan_hash`, and `.opus` `sha256` against `.cache/audio_pipeline/parts/`.
