---
type: proposal
change: tts-english-vocab-appendix
date: "2026-12-22"
classification: EXTEND
---

# Proposal: Phụ Lục Từ Vựng Tiếng Anh Chuẩn Mỹ (`vocab_glossary` — Track B)

## 1. Mục tiêu & Quyết định Chọn Track B

### 1.1 Bối cảnh & Vấn đề cần giải quyết
1. **Giữ nguyên vẹn thân bài ("Stop altering body reading")**: Trong phiên bản `v2.1`, mọi bài viết đã đọc trọn vẹn `intro_dialogue → toc → heading/body/callout/table` bằng **VieNeu-TTS-v3-Turbo** (`Anh Khôi` / `Mai Anh`). Mục tiêu mới là **không** can thiệp, cắt ngang hay biến dạng luồng đọc thân bài và **không** sửa bất kỳ tệp `.md` bài viết nào (giữ nguyên `contentHash`, `blockId` FNV-1a `1:1` với `.vitepress/plugins/tts-block-ids.ts`, và toàn bộ cache LLM `PROMPT_VERSION = "v2.0"`).
2. **Bổ sung Phụ lục Từ vựng Kỹ thuật cuối bài (`vocab_glossary`)**: Tự động trích xuất `10–25` thuật ngữ tiếng Anh chuyên ngành cốt lõi từ ngữ cảnh bài viết để đọc thành phần phụ lục ở cuối bài theo nhịp **Shadowing** (nghe phát âm tiếng Anh chuẩn Mỹ `en-US` → khoảng lặng nhại lại → nghe giải thích ngắn gọn bằng tiếng Việt từ `VieNeu-TTS` `Mai Anh`).
3. **Khắc phục 3 điểm nghẽn kỹ thuật đã đo trong nghiên cứu**:
   - `VieNeu-TTS <en>` chỉ đạt `1/11` (`9.1%`, `Mai Anh`) và `3/11` (`27.3%`, `Thiện Minh`) Whisper ASR khi đọc thuật ngữ tiếng Anh đứng độc lập — không đạt chuẩn để người học luyện phát âm/shadowing.
   - `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py` (L41–44) bỏ qua `loudnorm` cho clip `< 0.55s` và kìm gain trên clip crest factor cao `< 1.0s` (gây bước nhảy âm lượng tới `7.38 dB` với VieNeu).
   - `.vitepress/theme/components/TTSPlayer.vue` (L200) dùng điều kiện `activeCue.value?.blockId === null` nên sẽ gắn nhãn nhầm toàn bộ `vocab_glossary` thành `"🎙️ Giới thiệu Podcast"`.

### 1.2 Quyết định Chọn Track B (`am_adam` + `Mai Anh`) thay cho Đề xuất Ban đầu (`af_heart`)
- Trong báo cáo kiểm định `docs/tts-english-vocab-appendix/validation_and_handoff.md`, nhóm nghiên cứu ban đầu đề xuất giọng nữ `Kokoro-82M` `af_heart` (Grade `A`, `10/11` / `90.9%` Whisper ASR, `WER 5.0%`, `CER 0.7%`) ghép với `Mai Anh`.
- Sau khi rà soát `validation_and_handoff.md` và **nghe kiểm chứng trực tiếp trên trang A/B `scratch/vocab_research/compare_en_vocab.html`** (`sample_A` `af_heart` vs `sample_B` `am_adam`), **người dùng đã chỉ định chọn Track B**:
  - **Giọng `en-US` mặc định**: **`am_adam`** (`Kokoro-82M` qua `kokoro-onnx==0.6.1`, chạy `CPUExecutionProvider`, `fp32`, `0.0 MiB` VRAM). Trên thực nghiệm `empirical_voice_benchmark.md`, `am_adam` đạt **`10/11` (`90.9%`) Whisper ASR, `WER 5.0%` (`CER 2.1%`)** ổn định ở `0.90x–0.95x` (`10/11` ở `1.00x`, `WER 10.0%`), nổi bật nhờ phát âm phụ âm cuối rõ nét (`/d/`, `/t/`, `/z/`) và không rơi vào lỗi nuốt âm `-d` như `am_michael` (`9/11`, `WER 10.0%`).
  - **Giọng giải thích tiếng Việt (`meaning_vi_tts`)**: **`Mai Anh`** (`VieNeu-TTS-v3-Turbo`, `female_narrator`, `48,000 Hz`). Sự kết hợp **Coach Nam Mỹ (`am_adam`) + Narrator Nữ Việt (`Mai Anh`)** tạo tương phản rõ ràng giữa pha luyện phát âm tiếng Anh và pha giải thích nghĩa tiếng Việt, đồng thời giữ `ΔRMS` trung bình ở mức **`0.94 dB`** (`max 1.55 dB`) sau nâng cấp `alimiter + loudnorm`.
  - **Tính linh hoạt cấu hình**: Ghi nhận mặc định Track B (`TTS_EN_ENGINE=kokoro`, `TTS_EN_VOICE=am_adam`) trong `.env.example` và quy tắc `.agents/rules/tts-vocab-track-b.md`, vẫn cho phép đổi giọng qua biến môi trường khi cần mà không sửa mã nguồn.

### 1.3 Thông số Khóa cứng (Locked Parameters)
- **EN-US Engine & Model**: `kokoro-onnx>=0.6.1` (`0.6.1`) + `soxr>=1.2.0` (`24,000 Hz → 48,000 Hz`, `quality="VHQ"`), model tại `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}`.
- **Nhịp Shadowing chuẩn**:
  - Cue mở đầu phụ lục do **`Anh Khôi`** (`male_host`) đọc → **`750 ms`** pause.
  - Mỗi thuật ngữ (`1 TimestampCue`, `type = "vocab_glossary"`, `speaker = "en_coach"`, `blockId = null`): **`EN Pass 1 (1.00x)` → `400 ms` → `EN Pass 2 (0.95x)` → `1,050 ms`** *(khoảng lặng shadowing)* → **`VieNeu Mai Anh (meaning_vi_tts)` → `850 ms`** *(nghỉ chuyển từ)*.
  - **Bất biến tốc độ**: Tuyệt đối không hạ tốc độ Pass 2 dưới **`0.95x`** (tránh suy giảm độ rõ phụ âm đầu như `Facade` tại `0.90x–0.92x`).
- **IPA Override**: Sử dụng bảng `english_ipa_overrides` trong `shared/tts-glossary.json` qua **`kokoro.create(..., is_phonemes=True)`** (sau khi lọc theo `kokoro.tokenizer.vocab`), không dùng cú pháp `[word](/ipa/)`.
- **Schema & Phân vùng Part (`<= 30m`)**: Giữ nguyên **`schemaVersion = "2.1"`**, nâng **`PIPELINE_VERSION = "v2.2"`**; gắn cuối `parts[-1]` nếu `(parts[-1].estimated_minutes * 1.20) + ((6 + 13 * N) / 60.0) <= 28.5`, ngược lại tách thành **Part cuối chuyên biệt** (`hasIntroDialogue = false`, `hasVocabGlossary = true`).

## 2. Phạm vi & Không thuộc Phạm vi

### Trong phạm vi (In Scope)
- Trích xuất `10–25` thuật ngữ tiếng Anh theo ngữ cảnh bài (LLM JSON `vocab_v1` + 3 tầng fallback AST/glossary xác định khi offline), tách `meaning_vi` (UI sạch) và `meaning_vi_tts` (`<en>...</en>` cho `Mai Anh`, cấm phiên âm bồi).
- Tổng hợp song ngữ CPU (`Kokoro am_adam`, `0.0 MiB` VRAM) + GPU (`VieNeu Mai Anh`), sửa chuẩn hóa clip `< 1.0s` (`0.65s`-pad + `alimiter` + `loudnorm` + `5ms` fade), bỏ qua `MmsForcedAligner` cho `vocab_glossary` và ghi trực tiếp sub-phase timestamps (`VocabCueMeta`).
- Cập nhật player VitePress (`TTSPlayer.vue` + `types.ts`) sửa lỗi L200 và hiển thị Vocab Spotlight Caption theo thời gian thực.
- Lưu trữ quy tắc thường trực Track B tại `.agents/rules/tts-vocab-track-b.md` và cập nhật `.env.example`.

### Ngoài phạm vi (Out of Scope)
- Chỉnh sửa nội dung các bài viết `.md` trong kho hoặc thay đổi logic đọc thân bài `v2.0`.
- Bỏ hoặc thay thế `VieNeu-TTS-v3-Turbo` trong phần đọc thân bài tiếng Việt.
- Sử dụng Cloud TTS (`edge-tts`) hoặc engine `GPL-3.0` (`piper-tts`) làm đường chạy chính mặc định.

## 3. Files Ảnh hưởng

| File (Relative Path) | Thay đổi dự kiến |
|---|---|
| `docs/tts-english-vocab-appendix/{proposal.md,design.md,tasks.md}` | Bộ tài liệu OpenSpec chốt Track B (`am_adam` + `Mai Anh`) |
| `.agents/rules/tts-vocab-track-b.md` | Quy tắc thường trực ghi nhớ cấu hình Track B cho mọi phiên AI sau này |
| `.env.example` | Bổ sung biến tùy chọn có chú thích `# TTS_EN_ENGINE=kokoro` và `# TTS_EN_VOICE=am_adam` |
| `shared/tts-glossary.json` | Thêm `english_ipa_overrides` (mở đầu với `"Jaccard": "dʒəkˈɑːɹd"`) & bổ sung fallback RAG/ML |
| `scripts/audio_pipeline/pyproject.toml` | Thêm `"kokoro-onnx>=0.6.1"` và `"soxr>=1.2.0"` |
| `scripts/audio_pipeline/audio_pipeline/models.py` | Mở rộng `CueType`, `SpeakerRole`, thêm `VocabEntry`, `VocabCueMeta`, `has_vocab_glossary`, `vocab_term_count`, `preprocessing_version = "v2.2"` |
| `scripts/audio_pipeline/audio_pipeline/glossary.py` | Nạp `english_ipa_overrides` vào `GlossaryBundle` |
| `scripts/audio_pipeline/audio_pipeline/vocab_extractor.py` *(mới)* | Digest sạch `<= 14,000` ký tự, trích `10–25` thuật ngữ, chuẩn hóa `at K`/acronyms, cache `vocab_v1`, 3-tier AST fallback |
| `scripts/audio_pipeline/audio_pipeline/en_tts_engine.py` *(mới)* | `KokoroEnSynthesizer` (`am_adam`, `CPUExecutionProvider`, `is_phonemes=True`, `soxr` `24k→48k`) |
| `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py` | Pad `0.65s` + `alimiter` + `loudnorm` + `fade_edges(5ms)` cho `< 1.0s`, `stitch_vocab_item()`, rule nghỉ `1100/750/850 ms` |
| `scripts/audio_pipeline/audio_pipeline/cli.py` | `PIPELINE_VERSION = "v2.2"`, kiểm tra overflow `<= 28.5m`, ghép `vocab_glossary` & `VocabCueMeta` không tốn `MMS_FA` |
| `.vitepress/tts/types.ts` | Mở rộng `CueType`, `SpeakerRole`, `VocabCueMeta`, `TimestampCue.vocab`, `AudioPartEntry.hasVocabGlossary`, `ArticleAudioEntry.vocabTermCount` |
| `.vitepress/theme/components/TTSPlayer.vue` | Sửa L200 (`intro_dialogue` tách khỏi `blockId === null`), xử lý `en_coach`, Vocab Spotlight Caption Card, nhãn part `· 📚 Từ vựng` |
| `scripts/audio_pipeline/tests/test_pipeline.py` | Unit tests cho `VocabExtractor`, `KokoroEnSynthesizer`, `audio_stitcher`, overflow Part `<= 30m`, manifest `v2.1/v2.2` |
