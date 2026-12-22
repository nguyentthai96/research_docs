---
name: tts-vocab-appendix
description: >-
  Guides the creation, curation, pronunciation normalization, Track B audio synthesis,
  and verification of the end-of-article English Vocabulary & Shadowing Appendix
  (vocab_glossary) in research_docs. Activate when adding Track B vocabulary audio
  to a new or existing article, tuning English pronunciation/IPA overrides, customizing
  glossary term lists, or verifying Kokoro am_adam + VieNeu Mai Anh output.
---

# Hướng Dẫn Soạn & Xuất Bản Phụ Lục Từ Vựng Tiếng Anh (Track B)

Quy trình chuẩn để trích xuất tập hợp từ vựng tiếng Anh cốt lõi, tinh chỉnh phát âm Mỹ 100% (**Kokoro-82M `am_adam`**) kết hợp giải thích tiếng Việt (**VieNeu `Mai Anh`**), và kiểm định trước khi deploy VitePress.

> Luôn tuân thủ các ràng buộc bất biến trong `.agents/rules/tts-vocab-track-b.md` (không sửa `.md` gốc bài viết, giữ `PROMPT_VERSION = "v2.0"`, Pass 2 `>= 0.95x`, đệm `0.65s` cho clip `< 1.0s`).

## Bước 1: Tiêu chuẩn chọn lọc & biên tập tập từ vựng (`10–25` mục)

Khi để pipeline tự trích xuất (`vocab_extractor.py`) hoặc biên tập/rà soát thủ công:

1. **Giới hạn nguồn quét**:
   - Chỉ lấy nội dung chính (Title, `H2/H3`, Callouts, Bảng tổng hợp, Body).
   - **Loại bỏ**: Mục lục (`is_toc`), các mục cuối bài (`References`, `Tài liệu tham khảo`, `Nguồn`, `Acknowledgements`, `Appendix`), URL, công thức/nhiễu MathML (`caligraphic_L`, `POSTSUPERSCRIPT`).
2. **Độ lớn danh sách theo số từ sạch của bài**:
   - `< 1,000` từ: **`10–15`** thuật ngữ.
   - `1,000–3,000` từ: **`15–20`** thuật ngữ.
   - `> 3,000` từ: **`20–25`** thuật ngữ.
3. **Chất lượng & Khử trùng lặp**:
   - Chọn **thuật ngữ chuyên ngành cốt lõi** (khái niệm, metric, pattern, cơ chế kiến trúc, thuật toán).
   - **Cấm chọn**: tên biến code, tên hàm ví dụ, tên tác giả/hội nghị, hoặc từ chung chung (`table`, `example`, `user`, `file`, `setup`, `overview`, `result`, `framework`).
   - **Gộp trùng lặp**: gộp số ít/số nhiều (`hallucination` / `hallucinations`) và gộp cặp viết tắt–tên đầy đủ cùng xuất hiện (`MRR (Mean Reciprocal Rank)`) thành **1 mục đại diện**.

## Bước 2: Chuẩn hóa văn bản kép (`EN` cho Kokoro & `VI` cho VieNeu/UI)

Mỗi mục từ vựng bắt buộc tách sạch **4 trường** theo bảng sau:

| Trường | Mục đích | Quy tắc chuẩn (Đã kiểm chứng thực nghiệm) | Ví dụ chuẩn |
|---|---|---|---|
| `term` | Hiển thị trên UI | Giữ nguyên ký hiệu học thuật gốc cho người đọc | `Recall@K`, `NDCG@K`, `LLM-as-a-Judge` |
| `termTts` | Đọc bằng `Kokoro am_adam` | Đổi `@K` → ` at K`; gạch nối/gạch chéo → khoảng trắng; tách chữ các từ viết tắt đọc từng chữ (`MRR` → `M R R`, `NDCG` → `N D C G`, `CI/CD` → `C I C D`); giữ từ ghép đọc tự nhiên (`RAG`, `KAG`, `RAGAS`, `AUROC`, `Jaccard`) | `Recall at K`, `N D C G at K`, `L L M as a Judge` |
| `meaningVi` | Hiển thị trong Vocab Spotlight | **1 câu ngắn `12–28` từ** bám sát ngữ cảnh bài viết. Tiếng Việt sạch, **không** chứa thẻ `<en>`, **cấm** chữ phiên âm bồi (`"tốp ca"` → viết `"top K"`) | `Thước đo chất lượng xếp hạng của top K kết quả truy xuất đầu tiên.` |
| `meaningViTts` | Đọc bằng `VieNeu Mai Anh` | Giữ nguyên câu `meaningVi` nhưng bọc từ/chữ cái tiếng Anh quan trọng bằng `<en>...</en>` (`sanitize_vieneu_tts_text`) | `Thước đo chất lượng xếp hạng của <en>top K</en> kết quả truy xuất đầu tiên.` |

### Kiểm tra ngoại lệ phát âm (`english_ipa_overrides`)
- `kokoro-onnx==0.6.1` **bỏ qua** cú pháp inline `[word](/ipa/)`.
- Khi phát hiện từ đọc lệch trọng âm (ví dụ `Jaccard`, `Dijkstra`, `Homophily`), **phải**:
  1. Kiểm tra chuỗi IPA `espeak-ng` có nằm trọn trong `set(kokoro.tokenizer.vocab.keys())`.
  2. Test phát âm + `Whisper` ASR ở `speed=0.95` trên giọng **`am_adam`**.
  3. Thêm cặp `"Word": "<ipa>"` vào `english_ipa_overrides` trong `shared/tts-glossary.json` (pipeline sẽ tự gọi `kokoro.create(..., is_phonemes=True)`).

## Bước 3: Chạy Pipeline tạo Audio chuẩn `v2.2`

1. Đảm bảo proxy LLM đang bật (kiểm tra `OPENAI_BASE_URL` trong `.env.local` — hoặc chạy offline AST fallback bằng `--no-llm` nếu không cần gọi LLM).
2. Chạy cho 1 bài viết (bỏ `--force` nếu dùng `--resume` cho bài mới chưa lên `v2.2`):
   ```bash
   cd scripts/audio_pipeline
   HF_HUB_OFFLINE=1 .venv/bin/python -m audio_pipeline.cli \
     --article <duong-dan-tuong-doi.md> \
     --bitrate 24 \
     --device cuda
   ```
3. Kiểm tra nhanh cấu trúc đầu ra trong `public/audio/<slug>/`:
   - `part-*.timestamps.json`: có cue mở đầu `Anh Khôi` (`type: "vocab_glossary"`, `blockId: null`, `vocab: null`) và `10–25` cue `en_coach` có `vocab.{enPass1EndMs, enPass2StartMs, enPass2EndMs, viStartMs}` tăng dần nghiêm ngặt.
   - `public/audio/audio-manifest.json`: `preprocessingVersion: "v2.2"`, `vocabTermCount > 0`, part chứa phụ lục có `hasVocabGlossary: true` và thời lượng mỗi part `<= 30 phút`.

## Bước 4: Nghiệm thu chất lượng trước khi Commit & Deploy

1. **Chạy Unit Tests**:
   ```bash
   cd scripts/audio_pipeline && HF_HUB_OFFLINE=1 .venv/bin/pytest -v tests/test_pipeline.py
   ```
2. **Kiểm tra `.opus` & vệ sinh bảo mật**:
   - Đảm bảo không có từ `"tốp ca"`, không có đường dẫn máy cá nhân hoặc API key lọt vào JSON/docs (`rg -n '(/home/|/Users/|sk-)'`).
   - Nếu mới bổ sung từ/IPA lạ vào `shared/tts-glossary.json`, test `en1 (1.00x)` / `en2 (0.95x)` qua `kokoro.tokenizer.phonemize` hoặc `openai/whisper-base` (`HF_HUB_OFFLINE=1`) và kiểm tra chênh lệch RMS giữa `am_adam` và `Mai Anh` (`<= ~2.5 dB`).
3. **Build & Kiểm thử giao diện VitePress (`Playwright`)**:
   - Chạy `npm run docs:build`, kiểm tra bài trên `npm run docs:preview` ở cả Desktop và Mobile (`375px`): 0 lỗi console, `HTTP 206 Partial Content`, nhãn `📚 Từ vựng: ...` hiển thị đúng, 5 pha `Vocab Shadowing` chuyển đúng mốc ms, không tràn ngang `.tts-player`.
