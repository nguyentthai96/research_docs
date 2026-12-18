---
type: design
change: vietnamese-bilingual-tts-streaming
date: 2026-12-17
classification: EXTEND-SPLIT
risk: MODERATE
version: "1.0"
---

# Design: Vietnamese–English Bilingual Pre-baked TTS & Wasm Streaming (`../research_docs/`)

> **Type**: `EXTEND-SPLIT` · **Flow**: `Command` (Batch Offline CLI) + `Query` (Static Range Stream) · **Spike 0 Validated**: `GTX 1650 (4GB VRAM)` & `i7-9750H (No VNNI)`

---

## 1. Architecture Overview

### 1.1 Kiến trúc tổng thể Hai Pha (Offline Batch Generation ↔ Client Wasm Streaming)

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ TRACK 1: OFFLINE PYTHON 3.12 (uv) PIPELINE — Sequential 4GB VRAM Safe       │
│                                                                              │
│  [80 *.md in ../research_docs] ──▶ Markdown AST + H2 Splitter (<=30m/part)   │
│                                        │ (10/80 bài dài → 101 total parts)   │
│                                        ▼                                     │
│  [.env: OpenAI-compatible LLM] ◀──▶ Preprocessor + shared/tts-glossary.json  │
│    ├── Fallback: nlp_fallback.py (nếu mất mạng/quota; soe-vinorm tách env)   │
│    ├── Contextual <en>...</en> + mở rộng toán/viết tắt (120 TPS, CAP...)     │
│    └── Auto-gen 2-voice intro_dialogue (~20-30s đầu bài, blockId=null)       │
│                                        ▼                                     │
│  STAGE A (GPU): VieNeu-TTS-v3-Turbo (48kHz, sea-g2p, batch<=8, ~1.2GB VRAM)  │
│    ├── Anh Khôi (Nam): intro_dialogue turns + Heading/Summary/[!WARNING]     │
│    ├── Mai Anh (Nữ): intro_dialogue turns + Body/Example/[!TIP]              │
│    └── Two-pass FFmpeg loudnorm (-16.0 LUFS, TP=-1.5 dBFS) + 450–800ms gaps  │
│                                        ▼                                     │
│  free_cuda()  // BẮT BUỘC trên GTX 1650 (3.63 GiB CUDA usable)               │
│                                        ▼                                     │
│  STAGE B (GPU): torchaudio MMS_FA (chunks <=25s, RTF 0.033, peak <2.7 GiB)   │
│    └── (Loại Qwen3-ForcedAligner-0.6B: thiếu VI + OOM 3.38 GB ở Spike 0)    │
│                                        ▼                                     │
│  FFmpeg libopus (24/32 kbps VBR) + Ogg Page Parser                           │
│    └── public/audio/<slug>/part-NN.{opus,seek.json,timestamps.json}          │
│    └── public/audio/audio-manifest.json (Schema v2.1, baseUrl Git/R2)        │
└──────────────────────────────────┬───────────────────────────────────────────┘
                                   │ Static Hosting (Accept-Ranges: bytes)
                                   ▼ (GitHub Pages /research_docs/ hoặc R2 CDN)
┌──────────────────────────────────────────────────────────────────────────────┐
│ TRACK 2: VITEPRESS + CLIENT WASM STREAMING PLAYER (.vitepress/)              │
│                                                                              │
│  [tts-block-ids.ts Plugin] → gắn data-tts-block="<id>" lúc SSG build        │
│                                                                              │
│  [TTSPlayer.vue] ──▶ Kiểm tra audio-manifest.json v2.1                      │
│    ├── HIT  → PrebakedStreamController:                                      │
│    │     ├── RangeStreamer (Header + 15-30s đầu + lookahead >=10s) ↔ TTSCache│
│    │     ├── OpusDecoderWorker (ogg-opus-decoder Wasm) → Float32 PCM 48kHz   │
│    │     └── AudioWorklet RingBuffer + @soundtouchjs/audio-worklet (0.75-2x) │
│    │     ├── UI: Part 1..N selector + Intro badge + Scroll/Highlight sync    │
│    └── MISS/ERR → Graceful fallback sang EngineRouter hiện có                │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Kết quả Kiểm chứng Phần cứng (Spike 0 Benchmark)

| Stage / Target | Config đã đo | Kết quả thực tế (`Spike 0`) | Quyết định kiến trúc khóa cứng |
|---|---|---|---|
| **TTS GPU (`GTX 1650`)** | `Vieneu(v3turbo, cuda, bfloat16/float16, max_batch_size=8)` | `RTF = 0.181` (multi-voice 73.26s), Peak VRAM `890.7 MiB` alloc / `1234 MiB` reserved | Chiếu `24.59h` ≈ **`~4.45 giờ`** chạy trọn bộ trên máy hiện tại |
| **TTS CPU Fallback (`i7-9750H`)** | `Vieneu(v3turbo, cpu, onnx, fp32)` | `RTF = 0.804` (`4.76s` / `5.92s` audio) | Cấm tuyệt đối `int8` trên CPU không AVX-VNNI |
| **Forced Aligner (`GTX 1650`)** | `torchaudio.pipelines.MMS_FA` (`36.09s` bilingual) vs `Qwen3-ForcedAligner-0.6B` | `MMS_FA`: `RTF 0.033`, **`116/116` tokens** Việt+Anh, peak `2.71 GiB`; `Qwen3`: **OOM `3.38 GiB`** & thiếu tiếng Việt | Loại `Qwen3-ForcedAligner-0.6B`; dùng **`MMS_FA` theo chunk `<= 25s`** sau `free_cuda()` |
| **Opus Bitrate & Loudness** | `ffmpeg libopus` 24k/32k VBR + `pyloudnorm` | `24k` = `176.3 KB/phút` (~`254 MB` / 80 bài); `32k` = `231.2 KB/phút`; `pyloudnorm` 1 pha warn clip | Mặc định **`24 kbps` VBR** (tùy chọn `32k`) + **two-pass `ffmpeg loudnorm` `-16 LUFS`** |

---

## 2. Design Decisions

### DD-001: Shared Technical & Bilingual Glossary (`shared/tts-glossary.json`) & LLM + NLP Fallback (FR-002, FR-004, FR-016)
- **Decision**:
  - Extract dữ liệu từ `../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts` và `bilingual-handler.ts` ra một tệp JSON chuẩn hóa tại `../research_docs/shared/tts-glossary.json` (gồm `acronyms`, `english_terms`, `contextual_rules`, `math_units`).
  - `preprocessor.py` gọi OpenAI-compatible API (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` nạp từ `.env` qua `python-dotenv` / `os.environ`) với system prompt truyền kèm danh sách ứng viên match từ `tts-glossary.json` trong block hiện tại:
    - Ví dụ rule: `120 TPS` + từ khóa throughput/benchmark → `"một trăm hai mươi <en>T P S</en>"`; `CAP` + distributed/theorem → `"định lý <en>CAP</en>"` (thay vì `"cáp"`).
    - Cache kết quả theo `sha256(normalized_block_text + prompt_version + glossary_hash)` vào thư mục `.cache/audio_pipeline/llm/`.
  - **Backward Small NLP Fallback (`nlp_fallback.py`)**: Dùng khi API key rỗng hoặc lỗi mạng. Dựa trên regex ranh giới từ từ `shared/tts-glossary.json` + bộ nhận diện âm tiết/thanh điệu tiếng Việt (`is_vietnamese_syllable()`). *Ràng buộc dependency*: KHÔNG cài chung `soe-vinorm` vào `.venv` chính vì xung đột `onnxruntime<1.20.0` vs `vieneu>=1.20.0`; nếu người dùng bật tùy chọn `--use-vinorm-worker`, chạy qua môi trường `uv` phụ tách riêng.
  - **Security Fix**: Bổ sung `.env`, `.env.*`, `!.env.example` vào `../research_docs/.gitignore` ngay ở bước đầu tiên.

### DD-002: Markdown AST Splitter (`<= 30 phút/part` tại `H2`) & Đồng Bộ `data-tts-block` (FR-001, FR-011)
- **Decision**:
  - Cả `markdown_ast.py` (Python) và `../research_docs/.vitepress/plugins/tts-block-ids.ts` (Markdown-it plugin) phải áp dụng cùng một hàm chuẩn tạo `blockId` tuần tự: `b-<3-digit-index>-<short-hash>` dựa trên loại block + prefix nội dung text chuẩn hóa.
  - Thuật toán chia part trong `markdown_ast.py`:
    1. Ước lượng thời lượng từng `H2 section` theo `word_count / 155.0` phút.
    2. Nếu tổng thời lượng bài `<= 30.0` phút (`70/80` bài) → giữ nguyên 1 part (`partCount = 1`).
    3. Nếu `> 30.0` phút (`10/80` bài) → gom liên tiếp các mục `H2` vào part hiện tại chừng nào tổng `<= 28.5` phút (buffer cho `intro_dialogue` & pauses); vượt ngưỡng thì ngắt sang `Part N+1` ngay trước `H2` kế tiếp (nếu bản thân 1 mục `H2` > 30 phút thì cắt tiếp ở ranh giới `H3`).
  - Các block loại trừ: YAML frontmatter, fenced code blocks (` ```...``` `), `<style>`/`<script>`, bảng kích thước lớn không có text prose (tóm tắt ngắn thay cho đọc từng ô ký tự raw).

### DD-003: Kịch Bản Intro 2 Giọng (`intro_dialogue`) & Cấu Trúc Luân Phiên (Hybrid A+C) (FR-003, FR-005, FR-008)
- **Decision**:
  - **Intro Dialogue (`partIndex === 0`)**: Primary LLM tạo đúng `3–4` lượt thoại ngắn (~`50–70` từ tổng, ~`20–30 giây` audio) tóm tắt chủ đề, vấn đề trọng tâm và giá trị bài viết giữa 2 host (`Anh Khôi` & `Mai Anh`), lưu cue đầu với `type: "intro_dialogue"`, `blockId: null`.
  - **Thân bài luân phiên cấu trúc**:
    - `male_host` (`Anh Khôi` / fallback `Minh Quân Pro`): đọc `H1`, `H2`, `H3`, đoạn `Tóm tắt` / `Abstract`, `[!WARNING]`, `[!IMPORTANT]`, `[!CAUTION]`.
    - `female_narrator` (`Mai Anh` / fallback `Ngọc Huyền`): đọc `Body` giải thích, danh sách ví dụ, `[!TIP]`, `[!NOTE]`.
  - **Khoảng nghỉ & Âm lượng chống buồn ngủ**:
    - Chèn im lặng `450ms` giữa 2 block cùng vai; `650–800ms` khi đổi vai Nam ↔ Nữ hoặc chuyển mục `H2`; `900ms` sau kết thúc `intro_dialogue`.
    - Chuẩn hóa từng utterance WAV trước khi ghép qua **two-pass `ffmpeg loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json`**, đảm bảo 2 giọng đều âm lượng và không clipping.

### DD-004: Hợp Đồng JSON `audio-manifest.json` Schema `v2.1`, `timestamps.json` & `seek.json` (FR-009, FR-010)
- **Audio Manifest (`public/audio/audio-manifest.json`)**:
  ```json
  {
    "schemaVersion": "2.1",
    "generatedAt": "2026-12-17T09:00:00Z",
    "baseUrl": "/research_docs/audio",
    "defaults": {
      "codec": "opus",
      "sampleRateHz": 48000,
      "bitrateKbps": 24,
      "loudnessLufs": -16.0
    },
    "articles": {
      "guides/rag_kag_evaluation_guide": {
        "title": "Đánh Giá Hệ Thống RAG/KAG Hiện Đại",
        "contentHash": "sha256:...",
        "totalDurationMs": 725400,
        "partCount": 1,
        "parts": [
          {
            "partIndex": 0,
            "title": "Toàn bộ bài viết",
            "h2Range": { "startSlug": null, "endSlug": null },
            "hasIntroDialogue": true,
            "audioUrl": "guides/rag_kag_evaluation_guide/part-00.opus",
            "seekIndexUrl": "guides/rag_kag_evaluation_guide/part-00.seek.json",
            "timestampsUrl": "guides/rag_kag_evaluation_guide/part-00.timestamps.json",
            "durationMs": 725400,
            "bytes": 2176200,
            "sha256": "sha256:..."
          }
        ]
      }
    }
  }
  ```
- **Timestamps (`part-NN.timestamps.json`)**:
  ```json
  {
    "schemaVersion": "2.1",
    "partIndex": 0,
    "durationMs": 725400,
    "cues": [
      {
        "cueId": "cue-0001",
        "blockId": null,
        "type": "intro_dialogue",
        "speaker": "male_host",
        "voiceName": "Anh Khôi",
        "startMs": 0,
        "endMs": 8420,
        "textPreview": "Chào mừng bạn quay trở lại với bản tin công nghệ..."
      },
      {
        "cueId": "cue-0005",
        "blockId": "b-001-h2",
        "type": "heading",
        "speaker": "male_host",
        "voiceName": "Anh Khôi",
        "startMs": 37100,
        "endMs": 41200,
        "textPreview": "1. Tổng Quan: RAG vs KAG",
        "words": [{ "text": "Tổng", "startMs": 37400, "endMs": 37620, "score": 0.89 }]
      }
    ]
  }
  ```
- **Seek Index (`part-NN.seek.json`)**: Parse trực tiếp Ogg page headers (`OggS` capture pattern + granule position ở 48 kHz) bằng Python thuần trong `opus_packager.py`, gom thành các bucket ~`10–15 giây` (`points: [{ timeMs, byteOffset, byteLength, granulePos }]`), kèm `initByteEnd` (kết thúc trang `OpusHead` + `OpusTags`) để client luôn ghép được header hợp lệ khi tua bất kỳ vị trí nào!

### DD-005: Client Wasm Streaming, AudioWorklet RingBuffer & VitePress SSR Safety (FR-012, FR-013, FR-014, FR-017, FR-018)
- **Decision**:
  - **Worker Decode**: `OpusDecoderWorker` dùng `ogg-opus-decoder` (Wasm). Khi seek sang một `byteOffset > initByteEnd`, `RangeStreamer` đảm bảo nạp header `0..initByteEnd` (cache 1 lần trong memory/IndexedDB) + gửi các Ogg page từ bucket đích vào `decodeFrame()`/`decodeFile()` theo từng dải nhỏ, tránh reset toàn bộ AudioContext.
  - **RingBuffer + Time-Stretch**: `RingBufferAudioWorklet` đọc Float32 stereo/mono từ queue `Float32Array` chuyển qua MessagePort (`Transferable` ArrayBuffer) và đưa qua `@soundtouchjs/audio-worklet` xử lý `tempo` (`0.75..2.0`, `pitch = 1.0`, `rate = 1.0`). Mọi import `AudioContext`/`Worker` nằm sau guard `typeof window !== 'undefined'` và lazy load trong `onMounted` / `play()` của `TTSPlayer.vue` để `vitepress build` SSG Node 24 pass 100%.
  - **Fallback & Resilience**: Nếu `fetch(manifestUrl)` 404 hoặc `.opus` fail `Range`/`206` hoặc Worker crash, `TTSPlayer.vue` tự động fallback sang nhánh `EngineRouter` sẵn có (`EdgeTTSEngine` / `VieNeuEngine` / `PiperWASMEngine` / `WebSpeechEngine`).

### DD-006: Sequential 4 GB VRAM Guard, CPU ONNX `fp32` Fallback & Chunked `MMS_FA` Alignment (FR-006, FR-007)
- **Decision**:
  - **Tuần tự 4 GB VRAM (`GTX 1650`)**: Trong `runner.py` / `cli.py`, Stage A (`VieNeu-TTS-v3-Turbo`, `max_batch_size=8`) chạy xong toàn bộ utterances của part rồi gọi bắt buộc `free_cuda()` (`del tts`, `gc.collect()`, `torch.cuda.empty_cache()`, `torch.cuda.ipc_collect()`) trước khi khởi tạo Stage B (`torchaudio.pipelines.MMS_FA`), đảm bảo không bao giờ giữ đồng thời TTS + Aligner trên `3.63 GiB` CUDA usable.
  - **CPU ONNX `fp32` Portability**: Kiểm tra `/proc/cpuinfo` cho `avx_vnni` / `avx512_vnni`; trên `i7-9750H` hoặc macOS Apple Silicon M1 dùng `Vieneu(mode="v3turbo", device="cpu", backend="onnx", precision="fp32")` (`RTF ~0.804`), tuyệt đối không bật `int8`.
  - **Chunked `MMS_FA` Alignment**: Resample audio về `16,000 Hz` và chạy `MMS_FA` trên từng chunk `<= 25 giây` thay vì toàn bộ file 30 phút (giảm độ phức tạp attention bậc hai của `Wav2Vec2`, giữ peak VRAM `< 2.7 GiB`), chuẩn hóa token tiếng Việt về Latin không dấu (`a-z`, `'`, `đ -> d`) để match bảng từ vựng `MMS_FA` và map ngược timestamp về chữ gốc Việt–Anh trong `timestamps.json`. Hỗ trợ `--resume` bỏ qua parts đã có SHA-256 hợp lệ.

---

## 3. Kế hoạch Di Chuyển Sang `../research_docs/` (FR-015)

1. Toàn bộ tài liệu quy hoạch (`proposal.md`, `specs/`, `design.md`, `srs.md`, `impact_analysis.md`, `tasks.md`) giữ tại `openspec/changes/vietnamese-bilingual-tts-streaming/` trong giai đoạn kiểm duyệt.
2. Khi chạy `/wf_openspec_apply`, toàn bộ mã nguồn thực thi (Python `scripts/audio_pipeline/`, `shared/tts-glossary.json`, VitePress plugins & `.vitepress/tts/streaming/`, `.env.example`, `.gitignore`) được ghi trực tiếp vào `../research_docs/`, và tùy người dùng xác nhận có thể copy bộ docs spec sang `../research_docs/docs/tts-streaming/` khi đóng gói bàn giao cuối.
