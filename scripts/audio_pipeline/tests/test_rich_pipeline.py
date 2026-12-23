"""Comprehensive unit & regression tests for v2.3-Deep+Smooth rich content pipeline."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import soundfile as sf

from audio_pipeline.audio_stitcher import (
    match_lufs_bs1770_in_ram,
    measure_bs1770_lufs,
    pause_ms_between,
    stitch_clause_wavs,
    stitch_part_audio,
)
from audio_pipeline.cli import (
    PIPELINE_VERSION,
    _prepare_rich_plan,
    can_resume_article,
    discover_markdown_articles,
    run_dry_run_plan,
)
from audio_pipeline.glossary import load_glossary
from audio_pipeline.io_and_llm import atomic_write_json, invoke_chat_json, scrub_sensitive_metadata
from audio_pipeline.ir_extractors import extract_preaggregated_ir, normalize_table_icons, sanitize_html_fragment
from audio_pipeline.markdown_ast import apply_post_ast_hygiene, parse_markdown_file
from audio_pipeline.math_verbalizer import verbalize_inline_math, verbalize_math_block
from audio_pipeline.models import ArticleBlock
from audio_pipeline.opus_packager import encode_wav_to_opus, parse_ogg_opus_seek_index
from audio_pipeline.preprocessor import PROMPT_VERSION, BilingualPreprocessor, PreprocessConfig
from audio_pipeline.rich_classifier import classify_rich_block, score_complexity
from audio_pipeline.rich_narrator import (
    RichNarrator,
    clean_verbatim_narrative,
    deterministic_rich_fallback,
    verify_rich_output,
)
from audio_pipeline.sanitizer import sanitize_vieneu_tts_text, unspace_class_a_acronyms

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_fr001_discovery_81_and_nul_scrub() -> None:
    articles = discover_markdown_articles(REPO_ROOT)
    assert len(articles) == 81
    assert all("openspec" not in p.parts for p in articles)
    _, _, blocks = parse_markdown_file(REPO_ROOT / "papers" / "02_twibot22_benchmark.md")
    assert all("\x00" not in b.raw_text for b in blocks)


def test_fr003_post_ast_hygiene_and_hash_preservation() -> None:
    title, _, blocks = parse_markdown_file(REPO_ROOT / "guides" / "rea-research" / "rea_practical_implementation_playbook.md")
    assert title
    # Uppercase placeholder expanded in raw_text_for_tts without mutating hash_source
    out = apply_post_ast_hygiene(
        "Điền [DÁN_MÃ_PSEUDOCODE_HOẶC_VBA_VÀO_ĐÂY] theo Table[1] và Eq.[12], bỏ trích dẫn [35] với 10<sup>6</sup>.",
        is_prose_b_block=True,
        inject_tip_prefix=True,
    )
    assert out.startswith("Mẹo hữu ích.")
    assert "Table 1" in out and "Eq. 12" in out
    assert "[35]" not in out
    assert "10 mũ 6" in out
    assert "[DÁN_MÃ" not in out


def test_fr004_rule_a_to_g_and_negative_brackets() -> None:
    chk = ArticleBlock("r-1", "fence", "rich_summary", "female_narrator", "[ ] Verify backup\n[ ] Check hash")
    res_a = classify_rich_block(chk)
    assert res_a.action == "READ_VERBATIM_CLEAN" and res_a.rule_matched == "Rule A"

    box_tbl = ArticleBlock("r-2", "fence", "rich_summary", "female_narrator", "┌───┬───┐\n│ A │ B │\n├───┼───┤\n│ 1 │ 2 │\n└───┴───┘")
    assert classify_rich_block(box_tbl).cue_type == "table"

    dir_tree = ArticleBlock("r-3", "fence", "rich_summary", "female_narrator", "src/\n├── app.py\n└── utils.py")
    dec_tree = ArticleBlock("r-4", "fence", "rich_summary", "female_narrator", "Root?\n├── Nếu throughput cao --> Chọn Rust\n└── Nếu nhanh --> Python")
    c_dir = classify_rich_block(dir_tree)
    c_dec = classify_rich_block(dec_tree)
    assert c_dir.subtype == "ascii_directory_tree"
    assert c_dec.subtype == "ascii_decision_tree"

    cli_blk = ArticleBlock("r-5", "fence", "rich_summary", "female_narrator", "npm run docs:build\n# verify http://localhost:4173", rich_category="bash")
    assert classify_rich_block(cli_blk).cue_type == "script_cli"

    # Negative bracket check: single tag `[main]`/`[info]` in plain fence must NOT trigger Rule F
    non_prompt = ArticleBlock("r-6", "fence", "rich_summary", "female_narrator", "[main] worker booted at [info] level")
    assert classify_rich_block(non_prompt).action != "READ_VERBATIM_CLEAN"

    # Positive Rule F prompt check
    prompt_blk = ArticleBlock("r-7", "fence", "rich_summary", "female_narrator", "Vai trò: Chuyên gia.\nHãy phân tích [MÔ_TẢ_BÀI_TOÁN] và chọn [tối ưu chi phí / tốc độ].")
    assert classify_rich_block(prompt_blk).action == "READ_VERBATIM_CLEAN"


def test_complexity_scorer_p1_to_p7_and_exhaustive_mode() -> None:
    hub_cls = classify_rich_block(ArticleBlock("b-1", "table", "table", "female_narrator", "| Tài liệu | Link |\n| --- | --- |\n| Hub | /guides |"))
    t1 = score_complexity(hub_cls, {"rows": 2, "cols": 2, "winner_mode": "hub_navigation", "numeric_cells": 0})
    assert t1.tier == 1 and 25 <= t1.max_words <= 90

    bench_cls = classify_rich_block(ArticleBlock("b-2", "table", "table", "female_narrator", "tbl"))
    t3 = score_complexity(bench_cls, {"rows": 9, "cols": 7, "span_cells": 3, "has_ablation_or_deltas": True, "oom_or_missing_markers": 1, "context_numbers_count": 3, "numeric_cells": 40, "is_very_dense": True})
    assert t3.tier == 3 and 250 <= t3.min_words and t3.max_words <= 550 and 2 <= t3.sub_cue_count <= 4

    t3_exh = score_complexity(bench_cls, {"rows": 9, "cols": 7, "span_cells": 3, "numeric_cells": 40}, depth_mode="exhaustive")
    assert t3_exh.min_words == 500 and t3_exh.max_words == 900 and t3_exh.sub_cue_count >= 3


def test_fr005_ir_xss_strip_icons_and_papers06_7_columns() -> None:
    # XSS stripping
    soup = sanitize_html_fragment('<table><tr><th onclick="alert(1)">OK</th><td><script>evil()</script><a href="javascript:x()">Click</a>Val</td></tr></table>')
    html_str = str(soup)
    assert "<script" not in html_str and "onclick" not in html_str and "javascript:" not in html_str

    # Icon repeats & half-stars pre-sanitizer
    assert normalize_table_icons("✅✅✅") == "hỗ trợ tối đa"
    assert normalize_table_icons("⭐⭐⭐½") == "3,5 trên 5 sao"

    # Real papers/06 Table 3 (b-0102-76ec19) & Table 4 (b-0104-fa43ab) recover 7 columns
    _, _, blocks = parse_markdown_file(REPO_ROOT / "papers" / "06_cluster_aware_anomaly.md")
    tbl3 = next(b for b in blocks if b.block_id == "b-0102-76ec19")
    cls3 = classify_rich_block(tbl3)
    ir3 = extract_preaggregated_ir(tbl3, cls3)
    assert ir3.payload["totalCols"] == 7
    assert any("DBLP AUROC" in h for h in ir3.payload["headers"])
    assert "0.8696" in ir3.raw_cell_numbers


def test_fr006_fr007_verbatim_math_verification_gate_and_fallback() -> None:
    g = load_glossary()
    # Clean verbatim
    cues_v = clean_verbatim_narrative(
        'Vai trò: Architect. Dữ liệu {"key": "val", "timeout": 30}. Đánh dấu [SEEN] và [USER_ROLE].',
        g,
    )
    joined_v = " ".join(cues_v)
    joined_plain = joined_v.replace("<en>", "").replace("</en>", "")
    assert "Hết phần prompt mẫu." in joined_plain
    assert ".." not in joined_plain
    assert '{"key"' not in joined_v
    assert "mục đã quan sát trực tiếp" in joined_plain

    # Math verbalization
    en_inline = verbalize_inline_math(r"\frac{a}{b}", language_mix="en")
    assert "a over b" in en_inline
    vi_disp = verbalize_math_block(r"$$\sum_{i=1}^{n} x_i$$ Figure 8: shows convergence.", trailing_prose="Figure 8: shows convergence.")
    assert "\\sum" not in vi_disp and "shows convergence" in vi_disp

    # RichVerificationGate blocks hallucinations, box chars, multi-dot CLI in <en>, >200c clauses
    _, _, blocks = parse_markdown_file(REPO_ROOT / "papers" / "06_cluster_aware_anomaly.md")
    tbl3 = next(b for b in blocks if b.block_id == "b-0102-76ec19")
    cls3 = classify_rich_block(tbl3)
    ir3 = extract_preaggregated_ir(tbl3, cls3)
    tier3 = score_complexity(cls3, ir3.metrics)

    ok_bad, _, errs = verify_rich_output(["CARE đạt 999.9% ở DBLP │ test."], ir3, tier3)
    assert ok_bad is False and any("ungrounded_number" in e for e in errs) and "box_drawing_chars" in errs

    fb = deterministic_rich_fallback(ir3, tier3, glossary=g, language_mix="vi-en")
    ok_fb, repaired_fb, _ = verify_rich_output(fb, ir3, tier3)
    assert ok_fb is True
    for sub in repaired_fb:
        for s in sub.split("."):
            stripped = s.replace("<en>", "").replace("</en>", "").strip()
            assert len(stripped) <= 200


def test_fr008_fr013_fr014_timeout_cache_isolation_and_atomic_scrub(tmp_path: Path) -> None:
    from openai import APITimeoutError

    # 1. Scrub secrets & home paths
    cleaned = scrub_sensitive_metadata({"api_key": "sk-secret1234567890", "base_url": "https://proxy.local", "msg": "err at sk-abcd12345678 /home/alice/work"})
    assert "api_key" not in cleaned and "base_url" not in cleaned
    assert "sk-abcd12345678" not in cleaned["msg"] and "/home/alice" not in cleaned["msg"]

    cfile = tmp_path / "atomic.json"
    atomic_write_json(cfile, {"api_key": "dropme", "ok": 1, "note": "/Users/bob/docs"}, scrub=True)
    saved = json.loads(cfile.read_text())
    assert "api_key" not in saved and "/Users/bob" not in saved["note"]

    # 2. APITimeoutError advances cleanly to fallback_model before opening circuit
    client = MagicMock()
    good_resp = MagicMock()
    good_resp.choices = [MagicMock(message=MagicMock(content='{"tts_text": "Xin chao <en>RAG</en>"}'))]
    client.chat.completions.create.side_effect = [APITimeoutError(request=MagicMock()), good_resp]

    circ = {"open": False}
    out = invoke_chat_json(
        client,
        system_prompt="sys",
        user_payload="usr",
        models=["primary-m", "fallback-m"],
        max_retries=0,
        on_circuit_open=lambda _: circ.__setitem__("open", True),
        is_circuit_open=lambda: circ["open"],
        fatal_on_connection_error=True,
    )
    assert circ["open"] is False
    assert out == {"tts_text": "Xin chao <en>RAG</en>"}

    # 3. Preserve PROMPT_VERSION == v2.0 and prevent --no-llm from overwriting LLM cache slot in rich_v1
    assert PROMPT_VERSION == "v2.0"
    g = load_glossary()
    cfg_on = PreprocessConfig("http://127.0.0.1:19999/v1", "sk-test-xyz", "m1", tmp_path / "llm", use_llm=True)
    narr = RichNarrator(cfg_on, g)
    tbl_blk = ArticleBlock("b-0099-abcdef", "table", "table", "female_narrator", "| A | B |\n|---|---|\n| X | 10 |")
    tbl_cls = classify_rich_block(tbl_blk)
    ir = extract_preaggregated_ir(tbl_blk, tbl_cls)
    tier = score_complexity(tbl_cls, ir.metrics)
    cpath = narr._cache_path(ir.to_compact_json(), "vi-en")
    atomic_write_json(cpath, {"method": "llm", "sub_cues": ["LLM cached table cue."]})

    cfg_off = PreprocessConfig("http://127.0.0.1:19999/v1", "", "m1", tmp_path / "llm", use_llm=False)
    narr_off = RichNarrator(cfg_off, g)
    out_off = narr_off.narrate_rich_items([(tbl_blk, tbl_cls, ir, tier)], language_mix="vi-en")
    assert out_off[tbl_blk.block_id].source_method == "deterministic"
    # Critical cache safety: offline fallback must NEVER overwrite an existing method == "llm" slot
    saved_slot = json.loads(cpath.read_text())
    assert saved_slot["method"] == "llm"
    assert saved_slot["sub_cues"] == ["LLM cached table cue."]


def test_fr009_fr010_s1plus_unspace_dsp_and_resume(tmp_path: Path) -> None:
    # 1. Runtime Class-A acronym unspacing keeps v2.0 cache intact while keeping Class-B spaced
    cached_v2 = "Sử dụng <en>A P I</en> và <en>L L M</en> qua <en>D O M</en> với <en>C L I</en>."
    runtime_spoken = unspace_class_a_acronyms(cached_v2)
    assert "<en>API</en>" in runtime_spoken
    assert "<en>LLM</en>" in runtime_spoken
    assert "<en>D O M</en>" in runtime_spoken  # Class-B stays spaced
    assert "<en>C L I</en>" in runtime_spoken  # Class-B stays spaced
    assert "\u2500" not in sanitize_vieneu_tts_text("Khối ─┬─ A P I", load_glossary())

    # 2. BS.1770 LUFS in-RAM matching + 15ms fades + room-tone + 4.0s Opus seek bucket
    sr = 48_000
    t = np.linspace(0, 1.0, sr, endpoint=False, dtype=np.float32)
    quiet = 0.03 * np.sin(2 * np.pi * 220 * t).astype(np.float32)
    loud = 0.55 * np.sin(2 * np.pi * 220 * t).astype(np.float32)
    matched = match_lufs_bs1770_in_ram([quiet, loud], target_lufs=-16.0, sr=sr)
    assert abs(measure_bs1770_lufs(matched[0]) - measure_bs1770_lufs(matched[1])) <= 1.5
    stitched_clause = stitch_clause_wavs(matched, pause_ms=150.0, fade_ms=15.0, sr=sr)
    assert stitched_clause.size > quiet.size + loud.size

    # Verify default seek index bucket == 4.0s and PIPELINE_VERSION == v2.3
    assert PIPELINE_VERSION == "v2.3"
    t5 = np.linspace(0, 9.0, sr * 9, endpoint=False, dtype=np.float32)
    wav9 = 0.2 * np.sin(2 * np.pi * 220 * t5).astype(np.float32)
    wav_p, opus_p = tmp_path / "p.wav", tmp_path / "p.opus"
    sf.write(str(wav_p), wav9, sr)
    encode_wav_to_opus(wav_p, opus_p)
    seek = parse_ogg_opus_seek_index(opus_p)
    assert seek["chunkSeconds"] == 4.0
    assert len(seek["points"]) >= 2

    # 3. S1+ Mid-Sentence Table Guard keeps mid-sentence HTML/MD tables on female_narrator
    b_prev = ArticleBlock("b-0010-111111", "p", "body", "female_narrator", "Kết quả đánh giá trên các tập dữ liệu Table 3:", mid_sentence_continuation=False)
    b_tbl_mid = ArticleBlock("b-0011-222222", "table", "table", "female_narrator", "| A | B |\n|---|---|\n| 1 | 2 |", mid_sentence_continuation=True)
    kept, _ = _prepare_rich_plan([b_prev, b_tbl_mid], lang_mix="vi-en")
    assert kept[1].speaker == "female_narrator"
    assert pause_ms_between("body", "female_narrator", "table", "female_narrator") == 550
    assert pause_ms_between("body", "female_narrator", "table", "male_host") == 750


def test_fr015_dry_run_plan_telemetry() -> None:
    summary = run_dry_run_plan(REPO_ROOT, discover_markdown_articles(REPO_ROOT), rich_depth="balanced")
    assert summary["articles"] == 81
    assert summary["totalParts"] > 150
    assert summary["over9000Chars"] == 0
    assert summary["budgetWarnings"] == []
