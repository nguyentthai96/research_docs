/**
 * Pure UI helper functions for rich cue badge formatting, strict blockId validation,
 * click-to-seek event safety, scroll alignment, and live fallback labelling.
 */

import type { CueType, TimestampCue } from './types';

export const VALID_BLOCK_ID_REGEX = /^[br]-\d{4}-[0-9a-f]{6}$/;

export function isValidBlockId(blockId?: string | null): blockId is string {
  return typeof blockId === 'string' && VALID_BLOCK_ID_REGEX.test(blockId);
}

const RICH_BADGE_MAP: Partial<Record<CueType, { label: string; icon: string }>> = {
  table: { label: 'Bảng dữ liệu', icon: '📊' },
  chart: { label: 'Biểu đồ', icon: '📈' },
  diagram: { label: 'Lược đồ', icon: '🔀' },
  code_summary: { label: 'Tóm tắt Code', icon: '💻' },
  script_narrative: { label: 'Kịch bản / Checklist', icon: '📝' },
  script_cli: { label: 'Lệnh CLI', icon: '⌨️' },
  ascii_diagram: { label: 'Sơ đồ ASCII', icon: '🧩' },
  image: { label: 'Hình minh họa', icon: '🖼️' },
  math: { label: 'Công thức Toán', icon: '∑' },
};

export interface RichBadgeInfo {
  label: string;
  subCueLabel: string;
  variant: 'rich';
}

export function formatRichBadge(cue: TimestampCue | null): RichBadgeInfo | null {
  if (!cue) return null;
  const spec = RICH_BADGE_MAP[cue.type];
  if (!spec) return null;
  const total = cue.subCueTotal ?? cue.richMeta?.subCueTotal ?? 1;
  const idx = cue.subCueIndex ?? cue.richMeta?.subCueIndex ?? 0;
  const subCueLabel = total > 1 ? `(${idx + 1}/${total})` : '';
  return {
    label: `${spec.icon} ${spec.label}${subCueLabel ? ' ' + subCueLabel : ''}`,
    subCueLabel,
    variant: 'rich',
  };
}

export function shouldIgnoreBlockClick(
  hasInteractiveAncestor: boolean,
  selectedText: string | null | undefined,
): boolean {
  if (hasInteractiveAncestor) return true;
  return Boolean(selectedText && selectedText.trim().length > 0);
}

export function resolveScrollBlockMode(blockId: string | null, cueType: CueType | undefined, elementHeightPx: number): ScrollLogicalPosition {
  if (blockId?.startsWith('r-') || (cueType && Boolean(RICH_BADGE_MAP[cueType])) || elementHeightPx > 220) {
    return 'nearest';
  }
  return 'center';
}

export function countPreviewWords(text: string): number {
  return (text || '').trim().split(/\s+/).filter(Boolean).length;
}
