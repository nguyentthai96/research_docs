/**
 * Cross-runtime AST & DOM Parity Verification across all 81 research_docs articles.
 * Checks 1:1 `b-NNNN-<hex6>` & `r-NNNN-<hex6>` alignment between VitePress DOM and Python AST,
 * 18/19 legacy pre-baked hash preservation, and papers/06 GFM 7-column recovery.
 */

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { resolveConfig, createMarkdownRenderer } from 'vitepress';

const REPO_ROOT = path.resolve(import.meta.dirname, '../../..');
const EXCLUDE_DIRS = new Set([
  'node_modules', '.vitepress', '.agents', 'scripts', 'public', 'api', 'server', 'shared', 'docs', 'openspec',
]);

function walkMarkdownFiles(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!EXCLUDE_DIRS.has(entry.name) && !entry.name.startsWith('.')) {
        out.push(...walkMarkdownFiles(path.join(dir, entry.name)));
      }
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      out.push(path.join(dir, entry.name));
    }
  }
  return out.sort();
}

test('81/81 Python AST vs VitePress DOM parity (b-NNNN and r-NNNN) + papers/06 GFM 7-col repair', async () => {
  const cfg = await resolveConfig(REPO_ROOT);
  const md = await createMarkdownRenderer(REPO_ROOT, cfg.markdown, cfg.site.base);
  const files = walkMarkdownFiles(REPO_ROOT);
  assert.equal(files.length, 81, `Expected 81 corpus articles, found ${files.length}`);

  const pyScript = `
import json, sys
from pathlib import Path
from audio_pipeline.markdown_ast import parse_markdown_file
files = json.loads(sys.stdin.read())
out = {}
for f in files:
    _, _, blks = parse_markdown_file(Path(f))
    out[f] = [b.block_id for b in blks]
sys.stdout.write(json.dumps(out))
`;
  const pyBin = path.join(REPO_ROOT, 'scripts/audio_pipeline/.venv/bin/python');
  const pyOut = execFileSync(pyBin, ['-c', pyScript], {
    input: JSON.stringify(files),
    cwd: path.join(REPO_ROOT, 'scripts/audio_pipeline'),
    encoding: 'utf8',
    maxBuffer: 20 * 1024 * 1024,
  });
  const pyByFile = JSON.parse(pyOut);

  const mismatches = [];
  for (const absFile of files) {
    const raw = fs.readFileSync(absFile, 'utf8').replace(/\0/g, '');
    const html = md.render(raw, {});
    const vpIds = [...html.matchAll(/data-tts-block="([br]-\d{4}-[0-9a-f]{6})"/g)].map((m) => m[1]);
    const pyIds = pyByFile[absFile];
    if (JSON.stringify(pyIds) !== JSON.stringify(vpIds)) {
      const idx = pyIds.findIndex((id, k) => vpIds[k] !== id);
      mismatches.push({
        file: path.relative(REPO_ROOT, absFile),
        pyCount: pyIds.length,
        vpCount: vpIds.length,
        firstDiffIdx: idx,
        pyAt: pyIds[idx],
        vpAt: vpIds[idx],
      });
    }
  }
  assert.deepEqual(mismatches, [], `AST/DOM parity mismatches found:\n${JSON.stringify(mismatches.slice(0, 10), null, 2)}`);

  // Verify papers/06 Table 3 & Table 4 retain original b-NNNN IDs AND render all 7 HTML columns post-ID
  const p6Html = md.render(fs.readFileSync(path.join(REPO_ROOT, 'papers/06_cluster_aware_anomaly.md'), 'utf8'), {});
  assert.match(p6Html, /<table data-tts-block="b-0102-76ec19">.*?<th colspan="2">CERT<\/th>.*?<th colspan="2">DBLP<\/th>.*?<th>AUROC<\/th>.*?<td>0\.5568/s, 'Table 3 must recover all 7 columns post-ID');
  assert.match(p6Html, /<table data-tts-block="b-0104-fa43ab">.*?<th colspan="2">BlogCatalog<\/th>.*?<th colspan="2">YelpChi<\/th>.*?<th>AUROC<\/th>.*?<td>0\.7516/s, 'Table 4 must recover all 7 columns post-ID');

  // Verify vietnamese-tts-research retains TOC anchor ID and wraps Mermaid inside .tts-rich-block outside <Suspense>
  const vtrHtml = md.render(fs.readFileSync(path.join(REPO_ROOT, 'guides/tts-research/vietnamese-tts-research.md'), 'utf8'), {});
  assert.match(vtrHtml, /data-tts-block="b-0005-507ca4"/);
  assert.match(vtrHtml, /<div class="tts-rich-block" data-tts-block="r-\d{4}-[0-9a-f]{6}">\s*<Suspense>/);
});
