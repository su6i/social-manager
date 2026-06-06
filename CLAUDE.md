# CLAUDE.md — social-manager

## Project
Unified modular platform for managing multiple social networks (Telegram, Bale,
YouTube, Instagram, LinkedIn, Rubika, etc.). Plugin-based architecture — each
platform implements a `PlatformConnector` protocol. Supports content downloading,
catalog management, and future posting/responding capabilities.

## Tech Stack
Python 3.12+, FastAPI, Telethon (Telegram MTProto), Balethon (Bale API),
Typer (CLI), Pydantic Settings, aiosqlite, Rich

## Relevant Skills
Read these from `.agent/constitution/skills/` before implementing domain-specific logic:
- `python-core-standards` — Python coding standards
- `fastapi-best-practices` — FastAPI patterns
- `data-scraper-agent` — Data scraping patterns

## Key Constraints
- **Security**: No personal data, tokens, or session files in git (enforced by `.gitignore`)
- **Data Storage**: All downloads go to `~/.social-manager/` (XDG-compliant)
- **Modular**: New platforms added by implementing `PlatformConnector` protocol
- **Plugin Contract**: `src/services/base.py` defines the universal interface

## Rules & Workflows
- Rules     : `.agent/constitution/rules/` — read 000-core.md, global.md, 040-git.md before every task
- Local     : `.agent/local-rules/` — project-specific overrides (take precedence over constitution)
- Workflows : `.agent/constitution/workflows/` — pick the relevant one per task type
- Skills    : `.agent/constitution/skills/` — domain knowledge modules

## Updating the constitution
```bash
git submodule update --remote .agent/constitution
```

## Global Rules
Git protocol, cost control, and code quality are in ~/.claude/CLAUDE.md (auto-loaded).
