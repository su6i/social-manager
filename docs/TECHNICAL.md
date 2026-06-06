# Social Manager — Technical Documentation

**English · [Français](TECHNICAL.fr.md) · [فارسی](TECHNICAL.fa.md)**

## Architecture

### Design Principle: Single Core, Multiple Shells

Following the [060-multi-interface](../.agent/constitution/rules/060-multi-interface.md) rule:

- **Core Layer** (`src/core/`): Pure business logic — no I/O, no HTTP, no platform specifics
- **Schema Layer** (`src/schemas/`): Pydantic models shared across all layers
- **Service Layer** (`src/services/`): Platform-specific connectors implementing `PlatformConnector`
- **Interface Layer** (`src/cli/`, `src/api/`): Thin shells translating user input to core calls

### Plugin System

Every social network connector implements the `PlatformConnector` protocol defined in `src/services/base.py`:

```python
class PlatformConnector(Protocol):
    platform_name: str

    async def authenticate(self) -> bool: ...
    async def disconnect(self) -> None: ...
    async def get_channel_info(self, channel_id: str) -> ChannelInfo: ...
    async def iter_media(self, channel_id: str, **kwargs) -> AsyncIterator[MediaItem]: ...
    async def download_media(self, item: MediaItem, dest: Path) -> Path: ...
    async def post_content(self, channel_id: str, content: Content) -> bool: ...
```

### Adding a New Platform

1. Create `src/services/<platform>/connector.py`
2. Implement `PlatformConnector` protocol
3. Register in `src/core/plugin_registry.py`
4. Add CLI command in `src/cli/download.py`
5. Add platform config in `src/schemas/config.py`

### Data Flow

```
User Command
    → CLI (parse args, validate)
        → DownloadOrchestrator (concurrency, dedup, progress)
            → PlatformConnector.iter_media() (platform-specific iteration)
            → PlatformConnector.download_media() (platform-specific download)
            → ContentCatalog.add() (SQLite persistence)
```

### Storage Layout

```
~/.social-manager/
├── media/
│   ├── telegram/
│   │   └── channel_name/
│   │       ├── video_123.mp4
│   │       └── video_124.mp4
│   └── bale/
│       └── <channel_id>/
├── sessions/
│   └── telegram.session
├── catalog.db
└── logs/
    └── social-manager.log
```

### Security Model

- **Credentials**: `.env` file, gitignored, never logged
- **Session files**: Stored in `~/.social-manager/sessions/`, gitignored
- **Downloaded content**: Stored in `~/.social-manager/media/`, never in repo
- **Pre-commit check**: `git diff --cached` scanned for secrets before every commit

## Dependencies

| Package | Purpose |
|---------|---------|
| `telethon` | Telegram MTProto client |
| `balethon` | Bale Bot API |
| `fastapi` | REST API framework |
| `typer` | CLI framework |
| `pydantic-settings` | Typed configuration |
| `aiosqlite` | Async SQLite |
| `rich` | Terminal UI |
| `aiofiles` | Async file I/O |
