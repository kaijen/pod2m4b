from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Iterator

import requests

_ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"


@dataclass
class RssEpisode:
    index: int          # 1-based, feed order (newest first)
    title: str
    url: str
    duration: str | None
    description: str | None


@dataclass
class RssFeed:
    title: str
    author: str | None
    cover_url: str | None
    episodes: list[RssEpisode]


def _itunes(tag: str) -> str:
    return f"{{{_ITUNES}}}{tag}"


def _text(element: ET.Element, tag: str, ns: str | None = None) -> str | None:
    key = f"{{{ns}}}{tag}" if ns else tag
    child = element.find(key)
    return child.text.strip() if child is not None and child.text else None


def _enclosure_url(item: ET.Element) -> str | None:
    enc = item.find("enclosure")
    if enc is not None:
        return enc.get("url")
    # some feeds use media:content
    for child in item:
        if child.tag.endswith("}content") or child.tag == "media:content":
            url = child.get("url")
            if url:
                return url
    return None


def fetch(url: str) -> RssFeed:
    """Fetch and parse a podcast RSS feed."""
    resp = requests.get(url, timeout=30, headers={"User-Agent": "pod2m4b/0.1"})
    resp.raise_for_status()

    root = ET.fromstring(resp.content)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("No <channel> element found — not a valid RSS feed.")

    # Channel metadata
    title = _text(channel, "title") or "Unknown Podcast"
    author = (
        _text(channel, "author", _ITUNES)
        or _text(channel, "managingEditor")
        or _text(channel, "author")
    )

    # Cover image: prefer <itunes:image href="...">
    cover_url: str | None = None
    itunes_img = channel.find(_itunes("image"))
    if itunes_img is not None:
        cover_url = itunes_img.get("href")
    if not cover_url:
        img_el = channel.find("image")
        if img_el is not None:
            cover_url = _text(img_el, "url")

    episodes: list[RssEpisode] = []
    for i, item in enumerate(channel.findall("item"), start=1):
        ep_url = _enclosure_url(item)
        if not ep_url:
            continue  # not an audio episode
        ep_title = _text(item, "title") or f"Episode {i}"
        duration = _text(item, "duration", _ITUNES)
        description = _text(item, "summary", _ITUNES) or _text(item, "description")
        episodes.append(
            RssEpisode(
                index=i,
                title=ep_title,
                url=ep_url,
                duration=duration,
                description=description,
            )
        )

    return RssFeed(title=title, author=author, cover_url=cover_url, episodes=episodes)


# ---------------------------------------------------------------------------
# Episode selection
# ---------------------------------------------------------------------------

def parse_range(spec: str, total: int) -> list[int]:
    """
    Parse an episode range spec into a sorted list of 1-based indices.

    Supported formats:
      "1-5"     → [1, 2, 3, 4, 5]
      "3-"      → [3, 4, ..., total]
      "-5"      → [1, 2, 3, 4, 5]
      "1,3,7"   → [1, 3, 7]
      "2-4,8"   → [2, 3, 4, 8]
    """
    indices: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            left, _, right = part.partition("-")
            start = int(left) if left.strip() else 1
            end = int(right) if right.strip() else total
            if start < 1 or end > total or start > end:
                raise ValueError(
                    f"Range '{part}' is out of bounds (feed has {total} episodes)."
                )
            indices.update(range(start, end + 1))
        else:
            n = int(part)
            if n < 1 or n > total:
                raise ValueError(
                    f"Episode {n} is out of bounds (feed has {total} episodes)."
                )
            indices.add(n)
    return sorted(indices)
