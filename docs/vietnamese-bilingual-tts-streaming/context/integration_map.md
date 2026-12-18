# Integration Map — vietnamese-bilingual-tts-streaming

> **Scope**: Tích hợp hệ thống hiện có trong `../research_docs/` và điểm nối dự kiến cho offline pre-baked bilingual TTS + client streaming.

## 1. Existing Build, Hosting & Deployment

| Integration | Config / File | Details |
|-------------|---------------|---------|
| **VitePress SSG** | `../research_docs/.vitepress/config.mts` | `base: '/research_docs/'` (L6); Vite `ssr.noExternal: ['mermaid', 'fastdom', 'kokoro-js', '@realtimex/piper-tts-web']` (L50). Mọi static asset đặt trong `../research_docs/public/` sẽ phục vụ dưới prefix `/research_docs/`. |
| **GitHub Pages CI/CD** | `../research_docs/.github/workflows/deploy.yml` | Trigger trên `main` / `develop`; Node `24`; chạy `npm install --legacy-peer-deps` & `npm run docs:build` → upload `.vitepress/dist` lên GitHub Pages (`actions/deploy-pages@v4`). **Lưu ý**: GitHub Pages hỗ trợ `Accept-Ranges: bytes` (HTTP 206 Range Requests). |
| **Vercel Edge API** | `../research_docs/vercel.json` & `api/tts.ts` | CORS whitelist (`nguyentthai96.github.io`, `localhost:5173`, `localhost:4173` — `api/tts.ts:L11-13`), kết nối tới Bing/Microsoft Edge TTS WebSocket endpoint. |
| **Package Scripts** | `../research_docs/package.json` | `docs:dev`, `docs:build`, `docs:preview`, `tts:proxy` (`node server/edge-tts-proxy.mjs`), `dev`. Dependencies hiện có: `vitepress ^1.6.4`, `@realtimex/piper-tts-web ^1.1.1`, `edge-tts-universal ^1.0.6`. |

## 2. Client ↔ Local Server & Browser Storage Integrations

| Component | Protocol / API | Target / Key | Line |
|-----------|----------------|--------------|------|
| `EdgeTTSEngine` | HTTP `GET /health`, `POST /synthesize` | `${proxyUrl}` (config qua `VITE_EDGE_TTS_PROXY`, default proxy `http://localhost:3100`) | `../research_docs/.vitepress/tts/engines/edge-tts.ts:L23,38`, `TTSPlayer.vue:L41,55` |
| `VieNeuEngine` | HTTP `GET /health`, `POST /synthesize` | `${endpoint}` (config qua `VITE_VIENEU_ENDPOINT`) | `../research_docs/.vitepress/tts/engines/vieneu.ts:L18,28`, `TTSPlayer.vue:L60` |
| `TTSCache` | Browser `IndexedDB` | DB `tts-audio-cache`, object store `audio` | `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts:L9-L25` |
| `KokoroJSEngine` / `PiperWASMEngine` | Browser WASM / WebGPU dynamic import | `kokoro-js`, `@realtimex/piper-tts-web` | `engines/kokoro-js.ts:L27`, `engines/piper-wasm.ts:L22` |
| `TTSPlayer.vue` | `HTMLAudioElement` | Phát từng `Blob` segment theo tuần tựDOM | `TTSPlayer.vue:L48,315` |

## 3. Environment Variables & Secret Hygiene Finding

- **Client VitePress env (`import.meta.env`)**: `VITE_EDGE_TTS_PROXY`, `VITE_VIENEU_ENDPOINT` (`TTSPlayer.vue:L41,55,60`).
- **Node Proxy env (`process.env`)**: `PORT` (default `3100`), `CORS_ORIGIN` (default `*`) (`server/edge-tts-proxy.ts:L6-7`, `server/edge-tts-proxy.mjs:L11-12`).
- **Security Gap phát hiện thực tế**: Trong `../research_docs/`, file `.env` và `.env.production` hiện đang tồn tại trên đĩa nhưng `../research_docs/.gitignore` mới chỉ ignore `.venv/`, `venv/`, `__pycache__/`, `node_modules/`, `.vitepress/dist/`, `.vitepress/cache/` — **chưa ignore `.env` / `.env.*`**. Bắt buộc bổ sung `.env`, `.env.*`, `!.env.example` vào `.gitignore` trước khi cấu hình `OPENAI_API_KEY` cho LLM preprocessing!

## 4. Planned External Integrations (New in Target Feature)

| Integration | Mục đích | Cơ chế cấu hình |
|-------------|----------|-----------------|
| **OpenAI-Compatible LLM API** | Contextual normalization, contextual tech-glossary disambiguation, sinh `intro_dialogue` 2 giọng & `<en>...</en>` tagging | `.env`: `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` (không hardcode key) + backward fallback NLP nhỏ local (`soe-vinorm` tách env hoặc `vinorm` + phonotactics/LID) |
| **Offline GPU/CPU Audio Models** | `VieNeu-TTS-v3-Turbo` (PyTorch CUDA / ONNX `fp32`), `MMS-FA` (`torchaudio.pipelines.MMS_FA` — bắt buộc dùng cho tiếng Việt vì `Qwen3-ForcedAligner-0.6B` không hỗ trợ `vi`) | `uv` Python 3.12 virtualenv nội bộ |
| **Client Wasm Streaming Stack** | Decode Ogg Opus pages bằng HTTP `Range` requests theo Seek Index, không giật khi tua hay đổi tốc độ 0.75x–2.0x | Web Worker (`ogg-opus-decoder`) + `AudioWorklet` RingBuffer + `@soundtouchjs/audio-worklet` + fallback CDN/R2 `baseUrl` trong `audio-manifest.json` v2.1 |
