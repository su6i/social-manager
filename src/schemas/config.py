"""Typed configuration loaded from config.yaml + .env."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class TelegramConfig(BaseSettings):
    """Telegram platform configuration."""

    enabled: bool = True
    api_id: int = Field(default=0, alias="TELEGRAM_API_ID")
    api_hash: str = Field(default="", alias="TELEGRAM_API_HASH")
    phone: str = Field(default="", alias="TELEGRAM_PHONE")
    download_concurrency: int = 3
    rate_limit_delay: float = 1.0
    chunk_size: int = 524288  # 512 KB


class BaleConfig(BaseSettings):
    """Bale platform configuration."""

    enabled: bool = True
    bot_token: str = Field(default="", alias="BALE_BOT_TOKEN")
    download_concurrency: int = 2
    rate_limit_delay: float = 0.5


class LinkedInConfig(BaseSettings):
    """LinkedIn platform configuration."""

    enabled: bool = True
    client_id: str = Field(default="", alias="LINKEDIN_CLIENT_ID")
    client_secret: str = Field(default="", alias="LINKEDIN_CLIENT_SECRET")
    redirect_uri: str = "http://localhost:8765/callback"
    api_version: str = "202604"


class StorageConfig(BaseSettings):
    """Storage paths configuration."""

    base_dir: Path = Path("~/.social-manager")
    media_dir: str = "media"
    db_file: str = "catalog.db"
    sessions_dir: str = "sessions"
    logs_dir: str = "logs"

    @property
    def resolved_base(self) -> Path:
        """Resolve ~ to actual home directory."""
        return self.base_dir.expanduser()

    @property
    def media_path(self) -> Path:
        """Full path to media directory."""
        return self.resolved_base / self.media_dir

    @property
    def db_path(self) -> Path:
        """Full path to catalog database."""
        return self.resolved_base / self.db_file

    @property
    def sessions_path(self) -> Path:
        """Full path to sessions directory."""
        return self.resolved_base / self.sessions_dir

    @property
    def logs_path(self) -> Path:
        """Full path to logs directory."""
        return self.resolved_base / self.logs_dir


class LoggingConfig(BaseSettings):
    """Logging configuration."""

    level: str = "INFO"
    format: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    max_bytes: int = 10485760  # 10 MB
    backup_count: int = 5


class DownloadConfig(BaseSettings):
    """Download behavior configuration."""

    default_limit: int = 0  # 0 = unlimited
    skip_existing: bool = True
    verify_hash: bool = True


class AppConfig(BaseSettings):
    """Root application configuration — aggregates all sub-configs."""

    storage: StorageConfig = Field(default_factory=StorageConfig)
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    bale: BaleConfig = Field(default_factory=BaleConfig)
    linkedin: LinkedInConfig = Field(default_factory=LinkedInConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    download: DownloadConfig = Field(default_factory=DownloadConfig)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


def load_config(config_path: Path | None = None) -> AppConfig:
    """Load configuration from config.yaml + .env overlay."""
    import yaml
    from dotenv import load_dotenv

    # Load .env variables into os.environ so BaseSettings can pick them up
    load_dotenv()

    yaml_data: dict = {}  # type: ignore[type-arg]
    if config_path is None:
        config_path = Path("config.yaml")

    if config_path.exists():
        with open(config_path) as f:
            raw = yaml.safe_load(f) or {}
        # Flatten nested YAML into sub-configs
        yaml_data = {}
        if "storage" in raw:
            yaml_data["storage"] = StorageConfig(**raw["storage"])
        if "platforms" in raw:
            if "telegram" in raw["platforms"]:
                yaml_data["telegram"] = TelegramConfig(**raw["platforms"]["telegram"])
            if "bale" in raw["platforms"]:
                yaml_data["bale"] = BaleConfig(**raw["platforms"]["bale"])
            if "linkedin" in raw["platforms"]:
                yaml_data["linkedin"] = LinkedInConfig(**raw["platforms"]["linkedin"])
        if "logging" in raw:
            yaml_data["logging"] = LoggingConfig(**raw["logging"])
        if "download" in raw:
            yaml_data["download"] = DownloadConfig(**raw["download"])

    return AppConfig(**yaml_data)
