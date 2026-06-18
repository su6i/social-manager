"""LinkedIn platform connector — publisher only (carousel PDF + video)."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from pathlib import Path
from typing import TYPE_CHECKING

import requests

from src.schemas.config import LinkedInConfig, StorageConfig
from src.schemas.content import ChannelInfo, Content, MediaItem, Platform
from src.services.base import BasePlatformService

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable

logger = logging.getLogger(__name__)

_API_VERSION = "202604"
_CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB per video chunk


class LinkedInConnector(BasePlatformService):
    """Post PDF carousels and MP4 videos to a LinkedIn profile.

    Downloading / listening are not supported — LinkedIn is a publish-only
    platform in this project.
    """

    platform_name = "linkedin"

    def __init__(self, config: LinkedInConfig, storage: StorageConfig) -> None:
        super().__init__()
        self._config = config
        self._token_path = storage.resolved_base / "linkedin_token.json"
        self._token: str = ""
        self._owner_urn: str = ""

    # ── Protocol: auth ────────────────────────────────────────────────────

    async def authenticate(self) -> bool:
        if not self._token_path.exists():
            logger.warning(
                "LinkedIn token not found at %s — run: social-manager linkedin auth",
                self._token_path,
            )
            return False
        data = json.loads(self._token_path.read_text())
        self._token = data.get("access_token", "")
        self._owner_urn = f"urn:li:person:{data['sub']}"
        return bool(self._token)

    async def disconnect(self) -> None:
        self._token = ""
        self._owner_urn = ""

    # ── Protocol: unsupported download side ───────────────────────────────

    async def get_channel_info(self, channel_id: str) -> ChannelInfo:
        raise NotImplementedError("LinkedIn connector does not support channel info")

    async def iter_media(
        self,
        channel_id: str,
        *,
        limit: int = 0,
        offset_id: int = 0,
        media_types: list[str] | None = None,
    ) -> AsyncIterator[MediaItem]:
        raise NotImplementedError("LinkedIn connector does not support media iteration")
        yield  # type: ignore[misc]  # makes this an async generator

    async def listen(
        self,
        channel_id: str,
        callback: Callable[[MediaItem], Awaitable[None]],
    ) -> None:
        raise NotImplementedError("LinkedIn connector does not support listen")

    async def download_media(self, item: MediaItem, dest: Path) -> Path:
        raise NotImplementedError("LinkedIn connector does not support downloads")

    # ── Protocol: post ────────────────────────────────────────────────────

    async def post_content(self, channel_id: str, content: Content) -> bool:
        """Post text, PDF carousel, or MP4 video to LinkedIn.

        Args:
            channel_id: Ignored — LinkedIn posts always go to the authenticated profile.
            content: text = post body; media_paths[0] = .pdf carousel or .mp4 video (optional).
        """
        if not self._token:
            raise RuntimeError("Not authenticated — run: social-manager linkedin auth")

        text = content.text or ""

        if not content.media_paths:
            post_id = await asyncio.to_thread(self._create_text_post, text)
        else:
            media_path = content.media_paths[0]
            if media_path.suffix.lower() == ".mp4":
                post_id = await asyncio.to_thread(self._post_video, media_path, text)
            else:
                title = _extract_title(media_path.parent / "post.txt", media_path.parent.name)
                post_id = await asyncio.to_thread(self._post_document, media_path, text, title)

        logger.info("LinkedIn post published: %s", post_id)
        return bool(post_id)

    # ── Sync helpers (run in thread via asyncio.to_thread) ────────────────

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "LinkedIn-Version": _API_VERSION,
            "X-Restli-Protocol-Version": "2.0.0",
        }

    def _create_text_post(self, text: str) -> str:
        resp = requests.post(
            "https://api.linkedin.com/rest/posts",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={
                "author": self._owner_urn,
                "commentary": text,
                "visibility": "PUBLIC",
                "distribution": {
                    "feedDistribution": "MAIN_FEED",
                    "targetEntities": [],
                    "thirdPartyDistributionChannels": [],
                },
                "lifecycleState": "PUBLISHED",
                "isReshareDisabledByAuthor": False,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return resp.headers.get("x-restli-id", "unknown")

    def _post_document(self, pdf_path: Path, text: str, title: str) -> str:
        doc_urn = self._upload_document(pdf_path)
        time.sleep(2)
        return self._create_document_post(text, doc_urn, title)

    def _upload_document(self, pdf_path: Path) -> str:
        init = requests.post(
            "https://api.linkedin.com/rest/documents?action=initializeUpload",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={"initializeUploadRequest": {"owner": self._owner_urn}},
            timeout=15,
        )
        init.raise_for_status()
        data = init.json()["value"]
        requests.put(
            data["uploadUrl"],
            data=pdf_path.read_bytes(),
            headers={"Content-Type": "application/octet-stream"},
            timeout=60,
        ).raise_for_status()
        logger.info("Uploaded document %s (%d KB)", pdf_path.name, pdf_path.stat().st_size // 1024)
        return data["document"]

    def _create_document_post(self, text: str, doc_urn: str, title: str) -> str:
        resp = requests.post(
            "https://api.linkedin.com/rest/posts",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={
                "author": self._owner_urn,
                "commentary": text,
                "visibility": "PUBLIC",
                "distribution": {
                    "feedDistribution": "MAIN_FEED",
                    "targetEntities": [],
                    "thirdPartyDistributionChannels": [],
                },
                "content": {"media": {"title": title, "id": doc_urn}},
                "lifecycleState": "PUBLISHED",
                "isReshareDisabledByAuthor": False,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return resp.headers.get("x-restli-id", "unknown")

    def _post_video(self, video_path: Path, text: str) -> str:
        video_urn = self._upload_video(video_path)
        time.sleep(3)
        return self._create_video_post(text, video_urn)

    def _upload_video(self, video_path: Path) -> str:
        file_size = video_path.stat().st_size
        init = requests.post(
            "https://api.linkedin.com/rest/videos?action=initializeUpload",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={"initializeUploadRequest": {
                "owner": self._owner_urn,
                "fileSizeBytes": file_size,
                "uploadCaptions": False,
                "uploadThumbnail": False,
            }},
            timeout=15,
        )
        init.raise_for_status()
        val = init.json()["value"]
        video_urn: str = val["video"]
        upload_token: str = val["uploadToken"]
        instructions: list[dict[str, object]] = val["uploadInstructions"]

        etags: list[str] = []
        with open(video_path, "rb") as f:
            for i, instr in enumerate(instructions):
                first = int(instr["firstByte"])  # type: ignore[arg-type]
                last = int(instr["lastByte"])  # type: ignore[arg-type]
                chunk = f.read(last - first + 1)
                logger.debug("Uploading chunk %d/%d (%d KB)", i + 1, len(instructions), len(chunk) // 1024)
                put = requests.put(
                    str(instr["uploadUrl"]),
                    data=chunk,
                    headers={"Content-Type": "application/octet-stream"},
                    timeout=120,
                )
                put.raise_for_status()
                etags.append(put.headers.get("ETag", "").strip('"'))

        logger.info("Uploaded video %s (%d MB)", video_path.name, file_size // 1024 // 1024)

        requests.post(
            "https://api.linkedin.com/rest/videos?action=finalizeUpload",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={"finalizeUploadRequest": {
                "video": video_urn,
                "uploadToken": upload_token,
                "uploadedPartIds": etags,
            }},
            timeout=15,
        ).raise_for_status()
        return video_urn

    def _create_video_post(self, text: str, video_urn: str) -> str:
        resp = requests.post(
            "https://api.linkedin.com/rest/posts",
            headers={**self._headers(), "Content-Type": "application/json"},
            json={
                "author": self._owner_urn,
                "commentary": text,
                "visibility": "PUBLIC",
                "distribution": {
                    "feedDistribution": "MAIN_FEED",
                    "targetEntities": [],
                    "thirdPartyDistributionChannels": [],
                },
                "content": {"media": {"id": video_urn}},
                "lifecycleState": "PUBLISHED",
                "isReshareDisabledByAuthor": False,
            },
            timeout=15,
        )
        resp.raise_for_status()
        return resp.headers.get("x-restli-id", "unknown")


def _extract_title(post_txt: Path, fallback: str) -> str:
    """Parse 'TITRE DU DOCUMENT : ...' from post.txt, falling back to folder name."""
    if not post_txt.exists():
        return fallback
    raw = post_txt.read_text(encoding="utf-8")
    m = re.search(r"TITRE DU DOCUMENT\s*:\s*(.+)", raw)
    return m.group(1).strip() if m else fallback


def parse_post_folder(folder: Path) -> tuple[str, str, Path | None]:
    """Return (title, post_text, media_path_or_None) from a post folder.

    Reads post.txt, extracts the title header and body (after ---).
    Prefers carousel.pdf; callers can override with a video path.
    """
    post_txt = folder / "post.txt"
    if not post_txt.exists():
        raise FileNotFoundError(f"Missing post.txt in {folder}")

    raw = post_txt.read_text(encoding="utf-8")
    title = _extract_title(post_txt, folder.name)
    parts = re.split(r"^-{5,}.*$", raw, flags=re.MULTILINE)
    post_text = parts[-1].strip()

    pdf_path = folder / "carousel.pdf"
    return title, post_text, pdf_path if pdf_path.exists() else None
