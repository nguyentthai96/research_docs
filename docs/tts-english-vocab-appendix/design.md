---
type: design
change: tts-english-vocab-appendix
date: "2026-12-22"
---

# Design: Phụ Lục Từ Vựng Tiếng Anh Shadowing (`vocab_glossary` — Track B)

## 1. Kiến trúc Tổng thể & Ghi nhận Track B (`am_adam` + `Mai Anh`)

### 1.1 Bất biến Bảo toàn Thân bài & Cache `v2.0`
- Không sửa bất kỳ tệp `.md` nguồn nào trong kho; giữ nguyên thuật toán trích `ArticleBlock` và `block_id = b-{idx:04d}-{fnv1a_hex6}` trong `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` để khớp `1:1` với `.vitepress/plugins/tts-block-ids.ts`.
- Giữ nguyên luồng đọc thân bài (`intro_dialogue → toc → heading/body/callout/table`) và giữ nguyên **`PROMPT_VERSION = "v2.0"`** trong `scripts/audio_pipeline/audio_pipeline/preprocessor.py` nhằm tái sử dụng `100%` cache block đã tiền xử lý tại `.cache/audio_pipeline/llm/`.
- Phụ lục từ vựng (`vocab_glossary`) được gắn thuần túy ở lớp audio/timestamps cuối bài (`blockId = null`) dưới dạng **1 cue mở đầu của `Anh Khôi`** + **`N` cue từ vựng nối tiếp**.

### 1.2 Lý do Chốt Track B thay cho `af_heart`
- Trong bước đối chiếu thực nghiệm (`docs/tts-english-vocab-appendix/validation_and_handoff.md`), `af_heart` (`Grade A`, `10/11` ASR, `WER 5.0%`, `CER 0.7%`) là phương án gợi ý ban đầu về độ mượt tự nhiên.
- Sau khi nghe thực tế trên `scratch/vocab_research/compare_en_vocab.html` (`sample_A` vs `sample_B`), người dùng chọn **Track B (`am_adam` + `Mai Anh`)**:
  - **`am_adam`** (`Kokoro-82M`, `kokoro-onnx==0.6.1`, `CPUExecutionProvider`, `fp32`, `0.0 MiB` VRAM) giữ vững **`10/11` (`90.9%`) Whisper-base ASR, `WER 5.0%` (`CER 2.1%`)** tại `0.90x–0.95x` (`10/11` tại `1.00x`, `WER 10.0%`), âm phụ âm cuối rõ ràng và dứt khoát cho người học shadowing.
  - **`Mai Anh`** (`VieNeu-TTS-v3-Turbo`, `female_narrator`, `48,000 Hz`) đảm nhận đọc `meaning_vi_tts`, tạo độ tách biệt vai trò rõ rệt (`en_coach` Nam Mỹ ↔ `female_narrator` Nữ Việt) và đạt `ΔRMS` trung bình **`0.94 dB`** (`max 1.55 dB`) sau khi áp dụng bộ tiền xử lý `alimiter + 0.65s pad + loudnorm`.

---

## 2. Data Contract & Tương thích Schema (`models.py`, `.vitepress/tts/types.ts`)

Giữ **`schemaVersion = "2.1"`** (vì `.vitepress/tts/streaming/range-streamer.ts` L34 và `scripts/audio_pipeline/tests/test_integration_live.py` L129 kiểm tra chặt giá trị `'2.1'`) và chỉ mở rộng các trường tùy chọn tương thích ngược; nâng **`PIPELINE_VERSION = "v2.2"`** để `--resume` tự động nâng cấp các bài `v2.1` cũ.

### 2.1 Python (`scripts/audio_pipeline/audio_pipeline/models.py`)
- `SpeakerRole = Literal["male_host", "female_narrator", "en_coach"]`
- `CueType = Literal["intro_dialogue", "heading", "callout", "toc", "body", "vocab_glossary"]`
- `VocabEntry`:
  - `term: str` — Dạng hiển thị UI chuẩn (vd. `"Recall@K"`, `"Jaccard"`).
  - `term_tts: str` — Chuỗi chuẩn hóa cho `Kokoro` đọc `en-US` (vd. `"Recall at K"`, `"M R R"`).
  - `ipa: Optional[str] = None` — IPA override lấy từ `glossary.english_ipa_overrides` (vd. `"dʒəkˈɑːɹd"`).
  - `part_of_speech: str = "noun phrase"` — Từ loại ngắn hiển thị trong player.
  - `meaning_vi: str = ""` — Giải thích tiếng Việt sạch cho UI (vd. `"top K"`, không chứa thẻ `<en>` hay phiên âm bồi).
  - `meaning_vi_tts: str = ""` — Văn bản đã qua `sanitize_vieneu_tts_text()` (có thẻ `<en>...</en>`) cho `VieNeu Mai Anh` đọc.
  - Cung cấp `to_dict()` và `from_dict()` để serialize/deserialize cache `.cache/audio_pipeline/vocab/` an toàn.
- `VocabCueMeta`:
  - Trường Python: `term`, `term_tts`, `ipa`, `part_of_speech`, `meaning_vi`, `en_pass1_end_ms`, `en_pass2_start_ms`, `en_pass2_end_ms`, `vi_start_ms`.
  - `to_dict()` xuất camelCase: `{term, termTts, ipa, partOfSpeech, meaningVi, enPass1EndMs, enPass2StartMs, enPass2EndMs, viStartMs}` (tất cả mốc ms tính theo **thời gian tuyệt đối trong Audio Part hiện tại**).
- `UtteranceSpec`: thêm `vocab_entry: Optional[VocabEntry] = None`.
- `TimestampCue`: thêm `vocab: Optional[VocabCueMeta] = None`, chỉ serialize key `"vocab"` vào `.timestamps.json` khi `self.vocab is not None`.
- `AudioPartMeta`: thêm `has_vocab_glossary: bool = False` → `"hasVocabGlossary"`.
- `ArticleManifestEntry`: thêm `vocab_term_count: int = 0` → `"vocabTermCount"`, đặt mặc định `preprocessing_version: str = "v2.2"`.

### 2.2 TypeScript (`.vitepress/tts/types.ts`)
- `CueType = 'intro_dialogue' | 'heading' | 'callout' | 'toc' | 'body' | 'vocab_glossary'`
- `SpeakerRole = 'male_host' | 'female_narrator' | 'en_coach'`
- `VocabCueMeta`: `{ term: string; termTts: string; ipa?: string | null; partOfSpeech?: string; meaningVi: string; enPass1EndMs: number; enPass2StartMs: number; enPass2EndMs: number; viStartMs: number; }`
- `TimestampCue`: thêm `vocab?: VocabCueMeta;`
- `AudioPartEntry`: thêm `hasVocabGlossary?: boolean;`
- `ArticleAudioEntry`: thêm `vocabTermCount?: number;`

---

## 3. Từ điển IPA & Bộ trích xuất Ngữ cảnh (`shared/tts-glossary.json`, `glossary.py`, `vocab_extractor.py`)

### 3.1 `shared/tts-glossary.json` & `glossary.py`
- Bổ sung nhánh `"english_ipa_overrides": {"Jaccard": "dʒəkˈɑːɹd"}` (và các ngoại lệ tên riêng/từ mượn đã kiểm chứng nếu cần) mà không làm xáo trộn `schemaVersion` hay các bảng `vieneu_overrides` / `tech_dictionary` / `english_pronunciation` hiện có.
- `GlossaryBundle` trong `scripts/audio_pipeline/audio_pipeline/glossary.py` thêm trường `english_ipa_overrides: dict[str, str] = field(default_factory=dict)` được nạp trong `load_glossary()`.

### 3.2 `VocabExtractor` (`scripts/audio_pipeline/audio_pipeline/vocab_extractor.py`)
- Hằng số `VOCAB_PROMPT_VERSION = "vocab_v1"`; class `VocabExtractor(cfg: PreprocessConfig, glossary: GlossaryBundle, cache_dir: Optional[Path] = None)` (mặc định trỏ `.cache/audio_pipeline/vocab/` cùng cấp `cfg.cache_dir.parent / "vocab"`).
- `extract_vocab(self, title: str, slug: str, blocks: list[ArticleBlock], content_hash: str, language_mix: str) -> tuple[list[VocabEntry], str]`:
  1. **Clean Digest (`<= 14,000` ký tự)**: Loại bỏ các block `is_toc == True`, loại bỏ mọi section `h2` thuộc nhóm `References / Tài liệu tham khảo / Nguồn / Acknowledgements / Appendix` và block con của chúng, lọc nhiễu MathML/LaTeX (`start_POSTSUPERSCRIPT`, `caligraphic_L`, `$...$`, URL). Ưu tiên giữ `title`, toàn bộ `h2/h3`, `callout`, hàng tiêu đề/nội dung chính của `table`, và lấy mẫu đều các đoạn `body`.
  2. **Định lượng thích nghi (`10–25` từ)**: Bài `< 1,000` từ lấy `10–15`; `1,000–3,000` từ lấy `15–20`; `> 3,000` từ lấy `20–25` thuật ngữ cốt lõi (loại bỏ tên biến code, stopword phổ thông, tên tác giả).
  3. **Chuẩn hóa `term_tts` & `ipa`**: Chuyển `@K` / `@k` → `" at K"` (`Recall@K` → `"Recall at K"`), tách ký tự viết tắt dễ đọc nhầm (`MRR` → `"M R R"`, `NDCG` → `"N D C G"`, `AUROC` → `"A U R O C"`), giữ tự nhiên các từ/acronym đọc liền được (`RAG`, `Faithfulness`, `Ground truth`); tra `ipa` theo khớp chính xác hoặc token từ độc lập không phân biệt hoa/thường trong `glossary.english_ipa_overrides`.
  4. **Tách `meaning_vi` vs `meaning_vi_tts` & Khử trùng lặp**: Khử trùng lặp không phân biệt hoa/thường, gộp cặp viết tắt–tên đầy đủ cùng xuất hiện; `meaning_vi` giữ văn bản tiếng Việt sạch (`"top K"`), còn `meaning_vi_tts` đi qua `sanitize_vieneu_tts_text(..., self.glossary)` để bọc `<en>...</en>` cho `Mai Anh`, tuyệt đối không dùng chữ phiên âm bồi kiểu `"tốp ca"`.
  5. **Cache & Circuit Breaker**: Lưu JSON tại `.cache/audio_pipeline/vocab/{sha256}.json` với khóa `sha256(f"{VOCAB_PROMPT_VERSION}|{content_hash}|{language_mix}|{glossary.glossary_hash}|{model_or_fallback}")`. Khi proxy lỗi (`APIConnectionError`, `AuthenticationError`, `PermissionDeniedError`), chuyển sang fallback 3 tầng và **không ghi** kết quả `ast_fallback` vào slot cache của LLM.
  6. **3-Tier Deterministic Fallback**: (1) trích định nghĩa tiếng Việt liền kề trong block/bảng Markdown; (2) tra `glossary.tech_dictionary`; (3) sinh câu chỉ dẫn tiếng Việt dựa theo tiêu đề `H2` cho bài 100% tiếng Anh.

---

## 4. Tổng hợp `en-US` Thuần CPU (`en_tts_engine.py`)

- Thêm dependency `"kokoro-onnx>=0.6.1"` và `"soxr>=1.2.0"` vào `scripts/audio_pipeline/pyproject.toml`.
- Module mới `scripts/audio_pipeline/audio_pipeline/en_tts_engine.py` định nghĩa `KokoroEnSynthesizer`:
  - `__init__(self, cache_dir: Optional[Path] = None, default_voice: str = "am_adam", lang: str = "en-us")`:
    - Thư mục model mặc định: `.cache/audio_pipeline/kokoro/` (chứa `kokoro-v1.0.onnx`, `voices-v1.0.bin`; chỉ tải từ `thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0` nếu thiếu).
    - Đọc biến môi trường `TTS_EN_VOICE` (fallback `"am_adam"`).
    - Lazy-load `kokoro_onnx.Kokoro` ép chạy **`CPUExecutionProvider`** (`fp32`, `0.0 MiB` VRAM).
  - `synthesize(self, text: str, *, speed: float = 1.0, voice: Optional[str] = None, ipa_override: Optional[str] = None, ipa_map: Optional[dict[str, str]] = None) -> np.ndarray`:
    - Kiểm tra `ipa_override` hoặc đối chiếu `ipa_map` (exact hoặc standalone word token).
    - Nếu có chuỗi IPA: lọc ký tự strictly qua `set(self._kokoro.tokenizer.vocab)` và gọi `self._kokoro.create(filtered_ipa, voice=v, speed=speed, lang=self.lang, is_phonemes=True)`.
    - Nếu không có IPA: làm sạch ký tự trang trí và gọi `self._kokoro.create(clean_text, voice=v, speed=speed, lang=self.lang, is_phonemes=False)` (bảo đảm dấu chấm kết thúc ổn định prosody theo benchmark `10/11`).
    - Resample `24_000 Hz → 48_000 Hz` mono `float32` qua `soxr.resample(wav, 24_000, 48_000, quality="VHQ")`.
  - `unload(self) -> None`: giải phóng tham chiếu model sạch sẽ.

---

## 5. Nhịp Shadowing & Sửa lỗi Âm lượng Clip Ngắn (`audio_stitcher.py`)

### 5.1 Nâng cấp `normalize_utterance_two_pass()`
- Thay thế nhánh bỏ qua `< 0.55s` (L41–44 cũ) bằng xử lý thống nhất cho clip ngắn `short_pad = wav.size < int(1.0 * sr)`:
  1. Nếu `short_pad`: đệm tạm **`0.65s`** (`pad_n = int(0.65 * sr)`) giá trị `0.0` ở cả hai đầu clip.
  2. Chạy 2-pass `ffmpeg`: **`alimiter=limit=0.84:attack=3:release=40:level=disabled`** trước **`loudnorm=I=-16.0:TP=-1.5:LRA=11`** (giữ 2-pass `linear=true` với thông số đo từ Pass 1).
  3. Cắt bỏ chính xác `pad_n` mẫu ở hai đầu (nếu đã đệm) và áp dụng **`fade_edges(out, sr=sr, ms=5.0)`** (`5 ms` fade-in/out) giúp `max_boundary_jump = 0.0` và hạ `ΔRMS` giữa `am_adam` và `VieNeu` xuống còn `0.94 dB` TB (`1.55 dB` max).

### 5.2 Quy tắc Khoảng nghỉ & `stitch_vocab_item()`
- Cập nhật `pause_ms_between(...)` (giữ nguyên 100% các rule `intro_dialogue`, `toc`, `heading`, `callout`, `body` hiện có):
  - Từ cue không phải `vocab_glossary` sang cue mở đầu `vocab_glossary`: **`1,100 ms`**.
  - Từ cue mở đầu `vocab_glossary` (`speaker == "male_host"`, `Anh Khôi`) sang thuật ngữ đầu tiên (`speaker == "en_coach"`): **`750 ms`**.
  - Giữa hai `TimestampCue` `vocab_glossary` liên tiếp: **`850 ms`**.
- Hàm `stitch_vocab_item(wav_en_1, wav_en_2, wav_vi, sr=SAMPLE_RATE) -> tuple[np.ndarray, int, int, int, int]`:
  - Chuẩn hóa (`normalize_utterance_two_pass`) và cắt khoảng lặng thừa (`trim_utterance_silence`) riêng lẻ cho từng clip con `wav_en_1`, `wav_en_2`, `wav_vi`.
  - Ghép nối theo chuỗi: `[en_1] + 400 ms im lặng + [en_2] + 1,050 ms im lặng + [vi]`.
  - Trả về `(combined_wav, rel_en1_end_ms, rel_en2_start_ms, rel_en2_end_ms, rel_vi_start_ms)` tính từ đầu `combined_wav`.
- `StitchedSegment` bổ sung `vocab_meta: Optional[VocabCueMeta] = None`; `stitch_part_audio(..., vocab_subclips: dict[str, tuple[Any, np.ndarray, np.ndarray, np.ndarray]] | None = None)` giữ tương thích ngược 100% cho mọi caller cũ, và khi gặp `cue_id` trong `vocab_subclips` thì cộng thêm `start_ms` vào các mốc tương đối để điền `VocabCueMeta` tuyệt đối.

---

## 6. Điều phối `Part <= 30m` & Pipeline `v2.2` (`cli.py`)

1. Nâng `PIPELINE_VERSION = "v2.2"` (giữ `PROMPT_VERSION = "v2.0"` để giữ cache thân bài).
2. Gọi `VocabExtractor.extract_vocab()` lấy `vocab_entries` (`10–25` từ).
3. Tính ước lượng thời lượng phụ lục `est_vocab_minutes = (6 + 13 * len(vocab_entries)) / 60.0` và kiểm tra ngưỡng an toàn trên `parts[-1]`:
   - Nếu `(parts[-1].estimated_minutes * 1.20) + est_vocab_minutes <= 28.5`: gắn phụ lục vào cuối `parts[-1]` (`has_vocab_glossary = True`).
   - Ngược lại (vd. `papers/06_cluster_aware_anomaly.md` có Part 6 đã `26.96m` AST): tạo **Part cuối chuyên biệt** (`part_index = len(parts)`, `title = f"Phần {len(parts) + 1}: Từ Vựng Kỹ Thuật (English Glossary)"`, `start_h2_slug = None`, `end_h2_slug = None`, `blocks = []`, `has_intro_dialogue = False`, `has_vocab_glossary = True`).
4. Tổng hợp tại Stage A:
   - Cue mở đầu phụ lục (`Anh Khôi`, `speaker="male_host"`, `cue_type="vocab_glossary"`, `block_id=None`) bằng `VieNeuSynthesizer` (đọc câu giới thiệu ngắn).
   - Các sub-clip `en_1` (`speed=1.00`) và `en_2` (`speed=0.95`) tổng hợp bằng `KokoroEnSynthesizer` (`am_adam`, CPU `0.0 MiB` VRAM, truyền `ipa_override=entry.ipa`, `ipa_map=glossary.english_ipa_overrides`); sub-clip `vi` (`entry.meaning_vi_tts`) tổng hợp bằng `VieNeuSynthesizer` (`Mai Anh`).
5. Tại Stage B (`MmsForcedAligner`): **bỏ qua alignment cho `vocab_glossary`** (`seg.cue_type in ("intro_dialogue", "vocab_glossary")`), dùng trực tiếp `seg.vocab_meta` từ `audio_stitcher.py` (`0 ms` chi phí GPU alignment thêm). Ghi `vocab_term_count = len(vocab_entries)` vào `ArticleManifestEntry`.

---

## 7. Giao diện Player & Sửa lỗi `TTSPlayer.vue` L200

1. **Sửa nhánh `progressLabel` (L200)**:
   - Tách riêng `activeCue.value?.type === 'intro_dialogue'` (`'🎙️ Giới thiệu Podcast (2 giọng · Anh Khôi & Mai Anh)'`) khỏi kiểm tra `blockId === null`.
   - Khi `activeCue.value?.type === 'vocab_glossary'`: nếu có `activeCue.value.vocab`, hiển thị `'📚 Từ vựng: ' + term + (partOfSpeech ? ' (' + partOfSpeech + ')' : '')`; nếu là cue mở đầu phụ lục (`vocab` undefined), hiển thị `'📚 Phụ lục Từ vựng Tiếng Anh (Kokoro US · am_adam & Mai Anh)'`.
   - Xử lý nhãn speaker `en_coach` sạch sẽ, không gán nhầm thành giọng nữ/host.
2. **Real-time Vocab Spotlight Caption Card**:
   - Khi `prebakedMode && activeCue?.type === 'vocab_glossary' && activeCue.vocab`, hiển thị pill `📚 Vocab Shadowing` và trạng thái pha theo thời gian thực (`currentTimeMs` so với `VocabCueMeta`):
     - `< enPass1EndMs` → `'🔊 Lần 1 (1.00x)'`
     - `< enPass2StartMs` → `'⏸️ Chuẩn bị'`
     - `< enPass2EndMs` → `'🐢 Lần 2 (0.95x)'`
     - `< viStartMs` → `'🗣️ Nghe & Nhại lại'`
     - `>= viStartMs` → `'🇻🇳 Giải thích'`
   - Hiển thị rõ `term`, `ipa` (nếu có), và `meaningVi` bằng VitePress CSS variables (`--vp-c-bg-soft`, `--vp-c-brand-1`, `--vp-c-text-1/2`), không tràn ngang trên mobile.
3. **Part Selector & Navigation**:
   - Trong `<select>`, bổ sung nhãn `· 📚 Từ vựng` cho part có `p.hasVocabGlossary`.
   - `syncPrebakedHighlight`: khi `blockId === null`, xóa `.tts-reading` an toàn và không cuộn DOM. Phím `→`/`←` nhảy trọn vẹn từng từ vựng.

---

## 8. Chiến lược Kiểm thử

- **Unit & Regression (`scripts/audio_pipeline/tests/test_pipeline.py`)**:
  - Chuẩn hóa `Recall@K → Recall at K`, tách acronym (`MRR → M R R`), khử trùng lặp, tách `meaning_vi` vs `meaning_vi_tts`, cache isolation khi LLM proxy lỗi/offline, và 3-tier fallback.
  - Quy tắc overflow Part `<= 30m` trên bài mẫu dài `papers/06_cluster_aware_anomaly.md` (xác nhận tách Part 7).
  - `KokoroEnSynthesizer`: `default_voice == "am_adam"`, resample `24k→48k`, `is_phonemes=True` trên `Jaccard`.
  - `audio_stitcher.py`: pad `0.65s` + `alimiter + loudnorm + fade_edges(5ms)` cho clip `< 1.0s`, `stitch_vocab_item()` mốc tương đối `400 ms / 1,050 ms`, khoảng nghỉ `1100 / 750 / 850 ms`, tương thích manifest `v2.1/v2.2`.
- **Frontend Build & Playwright E2E**:
  - Chạy `npx vue-tsc --noEmit` và `npm run docs:build` pass sạch.
  - Kiểm thử trình duyệt thực tế bằng Playwright với bài pre-baked đơn phần (`guides/rag_kag_evaluation_guide`) và bài đa phần tách Part cuối: xác nhận DOM thân bài giữ nguyên, `progressLabel` không hiển thị nhầm `"Giới thiệu Podcast"` ở phụ lục, Vocab Spotlight Caption đổi đúng 5 pha thời gian thực, responsive mobile không tràn ngang, 0 console/network errors.
