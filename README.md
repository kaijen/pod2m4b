# pod2m4b

Convert podcast episodes into a single M4B audiobook with chapters.

## Requirements

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) (must be available in `$PATH`)

## Installation

```bash
pip install pod2m4b
```

Or from source:

```bash
pip install .
```

## Usage

### 1. Create a config file

```yaml
# audiobook.yaml
title: "My Podcast Audiobook"
author: "Podcast Author"
narrator: "Jane Doe"        # optional
year: 2024                  # optional
cover: "cover.jpg"          # optional
output: "audiobook.m4b"

episodes:
  - title: "Episode 1: Introduction"
    url: "https://example.com/podcast/ep1.mp3"
  - title: "Episode 2: Deep Dive"
    url: "https://example.com/podcast/ep2.mp3"
```

### 2. Build the audiobook

```bash
# Download episodes and build the M4B in one step:
pod2m4b build audiobook.yaml

# Custom output path and download directory:
pod2m4b build audiobook.yaml --output ~/Audiobooks/my_book.m4b --download-dir /tmp/episodes

# Only download episodes (no merge):
pod2m4b download audiobook.yaml

# Build from already-downloaded files:
pod2m4b build audiobook.yaml --skip-download
```

## How it works

1. Each episode URL is downloaded as an individual audio file.
2. All files are re-encoded to AAC and concatenated with `ffmpeg`.
3. Chapter markers, title, author and cover art are embedded into the M4B container.
