# Social Manager

**English · [Français](README.fr.md) · [فارسی](README.fa.md)**

> Unified modular platform for managing multiple social networks

## Overview

Social Manager provides a single, extensible framework for interacting with multiple social platforms — Telegram, Bale, YouTube, Instagram, LinkedIn, Rubika, and more. Each platform is a plugin implementing the `PlatformConnector` protocol, keeping the core logic platform-agnostic.

## Features

- **Modular Plugin Architecture** — Add new platforms by implementing one protocol
- **Content Download** — Download media (video, photo, audio, documents) from channels
- **SQLite Catalog** — Track all downloads with deduplication and search
- **CLI Interface** — Typer-based commands with Rich progress bars
- **REST API** — FastAPI server for future Web UI and integrations
- **Security First** — No credentials or personal data in version control

## Quick Start

```bash
# Clone and setup
git clone <repo-url> social-manager
cd social-manager
chmod +x install.sh && ./install.sh

# Configure credentials
cp .env.example .env
# Edit .env with your API keys

# Download from Telegram
uv run python main.py download telegram --channel @channel_name

# Download a specific message via direct link
uv run python main.py download telegram --channel https://t.me/c/1647346472/2131

# Check status
uv run python main.py status

# List platforms
uv run python main.py platforms

# Start API server
uv run python main.py serve
```

## Architecture

```
Single Core, Multiple Shells (060-multi-interface)

┌─────────────────────────────────┐
│    Core (platform-agnostic)     │
│  downloader / catalog / schemas │
└───────────────┬─────────────────┘
                │
    ┌───────────┼───────────┐
    │           │           │
┌───▼───┐  ┌───▼───┐  ┌───▼───┐
│  CLI  │  │  API  │  │  Bot  │
│ Typer │  │FastAPI│  │Webhook│
└───────┘  └───────┘  └───────┘
```

## Supported Platforms

| Platform | Status | Library |
|----------|--------|---------|
| Telegram | ✅ Active | Telethon (MTProto) |
| Bale | ✅ Active | Balethon (Bot API) |
| YouTube | 🔜 Planned | yt-dlp |
| Instagram | 🔜 Planned | — |
| LinkedIn | 🔜 Planned | — |
| Rubika | 🔜 Planned | — |

## Configuration

- **Non-sensitive**: `config.yaml` (storage paths, concurrency, logging)
- **Secrets**: `.env` (API keys, tokens — never committed)

## Development

```bash
# Install dev dependencies
uv sync

# Lint
uv run ruff check --fix .

# Test
uv run pytest tests/ -v

# Type check
uv run mypy src/
```

## License

Private project — all rights reserved.
