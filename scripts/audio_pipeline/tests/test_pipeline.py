"""Unit and corpus validation tests for research_docs offline TTS pipeline."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

from audio_pipeline.cli import discover_markdown_articles
from audio_pipeline.glossary import load_glossary
from audio_pipeline.intro_generator import generate_intro_dialogue
from audio_pipeline.markdown_ast import fnv1a_hex6, parse_markdown_file, split_blocks_into_parts
from audio_pipeline.nlp_fallback import normalize_bilingual_fallback
from audio_pipeline.opus_packager import encode_wav_to_opus, parse_ogg_opus_seek_index
from audio_pipeline.preprocessor import PreprocessConfig

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_shared_glossary_loads_losslessly() -> None:
    g = load_glossary()
    assert len(g.tech_dictionary) >= 160
    assert "throughput" in g.english_words
    assert len(g.contextual_rules) >= 3


def test_contextual_nlp_fallback_bilingual_tagging() -> None:
    g = load_glossary()
    out = normalize_bilingual_fallback(
        "Hệ thống đạt 120 TPS, tuân theo định lý CAP với độ phức tạp O(n log n) và latency P95.",
        g,
    )
    assert "<en>T P S</en>" in out
    assert "định lý <en>CAP</en>" in out
    assert "<en>O</en> lớn nờ lốc nờ" in out
    assert "<en>latency P</en> 95" in out


def test_corpus_h2_split_never_exceeds_30_minutes() -> None:
    articles = discover_markdown_articles(REPO_ROOT)
    assert len(articles) >= 80
    total_parts = 0
    for md in articles:
        title, _, blocks = parse_markdown_file(md)
        parts = split_blocks_into_parts(title, blocks)
        total_parts += len(parts)
        for p in parts:
            assert p.estimated_minutes <= 30.0, f"{md} part {p.part_index} exceeded 30m: {p.estimated_minutes}"
    assert total_parts > len(articles)


def test_intro_dialogue_fallback_structure(tmp_path: Path) -> None:
    g = load_glossary()
    cfg = PreprocessConfig(
        base_url="http://localhost",
        api_key="",
        model="none",
        cache_dir=tmp_path,
        use_llm=False,
    )
    title, h, blocks = parse_markdown_file(REPO_ROOT / "guides" / "tts-research" / "vietnamese-tts-research.md")
    turns = generate_intro_dialogue(title, blocks, h, cfg, g)
    assert len(turns) == 4
    assert turns[0].speaker == "male_host"
    assert turns[1].speaker == "female_narrator"
    assert turns[2].speaker == "male_host"
    assert turns[3].speaker == "female_narrator"
    assert "mười ba mục chính" in turns[1].tts_text.lower()


def test_ogg_opus_seek_index_granule_parsing(tmp_path: Path) -> None:
    import soundfile as sf

    # Generate 15s tone WAV -> encode Ogg Opus -> parse exact OggS page offsets
    sr = 48_000
    t = np.linspace(0, 15.0, sr * 15, endpoint=False, dtype=np.float32)
    wav = 0.2 * np.sin(2.0 * np.pi * 220.0 * t).astype(np.float32)
    wav_path = tmp_path / "tone.wav"
    opus_path = tmp_path / "tone.opus"
    sf.write(str(wav_path), wav, sr)
    encode_wav_to_opus(wav_path, opus_path, bitrate_kbps=24)

    seek = parse_ogg_opus_seek_index(opus_path, bucket_seconds=5.0)
    assert seek["schemaVersion"] == "2.1"
    assert seek["initByteEnd"] > 40
    assert seek["totalBytes"] == opus_path.stat().st_size
    assert len(seek["points"]) >= 2
    assert seek["points"][0]["byteOffset"] == seek["initByteEnd"]


def test_fnv1a_deterministic() -> None:
    assert fnv1a_hex6("Đánh Giá Hệ Thống RAG/KAG Hiện Đại") == fnv1a_hex6("Đánh Giá Hệ Thống RAG/KAG Hiện Đại")


def test_batched_preprocessing_and_resume_provenance(tmp_path: Path) -> None:
    from audio_pipeline.cli import can_resume_article
    from audio_pipeline.preprocessor import BilingualPreprocessor

    g = load_glossary()
    cfg = PreprocessConfig(
        base_url="http://127.0.0.1:19999/v1",
        api_key="sk-test",
        model="gemini-4-hydrogen-xhigh",
        cache_dir=tmp_path / "cache",
        use_llm=True,
        max_retries=0,
    )
    cfg.cache_dir.mkdir(parents=True, exist_ok=True)
    pp = BilingualPreprocessor(cfg, g)

    batch_calls: list[list[tuple[int, str, str]]] = []

    def fake_batch(items: list[tuple[int, str, str]]) -> dict[int, str]:
        batch_calls.append(items)
        return {idx: f"Chuẩn hóa <en>RAG</en> mục {idx}" for idx, _, _ in items}

    pp._call_llm_batch = fake_batch  # type: ignore[method-assign]
    out = pp.process_blocks_batch([("RAG test", "body"), ("RAG test", "body"), ("CAP theorem", "heading")])
    assert len(batch_calls) == 1
    assert len(batch_calls[0]) == 2  # duplicate ("RAG test", "body") deduplicated
    assert all(m == "llm" for _, m in out)
    assert out[0][0] == out[1][0]

    # Verify second run hits cache cleanly with zero LLM calls
    out2 = pp.process_blocks_batch([("RAG test", "body"), ("CAP theorem", "heading")])
    assert len(batch_calls) == 1
    assert all(m == "llm" for _, m in out2)

    # Verify require_llm rejects legacy nlp_fallback manifest entries
    audio_dir = tmp_path / "audio"
    part_dir = audio_dir / "sample-doc"
    part_dir.mkdir(parents=True, exist_ok=True)
    for fn in ("part-00.opus", "part-00.seek.json", "part-00.timestamps.json"):
        (part_dir / fn).write_text("ok", encoding="utf-8")
    manifest_p = audio_dir / "audio-manifest.json"
    manifest_p.write_text(
        json.dumps(
            {
                "schemaVersion": "2.1",
                "articles": {
                    "sample-doc": {
                        "contentHash": "abc",
                        "partCount": 1,
                        "preprocessedBy": "nlp_fallback",
                        "parts": [
                            {
                                "audioUrl": "sample-doc/part-00.opus",
                                "seekIndexUrl": "sample-doc/part-00.seek.json",
                                "timestampsUrl": "sample-doc/part-00.timestamps.json",
                            }
                        ],
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    assert can_resume_article(manifest_p, "sample-doc", "abc", 1, audio_dir, require_llm=False, expected_pp_version=None) is True  # type: ignore[arg-type]
    assert can_resume_article(manifest_p, "sample-doc", "abc", 1, audio_dir, require_llm=True) is False


def test_sanitizer_strips_icons_edge_hacks_digits_and_acronyms() -> None:
    from audio_pipeline.aligner import strip_markup_words
    from audio_pipeline.sanitizer import sanitize_vieneu_tts_text

    g = load_glossary()
    assert "<en>edge T T S</en>" in sanitize_vieneu_tts_text("<en>edge-tts</en>", g)
    out = sanitize_vieneu_tts_text(
        "hai chấm năm 🧠 <en>Vietnamese-Specific</en>, <en>edge-tts</en>, tê-tê-ét, wát-xơm, <en>Kokoro-82M</en>, <en>TTSPlayer.vue</en>, <en>DOM</en>, <en>SOTA</en>, <en>G2P</en>",
        g,
    )
    assert "🧠" not in out
    assert "tê-tê-ét" not in out
    assert "wát-xơm" not in out
    assert "<en>Vietnamese Specific</en>" in out
    assert "<en>edge T T S</en>" in out
    assert "<en>T T S</en>" in out
    assert "<en>WebAssembly</en>" in out
    assert "tám mươi hai" in out and "82" not in out
    assert "chấm <en>vue</en>" in out
    assert "<en>D O M</en>" in out
    assert "<en>S O T A</en>" in out
    assert "<en>G two P</en>" in out

    # Hyphenated display tokens split cleanly for MMS_FA scoring
    assert strip_markup_words("2.5 <en>Vietnamese-Specific</en>") == ["2.5", "Vietnamese", "Specific"]


def test_toc_ast_hierarchy_and_outline_extraction() -> None:
    from audio_pipeline.markdown_ast import extract_article_outline

    _, _, blocks = parse_markdown_file(REPO_ROOT / "guides" / "tts-research" / "vietnamese-tts-research.md")
    section_count, titles, has_toc = extract_article_outline(blocks)
    assert section_count == 13
    assert len(titles) == 13
    assert has_toc is True
    assert all("mục lục" not in t.lower() for t in titles)

    toc_blocks = [b for b in blocks if b.is_toc]
    assert len(toc_blocks) == 17
    parent_blocks = [b for b in toc_blocks if b.toc_depth == 0]
    sub_blocks = [b for b in toc_blocks if b.toc_depth == 1]
    assert len(parent_blocks) == 12
    assert len(sub_blocks) == 5
    # Verify deterministic DOM blockId parity stays unchanged
    assert toc_blocks[0].block_id == "b-0005-507ca4"


def test_toc_audio_stitcher_speedup_and_hierarchical_pauses(tmp_path: Path) -> None:
    from audio_pipeline.audio_stitcher import pause_ms_between, stitch_part_audio

    assert pause_ms_between("heading", "male_host", "toc", "female_narrator", next_toc_depth=0) == 220
    assert pause_ms_between("toc", "female_narrator", "toc", "female_narrator", next_toc_depth=1) == 85
    assert pause_ms_between("toc", "female_narrator", "toc", "female_narrator", next_toc_depth=0) == 210
    assert pause_ms_between("toc", "female_narrator", "heading", "male_host") == 650

    sr = 48_000
    t = np.linspace(0, 1.0, sr, endpoint=False, dtype=np.float32)
    # 200ms leading silence + 1.0s tone + 250ms trailing silence
    pad_l = np.zeros(int(0.20 * sr), dtype=np.float32)
    tone = 0.25 * np.sin(2.0 * np.pi * 220.0 * t).astype(np.float32)
    pad_r = np.zeros(int(0.25 * sr), dtype=np.float32)
    raw = np.concatenate([pad_l, tone, pad_r])

    segs, total_ms = stitch_part_audio(
        [
            ("cue-0001", "b-1", "heading", "male_host", "Anh Khôi", "Mục Lục", "Mục Lục", raw),
            ("cue-0002", "b-2", "toc", "female_narrator", "Mai Anh", "2. Ma trận", "2. Ma trận", raw),
            ("cue-0003", "b-3", "toc", "female_narrator", "Mai Anh", "2.1 Cloud", "2.1 Cloud", raw),
            ("cue-0004", "b-4", "toc", "female_narrator", "Mai Anh", "3. Tradeoff", "3. Tradeoff", raw),
        ],
        tmp_path / "out.wav",
        toc_depths={"cue-0002": 0, "cue-0003": 1, "cue-0004": 0},
        toc_rate=1.20,
    )
    assert len(segs) == 4
    # Exact hierarchical pauses between TOC cues
    assert segs[1].start_ms - segs[0].end_ms == 220
    assert segs[2].start_ms - segs[1].end_ms == 85
    assert segs[3].start_ms - segs[2].end_ms == 210
    # 1.0s active speech / 1.20 + ~44ms pad ~= 877ms (vs ~1450ms raw)
    toc_dur = segs[1].end_ms - segs[1].start_ms
    assert 780 <= toc_dur <= 980
    assert total_ms > 0


def test_vocab_extractor_normalization_dedup_and_offline_fallback(tmp_path: Path) -> None:
    from audio_pipeline.models import ArticleBlock
    from audio_pipeline.vocab_extractor import VocabExtractor, normalize_term_tts, resolve_ipa_override

    g = load_glossary()
    assert g.english_ipa_overrides.get("Jaccard") == "dʒəkˈɑːɹd"
    assert normalize_term_tts("Recall@K", g) == "Recall at K"
    assert normalize_term_tts("NDCG@K", g) == "N D C G at K"
    assert normalize_term_tts("MRR (Mean Reciprocal Rank)", g) == "M R R"
    assert resolve_ipa_override("Jaccard", "Jaccard", g) == "dʒəkˈɑːɹd"
    assert resolve_ipa_override("Jaccard Similarity", "Jaccard Similarity", g) is None

    # Offline fallback on guides/rag_kag_evaluation_guide.md + deduplication
    cfg_off = PreprocessConfig(
        base_url="http://127.0.0.1:19999/v1",
        api_key="test-key",
        model="none",
        cache_dir=tmp_path / "llm_off",
        use_llm=False,
    )
    ex_off = VocabExtractor(cfg_off, g, cache_dir=tmp_path / "vocab_off")
    title, h, blocks = parse_markdown_file(REPO_ROOT / "guides" / "rag_kag_evaluation_guide.md")
    entries, method = ex_off.extract_vocab(title, "guides/rag_kag_evaluation_guide", blocks, h, "vi-en")
    assert method == "ast_fallback"
    assert 10 <= len(entries) <= 25
    terms = [e.term for e in entries]
    assert any(e.term_tts == "Recall at K" for e in entries)
    for e in entries:
        assert "<en>" not in e.meaning_vi
        assert e.meaning_vi_tts

    # Explicit dedup check for plural/singular + acronym/expansion
    sample_blocks = [
        ArticleBlock("b-1", "h2", "heading", "male_host", "MRR (Mean Reciprocal Rank)", "mrr"),
        ArticleBlock("b-2", "p", "body", "female_narrator", "Mean Reciprocal Rank đo thứ hạng. Chunks và Chunk.", "mrr"),
    ]
    raw_entries = ex_off._normalize_and_dedup(
        [
            ex_off._fallback_extract("Test", sample_blocks, 1, 10)[0].__class__(
                term="MRR (Mean Reciprocal Rank)",
                term_tts="M R R",
                meaning_vi="Thứ hạng nghịch đảo trung bình.",
            ),
            ex_off._fallback_extract("Test", sample_blocks, 1, 10)[0].__class__(
                term="Mean Reciprocal Rank",
                term_tts="Mean Reciprocal Rank",
                meaning_vi="Trùng lặp cần gộp.",
            ),
            ex_off._fallback_extract("Test", sample_blocks, 1, 10)[0].__class__(
                term="Chunks",
                term_tts="Chunks",
                meaning_vi="Đoạn văn bản chia nhỏ.",
            ),
            ex_off._fallback_extract("Test", sample_blocks, 1, 10)[0].__class__(
                term="chunk",
                term_tts="chunk",
                meaning_vi="Trùng số ít.",
            ),
        ],
        max_items=10,
    )
    assert len(raw_entries) == 2

    # Unreachable LLM proxy must trip circuit breaker without polluting cache
    cfg_bad = PreprocessConfig(
        base_url="http://127.0.0.1:19999/v1",
        api_key="test-key",
        model="gemini-4-hydrogen-xhigh",
        cache_dir=tmp_path / "llm_bad",
        use_llm=True,
        timeout_s=1.0,
        max_retries=0,
    )
    ex_bad = VocabExtractor(cfg_bad, g, cache_dir=tmp_path / "vocab_bad")
    _, m_bad = ex_bad.extract_vocab(title, "guides/rag_kag_evaluation_guide", blocks, h, "vi-en")
    assert m_bad == "ast_fallback"
    assert ex_bad._circuit_open is True
    assert list((tmp_path / "vocab_bad").glob("*.json")) == []


def test_vocab_audio_stitcher_gaps_and_short_clip_loudness(tmp_path: Path) -> None:
    from audio_pipeline.audio_stitcher import _active_rms, pause_ms_between, stitch_part_audio, stitch_vocab_item
    from audio_pipeline.models import TimestampCue, VocabEntry

    assert pause_ms_between("body", "female_narrator", "vocab_glossary", "male_host") == 1100
    assert pause_ms_between("vocab_glossary", "male_host", "vocab_glossary", "en_coach") == 750
    assert pause_ms_between("vocab_glossary", "en_coach", "vocab_glossary", "en_coach") == 850

    sr = 48_000
    t_short = np.linspace(0, 0.45, int(0.45 * sr), endpoint=False, dtype=np.float32)
    t_long = np.linspace(0, 1.80, int(1.80 * sr), endpoint=False, dtype=np.float32)
    en1 = 0.08 * np.sin(2.0 * np.pi * 220.0 * t_short).astype(np.float32)
    en2 = 0.08 * np.sin(2.0 * np.pi * 220.0 * t_short).astype(np.float32)
    vi = 0.25 * np.sin(2.0 * np.pi * 200.0 * t_long).astype(np.float32)

    combined, en1_end, en2_start, en2_end, vi_start = stitch_vocab_item(en1, en2, vi, sr=sr)
    assert en2_start - en1_end == 400
    assert vi_start - en2_end == 1050
    assert combined.size > 0

    # Short <1.0s clip normalized close to -16 LUFS target (not left quiet)
    en_rms_db = 20.0 * np.log10(max(1e-6, _active_rms(combined[: int(en1_end * sr / 1000)], sr)))
    vi_rms_db = 20.0 * np.log10(max(1e-6, _active_rms(combined[int(vi_start * sr / 1000) :], sr)))
    assert abs(en_rms_db - vi_rms_db) <= 3.0

    entry = VocabEntry(
        term="Facade",
        term_tts="Facade",
        ipa="fəˈsɑːd",
        part_of_speech="noun",
        meaning_vi="Mẫu thiết kế cung cấp giao diện đơn giản hóa.",
        meaning_vi_tts="Mẫu thiết kế cung cấp giao diện đơn giản hóa.",
    )
    segs, total_ms = stitch_part_audio(
        [
            ("cue-0001", "b-1", "body", "female_narrator", "Mai Anh", "Body text", "Body text", vi),
            ("cue-0002", None, "vocab_glossary", "male_host", "Anh Khôi", "Intro vocab", "Intro vocab", vi),
            ("cue-0003", None, "vocab_glossary", "en_coach", "Kokoro am_adam + Mai Anh", "Facade", entry.meaning_vi_tts, np.zeros(0, dtype=np.float32)),
        ],
        tmp_path / "vocab_part.wav",
        vocab_subclips={"cue-0003": (entry, en1, en2, vi)},
    )
    assert total_ms > 0
    assert segs[1].start_ms - segs[0].end_ms == 1100
    assert segs[2].start_ms - segs[1].end_ms == 750
    meta = segs[2].vocab_meta
    assert meta is not None
    assert meta.en_pass1_end_ms > segs[2].start_ms
    assert meta.en_pass2_start_ms - meta.en_pass1_end_ms == 400
    assert meta.vi_start_ms - meta.en_pass2_end_ms == 1050

    cue_json = TimestampCue(
        cue_id=segs[2].cue_id,
        block_id=None,
        cue_type="vocab_glossary",
        speaker="en_coach",
        voice_name=segs[2].voice_name,
        start_ms=segs[2].start_ms,
        end_ms=segs[2].end_ms,
        text_preview=segs[2].text_preview,
        vocab=meta,
    ).to_dict()
    assert cue_json["vocab"]["term"] == "Facade"
    assert cue_json["vocab"]["enPass2StartMs"] == meta.en_pass2_start_ms


def test_vocab_overflow_part_placement_and_manifest_serialization() -> None:
    from audio_pipeline.cli import apply_vocab_part_placement
    from audio_pipeline.models import ArticleManifestEntry, AudioPartMeta

    # Case 1: single short guide attaches to parts[-1]
    t1, _, b1 = parse_markdown_file(REPO_ROOT / "guides" / "rag_kag_evaluation_guide.md")
    p1 = split_blocks_into_parts(t1, b1)
    u1, v_idx1 = apply_vocab_part_placement(p1, vocab_count=15)
    assert len(u1) == 1
    assert v_idx1 == 0
    assert u1[0].estimated_minutes <= 28.5

    # Case 2: 20k-word paper splits cleanly under calibrated 135/145 WPM and overflows 28.5m with vocab if tail is full
    t2, _, b2 = parse_markdown_file(REPO_ROOT / "papers" / "06_cluster_aware_anomaly.md")
    p2 = split_blocks_into_parts(t2, b2)
    assert len(p2) >= 6
    assert all(p.estimated_minutes <= 28.0 for p in p2)
    u2, v_idx2 = apply_vocab_part_placement(p2, vocab_count=20)
    assert v_idx2 in (len(p2) - 1, len(p2))
    assert u2[v_idx2].estimated_minutes <= 28.5
    for p in u2:
        assert int(p.estimated_minutes * 60_000) <= 1_800_000

    part_meta = AudioPartMeta(
        part_index=u2[-1].part_index,
        title=u2[-1].title,
        h2_start_slug=None,
        h2_end_slug=None,
        has_intro_dialogue=False,
        audio_url=f"papers/06_cluster_aware_anomaly/part-{u2[-1].part_index:02d}.opus",
        seek_index_url=f"papers/06_cluster_aware_anomaly/part-{u2[-1].part_index:02d}.seek.json",
        timestamps_url=f"papers/06_cluster_aware_anomaly/part-{u2[-1].part_index:02d}.timestamps.json",
        duration_ms=260_000,
        bytes=780_000,
        sha256="sha256:test",
        has_vocab_glossary=True,
    ).to_dict()
    assert part_meta["hasVocabGlossary"] is True

    art_meta = ArticleManifestEntry(
        slug="papers/06_cluster_aware_anomaly",
        title=t2,
        content_hash="sha256:8117207a415308e9",
        language_mix="en",
        total_duration_ms=1_000_000,
        parts=[],
        preprocessed_by="llm",
        vocab_term_count=20,
    ).to_dict()
    assert art_meta["preprocessingVersion"] == "v2.3"
    assert art_meta["vocabTermCount"] == 20
