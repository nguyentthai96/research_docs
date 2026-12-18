---
type: validation_report
feature: vietnamese-bilingual-tts-streaming
date: "2026-12-17"
iteration: 2
status: pass
---

# Validation Report: `vietnamese-bilingual-tts-streaming`

> Kết quả review loop Phase 7 — kiểm tra chất lượng, xác thực URLs, tính nhất quán BA ↔ Tech Spec, khả năng triển khai trên Mac M1 / PC GPU / VitePress / Safari iOS và độ bao phủ lỗ hổng.

---

## Metadata

| Mục | Nội dung |
|-----|----------|
| **Feature** | `vietnamese-bilingual-tts-streaming` |
| **Ngày review** | 2026-12-17 |
| **Lần review thứ** | **2 / 3** |
| **Kết quả tổng** | **✅ PASS** |

---

## 1. Source Verification

**Status**: **✅ PASS**

| File | Check | Result | Issues |
|------|-------|--------|--------|
| `web_research.md` | Every claim has URL & HTTP 200? | **PASS** | Đã sửa 2 URL nhầm đích ở Iteration 1; 19/19 arXiv + WebKit/MDN/Cloudflare/GitHub docs đều trả `200 OK` |
| `opensource_findings.md` | Every project has repo URL & accurate metadata? | **PASS** | Đã sửa URL `Qwen3-TTS`, `F5-TTS-Vietnamese`, `dolly-vn/viterbox`, bổ sung `sea-g2p`, `EraX-AI/viF5TTS`, `fish-speech#1294`; cập nhật đúng licenses (`SoundTouchJS` MPL-2.0, `ViZipvoice` Apache 2.0, `ogg-opus-decoder` MIT) |
| `comparison_analysis.md` | Sources & arithmetic referenced accurately? | **PASS** | Khớp nguồn gốc & sửa tổng điểm Decision Matrix |

### HTTP URL Verification Summary (54 Real URLs Tested)
- **54 / 54 real URLs returned `HTTP 200 OK`** (chỉ bỏ qua 4 placeholder example URLs trong đoạn JSON/CORS mẫu như `audio.example.com`, `audio.research-docs.dev`, `localhost:5173`, `<user>.github.io`).
- `https://webkit.org/blog/14761/webkit-features-in-safari-17-1/` được canonicalize sang `https://webkit.org/blog/14735/webkit-features-in-safari-17-1/`.

---

## 2. Consistency

**Status**: **✅ PASS**

| Cross-reference | Aligned? | Issues |
|----------------|:---:|--------|
| `business_analysis.md` UCs ↔ `technical_spec.md` Assets/CLI | **✅** | Aligned (`UC-001`..`UC-004`, `pnpm tts:generate`, `audio-manifest.json`, `.seek.json`, `.timestamps.json`, `generation_report.json`) |
| Entities in BA ↔ ERD & Schemas in `technical_spec.md` | **✅** | Aligned (100% fields khớp giữa §2.1 ERD và §2.2 Tables) |
| Screen flow (`SCR-001`..`SCR-004`) ↔ Use case flows | **✅** | Aligned (`SCR-004` Heading Jump Popover đã bổ sung đầy đủ vào §5.2) |
| `comparison_analysis.md` recommendations ↔ `technical_spec.md` choices | **✅** | Aligned (đã sửa Mac M1 sang ONNX `fp32` / PyTorch MPS, đồng bộ speed `0.5x–2.0x`, `baseUrl`, `blockId` formula, corpus `228,667` từ / `24.59h`) |

---

## 3. Completeness

**Status**: **✅ PASS**

| Item | Complete? | Missing |
|------|:-:|---------|
| All UCs have basic, alternative & exception flows | **✅** | None (`UC-001`..`UC-004` đầy đủ) |
| All entities have field definitions | **✅** | None (`audio-manifest`, `seek.json`, `timestamps.json`, `generation_report.json`, IDB store) |
| All API/Asset contracts have request/response examples | **✅** | None (đầy đủ cả 4 endpoints trong §6.2) |
| Scoring matrix filled for all evaluated OS projects | **✅** | None (Top 8/8 dự án đều có bảng chấm điểm & gap analysis, gồm cả `Neywa-Labs/mlx-audio`) |
| No `{{...}}` template placeholders & no forbidden absolute paths | **✅** | None (0 vi phạm) |

---

## 4. Feasibility

**Status**: **✅ PASS**

| Check | Result | Notes |
|-------|:---:|-------|
| Tech spec feasible with `../research_docs` stack & local hardware? | **✅** | Đã khắc phục lỗi nghiêm trọng về Mac M1 ARM64 (`VieNeu-TTS` ONNX `int8` cần x86 AVX-512/VNNI nên chuyển Mac M1 sang ONNX `fp32` / PyTorch MPS; giữ `CUDA` cho PC GPU) |
| Dependencies available and maintained? | **✅** | `vieneu` (Apache 2.0), `sea-g2p`, `ogg-opus-decoder` (~115 KiB MIT, no SAB), `@soundtouchjs/audio-worklet` (MPL-2.0) |
| VitePress & Safari iOS 16–18+ constraints addressed? | **✅** | Đã bổ sung `page.filePath` cho `rewrites`, `onMounted` SSR guard, `?url`/pre-bundled `AudioWorklet`, resampling `44.1kHz -> 48kHz`, state `'interrupted'`, Safari 18.4+ `<audio>` background fallback + Media Session API, `sourceSamplesConsumed` clock |

---

## 5. Gap Coverage

**Status**: **✅ PASS**

| Gap from `comparison_analysis.md` | Addressed in `technical_spec.md`? | How |
|----------------------------------|:---:|-----|
| Dual-Stage TN (`PolyNorm`) + `<en>` tagging + Guardrail | **✅** | `text_normalizer.py` + difflib verification + `spanMap` offset map |
| Long-form chunking + sanity check + Room-tone (`-16 LUFS`) | **✅** | `clause_chunker.py` + `.tts-cache/` resume + `audio_stitcher.py` + `generation_report.json` |
| Forced Alignment DOM Sync (`Qwen3-FA` / `MMS-FA`) | **✅** | `forced_aligner.py` + `spanMap` projection + `blockId` tính trước `"Mục "` & merge |
| Continuous Ogg Opus `seek-index.json` + Range + Wasm Worker | **✅** | `opus_packager.py` (`OggS` page parser) + `range-fetcher.ts` + `opus-decoder.worker.ts` |
| Pitch-preserving speed (`0.5x–2.0x`) | **✅** | `RingBufferNode -> @soundtouchjs/audio-worklet` + `sourceSamplesConsumed` clock |
| Hybrid Storage Git ↔ Cloudflare R2 | **✅** | `storage-resolver.ts` + `audio-manifest.json` (`baseUrl`) + chặn GitHub Releases |
| iOS Background Playback (`AudioContext` suspend) | **✅** | `AudioContext` `'interrupted'` handler + Safari 18.4+ `<audio>` fallback + Media Session API |

---

## Summary

| Check | Status | Issues Count |
|-------|:---:|:---:|
| Source Verification | **✅ PASS** | 0 |
| Consistency | **✅ PASS** | 0 |
| Completeness | **✅ PASS** | 0 |
| Feasibility | **✅ PASS** | 0 |
| Gap Coverage | **✅ PASS** | 0 |
| **Overall** | **✅ PASS** | **0** |

---

## Actions Taken (Iteration 1 → Iteration 2)

| Iteration | Issues Fixed | Remaining |
|-----------|-------------|-----------|
| **1 → 2** | 1. Sửa 4 URL lỗi (`webkit/16574`, `wu24f_interspeech`, `QwenLM/Qwen3-TTS`, `nguyenthienhy/F5-TTS-Vietnamese`) + dẫn link `dolly-vn/viterbox`, `sea-g2p`, `EraX-AI/viF5TTS`, `fish-speech#1294`, `ManagedMediaSource`.<br>2. Sửa licenses (`SoundTouchJS` MPL-2.0, `ViZipvoice` Apache 2.0, `ogg-opus-decoder` MIT) & bỏ con số params suy đoán `~100M` của `v3-Turbo`.<br>3. Sửa phép tính điểm `hls.js` (`9.20`), Decision Matrix (`9.23, 7.98, 7.03`), thêm scoring/gap cho `mlx-audio`, thống nhất `228,667` từ.<br>4. **Critical Fix**: Bỏ chỉ định ONNX `int8` trên Mac M1 ARM64 (chuyển sang `fp32`/MPS, giới hạn `int8` cho x86 VNNI).<br>5. Bổ sung iOS resampling `44.1k->48k`, `'interrupted'`, Safari 18.4+ `<audio>` fallback, `page.filePath`, `AudioWorklet` `?url` bundling, 4 JSON payload examples, `SCR-004` & đồng bộ schema ERD. | **0** (Đạt PASS toàn diện) |

---

> **Generated by**: `wf_feature_research` + `review-validator` sub-agent  
> **Next step**: Proceed to `handoff_summary.md` & Output Summary
