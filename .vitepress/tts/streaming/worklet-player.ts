/**
 * Browser-only Pre-baked Stream Controller orchestrating RangeStreamer,
 * OpusDecoderWorker, PcmRingBuffer AudioWorklet, and @soundtouchjs/audio-worklet.
 */

import type { AudioPartEntry, SeekIndex, TimestampCue, TimestampsDocument } from '../types';
import { TTSCache } from '../cache/indexeddb-cache';
import { RangeStreamer } from './range-streamer';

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
  private soundTouchNode: any = null;
  private msgId = 0;
  private pendingDecodeQueue = new Map<number, (data: any) => void>();
  private nextBucketIdx = 0;
  private queuedSamples = 0;
  private currentMs = 0;
  private speed = 1.0;
  private isPlaying = false;
  private isDisposed = false;
  private lastCueId: string | null = null;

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
    if (this.audioCtx && this.audioCtx.state === 'running') {
      await this.audioCtx.suspend();
    }
  }

  async resume(): Promise<void> {
    if (!this.audioCtx) return;
    this.isPlaying = true;
    await this.audioCtx.resume();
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
    this.speed = Math.min(2.0, Math.max(0.75, newSpeed));
    this.ringNode?.port.postMessage({ type: 'speed', value: this.speed });
    if (this.soundTouchNode) {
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
    if (this.audioCtx) {
      this.audioCtx.close().catch(() => {});
      this.audioCtx = null;
    }
    this.pendingDecodeQueue.clear();
  }

  private async ensureAudioGraph(): Promise<void> {
    if (this.audioCtx && this.ringNode) return;

    this.audioCtx = new AudioContext({ sampleRate: 48000 });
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
      } else if (m.type === 'ended') {
        this.isPlaying = false;
        this.callbacks.onEnded();
      }
    };

    // Connect downstream SoundTouch AudioWorklet for pitch-preserving speed scaling
    try {
      const [{ SoundTouchNode }, procMod] = await Promise.all([
        import('@soundtouchjs/audio-worklet'),
        import('@soundtouchjs/audio-worklet/processor?url'),
      ]);
      await SoundTouchNode.register(this.audioCtx, procMod.default);
      this.soundTouchNode = new SoundTouchNode({ context: this.audioCtx, outputChannelCount: 1 });
      this.soundTouchNode.playbackRate.value = this.speed;
      this.soundTouchNode.pitch.value = 1.0;
      this.ringNode.connect(this.soundTouchNode);
      this.soundTouchNode.connect(this.audioCtx.destination);
    } catch {
      // Safe fallback to direct ringNode -> destination if SoundTouch registration fails
      this.ringNode.connect(this.audioCtx.destination);
    }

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
    this.streamer.abortPending();
    const bucketIdx = this.streamer.findBucketIndex(targetMs);
    const pt = this.seekIndex.points[bucketIdx];
    const anchorMs = pt ? pt.timeMs : 0;
    const anchorSample = Math.round((anchorMs / 1000) * 48000);

    this.ringNode.port.postMessage({ type: 'clear', anchorSample });
    this.queuedSamples = 0;
    this.currentMs = anchorMs;
    this.emitCueIfChanged(anchorMs);

    const header = await this.streamer.ensureHeader();
    await this.sendWorker({ type: 'reset', headerBytes: header.slice().buffer });
    this.nextBucketIdx = bucketIdx;

    // Fetch & decode initial bucket + 1 lookahead bucket before reporting ready
    await this.pullAndPushBucket();
    if (this.queuedSamples < 48000 * 12) {
      await this.pullAndPushBucket();
    }
  }

  private prefetchInFlight = false;

  private async maybePrefetchNext(): Promise<void> {
    if (this.isDisposed || !this.isPlaying || this.prefetchInFlight) return;
    const bufferedSeconds = this.queuedSamples / 48000;
    // Keep >= 10s of decoded audio ahead in RingBuffer
    if (bufferedSeconds < 10.0) {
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
        this.ringNode.port.postMessage({ type: 'push', pcm: flushed.pcm }, [flushed.pcm]);
      }
      this.ringNode.port.postMessage({ type: 'eof' });
      return;
    }

    const idx = this.nextBucketIdx++;
    const bucket = await this.streamer.fetchBucket(idx);
    if (!bucket || this.isDisposed) return;
    const res = await this.sendWorker({ type: 'decode', chunkBytes: bucket.bytes.slice().buffer });
    if (res?.pcm && res.pcm.byteLength > 0 && this.ringNode && !this.isDisposed) {
      this.queuedSamples += Number(res.samplesDecoded || 0);
      this.ringNode.port.postMessage({ type: 'push', pcm: res.pcm }, [res.pcm]);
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
