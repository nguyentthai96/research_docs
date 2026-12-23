"""Live integration tests covering .env.local OpenAI proxy, GPU/Opus outputs, and edge cases."""

from __future__ import annotations

import hashlib
import json
import socket
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from audio_pipeline.cli import process_article
from audio_pipeline.glossary import load_glossary
from audio_pipeline.markdown_ast import parse_markdown_file, split_blocks_into_parts
from audio_pipeline.models import ArticleManifestEntry, AudioPartMeta
from audio_pipeline.opus_packager import parse_ogg_opus_seek_index
from audio_pipeline.preprocessor import BilingualPreprocessor, PreprocessConfig

REPO_ROOT = Path(__file__).resolve().parents[3]


def _proxy_8045_online() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 8045), timeout=1.0):
            return True
    except OSError:
        return False


@pytest.mark.skipif(not _proxy_8045_online(), reason="Local OpenAI proxy 127.0.0.1:8045 is not running")
def test_it01_env_local_loaded_and_live_llm_succeeds(tmp_path: Path) -> None:
    """Verify .env.local wiring and real http://127.0.0.1:8045/v1 single + batched LLM preprocessing."""
    cfg = PreprocessConfig.from_env(REPO_ROOT, use_llm=True)
    assert cfg.base_url == "http://127.0.0.1:8045/v1"
    assert cfg.model == "gemini-4-hydrogen-xhigh"
    assert cfg.use_llm is True

    isolated_cfg = PreprocessConfig(
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        model=cfg.model,
        fallback_model=cfg.fallback_model,
        batch_model=cfg.batch_model,
        cache_dir=tmp_path,
        use_llm=True,
        timeout_s=45.0,
        max_retries=1,
    )
    pp = BilingualPreprocessor(isolated_cfg, load_glossary())
    single_txt, single_method = pp.process_block("Định lý CAP đánh đổi Consistency và Availability.", "body")
    assert single_method == "llm", f"Expected primary model 200 OK, got {single_method} ({pp.llm_error_reason})"
    assert "<en>" in single_txt

    outputs = pp.process_blocks_batch(
        [
            ("Hệ thống RAG đạt 120 TPS theo định lý CAP.", "body"),
            ("Độ trễ P95 ở mức O(n log n).", "body"),
        ]
    )
    assert len(outputs) == 2
    for out_txt, method in outputs:
        assert method == "llm", f"Expected batch LLM 200 OK, got {method} ({pp.llm_error_reason})"
        assert "<en>" in out_txt
    assert pp._circuit_open is False
    assert len(list(tmp_path.glob("*.json"))) == 3


@pytest.mark.skipif(not _proxy_8045_online(), reason="Local OpenAI proxy 127.0.0.1:8045 is not running")
def test_it01b_invalid_token_circuit_breaker(tmp_path: Path) -> None:
    """Verify invalid API key trips circuit breaker immediately without poisoning cache."""
    cfg = PreprocessConfig.from_env(REPO_ROOT, use_llm=True)
    bad_cfg = PreprocessConfig(
        base_url=cfg.base_url,
        api_key="sk-invalid-token-for-circuit-test",
        model=cfg.model,
        fallback_model=cfg.fallback_model,
        cache_dir=tmp_path,
        use_llm=True,
        timeout_s=10.0,
        max_retries=0,
    )
    pp = BilingualPreprocessor(bad_cfg, load_glossary())
    out_txt, method = pp.process_block("Hệ thống RAG đạt 120 TPS theo định lý CAP.", "body")
    assert method == "nlp_fallback"
    assert "<en>" in out_txt
    assert pp._circuit_open is True
    assert pp.llm_error_reason is not None
    assert list(tmp_path.glob("*.json")) == []


def test_it02_unreachable_llm_timeout_fallback(tmp_path: Path) -> None:
    """Verify unreachable OpenAI endpoint degrades cleanly to local NLP without crashing."""
    cfg = PreprocessConfig(
        base_url="http://127.0.0.1:19999/v1",
        api_key="sk-test-invalid",
        model="gemini-4-hydrogen",
        cache_dir=tmp_path,
        use_llm=True,
        timeout_s=1.0,
        max_retries=0,
    )
    pp = BilingualPreprocessor(cfg, load_glossary())
    txt, method = pp.process_block("Kiểm tra độ trễ P95 và latency.", "body")
    assert method == "nlp_fallback"
    assert "<en>latency</en>" in txt
    assert pp.llm_error_reason is not None


def test_it03_invalid_inputs_and_corrupted_ogg_error(tmp_path: Path) -> None:
    """Verify explicit errors on missing article and malformed OggS bytes."""
    with pytest.raises(FileNotFoundError):
        process_article(REPO_ROOT, REPO_ROOT / "nonexistent-article-404.md", use_llm=False)

    bad_opus = tmp_path / "corrupt.opus"
    bad_opus.write_bytes(b"NOT_AN_OGG_STREAM_00000000000000")
    with pytest.raises(ValueError, match="Invalid OggS framing"):
        parse_ogg_opus_seek_index(bad_opus)


def test_it04_prebaked_manifest_and_ffprobe_integrity() -> None:
    """Verify generated Schema v2.1 manifest, SHA-256 checksums, ffprobe Opus headers & intro cue."""
    audio_dir = REPO_ROOT / "public" / "audio"
    manifest_path = audio_dir / "audio-manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == "2.1"
    assert "guides/rag_kag_evaluation_guide" in manifest["articles"]

    for slug, art in manifest["articles"].items():
        assert art["partCount"] == len(art["parts"]) >= 1
        for part in art["parts"]:
            opus_p = audio_dir / part["audioUrl"]
            seek_p = audio_dir / part["seekIndexUrl"]
            ts_p = audio_dir / part["timestampsUrl"]
            assert opus_p.exists() and seek_p.exists() and ts_p.exists()
            assert opus_p.stat().st_size == part["bytes"]

            digest = "sha256:" + hashlib.sha256(opus_p.read_bytes()).hexdigest()[:24]
            assert digest == part["sha256"]

            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate", "-of", "json", str(opus_p)],
                capture_output=True,
                text=True,
                check=True,
            )
            streams = json.loads(probe.stdout)["streams"]
            assert streams[0]["codec_name"] == "opus"
            assert int(streams[0]["sample_rate"]) == 48000

            ts = json.loads(ts_p.read_text(encoding="utf-8"))
            if part["partIndex"] == 0:
                intro_cues = [c for c in ts["cues"] if c["type"] == "intro_dialogue"]
                assert len(intro_cues) >= 2
                assert all(c["blockId"] is None for c in intro_cues)


def test_it05_multipart_split_contract_serialization() -> None:
    """Verify >30m article splits into bounded <=28.0m parts and serializes Schema v2.1 parts[]."""
    title, chash, blocks = parse_markdown_file(REPO_ROOT / "papers" / "06_cluster_aware_anomaly.md")
    parts = split_blocks_into_parts(title, blocks)
    assert len(parts) >= 6
    assert all(p.estimated_minutes <= 28.0 for p in parts)
    assert all(int(p.estimated_minutes * 60_000) <= 1_800_000 for p in parts)

    entry = ArticleManifestEntry(
        slug="papers/06_cluster_aware_anomaly",
        title=title,
        content_hash=chash,
        language_mix="en",
        total_duration_ms=sum(int(p.estimated_minutes * 60_000) for p in parts),
        parts=[
            AudioPartMeta(
                part_index=p.part_index,
                title=p.title,
                h2_start_slug=p.start_h2_slug,
                h2_end_slug=p.end_h2_slug,
                has_intro_dialogue=(p.part_index == 0),
                audio_url=f"papers/06_cluster_aware_anomaly/part-{p.part_index:02d}.opus",
                seek_index_url=f"papers/06_cluster_aware_anomaly/part-{p.part_index:02d}.seek.json",
                timestamps_url=f"papers/06_cluster_aware_anomaly/part-{p.part_index:02d}.timestamps.json",
                duration_ms=int(p.estimated_minutes * 60_000),
                bytes=12345,
                sha256="sha256:0000",
            )
            for p in parts
        ],
    ).to_dict()
    assert entry["partCount"] == len(parts)
    assert len(entry["parts"]) == len(parts)
    assert entry["parts"][0]["hasIntroDialogue"] is True
    assert entry["parts"][1]["hasIntroDialogue"] is False
