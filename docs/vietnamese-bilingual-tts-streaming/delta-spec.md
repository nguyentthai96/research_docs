# Delta Spec: vietnamese-bilingual-tts-streaming

> So sánh hành vi trước và sau thay đổi `EXTEND-SPLIT` trong `../research_docs/`.

| Thành phần | Trước (Legacy TTS) | Sau (Pre-baked Bilingual Opus + Fallback) | Tag |
|---|---|---|---|
| **Glossary & Preprocessing** | Hardcode riêng trong `tech-dictionary.ts` & `bilingual-handler.ts` (`EdgeTTS` phonetic spelling) | Extract sang single source of truth `shared/tts-glossary.json` dùng chung TS + Python; hỗ trợ Primary OpenAI-compatible LLM (`<en>...</en>`) + Contextual Glossary + NLP fallback | `[CHANGED / EXTRACT]` |
| **Offline Batch Audio Pipeline** | Chưa có (`server/tts_synthesize.py` chỉ bọc edge-tts CLI từng câu) | Thêm `scripts/audio_pipeline/` (Markdown AST + H2 `<=30m` split, 2-voice `intro_dialogue`, `VieNeu-TTS-v3-Turbo` sequential 4GB VRAM / ONNX `fp32`, `MMS_FA` chunked alignment, two-pass `-16 LUFS`, Ogg Opus + `seek.json` + `timestamps.json` + `audio-manifest.json` v2.1) | `[NEW]` |
| **DOM Block Sync** | `extractReadableText` chỉ duyệt DOM lúc nhấn Play trên browser | Thêm `ttsBlockIdsPlugin` trong `config.mts` gắn `data-tts-block` tại build time khớp 1:1 với Python AST | `[NEW]` |
| **Playback Architecture** | Tải & phát từng câu qua `HTMLAudioElement` (`EngineRouter` → Edge proxy/WASM) | Ưu tiên **Pre-baked Opus HTTP `206` Streaming** (`RangeStreamer` + `OpusDecoderWorker` Wasm + `PcmRingBuffer` `AudioWorklet` + `@soundtouchjs/audio-worklet`), fallback tự động về `EngineRouter` nếu miss manifest hoặc lỗi | `[CHANGED]` |
| **Multi-Part & Intro UI** | Không có part selector hay podcast intro | `TTSPlayer.vue` hỗ trợ `parts[]` (`Phần 1/N`), pill `🎙️ Intro Podcast` khi `blockId === null`, progress seek bar và click trực tiếp đoạn văn để tua | `[CHANGED]` |
| **Repo Secret Hygiene** | `.env` không nằm trong `.gitignore` | `.gitignore` chặn `.env`, `.env.*`, `!.env.example`; bổ sung `.env.example` mẫu | `[CHANGED]` |
