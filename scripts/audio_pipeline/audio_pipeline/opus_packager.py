"""Ogg Opus encoding, binary OggS granule seek-index builder, and Manifest v2.1 writer."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import struct
import subprocess
from pathlib import Path
from typing import Any

from .models import ArticleManifestEntry, SeekPoint, TimestampCue


def encode_wav_to_opus(wav_path: Path, opus_path: Path, bitrate_kbps: int = 24) -> None:
    """Encode 48kHz WAV to VBR Ogg Opus cleanly via ffmpeg libopus."""
    opus_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(wav_path),
            "-c:a", "libopus",
            "-b:a", f"{bitrate_kbps}k",
            "-vbr", "on",
            "-application", "audio",
            str(opus_path),
        ],
        check=True,
    )


def parse_ogg_opus_seek_index(opus_path: Path, bucket_seconds: float = 12.0) -> dict[str, Any]:
    """Parse Ogg Opus page framing directly to produce exact HTTP Range byte offsets."""
    data = opus_path.read_bytes()
    total_bytes = len(data)
    pos = 0
    pre_skip = 312
    init_byte_end = 0
    audio_pages: list[tuple[int, int, int, int]] = []  # (offset, size, granule, time_ms)
    page_idx = 0

    while pos + 27 <= total_bytes:
        if data[pos : pos + 4] != b"OggS":
            raise ValueError(f"Invalid OggS framing at byte {pos} in {opus_path}")
        granule_pos = struct.unpack_from("<q", data, pos + 6)[0]
        num_segments = data[pos + 26]
        seg_table_start = pos + 27
        seg_table_end = seg_table_start + num_segments
        payload_len = sum(data[seg_table_start:seg_table_end])
        page_end = seg_table_end + payload_len
        payload = data[seg_table_end:page_end]

        if payload.startswith(b"OpusHead") and len(payload) >= 12:
            pre_skip = struct.unpack_from("<H", payload, 10)[0]
            init_byte_end = max(init_byte_end, page_end)
        elif payload.startswith(b"OpusTags"):
            init_byte_end = max(init_byte_end, page_end)
        else:
            samples = max(0, granule_pos - pre_skip)
            time_ms = int(round(samples * 1000.0 / 48_000.0))
            audio_pages.append((pos, page_end - pos, granule_pos, time_ms))

        page_idx += 1
        pos = page_end

    # Group audio pages into seek buckets (~bucket_seconds each) aligned strictly to Ogg page edges
    points: list[SeekPoint] = []
    if audio_pages:
        bucket_start_offset = audio_pages[0][0]
        bucket_start_ms = 0
        last_end = bucket_start_offset
        last_granule = audio_pages[0][2]
        bucket_target_ms = int(bucket_seconds * 1000)

        for p_offset, p_len, p_granule, p_time_ms in audio_pages:
            if (p_time_ms - bucket_start_ms) >= bucket_target_ms and last_end > bucket_start_offset:
                points.append(
                    SeekPoint(
                        time_ms=bucket_start_ms,
                        byte_offset=bucket_start_offset,
                        byte_length=last_end - bucket_start_offset,
                        granule_pos=last_granule,
                    )
                )
                bucket_start_offset = p_offset
                bucket_start_ms = p_time_ms
            last_end = p_offset + p_len
            last_granule = p_granule

        if last_end > bucket_start_offset:
            points.append(
                SeekPoint(
                    time_ms=bucket_start_ms,
                    byte_offset=bucket_start_offset,
                    byte_length=last_end - bucket_start_offset,
                    granule_pos=last_granule,
                )
            )

    total_dur_ms = audio_pages[-1][3] if audio_pages else 0
    return {
        "schemaVersion": "2.1",
        "codec": "opus",
        "sampleRateHz": 48_000,
        "preSkipSamples": pre_skip,
        "initByteEnd": init_byte_end,
        "totalBytes": total_bytes,
        "totalDurationMs": total_dur_ms,
        "chunkSeconds": bucket_seconds,
        "points": [pt.to_dict() for pt in points],
    }


def write_timestamps_json(out_path: Path, part_index: int, duration_ms: int, cues: list[TimestampCue]) -> None:
    """Write Schema v2.1 timestamps JSON including intro_dialogue (`blockId: null`)."""
    payload = {
        "schemaVersion": "2.1",
        "partIndex": part_index,
        "durationMs": duration_ms,
        "cues": [c.to_dict() for c in cues],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    """Compute prefixed sha256 digest of a packaged audio asset."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return "sha256:" + h.hexdigest()[:24]


def update_audio_manifest(
    manifest_path: Path,
    base_url: str,
    bitrate_kbps: int,
    entry: ArticleManifestEntry,
) -> None:
    """Atomically insert or update an article entry in audio-manifest.json Schema v2.1."""
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    if manifest_path.exists():
        manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {
            "schemaVersion": "2.1",
            "generatedAt": "",
            "baseUrl": base_url,
            "defaults": {
                "codec": "opus",
                "sampleRateHz": 48_000,
                "bitrateKbps": bitrate_kbps,
                "loudnessLufs": -16.0,
            },
            "articles": {},
        }

    manifest["schemaVersion"] = "2.1"
    manifest["generatedAt"] = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    manifest["baseUrl"] = base_url
    manifest.setdefault("articles", {})[entry.slug] = entry.to_dict()

    tmp_path = manifest_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(manifest_path)
