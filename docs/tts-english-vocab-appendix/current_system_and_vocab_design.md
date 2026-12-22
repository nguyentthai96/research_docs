---
type: analysis_and_design
feature: tts-english-vocab-appendix
date: "2026-12-22"
status: ready_for_review
---

# Phân Tích Hệ Thống Hiện Tại & Thiết Kế Kiến Trúc `vocab_glossary` (English Vocabulary Appendix)

> **Mục tiêu cốt lõi**: Ngừng can thiệp làm gián đoạn hoặc biến dạng luồng đọc thân bài; giữ nguyên 100% nội dung và cấu trúc DOM/AST của bài viết (`intro_dialogue` → `toc` → `heading`/`body`/`callout`/`table`), đồng thời bổ sung **Phụ lục Từ vựng Kỹ thuật (`vocab_glossary`)** ở cuối bài — phát âm thuật ngữ tiếng Anh bằng giọng **100% Mỹ bản địa (`en-US`)** phục vụ luyện nghe & shadowing, ngay sau đó **VieNeu-TTS** đọc phần giải thích ngắn gọn bằng tiếng Việt bám sát ngữ cảnh bài viết.

---

## 1. Kiến Trúc Hệ Thống Hiện Tại (As-Is) & Điểm Nghẽn Cần Xử Lý

### 1.1 Chuỗi xử lý Offline Python & Streaming Player (`Schema v2.1`)

| Thành phần | File tương ứng | Trách nhiệm hiện tại | Tác động khi thêm `vocab_glossary` |
|---|---|---|---|
| **Data Contracts** | `scripts/audio_pipeline/audio_pipeline/models.py` | `CueType` (`intro_dialogue`, `heading`, `callout`, `toc`, `body`), `SpeakerRole` (`male_host`, `female_narrator`), `TimestampCue`, `AudioPartMeta`, `ArticleManifestEntry` (`preprocessing_version="v2.1"`). | Cần mở rộng `CueType` thêm `"vocab_glossary"`, `SpeakerRole` thêm `"en_coach"`, thêm metadata `vocab` cho `TimestampCue` và cờ `has_vocab_glossary` cho `AudioPartMeta`. |
| **AST & Chia Part** | `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` | Parse Markdown qua `markdown-it-py` (`gfm-like`), bỏ qua `fence`/`code_block`/`html_block`, tính `block_id = b-{idx:04d}-{fnv1a_hex6}` đồng bộ 1:1 với `.vitepress/plugins/tts-block-ids.ts`. Chia part tại ranh giới H2/H3 với `WORDS_PER_MINUTE = 155.0`, `MAX_PART_MINUTES = 28.0`. | **Không** sửa tập block hoặc thuật toán hash `block_id`; cần quy tắc gắn `vocab_glossary` vào part cuối hoặc tách part riêng nếu vượt ngưỡng `<= 30m`. |
| **LLM Preprocessor & Fallback** | `scripts/audio_pipeline/audio_pipeline/preprocessor.py`, `nlp_fallback.py`, `sanitizer.py` | Chuẩn hóa thân bài sang `<en>...</en>` cho VieNeu (`PROMPT_VERSION = "v2.0"`, cache ở `.cache/audio_pipeline/llm/`), có circuit breaker cho proxy `OPENAI_BASE_URL`. | Giữ nguyên `PROMPT_VERSION = "v2.0"` để không mất cache thân bài. Tuy nhiên phát hiện `nlp_fallback.py` (`ENGLISH_WORD_PATTERN`) tách vỡ `Recall@K`/`NDCG@K` và LLM thân bài biến `@K` thành `"tại <en>K</en>"` — phải chuẩn hóa riêng cho `vocab_glossary`. |
| **Intro Generator** | `scripts/audio_pipeline/audio_pipeline/intro_generator.py` | Sinh `intro_dialogue` 4 lượt (`intro_v3`, cache theo `content_hash`). | Mẫu hình tốt để tái sử dụng cho `vocab_extractor.py` (cache theo `content_hash`, tách biệt LLM cache với offline fallback để tránh nhiễm bẩn cache). |
| **Audio Synthesis** | `scripts/audio_pipeline/audio_pipeline/tts_engine.py` | `VieNeuSynthesizer` (`mode="v3turbo"`, `48_000 Hz` mono, giải phóng CUDA qua `free_cuda()` trước Stage B). `kokoro-onnx==0.6.1` đã có sẵn trong `.venv` cùng model tại `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}` (`24_000 Hz`, 20 giọng `en-US`: `11 af_*`, `9 am_*`). | Bổ sung bộ tổng hợp `en-US` chạy tuần tự/CPU (tránh tranh chấp 4GB VRAM GTX 1650 với VieNeu & MMS_FA) và **bắt buộc resample lên `48_000 Hz`** trước khi ghép. |
| **Audio Stitcher** | `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py` | `SAMPLE_RATE = 48_000`, trim khoảng lặng, `normalize_utterance_two_pass()` (`-16.0 LUFS`), `pause_ms_between()`, ghép WAV PCM 16-bit. | Lưu ý lỗi tiềm ẩn tại L41: clip `< 0.55s` bỏ qua `loudnorm` và chỉ peak-limit `-3.0 dBFS`, dễ lệch âm lượng giữa từ tiếng Anh ngắn (như `"Facade"`, `"Cache"`) và câu giải thích VieNeu (`-16 LUFS`). |
| **Forced Aligner & Opus** | `scripts/audio_pipeline/audio_pipeline/aligner.py`, `opus_packager.py`, `cli.py` | `MmsForcedAligner` căn chỉnh word-level (bỏ qua `intro_dialogue`), đóng gói Ogg Opus `24 kbps`, sinh `.seek.json`, `.timestamps.json`, `audio-manifest.json`. | Có thể ghi trực tiếp mốc sub-phase (`en` vs `vi`) từ `audio_stitcher.py` thay vì chạy `MMS_FA` lên đoạn tiếng Anh lặp tốc độ `0.92x`. Tăng `PIPELINE_VERSION = "v2.2"` để `--resume` tự nâng cấp các bài cũ. |
| **Frontend Types & Player** | `.vitepress/tts/types.ts`, `.vitepress/tts/streaming/range-streamer.ts`, `.vitepress/theme/components/TTSPlayer.vue` | `range-streamer.ts` kiểm tra cứng `schemaVersion === '2.1'`. `TTSPlayer.vue` stream theo byte range, đồng bộ highlight `[data-tts-block]`, hiển thị `progressLabel` và badge. | Phải giữ `schemaVersion = "2.1"` (mở rộng tương thích ngược). Sửa gấp `TTSPlayer.vue` L200 (`activeCue.value?.blockId === null`) để không gắn nhãn nhầm `vocab_glossary` thành `"Giới thiệu Podcast"`, và bổ sung UI caption/badge từ vựng hiện tại. |

### 1.2 Khảo Sát 4 Bài Viết Mẫu & Dữ Liệu Toàn Kho

Qua chạy phân tích AST trên toàn kho **81 bài Markdown** (`76` bài `vi-en`, `5` bài `en` thuần trong `papers/`, `0` bài `vi` thuần — tổng `105` parts ở trạng thái hiện tại, `19` bài đã pre-bake trong `public/audio/audio-manifest.json`):

| Bài mẫu | Hash & Quy mô AST | Thời lượng thực tế / Dự kiến | Ngôn ngữ | Đặc thù trích xuất từ vựng & rủi ro phát hiện |
|---|---|---|---|---|
| `guides/rag_kag_evaluation_guide.md` | `sha256:ca22a1e8c65c7760`<br>`106` blocks · `1,048` từ | `1` part: AST `6.76m`<br>Opus thực tế: `8.07m` (`483,970 ms`, `110` cues) | `vi-en` | Nhiều thuật ngữ ghép & ký hiệu `@K`: `Recall@K`, `Precision@K`, `NDCG@K` (`Normalized Discounted Cumulative Gain`), `MRR` (`Mean Reciprocal Rank`), `Faithfulness (Groundedness)`, `Context Precision/Recall`, `ground truth`, `Retrieved`, `hallucination`, `Golden Dataset`, `LLM-as-a-Judge`. Cache LLM cũ đổi `@K` thành `"tại <en>K</en>"`; `nlp_fallback` bỏ sót `Recall@K` (`Recall@K / <en>Precision</en>@K`). |
| `guides/tts-research/vietnamese-tts-research.md` | `sha256:d2af3593168313ba`<br>`166` blocks · `1,765` từ (`13` mục, `17` dòng TOC) | `1` part: AST `11.39m`<br>Opus thực tế: `13.33m` (`799,700 ms`) | `vi-en` | Bối cảnh lịch sử tại Mục 2.5.2 & Mục 10 dùng bảng phiên âm bồi (`thru-pút`, `đa-ta-bây-s`). Chứa thuật ngữ TTS/hệ thống: `Code-switching`, `Phonetic approximation`, `Non-Standard Words (NSW)`, `G2P (Grapheme-to-Phoneme)`, `Voice Cloning`, `MOS`, `RTF`, `WebAssembly (WASM)`, `ONNX Runtime`, `OPFS`, `SSML`, `Rate Limiting`, `Exponential backoff`. Cần lọc bỏ từ nhiễu mục lục & bảng giá. |
| `design-patterns/02-structural-patterns.md` | `sha256:7075e7f4ad672b58`<br>`100` blocks · `729` từ | `1` part: AST `4.70m`<br>Opus thực tế: `5.85m` (`351,100 ms`) | `vi-en` | Nhiều block code Java & Mermaid (bị AST bỏ qua đúng như mong muốn). Thuật ngữ cốt lõi nằm ở heading, bảng `Ý nghĩa` và bullet: `Adapter (Wrapper)`, `Adaptee`, `Delegate`, `Bridge`, `Abstraction`, `Implementation`, `Class explosion`, `Composite`, `Decorator`, `Stacking`, `Facade`, `Subsystem`, `Coupling`, `Flyweight`, `Intrinsic state`, `Extrinsic state`, `Proxy`, `Surrogate`, `Lazy initialization`. Không được lấy tên biến/class ví dụ như `VlcPlayer`, `TreeType`, `SlackDecorator`. |
| `papers/06_cluster_aware_anomaly.md` | `sha256:8117207a415308e9`<br>`260` blocks · `20,846` từ | **6 parts**: `[26.3, 26.21, 13.76, 23.72, 17.54, 26.96]` phút AST | `en` | **2 điểm tới hạn**: (1) Part 6 (`part-05`) đã dài `26.96m` AST (`~31–32m` thực tế nếu tính hệ số `~1.18x`), **không thể nhét thêm `vocab_glossary`** mà phải tách thành **Part 7 riêng**. (2) Là bài báo arXiv convert từ HTML nên chứa rất nhiều nhiễu MathML/LaTeX nhân bản (`𝑨 a superscript...`, `start_POSTSUPERSCRIPT`) và 90+ dòng `References` cuối bài — bộ trích xuất phải lọc sạch vùng `References`/`Acknowledgements`/`Appendix` và ký hiệu toán trước khi trích các thuật ngữ cốt lõi (`Graph Anomaly Detection`, `View heterogeneity`, `One-class homophily`, `Node affinity`, `Pseudo-label`, `Soft membership assignment`, `Contrastive loss`, `Graph spectral clustering`, `Normalized graph Laplacian`, `GCN`, `AUROC`, `AUPRC`, `Ablation study`). |

> [!IMPORTANT]
> **Nguyên tắc giữ nguyên thân bài ("Stop altering body reading")**:
> - Tuyệt đối **không** chỉnh sửa nội dung các file `.md` gốc (không chèn thêm heading `## Vocabulary` vào Markdown, vì sẽ làm thay đổi `contentHash` và phá vỡ cache `v2.0` của toàn kho).
> - Giữ nguyên luồng đọc thân bài (`intro_dialogue` → `toc` → `heading`/`body`/`callout`/`table`) bằng VieNeu-TTS như hiện nay; **không** chèn giải thích từ vựng hay ngắt quãng giữa các đoạn thân bài. Toàn bộ hoạt động luyện nghe phát âm chuẩn `en-US` và giải thích ngữ cảnh tiếng Việt được gom vào cuối bài dưới dạng `vocab_glossary`.

---

## 2. Thiết Kế Mở Rộng Schema & Phân Bố `Part` (`<= 30` Phút)

### 2.1 Mở rộng Type Contract (Giữ `schemaVersion: "2.1"`, nâng `PIPELINE_VERSION = "v2.2"`)

**Lý do giữ `schemaVersion = "2.1"`**: `.vitepress/tts/streaming/range-streamer.ts` (L34) và `scripts/audio_pipeline/tests/test_integration_live.py` (L129) kiểm tra chặt `schemaVersion === '2.1'`. Việc mở rộng thêm giá trị enum mới và các trường optional (giống cách `tts-toc-pacing-and-outline-intro` đã làm) bảo toàn tương thích ngược 100%, trong khi nâng `PIPELINE_VERSION = "v2.2"` trong `cli.py` (L29) & `models.py` (L170) giúp `--resume` tự động phát hiện các bài `v2.1` cũ để tái đóng gói bổ sung `vocab_glossary` mà **tái sử dụng lại toàn bộ cache block thân bài `v2.0`**.

#### Python (`scripts/audio_pipeline/audio_pipeline/models.py`)
```python
SpeakerRole = Literal["male_host", "female_narrator", "en_coach"]
CueType = Literal["intro_dialogue", "heading", "callout", "toc", "body", "vocab_glossary"]

@dataclass
class VocabEntry:
    """Single extracted English technical term and article-grounded Vietnamese explanation."""
    term: str                  # Display form, e.g. "Recall@K" or "Faithfulness"
    spoken_en: str             # Normalized US-English TTS form, e.g. "Recall at K"
    meaning_vi: str            # Concise article-grounded Vietnamese definition
    meaning_vi_tts: str        # Sanitized VieNeu text for explanation reading
    category: str = "concept"  # metric | concept | architecture | pattern | acronym
    source_hint: str = ""      # Heading/context anchor inside article (debug/audit)

@dataclass
class VocabCueMeta:
    """Sub-cue timing & display metadata attached to a vocab_glossary TimestampCue."""
    term: str
    spoken_en: str
    meaning_vi: str
    index: int                 # 1-based index (e.g. 1..18)
    total: int                 # Total terms in this article's glossary
    en_pass1_end_ms: int       # Absolute ms where 1.0x EN reference ends
    en_pass2_start_ms: int     # Absolute ms where 0.92x EN shadowing repeat starts
    en_pass2_end_ms: int       # Absolute ms where 0.92x EN repeat ends
    vi_start_ms: int           # Absolute ms where VieNeu Vietnamese explanation starts
```
- `TimestampCue`: thêm `vocab: Optional[VocabCueMeta] = None`, chỉ serialize key `"vocab"` vào `.timestamps.json` khi `self.vocab is not None` (`omit if None` giống `"words"` tại L102).
- `UtteranceSpec`: ngoài `raw_text`, `tts_text`, bổ sung trường optional `vocab_entry: Optional[VocabEntry] = None` để `cli.py` chuyển cho stage tổng hợp song ngữ (`en-US` + `VieNeu`) và `audio_stitcher.py` ghi nhận chính xác các mốc `en_pass1_end_ms`, `en_pass2_start_ms`, `en_pass2_end_ms`, `vi_start_ms`.
- `AudioPartMeta` & `ArticleManifestEntry`:
  - `AudioPartMeta`: thêm `has_vocab_glossary: bool = False` → JSON `"hasVocabGlossary": bool` (mặc định `False` ở các part thân bài, `True` ở part chứa phụ lục từ vựng).
  - `ArticleManifestEntry`: thêm `vocab_term_count: int = 0` → JSON `"vocabTermCount": int` (tùy chọn).

#### TypeScript (`.vitepress/tts/types.ts`)
```ts
export type CueType = 'intro_dialogue' | 'heading' | 'callout' | 'toc' | 'body' | 'vocab_glossary';
export type SpeakerRole = 'male_host' | 'female_narrator' | 'en_coach';

export interface VocabCueMeta {
  term: string;
  spokenEn: string;
  meaningVi: string;
  index: number;
  total: number;
  enPass1EndMs: number;
  enPass2StartMs: number;
  enPass2EndMs: number;
  viStartMs: number;
}

export interface TimestampCue {
  cueId: string;
  blockId: string | null;
  type: CueType;
  speaker: SpeakerRole;
  voiceName: string;
  startMs: number;
  endMs: number;
  textPreview: string;
  words?: AlignedWord[];
  vocab?: VocabCueMeta;
}

export interface AudioPartEntry {
  // ...các field hiện tại giữ nguyên...
  hasIntroDialogue: boolean;
  hasVocabGlossary?: boolean; // optional để tương thích manifest v2.1 chưa rebuild
  // ...
}
```

### 2.2 Quy Tắc Phân Bổ `Part` Cho Bài Nhiều Phần (`<= 30` Phút)

Dữ liệu đo thực tế trên `public/audio/audio-manifest.json` cho thấy thời lượng Opus thực tế thường cao hơn ước tính AST (`WORDS_PER_MINUTE = 155.0`) khoảng **1.17x – 1.24x** do khoảng nghỉ chuyển vai, heading và mở rộng từ viết tắt/công thức:
- `guides/rag_kag_evaluation_guide.md`: `6.76m` AST → `8.07m` thực tế (`1.19x`)
- `guides/tts-research/vietnamese-tts-research.md`: `11.39m` AST → `13.33m` thực tế (`1.17x`)
- `design-patterns/02-structural-patterns.md`: `4.70m` AST → `5.85m` thực tế (`1.24x`)

Một phụ lục `vocab_glossary` gồm `10–25` từ (với nhịp shadowing `~11–13s/từ` + `~6s` lời mở đầu) tốn khoảng **2.0 – 5.5 phút** audio thực tế. Dựa trên phân bố 9 bài nhiều phần từ `--dry-run-plan`:

| Nhóm bài | Ví dụ cụ thể trong kho | `last_part` AST (phút) | Cách đặt `vocab_glossary` |
|---|---|---|---|
| **Đơn phần (Single-part)** | 72/81 bài (`rag_kag_evaluation_guide.md`, `vietnamese-tts-research.md`, `02-structural-patterns.md`) | `4.70m – 11.39m` (dự kiến `< 20m`) | Nối trực tiếp vào cuối `part-00` (`hasIntroDialogue=true`, `hasVocabGlossary=true`). |
| **Đa phần — Phần cuối còn dư dung lượng** | `papers/05` (`2.85m`), `papers/08` (`4.55m`), `papers/07` (`6.74m`), `papers/04` (`10.77m`), `guides/message-queue` (`13.41m`), `guides/senior-tech-lead` (`14.03m`), `papers/03` (`20.38m`), `papers/02` (`20.52m`) | `<= 21.0m` | Gắn vào cuối `parts[-1]` nếu thỏa điều kiện an toàn: `(parts[-1].estimated_minutes * 1.20) + est_vocab_minutes <= 28.5` (với `est_vocab_minutes = (6 + 13 * len(vocab_items)) / 60.0`). |
| **Đa phần — Phần cuối sát trần 30m** | `papers/06_cluster_aware_anomaly.md` (Part 6 đã là `26.96m` AST, nhân `1.18x` ≈ `31.8m`) | `> 21.0m` (hoặc không đủ headroom `<= 28.5m`) | **Tạo thêm một `PartPlan` chuyên biệt ở cuối** (`partIndex = len(parts)`, `title = f"Phần {len(parts) + 1}: Từ Vựng Kỹ Thuật (English Glossary)"`, `h2Range: { startSlug: null, endSlug: null }`, `blocks = []`, `hasIntroDialogue = false`, `hasVocabGlossary = true`). |

**Lợi ích bổ sung**:
1. Bảo đảm mọi part trong toàn kho 81 bài giữ vững bất biến `<= 30` phút (`test_corpus_h2_split_never_exceeds_30_minutes` pass 100%).
2. Ở bài rất dài (6 phần, tổng ~2.5–3 giờ nghe), việc có mục chọn `Phần 7: 📚 Từ Vựng` trong `<select class="tts-part-select">` của `TTSPlayer.vue` cho phép người dùng mở thẳng phần luyện từ vựng mà không phải chờ hoặc tự tua cuối Part 6.
3. Khi `part-05` phát hết, `onEnded()` tại `TTSPlayer.vue` L271-277 tự động chuyển sang `part-06` (`selectedPartIndex = 6`) liền mạch.

### 2.3 Xử Lý `TTSPlayer.vue` L200 (`blockId === null`) & Giao Diện Caption/Badge

#### Lỗi tiềm ẩn tại `.vitepress/theme/components/TTSPlayer.vue`
Hiện tại ở dòng 199–202:
```ts
if (activeCue.value?.type === 'intro_dialogue' || activeCue.value?.blockId === null) {
  return '🎙️ Giới thiệu Podcast (2 giọng · Anh Khôi & Mai Anh)';
}
```
Vì cả `intro_dialogue` lẫn `vocab_glossary` đều không gắn với thẻ DOM bài viết (`blockId: null`), điều kiện `|| activeCue.value?.blockId === null` sẽ **nhận nhầm toàn bộ phần từ vựng cuối bài thành `"Giới thiệu Podcast"`**!

Ngoài ra, cần kiểm tra 4 điểm khác trong `TTSPlayer.vue`:
1. **`progressLabel` (L200)**: Tách nhánh tường minh theo `activeCue.value?.type` **trước** mọi kiểm tra `blockId`:
   - `type === 'intro_dialogue'` → `'🎙️ Giới thiệu Podcast (2 giọng · Anh Khôi & Mai Anh)'`
   - `type === 'vocab_glossary'` → nếu có `activeCue.value.vocab`: hiển thị `🗣️ Từ vựng (${v.index}/${v.total}): ${v.term} (${clock})` (nếu là cue mở đầu phụ lục chưa có `vocab`, hiển thị `'📚 Phụ lục Từ vựng Kỹ thuật (${clock})'`).
   - Loại bỏ `|| activeCue.value?.blockId === null` khỏi nhánh intro (chỉ dùng `blockId === null` khi không có `type` hợp lệ hoặc fallback an toàn).
2. **Badge Row (`.tts-badge-row`, L816–830) & Live Caption Card**:
   - Thêm pill hiển thị cạnh `engineBadge` khi `activeCue?.type === 'vocab_glossary'`:
     - Pill `📚 Vocab Shadowing` (màu `#FD9615` hoặc `#003171` đồng bộ design tokens).
     - **Caption từ vựng đang phát (Vocab Spotlight Caption)**: khi `activeCue?.vocab` tồn tại, render một dòng phụ gọn ngay dưới `.tts-status` (hoặc bên trong `.tts-info`) hiển thị:
       - **Thuật ngữ tiếng Anh nổi bật**: `{{ activeCue.vocab.term }}` (kèm dạng đọc chuẩn hóa nếu khác ký tự gốc, ví dụ `Recall@K` → `Recall at K`).
       - **Trạng thái pha theo thời gian thực** (so sánh `nowMs = audioCurrentTime * 1000` với `activeCue.vocab.viStartMs`):
         - `nowMs < viStartMs`: badge `🇺🇸 EN-US · Nghe & Nhại lại` (chấm nổi bật khi đang ở pha Pass 2 `0.92x` hoặc khoảng lặng shadowing `enPass2EndMs..viStartMs`).
         - `nowMs >= viStartMs`: badge `🇻🇳 Giải thích` kèm text ngắn gọn `{{ activeCue.vocab.meaningVi }}`.
3. **DOM Highlight (`syncPrebakedHighlight`, L292–303)**:
   - Khi audio chuyển từ block thân bài cuối cùng (`blockId: "b-0106-..."`) sang `vocab_glossary` (`blockId: null`), `nextId` đổi sang `null` → `unhighlightAll()` tự xóa class `.tts-reading` khỏi đoạn văn cuối và `if (!nextId) return;` dừng lại an toàn, không cuộn DOM.
4. **Part Selector (`tts-part-select`, L835–846) & Skip (`L560–594`)**:
   - Vì thiết kế **1 `TimestampCue` = 1 mục từ vựng trọn chu kỳ** (`[EN 1.0x -> pause -> EN 0.92x -> pause -> VI meaning]`), phím `→` (`skipForward`) và `←` (`skipBackward`) trong `TTSPlayer.vue` nhảy chính xác từ **từ vựng số `i` sang `i+1`**, không bị kẹt giữa pha tiếng Anh và pha giải thích tiếng Việt.
   - Trong dropdown chọn phần, gắn nhãn `Phần ${p.partIndex + 1}/${partCount}${p.hasVocabGlossary && !p.h2Range?.startSlug ? ' · 📚 Từ vựng' : ''}`.

---

## 3. Chiến Lược Trích Xuất Ngữ Cảnh & Khử Trùng Lặp Từ Vựng (`vocab_extractor`)

### 3.1 Quy Trình Chuẩn Bị Ngữ Liệu Đầu Vào (Section-Aware Clean Digest)

Thay vì đưa nguyên văn Markdown thô (có thể tới `20,846` từ + code block + 90 dòng References + nhiễu HTML MathML như ở `papers/06_cluster_aware_anomaly.md`), extractor lấy đầu vào từ danh sách `ArticleBlock` của `parse_markdown_file()`:
1. **Loại nhiễu cấu trúc**:
   - Bỏ qua các block `is_toc == True` (Mục Lục).
   - Bỏ qua toàn bộ block nằm dưới các heading `h2` thuộc nhóm tài liệu tham khảo/phụ lục hành chính: `^(references|tham khảo|tài liệu tham khảo|nguồn|acknowledgements?|appendix)\b` (tránh trích tên tác giả/hội nghị như `NeurIPS`, `IEEE Trans`, `Lecheng Zheng`).
   - Làm sạch chuỗi toán học HTML-to-Markdown nhân bản trong paper (ví dụ strip chuỗi kiểu `start_POSTSUPERSCRIPT`, `end_POSTSUBSCRIPT`, `caligraphic_L`, `bold_italic_[A-Za-z]`, biểu tượng trang trí qua `strip_decorative_symbols`).
2. **Đóng gói ngữ cảnh gọn (`<= 14,000` ký tự)**:
   - Luôn giữ: `title`, toàn bộ `h2`/`h3` outline headings (có trọng số ngữ nghĩa cao nhất), toàn bộ `callout` / `summary`, header của `table`, và lấy mẫu đều các đoạn `body` (đầu, giữa, cuối các mục chính) để bảo đảm dù là bài `729` từ hay paper `20,846` từ đều nằm gọn trong 1 lần gọi JSON duy nhất tới proxy `http://127.0.0.1:8045/v1`.

### 3.2 Chiến Lược Gọi LLM & Định Lượng `10–25` Thuật Ngữ Theo Độ Dài Bài

- **Số lượng mục tiêu thích nghi** (trong biên `10–25` thuật ngữ/bài):
  - Bài ngắn (`< 1,000` words, vd: `02-structural-patterns.md`): **10 – 15** thuật ngữ.
  - Bài trung bình (`1,000 – 3,000` words, vd: `rag_kag_evaluation_guide.md`, `vietnamese-tts-research.md`): **15 – 20** thuật ngữ.
  - Bài dài / Paper (`> 3,000` words, vd: `06_cluster_aware_anomaly.md`): **20 – 25** thuật ngữ (trần cứng `25`).
- **Yêu cầu System Prompt cho LLM** (`temperature = 0.2`, JSON mode chuẩn theo pattern `_invoke_chat_json` trong `preprocessor.py`):
  1. Chọn **10–25 thuật ngữ/cụm thuật ngữ tiếng Anh chuyên ngành quan trọng nhất** giúp người học hiểu bài viết và đáng luyện phát âm (ưu tiên danh từ/cụm danh từ kỹ thuật, tên pattern, metric, khái niệm kiến trúc; **loại bỏ** tên biến code, tên hàm ví dụ, tên người/tác giả, từ phổ thông quá đơn giản như `user`, `file`, `data`, `table`, `example`).
  2. **Chuẩn hóa `spoken_en` cho TTS tiếng Anh Mỹ (`en-US`)**:
     - Giữ nguyên cấu trúc thuật ngữ và chuyển ký hiệu `@K` / `@k` / `@N` thành **`at K`** (`Recall@K` → `spoken_en: "Recall at K"`, `NDCG@K` → `"N D C G at K"`).
     - Chữ viết tắt đọc từng chữ cái tách dấu cách rõ ràng khi cần tránh đọc sai thành từ vô nghĩa (`MRR` → `"M R R"`, `AUROC` → `"A U R O C"`, `GCN` → `"G C N"`, `G2P` → `"G two P"`, `CI/CD` → `"C I C D"`), giữ nguyên các acronym đọc thành từ tự nhiên (`RAG`, `KAG`, `VRAM`, `ONNX` nếu benchmark xác nhận Kokoro đọc đúng).
     - Loại bỏ gạch nối/gạch chéo gây ngắt giọng (`Multi-hop reasoning` → `"multi hop reasoning"`, `LLM-as-a-Judge` → `"L L M as a judge"`, `One-class homophily` → `"one class homophily"`).
  3. **Khử trùng lặp thông minh**:
     - Gộp số ít/số nhiều & biến thể hình thái (`chunk`/`chunks`, `hallucinate`/`hallucination`, `embedding`/`embeddings`) thành 1 dạng chuẩn duy nhất.
     - Gộp cặp viết tắt + tên đầy đủ xuất hiện cùng nhau trong bài thành **1 mục duy nhất** để không lặp ý (ví dụ: `MRR (Mean Reciprocal Rank)` thay vì tách làm 2 mục; nếu tên đầy đủ quá dài `>= 6` từ như `Area Under the Receiver Operating Characteristic Curve`, chỉ giữ `term: "AUROC"`, `spoken_en: "A U R O C"` hoặc mở rộng ngắn gọn `meaning_vi` nhắc tên đầy đủ tiếng Việt để pha shadowing không bị dài lê thê).
  4. **Định nghĩa tiếng Việt bám sát ngữ cảnh bài (`meaning_vi`)**:
     - Ngắn gọn **1 câu súc tích (~15–28 từ tiếng Việt, ~5–8 giây đọc)** giải thích nghĩa *trong đúng ngữ cảnh bài viết*, không chép định nghĩa từ điển chung chung.
     - Ưu tiên viết thuần tiếng Việt tự nhiên (chỉ dùng `<en>...</en>` nếu bắt buộc nhắc tên thành phần phụ) và đi qua `sanitize_vieneu_tts_text()` để `VieNeu-TTS` đọc trôi chảy.

#### Ví dụ đầu ra kỳ vọng trên 4 bài mẫu

| Bài viết | Ví dụ `term` (hiển thị) | `spoken_en` (đọc `en-US`) | `meaning_vi` (VieNeu đọc theo ngữ cảnh bài) |
|---|---|---|---|
| `guides/rag_kag_evaluation_guide.md` | `Recall@K` | `Recall at K` | Tỷ lệ tài liệu liên quan được hệ thống truy xuất thành công trong K kết quả đầu tiên. |
| `guides/rag_kag_evaluation_guide.md` | `Faithfulness` | `Faithfulness` | Thước đo xem mọi nhận định trong câu trả lời có bám sát ngữ cảnh truy xuất hay không. |
| `guides/tts-research/vietnamese-tts-research.md` | `Code-switching` | `Code switching` | Khả năng một mô hình đọc chuyển đổi trực tiếp giữa tiếng Việt và tiếng Anh trong cùng câu. |
| `design-patterns/02-structural-patterns.md` | `Facade` | `Facade` | Mẫu thiết kế tạo một lớp giao diện đơn giản để che giấu hệ thống con phức tạp bên dưới. |
| `papers/06_cluster_aware_anomaly.md` | `One-class homophily` | `One class homophily` | Giả định cho rằng các nút bình thường trong đồ thị luôn có độ tương đồng cao hơn với nút bất thường. |

### 3.3 Cơ Chế Cache Theo `content_hash` & Chống Nhiễm Bẩn Cache

- **Thư mục cache**: `.cache/audio_pipeline/vocab/` (tách riêng khỏi 10k+ file block trong `.cache/audio_pipeline/llm/`).
- **Khóa cache**:
  ```python
  VOCAB_PROMPT_VERSION = "vocab_v1"
  key_src = f"{VOCAB_PROMPT_VERSION}|{content_hash}|{language_mix}|{cfg.model if cfg.use_llm else 'ast_fallback'}"
  cache_path = repo_root / ".cache" / "audio_pipeline" / "vocab" / f"{hashlib.sha256(key_src.encode('utf-8')).hexdigest()}.json"
  ```
- **Schema file JSON cache**:
  ```json
  {
    "promptVersion": "vocab_v1",
    "contentHash": "sha256:ca22a1e8c65c7760",
    "languageMix": "vi-en",
    "generatedBy": "llm",
    "model": "gemini-4-hydrogen-xhigh",
    "terms": [
      {
        "term": "Recall@K",
        "spoken_en": "Recall at K",
        "meaning_vi": "Tỷ lệ tài liệu liên quan tìm được trong K kết quả đầu tiên.",
        "meaning_vi_tts": "Tỷ lệ tài liệu liên quan tìm được trong <en>K</en> kết quả đầu tiên.",
        "category": "metric",
        "source_hint": "3.1 Metrics Đánh Giá Retrieval"
      }
    ]
  }
  ```
- **Chính sách Cache Safety** (kế thừa `preprocessor.py` L157–163 & L318–319):
  - Khi `use_llm=True`, nếu proxy `http://127.0.0.1:8045/v1` offline (`APIConnectionError`) hoặc lỗi auth (`AuthenticationError` / `PermissionDeniedError`), mạch circuit breaker ngắt và chuyển sang `ast_fallback`, **KHÔNG** ghi kết quả fallback vào slot cache của LLM để lần chạy online kế tiếp tự nâng cấp chất lượng LLM.
  - Chỉ đọc trúng cache khi `not use_llm` hoặc `cached["generatedBy"] == "llm"`.

### 3.4 Thuật Toán Deterministic AST/Glossary Fallback Khi Offline

Khi `--no-llm` được bật hoặc proxy `127.0.0.1:8045` không khả dụng, hệ thống chạy bộ trích xuất xác định (`fallback_extract_vocab()`):
1. **Trích ứng viên từ `ArticleBlock` (đã loại TOC/References/LaTeX)**:
   - Bắt cụm danh từ/thuật ngữ tiếng Anh (`[A-Za-z][A-Za-z0-9@/_-]*(?:\s+[A-Za-z0-9@/_-]+){0,3}`), bắt cặp viết tắt-giải nghĩa `\b([A-Z][A-Z0-9@]{1,10})\s*\(([^)]{3,65})\)`, và đối chiếu `shared/tts-glossary.json` (`tech_dictionary`, `vieneu_overrides`, `english_pronunciation`).
   - Loại bỏ toàn bộ từ thuộc `VI_UNACCENTED_WORDS` (`nlp_fallback.py`), danh sách stopword học thuật/tổng quát (`table`, `figure`, `section`, `result`, `method`, `paper`, `example`, `study`), và từ đơn `< 3` ký tự không viết hoa.
2. **Chấm điểm & Khử trùng lặp**:
   - Trọng số ứng viên: xuất hiện trong `heading` (`+4.0`), đi kèm giải thích ngoặc đơn/hai chấm (`+3.5`), nằm trong `shared/tts-glossary.json` (`+2.0`), tần suất xuất hiện trong `body`/`table` (`+min(freq, 5)`).
   - Chuẩn hóa khóa khử trùng lặp `dedup_key = re.sub(r"s$|es$", "", term.lower().replace("-", " "))` để gộp số ít/nhiều. Giữ lại `10–25` ứng viên điểm cao nhất.
3. **Chuẩn hóa `spoken_en`**:
   - Áp dụng quy tắc xác định: `re.sub(r"([A-Za-z0-9])@([A-Za-z0-9]+)", r"\1 at \2", term)` để chuyển `Recall@K` → `Recall at K`, `Precision@K` → `Precision at K`, `NDCG@K` → `N D C G at K` (áp dụng `SPELLED_ACRONYMS` cho từng token viết tắt).
4. **Suy diễn `meaning_vi` bám bài viết (khi offline)**:
   - **Tầng 1 (Trích ngay trong bài)**: Quét cùng `ArticleBlock` hoặc block kế tiếp chứa thuật ngữ để tìm mẫu định nghĩa tiếng Việt sẵn có:
     - Mẫu `Thuật ngữ: <giải thích tiếng Việt>` (vd. `NDCG@K (...): Tài liệu liên quan có được xếp hạng cao không?` trong `rag_kag_evaluation_guide.md`).
     - Mẫu `Đo gì:` / `Ý nghĩa:` trong bảng Markdown hoặc mô tả sau dấu `—` / `(nghĩa là ...)`.
     - Mẫu cụm tiếng Việt đứng ngay trước thuật ngữ trong ngoặc đơn: `lý luận logic trên đồ thị tri thức (Knowledge Graph)` → `"Lý luận logic trên đồ thị tri thức"`.
   - **Tầng 2 (Từ điển `shared/tts-glossary.json`)**: Tra cứu bảng giải nghĩa Việt mở rộng (hoặc `tech_dictionary` với những key mang nghĩa Việt như `TPS`, `TCO`, `P95`).
   - **Tầng 3 (Fallback tối thiểu cho bài 100% tiếng Anh như `papers/06_cluster_aware_anomaly.md`)**: Nếu không tìm được câu giải nghĩa Việt ở Tầng 1–2, sinh câu chỉ dẫn trung thực theo vị trí: `"Thuật ngữ kỹ thuật chuyên ngành được thảo luận trong phần <tên mục H2> của bài viết."`, đánh dấu `generated_by: "ast_fallback"`.

---

## 4. Cấu Trúc Audio & Nhịp Shadowing (`audio_stitcher` + Engine `en-US`)

### 4.1 Kiến Trúc Ghép Audio Song Ngữ & Khắc Phục Lệch Tần Số / Âm Lượng

1. **Độc lập Engine & Bảo toàn 4GB VRAM**:
   - **Pha tiếng Anh (`en_coach`)**: Tổng hợp bằng engine `en-US` bản địa (ví dụ `kokoro-onnx` chạy trên **CPU ONNXRuntime**, sử dụng các tệp sẵn có `.cache/audio_pipeline/kokoro/{kokoro-v1.0.onnx,voices-v1.0.bin}`, RTF rất thấp trên CPU và tiêu tốn **0 MB VRAM**). Chạy trước hoặc sau khi `VieNeuSynthesizer` đã gọi `unload()`.
   - **Pha tiếng Việt (`female_narrator` / `male_host`)**: Tổng hợp bằng `VieNeuSynthesizer` (`48_000 Hz`).
2. **Đồng bộ Sample Rate `48_000 Hz`**:
   - `kokoro-onnx` xuất waveform ở `24_000 Hz` (`kokoro_onnx.config.SAMPLE_RATE == 24000`); các engine `en-US` khác như Piper cũng thường ở `22_050 Hz`.
   - **Bắt buộc resample sang `48_000 Hz`** bằng `soxr.resample(wav, src_sr, 48_000, quality="HQ")` (thư viện `soxr==1.2.0` đã cài sẵn trong `.venv`) **trước** khi đưa vào `audio_stitcher.py`. Tuyệt đối không đưa buffer `24_000 Hz` trực tiếp vào `normalize_utterance_two_pass(wav, sr=48_000)` vì sẽ gây phát nhanh gấp đôi (cao độ bị méo).
3. **Sửa lỗi chuẩn hóa âm lượng clip ngắn (`< 0.55s`) tại `audio_stitcher.py` L41–44**:
   - Hiện tại `normalize_utterance_two_pass()` bỏ qua `ffmpeg loudnorm` với mọi clip `< 0.55s` và chỉ scale đỉnh về `-3.0 dBFS`. Với các thuật ngữ tiếng Anh đơn âm tiết/ngắn (`"Cache"`, `"Proxy"`, `"Facade"`, `"RAG"` thường chỉ `0.35s–0.50s`), việc chỉ scale peak gây chênh lệch độ to so với phần giải thích tiếng Việt đã chuẩn hóa `-16.0 LUFS`.
   - **Giải pháp**: Với clip `< 0.55s`, thực hiện **silence-padded loudnorm** (đệm tạm 600ms im lặng ở đuôi hoặc tính RMS tích hợp phần có tiếng rồi chuẩn hóa theo mục tiêu `-16.0 LUFS` kèm limiter đỉnh `-1.5 dBFS`, sau đó cắt bỏ phần đệm tạm) hoặc dùng `trim_utterance_silence(..., pad_ms=25.0)` sau khi đã cân bằng RMS/LUFS. Kết quả: giọng `en-US` và giọng `Mai Anh` mượt mà ngang âm lượng.

### 4.2 Nhịp Shadowing Đề Xuất (Shadowing Cadence)

```
[Kết thúc thân bài]
   │  (pause 1000 ms)
   ▼
[Cue 0: Appendix Intro — Anh Khôi (VieNeu 48kHz)]
   "Phụ lục từ vựng kỹ thuật. Bạn hãy nghe phát âm tiếng Anh chuẩn, nhại lại theo nhịp nghỉ, rồi nghe nghĩa tiếng Việt."
   │  (pause 750 ms)
   ▼
┌───────────────────────── 1 TimestampCue / Thuật ngữ (Cue i) ─────────────────────────┐
│ 1. EN-US Pass 1 (tốc độ 1.0x — giọng chuẩn tự nhiên, dễ bắt ngữ điệu)                  │
│    └─ pause 400 ms                                                                     │
│ 2. EN-US Pass 2 (tốc độ 0.92x — đọc chậm rõ từng âm tiết để luyện shadowing)           │
│    └─ pause 900 ms  ◄── Khoảng lặng Shadowing để người nghe tự phát âm lặp lại         │
│ 3. VieNeu Explanation (1.0x — Mai Anh đọc meaning_vi_tts bám sát ngữ cảnh bài)         │
└────────────────────────────────────────────────────────────────────────────────────────┘
   │  (pause 1000 ms giữa các thuật ngữ)
   ▼
[Cue i+1 ... kết thúc Part]
```

**Ghi chú tinh chỉnh & Tương thích với Benchmark Thực nghiệm**:
- **Tốc độ `0.92x` cho Pass 2**: Với `kokoro-onnx`, truyền trực tiếp tham số `speed=0.92` vào `Kokoro.create(text, voice, speed=0.92, lang="en-us")` giúp giữ nguyên chất lượng prosody neural thay vì phải kéo giãn thời gian bằng WSOLA hậu kỳ.
- **Tùy chọn nén thời lượng cho bài có `>= 20` từ** (nếu cần rút ngắn dung lượng): Có thể hỗ trợ cấu hình `vocab_repeats=1` (chỉ đọc 1 lần duy nhất ở `0.92x` → `850ms` shadowing pause → `VieNeu` giải thích → `950ms` inter-term pause, giảm từ `~12.5s/từ` xuống `~9.5s/từ`). Tuy nhiên mặc định khuyến nghị **2 lần đọc (`1.0x` + `0.92x`)** vì rất hiệu quả cho người học vừa nghe tốc độ tự nhiên vừa có nhịp chậm để bóc tách âm cuối (ending consonants như `/d/`, `/s/`, `/ʃ/`, `/θ/`). Các tham số cuối cùng về giọng (`af_heart`, `am_michael`, ...) và độ rõ của `0.90x`/`0.92x`/`0.95x`/`1.0x` sẽ được chốt theo số liệu ASR & MOS từ `empirical_voice_benchmark.md`.
- **Chiến lược Alignment (`aligner.py` / `cli.py`)**:
  - Hiện tại `cli.py` L221 bỏ qua `MmsForcedAligner` cho `intro_dialogue`. Với `vocab_glossary`, thay vì bắt `MMS_FA` căn chỉnh lại cả đoạn lặp tiếng Anh `0.92x` lẫn tiếng Việt, `audio_stitcher.py` đã biết **chính xác đến từng millisecond** ranh giới các pha (`en_pass1_end_ms`, `en_pass2_start_ms`, `en_pass2_end_ms`, `vi_start_ms`) trong lúc ghép buffer `48kHz`!
  - Ghi trực tiếp các mốc này vào `TimestampCue.vocab` giúp `TTSPlayer.vue` cập nhật pha `Nghe & Nhại lại` → `Giải thích` chính xác tuyệt đối 100% với **0 ms chi phí GPU alignment** thêm cho phần `en-US`.

---

## 5. Checklist Thay Đổi Theo Từng Module (Sẵn Sàng Cho Phase Thực Thi)

1. **`scripts/audio_pipeline/audio_pipeline/models.py`**: Mở rộng `CueType` (`"vocab_glossary"`), `SpeakerRole` (`"en_coach"`), thêm `VocabEntry`, `VocabCueMeta`, trường `vocab` trong `TimestampCue`, `has_vocab_glossary` trong `AudioPartMeta`, `vocab_term_count` trong `ArticleManifestEntry`.
2. **`scripts/audio_pipeline/audio_pipeline/vocab_extractor.py`** *(mới)*: Xây dựng clean section-aware digest (lọc TOC, References, nhiễu MathML), trích 10–25 thuật ngữ qua LLM (`http://127.0.0.1:8045/v1`) kèm chuẩn hóa `at K` / acronyms, cache JSON theo `content_hash` tại `.cache/audio_pipeline/vocab/`, và deterministic AST/glossary fallback khi offline.
3. **`scripts/audio_pipeline/audio_pipeline/tts_engine.py`** (hoặc `en_tts_engine.py` mới): Bọc `Kokoro-ONNX` chạy CPU (`en-US`), resample `24_000 Hz` → `48_000 Hz` qua `soxr.resample(..., quality="HQ")`, bảo đảm 0 MB VRAM conflict.
4. **`scripts/audio_pipeline/audio_pipeline/audio_stitcher.py`**: Sửa chuẩn hóa âm lượng clip ngắn `< 0.55s` về `-16.0 LUFS`, thêm hàm ghép chu kỳ shadowing `stitch_vocab_item()` ghi nhận chính xác `en_pass1_end_ms`, `en_pass2_start_ms`, `en_pass2_end_ms`, `vi_start_ms`, và bổ sung rule khoảng nghỉ cho `vocab_glossary` trong `pause_ms_between()`.
5. **`scripts/audio_pipeline/audio_pipeline/cli.py`**: Nâng `PIPELINE_VERSION = "v2.2"`, tích hợp trích xuất `vocab_glossary`, kiểm tra ngưỡng `<= 30m` để gắn vào `parts[-1]` hoặc tạo part cuối chuyên biệt (như Part 7 của `papers/06_cluster_aware_anomaly.md`), bỏ qua `MmsForcedAligner` cho `vocab_glossary` (hoặc chỉ align phần VI nếu cần word highlight), và cập nhật `audio-manifest.json`.
6. **`.vitepress/tts/types.ts` & `.vitepress/theme/components/TTSPlayer.vue`**: Cập nhật `CueType`, `SpeakerRole`, `VocabCueMeta`, sửa điều kiện L200 (`activeCue.value?.type === 'intro_dialogue'` tách khỏi `blockId === null`), thêm pill `📚 Vocab Shadowing` + live caption hiển thị từ tiếng Anh hiện tại & pha luyện đọc.
7. **`scripts/audio_pipeline/tests/test_pipeline.py`**: Bổ sung unit tests cho `vocab_extractor` (normalization `Recall@K` → `Recall at K`, deduplication, cache isolation khi circuit-breaker mở), part overflow `<= 30m` trên bài >20k từ, `soxr` `24k→48k` + LUFS clip ngắn `<0.55s`, và kiểm tra manifest v2.1/v2.2.
