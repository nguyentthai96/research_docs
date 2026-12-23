# DTO Pattern — tts-rich-content-narration

_Generated: 2026-12-23_

## Python Dataclasses & Internal Pipeline DTOs (`scripts/audio_pipeline/audio_pipeline/`)

- `ArticleBlock` (`@dataclass`) — `scripts/audio_pipeline/audio_pipeline/models.py:L14-L28`
  - Fields: `block_id: str`, `block_type: str`, `role: BlockRole`, `speaker: SpeakerRole`, `raw_text: str`, `h2_slug: Optional[str]`, `h3_slug: Optional[str]`, `callout_kind: Optional[str]`, `estimated_words: int`, `is_toc: bool`, `toc_depth: Optional[int]`
- `VocabEntry` (`@dataclass` + `to_dict()` / `from_dict()`) — `models.py:L34-L71`
- `VocabCueMeta` (`@dataclass` + `to_dict()`) — `models.py:L75-L99`
- `PartPlan` (`@dataclass`) — `models.py:L103-L111`
- `UtteranceSpec` (`@dataclass`) — `models.py:L115-L127`
- `AlignedWord` (`@dataclass` + `to_dict()`) — `models.py:L131-L147`
- `TimestampCue` (`@dataclass` + `to_dict()`) — `models.py:L151-L180`
  - Serialized JSON keys (`camelCase`): `cueId`, `blockId`, `type`, `speaker`, `voiceName`, `startMs`, `endMs`, `textPreview`, optional `words`, optional `vocab`
- `SeekPoint` (`@dataclass` + `to_dict()`) — `models.py:L184-L198`
- `AudioPartMeta` (`@dataclass` + `to_dict()`) — `models.py:L202-L234`
- `ArticleManifestEntry` (`@dataclass` + `to_dict()`) — `models.py:L238-L262` (`preprocessing_version: str = "v2.2"`)
- `PreprocessConfig` (`@dataclass` + `from_env()`) — `scripts/audio_pipeline/audio_pipeline/preprocessor.py:L45-L78`
- `GlossaryBundle` (`@dataclass(frozen=True)`) — `scripts/audio_pipeline/audio_pipeline/glossary.py:L13-L21`
- `IntroTurn` (`@dataclass`) — `scripts/audio_pipeline/audio_pipeline/intro_generator.py:L30-L37`
- `StitchedSegment` (`@dataclass`) — `scripts/audio_pipeline/audio_pipeline/audio_stitcher.py:L23-L36`

## TypeScript Schema v2.1 & Live Engine Contracts (`.vitepress/tts/types.ts` & `streaming/`)

- Live Engine DTOs (`.vitepress/tts/types.ts`):
  - `TTSRequest` (L13–19), `TTSResult` (L21–27), `TTSVoice` (L29–35), `TTSConfig` (L41–50), `TextSegment` (L52–57), `TTSCacheEntry` (L59–67)
- Pre-baked Streaming Schema `v2.1` DTOs (`.vitepress/tts/types.ts`):
  - `AudioManifestV21` (L71–82), `ArticleAudioEntry` (L84–92), `AudioPartEntry` (L96–111)
  - `SeekPoint` (L113–118), `SeekIndex` (L120–130), `AlignedWord` (L132–137)
  - `CueType` (L139: `'intro_dialogue' | 'heading' | 'callout' | 'toc' | 'body' | 'vocab_glossary'`), `SpeakerRole` (L140: `'male_host' | 'female_narrator' | 'en_coach'`)
  - `VocabCueMeta` (L142–156), `TimestampCue` (L158–169), `TimestampsDocument` (L171–176)
- Worker & Cache DTOs:
  - `WorkerRequest` (`.vitepress/tts/streaming/opus-worker.ts:L18`), `StreamCallbacks` (`.vitepress/tts/streaming/worklet-player.ts:L10`), `StreamCacheEntry` (`.vitepress/tts/cache/indexeddb-cache.ts:L10`)

## Serialization & Validation Conventions

- Python internal fields use `snake_case`; persisted `.json` artifacts (`audio-manifest.json`, `.seek.json`, `.timestamps.json`) convert via `.to_dict()` to `camelCase` matching TypeScript interfaces in `.vitepress/tts/types.ts`.
- LLM responses are constrained via JSON prompt payloads and stripped of markdown code fences (`_strip_json_fences()`), with manual dictionary field validation (`isinstance(..., dict)`, `.get(...)`).
- Pydantic `BaseModel`, DRF `Serializer`, and TypeScript `zod` / `class-validator` decorators — **NOT DETECTED**.

## NOT DETECTED

- Java/Spring `*Request` / `*Response` / `@Getter` / `@Builder` DTOs — **NOT DETECTED**
- Typed Rich IR dataclasses (`TableIR`, `ChartIR`, `DiagramIR`, `CodeCliIR`, `AsciiIR`, `ImageIR`, `MathIR`) & `RichCueMeta` — **NOT DETECTED** (planned in `tts-rich-content-narration`)
