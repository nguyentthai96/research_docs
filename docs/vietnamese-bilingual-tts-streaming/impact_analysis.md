# Impact Analysis: vietnamese-bilingual-tts-streaming

_Generated: 2026-12-17_
> **Note về đường dẫn**: Tuân thủ quy tắc dự án (`first-rules.md`), toàn bộ liên kết file bên dưới dùng **đường dẫn tương đối** tính từ workspace root của `edumathmind` trỏ tới repo đích `../research_docs/`.

---

## 1. Core Files — NƠI SỬA

| # | File | Line Range | Chức năng |
|---|------|-----------|-----------|
| 1 | [TTSPlayer.vue](../../../../research_docs/.vitepress/theme/components/TTSPlayer.vue#L1-L678) | L1–L110, L154–L357, L472–L678 | Mở rộng player theo chế độ **Pre-baked Opus Streaming** ưu tiên (manifest v2.1 `parts[]`, `intro_dialogue` `blockId: null`, Worker/AudioWorklet seek), fallback về `EngineRouter` |
| 2 | [config.mts](../../../../research_docs/.vitepress/config.mts#L1-L60) | L1–L60 | Đăng ký VitePress Markdown plugin (`data-tts-block`), cấu hình `vite.worker` / `ssr.noExternal` tránh crash khi `vitepress build` SSR |
| 3 | [types.ts](../../../../research_docs/.vitepress/tts/types.ts#L3-L67) | L3–L67 | Bổ sung TypeScript interfaces cho `AudioManifestV21`, `AudioPart`, `SeekIndex`, `TimestampCue` (`type: 'intro_dialogue' \| ...`, `blockId: string \| null`) |
| 4 | [indexeddb-cache.ts](../../../../research_docs/.vitepress/tts/cache/indexeddb-cache.ts#L9-L142) | L9–L142 | Mở rộng LRU store (hoặc keyspace tách biệt) để cache metadata `manifest`/`seek-index`/`timestamps` và `.opus` byte chunks trong ngưỡng `cacheMaxSizeMB` |
| 5 | [tech-dictionary.ts](../../../../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts#L4-L209) | L4–L209 | Trích xuất dữ liệu từ điển sang JSON dùng chung (`tts-glossary.json`) để cả JS fallback và Python offline pipeline đọc cùng nguồn |
| 6 | [.gitignore](../../../../research_docs/.gitignore#L1-L22) | L1–L22 | Bổ sung `.env`, `.env.*`, `!.env.example` (hiện đang thiếu dù `.env` đã tồn tại trên đĩa) |
| 7 | [package.json](../../../../research_docs/package.json#L1-L35) | L1–L35 | Bổ sung dependencies frontend (`ogg-opus-decoder`, `@soundtouchjs/audio-worklet`) và scripts chạy pipeline Python (`audio:build`) |

---

## 2. Call Tree — LOGIC CẦN SỬA

#### `TTSPlayer.vue` (`play()`, `watch(relativePath)`, `seekToBlock()`) (L91–L409)

```text
⟶ onPageChange / watch(() => page.value.relativePath) (L91)
├── Reset player state + hủy Worker/RangeAbortController hiện tại
└── fetchManifestPart(slug, partIndex=0)  // ← mới: đọc /research_docs/audio/audio-manifest.json (v2.1)
    ├── manifest hit (has pre-baked parts[]) → prebakedMode = true (load parts[] selector nếu > 1 part)
    └── manifest miss / 404 → prebakedMode = false (dùng EngineRouter live fallback)

⟶ play() (L154)
├── prebakedMode === true?
│   └── PrebakedStreamController.start(partMeta, startTimeMs)  // ← Worker + Worklet mới
│       ├── Fetch seek-index.json + timestamps.json (check IndexedDB LRU trước)
│       ├── Fetch Range header (OpusHead/OpusTags) + prefetch chunk đầu (15–30s)
│       ├── OpusDecoderWorker.postMessage(opusPages) → RingBuffer → AudioWorklet (@soundtouchjs)
│       ├── onCueChange(cue):
│       │   ├── cue.blockId === null (intro_dialogue) → hiển thị badge "Intro Podcast 2 giọng", KHÔNG scroll DOM
│       │   └── cue.blockId !== null → querySelector('[data-tts-block="..."]') + scroll + highlight
│       └── onPartEnded() && hasNextPart → loadPart(partIndex + 1) tự động hoặc theo click
└── prebakedMode === false (hoặc stream error):
    └── extractReadableText(contentEl) (L170) → preprocessText() (L186) → EngineRouter.synthesize() (L251)
```

#### `audio_pipeline CLI` (`../research_docs/scripts/audio_pipeline/cli.py` — NEW)

```text
⟶ run_article(md_path, config)
├── parse_markdown_ast(md_path) → blocks[] + split_parts_at_h2(max_minutes=30.0)
├── per part → preprocess_part(part, llm_client, glossary_json):
│   ├── call OpenAI-compatible API (OPENAI_BASE_URL/API_KEY/MODEL from .env) + SHA-256 block cache
│   │   └── generate intro_dialogue (Part 1 only, ~20-30s, 2 turns Male/Female, blockId=None)
│   └── fallback (on missing key/timeout) → nlp_fallback.py (shared tts-glossary.json + vi phonotactics)
├── synthesize_sequential_vram(utterances):
│   ├── Vieneu(mode="v3turbo", device=cuda_or_onnx, dtype="auto", max_batch_size=8)  // ← Spike 0: RTF 0.181, ~1.2GB reserved
│   ├── per utterance → audio 48kHz → two_pass_loudnorm(-16.0 LUFS, TP=-1.5 dBFS)
│   └── free_cuda(tts)  // ← BẮT BUỘC trước bước Aligner trên 4GB VRAM GTX 1650
├── align_chunked_mms_fa(utterances):  // ← KHÔNG dùng Qwen3-ForcedAligner (no vi + OOM 3.38GB)
│   └── torchaudio.pipelines.MMS_FA (chunks <= 25s, RTF 0.033, peak < 2.7 GiB reserved) → word spans
└── package_opus_and_manifest(part):
    └── ffmpeg libopus (24k/32k VBR) → parse Ogg granules → seek-index.json + timestamps.json + audio-manifest.json (v2.1)
```

---

## 3. Blast Radius

### 🔴 Direct Impact — Frontend VitePress & Config (`5 files`)

| # | File | Link | Cách sử dụng |
|---|------|------|-------------|
| 1 | `TTSPlayer.vue` | [TTSPlayer.vue](../../../../research_docs/.vitepress/theme/components/TTSPlayer.vue#L1-L678) | Giao diện phát/tạm dừng, tốc độ `0.75x–2.0x`, highlight DOM; sửa để thêm UI chọn `Part N`, badge `intro_dialogue`, stream controller & click-to-seek |
| 2 | `config.mts` | [config.mts](../../../../research_docs/.vitepress/config.mts#L1-L60) | Thêm `markdown.config` plugin `data-tts-block` và Vite worker/WASM bundling |
| 3 | `types.ts` | [types.ts](../../../../research_docs/.vitepress/tts/types.ts#L3-L67) | Mở rộng DTOs hỗ trợ Schema v2.1 (`parts[]`, `intro_dialogue`) |
| 4 | `indexeddb-cache.ts` | [indexeddb-cache.ts](../../../../research_docs/.vitepress/tts/cache/indexeddb-cache.ts#L9-L142) | Lưu/evict Range chunks và JSON index của pre-baked audio |
| 5 | `.gitignore` | [.gitignore](../../../../research_docs/.gitignore#L1-L22) | Chặn `.env` trước khi lưu `OPENAI_API_KEY` |

### 🟡 Indirect Impact — Theme & Preprocessing (`4 files`)

| # | File | Link | Cách sử dụng |
|---|------|------|-------------|
| 1 | `Layout.vue` | [Layout.vue](../../../../research_docs/.vitepress/theme/Layout.vue#L1-L20) | Render `<TTSPlayer />` toàn cục trên mọi trang tài liệu |
| 2 | `custom.css` | [custom.css](../../../../research_docs/.vitepress/theme/custom.css) | Style class `.tts-active-segment` / highlight; cần đảm bảo tương thích với `[data-tts-block]` & thanh part-selector mobile |
| 3 | `bilingual-handler.ts` | [bilingual-handler.ts](../../../../research_docs/.vitepress/tts/preprocessing/bilingual-handler.ts#L436-L518) | Đọc glossary từ điển dùng chung khi fallback live |
| 4 | `deploy.yml` | [deploy.yml](../../../../research_docs/.github/workflows/deploy.yml#L1-L45) | Chạy `npm run docs:build` (Node 24) để đóng gói worker/worklet assets lên GitHub Pages `/research_docs/` |

### 🟠 Cross-Runtime Contract (`Offline Python ↔ Browser Static Hosting`)

| # | Interface | Link | Protocol | Cách sử dụng |
|---|-----------|------|----------|-------------|
| 1 | `audio-manifest.json` (v2.1) | `../research_docs/public/audio/audio-manifest.json` (NEW) | HTTPS `GET` (Static JSON / R2 CORS) | Hợp đồng chia sẻ duy nhất giữa Python packager và `TTSPlayer.vue` |
| 2 | `*.opus` + `seek-index.json` + `timestamps.json` | `../research_docs/public/audio/<slug>/part-<NN>.*` (NEW) | HTTP `206 Partial Content` (`Range: bytes=...`) | Player tải lazy từng dải byte thay vì nguyên file hàng chục MB |
| 3 | OpenAI-Compatible API | `.env` (`OPENAI_BASE_URL`, `OPENAI_API_KEY`) | HTTPS REST `/v1/chat/completions` | Python preprocessor gọi chuẩn hóa ngữ cảnh & viết kịch bản đối thoại 2 giọng |

### 🟢 Shared Utilities (`REUSE — Không chỉnh phá behavior cũ`)

| # | File | Link | Methods dùng |
|---|------|------|-------------|
| 1 | `engine-router.ts` | [engine-router.ts](../../../../research_docs/.vitepress/tts/engine-router.ts#L14-L125) | `selectEngine()`, `synthesize()` — dùng làm live fallback |
| 2 | `engines/*.ts` | [edge-tts.ts](../../../../research_docs/.vitepress/tts/engines/edge-tts.ts#L5-L55) | `EdgeTTSEngine`, `VieNeuEngine`, `KokoroJSEngine`, `PiperWASMEngine`, `WebSpeechEngine` |
| 3 | `text-extractor.ts` & `normalizer.ts` | [text-extractor.ts](../../../../research_docs/.vitepress/tts/preprocessing/text-extractor.ts#L11-L186) | `extractReadableText()`, `normalizeVietnamese()` — fallback live |

---

## 4. Reuse Map

| Logic Block | Existing Location | Match % | Decision | Impact | Action |
|---|---|---:|---|---|---|
| Live TTS Fallback Router (`Edge`/`VieNeu`/`WASM`) | `../research_docs/.vitepress/tts/engine-router.ts:L14` | 100% | **REUSE** | 🟢 Low (`1` caller `TTSPlayer.vue`) | Giữ nguyên làm nhánh fallback khi trang chưa có pre-baked audio |
| IndexedDB LRU Audio Store | `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts:L9` | 85% | **EXTEND / REUSE** | 🟢 Low (`1` caller `TTSPlayer.vue`) | Mở rộng method cache byte-range / JSON index chung quota `cacheMaxSizeMB` |
| Từ điển kỹ thuật & Thuật ngữ song ngữ | `tech-dictionary.ts:L4` & `bilingual-handler.ts:L436` | ≥ 80% | **EXTRACT** | 🟢 Low (`2` callers trong `.vitepress/tts/preprocessing/`) | Extract bảng từ khóa ra `../research_docs/shared/tts-glossary.json` làm single source of truth cho cả TS fallback và Python pipeline |
| Markdown AST Block Splitting & `data-tts-block` | `text-extractor.ts:L11` (chỉ đọc DOM runtime) | 35% | **NEW** | 🟡 Medium (sync 2 phía Build + Python) | Viết plugin Markdown-it + Python parser dùng chung quy tắc tạo ID theo thứ tự block & H2 boundary |
| Web Worker Opus Decoder + AudioWorklet SoundTouch | `NOT DETECTED` (`HTMLAudioElement` cũ) | 0% | **NEW** | 🟢 Low (module tách biệt `.vitepress/tts/streaming/`) | Xây mới kiến trúc Wasm Streaming không đụng legacy `playAudio()` |

### EXTRACT Details

#### E1: Shared Technical & Bilingual Glossary (`tts-glossary.json`)

- **Source:** [tech-dictionary.ts](../../../../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts#L4-L209) & [bilingual-handler.ts](../../../../research_docs/.vitepress/tts/preprocessing/bilingual-handler.ts#L1-L435) — đang hardcode danh sách viết tắt (`TPS`, `CAP`, `API`, `RAG`, `K8s`, ...) bằng TypeScript map.
- **Target:** `../research_docs/shared/tts-glossary.json` (chứa map chuẩn hóa theo ngữ cảnh `literal` / `bilingual_en_tag` / `disambiguation_rules`) được import trực tiếp bởi VitePress TypeScript và nạp lúc runtime bởi Python `audio_pipeline/glossary.py`.
- **Callers found:** `2` files (`tech-dictionary.ts`, `bilingual-handler.ts`) qua `TTSPlayer.vue:L188-189`.
- **Impact level:** 🟢 Low
- **Breaking changes:** Không — giữ nguyên signature `export function expandAbbreviations(text: string): string` và `export function handleBilingualText(text: string): string`.
- **Migration plan:** Export map từ JSON trong TS trước, thêm trường `contextual_rules` (`120 tps` → `một trăm hai mươi <en>T P S</en>`, `CAP theorem` → `định lý <en>CAP</en>`) cho Python.

---

## 5. Context Snapshot — ĐỦ ĐỂ CODE

```typescript
// Existing Client Interfaces — ../research_docs/.vitepress/tts/types.ts (L3-L67)
export interface TTSEngine {
  readonly name: string;
  readonly type: 'cloud' | 'browser' | 'server';
  isAvailable(): Promise<boolean>;
  synthesize(request: TTSRequest): Promise<TTSResult>;
  getVoices(): TTSVoice[];
  getEstimatedLatency(): number;
}
export type PlaybackState = 'idle' | 'loading' | 'playing' | 'paused' | 'error';

// Existing Router & Cache — ../research_docs/.vitepress/tts/
export class EngineRouter { selectEngine(): Promise<EngineEntry[]>; synthesize(request: TTSRequest): Promise<TTSResult & { selectedEngine: string }>; }
export class TTSCache { open(): Promise<void>; hash(text: string, voice: string, speed: number): Promise<string>; get(hash: string): Promise<TTSCacheEntry | null>; put(...): Promise<void>; }
```

```python
# Verified Installed Python SDK Signatures (Spike 0 — GTX 1650 + i7-9750H)
from vieneu import Vieneu
# GPU: Vieneu(mode="v3turbo", device="cuda", dtype="auto", max_batch_size=8) -> RTF ~0.181-0.216, VRAM ~0.89-1.23 GiB reserved
# CPU: Vieneu(mode="v3turbo", device="cpu", backend="onnx", precision="fp32") -> RTF ~0.804 (DO NOT pass precision="int8" without VNNI)
import torchaudio
bundle = torchaudio.pipelines.MMS_FA  # sample_rate=16000, RTF=0.033 on CUDA, peak ~2.71 GiB reserved on 36s clip -> align chunks <= 25s
```
