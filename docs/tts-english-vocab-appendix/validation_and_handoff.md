---
type: validation_and_handoff
feature: tts-english-vocab-appendix
date: "2026-12-22"
status: verified_ready_for_openspec
schema_target: "v2.1 (additive) / PIPELINE_VERSION v2.2"
---

# Báo Cáo Kiểm Định & Bàn Giao Kiến Trúc: Phụ Lục Từ Vựng Tiếng Anh (`tts-english-vocab-appendix`)

> **Kết luận kiểm định**: Toàn bộ gói nghiên cứu (`web_research.md`, `opensource_findings.md`, `current_system_and_vocab_design.md`, `empirical_voice_benchmark.md`) và bộ mẫu nghe A/B (`scratch/vocab_research/`) đã được kiểm tra chéo đầy đủ với mã nguồn dự án, dữ liệu AST toàn kho (`81` bài), `benchmark_results.json`, và HTTP status thực tế (`30/30` URL trả `200`). Gói tài liệu **ĐẠT CHUẨN** để chuyển sang giai đoạn `/wf_brainstorm_openspec` / `/wf_openspec` sau khi **chốt 4 điểm đồng bộ kỹ thuật** được liệt kê tại Mục 2 bên dưới.

---

## 1. Kết Quả Kiểm Định Toàn Diện (Audit Summary)

### 1.1 Bảng kiểm tuân thủ & tính toàn vẹn dữ liệu

| Hạng mục kiểm tra | Phạm vi / Phương pháp kiểm tra | Kết quả quan sát thực tế | Trạng thái |
|---|---|---|:---:|
| **Đủ 4 báo cáo thành phần** | Kiểm tra `docs/tts-english-vocab-appendix/` | `web_research.md` (151 dòng), `opensource_findings.md` (280 dòng), `current_system_and_vocab_design.md` (325 dòng), `empirical_voice_benchmark.md` (210 dòng) | ✅ PASS |
| **Chống lộ đường dẫn tuyệt đối & secrets** | Quét regex đường dẫn tuyệt đối người dùng và prefix API key toàn bộ `docs/tts-english-vocab-appendix/*.md` và `compare_en_vocab.html` | **0** đường dẫn tuyệt đối, **0** secrets/API keys trong tất cả tài liệu và HTML | ✅ PASS |
| **Không chỉnh sửa mã nguồn dự án** | Kiểm tra `git status --short` và timestamp tệp | Không sửa bất kỳ file `.py`, `.ts`, `.vue`, `.md` bài viết, `pyproject.toml` hay `uv.lock` nào (`public/audio/audio-manifest.json` giữ nguyên timestamp trước khi phiên nghiên cứu bắt đầu) | ✅ PASS |
| **Xác minh 100% citation URLs** | Kiểm tra HTTP HEAD/GET từng URL trích dẫn trong cả 4 file | **30/30 URL bên ngoài trả HTTP `200`** (16 unique URLs trong `web_research.md`, 18 unique URLs trong `opensource_findings.md`, 30 unique kết hợp) + `1` endpoint local `http://127.0.0.1:8045/v1` | ✅ PASS |
| **Khớp số liệu AST & codebase** | Chạy `parse_markdown_file` + `split_blocks_into_parts` trên 81 bài & đọc trực tiếp các file được trích dẫn | Khớp 100% số bài (`81`), số parts (`105`), phân bố (`76 vi-en / 5 en / 0 vi`), 4 bài mẫu (`rag_kag`: 106 blocks/1,048 từ/6.76m; `vietnamese-tts`: 166 blocks/1,765 từ/11.39m; `02-structural`: 100 blocks/729 từ/4.70m; `06_cluster`: 260 blocks/20,846 từ/6 parts `[26.3, 26.21, 13.76, 23.72, 17.54, 26.96]`), cùng các dòng lỗi tại `TTSPlayer.vue` L200 và `audio_stitcher.py` L41–44 | ✅ PASS |
| **Khớp số liệu scoring & package `.venv`** | Tính lại ma trận trọng số 7 tiêu chí và đọc `importlib.metadata` trong `scripts/audio_pipeline/.venv` | Toán học ma trận khớp tuyệt đối (Kokoro `9.05`, Piper `8.30`, KittenTTS `8.175→8.18`, Edge `7.975→7.98`, Supertonic `7.30`, Chatterbox `6.575→6.58`, StyleTTS2 `6.05`, MeloTTS `5.875→5.88`); phiên bản trong `.venv` khớp từng gói (`kokoro-onnx==0.6.1`, `piper-tts==1.9.2`, `edge-tts==7.4.2`, `vieneu==3.8.7`, `onnxruntime==1.32.0`, `soxr==1.2.0`, `numpy==2.5.5`) | ✅ PASS |
| **Hiện vật nghe thử `scratch/vocab_research/`** | Kiểm tra tồn tại, header WAV (`wave`), `node --check` trên `<script>` HTML và đối chiếu `benchmark_results.json` (`171,799 bytes`) | `compare_en_vocab.html` (`45,725 bytes`, `node --check` exit `0`, nhúng đủ 4 track) + 4 file `.wav` (`sample_A` `116.64s` / `11,197,004 B`, `sample_B` `109.72s` / `10,532,684 B`, `sample_C` `79.34s` / `7,616,684 B`, `sample_D` `115.88s` / `11,124,524 B`), tất cả chuẩn `48,000 Hz`, mono, 16-bit PCM, `-16.5..-16.7 LUFS`, `max_boundary_jump = 0.0` | ✅ PASS |

---

## 2. Đồng Bộ & Chốt 4 Điểm Sai Khác Giữa Các Báo Cáo (Cross-Report Reconciliation)

Trong quá trình rà soát chéo, không có mâu thuẫn dữ liệu làm sai lệch kết luận chính, nhưng có **4 điểm khác biệt giữa bản thiết kế đề xuất ban đầu và kết quả đo thực nghiệm / mã nguồn thực tế** cần khóa cứng trước khi viết OpenSpec:

| # | Điểm cần chốt | Trong báo cáo trước (`web_research` / `opensource` / `current_system`) | Thực chứng kiểm định (`empirical_voice_benchmark` / mã nguồn thật) | **Quyết định CHỐT cho OpenSpec** |
|---|---|---|---|---|
| **1** | **Tốc độ Pass 2 & nhịp Shadowing** | `current_system_and_vocab_design.md` (§4.2) đề xuất tạm thời `1.0x → 400 ms → 0.92x → 900 ms → VieNeu → 1,000 ms` (và ghi chú chờ số liệu từ `@en-benchmarker` để chốt). | `empirical_voice_benchmark.md` đo thực tế cho thấy `Kokoro af_heart` đạt **`10/11 (90.9%, WER 5.0%, CER 0.7%)`** ở `0.95x` & `1.00x`, nhưng tụt xuống **`9/11` (`WER 25.0%`)** ở `0.92x` (`Facade -> "If it's sad."`) và **`8/11` (`WER 30.0%`)** ở `0.90x`. | **Chốt nhịp mặc định**: `Pass 1 (1.00x) → 400 ms → Pass 2 (0.95x) → 1,050 ms (shadowing gap) → VieNeu Mai Anh → 850 ms`. Giữ `est_vocab_minutes = (6 + 13 * N) / 60.0` làm ngưỡng dự phòng an toàn (`~10.6s/từ` thực tế so với trần tính `13s/từ`). |
| **2** | **Cơ chế IPA Override trong `kokoro-onnx==0.6.1`** | `web_research.md` (L123) và `opensource_findings.md` (L94, L192, L273) nhắc tới cú pháp inline `[word](/ipa/)` (đặc trưng của bản PyTorch `kokoro`/`misaki`). | Kiểm tra trực tiếp mã nguồn `kokoro_onnx.Kokoro._prepare()` & `Tokenizer.phonemize()` trong `.venv` xác nhận `kokoro-onnx==0.6.1` dùng `phonemizer` (`espeak-ng`) và **không parse `[word](/ipa/)`**. Ngược lại, `empirical_voice_benchmark.md` đã kiểm chứng API **`kokoro.create(ipa, ..., is_phonemes=True)`** sửa thành công `Jaccard` bằng `"dʒəkˈɑːɹd"` (Whisper nghe đúng trọng âm âm tiết 2 `'Jakar.'`/`'Jakard.'` thay vì `'Jackard.'`). | **Chốt API IPA**: Thêm bảng `english_ipa_overrides` trong `shared/tts-glossary.json`; khi khớp từ ngoại lệ, truyền chuỗi IPA chuẩn `espeak` (đã lọc qua `kokoro.tokenizer.vocab`) kèm tham số **`is_phonemes=True`**, tuyệt đối **không** dùng cú pháp `[word](/ipa/)`. |
| **3** | **Chuẩn hóa âm lượng clip ngắn & crest factor (`audio_stitcher.py`)** | `current_system_and_vocab_design.md` (§4.1) đề xuất xử lý riêng clip `< 0.55s` bằng đệm tạm `600 ms` trước `loudnorm`. | `empirical_voice_benchmark.md` (§6) phát hiện **lỗi kép**: không chỉ clip `< 0.55s` bị bỏ qua `loudnorm`, mà cả clip `0.6s–1.02s` có crest factor cao (như `am_michael` đọc `"hallucination"`) bị `loudnorm` kìm gain xuống `-22.4 LUFS` (lệch tối đa `7.38 dB` với `VieNeu`). | **Chốt pipeline tiền xử lý cho `vocab_glossary`**: Mọi clip `< 1.0s` được đệm tạm `0.65s` im lặng, chạy **`alimiter=limit=0.84:attack=3:release=40:level=disabled`** trước **`loudnorm=I=-16.0:TP=-1.5:LRA=11`**, cắt đệm và thêm `fade_edges(5 ms)` (giảm `ΔRMS` TB xuống `0.83 dB`, max `1.35 dB` cho `af_heart + Mai Anh`, bảo toàn `10/11` ASR và `max_boundary_jump = 0.0`). |
| **4** | **Lựa chọn giọng dự phòng & tách `meaning_vi` / `meaning_vi_tts`** | `opensource_findings.md` cảnh báo `am_adam` bị `VOICES.md` xếp Grade `F+` (ưu tiên `am_michael` Grade `C+`), trong khi `empirical_voice_benchmark.md` đo được `am_adam` đạt `10/11` ASR (`WER 5.0%`) còn `am_michael` đạt `9/11` (`WER 10.0%`). Ngoài ra, trong dữ liệu test mẫu `Recall at K` có chuỗi `"tốp ca"` thay cho `"top K"` để ép đọc tiếng Việt. | Giọng nữ Mỹ `af_heart` hội tụ cả **Grade `A`** (mượt/tự nhiên nhất) lẫn **`10/11` (`90.9%`, `CER 0.7%`)** ASR cao nhất toàn bảng — không có điểm đánh đổi nào. | **Chốt cấu hình mặc định**: **`af_heart` (`Kokoro-82M`) + `Mai Anh` (`VieNeu-TTS-v3-Turbo`)**. Nếu bổ sung tùy chọn giọng nam sau này, ghi rõ đánh đổi (`am_adam` = độ rõ phụ âm cuối `10/11` vs `am_michael` = âm sắc tự nhiên `C+`). Trên schema production, tách rạch ròi **`meaning_vi`** (hiển thị UI sạch, ví dụ `"top K"`) và **`meaning_vi_tts`** (chứa `<en>K</en>` cho `VieNeu`, không dùng chữ phiên âm bồi `"tốp ca"`). |

*(Ghi chú nhỏ đã xác minh: trong `current_system_and_vocab_design.md` §1.2, `vietnamese-tts-research` và `02-structural-patterns` ghi tròn `799,700 ms` và `351,100 ms`; giá trị chính xác trong `public/audio/audio-manifest.json` là `799,663 ms` (`13.33m`) và `351,150 ms` (`5.85m`) — không ảnh hưởng tới quyết định thiết kế.)*

---

## 3. Tổng Hợp Kết Quả Đã Xác Minh & Đánh Đổi (Verified Findings & Trade-offs)

### 3.1 Lựa chọn Engine `en-US` (Context → Decision → Trade-offs)

| Hạng | Engine / Giọng | Điểm ma trận (7 tiêu chí) | Whisper ASR (11 từ khó) | WER / CER | CPU RTF (`i7-9750H`) | Peak VRAM | Sample Rate | License & Trạng thái | Quyết định |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| **🥇 1** | **`Kokoro-82M` (`kokoro-onnx==0.6.1`) — `af_heart`** | **9.05 / 10** | **`10/11` (`90.9%`)** @ `0.95x–1.00x` | **`5.0%` / `0.7%`** | `0.579` *(~1.73× RT)* | **`0.0 MiB`** | `24,000 Hz` | **Apache-2.0 + MIT** (Active `2026-12-15`) | **Adopt làm Primary Engine** |
| **🥈 2** | **`Piper TTS` (`piper-tts==1.9.2`) — `en_US-lessac-high`** | **8.30 / 10** | `9/11` (`81.8%`) @ `0.90x` | `10.0%` / `4.8%` | **`0.1745`** *(~5.73× RT)* | **`0.0 MiB`** | `22,050 Hz` | **GPL-3.0-or-later** (`piper1-gpl`); `ryan-high` dính CC BY-NC-SA 4.0 | **Giữ làm Fallback / A/B Reference** *(không thêm vào `pyproject.toml` mặc định)* |
| **🥉 3** | **`KittenTTS 2 Mini` (`kittenml==0.9.9`)** | **8.18 / 10** | — | — | CPU ONNX | `0.0 MiB` | `24,000 Hz` | **Apache-2.0**, nhưng không phân tách giọng `en-US` thuần & kéo PyTorch nếu không `--no-deps` | **Watchlist** |
| **4** | **`Edge-TTS` (`edge-tts==7.4.2`) — `AvaNeural`** | **7.98 / 10** | `9/11` (`81.8%`) @ `0.90x–1.00x` | `10.0%` / `3.4%` | `0.5907` *(mạng)* | `0.0 MiB` | `24,000 Hz` MP3 | **LGPL-3.0** + Cloud unofficial (`Sec-MS-GEC` `403`, không custom SSML, không offline) | **Chỉ làm Gold Reference** |
| **5** | **`Supertonic` (`supertonic-3`)** | **7.30 / 10** | — | — | — | — | `44,100 Hz` | **Archived (`2026-09-09`)**, weights **OpenRAIL-M**, thiếu G2P/IPA override | **Loại** |
| **6–8** | **`Chatterbox`, `StyleTTS 2`, `MeloTTS`** | `5.88–6.58 / 10` | — | — | — | — | `24–44.1 kHz` | `Chatterbox` **retired 08/2026** & xung đột cứng `numpy<2.0`/`torch==2.6.0`; `StyleTTS2`/`MeloTTS` ngừng từ 2024 | **Loại** |
| **Baseline** | **`VieNeu-TTS-v3-Turbo` (`<en>`) — `Mai Anh` / `Thiện Minh`** | — | `1/11` (`9.1%`) / `3/11` (`27.3%`) | `115.0%` / `85.0%` | `0.210` (CUDA) | `858.0 MiB` | `48,000 Hz` | Đang chạy thân bài tiếng Việt | **Cấm dùng cho phụ lục `en-US`** |

- **Trade-offs đã cân nhắc**:
  1. **Chất lượng & Bản quyền vs Tốc độ CPU**: `Piper (en_US-lessac-high)` nhanh hơn Kokoro `~3.3×` (`RTF 0.1745` vs `0.579`), nhưng thua về độ rõ ASR trên thuật ngữ khó (`81.8%` vs `90.9%`), prosody VITS `22.05 kHz` đơn điệu hơn, và `piper1-gpl` mang license **GPL-3.0-or-later**. Với `18` thuật ngữ/bài (~`45s` EN), `Kokoro` CPU `fp32` chỉ tốn `~26s/bài` và **`0.0 MiB` VRAM**, hoàn toàn chấp nhận được cho pipeline pre-bake offline và sạch license (**Apache-2.0 + MIT**), lại đã cài sẵn `kokoro-onnx==0.6.1` và cache sẵn model tại `.cache/audio_pipeline/kokoro/`.
  2. **Độ trễ khi giảm tốc độ quá mức**: Giảm tốc độ `Kokoro af_heart` xuống `0.90x–0.92x` làm mờ âm đầu vô thanh/ma sát (như `Facade`), trong khi **`1.00x → 400ms → 0.95x → 1,050ms`** vừa tạo được hiệu ứng phân tách nhịp cho shadowing vừa giữ nguyên `90.9%` exact match ASR (`CER 0.7%`).
  3. **Khắc phục lỗi `tiny utterance` & chuyển giọng**: Dùng dấu câu kết thúc nhẹ / đệm silence `0.65s` cho clip `< 1.0s` + `alimiter` + `loudnorm` `-16.0 LUFS` + `soxr` `24k→48k` + `fade_edges(5ms)` giải quyết triệt để hiện tượng cắt âm cuối và chênh lệch độ to giữa `en-US` và `VieNeu` (`ΔRMS` TB chỉ còn `0.83 dB`).

### 3.2 Bảo toàn 100% thân bài & Kiến trúc Phụ lục Từ vựng (`vocab_glossary`)

- **Bất biến thân bài**: Không chỉnh sửa các tệp `.md` nguồn, không chèn thêm block vào thân bài, giữ nguyên `block_id` (`fnv1a_hex6`), giữ nguyên `PROMPT_VERSION = "v2.0"` để **tái sử dụng toàn bộ cache thân bài** trong `.cache/audio_pipeline/llm/`.
- **Chiến lược trích xuất (`vocab_extractor.py`)**:
  - Lấy đầu vào từ `parse_markdown_file()` → loại bỏ `is_toc`, mục `References / Tài liệu tham khảo / Acknowledgements / Appendix`, và strip nhiễu MathML/LaTeX (`start_POSTSUPERSCRIPT`, `caligraphic_L`, ...).
  - Đóng gói digest `<= 14,000` ký tự (ưu tiên `title`, `h2/h3`, `callout`, header `table`, lấy mẫu đều `body`) gọi 1 lần JSON tới proxy `http://127.0.0.1:8045/v1` để trích **`10–25` thuật ngữ/bài** (`<1k` từ: `10–15`; `1k–3k` từ: `15–20`; `>3k` từ: `20–25`).
  - Chuẩn hóa `@K` → `at K` (`Recall@K` → `"Recall at K"`, `NDCG@K` → `"N D C G at K"`), tách ký tự viết tắt đọc từng chữ (`MRR` → `"M R R"`, `AUROC` → `"A U R O C"`), khử trùng lặp số ít/số nhiều & gộp cặp viết tắt–tên đầy đủ.
  - Cache tách biệt tại `.cache/audio_pipeline/vocab/` theo khóa `sha256(VOCAB_PROMPT_VERSION | content_hash | language_mix | model_or_fallback)`, áp dụng chính sách chống nhiễm bẩn cache của `preprocessor.py` (không ghi kết quả `ast_fallback` vào slot cache LLM khi proxy lỗi/offline).
  - Fallback xác định 3 tầng khi `--no-llm` hoặc offline: (1) trích định nghĩa tiếng Việt ngay trong block/bảng cạnh thuật ngữ, (2) tra `shared/tts-glossary.json`, (3) câu chỉ dẫn theo mục `H2` cho bài 100% tiếng Anh.

---

## 4. Đặc Tả Kiến Trúc & Thông Số Chốt Sẵn Sàng Cho `/wf_brainstorm_openspec` / `/wf_openspec`

### 4.1 Bảng thông số kỹ thuật khóa cứng (Locked Parameters)

| Tham số / Thành phần | Giá trị chốt | Căn cứ xác minh |
|---|---|---|
| **Primary `en-US` Engine** | `kokoro-onnx==0.6.1` (`CPUExecutionProvider`, `fp32`, `0.0 MiB` VRAM) | Đã cài sẵn `.venv`, `RTF = 0.579` trên i7-9750H, không tranh VRAM `VieNeu` |
| **Model & Voices** | `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}` · Giọng **`af_heart`** (Grade A) + **`Mai Anh`** (`VieNeu-TTS-v3-Turbo`, CUDA `48 kHz`) | `af_heart` đạt `10/11` ASR (`WER 5.0%`, `CER 0.7%`), tự nhiên nhất |
| **Resample & Loudness** | `soxr.resample(wav, 24_000, 48_000, quality="VHQ")` (hoặc `"HQ"`) + với clip `< 1.0s` đệm tạm `0.65s` im lặng → `alimiter=limit=0.84:attack=3:release=40:level=disabled` → `loudnorm=I=-16.0:TP=-1.5:LRA=11` → cắt đệm → `fade_edges(5 ms)` | `ΔRMS` TB `0.83 dB` (max `1.35 dB`), `10/11` ASR bảo toàn, `max_boundary_jump = 0.0` |
| **Shadowing Cadence** | **Cue mở đầu**: Anh Khôi giới thiệu (`750 ms` sau cue) · **Mỗi thuật ngữ (1 `TimestampCue`)**: `EN Pass 1 (1.00x)` → `400 ms` → `EN Pass 2 (0.95x)` → `1,050 ms` *(shadowing gap)* → `VieNeu Mai Anh (meaning_vi_tts)` → `850 ms` *(inter-term)* | Chốt theo ASR peak ở `0.95x` (`10/11`) và tránh tụt chất lượng ở `0.90x–0.92x` |
| **IPA Override** | Bảng `english_ipa_overrides` trong `shared/tts-glossary.json` → gọi `kokoro.create(ipa, ..., is_phonemes=True)` sau khi lọc theo `kokoro.tokenizer.vocab` | Xác minh trên `Jaccard` (`"dʒəkˈɑːɹd"`), khắc phục hạn chế `kokoro-onnx` không hỗ trợ `[word](/ipa/)` |
| **Schema & Version** | Giữ **`schemaVersion = "2.1"`** (mở rộng tương thích ngược `range-streamer.ts` L34), nâng **`PIPELINE_VERSION = "v2.2"`** (`cli.py` L29, `models.py` L170) | Tái sử dụng cache thân bài `v2.0`, `--resume` tự nhận diện nâng cấp bài `v2.1` |
| **Quy tắc đặt Part (`<= 30m`)** | Gắn cuối `parts[-1]` nếu `(parts[-1].estimated_minutes * 1.20) + ((6 + 13 * N) / 60.0) <= 28.5`; ngược lại tạo **Part cuối chuyên biệt** (`hasIntroDialogue=false`, `hasVocabGlossary=true`) | Giải quyết triệt để bài dài như `papers/06_cluster_aware_anomaly.md` (Part 6 đã `26.96m` AST → tách Part 7) |
| **UI & Alignment** | Sửa `TTSPlayer.vue` L200 tách `type === 'intro_dialogue'` khỏi `blockId === null`; bỏ qua `MmsForcedAligner` cho `vocab_glossary` và ghi trực tiếp sub-phase ms (`enPass1EndMs`, `enPass2StartMs`, `enPass2EndMs`, `viStartMs`) vào `TimestampCue.vocab` | `0 ms` chi phí GPU alignment thêm, phím `→`/`←` nhảy trọn chu kỳ 1 thuật ngữ, caption cập nhật real-time |

### 4.2 Danh sách tệp cần triển khai theo thứ tự (Implementation Roadmap)

1. **`shared/tts-glossary.json`**: Bổ sung mục `english_ipa_overrides` (khởi đầu với các ngoại lệ đã đo như `"Jaccard": "dʒəkˈɑːɹd"`) và mở rộng nghĩa tiếng Việt ngắn cho từ điển kỹ thuật fallback.
2. **`scripts/audio_pipeline/audio_pipeline/models.py`**: Mở rộng `CueType` (`"vocab_glossary"`), `SpeakerRole` (`"en_coach"`), thêm `VocabEntry`, `VocabCueMeta`, `TimestampCue.vocab`, `AudioPartMeta.has_vocab_glossary`, `ArticleManifestEntry.vocab_term_count`, giữ `schemaVersion = "2.1"` và nâng default `preprocessing_version = "v2.2"`.
3. **`scripts/audio_pipeline/audio_pipeline/vocab_extractor.py`** *(mới)*: Triển khai section-aware clean digest, LLM JSON extraction (`10–25` từ), chuẩn hóa `at K` / acronyms, cache `.cache/audio_pipeline/vocab/` tách biệt LLM vs offline fallback, và 3-tier deterministic fallback.
4. **`scripts/audio_pipeline/audio_pipeline/tts_engine.py`** (hoặc `en_tts_engine.py` mới): Bọc `Kokoro-ONNX` chạy CPU (`CPUExecutionProvider`), hỗ trợ `is_phonemes=True` khi có IPA override, và resample `24_000 Hz → 48_000 Hz` bằng `soxr.resample`.
5. **`scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`**: Nâng cấp `normalize_utterance_two_pass()` với đệm `0.65s` cho clip `< 1.0s` + `alimiter` trước `loudnorm` + `fade_edges(5 ms)`; thêm `stitch_vocab_item()` và rule khoảng nghỉ `vocab_glossary` trong `pause_ms_between()`.
6. **`scripts/audio_pipeline/audio_pipeline/cli.py`**: Nâng `PIPELINE_VERSION = "v2.2"`, kiểm tra ngưỡng `<= 30m` để gắn vào `parts[-1]` hoặc tách Part chuyên biệt, chạy tổng hợp `en_coach` (CPU) tuần tự an toàn với `VieNeuSynthesizer`, bỏ qua `MmsForcedAligner` cho `vocab_glossary` và điền mốc `VocabCueMeta` trực tiếp.
7. **`.vitepress/tts/types.ts` & `.vitepress/theme/components/TTSPlayer.vue`**: Cập nhật interface `CueType`, `SpeakerRole`, `VocabCueMeta`, `hasVocabGlossary`; sửa điều kiện L200 (`activeCue.value?.type === 'intro_dialogue'`); thêm pill `📚 Vocab Shadowing`, Vocab Spotlight Caption theo pha thời gian thực (`EN Pass 1/2` → `Nghe & Nhại lại` → `Giải thích`), và nhãn part `· 📚 Từ vựng` trong `<select>`.
8. **`scripts/audio_pipeline/tests/test_pipeline.py` & kiểm thử tích hợp / Playwright UI**:
   - Unit tests: chuẩn hóa `Recall@K` → `Recall at K`, khử trùng lặp, cache isolation khi circuit breaker mở, rule tách Part `<= 30m` trên `papers/06_cluster_aware_anomaly.md`, resample `24k→48k`, `alimiter + loudnorm` clip `< 1.0s`, IPA `is_phonemes=True`, tương thích ngược manifest `v2.1/v2.2`.
   - Kiểm thử E2E trên trình duyệt (Playwright): phát pre-baked bài đơn phần (`guides/rag_kag_evaluation_guide`) và bài nhiều phần tách Part cuối, xác nhận DOM thân bài không đổi, `progressLabel` không hiển thị nhầm `"Giới thiệu Podcast"` ở cuối bài, caption pha shadowing đổi khớp timestamp và không có lỗi console/4xx/5xx.

---

> **Trạng thái bàn giao**: Gói nghiên cứu đã hoàn tất kiểm định độc lập và sẵn sàng cho bước tiếp theo (`/wf_brainstorm_openspec` hoặc `/wf_openspec` cho feature `tts-english-vocab-appendix`). Người dùng có thể nghe kiểm chứng trực tiếp các mẫu đối chứng tại `scratch/vocab_research/compare_en_vocab.html` (`sample_A`–`sample_D`).
