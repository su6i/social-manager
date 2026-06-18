"""CLI commands for downloading content from social platforms."""

from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console

from src.schemas.content import DownloadTask, MediaType, Platform

console = Console()
download_app = typer.Typer(
    name="download",
    help="Download content from social platforms.",
)

_MEDIA_HELP = "Media type: video, photo, audio, document, all"


@download_app.command("telegram")
def download_telegram(
    channel: str = typer.Option(
        ..., "--channel", "-c", help="Channel username or URL (e.g. @channel_name)"
    ),
    media_type: str = typer.Option("all", "--type", "-t", help=_MEDIA_HELP),
    limit: int = typer.Option(0, "--limit", "-l", help="Max items (0 = unlimited)"),
    offset: int = typer.Option(0, "--offset", help="Resume from message ID"),
    since: str = typer.Option(None, "--since", help="Since date (YYYY-MM-DD)"),
    config_path: str = typer.Option("config.yaml", "--config", help="Config path"),
) -> None:
    """Download media from a Telegram channel."""
    message_ids = None

    # Check if channel is a URL
    if channel.startswith("http://") or channel.startswith("https://"):
        import re

        # Match t.me/c/123/456 or t.me/username/456
        match = re.search(r"t\.me/(?:c/)?([^/]+)/(\d+)", channel)
        if match:
            channel = match.group(1)
            # If it was a /c/ private link, the channel ID needs -100 prefix
            if "t.me/c/" in channel or channel.isdigit():
                channel = f"-100{channel}"
            message_ids = [int(match.group(2))]

    asyncio.run(
        _run_download(
            platform=Platform.TELEGRAM,
            channel_id=channel,
            media_type_str=media_type,
            limit=limit,
            offset_id=offset,
            since_str=since,
            config_path=Path(config_path),
            message_ids=message_ids,
        )
    )


@download_app.command("bale")
def download_bale(
    channel: str = typer.Option(..., "--channel", "-c", help="Channel ID (numeric)"),
    media_type: str = typer.Option("all", "--type", "-t", help=_MEDIA_HELP),
    limit: int = typer.Option(0, "--limit", "-l", help="Max items (0 = unlimited)"),
    offset: int = typer.Option(0, "--offset", help="Resume from message ID"),
    since: str = typer.Option(None, "--since", help="Since date (YYYY-MM-DD)"),
    config_path: str = typer.Option("config.yaml", "--config", help="Config path"),
) -> None:
    """Download media from a Bale channel."""
    asyncio.run(
        _run_download(
            platform=Platform.BALE,
            channel_id=channel,
            media_type_str=media_type,
            limit=limit,
            offset_id=offset,
            since_str=since,
            config_path=Path(config_path),
        )
    )


async def _run_download(
    platform: Platform,
    channel_id: str,
    media_type_str: str,
    limit: int = 0,
    offset_id: int = 0,
    since_str: str | None = None,
    config_path: Path = Path("config.yaml"),
    message_ids: list[int] | None = None,
) -> None:
    """Execute the download pipeline."""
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

    # Parse since date
    since = None
    if since_str:
        try:
            since = datetime.strptime(since_str, "%Y-%m-%d")  # noqa: DTZ007
        except ValueError:
            console.print("[red]Invalid date format. Use YYYY-MM-DD[/]")
            raise typer.Exit(1) from None

    # Build download task
    task = DownloadTask(
        platform=platform,
        channel_id=channel_id,
        media_types=media_types,
        limit=limit,
        offset_id=offset_id,
        since=since,
        message_ids=message_ids,
    )

    # Initialize
    console.print(f"\n[bold]📥 Social Manager — {platform.value.title()} Download[/]")
    console.print(f"   Channel: [cyan]{channel_id}[/]")
    console.print(f"   Type:    [cyan]{media_type_str}[/]")
    console.print(f"   Limit:   [cyan]{limit or 'unlimited'}[/]\n")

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
        results = await orchestrator.execute(task)
        success = sum(1 for r in results if r.success)
        console.print(f"\n[bold green]Done![/] {success}/{len(results)} items downloaded.\n")
    finally:
        await catalog.close()
        await connector.disconnect()
