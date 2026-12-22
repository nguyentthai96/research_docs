---
type: proposal
change: tts-toc-pacing-and-outline-intro
date: "2026-12-22"
classification: EXTEND
---

# Proposal: Outline-Aware Podcast Intro & 1.20x Hierarchical TOC Pacing

## 1. Mục tiêu
1. **Intro Podcast có cấu trúc Mục Lục (`intro_v3`)**: Tự động truyền tổng số mục chính (`sectionCount`, không đếm tiêu đề `Mục Lục`) và danh sách tiêu đề `H2` cho LLM & bộ fallback để 2 host (`Anh Khôi` & `Mai Anh`) giới thiệu rõ số mục và tóm tắt ngắn gọn phần chính của bài viết (`≤ 6` mục điểm tên; `≥ 7` mục gom `3–4` cụm chủ đề).
2. **Đọc lướt Mục Lục mượt mà & rõ chữ (`1.20x` Smart-Speed)**: Nhận diện vùng danh sách `## Mục Lục` trong Markdown AST nhưng bảo toàn nguyên vẹn `blockId` 1-1 với `.vitepress/plugins/tts-block-ids.ts`; thực hiện cắt khoảng lặng thừa nội tại (`~22ms`), tua giữ cao độ `atempo=1.20`, và đặt khoảng nghỉ phân cấp (`220ms` sau tiêu đề Mục Lục, `210ms` giữa mục cha, `85ms` giữa mục con trong cụm).
3. **Chạy chuyển đổi toàn kho `81` bài (`105` parts)** theo chuẩn mới `v2.1` với `--resume` an toàn trên `GTX 1650`.

## 2. Files Ảnh hưởng
- `scripts/audio_pipeline/audio_pipeline/models.py`: Thêm `is_toc`, `toc_depth`, `CueType` hỗ trợ `'toc'`.
- `scripts/audio_pipeline/audio_pipeline/markdown_ast.py`: Gắn cờ vùng `Mục Lục`, phân độ sâu mục cha/con (`0`/`1`), thêm `extract_article_outline()`.
- `scripts/audio_pipeline/audio_pipeline/intro_generator.py`: Nâng cấp `intro_v3` nhận `sectionCount`, `outlineSections`, `hasTocSection` + nâng cấp `_fallback_intro_turns()`.
- `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`: Bổ sung `trim_utterance_silence()`, `tempo_scale_wav()` (`1.20x`), và `pause_ms_between()` phân cấp TOC.
- `scripts/audio_pipeline/audio_pipeline/cli.py`: Tích hợp `intro_v3`, metadata `toc`, và `PIPELINE_VERSION = "v2.1"` giữ lại block cache `v2.0`.
- `.vitepress/tts/types.ts` & `.vitepress/theme/components/TTSPlayer.vue`: Thêm `'toc'` vào `CueType` và nhãn hiển thị `📑 Mục Lục (lướt nhanh)`.
- `scripts/audio_pipeline/tests/test_pipeline.py`: Unit test AST TOC, outline count, `intro_v3` fallback và stitcher `1.20x`.
