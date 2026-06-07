"""Platform connector protocol and base service."""

from __future__ import annotations

import asyncio
import logging
from abc import abstractmethod
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable
    from pathlib import Path

    from src.schemas.content import ChannelInfo, Content, MediaItem


logger = logging.getLogger(__name__)


@runtime_checkable
class PlatformConnector(Protocol):
    """Contract that every social network connector must implement.

    This is the single interface between the core layer and platform-specific
    code. Adding a new platform means implementing this protocol — nothing else
    in core/ changes.
    """

    platform_name: str

    async def authenticate(self) -> bool:
        """Authenticate with the platform. Returns True on success."""
        ...

    async def disconnect(self) -> None:
        """Gracefully disconnect from the platform."""
        ...

    async def get_channel_info(self, channel_id: str) -> ChannelInfo:
        """Fetch metadata for a channel/group."""
        ...

    async def iter_media(
        self,
        channel_id: str,
        *,
        limit: int = 0,
        offset_id: int = 0,
        media_types: list[str] | None = None,
    ) -> AsyncIterator[MediaItem]:
        """Iterate over media items in a channel.

        Args:
            channel_id: Channel username or ID.
            limit: Max items to return (0 = unlimited).
            offset_id: Start after this message ID (for resume).
            media_types: Filter by media type names.

        Yields:
            MediaItem instances.
        """
        ...

    async def listen(
        self,
        channel_id: str,
        callback: Callable[[MediaItem], Awaitable[None]],
    ) -> None:
        """Listen for new media items in a channel and trigger callback.

        Args:
            channel_id: Channel username or ID.
            callback: Async function to call with each new MediaItem.
        """
        ...

    async def download_media(self, item: MediaItem, dest: Path) -> Path:
        """Download a single media item to the given destination.

        Args:
            item: The media item descriptor.
            dest: Target directory for the downloaded file.

        Returns:
            Path to the downloaded file.
        """
        ...

    async def post_content(self, channel_id: str, content: Content) -> bool:
        """Post content to a channel (future use).

        Returns:
            True on success.
        """
        ...


class BasePlatformService:
    """Abstract base providing common utilities for platform connectors.

    Platform-specific connectors should inherit from this and implement
    the PlatformConnector protocol methods.
    """

    platform_name: str = "base"

    def __init__(self, concurrency: int = 3, rate_limit_delay: float = 1.0) -> None:
        self._semaphore = asyncio.Semaphore(concurrency)
        self._rate_limit_delay = rate_limit_delay
        self._logger = logging.getLogger(f"social_manager.{self.platform_name}")

    async def _rate_limited(self) -> None:
        """Apply rate limiting between API calls."""
        await asyncio.sleep(self._rate_limit_delay)

    @abstractmethod
    async def authenticate(self) -> bool:
        """Platform-specific authentication."""
        raise NotImplementedError

    @abstractmethod
    async def disconnect(self) -> None:
        """Platform-specific disconnection."""
        raise NotImplementedError
