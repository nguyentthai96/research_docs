# Service Structure — tts-rich-content-narration

_Generated: 2026-12-23_

## scripts/audio_pipeline (`audio_pipeline` Python 3.12+ Package)

### Detected Packages & Modules

- `scripts/audio_pipeline/pyproject.toml`: Package `research-docs-audio-pipeline` (`requires-python = ">=3.12,<3.14"`, `hatchling`, `pytest`), CLI script `research-audio = "audio_pipeline.cli:main"`.
- `scripts/audio_pipeline/audio_pipeline/cli.py`: `PIPELINE_VERSION = "v2.2"`, `EXCLUDE_DIRS` (L35), `discover_markdown_articles()` (L38), `can_resume_article()` (L69), `apply_vocab_part_placement()` (L99), `process_article()` (L140), `main()` (L448).
- `scripts/audio_pipeline/audio_pipeline/models.py`: Dataclasses & type aliases (`SpeakerRole`, `BlockRole`, `CueType`, `ArticleBlock`, `VocabEntry`, `VocabCueMeta`, `PartPlan`, `UtteranceSpec`, `AlignedWord`, `TimestampCue`, `SeekPoint`, `AudioPartMeta`, `ArticleManifestEntry`).
- `scripts/audio_pipeline/audio_pipeline/markdown_ast.py`: `fnv1a_hex6()` (L37), `slugify_heading()` (L46), `normalize_block_text()` (L54), `strip_frontmatter()` (L64), `_strip_vitepress_containers()` (L77), `_assign_role_and_speaker()` (L126), `parse_markdown_file()` (L146), `split_blocks_into_parts()` (L359).
- `scripts/audio_pipeline/audio_pipeline/preprocessor.py`: `PROMPT_VERSION = "v2.0"` (L22), `PreprocessConfig` (L45), `BilingualPreprocessor` (L81), `_is_valid_tts_text()` (`0.45x` check, L120).
- `scripts/audio_pipeline/audio_pipeline/sanitizer.py`: `_int_to_vi()` (L139), `strip_decorative_symbols()` (L183), `_expand_digits_in_en_segment()` (L202), `_clean_en_inner()` (L227), `sanitize_vieneu_tts_text()` (L293).
- `scripts/audio_pipeline/audio_pipeline/nlp_fallback.py`: `is_english_token()` (L71), `_apply_contextual_glossary()` (L92), `normalize_bilingual_fallback()` (L107).
- `scripts/audio_pipeline/audio_pipeline/glossary.py`: `GlossaryBundle` (L13), `default_glossary_path()` (L24), `load_glossary()` (L30).
- `scripts/audio_pipeline/audio_pipeline/intro_generator.py`: `IntroTurn` (L30), `generate_intro_dialogue()` (L40), `_fallback_intro_turns()` (L137).
- `scripts/audio_pipeline/audio_pipeline/vocab_extractor.py`: `VocabExtractor` (L302) using `.cache/audio_pipeline/vocab/` (`vocab_v1`).
- `scripts/audio_pipeline/audio_pipeline/tts_engine.py`: `cpu_supports_vnni()` (L15), `free_cuda()` (L26), `VieNeuSynthesizer` (L44).
- `scripts/audio_pipeline/audio_pipeline/en_tts_engine.py`: `KokoroEnSynthesizer` (L56) with `.cache/audio_pipeline/kokoro/`.
- `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`: `StitchedSegment` (L23), `normalize_utterance_two_pass()` (L69), `pause_ms_between()` (L202), `stitch_vocab_item()` (L237), `stitch_part_audio()` (L311).
- `scripts/audio_pipeline/audio_pipeline/aligner.py`: `strip_markup_words()` (L19), `to_mms_roman()` (L32), `MmsForcedAligner` (L40).
- `scripts/audio_pipeline/audio_pipeline/opus_packager.py`: `encode_wav_to_opus()` (L16), `parse_ogg_opus_seek_index()` (L33), `write_timestamps_json()` (L115), `sha256_file()` (L127), `update_audio_manifest()` (L136).
- `scripts/audio_pipeline/tests/`: `test_pipeline.py`, `test_integration_live.py`.

### Not Found

- Standard layered packages (`controller/`, `handler/`, `factory/`, `entity/`, `repository/`) — **NOT DETECTED** (flat functional module layout under `audio_pipeline/`).

### Naming Convention

- Python files: `snake_case.py`; classes: `PascalCase`; private helpers: `_leading_snake_case`.
- Shared data/cache: `shared/tts-glossary.json`; `.cache/audio_pipeline/{llm,vocab,kokoro}/`.

---

## .vitepress (VitePress ^1.6.4 Frontend, Plugins & Streaming)

### Detected Packages & Modules

- `.vitepress/config.mts`: VitePress `withMermaid(defineConfig(...))` (`base: '/research_docs/'`, `srcExclude`, `markdown: { math: true, config: (md) => md.use(ttsBlockIdsPlugin) }`, `vite` worker & SSR config).
- `.vitepress/plugins/tts-block-ids.ts`: `fnv1aHex6()` (L23), `ttsBlockIdsPlugin()` (L67).
- `.vitepress/tts/types.ts`: Schema `v2.1` & engine interfaces (`CueType`, `SpeakerRole`, `AudioManifestV21`, `TimestampCue`, `VocabCueMeta`).
- `.vitepress/tts/engine-router.ts` & `.vitepress/tts/engines/*.ts`: `EngineRouter` + 5 live fallback engines (`edge-tts.ts`, `vieneu.ts`, `kokoro-js.ts`, `piper-wasm.ts`, `web-speech.ts`).
- `.vitepress/tts/preprocessing/*.ts`: `text-extractor.ts`, `tech-dictionary.ts`, `bilingual-handler.ts`, `normalizer.ts`, `ssml-injector.ts`.
- `.vitepress/tts/streaming/*.ts,js`: `range-streamer.ts`, `opus-worker.ts`, `ring-buffer-processor.js`, `worklet-player.ts`.
- `.vitepress/tts/cache/indexeddb-cache.ts`: `TTSCache` (`StreamCacheEntry` + `TTSCacheEntry`).
- `.vitepress/theme/`: `TTSPlayer.vue` (1,664 lines), `custom.css` (`.tts-reading` at L408-419), `index.ts`, `Layout.vue`.

### Not Found

- JS unit test runner (`vitest` / `jest`) in `package.json` — **NOT DETECTED** (environment uses Node `v26.14.0` built-in `node --test`).
- `openspec` exclusion in `cli.py:35` (`EXCLUDE_DIRS`) and `.vitepress/config.mts:13` (`srcExclude`) — **NOT DETECTED** (must be added in implementation).

### Naming Convention

- TypeScript/CSS modules: `kebab-case.ts` / `kebab-case.css`; Vue components: `PascalCase.vue`; interfaces/types: `PascalCase`; functions/fields: `camelCase`.
