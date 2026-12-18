/**
 * Dedicated Vite Module Web Worker wrapping Wasm OggOpusDecoder.
 * Offloads all Opus Wasm decoding off the main UI thread.
 */

import { OggOpusDecoder } from 'ogg-opus-decoder';

let decoder: OggOpusDecoder | null = null;

async function ensureDecoder(): Promise<OggOpusDecoder> {
  if (!decoder) {
    decoder = new OggOpusDecoder({ forceStereo: false });
    await decoder.ready;
  }
  return decoder;
}

export type WorkerRequest =
  | { id: number; type: 'init'; headerBytes: ArrayBuffer }
  | { id: number; type: 'decode'; chunkBytes: ArrayBuffer }
  | { id: number; type: 'reset'; headerBytes: ArrayBuffer }
  | { id: number; type: 'flush' }
  | { id: number; type: 'dispose' };

self.onmessage = async (event: MessageEvent<WorkerRequest>) => {
  const msg = event.data;
  try {
    if (msg.type === 'init') {
      const dec = await ensureDecoder();
      await dec.reset();
      await dec.decode(new Uint8Array(msg.headerBytes));
      self.postMessage({ id: msg.id, type: 'ready' });
      return;
    }

    if (msg.type === 'reset') {
      const dec = await ensureDecoder();
      await dec.reset();
      await dec.decode(new Uint8Array(msg.headerBytes));
      self.postMessage({ id: msg.id, type: 'ready' });
      return;
    }

    if (msg.type === 'decode') {
      const dec = await ensureDecoder();
      const decoded = await dec.decode(new Uint8Array(msg.chunkBytes));
      const monoOrCh0 = decoded?.channelData?.[0] ?? new Float32Array(0);
      const copy = new Float32Array(monoOrCh0);
      (self as unknown as Worker).postMessage(
        {
          id: msg.id,
          type: 'pcm',
          pcm: copy.buffer,
          sampleRate: decoded.sampleRate,
          samplesDecoded: decoded.samplesDecoded,
        },
        [copy.buffer]
      );
      return;
    }

    if (msg.type === 'flush') {
      if (decoder) {
        const flushed = await decoder.flush();
        const ch0 = flushed?.channelData?.[0] ?? new Float32Array(0);
        const copy = new Float32Array(ch0);
        (self as unknown as Worker).postMessage(
          { id: msg.id, type: 'pcm', pcm: copy.buffer, sampleRate: flushed.sampleRate, samplesDecoded: flushed.samplesDecoded },
          [copy.buffer]
        );
      } else {
        self.postMessage({ id: msg.id, type: 'pcm', pcm: new ArrayBuffer(0), sampleRate: 48000, samplesDecoded: 0 });
      }
      return;
    }

    if (msg.type === 'dispose') {
      if (decoder) {
        decoder.free();
        decoder = null;
      }
      self.postMessage({ id: msg.id, type: 'disposed' });
    }
  } catch (err) {
    self.postMessage({
      id: msg.id,
      type: 'error',
      error: (err as Error)?.message || 'Opus worker error',
    });
  }
};
