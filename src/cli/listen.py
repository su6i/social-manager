"""CLI commands for listening to live content from social platforms."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console

from src.schemas.content import DownloadTask, MediaType, Platform

console = Console()
listen_app = typer.Typer(
    name="listen",
    help="Listen for live content from social platforms.",
)

_MEDIA_HELP = "Media type: video, photo, audio, document, all"


@listen_app.command("telegram")
def listen_telegram(
    channel: str = typer.Option(
        ..., "--channel", "-c", help="Channel username or URL (e.g. @channel_name)"
    ),
    media_type: str = typer.Option("video", "--type", "-t", help=_MEDIA_HELP),
    config_path: str = typer.Option("config.yaml", "--config", help="Config path"),
) -> None:
    """Listen for media in a Telegram channel."""
    try:
        asyncio.run(
            _run_listen(
                platform=Platform.TELEGRAM,
                channel_id=channel,
                media_type_str=media_type,
                config_path=Path(config_path),
            )
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Listener stopped by user.[/]")


@listen_app.command("bale")
def listen_bale(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel ID (numeric)"),
    media_type: str = typer.Option("all", "--type", "-t", help=_MEDIA_HELP),
    config_path: str = typer.Option("config.yaml", "--config", help="Config path"),
) -> None:
    """Listen for media in a Bale channel."""
    try:
        asyncio.run(
            _run_listen(
                platform=Platform.BALE,
                channel_id=channel,
                media_type_str=media_type,
                config_path=Path(config_path),
            )
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Listener stopped by user.[/]")


async def _run_listen(
    platform: Platform,
    channel_id: str,
    media_type_str: str,
    config_path: Path,
) -> None:
    """Execute the listen pipeline."""
    from src.core.catalog import ContentCatalog
    from src.core.downloader import DownloadOrchestrator
    from src.core.plugin_registry import (
        create_connector,
        discover_builtin_platforms,
    )
    from src.schemas.config import load_config

    # Load configuration
    config = load_config(config_path)

    # Parse media type filter
    if media_type_str.lower() == "all":
        media_types = list(MediaType)
    else:
        try:
            media_types = [MediaType(media_type_str.lower())]
        except ValueError:
            console.print(f"[red]Unknown media type: {media_type_str}[/]")
            raise typer.Exit(1) from None

    # Build download task
    task = DownloadTask(
        platform=platform,
        channel_id=channel_id,
        media_types=media_types,
        limit=0,
        offset_id=0,
        since=None,
    )

    # Initialize
    console.print(f"\n[bold]🎧 Social Manager — {platform.value.title()} Listener[/]")
    console.print(f"   Channel: [cyan]{channel_id}[/]")
    console.print(f"   Type:    [cyan]{media_type_str}[/]\n")

    discover_builtin_platforms()
    connector = await create_connector(platform.value, config)

    catalog = ContentCatalog(config.storage.db_path)
    await catalog.open()

    orchestrator = DownloadOrchestrator(
        connector=connector,
        catalog=catalog,
        media_base=config.storage.media_path,
        concurrency=getattr(getattr(config, platform.value), "download_concurrency", 3),
        skip_existing=config.download.skip_existing,
        verify_hash=config.download.verify_hash,
    )

    try:
        await orchestrator.listen(task)
    finally:
        await catalog.close()
        await connector.disconnect()
