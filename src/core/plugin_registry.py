"""Plugin discovery and registration for platform connectors."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.schemas.config import AppConfig
    from src.services.base import PlatformConnector

logger = logging.getLogger(__name__)

# Global registry of platform connectors
_registry: dict[str, type[PlatformConnector]] = {}


def register_platform(name: str, connector_cls: type[PlatformConnector]) -> None:
    """Register a platform connector class."""
    if name in _registry:
        logger.warning("Platform '%s' already registered — overwriting", name)
    _registry[name] = connector_cls
    logger.info("Registered platform connector: %s", name)


def get_platform(name: str) -> type[PlatformConnector] | None:
    """Retrieve a registered platform connector class by name."""
    return _registry.get(name)


def list_platforms() -> list[str]:
    """List all registered platform names."""
    return list(_registry.keys())


def discover_builtin_platforms() -> None:
    """Auto-discover and register built-in platform connectors.

    This is called at startup. Each platform module registers itself
    when imported.
    """
    from src.services.bale.connector import BaleConnector
    from src.services.linkedin.connector import LinkedInConnector
    from src.services.telegram.connector import TelegramConnector

    register_platform("telegram", TelegramConnector)  # type: ignore[arg-type]
    register_platform("bale", BaleConnector)  # type: ignore[arg-type]
    register_platform("linkedin", LinkedInConnector)  # type: ignore[arg-type]
    logger.info("Discovered %d built-in platforms", len(_registry))


async def create_connector(name: str, config: AppConfig) -> PlatformConnector:
    """Factory: instantiate and authenticate a platform connector.

    Args:
        name: Platform name (e.g. 'telegram', 'bale').
        config: Application configuration.

    Returns:
        An authenticated PlatformConnector instance.

    Raises:
        ValueError: If platform is not registered or not enabled.
    """
    connector_cls = get_platform(name)
    if connector_cls is None:
        available = ", ".join(list_platforms()) or "(none)"
        msg = f"Unknown platform '{name}'. Available: {available}"
        raise ValueError(msg)

    # Instantiate with platform-specific config
    if name == "telegram":
        connector = connector_cls(config=config.telegram, storage=config.storage)  # type: ignore[call-arg]
    elif name == "bale":
        connector = connector_cls(config=config.bale, storage=config.storage)  # type: ignore[call-arg]
    elif name == "linkedin":
        connector = connector_cls(config=config.linkedin, storage=config.storage)  # type: ignore[call-arg]
    else:
        connector = connector_cls()  # type: ignore[call-arg]

    # Authenticate
    if not await connector.authenticate():
        msg = f"Authentication failed for platform '{name}'"
        raise RuntimeError(msg)

    return connector
