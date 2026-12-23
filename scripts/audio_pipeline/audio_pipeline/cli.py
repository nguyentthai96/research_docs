"""CLI entrypoint orchestrating sequential 4GB-VRAM-safe offline TTS generation (v2.3-Deep+Smooth)."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from .aligner import MmsForcedAligner
from .audio_stitcher import MAX_PART_DURATION_MS, stitch_part_audio
from .en_tts_engine import KokoroEnSynthesizer
from .glossary import GlossaryBundle, load_glossary
from .intro_generator import generate_intro_dialogue
from .io_and_llm import atomic_write_json
from .ir_extractors import MAX_IR_CHARS, PreAggregatedIR, extract_preaggregated_ir
from .markdown_ast import (
    PART0_INTRO_OVERHEAD_MINUTES,
    PROSE_WPM,
    RICH_WPM,
    WORDS_PER_MINUTE,
    estimate_block_minutes,
    parse_markdown_file,
    split_blocks_into_parts,
    stripped_word_count,
)
from .models import (
    ArticleBlock,
    ArticleManifestEntry,
    AudioPartMeta,
    PartPlan,
    RichCueMeta,
    RichDepthMode,
    TimestampCue,
    UtteranceSpec,
    VocabEntry,
)
from .opus_packager import (
    encode_wav_to_opus,
    parse_ogg_opus_seek_index,
    sha256_file,
    update_audio_manifest,
    write_timestamps_json,
)
from .preprocessor import BilingualPreprocessor, PreprocessConfig
from .rich_classifier import ClassificationResult, ComplexityAssessment, classify_rich_block, score_complexity
from .rich_narrator import NarratedCueOutput, RichNarrator
from .tts_engine import VieNeuSynthesizer
from .vocab_extractor import VocabExtractor

PIPELINE_VERSION = "v2.3"
MAX_COMBINED_VOCAB_PART_MINUTES = 28.5
EXCLUDE_DIRS = {"node_modules", ".vitepress", ".agents", "scripts", "public", "api", "server", "shared", "docs", "openspec"}
RICH_CUE_TYPES = frozenset({
    "table", "chart", "diagram", "code_summary", "script_narrative", "script_cli", "ascii_diagram", "image", "math",
})


def discover_markdown_articles(repo_root: Path) -> list[Path]:
    """Discover all target documentation .md files in research_docs matching corpus count (81)."""
    results: list[Path] = []
    for p in sorted(repo_root.rglob("*.md")):
        rel_parts = set(p.relative_to(repo_root).parts[:-1])
        if rel_parts & EXCLUDE_DIRS:
            continue
        results.append(p)
    return results


def article_slug(repo_root: Path, md_path: Path) -> str:
    """Compute URL-compatible article slug matching VitePress route path."""
    rel = md_path.relative_to(repo_root).with_suffix("")
    s = str(rel).replace("\\", "/")
    if s.endswith("/index"):
        s = s[: -len("/index")]
    elif s.endswith("/README"):
        s = s[: -len("/README")]
    return s


def detect_language_mix(blocks_text: str) -> str:
    """Classify article language profile (`vi-en`, `en`, or `vi`)."""
    has_vi = bool(re.search(r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]", blocks_text, re.I))
    has_en = bool(re.search(r"\b[a-zA-Z]{4,}\b", blocks_text))
    if has_vi and has_en:
        return "vi-en"
    return "vi" if has_vi else "en"


def can_resume_article(
    manifest_path: Path,
    slug: str,
    content_hash: str,
    expected_parts: int,
    audio_dir: Path,
    require_llm: bool = False,
    expected_pp_version: str | None = PIPELINE_VERSION,
) -> bool:
    """Check whether pre-baked part artifacts already exist and match current contentHash & version."""
    if not manifest_path.exists():
        return False
    try:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        ent = m.get("articles", {}).get(slug)
        if not ent or ent.get("contentHash") != content_hash or ent.get("partCount") != expected_parts:
            return False
        if require_llm and ent.get("preprocessedBy") != "llm":
            return False
        if expected_pp_version is not None and ent.get("preprocessingVersion") != expected_pp_version:
            return False
        for p in ent.get("parts", []):
            if int(p.get("durationMs", 0)) > MAX_PART_DURATION_MS:
                return False
            for key in ("audioUrl", "seekIndexUrl", "timestampsUrl"):
                if not (audio_dir / p[key]).exists():
                    return False
        return True
    except Exception:
        return False


def apply_vocab_part_placement(
    parts: list[PartPlan],
    vocab_count: int,
    max_combined_minutes: float = MAX_COMBINED_VOCAB_PART_MINUTES,
) -> tuple[list[PartPlan], int]:
    """Attach vocab_glossary to `parts[-1]` if <= 28.5m at calibrated 135/145 WPM, else append final part."""
    if vocab_count <= 0 or not parts:
        return parts, -1

    updated = list(parts)
    last = updated[-1]
    base_mins = (PART0_INTRO_OVERHEAD_MINUTES if last.part_index == 0 else 0.0) + sum(
        estimate_block_minutes(b) for b in last.blocks
    )
    est_vocab_minutes = (6.0 + 13.0 * vocab_count) / 60.0

    if base_mins + est_vocab_minutes <= max_combined_minutes:
        updated[-1] = PartPlan(
            part_index=last.part_index,
            title=last.title,
            start_h2_slug=last.start_h2_slug,
            end_h2_slug=last.end_h2_slug,
            estimated_minutes=round(base_mins + est_vocab_minutes, 2),
            blocks=last.blocks,
        )
        return updated, last.part_index

    vocab_part_index = len(updated)
    updated.append(
        PartPlan(
            part_index=vocab_part_index,
            title=f"Phần {vocab_part_index + 1} · Từ vựng Tiếng Anh",
            start_h2_slug=None,
            end_h2_slug=None,
            estimated_minutes=round(est_vocab_minutes, 2),
            blocks=[],
        )
    )
    return updated, vocab_part_index


def _prepare_rich_plan(
    blocks: list[ArticleBlock],
    *,
    lang_mix: str,
    rich_depth: RichDepthMode = "balanced",
) -> tuple[
    list[ArticleBlock],
    dict[str, tuple[ClassificationResult, Optional[PreAggregatedIR], ComplexityAssessment]],
]:
    """Classify non-prose blocks, extract PreAggregatedIR, apply S1+ speaker anchoring, and drop SKIPs."""
    rich_meta_by_id: dict[str, tuple[ClassificationResult, Optional[PreAggregatedIR], ComplexityAssessment]] = {}
    kept_blocks: list[ArticleBlock] = []

    for i, blk in enumerate(blocks):
        if not blk.is_rich and blk.block_type != "table":
            kept_blocks.append(blk)
            continue

        cls = classify_rich_block(blk)
        if cls.action == "SKIP_OR_COLLAPSE":
            rich_meta_by_id[blk.block_id] = (cls, None, ComplexityAssessment(0, 1, 0, 0, 0, 0))
            continue

        next_blk = blocks[i + 1] if i + 1 < len(blocks) else None
        if cls.action == "READ_VERBATIM_CLEAN":
            w_cnt = len((blk.raw_text_for_tts or blk.raw_source or blk.raw_text).split())
            tier = score_complexity(cls, {"word_count": w_cnt}, depth_mode=rich_depth)
            ir = None
        else:
            ir = extract_preaggregated_ir(blk, cls, next_block=next_blk, language_mix=lang_mix)
            tier = score_complexity(cls, ir.metrics, depth_mode=rich_depth)

        # S1+ Cohesive Anchoring & Mid-Sentence Table Guard (`A2`)
        if cls.cue_type == "table" and blk.mid_sentence_continuation:
            blk.speaker = "female_narrator"
        elif cls.action != "READ_VERBATIM_CLEAN" and tier.tier >= 3 and tier.min_words >= 250 and not blk.mid_sentence_continuation:
            blk.speaker = "male_host"
        else:
            blk.speaker = "female_narrator"

        blk.rich_category = cls.cue_type
        blk.estimated_words = max(12, tier.max_words if cls.action == "READ_VERBATIM_CLEAN" else (tier.min_words + tier.max_words) // 2)
        rich_meta_by_id[blk.block_id] = (cls, ir, tier)
        kept_blocks.append(blk)

    return kept_blocks, rich_meta_by_id


def _compute_part_plan_hash(part: PartPlan, include_vocab: bool, rich_depth: str, cue_count: int) -> str:
    sig = "|".join([
        PIPELINE_VERSION,
        rich_depth,
        str(include_vocab),
        str(part.part_index),
        part.title,
        str(cue_count),
        ",".join(b.block_id for b in part.blocks),
    ])
    return hashlib.sha256(sig.encode("utf-8")).hexdigest()[:20]


def process_article(
    repo_root: Path,
    md_path: Path,
    *,
    device: str = "auto",
    bitrate_kbps: int = 24,
    use_llm: bool = True,
    resume: bool = False,
    force: bool = False,
    skip_align: bool = False,
    base_url: str | None = None,
    include_vocab: bool = True,
    en_voice: str | None = None,
    rich_depth: RichDepthMode = "balanced",
) -> ArticleManifestEntry:
    """Run complete sequential v2.3 pipeline for one article with per-part staging & atomic manifest commit."""
    load_dotenv(repo_root / ".env", override=False)
    load_dotenv(repo_root / ".env.local", override=True)

    slug = article_slug(repo_root, md_path)
    title, content_hash, raw_blocks = parse_markdown_file(md_path)
    prose_seed = [b for b in raw_blocks if b.block_id.startswith("b-") and not b.is_rich and b.block_type != "table"]
    lang_mix = detect_language_mix(" ".join(b.raw_text for b in prose_seed[:20]) or " ".join(b.raw_text for b in raw_blocks[:20]))

    glossary: GlossaryBundle = load_glossary(repo_root / "shared" / "tts-glossary.json")
    pp_cfg = PreprocessConfig.from_env(repo_root, use_llm=use_llm)
    preprocessor = BilingualPreprocessor(pp_cfg, glossary)
    rich_narrator = RichNarrator(pp_cfg, glossary, depth_mode=rich_depth)

    kept_blocks, rich_plan_map = _prepare_rich_plan(raw_blocks, lang_mix=lang_mix, rich_depth=rich_depth)

    # Narrate rich blocks (cached / LLM / fallback) BEFORE budgeting parts so exact spoken word counts apply
    rich_items = [
        (blk, *rich_plan_map[blk.block_id])
        for blk in kept_blocks
        if blk.block_id in rich_plan_map
    ]
    rich_outputs: dict[str, NarratedCueOutput] = rich_narrator.narrate_rich_items(rich_items, language_mix=lang_mix)
    for blk in kept_blocks:
        if blk.block_id in rich_outputs:
            ro = rich_outputs[blk.block_id]
            blk.estimated_words = max(5, sum(stripped_word_count(c) for c in ro.sub_cues_tts))

    parts = split_blocks_into_parts(title, kept_blocks)

    audio_root = repo_root / "public" / "audio"
    manifest_path = audio_root / "audio-manifest.json"
    resolved_base = base_url or os.getenv("AUDIO_CDN_BASE_URL", "/research_docs/audio")
    resolved_en_voice = (en_voice or os.getenv("TTS_EN_VOICE", "") or "am_adam").strip() or "am_adam"

    # Extract Track B vocab strictly from clean b-NNNN prose blocks (FR-009)
    vocab_entries: list[VocabEntry] = []
    vocab_method = "disabled"
    vocab_part_index = -1
    if include_vocab:
        vocab_extractor = VocabExtractor(pp_cfg, glossary)
        vocab_entries, vocab_method = vocab_extractor.extract_vocab(title, slug, prose_seed, content_hash, lang_mix)
        parts, vocab_part_index = apply_vocab_part_placement(parts, len(vocab_entries))

    if resume and not force and can_resume_article(
        manifest_path, slug, content_hash, len(parts), audio_root, require_llm=use_llm
    ):
        print(f"[SKIP resume] {slug} ({len(parts)} parts, contentHash & v2.3 unchanged)")
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))["articles"][slug]
        return ArticleManifestEntry(
            slug=slug,
            title=existing["title"],
            content_hash=existing["contentHash"],
            language_mix=existing.get("languageMix", lang_mix),
            total_duration_ms=existing["totalDurationMs"],
            preprocessed_by=existing.get("preprocessedBy", "nlp_fallback"),
            preprocessing_version=existing.get("preprocessingVersion", PIPELINE_VERSION),
            vocab_term_count=existing.get("vocabTermCount", 0),
        )

    # Preprocess prose blocks + build ordered UtteranceSpecs per part (no GPU used yet)
    part_utterances: dict[int, list[UtteranceSpec]] = {}
    methods_used: set[str] = set()
    for part in parts:
        specs: list[UtteranceSpec] = []
        cue_seq = 0
        is_vocab_part = include_vocab and bool(vocab_entries) and (part.part_index == vocab_part_index)
        if part.part_index == 0 and not (is_vocab_part and not part.blocks):
            intro_turns = generate_intro_dialogue(title, kept_blocks, content_hash, pp_cfg, glossary)
            for turn in intro_turns:
                cue_seq += 1
                methods_used.add(turn.preprocessed_by)
                specs.append(
                    UtteranceSpec(
                        cue_id=f"cue-{cue_seq:04d}",
                        block_id=None,
                        cue_type="intro_dialogue",
                        speaker=turn.speaker,
                        voice_name=turn.voice_name,
                        raw_text=turn.raw_text,
                        tts_text=turn.tts_text,
                        preprocessed_by=turn.preprocessed_by,
                    )
                )

        # Preserve v2.0 body cache lookup exclusively using un-prefixed prose blocks
        prose_in_part = [b for b in part.blocks if b.block_id not in rich_plan_map]
        batch_results = preprocessor.process_blocks_batch([(blk.raw_text, blk.role) for blk in prose_in_part])
        prose_map = {blk.block_id: res for blk, res in zip(prose_in_part, batch_results)}

        for blk in part.blocks:
            if blk.block_id in rich_plan_map:
                cls, _, tier = rich_plan_map[blk.block_id]
                ro = rich_outputs.get(blk.block_id)
                if not ro or not ro.sub_cues_tts:
                    continue
                total_sub = len(ro.sub_cues_tts)
                voice = "Anh Khôi" if blk.speaker == "male_host" else "Mai Anh"
                methods_used.add(ro.source_method if ro.source_method in ("llm", "verbatim_clean") else "nlp_fallback")
                for sub_i, sub_tts in enumerate(ro.sub_cues_tts):
                    cue_seq += 1
                    rm = RichCueMeta(
                        category=cls.cue_type,
                        action=cls.action,
                        complexity_tier=tier.tier,
                        complexity_score=tier.score,
                        title_or_label=blk.preceding_heading or "",
                        sub_cue_index=sub_i,
                        sub_cue_total=total_sub,
                        source_method=ro.source_method,
                        fallback_used=ro.fallback_used,
                    )
                    specs.append(
                        UtteranceSpec(
                            cue_id=f"cue-{cue_seq:04d}",
                            block_id=blk.block_id,
                            cue_type=cls.cue_type,  # type: ignore[arg-type]
                            speaker=blk.speaker,
                            voice_name=voice,
                            raw_text=sub_tts,
                            tts_text=sub_tts,
                            preprocessed_by=ro.source_method,
                            rich_meta=rm,
                            is_sub_cue_continuation=(sub_i > 0),
                        )
                    )
                continue

            tts_txt, method = prose_map[blk.block_id]
            cue_seq += 1
            methods_used.add(method)
            voice = "Anh Khôi" if blk.speaker == "male_host" else "Mai Anh"
            ctype = (
                "toc"
                if blk.is_toc
                else ("heading" if blk.role == "heading" else ("callout" if blk.role.startswith("callout") else "body"))
            )
            specs.append(
                UtteranceSpec(
                    cue_id=f"cue-{cue_seq:04d}",
                    block_id=blk.block_id,
                    cue_type=ctype,  # type: ignore[arg-type]
                    speaker=blk.speaker,
                    voice_name=voice,
                    raw_text=blk.raw_text,
                    tts_text=tts_txt,
                    preprocessed_by=method,
                    toc_depth=blk.toc_depth,
                )
            )

        if is_vocab_part:
            methods_used.add("llm" if vocab_method == "llm" else "nlp_fallback")
            cue_seq += 1
            vocab_intro_text = (
                "Phần phụ lục từ vựng tiếng Anh. Sau mỗi thuật ngữ chuẩn giọng Mỹ đọc hai lần, "
                "hãy nhại lại theo nhịp nghỉ trước khi nghe giải thích tiếng Việt."
            )
            specs.append(
                UtteranceSpec(
                    cue_id=f"cue-{cue_seq:04d}",
                    block_id=None,
                    cue_type="vocab_glossary",
                    speaker="male_host",
                    voice_name="Anh Khôi",
                    raw_text=vocab_intro_text,
                    tts_text=vocab_intro_text,
                    preprocessed_by=vocab_method,
                    vocab_entry=None,
                )
            )
            for v_entry in vocab_entries:
                cue_seq += 1
                specs.append(
                    UtteranceSpec(
                        cue_id=f"cue-{cue_seq:04d}",
                        block_id=None,
                        cue_type="vocab_glossary",
                        speaker="en_coach",
                        voice_name=f"Kokoro {resolved_en_voice} + Mai Anh",
                        raw_text=v_entry.term,
                        tts_text=v_entry.meaning_vi_tts or v_entry.meaning_vi,
                        preprocessed_by=vocab_method,
                        vocab_entry=v_entry,
                    )
                )
        part_utterances[part.part_index] = specs

    # Per-part sequential execution + crash-safe Per-Part Staging Checkpoints (.cache/audio_pipeline/parts/)
    safe_slug = slug.replace("/", "__")
    staging_dir = repo_root / ".cache" / "audio_pipeline" / "parts" / safe_slug / content_hash.replace("sha256:", "")
    staging_dir.mkdir(parents=True, exist_ok=True)

    part_metas: list[AudioPartMeta] = []
    total_article_ms = 0

    for part in parts:
        specs = part_utterances[part.part_index]
        is_vocab_part = include_vocab and bool(vocab_entries) and (part.part_index == vocab_part_index)
        part_stem = f"part-{part.part_index:02d}"
        out_dir = audio_root / Path(slug)
        out_dir.mkdir(parents=True, exist_ok=True)
        opus_path = out_dir / f"{part_stem}.opus"
        seek_path = out_dir / f"{part_stem}.seek.json"
        ts_path = out_dir / f"{part_stem}.timestamps.json"
        stage_meta_path = staging_dir / f"{part_stem}.meta.json"
        plan_hash = _compute_part_plan_hash(part, include_vocab, rich_depth, len(specs))

        # Check Per-Part Staging Checkpoint recovery before invoking GPU synthesis
        if resume and not force and stage_meta_path.exists() and opus_path.exists() and seek_path.exists() and ts_path.exists():
            try:
                st = json.loads(stage_meta_path.read_text(encoding="utf-8"))
                if (
                    st.get("preprocessingVersion") == PIPELINE_VERSION
                    and st.get("includeVocab") == include_vocab
                    and st.get("richDepth") == rich_depth
                    and st.get("partPlanHash") == plan_hash
                    and int(st.get("durationMs", 0)) <= MAX_PART_DURATION_MS
                    and sha256_file(opus_path) == st.get("sha256")
                ):
                    part_metas.append(
                        AudioPartMeta(
                            part_index=part.part_index,
                            title=part.title,
                            h2_start_slug=part.start_h2_slug,
                            h2_end_slug=part.end_h2_slug,
                            has_intro_dialogue=(part.part_index == 0 and not (is_vocab_part and not part.blocks)),
                            audio_url=f"{slug}/{part_stem}.opus",
                            seek_index_url=f"{slug}/{part_stem}.seek.json",
                            timestamps_url=f"{slug}/{part_stem}.timestamps.json",
                            duration_ms=int(st["durationMs"]),
                            bytes=opus_path.stat().st_size,
                            sha256=str(st["sha256"]),
                            has_vocab_glossary=is_vocab_part,
                        )
                    )
                    total_article_ms += int(st["durationMs"])
                    print(f"[STAGE HIT] {slug} {part_stem}: reused verified checkpoint ({int(st['durationMs'])/1000:.1f}s)")
                    continue
            except Exception:
                pass

        # Stage A1: VieNeu TTS synthesis (GPU <= 3,500 MiB or CPU fp32 batch_size=1)
        synth = VieNeuSynthesizer(device=device, max_batch_size=8)
        raw_audio_rows: list[tuple[str, str | None, str, str, str, str, str, Any]] = []
        vi_vocab_wavs: dict[str, Any] = {}
        part_peak_vram_mb = 0.0
        try:
            for spec in specs:
                if spec.vocab_entry is not None:
                    vi_text = spec.vocab_entry.meaning_vi_tts or spec.vocab_entry.meaning_vi
                    vi_vocab_wavs[spec.cue_id] = synth.synthesize(vi_text, "Mai Anh", "female_narrator")
                    raw_audio_rows.append(
                        (spec.cue_id, spec.block_id, spec.cue_type, spec.speaker, spec.voice_name, spec.raw_text, spec.tts_text, vi_vocab_wavs[spec.cue_id][:0])
                    )
                else:
                    wav = synth.synthesize(spec.tts_text, spec.voice_name, spec.speaker)
                    raw_audio_rows.append(
                        (spec.cue_id, spec.block_id, spec.cue_type, spec.speaker, spec.voice_name, spec.raw_text, spec.tts_text, wav)
                    )
            part_peak_vram_mb = synth.peak_vram_mb()
        finally:
            synth.unload()

        # Stage A2: Kokoro US-English synthesis on CPU (0.0 MiB VRAM)
        vocab_subclips: dict[str, tuple[VocabEntry, Any, Any, Any]] = {}
        vocab_specs = [s for s in specs if s.vocab_entry is not None]
        if vocab_specs:
            en_synth = KokoroEnSynthesizer(default_voice=resolved_en_voice)
            try:
                for spec in vocab_specs:
                    v_entry = spec.vocab_entry
                    assert v_entry is not None
                    en1 = en_synth.synthesize(
                        v_entry.term_tts,
                        speed=1.00,
                        ipa_override=v_entry.ipa,
                        ipa_map=glossary.english_ipa_overrides,
                    )
                    en2 = en_synth.synthesize(
                        v_entry.term_tts,
                        speed=0.95,
                        ipa_override=v_entry.ipa,
                        ipa_map=glossary.english_ipa_overrides,
                    )
                    vocab_subclips[spec.cue_id] = (v_entry, en1, en2, vi_vocab_wavs[spec.cue_id])
            finally:
                en_synth.unload()

        spec_by_id = {s.cue_id: s for s in specs}
        with tempfile.TemporaryDirectory(prefix="stitch_") as tmp:
            stitched_wav = Path(tmp) / f"{part_stem}.wav"
            toc_depths = {s.cue_id: s.toc_depth for s in specs if s.toc_depth is not None}
            cont_ids = {s.cue_id for s in specs if s.is_sub_cue_continuation}
            stitched_segments, total_part_ms = stitch_part_audio(
                raw_audio_rows,
                stitched_wav,
                toc_depths=toc_depths,
                toc_rate=1.20,
                vocab_subclips=vocab_subclips or None,
                sub_cue_continuations=cont_ids,
            )
            raw_audio_rows.clear()
            vi_vocab_wavs.clear()
            vocab_subclips.clear()

            # Stage B: Forced Alignment strictly on non-rich / non-intro / non-vocab cues
            cues: list[TimestampCue] = []
            aligner: Optional[MmsForcedAligner] = None if skip_align else MmsForcedAligner(device=device)
            try:
                for seg in stitched_segments:
                    words = []
                    if (
                        aligner is not None
                        and seg.cue_type not in ("intro_dialogue", "vocab_glossary")
                        and seg.cue_type not in RICH_CUE_TYPES
                        and seg.raw_audio_48k.size > 0
                    ):
                        rel_words = aligner.align_utterance(seg.raw_audio_48k, seg.spoken_text)
                        for w in rel_words:
                            w.start_ms += seg.start_ms
                            w.end_ms += seg.start_ms
                        words = rel_words
                    seg.raw_audio_48k = seg.raw_audio_48k[:0]
                    sp = spec_by_id.get(seg.cue_id)
                    rm = sp.rich_meta if sp else None
                    cues.append(
                        TimestampCue(
                            cue_id=seg.cue_id,
                            block_id=seg.block_id,
                            cue_type=seg.cue_type,  # type: ignore[arg-type]
                            speaker=seg.speaker,  # type: ignore[arg-type]
                            voice_name=seg.voice_name,
                            start_ms=seg.start_ms,
                            end_ms=seg.end_ms,
                            text_preview=seg.text_preview,
                            words=words,
                            vocab=seg.vocab_meta,
                            sub_cue_index=rm.sub_cue_index if rm else None,
                            sub_cue_total=rm.sub_cue_total if rm else None,
                            rich_meta=rm,
                        )
                    )
            finally:
                if aligner is not None:
                    aligner.unload()
                gc.collect()

            encode_wav_to_opus(stitched_wav, opus_path, bitrate_kbps=bitrate_kbps)

        seek_payload = parse_ogg_opus_seek_index(opus_path, bucket_seconds=4.0)
        atomic_write_json(seek_path, seek_payload, scrub=False)
        write_timestamps_json(ts_path, part.part_index, total_part_ms, cues)

        part_sha = sha256_file(opus_path)
        atomic_write_json(
            stage_meta_path,
            {
                "slug": slug,
                "partIndex": part.part_index,
                "preprocessingVersion": PIPELINE_VERSION,
                "includeVocab": include_vocab,
                "richDepth": rich_depth,
                "partPlanHash": plan_hash,
                "durationMs": total_part_ms,
                "sha256": part_sha,
            },
            scrub=True,
        )

        part_metas.append(
            AudioPartMeta(
                part_index=part.part_index,
                title=part.title,
                h2_start_slug=part.start_h2_slug,
                h2_end_slug=part.end_h2_slug,
                has_intro_dialogue=(part.part_index == 0 and not (is_vocab_part and not part.blocks)),
                audio_url=f"{slug}/{part_stem}.opus",
                seek_index_url=f"{slug}/{part_stem}.seek.json",
                timestamps_url=f"{slug}/{part_stem}.timestamps.json",
                duration_ms=total_part_ms,
                bytes=opus_path.stat().st_size,
                sha256=part_sha,
                has_vocab_glossary=is_vocab_part,
            )
        )
        total_article_ms += total_part_ms
        print(
            f"[OK] {slug} {part_stem}: {total_part_ms/1000:.1f}s | "
            f"{opus_path.stat().st_size/1024:.1f} KB | cues={len(cues)} | peak_vram={part_peak_vram_mb:.1f} MiB"
        )

    if methods_used == {"llm"}:
        article_pp = "llm"
    elif not methods_used or methods_used == {"nlp_fallback"}:
        article_pp = "nlp_fallback"
    else:
        article_pp = "mixed"
    entry = ArticleManifestEntry(
        slug=slug,
        title=title,
        content_hash=content_hash,
        language_mix=lang_mix,
        total_duration_ms=total_article_ms,
        parts=part_metas,
        preprocessed_by=article_pp,
        preprocessing_version=PIPELINE_VERSION,
        vocab_term_count=len(vocab_entries),
    )
    update_audio_manifest(manifest_path, resolved_base, bitrate_kbps, entry)
    return entry


def run_dry_run_plan(
    repo_root: Path,
    targets: list[Path],
    *,
    rich_depth: RichDepthMode = "balanced",
    include_vocab: bool = True,
) -> dict[str, object]:
    """Run CPU-only AST parity, 5-branch gating telemetry, IR sizing, and part budget audit."""
    total_parts = 0
    gating_counts: dict[str, int] = {}
    tier_counts: dict[int, int] = {1: 0, 2: 0, 3: 0}
    over_5500 = 0
    over_9000 = 0
    budget_warnings: list[tuple[str, int, float]] = []
    splits: list[tuple[str, int, float]] = []

    for md in targets:
        title, _, raw_blocks = parse_markdown_file(md)
        kept, rich_map = _prepare_rich_plan(raw_blocks, lang_mix="vi-en", rich_depth=rich_depth)
        for bid, (cls, ir, tier) in rich_map.items():
            gating_counts[cls.action] = gating_counts.get(cls.action, 0) + 1
            if cls.action != "SKIP_OR_COLLAPSE":
                tier_counts[tier.tier] = tier_counts.get(tier.tier, 0) + 1
            if ir is not None:
                if ir.requires_single_batch:
                    over_5500 += 1
                if ir.serialized_chars > MAX_IR_CHARS:
                    over_9000 += 1

        parts = split_blocks_into_parts(title, kept)
        if include_vocab and parts:
            parts, _ = apply_vocab_part_placement(parts, 18)
        total_parts += len(parts)
        max_m = max(p.estimated_minutes for p in parts)
        rel = str(md.relative_to(repo_root))
        if len(parts) > 1 or max_m > 28.0:
            splits.append((rel, len(parts), max_m))
        for p in parts:
            if p.estimated_minutes > MAX_COMBINED_VOCAB_PART_MINUTES:
                budget_warnings.append((rel, p.part_index, p.estimated_minutes))

    return {
        "articles": len(targets),
        "totalParts": total_parts,
        "gating": gating_counts,
        "tiers": tier_counts,
        "over5500Chars": over_5500,
        "over9000Chars": over_9000,
        "budgetWarnings": budget_warnings,
        "splits": splits,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Offline Vietnamese-English TTS pipeline for research_docs")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--article", type=str, help="Relative markdown path inside repo_root")
    parser.add_argument("--all", action="store_true", help="Process all markdown articles in corpus")
    parser.add_argument("--dry-run-plan", action="store_true", help="Verify AST parsing, gating stats & H2 <=28.5m splitting only")
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    parser.add_argument("--bitrate", type=int, choices=[24, 32], default=24)
    parser.add_argument("--rich-depth", choices=["balanced", "exhaustive"], default="balanced")
    parser.add_argument("--no-llm", action="store_true", help="Force local deterministic/NLP fallback")
    parser.add_argument("--resume", action="store_true", help="Skip completed v2.3 articles / reuse verified staging checkpoints")
    parser.add_argument("--force", action="store_true", help="Regenerate even if manifest/staging entry already exists")
    parser.add_argument("--skip-align", action="store_true", help="Skip MMS_FA word alignment")
    parser.add_argument("--no-vocab", action="store_true", help="Disable Track B English vocab_glossary appendix")
    parser.add_argument("--en-voice", type=str, default=None, help="Override US-English Kokoro voice (default: TTS_EN_VOICE or am_adam)")
    parser.add_argument("--base-url", type=str, default=None, help="Override baseUrl in audio-manifest.json")
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    load_dotenv(repo_root / ".env", override=False)
    load_dotenv(repo_root / ".env.local", override=True)
    if args.article:
        candidate = repo_root / args.article
        targets = [candidate] if candidate.exists() else [repo_root / f"{args.article}.md"]
    elif args.all or args.dry_run_plan:
        targets = discover_markdown_articles(repo_root)
    else:
        parser.error("Specify --article <path>, --all, or --dry-run-plan")

    if args.dry_run_plan:
        summary = run_dry_run_plan(
            repo_root,
            targets,
            rich_depth=args.rich_depth,
            include_vocab=not args.no_vocab,
        )
        print(f"DRY_RUN_PLAN ({args.rich_depth}): {summary['articles']} articles -> {summary['totalParts']} total parts")
        print(f"  Gating distribution: {summary['gating']}")
        print(f"  Complexity tiers: {summary['tiers']} | >5500c single-batch={summary['over5500Chars']} | >9000c overflow={summary['over9000Chars']}")
        for rel, n_p, mx in summary["splits"]:  # type: ignore[misc]
            print(f"  split: {rel:55s} parts={n_p:2d} max_part_min={mx:5.2f}m")
        if summary["budgetWarnings"]:
            print(f"  [BUDGET WARNING] {summary['budgetWarnings']}")
        return 0

    for idx, md in enumerate(targets, start=1):
        print(f"[{idx}/{len(targets)}] Article: {md.relative_to(repo_root)}", flush=True)
        process_article(
            repo_root,
            md,
            device=args.device,
            bitrate_kbps=args.bitrate,
            use_llm=not args.no_llm,
            resume=args.resume,
            force=args.force,
            skip_align=args.skip_align,
            base_url=args.base_url,
            include_vocab=not args.no_vocab,
            en_voice=args.en_voice,
            rich_depth=args.rich_depth,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
