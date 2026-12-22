---
type: brainstorm_notes
change: tts-toc-pacing-and-outline-intro
date: "2026-12-22"
target_repo: ../research_docs
selected_direction: "Approach 1 (Hướng Đề Xuất A): Baked-in 1.20x TOC Prosody + Hierarchical Gap (220/210/85ms) + Outline-Aware Adaptive intro_v3"
pre_flow: "Extend Existing Offline Python Pipeline + Schema v2.1 Compatible Player"
pre_feature_type: "EXTEND"
status: complete
---

# Brainstorm Notes: `tts-toc-pacing-and-outline-intro`

## 1. Bối cảnh & Vấn đề phát hiện trên Audio `v2.0`
- Qua nghe kiểm nghiệm thực tế bản `v2.0` trên `guides/tts-research/vietnamese-tts-research` (và khảo sát toàn kho `81` bài Markdown — trong đó có `40` bài chứa H2 Mục Lục/tương đương, nhiều bài tới `17–47` dòng mục lục):
  1. **Phần Mục Lục bị chậm và rời rạc**: Mỗi dòng mục lục hiện tại có `40–120ms` khoảng lặng đầu + `120–360ms` khoảng lặng cuối do VieNeu sinh ra, cộng thêm `450ms` khoảng nghỉ cứng trong `audio_stitcher.py`. Nghe hết 17 dòng mục lục tốn `~51.85s` và các tiểu mục con (`2.1`, `2.2`,..., `2.5`) bị ngắt quãng rời nhau.
  2. **Intro Podcast đầu bài chưa nêu tổng quan cấu trúc Mục Lục**: `intro_generator.py` (`intro_v2`) mới truyền `title` và `4` block đầu (`excerpt`) nên 2 MC chưa biết bài có bao nhiêu mục chính và các cụm trọng tâm nào.

## 2. Quyết định đã thống nhất
- **Q1 — Cách xử lý phần Mục Lục trên trang**: Chọn **Hướng A** — giữ đọc đủ từng dòng mục lục (`1-1` DOM `blockId` highlight & click-to-seek) nhưng tăng tốc lướt nhanh rõ chữ, gom các dòng con trong cụm đọc nối liền mạch hơn. Giữ nguyên **1 giọng Nữ (`Mai Anh`)** xuyên suốt danh sách mục lục để không bị ngắt `650ms` đổi vai Nam/Nữ giữa chặng.
- **Q2 — Phong cách Intro Podcast (`intro_v3`)**: Chọn **Phương án A (Thích nghi theo độ dài mục lục)** — giữ intro `~25–35s` (`4` lượt thoại):
  - Luôn nêu **chính xác tổng số mục chính** (tự động loại trừ tiêu đề `Mục Lục`).
  - Bài ít mục (`≤ 6` mục H2): điểm nhanh hầu hết tên các mục chính.
  - Bài nhiều mục (`≥ 7` mục H2): gom thành `3–4` cụm chủ đề trọng tâm thay vì đọc vẹt danh sách dài.
- **Spike 0 A/B Timing trên `vietnamese-tts-research` (17 dòng mục lục)**:
  - `1.0x` gốc: tổng `97.80s` (Intro `~17.8s`, Mục Lục `~51.85s`).
  - **Đề xuất A (`1.20x` thoải mái, trim `22ms`, gap `220/210/85ms`) — ĐƯỢC CHỌN**: tổng `91.77s` (Intro mới `29.65s`, Mục Lục `38.77s`). Nghe êm, rõ từng phụ âm Anh–Việt và cụm con nối mượt kể cả khi bật Player `1.25x`.
  - Đề xuất B (`1.25x`, `200/190/75ms`): tổng `90.19s` (Mục Lục `37.19s`).
  - Đề xuất C (`1.30x`, `180/175/65ms`): tổng `88.74s` (Mục Lục `35.74s`).

## 3. Hướng kiến trúc được chọn
- Nâng cấp trong Python offline pipeline (`markdown_ast.py` → `intro_generator.py` → `audio_stitcher.py` → `aligner.py`) trước khi chạy `MmsForcedAligner` để mọi timestamp từ/câu khớp tuyệt đối `100%` ở mọi tốc độ phát của `TTSPlayer.vue`.
- Tận dụng lại toàn bộ cache LLM `v2.0` của thân bài, chỉ cập nhật cache `intro_v3` và tăng `PIPELINE_VERSION` (`v2.1`) cho manifest resume.
