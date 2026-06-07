"""SQLite-backed content catalog for tracking downloaded media."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from typing import TYPE_CHECKING

import aiosqlite

from src.schemas.content import CatalogEntry, MediaType, Platform

if TYPE_CHECKING:
    from pathlib import Path

logger = logging.getLogger(__name__)

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS catalog (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    platform      TEXT    NOT NULL,
    channel_id    TEXT    NOT NULL,
    message_id    INTEGER NOT NULL,
    media_type    TEXT    NOT NULL,
    file_name     TEXT    NOT NULL,
    file_path     TEXT    NOT NULL,
    file_size     INTEGER,
    file_hash     TEXT,
    caption       TEXT,
    date          TEXT,
    downloaded_at TEXT    NOT NULL,
    UNIQUE(platform, channel_id, message_id)
);

CREATE INDEX IF NOT EXISTS idx_platform_channel
    ON catalog(platform, channel_id);

CREATE INDEX IF NOT EXISTS idx_file_hash
    ON catalog(file_hash);
"""


class ContentCatalog:
    """Async SQLite catalog for tracking downloaded content.

    Prevents duplicate downloads and enables search/filter queries.
    """

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db: aiosqlite.Connection | None = None

    async def open(self) -> None:
        """Open database connection and ensure schema exists."""
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(str(self._db_path))
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(_CREATE_TABLE)
        await self._db.commit()
        logger.info("Catalog opened: %s", self._db_path)

    async def close(self) -> None:
        """Close database connection."""
        if self._db:
            await self._db.close()
            self._db = None

    async def exists(self, platform: Platform, channel_id: str, message_id: int) -> bool:
        """Check if a media item is already in the catalog."""
        assert self._db is not None
        cursor = await self._db.execute(
            "SELECT 1 FROM catalog WHERE platform=? AND channel_id=? AND message_id=?",
            (platform.value, channel_id, message_id),
        )
        row = await cursor.fetchone()
        return row is not None

    async def get_entry(
        self, platform: Platform, channel_id: str, message_id: int
    ) -> CatalogEntry | None:
        """Get a specific catalog entry if it exists."""
        assert self._db is not None
        cursor = await self._db.execute(
            "SELECT * FROM catalog WHERE platform=? AND channel_id=? AND message_id=?",
            (platform.value, channel_id, message_id),
        )
        row = await cursor.fetchone()
        if not row:
            return None

        return CatalogEntry(
            id=row["id"],
            platform=Platform(row["platform"]),
            channel_id=row["channel_id"],
            message_id=row["message_id"],
            media_type=MediaType(row["media_type"]),
            file_name=row["file_name"],
            file_path=row["file_path"],
            file_size=row["file_size"],
            file_hash=row["file_hash"],
            caption=row["caption"],
            date=datetime.fromisoformat(row["date"]) if row["date"] else None,
            downloaded_at=datetime.fromisoformat(row["downloaded_at"]),
        )

    async def add(self, entry: CatalogEntry) -> int:
        """Add a catalog entry. Returns the row ID."""
        assert self._db is not None
        cursor = await self._db.execute(
            """INSERT OR REPLACE INTO catalog
            (platform, channel_id, message_id, media_type, file_name, file_path,
             file_size, file_hash, caption, date, downloaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entry.platform.value,
                entry.channel_id,
                entry.message_id,
                entry.media_type.value,
                entry.file_name,
                entry.file_path,
                entry.file_size,
                entry.file_hash,
                entry.caption,
                entry.date.isoformat() if entry.date else None,
                entry.downloaded_at.isoformat(),
            ),
        )
        await self._db.commit()
        return cursor.lastrowid or 0

    async def get_stats(self, platform: str | None = None) -> dict[str, int]:
        """Get download statistics, optionally filtered by platform."""
        assert self._db is not None
        conditions = []
        params: list[str] = []
        if platform:
            conditions.append("platform = ?")
            params.append(platform)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        sql = (
            "SELECT COUNT(*) as total, "  # noqa: S608
            "COALESCE(SUM(file_size), 0) as total_size "
            f"FROM catalog {where}"
        )
        cursor = await self._db.execute(sql, params)
        row = await cursor.fetchone()
        assert row is not None

        # Count by media type
        cursor2 = await self._db.execute(
            f"SELECT media_type, COUNT(*) as cnt FROM catalog {where} GROUP BY media_type",  # noqa: S608
            params,
        )
        type_counts = {r["media_type"]: r["cnt"] async for r in cursor2}

        return {
            "total": row["total"],
            "total_size_bytes": row["total_size"],
            **type_counts,
        }

    async def list_entries(
        self,
        platform: str | None = None,
        channel_id: str | None = None,
        limit: int = 50,
    ) -> list[CatalogEntry]:
        """List catalog entries with optional filters."""
        assert self._db is not None
        conditions = []
        params: list[str | int] = []

        if platform:
            conditions.append("platform = ?")
            params.append(platform)
        if channel_id:
            conditions.append("channel_id = ?")
            params.append(channel_id)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        cursor = await self._db.execute(
            f"SELECT * FROM catalog {where} ORDER BY downloaded_at DESC LIMIT ?",  # noqa: S608
            params,
        )

        entries: list[CatalogEntry] = []
        async for row in cursor:
            entries.append(
                CatalogEntry(
                    id=row["id"],
                    platform=Platform(row["platform"]),
                    channel_id=row["channel_id"],
                    message_id=row["message_id"],
                    media_type=MediaType(row["media_type"]),
                    file_name=row["file_name"],
                    file_path=row["file_path"],
                    file_size=row["file_size"],
                    file_hash=row["file_hash"],
                    caption=row["caption"],
                    date=datetime.fromisoformat(row["date"]) if row["date"] else None,
                    downloaded_at=datetime.fromisoformat(row["downloaded_at"]),
                )
            )
        return entries


def compute_file_hash(file_path: Path, algorithm: str = "sha256") -> str:
    """Compute hash of a file for deduplication."""
    h = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()
