# Base Class Map — vietnamese-bilingual-tts-streaming

> **Change Type**: `EXTEND-SPLIT` (mở rộng kiến trúc TTS sẵn có trong `../research_docs/` kết hợp bổ sung offline Python batch pipeline mới)
> **Scope Target**: `../research_docs/.vitepress/tts/`, `../research_docs/.vitepress/theme/`, `../research_docs/server/`, `../research_docs/api/`

## 1. Detected Base Interfaces & Abstract Contracts (TypeScript)

| Symbol | Kind | File | Line | Vai trò |
|--------|------|------|------|---------|
| `TTSEngine` | `export interface` | `../research_docs/.vitepress/tts/types.ts` | L3–L11 | Strategy contract chuẩn cho mọi TTS engine (`name`, `type`, `isAvailable()`, `synthesize()`, `getVoices()`, `getEstimatedLatency()`) |
| `TTSRequest` | `export interface` | `../research_docs/.vitepress/tts/types.ts` | L13–L19 | Input DTO chuẩn gửi vào `TTSEngine.synthesize()` |
| `TTSResult` | `export interface` | `../research_docs/.vitepress/tts/types.ts` | L21–L27 | Output DTO trả về `Blob` audio kèm `format`, `duration`, `engine`, `cached` |
| `TTSVoice` | `export interface` | `../research_docs/.vitepress/tts/types.ts` | L29–L35 | Metadata giọng đọc (`id`, `name`, `lang`, `gender`, `engine`) |

## 2. Concrete Strategy Implementations (`implements TTSEngine`)

```
TTSEngine (interface — ../research_docs/.vitepress/tts/types.ts:L3)
├── EdgeTTSEngine       (../research_docs/.vitepress/tts/engines/edge-tts.ts:L5)      [type: 'cloud']
├── VieNeuEngine        (../research_docs/.vitepress/tts/engines/vieneu.ts:L5)        [type: 'server']
├── KokoroJSEngine      (../research_docs/.vitepress/tts/engines/kokoro-js.ts:L5)     [type: 'browser']
├── PiperWASMEngine     (../research_docs/.vitepress/tts/engines/piper-wasm.ts:L5)    [type: 'browser']
└── WebSpeechEngine     (../research_docs/.vitepress/tts/engines/web-speech.ts:L5)    [type: 'browser']
```

## 3. Orchestration, Caching & Utility Classes

| Class / Component | Pattern | File | Line | Ghi chú kế thừa / tái sử dụng |
|-------------------|---------|------|------|-------------------------------|
| `EngineRouter` | Router / Fallback Chain | `../research_docs/.vitepress/tts/engine-router.ts` | L14 | Xếp hạng engine theo `scoreEngine()` + `qualityBonus()` và fallback tuần tự khi lỗi |
| `TTSCache` | Repository / LRU Cache (IndexedDB) | `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` | L9 | Lưu/đọc/evict segment `Blob` audio theo SHA hash; có thể giữ lại hoặc mở rộng để cache Range chunk Opus / decoded cache |
| `TTSPlayer.vue` | Vue 3 SFC Stateful Controller | `../research_docs/.vitepress/theme/components/TTSPlayer.vue` | L1–L1108 | Khởi tạo router, gọi DOM extractor + preprocessing, điều phối phát audio & highlight DOM |

## 4. Python Base Classes

- **NOT DETECTED**: `../research_docs/server/tts_synthesize.py` chỉ chứa 1 hàm module-level `async def synthesize(text: str, voice: str, rate: str, output: str) -> None` (L11), chưa có abstract class hay pipeline stage interface nào. Toàn bộ Python offline pipeline (`audio-pipeline` gồm LLM/NLP preprocessing, `VieNeu-TTS-v3-Turbo`, Forced Aligner, LUFS stitching, Opus + seek-index/timestamps builder) sẽ được thiết kế mới theo mô hình modular stage contracts.

## 5. Extension Strategy (`EXTEND-SPLIT`)

1. **Giữ & Tái sử dụng trực tiếp**: `TECH_DICTIONARY` / `expandAbbreviations()` (`tech-dictionary.ts:L194`), `extractReadableText()` (`text-extractor.ts:L11`), `normalizeVietnamese()` (`normalizer.ts:L43`), `handleBilingualText()` (`bilingual-handler.ts:L436`) làm nền tảng từ điển ban đầu để đồng bộ sang offline Python contextual glossary.
2. **Mở rộng Frontend Player**: Thêm nhánh ưu tiên **Pre-baked Opus Streaming** (đọc `audio-manifest.json` v2.1 → `seek-index.json` + HTTP `Range` stream → Web Worker `ogg-opus-decoder` → `AudioWorklet` + `@soundtouchjs/audio-worklet`) vào `TTSPlayer.vue` / `EngineRouter`, fallback về `EngineRouter` live synthesis khi bài viết chưa pre-bake audio hoặc offline/missing asset.
