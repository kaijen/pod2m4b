# pod2m4b — Claude Code Guide

## Project overview

CLI tool that converts podcast episodes into a single M4B audiobook with chapter markers.
Written in Python, installable via `pip install .`.

**System dependency:** `ffmpeg` (and `ffprobe`) must be available in `$PATH`.

## Architecture

```
pod2m4b/
├── cli.py          # Click entry points — thin layer, delegates to modules below
├── config.py       # BookConfig / Episode dataclasses, YAML parsing
├── downloader.py   # HTTP download with tqdm progress bar
├── rss.py          # RSS feed fetching (stdlib xml), episode selection/range parsing
└── audio.py        # ffmpeg/ffprobe subprocess wrappers, M4B assembly
```

### Data flow

```
pod2m4b init  →  rss.py → fetch feed → parse_range → write YAML
pod2m4b build →  config.py → downloader.py → audio.py → .m4b
pod2m4b download → config.py → downloader.py
```

## CLI commands

| Command | Description |
|---|---|
| `pod2m4b init <rss_url>` | Fetch RSS feed, list episodes, write YAML config |
| `pod2m4b build <config.yaml>` | Download episodes + build M4B |
| `pod2m4b download <config.yaml>` | Download episodes only |

### Key options

- `init --episodes RANGE` — select a subset, e.g. `1-5`, `3-`, `-10`, `1,3,5-8`
  - Index 1 = **newest** episode in the feed (feed order)
  - YAML is written with episodes **reversed** (oldest first = chronological playback order)
- `init --list` — preview only, no file written
- `build --skip-download` — skip HTTP fetch, use existing files in `--download-dir`

## YAML config format

```yaml
title: "Podcast Title"
author: "Author Name"
narrator: "Jane Doe"      # optional → embedded as comment field
year: 2024                # optional
cover: "cover.jpg"        # optional, path relative to YAML file
output: "audiobook.m4b"

episodes:
  - title: "Episode 1"
    url: "https://..."
  # short form also accepted:
  - "https://..."
```

## M4B build process (audio.py)

Three ffmpeg steps inside a `tempfile.TemporaryDirectory`:

1. `concat.txt` — ffmpeg concat demuxer list of downloaded files
2. Re-encode all input to AAC 64k → `merged.aac`
3. Mux `merged.aac` + `;FFMETADATA1` file (chapters + tags) → final `.m4b`
   - If a cover image is present, it is attached as `attached_pic`

Chapter timestamps are computed by summing `ffprobe`-reported durations (millisecond precision, `TIMEBASE=1/1000`).

## RSS parsing (rss.py)

Uses stdlib `xml.etree.ElementTree` — no external RSS library.
Handles iTunes namespace (`http://www.itunes.com/dtds/podcast-1.0.dtd`) for author, image, and duration.
Falls back to `media:content` for feeds that don't use `<enclosure>`.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

No test suite yet. Manual testing requires a real RSS URL and `ffmpeg` installed.

## Adding new features — where to look

| Task | File |
|---|---|
| New YAML field | `config.py` → `BookConfig`, then use it in `audio.py` or `cli.py` |
| Change audio encoding | `audio.py` → `build_m4b`, the AAC re-encode step |
| Support new feed formats | `rss.py` → `fetch`, `_enclosure_url` |
| New CLI flag | `cli.py` — add `@click.option`, pass through to the relevant module |
