<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import { useData } from 'vitepress';
import { EngineRouter } from '../../tts/engine-router';
import { TTSCache } from '../../tts/cache/indexeddb-cache';
import { EdgeTTSEngine } from '../../tts/engines/edge-tts';
import { KokoroJSEngine } from '../../tts/engines/kokoro-js';
import { PiperWASMEngine } from '../../tts/engines/piper-wasm';
import { VieNeuEngine } from '../../tts/engines/vieneu';


import { extractReadableText, mergeShortSegments, segmentsToFullText } from '../../tts/preprocessing/text-extractor';
import { expandAbbreviations } from '../../tts/preprocessing/tech-dictionary';
import { handleBilingualText } from '../../tts/preprocessing/bilingual-handler';
import { normalizeVietnamese } from '../../tts/preprocessing/normalizer';
import { injectSSML, toPlainTextWithPauses } from '../../tts/preprocessing/ssml-injector';
import { loadAudioManifest, normalizePageSlug, RangeStreamer } from '../../tts/streaming/range-streamer';
import { PrebakedStreamController } from '../../tts/streaming/worklet-player';
import {
  countPreviewWords,
  formatRichBadge,
  isValidBlockId,
  resolveScrollBlockMode,
  shouldIgnoreBlockClick,
} from '../../tts/rich-ui-helpers';
import type {
  ArticleAudioEntry,
  AudioPartEntry,
  CueType,
  PlaybackState,
  SpeakerRole,
  TextSegment,
  TimestampCue,
  TTSVoice,
} from '../../tts/types';

/// <reference types="vite/client" />

// === State ===
const state = ref<PlaybackState>('idle');
const currentEngine = ref('');
const error = ref('');
const speed = ref(1.0);
const selectedVoice = ref('');
const showSettings = ref(false);
const currentSegmentIndex = ref(-1);
const totalSegments = ref(0);
const cacheStats = ref({ count: 0, totalSizeMB: 0 });
const isMinimized = ref(false);
const audioCurrentTime = ref(0);
const audioCurrentTimeMs = ref(0);
const audioDuration = ref(0);

// === Pre-baked Streaming State (Schema v2.1) ===
const prebakedMode = ref(false);
const manifestBaseUrl = ref('/research_docs/audio');
const prebakedArticle = ref<ArticleAudioEntry | null>(null);
const selectedPartIndex = ref(0);
const activeCue = ref<TimestampCue | null>(null);
let streamController: PrebakedStreamController | null = null;
let lastHighlightedBlockId: string | null = null;
let pendingSkipTargetMs: number | null = null;
let preloadedNextPartIdx: number | null = null;

// === VitePress ===
const { page, isDark } = useData();

// === Init engines ===
const cache = new TTSCache(200);
const router = new EngineRouter({
  quality: 'balanced',
  enableVieNeu: false,
  edgeTtsProxy: import.meta.env.VITE_EDGE_TTS_PROXY || '',
  enablePreload: true,
  cacheMaxSizeMB: 200,
  defaultSpeed: 1.0,
});

// Audio element
let audioElement: HTMLAudioElement | null = null;
let segments: TextSegment[] = [];
let preloadedAudio: Map<number, Blob> = new Map();
let animationFrameId: number | null = null;

onMounted(async () => {
  // Register engines — order matters (first registered = higher priority when same score)
  const edgeProxy = import.meta.env.VITE_EDGE_TTS_PROXY;
  if (edgeProxy) {
    router.register(new EdgeTTSEngine(edgeProxy));
  }

  const vieneuEndpoint = import.meta.env.VITE_VIENEU_ENDPOINT;
  if (vieneuEndpoint) {
    router.register(new VieNeuEngine(vieneuEndpoint));
  }

  router.register(new KokoroJSEngine());
  router.register(new PiperWASMEngine());
  // WebSpeech removed — audio quality too poor for production use

  // Set default voice
  const voices = router.getAllVoices();
  if (voices.length > 0 && !selectedVoice.value) {
    selectedVoice.value = voices[0].id;
  }

  // Load cache stats
  try {
    cacheStats.value = await cache.getStats();
  } catch {}

  // Register keyboard shortcuts & click-to-seek on pre-baked blocks
  document.addEventListener('keydown', handleKeydown);
  document.addEventListener('click', handleDocBlockClick);
  await refreshPrebakedForPage();
});

onUnmounted(() => {
  stop();
  document.removeEventListener('keydown', handleKeydown);
  document.removeEventListener('click', handleDocBlockClick);
  if (animationFrameId) cancelAnimationFrame(animationFrameId);
});

// Reset when page changes
watch(() => page.value.relativePath, async () => {
  stop();
  segments = [];
  preloadedAudio.clear();
  currentSegmentIndex.value = -1;
  selectedPartIndex.value = 0;
  await refreshPrebakedForPage();
});

async function refreshPrebakedForPage() {
  if (typeof window === 'undefined') return;
  const manifest = await loadAudioManifest();
  const slug = normalizePageSlug(page.value.relativePath || '');
  const entry = manifest?.articles?.[slug] || null;
  if (entry && entry.parts && entry.parts.length > 0) {
    prebakedArticle.value = entry;
    manifestBaseUrl.value = manifest?.baseUrl || '/research_docs/audio';
    prebakedMode.value = true;
    const part = entry.parts[selectedPartIndex.value] || entry.parts[0];
    audioDuration.value = (part?.durationMs || 0) / 1000;
    currentEngine.value = 'prebaked-opus';
  } else {
    prebakedArticle.value = null;
    prebakedMode.value = false;
    audioDuration.value = 0;
  }
}

function handleDocBlockClick(e: MouseEvent) {
  if (!prebakedMode.value || !streamController) return;
  if (state.value !== 'playing' && state.value !== 'paused') return;
  const target = e.target as HTMLElement | null;
  const hasInteractive = Boolean(target?.closest('a, button, .copy, input, select'));
  const selectedTxt = typeof window !== 'undefined' ? window.getSelection()?.toString() : '';
  if (!target || shouldIgnoreBlockClick(hasInteractive, selectedTxt)) return;
  const blockEl = target.closest('.vp-doc [data-tts-block]') as HTMLElement | null;
  const blockId = blockEl?.getAttribute('data-tts-block');
  if (!isValidBlockId(blockId)) return;
  const cues = streamController.partTimestamps?.cues || [];
  const cue = cues.find((c) => c.blockId === blockId);
  if (cue) {
    void streamController.seek(cue.startMs);
  }
}

// === Available voices ===
const availableVoices = computed(() => router.getAllVoices());

// When voice changes during playback, restart current segment with new voice
watch(selectedVoice, (newVoice, oldVoice) => {
  if (!newVoice || newVoice === oldVoice) return;
  if (state.value === 'playing' || state.value === 'paused' || state.value === 'loading') {
    if (audioElement) {
      audioElement.pause();
      URL.revokeObjectURL(audioElement.src);
      audioElement = null;
    }
    preloadedAudio.clear(); // Clear preloaded since voice changed
    const idx = currentSegmentIndex.value;
    if (idx >= 0 && segments.length > 0) {
      readSegment(idx);
    }
  }
});

// === Progress ===
const progress = computed(() => {
  if (prebakedMode.value && audioDuration.value > 0) {
    return Math.min(100, Math.round((audioCurrentTime.value / audioDuration.value) * 100));
  }
  if (totalSegments.value === 0) return 0;
  return Math.round(((currentSegmentIndex.value + 1) / totalSegments.value) * 100);
});

function formatClock(totalSec: number): string {
  const s = Math.max(0, Math.floor(totalSec));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m}:${String(rem).padStart(2, '0')}`;
}

function formatSpeakerLabel(cue: TimestampCue | null): string {
  if (!cue) return 'Đang phát';
  if (cue.type === 'toc') return '📑 Mục Lục (lướt nhanh)';
  const speakerLabels: Record<SpeakerRole, string> = {
    male_host: 'Nam · Heading/Tóm tắt',
    female_narrator: 'Nữ · Nội dung',
    en_coach: '🇺🇸 EN Coach · Kokoro am_adam',
  };
  return speakerLabels[cue.speaker] || 'Đang phát';
}

function formatIpaDisplay(ipa?: string | null): string {
  if (!ipa) return '';
  const trimmed = ipa.trim();
  if (!trimmed) return '';
  return trimmed.startsWith('/') && trimmed.endsWith('/') ? trimmed : `/${trimmed}/`;
}

function formatPartOptionLabel(part: AudioPartEntry, partCount: number): string {
  const base = `Phần ${part.partIndex + 1}/${partCount}`;
  return part.hasVocabGlossary ? `${base} · 📚 Từ vựng` : base;
}

type VocabPhaseKey = 'en1' | 'gap1' | 'en2' | 'shadow' | 'vi';

const activeVocab = computed(() => {
  if (!prebakedMode.value || activeCue.value?.type !== 'vocab_glossary') return null;
  return activeCue.value.vocab ?? null;
});

const vocabPhase = computed<{ key: VocabPhaseKey; label: string } | null>(() => {
  const vocab = activeVocab.value;
  if (!vocab) return null;
  const currentTimeMs = audioCurrentTimeMs.value;
  if (currentTimeMs < vocab.enPass1EndMs) return { key: 'en1', label: '🔊 Lần 1 (1.00x)' };
  if (currentTimeMs < vocab.enPass2StartMs) return { key: 'gap1', label: '⏸️ Chuẩn bị' };
  if (currentTimeMs < vocab.enPass2EndMs) return { key: 'en2', label: '🐢 Lần 2 (0.95x)' };
  if (currentTimeMs < vocab.viStartMs) return { key: 'shadow', label: '🗣️ Nghe & Nhại lại' };
  return { key: 'vi', label: '🇻🇳 Giải thích' };
});

const activeRichBadge = computed(() => {
  if (!prebakedMode.value) return null;
  return formatRichBadge(activeCue.value);
});

const activeRolePill = computed<{ label: string; variant: 'intro' | 'vocab' | 'coach' | 'live' } | null>(() => {
  if (!prebakedMode.value) {
    return state.value !== 'idle' ? { label: '🔊 Đọc trực tiếp (Live)', variant: 'live' } : null;
  }
  if (!activeCue.value) return null;
  if (activeCue.value.type === 'intro_dialogue') {
    return { label: '🎙️ Intro Podcast', variant: 'intro' };
  }
  if (activeCue.value.type === 'vocab_glossary') {
    if (activeCue.value.speaker === 'en_coach') {
      const voiceTag = activeCue.value.voiceName || 'Kokoro am_adam';
      return { label: `🇺🇸 EN Coach · ${voiceTag}`, variant: 'coach' };
    }
    return { label: '📚 Vocab Shadowing', variant: 'vocab' };
  }
  if (activeCue.value.speaker === 'en_coach') {
    return { label: '🇺🇸 EN Coach', variant: 'coach' };
  }
  return null;
});

const progressLabel = computed(() => {
  if (prebakedMode.value && prebakedArticle.value) {
    if (state.value === 'idle') {
      const partInfo = prebakedArticle.value.partCount > 1 ? ` (Phần ${selectedPartIndex.value + 1}/${prebakedArticle.value.partCount})` : '';
      return `🎧 Sẵn sàng phát HD Song ngữ${partInfo}`;
    }
    if (state.value === 'loading') return '⏳ Đang tải stream Opus...';
    if (state.value === 'error') return `❌ ${error.value}`;
    if (activeCue.value?.type === 'intro_dialogue') {
      return '🎙️ Giới thiệu Podcast (2 giọng · Anh Khôi & Mai Anh)';
    }
    if (activeCue.value?.type === 'vocab_glossary') {
      if (activeCue.value.vocab) {
        const { term, partOfSpeech } = activeCue.value.vocab;
        return '📚 Từ vựng: ' + term + (partOfSpeech ? ' (' + partOfSpeech + ')' : '');
      }
      return '📚 Phụ lục Từ vựng Tiếng Anh (Kokoro US · am_adam & Mai Anh)';
    }
    const spLabel = formatSpeakerLabel(activeCue.value);
    return `🎧 ${spLabel} (${formatClock(audioCurrentTime.value)} / ${formatClock(audioDuration.value)})`;
  }
  if (state.value === 'idle') return '🔊 Nhấn Play để nghe bài viết';
  if (state.value === 'loading') return '⏳ Đang chuẩn bị...';
  if (state.value === 'error') return `❌ ${error.value}`;
  if (totalSegments.value === 0) return '';
  return `📖 ${currentSegmentIndex.value + 1} / ${totalSegments.value} đoạn`;
});

const engineBadge = computed(() => {
  const badges: Record<string, { label: string; color: string; glow: string }> = {
    'prebaked-opus': { label: '🎧 VieNeu HD Opus', color: '#003171', glow: 'rgba(0,49,113,0.35)' },
    'edge-tts':    { label: '☁️ Edge TTS',    color: '#0078d4', glow: 'rgba(0,120,212,0.3)' },
    'vieneu':      { label: '🏆 VieNeu',      color: '#e91e63', glow: 'rgba(233,30,99,0.3)' },
    'kokoro-js':   { label: '🎙️ Kokoro',     color: '#ff9800', glow: 'rgba(255,152,0,0.3)' },
    'piper-wasm':  { label: '🛡️ Piper',      color: '#4caf50', glow: 'rgba(76,175,80,0.3)' },

  };
  const key = currentEngine.value.replace(' (cached)', '');
  return badges[key] || { label: '', color: 'transparent', glow: 'transparent' };
});

// Estimated reading time
const estimatedTime = computed(() => {
  if (prebakedMode.value && audioDuration.value > 0) {
    const mins = Math.max(1, Math.ceil(audioDuration.value / (60 * speed.value)));
    return `~${mins} phút`;
  }
  if (totalSegments.value === 0) return '';
  const totalChars = segments.reduce((sum, s) => sum + s.text.length, 0);
  const charsPerMin = 250 * speed.value; // ~250 chars/min for Vietnamese
  const mins = Math.ceil(totalChars / charsPerMin);
  return `~${mins} phút`;
});

// === Actions ===
async function startPrebakedPart(partIndex: number, startMs = 0) {
  const entry = prebakedArticle.value;
  if (!entry || !entry.parts[partIndex]) return;
  const part = entry.parts[partIndex];

  if (streamController) {
    streamController.dispose();
    streamController = null;
  }

  state.value = 'loading';
  error.value = '';
  currentEngine.value = 'prebaked-opus';
  audioDuration.value = part.durationMs / 1000;
  audioCurrentTimeMs.value = startMs;
  audioCurrentTime.value = startMs / 1000;
  activeCue.value = null;
  lastHighlightedBlockId = null;
  pendingSkipTargetMs = null;
  preloadedNextPartIdx = null;
  unhighlightAll();

  streamController = new PrebakedStreamController(manifestBaseUrl.value, part, cache, {
    onBuffering: (loading) => {
      if (loading && state.value === 'idle') state.value = 'loading';
    },
    onTimeUpdate: (timeMs, cue) => {
      audioCurrentTimeMs.value = timeMs;
      audioCurrentTime.value = timeMs / 1000;
      if (pendingSkipTargetMs !== null && timeMs >= pendingSkipTargetMs) {
        pendingSkipTargetMs = null;
      }
      activeCue.value = cue;
      syncPrebakedHighlight(cue);

      // Preload next Part metadata & opening byte chunk when reaching 85% of current part
      const nextPart = entry.parts[partIndex + 1];
      if (nextPart && part.durationMs > 0 && timeMs >= part.durationMs * 0.85 && preloadedNextPartIdx !== nextPart.partIndex) {
        preloadedNextPartIdx = nextPart.partIndex;
        const nextStreamer = new RangeStreamer(manifestBaseUrl.value, nextPart, cache);
        void nextStreamer.loadMetadata().then(() => Promise.all([nextStreamer.ensureHeader(), nextStreamer.fetchBucket(0)])).catch(() => {});
      }
    },
    onEnded: () => {
      if (entry.parts[partIndex + 1]) {
        selectedPartIndex.value = partIndex + 1;
        void startPrebakedPart(partIndex + 1, 0);
      } else {
        stop();
      }
    },
    onError: (err) => {
      console.warn('[TTSPlayer] Prebaked stream fallback to EngineRouter:', err.message);
      prebakedMode.value = false;
      streamController?.dispose();
      streamController = null;
    },
  });

  await streamController.init();
  await streamController.play(startMs, speed.value);
  state.value = 'playing';
}

function syncPrebakedHighlight(cue: TimestampCue | null) {
  const nextId = cue?.blockId || null;
  if (nextId === lastHighlightedBlockId) return;
  lastHighlightedBlockId = nextId;
  unhighlightAll();
  if (!isValidBlockId(nextId)) return; // intro_dialogue, vocab_glossary, or malformed IDs never touch DOM
  const el = document.querySelector(`.vp-doc [data-tts-block="${nextId}"]`) as HTMLElement | null;
  if (el) {
    el.classList.add('tts-reading');
    const blockMode = resolveScrollBlockMode(nextId, cue?.type as CueType | undefined, el.getBoundingClientRect().height);
    el.scrollIntoView({ behavior: 'smooth', block: blockMode });
  }
}

async function play() {
  if (prebakedMode.value && prebakedArticle.value) {
    if (state.value === 'paused' && streamController) {
      await streamController.resume();
      state.value = 'playing';
      return;
    }
    try {
      await startPrebakedPart(selectedPartIndex.value, 0);
      return;
    } catch {
      // Fall through cleanly to EngineRouter live synthesis when Range/Wasm fails
      prebakedMode.value = false;
    }
  }

  if (state.value === 'paused' && audioElement) {
    audioElement.play();
    state.value = 'playing';
    startAudioProgress();
    return;
  }

  state.value = 'loading';
  error.value = '';

  try {
    // 1. Extract text from page
    const contentEl = document.querySelector('.vp-doc') as HTMLElement;
    if (!contentEl) throw new Error('Không tìm thấy nội dung bài viết');

    segments = extractReadableText(contentEl);
    segments = mergeShortSegments(segments);
    totalSegments.value = segments.length;

    if (segments.length === 0) throw new Error('Không có nội dung để đọc');

    // 2. Start reading from current segment
    currentSegmentIndex.value = Math.max(0, currentSegmentIndex.value);
    await readSegment(currentSegmentIndex.value);
  } catch (err) {
    state.value = 'error';
    error.value = (err as Error).message;
    console.error('[TTS] Error:', err);
  }
}

async function preprocessText(text: string): Promise<string> {
  // Strip decorative pictographs/emojis so browser fallback engines do not choke on icons
  let processedText = text.replace(/[\p{Extended_Pictographic}\uFE0F\u200D]/gu, ' ').replace(/\s+/g, ' ').trim();
  processedText = expandAbbreviations(processedText);
  processedText = handleBilingualText(processedText);
  processedText = normalizeVietnamese(processedText);
  return processedText;
}

// Preload next segment in background for gapless playback
async function preloadNextSegment(currentIndex: number) {
  const nextIndex = currentIndex + 1;
  if (nextIndex >= segments.length || preloadedAudio.has(nextIndex)) return;

  try {
    const seg = segments[nextIndex];
    const processedText = await preprocessText(seg.text);
    const voice = selectedVoice.value || 'vi-VN-HoaiMyNeural';
    const cacheKey = await cache.hash(processedText, voice, speed.value);
    const cached = await cache.get(cacheKey);

    if (cached && cached.audio.size > 0) {
      preloadedAudio.set(nextIndex, cached.audio);
      return;
    }

    const result = await router.synthesize({
      text: processedText,
      voice,
      speed: speed.value,
      ssml: false,
    });

    if (result.audio.size > 0) {
      preloadedAudio.set(nextIndex, result.audio);
      await cache.put(cacheKey, result.audio, result.engine, voice, speed.value);
    }
  } catch {
    // Preload failure is non-critical
  }
}

async function readSegment(index: number) {
  if (index >= segments.length) {
    state.value = 'idle';
    currentSegmentIndex.value = -1;
    stopAudioProgress();
    return;
  }

  currentSegmentIndex.value = index;
  state.value = 'loading';

  // Highlight current segment
  highlightSegment(index);

  const seg = segments[index];

  // 3. Preprocessing pipeline
  const processedText = await preprocessText(seg.text);

  // 4. Check preloaded audio first, then cache
  const voice = selectedVoice.value || 'vi-VN-HoaiMyNeural';
  
  const preloaded = preloadedAudio.get(index);
  if (preloaded && preloaded.size > 0) {
    preloadedAudio.delete(index);
    currentEngine.value = 'edge-tts (preloaded)';
    preloadNextSegment(index); // Start preloading next
    await playAudio(preloaded, index);
    return;
  }

  const cacheKey = await cache.hash(processedText, voice, speed.value);
  const cached = await cache.get(cacheKey);

  if (cached && cached.audio.size > 0) {
    currentEngine.value = cached.engine + ' (cached)';
    preloadNextSegment(index); // Start preloading next
    await playAudio(cached.audio, index);
    return;
  }

  // 5. Synthesize
  try {
    const result = await router.synthesize({
      text: processedText,
      voice,
      speed: speed.value,
      ssml: false,
    });

    currentEngine.value = result.selectedEngine || result.engine;

    // 6. Cache the result
    if (result.audio.size > 0) {
      await cache.put(cacheKey, result.audio, result.engine, voice, speed.value);
      cacheStats.value = await cache.getStats();
    }

    // Start preloading next segment
    preloadNextSegment(index);

    // 7. Play
    await playAudio(result.audio, index);
  } catch (err) {
    console.warn(`[TTS] Segment ${index} failed, skipping:`, err);
    await readSegment(index + 1);
  }
}

function startAudioProgress() {
  stopAudioProgress();
  const update = () => {
    if (audioElement) {
      audioCurrentTime.value = audioElement.currentTime;
      audioDuration.value = audioElement.duration || 0;
    }
    animationFrameId = requestAnimationFrame(update);
  };
  animationFrameId = requestAnimationFrame(update);
}

function stopAudioProgress() {
  if (animationFrameId) {
    cancelAnimationFrame(animationFrameId);
    animationFrameId = null;
  }
}

function playAudio(blob: Blob, segmentIndex: number): Promise<void> {
  return new Promise((resolve) => {
    if (blob.size === 0) {
      unhighlightSegment(segmentIndex);
      resolve();
      readSegment(segmentIndex + 1);
      return;
    }

    if (audioElement) {
      audioElement.pause();
      URL.revokeObjectURL(audioElement.src);
    }

    audioElement = new Audio(URL.createObjectURL(blob));
    audioElement.playbackRate = speed.value;

    audioElement.onplay = () => {
      state.value = 'playing';
      startAudioProgress();
    };

    audioElement.onended = () => {
      unhighlightSegment(segmentIndex);
      stopAudioProgress();
      resolve();
      readSegment(segmentIndex + 1);
    };

    audioElement.onerror = () => {
      unhighlightSegment(segmentIndex);
      stopAudioProgress();
      resolve();
      readSegment(segmentIndex + 1);
    };

    audioElement.play().catch(() => {
      resolve();
      readSegment(segmentIndex + 1);
    });
  });
}

async function pause() {
  if (prebakedMode.value && streamController && state.value === 'playing') {
    await streamController.pause();
    state.value = 'paused';
    return;
  }
  if (audioElement && state.value === 'playing') {
    audioElement.pause();
    state.value = 'paused';
    stopAudioProgress();
  }
}

function stop() {
  if (streamController) {
    streamController.dispose();
    streamController = null;
  }
  activeCue.value = null;
  lastHighlightedBlockId = null;
  pendingSkipTargetMs = null;
  audioCurrentTimeMs.value = 0;
  audioCurrentTime.value = 0;

  if (audioElement) {
    audioElement.pause();
    URL.revokeObjectURL(audioElement.src);
    audioElement = null;
  }

  unhighlightAll();
  stopAudioProgress();
  state.value = 'idle';
  currentSegmentIndex.value = -1;
  preloadedAudio.clear();
}

function skipForward() {
  if (prebakedMode.value && streamController?.partTimestamps) {
    const cues = streamController.partTimestamps.cues;
    const nowMs = audioCurrentTimeMs.value;
    const cursorMs = Math.max(nowMs, pendingSkipTargetMs ?? 0);
    const cur = cues.find((c) => cursorMs >= c.startMs && cursorMs <= c.endMs) || null;
    let nextCue = cues.find((c) => c.startMs > cursorMs + 300);
    // Consolidated sub-cues <= 140w jump out in one skip step when sharing blockId
    if (cur?.blockId && nextCue?.blockId === cur.blockId) {
      const sameGroup = cues.filter((c) => c.blockId === cur.blockId);
      const totalWords = sameGroup.reduce((s, c) => s + countPreviewWords(c.textPreview), 0);
      if (totalWords <= 140) {
        const afterGroup = cues.find((c) => c.startMs > sameGroup[sameGroup.length - 1].startMs + 50 && c.blockId !== cur.blockId);
        if (afterGroup) nextCue = afterGroup;
      }
    }
    if (nextCue) {
      pendingSkipTargetMs = nextCue.startMs;
      void streamController.seek(nextCue.startMs);
    }
    return;
  }
  if (currentSegmentIndex.value < totalSegments.value - 1) {
    if (audioElement) {
      audioElement.pause();
      URL.revokeObjectURL(audioElement.src);
      audioElement = null;
    }
    readSegment(currentSegmentIndex.value + 1);
  }
}

function skipBackward() {
  if (prebakedMode.value && streamController?.partTimestamps) {
    pendingSkipTargetMs = null;
    const cues = streamController.partTimestamps.cues;
    const nowMs = audioCurrentTimeMs.value;
    const prevCue = [...cues].reverse().find((c) => c.startMs < nowMs - 1500);
    void streamController.seek(prevCue ? prevCue.startMs : 0);
    return;
  }
  if (currentSegmentIndex.value > 0) {
    if (audioElement) {
      audioElement.pause();
      URL.revokeObjectURL(audioElement.src);
      audioElement = null;
    }
    readSegment(currentSegmentIndex.value - 1);
  }
}

function onProgressBarClick(e: MouseEvent) {
  if (!prebakedMode.value || !streamController || audioDuration.value <= 0) return;
  pendingSkipTargetMs = null;
  const bar = e.currentTarget as HTMLElement;
  const rect = bar.getBoundingClientRect();
  const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / Math.max(1, rect.width)));
  void streamController.seek(ratio * audioDuration.value * 1000);
}

async function selectPart(newIndex: number) {
  selectedPartIndex.value = newIndex;
  if (prebakedArticle.value?.parts[newIndex]) {
    audioDuration.value = prebakedArticle.value.parts[newIndex].durationMs / 1000;
  }
  if (state.value === 'playing' || state.value === 'paused') {
    await startPrebakedPart(newIndex, 0);
  }
}

function setSpeed(newSpeed: number) {
  speed.value = newSpeed;
  if (prebakedMode.value && streamController) {
    streamController.setSpeed(newSpeed);
    return;
  }
  if (audioElement) {
    audioElement.playbackRate = newSpeed;
  }
  preloadedAudio.clear(); // Different speed = different audio
}

async function clearCache() {
  await cache.clear();
  cacheStats.value = { count: 0, totalSizeMB: 0 };
  preloadedAudio.clear();
}

// === Highlight ===
function highlightSegment(index: number) {
  if (segments[index]?.element) {
    segments[index].element.classList.add('tts-reading');
    segments[index].element.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
}

function unhighlightSegment(index: number) {
  if (segments[index]?.element) {
    segments[index].element.classList.remove('tts-reading');
  }
}

function unhighlightAll() {
  document.querySelectorAll('.tts-reading').forEach((el) => {
    el.classList.remove('tts-reading');
  });
}

// === Keyboard shortcuts ===
function handleKeydown(e: KeyboardEvent) {
  if (['INPUT', 'TEXTAREA', 'SELECT'].includes((e.target as HTMLElement).tagName)) return;

  switch (e.code) {
    case 'Space':
      e.preventDefault();
      if (state.value === 'playing') pause();
      else play();
      break;
    case 'ArrowRight':
      if (state.value === 'playing' || state.value === 'paused') {
        e.preventDefault();
        skipForward();
      }
      break;
    case 'ArrowLeft':
      if (state.value === 'playing' || state.value === 'paused') {
        e.preventDefault();
        skipBackward();
      }
      break;
    case 'Escape':
      stop();
      break;
    case 'KeyM':
      if (state.value !== 'idle') {
        isMinimized.value = !isMinimized.value;
      }
      break;
  }
}

const SPEED_OPTIONS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0];
</script>

<template>
  <Transition name="tts-slide">
    <div
      class="tts-player"
      :class="{
        'tts-playing': state === 'playing',
        'tts-minimized': isMinimized,
        'tts-error': state === 'error',
      }"
    >
      <!-- Waveform animation bar (top accent) -->
      <div class="tts-waveform" v-if="state === 'playing'">
        <span v-for="i in 12" :key="i" class="tts-wave-bar" :style="{ animationDelay: `${i * 0.08}s` }" />
      </div>

      <!-- Real-time Vocab Shadowing Spotlight Card -->
      <div
        v-if="activeVocab && !isMinimized"
        class="tts-vocab-spotlight"
        role="region"
        aria-label="Phụ lục Từ vựng Tiếng Anh"
      >
        <div class="tts-vocab-header">
          <span class="tts-vocab-pill">📚 Vocab Shadowing</span>
          <span
            v-if="vocabPhase"
            class="tts-vocab-phase"
            :class="`tts-phase-${vocabPhase.key}`"
          >
            {{ vocabPhase.label }}
          </span>
        </div>
        <div class="tts-vocab-body">
          <span class="tts-vocab-term">{{ activeVocab.term }}</span>
          <span v-if="activeVocab.partOfSpeech" class="tts-vocab-pos">({{ activeVocab.partOfSpeech }})</span>
          <code v-if="formatIpaDisplay(activeVocab.ipa)" class="tts-vocab-ipa">{{ formatIpaDisplay(activeVocab.ipa) }}</code>
          <span class="tts-vocab-meaning">{{ activeVocab.meaningVi }}</span>
        </div>
      </div>

      <!-- Main Controls -->
      <div class="tts-controls">
        <!-- Play/Pause/Stop -->
        <div class="tts-buttons">
          <button
            v-if="state === 'idle' || state === 'error'"
            class="tts-btn tts-btn-play"
            @click="play"
            title="Đọc bài viết (Space)"
            aria-label="Đọc bài viết"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M8 5v14l11-7z"/>
            </svg>
          </button>

          <button
            v-else-if="state === 'playing'"
            class="tts-btn tts-btn-pause"
            @click="pause"
            title="Tạm dừng (Space)"
            aria-label="Tạm dừng"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/>
            </svg>
          </button>

          <button
            v-else-if="state === 'paused'"
            class="tts-btn tts-btn-play"
            @click="play"
            title="Tiếp tục (Space)"
            aria-label="Tiếp tục đọc"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M8 5v14l11-7z"/>
            </svg>
          </button>

          <button
            v-else-if="state === 'loading'"
            class="tts-btn tts-btn-loading"
            disabled
            aria-label="Đang tải"
          >
            <svg class="tts-spinner" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
              <circle cx="12" cy="12" r="10" stroke-opacity="0.2"/>
              <path d="M12 2a10 10 0 0 1 10 10" stroke-linecap="round">
                <animateTransform attributeName="transform" type="rotate" from="0 12 12" to="360 12 12" dur="0.8s" repeatCount="indefinite"/>
              </path>
            </svg>
          </button>

          <!-- Skip backward -->
          <button
            v-if="state === 'playing' || state === 'paused'"
            class="tts-btn tts-btn-skip"
            @click="skipBackward"
            title="Đoạn trước (←)"
            aria-label="Đoạn trước"
            :disabled="!prebakedMode && currentSegmentIndex <= 0"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M6 6h2v12H6zm3.5 6l8.5 6V6z"/>
            </svg>
          </button>

          <!-- Skip forward -->
          <button
            v-if="state === 'playing' || state === 'paused'"
            class="tts-btn tts-btn-skip"
            @click="skipForward"
            title="Đoạn sau (→)"
            aria-label="Đoạn sau"
            :disabled="!prebakedMode && currentSegmentIndex >= totalSegments - 1"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M16 6h2v12h-2z"/>
              <path d="M6 18l8.5-6L6 6z"/>
            </svg>
          </button>

          <!-- Stop -->
          <button
            v-if="state !== 'idle'"
            class="tts-btn tts-btn-stop"
            @click="stop"
            title="Dừng (Esc)"
            aria-label="Dừng đọc"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="6" width="12" height="12" rx="2"/>
            </svg>
          </button>
        </div>

        <!-- Progress & Status -->
        <div class="tts-info">
          <div
            class="tts-progress-bar"
            :class="{ 'tts-seekable': prebakedMode }"
            v-if="state !== 'idle'"
            @click="onProgressBarClick"
          >
            <div class="tts-progress-fill" :style="{ width: progress + '%' }">
              <div class="tts-progress-glow" />
            </div>
          </div>
          <div class="tts-status">
            <span class="tts-label">{{ progressLabel }}</span>
            <span v-if="estimatedTime && state !== 'idle'" class="tts-time">{{ estimatedTime }}</span>
          </div>
          <div class="tts-badge-row" v-if="state !== 'idle' || prebakedMode">
            <span
              v-if="currentEngine && (state !== 'idle' || prebakedMode)"
              class="tts-engine-badge"
              :style="{ backgroundColor: engineBadge.color, boxShadow: `0 0 12px ${engineBadge.glow}` }"
            >
              {{ engineBadge.label }}
            </span>
            <span
              v-if="activeRichBadge"
              class="tts-vocab-pill tts-rich-pill"
            >
              {{ activeRichBadge.label }}
            </span>
            <span
              v-if="activeRolePill"
              :class="{
                'tts-intro-pill': activeRolePill.variant === 'intro',
                'tts-vocab-pill': activeRolePill.variant === 'vocab',
                'tts-coach-pill': activeRolePill.variant === 'coach',
                'tts-live-pill': activeRolePill.variant === 'live',
              }"
            >
              {{ activeRolePill.label }}
            </span>
            <span
              v-else-if="prebakedMode && state === 'idle' && prebakedArticle?.vocabTermCount"
              class="tts-vocab-pill"
            >
              📚 {{ prebakedArticle.vocabTermCount }} từ vựng EN-US
            </span>
          </div>
        </div>

        <!-- Speed, Part Selector & Settings -->
        <div class="tts-extra">
          <select
            v-if="prebakedMode && prebakedArticle && prebakedArticle.partCount > 1"
            class="tts-part-select"
            :value="selectedPartIndex"
            @change="selectPart(parseInt(($event.target as HTMLSelectElement).value, 10))"
            title="Chọn phần audio"
            aria-label="Chọn phần audio"
          >
            <option v-for="p in prebakedArticle.parts" :key="p.partIndex" :value="p.partIndex">
              {{ formatPartOptionLabel(p, prebakedArticle.partCount) }}
            </option>
          </select>

          <select
            class="tts-speed"
            :value="speed"
            @change="setSpeed(parseFloat(($event.target as HTMLSelectElement).value))"
            title="Tốc độ đọc"
            aria-label="Tốc độ đọc"
          >
            <option v-for="s in SPEED_OPTIONS" :key="s" :value="s">
              {{ s }}x
            </option>
          </select>

          <!-- Minimize button -->
          <button
            v-if="state !== 'idle'"
            class="tts-btn tts-btn-mini"
            @click="isMinimized = !isMinimized"
            :title="isMinimized ? 'Mở rộng (M)' : 'Thu nhỏ (M)'"
            :aria-label="isMinimized ? 'Mở rộng player' : 'Thu nhỏ player'"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
              <path v-if="isMinimized" d="M7 14H5v5h5v-2H7v-3zm-2-4h2V7h3V5H5v5zm12 7h-3v2h5v-5h-2v3zM14 5v2h3v3h2V5h-5z"/>
              <path v-else d="M5 16h3v3h2v-5H5v2zm3-8H5v2h5V5H8v3zm6 11h2v-3h3v-2h-5v5zm2-11V5h-2v5h5V8h-3z"/>
            </svg>
          </button>

          <button
            class="tts-btn tts-btn-settings"
            @click="showSettings = !showSettings"
            :title="showSettings ? 'Đóng cài đặt' : 'Cài đặt'"
            :class="{ 'tts-btn-active': showSettings }"
            aria-label="Cài đặt TTS"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58a.49.49 0 00.12-.61l-1.92-3.32a.488.488 0 00-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54a.484.484 0 00-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58a.49.49 0 00-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6A3.6 3.6 0 1112 8.4a3.6 3.6 0 010 7.2z"/>
            </svg>
          </button>
        </div>
      </div>

      <!-- Settings Panel (animated) -->
      <Transition name="tts-expand">
        <div v-if="showSettings" class="tts-settings">
          <div class="tts-setting-row">
            <label>🎤 Giọng đọc</label>
            <select v-model="selectedVoice" class="tts-select">
              <option v-for="v in availableVoices" :key="v.id" :value="v.id">
                {{ v.name }} ({{ v.engine }})
              </option>
            </select>
          </div>
          <div class="tts-setting-row">
            <label>💾 Cache</label>
            <span class="tts-cache-info">
              {{ cacheStats.count }} mục · {{ cacheStats.totalSizeMB }} MB
            </span>
            <button class="tts-btn-link" @click="clearCache">Xóa cache</button>
          </div>
          <div class="tts-setting-row tts-shortcuts">
            <label>⌨️ Phím tắt</label>
            <div>
              <kbd>Space</kbd> Play/Pause ·
              <kbd>←</kbd><kbd>→</kbd> Skip ·
              <kbd>Esc</kbd> Stop ·
              <kbd>M</kbd> Thu nhỏ
            </div>
          </div>
        </div>
      </Transition>
    </div>
  </Transition>
</template>

<style scoped>
/* === Glassmorphism Player === */
.tts-player {
  position: sticky;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.85);
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  padding: 12px 20px;
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.dark .tts-player {
  background: rgba(30, 30, 32, 0.88);
  border-top-color: rgba(255, 255, 255, 0.06);
}

.tts-player.tts-playing {
  border-top-color: var(--vp-c-brand-1);
  box-shadow:
    0 -2px 20px rgba(0, 0, 0, 0.06),
    0 -1px 0 var(--vp-c-brand-1);
}

.dark .tts-player.tts-playing {
  box-shadow:
    0 -2px 24px rgba(0, 0, 0, 0.3),
    0 -1px 0 var(--vp-c-brand-1);
}

.tts-player.tts-error {
  border-top-color: #ef4444;
}

.tts-player.tts-minimized {
  padding: 6px 20px;
}

.tts-player.tts-minimized .tts-info,
.tts-player.tts-minimized .tts-btn-skip,
.tts-player.tts-minimized .tts-btn-stop,
.tts-player.tts-minimized .tts-btn-settings {
  display: none;
}

/* === Waveform Animation === */
.tts-waveform {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  gap: 2px;
  height: 4px;
  margin-bottom: 8px;
}

.tts-wave-bar {
  width: 3px;
  border-radius: 2px;
  background: var(--vp-c-brand-1);
  animation: tts-wave 1.2s ease-in-out infinite;
}

@keyframes tts-wave {
  0%, 100% { height: 2px; opacity: 0.4; }
  50% { height: 12px; opacity: 1; }
}

/* === Controls Layout === */
.tts-controls {
  display: flex;
  align-items: center;
  gap: 14px;
  max-width: 960px;
  margin: 0 auto;
}

.tts-buttons {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

/* === Button Styles === */
.tts-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  color: var(--vp-c-text-1);
  background: transparent;
  position: relative;
}

.tts-btn:hover:not(:disabled) {
  background: var(--vp-c-default-soft);
  transform: scale(1.08);
}

.tts-btn:active:not(:disabled) {
  transform: scale(0.95);
}

.tts-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.tts-btn-play,
.tts-btn-pause {
  width: 42px;
  height: 42px;
  background: linear-gradient(135deg, var(--vp-c-brand-1), var(--vp-c-brand-2, var(--vp-c-brand-1)));
  color: white;
  border-radius: 50%;
  box-shadow: 0 2px 12px rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.35);
}

.tts-btn-play:hover:not(:disabled),
.tts-btn-pause:hover:not(:disabled) {
  background: linear-gradient(135deg, var(--vp-c-brand-2, var(--vp-c-brand-1)), var(--vp-c-brand-1)) !important;
  transform: scale(1.12);
  box-shadow: 0 4px 20px rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.45);
}

.tts-btn-loading {
  cursor: wait;
  width: 42px;
  height: 42px;
}

.tts-spinner {
  animation: tts-spin 0.8s linear infinite;
}

@keyframes tts-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.tts-btn-stop {
  color: var(--vp-c-text-2);
}

.tts-btn-stop:hover:not(:disabled) {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.1) !important;
}

.tts-btn-active {
  background: var(--vp-c-brand-soft) !important;
  color: var(--vp-c-brand-1) !important;
}

/* === Progress & Info === */
.tts-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.tts-status {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.tts-progress-bar {
  width: 100%;
  height: 4px;
  background: var(--vp-c-default-soft);
  border-radius: 4px;
  overflow: hidden;
  position: relative;
}

.tts-progress-bar.tts-seekable {
  height: 6px;
  cursor: pointer;
}

.tts-progress-bar.tts-seekable:hover {
  height: 8px;
}

.tts-badge-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.tts-intro-pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  color: #fff;
  background: #FD9615;
}

.tts-vocab-pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  color: var(--vp-c-bg);
  background: var(--vp-c-brand-1);
  white-space: nowrap;
}

.tts-coach-pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft, rgba(100, 108, 255, 0.14));
  border: 1px solid rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.25);
  white-space: nowrap;
}

/* === Vocab Shadowing Spotlight Card === */
.tts-vocab-spotlight {
  box-sizing: border-box;
  width: 100%;
  max-width: 960px;
  margin: 0 auto 8px;
  padding: 8px 12px;
  border-radius: 10px;
  background: var(--vp-c-bg-soft);
  border: 1px solid var(--vp-c-divider);
  border-left: 3px solid var(--vp-c-brand-1);
  display: flex;
  flex-direction: column;
  gap: 5px;
  overflow: hidden;
}

.tts-vocab-header {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  min-width: 0;
}

.tts-vocab-phase {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
  transition: background-color 0.2s ease, color 0.2s ease;
}

.tts-phase-en1,
.tts-phase-en2 {
  color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft, rgba(100, 108, 255, 0.14));
}

.tts-phase-en2 {
  box-shadow: inset 0 0 0 1px var(--vp-c-brand-1);
}

.tts-phase-gap1 {
  color: var(--vp-c-text-2);
  background: var(--vp-c-default-soft);
}

.tts-phase-shadow {
  color: #b45309;
  background: rgba(253, 150, 21, 0.18);
}

.dark .tts-phase-shadow {
  color: #fdba74;
  background: rgba(253, 150, 21, 0.22);
}

.tts-phase-vi {
  color: #047857;
  background: rgba(16, 185, 129, 0.14);
}

.dark .tts-phase-vi {
  color: #6ee7b7;
  background: rgba(16, 185, 129, 0.2);
}

.tts-vocab-body {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 8px;
  min-width: 0;
  line-height: 1.45;
}

.tts-vocab-term {
  font-size: 14px;
  font-weight: 700;
  color: var(--vp-c-text-1);
  overflow-wrap: anywhere;
}

.tts-vocab-pos {
  font-size: 11px;
  font-weight: 500;
  color: var(--vp-c-text-2);
}

.tts-vocab-ipa {
  font-family: var(--vp-font-family-mono);
  font-size: 12px;
  color: var(--vp-c-brand-1);
  background: var(--vp-c-brand-soft, rgba(100, 108, 255, 0.12));
  padding: 1px 6px;
  border-radius: 6px;
  overflow-wrap: anywhere;
}

.tts-vocab-meaning {
  font-size: 13px;
  color: var(--vp-c-text-2);
  overflow-wrap: anywhere;
  min-width: 0;
}

.tts-part-select {
  background: var(--vp-c-bg-soft);
  color: var(--vp-c-text-1);
  border: 1px solid rgba(0, 49, 113, 0.2);
  border-radius: 8px;
  padding: 5px 8px;
  font-size: 12px;
  font-weight: 600;
  max-width: 100%;
  cursor: pointer;
}

.tts-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--vp-c-brand-1), var(--vp-c-brand-2, var(--vp-c-brand-1)));
  border-radius: 4px;
  transition: width 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
}

.tts-progress-glow {
  position: absolute;
  right: 0;
  top: -2px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--vp-c-brand-1);
  box-shadow: 0 0 8px var(--vp-c-brand-1);
  opacity: 0.8;
}

.tts-label {
  font-size: 12px;
  color: var(--vp-c-text-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tts-time {
  font-size: 11px;
  color: var(--vp-c-text-3);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.tts-engine-badge {
  font-size: 10px;
  padding: 3px 10px;
  border-radius: 12px;
  color: white;
  white-space: nowrap;
  font-weight: 600;
  letter-spacing: 0.02em;
  align-self: flex-start;
  transition: all 0.3s ease;
}

/* === Speed & Extra Controls === */
.tts-extra {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.tts-speed {
  appearance: none;
  -webkit-appearance: none;
  background: var(--vp-c-default-soft);
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  padding: 5px 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--vp-c-text-1);
  cursor: pointer;
  transition: all 0.2s;
}

.tts-speed:hover {
  border-color: var(--vp-c-brand-1);
}

/* === Settings Panel === */
.tts-settings {
  max-width: 960px;
  margin: 12px auto 0;
  padding: 14px 16px;
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
}

.dark .tts-settings {
  background: rgba(30, 30, 32, 0.95);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.2);
}

.tts-setting-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
  font-size: 13px;
}

.tts-setting-row + .tts-setting-row {
  border-top: 1px solid var(--vp-c-divider-light, var(--vp-c-divider));
}

.tts-setting-row label {
  font-weight: 600;
  min-width: 100px;
  color: var(--vp-c-text-1);
}

.tts-select {
  flex: 1;
  appearance: none;
  background: var(--vp-c-default-soft);
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  padding: 6px 10px;
  font-size: 12px;
  color: var(--vp-c-text-1);
  cursor: pointer;
  transition: border-color 0.2s;
}

.tts-select:hover {
  border-color: var(--vp-c-brand-1);
}

.tts-cache-info {
  color: var(--vp-c-text-2);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.tts-btn-link {
  background: none;
  border: none;
  color: var(--vp-c-brand-1);
  cursor: pointer;
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 6px;
  transition: all 0.2s;
}

.tts-btn-link:hover {
  background: var(--vp-c-brand-soft);
}

.tts-shortcuts {
  color: var(--vp-c-text-2);
  font-size: 12px;
}

.tts-shortcuts kbd {
  background: var(--vp-c-default-soft);
  border: 1px solid var(--vp-c-divider);
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 11px;
  font-family: var(--vp-font-family-mono);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

/* === Transitions === */
.tts-slide-enter-active,
.tts-slide-leave-active {
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

.tts-slide-enter-from,
.tts-slide-leave-to {
  transform: translateY(100%);
  opacity: 0;
}

.tts-expand-enter-active,
.tts-expand-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.tts-expand-enter-from,
.tts-expand-leave-to {
  opacity: 0;
  max-height: 0;
  margin-top: 0;
  padding-top: 0;
  padding-bottom: 0;
}

.tts-expand-enter-to,
.tts-expand-leave-from {
  max-height: 200px;
}

/* === Mobile Responsive === */
@media (max-width: 640px) {
  .tts-player {
    padding: 8px 12px;
  }

  .tts-controls {
    flex-wrap: wrap;
    gap: 8px;
  }

  .tts-info {
    order: 3;
    flex-basis: 100%;
  }

  .tts-extra {
    max-width: 100%;
    flex-wrap: wrap;
    justify-content: flex-end;
  }

  .tts-part-select {
    max-width: 165px;
    text-overflow: ellipsis;
  }

  .tts-vocab-spotlight {
    padding: 7px 10px;
    margin-bottom: 6px;
  }

  .tts-vocab-term {
    font-size: 13px;
  }

  .tts-vocab-meaning {
    font-size: 12px;
  }

  .tts-engine-badge {
    display: none;
  }

  .tts-waveform {
    margin-bottom: 4px;
  }

  .tts-btn-play,
  .tts-btn-pause {
    width: 38px;
    height: 38px;
  }
}

/* === Reading highlight (shift-free outline, global on purpose) === */
:global(.tts-reading) {
  background: linear-gradient(90deg,
    rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.08),
    rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.04)
  ) !important;
  outline: 2px solid var(--vp-c-brand-1) !important;
  outline-offset: 4px !important;
  border-radius: 6px;
  transition: outline-color 0.25s ease, background 0.3s ease !important;
}

.tts-live-pill {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 999px;
  font-weight: 600;
  color: #fff;
  background: #d97706;
}

.dark :global(.tts-reading) {
  background: linear-gradient(90deg,
    rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.12),
    rgba(var(--vp-c-brand-1-rgb, 100, 108, 255), 0.05)
  ) !important;
}
</style>
