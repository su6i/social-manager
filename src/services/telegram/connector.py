"""Telegram platform connector using Telethon (MTProto)."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.tl.types import (
    Document,
    DocumentAttributeAudio,
    DocumentAttributeFilename,
    DocumentAttributeVideo,
    MessageMediaDocument,
    MessageMediaPhoto,
)

from src.schemas.content import ChannelInfo, Content, MediaItem, MediaType, Platform
from src.services.base import BasePlatformService

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable
    from pathlib import Path

    from src.schemas.config import StorageConfig, TelegramConfig

logger = logging.getLogger(__name__)


class TelegramConnector(BasePlatformService):
    """Telethon-based connector for Telegram channels.

    Uses MTProto API for direct access to channel content,
    including large file downloads and full message history.
    """

    platform_name = "telegram"

    def __init__(self, config: TelegramConfig, storage: StorageConfig) -> None:
        super().__init__(
            concurrency=config.download_concurrency,
            rate_limit_delay=config.rate_limit_delay,
        )
        self._config = config
        self._storage = storage
        self._chunk_size = config.chunk_size
        self._client: TelegramClient | None = None

    async def authenticate(self) -> bool:
        """Connect and authenticate with Telegram via MTProto."""
        if not self._config.api_id or not self._config.api_hash:
            self._logger.error("Telegram API credentials not configured in .env")
            return False

        session_path = self._storage.sessions_path / "telegram"
        session_path.parent.mkdir(parents=True, exist_ok=True)

        self._client = TelegramClient(
            str(session_path),
            self._config.api_id,
            self._config.api_hash,
        )

        await self._client.start(phone=self._config.phone or None)  # type: ignore[arg-type]

        if await self._client.is_user_authorized():
            me = await self._client.get_me()
            self._logger.info("Authenticated as: %s", getattr(me, "username", "unknown"))
            return True

        self._logger.error("Telegram authentication failed")
        return False

    async def disconnect(self) -> None:
        """Disconnect from Telegram."""
        if self._client:
            await self._client.disconnect()
            self._client = None

    async def get_channel_info(self, channel_id: str) -> ChannelInfo:
        """Fetch channel metadata."""
        assert self._client is not None
        peer = int(channel_id) if channel_id.lstrip("-").isdigit() else channel_id
        entity = await self._client.get_entity(peer)

        return ChannelInfo(
            platform=Platform.TELEGRAM,
            channel_id=channel_id,
            title=getattr(entity, "title", channel_id),
            username=getattr(entity, "username", None),
            description=getattr(entity, "about", None),
            member_count=getattr(entity, "participants_count", None),
            is_private=not getattr(entity, "username", None),
        )

    async def iter_media(
        self,
        channel_id: str,
        *,
        limit: int = 0,
        offset_id: int = 0,
        media_types: list[str] | None = None,
        message_ids: list[int] | None = None,
    ) -> AsyncIterator[MediaItem]:
        """Iterate over media items in a Telegram channel."""
        assert self._client is not None

        effective_limit = limit if limit > 0 else None
        count = 0

        # Handle private channel numeric IDs
        peer = int(channel_id) if channel_id.lstrip("-").isdigit() else channel_id

        if message_ids:
            messages = await self._client.get_messages(peer, ids=message_ids)
            # get_messages can return a single Message or a list depending on input
            if not isinstance(messages, list):
                messages = [messages]

            for message in messages:
                if message is None:
                    continue
                item = self._parse_media(message, channel_id)
                if item is None or (media_types and item.media_type.value not in media_types):
                    continue
                yield item

            return

        async for message in self._client.iter_messages(
            peer,
            limit=effective_limit,
            offset_id=offset_id,
        ):
            item = self._parse_media(message, channel_id)
            if item is None:
                continue

            # Apply type filter
            if media_types and item.media_type.value not in media_types:
                continue

            yield item
            count += 1

            # Rate limiting
            if count % 10 == 0:
                await self._rate_limited()

    async def listen(
        self,
        channel_id: str,
        callback: Callable[[MediaItem], Awaitable[None]],
    ) -> None:
        """Listen for new media items in a Telegram channel."""
        from telethon import events

        assert self._client is not None
        self._logger.info("Starting Telegram listener for channel %s", channel_id)

        peer = int(channel_id) if channel_id.lstrip("-").isdigit() else channel_id

        @self._client.on(events.NewMessage(chats=peer))
        async def message_handler(event: events.NewMessage.Event) -> None:
            if not event.message or not event.message.media:
                return

            item = self._parse_media(event.message, channel_id)
            if item:
                await callback(item)

        # Start polling
        self._logger.info("Telegram listener is polling for new messages...")
        await self._client.run_until_disconnected()

    async def download_media(self, item: MediaItem, dest: Path) -> Path:
        """Download a Telegram media item."""
        assert self._client is not None

        dest.mkdir(parents=True, exist_ok=True)
        file_path = dest / item.safe_filename

        # Skip if already exists
        if file_path.exists() and item.file_size and file_path.stat().st_size == item.file_size:
            self._logger.debug("Already exists: %s", file_path.name)
            return file_path

        try:
            if item.media_type == MediaType.TEXT and item.caption:
                from datetime import datetime

                date_str = (item.date or datetime.now()).strftime("%Y-%m-%d")
                time_str = (item.date or datetime.now()).strftime("%H:%M:%S")
                file_path = dest / f"chats_{date_str}.txt"

                content = (
                    f"\n[{time_str}] Message ID: {item.message_id}\n{item.caption}\n{'-' * 40}\n"
                )
                with open(file_path, "a", encoding="utf-8") as f:
                    f.write(content)

                self._logger.info("Appended text to: %s", file_path.name)
                return file_path
            else:
                # Get the message to download from
                peer = (
                    int(item.channel_id)
                    if item.channel_id.lstrip("-").isdigit()
                    else item.channel_id
                )
                message = await self._client.get_messages(peer, ids=item.message_id)
                if message and message.media:
                    await self._client.download_media(
                        message,
                        file=str(file_path),
                    )
                    self._logger.info("Downloaded: %s (%s)", file_path.name, item.media_type.value)

                    # Save caption as sidecar text file
                    if item.caption:
                        caption_path = file_path.with_suffix(".txt")
                        caption_path.write_text(item.caption, encoding="utf-8")
                        self._logger.info("Saved caption to: %s", caption_path.name)
                else:
                    msg = f"Message {item.message_id} has no media"
                    raise FileNotFoundError(msg)
        except FloodWaitError as e:
            self._logger.warning("FloodWait: sleeping %d seconds", e.seconds)
            await asyncio.sleep(e.seconds)
            return await self.download_media(item, dest)

        return file_path

    async def post_content(self, channel_id: str, content: Content) -> bool:
        """Post content to a Telegram channel (future use)."""
        assert self._client is not None
        # TODO: Implement posting
        self._logger.warning("Posting not yet implemented for Telegram")
        return False

    def _parse_media(self, message: object, channel_id: str) -> MediaItem | None:
        """Parse a Telethon message into a universal MediaItem."""
        media = getattr(message, "media", None)
        msg_id = getattr(message, "id", 0)
        date = getattr(message, "date", None)
        caption = getattr(message, "text", None) or getattr(message, "message", None)

        if not media and caption:
            # Text message
            return MediaItem(
                platform=Platform.TELEGRAM,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.TEXT,
                file_id=str(msg_id),
                file_size=len(caption),
                mime_type="text/plain",
                caption=caption,
                date=date,
            )

        if isinstance(media, MessageMediaPhoto):
            photo = getattr(media, "photo", None)
            return MediaItem(
                platform=Platform.TELEGRAM,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.PHOTO,
                file_id=str(getattr(photo, "id", "")),
                file_size=None,
                mime_type="image/jpeg",
                caption=caption,
                date=date,
            )

        if isinstance(media, MessageMediaDocument):
            doc: Document | None = getattr(media, "document", None)
            if doc is None:
                return None

            media_type = MediaType.DOCUMENT
            file_name = None
            duration = None
            width = None
            height = None

            for attr in getattr(doc, "attributes", []):
                if isinstance(attr, DocumentAttributeVideo):
                    media_type = MediaType.VIDEO
                    duration = getattr(attr, "duration", None)
                    width = getattr(attr, "w", None)
                    height = getattr(attr, "h", None)
                elif isinstance(attr, DocumentAttributeAudio):
                    media_type = MediaType.AUDIO
                    duration = getattr(attr, "duration", None)
                elif isinstance(attr, DocumentAttributeFilename):
                    file_name = getattr(attr, "file_name", None)

            return MediaItem(
                platform=Platform.TELEGRAM,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=media_type,
                file_id=str(getattr(doc, "id", "")),
                file_name=file_name,
                file_size=getattr(doc, "size", None),
                mime_type=getattr(doc, "mime_type", None),
                caption=caption,
                date=date,
                duration=duration,
                width=width,
                height=height,
            )
        if media is not None:
            self._logger.warning(
                "Unrecognized media type in message %d: %s", msg_id, type(media).__name__
            )
        return None
