// IndexedDB Audio Cache Manager (Segment Blobs + Streaming Byte Ranges)

import type { TTSCacheEntry } from '../types';

const DB_NAME = 'tts-audio-cache';
const DB_VERSION = 2;
const STORE_NAME = 'audio';
const STREAM_STORE = 'streaming';

export interface StreamCacheEntry {
  key: string;
  data: ArrayBuffer;
  timestamp: number;
  sizeBytes: number;
}

export class TTSCache {
  private db: IDBDatabase | null = null;
  private maxSizeMB: number;

  constructor(maxSizeMB = 200) {
    this.maxSizeMB = maxSizeMB;
  }

  async open(): Promise<void> {
    if (this.db) return;
    if (typeof indexedDB === 'undefined') return;
    return new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: 'hash' });
          store.createIndex('timestamp', 'timestamp');
          store.createIndex('engine', 'engine');
        }
        if (!db.objectStoreNames.contains(STREAM_STORE)) {
          const streamStore = db.createObjectStore(STREAM_STORE, { keyPath: 'key' });
          streamStore.createIndex('timestamp', 'timestamp');
        }
      };
      request.onsuccess = () => {
        this.db = request.result;
        resolve();
      };
      request.onerror = () => reject(request.error);
    });
  }

  /** Generate SHA-256 content hash for legacy live synthesis cache key */
  async hash(text: string, voice: string, speed: number): Promise<string> {
    const data = `${text}|${voice}|${speed}`;
    const buffer = await crypto.subtle.digest(
      'SHA-256',
      new TextEncoder().encode(data)
    );
    return Array.from(new Uint8Array(buffer))
      .map((b) => b.toString(16).padStart(2, '0'))
      .join('')
      .slice(0, 32);
  }

  /** Get cached audio by hash */
  async get(hash: string): Promise<TTSCacheEntry | null> {
    await this.open();
    if (!this.db) return null;
    return new Promise((resolve) => {
      const tx = this.db!.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const request = store.get(hash);
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => resolve(null);
    });
  }

  /** Store legacy synthesized segment Blob */
  async put(
    hash: string,
    audio: Blob,
    engine: string,
    voice: string,
    speed: number
  ): Promise<void> {
    await this.open();
    if (!this.db) return;
    await this.evictIfNeeded();

    const entry: TTSCacheEntry = {
      hash,
      audio,
      engine,
      voice,
      speed,
      timestamp: Date.now(),
      sizeBytes: audio.size,
    };

    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const request = store.put(entry);
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  /** Retrieve cached Opus HTTP Range chunk or metadata ArrayBuffer */
  async getRange(key: string): Promise<ArrayBuffer | null> {
    await this.open();
    if (!this.db) return null;
    return new Promise((resolve) => {
      const tx = this.db!.transaction(STREAM_STORE, 'readonly');
      const store = tx.objectStore(STREAM_STORE);
      const req = store.get(key);
      req.onsuccess = () => {
        const hit = req.result as StreamCacheEntry | undefined;
        resolve(hit ? hit.data : null);
      };
      req.onerror = () => resolve(null);
    });
  }

  /** Persist fetched Opus byte range with shared LRU quota enforcement */
  async putRange(key: string, data: ArrayBuffer): Promise<void> {
    await this.open();
    if (!this.db) return;
    await this.evictIfNeeded();
    const entry: StreamCacheEntry = {
      key,
      data,
      timestamp: Date.now(),
      sizeBytes: data.byteLength,
    };
    return new Promise((resolve) => {
      const tx = this.db!.transaction(STREAM_STORE, 'readwrite');
      const store = tx.objectStore(STREAM_STORE);
      const req = store.put(entry);
      req.onsuccess = () => resolve();
      req.onerror = () => resolve();
    });
  }

  /** Get cache statistics across both segment and streaming stores */
  async getStats(): Promise<{ count: number; totalSizeMB: number }> {
    const entries = await this.getAll();
    const streamEntries = await this.getAllStream();
    const totalBytes =
      entries.reduce((sum, e) => sum + e.sizeBytes, 0) +
      streamEntries.reduce((sum, e) => sum + e.sizeBytes, 0);
    return {
      count: entries.length + streamEntries.length,
      totalSizeMB: Math.round((totalBytes / (1024 * 1024)) * 100) / 100,
    };
  }

  /** Clear all cached audio and streamed byte ranges */
  async clear(): Promise<void> {
    await this.open();
    if (!this.db) return;
    await Promise.all([
      new Promise<void>((resolve) => {
        const tx = this.db!.transaction(STORE_NAME, 'readwrite');
        const req = tx.objectStore(STORE_NAME).clear();
        req.onsuccess = () => resolve();
        req.onerror = () => resolve();
      }),
      new Promise<void>((resolve) => {
        const tx = this.db!.transaction(STREAM_STORE, 'readwrite');
        const req = tx.objectStore(STREAM_STORE).clear();
        req.onsuccess = () => resolve();
        req.onerror = () => resolve();
      }),
    ]);
  }

  /** Evict oldest entries across both stores if cache exceeds max size */
  private async evictIfNeeded(): Promise<void> {
    const [entries, streamEntries] = await Promise.all([this.getAll(), this.getAllStream()]);
    const totalSize =
      entries.reduce((sum, e) => sum + e.sizeBytes, 0) +
      streamEntries.reduce((sum, e) => sum + e.sizeBytes, 0);
    const maxBytes = this.maxSizeMB * 1024 * 1024;
    if (totalSize <= maxBytes) return;

    const combined = [
      ...entries.map((e) => ({ store: STORE_NAME, key: e.hash, ts: e.timestamp })),
      ...streamEntries.map((e) => ({ store: STREAM_STORE, key: e.key, ts: e.timestamp })),
    ].sort((a, b) => a.ts - b.ts);

    const dropCount = Math.max(1, Math.ceil(combined.length * 0.25));
    const tx = this.db!.transaction([STORE_NAME, STREAM_STORE], 'readwrite');
    for (const item of combined.slice(0, dropCount)) {
      tx.objectStore(item.store).delete(item.key);
    }
  }

  private async getAll(): Promise<TTSCacheEntry[]> {
    await this.open();
    if (!this.db) return [];
    return new Promise((resolve) => {
      const tx = this.db!.transaction(STORE_NAME, 'readonly');
      const request = tx.objectStore(STORE_NAME).getAll();
      request.onsuccess = () => resolve(request.result || []);
      request.onerror = () => resolve([]);
    });
  }

  private async getAllStream(): Promise<StreamCacheEntry[]> {
    await this.open();
    if (!this.db) return [];
    return new Promise((resolve) => {
      const tx = this.db!.transaction(STREAM_STORE, 'readonly');
      const request = tx.objectStore(STREAM_STORE).getAll();
      request.onsuccess = () => resolve(request.result || []);
      request.onerror = () => resolve([]);
    });
  }
}
