"""Bale messenger platform connector using Balethon."""

from __future__ import annotations

import contextlib
import logging
from typing import TYPE_CHECKING

from balethon import Client

from src.schemas.content import ChannelInfo, Content, MediaItem, MediaType, Platform
from src.services.base import BasePlatformService

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable
    from pathlib import Path

    from src.schemas.config import BaleConfig, StorageConfig

logger = logging.getLogger(__name__)


class BaleConnector(BasePlatformService):
    """Balethon-based connector for Bale messenger channels.

    Uses the Bale Bot API for accessing channel content and
    downloading media files.
    """

    platform_name = "bale"

    def __init__(self, config: BaleConfig, storage: StorageConfig) -> None:
        super().__init__(
            concurrency=config.download_concurrency,
            rate_limit_delay=config.rate_limit_delay,
        )
        self._config = config
        self._storage = storage
        self._client: Client | None = None

    async def authenticate(self) -> bool:
        """Authenticate with Bale using bot token."""
        if not self._config.bot_token:
            self._logger.error("Bale bot token not configured in .env")
            return False

        try:
            self._client = Client(self._config.bot_token)
            # Connect the client to initialize the HTTP session
            await self._client.connect()
            me = await self._client.get_me()
            self._logger.info(
                "Authenticated as Bale bot: %s",
                getattr(me, "username", "unknown"),
            )
            return True
        except Exception:
            self._logger.exception("Bale authentication failed")
            return False

    async def disconnect(self) -> None:
        """Disconnect from Bale."""
        if self._client:
            with contextlib.suppress(Exception):
                await self._client.stop()
            self._client = None

    async def get_channel_info(self, channel_id: str) -> ChannelInfo:
        """Fetch Bale channel metadata."""
        assert self._client is not None

        try:
            chat = await self._client.get_chat(int(channel_id))
            return ChannelInfo(
                platform=Platform.BALE,
                channel_id=channel_id,
                title=getattr(chat, "title", channel_id),
                username=getattr(chat, "username", None),
                description=getattr(chat, "description", None),
                member_count=getattr(chat, "members_count", None),
                is_private=not getattr(chat, "username", None),
            )
        except (ValueError, TypeError):
            return ChannelInfo(
                platform=Platform.BALE,
                channel_id=channel_id,
                title=channel_id,
                is_private=True,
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
        """Iterate over media items in a Bale channel.

        Note: Bale Bot API may have limited history access compared
        to Telegram's MTProto. The available depth depends on the
        bot's permissions and the channel type.
        """
        assert self._client is not None

        count = 0
        effective_limit = limit if limit > 0 else 100  # Bale default batch

        try:
            chat_id = int(channel_id)
        except ValueError:
            self._logger.error("Bale requires numeric channel ID: %s", channel_id)
            return

        # Bale API iteration — fetch updates/messages
        # Note: Balethon's API differs from Telethon — adapt to available methods
        try:
            # Use get_chat_history or equivalent
            messages = await self._get_messages(chat_id, limit=effective_limit, offset_id=offset_id)

            for msg in messages:
                item = self._parse_message(msg, channel_id)
                if item is None:
                    continue

                if media_types and item.media_type.value not in media_types:
                    continue

                yield item
                count += 1

                if count % 5 == 0:
                    await self._rate_limited()

        except Exception:
            self._logger.exception("Error iterating Bale channel %s", channel_id)

    async def listen(
        self,
        channel_id: str,
        callback: Callable[[MediaItem], Awaitable[None]],
    ) -> None:
        """Listen for new media items in a Bale channel."""
        assert self._client is not None

        self._logger.info("Starting Bale listener for channel %s", channel_id)

        @self._client.on_update()
        async def message_handler(client: Client, update: object) -> None:
            # An update might contain a message, a channel_post, or an edited_message
            message = getattr(update, "message", None) or getattr(update, "channel_post", None)
            if not message:
                if hasattr(update, "chat"):
                    message = update
                else:
                    return

            chat = getattr(message, "chat", None)
            if not chat:
                return

            chat_id_val = str(getattr(chat, "id", ""))
            chat_username = str(getattr(chat, "username", ""))

            # Handle Telegram vs Bale channel ID format (-100 prefix)
            target_id = channel_id
            if target_id.startswith("-100"):
                target_id = target_id[4:]

            # Check if this message is from our target channel
            if (
                chat_id_val == channel_id
                or chat_id_val == target_id
                or chat_username == channel_id
                or chat_username == channel_id.lstrip("@")
            ):
                item = self._parse_message(message, channel_id)
                if item and item.media_type != MediaType.UNKNOWN:
                    # In Bale, media types are sometimes empty/missing, but parser checks them
                    await callback(item)

        # Start polling (blocks until stopped)
        self._logger.info("Bale listener is polling for new messages...")
        await self._client.start_polling()

    async def _get_messages(
        self, chat_id: int, limit: int = 100, offset_id: int = 0
    ) -> list[object]:
        """Fetch messages from a Bale channel.

        Adapts to the Balethon API for message retrieval.
        """
        assert self._client is not None
        messages: list[object] = []

        try:
            # Balethon may expose different methods depending on version
            # Try the most common patterns
            if hasattr(self._client, "get_chat_history"):
                async for msg in self._client.get_chat_history(  # type: ignore[attr-defined]
                    chat_id, limit=limit
                ):
                    messages.append(msg)
            elif hasattr(self._client, "get_messages"):
                result = await self._client.get_messages(chat_id, limit=limit)  # type: ignore[attr-defined]
                messages = result if isinstance(result, list) else [result]
            else:
                self._logger.warning(
                    "Balethon client does not support message retrieval. "
                    "Check library version and API support."
                )
        except Exception:
            self._logger.exception("Failed to fetch messages from Bale channel %d", chat_id)

        return messages

    async def download_media(self, item: MediaItem, dest: Path) -> Path:
        """Download a Bale media item."""
        assert self._client is not None

        dest.mkdir(parents=True, exist_ok=True)
        file_path = dest / item.safe_filename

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

            elif item.file_id and hasattr(self._client, "download"):
                file_bytes = await self._client.download(item.file_id)
                file_path.write_bytes(file_bytes)
                self._logger.info("Downloaded: %s (%s)", file_path.name, item.media_type.value)

                # Save caption as sidecar text file
                if item.caption:
                    caption_path = file_path.with_suffix(".txt")
                    caption_path.write_text(item.caption, encoding="utf-8")
                    self._logger.info("Saved caption to: %s", caption_path.name)
            else:
                msg = (
                    f"Cannot download: no file_id or download method for message {item.message_id}"
                )
                raise NotImplementedError(msg)
        except NotImplementedError:
            raise
        except Exception:
            self._logger.exception("Download failed for Bale message %d", item.message_id)
            raise

        return file_path

    async def post_content(self, channel_id: str, content: Content) -> bool:
        """Post content to a Bale channel (future use)."""
        self._logger.warning("Posting not yet implemented for Bale")
        return False

    def _parse_message(self, message: object, channel_id: str) -> MediaItem | None:
        """Parse a Bale message into a universal MediaItem."""
        msg_id = getattr(message, "message_id", 0) or getattr(message, "id", 0)
        date = getattr(message, "date", None)
        caption = getattr(message, "caption", None) or getattr(message, "text", None)

        # Check for various media types
        video = getattr(message, "video", None)
        if video:
            return MediaItem(
                platform=Platform.BALE,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.VIDEO,
                file_id=str(getattr(video, "file_id", None) or getattr(video, "id", "")),
                file_name=getattr(video, "file_name", None),
                file_size=getattr(video, "file_size", None),
                mime_type=getattr(video, "mime_type", None),
                caption=caption,
                date=date,
                duration=getattr(video, "duration", None),
                width=getattr(video, "width", None),
                height=getattr(video, "height", None),
            )

        photo = getattr(message, "photo", None)
        if photo:
            # Photo may be a list of sizes — take the largest
            largest = photo[-1] if isinstance(photo, list) and photo else photo
            return MediaItem(
                platform=Platform.BALE,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.PHOTO,
                file_id=str(getattr(largest, "file_id", None) or getattr(largest, "id", "")),
                file_size=getattr(largest, "file_size", None),
                mime_type="image/jpeg",
                caption=caption,
                date=date,
            )

        document = getattr(message, "document", None)
        if document:
            return MediaItem(
                platform=Platform.BALE,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.DOCUMENT,
                file_id=str(getattr(document, "file_id", None) or getattr(document, "id", "")),
                file_name=getattr(document, "file_name", None) or getattr(document, "name", None),
                file_size=getattr(document, "file_size", None),
                mime_type=getattr(document, "mime_type", None),
                caption=caption,
                date=date,
            )

        audio = getattr(message, "audio", None) or getattr(message, "voice", None)
        if audio:
            return MediaItem(
                platform=Platform.BALE,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.AUDIO if getattr(message, "audio", None) else MediaType.VOICE,
                file_id=str(getattr(audio, "file_id", None) or getattr(audio, "id", "")),
                file_name=getattr(audio, "file_name", None),
                file_size=getattr(audio, "file_size", None),
                mime_type=getattr(audio, "mime_type", None),
                caption=caption,
                date=date,
                duration=getattr(audio, "duration", None),
            )

        text_only = getattr(message, "text", None)
        if text_only:
            return MediaItem(
                platform=Platform.BALE,
                channel_id=channel_id,
                message_id=msg_id,
                media_type=MediaType.TEXT,
                file_id=str(msg_id),
                file_size=len(text_only),
                mime_type="text/plain",
                caption=text_only,
                date=date,
            )

        return None
