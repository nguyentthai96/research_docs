# Service Structure — vietnamese-bilingual-tts-streaming

> **Target Codebase**: `../research_docs/` (VitePress `^1.6.4`, Vue 3, TypeScript, Node 24/26, Python 3.12)

## 1. Candidate Directories Scanned

| Directory | Vai trò hiện tại | Số lượng file chính |
|-----------|------------------|---------------------|
| `../research_docs/.vitepress/tts/` | Core TTS client library (types, router, 5 engines, preprocessing, IndexedDB cache) | 13 files |
| `../research_docs/.vitepress/theme/` | VitePress custom theme & `TTSPlayer.vue` UI | 6 files |
| `../research_docs/server/` | Local HTTP proxy cho Edge TTS (`edge-tts-proxy.{mjs,ts}`) & Python CLI wrapper (`tts_synthesize.py`) | 3 files |
| `../research_docs/api/` | Vercel Edge Runtime proxy (`api/tts.ts`) | 1 file |

## 2. Detailed File & Method Inventory

### A. TTS Core & Engines (`../research_docs/.vitepress/tts/`)
- `../research_docs/.vitepress/tts/types.ts`: Interfaces `TTSEngine` (L3), `TTSRequest` (L13), `TTSResult` (L21), `TTSVoice` (L29), `TTSConfig` (L41), `TextSegment` (L52), `TTSCacheEntry` (L59); Types `QualityPreference` (L37), `PlaybackState` (L39).
- `../research_docs/.vitepress/tts/engine-router.ts`: `EngineRouter` (L14) — `register()`, `getEngines()`, `getAllVoices()`, `selectEngine()` (L41), `synthesize()` (L59), `scoreEngine()` (L87), `qualityBonus()` (L125).
- `../research_docs/.vitepress/tts/engines/edge-tts.ts`: `EdgeTTSEngine` (L5) — `isAvailable()` (L16), `synthesize()` (L34).
- `../research_docs/.vitepress/tts/engines/vieneu.ts`: `VieNeuEngine` (L5) — gọi HTTP REST `${this.endpoint}/health` & `/synthesize` (`isAvailable()` L14, `synthesize()` L27).
- `../research_docs/.vitepress/tts/engines/kokoro-js.ts`: `KokoroJSEngine` (L5) — WebGPU/WASM `kokoro-js` (`isAvailable()` L13, `initialize()` L21, `synthesize()` L60, `audioToWavBlob()` L103).
- `../research_docs/.vitepress/tts/engines/piper-wasm.ts`: `PiperWASMEngine` (L5) — `@realtimex/piper-tts-web` (`isAvailable()` L12, `initialize()` L17, `synthesize()` L48).
- `../research_docs/.vitepress/tts/engines/web-speech.ts`: `WebSpeechEngine` (L5) — Browser `SpeechSynthesisUtterance` fallback (`isAvailable()` L9, `synthesize()` L13).

### B. Preprocessing & Caching (`../research_docs/.vitepress/tts/`)
- `../research_docs/.vitepress/tts/preprocessing/text-extractor.ts`: `extractReadableText()` (L11), `cleanText()` (L124), `mergeShortSegments()` (L154), `segmentsToFullText()` (L186).
- `../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts`: `TECH_DICTIONARY` (L4), `expandAbbreviations()` (L194).
- `../research_docs/.vitepress/tts/preprocessing/bilingual-handler.ts`: `handleBilingualText()` (L436), `isVietnameseWord()` (L489), `getBilingualStats()` (L502).
- `../research_docs/.vitepress/tts/preprocessing/normalizer.ts`: `sectionNumberToVietnamese()` (L10), `decimalToVietnamese()` (L23), `normalizeVietnamese()` (L43), `numberToVietnamese()` (L177).
- `../research_docs/.vitepress/tts/preprocessing/ssml-injector.ts`: `injectSSML()` (L9), `toPlainTextWithPauses()` (L43), `getHeadingBreak()` (L63), `escapeXml()` (L72).
- `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts`: `TTSCache` (L9) — `open()` (L17), `hash()` (L38), `get()` (L51), `put()` (L63), `getStats()` (L93), `clear()` (L103), `evictIfNeeded()` (L115), `getAll()` (L132).

### C. Theme UI & Backend Proxy
- `../research_docs/.vitepress/theme/index.ts`: Đăng ký `Layout` (L2, L9) và global component `TTSPlayer` (L4, L11).
- `../research_docs/.vitepress/theme/Layout.vue`: Nhúng `<TTSPlayer />` (L17) bên dưới `<Layout>`.
- `../research_docs/.vitepress/theme/components/TTSPlayer.vue`: Sticky player bar (~1108 dòng), `play()` (L154), `preprocessText()` (L186), `preloadNextSegment()` (L195), `readSegment()` (L227), `playAudio()` (L315), `pause()` (L358), `stop()` (L366), `skipForward()` (L380), `skipBackward()` (L391), `setSpeed()` (L402), `clearCache()` (L410), `highlightSegment()` (L417), `handleKeydown()` (L437).
- `../research_docs/server/edge-tts-proxy.mjs` & `server/edge-tts-proxy.ts`: HTTP proxy port `3100` gọi Python `edge-tts` (`server/tts_synthesize.py`) với retry 3 lần và memory cache.
- `../research_docs/api/tts.ts`: Vercel Edge handler (`export default async function handler(req)` L25) phục vụ `/health` và `/synthesize`.

## 3. Structural Gap cho Tính năng Mới
- **NOT DETECTED**: Chưa có offline batch Python pipeline (`scripts/audio_pipeline/` hoặc `audio-pipeline/`), chưa có VitePress remark/markdown plugin gắn `data-tts-block` (`blockId`), chưa có `public/audio/` hoặc manifest tĩnh (`audio-manifest.json` v2.1), chưa có Web Worker / `AudioWorklet` Ogg Opus streaming player.

## 4. Change Impact Map (`EXTEND-SPLIT`)

| Component / File | Action | Details |
|------------------|--------|---------|
| `../research_docs/.gitignore` | `[MODIFY]` | Bổ sung `.env`, `.env.*`, `!.env.example` (fix lỗ hổng bảo mật hiện hữu) |
| `../research_docs/.env.example` | `[ADD]` | Template biến môi trường (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `AUDIO_CDN_BASE_URL`) |
| `../research_docs/scripts/audio_pipeline/` | `[ADD]` | Offline Python 3.12 (`uv`) pipeline: Markdown AST (`<=30m` H2 split), LLM + Contextual Glossary, NLP Fallback, `intro_dialogue`, `VieNeu-TTS-v3-Turbo`, `MMS_FA`, two-pass `-16 LUFS`, Opus + `seek-index.json` + `timestamps.json` + `audio-manifest.json` v2.1 |
| `../research_docs/.vitepress/config.mts` | `[MODIFY]` | Đăng ký VitePress `data-tts-block` markdown plugin & Vite Worker / SSR build guard |
| `../research_docs/.vitepress/plugins/tts-block-ids.ts` | `[ADD]` | Remark/Markdown-it plugin gắn `data-tts-block` khớp 1:1 với Python AST |
| `../research_docs/.vitepress/tts/streaming/*` | `[ADD]` | `RangeStreamer`, `OpusDecoderWorker` (`ogg-opus-decoder`), `AudioWorklet` + `@soundtouchjs/audio-worklet`, Manifest v2.1 loader (`parts[]`, `intro_dialogue` `blockId: null`) |
| `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | `[MODIFY]` | UI chọn `Part 1..N`, badge `intro_dialogue`, click-to-seek, auto-scroll highlight, fallback `EngineRouter` |
| `../research_docs/.vitepress/tts/engine-router.ts` & `engines/*` | `[REUSE]` | Giữ nguyên làm fallback live khi bài chưa có pre-baked audio hoặc lỗi stream |
| `../research_docs/.vitepress/tts/preprocessing/{tech-dictionary,bilingual-handler,normalizer}.ts` | `[REUSE]` | Tái sử dụng bộ từ điển & quy tắc chuẩn hóa làm baseline cho Contextual Glossary & NLP fallback |
| `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` | `[MODIFY]` | Mở rộng / song hành LRU cache byte-range Opus & manifest |

## 5. Exploration Confidence Score

| Context File | Trọng số | Điểm | Ghi chú bằng chứng |
|--------------|----------|------|--------------------|
| `base_class_map.md` | 0.30 | 95 | Xác định đủ `TTSEngine` + 5 implementations + `EngineRouter` + `TTSCache` + không có Python ABC |
| `service_structure.md` | 0.25 | 95 | Liệt kê 100% file & dòng thực tế của `.vitepress/tts/`, `theme/`, `server/`, `api/` |
| `integration_map.md` | 0.20 | 95 | Xác định VitePress `base`, GH Pages CI, `.env` security gap, API endpoints, IndexedDB |
| `dto_pattern.md` | 0.15 | 95 | Xác minh 7 interfaces/types + 3 proxy endpoints + đề xuất Schema v2.1 |
| `error_pattern.md` | 0.10 | 90 | Xác minh retry, circuit-breaker `initFailed`, fallback loop, gaps |
| **Weighted Total** | **1.00** | **94.5 / 100** | High confidence — sẵn sàng vào `/wf_openspec` |
