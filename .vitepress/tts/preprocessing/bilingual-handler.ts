import glossary from '../../../shared/tts-glossary.json' with { type: 'json' };

// Bilingual Handler — Optimize TTS reading for mixed Vietnamese/English content
// Loaded from shared/tts-glossary.json (Single Source of Truth for TS + Python pipeline)
const ENGLISH_PRONUNCIATION: Record<string, string> = glossary.english_pronunciation;

/**
 * Process mixed Vietnamese/English text for optimal TTS reading.
 * 
 * Pipeline:
 * 1. Replace known English terms with Vietnamese phonetic guides
 * 2. Add commas around remaining English phrases for natural pauses
 * 3. Clean up edge cases (double spaces, trailing commas)
 */
export function handleBilingualText(text: string): string {
  let result = text;

  // Step 1: Replace known multi-word English phrases first (longest first)
  const multiWordEntries = Object.entries(ENGLISH_PRONUNCIATION)
    .filter(([key]) => key.includes(' ') || key.includes('-'))
    .sort(([a], [b]) => b.length - a.length);

  for (const [eng, vn] of multiWordEntries) {
    const escaped = eng.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const regex = new RegExp(`(?<=\\s|^|[("\\[,;:])${escaped}(?=\\s|$|[)".,\\];:!?])`, 'g');
    result = result.replace(regex, vn);
  }

  // Step 2: Replace known single-word English terms
  const singleWordEntries = Object.entries(ENGLISH_PRONUNCIATION)
    .filter(([key]) => !key.includes(' ') && !key.includes('-'))
    .sort(([a], [b]) => b.length - a.length);

  for (const [eng, vn] of singleWordEntries) {
    const escaped = eng.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    // Match whole word only, case-sensitive
    const regex = new RegExp(`(?<=\\s|^|[("\\[,;:])${escaped}(?=\\s|$|[)".,\\];:!?])`, 'g');
    result = result.replace(regex, vn);
  }

  // Step 3: Detect remaining English phrases (2+ consecutive English words)
  // and add slight pauses around them for cleaner bilingual transition
  result = result.replace(
    /(?<=[\s,.]|^)([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*){1,5})(?=[\s,.]|$)/g,
    (match) => {
      // Skip if it's a Vietnamese word that starts with uppercase
      if (isVietnameseWord(match)) return match;
      // Add commas for pause before/after English phrase
      return `, ${match},`;
    }
  );

  // Step 4: Clean up double commas and extra spaces
  result = result
    .replace(/,\s*,/g, ',')
    .replace(/\.\s*,/g, '.')
    .replace(/,\s*\./g, '.')
    .replace(/^\s*,\s*/gm, '')
    .replace(/\s+/g, ' ')
    .trim();

  return result;
}

/**
 * Check if a word is likely Vietnamese (has diacritics or is a common Vietnamese word).
 */
function isVietnameseWord(word: string): boolean {
  // Vietnamese diacritics
  const viDiacritics = /[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]/i;
  if (viDiacritics.test(word)) return true;

  // Common Vietnamese words that start with uppercase (in titles)
  const commonVi = /^(Các|Của|Cho|Với|Trong|Theo|Từ|Đến|Và|Hoặc|Nhưng|Không|Có|Là|Một|Hai|Ba|Bốn|Năm|Sáu|Bảy|Tám|Chín|Mười|Tại|Về|Trên|Dưới|Ngoài|Giữa|Sau|Trước|Bên|Đã|Đang|Sẽ|Được|Bị|Nên|Cần|Phải|Mỗi|Mọi|Nào|Nếu|Khi|Vì|Do|Tổng|Quan|Các|Mốc|Số|Lượng|Bảng|Chiến|Lược|Công|Cụ|Đo|Đánh|Giá|Tối|Ưu|Hệ|Thống|Phụ|Lục|Tài|Liệu|Nghiên|Cứu|Toàn|Diện|Hiệu|Năng|Chỉ)$/;
  return commonVi.test(word.split(/\s+/)[0]);
}

/**
 * Get pronunciation guide stats for debugging.
 */
export function getBilingualStats(): { totalTerms: number; categories: string[] } {
  return {
    totalTerms: Object.keys(ENGLISH_PRONUNCIATION).length,
    categories: [
      'Performance & Scaling',
      'Database & Storage', 
      'Architecture Patterns',
      'Networking',
      'DevOps & Tools',
      'Message Queue & Async',
      'Testing',
      'General Tech',
      'Case Study Companies',
      'Specific Patterns',
    ],
  };
}
