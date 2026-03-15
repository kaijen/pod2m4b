from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

from .config import BookConfig


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\n{result.stderr}"
        )


def get_duration(path: Path) -> float:
    """Return duration of an audio file in seconds using ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def _build_metadata(cfg: BookConfig, files: list[Path]) -> str:
    """Build ffmpeg chapter metadata file content."""
    lines = [
        ";FFMETADATA1",
        f"title={cfg.title}",
        f"artist={cfg.author}",
        f"album={cfg.title}",
        f"genre=Audiobook",
    ]
    if cfg.narrator:
        lines.append(f"comment=Narrator: {cfg.narrator}")
    elif cfg.comment:
        lines.append(f"comment={cfg.comment}")
    if cfg.year:
        lines.append(f"date={cfg.year}")
    lines.append("")

    cursor_ms = 0
    for episode, path in zip(cfg.episodes, files):
        duration_ms = int(get_duration(path) * 1000)
        lines += [
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={cursor_ms}",
            f"END={cursor_ms + duration_ms}",
            f"title={episode.title}",
            "",
        ]
        cursor_ms += duration_ms

    return "\n".join(lines)


def _write_concat_list(files: list[Path], dest: Path) -> None:
    with open(dest, "w", encoding="utf-8") as f:
        for p in files:
            escaped = str(p).replace("'", r"'\''")
            f.write(f"file '{escaped}'\n")


def build_m4b(
    cfg: BookConfig,
    files: list[Path],
    output: Path,
    cover: Path | None = None,
) -> None:
    """Merge *files* into a single M4B audiobook at *output*."""
    if len(files) != len(cfg.episodes):
        raise ValueError("Number of files and episodes must match.")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        concat_list = tmp / "concat.txt"
        metadata_file = tmp / "metadata.txt"
        merged_audio = tmp / "merged.aac"

        # 1. Write concat list and metadata
        _write_concat_list(files, concat_list)
        metadata_file.write_text(
            _build_metadata(cfg, files), encoding="utf-8"
        )

        # 2. Concatenate + re-encode to AAC
        _run([
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-vn",
            "-c:a", "aac", "-b:a", "64k",
            str(merged_audio),
        ])

        # 3. Mux with chapter metadata (and optional cover)
        output.parent.mkdir(parents=True, exist_ok=True)
        if cover and cover.exists():
            _run([
                "ffmpeg", "-y",
                "-i", str(merged_audio),
                "-i", str(metadata_file),
                "-i", str(cover),
                "-map", "0:a", "-map_metadata", "1",
                "-map", "2", "-disposition:v", "attached_pic",
                "-c:a", "copy", "-c:v", "copy",
                "-movflags", "+faststart",
                str(output),
            ])
        else:
            _run([
                "ffmpeg", "-y",
                "-i", str(merged_audio),
                "-i", str(metadata_file),
                "-map_metadata", "1",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(output),
            ])
