/**
 * Pure Seek-Plan math & AudioWorklet Controller orchestrating RangeStreamer,
 * OpusDecoderWorker, PcmRingBuffer AudioWorklet (4-pt cubic Hermite), Master GainNode
 * de-click ramps, and speed-aware SoundTouch bypass / seek re-initialization.
 * Backwards compatible with both legacy 12.0s and new 4.0s Ogg Opus seek indexes.
 */

import type { AudioPartEntry, SeekIndex, TimestampCue, TimestampsDocument } from '../types';
import { TTSCache } from '../cache/indexeddb-cache';
import { RangeStreamer } from './range-streamer';

export const RFC7845_PREROLL_SAMPLES = 3840; // 80 ms @ 48 kHz
export const DECLICK_RAMP_MS = 15;

export interface SeekPlan {
  startBucketIdx: number;
  anchorMs: number;
  anchorSample: number;
  targetSample: number;
  trimLeadSamples: number;
}

/** Compute RFC 7845 >=80ms pre-roll decode start bucket and exact lead sample trim for 12s or 4s buckets. */
export function computeSeekPlan(seekIndex: SeekIndex, targetMs: number, sampleRate = 48000): SeekPlan {
  const pts = seekIndex?.points || [];
  const clampedMs = Math.max(0, targetMs);
  const targetSample = Math.round((clampedMs / 1000) * sampleRate);
  if (pts.length === 0) {
    return { startBucketIdx: 0, anchorMs: 0, anchorSample: 0, targetSample, trimLeadSamples: 0 };
  }

  let lo = 0;
  let hi = pts.length - 1;
  let bucketIdx = 0;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (pts[mid].timeMs <= clampedMs) {
      bucketIdx = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }

  let startBucketIdx = bucketIdx;
  const ptSample = Math.round((pts[bucketIdx].timeMs / 1000) * sampleRate);
  if (bucketIdx > 0 && targetSample - ptSample < RFC7845_PREROLL_SAMPLES) {
    startBucketIdx = bucketIdx - 1;
  }

  const startPt = pts[startBucketIdx];
  const anchorMs = startPt ? startPt.timeMs : 0;
  const anchorSample = Math.round((anchorMs / 1000) * sampleRate);
  const trimLeadSamples = Math.max(0, targetSample - anchorSample);
  return {
    startBucketIdx,
    anchorMs,
    anchorSample,
    targetSample,
    trimLeadSamples,
  };
}

export interface StreamCallbacks {
  onTimeUpdate: (timeMs: number, cue: TimestampCue | null) => void;
  onBuffering: (loading: boolean) => void;
  onEnded: () => void;
  onError: (err: Error) => void;
}

export class PrebakedStreamController {
  private streamer: RangeStreamer;
  private callbacks: StreamCallbacks;
  private seekIndex: SeekIndex | null = null;
  private timestamps: TimestampsDocument | null = null;
  private worker: Worker | null = null;
  private audioCtx: AudioContext | null = null;
  private ringNode: AudioWorkletNode | null = null;
  private masterGain: GainNode | null = null;
  private soundTouchCtor: any = null;
  private soundTouchNode: any = null;
  private soundTouchConnected = false;
  private msgId = 0;
  private pendingDecodeQueue = new Map<number, (data: any) => void>();
  private nextBucketIdx = 0;
  private queuedSamples = 0;
  private currentMs = 0;
  private speed = 1.0;
  private isPlaying = false;
  private isDisposed = false;
  private lastCueId: string | null = null;
  private pendingTrimSamples = 0;

  constructor(baseUrl: string, part: AudioPartEntry, cache: TTSCache, callbacks: StreamCallbacks) {
    this.streamer = new RangeStreamer(baseUrl, part, cache);
    this.callbacks = callbacks;
  }

  get partTimestamps(): TimestampsDocument | null {
    return this.timestamps;
  }

  async init(): Promise<TimestampsDocument> {
    const { seekIndex, timestamps } = await this.streamer.loadMetadata();
    this.seekIndex = seekIndex;
    this.timestamps = timestamps;
    return timestamps;
  }

  private async rampGain(target: number, durationMs = DECLICK_RAMP_MS): Promise<void> {
    if (!this.audioCtx || !this.masterGain) return;
    const now = this.audioCtx.currentTime;
    const tau = Math.max(0.001, durationMs / 1000 / 4.5);
    this.masterGain.gain.cancelScheduledValues(now);
    this.masterGain.gain.setTargetAtTime(target, now, tau);
    if (target === 0) {
      await new Promise((r) => setTimeout(r, durationMs));
    }
  }

  private routeGraphForSpeed(): void {
    if (!this.audioCtx || !this.ringNode || !this.masterGain) return;
    const needsPitchStretch = Math.abs(this.speed - 1.0) > 1e-3 && this.soundTouchCtor !== null;

    this.ringNode.disconnect();
    this.soundTouchNode?.disconnect();
    this.soundTouchConnected = false;

    if (needsPitchStretch) {
      this.soundTouchNode = new this.soundTouchCtor({ context: this.audioCtx, outputChannelCount: 1 });
      this.soundTouchNode.playbackRate.value = this.speed;
      this.soundTouchNode.pitch.value = 1.0;
      this.ringNode.connect(this.soundTouchNode);
      this.soundTouchNode.connect(this.masterGain);
      this.soundTouchConnected = true;
    } else {
      this.soundTouchNode = null;
      this.ringNode.connect(this.masterGain);
    }
  }

  async play(startMs = 0, speed = 1.0): Promise<void> {
    if (typeof window === 'undefined') return;
    this.speed = speed;
    this.callbacks.onBuffering(true);

    try {
      await this.ensureAudioGraph();
      const header = await this.streamer.ensureHeader();
      await this.sendWorker({ type: 'init', headerBytes: header.slice().buffer });

      this.isPlaying = true;
      await this.audioCtx!.resume();
      await this.seekAndStream(startMs);
    } catch (err) {
      this.callbacks.onError(err as Error);
      throw err;
    } finally {
      this.callbacks.onBuffering(false);
    }
  }

  async pause(): Promise<void> {
    this.isPlaying = false;
    await this.rampGain(0.0, DECLICK_RAMP_MS);
    if (this.audioCtx && this.audioCtx.state === 'running') {
      await this.audioCtx.suspend();
    }
  }

  async resume(): Promise<void> {
    if (!this.audioCtx) return;
    this.isPlaying = true;
    await this.audioCtx.resume();
    await this.rampGain(1.0, DECLICK_RAMP_MS);
  }

  async seek(timeMs: number): Promise<void> {
    if (!this.audioCtx || !this.seekIndex) return;
    this.callbacks.onBuffering(true);
    try {
      await this.seekAndStream(timeMs);
    } finally {
      this.callbacks.onBuffering(false);
    }
  }

  setSpeed(newSpeed: number): void {
    const prevWasUnit = Math.abs(this.speed - 1.0) <= 1e-3;
    this.speed = Math.min(2.0, Math.max(0.5, newSpeed));
    const nextIsUnit = Math.abs(this.speed - 1.0) <= 1e-3;
    this.ringNode?.port.postMessage({ type: 'speed', value: this.speed });

    if (prevWasUnit !== nextIsUnit) {
      void this.rampGain(0.0, 8).then(() => {
        this.routeGraphForSpeed();
        void this.rampGain(1.0, DECLICK_RAMP_MS);
      });
    } else if (this.soundTouchConnected && this.soundTouchNode) {
      this.soundTouchNode.playbackRate.value = this.speed;
      this.soundTouchNode.pitch.value = 1.0;
    }
  }

  dispose(): void {
    this.isDisposed = true;
    this.isPlaying = false;
    this.streamer.abortPending();
    if (this.worker) {
      this.worker.postMessage({ id: ++this.msgId, type: 'dispose' });
      this.worker.terminate();
      this.worker = null;
    }
    this.ringNode?.disconnect();
    this.soundTouchNode?.disconnect();
    this.masterGain?.disconnect();
    if (this.audioCtx) {
      this.audioCtx.close().catch(() => {});
      this.audioCtx = null;
    }
    this.pendingDecodeQueue.clear();
  }

  private async ensureAudioGraph(): Promise<void> {
    if (this.audioCtx && this.ringNode) return;

    this.audioCtx = new AudioContext({ sampleRate: 48000 });
    this.masterGain = this.audioCtx.createGain();
    this.masterGain.gain.value = 0.0;
    this.masterGain.connect(this.audioCtx.destination);

    const ringMod = await import('./ring-buffer-processor.js?url');
    await this.audioCtx.audioWorklet.addModule(ringMod.default);

    this.ringNode = new AudioWorkletNode(this.audioCtx, 'pcm-ring-buffer-processor', {
      numberOfInputs: 0,
      numberOfOutputs: 1,
      outputChannelCount: [1],
    });
    this.ringNode.port.postMessage({ type: 'speed', value: this.speed });
    this.ringNode.port.onmessage = (ev: MessageEvent) => {
      const m = ev.data;
      if (m.type === 'progress') {
        this.queuedSamples = Number(m.queuedSamples || 0);
        this.currentMs = Math.round((Number(m.sourceSample || 0) * 1000) / 48000);
        this.emitCueIfChanged(this.currentMs);
        void this.maybePrefetchNext();
      } else if (m.type === 'underrun') {
        void this.rampGain(0.0, 10);
      } else if (m.type === 'ended') {
        this.isPlaying = false;
        this.callbacks.onEnded();
      }
    };

    // Load SoundTouch Worklet processor once, bypassing at 1.0x
    try {
      const [{ SoundTouchNode }, procMod] = await Promise.all([
        import('@soundtouchjs/audio-worklet'),
        import('@soundtouchjs/audio-worklet/processor?url'),
      ]);
      await SoundTouchNode.register(this.audioCtx, procMod.default);
      this.soundTouchCtor = SoundTouchNode;
    } catch {
      this.soundTouchCtor = null;
    }
    this.routeGraphForSpeed();

    if (!this.worker) {
      this.worker = new Worker(new URL('./opus-worker.ts', import.meta.url), { type: 'module' });
      this.worker.onmessage = (ev: MessageEvent) => {
        const res = ev.data;
        const resolver = this.pendingDecodeQueue.get(res.id);
        if (resolver) {
          this.pendingDecodeQueue.delete(res.id);
          resolver(res);
        }
      };
    }
  }

  private sendWorker(payload: Record<string, any>): Promise<any> {
    if (!this.worker) return Promise.reject(new Error('Worker not initialized'));
    const id = ++this.msgId;
    return new Promise((resolve, reject) => {
      this.pendingDecodeQueue.set(id, (res) => {
        if (res.type === 'error') reject(new Error(res.error));
        else resolve(res);
      });
      const transfer: Transferable[] = [];
      if (payload.headerBytes instanceof ArrayBuffer) transfer.push(payload.headerBytes);
      if (payload.chunkBytes instanceof ArrayBuffer) transfer.push(payload.chunkBytes);
      this.worker!.postMessage({ ...payload, id }, transfer);
    });
  }

  private async seekAndStream(targetMs: number): Promise<void> {
    if (!this.seekIndex || !this.ringNode) return;
    await this.rampGain(0.0, DECLICK_RAMP_MS);
    this.streamer.abortPending();

    const plan = computeSeekPlan(this.seekIndex, targetMs, 48000);
    // Re-initialize SoundTouchNode when speed != 1.0 so stale time-stretch overlap buffers drop cleanly
    this.routeGraphForSpeed();
    this.ringNode.port.postMessage({ type: 'clear', anchorSample: plan.targetSample });
    this.pendingTrimSamples = plan.trimLeadSamples;
    this.queuedSamples = 0;
    this.currentMs = Math.round((plan.targetSample * 1000) / 48000);
    this.emitCueIfChanged(this.currentMs);

    const header = await this.streamer.ensureHeader();
    await this.sendWorker({ type: 'reset', headerBytes: header.slice().buffer });
    this.nextBucketIdx = plan.startBucketIdx;

    // Decode pre-roll + exact target frame + lookahead bucket before un-muting GainNode
    await this.pullAndPushBucket();
    const minLeadTarget = 48000 * (this.seekIndex.chunkSeconds || 12);
    let safety = 0;
    while ((this.pendingTrimSamples > 0 || this.queuedSamples < minLeadTarget) && safety < 4) {
      if (this.nextBucketIdx >= this.seekIndex.points.length) break;
      await this.pullAndPushBucket();
      safety++;
    }
    if (this.isPlaying) {
      await this.rampGain(1.0, DECLICK_RAMP_MS);
    }
  }

  private prefetchInFlight = false;

  private async maybePrefetchNext(): Promise<void> {
    if (this.isDisposed || !this.isPlaying || this.prefetchInFlight) return;
    const minBufferSec = Math.max(4.0, (this.seekIndex?.chunkSeconds || 12.0) * 0.85);
    const bufferedSeconds = this.queuedSamples / 48000;
    if (bufferedSeconds < minBufferSec) {
      this.prefetchInFlight = true;
      try {
        await this.pullAndPushBucket();
      } finally {
        this.prefetchInFlight = false;
      }
    }
  }

  private async pullAndPushBucket(): Promise<void> {
    if (!this.seekIndex || !this.ringNode || this.isDisposed) return;
    if (this.nextBucketIdx >= this.seekIndex.points.length) {
      const flushed = await this.sendWorker({ type: 'flush' });
      if (flushed?.pcm && flushed.pcm.byteLength > 0) {
        this.pushPcmWithTrim(new Float32Array(flushed.pcm));
      }
      this.ringNode.port.postMessage({ type: 'eof' });
      return;
    }

    const idx = this.nextBucketIdx++;
    const bucket = await this.streamer.fetchBucket(idx);
    if (!bucket || this.isDisposed) return;
    const res = await this.sendWorker({ type: 'decode', chunkBytes: bucket.bytes.slice().buffer });
    if (res?.pcm && res.pcm.byteLength > 0 && this.ringNode && !this.isDisposed) {
      this.pushPcmWithTrim(new Float32Array(res.pcm));
    }
  }

  private pushPcmWithTrim(pcm: Float32Array): void {
    if (!this.ringNode || pcm.length === 0) return;
    let slice = pcm;
    if (this.pendingTrimSamples > 0) {
      if (this.pendingTrimSamples >= pcm.length) {
        this.pendingTrimSamples -= pcm.length;
        return;
      }
      slice = pcm.subarray(this.pendingTrimSamples);
      this.pendingTrimSamples = 0;
    }
    if (slice.length > 0) {
      const copy = new Float32Array(slice);
      this.queuedSamples += copy.length;
      this.ringNode.port.postMessage({ type: 'push', pcm: copy.buffer }, [copy.buffer]);
      if (this.isPlaying && this.masterGain && this.masterGain.gain.value < 0.05) {
        void this.rampGain(1.0, DECLICK_RAMP_MS);
      }
    }
  }

  private emitCueIfChanged(timeMs: number): void {
    const cues = this.timestamps?.cues || [];
    let active: TimestampCue | null = null;
    for (let i = 0; i < cues.length; i++) {
      const c = cues[i];
      if (timeMs >= c.startMs && timeMs <= c.endMs) {
        active = c;
        break;
      }
      if (c.startMs <= timeMs) active = c;
    }
    const nextId = active ? active.cueId : null;
    if (nextId !== this.lastCueId) {
      this.lastCueId = nextId;
    }
    this.callbacks.onTimeUpdate(timeMs, active);
  }
}
