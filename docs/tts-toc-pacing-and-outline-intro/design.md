---
type: design
change: tts-toc-pacing-and-outline-intro
date: "2026-12-22"
---

# Design: Outline Intro `intro_v3` & `1.20x` Hierarchical TOC Pacing

## 1. Nhận diện Mục Lục & Bảo toàn DOM Parity (`markdown_ast.py`)
- Không thay đổi tập block hoặc `fnv1a_hex6(hash_source)` để `blockId` luôn trùng 100% với `.vitepress/plugins/tts-block-ids.ts`.
- Dùng `RE_TOC_HEADING = re.compile(r"^(?:mục\s+lục|table\s+of\s+contents)\b", re.IGNORECASE)` sau khi bỏ emoji/ký tự dẫn đầu:
  - Khi gặp `h2` khớp `RE_TOC_HEADING`, bật `in_toc_section = True`; khi sang `h2` hoặc `h1` tiếp theo, tắt `in_toc_section = False`.
  - Theo dõi ngăn xếp list `list_stack` (`bullet_list_open`/`ordered_list_open`). Mọi `paragraph_open` nằm trong `in_toc_section` và `len(list_stack) > 0` được đánh dấu `is_toc = True`.
  - Độ sâu cụm `toc_depth`: gán `1` (mục con) nếu `len(list_stack) >= 2` hoặc văn bản dòng bắt đầu bằng số phân cấp `^\d+\.\d+(?:\.\d+)*\b`; ngược lại gán `0` (mục cha).
- `extract_article_outline(blocks)` trích danh sách tiêu đề `h2` (loại bỏ `RE_TOC_HEADING`; fallback sang `h3` nếu bài không có `h2`), trả về `(section_count, clean_titles, has_toc_section)`.

## 2. Kịch bản Podcast Intro `intro_v3` (`intro_generator.py`)
- Khóa cache chuyển sang `intro_v3|{content_hash}|{model}`.
- Prompt yêu cầu LLM (`gemini-4-hydrogen-xhigh`, fallback `gemini-4-hydrogen-low`) sinh `4` lượt thoại (`Anh Khôi` ↔ `Mai Anh`, ~70–105 từ, ~25–35s):
  - Luôn nói rõ số lượng mục chính bằng chữ tiếng Việt theo `sectionCount`.
  - `sectionCount <= 6`: nhắc ngắn tên hầu hết các mục chính.
  - `sectionCount >= 7`: gom thành `3–4` cụm trọng tâm mạch lạc.
- `_fallback_intro_turns` áp dụng đúng quy tắc `<= 6` vs `>= 7` để giữ hành vi đồng nhất khi offline.

## 3. Audio Shaping & Forced Alignment (`audio_stitcher.py`)
- Với mỗi utterance trong `stitch_part_audio()`:
  1. Chuẩn hóa `-16.0 LUFS` qua `normalize_utterance_two_pass()` để cân bằng âm lượng giữa 2 giọng và các chương.
  2. Nếu `cue_type == "toc"`:
     - Cắt khoảng lặng đầu/cuối bằng `trim_utterance_silence(pad_ms=22.0)` (ngưỡng RMS `0.008`, bảo toàn độ dài tối thiểu `120ms`).
     - Tua nhanh giữ cao độ tự nhiên qua `ffmpeg -filter:a atempo=1.20`.
  3. Nếu `cue_type == "intro_dialogue"`: cắt nhẹ khoảng lặng đuôi thừa (`pad_ms=30.0`) giúp đối thoại bắt nhịp tự nhiên.
- Hàm `pause_ms_between(prev_type, prev_speaker, next_type, next_speaker, next_toc_depth)`:
  - `heading` → `toc`: `220 ms`
  - `toc` → `toc` với `next_toc_depth == 1`: `85 ms` (nối cụm mục con liền mạch)
  - `toc` → `toc` với `next_toc_depth == 0`: `210 ms` (ngắt nhịp chuyển mục cha)
  - `toc` → `heading`: `650 ms` (dứt khoát chuyển vào Chương 1)
  - `intro_dialogue` chuyển vai: `550 ms`; nhảy từ `intro_dialogue` sang thân bài: `850 ms`.
- Vì audio đã hoàn chỉnh nhịp `1.20x` được đưa thẳng sang `MmsForcedAligner` ở Stage B, tọa độ từ và cue trong `.timestamps.json` khớp chính xác 100% thời gian phát thực tế.

## 4. Tương thích Schema & Block Cache (`cli.py`, `types.ts`, `TTSPlayer.vue`)
- Giữ `PROMPT_VERSION = "v2.0"` trong `preprocessor.py` (cache key theo `role` gốc `body`/`heading`) để không mất toàn bộ block LLM đã dịch ở `.cache/audio_pipeline/llm/`.
- Đặt `PIPELINE_VERSION = "v2.1"` ghi vào `preprocessingVersion` của `audio-manifest.json`, giúp `--resume` tự nâng cấp các bài cũ (`v2.0`) lên bản có `intro_v3` + TOC `1.20x`.
- `types.ts` bổ sung `'toc'` vào `CueType`; `TTSPlayer.vue` hiển thị nhãn `🎧 📑 Mục Lục (lướt nhanh)` khi đang ở khối mục lục.
