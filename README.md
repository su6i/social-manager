# Social Manager

**English · [Français](README.fr.md) · [فارسی](README.fa.md)**

> Unified modular platform for managing multiple social networks

## Overview

Social Manager provides a single, extensible framework for interacting with multiple social platforms — Telegram, Bale, YouTube, Instagram, LinkedIn, Rubika, and more. Each platform is a plugin implementing the `PlatformConnector` protocol, keeping the core logic platform-agnostic.

## Features

- **Modular Plugin Architecture** — Add new platforms by implementing one protocol
- **Content Download** — Download media (video, photo, audio, documents) from channels
- **LinkedIn Publishing** — Post PDF carousels, videos, or text to LinkedIn via REST API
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

### LinkedIn Publishing

```bash
# First-time OAuth setup (opens browser)
uv run python main.py linkedin auth

# Dry-run (preview without posting)
uv run python main.py linkedin post --folder posts/01_IT_job_market --dry-run

# Post a PDF carousel
uv run python main.py linkedin post --folder posts/01_IT_job_market

# Post a video
uv run python main.py linkedin post --folder posts/01_IT_job_market --video /path/to/video.mp4

# Post text-only (no carousel.pdf needed)
uv run python main.py linkedin post --folder posts/03_amir_apply
```

Each post folder needs a `post.txt` (title on first line after `TITRE DU DOCUMENT : `, body after `-----`).
Add `carousel.pdf` for document posts. OAuth token is stored at `~/.social-manager/linkedin_token.json`.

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
| LinkedIn | ✅ Active | requests (REST API v202604) |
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
