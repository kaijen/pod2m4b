from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Episode:
    url: str
    title: str


@dataclass
class BookConfig:
    title: str
    author: str
    episodes: list[Episode]
    output: str = "audiobook.m4b"
    cover: str | None = None
    narrator: str | None = None
    year: int | None = None
    comment: str | None = None

    @classmethod
    def from_yaml(cls, path: Path) -> "BookConfig":
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        raw_episodes = data.get("episodes", [])
        if not raw_episodes:
            raise ValueError("No episodes defined in config.")

        episodes = []
        for i, ep in enumerate(raw_episodes, start=1):
            if isinstance(ep, str):
                ep = {"url": ep, "title": f"Episode {i}"}
            episodes.append(
                Episode(
                    url=ep["url"],
                    title=ep.get("title", f"Episode {i}"),
                )
            )

        return cls(
            title=data["title"],
            author=data["author"],
            episodes=episodes,
            output=data.get("output", "audiobook.m4b"),
            cover=data.get("cover"),
            narrator=data.get("narrator"),
            year=data.get("year"),
            comment=data.get("comment"),
        )
