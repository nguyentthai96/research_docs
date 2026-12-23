# Web Research: SOTA Standards & Cognitive-Load Engineering for Rich Technical Content TTS Narration

**Scope:** External standards, academic HCI/NLP research, and commercial document-to-audio systems governing how non-linear and syntax-heavy technical elements (tables, charts, diagrams, sequence/branching flows, images, code samples, narrative vs. CLI scripts, ASCII trees, math, and callouts) should be filtered, classified, and narrated for an **offline-capable bilingual (Vietnamese + English) linear technical-article TTS pipeline**.

---

## 1. Executive Summary & Core Paradigm Shift

A foundational finding across accessibility and cognitive psychology literature is the sharp structural gap between **interactive screen-reader navigation** and **linear non-interactive audio narration (TTS / podcasts / talking books)**:

1. **Interactive Screen Readers vs. Linear TTS:** W3C WAI and DIAGRAM Center standards traditionally assume an interactive user pressing arrow keys or heading shortcuts to traverse a semantic `<table>` cell-by-cell or drill into an Olli tree (`Vis` group, MIT). In a **linear audio stream** (like a narrated technical article or podcast), the listener has **no spatial cursor and no random-access hotkeys** during passive listening. Linearizing a 2D table cell-by-cell or a code block line-by-line into continuous speech destroys relational anchors.
2. **The Transient Information Bottleneck:** Under **Sweller’s Transient Information Principle** (Cambridge Handbook of Multimedia Learning), spoken text vanishes immediately upon utterance. Unlike permanent visual text that readers can re-scan, long or structurally dense spoken streams force working memory to retain early parameters while decoding new tokens, causing severe extraneous cognitive load.
3. **Strict $4 \pm 1$ Working-Memory Ceiling:** **Cowan (2001, 2010)** established that unassisted central working memory holds roughly **$4 \pm 1$ chunks** (tighter than Miller’s $7 \pm 2$) and decays within seconds without rehearsal. Every ungrouped column value, nested bracket, or flag syntax token consumes one of those 4 slots.
4. **Semantic Priority ("Overview First, Gist Before Granularity"):** **Lundgard & Satyanarayan (2021)** and **VoxLens (Sharif et al.)** demonstrate that blind and low-vision (BLV) listeners prioritize **perceptual trends/takeaways (Level 3)** and **key statistical extrema/comparisons (Level 2)** over exhaustive low-level structural inventories (Level 1), while treating ungrounded external commentary (Level 4) with skepticism.
5. **LLM Hallucination Risk in Structured-to-Text:** ACL/EMNLP benchmarks (**LogicNLG**, **StructText**, **SCOPE**) show that LLMs frequently fabricate numbers, invert row-column attributes, or fail arithmetic reasoning when summarizing tables/charts—requiring deterministic numeric grounding and pre-computation checks before TTS synthesis.

---

## 2. Iterative Search Methodology & Verified Source Registry

### 2.1 Search Iterations Log (5 Iterations, 21 Queries)

| Iteration | Focus Area | Search Queries Executed | Key Yield / Refinement Trigger |
|---|---|---|---|
| **Iteration 1** (Baseline Standards & Code/Chart Foundations) | Accessibility standards, math engines, chart/table NLG, code navigation | 1. `"Diagram Center" "Image Description Guidelines" tables graphs diagrams flowcharts audio`<br>2. `"DAISY Consortium" OR "W3C WAI" accessible tables diagrams MathSpeak "Speech Rule Engine" TTS audio`<br>3. `"Chart-to-Text" OR "Table-to-Text" OR "Mermaid" diagram narration LLM screen reader cognitive load`<br>4. `"StructJumper" OR "code summarization" screen reader audio blind developers LLM code to speech` | Established DIAGRAM Center general-to-specific rules, SRE/MathSpeak, Mermaid text-to-HTML/list bridging, and StructJumper/AudioHighlight lineage. Triggered deeper search into commercial TTS tools and empirical cognitive-load models. |
| **Iteration 2** (Commercial Systems & HCI Frameworks) | NotebookLM, ElevenReader, Speechify, ASCII/flowcharts, VoxLens, CodeTalk | 5. `"NotebookLM" "Audio Overviews" OR "ElevenLabs Reader" OR "Speechify" tables code diagrams skipping summarizing TTS`<br>6. `screen reader "ASCII art" OR "sequence diagram" OR "flowchart" verbalization blind accessibility CHI ASSETS paper`<br>7. `"VoxLens" OR "Chart-to-Text" OR "Table-to-Text" screen reader cognitive load "gist" OR "overview first" CHI ASSETS`<br>8. `"CodeTalk" OR "AudioHighlight" OR "StructJumper" blind developers code reading syntax audio cognitive load` | Identified exact failure modes of verbatim readers (Speechify/ElevenReader) vs. podcast summarizers (NotebookLM), MIT Olli's **SND Framework**, and CHI/ASSETS findings on ASCII punctuation traps. Triggered deep search on theoretical cognitive models and exact ordering rules. |
| **Iteration 3** (Theoretical Models, Math & Sequence Order) | Semantic levels, ClearSpeak vs MathSpeak, CLT transient effect, CLI/trees, UML order | 9. `"Lundgard" "Satyanarayan" "four-level" visualization accessibility semantic content alt text chart description`<br>10. `"ClearSpeak" "MathSpeak" "Speech Rule Engine" rules mathematics audio accessibility comparison`<br>11. `"transient information effect" cognitive load audio spoken text working memory Sweller chunking`<br>12. `technical audiobooks OR "screen reader" "directory tree" OR "ASCII" OR "command line" OR "code blocks" narration guidelines`<br>13. `"UML" OR "sequence diagram" OR "flowchart" audio description blind accessibility verbalization narrative order` | Retrieved Lundgard & Satyanarayan 4-level taxonomy, ClearSpeak vs. MathSpeak verbosity tradeoff, Sweller transient information effect, CLI flag pausing & directory tree depth phrasing, and UML top-to-bottom + fragment bracketing rules. Triggered verification of LLM hallucination literature and W3C rules. |
| **Iteration 4** (W3C Specs, Hallucination Guards & LLM Preprocessing) | W3C tutorials, ACL/EMNLP faithfulness, Diagrammar/ChartA11y, Markdown-to-TTS | 14. `site:w3.org/WAI/tutorials/ "complex images" OR "tables" caption summary text alternative`<br>15. `"Table-to-Text" OR "Chart-to-Text" LLM hallucination faithfulness numeric error ACL EMNLP arxiv`<br>16. `"Diagrammar" OR "Olli" OR "AltGosling" OR "ChartA11y" OR "Diagram Center" flowchart "decision" verbalization accessibility`<br>17. `LLM "text normalization" OR "markdown" preprocessing TTS "code block" OR "CLI" OR "callouts" OR "admonitions" screen reader` | Surfaced W3C two-part complex image alternatives and non-duplicative `<caption>` vs. summary rules; taxonomized table-to-text extractive/calculation/rounding hallucinations; gathered Markdown-to-SSML/TTS preprocessing patterns. |
| **Iteration 5** (Primary Docs, Admonitions & Working Memory Limits) | Official ElevenReader/NotebookLM docs, Poet examples, admonitions/URLs/YAML, Cowan 4-chunk rule | 18. `site:elevenlabs.io OR site:blog.google "Reader" OR "Audio Overviews" tables OR code OR diagrams OR footnotes skipping`<br>19. `site:poet.bornaccessible.org OR site:diagramcenter.org "Flowcharts" OR "Tables" OR "Graphs" guidelines example description`<br>20. `"screen reader" OR "TTS" markdown "callouts" OR "admonitions" OR "badges" OR "URLs" OR "YAML" accessibility normalization`<br>21. `"Working Memory" Cowan "4 chunks" OR Miller "7 plus or minus 2" auditory narration spoken technical instructions cognitive load` | Confirmed official ElevenReader limitations on tables/slides/equations, Poet concrete examples, ARIA `role="note"` / hidden prefix rules for admonitions, YAML stripping, and Cowan's $4 \pm 1$ auditory working memory limit. |

### 2.2 Verified Source Registry (24 Unique Canonical URLs)

All URLs below were resolved from search grounding redirects and verified directly via HTTP status/title inspection (excluding broken or bot-gated URLs).

| ID | Canonical Source Title / Organization | Verified URL | Primary Evidence Contributed |
|---|---|---|---|
| **S1** | DIAGRAM Center / Benetech — *Poet Image Description: How to Describe* | https://poet.diagramcenter.org/how.html | Core 4 rules (Context is Key, General to Specific, Objectivity, Conciseness); guidelines for graphs, tables, diagrams, flowcharts, and sonification/math. |
| **S2** | DIAGRAM Center / Benetech — *Poet Image Description: When to Describe* | https://poet.diagramcenter.org/when.html | Decision criteria for when images/diagrams require description vs. decorative/contextually redundant omission; Diagrammar background. |
| **S3** | W3C Web Accessibility Initiative (WAI) — *Tables: Caption & Summary* | https://www.w3.org/WAI/tutorials/tables/caption-summary/ | Distinction between concise topic `<caption>` and structural layout summary for complex tables; non-duplication rule. |
| **S4** | DAISY Consortium — *Math Accessibility Project* | https://daisy.org/activities/projects/math-accessibility/ | Semantic math encoding (MathML) & synchronized text/TTS architecture for STEM digital talking books. |
| **S5** | Speech Rule Engine (SRE) — *Project Site* | https://speechruleengine.org/ | Semantic tree parsing of XML/MathML/LaTeX into localized natural speech using rule sets (MathSpeak, ClearSpeak). |
| **S6** | Speech Rule Engine (SRE) — *GitHub Repository* | https://github.com/speech-rule-engine/speech-rule-engine | Open-source architecture for translating structured XML/math trees into spoken strings across languages. |
| **S7** | Educational Testing Service (ETS) — *ClearSpeak Evaluation Report (2016)* | https://www.ets.org/research/policy_research_reports/publications/report/2016/jwog.html | Natural, conversational ClearSpeak math reading style vs. strict structural delimiters; customizable preferences reducing learner cognitive load. |
| **S8** | Lundgard & Satyanarayan (MIT CSAIL, IEEE TVCG) — *Accessible Visualization via Natural Language Descriptions* | https://arxiv.org/abs/2110.04406 | Four-Level Semantic Model (L1 Construction, L2 Statistics, L3 Perceptual Trends, L4 Domain Context); BLV preference for L2/L3 and caution on L4. |
| **S9** | MIT Visualization Group — *Vis Text Model Project Page* | https://vis.csail.mit.edu/pubs/vis-text-model/ | Companion summary and empirical findings for Lundgard & Satyanarayan's semantic content hierarchy. |
| **S10** | MIT Visualization Group — *Rich Screen Reader Experiences for Accessible Data Visualization (Olli)* | https://vis.mit.edu/pubs/rich-screen-reader-vis-experiences/ | **SND Framework** (Structure, Navigation, Description): hierarchical grouping and dynamically scaled verbosity to avoid "wall of text". |
| **S11** | *ChartA11y: Designing Accessible Touch Experiences of Visualizations with Blind Smartphone Users* | https://arxiv.org/html/2410.20545 | Semantic Navigation Framework (SNF) and multimodal chart breakdown for BLV comprehension. |
| **S12** | Baker, Milne & Ladner (CHI) — *StructJumper* | https://milnel2.github.io/files/StructJumper.pdf | Hierarchical tree representation of code nesting (classes/methods/control flow) to solve blind developers' linear skimming bottleneck. |
| **S13** | University of Cambridge Computer Lab — *Technical Report UCAM-CL-TR-591* | https://www.cst.cam.ac.uk/techreports/UCAM-CL-TR-591.pdf | Non-visual structural/diagram accessibility and pitfalls of character-by-character ASCII reading. |
| **S14** | *Systems for Scaling Accessibility Efforts in Large Computing Courses* (2025) | https://arxiv.org/html/2510.25964v1 | Automated remediation workflows for computing materials, diagrams, and code accessibility at scale. |
| **S15** | *StructText: A Synthetic Table-to-Text Approach for Benchmark Generation with Multi-Dimensional Evaluation* (2025) | https://arxiv.org/abs/2507.21340 | Multi-dimensional evaluation (factuality, numeric/temporal accuracy) and LLM-as-judge error rubrics for table-to-text. |
| **S16** | *SCOPE: A Self-supervised Framework for Improving Faithfulness in Conditional Text Generation* (2025) | https://arxiv.org/abs/2502.13674 | Contrastive/preference alignment to curb unfaithful numeric and structural hallucinations in data-to-text. |
| **S17** | Chen et al. (ACL 2021) — *LogicNLG* (ACL Anthology) | https://aclanthology.org/2021.acl-long.115.pdf | Taxonomy of logical & calculation/reasoning errors when models perform comparisons, ratios, or extrema over tables. |
| **S18** | Sweller et al. — *The Transient Information Principle in Multimedia Learning (Ch. 21)*, Cambridge Handbook | https://www.cambridge.org/core/books/cambridge-handbook-of-multimedia-learning/transient-information-principle-in-multimedia-learning/670D96C3B9520320CE558AA855A49EE9 | Cognitive Load Theory evidence showing long/complex spoken streams disappear faster than working memory can integrate them; segmentation countermeasure. |
| **S19** | Cowan, N. (2001) — *The magical number 4 in short-term memory* (PubMed) | https://pubmed.ncbi.nlm.nih.gov/11515286/ | Empirical $4 \pm 1$ chunk ceiling of central working memory when rehearsal and visual rescanning are prevented. |
| **S20** | Cowan, N. (2010) — *The Magical Mystery Four* (PMC) | https://pmc.ncbi.nlm.nih.gov/articles/PMC2864034/ | Mechanisms of chunking and capacity limits in working memory processing. |
| **S21** | Google Gemini Notebook Help — *Generate Audio Overviews* | https://support.google.com/gemininotebook/answer/16212820?hl=en | Official behavior of NotebookLM Audio Overviews: conversational conceptual synthesis rather than verbatim technical readout. |
| **S22** | ElevenLabs Docs — *How to turn study notes into audio* & *How to listen to lecture notes and slides* | https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-turn-study-notes-into-audio <br> https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-listen-to-lecture-notes-and-slides | Official documentation confirming verbatim TTS struggles on tables, equations, code formatting, embedded image text, and lecture-slide visuals. |
| **S23** | Albritton Analytics — *Admonitions (MkDocs Material Guide)* | https://albrittonanalytics.com/features/admonitions/ | Markdown admonition/callout structural semantics (`note`, `warning`, `tip`) and ARIA `role="note"` accessibility mapping. |
| **S24** | GitHub Awesome Copilot — *Markdown Accessibility Assistant* | https://github.com/github/awesome-copilot/blob/main/agents/markdown-accessibility-assistant.agent.md | Practical rules against generic link text (`"click here"`), unreadable raw URLs, and inaccessible Markdown structures. |

*Additional Search-Grounded References (observed in `search_web` summaries; direct endpoints returned 403/429/abstract-only during automated checks):* W3C WAI Complex Images Tutorial (two-part short + long description), Microsoft Research **CodeTalk** (IDE speech/audio error & hierarchy cues), **AudioHighlight** (Armaly & Rodeghero — HTML heading injection for code skimming), **VoxLens** (Sharif et al. — gist-first + voice Q&A + sonification), and ACL 2026 Chart-to-Text (`aclanthology.org/2026.nlp4pi-1.24.pdf`).

---

## 3. Comparative Evaluation of Standards, Tools & Research Paradigms

### 3.1 Accessibility & Verbalization Standards

| Standard / Framework | Primary Assumption | Pros for Technical Audio | Cons / Gaps for Linear Bilingual TTS | Fit Score for `research_docs` |
|---|---|---|---|---|
| **DIAGRAM Center / Poet Guidelines** ([S1](https://poet.diagramcenter.org/how.html), [S2](https://poet.diagramcenter.org/when.html)) | Static image descriptions written for print-disabled learners | Strong **general-to-specific** discipline; explicit rules for graphs (axes/units/trends), flowcharts (start/decisions/loops), and objective tone | Recommends HTML `<table>` conversion for tables instead of linear prose; silent on code/CLI blocks and bilingual code-switching | **High** (core blueprint for charts, images, flowcharts) |
| **W3C WAI Tutorials** ([S3](https://www.w3.org/WAI/tutorials/tables/caption-summary/)) | Interactive browser + screen reader (`NVDA`/`JAWS`/`VoiceOver`) | Clear separation of concise topic (`<caption>`) vs. structural guide (`summary`); two-part short/long alt text avoids bloating inline reading | Assumes random-access table-mode navigation; ineffective unmodified in a passive audio podcast | **Medium-High** (adapt `caption` + `summary` into spoken intro) |
| **DAISY Consortium** ([S4](https://daisy.org/activities/projects/math-accessibility/)) | Digital talking books (EPUB 3 / SMIL text-audio sync) | Proven paradigm for **chunked navigation** synchronized with block IDs; handles MathML cleanly | Does not specify LLM-based summarization heuristics for code samples, ASCII trees, or shell commands | **High** (matches `block_id` forced-alignment paradigm) |
| **SRE: MathSpeak vs. ClearSpeak** ([S5](https://speechruleengine.org/), [S7](https://www.ets.org/research/policy_research_reports/publications/report/2016/jwog.html)) | MathML/LaTeX parsed into semantic AST | **ClearSpeak** eliminates noisy `"start/end fraction"` tags; **MathSpeak** prevents structural ambiguity in nested expressions | Built primarily for Western European/Hindi locales, not native Vietnamese mathematical phrasing; MathSpeak causes high listening fatigue in prose articles | **High (Rules)** / **Low (Runtime)** — adopt ClearSpeak-style conceptual verbalization in Vietnamese |

### 3.2 SOTA Document-to-Audio Systems & Academic Pipelines

| System / Paradigm | Approach to Non-Prose Elements | Pros | Cons & Observed Failure Modes | Lesson for `research_docs` |
|---|---|---|---|---|
| **NotebookLM Audio Overviews** ([S21](https://support.google.com/gemininotebook/answer/16212820?hl=en)) | Multi-turn conversational LLM synthesis; aggressive filtering | Natural cadence; high cognitive-load protection by abstracting concepts instead of reading raw syntax | **Silent dropping:** routinely omits raw tables, exact benchmarks, code blocks, and un-interpreted visuals unless explicitly anchored in prose; sacrifices fidelity for banter | Adopt **conversational gist-first framing**, but **forbid silent dropping** of comparison winners, key metrics, or diagram flows |
| **ElevenReader / Speechify** ([S22](https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-turn-study-notes-into-audio)) | Near-verbatim TTS over extracted document text | Faithful to written prose; predictable sync with text highlight | **Catastrophic on non-prose:** tables turn into unanchored number streams; code reads `"underscore"`, `"open paren"` literally; diagrams/slide images are invisible; footnotes/headers interrupt mid-sentence | **Never pass raw Markdown/PDF blocks verbatim** to TTS; must preprocess AST blocks by semantic type first |
| **Lundgard & Satyanarayan + Olli (SND)** ([S8](https://arxiv.org/abs/2110.04406), [S10](https://vis.mit.edu/pubs/rich-screen-reader-vis-experiences/)) | 4-level semantic hierarchy + Structure-Navigation-Description tree | Empirically validated with BLV users: L3 (trends) + L2 (key stats) outperform raw L1 geometry; prevents "wall of text" | Assumes interactive drill-down (`AltGosling`/`Olli`) rather than fixed-length linear narration | Compress **L1 + L3 + selective L2** into a bounded 2–4 sentence spoken unit; suppress speculative **L4** not supported by article text |
| **StructJumper & AudioHighlight** ([S12](https://milnel2.github.io/files/StructJumper.pdf)) | AST/nesting tree view or HTML heading injection for code | Solves blind developers' inability to skim code structure; AudioHighlight improved comprehension speed & accuracy over line-by-line reading | Designed for IDE/editor navigation by active programmers, not conceptual readers listening to technical articles | Technical article listeners need **purpose + input/output + core mechanism** (functional summary), not line-by-line syntax traversal |
| **Table/Chart-to-Text + Faithfulness Guards** ([S15](https://arxiv.org/abs/2507.21340), [S16](https://arxiv.org/abs/2502.13674), [S17](https://aclanthology.org/2021.acl-long.115.pdf)) | Structured serialization + execution/token verification | Captures cross-row comparisons and standout values naturally | High risk of **extractive column-swap errors**, **invented arithmetic** (sums/deltas), and **rounding drift** | Pre-compute exact extrema/winners deterministically (or verify every spoken number against source cells) |

---

## 4. Element-by-Element Best Practices & Spoken Narrative Patterns

### 4.1 Tables (Comparison, Benchmark/Metric, Decision Matrices)
* **Evidence Base:** W3C WAI Tables ([S3](https://www.w3.org/WAI/tutorials/tables/caption-summary/)), DIAGRAM Center ([S1](https://poet.diagramcenter.org/how.html)), LogicNLG ([S17](https://aclanthology.org/2021.acl-long.115.pdf)), StructText ([S15](https://arxiv.org/abs/2507.21340)), Cowan’s 4-chunk limit ([S19](https://pubmed.ncbi.nlm.nih.gov/11515286/)).
* **Pros/Cons of Approaches:**
  * *Cell-by-cell linear reading:* Zero hallucination, **catastrophic cognitive overload**—after 3–4 cells, listeners forget which column header maps to which metric.
  * *Pure high-level summary (NotebookLM style):* Low load, but **drops critical winning metrics** and exact criteria that technical readers actually want.
  * *Structured Criteria $\rightarrow$ Grouped Comparison $\rightarrow$ Standout Winners (Recommended):* Balances Cowan’s working-memory limit with high information density.
* **Spoken Pattern:**
  1. **Frame Dimensions & Criteria (1 sentence):** State what items (rows) are compared across which criteria (columns).
  2. **Synthesize Standout / Winning Results (1–2 sentences):** Lead with the winner(s) or dominant tradeoff, grounding exact numbers/units (e.g., *"X leads on latency at 12 milliseconds, while Y achieves the highest accuracy at 94 percent"*).
  3. **Group Non-Winning / Secondary Rows (1–2 sentences):** Cluster remaining rows by pattern/tier rather than enumerating every cell (except tiny 2-column key-value reference tables $\le 4$ rows, which can be read cleanly as pairs).
  4. **Translate Visual Markers:** Convert `✅`/`❌`/stars/emojis into explicit spoken terms (*"hỗ trợ đầy đủ"*, *"không hỗ trợ"*, *"được khuyến nghị"*).

### 4.2 Charts & Data Visualizations
* **Evidence Base:** DIAGRAM Center Graphs ([S1](https://poet.diagramcenter.org/how.html)), Lundgard & Satyanarayan ([S8](https://arxiv.org/abs/2110.04406)), VoxLens, ChartA11y ([S11](https://arxiv.org/html/2410.20545)).
* **Spoken Pattern (L1 $\rightarrow$ L3 $\rightarrow$ L2, avoiding L4 speculation):**
  1. **L1 Anchor (brief):** State chart type, title/subject, and axis variables with units (e.g., *"Biểu đồ đường thể hiện độ trễ theo kích thước batch từ 1 đến 64"*). Omit purely decorative styling (bar colors, gridline spacing) unless encoding a series.
  2. **L3 Overall Trend:** State the macro shape/direction immediately (monotonic rise, plateau, sharp inflection, divergence).
  3. **L2 Key Extrema & Crossover Points:** Report peaks, troughs, winners, and crossover thresholds with exact units.

### 4.3 General Diagrams (Architecture, ERD, Concept Maps)
* **Evidence Base:** DIAGRAM Center Relational Context ([S1](https://poet.diagramcenter.org/how.html)), Olli SND ([S10](https://vis.mit.edu/pubs/rich-screen-reader-vis-experiences/)).
* **Spoken Pattern (Summary + Components + Relationships):**
  1. **Purpose & Topology Type:** Identify whether it is a layered architecture, hub-and-spoke, pipeline, or entity-relationship schema and its goal.
  2. **Main Components Grouped by Layer/Role:** Group into $\le 4$ logical zones/layers (per Cowan [S19](https://pubmed.ncbi.nlm.nih.gov/11515286/)) rather than an unordered node dump.
  3. **Primary Data/Control Relationships:** Trace major connections semantically (*"A sends requests through B to persist state in C"*), ignoring visual box shapes/colors.

### 4.4 Sequence Diagrams & Branching Flowcharts ("Tuần tự & Rẽ nhánh")
* **Evidence Base:** DIAGRAM Center Flowcharts ([S1](https://poet.diagramcenter.org/how.html)), UML Sequence & Fragment Verbalization guidelines (search synthesis across UML AD practices), Olli SND ([S10](https://vis.mit.edu/pubs/rich-screen-reader-vis-experiences/)).
* **Why Naive Linear Reading Fails:** Raw Mermaid syntax (`A->>B: auth()`, `alt valid`, `else`) or unordered edge narration scrambles temporal order and makes listeners lose track of which branch they are currently inside.
* **Spoken Pattern (Summary $\rightarrow$ Ordered Steps $\rightarrow$ Explicit Branch Bracketing):**
  1. **Global Summary & Participants:** State workflow purpose and list actors/lifelines left-to-right (sequence) or start-to-end scope (flowchart).
  2. **Chronological / Logical Main Path:** Follow vertical time top-to-bottom (sequence) or happy-path execution step-by-step using explicit **sender $\rightarrow$ action/payload $\rightarrow$ receiver** phrasing (*"Bước 1, Client gửi yêu cầu xác thực tới API Gateway..."*).
  3. **Explicit Branch & Loop Bracketing:** Before diverging, announce the decision condition/fragment explicitly, complete Branch A to its outcome, insert a short beat/pause, then verbally rewind for Branch B (*"Tại điểm kiểm tra điều kiện X, có hai nhánh: Nếu đúng, luồng đi tới Y; ngược lại nếu sai, hệ thống trả lỗi Z và quay lại bước W"*). For loops (`loop`/`retry`), explicitly state the entry condition and exit boundary.
  4. **End-State:** Close with final system state or return value.

### 4.5 Images (Markdown `<img>`, HTML `<img>`, SVGs, Missing/Weak Alt Text)
* **Evidence Base:** W3C WAI Complex Images (two-part text alternative), DIAGRAM Center *When & How to Describe* ([S1](https://poet.diagramcenter.org/how.html), [S2](https://poet.diagramcenter.org/when.html)), ElevenReader slide/image omission ([S22](https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-listen-to-lecture-notes-and-slides)).
* **Spoken Pattern:**
  * **Gate Decorative / Badge Images Out:** Shields.io badges, divider icons, and purely decorative banners add zero conceptual information and MUST be skipped ([S2](https://poet.diagramcenter.org/when.html)).
  * **Informative Photos / Screenshots / Conceptual Figures:** Read and enrich weak `alt` text/captions using surrounding section context (Context is Key). If the image is a chart/diagram rendered as PNG/SVG and no text source exists, narrate using §4.2–§4.4 patterns if multimodal captioning/metadata is available, or explicitly note its caption role cleanly without inventing unseen pixels.

### 4.6 Code Samples
* **Evidence Base:** StructJumper ([S12](https://milnel2.github.io/files/StructJumper.pdf)), CodeTalk, AudioHighlight, ElevenReader/NotebookLM code behavior ([S21](https://support.google.com/gemininotebook/answer/16212820?hl=en), [S22](https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-turn-study-notes-into-audio)), Markdown-to-TTS normalization.
* **Pros/Cons of Approaches:**
  * *Verbatim code reading:* Unintelligible syntax soup (`underscore`, `curly brace`, `semicolon`).
  * *Silent omission:* Leaves narrative prose dangling (*"As seen in the implementation below..."* followed by nothing).
  * *Functional / Characteristic Summary (Recommended):* Preserves pedagogical flow while avoiding transient syntax overload.
* **Spoken Pattern:**
  1. **Context & Language Anchor:** Name the language/format and what the snippet implements (*"Đoạn mã Python sau minh họa hàm..."*).
  2. **Key Characteristics & Purpose (2–4 sentences):** Explain inputs, core control-flow/API mechanism (naming 1–3 critical identifiers wrapped for bilingual `<en>` pronunciation), and output/side effect.
  3. **Omit Boilerplate Syntax:** Never speak imports, braces, type boilerplate, or line-by-line punctuation unless the surrounding article explicitly teaches syntax rules (e.g., regex or syntax error diagnosis).

### 4.7 Scripts: Narrative/Content Scripts vs. CLI/Tool Scripts
* **Evidence Base:** Technical audiobook / command-line narration standards (Iter 3 Q4), Markdown-to-TTS normalization (Iter 4 Q4), ElevenReader/NotebookLM behavior ([S21](https://support.google.com/gemininotebook/answer/16212820?hl=en), [S22](https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-turn-study-notes-into-audio)).
* **Critical Sub-Type Distinction (Fenced Code Blocks Are Ambiguous!):**
  In technical Markdown, fenced blocks (` ``` `, ` ```text `, ` ```markdown `, ` ```bash `, ` ```sh `) frequently contain two *opposite* classes of content:
  1. **Narrative / Content Scripts** (e.g., sample LLM system prompts, conversational roleplay scripts, email/essay templates, Socratic dialogue examples, prose quotes placed inside ` ```text ` or unlabeled fences):
     * **Treatment:** **READ FULLY** (stripped of fence delimiters and internal markdown punctuation clutter), introduced with a brief framing cue (*"Sau đây là nội dung prompt mẫu:"*). Summarizing a prompt template or dialogue script destroys the very wording the reader needs to hear!
  2. **CLI / Tool / Shell Scripts** (e.g., `bash`, `sh`, `zsh`, `powershell`, `docker`, `curl`, `git`, `pytest`, `pip`/`uv`, `make` commands, environment exports):
     * **Treatment:** **DESCRIBE MEANING, PURPOSE & KEY FLAGS/EFFECTS** rather than chanting raw slashes, hyphens, and paths.
     * *Pattern:* State the action goal, base tool/command, critical flags or arguments in plain language, and expected side effect/output (e.g., instead of reading `curl -sIL --max-time 5 -o /dev/null ...` character-by-character, narrate: *"Lệnh curl chạy ở chế độ im lặng để kiểm tra header phản hồi với thời gian chờ tối đa 5 giây và bỏ qua phần thân nội dung"*). Only speak exact short flag tokens (`--offline`, `-m`) with micro-pauses if the article explicitly teaches that flag.

### 4.8 ASCII Art, Box Drawings & Directory Trees
* **Evidence Base:** Cambridge UCAM-CL-TR-591 ([S13](https://www.cst.cam.ac.uk/techreports/UCAM-CL-TR-591.pdf)), CHI/ASSETS ASCII art trap studies, technical audiobook directory-tree guidelines.
* **Why Naive Reading Fails:** Screen readers and TTS engines voice repeated box-drawing glyphs (`├──`, `└──`, `│`, `---`, `+---+`, `===>`) literally, creating excruciating auditory static and masking hierarchy.
* **Spoken Pattern:**
  1. **Zero Glyph Reading:** Strip all box-drawing, border, and repeated separator characters (`├`, `└`, `│`, `─`, `┌`, `┐`, `─`, `|`, `+`, `=`).
  2. **Directory Trees (Main Components $\rightarrow$ Detailed Hierarchy):** Open with a 1-sentence architectural overview (*"Cấu trúc thư mục gồm thư mục gốc X chia thành hai nhánh chính..."*), then walk depth-first with explicit nesting cues (*"Bên trong thư mục `scripts` chứa...; ngang cấp ở thư mục gốc còn có..."*). If a tree exceeds ~12–15 leaf files, summarize repetitive leaf files by group while naming key entrypoints completely.
  3. **ASCII Flow / Box Diagrams:** Convert arrows/boxes into semantic flow descriptions matching §4.3 or §4.4 (components + directional flow).

### 4.9 Math & LaTeX Equations
* **Evidence Base:** DAISY Math ([S4](https://daisy.org/activities/projects/math-accessibility/)), SRE ([S5](https://speechruleengine.org/), [S6](https://github.com/speech-rule-engine/speech-rule-engine)), ETS ClearSpeak ([S7](https://www.ets.org/research/policy_research_reports/publications/report/2016/jwog.html)).
* **MathSpeak vs. ClearSpeak Tradeoff:**
  * *MathSpeak:* Explicit `"start fraction ... end fraction"`, `"superscript"` — guarantees zero structural ambiguity for complex multi-level math, but inflicts severe verbosity fatigue in conceptual articles.
  * *ClearSpeak:* Conversational phrasing (`"a over b"`, `"the quantity x plus 1 squared"`) with natural grouping pauses — far lower cognitive load for audio listeners.
* **Spoken Pattern:**
  * **Inline short symbols/variables** (`$O(n \log n)$`, `$p < 0.05$`, `$\alpha$`): Seamless ClearSpeak-style Vietnamese/English integration (*"độ phức tạp O của n log n"*, *"p nhỏ hơn 0,05"*), stripping LaTeX backslashes (`\alpha`, `\leq`, `\times`).
  * **Display Equations (`$$ ... $$`):** State what the equation computes/defines first (semantic role), read the formula in clean ClearSpeak phrasing with grouping pauses for nested fractions/summations, and avoid raw LaTeX command reading (`\frac`, `\sum`, `\text`, curly braces).

### 4.10 Callouts, Admonitions, YAML Frontmatter, URLs, Badges & Marginalia
* **Evidence Base:** Albritton Analytics / MkDocs Admonitions ([S23](https://albrittonanalytics.com/features/admonitions/)), GitHub Markdown Accessibility Assistant ([S24](https://github.com/github/awesome-copilot/blob/main/agents/markdown-accessibility-assistant.agent.md)), Markdown-to-TTS preprocessing (Iter 4 Q4 & Iter 5b Q1).
* **Rules:**
  * **VitePress `:::` Callouts & GitHub Alerts (`> [!NOTE]`, `[!WARNING]`, `[!TIP]`, `[!CAUTION]`):** Visual icons/colors disappear in audio. Always inject an explicit spoken semantic prefix + micro-pause (*"Lưu ý:"*, *"Cảnh báo quan trọng:"*, *"Mẹo thực hành:"*) and strip raw `:::` / `[!WARNING]` syntax.
  * **YAML Frontmatter:** Strip raw `---` key-value blocks completely from the body stream; optionally map `title` (and `description`/`author`) cleanly into the article opening.
  * **URLs & Citations:** Never read raw `https://...` strings or query parameters aloud. Speak descriptive anchor text only; replace bare inline URLs with domain/resource label (*"liên kết tới tài liệu chính thức của W3C"*).
  * **HTML `<details>`, TOCs, Footnotes & Badges:** Skip static Markdown Table of Contents (`[[toc]]` / anchor link lists) and status badges; render `<details>` blocks as optional/framed sub-notes only if substantive; handle footnotes cleanly without breaking mid-sentence flow.

---

## 5. Distilled Design Rules for `research_docs` TTS Pipeline

### 5.1 (a) LLM Pre-Classification & Gating Criteria

Before generating TTS narration text, an AST-first + LLM classifier should route every non-prose Markdown block into one of **five deterministic/semantic actions**:

| Action Class | Trigger / Block Criteria | LLM & Heuristic Gating Logic | Output Requirement |
|---|---|---|---|
| **`SKIP_OR_COLLAPSE`** | YAML frontmatter, `[[toc]]`, badge images (`shields.io`), decorative horizontal rules, raw anchor link lists, bare tracking URLs, empty/decorative HTML wrappers | **Deterministic AST/Regex rule first** (zero LLM cost needed for YAML, `[[toc]]`, badge URLs, bare URL normalization) | Drop from audio stream or collapse `[text](url)` $\rightarrow$ `text` |
| **`READ_VERBATIM_CLEAN`** | **Narrative/Content Scripts**: fenced blocks (`text`, `markdown`, `prompt`, or unlabeled) whose content is natural-language prose, LLM system prompts, dialogue scripts, templates, or user stories | **Heuristic + LLM semantic gate:** Classify as narrative script if natural-language word ratio is high, lacks shell prompt prefixes (`$ `, `# `), lacks programming control syntax (`def `, `function `, `import `, `{}`), and serves as an illustrative text/prompt example | Read **in full** with framing cue (*"Nội dung mẫu như sau:"*); strip fence markers and raw markdown formatting tokens |
| **`VERBALIZE_STRUCTURED`** | **Tables**, **Diagrams (Mermaid/flowchart/sequence/ERD)**, **Charts**, **ASCII directory trees / ASCII flow diagrams**, **Display Math** | **AST block type + pattern gate:** `<table>` / GFM pipe table; `mermaid` fence; unlabeled/text fence containing box-drawing (`├`, `└`, `│`, `─`, `┌`, `┐`) or flow arrows (`-->`, `==>`, `->`); `$$...$$` math | Transform into ordered spoken narrative following §4.1–§4.4, §4.8, §4.9 (never read raw pipes, Mermaid DSL, box glyphs, or LaTeX syntax) |
| **`SUMMARIZE_GIST`** | **Code samples** (`python`, `ts`, `js`, `rust`, `sql`, `json`, `yaml` config, etc.) and **CLI / Tool / Shell scripts** (`bash`, `sh`, `zsh`, `powershell`, or unlabeled commands starting with `git`, `curl`, `docker`, `python`, `uv`, `npm`, `pip`, `$ `) | **Language tag + token gate:** Distinguish **Code Sample** (explain purpose, inputs/outputs, core logic) vs. **CLI/Tool Script** (explain operational intent, key flags, side effects). Never read syntax verbatim unless article text explicitly analyzes syntax | Output concise 2–4 sentence conceptual explanation; wrap key English identifiers/commands appropriately for bilingual TTS |
| **`CONTEXTUAL_NARRATE`** | **Callouts / Admonitions** (`:::`, `> [!NOTE]`), **Images**, **Substantive `<details>` blocks** | **Block wrapper + context gate:** Extract admonition type (`tip`, `warning`, `note`, `important`, `caution`) or image `alt` + caption + surrounding paragraph | Prefix with spoken category cue + pause for callouts; integrate short objective image explanation or skip if purely decorative |

### 5.2 (b) Spoken Narrative Patterns & Micro-Prosody Blueprint

1. **Standard Macro-Template ("Anchor $\rightarrow$ Gist $\rightarrow$ Ordered Detail $\rightarrow$ Takeaway"):**
   Every complex visual or structural block follows the **General-to-Specific** ([S1](https://poet.diagramcenter.org/how.html)) and **SND** ([S10](https://vis.mit.edu/pubs/rich-screen-reader-vis-experiences/)) arc:
   * **Anchor (5–10 words):** Name element type & subject (*"Bảng so sánh bốn phương pháp theo ba tiêu chí..."*, *"Lược đồ tuần tự minh họa quy trình xác thực..."*).
   * **Gist / Winner / Trend (1–2 sentences):** State the headline conclusion, dominant trend, or winning row *before* details so working memory holds an organizing schema.
   * **Ordered Micro-Chunks (2–5 short sentences):** Deliver components/steps/branches/criteria in temporal or hierarchical order, keeping each clause within **$\le 3\text{--}4$ information chunks** (Cowan [S19](https://pubmed.ncbi.nlm.nih.gov/11515286/)).
   * **Closure / Transition:** Conclude outcome/end-state and insert a deliberate transition pause before resuming article prose.
2. **Hard Structural Caps to Enforce via Prompting:**
   * Never enumerate $> 4$ table columns in a single sentence; split criteria vs. results across sentences.
   * Never trace $> 2$ nested branching levels in a sequence/flowchart without verbally closing Branch A and resetting context (`"Quay lại điểm rẽ nhánh X, ở trường hợp thứ hai..."`).
   * Keep bilingual English technical terms concise and cleanly isolated (compatible with downstream `<en>` / glossary pronunciation rules) rather than spelling out camelCase/snake_case symbols (`calculate_user_score` $\rightarrow$ *"hàm tính điểm người dùng"* or `<en>calculate user score</en>`).

### 5.3 (c) Failure Modes, Hallucination Guards & Listener Cognitive-Load Traps

| Trap / Failure Mode | Root Cause in Literature | Concrete Manifestation in Technical TTS | Mandatory Mitigation / Guardrail |
|---|---|---|---|
| **1. Transient Information Overload** | Sweller ([S18](https://www.cambridge.org/core/books/cambridge-handbook-of-multimedia-learning/transient-information-principle-in-multimedia-learning/670D96C3B9520320CE558AA855A49EE9)) + Cowan $4 \pm 1$ limit ([S19](https://pubmed.ncbi.nlm.nih.gov/11515286/)) | Reading 6-column $\times$ 10-row tables cell-by-cell or long nested JSON/YAML blocks causes listeners to lose column headers and context within 10–15 seconds | Enforce **criteria $\rightarrow$ winner $\rightarrow$ grouped pattern** compression; chunk steps with explicit pauses; collapse huge repetitive lists |
| **2. Numeric & Attribution Hallucination** | LogicNLG ([S17](https://aclanthology.org/2021.acl-long.115.pdf)), StructText ([S15](https://arxiv.org/abs/2507.21340)), SCOPE ([S16](https://arxiv.org/abs/2502.13674)) | LLM swaps numbers between adjacent table columns, invents percentage differences/averages, or alters precision when summarizing benchmarks | **Deterministic pre-pass + numeric verification:** Pre-extract min/max/cell bindings or verify every spoken number in LLM output against source table/chart values before accepting |
| **3. Raw Syntax & Glyph Static** | ElevenReader failure ([S22](https://elevenlabs.io/docs/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-to-turn-study-notes-into-audio)), Cambridge ASCII report ([S13](https://www.cst.cam.ac.uk/techreports/UCAM-CL-TR-591.pdf)) | TTS speaks `"pipe pipe"`, `"tee vertical horizontal"`, `"backslash frac"`, `"open curly brace"`, or raw `https://` URLs | Pre-filter AST blocks; **0% box-drawing glyphs** and **0% raw LaTeX/Mermaid syntax** allowed in TTS-ready text |
| **4. Narrative Script Over-Summarization** | NotebookLM aggressive skipping ([S21](https://support.google.com/gemininotebook/answer/16212820?hl=en)) | Treating a prompt example, dialogue template, or narrative script inside a fenced code block as "code" and summarizing it away | Separate **`READ_VERBATIM_CLEAN`** (narrative/prompt scripts) from **`SUMMARIZE_GIST`** (executable code & CLI commands) in gating classifier |
| **5. Unanchored Branching Disorientation** | DIAGRAM flowchart guidelines ([S1](https://poet.diagramcenter.org/how.html)) | Reading sequence diagram arrows or flowchart nodes without declaring actors, time order, or explicit `if/else`/`loop` boundaries | Require **participants left-to-right $\rightarrow$ chronological steps $\rightarrow$ bracketed branches with explicit rewind cues** |
| **6. Speculative Level-4 Drift** | Lundgard & Satyanarayan ([S8](https://arxiv.org/abs/2110.04406)) | LLM invents external domain causes or opinions when describing a chart/diagram that aren't in the graphic or article | Restrict chart/diagram narration strictly to **L1 (brief anchor) + L2 (verified metrics) + L3 (visual trends)**; forbid ungrounded L4 extrapolation |
