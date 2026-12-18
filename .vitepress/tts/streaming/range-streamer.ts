/**
 * HTTP 206 Partial Content Range Streamer with Seek Index binary search,
 * IndexedDB caching, AbortController cancellation, and 200-OK full-file fallback.
 */

import type { AudioManifestV21, AudioPartEntry, SeekIndex, SeekPoint, TimestampsDocument } from '../types';
import { TTSCache } from '../cache/indexeddb-cache';

let manifestPromise: Promise<AudioManifestV21 | null> | null = null;

export function joinAudioUrl(baseUrl: string, relUrl: string): string {
  const cleanBase = baseUrl.replace(/\/+$/, '');
  const cleanRel = relUrl.replace(/^\/+/, '');
  return `${cleanBase}/${cleanRel}`;
}

export function normalizePageSlug(relativePath: string): string {
  return relativePath
    .replace(/\.md$/i, '')
    .replace(/(^|\/)index$/i, '')
    .replace(/(^|\/)README$/i, '')
    .replace(/^\/+/, '');
}

/** Load and memoize audio-manifest.json v2.1 safely (returns null if missing/offline). */
export async function loadAudioManifest(manifestUrl = '/research_docs/audio/audio-manifest.json'): Promise<AudioManifestV21 | null> {
  if (typeof window === 'undefined') return null;
  if (!manifestPromise) {
    manifestPromise = (async () => {
      try {
        const res = await fetch(manifestUrl, { cache: 'no-cache' });
        if (!res.ok) return null;
        const data = (await res.json()) as AudioManifestV21;
        if (!data || data.schemaVersion !== '2.1' || !data.articles) return null;
        return data;
      } catch {
        return null;
      }
    })();
  }
  return manifestPromise;
}

export function resetManifestCache(): void {
  manifestPromise = null;
}

export class RangeStreamer {
  private baseUrl: string;
  private part: AudioPartEntry;
  private cache: TTSCache;
  private seekIndex: SeekIndex | null = null;
  private initBytes: Uint8Array | null = null;
  private abortController: AbortController | null = null;
  private fullFileBuffer: Uint8Array | null = null;

  constructor(baseUrl: string, part: AudioPartEntry, cache: TTSCache) {
    this.baseUrl = baseUrl;
    this.part = part;
    this.cache = cache;
  }

  get audioEndpoint(): string {
    return joinAudioUrl(this.baseUrl, this.part.audioUrl);
  }

  async loadMetadata(): Promise<{ seekIndex: SeekIndex; timestamps: TimestampsDocument }> {
    const [seekRes, tsRes] = await Promise.all([
      fetch(joinAudioUrl(this.baseUrl, this.part.seekIndexUrl)),
      fetch(joinAudioUrl(this.baseUrl, this.part.timestampsUrl)),
    ]);
    if (!seekRes.ok || !tsRes.ok) {
      throw new Error(`Failed to fetch part metadata (${seekRes.status}/${tsRes.status})`);
    }
    this.seekIndex = (await seekRes.json()) as SeekIndex;
    const timestamps = (await tsRes.json()) as TimestampsDocument;
    return { seekIndex: this.seekIndex, timestamps };
  }

  /** Fetch Ogg Opus header pages (`0 .. initByteEnd - 1`) once and keep in memory/cache. */
  async ensureHeader(): Promise<Uint8Array> {
    if (this.initBytes) return this.initBytes;
    if (!this.seekIndex) throw new Error('SeekIndex not loaded');
    const endByte = Math.max(0, this.seekIndex.initByteEnd - 1);
    const bytes = await this.fetchByteRange(0, endByte, 'header');
    this.initBytes = bytes;
    return bytes;
  }

  /** Locate seek bucket index covering target `timeMs` via binary search. */
  findBucketIndex(timeMs: number): number {
    const pts = this.seekIndex?.points || [];
    if (pts.length === 0) return 0;
    let lo = 0;
    let hi = pts.length - 1;
    let ans = 0;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (pts[mid].timeMs <= timeMs) {
        ans = mid;
        lo = mid + 1;
      } else {
        hi = mid - 1;
      }
    }
    return ans;
  }

  /** Fetch one seek bucket (`bytes=byteOffset..end`) and return decoded Ogg payload bytes. */
  async fetchBucket(bucketIdx: number): Promise<{ point: SeekPoint; bytes: Uint8Array } | null> {
    const pts = this.seekIndex?.points || [];
    if (bucketIdx < 0 || bucketIdx >= pts.length) return null;
    const pt = pts[bucketIdx];
    const start = pt.byteOffset;
    const end = pt.byteOffset + pt.byteLength - 1;
    const bytes = await this.fetchByteRange(start, end, `b${bucketIdx}`);
    return { point: pt, bytes };
  }

  abortPending(): void {
    if (this.abortController) {
      this.abortController.abort();
      this.abortController = null;
    }
  }

  private async fetchByteRange(start: number, end: number, tag: string): Promise<Uint8Array> {
    const cacheKey = `${this.part.sha256}:${tag}:${start}-${end}`;
    const cached = await this.cache.getRange(cacheKey);
    if (cached) {
      return new Uint8Array(cached);
    }

    if (this.fullFileBuffer) {
      return this.fullFileBuffer.slice(start, end + 1);
    }

    this.abortController = new AbortController();
    const res = await fetch(this.audioEndpoint, {
      headers: { Range: `bytes=${start}-${end}` },
      signal: this.abortController.signal,
    });

    if (res.status === 206) {
      const buf = await res.arrayBuffer();
      await this.cache.putRange(cacheKey, buf);
      return new Uint8Array(buf);
    }

    // Fallback gracefully if proxy/CDN ignores Range header and returns 200 full body
    if (res.status === 200) {
      const fullBuf = new Uint8Array(await res.arrayBuffer());
      this.fullFileBuffer = fullBuf;
      const sliced = fullBuf.slice(start, end + 1);
      await this.cache.putRange(cacheKey, sliced.buffer.slice(sliced.byteOffset, sliced.byteOffset + sliced.byteLength));
      return sliced;
    }

    throw new Error(`HTTP Range fetch failed with status ${res.status}`);
  }
}
