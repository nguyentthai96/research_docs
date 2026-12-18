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
    assert "<en>latency</en>" in out
    assert "<en>P</en> 95" in out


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
    title, h, blocks = parse_markdown_file(REPO_ROOT / "guides" / "rag_kag_evaluation_guide.md")
    turns = generate_intro_dialogue(title, blocks, h, cfg, g)
    assert len(turns) == 3
    assert turns[0].speaker == "male_host"
    assert turns[1].speaker == "female_narrator"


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
    assert can_resume_article(manifest_p, "sample-doc", "abc", 1, audio_dir, require_llm=False) is True
    assert can_resume_article(manifest_p, "sample-doc", "abc", 1, audio_dir, require_llm=True) is False
