"""Platform-agnostic download orchestrator."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from rich.console import Console
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TransferSpeedColumn,
)

from src.core.catalog import ContentCatalog, compute_file_hash
from src.schemas.content import CatalogEntry, DownloadResult, DownloadTask, MediaItem, MediaType

if TYPE_CHECKING:
    from pathlib import Path

    from src.services.base import PlatformConnector

logger = logging.getLogger(__name__)
console = Console()


class DownloadOrchestrator:
    """Coordinates media downloads across any PlatformConnector.

    Handles concurrency, progress tracking, deduplication, and
    catalog persistence. The connector is injected — this class
    knows nothing about Telegram, Bale, or any specific platform.
    """

    def __init__(
        self,
        connector: PlatformConnector,
        catalog: ContentCatalog,
        media_base: Path,
        concurrency: int = 3,
        skip_existing: bool = True,
        verify_hash: bool = True,
    ) -> None:
        self._connector = connector
        self._catalog = catalog
        self._media_base = media_base
        self._semaphore = asyncio.Semaphore(concurrency)
        self._skip_existing = skip_existing
        self._verify_hash = verify_hash
        self._results: list[DownloadResult] = []

    async def execute(self, task: DownloadTask) -> list[DownloadResult]:
        """Execute a download task.

        Iterates over media from the connector, downloads each item,
        and records it in the catalog.

        Args:
            task: Download job specification.

        Returns:
            List of download results.
        """
        self._results = []
        dest_dir = self._media_base / task.platform.value / task.channel_id
        dest_dir.mkdir(parents=True, exist_ok=True)

        # Determine media type filter
        type_filter: list[str] | None = None
        if task.media_types and set(task.media_types) != set(MediaType):
            type_filter = [mt.value for mt in task.media_types]

        count = 0
        skipped = 0
        errors = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            dl_task = progress.add_task(
                f"[{task.platform.value}] {task.channel_id}",
                total=task.limit if task.limit > 0 else None,
            )

            async for item in self._connector.iter_media(
                channel_id=task.channel_id,
                limit=task.limit,
                offset_id=task.offset_id,
                media_types=type_filter,
                message_ids=task.message_ids,
            ):
                # Check date filters
                if task.since and item.date and item.date < task.since:
                    continue
                if task.until and item.date and item.date > task.until:
                    continue

                # Skip existing
                if self._skip_existing:
                    entry = await self._catalog.get_entry(
                        item.platform, item.channel_id, item.message_id
                    )

                    if entry and entry.file_path:
                        from pathlib import Path

                        cached_path = Path(entry.file_path)
                        # Ensure it exists and size matches before skipping!
                        if cached_path.exists() and entry.file_size:
                            if cached_path.stat().st_size == entry.file_size:
                                # Upgrade existing OGG to MP3
                                if str(cached_path).lower().endswith(".ogg"):
                                    logger.info("Upgrading existing OGG to MP3: %s", cached_path.name)
                                    mp3_path, new_size = await self._convert_ogg_to_mp3(cached_path)
                                    if mp3_path:
                                        entry.file_path = str(mp3_path)
                                        entry.file_name = mp3_path.name
                                        entry.file_size = new_size
                                        await self._catalog.add(entry)  # Upsert
                                
                                skipped += 1
                                progress.advance(dl_task)
                                continue
                        elif entry.media_type == MediaType.TEXT:
                            # Text messages are appended, so we skip if they are in DB
                            skipped += 1
                            progress.advance(dl_task)
                            continue

                # Download with concurrency control
                result = await self._download_item(item, dest_dir)
                self._results.append(result)

                if result.success:
                    count += 1
                    
                    # Convert OGG to MP3
                    if result.local_path and str(result.local_path).lower().endswith(".ogg"):
                        mp3_path, new_size = await self._convert_ogg_to_mp3(result.local_path)
                        if mp3_path:
                            logger.info("Converted downloaded OGG to MP3: %s", mp3_path.name)
                            result.local_path = mp3_path
                            item.file_size = new_size
                            item.file_name = mp3_path.name
                        else:
                            logger.error("Failed to convert %s to MP3", result.local_path.name)

                    # Record in catalog
                    entry = CatalogEntry(
                        platform=item.platform,
                        channel_id=item.channel_id,
                        message_id=item.message_id,
                        media_type=item.media_type,
                        file_name=item.file_name or item.safe_filename,
                        file_path=str(result.local_path) if result.local_path else "",
                        file_size=item.file_size,
                        file_hash=result.file_hash,
                        caption=item.caption,
                        date=item.date,
                    )
                    await self._catalog.add(entry)
                else:
                    errors += 1
                    logger.error(
                        "Failed: %s/%s msg=%d: %s",
                        item.platform.value,
                        item.channel_id,
                        item.message_id,
                        result.error,
                    )

                progress.advance(dl_task)

        console.print(
            f"\n[bold green]✅ Downloaded: {count}[/] | "
            f"[yellow]⏭️  Skipped: {skipped}[/] | "
            f"[red]❌ Errors: {errors}[/]"
        )

        return self._results

    async def listen(self, task: DownloadTask) -> None:
        """Listen for new media items and download them as they arrive."""
        dest_dir = self._media_base / task.platform.value / task.channel_id
        dest_dir.mkdir(parents=True, exist_ok=True)

        # Determine media type filter
        type_filter: list[str] | None = None
        if task.media_types and set(task.media_types) != set(MediaType):
            type_filter = [mt.value for mt in task.media_types]

        console.print(
            f"[bold green]🎧 Listening for new media in {task.channel_id}... "
            "(Press Ctrl+C to stop)[/]"
        )

        async def _callback(item: MediaItem) -> None:
            if type_filter and item.media_type.value not in type_filter:
                return

            # Skip existing
            if self._skip_existing:
                exists = await self._catalog.exists(item.platform, item.channel_id, item.message_id)
                if exists:
                    return

            console.print(
                f"[yellow]⏳ New item detected:[/] {item.media_type.value} "
                f"(msg_id: {item.message_id})"
            )
            result = await self._download_item(item, dest_dir)

            if result.success:
                entry = CatalogEntry(
                    platform=item.platform,
                    channel_id=item.channel_id,
                    message_id=item.message_id,
                    media_type=item.media_type,
                    file_name=item.safe_filename,
                    file_path=str(result.local_path) if result.local_path else "",
                    file_size=item.file_size,
                    file_hash=result.file_hash,
                    caption=item.caption,
                    date=item.date,
                )
                await self._catalog.add(entry)
                console.print(f"[bold green]✅ Downloaded:[/] {item.safe_filename}")
            else:
                logger.error("Failed to download listener item: %s", result.error)
                console.print(f"[bold red]❌ Download failed:[/] {result.error}")

        # The listener will block the execution loop
        await self._connector.listen(task.channel_id, _callback)

    async def _download_item(self, item: MediaItem, dest_dir: Path) -> DownloadResult:
        """Download a single item with semaphore-controlled concurrency."""
        async with self._semaphore:
            try:
                file_path = await self._connector.download_media(item, dest_dir)  # type: ignore[arg-type]

                file_hash = None
                if self._verify_hash and file_path.exists():
                    file_hash = compute_file_hash(file_path)

                return DownloadResult(
                    item=item,  # type: ignore[arg-type]
                    local_path=file_path,
                    file_hash=file_hash,
                    success=True,
                )
            except Exception as e:
                logger.exception("Download error for message %s", getattr(item, "message_id", "?"))
                return DownloadResult(
                    item=item,  # type: ignore[arg-type]
                    success=False,
                    error=str(e),
                )

    async def _convert_ogg_to_mp3(self, ogg_path: Path) -> tuple[Path | None, int]:
        """Convert an OGG file to MP3 using ffmpeg, delete the original, and return the new path and size."""
        mp3_path = ogg_path.with_suffix(".mp3")
        import asyncio
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", str(ogg_path), "-acodec", "libmp3lame", "-q:a", "2", str(mp3_path),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        await process.wait()
        if process.returncode == 0 and mp3_path.exists():
            ogg_path.unlink(missing_ok=True)
            return mp3_path, mp3_path.stat().st_size
        return None, 0
