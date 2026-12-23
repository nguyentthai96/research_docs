// TTS Engine Types & Pre-baked Streaming Schema v2.1 Interfaces

export interface TTSEngine {
  readonly name: string;
  readonly type: 'cloud' | 'browser' | 'server';

  isAvailable(): Promise<boolean>;
  synthesize(request: TTSRequest): Promise<TTSResult>;
  getVoices(): TTSVoice[];
  getEstimatedLatency(): number;
}

export interface TTSRequest {
  text: string;
  voice?: string;
  speed?: number;
  format?: 'mp3' | 'wav';
  ssml?: boolean;
}

export interface TTSResult {
  audio: Blob;
  format: 'mp3' | 'wav';
  duration: number;
  engine: string;
  cached: boolean;
}

export interface TTSVoice {
  id: string;
  name: string;
  lang: 'vi-VN' | 'en-US';
  gender: 'female' | 'male';
  engine: string;
}

export type QualityPreference = 'fast' | 'balanced' | 'premium';

export type PlaybackState = 'idle' | 'loading' | 'playing' | 'paused' | 'error';

export interface TTSConfig {
  quality: QualityPreference;
  enableVieNeu: boolean;
  vieneuEndpoint?: string;
  edgeTtsProxy: string;
  enablePreload: boolean;
  cacheMaxSizeMB: number;
  defaultSpeed: number;
  defaultVoice?: string;
}

export interface TextSegment {
  type: 'heading' | 'paragraph';
  level?: number;
  text: string;
  element: HTMLElement;
}

export interface TTSCacheEntry {
  hash: string;
  audio: Blob;
  engine: string;
  voice: string;
  speed: number;
  timestamp: number;
  sizeBytes: number;
}

// === Pre-baked Bilingual Ogg Opus Streaming Schema v2.1 ===

export interface AudioManifestV21 {
  schemaVersion: '2.1';
  generatedAt: string;
  baseUrl: string;
  defaults: {
    codec: 'opus';
    sampleRateHz: number;
    bitrateKbps: number;
    loudnessLufs: number;
  };
  articles: Record<string, ArticleAudioEntry>;
}

export interface ArticleAudioEntry {
  title: string;
  contentHash: string;
  languageMix: 'vi-en' | 'en' | 'vi';
  totalDurationMs: number;
  partCount: number;
  vocabTermCount?: number;
  parts: AudioPartEntry[];
}

export type AudioArticleEntry = ArticleAudioEntry;

export interface AudioPartEntry {
  partIndex: number;
  title: string;
  h2Range: {
    startSlug: string | null;
    endSlug: string | null;
  };
  hasIntroDialogue: boolean;
  hasVocabGlossary?: boolean;
  audioUrl: string;
  seekIndexUrl: string;
  timestampsUrl: string;
  durationMs: number;
  bytes: number;
  sha256: string;
}

export interface SeekPoint {
  timeMs: number;
  byteOffset: number;
  byteLength: number;
  granulePos: number;
}

export interface SeekIndex {
  schemaVersion: '2.1';
  codec: 'opus';
  sampleRateHz: number;
  preSkipSamples: number;
  initByteEnd: number;
  totalBytes: number;
  totalDurationMs: number;
  chunkSeconds: number;
  points: SeekPoint[];
}

export interface AlignedWord {
  text: string;
  startMs: number;
  endMs: number;
  score?: number;
}

export type RichCueType =
  | 'table'
  | 'chart'
  | 'diagram'
  | 'code_summary'
  | 'script_narrative'
  | 'script_cli'
  | 'ascii_diagram'
  | 'image'
  | 'math';

export type CueType =
  | 'intro_dialogue'
  | 'heading'
  | 'callout'
  | 'toc'
  | 'body'
  | 'vocab_glossary'
  | RichCueType;
export type SpeakerRole = 'male_host' | 'female_narrator' | 'en_coach';

export interface RichCueMeta {
  category: string;
  action: 'SKIP_OR_COLLAPSE' | 'READ_VERBATIM_CLEAN' | 'VERBALIZE_STRUCTURED' | 'SUMMARIZE_GIST' | 'CONTEXTUAL_NARRATE';
  complexityTier: number;
  complexityScore: number;
  titleOrLabel?: string;
  subCueIndex?: number;
  subCueTotal?: number;
  sourceMethod?: string;
  fallbackUsed?: boolean;
}

export interface VocabCueMeta {
  term: string;
  termTts: string;
  ipa?: string | null;
  partOfSpeech?: string;
  meaningVi: string;
  /** Absolute end timestamp (ms) in the current audio part for EN Pass 1 (1.00x). */
  enPass1EndMs: number;
  /** Absolute start timestamp (ms) in the current audio part for EN Pass 2 (0.95x). */
  enPass2StartMs: number;
  /** Absolute end timestamp (ms) in the current audio part for EN Pass 2 (0.95x). */
  enPass2EndMs: number;
  /** Absolute start timestamp (ms) in the current audio part for Vietnamese explanation. */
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
  subCueIndex?: number;
  subCueTotal?: number;
  richMeta?: RichCueMeta;
}

export interface TimestampsDocument {
  schemaVersion: '2.1';
  partIndex: number;
  durationMs: number;
  cues: TimestampCue[];
}
