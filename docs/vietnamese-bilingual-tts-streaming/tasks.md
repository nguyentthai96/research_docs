---
type: tasks
change: vietnamese-bilingual-tts-streaming
date: 2026-12-17
classification: EXTEND-SPLIT
total_tasks: 16
total_frs: 18
---
<!-- pipeline: wf_openspec_apply -->
<!-- context_loaded: true -->
<!-- reuse_rules_loaded: true -->
<!-- self-contained: true -->
<!-- locked_profile: { flow: "Command", factory: "N/A (Python 3.12 uv + VitePress TypeScript)", feature_type: "EXTEND-SPLIT" } -->

# Tasks: vietnamese-bilingual-tts-streaming

> **Target Repo**: `../research_docs/` (80 `.md` articles, `228,667` words ≈ `24.59h`, `101` parts `<= 30m`, VitePress `^1.6.4`)
> **Hardware Target**: Ubuntu `GTX 1650 (4GB VRAM / 3.63 GiB usable)` + `i7-9750H (No VNNI)` + MacOS M1 (CPU ONNX `fp32`)
> **Total**: 16 tasks · 4 sprints · Covers `FR-001` → `FR-018` & `NFR-001` → `NFR-009`

---

## Sprint 1 — Security, Shared Glossary `[EXTRACT]` & Pipeline Scaffold

- [x] **Task 1: Harden `../research_docs/.gitignore` & Create `.env.example`** `[MODIFY/NEW]`
  - File: `../research_docs/.gitignore` (L1–22) | Action: [MODIFY]
  - File: `../research_docs/.env.example` | Action: [NEW]
  - FR: FR-016, FR-002 — Bổ sung `.env`, `.env.*`, `!.env.example` vào `.gitignore` (hiện đang thiếu dù `.env` & `.env.production` đã có trên đĩa). Tạo `.env.example` chứa placeholder `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `AUDIO_CDN_BASE_URL`.
  - Pattern: Đặt giữ nguyên các mục hiện có (`.venv/`, `node_modules/`, `.vitepress/dist/`), không ghi bất kỳ key thật `sk-...` nào.
  - Validation: `git -C ../research_docs check-ignore -v .env` trả về `.gitignore` match; `rg "sk-" ../research_docs/.env.example` rỗng.

- [x] **Task 2: Extract Shared Technical & Bilingual Glossary JSON (`tts-glossary.json`)** `[EXTRACT]`
  - File: `../research_docs/shared/tts-glossary.json` | Action: [NEW / EXTRACT]
  - Source: `../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts` (L4–209 `TECH_DICTIONARY`) & `../research_docs/.vitepress/tts/preprocessing/bilingual-handler.ts` (L1–435)
  - File: `../research_docs/.vitepress/tts/preprocessing/tech-dictionary.ts` & `bilingual-handler.ts` | Action: [MODIFY]
  - FR: FR-002, FR-004 — Hợp nhất từ điển viết tắt và thuật ngữ song ngữ thành single source of truth JSON (`acronyms`, `english_terms`, `contextual_rules` như `120 TPS` / `CAP`, `math_units`), cập nhật 2 file TS import JSON trực tiếp mà giữ nguyên export `expandAbbreviations(text)` & `handleBilingualText(text)`.
  - Impact: 🟢 Low (`2` callers thông qua `TTSPlayer.vue:L188-189`).
  - Dependencies: Vite JSON import (`resolveJsonModule`).
  - Validation: Unit test so sánh output `expandAbbreviations()` trước/sau extract giống nhau 100%, và `npm run docs:build` pass.

- [x] **Task 3: Initialize Python 3.12 (`uv`) Pipeline Package (`scripts/audio_pipeline/pyproject.toml`)** `[NEW]`
  - File: `../research_docs/scripts/audio_pipeline/pyproject.toml` | Action: [NEW]
  - FR: FR-006, FR-004 — Khai báo project Python `>=3.12` dùng `uv` với `vieneu[cuda]>=3.8.7`, `torchaudio>=2.8.0`, `soundfile`, `scipy`, `pyyaml`, `openai`, `python-dotenv`, `pytest`. Tuyệt đối KHÔNG đưa `soe-vinorm` (ghim `onnxruntime<1.20.0`) hoặc `qwen-asr` vào dependencies chính (tránh conflict `onnxruntime>=1.20.0` và OOM `Qwen3-ForcedAligner-0.6B` ở Spike 0).
  - Pattern: Modular package `audio_pipeline/` + `tests/`, hỗ trợ CPU ONNX `fp32` (`vieneu` base) cho macOS M1 / máy không GPU.
  - Validation: `uv sync` hoặc dry-run resolve không có conflict giữa `vieneu` và `torchaudio`.

---

## Sprint 2 — Track 1: Offline Bilingual Pipeline (`audio_pipeline/`)

- [x] **Task 4: Implement Markdown AST Parser & H2 `<= 30m` Part Splitter** `[NEW]`
  - File: `../research_docs/scripts/audio_pipeline/markdown_ast.py` | Action: [NEW]
  - FR: FR-001 — Tách `.md` (loại YAML frontmatter, fenced code blocks, URL trần; giữ `H1..H3`, `[!WARNING]`/`[!IMPORTANT]`/`[!TIP]`/`[!NOTE]` callouts, paragraph, list items, tóm tắt bảng), gán `blockId` xác định (`b-<index>-<hash6>`) và cắt bài `> 30.0 phút` (`word_count / 155.0`) tại ranh giới `H2` (fallback `H3` nếu 1 mục `H2` đơn lẻ > 30m).
  - Pattern: Phân loại role cấu trúc `heading | callout_warning | callout_tip | summary | body` cho bước gán giọng Nam/Nữ.
  - Validation: Pytest quét toàn bộ 80 file `.md` trong `../research_docs/` xác nhận tạo ra `~101` parts, **100% parts <= 30 phút**, bài `papers/06_cluster_aware_anomaly.md` được tách đúng ranh giới `H2`.

- [x] **Task 5: Implement Primary OpenAI-Compatible Preprocessor & Backward NLP Fallback** `[NEW]`
  - File: `../research_docs/scripts/audio_pipeline/glossary.py`, `preprocessor.py`, `nlp_fallback.py` | Action: [NEW]
  - FR: FR-002, FR-004, FR-016 — `preprocessor.py` đọc `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` từ `.env`, nạp ứng viên từ `shared/tts-glossary.json`, gửi block tới LLM để bọc `<en>...</en>`, mở rộng toán/viết tắt (`120 TPS`, `CAP`, `O(n log n)`, `P95`) và cache kết quả theo `sha256` block trong `.cache/audio_pipeline/`. Khi thiếu key hoặc lỗi API (retry backoff jitter), `nlp_fallback.py` tự động xử lý bằng glossary + nhận diện âm tiết tiếng Việt (`is_vietnamese_syllable()`) + tùy chọn subprocess worker tách rời nếu dùng `soe-vinorm`.
  - Dependencies: `openai` SDK, `shared/tts-glossary.json`.
  - Validation: Unit test mock HTTP 500/429 & empty API key chuyển mượt sang `nlp_fallback.py`; test cache hit lần 2 trả `0` API calls.

- [x] **Task 6: Implement 2-Voice Intro Podcast Generator (`intro_dialogue`)** `[NEW]`
  - File: `../research_docs/scripts/audio_pipeline/intro_generator.py` | Action: [NEW]
  - FR: FR-003 — Sinh 3–4 lượt thoại đối thoại tự nhiên (`50–70` từ ≈ `20–30 giây`) giữa `male_host` và `female_narrator` từ tiêu đề + tóm tắt bài viết (qua Primary LLM hoặc template fallback khi offline) chỉ cho `partIndex == 0`, gắn metadata `type="intro_dialogue"` và `blockId=None`.
  - Validation: Unit test xác nhận cấu trúc lượt thoại luân phiên Nam/Nữ, độ dài token ước lượng 18–32s và `blockId is None`.

- [x] **Task 7: Implement `VieNeu-TTS-v3-Turbo` Sequential Engine & CPU ONNX `fp32` Guard** `[NEW]`
  - File: `../research_docs/scripts/audio_pipeline/tts_engine.py` | Action: [NEW]
  - FR: FR-005, FR-006 — Wrap `Vieneu(mode="v3turbo", device="cuda"|"cpu", dtype="auto", max_batch_size=8)` cho GPU (`Anh Khôi` đọc `Heading`/`Summary`/`[!WARNING]`/`[!IMPORTANT]`; `Mai Anh` đọc `Body`/`Ví dụ`/`[!TIP]`; hỗ trợ fallback giọng nếu alias thiếu) và `Vieneu(mode="v3turbo", device="cpu", backend="onnx", precision="fp32")` trên CPU (kiểm tra `/proc/cpuinfo` `avx_vnni` — cấm `int8` trên `i7-9750H`). Cung cấp context manager `free_cuda()` dọn sạch model trước Aligner.
  - Validation: Smoke test 1 câu song ngữ verify `RTF <= 0.25` trên CUDA (`peak < 1.5 GiB` reserved), `free_cuda()` trả VRAM allocated về gần `0 MiB`.

- [x] **Task 8: Implement Chunked `torchaudio MMS_FA` Bilingual Word Aligner** `[NEW]`
  - File: `../research_docs/scripts/audio_pipeline/aligner.py` | Action: [NEW]
  - FR: FR-007 — Resample waveform về `16000 Hz`, normalize token tiếng Việt sang bảng Latin không dấu (`a-z`, `'`, `đ -> d`) khớp `torchaudio.pipelines.MMS_FA.get_dict()`, chạy aligner theo từng block/chunk `<= 25s` để giữ peak VRAM `< 2.7 GiB`, và map timestamp ngược về từ gốc Việt–Anh + `blockId`.
  - Validation: Unit test trên audio mẫu từ `guides/rag_kag_evaluation_guide.md` khớp `100%` token Việt & Anh, peak VRAM `< 2.75 GiB` trên GTX 1650.

- [x] **Task 9: Implement Two-Pass `-16.0 LUFS` Stitcher, Ogg Opus Packager & `Manifest v2.1` CLI** `[NEW]` — Verified end-to-end on `guides/tts-research` (`148.7s`, `423.6 KB`) and `guides/rag_kag_evaluation_guide` (`480.1s`, `1352.4 KB`) on `GTX 1650` (`audio_stitcher.py`, `opus_packager.py`, `cli.py`).
  - File: `../research_docs/scripts/audio_pipeline/{audio_stitcher.py,opus_packager.py,cli.py}` | Action: [NEW]
  - FR: FR-008, FR-009, FR-010, FR-006, FR-015 — Chuẩn hóa mỗi utterance về `-16.0 LUFS` (`TP = -1.5 dBFS`) qua two-pass `ffmpeg loudnorm`; ghép im lặng `450ms`/`650-800ms`/`900ms`; nén `.opus` (`24 kbps` / `32 kbps` VBR); parse trang `OggS` tạo `part-NN.seek.json` (`initByteEnd` + `points[]` mỗi ~10–15s); xuất `part-NN.timestamps.json` (`blockId: null` cho `intro_dialogue`); cập nhật `public/audio/audio-manifest.json` Schema `v2.1` (`parts[]`, `baseUrl`), hỗ trợ CLI `--article`, `--all`, `--resume`, `--bitrate`, `--device`.
  - Validation: End-to-end golden run sinh trọn vẹn `guides/rag_kag_evaluation_guide.md` trên GTX 1650, verify `ffmpeg loudnorm` = `-16.0 LUFS ± 0.5`, file `.opus` mở được bằng `ffprobe`, `audio-manifest.json` hợp lệ Schema v2.1.

---

## Sprint 3 — Track 2: VitePress Plugin, Schema v2.1 Types & Wasm Opus Streaming Core

- [x] **Task 10: Build VitePress `data-tts-block` Markdown Plugin & Update `config.mts`** `[NEW/MODIFY]` — Verified `28/28` and `106/106` 1:1 parity across compiled HTML.
  - File: `../research_docs/.vitepress/plugins/tts-block-ids.ts` | Action: [NEW]
  - File: `../research_docs/.vitepress/config.mts` (L1–60) | Action: [MODIFY]
  - File: `../research_docs/package.json` | Action: [MODIFY]
  - FR: FR-011, FR-018 — Tạo Markdown-it plugin gắn `data-tts-block` khớp 1:1 hàm tạo ID của `markdown_ast.py`. Cập nhật `config.mts` cấu hình `markdown.config` và Vite Worker/WASM options (`ogg-opus-decoder`, `@soundtouchjs/audio-worklet`) tương thích SSR Node 24 (`base: '/research_docs/'`).
  - Dependencies: `ogg-opus-decoder`, `@soundtouchjs/audio-worklet`.
  - Validation: Cross-test HTML build từ `guides/rag_kag_evaluation_guide.md` khớp 100% tập `blockId` không null trong `timestamps.json` Python sinh ra.

- [x] **Task 11: Extend Schema `v2.1` Types & `TTSCache` IndexedDB Byte-Range Store** `[MODIFY]`
  - File: `../research_docs/.vitepress/tts/types.ts` (L3–67) | Action: [MODIFY]
  - File: `../research_docs/.vitepress/tts/cache/indexeddb-cache.ts` (L9–142) | Action: [MODIFY]
  - FR: FR-010, FR-012, FR-017 — Thêm interfaces `AudioManifestV21`, `ArticleAudioEntry`, `AudioPartEntry`, `SeekIndex`, `SeekPoint`, `TimestampCue` (`type: 'intro_dialogue' | 'heading' | 'callout' | 'body'`, `blockId: string | null`). Mở rộng `TTSCache` với methods `getRange()`/`putRange()` chia sẻ LRU eviction trong `maxSizeMB`.
  - Pattern: Giữ 100% backward compatibility với các interface `TTSEngine`, `TTSRequest`, `TTSResult`, `TTSConfig` hiện có.
  - Validation: TypeScript type-check (`tsc --noEmit`) pass không lỗi.

- [x] **Task 12: Implement `RangeStreamer` (HTTP `206` + `seek.json` + Prefetch Lookahead)** `[NEW]` — Verified HTTP `206 Partial Content` splitting in Playwright preview.
  - File: `../research_docs/.vitepress/tts/streaming/range-streamer.ts` | Action: [NEW]
  - FR: FR-012, FR-017 — Fetch `initByteEnd` (`bytes=0-<initByteEnd>`) + bucket đầu tiên (`~15–30s`), prefetch chunk kế tiếp trước khi buffer < `10s`, hỗ trợ seek đến `timeMs` bất kỳ qua binary search `seek.points[]` + `AbortController` hủy request thừa, và fallback graceful nếu HTTP server trả `200` toàn file thay vì `206` hoặc ném lỗi mạng (`404`/`416`).
  - Dependencies: `types.ts`, `indexeddb-cache.ts`.
  - Validation: Unit test với mock `fetch` kiểm tra đúng header `Range: bytes=...`, `AbortController` khi seek nhanh liên tiếp, và fallback `200 OK`.

- [x] **Task 13: Implement `OpusDecoderWorker` (`ogg-opus-decoder`) & `AudioWorklet` + `@soundtouchjs/audio-worklet`** `[NEW]` — Verified real Chromium Wasm Worker decode + pitch-preserving playback at `1.5x`.
  - File: `../research_docs/.vitepress/tts/streaming/opus-worker.ts` | Action: [NEW]
  - File: `../research_docs/.vitepress/tts/streaming/ring-buffer-worklet.ts` | Action: [NEW]
  - File: `../research_docs/.vitepress/tts/streaming/worklet-player.ts` | Action: [NEW]
  - FR: FR-013, FR-018 — Tạo Web Worker giải mã trang Ogg Opus bằng `ogg-opus-decoder`, đẩy Float32Array (`Transferable`) sang `AudioWorklet` RingBuffer kết hợp `@soundtouchjs/audio-worklet` thay đổi tốc độ `0.75x–2.0x` không méo pitch; bọc mọi API trình duyệt sau guard `typeof window !== 'undefined'`.
  - Validation: Kiểm tra SSR import trong Node 24 không lỗi; kiểm tra giải mã thành công buffer từ `sample_AB_full_24k.opus` trong Chromium.

---

## Sprint 4 — Player UI, End-to-End Verification & Migration

- [x] **Task 14: Upgrade `TTSPlayer.vue` (Pre-baked Streaming, `parts[]`, `intro_dialogue`, `EngineRouter` Fallback)** `[MODIFY]`
  - File: `../research_docs/.vitepress/theme/components/TTSPlayer.vue` (L1–678) | Action: [MODIFY]
  - FR: FR-014, FR-017 — Tự động dò `audio-manifest.json` khi đổi trang; ưu tiên `PrebakedStreamController` khi bài có trong manifest (hiện thanh chọn `Part 1..N` cho bài > 30m, auto-advance part, badge `"Intro Podcast (2 giọng)"` khi `blockId === null` không cuộn trang, click đoạn `[data-tts-block]` để seek đúng `timeMs`); tự động chuyển về `EngineRouter` hiện có nếu miss manifest hoặc lỗi Wasm/Range. Tuân thủ `design-theme.md` & `responsive-design.md` trên mobile/desktop.
  - Validation: Hoạt động mượt cả bài có pre-baked (`guides/rag_kag_evaluation_guide`) và bài chưa pre-baked (`fallback Edge/WebSpeech`), không lỗi responsive/overflow.

- [x] **Task 15: Verify Production VitePress SSG Build (`Node 24`) & Batch Pipeline Benchmark** `[VERIFY]` — `npm run docs:build` pass (`68.04s`, exit 0); `--dry-run-plan` pass trên 81 bài → 105 parts (`<= 27.92m`).
  - File: `../research_docs/.github/workflows/deploy.yml` (check compatibility) | Action: [VERIFY]
  - FR: FR-018, FR-015 — Chạy `npm --prefix ../research_docs run docs:build` kiểm tra build tĩnh dưới `base: '/research_docs/'` với Node 24 không lỗi SSR/Worker; kiểm tra kích thước asset `.opus` và `.vitepress/dist/` theo NFR-005.
  - Validation: `npm run docs:build` exit code `0`, `0` lỗi Vite worker bundling.

- [x] **Task 16: Real Browser Playwright E2E Verification & Final Consolidation in `../research_docs/`** `[VERIFY]` — Playwright E2E pass trên `/guides/rag_kag_evaluation_guide` (`intro_dialogue`, `206 Partial Content`, click-to-seek `b-0006` → `1:01`, speed `1.5x`, mobile `327px` player fit) và fallback `/solid-principles/`. Batch `--all` cho 79 bài còn lại ghi trong `todo-uncover.md`.
  - File: `openspec/changes/vietnamese-bilingual-tts-streaming/` → `../research_docs/` | Action: [VERIFY]
  - FR: FR-001..FR-018 — Bật VitePress preview phục vụ `../research_docs/` (kèm bài `guides/rag_kag_evaluation_guide` đã pre-bake từ Task 9 và 1 bài chưa pre-bake), chạy kiểm thử **Playwright** thực tế:
    1. Kiểm tra `console` không uncaught exception, network trả HTTP `206 Partial Content` theo `Range`.
    2. Play intro 2 giọng → xác nhận badge `intro_dialogue` (`blockId: null`), sau đó tự chuyển sang highlight `[data-tts-block]`.
    3. Test tua (`seek`), click vào đoạn văn, chuyển tốc độ `1.5x`, chuyển part (với bài > 30m hoặc mock manifest 2 parts), và kiểm tra responsive mobile/desktop + screenshot.
  - Validation: Pass tất cả test cases Playwright; chạy batch toàn bộ hoặc theo nhóm bài và xác nhận trạng thái hoàn chỉnh.
