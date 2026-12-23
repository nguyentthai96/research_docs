/**
 * AudioWorkletProcessor implementing a lock-free dynamic queue + 4-point cubic Hermite resampling
 * feeding downstream SoundTouchNode or Master GainNode for clickless 0.75x-2.0x playback.
 */

export function cubicHermite(ym1, y0, y1, y2, mu) {
  const mu2 = mu * mu;
  const a0 = -0.5 * ym1 + 1.5 * y0 - 1.5 * y1 + 0.5 * y2;
  const a1 = ym1 - 2.5 * y0 + 2.0 * y1 - 0.5 * y2;
  const a2 = -0.5 * ym1 + 0.5 * y1;
  const a3 = y0;
  return a0 * mu * mu2 + a1 * mu2 + a2 * mu + a3;
}

const WorkletBase = typeof AudioWorkletProcessor !== 'undefined' ? AudioWorkletProcessor : class {};

class PcmRingBufferProcessor extends WorkletBase {
  constructor() {
    super();
    this.chunks = [];
    this.chunkOffset = 0;
    this.totalQueuedSamples = 0;
    this.speed = 1.0;
    this.sourceCursorSamples = 0;
    this.streamEof = false;
    this.reportCounter = 0;
    this.fracPhase = 0;
    this.lastPoppedSample = 0;
    this.underrunNotified = false;

    this.port.onmessage = (event) => {
      const msg = event.data;
      if (msg.type === 'push') {
        const arr = new Float32Array(msg.pcm);
        if (arr.length > 0) {
          this.chunks.push(arr);
          this.totalQueuedSamples += arr.length;
          this.underrunNotified = false;
        }
      } else if (msg.type === 'speed') {
        this.speed = Math.min(2.5, Math.max(0.5, Number(msg.value) || 1.0));
      } else if (msg.type === 'clear') {
        this.chunks = [];
        this.chunkOffset = 0;
        this.totalQueuedSamples = 0;
        this.fracPhase = 0;
        this.lastPoppedSample = 0;
        this.sourceCursorSamples = Number(msg.anchorSample || 0);
        this.streamEof = false;
        this.underrunNotified = false;
      } else if (msg.type === 'eof') {
        this.streamEof = true;
      }
    };
  }

  popSample() {
    if (this.chunks.length === 0) return 0;
    const head = this.chunks[0];
    const val = head[this.chunkOffset++];
    this.totalQueuedSamples--;
    if (this.chunkOffset >= head.length) {
      this.chunks.shift();
      this.chunkOffset = 0;
    }
    this.lastPoppedSample = val;
    return val;
  }

  peekSample(ahead = 0) {
    let offset = this.chunkOffset + ahead;
    for (let i = 0; i < this.chunks.length; i++) {
      const c = this.chunks[i];
      if (offset < c.length) return c[offset];
      offset -= c.length;
    }
    return this.lastPoppedSample;
  }

  process(_inputs, outputs) {
    const output = outputs[0]?.[0];
    if (!output) return true;

    const frames = output.length;
    if (this.totalQueuedSamples === 0) {
      // Soft exponential decay from lastPoppedSample avoids hard step on underrun
      let s = this.lastPoppedSample;
      for (let i = 0; i < frames; i++) {
        s *= 0.85;
        output[i] = Math.abs(s) < 1e-6 ? 0 : s;
      }
      this.lastPoppedSample = Math.abs(s) < 1e-6 ? 0 : s;
      if (this.streamEof) {
        this.port.postMessage({ type: 'ended' });
        this.streamEof = false;
      } else if (!this.underrunNotified) {
        this.underrunNotified = true;
        this.port.postMessage({ type: 'underrun' });
      }
      return true;
    }

    for (let i = 0; i < frames; i++) {
      if (this.totalQueuedSamples <= 1) {
        output[i] = this.popSample();
        this.sourceCursorSamples++;
        if (this.totalQueuedSamples === 0) {
          let tail = this.lastPoppedSample;
          for (let j = i + 1; j < frames; j++) {
            tail *= 0.85;
            output[j] = Math.abs(tail) < 1e-6 ? 0 : tail;
          }
          this.lastPoppedSample = 0;
          break;
        }
      } else if (Math.abs(this.speed - 1.0) <= 1e-4 && this.fracPhase === 0) {
        output[i] = this.popSample();
        this.sourceCursorSamples++;
      } else {
        const sm1 = this.lastPoppedSample;
        const s0 = this.peekSample(0);
        const s1 = this.peekSample(1);
        const s2 = this.totalQueuedSamples >= 3 ? this.peekSample(2) : s1;
        output[i] = cubicHermite(sm1, s0, s1, s2, this.fracPhase);

        this.fracPhase += this.speed;
        const advance = Math.floor(this.fracPhase);
        if (advance > 0) {
          this.fracPhase -= advance;
          for (let k = 0; k < advance && this.totalQueuedSamples > 0; k++) {
            this.popSample();
            this.sourceCursorSamples++;
          }
        }
      }
    }

    this.reportCounter++;
    if (this.reportCounter >= 12) {
      this.reportCounter = 0;
      this.port.postMessage({
        type: 'progress',
        sourceSample: this.sourceCursorSamples,
        queuedSamples: this.totalQueuedSamples,
      });
    }
    return true;
  }
}

if (typeof registerProcessor === 'function') {
  registerProcessor('pcm-ring-buffer-processor', PcmRingBufferProcessor);
}
