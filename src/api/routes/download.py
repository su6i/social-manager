"""REST endpoints for triggering and monitoring downloads."""

from __future__ import annotations

from fastapi import APIRouter

from src.core.plugin_registry import list_platforms

router = APIRouter(tags=["download"])


@router.get("/platforms")
async def get_platforms() -> dict[str, list[str]]:
    """List available platform connectors."""
    return {"platforms": list_platforms()}


@router.get("/status")
async def get_status() -> dict[str, str]:
    """Get overall system status."""
    return {
        "status": "operational",
        "platforms": str(len(list_platforms())),
    }


# Future endpoints:
# POST /download — trigger a download task
# GET  /download/{task_id} — check download progress
# GET  /catalog — query the content catalog
