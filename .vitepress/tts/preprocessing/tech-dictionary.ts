import glossary from '../../../shared/tts-glossary.json' with { type: 'json' };

// Technical Abbreviation Dictionary for Vietnamese TTS
// Loaded from shared/tts-glossary.json (Single Source of Truth for TS + Python pipeline)
export const TECH_DICTIONARY: Record<string, string> = glossary.tech_dictionary;

/**
 * Expand technical abbreviations in text to Vietnamese-readable form.
 * Sorts patterns by length (longest first) to avoid partial matches.
 */
export function expandAbbreviations(text: string): string {
  let result = text;

  // Sort by length descending to match longer patterns first
  const sorted = Object.entries(TECH_DICTIONARY).sort(
    ([a], [b]) => b.length - a.length
  );

  for (const [abbr, expansion] of sorted) {
    const escaped = abbr.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const regex = new RegExp(`(?<=\\s|^|[("\\[])${escaped}(?=\\s|$|[)".\\],;:!?])`, 'g');
    result = result.replace(regex, expansion);
  }

  return result;
}
