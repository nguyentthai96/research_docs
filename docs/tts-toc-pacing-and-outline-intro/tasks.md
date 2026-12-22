---
type: tasks
change: tts-toc-pacing-and-outline-intro
date: "2026-12-22"
---

# Tasks: `tts-toc-pacing-and-outline-intro`

- [x] **T1**: Cập nhật `models.py` (`CueType`, `ArticleBlock.is_toc`, `ArticleBlock.toc_depth`, `UtteranceSpec.toc_depth`) và `.vitepress/tts/types.ts` + `.vitepress/theme/components/TTSPlayer.vue`.
- [x] **T2**: Cập nhật `markdown_ast.py` nhận diện vùng `Mục Lục`, độ sâu cha/con và thêm `extract_article_outline()`.
- [x] **T3**: Nâng cấp `intro_generator.py` (`intro_v3` + `INTRO_SYSTEM_PROMPT` + `_fallback_intro_turns` thích nghi theo `sectionCount`).
- [x] **T4**: Cập nhật `audio_stitcher.py` (`trim_utterance_silence`, `tempo_scale_wav` `1.20x`, khoảng nghỉ phân cấp `220/210/85ms`) và nối `cli.py` (`PIPELINE_VERSION = "v2.1"` giữ cache `v2.0`).
- [x] **T5**: Bổ sung unit tests trong `tests/test_pipeline.py` và chạy toàn bộ `pytest` (`16 passed` kể cả live test với `127.0.0.1:8045`).
- [/] **T6**: Đã hoàn tất `6` bài thí điểm `v2.1`, kiểm thử `docs:build` (`48.73s`) + Playwright (`0 Errors, 0 Warnings`); đang tiếp tục chạy chuyển đổi toàn kho `81` bài (`--all --resume --bitrate 24 --device cuda`).
