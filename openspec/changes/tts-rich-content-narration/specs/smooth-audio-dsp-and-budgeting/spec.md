## Purpose

Establishes Track B vocabulary isolation, section-cohesive speaker transitions (`S1+` with Mid-Sentence Table Guard), clickless and even loudness offline synthesis within strict GPU VRAM/RSS/duration caps, `4.0s` Opus seek indexing, dry-run telemetry, and recoverable per-part staging checkpoints.

## ADDED Requirements

### Requirement: Strict Track B vocabulary isolation (`FR-009`, `NFR-006`)
The vocabulary extraction stage SHALL receive exclusively clean prose (`b-NNNN`) blocks and SHALL preserve every Track B synthesis invariant (`am_adam` English coach at `0.95x`, `kokoro-onnx` CPU engine with `0.0 MiB` VRAM, `48 kHz` resampling, `vocab_v1` caching, and `1100/750/400/1050/850 ms` pause timings).

#### Scenario: Technical terms inside code fences or ASCII tables never enter the vocab appendix
- **WHEN** an article containing code blocks, Mermaid diagrams, and technical prose runs with `--include-vocab` enabled
- **THEN** only `b-NNNN` prose blocks enter vocabulary extraction and Track B synthesis timings and audio characteristics remain unchanged

### Requirement: Cohesive S1+ speaker anchoring and Mid-Sentence Table Guard (`FR-009`, `NFR-009`)
The pipeline SHALL assign narrators using the `S1+` cohesive strategy: stripping trailing table captions from preceding prose text before punctuation checks so mid-sentence tables and all Tier 1, Tier 2, display-math, `script_narrative`, and image cues stay anchored to the continuous female narrator (`550 ms` pause), while assigning the male host (`750 ms` transition pause) only to intros, H1/H2 headings, warning/danger callouts, vocabulary intro, and sentence-terminated standalone Tier 3 deep dives (`>= 250` words).

#### Scenario: Mid-sentence table continues seamlessly in female voice while standalone Tier 3 table transitions cleanly
- **WHEN** a prose block ends with a colon before a mid-sentence table versus ending cleanly with terminal punctuation before an independent Tier 3 benchmark table
- **THEN** the mid-sentence table remains with the continuous female narrator with zero speaker jump, whereas the standalone Tier 3 table hands off cleanly to the male host after a `750 ms` pause

### Requirement: Click-free synthesis, runtime Class-A acronym unspacing, and RAM loudness matching (`FR-010`, `NFR-001`, `NFR-007`)
Before synthesis, the synthesizer SHALL unspace `>= 3`-character Class-A acronyms at runtime without mutating cached `v2.0` strings, SHALL batch punctuation-split clauses of `<= 190` stripped characters through the Vietnamese synthesizer (sequential `batch_size=1` for single-article CPU runs), SHALL trim outer micro-silences (`25 ms` guard), SHALL normalize each chunk in RAM to a uniform BS.1770 K-weighted LUFS target, SHALL stitch chunks with `15 ms` raised-cosine fades over `-62 dBFS` deterministic room-tone pauses (`150/380/580 ms` within-cue, `750–800 ms` major section breaks), and SHALL apply two-pass `-16.0 LUFS` (`LRA=6.5`) limiting at most once per synthesized cue.

#### Scenario: Long multi-clause narration synthesizes without 0.30s truncations, acronym restarts, or loudness steps
- **WHEN** a bilingual cue containing spaced Class-A acronyms (`A P I`, `L L M`) and 400 characters across three sentences is synthesized
- **THEN** the synthesizer merges safe Class-A letters into whole words at runtime, synthesizes `<= 190`-character clauses without mid-clause truncation, equalizes inter-chunk loudness smoothly in RAM with `15 ms` fades and `-62 dBFS` room-tone, and leaves `2,603` existing `v2.0` cache files unchanged

### Requirement: Calibrated part budgeting, hardware ceilings, forced-alignment scope, and recoverable packaging (`FR-010`, `FR-014`, `FR-015`, `NFR-001`, `NFR-002`, `NFR-003`)
The planner SHALL compute estimated durations on stripped word counts at `135.0 WPM` (rich cues) and `145.0 WPM` (prose) plus explicit `pause_ms` and `0.75m` Part-0 overhead for both body partitioning (`<= 28.0m`) and Track B placement (`<= 28.5m`), splitting checklists/prompts exceeding `140` words only at sub-heading boundaries; the runtime MUST clear GPU fused kernels/graphs and synchronize CUDA between synthesis stages (`<= 3,500 MiB` peak VRAM), drop raw PCM buffers after encoding (`<= 1.5 GiB` RSS per part), skip forced alignment on rich, intro, and vocab cues, assert actual stitched part duration `<= 1,800,000 ms`, encode seekable Ogg Opus with `4.0s` seek buckets, write per-part staging checkpoints atomically before updating `audio-manifest.json` (`schemaVersion = "2.1"`, `preprocessingVersion = "v2.3"`), validate `--resume` against version/depth/vocab/plan hash/`sha256`, and print full gating/overflow telemetry during `--dry-run-plan`.

#### Scenario: Dry-run plan flags budget bounds and resumable execution recovers mid-article safely
- **WHEN** an operator runs `--dry-run-plan` across all 81 articles and later runs full synthesis that resumes after an interruption mid-article
- **THEN** `--dry-run-plan` completes on CPU with gating statistics and early `> 28.0m`/`28.5m` warnings, runtime enforces `<= 3,500 MiB` VRAM, `<= 1.5 GiB` RSS, and `<= 1,800,000 ms` per part, forced alignment runs only on prose/heading/callout/TOC cues, completed parts restore strictly from verified staging checkpoints, and the manifest preserves `schemaVersion = "2.1"` backwards compatibility
