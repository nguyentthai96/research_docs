## Purpose

Defines safe `.tts-rich-block` DOM instrumentation, accessible badge and sub-cue UI tracking without layout shifts, clickless backwards-compatible `12.0s`/`4.0s` Opus streaming worklet seeking, and cleaned browser live fallback extraction.

## ADDED Requirements

### Requirement: Rich DOM wrapping, Post-ID table repair, and XSS-safe player badges (`FR-002`, `FR-011`, `NFR-005`, `NFR-008`)
The build-time plugin SHALL wrap Mermaid `<Suspense>` containers and rendered `<mjx-container>` display math blocks in `.tts-rich-block[data-tts-block="r-NNNN-..."]` containers, SHALL restore missing HTML columns on widened GFM tables post-ID without altering `data-tts-block` hashes, and the player UI SHALL validate `blockId` values against `/^[br]-\d{4}-[0-9a-f]{6}$/` and render rich type badges plus `(subCueIndex + 1)/subCueTotal` indicators strictly via reactive text bindings with zero `v-html` injection.

#### Scenario: Rich blocks and sub-cues display validated indicators without HTML injection
- **WHEN** the active cue enters a Tier 3 `table` split across three sub-cues (`subCueIndex = 1`, `subCueTotal = 3`)
- **THEN** the player displays the table badge and `2/3` indicator strictly through text bindings, validates the `blockId`, and wraps rendered diagrams/equations cleanly in `.tts-rich-block`

### Requirement: Interactive click-to-seek, shift-free highlight, and single-step skip (`FR-011`, `NFR-009`)
Clicking inside any `.tts-rich-block` SHALL seek playback directly to its corresponding cue unless the user is interacting with a nested control (`a`, `button`, `.copy`, `input`, `select`) or selecting text; active reading highlights MUST use visual `outline` rather than `padding-left` shifts, scroll rich or tall (`> 220px`) blocks using `block: 'nearest'`, and advance or rewind consolidated cues (`<= 140` words) in one skip action.

#### Scenario: Clicking code copy or highlighting a wide diagram causes zero accidental seeks or horizontal shift
- **WHEN** a reader clicks the copy button on a code fence or plays narration across a wide Mermaid architecture diagram exceeding `220px` height
- **THEN** clicking the copy button copies code without triggering seek, clicking empty code/diagram regions seeks to that block, highlighting applies an `outline` with zero horizontal displacement, and scrolling keeps the diagram header visible via `block: 'nearest'`

### Requirement: Clickless dual-cadence (`12.0s` / `4.0s`) streaming seek worklet and Part preload (`FR-011`, `NFR-006`)
The streaming audio player SHALL transparently support manifests packaged with either legacy `12.0s` buckets or new `4.0s` seek buckets; on seek it MUST decode at least `80 ms` (`3,840` samples at `48 kHz`) of RFC 7845 Ogg Opus pre-roll before trimming PCM precisely at `targetMs`, apply a `15 ms` exponential de-click gain ramp around seeks, pauses, and buffer underruns, use 4-point cubic Hermite resampling inside the ring buffer, bypass pitch/time-stretch processing cleanly at `1.0x` speed and re-initialize the processor cleanly on seek at non-unit speeds, and preload the next Part manifest and opening chunk once playback crosses `85%` duration while preserving a single active audio context.

#### Scenario: Seeking in both legacy 12s and rebuilt 4s audio streams plays smoothly without clicks or pitch artifacts
- **WHEN** a user seeks into a rebuilt `4.0s`-indexed article at `1.25x` speed or into an untouched `12.0s`-indexed legacy article at `1.0x` speed, or playback crosses `85%` of Part `k`
- **THEN** the decoder trims accurately after the `80 ms` pre-roll without startup transients, bypasses or re-initializes time-stretching cleanly without zipper clicks, and preloads Part `k+1` seamlessly before the part boundary

### Requirement: Clean browser live fallback extraction and UI mode indicator (`FR-012`, `NFR-009`)
When pre-baked Opus audio is unavailable and playback falls back to browser live synthesis, the DOM extractor MUST reject `mjx-assistive-mml` and `<math>` accessibility nodes, synthesize qualified header summaries (`<= 4` column groups across `<thead>`) for `<table>` elements, clean residual checkbox/tab/LaTeXML SRE noise from text, emit concise 3–5 word spoken announcements on non-table `.tts-rich-block` elements (`pre`, `mermaid`, `svg`, `img`), and display a live-fallback status indicator in the player UI.

#### Scenario: Live fallback reads table headers concisely and suppresses MathML screen-reader duplication
- **WHEN** live fallback mode extracts text from an article containing multi-header comparison tables (`papers/02:695-722`), container tab markers, display equations, and Mermaid diagrams
- **THEN** it omits duplicate `<mjx-assistive-mml>` formulas, summarizes `<thead>` headers cleanly once per group instead of repeating headers on every row, speaks brief non-table placeholders, and surfaces the live-fallback mode indicator
