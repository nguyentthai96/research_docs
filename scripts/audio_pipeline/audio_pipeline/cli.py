"""CLI entrypoint orchestrating sequential 4GB-VRAM-safe offline TTS generation."""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Optional

from .aligner import MmsForcedAligner
from .audio_stitcher import stitch_part_audio
from .glossary import load_glossary
from .intro_generator import generate_intro_dialogue
from .markdown_ast import parse_markdown_file, split_blocks_into_parts
from .models import ArticleManifestEntry, AudioPartMeta, TimestampCue, UtteranceSpec
from .opus_packager import (
    encode_wav_to_opus,
    parse_ogg_opus_seek_index,
    sha256_file,
    update_audio_manifest,
    write_timestamps_json,
)
from .preprocessor import BilingualPreprocessor, PreprocessConfig
from .tts_engine import VieNeuSynthesizer

PIPELINE_VERSION = "v2.1"
EXCLUDE_DIRS = {"node_modules", ".vitepress", ".agents", "scripts", "public", "api", "server", "shared", "docs"}


def discover_markdown_articles(repo_root: Path) -> list[Path]:
    """Discover all target documentation .md files in research_docs matching corpus count."""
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
    """Check whether pre-baked part artifacts already exist and match current Markdown contentHash."""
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
            for key in ("audioUrl", "seekIndexUrl", "timestampsUrl"):
                if not (audio_dir / p[key]).exists():
                    return False
        return True
    except Exception:
        return False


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
) -> ArticleManifestEntry:
    """Run complete sequential pipeline for one Markdown article and update manifest v2.1."""
    slug = article_slug(repo_root, md_path)
    title, content_hash, blocks = parse_markdown_file(md_path)
    parts = split_blocks_into_parts(title, blocks)

    glossary = load_glossary(repo_root / "shared" / "tts-glossary.json")
    pp_cfg = PreprocessConfig.from_env(repo_root, use_llm=use_llm)
    preprocessor = BilingualPreprocessor(pp_cfg, glossary)

    audio_root = repo_root / "public" / "audio"
    manifest_path = audio_root / "audio-manifest.json"
    resolved_base = base_url or os.getenv("AUDIO_CDN_BASE_URL", "/research_docs/audio")

    if resume and not force and can_resume_article(manifest_path, slug, content_hash, len(parts), audio_root, require_llm=use_llm):
        print(f"[SKIP resume] {slug} ({len(parts)} parts, contentHash unchanged)")
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))["articles"][slug]
        return ArticleManifestEntry(
            slug=slug,
            title=existing["title"],
            content_hash=existing["contentHash"],
            language_mix=existing.get("languageMix", "vi-en"),
            total_duration_ms=existing["totalDurationMs"],
            preprocessed_by=existing.get("preprocessedBy", "nlp_fallback"),
        )

    # Preprocess all parts + generate 2-voice intro_dialogue for Part 0 first (no GPU used yet)
    part_utterances: dict[int, list[UtteranceSpec]] = {}
    methods_used: set[str] = set()
    for part in parts:
        specs: list[UtteranceSpec] = []
        cue_seq = 0
        if part.part_index == 0:
            intro_turns = generate_intro_dialogue(title, blocks, content_hash, pp_cfg, glossary)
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
        batch_results = preprocessor.process_blocks_batch([(blk.raw_text, blk.role) for blk in part.blocks])
        for blk, (tts_txt, method) in zip(part.blocks, batch_results):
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
        part_utterances[part.part_index] = specs

    # Process each part sequentially: TTS -> free_cuda() -> MMS_FA -> Opus + Seek/Timestamps
    part_metas: list[AudioPartMeta] = []
    total_article_ms = 0

    for part in parts:
        specs = part_utterances[part.part_index]
        # Stage A: VieNeu TTS synthesis
        synth = VieNeuSynthesizer(device=device, max_batch_size=8)
        raw_audio_rows = []
        try:
            for spec in specs:
                wav = synth.synthesize(spec.tts_text, spec.voice_name, spec.speaker)
                raw_audio_rows.append(
                    (spec.cue_id, spec.block_id, spec.cue_type, spec.speaker, spec.voice_name, spec.raw_text, spec.tts_text, wav)
                )
        finally:
            synth.unload()

        part_rel_dir = Path(slug)
        part_stem = f"part-{part.part_index:02d}"
        out_dir = audio_root / part_rel_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        opus_path = out_dir / f"{part_stem}.opus"
        seek_path = out_dir / f"{part_stem}.seek.json"
        ts_path = out_dir / f"{part_stem}.timestamps.json"

        with tempfile.TemporaryDirectory(prefix="stitch_") as tmp:
            stitched_wav = Path(tmp) / f"{part_stem}.wav"
            toc_depths = {s.cue_id: s.toc_depth for s in specs if s.toc_depth is not None}
            stitched_segments, total_part_ms = stitch_part_audio(
                raw_audio_rows,
                stitched_wav,
                toc_depths=toc_depths,
                toc_rate=1.20,
            )

            # Stage B: Forced Alignment (CUDA VRAM cleared before MMS_FA loads)
            cues: list[TimestampCue] = []
            aligner: Optional[MmsForcedAligner] = None if skip_align else MmsForcedAligner(device=device)
            try:
                for seg in stitched_segments:
                    words = []
                    if aligner is not None and seg.cue_type != "intro_dialogue":
                        rel_words = aligner.align_utterance(seg.raw_audio_48k, seg.spoken_text)
                        for w in rel_words:
                            w.start_ms += seg.start_ms
                            w.end_ms += seg.start_ms
                        words = rel_words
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
                        )
                    )
            finally:
                if aligner is not None:
                    aligner.unload()

            encode_wav_to_opus(stitched_wav, opus_path, bitrate_kbps=bitrate_kbps)

        seek_payload = parse_ogg_opus_seek_index(opus_path, bucket_seconds=12.0)
        seek_path.write_text(json.dumps(seek_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_timestamps_json(ts_path, part.part_index, total_part_ms, cues)

        part_metas.append(
            AudioPartMeta(
                part_index=part.part_index,
                title=part.title,
                h2_start_slug=part.start_h2_slug,
                h2_end_slug=part.end_h2_slug,
                has_intro_dialogue=(part.part_index == 0),
                audio_url=f"{slug}/{part_stem}.opus",
                seek_index_url=f"{slug}/{part_stem}.seek.json",
                timestamps_url=f"{slug}/{part_stem}.timestamps.json",
                duration_ms=total_part_ms,
                bytes=opus_path.stat().st_size,
                sha256=sha256_file(opus_path),
            )
        )
        total_article_ms += total_part_ms
        print(
            f"[OK] {slug} {part_stem}: {total_part_ms/1000:.1f}s | "
            f"{opus_path.stat().st_size/1024:.1f} KB | cues={len(cues)}"
        )

    lang_mix = detect_language_mix(" ".join(b.raw_text for b in blocks[:20]))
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
    )
    update_audio_manifest(manifest_path, resolved_base, bitrate_kbps, entry)
    return entry


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Offline Vietnamese-English TTS pipeline for research_docs")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--article", type=str, help="Relative markdown path inside repo_root")
    parser.add_argument("--all", action="store_true", help="Process all markdown articles in corpus")
    parser.add_argument("--dry-run-plan", action="store_true", help="Verify AST parsing & H2 <=30m splitting only")
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    parser.add_argument("--bitrate", type=int, choices=[24, 32], default=24)
    parser.add_argument("--no-llm", action="store_true", help="Force backward local NLP fallback")
    parser.add_argument("--resume", action="store_true", help="Skip articles whose contentHash already exists")
    parser.add_argument("--force", action="store_true", help="Regenerate even if manifest entry already exists")
    parser.add_argument("--skip-align", action="store_true", help="Skip MMS_FA word alignment")
    parser.add_argument("--base-url", type=str, default=None, help="Override baseUrl in audio-manifest.json")
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    if args.article:
        candidate = repo_root / args.article
        targets = [candidate] if candidate.exists() else [repo_root / f"{args.article}.md"]
    elif args.all or args.dry_run_plan:
        targets = discover_markdown_articles(repo_root)
    else:
        parser.error("Specify --article <path>, --all, or --dry-run-plan")

    if args.dry_run_plan:
        total_parts = 0
        oversized = []
        for md in targets:
            title, _, blocks = parse_markdown_file(md)
            parts = split_blocks_into_parts(title, blocks)
            total_parts += len(parts)
            max_m = max(p.estimated_minutes for p in parts)
            if len(parts) > 1 or max_m > 30.0:
                oversized.append((str(md.relative_to(repo_root)), len(parts), max_m))
        print(f"DRY_RUN_PLAN: {len(targets)} articles -> {total_parts} total parts")
        for rel, n_p, mx in oversized:
            print(f"  split: {rel:55s} parts={n_p:2d} max_part_min={mx:5.2f}m")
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
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
