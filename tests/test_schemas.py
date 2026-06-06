"""Tests for Pydantic schemas and data models."""

from __future__ import annotations

from datetime import datetime

from src.schemas.content import (
    CatalogEntry,
    ChannelInfo,
    DownloadResult,
    DownloadTask,
    MediaItem,
    MediaType,
    Platform,
)


class TestMediaType:
    """Test MediaType enum."""

    def test_all_types_exist(self) -> None:
        assert MediaType.VIDEO.value == "video"
        assert MediaType.PHOTO.value == "photo"
        assert MediaType.DOCUMENT.value == "document"
        assert MediaType.AUDIO.value == "audio"

    def test_from_string(self) -> None:
        assert MediaType("video") == MediaType.VIDEO
        assert MediaType("photo") == MediaType.PHOTO


class TestPlatform:
    """Test Platform enum."""

    def test_all_platforms(self) -> None:
        assert Platform.TELEGRAM.value == "telegram"
        assert Platform.BALE.value == "bale"
        assert Platform.YOUTUBE.value == "youtube"


class TestMediaItem:
    """Test MediaItem model."""

    def test_minimal_creation(self) -> None:
        item = MediaItem(
            platform=Platform.TELEGRAM,
            channel_id="test_channel",
            message_id=123,
            media_type=MediaType.VIDEO,
        )
        assert item.platform == Platform.TELEGRAM
        assert item.message_id == 123

    def test_safe_filename_with_name(self) -> None:
        item = MediaItem(
            platform=Platform.TELEGRAM,
            channel_id="test",
            message_id=1,
            media_type=MediaType.VIDEO,
            file_name="my_video.mp4",
        )
        assert item.safe_filename == "my_video.mp4"

    def test_safe_filename_generated(self) -> None:
        item = MediaItem(
            platform=Platform.TELEGRAM,
            channel_id="ch1",
            message_id=42,
            media_type=MediaType.VIDEO,
            mime_type="video/mp4",
        )
        assert item.safe_filename == "telegram_ch1_42.mp4"

    def test_safe_filename_fallback(self) -> None:
        item = MediaItem(
            platform=Platform.BALE,
            channel_id="ch2",
            message_id=99,
            media_type=MediaType.DOCUMENT,
        )
        assert item.safe_filename == "bale_ch2_99.bin"


class TestChannelInfo:
    """Test ChannelInfo model."""

    def test_creation(self) -> None:
        info = ChannelInfo(
            platform=Platform.TELEGRAM,
            channel_id="@test",
            title="Test Channel",
            username="test",
        )
        assert info.title == "Test Channel"
        assert info.is_private is False

    def test_private_channel(self) -> None:
        info = ChannelInfo(
            platform=Platform.BALE,
            channel_id="12345",
            title="Private",
            is_private=True,
        )
        assert info.is_private is True


class TestDownloadTask:
    """Test DownloadTask model."""

    def test_defaults(self) -> None:
        task = DownloadTask(
            platform=Platform.TELEGRAM,
            channel_id="@test",
        )
        assert task.limit == 0  # unlimited
        assert task.offset_id == 0
        assert len(task.media_types) > 0  # all types by default

    def test_with_filters(self) -> None:
        task = DownloadTask(
            platform=Platform.TELEGRAM,
            channel_id="@test",
            media_types=[MediaType.VIDEO],
            limit=10,
        )
        assert task.limit == 10
        assert task.media_types == [MediaType.VIDEO]


class TestDownloadResult:
    """Test DownloadResult model."""

    def test_success(self) -> None:
        item = MediaItem(
            platform=Platform.TELEGRAM,
            channel_id="ch",
            message_id=1,
            media_type=MediaType.VIDEO,
        )
        result = DownloadResult(item=item, success=True)
        assert result.success is True
        assert result.error is None

    def test_failure(self) -> None:
        item = MediaItem(
            platform=Platform.TELEGRAM,
            channel_id="ch",
            message_id=1,
            media_type=MediaType.VIDEO,
        )
        result = DownloadResult(item=item, success=False, error="Connection timeout")
        assert result.success is False
        assert result.error == "Connection timeout"


class TestCatalogEntry:
    """Test CatalogEntry model."""

    def test_creation(self) -> None:
        entry = CatalogEntry(
            platform=Platform.TELEGRAM,
            channel_id="@test",
            message_id=100,
            media_type=MediaType.VIDEO,
            file_name="video.mp4",
            file_path="/path/to/video.mp4",
            file_size=1024000,
            file_hash="abc123",
        )
        assert entry.file_name == "video.mp4"
        assert entry.file_size == 1024000
        assert isinstance(entry.downloaded_at, datetime)
