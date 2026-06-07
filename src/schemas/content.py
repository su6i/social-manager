"""Universal content models for all platform connectors."""

from __future__ import annotations

import enum
from datetime import datetime
from pathlib import Path  # noqa: TC003 — Pydantic needs Path at runtime

from pydantic import BaseModel, Field


class MediaType(enum.StrEnum):
    """Supported media types across platforms."""

    VIDEO = "video"
    PHOTO = "photo"
    DOCUMENT = "document"
    AUDIO = "audio"
    VOICE = "voice"
    ANIMATION = "animation"
    TEXT = "text"
    UNKNOWN = "unknown"


class Platform(enum.StrEnum):
    """Registered social network platforms."""

    TELEGRAM = "telegram"
    BALE = "bale"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    RUBIKA = "rubika"


class ChannelInfo(BaseModel):
    """Metadata about a channel/group on any platform."""

    platform: Platform
    channel_id: str
    title: str
    username: str | None = None
    description: str | None = None
    member_count: int | None = None
    is_private: bool = False
    fetched_at: datetime = Field(default_factory=datetime.now)


class MediaItem(BaseModel):
    """Universal media descriptor — the atom of downloaded content."""

    platform: Platform
    channel_id: str
    message_id: int
    media_type: MediaType
    file_id: str | None = None
    file_name: str | None = None
    file_size: int | None = None
    mime_type: str | None = None
    caption: str | None = None
    date: datetime | None = None
    url: str | None = None
    thumbnail_url: str | None = None
    duration: float | None = None  # seconds, for video/audio
    width: int | None = None
    height: int | None = None

    @property
    def safe_filename(self) -> str:
        """Generate a safe filename for storage."""
        if self.file_name:
            return self.file_name
        ext = _mime_to_ext(self.mime_type, self.media_type)
        return f"{self.platform.value}_{self.channel_id}_{self.message_id}{ext}"


class DownloadTask(BaseModel):
    """A download job specification."""

    platform: Platform
    channel_id: str
    media_types: list[MediaType] = Field(default_factory=lambda: list(MediaType))
    limit: int = 0  # 0 = unlimited
    offset_id: int = 0  # Resume from this message ID
    since: datetime | None = None
    until: datetime | None = None
    message_ids: list[int] | None = None


class DownloadResult(BaseModel):
    """Result of a single download operation."""

    item: MediaItem
    local_path: Path | None = None
    file_hash: str | None = None
    success: bool = True
    error: str | None = None
    downloaded_at: datetime = Field(default_factory=datetime.now)


class CatalogEntry(BaseModel):
    """A row in the content catalog database."""

    id: int | None = None
    platform: Platform
    channel_id: str
    message_id: int
    media_type: MediaType
    file_name: str
    file_path: str
    file_size: int | None = None
    file_hash: str | None = None
    caption: str | None = None
    date: datetime | None = None
    downloaded_at: datetime = Field(default_factory=datetime.now)


class Content(BaseModel):
    """Content for posting to a platform (future use)."""

    text: str | None = None
    media_paths: list[Path] = Field(default_factory=list)
    reply_to: int | None = None
    schedule_at: datetime | None = None


def _mime_to_ext(mime_type: str | None, media_type: MediaType) -> str:
    """Map MIME type to file extension."""
    if mime_type:
        mapping = {
            "video/mp4": ".mp4",
            "video/quicktime": ".mov",
            "video/x-matroska": ".mkv",
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "audio/mpeg": ".mp3",
            "audio/ogg": ".ogg",
            "application/pdf": ".pdf",
            "application/zip": ".zip",
            "text/plain": ".txt",
        }
        if mime_type in mapping:
            return mapping[mime_type]

    # Fallback by media type
    fallback = {
        MediaType.VIDEO: ".mp4",
        MediaType.PHOTO: ".jpg",
        MediaType.AUDIO: ".mp3",
        MediaType.VOICE: ".ogg",
        MediaType.ANIMATION: ".gif",
        MediaType.DOCUMENT: ".bin",
        MediaType.TEXT: ".txt",
    }
    return fallback.get(media_type, ".bin")
