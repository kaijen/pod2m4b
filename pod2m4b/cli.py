from __future__ import annotations

from pathlib import Path

import click
import yaml

from .audio import build_m4b
from .config import BookConfig
from .downloader import download_episode, episode_path
from .rss import fetch as fetch_feed, parse_range


@click.group()
@click.version_option()
def cli() -> None:
    """Convert podcast episodes into an M4B audiobook."""


@cli.command()
@click.argument("feed_url")
@click.option(
    "--output", "-o",
    default=None,
    type=click.Path(path_type=Path),
    help="Write YAML config to this file (default: <podcast-title>.yaml).",
)
@click.option(
    "--episodes", "-e",
    default=None,
    metavar="RANGE",
    help=(
        "Episodes to include. Examples: '1-5', '-10', '3-', '1,3,5', '2-4,8'. "
        "Omit to include all episodes. Episode 1 = newest in feed."
    ),
)
@click.option(
    "--list", "list_only",
    is_flag=True,
    default=False,
    help="Only list available episodes; do not write a YAML file.",
)
def init(feed_url: str, output: Path | None, episodes: str | None, list_only: bool) -> None:
    """Inspect an RSS FEED_URL and create a YAML config for pod2m4b build.

    By default all episodes are included. Use --episodes to select a subset.
    Episode numbering follows feed order (1 = newest).
    """
    click.echo(f"Fetching feed: {feed_url}")
    feed = fetch_feed(feed_url)

    click.echo(f"  Podcast : {feed.title}")
    if feed.author:
        click.echo(f"  Author  : {feed.author}")
    click.echo(f"  Episodes: {len(feed.episodes)} found in feed")

    if not feed.episodes:
        raise click.ClickException("No audio episodes found in this feed.")

    # Determine which episodes to include
    if episodes:
        try:
            indices = parse_range(episodes, len(feed.episodes))
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        selected = [feed.episodes[i - 1] for i in indices]
    else:
        selected = feed.episodes

    # Always print episode list
    click.echo("")
    click.echo(f"{'#':>4}  {'Title'}")
    click.echo("-" * 60)
    for ep in selected:
        dur = f"  [{ep.duration}]" if ep.duration else ""
        click.echo(f"{ep.index:>4}  {ep.title}{dur}")

    if list_only:
        return

    # Build YAML structure (episodes in chronological order = reversed)
    ep_list = [{"title": ep.title, "url": ep.url} for ep in reversed(selected)]

    doc: dict = {
        "title": feed.title,
        "author": feed.author or "Unknown",
        "output": f"{feed.title}.m4b",
        "episodes": ep_list,
    }
    if feed.cover_url:
        doc["# cover"] = "cover.jpg  # download cover manually and uncomment this line"

    if output is None:
        safe_title = feed.title.replace("/", "_").replace("\\", "_")[:60]
        output = Path(f"{safe_title}.yaml")

    with open(output, "w", encoding="utf-8") as f:
        yaml.dump(doc, f, allow_unicode=True, sort_keys=False, default_flow_style=False)

    click.echo("")
    click.echo(f"Wrote {len(selected)} episode(s) to '{output}'")
    if feed.cover_url:
        click.echo(f"Cover art URL: {feed.cover_url}")


@cli.command()
@click.argument("config", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--download-dir", "-d",
    default="downloads",
    show_default=True,
    type=click.Path(path_type=Path),
    help="Directory for downloaded episode files.",
)
def download(config: Path, download_dir: Path) -> None:
    """Download all episodes defined in CONFIG."""
    cfg = BookConfig.from_yaml(config)
    click.echo(f"Downloading {len(cfg.episodes)} episode(s) to '{download_dir}' ...")
    for i, episode in enumerate(cfg.episodes, start=1):
        dest = episode_path(download_dir, i, episode.title, episode.url)
        click.echo(f"[{i}/{len(cfg.episodes)}] {episode.title}")
        download_episode(episode.url, dest, episode.title)
    click.echo("Done.")


@cli.command()
@click.argument("config", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output", "-o",
    default=None,
    type=click.Path(path_type=Path),
    help="Output .m4b file (overrides value in config).",
)
@click.option(
    "--download-dir", "-d",
    default="downloads",
    show_default=True,
    type=click.Path(path_type=Path),
    help="Directory for downloaded episode files.",
)
@click.option(
    "--skip-download",
    is_flag=True,
    default=False,
    help="Skip downloading; use already-present files in --download-dir.",
)
def build(
    config: Path,
    output: Path | None,
    download_dir: Path,
    skip_download: bool,
) -> None:
    """Download episodes from CONFIG and merge them into an M4B audiobook."""
    cfg = BookConfig.from_yaml(config)
    output_path = output or Path(cfg.output)

    # Resolve cover relative to config file
    cover: Path | None = None
    if cfg.cover:
        cover = (config.parent / cfg.cover).resolve()

    files: list[Path] = []
    for i, episode in enumerate(cfg.episodes, start=1):
        dest = episode_path(download_dir, i, episode.title, episode.url)
        if not skip_download:
            click.echo(f"[{i}/{len(cfg.episodes)}] Downloading: {episode.title}")
            download_episode(episode.url, dest, episode.title)
        else:
            if not dest.exists():
                raise click.ClickException(
                    f"File not found: {dest}  (run without --skip-download first)"
                )
        files.append(dest)

    click.echo(f"\nBuilding '{output_path}' ...")
    build_m4b(cfg, files, output_path, cover=cover)
    click.echo(f"Done -> {output_path}")
