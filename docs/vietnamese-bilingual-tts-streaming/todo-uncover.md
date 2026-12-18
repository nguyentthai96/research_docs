# Uncovered Operational Items & Post-Apply Runbook: vietnamese-bilingual-tts-streaming

> Không còn `TODO`/`FIXME`/`HACK` nào trong source code đã triển khai. Các mục dưới đây là vận hành batch / hạ tầng tiếp theo:

1. **Hoàn tất convert `75/81` bài còn lại bằng `--all --resume` (`GTX 1650`)**:
   - Đã hoàn tất `6/81` bài (gồm đủ 4 bài nhóm `guides/tts-research/`, `guides/rag_kag_evaluation_guide`, `solid-principles`), tất cả đều đạt `preprocessedBy: "llm"` (`54.57` phút / `9.20 MB`).
   - Để sinh nốt 75 bài còn lại mà không chạy lại 6 bài đã xong:
     ```bash
     cd scripts/audio_pipeline
     .venv/bin/python -u -m audio_pipeline.cli --all --resume --bitrate 24 --device cuda
     ```
2. **Xử lý `.env` & `.env.production` đã track sẵn từ commit cũ (Oct 2025)**:
   - Hai file `.env` và `.env.production` nằm trong git index cũ (`VITE_EDGE_TTS_PROXY`). Nên chạy `git rm --cached .env .env.production` ở lần dọn repo tiếp theo nếu muốn untrack hoàn toàn.
3. **Cân nhắc CDN Cloudflare R2 (`baseUrl`) khi đẩy lên đủ 81 bài**:
   - Hiện `6` bài chỉ chiếm `9.20 MB` nên push trực tiếp lên GitHub Pages rất nhẹ. Khi sinh đủ 81 bài (`~254–265 MB`), cân nhắc host `public/audio/` lên Cloudflare R2 (bật CORS `GET`/`HEAD` và `Expose-Headers: Content-Range, Accept-Ranges`) và set `AUDIO_CDN_BASE_URL`.
