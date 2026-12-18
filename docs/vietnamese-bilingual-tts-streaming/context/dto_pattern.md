# DTO & Contract Patterns — vietnamese-bilingual-tts-streaming

> **Scope**: Cấu trúc Request/Response, TypeScript Interfaces & Payload Serialization hiện hữu trong `../research_docs/` và hợp đồng nâng cấp Schema v2.1.

## 1. TypeScript Client Interfaces (`../research_docs/.vitepress/tts/types.ts`)

| Interface / Type | Lines | Fields chính |
|------------------|-------|--------------|
| `TTSEngine` | L3–L11 | `readonly name: string`, `readonly type: 'cloud' \| 'browser' \| 'server'`, `isAvailable()`, `synthesize(TTSRequest)`, `getVoices()`, `getEstimatedLatency()` |
| `TTSRequest` | L13–L19 | `text: string`, `voice?: string`, `speed?: number`, `format?: 'mp3' \| 'wav'`, `ssml?: boolean` |
| `TTSResult` | L21–L27 | `audio: Blob`, `format: 'mp3' \| 'wav'`, `duration: number`, `engine: string`, `cached: boolean` |
| `TTSVoice` | L29–L35 | `id: string`, `name: string`, `lang: 'vi-VN' \| 'en-US'`, `gender: 'female' \| 'male'`, `engine: string` |
| `TTSConfig` | L41–L50 | `quality: QualityPreference`, `enableVieNeu: boolean`, `vieneuEndpoint?: string`, `edgeTtsProxy: string`, `enablePreload: boolean`, `cacheMaxSizeMB: number`, `defaultSpeed: number`, `defaultVoice?: string` |
| `TextSegment` | L52–L57 | `type: 'heading' \| 'paragraph'`, `level?: number`, `text: string`, `element: HTMLElement` |
| `TTSCacheEntry` | L59–L67 | `hash: string`, `audio: Blob`, `engine: string`, `voice: string`, `speed: number`, `timestamp: number`, `sizeBytes: number` |

- Internal interface tại `../research_docs/.vitepress/tts/engine-router.ts:L5`: `EngineEntry { engine: TTSEngine; available: boolean; score: number }`.

## 2. Existing HTTP API Payloads

| Endpoint | Request DTO / Query | Response DTO / Media | File |
|----------|---------------------|----------------------|------|
| `GET /health` | — | JSON `{ status: 'ok', engine: 'edge-tts' \| 'edge-tts-python', timestamp? }` | `api/tts.ts:L39`, `server/edge-tts-proxy.{ts,mjs}` |
| `GET /voices` | — | JSON `{ voices: [{ id, name, lang, gender }] }` | `server/edge-tts-proxy.ts:L55`, `edge-tts-proxy.mjs:L134` |
| `POST /synthesize` | JSON `{ text: string (<=5000 chars), voice?: string, rate?: string, ssml?: boolean }` | Binary `audio/mpeg` (`Cache-Control: public, max-age=86400`, optional `X-TTS-Cache: hit`) | `api/tts.ts:L43-86`, `server/edge-tts-proxy.mjs:L170-230` |

## 3. Serialization & Validation Conventions

- **JSON Serialization**: Tiêu chuẩn camelCase cho TypeScript interfaces (`sizeBytes`, `cacheMaxSizeMB`, `enablePreload`) và JSON APIs.
- **Validation**: Manual inline length guard (`!text`, `text.length > 5000`) trong HTTP handlers (`api/tts.ts:L49`, `server/edge-tts-proxy.ts:L71,78`, `edge-tts-proxy.mjs:L177,182`). **NOT DETECTED**: Chưa dùng `zod` hay schema validator formal nào trong `../research_docs/`.
- **Cache Hashing**: SHA hash tạo key `hash(text, voice, speed)` trong `TTSCache.hash()` (`indexeddb-cache.ts:L38`).

## 4. Planned Schema Extensions (Audio Manifest v2.1)

Để hỗ trợ tách part `<= 30 phút` cho 10 bài dài (tổng 101 parts trên 80 bài) và intro đối thoại 2 giọng ở đầu bài, hợp đồng JSON mới (`audio-manifest.json` v2.1, `seek-index.json`, `timestamps.json`) tuân theo camelCase JSON của `types.ts`:
- `audio-manifest.json` (`schemaVersion: "2.1"`): hỗ trợ `baseUrl` (local `/research_docs/audio/` hoặc R2), `articles[slug]` chứa `totalDurationMs`, `partCount`, và `parts[]` (`partIndex`, `title`, `h2Range`, `audioUrl`, `seekIndexUrl`, `timestampsUrl`, `durationMs`, `bytes`, `sha256`).
- `timestamps.json`: chứa danh sách `cues[]` với `cueId`, `blockId: string | null` (`null` cho cue mở đầu `type: "intro_dialogue"`), `type` (`"intro_dialogue" | "heading" | "callout" | "body"`), `voiceRole` (`"male_host" | "female_narrator"`), `startMs`, `endMs`, và `words[]` nếu align được.
- `seek-index.json`: bảng ánh xạ `frame/granule/timeMs → byteOffset, byteLength` (kèm `opusHeadBytes` / `initRange`) để Worker tải HTTP `Range: bytes=start-end` không giật.
