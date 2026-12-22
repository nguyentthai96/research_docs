---
trigger: always_on
description: "Persistent Track B user preferences for the EN-US Technical Vocabulary Appendix (vocab_glossary) in research_docs: Kokoro-82M am_adam + VieNeu Mai Anh, shadowing cadence, IPA overrides, short-clip loudness pipeline, overflow part rule, and body-preservation invariants."
---

# Quy Tắc Thường Trực: Phụ Lục Từ Vựng Tiếng Anh (Track B)

> Ghi nhớ lựa chọn chính thức của người dùng cho tính năng Phụ lục Từ vựng Kỹ thuật (`vocab_glossary`) trên kho `research_docs`. Mọi AI agent ở các phiên sau khi chạy pipeline TTS cho bài viết mới **PHẢI** tự động áp dụng đúng cấu hình Track B dưới đây, trừ khi người dùng yêu cầu thay đổi tường minh.

## 1. Cấu hình Giọng & Engine Mặc Định (Track B — User Selected)

| Thành phần | Giá trị bắt buộc | Ghi chú kỹ thuật |
|---|---|---|
| **EN-US Engine** | `kokoro-onnx>=0.6.1` (`CPUExecutionProvider`, `fp32`, `0.0 MiB` VRAM) | Đọc env `TTS_EN_ENGINE` (mặc định `kokoro`). Không dùng `VieNeu <en>` hay `edge-tts` cho phụ lục từ vựng |
| **Model Weights** | `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}` | Chỉ tải từ `thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0` nếu thiếu |
| **EN-US Voice** | **`am_adam`** (`en-us`) | Đọc env `TTS_EN_VOICE` (mặc định `am_adam`). Được người dùng chọn trực tiếp thay cho `af_heart` sau khi nghe A/B (`10/11` / `90.9%` Whisper ASR, `WER 5.0%`, phụ âm cuối sắc nét) |
| **VI Intro Cue Voice** | **`Anh Khôi`** (`male_host`, `VieNeu-TTS-v3-Turbo`, `48,000 Hz`) | Đọc câu mở đầu `vocab_glossary` (`blockId: null`), sau đó nghỉ `750 ms` |
| **VI Explainer Voice** | **`Mai Anh`** (`female_narrator`, `VieNeu-TTS-v3-Turbo`, `48,000 Hz`) | Đọc `meaning_vi_tts` bám sát ngữ cảnh bài viết ngay sau khoảng lặng shadowing |
| **Resampling** | `soxr.resample(wav, 24_000, 48_000, quality="VHQ")` | Bắt buộc đưa audio `24 kHz` của Kokoro về `48 kHz` mono `float32` trước khi ghép |

## 2. Nhịp Shadowing & Khoảng Nghỉ Bắt Buộc

- **Chuyển vào phụ lục**: Từ cue cuối thân bài → cue mở đầu phụ lục (`Anh Khôi`) nghỉ **`1,100 ms`**.
- **Sau cue mở đầu**: Từ cue mở đầu (`Anh Khôi`) → thuật ngữ đầu tiên (`en_coach`) nghỉ **`750 ms`**.
- **Chu kỳ mỗi thuật ngữ** (`1 TimestampCue`, `type="vocab_glossary"`, `speaker="en_coach"`, `blockId=null`):
  1. `EN Pass 1` ở **`speed=1.00`**
  2. Khoảng nghỉ giữa 2 lượt: **`400 ms`**
  3. `EN Pass 2` ở **`speed=0.95`**
  4. Khoảng lặng shadowing cho người học nhại lại: **`1,050 ms`**
  5. `VieNeu Mai Anh` đọc `meaning_vi_tts`
- **Nghỉ chuyển thuật ngữ**: Giữa 2 cue `vocab_glossary` liên tiếp nghỉ **`850 ms`**.
- **Bất biến tốc độ**: **TUYỆT ĐỐI KHÔNG** giảm tốc độ `EN Pass 2` xuống dưới **`0.95x`** (giảm xuống `0.90x–0.92x` làm mờ âm đầu vô thanh trên Kokoro).

## 3. Tiền xử lý Âm lượng Clip Ngắn & IPA Override

- **Chuẩn hóa clip `< 1.0s` (`scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`)**:
  - Tuyệt đối không dùng nhánh bỏ qua `< 0.55s`. Mọi clip `< 1.0s` phải đệm tạm **`0.65s`** im lặng hai đầu → chạy **`alimiter=limit=0.84:attack=3:release=40:level=disabled`** → 2-pass **`loudnorm=I=-16.0:TP=-1.5:LRA=11`** → cắt đệm → **`fade_edges(5 ms)`**.
  - `stitch_vocab_item()` chuẩn hóa và `trim_utterance_silence()` riêng từng sub-clip (`en_1`, `en_2`, `vi`) trước khi ghép.
- **IPA Override (`shared/tts-glossary.json` → `english_ipa_overrides`)**:
  - `kokoro-onnx==0.6.1` **KHÔNG** parse cú pháp inline `[word](/ipa/)`.
  - Mọi ngoại lệ phát âm (như `"Jaccard": "dʒəkˈɑːɹd"`) phải khai báo trong `english_ipa_overrides`, lọc ký tự qua `set(kokoro.tokenizer.vocab)` và gọi `kokoro.create(ipa, ..., is_phonemes=True)`.

## 4. Bất Biến Thân Bài, Schema, Cache & Phân Bổ Part

- **Không động vào bài viết gốc & thân bài**:
  - Không sửa file `.md` nguồn, không đổi `block_id` (`fnv1a_hex6`), không chèn giải thích từ vựng vào giữa thân bài.
  - Giữ nguyên **`PROMPT_VERSION = "v2.0"`** trong `scripts/audio_pipeline/audio_pipeline/preprocessor.py` để bảo toàn cache `.cache/audio_pipeline/llm/`.
- **Schema & Versioning**:
  - Giữ **`schemaVersion = "2.1"`** (tương thích ngược với `.vitepress/tts/streaming/range-streamer.ts`), dùng **`PIPELINE_VERSION = "v2.2"`**.
  - Không chạy `MmsForcedAligner` trên `vocab_glossary`; ghi trực tiếp `VocabCueMeta` (`enPass1EndMs`, `enPass2StartMs`, `enPass2EndMs`, `viStartMs`) theo tọa độ tuyệt đối trong Part.
- **Tách rạch ròi `meaning_vi` vs `meaning_vi_tts`**:
  - `meaning_vi`: Tiếng Việt sạch cho giao diện UI (vd. `"top K"`, không chứa `<en>`).
  - `meaning_vi_tts`: Đã đi qua `sanitize_vieneu_tts_text()` (bọc `<en>...</en>` cho `Mai Anh`), **CẤM** dùng chữ phiên âm bồi tiếng Việt (như `"tốp ca"`).
- **An toàn Cache `vocab_v1`**:
  - Lưu tại `.cache/audio_pipeline/vocab/`. Khi proxy LLM lỗi/offline, fallback sang AST/glossary **KHÔNG** được ghi đè vào slot cache của LLM.
- **Quy tắc đặt Part (`<= 30m`)**:
  - Gắn vào cuối `parts[-1]` nếu `(parts[-1].estimated_minutes * 1.20) + ((6 + 13 * N) / 60.0) <= 28.5`; ngược lại tách **Part cuối chuyên biệt** (`hasIntroDialogue=false`, `hasVocabGlossary=true`).
- **Chuẩn chọn tập từ vựng (`10–25` mục/bài)**:
  - Co giãn theo số từ sạch của bài (bỏ `Mục lục`, `References/Tài liệu tham khảo/Nguồn/Appendix`, nhiễu MathML): `<1,000` từ → `10–15` mục; `1,000–3,000` từ → `15–20` mục; `>3,000` từ → `20–25` mục. Cấm lấy từ chung chung/tên biến code; gộp số ít/nhiều và gộp cặp `ACRONYM (Full Expansion)`.
- **Chuẩn thực thi CLI**:
  - Chạy từ `scripts/audio_pipeline` bằng `HF_HUB_OFFLINE=1 .venv/bin/python -m audio_pipeline.cli ...` (package không có `__main__.py`).

## 5. Anti-Patterns (Cấm vi phạm)

- ❌ Đổi mặc định `TTS_EN_VOICE` sang `af_heart`, `VieNeu <en>`, hoặc `edge-tts` khi user không yêu cầu.
- ❌ Hạ tốc độ Pass 2 xuống `< 0.95x` (`0.92x`, `0.90x`, `0.88x`).
- ❌ Truyền cú pháp `[word](/ipa/)` vào `kokoro-onnx` thay cho `is_phonemes=True`.
- ❌ Sửa file `.md` bài viết hoặc tăng `PROMPT_VERSION` làm mất cache thân bài `v2.0`.
- ❌ Ghi đường dẫn tuyệt đối (chứa thư mục gốc người dùng) hay secret/API key thật vào tài liệu, spec, rule, hoặc cache mẫu; luôn dùng đường dẫn tương đối từ repo root (`docs/...`, `scripts/...`, `.vitepress/...`).

## 6. Tài liệu Tham chiếu

- Skill hướng dẫn quy trình chi tiết: `.agents/skills/tts-vocab-appendix/SKILL.md`
- Đặc tả & thiết kế OpenSpec: `docs/tts-english-vocab-appendix/{proposal.md,design.md,tasks.md}`
- Báo cáo kiểm định & benchmark: `docs/tts-english-vocab-appendix/{validation_and_handoff.md,empirical_voice_benchmark.md}`
- Cấu hình mẫu: `.env.example`
