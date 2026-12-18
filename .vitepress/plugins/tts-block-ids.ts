/**
 * VitePress Markdown-it plugin assigning deterministic `data-tts-block` attributes
 * aligned 1:1 with Python `scripts/audio_pipeline/audio_pipeline/markdown_ast.py`.
 */

import type MarkdownIt from 'markdown-it';

const RE_CALLOUT_PREFIX = /^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*/i;
const RE_MD_LINK = /\[([^\]]+)\]\([^)]+\)/g;
const RE_INLINE_CODE = /`([^`]+)`/g;
const RE_URL = /https?:\/\/\S+/g;
const RE_LETTERS = /[a-zA-Z\u00C0-\u1EF9]{2,}/;

const CALLOUT_LABELS: Record<string, string> = {
  WARNING: 'Cảnh báo.',
  IMPORTANT: 'Lưu ý quan trọng.',
  CAUTION: 'Cẩn trọng.',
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

function normalizeBlockText(raw: string): string {
  return raw
    .replace(RE_MD_LINK, '$1')
    .replace(RE_INLINE_CODE, '$1')
    .replace(RE_URL, ' ')
    .replace(/[*_~]+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function extractInlineText(tokens: any[], startIdx: number, closeType: string): [string, number] {
  const parts: string[] = [];
  let i = startIdx + 1;
  while (i < tokens.length) {
    const tok = tokens[i];
    if (tok.type === closeType) break;
    if (tok.type === 'inline') {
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
  return [normalizeBlockText(parts.join(' ')), i];
}

export function ttsBlockIdsPlugin(md: MarkdownIt): void {
  // Ensure VitePress custom table_open renderer forwards data-tts-block onto <table>
  const origTableOpen = md.renderer.rules.table_open;
  md.renderer.rules.table_open = (tokens, idx, options, env, self) => {
    const blockAttr = tokens[idx].attrGet('data-tts-block');
    const html = origTableOpen
      ? origTableOpen(tokens, idx, options, env, self)
      : self.renderToken(tokens, idx, options);
    if (blockAttr && !html.includes('data-tts-block=')) {
      return html.replace('<table', `<table data-tts-block="${blockAttr}"`);
    }
    return html;
  };

  md.core.ruler.push('tts_block_ids', (state) => {
    const tokens = state.tokens;
    let idx = 0;
    let blockquoteDepth = 0;
    let activeBqCallout: string | null = null;
    const listItemStack: any[] = [];
    let i = 0;

    while (i < tokens.length) {
      const tok = tokens[i];

      if (tok.type === 'fence' || tok.type === 'code_block' || tok.type === 'html_block') {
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
        if (!text || level > 4) continue;
        idx++;
        tok.attrSet('data-tts-block', `b-${String(idx).padStart(4, '0')}-${fnv1aHex6(text)}`);
        continue;
      }

      if (tok.type === 'paragraph_open') {
        const cls = tok.attrGet('class') || '';
        const [rawText, endIdx] = extractInlineText(tokens, i, 'paragraph_close');
        i = endIdx + 1;
        if (cls.includes('custom-block-title') || !rawText) continue;

        let hashSource = rawText;
        let text = rawText;
        let calloutKind = activeBqCallout;
        const mCall = text.match(RE_CALLOUT_PREFIX);
        if (mCall) {
          calloutKind = mCall[1].toUpperCase();
          if (blockquoteDepth > 0) activeBqCallout = calloutKind;
          const label = CALLOUT_LABELS[calloutKind] || '';
          const rest = text.slice(mCall[0].length).trim();
          hashSource = rest;
          text = label ? `${label} ${rest}`.trim() : rest;
        }
        if (!text || !RE_LETTERS.test(text)) continue;

        idx++;
        const blockId = `b-${String(idx).padStart(4, '0')}-${fnv1aHex6(hashSource)}`;
        // Tight list items set paragraph_open.hidden = true; attach attribute to parent <li> instead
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
        i = j + 1;
        const colsDesc = headerCols.filter(Boolean).slice(0, 4).join(', ');
        const summaryTxt = colsDesc
          ? `Bảng so sánh gồm ${rowCount} dòng về ${colsDesc}.`
          : `Bảng dữ liệu gồm ${rowCount} dòng.`;
        idx++;
        tok.attrSet('data-tts-block', `b-${String(idx).padStart(4, '0')}-${fnv1aHex6(summaryTxt)}`);
        continue;
      }

      i++;
    }
  });
}
