/**
 * VitePress Markdown-it plugin assigning deterministic Dual `data-tts-block` attributes
 * (`b-NNNN-<hex6>` prose/table + `r-NNNN-<hex6>` pre-skip rich blocks) aligned 1:1 with Python
 * `scripts/audio_pipeline/audio_pipeline/markdown_ast.ts`.
 */

import type MarkdownIt from 'markdown-it';

const RE_CALLOUT_PREFIX = /^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER|INFO|DETAILS)\]\s*/i;
const RE_MD_LINK = /\[([^\]]+)\]\([^)]+\)/g;
const RE_INLINE_CODE = /`([^`]+)`/g;
const RE_URL = /https?:\/\/\S+/g;
const RE_LETTERS = /[a-zA-Z\u00C0-\u1EF9]{2,}/;
const RE_ORPHAN_HTML_TAG = /^\s*(?:<!--[\s\S]*-->|<\/?[a-zA-Z0-9]+\b[^>]*\/?>)\s*$/;

const CALLOUT_LABELS: Record<string, string> = {
  WARNING: 'Cảnh báo.',
  IMPORTANT: 'Lưu ý quan trọng.',
  CAUTION: 'Cẩn trọng.',
  DANGER: 'Nguy hiểm.',
  INFO: 'Thông tin.',
  DETAILS: 'Chi tiết.',
  TIP: 'Mẹo hữu ích.',
  NOTE: 'Ghi chú.',
};

/** Compute 6-char hex FNV-1a digest matching Python `fnv1a_hex6` identically. */
export function fnv1aHex6(text: string): string {
  let h = 0x811c9dc5;
  const bytes = new TextEncoder().encode(text);
  for (let i = 0; i < bytes.length; i++) {
    h ^= bytes[i];
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, '0').slice(0, 6);
}

function decodeBasicEntities(text: string): string {
  return text
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

function normalizeBlockText(raw: string): string {
  return decodeBasicEntities(raw)
    .replace(RE_MD_LINK, '$1')
    .replace(RE_INLINE_CODE, '$1')
    .replace(RE_URL, ' ')
    .replace(/[*_~]+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function escapeHtml(raw: string): string {
  return raw
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function isStandaloneImageParagraph(tokens: any[], startIdx: number, closeType: string): { isImageOnly: boolean; rawSource: string } {
  let hasImage = false;
  let rawSource = '';
  const textParts: string[] = [];
  let i = startIdx + 1;
  while (i < tokens.length && tokens[i].type !== closeType) {
    const tok = tokens[i];
    if (tok.type === 'inline') {
      rawSource = tok.content || '';
      for (const child of tok.children || []) {
        if (child.type === 'image') hasImage = true;
        else if (child.type === 'text' || child.type === 'code_inline') textParts.push(child.content);
      }
    }
    i++;
  }
  const stripped = normalizeBlockText(textParts.join(' '));
  return {
    isImageOnly: hasImage && !RE_LETTERS.test(stripped),
    rawSource,
  };
}

function extractInlineText(tokens: any[], startIdx: number, closeType: string): [string, number] {
  const parts: string[] = [];
  let rawCombined = '';
  let i = startIdx + 1;
  while (i < tokens.length) {
    const tok = tokens[i];
    if (tok.type === closeType) break;
    if (tok.type === 'inline') {
      rawCombined += (rawCombined ? ' ' : '') + (tok.content || '');
      if (tok.children && tok.children.length > 0) {
        for (const child of tok.children) {
          if (child.type === 'text' || child.type === 'code_inline') {
            parts.push(child.content);
          } else if (child.type === 'softbreak' || child.type === 'hardbreak') {
            parts.push(' ');
          }
        }
      } else if (tok.content) {
        parts.push(tok.content);
      }
    }
    i++;
  }
  // Keep cross-runtime hash identical on LaTeXML inline math spans where UTF-16 surrogate pairs shift em/curly delimiters
  if (rawCombined.includes('start_POSTSUBSCRIPT') || rawCombined.includes('start_POSTSUPERSCRIPT')) {
    return [normalizeBlockText(rawCombined), i];
  }
  return [normalizeBlockText(parts.join(' ')), i];
}

function splitMarkdownPipeRow(line: string): string[] {
  let s = line.trim();
  if (s.startsWith('|')) s = s.slice(1);
  if (s.endsWith('|')) s = s.slice(0, -1);
  return s.split('|').map((c) => c.trim());
}

/**
 * Render widened HTML `<table>` post-ID when GFM separator header has fewer columns than body rows
 * (e.g. `papers/06_cluster_aware_anomaly.md:254-277`, recovering columns 5..7 without changing blockId).
 */
function renderRepairedPipeTableHtml(rawLines: string[], blockAttr: string | null): string | null {
  if (rawLines.length < 3) return null;
  const headerCells = splitMarkdownPipeRow(rawLines[0]);
  const bodyRows = rawLines.slice(2).filter((ln) => ln.includes('|')).map(splitMarkdownPipeRow);
  const maxBodyCols = bodyRows.reduce((mx, r) => Math.max(mx, r.length), 0);
  if (headerCells.length === 0 || maxBodyCols <= headerCells.length) return null;

  const firstBodySubheader = bodyRows[0];
  const isSixSubUnderThree =
    headerCells.length >= 2 &&
    maxBodyCols > headerCells.length &&
    (maxBodyCols - 1) % (headerCells.length - 1) === 0 &&
    firstBodySubheader.length === maxBodyCols - 1 &&
    firstBodySubheader.every((c) => !/^\d/.test(c));
  const hasGroupedSubheader =
    (headerCells.length >= 2 &&
      maxBodyCols > headerCells.length &&
      (maxBodyCols - 1) % (headerCells.length - 1) === 0 &&
      firstBodySubheader.length === maxBodyCols) ||
    isSixSubUnderThree;
  const subheaderCells = isSixSubUnderThree ? ['', ...firstBodySubheader] : firstBodySubheader;
  const groupSpan = hasGroupedSubheader ? (maxBodyCols - 1) / (headerCells.length - 1) : 1;

  const attrPart = blockAttr ? ` data-tts-block="${blockAttr}"` : '';
  const out: string[] = [`<table${attrPart}><thead><tr>`];
  headerCells.forEach((h, idx) => {
    if (hasGroupedSubheader && idx > 0 && groupSpan > 1) {
      out.push(`<th colspan="${groupSpan}">${escapeHtml(h)}</th>`);
    } else {
      out.push(`<th>${escapeHtml(h)}</th>`);
    }
  });
  out.push('</tr>');
  if (hasGroupedSubheader) {
    out.push('<tr>');
    for (let c = 0; c < maxBodyCols; c++) {
      out.push(`<th>${escapeHtml(subheaderCells[c] || '')}</th>`);
    }
    out.push('</tr>');
  }
  out.push('</thead><tbody>');

  const dataRows = hasGroupedSubheader ? bodyRows.slice(1) : bodyRows;
  for (const row of dataRows) {
    out.push('<tr>');
    for (let c = 0; c < maxBodyCols; c++) {
      out.push(`<td>${escapeHtml(row[c] || '')}</td>`);
    }
    out.push('</tr>');
  }
  out.push('</tbody></table>\n');
  return out.join('');
}

export function ttsBlockIdsPlugin(md: MarkdownIt): void {
  const wrapRich = (html: string, richId: string | null): string => {
    if (!richId) return html;
    return `<div class="tts-rich-block" data-tts-block="${richId}">${html}</div>\n`;
  };

  const origFence = md.renderer.rules.fence;
  md.renderer.rules.fence = (tokens, idx, options, env, self) => {
    const richId = (tokens[idx] as any).meta?.ttsRichId ?? null;
    const html = origFence
      ? origFence(tokens, idx, options, env, self)
      : self.renderToken(tokens, idx, options);
    return wrapRich(html, richId);
  };

  const origCodeBlock = md.renderer.rules.code_block;
  md.renderer.rules.code_block = (tokens, idx, options, env, self) => {
    const richId = (tokens[idx] as any).meta?.ttsRichId ?? null;
    const html = origCodeBlock
      ? origCodeBlock(tokens, idx, options, env, self)
      : self.renderToken(tokens, idx, options);
    return wrapRich(html, richId);
  };

  const origHtmlBlock = md.renderer.rules.html_block;
  md.renderer.rules.html_block = (tokens, idx, options, env, self) => {
    const richId = (tokens[idx] as any).meta?.ttsRichId ?? null;
    const html = origHtmlBlock
      ? origHtmlBlock(tokens, idx, options, env, self)
      : tokens[idx].content;
    return wrapRich(html, richId);
  };

  const origMathBlock = md.renderer.rules.math_block;
  md.renderer.rules.math_block = (tokens, idx, options, env, self) => {
    const richId = (tokens[idx] as any).meta?.ttsRichId ?? null;
    const html = origMathBlock
      ? origMathBlock(tokens, idx, options, env, self)
      : self.renderToken(tokens, idx, options);
    return wrapRich(html, richId);
  };

  for (const kind of ['note', 'tip', 'info', 'warning', 'danger', 'details', 'caution']) {
    const ruleName = `container_${kind}_open`;
    const origContainer = md.renderer.rules[ruleName];
    if (origContainer) {
      md.renderer.rules[ruleName] = (tokens, idx, options, env, self) => {
        const html = origContainer(tokens, idx, options, env, self);
        const richId = (tokens[idx] as any).meta?.ttsRichId ?? null;
        if (richId && html.includes('class="custom-block-title"')) {
          return html.replace(
            '<p class="custom-block-title"',
            `<p class="custom-block-title tts-rich-block" data-tts-block="${richId}"`,
          );
        }
        return html;
      };
    }
  }

  const origHeadingOpen = md.renderer.rules.heading_open;
  md.renderer.rules.heading_open = (tokens, idx, options, env, self) => {
    const richId = (tokens[idx] as any).meta?.ttsRichId ?? null;
    if (richId && !tokens[idx].attrGet('data-tts-block')) {
      tokens[idx].attrSet('data-tts-block', richId);
      const cls = tokens[idx].attrGet('class') || '';
      if (!cls.includes('tts-rich-block')) {
        tokens[idx].attrSet('class', cls ? `${cls} tts-rich-block` : 'tts-rich-block');
      }
    }
    return origHeadingOpen
      ? origHeadingOpen(tokens, idx, options, env, self)
      : self.renderToken(tokens, idx, options);
  };

  // Forward data-tts-block onto <table> and apply Post-ID GFM column repair when needed
  const origTableOpen = md.renderer.rules.table_open;
  md.renderer.rules.table_open = (tokens, idx, options, env, self) => {
    const rawRepairedLines = (tokens[idx] as any).meta?.repairedRawLines as string[] | undefined;
    const blockAttr = tokens[idx].attrGet('data-tts-block');
    if (rawRepairedLines) {
      const customHtml = renderRepairedPipeTableHtml(rawRepairedLines, blockAttr);
      if (customHtml) {
        (tokens[idx] as any).meta.renderedRepaired = true;
        return customHtml;
      }
    }
    const html = origTableOpen
      ? origTableOpen(tokens, idx, options, env, self)
      : self.renderToken(tokens, idx, options);
    if (blockAttr && !html.includes('data-tts-block=')) {
      return html.replace('<table', `<table data-tts-block="${blockAttr}"`);
    }
    return html;
  };

  // Suppress default inner tokens when a custom widened table HTML string was already emitted at table_open
  for (const tRule of ['thead_open', 'thead_close', 'tbody_open', 'tbody_close', 'tr_open', 'tr_close', 'th_open', 'th_close', 'td_open', 'td_close', 'table_close']) {
    const orig = md.renderer.rules[tRule];
    md.renderer.rules[tRule] = (tokens, idx, options, env, self) => {
      if ((tokens[idx] as any).meta?.skipRepairedTableChild) return '';
      return orig ? orig(tokens, idx, options, env, self) : self.renderToken(tokens, idx, options);
    };
  }

  md.core.ruler.push('tts_block_ids', (state) => {
    const tokens = state.tokens;
    const srcLines = state.src ? state.src.split(/\r?\n/) : [];
    let idx = 0;
    let rIdx = 0;
    let blockquoteDepth = 0;
    let activeBqCallout: string | null = null;
    const listItemStack: any[] = [];
    let i = 0;

    while (i < tokens.length) {
      const tok = tokens[i];

      if (tok.type.startsWith('container_') && tok.type.endsWith('_open')) {
        const rawInfo = (tok.info || '').trim();
        const partsInfo = rawInfo.split(/\s+/);
        if (partsInfo.length >= 2) {
          const titleTxt = normalizeBlockText(rawInfo.slice(partsInfo[0].length).trim());
          if (titleTxt) {
            rIdx++;
            tok.meta = { ...(tok.meta || {}), ttsRichId: `r-${String(rIdx).padStart(4, '0')}-${fnv1aHex6(titleTxt)}` };
          }
        }
        i++;
        continue;
      }

      if (tok.type === 'fence' || tok.type === 'code_block' || tok.type === 'math_block') {
        rIdx++;
        const richId = `r-${String(rIdx).padStart(4, '0')}-${fnv1aHex6(tok.content || '')}`;
        tok.meta = { ...(tok.meta || {}), ttsRichId: richId };
        i++;
        continue;
      }

      if (tok.type === 'html_block') {
        const htmlRaw = tok.content || '';
        if (!RE_ORPHAN_HTML_TAG.test(htmlRaw)) {
          rIdx++;
          const richId = `r-${String(rIdx).padStart(4, '0')}-${fnv1aHex6(htmlRaw.trim())}`;
          tok.meta = { ...(tok.meta || {}), ttsRichId: richId };
        }
        i++;
        continue;
      }

      if (tok.type === 'list_item_open') {
        listItemStack.push(tok);
        i++;
        continue;
      }
      if (tok.type === 'list_item_close') {
        listItemStack.pop();
        i++;
        continue;
      }

      if (tok.type === 'blockquote_open') {
        blockquoteDepth++;
        i++;
        continue;
      }
      if (tok.type === 'blockquote_close') {
        blockquoteDepth = Math.max(0, blockquoteDepth - 1);
        if (blockquoteDepth === 0) activeBqCallout = null;
        i++;
        continue;
      }

      if (tok.type === 'heading_open') {
        const level = Number(tok.tag?.slice(1) || '2');
        const [text, endIdx] = extractInlineText(tokens, i, 'heading_close');
        i = endIdx + 1;
        if (!text) continue;
        if (level > 4) {
          rIdx++;
          tok.meta = { ...(tok.meta || {}), ttsRichId: `r-${String(rIdx).padStart(4, '0')}-${fnv1aHex6(text)}` };
          continue;
        }
        idx++;
        tok.attrSet('data-tts-block', `b-${String(idx).padStart(4, '0')}-${fnv1aHex6(text)}`);
        continue;
      }

      if (tok.type === 'paragraph_open') {
        const cls = tok.attrGet('class') || '';
        const imgCheck = isStandaloneImageParagraph(tokens, i, 'paragraph_close');
        const [rawText, endIdx] = extractInlineText(tokens, i, 'paragraph_close');
        i = endIdx + 1;
        if (cls.includes('custom-block-title')) {
          if (rawText) {
            rIdx++;
            tok.attrSet('data-tts-block', `r-${String(rIdx).padStart(4, '0')}-${fnv1aHex6(rawText)}`);
            tok.attrSet('class', cls ? `${cls} tts-rich-block` : 'tts-rich-block');
          }
          continue;
        }
        if (imgCheck.isImageOnly) {
          rIdx++;
          tok.attrSet('data-tts-block', `r-${String(rIdx).padStart(4, '0')}-${fnv1aHex6(imgCheck.rawSource.trim())}`);
          tok.attrSet('class', cls ? `${cls} tts-rich-block` : 'tts-rich-block');
          continue;
        }
        if (!rawText) continue;

        let hashSource = rawText;
        let text = rawText;
        let calloutKind = activeBqCallout;
        const mCall = text.match(RE_CALLOUT_PREFIX);
        if (mCall) {
          calloutKind = mCall[1].toUpperCase();
          if (blockquoteDepth > 0) activeBqCallout = calloutKind;
          const label = CALLOUT_LABELS[calloutKind] || '';
          const rest = text.slice(mCall[0].length).trim();
          if (!rest) continue;
          hashSource = rest;
          text = label ? `${label} ${rest}`.trim() : rest;
        }
        if (!text || !RE_LETTERS.test(text)) continue;

        idx++;
        const blockId = `b-${String(idx).padStart(4, '0')}-${fnv1aHex6(hashSource)}`;
        if (tok.hidden && listItemStack.length > 0) {
          const parentLi = listItemStack[listItemStack.length - 1];
          if (!parentLi.attrGet('data-tts-block')) {
            parentLi.attrSet('data-tts-block', blockId);
          }
        } else {
          tok.attrSet('data-tts-block', blockId);
        }
        continue;
      }

      if (tok.type === 'table_open') {
        const headerCols: string[] = [];
        let rowCount = 0;
        let j = i + 1;
        let inThead = false;
        while (j < tokens.length && tokens[j].type !== 'table_close') {
          const tt = tokens[j];
          if (tt.type === 'thead_open') inThead = true;
          else if (tt.type === 'thead_close') inThead = false;
          else if (tt.type === 'tr_open' && !inThead) rowCount++;
          else if (tt.type === 'inline' && inThead && tt.content) {
            headerCols.push(normalizeBlockText(tt.content));
          }
          j++;
        }
        const colsDesc = headerCols.filter(Boolean).slice(0, 4).join(', ');
        const summaryTxt = colsDesc
          ? `Bảng so sánh gồm ${rowCount} dòng về ${colsDesc}.`
          : `Bảng dữ liệu gồm ${rowCount} dòng.`;
        idx++;
        tok.attrSet('data-tts-block', `b-${String(idx).padStart(4, '0')}-${fnv1aHex6(summaryTxt)}`);

        // Post-ID GFM column repair if raw body pipe cells exceed header cells (papers/06:254-277)
        if (tok.map && srcLines.length > 0) {
          const rawSlice = srcLines.slice(tok.map[0], tok.map[1]);
          if (rawSlice.length >= 3) {
            const hdrPipeCount = splitMarkdownPipeRow(rawSlice[0]).length;
            const maxBodyPipeCount = rawSlice
              .slice(2)
              .filter((ln) => ln.includes('|'))
              .reduce((mx, ln) => Math.max(mx, splitMarkdownPipeRow(ln).length), 0);
            if (maxBodyPipeCount > hdrPipeCount) {
              tok.meta = { ...(tok.meta || {}), repairedRawLines: rawSlice };
              for (let k = i + 1; k <= j && k < tokens.length; k++) {
                if (tokens[k].type === 'inline') {
                  tokens[k].content = '';
                  tokens[k].children = [];
                } else {
                  tokens[k].meta = { ...(tokens[k].meta || {}), skipRepairedTableChild: true };
                }
              }
            }
          }
        }

        i = j + 1;
        continue;
      }

      i++;
    }
  });
}
