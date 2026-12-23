---
type: opensource_findings
feature: tts-rich-content-narration
date: "2026-12-22"
target_tech_stack: "Python >=3.12,<3.14 (scripts/audio_pipeline) + markdown-it-py>=3.0.0 + VieNeu-TTS-v3-Turbo / Kokoro-82M (<=4GB VRAM / CPU) + MMS_FA + VitePress DOM blockId sync"
status: complete
---

# Open-Source Research & Evaluation: Rich-Content Narration & Pre-TTS Gating for `research_docs`

> Systematic evaluation of **13 open-source projects, parsers, and accessibility engines** across three sub-problems—**(A) Document-to-Audio / Podcast Orchestration**, **(B) Structured Markdown / Document / Table / Image Extraction**, and **(C) Diagram, Math, Chart & Code/Script Verbalization**—evaluated against the architectural invariants of `research_docs`.

---

## 1. Executive Summary & Target Pipeline Constraints

Current inspection of [`scripts/audio_pipeline/audio_pipeline/markdown_ast.py`](../../../scripts/audio_pipeline/audio_pipeline/markdown_ast.py) and [`.vitepress/plugins/tts-block-ids.ts`](../../../.vitepress/plugins/tts-block-ids.ts) reveals why difficult technical elements fail or disappear today:

1. **Silent Element Drops:** Both parsers skip `fence`, `code_block`, and `html_block` tokens (`markdown_ast.py` L174–176; `tts-block-ids.ts` L92–95), dropping all code samples, CLI scripts, Mermaid diagrams, ASCII directory trees/box art, and HTML callouts/details blocks.
2. **Inline Image & Math Blindness:** `_extract_inline_text` only extracts `text`, `code_inline`, `softbreak`, and `hardbreak` (`markdown_ast.py` L115–120), silently dropping inline/block images; lines lacking `>= 2` Latin/Vietnamese letters (`L260–261`) are discarded, erasing display LaTeX equations.
3. **Lossy Table Placeholder:** `table_open` collapses every table—regardless of complexity or benchmark winners—into `"Bảng so sánh gồm {row_count} dòng về {cols_desc}."` (`L309–313`) using only the first 4 column headers.
4. **Hard Coupling & Invariants:** Any upgrade MUST preserve:
   - **1:1 DOM Highlighting:** `b-{idx:04d}-{fnv1a_hex6(...)}` alignment between Python `markdown_ast.py` and VitePress `tts-block-ids.ts`.
   - **Bilingual `<en>...</en>` Contract:** `VieNeu-TTS-v3-Turbo` requires technical English terms in `<en>...</en>`, spaced acronyms (`<en>A P I</en>`), zero digits inside `<en>` (`sanitizer.py` L202–224), and zero Vietnamese phonetic hacks (`EDGE_HACK_REPLACEMENTS`).
   - **Forced Alignment & Hardware Budget:** `MmsForcedAligner` (`torchaudio.pipelines.MMS_FA` with `a-z'` Romanization, `MAX_ALIGN_CHUNK_S = 24.0` in `aligner.py`), `PROMPT_VERSION = "v2.0"` prose cache safety (`preprocessor.py`), and offline/low-VRAM execution (`<= 4 GB` VRAM + CPU ONNX).

**Key Finding:** No single off-the-shelf OSS project solves all requirements out-of-the-box. Instead, the optimal architecture combines **deterministic local AST/DOM extractors** (`mdit-py-plugins` + `py-tree-sitter` + `mermaid-parser-py` / JS parser + `latex2mathml` + `MathCAT` `vi`) for structural feature extraction and **pre-LLM gating**, followed by **role-specific Vietnamese-first LLM narration prompts** (inspired by `Docling`'s typed intermediate representation, `Olli`'s overview-first hierarchy, and `Open Notebook`'s two-stage outline-to-transcript separation) that preserve `block_id` stability.

---

## 2. Verified Open-Source Landscape Inventory

> All repository URLs, licenses, architectures, and reported metrics below were verified via `search_web` on **2026-12-22**.

| # | Project / Ecosystem | Verified Repository / Source URL | Stars (Observed) | License | Primary Domain |
|---|---------------------|----------------------------------|------------------|---------|----------------|
| 1 | **`tree-sitter/py-tree-sitter`** + `tree-sitter-bash` | https://github.com/tree-sitter/py-tree-sitter · https://github.com/tree-sitter/tree-sitter-bash | Standard ecosystem (PyPI wheels for Python 3.12) | **MIT** | Code & CLI/Script AST Parsing |
| 2 | **`daisy/MathCAT`** (+ `MathCATForPython` + `latex2mathml`) | https://github.com/daisy/MathCAT · https://github.com/daisy/MathCATForPython · https://github.com/roniemartinez/latex2mathml | DAISY active standard | **MIT** | MathML-to-Speech (with `vi` rules) |
| 3 | **`executablebooks/mdit-py-plugins`** | https://github.com/executablebooks/mdit-py-plugins | ~50+ | **MIT** | `markdown-it-py` AST Extensions |
| 4 | **`mermaid-js/mermaid`** / `mermaid-parser-py` / `mermaid-ast` | https://github.com/mermaid-js/mermaid · https://github.com/20001LastOrder/mermaid-parser-py · https://github.com/neongreen/mermaid-ast | ~90,000+ (`mermaid`) | **MIT** | Diagram AST & SVG ARIA Accessibility |
| 5 | **`docling-project/docling`** | https://github.com/docling-project/docling | ~72,000+ | **MIT** (check optional model weights) | Multimodal Doc/Table/VLM Parsing |
| 6 | **`Speech-Rule-Engine/speech-rule-engine`** (`SRE`) | https://github.com/Speech-Rule-Engine/speech-rule-engine · https://github.com/Speech-Rule-Engine/sre-l10n | Active v5.0 cycle | **Apache-2.0** | JS MathML Semantic Speech Engine |
| 7 | **`Unstructured-IO/unstructured`** | https://github.com/Unstructured-IO/unstructured | ~16,000+ | **Apache-2.0** | Typed Element & Table Partitioning |
| 8 | **`google/deplot`** (`google-research/pix2struct`) | https://huggingface.co/google/deplot · https://github.com/google-research/pix2struct | Research release (282.3M params) | **Apache-2.0** | Chart/Plot Image-to-Table Translation |
| 9 | **`umwelt-data/olli`** (formerly `mitvis/olli`) | https://github.com/umwelt-data/olli | ~86 | **BSD-3-Clause** | Accessible Chart ARIA Tree Navigation |
| 10 | **`lfnovo/open-notebook`** | https://github.com/lfnovo/open-notebook | 40,000+ | **MIT** | Self-Hosted NotebookLM & Podcasting |
| 11 | **`microsoft/markitdown`** | https://github.com/microsoft/markitdown | ~203,000+ | **MIT** | Multi-Format to Markdown Normalizer |
| 12 | **`souzatharsis/podcastfy`** | https://github.com/souzatharsis/podcastfy | ~6,900+ | **Apache-2.0** (older docs note CC BY-NC-SA 4.0) | GenAI Multimodal Podcast Orchestrator |
| 13 | **`santinic/audiblez`** | https://github.com/santinic/audiblez | ~8,000 | **MIT** (`Kokoro-82M`: **Apache-2.0**) | Offline EPUB-to-Audiobook Baseline |

---

## 3. Tailored Scoring Matrix

### 3.1 Evaluation Rubric (Tailored to `research_docs`)

| Criterion | Weight | 1–3 (Poor) | 4–6 (Partial) | 7–10 (Strong) |
|-----------|--------|------------|---------------|---------------|
| **Element Fidelity** (Tables, Diagrams, Code, Math, Images) | **25%** | Drops or mangles structured blocks | Preserves raw syntax or flat text only | Extracts exact structure, hierarchy, cells, or semantic speech |
| **LLM Preprocessing & Gating Friendliness** | **20%** | Opaque whole-doc summarization | Basic chunking without structural tags | Typed AST/metadata enabling deterministic skip / summarize / read-full routing & caching |
| **Bilingual VI/EN Compatibility** | **15%** | Corrupts VI diacritics or English-only assumptions | UTF-8 safe but unaware of VI+EN prosody/tags | Native Vietnamese rules (`vi`) or clean semantic output compatible with `<en>...</en>` tagging |
| **Local / Offline or Low-Cost Viability** | **15%** | Cloud-API mandatory | Local possible with heavy VLM/Docker footprint | Pure CPU or `<= 4 GB` VRAM, zero external API lock-in |
| **Pipeline Integration Fit** (`markdown-it-py` + `block_id` / `MMS_FA`) | **15%** | Monolithic app or breaks `block_id` DOM sync | Requires subprocess bridge or schema adaptation | Native Python `>=3.12` wheel/AST plug-in preserving 1:1 DOM hashes |
| **License & Maintenance** | **10%** | Restrictive / archived | Permissive but niche or complex build | Permissive (MIT/Apache-2.0/BSD-3), active repo & clean packaging |

### 3.2 Weighted Score Comparison

| Rank | Tool / Ecosystem | Fidelity (25%) | Gating (20%) | VI/EN (15%) | Offline (15%) | Fit (15%) | License (10%) | **Weighted Total** | Primary Adoption Role |
|------|------------------|----------------|--------------|-------------|---------------|-----------|---------------|--------------------|-----------------------|
| 1 | **`py-tree-sitter` + `tree-sitter-bash`** | 8.5 (`2.125`) | 9.5 (`1.900`) | 7.5 (`1.125`) | 10.0 (`1.500`) | 8.5 (`1.275`) | 9.5 (`0.950`) | **8.88 / 10** | Code AST & Narrative-vs-CLI Gating |
| 2 | **`MathCAT` + `latex2mathml`** | 9.5 (`2.375`) | 8.0 (`1.600`) | 9.5 (`1.425`) | 9.5 (`1.425`) | 6.5 (`0.975`) | 9.0 (`0.900`) | **8.70 / 10** | Offline Vietnamese Math Verbalization |
| 3 | **`mdit-py-plugins`** | 6.5 (`1.625`) | 9.0 (`1.800`) | 8.5 (`1.275`) | 10.0 (`1.500`) | 10.0 (`1.500`) | 9.5 (`0.950`) | **8.65 / 10** | `markdown-it-py` Token Extraction (`:::`, `$$`, footnotes) |
| 4 | **`mermaid-js` / `mermaid-parser-py`** | 8.0 (`2.000`) | 8.5 (`1.700`) | 7.5 (`1.125`) | 9.0 (`1.350`) | 6.0 (`0.900`) | 8.0 (`0.800`) | **7.88 / 10** | Diagram Graph/Sequence AST & `accDescr` Extraction |
| 5 | **`docling-project/docling`** | 9.0 (`2.250`) | 8.5 (`1.700`) | 6.5 (`0.975`) | 7.0 (`1.050`) | 6.0 (`0.900`) | 9.5 (`0.950`) | **7.83 / 10** | Architecture Reference (`DoclingDocument` + VLM image/chart enrichment) |
| 6 | **`Speech-Rule-Engine` (`SRE`)** | 9.0 (`2.250`) | 7.5 (`1.500`) | 4.5 (`0.675`) | 9.0 (`1.350`) | 4.5 (`0.675`) | 9.0 (`0.900`) | **7.35 / 10** | MathML Rule Reference (lacks native `vi` & Python bindings) |
| 7 | **`Unstructured` (`partition_md`)** | 7.0 (`1.750`) | 7.5 (`1.500`) | 6.5 (`0.975`) | 8.0 (`1.200`) | 6.0 (`0.900`) | 9.0 (`0.900`) | **7.23 / 10** | Reference Typed Partitioning & `text_as_html` Pattern |
| 8 | **`google/deplot` (`pix2struct`)** | 7.5 (`1.875`) | 7.5 (`1.500`) | 4.0 (`0.600`) | 8.5 (`1.275`) | 7.0 (`1.050`) | 8.0 (`0.800`) | **7.10 / 10** | Optional Chart-Image-to-Table Modality Bridge (`2–4GB` VRAM) |
| 9 | **`umwelt-data/olli`** | 7.5 (`1.875`) | 8.0 (`1.600`) | 5.5 (`0.825`) | 9.0 (`1.350`) | 4.5 (`0.675`) | 7.5 (`0.750`) | **7.08 / 10** | Reference Overview-First Hierarchical ARIA Tree Pattern |
| 10 | **`lfnovo/open-notebook`** | 6.5 (`1.625`) | 8.0 (`1.600`) | 6.0 (`0.900`) | 8.0 (`1.200`) | 4.0 (`0.600`) | 9.5 (`0.950`) | **6.88 / 10** | Reference Two-Stage Outline->Transcript Prompt Pattern |
| 11 | **`microsoft/markitdown`** | 5.5 (`1.375`) | 6.5 (`1.300`) | 6.0 (`0.900`) | 8.5 (`1.275`) | 5.0 (`0.750`) | 9.5 (`0.950`) | **6.55 / 10** | Pre-Markdown Asset Conversion Only |
| 12 | **`souzatharsis/podcastfy`** | 5.5 (`1.375`) | 6.5 (`1.300`) | 5.5 (`0.825`) | 7.0 (`1.050`) | 4.0 (`0.600`) | 8.5 (`0.850`) | **6.00 / 10** | Monolithic Podcast Reference (Unsuitable for DOM Sync) |
| 13 | **`santinic/audiblez`** | 3.5 (`0.875`) | 3.0 (`0.600`) | 4.0 (`0.600`) | 9.5 (`1.425`) | 4.0 (`0.600`) | 9.0 (`0.900`) | **5.00 / 10** | Cautionary Prose-Only Baseline |

---

## 4. Detailed Project Profiles

### Category A: Document-to-Audio & Podcast Orchestrators

#### 1. `souzatharsis/podcastfy`
- **Repository & License:** https://github.com/souzatharsis/podcastfy (~6,900+ stars; **Apache-2.0** code license, though older documentation pages reference CC BY-NC-SA 4.0).
- **Architecture:** Two-phase Python/CLI pipeline: (1) `podcastfy.content_parser` aggregates raw text from websites (`website_extractor` / BeautifulSoup), PDFs, YouTube transcripts, and images; (2) `podcastfy.content_generator` injects raw text into an LLM prompt (configurable via `conversation_config.yaml` roles, tone, dialogue structure, and `user_instructions`) to synthesize a dual-host Q&A script; (3) `podcastfy.text_to_speech` renders speaker turns via OpenAI, ElevenLabs, Google TTS, or `edge_tts` and concatenates via FFmpeg.
- **Difficult Element Handling:**
  - *Tables / Code / Diagrams:* Flattened into raw text during ingestion; `content_generator` relies purely on holistic LLM paraphrasing to discuss code concepts or table findings conversationally.
  - *Images / Math / ASCII:* Images can be passed to multimodal LLMs; no structural AST parser for Mermaid, LaTeX, or ASCII art.
- **Strengths:** Simple YAML prompt parameterization (`roles_person1`, `roles_person2`, `dialogue_structure`); supports `edge_tts` and local LLMs.
- **Weaknesses:** Monolithic rewrite destroys 1:1 paragraph/table mapping (`block_id`), skips quantitative precision in large tables, cannot distinguish narrative scripts from CLI snippets, and lacks Vietnamese `<en>` tag formatting.

#### 2. `lfnovo/open-notebook`
- **Repository & License:** https://github.com/lfnovo/open-notebook (40,000+ stars; **MIT License**).
- **Architecture:** Full-stack self-hosted NotebookLM alternative built on **FastAPI (Python)** + **Next.js (TypeScript)** + **SurrealDB** + *Content Core* ingestion, with multi-provider routing (OpenAI, Anthropic, Gemini, Ollama, LM Studio) and local offline TTS via *Speaches*. Podcast generation uses decoupled **Speaker Profiles** (1–4 voices with persona/backstory) and **Episode Profiles** (separate `outline` model and `transcript` model, 3–20 segments, custom briefing).
- **Difficult Element Handling:**
  - *Tables / Code / Diagrams / Images:* Delegated to *Content Core* text extraction and LLM-based outline/transcript synthesis; does not perform structural AST linearization of Mermaid diagrams, MathML, or source code trees.
- **Strengths:** Clean **two-stage outline-then-transcript** architecture and strict separation between speaker voice personas and content structuring; supports 100% local Ollama + Speaches execution.
- **Weaknesses:** Heavyweight multi-container application stack incompatible with embedded `scripts/audio_pipeline/` execution; produces summarized audio episodes rather than block-synced article narration.

#### 3. `santinic/audiblez`
- **Repository & License:** https://github.com/santinic/audiblez (~8,000 stars; **MIT License**, powered by **Kokoro-82M** Apache-2.0).
- **Architecture:** Pure local Python CLI/GUI (`audiblez` / `audiblez-ui`) converting `.epub` archives into `.m4b` audiobooks. Extracts XHTML chapters, splits text linearly, synthesizes audio via `torch` + `kokoro` (`espeak-ng`), and muxes chapters with timestamps via FFmpeg.
- **Difficult Element Handling:**
  - *Images:* Only extracts EPUB cover art; inline figures are ignored.
  - *Tables & Code:* Processed linearly as raw HTML text nodes—reading table cells flatly row-by-row or reciting raw punctuation/code syntax aloud unless pre-stripped.
- **Strengths:** Demonstrates reliable fully offline `Kokoro-82M` chapter chunking and `.m4b` packaging.
- **Weaknesses:** Serves as a cautionary baseline showing why prose-only TTS pipelines fail catastrophically on technical documentation rich in tables, code blocks, and diagrams.

---

### Category B: Structured Document, Markdown & Element Extraction

#### 4. `docling-project/docling`
- **Repository & License:** https://github.com/docling-project/docling (~72,000+ stars; **MIT License** core codebase; verify individual model weight licenses).
- **Architecture:** Modular IBM Research / LF AI & Data toolkit compiling PDF, DOCX, PPTX, XLSX, images, HTML, and Markdown (`MarkdownDocumentBackend`) into a unified, schema-validated **`DoclingDocument`** representation. Supports two pipelines: (1) **Classic Pipeline** (`DocLayNet` layout detection + `TableFormer` table structure recognition + OCR) and (2) **VLM Pipeline** (`ibm-granite/granite-docling` emitting `DocTags`), plus `PictureDescriptionApiOptions` (connecting to local Ollama VLMs such as `granite3.2-vision`) for figure/chart enrichment.
- **Difficult Element Handling:**
  - *Tables:* `TableFormer` extracts structural cell boundaries, spans, and headers with high TEDS fidelity.
  - *Images & Charts:* Treats figures as `PictureItem` objects with optional VLM-generated `annotations` / `description` fields (`--enrich-picture-description`, `--enrich-chart-extraction`).
  - *Code & Formulas:* Layout/VLM pipelines detect code blocks (with language tagging) and formulas (exporting LaTeX), while `MarkdownDocumentBackend` maps `.md` files with optional `fetch_images=True`.
- **Strengths:** Gold-standard **unified typed intermediate model (`DoclingDocument`)** and local VLM picture/chart enrichment pattern via OpenAI-compatible/Ollama endpoints.
- **Weaknesses:** Replacing `markdown-it-py` with Docling for `.md` files risks VitePress container (`:::`) and `data-tts-block` `fnv1a_hex6` hash drift; heavy ML dependencies (`TableFormer` / VLM weights) strain a 4 GB VRAM budget if run alongside VieNeu + MMS_FA.

#### 5. `Unstructured-IO/unstructured`
- **Repository & License:** https://github.com/Unstructured-IO/unstructured (~16,000+ stars; **Apache-2.0 License**).
- **Architecture:** Document ETL framework partitioning heterogeneous documents into typed `Element` objects (`Title`, `NarrativeText`, `ListItem`, `Table`, `UncategorizedText`, etc.). Its `unstructured.partition.md.partition_md` parses Markdown via `Python-Markdown` with `_DEFAULT_MARKDOWN_EXTENSIONS = ["tables", "fenced_code"]` into HTML blocks and maps them to typed `Element` records. For images/PDFs, `partition_image` / `partition_pdf` (`strategy="hi_res"`, `infer_table_structure=True`) attaches `metadata.text_as_html`.
- **Difficult Element Handling:**
  - *Tables:* Isolated cleanly as `Table` elements carrying `metadata.text_as_html` for downstream structural inspection.
  - *Code Blocks:* Parsed via `fenced_code` into discrete blocks rather than merged into prose paragraphs, though lacking fine-grained language AST or narrative-vs-CLI classification.
  - *Images:* `partition_image` supports OCR/layout inference for raster images, though Markdown image links in `partition_md` are not deeply semanticized.
- **Strengths:** Clean **per-element typed partitioning** (`Element.category`) and dual-representation metadata (`text` + `metadata.text_as_html`).
- **Weaknesses:** Converting Markdown -> HTML -> Elements loses exact `markdown-it-py` token offsets, VitePress custom containers (`:::`), and Mermaid block semantics.

#### 6. `microsoft/markitdown`
- **Repository & License:** https://github.com/microsoft/markitdown (~203,000+ stars; **MIT License**).
- **Architecture:** Lightweight Python converter routing Office documents (`.docx`, `.xlsx`, `.pptx`), PDFs, images, audio, HTML, ZIPs, and EPUBs into clean, LLM-friendly Markdown via format-specific converters and third-party `markitdown-plugin` packages, optionally calling a Vision LLM (e.g., GPT-4o) for image alt-text/captioning.
- **Difficult Element Handling:**
  - *Tables & Images:* Extracts `.xlsx`/`.docx` tables into Markdown pipe syntax and invokes Vision LLMs + EXIF metadata for raster images.
  - *Code / Diagrams / Math:* Out of scope once content is already in Markdown.
- **Strengths:** Ultra-clean plugin registry (`markitdown-plugin`) and minimal dependency footprint via extras.
- **Weaknesses:** Directionally mismatched—it converts binary documents *into* Markdown, whereas `research_docs` already starts from authored Markdown files and needs Markdown *into* spoken narrative.

#### 7. `executablebooks/mdit-py-plugins`
- **Repository & License:** https://github.com/executablebooks/mdit-py-plugins (~50+ stars; **MIT License**).
- **Architecture:** Official plugin suite maintained by the Executable Books Project specifically for **`markdown-it-py`** (already pinned as `markdown-it-py>=3.0.0` in [`scripts/audio_pipeline/pyproject.toml`](../../../scripts/audio_pipeline/pyproject.toml)).
- **Difficult Element Handling:**
  - *Math:* `dollarmath_plugin` parses inline `$...$` and display `$$...$$` LaTeX into dedicated AST tokens (`math_inline`, `math_block`), avoiding brittle regex heuristics.
  - *Callouts / Containers:* `container_plugin` natively parses VitePress `::: note` / `::: warning` / `::: details` fenced containers inside the `markdown-it-py` token stream instead of requiring pre-stripping workarounds (`_strip_vitepress_containers`).
  - *Tasklists & Footnotes:* `tasklists_plugin` and `footnote_plugin` cleanly tokenize `[ ]`/`[x]` checklists and `[^1]` definitions so footnotes/checklists can be gated or linearized intentionally.
- **Strengths:** Zero impedance mismatch with `markdown_ast.py` and VitePress (`markdown-it`); pure Python, 0 VRAM, instant AST token upgrades.
- **Weaknesses:** Purely syntactic tokenization—does not generate spoken prose, diagram summaries, or table insights on its own.

---

### Category C: Diagram, Math, Chart & Code/Script Verbalization

#### 8. `daisy/MathCAT` (+ `MathCATForPython` & `roniemartinez/latex2mathml`)
- **Repository & License:** https://github.com/daisy/MathCAT, https://github.com/daisy/MathCATForPython, and https://github.com/roniemartinez/latex2mathml (all **MIT License**).
- **Architecture:** `latex2mathml` (pure Python on PyPI) converts LaTeX expressions into standard MathML. **MathCAT** (written in Rust by the DAISY Consortium as the modern successor to MathPlayer) parses MathML and applies rule-driven YAML intent/speech templates (`ClearSpeak`, `SimpleSpeak`) to emit **plain text** or **SSML** speech strings (as well as braille and navigation trees). Crucially, MathCAT includes an actively maintained **Vietnamese (`vi`)** rule set (`Rules/Languages/vi/` with `definitions.yaml`, `unicode.yaml`, and Vietnamese unit/number ordering rules).
- **Difficult Element Handling:**
  - *Math / LaTeX Equations:* Handles fractions, integrals, matrices, subscripts/superscripts, Greek letters, and compound units in natural Vietnamese prosody (e.g., placing units after numbers per Vietnamese grammar).
- **Strengths:** Only mature offline open-source math-to-speech engine with **native Vietnamese (`vi`) mathematical rules** and permissive MIT licensing; runs fast on CPU.
- **Weaknesses:** `MathCATForPython` is not published as a pre-built PyPI wheel—it requires compiling locally with Rust + `maturin` and shipping the `Rules/` folder at runtime; output still needs `<en>...</en>` or digit/symbol checks before entering `VieNeu-TTS` (e.g., English variable names or SSML tag stripping).

#### 9. `Speech-Rule-Engine/speech-rule-engine` (`SRE`)
- **Repository & License:** https://github.com/Speech-Rule-Engine/speech-rule-engine and https://github.com/Speech-Rule-Engine/sre-l10n (**Apache-2.0 License**).
- **Architecture:** Standalone JavaScript/TypeScript library (powering MathJax accessibility) that builds semantic enrichment trees over MathML and generates `MathSpeak` / `ClearSpeak` speech strings across locales stored in `sre-l10n`.
- **Difficult Element Handling:**
  - *Math / LaTeX:* Deep semantic math parsing (heuristic identification of vectors, matrices, function calls) and multi-level summary/verbosity control.
- **Strengths:** Gold-standard semantic math disambiguation; could run inside VitePress browser/Node context.
- **Weaknesses:** JavaScript/Node.js dependency in a Python pipeline; **lacks an out-of-the-box Vietnamese (`vi`) locale** in core `sre-l10n` (requiring custom YAML mathmaps/rules if adopted).

#### 10. `mermaid-js/mermaid` (`@mermaid-js/parser`) & `20001LastOrder/mermaid-parser-py` / `neongreen/mermaid-ast`
- **Repository & License:** https://github.com/mermaid-js/mermaid (~90,000+ stars), https://github.com/20001LastOrder/mermaid-parser-py, and https://github.com/neongreen/mermaid-ast (all **MIT License**).
- **Architecture:** Mermaid’s parser layer (`@mermaid-js/parser` / modular recursive-descent `parser-kit` ASTs in `mermaid-js`) compiles diagram source into node/edge/participant/message AST structures and supports native accessibility metadata (`accTitle` and `accDescr`, emitted as SVG `<title>`/`<desc>` with `aria-labelledby`/`aria-describedby`). `mermaid-parser-py` embeds the official JS Mermaid parser inside Python via `PythonMonkey` (exposing JSON ASTs plus higher-level objects like `FlowChartConverter` compatible with `networkx`), while `neongreen/mermaid-ast` provides full round-trip JS/TS AST wrappers for flowcharts, sequence diagrams, and state diagrams.
- **Difficult Element Handling:**
  - *Diagrams (Flowchart, Sequence, State, Class, ERD):* Extracts exact topology—participants, ordered sequence messages, `alt`/`else`/`opt`/`loop` branching blocks, and flowchart decision edges—plus author-supplied `accTitle`/`accDescr` if present.
- **Strengths:** Eliminates LLM hallucination of fake edges or out-of-order steps by feeding a verified graph/sequence JSON representation to the narration generator. Note `.vitepress/config.mts` already bundles `mermaid` via `vitepress-plugin-mermaid`.
- **Weaknesses:** `mermaid-parser-py` wraps JS via `PythonMonkey` and only provides typed Python converter classes for flowcharts (`FlowChartConverter`), requiring either raw JSON inspection or a thin Node/Bun helper using `@mermaid-js/mermaid` / `mermaid-ast` for sequence/ER diagrams.

#### 11. `tree-sitter/py-tree-sitter` (+ `tree-sitter-bash` / `tree-sitter-language-pack`)
- **Repository & License:** https://github.com/tree-sitter/py-tree-sitter and https://github.com/tree-sitter/tree-sitter-bash (**MIT License**; pre-built Python 3.12 wheels on PyPI).
- **Architecture:** Python FFI bindings to Tree-sitter’s incremental C parsing library with modular language grammars (`tree-sitter-bash`, `tree-sitter-python`, or multi-language `tree-sitter-language-pack`). Parses code snippets in sub-millisecond CPU time into concrete syntax trees (`Tree`, `Node`, `Query`).
- **Difficult Element Handling:**
  - *Code Samples:* Extracts deterministic structural telemetry—function/class definitions, decorators, imports, `if`/`match`/`try` branching depth, and syntax error ratios—for grounded summary generation (mirroring the academic `StructJumper` AST-navigation paradigm).
  - *Narrative Scripts vs. CLI/Shell Scripts:* Using `tree-sitter-bash` + language tag + syntax-error density, the gating layer can reliably distinguish executable shell/CLI commands (extracting `command_name`, subcommands, `--flags`, pipes, redirects) from mislabeled/unlabeled prose scripts, dialogue prompts, or ASCII box trees (which fail programming-language grammars with high `ERROR` node counts).
- **Strengths:** Deterministic, 0 VRAM, offline, native Python 3.12 PyPI wheels; ideal pre-LLM feature extractor & gating classifier.
- **Weaknesses:** Only produces syntactic ASTs; converting extracted AST summaries into fluent Vietnamese narration still requires an LLM or template generator.

#### 12. `google/deplot` (`google-research/pix2struct`)
- **Repository & License:** https://huggingface.co/google/deplot and https://github.com/google-research/pix2struct (**Apache-2.0 License**).
- **Architecture:** Built on Google’s `Pix2Struct` variable-resolution image-encoder/text-decoder (~282.3M parameters, ~2–4 GB VRAM inference). Performs **plot-to-table modality translation**, converting raster chart images (bar, line, scatter) into linearized Markdown/HTML data tables so downstream LLMs can compute trends, extrema, and comparisons accurately.
- **Difficult Element Handling:**
  - *Charts / Data Plots:* Extracts underlying numerical series from raster chart images without relying on brittle end-to-end chart captioning.
- **Strengths:** Fits inside `research_docs`’s 4 GB VRAM constraint (`transformers==4.57.6` is already in `pyproject.toml`) and demonstrates the **two-step image-to-table-then-summarize** pattern.
- **Weaknesses:** Trained primarily on English chart datasets (`ChartQA`, `PlotQA`, `Chart2Text`); struggles with Vietnamese diacritic OCR inside Vietnamese-labeled charts, fails on non-chart architectural diagrams, and propagates OCR number errors if not cross-checked against surrounding article prose.

#### 13. `umwelt-data/olli` (formerly `mitvis/olli`)
- **Repository & License:** https://github.com/umwelt-data/olli (~86 stars; **BSD-3-Clause License**).
- **Architecture:** Layered TypeScript architecture (`olli-adapters` -> `olli-vis`/`olli-diagram` -> `olli-render-solid` -> `olli-core` hypergraph model) transforming structured visualization specs (Vega, Vega-Lite, Observable Plot, Bluefish) into a keyboard-navigable WAI-ARIA tree for screen readers.
- **Difficult Element Handling:**
  - *Charts / Diagrams:* Organizes descriptions strictly top-down: **chart overview/type -> axis/encoding semantics -> aggregate trends/extrema -> individual data points**.
- **Strengths:** Provides the cleanest open-source **cognitive-load information ordering blueprint** for data visualizations.
- **Weaknesses:** TypeScript UI widget requiring declarative visualization specs (cannot directly parse raster `.png`/`.svg` charts or Markdown code/tables).

---

## 5. Gap Analysis Relative to `research_docs` Needs

Even the top-scoring OSS tools leave **five critical gaps** when applied to `research_docs`:

| Requirement Gap | Why Off-the-Shelf Tools Miss It | Required Bridge in `research_docs` |
|---|---|---|
| **1. Vietnamese Technical Nuance & `<en>` Prosody Contract** | Podcastfy, Open Notebook, Docling, DePlot, and SRE emit either pure English or raw mixed strings containing digits inside acronyms (`G2P`, `120 TPS`), camelCase identifiers (`TTSPlayer.vue`), and Markdown symbols that break `VieNeu-TTS-v3-Turbo` (`sea-g2p`) or trigger phonetic drift. Even `MathCAT` (`vi`) outputs bare math prose without `<en>...</en>` boundaries for English technical symbols. | Every verbalized element (table summary, diagram walkthrough, code summary, MathCAT output) **must route through** `BilingualPreprocessor` + `sanitize_vieneu_tts_text()` (`sanitizer.py`) and `shared/tts-glossary.json` before synthesis. |
| **2. Sequence Diagram & Branching Ordering Rules** | Naive LLM-over-source tools (`Podcastfy`, `Open Notebook`) paraphrase Mermaid diagrams freely, often scrambling chronological `sequenceDiagram` message order or omitting `alt`/`else`/`loop` branches. Meanwhile `mermaid-parser-py` only ships a high-level `FlowChartConverter`, not a sequence/branching linearizer. | Extract an explicit **ordered step + branch JSON** from Mermaid source (via `@mermaid-js/mermaid` parser or Python state/sequence parser) and enforce a strict 3-part narrative template: **(a) Gist & actors -> (b) Ordered steps -> (c) Main branches (`alt`/`opt`/`loop`)**. |
| **3. Narrative Script vs. CLI/Tool Script Distinction** | `Unstructured` (`partition_md`), `Docling`, and `markdown-it-py` treat all fenced blocks identically as `fence`/`code_block`. In `research_docs`, fenced blocks can be: (i) actual source code, (ii) executable CLI/shell pipelines, (iii) **prompt/dialogue/narrative scripts** meant to be read verbatim, or (iv) **ASCII art / directory trees** (`├──`, `+--`, `──▶`). | Combine fenced-language metadata + `py-tree-sitter` (`tree-sitter-bash` / target grammar) syntax telemetry + box-drawing/arrow Unicode density heuristics in a **Pre-LLM Content Classifier** (`code_sample` vs `cli_script` vs `narrative_script` vs `ascii_diagram` vs `mermaid_diagram`). |
| **4. `block_id` (`fnv1a_hex6`) DOM Sync & `PROMPT_VERSION = "v2.0"` Cache Invariant** | Replacing `markdown_ast.py` with `Docling` or `Unstructured` breaks 1:1 token parity with `.vitepress/plugins/tts-block-ids.ts`. Worse, computing `fnv1a_hex6(summaryTxt)` from LLM-generated prose (as `table_open` currently does for its placeholder) causes DOM sync mismatch whenever narration wording evolves, or invalidates `.cache/audio_pipeline/llm/` prose caches if `PROMPT_VERSION` changes. | Hash **`block_id` strictly from immutable normalized raw Markdown source** (synced identically in `markdown_ast.py` and `tts-block-ids.ts`, attaching `data-tts-block` to `<pre>`, `.mermaid`, `<table>`, `<img>`/figure, and display math wrappers). Keep `PROMPT_VERSION = "v2.0"` untouched for prose blocks and store rich-element narration in a **separate cache namespace** (e.g., `.cache/audio_pipeline/rich_elements/`). |
| **5. `MmsForcedAligner` (`24s` Chunk & `a-z'` Alphabet) Constraints** | `Podcastfy`/`Audiblez` produce unaligned whole-article/chapter audio. `research_docs` runs `MmsForcedAligner` (`aligner.py`) per utterance with an `a-z'` Romanized tokenizer and `MAX_ALIGN_CHUNK_S = 24.0` s. Very long verbose table/code narrations degrade CTC alignment and listener working memory. | Cap narrated element descriptions (e.g., target `40–140` words / `< 24s` per cue or split cleanly into sub-cues like `summary` + `details`), and ensure spoken output avoids unpronounceable raw punctuation or digits inside `<en>` tags so `to_mms_roman()` aligns cleanly. |

---

## 6. Reusable Architectural Patterns We Should Adopt

Rather than importing bloated full-stack frameworks (`Open Notebook`, `Unstructured` heavy pipelines, `Podcastfy`), `research_docs` should adopt **six concrete, lightweight patterns** distilled from the strongest evaluated OSS projects:

1. **Extend `markdown-it-py` In-Place with `mdit-py-plugins` (`executablebooks/mdit-py-plugins` pattern)**
   - **Adopt:** Add `dollarmath_plugin`, `container_plugin`, `footnote_plugin`, and `tasklists_plugin` inside `markdown_ast.py` (mirroring VitePress's `markdown-it` pipeline) so math blocks, `:::` callouts, footnotes, and checklists are first-class AST tokens instead of regex pre-stripping hacks.
2. **Deterministic Structural Telemetry Before LLM Narration (`py-tree-sitter` + `mermaid` AST + `Unstructured` `text_as_html` pattern)**
   - **Adopt:** Never send raw unparsed code, Mermaid, or tables cold to an LLM. First run cheap, offline CPU extractors:
     - *Tables:* Extract structured headers, row/column dimensions, numeric extrema/winners, and clean JSON/HTML representation (like `Unstructured`'s `text_as_html`).
     - *Code & Scripts:* Run `py-tree-sitter` (`tree-sitter-bash` / language grammars) + box-drawing/prose density checks to classify `code_sample` vs `cli_script` vs `narrative_script` vs `ascii_diagram` and extract AST signatures/flags before prompting.
     - *Mermaid Diagrams:* Parse nodes/edges/participants/messages/branches into JSON AST (`mermaid` parser / Python AST extractor) + harvest any existing `accTitle`/`accDescr` hints.
3. **Offline LaTeX -> MathML -> `MathCAT (vi)` Pipeline (`roniemartinez/latex2mathml` + `daisy/MathCAT` pattern)**
   - **Adopt:** Convert inline/display LaTeX via `latex2mathml` and verbalize via MathCAT’s native `Rules/Languages/vi` speech rules for deterministic, hallucination-free Vietnamese math reading (gating simple equations to rule-based `MathCAT` + `nlp_fallback` and reserving LLM narration for multi-line derivations or conceptual interpretation).
4. **Overview-First Layered Information Ordering (`umwelt-data/olli` & `lfnovo/open-notebook` pattern)**
   - **Adopt:** Follow `Olli`’s top-down hierarchy and `Open Notebook`’s outline-before-details discipline across every complex element:
     - *Tables:* Purpose & comparison criteria -> column/row structure -> standout/winning items & key trade-offs (no cell-by-cell recitation of huge matrices).
     - *Diagrams / Sequence / Branching:* Overall goal & actors -> sequential flow -> explicit branches (`alt`/`opt`/`loop`).
     - *ASCII Trees / Architecture:* Root purpose -> top-level modules/layers -> notable nested contents.
     - *Code / CLI Scripts:* Role & key mechanism/flags (or full read if classified as `narrative_script`).
5. **Local Multimodal Enrichment with Modality Bridge (`docling` `PictureDescriptionApiOptions` + `google/deplot` pattern)**
   - **Adopt:** For images lacking meaningful Markdown `alt` text or captions—especially embedded raster charts—adopt Docling’s optional enrichment hook (`do_picture_description`) calling a local OpenAI-compatible VLM endpoint (or `google/deplot` `282M` chart-to-table bridge within `<= 4 GB` VRAM when enabled) during preprocessing, cached by image SHA-256 so synthesis remains 100% offline-reproducible (`HF_HUB_OFFLINE=1`).
6. **Immutable Source Hashing & Separate Rich-Element Cache (`research_docs` `vocab_v1` / `DoclingDocument` pattern)**
   - **Adopt:** Keep `PROMPT_VERSION = "v2.0"` intact for `.cache/audio_pipeline/llm/`. Compute `block_id` (`fnv1a_hex6`) from immutable raw element source in both `markdown_ast.py` and `tts-block-ids.ts`, and store element classifications + LLM verbalizations in a separate versioned cache (e.g., `.cache/audio_pipeline/rich_elements/`) with the same circuit-breaker protection (`should_cache = not self.cfg.use_llm` on fallback).

---

## 7. Verified Reference Links

- **Tree-sitter (`py-tree-sitter`, `tree-sitter-bash`):** https://github.com/tree-sitter/py-tree-sitter · https://github.com/tree-sitter/tree-sitter-bash
- **MathCAT & `latex2mathml`:** https://github.com/daisy/MathCAT · https://github.com/daisy/MathCATForPython · https://github.com/roniemartinez/latex2mathml
- **Markdown-it-py Plugins:** https://github.com/executablebooks/mdit-py-plugins
- **Mermaid & AST Parsers:** https://github.com/mermaid-js/mermaid · https://github.com/20001LastOrder/mermaid-parser-py · https://github.com/neongreen/mermaid-ast
- **Docling:** https://github.com/docling-project/docling
- **Speech Rule Engine (`SRE`):** https://github.com/Speech-Rule-Engine/speech-rule-engine · https://github.com/Speech-Rule-Engine/sre-l10n
- **Unstructured:** https://github.com/Unstructured-IO/unstructured
- **Google DePlot / Pix2Struct:** https://huggingface.co/google/deplot · https://github.com/google-research/pix2struct
- **Olli:** https://github.com/umwelt-data/olli
- **Open Notebook:** https://github.com/lfnovo/open-notebook
- **MarkItDown:** https://github.com/microsoft/markitdown
- **Podcastfy:** https://github.com/souzatharsis/podcastfy
- **Audiblez:** https://github.com/santinic/audiblez
