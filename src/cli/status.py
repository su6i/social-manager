"""CLI commands for checking download status and catalog queries."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

console = Console()
status_app = typer.Typer(name="status", help="Check download status and catalog.")


@status_app.callback(invoke_without_command=True)
def status_overview(
    platform: str = typer.Option(None, "--platform", "-p", help="Filter by platform"),
    config_path: str = typer.Option("config.yaml", "--config", help="Path to config.yaml"),
) -> None:
    """Show download statistics overview."""
    asyncio.run(_show_status(platform, Path(config_path)))


@status_app.command("list")
def status_list(
    platform: str = typer.Option(None, "--platform", "-p", help="Filter by platform"),
    channel: str = typer.Option(None, "--channel", "-c", help="Filter by channel"),
    limit: int = typer.Option(20, "--limit", "-l", help="Max entries to show"),
    config_path: str = typer.Option("config.yaml", "--config", help="Path to config.yaml"),
) -> None:
    """List recently downloaded items."""
    asyncio.run(_list_entries(platform, channel, limit, Path(config_path)))


async def _show_status(platform: str | None, config_path: Path) -> None:
    """Show catalog statistics."""
    from src.core.catalog import ContentCatalog
    from src.schemas.config import load_config

    config = load_config(config_path)
    catalog = ContentCatalog(config.storage.db_path)
    await catalog.open()

    try:
        stats = await catalog.get_stats(platform)

        console.print("\n[bold]📊 Social Manager — Download Statistics[/]\n")

        total = stats.pop("total", 0)
        total_size = stats.pop("total_size_bytes", 0)

        table = Table(title="Overview")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Items", str(total))
        table.add_row("Total Size", _format_size(total_size))

        if platform:
            table.add_row("Platform", platform)

        console.print(table)

        if stats:
            type_table = Table(title="By Media Type")
            type_table.add_column("Type", style="cyan")
            type_table.add_column("Count", style="green")
            for media_type, count in sorted(stats.items()):
                type_table.add_row(media_type, str(count))
            console.print(type_table)

        console.print()
    finally:
        await catalog.close()


async def _list_entries(
    platform: str | None, channel: str | None, limit: int, config_path: Path
) -> None:
    """List catalog entries."""
    from src.core.catalog import ContentCatalog
    from src.schemas.config import load_config

    config = load_config(config_path)
    catalog = ContentCatalog(config.storage.db_path)
    await catalog.open()

    try:
        entries = await catalog.list_entries(platform=platform, channel_id=channel, limit=limit)

        if not entries:
            console.print("[yellow]No entries found.[/]")
            return

        table = Table(title=f"Recent Downloads (showing {len(entries)})")
        table.add_column("Platform", style="cyan", width=10)
        table.add_column("Channel", style="blue", width=20)
        table.add_column("Type", style="magenta", width=10)
        table.add_column("File", style="white", width=30)
        table.add_column("Size", style="green", width=10)
        table.add_column("Date", style="dim", width=12)

        for entry in entries:
            table.add_row(
                entry.platform.value,
                entry.channel_id[:20],
                entry.media_type.value,
                entry.file_name[:30] if entry.file_name else "—",
                _format_size(entry.file_size) if entry.file_size else "—",
                entry.date.strftime("%Y-%m-%d") if entry.date else "—",
            )

        console.print(table)
        console.print()
    finally:
        await catalog.close()


def _format_size(size_bytes: int) -> str:
    """Format byte size to human-readable string."""
    if size_bytes == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.1f} {units[i]}"
