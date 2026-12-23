## Purpose

Defines XSS-safe rich content extraction, pre-aggregated intermediate representations, adaptive-depth bilingual narration, deterministic mathematical verbalization, factual verification gates, and resilient isolated LLM caching with secret-free atomic persistence.

## ADDED Requirements

### Requirement: XSS-safe Pre-Aggregated IR extraction (`FR-005`, `NFR-008`, `NFR-009`)
The system SHALL strip executable HTML vectors (`<script>`, `<style>`, `<iframe>`, HTML comments, `on*` event attributes, and `javascript:`/`data:` URIs) from HTML blocks prior to extraction, SHALL construct structured intermediate representations bounded to `<= 9,000` serialized characters per block (enforcing single-item LLM batching when exceeding `5,500` characters), and SHALL preserve semantic structures including 2D `rowspan`/`colspan` grids, embedded legends, repeated indicator icons (`✅✅✅` → maximum support, `⭐⭐⭐½` → 3.5 out of 5 stars), pre-computed extrema and ablation deltas, empty vs OOM cell markers (`/` vs `-`), all nine diagram dialects with inline `alt`/`par`/`opt`/`loop` and fan-out structure, compacted subgraph groupings, CLI verification comments, image caption-proximity flags, and distilled numeric context sentences from adjacent prose.

#### Scenario: Complex benchmark HTML table retains full column semantics and pre-computed winners
- **WHEN** the IR extractor processes a table with `rowspan`/`colspan` headers, repeated checkmarks or half-stars, OOM dashes, or missing values across multiple method groups
- **THEN** executable markup is removed, the serialized IR stays within `9,000` characters, header abbreviations expand cleanly, every method group plus top-2 values per column and pre-computed ablation deltas appear in derived statistics, and the appropriate winner mode (`numeric_winner` with min/max polarity, `situational_tradeoff`, `synergy_matrix`, `hub_navigation`, or `lookup_reference`) is attached

#### Scenario: Sequence diagrams, large flowcharts, and images preserve contextual linkages
- **WHEN** the extractor processes a Mermaid diagram with `Note over` and `alt`/`par` blocks, a flowchart with more than four subgraphs, or a Markdown figure immediately followed by an explicit caption
- **THEN** conditional and parallel steps bind directly to their parent sequence steps, excess subgraphs compact into named clusters, and the image IR marks adjacent caption ownership (`caption_immediately_follows`) so captions are never narrated twice

### Requirement: Clean verbatim narration for scripts and checklists (`FR-006`, `NFR-006`)
For every block classified as `READ_VERBATIM_CLEAN`, the system SHALL run a deterministic pre-cleaner that verbalizes bracketed uppercase variables, lowercase placeholder phrases, option brackets, and confidence tags, collapses embedded JSON payloads or Markdown mini-tables into concise natural sentences, inserts explicit opening and closing prompt boundary cues (`Hết phần prompt mẫu.`), and separates long checklists at sub-heading boundaries before bilingual normalization—without modifying existing `v2.0` body cache keys.

#### Scenario: Prompt templates and boxed checklists read smoothly without raw syntax or cache breakage
- **WHEN** an article containing boxed checklists or bracketed prompt templates runs through rich preprocessing alongside normal body paragraphs
- **THEN** output narration contains no raw JSON syntax, unexpanded square-bracket placeholders, or silent steps, and all `2,603` existing `v2.0` body cache entries remain valid

### Requirement: Adaptive-depth rich narration, math ClearSpeak, and factual verification (`FR-007`, `NFR-004`, `NFR-007`, `NFR-009`)
The system SHALL verbalize display and inline mathematics deterministically (using Vietnamese phrasing inside Vietnamese narration, English ClearSpeak for inline formulas within English-mix sentences, and single-clause framing chained directly into trailing prose), SHALL generate tier-calibrated bilingual `<en>` narrations (`P1..P7`) inside untrusted-data prompt fencing with offline deterministic fallback, SHALL include context-grounded implications drawn from adjacent numeric facts, and MUST verify every candidate output against numeric provenance (`±1%` raw cells, `±5%` derived/context numbers), sentence lengths (`<= 200` chars after stripping `<en>` tags), absence of box-drawing characters (`\u2500-\u259F`), absence of directive leaks, and required structural group coverage.

#### Scenario: Rich verification gate blocks hallucinated numbers and over-long TTS clauses
- **WHEN** a candidate narration introduces an ungrounded percentage, retains Unicode box-drawing characters, repeats `Figure N:` despite an adjacent caption, calls an ASCII decision tree a directory tree, places multi-dot CLI identifiers inside `<en>` tags, or emits a sentence exceeding `200` stripped characters
- **THEN** the verifier splits or rejects the malformed output, re-attempts generation once or falls back deterministically to the rule-based IR narrator so no invalid cue reaches synthesis

#### Scenario: Multilingual and Tier 3 adaptive depth narrations stay structured and concise per sub-cue
- **WHEN** a complex Tier 3 diagram or 7-column benchmark table is narrated in balanced mode or an English-mix article contains mathematical formulas
- **THEN** Tier 3 splits smoothly into 2–4 sub-cues (`110–150` words each, total `250–450` up to `550` words) preserving all method groups, formulas in English articles switch between English ClearSpeak inline and Vietnamese+`<en>` display explanations, and CLI commands vocalize per-digit ports outside `<en>` tags

### Requirement: Isolated rich cache, timeout-safe LLM invocation, and secret-free atomic writes (`FR-008`, `FR-013`, `FR-014`, `NFR-004`, `NFR-006`, `NFR-008`)
The system SHALL store rich-block LLM outputs in an isolated versioned cache directory (`rich_v1`), keyed cleanly by content and model tag, SHALL keep offline fallback outputs from overwriting LLM-verified cache slots, SHALL catch LLM timeout errors *before* connection errors in both body and rich LLM invokers so fallback models trigger before opening the three-strike circuit breaker, and MUST perform all cache and staging JSON persistence atomically via temporary files and replacement while scrubbing API keys, proxy URLs, and user home-directory paths.

#### Scenario: Primary model timeout falls back cleanly without breaking offline cache integrity
- **WHEN** the primary LLM endpoint times out on either a prose body block or a rich block, or when an interrupted `--no-llm` run follows a previous LLM run
- **THEN** the invoker advances cleanly to the configured fallback model before counting toward the 3-strike circuit breaker, `--no-llm` outputs never overwrite cached `method == "llm"` slots, and interrupted JSON writes never leave truncated files or expose credentials or home paths on disk
