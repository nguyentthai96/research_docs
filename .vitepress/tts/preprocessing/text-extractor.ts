// Text Extractor — Extract readable text segments from page content for live browser fallback.
// Rejects mjx-assistive-mml/math duplicates, summarizes <thead> columns <=4 groups, and announces rich blocks.

import type { TextSegment } from '../types';

const RE_LATEXML_SRE = /\b(?:italic|bold|bold_italic|caligraphic|blackboard)_[A-Za-z0-9]+|\b(?:start|end)_POST(?:SUB|SUPER)SCRIPT\b/g;

function extractTableQualifiedSummary(tableEl: Element): string {
  const thGroups: string[] = [];
  const headRows = Array.from(tableEl.querySelectorAll('thead tr'));
  if (headRows.length > 0) {
    const primaryHeaders = Array.from(headRows[0].querySelectorAll('th, td')).map((c) => cleanText(c.textContent || '')).filter(Boolean);
    for (const h of primaryHeaders) {
      if (!thGroups.includes(h)) thGroups.push(h);
    }
  } else {
    const firstRow = tableEl.querySelector('tr');
    if (firstRow) {
      for (const cell of Array.from(firstRow.querySelectorAll('th, td'))) {
        const txt = cleanText(cell.textContent || '');
        if (txt && !thGroups.includes(txt)) thGroups.push(txt);
      }
    }
  }
  const bodyCount = Math.max(0, tableEl.querySelectorAll('tbody tr').length || (tableEl.querySelectorAll('tr').length - headRows.length));
  const groupsDesc = thGroups.slice(0, 4).join(', ');
  if (groupsDesc) {
    return `Bảng gồm ${bodyCount} dòng đối chiếu ${groupsDesc}.`;
  }
  return `Bảng dữ liệu gồm ${bodyCount} dòng.`;
}

function conciseNonTableNotice(el: Element): string {
  const tag = el.tagName.toLowerCase();
  if (el.classList.contains('mermaid') || el.querySelector('.mermaid')) return 'Sơ đồ kiến trúc minh họa.';
  if (el.querySelector('mjx-container')) return 'Công thức toán minh họa.';
  if (tag === 'pre' || el.querySelector('pre')) return 'Đoạn mã nguồn minh họa.';
  if (tag === 'svg' || el.querySelector('svg')) return 'Biểu đồ trực quan minh họa.';
  if (tag === 'img' || el.querySelector('img')) return 'Hình ảnh minh họa.';
  return 'Nội dung trực quan minh họa.';
}

/**
 * Extract readable text segments from a VitePress page content container.
 */
export function extractReadableText(container: HTMLElement): TextSegment[] {
  const segments: TextSegment[] = [];
  const win = container.ownerDocument?.defaultView;
  const NodeFilterRef = (typeof NodeFilter !== 'undefined' ? NodeFilter : win?.NodeFilter)!;
  const NodeRef = (typeof Node !== 'undefined' ? Node : win?.Node)!;

  let currentParagraph = '';
  let currentElement: HTMLElement | null = null;

  const flushParagraph = () => {
    const cleaned = cleanText(currentParagraph);
    if (cleaned.length > 2) {
      segments.push({
        type: 'paragraph',
        text: cleaned,
        element: currentElement!,
      });
    }
    currentParagraph = '';
    currentElement = null;
  };

  const walker = container.ownerDocument.createTreeWalker(
    container,
    NodeFilterRef.SHOW_ELEMENT | NodeFilterRef.SHOW_TEXT,
    {
      acceptNode(node: Node) {
        if (node.nodeType === NodeRef.ELEMENT_NODE) {
          const el = node as HTMLElement;
          const tag = el.tagName.toLowerCase();
          if (
            [
              'code', 'pre', 'script', 'style', 'nav', 'aside',
              'button', 'input', 'select', 'textarea', 'svg',
              'img', 'video', 'audio', 'canvas', 'iframe',
              'mjx-assistive-mml', 'math',
            ].includes(tag)
          ) {
            return NodeFilterRef.FILTER_REJECT;
          }
          if (el.classList.contains('tts-player')) {
            return NodeFilterRef.FILTER_REJECT;
          }
          if (el.classList.contains('table-of-contents') || el.classList.contains('VPDocOutlineDropdown')) {
            return NodeFilterRef.FILTER_REJECT;
          }
          if (tag === 'table') {
            flushParagraph();
            const tblSummary = extractTableQualifiedSummary(el);
            segments.push({ type: 'paragraph', text: tblSummary, element: el });
            return NodeFilterRef.FILTER_REJECT;
          }
          if (el.classList.contains('tts-rich-block') && !el.querySelector('table')) {
            flushParagraph();
            segments.push({ type: 'paragraph', text: conciseNonTableNotice(el), element: el });
            return NodeFilterRef.FILTER_REJECT;
          }
        }
        return NodeFilterRef.FILTER_ACCEPT;
      },
    }
  );

  let node: Node | null;
  while ((node = walker.nextNode())) {
    if (node.nodeType === NodeRef.ELEMENT_NODE) {
      const el = node as HTMLElement;
      const tag = el.tagName.toLowerCase();

      if (/^h[1-6]$/.test(tag)) {
        flushParagraph();
        const text = el.textContent?.trim();
        if (text && text.length > 0) {
          let cleaned = cleanText(text);
          if (/^(\d+(?:\.\d+)+)\.?\s*/.test(cleaned)) {
            cleaned = cleaned.replace(/^(\d+(?:\.\d+)+)\.?\s*/, 'Mục $1. ');
          } else if (/^(\d+)\.\s+/.test(cleaned) && parseInt(tag[1], 10) >= 2) {
            cleaned = cleaned.replace(/^(\d+)\.\s+/, 'Mục $1. ');
          }
          segments.push({
            type: 'heading',
            level: parseInt(tag[1], 10),
            text: cleaned,
            element: el,
          });
        }
      }

      if (['p', 'div', 'li', 'blockquote', 'dt', 'dd'].includes(tag)) {
        flushParagraph();
        currentElement = el;
      }
    } else if (node.nodeType === NodeRef.TEXT_NODE) {
      const text = node.textContent?.trim();
      if (text && text.length > 0) {
        if (!currentElement) {
          currentElement = node.parentElement!;
        }
        currentParagraph += (currentParagraph ? ' ' : '') + text;
      }
    }
  }

  flushParagraph();
  return segments;
}

const ICON_EMOJI_REGEX = /[\p{Extended_Pictographic}\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{2B00}-\u{2BFF}\u{2500}-\u{25FF}\u{FE00}-\u{FE0F}\u{200D}]+/gu;

/**
 * Clean text for browser live fallback synthesis:
 * strips markdown, checkboxes `[ ]`, `::: tabs ==`, LaTeXML SRE noise, emojis, and URLs.
 */
export function cleanText(text: string): string {
  return (
    text
      .replace(/:::\s*tabs\b[^\n]*/gi, ' ')
      .replace(/^\s*:::\s*$/gm, ' ')
      .replace(/^\s*==\s+/gm, ' ')
      .replace(/\[\s*[xX ]?\s*\]/g, ' ')
      .replace(RE_LATEXML_SRE, ' ')
      .replace(/`([^`]+)`/g, '$1')
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
      .replace(/https?:\/\/[^\s)]+/g, '')
      .replace(/\*{1,3}([^*]+)\*{1,3}/g, '$1')
      .replace(/~~([^~]+)~~/g, '$1')
      .replace(/\s*¶\s*/g, '')
      .replace(/[\u200B-\u200D\uFEFF]/g, '')
      .replace(ICON_EMOJI_REGEX, '')
      .replace(/\s+/g, ' ')
      .replace(/^[#\-*>]+\s*/g, '')
      .trim()
  );
}

export function mergeShortSegments(
  segments: TextSegment[],
  minLength = 20
): TextSegment[] {
  const merged: TextSegment[] = [];

  for (let i = 0; i < segments.length; i++) {
    const seg = segments[i];
    if (seg.type === 'heading') {
      merged.push(seg);
      continue;
    }
    if (seg.text.length < minLength && i + 1 < segments.length) {
      const next = segments[i + 1];
      if (next.type === 'paragraph') {
        next.text = seg.text + '. ' + next.text;
        continue;
      }
    }
    merged.push(seg);
  }

  return merged;
}

export function segmentsToFullText(segments: TextSegment[]): string {
  return segments.map((s) => s.text).join('\n');
}
