# Integration Map — tts-rich-content-narration

_Generated: 2026-12-23_

## OpenAI-Compatible LLM API (Offline Preprocessing & Vocab Extraction)

- Client: `openai.OpenAI` instantiated in `BilingualPreprocessor.__init__()` (`scripts/audio_pipeline/audio_pipeline/preprocessor.py:L92-L95`) and `VocabExtractor.__init__()` (`scripts/audio_pipeline/audio_pipeline/vocab_extractor.py:L320-L327`)
- Protocol: HTTPS Chat Completions JSON API (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_FALLBACK_MODEL`, `OPENAI_BATCH_MODEL` loaded from `.env` / `.env.local` via `python-dotenv`)
- Request: `messages=[system, user]` JSON strings (`temperature=0.1` in `preprocessor.py:L146`; `temperature=0.2` in `vocab_extractor.py:L418`)
- Response: JSON strings stripped of markdown fences (`_strip_json_fences`) parsed into `{"tts_text": ...}` / `{"items": [...]}` / `{"terms": [...]}`

## Local Neural & Binary Audio Subprocesses (Python CLI)

- **VieNeu-TTS-v3-Turbo**: `vieneu.Vieneu` wrapped by `VieNeuSynthesizer` (`scripts/audio_pipeline/audio_pipeline/tts_engine.py:L44-L107`) — CUDA (`max_batch_size=8`) or CPU ONNX (`precision="fp32"`).
- **Kokoro ONNX (`en-US`)**: `kokoro_onnx.Kokoro` + `soxr.resample(..., 24_000, 48_000, quality="VHQ")` wrapped by `KokoroEnSynthesizer` (`scripts/audio_pipeline/audio_pipeline/en_tts_engine.py:L13, L56-L199`) — weights in `.cache/audio_pipeline/kokoro/` (downloaded from `KOKORO_RELEASE_BASE` L17 only if missing; respects `HF_HUB_OFFLINE=1`).
- **MMS Forced Aligner**: `torchaudio.pipelines.MMS_FA` wrapped by `MmsForcedAligner` (`scripts/audio_pipeline/audio_pipeline/aligner.py:L40-L133`) — CUDA/CPU chunked alignment.
- **FFmpeg Subprocesses**: `subprocess.run(["ffmpeg", ...])` in `audio_stitcher.py:L97, L122, L185` (`alimiter` + 2-pass `loudnorm` `-16.0 LUFS` / `atempo=1.200`) and `opus_packager.py:L18` (`libopus` 24/32 kbps VBR).

## VitePress Build, Mermaid & MathJax Markdown Pipeline

- Config: `.vitepress/config.mts:L5-L70` (`withMermaid`, `base: '/research_docs/'`, `srcExclude: ['docs/**', 'scripts/**', 'shared/**']`, `markdown: { math: true, config: (md) => md.use(ttsBlockIdsPlugin) }`)
- Block Parity Hook: `ttsBlockIdsPlugin` (`.vitepress/plugins/tts-block-ids.ts:L67`) mutates `markdown-it` tokens with `data-tts-block` (`b-NNNN-<hex6>`)
- Packages (`package.json`): `vitepress ^1.6.4`, `vitepress-plugin-mermaid ^2.0.17`, `mermaid ^11.17.2`, `markdown-it-mathjax3 ^4.3.2`

## Client Streaming, IndexedDB & Live TTS Fallback

- HTTP Range Streaming: `loadAudioManifest()` & `RangeStreamer` (`.vitepress/tts/streaming/range-streamer.ts:L26, L48`) fetching `/research_docs/audio/audio-manifest.json`, `.seek.json`, `.timestamps.json`, and `Range: bytes=start-end` (`206` with `200` full-buffer fallback)
- Web Worker & AudioWorklet: `Worker` (`opus-worker.ts`, `ogg-opus-decoder`) + `AudioWorkletNode` (`ring-buffer-processor.js`) + `@soundtouchjs/audio-worklet` orchestrated by `PrebakedStreamController` (`.vitepress/tts/streaming/worklet-player.ts:L17`)
- Browser Cache: `TTSCache` (`.vitepress/tts/cache/indexeddb-cache.ts:L17`, IndexedDB store)
- Live Fallback Engines: `EngineRouter` (`.vitepress/tts/engine-router.ts:L14`) routing across `EdgeTTSEngine` (`${proxyUrl}/health`, `/synthesize`), `VieNeuEngine` (`${endpoint}/health`, `/synthesize`), `KokoroJSEngine`, `PiperWASMEngine`, and `WebSpeechEngine`

## Shared Glossary & Local Cache Filesystem

- Single Source of Truth: `shared/tts-glossary.json` loaded by `load_glossary()` (`scripts/audio_pipeline/audio_pipeline/glossary.py:L30`)
- Cache Directories: `.cache/audio_pipeline/llm/` (`PROMPT_VERSION = "v2.0"`), `.cache/audio_pipeline/vocab/` (`vocab_v1`), `.cache/audio_pipeline/kokoro/`

## NOT DETECTED

- Relational DB / ORM (`SQLAlchemy`, `Prisma`, `TypeORM`, `django.db`), Message Brokers (`Kafka`, `RabbitMQ`, `Celery`), Redis clients (`redis`) in `scripts/audio_pipeline/` or `.vitepress/tts/` — **NOT DETECTED**
- Dedicated rich-content cache (`.cache/audio_pipeline/rich/`) and per-part staging checkpoint (`.cache/audio_pipeline/parts/`) — **NOT DETECTED** (planned in `tts-rich-content-narration`)
