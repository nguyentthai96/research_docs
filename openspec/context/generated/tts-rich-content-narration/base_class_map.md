# Base Class Map — tts-rich-content-narration

_Generated: 2026-12-23 | Services: `scripts/audio_pipeline/`, `.vitepress/tts/`, `.vitepress/plugins/`, `.vitepress/theme/`, `shared/`_

## Controller

- `TTSPlayer.vue` — `.vitepress/theme/components/TTSPlayer.vue` (Vue 3 SFC stateful playback controller: `play()`, `startPrebakedPart()`, `syncPrebakedHighlight()`, `handleDocBlockClick()`, `skipForward()`, `skipBackward()`, `formatSpeakerLabel()`)
- `main()` / `process_article()` — `scripts/audio_pipeline/audio_pipeline/cli.py:L140, L448` (Python CLI orchestration entrypoint; module-level functions, no controller base class)

## Handler

- `ttsBlockIdsPlugin(md: MarkdownIt)` — `.vitepress/plugins/tts-block-ids.ts:L67` (Markdown-it core ruler `tts_block_ids` + `table_open` renderer override)
- `extractReadableText(container: HTMLElement)` — `.vitepress/tts/preprocessing/text-extractor.ts:L11` (Live browser fallback `TreeWalker` DOM extractor)
- `parse_markdown_file(md_path: Path)` / `split_blocks_into_parts(...)` — `scripts/audio_pipeline/audio_pipeline/markdown_ast.py:L146, L359` (Python Markdown AST & H2 partitioner)
- `BilingualPreprocessor` — `scripts/audio_pipeline/audio_pipeline/preprocessor.py:L81` (LLM/cache/NLP text normalizer)
- `VocabExtractor` — `scripts/audio_pipeline/audio_pipeline/vocab_extractor.py:L302` (Track B glossary extractor)

## Factory / Strategy Contracts (`TTSEngine`)

- `TTSEngine` (`export interface`) — `.vitepress/tts/types.ts:L3-L11`
  - `EdgeTTSEngine` (`implements TTSEngine`, `type: 'cloud'`) — `.vitepress/tts/engines/edge-tts.ts:L5`
  - `VieNeuEngine` (`implements TTSEngine`, `type: 'server'`) — `.vitepress/tts/engines/vieneu.ts:L5`
  - `KokoroJSEngine` (`implements TTSEngine`, `type: 'browser'`) — `.vitepress/tts/engines/kokoro-js.ts:L5`
  - `PiperWASMEngine` (`implements TTSEngine`, `type: 'browser'`) — `.vitepress/tts/engines/piper-wasm.ts:L5`
  - `WebSpeechEngine` (`implements TTSEngine`, `type: 'browser'`) — `.vitepress/tts/engines/web-speech.ts:L5`
- `EngineRouter` — `.vitepress/tts/engine-router.ts:L14` (Scores and selects available `TTSEngine` implementations with fallback loop)

## Client / Gateway / Streaming Wrappers

- `PrebakedStreamController` — `.vitepress/tts/streaming/worklet-player.ts:L17` (Orchestrates `RangeStreamer`, `opus-worker.ts`, `PcmRingBufferProcessor`, and `@soundtouchjs/audio-worklet`)
- `RangeStreamer` — `.vitepress/tts/streaming/range-streamer.ts:L48` (HTTP `206` Range fetcher & `SeekIndex` binary search)
- `TTSCache` — `.vitepress/tts/cache/indexeddb-cache.ts:L17` (IndexedDB store for live segment blobs & Opus byte ranges)
- `VieNeuSynthesizer` — `scripts/audio_pipeline/audio_pipeline/tts_engine.py:L44` (Standalone Python wrapper for `vieneu` CUDA / CPU ONNX `fp32`; no ABC parent)
- `KokoroEnSynthesizer` — `scripts/audio_pipeline/audio_pipeline/en_tts_engine.py:L56` (Standalone Python wrapper for `kokoro_onnx` CPU + `soxr` `24k→48k`; no ABC parent)
- `MmsForcedAligner` — `scripts/audio_pipeline/audio_pipeline/aligner.py:L40` (Standalone Python wrapper for `torchaudio.pipelines.MMS_FA` CUDA forced aligner; no ABC parent)

## NOT DETECTED

- Python abstract base classes (`ABC`, `Protocol`, `BaseModel`, `Base*` inheritance) in `scripts/audio_pipeline/audio_pipeline/` — **NOT DETECTED** (uses standalone classes, `@dataclass` contracts, and module functions)
- Repository / Factory classes (`class *Repository`, `class *Factory`) in `scripts/audio_pipeline/` or `.vitepress/tts/` — **NOT DETECTED**
- Java/Spring patterns (`BaseController`, `BaseHandler`, `IAgw*Client`) — **NOT DETECTED** (Python + TypeScript/Vue repository)
