from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

import requests
from tqdm import tqdm


def _safe_filename(name: str) -> str:
    return re.sub(r'[^\w\-. ]', '_', name).strip()


def episode_path(download_dir: Path, index: int, title: str, url: str) -> Path:
    """Return the local path for a downloaded episode."""
    suffix = Path(urlparse(url).path).suffix or ".mp3"
    filename = f"{index:03d}_{_safe_filename(title)}{suffix}"
    return download_dir / filename


def download_episode(url: str, dest: Path, title: str) -> None:
    """Download a single episode to *dest*, skipping if already present."""
    if dest.exists():
        tqdm.write(f"  [skip] {dest.name} already downloaded")
        return

    dest.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, stream=True, timeout=60)
    response.raise_for_status()

    total = int(response.headers.get("content-length", 0))
    with (
        open(dest, "wb") as f,
        tqdm(
            total=total or None,
            unit="B",
            unit_scale=True,
            desc=f"  {dest.name}",
            leave=False,
        ) as bar,
    ):
        for chunk in response.iter_content(chunk_size=65536):
            f.write(chunk)
            bar.update(len(chunk))
