## Purpose

Guarantees deterministic discovery of the 81 article corpus, 100% block-ID parity between the offline Markdown parser and the VitePress HTML renderer, lossless post-ID table column repair, and five-branch classification with adaptive complexity scoring for every structural and visual element.

## ADDED Requirements

### Requirement: Corpus exclusion and source immutability (`FR-001`, `NFR-008`)
The system SHALL exclude the OpenSpec specification directory from both offline audio article discovery and static site source collection so that exactly the 81 target articles are processed, SHALL never modify any source Markdown file on disk, SHALL compute content hashes from original file bytes, and SHALL strip NUL bytes in memory prior to Markdown parsing.

#### Scenario: Article discovery excludes specification artifacts and scrubs NUL bytes
- **WHEN** the offline discovery scanner or static site builder scans the repository workspace with specification artifacts present
- **THEN** discovery returns exactly 81 target Markdown articles without source modifications on disk, computes hashes on raw bytes, and strips in-memory NUL bytes cleanly before parsing

### Requirement: Cross-runtime AST parity and currency safety (`FR-002`, `NFR-005`)
The offline Markdown parser and the build-time block-ID plugin MUST apply synchronized parsing rules across all 81 articles, including safe pre-AST currency protection that preserves display math block boundaries, disabled automatic URL linkification, enabled dollar-math and full container directives (`note`, `tip`, `info`, `warning`, `danger`, `details`, `caution`), disabled task-list and tab-panel plugins, and all seven cross-runtime DOM synchronization rules.

#### Scenario: Cross-runtime parity matches all 81 articles while preserving pre-baked prose IDs
- **WHEN** the cross-runtime parity check compares block IDs emitted by the offline Markdown parser against rendered DOM attributes across all 81 articles
- **THEN** all 81 articles match 1:1 on every block ID, and the 18 non-rebuilt pre-baked articles preserve their original prose block IDs while the `vietnamese-tts-research` article synchronizes container alert lists

### Requirement: Pre-skip Dual-ID assignment and Post-ID GFM column repair (`FR-002`, `FR-003`)
The system SHALL assign deterministic identifiers sequentially (`b-NNNN-<hex6>` for prose, headings, callouts, and tables; `r-NNNN-<hex6>` for code fences, indented code blocks, balanced HTML blocks, display math blocks, grouped images, level 5–6 headings, and custom container titles) before any skip or collapse rule runs, SHALL reconstruct missing columns on Markdown tables whose body rows exceed the header column count after block-ID hashing without altering the emitted block ID, and SHALL apply Post-AST hygiene transformations only to TTS input text without mutating hash sources.

#### Scenario: Widened GFM body columns recover without shifting existing block IDs
- **WHEN** an article contains a Markdown table whose body rows have more pipe-separated columns than its header row (such as benchmark tables in `papers/06`)
- **THEN** the table retains its original block ID hash (`b-0102-76ec19`, `b-0104-fa43ab`) while both the extracted intermediate representation and rendered HTML restore the missing column spans and trailing column cells

#### Scenario: Post-AST hygiene normalizes non-spoken artifacts cleanly
- **WHEN** Post-AST hygiene prepares readable text for prose or math blocks
- **THEN** trailing prose glued after closing display-math delimiters separates cleanly for narration, accessibility speech duplications and bare triple numeric artifacts are removed, `10<sup>6</sup>` becomes spoken exponent notation, inline citation markers like `[35]` are stripped while structural references such as `Table[1]` or `Eq.[12]` remain intact, and hash sources remain unaltered

### Requirement: Deterministic five-branch gating and complexity scoring (`FR-004`, `NFR-001`, `NFR-009`)
Every `table` and `r-NNNN` element MUST be classified deterministically using linear-time patterns wrapped in per-block fault isolation into exactly one of five actions (`SKIP_OR_COLLAPSE`, `READ_VERBATIM_CLEAN`, `VERBALIZE_STRUCTURED`, `SUMMARIZE_GIST`, `CONTEXTUAL_NARRATE`), and each narrated non-skipped block MUST be assigned a bounded `0..100` complexity score mapping it to Tier 1 (`25–90` words), Tier 2 (`130–240` words), or Tier 3 (`250–450` words, extendable to `550` words for dense structures).

#### Scenario: Classifier routes structural blocks deterministically without false skips
- **WHEN** the classifier evaluates frontmatter/badges, boxed checklists, boxed Unicode tables, ASCII trees vs protocol diagrams, CLI command blocks, source code fences, and narrative prompt templates
- **THEN** frontmatter/badges/horizontal rules resolve to `SKIP_OR_COLLAPSE`, narrative prompts and boxed checklists resolve to `READ_VERBATIM_CLEAN`, ASCII directory trees remain separated from decision trees and protocol stack diagrams, CLI blocks with `>= 40%` command lines route to structured summary, and malformed blocks fail safely without aborting the article

#### Scenario: Complexity scorer scales target narration depth proportionally to structural density
- **WHEN** the complexity scorer evaluates a small 3-column navigation table versus a multi-group ML benchmark table with ablation deltas and OOM markers
- **THEN** the navigation table receives Tier 1 (`25–90` words) and the benchmark table receives Tier 3 (`250–450` up to `550` words across 2–4 sub-cues), while an explicit exhaustive depth mode scales complex Tier 2–3 elements up to `500–900` words
