# Corpus Scan Report: Rich & Non-Linear Markdown Elements for Bilingual TTS (`tts-rich-content-narration`)

> **Phạm vi khảo sát:** Toàn bộ **81 tệp Markdown** (`61,461` dòng, `3,176,924` bytes) trong kho `research_docs` (`guides/`, `papers/`, `design-patterns/`, `oop-principles/`, `solid-principles/`, `solar-energy/`, `index.md`, `research_skills_sota.md`), tài sản tĩnh trong `public/`, và hành vi bóc tách AST hiện tại của `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` + `.vitepress/plugins/tts-block-ids.ts`.
>
> **Phương pháp:** Quét 100% tệp bằng `MarkdownIt("gfm-like", {"linkify": False})` (khớp cấu hình pipeline) kết hợp quét dòng thô/regex và kiểm chứng trực tiếp bằng cách đọc các đoạn trích thực tế. Tuyệt đối không sửa đổi mã nguồn hay bài viết gốc.

---

## 1. Tóm Tắt Điều Hành & Hiện Trạng Pipeline

### 1.1 Quy mô kho tài liệu theo thư mục

| Thư mục / Nhóm tệp | Số tệp `.md` | Bảng GFM | Bảng HTML | Mermaid | Fenced block có nhãn (khác Mermaid) | Fenced block không nhãn |
|---|---:|---:|---:|---:|---:|---:|
| `guides/` | 32 | 319 | 0 | 91 | 340 | 276 |
| `papers/` | 18 | 93 | 32 | 2 | 102 | 203 |
| `solar-energy/` | 10 | 53 | 0 | 0 | 0 | 26 |
| `design-patterns/` | 7 | 55 | 0 | 31 | 34 | 13 |
| `solid-principles/` | 7 | 41 | 0 | 18 | 51 | 22 |
| `oop-principles/` | 5 | 29 | 0 | 15 | 47 | 13 |
| Root (`index.md`, `research_skills_sota.md`) | 2 | 22 | 0 | 3 | 0 | 0 |
| **Tổng cộng** | **81** | **612** | **32** | **160** | **574** | **553** |

*Ghi chú bổ sung về tài sản `public/`:* Ngoài bộ audio pre-baked trong `public/audio/` (`19` bài), tệp đồ họa duy nhất trong `public/` là `public/logo.svg` (`10` dòng SVG logo tia sét). Không có tệp `.png`/`.jpg` local trong các thư mục bài viết.

### 1.2 Điểm mù nghiêm trọng của Pipeline TTS hiện tại (`v2.2`)

Hiện tại, `parse_markdown_file()` trong `scripts/audio_pipeline/audio_pipeline/markdown_ast.py` sinh ra **`8,322` `ArticleBlock`** (`4,569 p`, `2,856 h1–h4`, `612 table`, `285 callout`), nhưng xử lý sai hoặc bỏ sót phần lớn nội dung phi tuyến tính:

1. **Bỏ qua im lặng 100% (`markdown_ast.py:174-176`)**: Toàn bộ **`1,287` fenced code blocks** (`160` Mermaid, `574` code/CLI/config/script có nhãn, `553` block không nhãn chứa sơ đồ ASCII/biểu đồ/prompt/checklist/code), **`1` indented `code_block`**, và **`37` `html_block`** (gồm **`32` bảng HTML `<table border="1">`** trong `papers/` và `5` thẻ `<div>`) bị bỏ qua hoàn toàn.
2. **Nén thô 612 bảng Markdown (`markdown_ast.py:291-328`)**: Mọi bảng GFM đều bị thay bằng một câu mẫu cứng `"Bảng so sánh gồm {row_count} dòng về {cols_desc}."` (chỉ lấy tối đa 4 cột đầu). Người nghe mất sạch số liệu, tiêu chí đánh giá, điểm nhấn và kết quả thắng/thua; bảng có cột đầu rỗng (như ma trận 24 cột) bị lệch tiêu đề.
3. **Bỏ sót toàn bộ 16 hình ảnh (`markdown_ast.py:115-119`)**: Token `image` bên trong `inline` không được trích xuất; đoạn chỉ chứa `![alt](url)` bị rỗng và bị loại bỏ, để lại câu chú thích `Figure N:` trơ trọi hoặc thiếu mô tả trực quan.
4. **Rò rỉ ký tự kỹ thuật, LaTeX & rác scrape arXiv vào giọng đọc văn xuôi**:
   - `100` khối `$$...$$` có chữ cái vẫn đi qua bộ lọc `[a-zA-ZÀ-ỹ]{2,}` và bị đọc nguyên cú pháp `\begin{cases}`, `\frac`, `\text{...}` (thậm chí bị `normalize_block_text` xóa mất dấu `_` thành `A{i,j}`).
   - `2,768` chuỗi ký tự Speech-Rule-Engine/MathML dính liền từ quá trình scrape arXiv HTML (`italic_α`, `bold_italic_x`, `start_POSTSUBSCRIPT 1 end_POSTSUBSCRIPT`, `caligraphic_L`) + `414` ký tự toán học ẩn (`\u2061`, `\u2062`) nằm ngay trong đoạn văn `p` bình thường.
   - Thẻ VitePress `::: danger` và `::: tabs` bị rò rỉ nguyên văn `[!DANGER]` (và gán nhầm sang `female_narrator`) hoặc `::: tabs ==` vào TTS.
5. **Đánh đồng script nội dung với code lập trình**: `13` block ```` ```markdown ```` (11 prompt mẫu AI Agent + 2 checklist thực hành) và `5` prompt không nhãn bị vứt bỏ chung rổ với code Java/Rust/Python.

---

## 2. Bảng Kiểm Kê Định Lượng Tổng Thể (Master Quantitative Inventory)

| Hạng mục | Thành phần con | Số lượng xác thực | Phân bố chính | Trạng thái ở Pipeline hiện tại |
|---|---|---:|---|---|
| **1. Tables** | Bảng Markdown (GFM) | **612** | `guides` (319), `papers` (93), `design-patterns` (55), `solar-energy` (53), `solid` (41), `oop` (29), root (22) | Rút gọn thành 1 câu cố định (4 cột đầu) |
| | Bảng HTML (`<table border="1">`) | **32** | 100% trong `papers/` (`02`: 12, `05`: 8, `07`: 8, `04`: 4) | **Bỏ qua 100%** (`html_block`) |
| **2. Charts / Plots** | Mermaid native charts (`pie`, `gantt`, `quadrantChart`) | **3** | `guides/` (3) | **Bỏ qua 100%** (`fence`) |
| | Biểu đồ ASCII thanh ngang / radar / 2D (`██`, `▲/│`) | **13** | `guides/` (8), `papers/` (3), `solar-energy/` (2) | **Bỏ qua 100%** (`fence`) |
| **3. Diagrams** | Mermaid tổng cộng (trừ 3 chart ở trên = 157 sơ đồ) | **160** | `graph` (66), `flowchart` (38), `classDiagram` (34), `sequenceDiagram` (16), `mindmap` (2), `stateDiagram-v2` (1), chart (3) | **Bỏ qua 100%** (`fence`) |
| | Trong đó: Mermaid có nhánh rẽ (`{...}` / `-->\|...\|`) | **83** | Phần lớn trong `guides/`, `solid-principles/`, `oop-principles/` | **Bỏ qua 100%** |
| | Trong đó: Mermaid `sequenceDiagram` có `alt`/`par` | **3 / 16** | `rag_database_implementation_guide`, `sdp_ice_stun_turn`, `tts-hybrid-architecture` | **Bỏ qua 100%** |
| **4. Images & SVGs** | Markdown images `![alt](url)` | **16** | 100% trong `papers/` (`06`: 11, `08`: 4, `03`: 1); 16/16 alt yếu | **Bỏ qua 100%** (`image` child bị lọc) |
| | HTML `<img>` trong `.md` / SVG site asset | **0** / **1** | `public/logo.svg` | Không xử lý |
| **5. Code Samples** | Programming code có nhãn (`java`, `python`, `rust`, `kotlin`, `ts`, `js`, `jsx`, `c`, `css`) | **391** | `java` (131), `python` (71), `rust` (51), `kotlin` (49), `ts` (43), `js` (41), `jsx` (3), `c` (1), `css` (1) | **Bỏ qua 100%** (`fence`) |
| | Config / Query / Schema / Data (`yaml`, `cypher`, `sql`, `json`, `xml`, `properties`, `nginx`, `toml`, `csv`, `graphql`, `txt`) | **80** (+`1 txt`) | `yaml` (29), `cypher` (21), `sql` (9), `json` (6), `xml` (5), `properties` (3), `nginx` (2), `toml` (2), `csv` (1), `graphql` (1), `txt` (1) | **Bỏ qua 100%** (`fence`) |
| | Interactive Carousel (` ````carousel `) & Indented `code_block` | **2** + **1** | `orm_comparison_analysis`, `orm_drizzle_vs_prisma_verdict`, `06_cluster_aware_anomaly` | **Bỏ qua 100%** |
| | Code lập trình không nhãn (`def `, JS/pseudo) | **8** | Chủ yếu `guides/redis_deep_dive.md` | **Bỏ qua 100%** |
| **6. Scripts** | **Narrative / Prompt / Checklist** (` ```markdown ` 13, prompt không nhãn 5, `□` checklist fence 7) | **25** | `rea_practical_implementation_playbook` (12), `papers/` (6), `anti-rea-defense` (1), `solid` (1), v.v. | **Bỏ qua 100%** (`fence`) |
| | **CLI / Tool / Shell / Redis** (`bash` 39, `redis` 47, `dockerfile` 1, CLI không nhãn 6) | **93** | `guides/` & `papers/` | **Bỏ qua 100%** (`fence`) |
| **7. ASCII Diagrams / Trees** | Fenced blocks chứa ký tự box-drawing (`\u2500-\u257F`) | **339** | Trải rộng `guides/`, `papers/`, `oop-principles/`, `solid-principles/`, `solar-energy/` | **Bỏ qua 100%** (`fence`) |
| | Fenced blocks chứa nhánh cây (`├──` / `└──`) | **284** | Phần lớn lồng trong box (178) hoặc cây thuần/quyết định (9+) | **Bỏ qua 100%** (`fence`) |
| | Mũi tên luồng ngay trong văn xuôi (`→`, `↔`, `➔`, `->`) | **860** | `→` (828), `↔` (16), `➔` (10), `->` (6) | Chuyển thành `" sang "` hoặc đọc thô |
| **8. Other Elements** | Toán học `$$...$$` / `$...$` thật / `<math>` / LaTeXML SRE | **100** / **750** / **210** / **2,768** | Tập trung ở `papers/02`, `03`, `04`, `05`, `06`, `07` | Đọc thô ký hiệu LaTeX / SRE |
| | GitHub Alerts (`> [!...]`) / VitePress `:::` / HTML `<div>` | **135** / **11** / **5** | `TIP` 39, `IMPORTANT` 37, `NOTE` 26, `WARNING` 18, `CAUTION` 15; VP `warning` 4, `tip` 4, `danger` 2, `tabs` 1 | `DANGER` & `tabs` rò rỉ nhãn thô |
| | Checklists (`- [ ]` / `- [x]` ngoài fence + `markdown` fence + `□`) | **215** + **28** + **120** | Tổng **363** dòng checklist | Dòng trong fence mất; ngoài fence cắt `[ ]` |
| | Inline code (`` `...` ``) / Liên kết MD / URL trần / Trích dẫn `[n]` | **2,024** / **1,370** / **925** / **1,185** | `59` đoạn văn có `>= 5` inline code spans; `941` inline code nằm trong bảng | Nhiều cụm không được bọc `<en>` |
| | Khác: TOC (`35`), HR (`823`), Emoji headings (`358`), `h5/h6` (`19`), NUL bytes (`8`) | — | Xem chi tiết Mục 3.8 | Lẫn ký tự trang trí, bỏ sót `h5/h6`, lệch parity |

---

## 3. Phân Tích Chi Tiết 8 Nhóm Thành Phần (Kèm Ví Dụ & Lỗi Thực Tế)

### 3.1 Tables (Bảng — 644 bảng: 612 GFM + 32 HTML)

#### Phân loại & Hình thái định lượng
- **612 bảng Markdown (GFM)**:
  - **Số cột**: 2 cột (`167`), 3 cột (`218`), 4 cột (`138`), 5 cột (`44`), 6 cột (`28`), 7 cột (`10`), 8 cột (`5`), 9 cột (`1`), **24 cột** (`1` bảng ma trận kết hợp 23 Design Patterns).
  - **Số dòng dữ liệu**: 1–3 dòng (`81`), 4–7 dòng (`386`), 8–14 dòng (`134`), 15+ dòng (`11`, tối đa **42 dòng**).
  - **Phân loại theo chức năng**: So sánh định tính / phân tích (`328`), Ma trận quyết định / chấm điểm (`164`), Benchmark / hiệu năng / tài chính (`52`), Điều hướng / Mục lục hub (`46`), Tra cứu API / tham số / cấu hình (`22`).
  - **Độ phức tạp nội dung ô**: `170` bảng chứa emoji (`✅`, `❌`, `⭐`, `🥇`, `🟡`), `167` bảng chứa inline code (`941` spans), `48` bảng chứa hyperlink (`185` links), `38` bảng chứa ký hiệu toán/LaTeX (`O(1)`, `\`, `$`), độ dài ô lớn nhất đạt **356 ký tự** (`guides/rea-research/README.md:60-62`).
- **32 bảng HTML (`<table border="1">`) — 100% trong `papers/`**:
  - Phân bố: `papers/02_twibot22_benchmark.md` (`12`), `papers/05_instagram_fake_detection.md` (`8`), `papers/07_gnn_comprehensive_survey.md` (`8`), `papers/04_graph_clustering_survey.md` (`4`).
  - Kích thước lên tới **36 dòng dữ liệu × 11 cột** (`385` thẻ `<td>` mỗi bảng ở `papers/02_twibot22_benchmark.md:211-684` và `1434-1907`), có tiêu đề gộp đa tầng (`rowspan="3"`, `colspan="6"`, `19` thẻ `<th>` ở `papers/02_twibot22_benchmark.md:695-815`), và **7 bảng chứa thẻ `<math>` bên trong ô** (`<td>89.41 (<math>\pm 0.30</math>)</td>`).

#### Ví dụ thực tế điển hình & Trường hợp biên (Edge Cases)
1. **Ma trận kết hợp siêu rộng (24 cột × 11 dòng, cột đầu rỗng header)**:
   - Tệp: `design-patterns/05-pattern-combinations.md:643-655`
   - Trích đoạn:
     ```markdown
     | | Sing. | FM | AF | Build | Proto | Adapt | Bridge | ... | Visit |
     |---|---|---|---|---|---|---|---|---|---|
     | **Singleton** | - | ◐ | ● | ○ | ○ | ○ | ○ | ... | ○ |
     ```
   - *Hiện tại `markdown_ast.py` phát ra*: `"Bảng so sánh gồm 11 dòng về Sing., FM, AF, Build."` — mất hoàn toàn 19 pattern còn lại và không giải thích ký hiệu `●` (kinh điển), `◐` (thường gặp), `○` (ít kết hợp).
2. **Bảng ma trận quyết định có trọng số sao & emoji thắng cuộc**:
   - Tệp: `guides/orm_comparison_analysis.md:830-836` (và lặp lại ở `guides/orm_drizzle_vs_prisma_verdict.md:439-444`)
   - Trích đoạn:
     ```markdown
     | Tiêu chí | Trọng số | Prisma | Drizzle | Ghi chú |
     |---|---|---|---|---|
     | **Performance** | ⭐⭐ | 6/10 | 9/10 | Drizzle thắng nhưng cả hai đủ dùng |
     | **Complex Query** | ⭐⭐⭐⭐⭐ | 4/10 | 9/10 | **Tiêu chí quyết định** |
     ```
   - *Hiện tại*: Chỉ đọc `"Bảng so sánh gồm 4 dòng về Tiêu chí, Trọng số, Prisma, Drizzle."` — bỏ mất cột `Ghi chú`, mất trọng số sao (`2` sao vs `5` sao) và mất kết luận Drizzle áp đảo ở Complex Query.
3. **Bảng benchmark học thuật HTML đa tầng (`rowspan`/`colspan` + `<math>`)**:
   - Tệp: `papers/02_twibot22_benchmark.md:695-745` và `:2142-2185`
   - Trích đoạn (`:698-701` và `:2162-2170`):
     ```html
     <th rowspan="3">Method</th>
     <th colspan="6">TwiBot-20</th>
     <th colspan="6">TwiBot-22</th>
     ...
     <td>Moghaddam <i>et al.</i></td>
     <td>89.41 (<math>\pm 0.30</math>)</td>
     ```
   - *Hiện tại*: Bị bỏ qua 100% vì là `html_block`.
4. **Bảng checklist dài 42 dòng**:
   - Tệp: `papers/ARCHITECTURE_microservice_1M_TPS_multi_domain.md:1018-1061` (`42` dòng, 4 cột `#`, `Category`, `Item`, `Status` chứa emoji trạng thái).
5. **Bảng điều hướng Hub (chứa link Markdown và mô tả dài 356 ký tự)**:
   - Tệp: `guides/rea-research/README.md:60-62`, `index.md:171-200`.

#### Chế độ lỗi (Failure Modes) & Mục tiêu thuyết minh lý tưởng
- **Lỗi khi đọc thô (Naive TTS)**: Đọc tuần tự `"Chú thích gạch dọc Sing chấm gạch dọc..."`, đọc hàng trăm số thập phân `89.41 \pm 0.30` mà không nhớ tên cột, biến bảng 36 dòng × 11 cột thành 10 phút đọc con số vô nghĩa (quá tải trí nhớ làm việc).
- **Lỗi khi bỏ qua / rút gọn hiện tại (Naive Skipping)**: Câu cụt `"Bảng so sánh gồm N dòng về C1, C2, C3, C4."` gây hụt hẫng, lặp đi lặp lại máy móc trên các bài thiết kế (nhiều bảng liên tiếp đều ra câu gần giống nhau), mất sạch **tiêu chí và người thắng**.
- **Mục tiêu thuyết minh lý tưởng (Ideal Spoken Narration Goals)**:
  1. **Mở đầu (Framing)**: Nêu rõ bảng đang so sánh cái gì, theo **những tiêu chí chính nào** (hợp nhất header đa tầng `TwiBot-20 Acc/F1` khi là bảng HTML `colspan`/`rowspan`), cột và dòng đại diện cho đối tượng gì.
  2. **Kết luận / Điểm nổi bật trước (Winner / Key Contrast)**: Chỉ rõ phương án thắng cuộc, chỉ số cao nhất/thấp nhất, hoặc điểm khác biệt lớn nhất (ví dụ: *"Trong bảng chấm điểm 4 tiêu chí, Complex Query mang trọng số cao nhất 5 sao; Drizzle đạt 9/10 vượt trội so với Prisma 4/10..."*).
  3. **Phân nhóm theo loại bảng**:
     - *Bảng so sánh / Decision matrix*: Tóm tắt tiêu chí quyết định + thắng/thua + trade-off từng ứng viên nổi bật.
     - *Bảng benchmark / số liệu lớn (>6 dòng hoặc HTML paper)*: Không đọc từng ô; nêu phạm vi dataset/metrics, top 2–3 phương pháp đứng đầu + biên độ chênh lệch + xu hướng chính.
     - *Bảng 2 cột tra cứu ngắn (<=5 dòng)*: Có thể đọc gọn từng cặp tiêu chí–giá trị theo câu tự nhiên.
     - *Bảng Hub / Mục lục điều hướng (`README.md`, `index.md`)*: Tổng hợp nhóm tài liệu/chủ đề thay vì đọc ký tự bảng hoặc link URL.

---

### 3.2 Charts & Data Visualizations (Biểu đồ & Trực quan hóa dữ liệu — 16 biểu đồ + 7 timelines)

#### Phân loại & Phân bố
1. **Mermaid Native Charts (`3` khối)**:
   - `pie` (`1`): `guides/rag_database_implementation_guide.md:972-979` (`"Trọng Số SOTA — Fake Score Components"`).
   - `gantt` (`1`): `guides/rea-research/enterprise_excel_vba_digital_transformation_roadmap.md:317-338` (lộ trình 4 pha chuyển đổi số).
   - `quadrantChart` (`1`): `guides/tts-research/vietnamese-tts-research.md:338-358` (11 giải pháp TTS trên trục Chi phí vs Chất lượng).
2. **Biểu đồ thanh ngang / phân phối / radar ASCII dùng ký tự block (`11` khối có `██`/`░░`)**:
   - Thanh ngang xếp hạng / chi phí / throughput / learning curve:
     - `guides/orm_comparison_analysis.md:846-854` (Xếp hạng 5 ORM trên thang 150 điểm).
     - `guides/orm_drizzle_vs_prisma_verdict.md:423-428` (DX Score) và `:448-454` (Weighted Score: Drizzle 103/130 vs Prisma 74/130).
     - `solar-energy/01-phan-tich-nhu-cau.md:56-65` (Cơ cấu hóa đơn điện 6 bậc theo VNĐ và %).
     - `solar-energy/08-anker-solix.md:117-127` (Chi phí / kWh lưu trữ của 4 dòng pin).
     - `papers/ANALYSIS_zookeeper_spring_ecosystem_1B_TPS.md:212-225` (Throughput Ceiling 6 hệ thống), `:265-278` (Learning Curve), `:292-303` (Spring Cloud Integration Score `/10`).
   - Biểu đồ phân phối percentile dạng thanh xếp tầng: `guides/system-scaling-performance-guide.md:163-186` (`LATENCY DISTRIBUTION` P50/P95/P99/P99.9).
   - Biểu đồ 2D Radar & Capability-vs-Complexity:
     - `guides/realtime/ot_crdt_deep_dive.md:1493-1512` (Radar Chart 5 trục cho `Excalidraw`, `tldraw`, `AFFiNE`).
     - `papers/RESEARCH_temporal_saga_vs_spring_ecosystem.md:1367-1397` (Biểu đồ bậc thang Capability vs Complexity cho 7 công cụ Saga).
3. **Biểu đồ 2D Quadrant / Spectrum ASCII không dùng block `██` (`2` khối xác thực)**:
   - `guides/tts-research/vietnamese-bilingual-tts-models-playbook.md:94-110` (Trục tung *Độ chuẩn song ngữ & 48kHz* vs trục hoành *Ổn định bài dài*, đặt 3 điểm `VieNeu-TTS v3-Turbo`, `ViZipvoice`, `F5-TTS-VN`).
   - `papers/RESEARCH_temporal_saga_vs_spring_ecosystem.md:1628-1644` (Bản đồ giải pháp `MONOLITH` → `DISTRIBUTED`).
4. **Biểu đồ ảnh thực nghiệm trong bài báo khoa học (`1` nhóm)**:
   - `papers/03_sybilgat_2024.md:256` (`x1.png`: đồ thị AUC theo số lượng attack edges) và `papers/06_cluster_aware_anomaly.md:303, 308, 323` (`10` ảnh `parameter_*.jpg`, `efficiency_analysis_*.png`).

#### Ví dụ thực tế điển hình
- **Biểu đồ Radar ASCII (`guides/realtime/ot_crdt_deep_dive.md:1493-1512`)**:
  ```text
                      Performance
                          │
                     5 ╌╌╌┼╌╌╌ 5
                    ╱     │     ╲
      Privacy  4 ╌╌╱╌╌╌╌╌╌┼╌╌╌╌╌╌╲╌╌ 4  Extensibility
  ...
    Excalidraw: ██████ Privacy=5, Community=5, Performance=4
    tldraw:     ██████ Extensibility=5, Performance=5, Collab=5
  ```
- **Biểu đồ thanh ngang chi phí bậc thang (`solar-energy/01-phan-tich-nhu-cau.md:57-64`)**:
  ```text
  Bậc 6 (401-800 kWh): 400 × 3.460 = 1.384.000đ ███████████████ 55%
  Bậc 5 (301-400 kWh): 100 × 3.350 =   335.000đ ████            13%
  ...
  Tổng: 2.458.500đ + 8% VAT ≈ 2.655.000đ
  ```
- **Mermaid Quadrant Chart (`guides/tts-research/vietnamese-tts-research.md:338-358`)**:
  ```mermaid
  quadrantChart
      title Chi phí vs Chất lượng Giọng Việt (Updated with SOTA)
      x-axis "Chi phí thấp" --> "Chi phí cao"
      y-axis "Chất lượng thấp" --> "Chất lượng cao"
      ...
      "edge-tts": [0.08, 0.88]
      "ElevenLabs": [0.7, 0.92]
  ```

#### Chế độ lỗi & Mục tiêu thuyết minh lý tưởng
- **Lỗi khi đọc thô**: Đọc liên hoàn ký tự `█` ("full block") hoặc tọa độ `[0.08, 0.88]` không có đơn vị hay ý nghĩa góc phần tư.
- **Lỗi khi bỏ qua**: Ngay phía dưới biểu đồ, văn bản thường có kết luận tham chiếu trực tiếp (*"55% tiền điện nằm ở bậc 6"* hoặc *"Sweet Spot"*), khiến người nghe không rõ con số lấy từ đâu.
- **Mục tiêu thuyết minh lý tưởng**:
  1. **Tóm tắt loại biểu đồ & hai trục / đại lượng đo** (ví dụ: *"Biểu đồ phân bố cơ cấu tiền điện 6 bậc cho hóa đơn 800 kilowatt giờ..."* hoặc *"Biểu đồ góc phần tư so sánh chi phí và chất lượng của 11 giải pháp TTS..."*).
  2. **Chỉ số chính, xu hướng & điểm nổi bật / thắng cuộc**: Nêu hạng #1 vs cuối bảng, phần chiếm tỷ trọng lớn nhất (`Graph Structure 30%`, `Bậc 6 chiếm 55% = 1,384,000 đồng`), hoặc vùng Sweet Spot (`edge-tts`, `Kokoro-82M`). Không đọc ký tự vẽ `█`/`╌` hay tọa độ thô nếu đã quy ra nhận xét vị trí tương đối.

---

### 3.3 Diagrams — Tổng Quát, Lược Đồ Tuần Tự & Rẽ Nhánh (`160` Mermaid + ASCII Diagrams)

#### Phân loại định lượng Mermaid (`160` khối)
| Loại Mermaid | Số lượng | Đặc trưng cấu trúc | Ví dụ tệp:dòng nổi bật |
|---|---:|---|---|
| `graph` (`TB`: 31, `LR`: 19, `TD`: 16) | **66** | Kiến trúc phân tầng, dependency, pipeline, subgraph | `index.md:78` (40L, 3 subgraphs), `guides/README.md:9` (41L, 28 cạnh) |
| `flowchart` (`TD`: 17, `LR`: 12, `TB`: 9) | **38** | Luồng xử lý, cây quyết định rẽ nhánh `{...}` | `guides/rag_database_implementation_guide.md:31` (46L, 6 subgraphs), `guides/realtime/sdp_ice_stun_turn_architectures.md:1015` (4 nhánh quyết định) |
| `classDiagram` | **34** | Quan hệ lớp OOP, Design Patterns, SOLID | `oop-principles/04-oop-in-practice.md:629` (63L, 8 classes), `design-patterns/01-creational-patterns.md:179` (45L) |
| `sequenceDiagram` | **16** | Giao tiếp giữa 3–7 participants, 4–16 lượt tin nhắn | `guides/realtime/sdp_ice_stun_turn_architectures.md:665` (46L, 16 msgs), `guides/rag_database_implementation_guide.md:1732` (7 participants + `par`), `guides/tts-research/tts-hybrid-architecture.md:458` (`alt`/`else`) |
| `mindmap` | **2** | Cây tiêu chí phân cấp | `guides/orm_comparison_analysis.md:46` (28L), `guides/tts-research/vietnamese-tts-research.md:34` (28L) |
| `stateDiagram-v2` | **1** | Máy trạng thái 6 state (`Frozen` → `Nominated`) | `guides/realtime/sdp_ice_stun_turn_architectures.md:467` (15L) |
| Charts (`pie`, `gantt`, `quadrantChart`) | **3** | Đã liệt kê ở Mục 3.2 | — |

#### Đặc tả nhánh rẽ & Tuần tự trong Corpus
- **83 / 160 sơ đồ Mermaid** chứa nút quyết định hình thoi `{...}` hoặc cạnh gắn nhãn điều kiện `-->|...|`.
- **3 / 16 `sequenceDiagram`** sử dụng khối rẽ nhánh / song song tường minh (`alt`/`else`, `par`/`end`):
  - `guides/tts-research/tts-hybrid-architecture.md:458-480`: có `alt Cache HIT ... else Cache MISS ... end`.
  - `guides/realtime/sdp_ice_stun_turn_architectures.md:403-440`: so sánh Full ICE vs Trickle ICE kèm `par Gather + Send song song`.
  - `guides/rag_database_implementation_guide.md:1732-1761`: 7 participants với `par Parallel retrieval` (PGVector, FeatureStore, Neo4j) rồi nối về Reranker & LLM.
- **Sơ đồ tuần tự & cây quyết định viết bằng ASCII (`10` khối chuyên biệt)**:
  - `5` **ASCII Sequence Diagrams** dùng cột `│` và mũi tên ngang (`guides/redis_deep_dive.md:697-715`, `guides/redis_streams_deep_dive.md:435-461`, `papers/RESEARCH_apache_zookeeper.md:167-182`, `:194-208`, `:276-294`).
  - `5` **ASCII Decision / Learning Trees** (`papers/GUIDE_zookeeper_spring_boot.md:68-85`, `oop-principles/02-object-relationships.md:629-655`, `guides/rea-research/rea_deep_analysis_debate.md:411-423`, `oop-principles/README.md:120-152`, `solid-principles/README.md:101-125`).

#### Ví dụ thực tế điển hình
1. **Sequence Diagram có rẽ nhánh `alt/else` (`guides/tts-research/tts-hybrid-architecture.md:458-480`)**:
   - Có 5 participants (`Vue`, `Proxy`, `Queue`, `Py`, `MS`), gửi `POST /synthesize`, kiểm tra cache rồi rẽ 2 nhánh `alt Cache HIT` (trả MP3 ngay) vs `else Cache MISS` (đưa vào `Serial Queue` → gọi `tts_synthesize.py` → WebSocket tới Microsoft → ghi cache 10 phút → trả về Vue).
2. **Flowchart rẽ nhánh đa tầng (`guides/realtime/sdp_ice_stun_turn_architectures.md:1015-1030`)**:
   - 3 nút quyết định nối tiếp (`Max đồng thời bao nhiêu người?` → `2-4` / `5-50` / `50-1000+` → nhánh con kiểm tra `server infrastructure`, `client yếu`, `multi-region` để chọn `Mesh`, `SFU`, `MCU`, hay `Cascaded SFU`).
3. **ASCII Decision Tree rẽ nhánh nhị phân (`guides/rea-research/rea_deep_analysis_debate.md:411-423`)**:
   ```text
                       Binary Analysis Needed?
                       /                    \
                     YES                    NO
                     /                        \
           Heavy obfuscation?           Web/API target?
   ```
4. **Class Diagram phức tạp (`oop-principles/04-oop-in-practice.md:629-693`)**:
   - 8 classes/interfaces (`Order`, `OrderLine`, `Money`, `OrderService`, `PaymentProcessor`, `StripePayment`, `VNPayPayment`, `OrderRepository`) với 7 quan hệ (`composition`, `uses`, `DIP`, `polymorphism`).

#### Chế độ lỗi & Mục tiêu thuyết minh lý tưởng
- **Lỗi khi đọc thô**: Đọc tên biến ID Mermaid (`A1`, `Q1`, `SFU_small`), mã hex màu CSS (`fill:#27ae60`), mũi tên `->>` / `-->>` / `-->|Có|`, hoặc thẻ `<br/>` trong node.
- **Lỗi khi bỏ qua (hiện tại)**: Người nghe mất toàn bộ mạch kiến trúc và luồng tương tác trong các bài thiết kế hệ thống (riêng `guides/` và `design-patterns/` mất tới `122` sơ đồ Mermaid!).
- **Mục tiêu thuyết minh lý tưởng**:
  - **Sơ đồ kiến trúc / Class / State / Mindmap**:
    1. *Tổng quan (Gist-first)*: Sơ đồ mô tả hệ thống gì, gồm những tầng/nhóm thành phần chính nào (từ `subgraph` / class / state).
    2. *Thành phần & Quan hệ*: Nêu vai trò các node/class cốt lõi và mối liên kết chính (kế thừa, implementation, phụ thuộc, chuyển trạng thái).
  - **Lược đồ tuần tự (`sequenceDiagram`) & Lưu đồ rẽ nhánh (`flowchart`/`decision tree`) — Quy tắc 3 phần bắt buộc**:
    1. *Tóm tắt mục tiêu & các bên tham gia (Participants / Inputs)* trước tiên.
    2. *Diễn giải tuần tự từng bước có đánh số thứ tự rõ ràng* (`Bước 1... Bước 2...`), giữ trọn thông điệp chính và kết quả phản hồi (`-->>`).
    3. *Mô tả tường minh các nhánh rẽ chính / song song*: Với khối `alt`/`else`, `par`, hoặc nút điều kiện `{...}`, phải tách câu mạch lạc (*"Nếu Cache HIT thì...; ngược lại, khi Cache MISS thì..."*, *"Nếu nhóm từ 2 đến 4 người và không cần server thì chọn Mesh; nếu cần server thì chọn SFU..."*).

---

### 3.4 Images & SVGs (`16` Markdown images + `1` SVG)

#### Phân loại & Kiểm kê
- **Markdown images `![alt](url)`: `16` ảnh** — 100% nằm trong 3 bài báo khoa học trích từ arXiv HTML:
  - `papers/03_sybilgat_2024.md:256` (`1` ảnh: `https://arxiv.org/html/2409.08631v1/x1.png`, ngay trên dòng `Figure 1: AUC score plots...`).
  - `papers/06_cluster_aware_anomaly.md:114, 303 (x4), 308 (x4), 323 (x2)` (`11` ảnh: `CARE_framework.png`, `parameter_{Amazon,BlogCatalog,DBLP,IMDB}.jpg`, `parameter_cluster_*.jpg`, `efficiency_analysis_{nodes,layers}.png`).
  - `papers/08_llm_social_bot_2025.md:33, 81, 85, 185` (`4` ảnh: `teaser.png`, `dataset_schema_2.png`, `generation_pipeline.png`, `bot_detection_with_ci_2.png`).
- **Chất lượng `alt text`**: **16 / 16 (100%)** có alt text rỗng ngữ nghĩa dạng `"Image 1: Refer to caption"` ... `"Image 11: Refer to caption"`.
- **HTML `<img>` trong `.md`**: `0`.
- **SVG**: `0` inline `<svg>` trong `.md`; `1` tệp đồ họa `public/logo.svg` (biểu tượng trang web).

#### Ví dụ thực tế (`papers/08_llm_social_bot_2025.md:33-35` và `:81-88`)
```markdown
![Image 1: Refer to caption](https://arxiv.org/html/2606.07219v1/figures/teaser.png)

Figure 1: Pipeline for content-based detection of AI-powered social bots.
```
Đáng chú ý ở `papers/06_cluster_aware_anomaly.md:303`, **4 ảnh nằm trên cùng một dòng Markdown** và dùng chung một đoạn `Figure N:` ở ngay dưới.

#### Chế độ lỗi & Mục tiêu thuyết minh lý tưởng
- **Lỗi khi đọc thô**: Đọc chuỗi vô nghĩa `"Image 1: Refer to caption"` kèm URL `https://arxiv.org/...`.
- **Lỗi khi bỏ qua**: Mất ngữ cảnh liên kết giữa tham chiếu trong bài (*"As shown in Figure 1..."*) và nội dung hình ảnh; các cụm 4 ảnh ghép trên 1 dòng biến mất hoàn toàn.
- **Mục tiêu thuyết minh lý tưởng**:
  - Bỏ qua URL ảnh và chuỗi placeholder `"Image N: Refer to caption"`.
  - Hợp nhất với đoạn **chú thích kế cận (`Figure N: ...`)** và đoạn văn bản tham chiếu gần nhất (`see Figure N`) để thuyết minh: *"Hình minh họa số N mô tả..."* (kèm dịch/giữ thuật ngữ `<en>...</en>` nếu đọc ở ngữ cảnh tiếng Việt, hoặc mô tả VLM/vision offline/build-time nếu cấu hình multimodal được bật cho sơ đồ kiến trúc/biểu đồ ảnh như `CARE_framework.png` hay `bot_detection_with_ci_2.png`).

---

### 3.5 Code Samples (`472` khối có nhãn + `8` code không nhãn + `2` carousel + `1` indented)

#### Phân loại định lượng
- **Code lập trình có nhãn (`391` khối, `16,803` dòng)**:
  `java` (`131` / 5,783L), `python` (`71` / 4,227L), `rust` (`51` / 2,200L), `kotlin` (`49` / 1,461L), `typescript` (`43` / 1,057L), `javascript` (`41` / 1,692L), `jsx` (`3`), `c` (`1`), `css` (`1`).
- **Dữ liệu có cấu trúc, Cấu hình & Truy vấn (`80` khối + `1 txt`)**:
  `yaml` (`29` / 846L), `cypher` (`21` / 496L), `sql` (`9` / 484L), `json` (`6` / 123L), `xml` (`5` / 125L), `properties` (`3`), `nginx` (`2`), `toml` (`2`), `csv` (`1`), `graphql` (`1`), `dockerfile` (`1`), `txt` (`1` — `requirements.txt` ở `guides/rag_database_implementation_guide.md:136-165`).
- **Trường hợp biên đặc biệt**:
  1. **Code lập trình quên gắn nhãn ngôn ngữ (`8` khối)**: Ví dụ `guides/redis_deep_dive.md:1093-1127` và `:1131-1155` viết các hàm Python hoàn chỉnh (`def get_data_with_lock(key):`, `def get_user_safe(user_id):`) trong fence ```` ``` ```` trần không có chữ `python`.
  2. **Block ```` ````carousel ```` chứa fence lồng nhau (`2` khối)**: `guides/orm_comparison_analysis.md:947-1007` và `guides/orm_drizzle_vs_prisma_verdict.md:510-583` dùng fence 4 dấu backtick bọc hai khối ```` ```prisma ```` và ```` ```typescript ```` ngăn bởi `<!-- slide -->`.
  3. **Indented `code_block` duy nhất (`1` khối)**: `papers/06_cluster_aware_anomaly.md:27-32` thực chất là danh sách mục lục liên kết markdown bị thụt đầu dòng 4 dấu cách khi scrape từ arXiv (`2. [4.2 Experimental Analysis](https://arxiv.org/...)`), không phải mã nguồn.

#### Chế độ lỗi & Mục tiêu thuyết minh lý tưởng
- **Lỗi khi đọc thô**: Đọc từng dấu ngoặc `{ }`, dấu chấm phẩy, annotation `@Transactional`, hoặc đánh vần tên biến nội bộ dài hàng trăm dòng code Java/SQL/Python (`CREATE MATERIALIZED VIEW ...`, 59+ dòng ở `guides/rag_database_implementation_guide.md:983`).
- **Lỗi khi bỏ qua (hiện tại)**: Ở các bài thiết kế (`design-patterns/`, `solid-principles/`, `rust_zero_to_hero_guide.md`), đoạn văn dẫn *"Ví dụ cài đặt Strategy Pattern bằng Rust sau đây:"* ngay trước một block `rust` 60 dòng khiến audio nhảy thẳng sang phần tiếp theo như thể tác giả bỏ quên ví dụ.
- **Mục tiêu thuyết minh lý tưởng**:
  - **Không đọc cú pháp thô**; tóm tắt ngắn gọn (2–4 câu) bằng LLM dựa trên AST ngôn ngữ + nội dung code + tiêu đề H3/đoạn dẫn ngay trước đó:
    1. *Đặc điểm & Ngôn ngữ/Cấu hình*: Là ví dụ code gì (`Java`, `Python`, `SQL Materialized View`, `YAML Kubernetes`, `Prisma vs Drizzle schema`).
    2. *Vai trò kiến trúc*: Minh họa pattern/giải pháp nào (ví dụ: *"Đoạn mã Python minh họa hai cách chống Cache Stampede..."*).
    3. *Logic & Thành phần cốt lõi*: Các hàm/bảng/khóa chính, đầu vào → xử lý → đầu ra, và điểm đánh đổi/cảnh báo nếu có trong comment code (như `# ❌ Anti-pattern` vs `# ✅ Giải pháp`).
  - Đối với `carousel` so sánh hai schema: tóm tắt song song điểm khác biệt giữa Slide 1 (Prisma `.prisma` DSL) và Slide 2 (Drizzle TypeScript schema).

---

### 3.6 Scripts: Phân Biệt Narrative / Prompt Scripts vs CLI / Tool Scripts

Đây là điểm tinh tế nhất trong corpus: nhiều khối có cùng hình thức fenced block (thậm chí cùng nhãn `markdown` hoặc không nhãn) nhưng bản chất hoàn toàn trái ngược nhau.

#### Nhóm A — Narrative / Prompt / Checklist Scripts (`25` khối fence + Q&A văn xuôi) → **CẦN ĐỌC ĐẦY ĐỦ / CÓ CẤU TRÚC**
1. **Prompt Templates cho AI Agent (`16` khối)**:
   - `11` khối gắn nhãn ```` ```markdown ```` trong `guides/rea-research/rea_practical_implementation_playbook.md:82-94`, `97-105`, `132-142`, `145-154`, `171-181`, `184-190`, `217-230`, `233-241`, `250-258`, `261-263`, `277-288`.
     - *Trích đoạn (`:82-89`)*: `"Bạn hãy đóng vai trò Reverse Engineering Specialist sử dụng LeanREA workflow. Tôi có một ứng dụng Electron/Web tại đường dẫn: [ĐƯỜNG_DẪN_TARGET]. Nhiệm vụ: 1. Giải nén bundle..."`
   - `5` khối prompt **không nhãn** (`(unlabeled)`):
     - `guides/rag_kag_evaluation_guide.md:439-451`: `[System Prompt cho Judge] Bạn là một chuyên gia đánh giá chất lượng...` (cùng schema JSON đánh giá).
     - `guides/rea-research/rea_practical_implementation_playbook.md:265-274`: `Yêu cầu viết lại theo Clean Architecture:...`
     - `guides/rea-research/rea_research_report.md:285-288`, `:291-294`, `:297-301`: 3 prompt tiếng Anh theo 3 pha (`"Use REA to inspect [target path]..."`, `"Trace the data flow..."`, `"Based on the REA evidence..."`).
2. **Checklist thực hành đánh giá / bảo vệ (`9` khối fence = `2` `markdown` + `7` `□` không nhãn)**:
   - `solid-principles/06-synthesis-and-practice.md:171-203` (```` ```markdown ```` chứa **toàn bộ SOLID Review Checklist** 20 mục `- [ ]`).
   - `guides/rea-research/anti-rea-defense-guide.md:84-95` (```` ```markdown ```` chứa `## Checklist Tài Sản Cần Bảo Vệ`).
   - `7` khối checklist `□` không nhãn (`120` mục): `guides/system-scaling-performance-guide.md:1120-1167` (`46L`), `papers/ANALYSIS_spring_cloud_k8s_istio_temporal_ecosystem.md:855-905` (`5` khối checklist pha triển khai), `papers/RESEARCH_kafka_zero_to_advanced.md:1722-1778` (`55L`, Kafka Production Readiness Checklist).
3. **Kịch bản hỏi-đáp phỏng vấn / phân tích trong văn xuôi (`1` bộ lớn)**:
   - `guides/software-engineer-senior-tech-lead-handbook.md:559-620`: Ngân hàng 25 Q&A có cấu trúc `Q1..Q25` → `*Bẫy*` → `*Hướng trả lời Tech Lead*` (hiện được parse là `p` bình thường nhưng thiếu nhịp chuyển vai/nhấn giọng hỏi–đáp).

#### Nhóm B — CLI / Tool / Shell / Command Scripts (`93` khối) → **CẦN MÔ TẢ MỤC ĐÍCH, TÁC DỤNG & FLAGS CHÍNH**
1. **`bash` (`39` khối, `385` dòng)**: Cài đặt môi trường (`pip install`, `python -m venv`), chạy Docker (`docker run -d --name neo4j -p 7474:7474...`), gọi API `curl`. Ví dụ: `guides/ai-research/face_analysis_deep_dive.md:731-745`, `guides/ai-research/social_graph_neo4j_gds_deep_dive.md:98-117`.
2. **`redis` (`47` khối, `658` dòng)**: Chuỗi lệnh thao tác Redis & Redis Streams (`XADD`, `XREADGROUP`, `XACK`, `SET ... NX PX`, `MULTI/EXEC`).
3. **CLI / HTTP / Cron không nhãn (`6` khối)** + **`dockerfile` (`1` khối)**:
   - `guides/rag_database_implementation_guide.md:1844-1864` (Cron job `0 */2 * * * python /app/sync_pg_...`), `guides/redis_deep_dive.md:287-295` (`SET user:1001 '...'`), `:618-627` (AOF rewrite `INCR counter`), `papers/ARCHITECTURE_microservice_1M_TPS_multi_domain.md:1283-1298` (`GET /api/v1/bookings/123`).

#### Tiêu chí phân biệt & Mục tiêu thuyết minh lý tưởng
- **Tiêu chí Gating phân biệt Nhóm A vs Nhóm B**:
  - *Nhận diện Narrative/Prompt/Checklist*: Ngôn ngữ `markdown`/`text`/rỗng chứa các câu văn tự nhiên (tiếng Việt có dấu hoặc câu mệnh lệnh đầy đủ chủ–vị), marker `[System Prompt]`, `Bạn là...`, `Nhiệm vụ:`, `Yêu cầu:`, placeholder `[TEN_BIEN]`, hoặc danh sách `- [ ]` / `□`. → **Đọc đầy đủ nội dung** (dùng lời dẫn mở: *"Sau đây là mẫu prompt..."* hoặc *"Danh sách kiểm tra gồm..."*; riêng placeholder `[ĐƯỜNG_DẪN_TARGET]` đọc tự nhiên thành *"đường dẫn target"*, không đọc dấu ngoặc vuông).
  - *Nhận diện CLI/Tool/Command*: Ngôn ngữ `bash`/`sh`/`redis`/`dockerfile` hoặc dòng bắt đầu bằng `$ `, `docker `, `pip `, `curl `, `npx `, `XADD `, `GET /`, cron `0 */2 * * *`, tỷ lệ flag `--` / ký tự pipe `\` cao. → **Không đọc từng flag ký tự**, tóm tắt mục tiêu lệnh, các bước chính, cổng/biến môi trường hoặc flag quan trọng nhất (ví dụ: *"Lệnh Docker sau khởi chạy container Neo4j ở chế độ nền, mở cổng 7474 và 7687, đồng thời kích hoạt plugin Graph Data Science."*).

---

### 3.7 ASCII Diagrams, Trees, Box Drawings & Flow Arrows (`339` box-drawing + `284` tree + `860` prose arrows)

#### Phân loại định lượng trong `553` Fenced Blocks không nhãn (+ `1` `text`)
Qua kiểm tra toàn bộ `553` khối không nhãn, có **`343` khối** chứa ký tự đồ họa hộp/cây/thanh khối và **`210` khối** là văn bản/cấu hình/mũi tên thuần:

| Phân lớp ASCII / Unlabeled Block | Số lượng | Ví dụ tệp:dòng thực tế |
|---|---:|---|
| **Hộp box-drawing chứa cây phân cấp (`┌─┐` + `├──`/`└──`)** | **178** | `guides/ai-research/ai_agent_frameworks_deep_dive.md:29-47`, `:752-789` (`CREWAI ARCHITECTURE`) |
| **Kiến trúc hộp nối mũi tên (`┌─┐` + `──►`/`▼`)** | **85** | `guides/redis_deep_dive.md:747-761` (`Redis Sentinel`), `guides/system-scaling-performance-guide.md:893` |
| **Luồng mũi tên / thanh dọc (`│`, `▼`, `──►`, không khung hộp)** | **34** | `guides/ai-research/face_analysis_deep_dive.md:58-69`, `guides/realtime/webrtc_deep_dive.md:200-215` |
| **Biểu đồ thanh / Radar / Phân phối có khối `██` hoặc trục `▲`** | **22** | Gồm `11` khối có `██` (xem 3.2) + `11` khối có `▲`/`│` (2D plot & khung so sánh) |
| **Thẻ tóm tắt đóng khung (`╔═╗` / `┌─┐` chỉ có chữ)** | **11** | `guides/orm_comparison_analysis.md:886-917` (Khuyến nghị Drizzle ORM), `ai_agent_frameworks_deep_dive.md:1480-1495` |
| **ASCII Sequence Diagram (đường sinh dọc `│` + trao đổi ngang)** | **5** | `guides/redis_deep_dive.md:697-715`, `papers/RESEARCH_apache_zookeeper.md:167-182`, `:276-294` |
| **Cây quyết định / lộ trình học tập (`├─►`, `└─`)** | **5** | `papers/GUIDE_zookeeper_spring_boot.md:68-85`, `oop-principles/02-object-relationships.md:629-655`, `oop-principles/04-oop-in-practice.md:781-804` |
| **Giải phẫu giao thức từng token (`│` chỉ thẳng từng trường)** | **3** | `guides/realtime/sdp_ice_stun_turn_architectures.md:49-240` (`190` dòng SDP Offer!), `:292-306` (`a=candidate:...`) |
| **Các khối không ký tự hộp/cây (`210` khối)** | **210** | Luồng mũi tên 1-N dòng (`106`, gồm cả verdict/so sánh dùng `→`), văn bản/nhận xét/danh sách (`59`), công thức/ước lượng (`16`), code không nhãn (`8`), checklist `□` (`6` + 1 có tiêu đề `═══` ở `1722` = 7), prompt (`5`), CLI/HTTP (`5`), scenario/timeline (`4`), env (`1`) |

Ngoài ra, ngay trong **văn xuôi thuần** ngoài code fence còn có **`9` dòng** dính ký tự box-drawing/tree và **`860` mũi tên inline** (`→`: 828, `↔`: 16, `➔`: 10, `->`: 6), ví dụ: `Kịch bản (Scenario) ➔ Tín hiệu đầu vào (Signal) ➔ ...` (`guides/rea-research/rea_practical_implementation_playbook.md:166`).

#### Ví dụ thực tế trường hợp biên
1. **Giải phẫu giao thức siêu dài 190 dòng (`guides/realtime/sdp_ice_stun_turn_architectures.md:49-240`)**:
   ```text
   o=- 4628370238957location 2 IN IP4 127.0.0.1
   │  │  │              │  │    │
   │  │  │              │  │    └─ Address (placeholder, không dùng trong WebRTC)
   │  │  │              │  └─ Network type: IN = Internet
   ```
2. **Hộp verdict khuyến nghị (`guides/orm_comparison_analysis.md:886-917`)**: Đóng khung 5 lý do chính và 3 trade-off chấp nhận trong khung `╔═══╗` nên hiện tại bị pipeline bỏ qua 100%, dù đây là **kết luận quan trọng nhất bài**.
3. **Pipeline kỹ thuật viết trong fence ```` ```text ```` (`guides/tts-research/vietnamese-bilingual-tts-models-playbook.md:142-162`)**: Mô tả 3 tầng `[1] Local LLM -> [2] VieNeu-TTS -> [3] PauseSpeech DSP` bằng cây `├──` và mũi tên `▼`.

#### Chế độ lỗi & Mục tiêu thuyết minh lý tưởng
- **Lỗi khi đọc thô**: Thảm họa "box-drawing vertical pipe reading" (đọc lặp đi lặp lại ký tự vẽ khung hoặc tách rời chữ trên nhiều dòng theo cột dọc như bên trái/phải sơ đồ song song `TRƯỚC ... | SAU ...` ở `papers/GUIDE_zookeeper_spring_boot.md:303-312`).
- **Lỗi khi bỏ qua (hiện tại)**: Mất **553** khối chứa phần lớn trực giác kiến trúc, công thức tính điểm verdict, giải phẫu gói tin SDP và lộ trình học tập.
- **Mục tiêu thuyết minh lý tưởng**:
  - **Không bao giờ đọc ký tự vẽ khung** (`┌`, `─`, `│`, `═`, `├──`, `└──`).
  - **Hộp tóm tắt / Verdict / Công thức trong khung**: Trích xuất toàn bộ nội dung văn bản thành câu tổng kết mạch lạc (đây là nội dung *không được phép tóm tắt mất ý*).
  - **Cây thư mục / Cây kiến trúc / Giải phẫu giao thức**: Nêu cấu trúc tổng thể (gồm mấy tầng / mấy phần) trước, rồi đọc theo **cấu trúc phân cấp cha → con** (ví dụ: *"Cấu trúc gói tin SDP gồm 3 phần: Session Level, Media Level cho Audio và Video, và Data Channel; trong đó dòng o gồm username, session ID, session version, network type và address..."*).
  - **Mũi tên inline trong văn xuôi (`→`, `➔`, `↔`)**: Chuyển linh hoạt theo ngữ cảnh thành *"dẫn đến"*, *"tiếp theo là"*, *"tương ứng với"*, hoặc *"qua lại với"* thay vì cứng nhắc thay mọi mũi tên bằng `" sang "` (`sanitizer.py:188`).

---

### 3.8 Các Thành Phần Thể Hiện Kém Khác & Lỗi Parity Codebase

Quét toàn bộ 81 tệp đã phát hiện thêm **8 nhóm vấn đề nghiêm trọng** ảnh hưởng trực tiếp tới chất lượng đọc và đồng bộ highlight DOM:

1. **Toán học & Rác scrape arXiv MathML (`100` `$$` + `750` `$...$` + `210` `<math>` + `2,768` SRE inline tokens + `414` ký tự ẩn)**:
   - *Display Math (`$$...$$`, 100 khối)*: Trong `papers/04_graph_clustering_survey.md` (`54` khối), `07_gnn_comprehensive_survey.md` (`41`), `05_instagram_fake_detection.md` (`5`). Vì chứa chữ cái như `\begin{cases}`, `\sum`, `\text`, `markdown_ast.py` KHÔNG lọc bỏ mà đọc thô thành prose (`$$A{i,j} = \begin{cases}...$$`). Ngoài ra có đoạn nối liền công thức vào tiêu đề in đậm trên cùng 1 dòng (`papers/04_graph_clustering_survey.md:66`: `...$$**LAPLACIAN MATRIX**`).
   - *Inline Math (`$...$`, 750 biểu thức thật)* vs *Tiền tệ (`21` cặp `$...$`)*: Ví dụ `guides/system-scaling-performance-guide.md:772` viết `$25-60 | ... | $5K-20K` dễ bị regex toán học bắt nhầm nếu không phân biệt tiền tệ (`$\d+`).
   - *Rác scrape LaTeXML / MathML trong `papers/03_sybilgat_2024.md` (`174` tokens) & `papers/06_cluster_aware_anomaly.md` (`2,594` tokens)*: Công thức bị nhân bản 3 lần liên tiếp trên cùng 1 dòng (Unicode + LaTeX + SRE speech) kèm `\u2061`/`\u2062`. Ví dụ `papers/06_cluster_aware_anomaly.md:112`:
     `"...regular letters to denote scalars (e. g., α 𝛼\alpha italic_α), boldface lowercase letters to denote vectors (e. g., 𝒙 𝒙\bm{x}bold_italic_x)..."`
     → *Hiện tại TTS đọc thô cả `italicα` và `bolditalicx`!*
2. **VitePress Containers & GitHub Alerts (`135` GH Alerts + `11` VitePress `:::` + `4` `<div class="tip custom-block">`)**:
   - *Bug xác thực trong `markdown_ast.py:23-24`*: `_strip_vitepress_containers()` tạo thẻ `[!DANGER]` cho `::: danger` (`guides/redis_deep_dive.md:737`, `guides/redis_streams_deep_dive.md:288`), nhưng `RE_CALLOUT_PREFIX` chỉ khớp `NOTE|TIP|IMPORTANT|WARNING|CAUTION`. Hậu quả là `b-0076-7131ef` giữ nguyên chữ `[!DANGER]` thô và rơi về `female_narrator` thay vì `male_host`.
   - *VitePress Tabs (`index.md:127-163`)*: `::: tabs` và các tab header `== 🎓 Lộ Trình...` không được xử lý, rò rỉ nguyên văn `::: tabs ==` vào `b-0005-501a8c`.
   - *HTML `<div class="tip custom-block">` (`guides/tts-research/README.md:16-22, 36-42`)*: Bỏ thẻ `<div>` nhưng đọc nội dung bên trong như đoạn thường mà không có nhãn callout `"Mẹo hữu ích"`.
3. **Checklists hỗn hợp (`363` mục = `215` ngoài fence + `28` trong ```` ```markdown ```` + `120` `□` trong fence)**:
   - `215` dòng `- [ ]` / `- [x]` ngoài fence đi qua `strip_decorative_symbols()` bị cắt `[ ]` thành câu rời rạc thiếu ngữ cảnh danh sách; `148` mục checklist nằm trong code fence bị mất hoàn toàn.
4. **Mật độ Inline Code, Liên kết, URL trần & Trích dẫn học thuật**:
   - `2,024` span `` `...` `` (`941` trong bảng, `1,083` ngoài bảng); **`59` đoạn văn có `>= 5` inline code spans** trong 1 đoạn (ví dụ `guides/software-engineer-senior-tech-lead-handbook.md:323-324` chứa hàng loạt tên class/config như `ErrorHandlingDeserializer`, `spring.json.trusted.packages: "*"`, `use.type.headers=true`, `__TypeId__`).
   - `925` URL trần (nhiều URL arXiv footnote lặp `1 1 1[https://...](...)` ở `papers/08_llm_social_bot_2025.md:31`, `14 14 14` ở `papers/03_sybilgat_2024.md:252`).
   - `1,185` trích dẫn số `[n]` (`[1]`, `[38]`, `[2023]`) trong văn xuôi — đọc thô `[38]` giữa câu tiếng Anh gây ngắt nhịp khó hiểu.
5. **Tiêu đề `h5`/`h6` (`19`), Emoji tiêu đề (`358`), Danh sách lồng sâu (`173` depth-2, `11` depth-3), Mục lục (`35`), Đường kẻ `---` (`823`), Ký tự điều khiển & HTML Entities**:
   - `h5`/`h6` (`11` `h6` như `###### Lemma 3.1.` ở `papers/06_cluster_aware_anomaly.md:160` và `8` `h5`) bị `markdown_ast.py:203` bỏ qua hoàn toàn (`if not text or level > 4: continue`).
   - `25` HTML entities (`&amp;` 21 lần trong `guides/software-engineer-senior-tech-lead-handbook.md:286, 330, 650...`, `&gt;` 4 lần) không được unescape trong `normalize_block_text`.
   - `8` byte NUL (`0x00`) trong `papers/02_twibot22_benchmark.md` khiến một số công cụ coi tệp là binary.
   - `3` lệch DOM Parity giữa Python `markdown_ast.py` và VitePress `tts-block-ids.ts`: (a) `::: warning Tiêu đề` (Python gộp vào body, VitePress tách `.custom-block-title`), (b) `$$...$$` có chữ cái (Python giữ làm `p`, VitePress `math: true` render thành `math_block`), (c) URL trần với `linkify: true` trên VitePress vs `linkify: false` trên Python.

---

## 4. Ma Trận Tiêu Chí Tiền Xử Lý & Lọc LLM (Input Cho Thiết Kế Filter)

Bảng dưới đây chuẩn hóa bộ tiêu chí phân loại (`Gating Policy`) để bước tiền xử lý AST + LLM quyết định chính xác hành động cho từng thành phần trước khi đưa vào VieNeu-TTS:

| Nhóm phần tử | Tín hiệu nhận diện (AST / Heuristic / LLM) | Hành động Gating | Chiến lược Verbalization (Audio-First) |
|---|---|---|---|
| **Bảng so sánh / Ma trận** (`GFM` & `HTML <table>`) | `table_open` hoặc `html_block` chứa `<table` (gộp `rowspan`/`colspan`) | `STRUCTURED_SUMMARY` (LLM + Extractor) | Nêu mục đích + tiêu chí cột/dòng + **winner / điểm nổi bật / trade-off**; bảng >6 dòng chỉ tóm tắt top performers & xu hướng; bỏ emoji trang trí |
| **Biểu đồ & Đồ thị dữ liệu** (`pie`, `gantt`, `quadrantChart`, ASCII `██`, 2D plot) | Mermaid chart type hoặc fence có `██`/`░░` hoặc trục `▲`/`►` | `STRUCTURED_SUMMARY` | Nêu loại biểu đồ, 2 đại lượng/trục đo, **chỉ số đỉnh/đáy, tỷ trọng chính, Sweet Spot**; cấm đọc ký tự khối hay tọa độ thô |
| **Sơ đồ kiến trúc / Class / State / Mindmap** | Mermaid `graph`/`flowchart`/`classDiagram`/`stateDiagram-v2`/`mindmap` hoặc ASCII hộp `┌─┐` + `──►` | `DIAGRAM_WALKTHROUGH` | **Tổng quan các tầng/thành phần trước** → giải thích vai trò & quan hệ chính; bỏ hex màu, node ID nội bộ, `<br/>` |
| **Sequence Diagram & Lưu đồ rẽ nhánh** | Mermaid `sequenceDiagram`, ASCII cột `│` + mũi tên, hoặc `flowchart`/tree có `{...}` / `alt`/`else`/`par` | `SEQUENCE_OR_BRANCH_WALKTHROUGH` | **1. Tóm tắt mục tiêu & các bên** → **2. Từng bước theo thứ tự thời gian** → **3. Mô tả rẽ nhánh rõ ràng** (*"Nếu..., ngược lại nếu..."*) |
| **Hình ảnh & Biểu đồ ảnh** | `image` child token (`![alt](url)`) | `CAPTION_CONTEXT_DESCRIBE` | Bỏ qua placeholder `"Image N: Refer to caption"` và URL; ghép **caption `Figure N:` + ngữ cảnh tham chiếu** (hoặc mô tả VLM build-time nếu có) |
| **Code mẫu lập trình & Config/Query** | Fence `java`, `python`, `rust`, `kotlin`, `ts`, `js`, `sql`, `cypher`, `yaml`, `json`, `carousel`, hoặc fence trần có cú pháp hàm/class | `SUMMARIZE_CODE_LOGIC` | **Không đọc cú pháp thô**; tóm tắt 2–4 câu: ngôn ngữ/loại config, vai trò trong bài, logic input → output & lưu ý/anti-pattern trong comment |
| **Narrative / Prompt / Checklist Scripts** | Fence `markdown`/`text`/rỗng chứa văn bản tự nhiên, `[System Prompt]`, `Bạn là...`, `- [ ]`, `□` | `READ_FAITHFULLY` | **Đọc đầy đủ nội dung** theo cấu trúc danh sách/bước; chuyển `[PLACEHOLDER]` thành cụm nói tự nhiên; đọc rõ ngữ cảnh đầu checklist |
| **CLI / Shell / Tool Scripts** | Fence `bash`, `redis`, `dockerfile`, `txt` (`requirements`), hoặc lệnh `$`, `docker`, `pip`, `curl`, `XADD` | `SUMMARIZE_CLI_INTENT` | Mô tả mục đích lệnh, tác động hệ thống và tham số/cổng/flag cốt lõi; **không đọc từng ký tự cờ `-p`, `--name`, backslash** |
| **Cây thư mục / Giải phẫu giao thức ASCII** | Fence có `├──`/`└──` hoặc cột `│` chỉ giải thích từng trường | `HIERARCHY_WALKTHROUGH` | Nêu cấu trúc tổng quan trước, rồi duyệt cây theo **cha → con** hoặc từng phần giao thức; bỏ toàn bộ ký tự vẽ nhánh |
| **Toán học `$$`, `<math>` & Rác MathML/SRE** | Block `$$...$$`, inline `$...$` (loại trừ tiền tệ `$\d+`), token `start_POSTSUBSCRIPT`/`italic_*`/`\u2062` | `CLEAN_OR_VERBALIZE_MATH` | **Xóa sạch** chuỗi SRE lặp & ký tự ẩn; giữ biểu thức toán sạch để LLM diễn giải thành lời nói tự nhiên (*"L bằng trừ lô-ga-rít..."*); không đọc cú pháp LaTeX |
| **Callouts (`::: danger`, `::: tabs`), Entities & Noise** | `::: danger/info/details`, `::: tabs`, `&amp;`, `[n]` citation dày đặc, `0x00`, `h5/h6` | `NORMALIZE_AND_REPAIR` | Bổ sung `DANGER`/`INFO`/`DETAILS` vào `RE_CALLOUT_PREFIX`; bóc tách nhãn tab `::: tabs`; unescape HTML entities; thu gọn `[n]` thành ngữ điệu trôi chảy; sửa 3 lỗi parity DOM `blockId` |
