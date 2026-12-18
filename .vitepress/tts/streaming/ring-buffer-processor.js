/**
 * AudioWorkletProcessor implementing a lock-free dynamic queue + fractional resampling
 * feeding downstream SoundTouchNode for pitch-preserving 0.75x-2.0x playback.
 */

class PcmRingBufferProcessor extends AudioWorkletProcessor {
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

    this.port.onmessage = (event) => {
      const msg = event.data;
      if (msg.type === 'push') {
        const arr = new Float32Array(msg.pcm);
        if (arr.length > 0) {
          this.chunks.push(arr);
          this.totalQueuedSamples += arr.length;
        }
      } else if (msg.type === 'speed') {
        this.speed = Math.min(2.5, Math.max(0.5, Number(msg.value) || 1.0));
      } else if (msg.type === 'clear') {
        this.chunks = [];
        this.chunkOffset = 0;
        this.totalQueuedSamples = 0;
        this.fracPhase = 0;
        this.sourceCursorSamples = Number(msg.anchorSample || 0);
        this.streamEof = false;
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
    return val;
  }

  peekSample(ahead = 0) {
    let offset = this.chunkOffset + ahead;
    for (let i = 0; i < this.chunks.length; i++) {
      const c = this.chunks[i];
      if (offset < c.length) return c[offset];
      offset -= c.length;
    }
    return 0;
  }

  process(_inputs, outputs) {
    const output = outputs[0]?.[0];
    if (!output) return true;

    const frames = output.length;
    if (this.totalQueuedSamples === 0) {
      output.fill(0);
      if (this.streamEof) {
        this.port.postMessage({ type: 'ended' });
        this.streamEof = false;
      }
      return true;
    }

    for (let i = 0; i < frames; i++) {
      if (this.totalQueuedSamples <= 1) {
        output[i] = this.popSample();
        this.sourceCursorSamples++;
        if (this.totalQueuedSamples === 0) {
          output.fill(0, i + 1);
          break;
        }
      } else {
        const s0 = this.peekSample(0);
        const s1 = this.peekSample(1);
        output[i] = s0 + (s1 - s0) * this.fracPhase;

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

registerProcessor('pcm-ring-buffer-processor', PcmRingBufferProcessor);
