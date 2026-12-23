---
type: brainstorm_notes
change: tts-rich-content-narration
date: "2026-12-23"
selected_direction: "Approach 1 (v2.3-Deep+Smooth): Adaptive 3-Tier Lossless Narration + Chain-of-Table/TAP4LLM Pre-Aggregation (<=9,000c) + Post-ID 7-Col GFM Repair + S1+ Cohesive Anchoring & Mid-Sentence Guard + In-Memory BS.1770 LUFS & Exact-Seek Worklet"
pre_flow: "Command (Offline Batch Pipeline v2.3 -> Static/Range Opus Stream v2.1)"
pre_feature_type: "EXTEND (EXTEND-SPLIT across scripts/audio_pipeline/ + .vitepress/)"
status: complete
---

# Brainstorm Notes: `tts-rich-content-narration` (`v2.3-Deep+Smooth`)

> Tài liệu ghi nhận quá trình **`/wf_brainstorm_openspec`** (Mode 1 + Mode 3: kết hợp `pre_openspec.md` và bộ nghiên cứu `openspec/research/tts-rich-content-narration/`) sử dụng **Swarm Research & Trade-Off Debate** (`voice-smooth-oss`, `deep-content-oss`, `corpus-gap-auditor`, `tradeoff-debater`) kiểm chứng trực tiếp trên `vieneu==3.8.7`, `sea_g2p==0.11.0`, `81` bài tài liệu (`61,461` dòng), `.vitepress/dist/` HTML, và trình phát `.vitepress/tts/streaming/*` + `TTSPlayer.vue`.

---

## 1. Date & Context

- **Ngày hoàn thành**: `2026-12-23`
- **Bối cảnh khởi phát**: Sau khi chốt `pre_openspec.md` (94/100), người dùng yêu cầu nghiên cứu sâu Google / GitHub Open Source và tranh luận trade-off qua `/swarm` để giải quyết triệt để **hai lỗ hổng trải nghiệm cốt lõi**:
  1. **Mất dữ liệu & mô tả nông trên bảng/biểu đồ/sơ đồ quan trọng**: Bản nháp `v2.3` cũ áp trần cứng `<= 140` từ cho mọi bảng/biểu đồ/sơ đồ, cắt bảng `> 5` dòng thành `Top 5 extrema`, giới hạn `MAX_IR_CHARS = 3,500`, gộp `> 4` subgraphs, giới hạn cây quyết định `<= 2` tầng và cấm L4 — làm mất **`1,210 / 2,710` (`44.6%`)** dòng dữ liệu trên `300` bảng `> 5` dòng (tới **`85.7%`** ở `papers/02_twibot22_benchmark.md`), cắt cụt `38+` block `> 3,500` ký tự, và bộc lộ lỗi AST **`MarkdownIt("gfm-like")` cắt mất 50% (`45/90` ô số liệu)** ở `papers/06_cluster_aware_anomaly.md:254-277`.
  2. **Đứt gãy giọng đọc, `<en>` giật cục & glitch tua trình duyệt**: Probe trực tiếp trên `vieneu==3.8.7` (`v3turbo.py`, `phonemize_text.py`, `core_utils.py`) và `sea_g2p==0.11.0` phát hiện `VieNeu.infer()` tự chèn `0.30s` digital zeros ngay giữa câu khi tách `,`, bỏ qua `crossfade_p`/`trim_and_fade()`, làm phẳng dấu `?`/`!`/`:` với cụm `< 5` từ; `SPELLED_ACRONYMS` tách rời `~40` acronym mà `sea_g2p` vốn đọc mượt khi viết liền (`API`, `LLM`, `SQL`, `HTTP`, `GPU`...); đổi giọng Nam/Nữ cứng nhắc gây `69.7%` flip (`31` lượt luân phiên liên tiếp ở `design-patterns/05-pattern-combinations.md`) và cắt ngang `13/32` (`40.6%`) bảng HTML chèn **giữa câu**; còn phía trình duyệt có snap bucket `12.0s`, thiếu RFC 7845 `80 ms` Opus pre-roll, click khi clear `ringNode`, linear interpolation 2 điểm, và `SoundTouchNode` rò `50–125 ms` buffer cũ khi seek vì thiếu port message `clear`.

---

## 2. Questions Asked & User-Approved Decisions (`A1..A4`)

- **Q1 — Kiến trúc tổng thể cho độ sâu nội dung & độ mượt giọng đọc?**  
  → **A1 (Đã chọn — Recommended)**: **Approach 1 (`v2.3-Deep+Smooth`)** — Thuyết minh sâu thích nghi **3 tầng (`ComplexityScorer` 0..100)** (`Tier 1: 25–90w`, `Tier 2: 130–240w`, `Tier 3: 250–450w` mở rộng tối đa `550w` qua `2–4` sub-cues trên các bảng/giao thức dày không có prose) kết hợp `Chain-of-Table`/`TAP4LLM` pre-aggregation không mất dữ liệu + cờ CLI tùy chọn `--rich-depth exhaustive` (`500–900w`) cho bài lẻ khi muốn học từng dòng.
- **Q2 — Chiến lược phân vai giọng cho bài dài?**  
  → **A2 (Đã chọn — Recommended)**: **`S1+` Cohesive Anchoring + Mid-Sentence Table Guard** — **`Mai Anh`** (`female_narrator`) giữ mạch liền suốt thân bài, `H3`/`H4`, công thức `$$`, hình ảnh, khối rich `Tier 1/2` và **tất cả các bảng chèn giữa câu** (kèm pause `550 ms` + dấu neo ngữ cảnh `"Tạm dừng giữa câu để điểm qua Bảng..."` → `"Quay lại mạch câu trước..."`); **`Anh Khôi`** (`male_host`) chỉ giữ `intro_dialogue`, `H1`/`H2`, `callout_warning`/`danger`, lời mở đầu `vocab_glossary`, và các **bài phân tích sâu `Tier 3` (`>= 250w`) đứng độc lập sau câu đã kết thúc dấu `[.!?…]`**.
- **Q3 — Xử lý `19` bài đã pre-bake sẵn trong `public/audio/`?**  
  → **A3 (Đã chọn — Recommended)**: Nâng cấp `worklet-player.ts` tương thích ngược cả file `12.0s` cũ lẫn `4.0s` mới (tất cả `19` bài cũ đều tự hưởng ngay RFC 7845 `80 ms` pre-roll, trim PCM chính xác tới `targetMs`, `15 ms` `GainNode` de-click, bypass `SoundTouch` tại `1.0x`, re-init `SoundTouchNode` khi seek ở tốc độ `!= 1.0x`, và cubic Hermite); chỉ **rebuild ngay `guides/tts-research/vietnamese-tts-research`** (khắc phục lỗi parity `github-alerts`+list) và nâng cấp `18` bài còn lại dần khi chạy `--all` / `--article`.
- **Q4 — Mở rộng trần `MAX_IR_CHARS` lên `<= 9,000` ký tự?**  
  → **A4 (Đã chọn — Recommended)**: Chấp nhận mở rộng trần IR theo tầng lên **`<= 9,000` ký tự** (kết hợp buộc `batch_size = 1` khi `len(ir_json) > 5,500` để giữ timeout `<= 45s`). Khảo sát toàn kho `81` bài chứng minh chỉ `37` block vượt `3,500c` và `0` block vượt `9,000c` (`+58,630` raw chars ≈ `+~16,751` input tokens toàn kho `--all`, chỉ `+3.6%`, cache vĩnh viễn tại `.cache/audio_pipeline/rich/`).

---

## 3. Approaches Considered

### Approach 1: Balanced Adaptive Deep + Section-Cohesive Smooth (`v2.3-Deep+Smooth`) — *ĐƯỢC CHỌN*
- **Pros**:
  - Giữ đủ `100%` nhóm phương pháp (`F/T/FT/FG/G/FTG`), top-2 từng dataset, các cột mất dữ liệu (`/` vs `-` OOM), delta ablation (`-0.2721`, `-40.4%`), kiến trúc `5–6+` subgraphs, cây quyết định `3` tầng, `5` tầng giao thức SDP `190L`, code lõi và bối cảnh ảnh `40–90w` qua `Tier 1/2/3` (`250–450w`, `2–4` sub-cues @ `110–150w`).
  - Sửa triệt để lỗi AST `MarkdownIt` + VitePress DOM cắt `50%` cột ở `papers/06:254-277` (`b-0102-76ec19`, `b-0104-fa43ab`) **sau** khi gắn `data-tts-block`, giữ `81/81` parity.
  - Giảm `65–75%` lần chuyển giọng đột ngột (`S1+` + Mid-Sentence Guard); sửa cắt giữa câu `0.30s` của `VieNeu` bằng `<= 190c` + GPU `infer_batch` + khớp LUFS BS.1770 trong RAM (`scipy.signal.sosfilt`, `6.97 ms`/chunk, `0` subprocess thêm) + `15 ms` raised-cosine fades + `-62 dBFS` room-tone + `ffmpeg loudnorm (LRA=6.5)` đúng 1 lần/cue; unspace runtime `>= 3`-char Class-A acronyms giữ nguyên `100%` `2,603` cache `v2.0`; seek `4.0s` + RFC 7845 `80 ms` pre-roll + `SoundTouch` bypass/re-init + Part `k+1` preload.
  - **Không tăng part** trên `papers/02` (`5` parts, max `27.30m`), `papers/04` (`5`, `25.95m`), `papers/06` (`7+1`, `27.98m`); chỉ `+1` part trên `papers/07` (`8->9`, `27.83m`); `3` parts trên `guides/orm_comparison_analysis.md`.
- **Cons**: Độ phức tạp triển khai trung bình (~`6.0–7.0` dev-days), cần cập nhật cả Python DSP (`scipy` K-weighting, runtime Class-A unspacing, `PreAggregatedIR`) và browser `worklet-player.ts` / `ring-buffer-processor.js` / `tts-block-ids.ts`.

### Approach 2: Exhaustive Deep-Study + Dual-Host Podcast (`v2.3-Exhaustive-Podcast`)
- **Pros**: Mức liệt kê chi tiết cao nhất (`500–900w`, `3–6` sub-cues mặc định), kèm cầu nối đối thoại 2 host `S2` (`500 ms` turn gap + `25–40 ms` overlap-add crossfade).
- **Cons**: Đọc tuần tự bảng `35×11` (`315` số) tốn `12–15` phút/bảng và gây quá tải Cowan $4 \pm 1$; đẩy `guides/orm` lên `4` parts (`+41.98m`), `papers/07` lên `10+` parts; chuyển giọng `S2` tăng tải nhận thức (Lim et al., 2021) + `+5–8%` thời lượng + `~1.8x–2.5x` output tokens LLM.

### Approach 3: Lightweight Polished Baseline (`v2.3-Lite`)
- **Pros**: Ít thay đổi nhất (~`3.5–4.5` dev-days), chi phí LLM thấp nhất.
- **Cons**: Giữ nguyên `<= 140w` / `Top 5 extrema` / `<= 4` subgraphs / `MAX_IR_CHARS = 3,500` → vẫn **bỏ sót `44.6%` dòng** của `300` bảng `> 5` dòng (tới `85.7%` ở `papers/02`), mất dữ liệu ở `38+` block lớn, mất chiều sâu biểu đồ & kiến trúc `6` subgraphs.

---

## 4. Selected Direction & Architecture Enhancements Over `pre_openspec.md`

```text
  Markdown (.md, 81 files)
      │
      ├─► [Pre-ID AST] Giữ nguyên hash_source cho 81/81 parity (kể cả b-0102-76ec19)
      ├─► [Post-ID Repair]
      │     ├── Python TableIR: đọc raw tok.map nếu body_pipe_cols > header_pipe_cols (cứu 45/90 ô papers/06)
      │     └── VitePress hook sau tts_block_ids: inject colspan/rowspan & cột 5..7 vào <table> DOM
      │
      ├─► [ComplexityScorer (0..100)] + [Chain-of-Table / TAP4LLM PreAggregatedIR <=9,000c]
      │     ├── Tier 1 (25–90w, 1 cue)      ──► Hub / <=4-row Lookup / <5L CLI
      │     ├── Tier 2 (130–240w, 1–2 cues) ──► Bảng vừa, biểu đồ/sơ đồ/code trung bình, ảnh figure
      │     └── Tier 3 (250–450w/550w, 2–4 sub-cues; hoặc --rich-depth exhaustive 500–900w)
      │           ├── 100% nhóm hàng, per-column top-2, '-', '/', delta ablation, 5–6+ subgraphs, 3-hop trees
      │           ├── Sentence-distilled surrounding_context (<=350–450c có số/%/Table/Figure) -> Grounded L4
      │           └── RichVerificationGate: đối chiếu raw_cells ∪ verified_derived_numbers ∪ grounded_context_numbers
      │
      ├─► [S1+ Cohesive Anchoring & Mid-Sentence Table Guard]
      │     ├── Strip glued `Table N:` từ raw_text_for_tts (giữ hash_source) trước check `[.!?…]`
      │     ├── Bảng giữa câu (13/32 HTML) & Tier 1/2/$$/H3-H4/image ──► Mai Anh giữ mạch + pause 550ms
      │     └── Intro, H1/H2, Warning/Danger, Vocab Intro & Tier 3 (>=250w) độc lập ──► Anh Khôi (750ms)
      │
      ├─► [Smooth Offline DSP Synthesis (0.0 MiB extra VRAM)]
      │     ├── VieNeuSynthesizer: runtime unspacing >=3-char Class-A (API, LLM, SQL...) giữ nguyên 2,603 cache v2.0
      │     ├── Tách <=190c clause -> GPU infer_batch -> trim(25ms) -> scipy BS.1770 LUFS (6.97ms)
      │     ├── Fade raised-cosine 15ms + pause ladder 150/380/580/750-800ms nền -62 dBFS room-tone
      │     └── ffmpeg loudnorm (I=-16.0:TP=-1.5:LRA=6.5) 1 lần/subCue -> Ogg Opus seek bucket 4.0s
      │
      └─► [Browser Exact-Seek & Clickless Worklet (tương thích ngược cả 12s cũ & 4s mới)]
            ├── RFC 7845 >=80ms (3,840 samples) pre-roll + trim PCM đúng targetMs
            ├── Master GainNode 15ms setTargetAtTime de-click (pause/seek/underrun)
            ├── 4-point cubic Hermite + bypass SoundTouch tại 1.0x + re-init SoundTouch khi seek speed!=1.0
            └── Preload Part k+1 ở 85% thời lượng, giữ nguyên AudioContext
```

### Danh sách cải tiến trọng yếu cần đưa vào pha `/wf_openspec` (hoặc cập nhật `pre_openspec.md` nếu được duyệt)

1. **Sửa lỗi cắt cột AST ở `papers/06_cluster_aware_anomaly.md:254-277` (`b-0102-76ec19`, `b-0104-fa43ab`)**: Đọc raw `tok.map` trong Python `TableIR` và render lại `<th colspan="2">` + cột 5–7 trong VitePress **sau** `tts_block_ids` mà không làm đổi `data-tts-block`.
2. **Thay trần phẳng `<= 140w` / `Top 5` / `MAX_IR_CHARS = 3,500` bằng 3-Tier Adaptive Depth (`25–90w` / `130–240w` / `250–450w` lên `550w`) + `PreAggregatedIR <= 9,000c` (`batch_size=1` > `5,500c`) + `--rich-depth exhaustive`**: Bảo toàn 100% nhóm phương pháp, top-2 từng cột, điểm gãy OOM (`-`), delta ablation, `5–6+` subgraphs, `3`-hop trees, `190L` SDP, `40–90w` paper figures, lặp emoji `✅✅✅` (`"hỗ trợ tối đa"`) và nửa sao `⭐⭐⭐½` (`"3,5 trên 5 sao"`).
3. **Bật Context-Grounded L4 & Provenance Allowlist**: Chưng cất câu giàu số liệu (`<= 350–450c`) từ đoạn liền kề để tránh đọc trùng prose và bổ sung bối cảnh L4 có căn cứ; `RichVerificationGate` kiểm chứng trên `raw_cells ∪ verified_derived_numbers ∪ grounded_context_numbers`.
4. **Áp dụng `S1+` Cohesive Anchoring + Mid-Sentence Table Guard**: Gỡ đuôi `Table N:` dính vào `prev_block.raw_text_for_tts` trước khi kiểm tra dấu kết câu, tránh đổi giọng giữa chừng trên `13/32` bảng HTML giữa câu và loại bỏ `69.7%` nhiễu lật giọng.
5. **Tối ưu mượt âm thanh `VieNeu` + `sea_g2p` + Worklet DSP**: Chặn cắt câu `0.30s` của `VieNeu` bằng `<= 190c` + `scipy.signal.sosfilt` BS.1770 LUFS (`6.97 ms`, `0` subprocess thêm) + once-per-cue `LRA=6.5` + `-62 dBFS` room-tone + `15 ms` cosine fades; runtime `>= 3`-char Class-A unspacing giữ nguyên `2,603` cache `v2.0`; browser seek `4.0s` + RFC 7845 `80 ms` pre-roll + `15 ms` `GainNode` de-click + cubic Hermite + `SoundTouchNode` `1.0x` bypass & seek re-init + Part `k+1` preload (tương thích ngược `19` bài `12.0s` cũ, chỉ rebuild ngay `vietnamese-tts-research`).

---

## 5. Pre-classifications (Confirmed)

- **Feature type**: `EXTEND` *(chiến lược `EXTEND-SPLIT` qua Python `scripts/audio_pipeline/` + TypeScript/Vue `.vitepress/`, giữ `schemaVersion = "2.1"` & nâng `PIPELINE_VERSION = "v2.3"`)*
- **Flow type**: `Command`
- **Affected modules**:
  - `scripts/audio_pipeline/audio_pipeline/{cli.py,markdown_ast.py,preprocessor.py,sanitizer.py,tts_engine.py,audio_stitcher.py,opus_packager.py,models.py}` + 4 module mới (`rich_classifier.py`, `ir_extractors.py`, `math_verbalizer.py`, `rich_narrator.py`) + `tests/{test_pipeline.py,test_integration_live.py}`
  - `.vitepress/{config.mts,plugins/tts-block-ids.ts,tts/types.ts,tts/preprocessing/text-extractor.ts,tts/streaming/worklet-player.ts,tts/streaming/ring-buffer-processor.js,tts/streaming/opus-worker.ts,theme/components/TTSPlayer.vue,theme/custom.css}`

---

## 6. GitNexus & OSS/Codebase Findings

- **GitNexus**: Không lập chỉ mục `research_docs` (chỉ index các repo khác); toàn bộ kiểm tra ký hiệu/luồng thực hiện bằng probe Python/Node và grep trực tiếp (`GREP_FALLBACK`).
- **Google / GitHub OSS & SOTA Sources Verified**: `google-research/chain-of-table`, `google-research-datasets/ToTTo`, `microsoft/TableProvider`, `microsoft/chart-reader`, `umwelt-data/olli`, `mitvis/vistext`, `athersharif/voxlens`, `cmudig/data-navigator`, `wenhuchen/LogicNLG`, `pranonrahman/ChartSumm`, `docling-project/docling`, `lfnovo/open-notebook`, `OpenBMB/RepoAgent`, `DeepSoftwareAnalytics/CAST`, `pnnbao97/VieNeu-TTS`, `pnnbao97/sea-g2p`, `DrewThomasson/ebook2audiobook`, `SWivid/F5-TTS`, `FunAudioLLM/CosyVoice`, `cutterbl/SoundTouchJS`, `eshaz/wasm-audio-decoders`, `EBU Tech 3341/3342`, `RFC 7845`, `Lim et al. (2021)`.
- **Codebase Probes Verified**:
  - `vieneu==3.8.7` (`v3turbo.py:678-728`, `core_utils.py:80-85, 424-475`, `phonemize_text.py:389-467`)
  - `sea_g2p==0.11.0` Class-A (`API`, `TTS`, `LLM`, `SQL`, `HTTP`, `GPU`...) vs Class-B (`DOM`, `CLI`, `UI`, `UX`, `AST`, `AI`, `ONNX`, `VRAM`...)
  - `@soundtouchjs/audio-worklet` (`soundtouch-processor.js:1809-1820` không có message `clear`)
  - `papers/06_cluster_aware_anomaly.md:254-277` (`b-0102-76ec19`, `b-0104-fa43ab` mất 50% cột ở cả Python lẫn VitePress `.vitepress/dist/` HTML).

---

## 7. Open Questions for Design Phase (`/wf_openspec`)

- `[RESOLVED]` Định nghĩa chiến lược độ sâu thích nghi (`Approach 1`: 3-Tier `25–90w` / `130–240w` / `250–450w` + `--rich-depth exhaustive`) thay vì giới hạn phẳng `<= 140w`.
- `[RESOLVED]` Chiến lược phân vai `S1+` Cohesive Anchoring + Mid-Sentence Table Guard (`A2`).
- `[RESOLVED]` Trần `MAX_IR_CHARS = 9,000` + `batch_size = 1` > `5,500` (`A4`) và nâng cấp player tương thích ngược `12.0s` cũ / `4.0s` mới, rebuild ngay `vietnamese-tts-research` (`A3`).
- `[OPEN]` Chi tiết phân ngưỡng cụ thể cho công thức chấm điểm `ComplexityScorer` (`0..100`: trọng số `rows × cols`, `span_depth`, `ablation`, `subgraphs`, `nodes`, `code_loc`) và bộ golden test fixtures `P1..P7` sẽ được đặc tả chính thức trong `design.md` và `specs/` ở pha `/wf_openspec`.
- `[OPEN]` Chọn ngưỡng cụ thể cho `RichVerificationGate` trên lời thoại dài `Tier 3` (`250–550w`) khi nối nhiều sub-cues (như tách biên câu ngoài `<en>` `<= 200c`, đối chiếu allowlist `raw_cells ∪ verified_derived_numbers ∪ grounded_context_numbers`).

## 8. Open Questions for URD Analysis (`pre_openspec.md` Sync Offer)

- Có 5 điểm nâng cấp từ buổi brainstorm này so với `pre_openspec.md` hiện tại (`FR-002`, `FR-005`, `FR-007`, `FR-009`, `FR-010`, `FR-011` và mục `NFR-004`):
  1. Bổ sung sửa GFM `body_cols > header_cols` hậu-`tts_block_ids` (`papers/06`) và hỗ trợ `✅✅✅` / `⭐⭐⭐½`;
  2. Thay ngưỡng `<= 140w` / `Top 5 extrema` / `MAX_IR_CHARS = 3,500` bằng 3-Tier Adaptive Depth (`25–90w` / `130–240w` / `250–450w`) + `PreAggregatedIR <= 9,000c` + Context-Grounded L4 + `5–6+` subgraphs / `3`-hop trees;
  3. Cập nhật phân vai `S1+` + Mid-Sentence Table Guard;
  4. Bổ sung chuẩn DSP `<= 190c` + `scipy` BS.1770 LUFS + `LRA=6.5` + `-62 dBFS` room-tone + runtime Class-A unspacing;
  5. Bổ sung `4.0s` seek buckets + RFC 7845 `80 ms` pre-roll + `15 ms` `GainNode` de-click + cubic Hermite + `SoundTouch` `1.0x` bypass / seek re-init + Part `k+1` preload.
- Theo nguyên tắc `/wf_brainstorm_openspec` (**do NOT auto-capture**), các thay đổi này đã ghi nhận đầy đủ tại `brainstorm_notes.md` và **đang chờ xác nhận của người dùng** trước khi cập nhật vào `pre_openspec.md` hoặc đưa thẳng vào `/wf_openspec tts-rich-content-narration`.
