"""Tests for the SQLite content catalog."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from src.core.catalog import ContentCatalog, compute_file_hash
from src.schemas.content import CatalogEntry, MediaType, Platform

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
async def catalog(tmp_path: Path) -> ContentCatalog:
    """Create a temporary catalog for testing."""
    db = ContentCatalog(tmp_path / "test_catalog.db")
    await db.open()
    yield db  # type: ignore[misc]
    await db.close()


@pytest.fixture
def sample_entry() -> CatalogEntry:
    """Create a sample catalog entry."""
    return CatalogEntry(
        platform=Platform.TELEGRAM,
        channel_id="@test_channel",
        message_id=42,
        media_type=MediaType.VIDEO,
        file_name="test_video.mp4",
        file_path="/tmp/test_video.mp4",
        file_size=1024000,
        file_hash="sha256_test_hash",
        caption="Test video caption",
    )


class TestContentCatalog:
    """Test catalog CRUD operations."""

    async def test_open_creates_db(self, tmp_path: Path) -> None:
        db = ContentCatalog(tmp_path / "new.db")
        await db.open()
        assert (tmp_path / "new.db").exists()
        await db.close()

    async def test_add_entry(self, catalog: ContentCatalog, sample_entry: CatalogEntry) -> None:
        row_id = await catalog.add(sample_entry)
        assert row_id > 0

    async def test_exists_positive(
        self, catalog: ContentCatalog, sample_entry: CatalogEntry
    ) -> None:
        await catalog.add(sample_entry)
        exists = await catalog.exists(Platform.TELEGRAM, "@test_channel", 42)
        assert exists is True

    async def test_exists_negative(self, catalog: ContentCatalog) -> None:
        exists = await catalog.exists(Platform.TELEGRAM, "@nonexistent", 999)
        assert exists is False

    async def test_duplicate_upsert(
        self, catalog: ContentCatalog, sample_entry: CatalogEntry
    ) -> None:
        await catalog.add(sample_entry)
        # Adding again should not raise (INSERT OR REPLACE)
        row_id = await catalog.add(sample_entry)
        assert row_id > 0

    async def test_get_stats(self, catalog: ContentCatalog, sample_entry: CatalogEntry) -> None:
        await catalog.add(sample_entry)

        # Add a photo entry
        photo_entry = CatalogEntry(
            platform=Platform.TELEGRAM,
            channel_id="@test_channel",
            message_id=43,
            media_type=MediaType.PHOTO,
            file_name="photo.jpg",
            file_path="/tmp/photo.jpg",
            file_size=50000,
        )
        await catalog.add(photo_entry)

        stats = await catalog.get_stats()
        assert stats["total"] == 2
        assert stats.get("video") == 1
        assert stats.get("photo") == 1

    async def test_get_stats_by_platform(
        self, catalog: ContentCatalog, sample_entry: CatalogEntry
    ) -> None:
        await catalog.add(sample_entry)
        stats = await catalog.get_stats(platform="telegram")
        assert stats["total"] == 1

        stats_bale = await catalog.get_stats(platform="bale")
        assert stats_bale["total"] == 0

    async def test_list_entries(self, catalog: ContentCatalog, sample_entry: CatalogEntry) -> None:
        await catalog.add(sample_entry)
        entries = await catalog.list_entries()
        assert len(entries) == 1
        assert entries[0].message_id == 42

    async def test_list_entries_filtered(
        self, catalog: ContentCatalog, sample_entry: CatalogEntry
    ) -> None:
        await catalog.add(sample_entry)
        entries = await catalog.list_entries(platform="bale")
        assert len(entries) == 0

        entries = await catalog.list_entries(platform="telegram")
        assert len(entries) == 1


class TestFileHash:
    """Test file hashing utility."""

    def test_compute_hash(self, tmp_path: Path) -> None:
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world")
        h = compute_file_hash(test_file)
        assert isinstance(h, str)
        assert len(h) == 64  # SHA-256 hex digest

    def test_same_content_same_hash(self, tmp_path: Path) -> None:
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_text("identical content")
        f2.write_text("identical content")
        assert compute_file_hash(f1) == compute_file_hash(f2)

    def test_different_content_different_hash(self, tmp_path: Path) -> None:
        f1 = tmp_path / "a.txt"
        f2 = tmp_path / "b.txt"
        f1.write_text("content A")
        f2.write_text("content B")
        assert compute_file_hash(f1) != compute_file_hash(f2)
