/**
 * End-to-end VitePress rich-player, dual-cadence (12s/4s) worklet seek math,
 * cubic Hermite resampler, XSS-safe UI helpers, and clean live-fallback DOM tests.
 */

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import esbuild from 'esbuild';
import { parse } from 'parse5';
import { resolveConfig, createMarkdownRenderer } from 'vitepress';
import { cubicHermite } from '../streaming/ring-buffer-processor.js';

const REPO_ROOT = path.resolve(import.meta.dirname, '../../..');
const TMP_BUNDLE_DIR = path.join(os.tmpdir(), 'research_docs_test_ts_bundles');

async function loadTsModule(relPathFromRepo) {
  fs.mkdirSync(TMP_BUNDLE_DIR, { recursive: true });
  const absIn = path.join(REPO_ROOT, relPathFromRepo);
  const outName = relPathFromRepo.replace(/[/.]/g, '_') + '.mjs';
  const absOut = path.join(TMP_BUNDLE_DIR, outName);
  await esbuild.build({
    entryPoints: [absIn],
    outfile: absOut,
    bundle: true,
    platform: 'node',
    format: 'esm',
    logLevel: 'silent',
  });
  return import(pathToFileURL(absOut).href);
}

// Minimal standards-compliant DOM/TreeWalker adapter backed by parse5 (0 extra npm deps)
function buildDomAdapter(html) {
  const docFrag = parse(html);
  const Node = { ELEMENT_NODE: 1, TEXT_NODE: 3 };
  const NodeFilter = { FILTER_ACCEPT: 1, FILTER_REJECT: 2, FILTER_SKIP: 3, SHOW_ELEMENT: 1, SHOW_TEXT: 4 };

  function wrapNode(raw, parentElement = null) {
    if (!raw) return null;
    if (raw.nodeName === '#text') {
      return {
        nodeType: Node.TEXT_NODE,
        textContent: raw.value || '',
        parentElement,
        childNodes: [],
      };
    }
    if (!raw.tagName && raw.nodeName !== '#document') return null;
    const tag = (raw.tagName || 'div').toLowerCase();
    const attrs = new Map((raw.attrs || []).map((a) => [a.name, a.value]));
    const classNames = new Set((attrs.get('class') || '').split(/\s+/).filter(Boolean));
    const el = {
      nodeType: Node.ELEMENT_NODE,
      tagName: tag.toUpperCase(),
      classList: { contains: (c) => classNames.has(c) },
      getAttribute: (k) => attrs.get(k) ?? null,
      ownerDocument: null,
      parentElement,
      childNodes: [],
      get textContent() {
        return this.childNodes.map((c) => c.textContent).join('');
      },
      querySelectorAll(sel) {
        const sels = sel.split(',').map((s) => s.trim()).filter(Boolean);
        const out = [];
        const matchSingle = (node, s) => {
          if (node.nodeType !== Node.ELEMENT_NODE) return false;
          if (s.includes(' ')) {
            const [pTag, cTag] = s.split(/\s+/);
            return node.tagName.toLowerCase() === cTag && Boolean(node._hasAncestorTag?.(pTag));
          }
          if (s.startsWith('.')) return node.classList.contains(s.slice(1));
          return node.tagName.toLowerCase() === s;
        };
        const visit = (cur) => {
          for (const ch of cur.childNodes) {
            if (ch.nodeType === Node.ELEMENT_NODE) {
              if (sels.some((s) => matchSingle(ch, s))) out.push(ch);
              visit(ch);
            }
          }
        };
        visit(this);
        return out;
      },
      querySelector(sel) {
        return this.querySelectorAll(sel)[0] || null;
      },
      _hasAncestorTag(t) {
        let p = this.parentElement;
        while (p) {
          if (p.tagName?.toLowerCase() === t.toLowerCase()) return true;
          p = p.parentElement;
        }
        return false;
      },
    };
    el.childNodes = (raw.childNodes || []).map((c) => wrapNode(c, el)).filter(Boolean);
    return el;
  }

  const root = wrapNode({ tagName: 'div', attrs: [{ name: 'class', value: 'vp-doc' }], childNodes: docFrag.childNodes });
  const doc = {
    defaultView: { NodeFilter, Node },
    createTreeWalker(container, _what, filter) {
      const flat = [];
      const traverse = (n) => {
        for (const ch of n.childNodes) {
          const decision = filter.acceptNode(ch);
          if (decision === NodeFilter.FILTER_REJECT) continue;
          if (decision === NodeFilter.FILTER_ACCEPT) flat.push(ch);
          if (ch.nodeType === Node.ELEMENT_NODE) traverse(ch);
        }
      };
      traverse(container);
      let idx = -1;
      return {
        nextNode() {
          idx++;
          return flat[idx] || null;
        },
      };
    },
  };
  const assignDoc = (n) => {
    n.ownerDocument = doc;
    n.childNodes.forEach(assignDoc);
  };
  assignDoc(root);
  return root;
}

test('computeSeekPlan supports backwards-compatible 12s and 4s buckets with >=80ms RFC 7845 pre-roll', async () => {
  const { computeSeekPlan, RFC7845_PREROLL_SAMPLES } = await loadTsModule('.vitepress/tts/streaming/worklet-player.ts');

  const legacy12s = {
    schemaVersion: '2.1',
    codec: 'opus',
    sampleRateHz: 48000,
    preSkipSamples: 312,
    initByteEnd: 800,
    totalBytes: 200000,
    totalDurationMs: 48000,
    chunkSeconds: 12.0,
    points: [
      { timeMs: 0, byteOffset: 800, byteLength: 30000, granulePos: 576000 },
      { timeMs: 12000, byteOffset: 30800, byteLength: 30000, granulePos: 1152000 },
      { timeMs: 24000, byteOffset: 60800, byteLength: 30000, granulePos: 1728000 },
    ],
  };

  // Seeking right on 12,020 ms falls <80ms into bucket 1 -> backs up to bucket 0 for pre-roll
  const pLegacyNearEdge = computeSeekPlan(legacy12s, 12020);
  assert.equal(pLegacyNearEdge.startBucketIdx, 0);
  assert.equal(pLegacyNearEdge.targetSample, Math.round(12.02 * 48000));
  assert.equal(pLegacyNearEdge.trimLeadSamples, pLegacyNearEdge.targetSample);
  assert.ok(pLegacyNearEdge.trimLeadSamples > RFC7845_PREROLL_SAMPLES);

  // New 4.0s buckets far inside bucket (>=80ms after bucket start) starts directly at bucket 1
  const new4s = {
    ...legacy12s,
    chunkSeconds: 4.0,
    points: [
      { timeMs: 0, byteOffset: 800, byteLength: 10000, granulePos: 192000 },
      { timeMs: 4000, byteOffset: 10800, byteLength: 10000, granulePos: 384000 },
      { timeMs: 8000, byteOffset: 20800, byteLength: 10000, granulePos: 576000 },
    ],
  };
  const pNewDeep = computeSeekPlan(new4s, 5500);
  assert.equal(pNewDeep.startBucketIdx, 1);
  assert.equal(pNewDeep.trimLeadSamples, Math.round(1.5 * 48000));
});

test('cubicHermite matches linear slope accurately and improves curvature continuity', () => {
  assert.ok(Math.abs(cubicHermite(0, 1, 2, 3, 0.5) - 1.5) < 1e-9);
  const val = cubicHermite(-0.2, 0.0, 0.4, 0.6, 0.25);
  assert.ok(Number.isFinite(val) && val > 0.05 && val < 0.25);
});

test('Rich UI helpers validate blockIds, format badges, ignore nested controls, and select scroll alignment', async () => {
  const ui = await loadTsModule('.vitepress/tts/rich-ui-helpers.ts');
  assert.equal(ui.isValidBlockId('b-0102-76ec19'), true);
  assert.equal(ui.isValidBlockId('r-0004-deadbe'), true);
  assert.equal(ui.isValidBlockId('"><script>alert(1)</script>'), false);

  const badge = ui.formatRichBadge({
    cueId: 'cue-0010',
    blockId: 'b-0102-76ec19',
    type: 'table',
    speaker: 'male_host',
    voiceName: 'Anh Khôi',
    startMs: 1000,
    endMs: 9000,
    textPreview: 'Bảng kết quả',
    subCueIndex: 1,
    subCueTotal: 3,
  });
  assert.ok(badge?.label.includes('(2/3)'));
  assert.equal(ui.shouldIgnoreBlockClick(true, ''), true);
  assert.equal(ui.shouldIgnoreBlockClick(false, 'selected text'), true);
  assert.equal(ui.shouldIgnoreBlockClick(false, '   '), false);
  assert.equal(ui.resolveScrollBlockMode('r-0001-aaaaaa', 'diagram', 180), 'nearest');
  assert.equal(ui.resolveScrollBlockMode('b-0002-bbbbbb', 'body', 310), 'nearest');
  assert.equal(ui.resolveScrollBlockMode('b-0002-bbbbbb', 'body', 80), 'center');

  const vueSrc = fs.readFileSync(path.join(REPO_ROOT, '.vitepress/theme/components/TTSPlayer.vue'), 'utf8');
  assert.equal(vueSrc.includes('v-html'), false, 'TTSPlayer.vue must never use v-html');
});

test('Live fallback text-extractor skips mjx-assistive-mml and summarizes papers/02 tables concisely', async () => {
  const { extractReadableText } = await loadTsModule('.vitepress/tts/preprocessing/text-extractor.ts');
  const cfg = await resolveConfig(REPO_ROOT);
  const md = await createMarkdownRenderer(REPO_ROOT, cfg.markdown, cfg.site.base);

  const p2Lines = fs.readFileSync(path.join(REPO_ROOT, 'papers/02_twibot22_benchmark.md'), 'utf8').split('\n');
  const tableSnippet = p2Lines.slice(685, 735).join('\n') + '\n\n$$E = mc^2$$\n\n```mermaid\nflowchart TD\nA-->B\n```\n';
  const renderedHtml = md.render(tableSnippet, {});
  const dom = buildDomAdapter(renderedHtml);
  const segments = extractReadableText(dom);
  const joined = segments.map((s) => s.text).join('\n');

  assert.equal(/Prev\., w\/o G, Diff\./.test(joined), false, 'Live fallback must NOT repeat cell header concatenation');
  assert.match(joined, /Bảng (?:gồm|dữ liệu gồm) \d+ dòng/, 'Table must produce qualified <thead> summary');
  assert.match(joined, /Công thức toán minh họa|Sơ đồ kiến trúc minh họa/, 'Non-table rich blocks emit short spoken notice');
});
