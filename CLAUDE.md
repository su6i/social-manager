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

## Posts & carousels (LinkedIn content under `posts/`)
Each post folder holds source Markdown (`post.*.txt` caption, `carousel.*.md` slides,
`guide.*.md` long version) plus the **published PDFs**. Only PDFs are committed —
the `.md` sources are gitignored (see `.gitignore`).

**Building carousel PDFs** uses the external `amir pdf` tool (from the `amir-cli` project):
```bash
# LTR languages (FR / EN): square 1080px LinkedIn carousel
amir pdf carousel.fr.md -o carousel.fr.pdf --theme carousel
# Persian / Arabic (RTL): MUST add --force-rtl, otherwise lines that start with a
# Latin token (URLs, "CESEDA L421-1", "€2 800,53") get left-aligned and the page breaks.
amir pdf carousel.fa.md -o carousel.fa.pdf --theme carousel --force-rtl
# Merge the language PDFs into one document for a single trilingual post:
pdfunite carousel.fr.pdf carousel.en.pdf carousel.fa.pdf carousel.pdf

# Long-form guide PDFs (A4) use the `guide` theme; FA still needs --force-rtl:
amir pdf guide.fr.md -o guide.fr.pdf --theme guide
amir pdf guide.fa.md -o guide.fa.pdf --theme guide --force-rtl
```
⚠️ **Always pass `--force-rtl` when rendering any Persian/Arabic `.md`.** This is a
standing requirement — do not rely on memory; it is documented here on purpose.

### Persian (Farsi) typography rules for posts
These exist because RTL rendering mangles certain characters/formats. Apply to every `*.fa.md` / `*.fa.txt`:
1. **Never use the literal `<` or `>` symbols in Persian prose** (e.g. "< 30 ans", "salaire > seuil").
   RTL flips them and the reader can't tell less-from-greater. Write the words instead:
   `کمتر از`, `بیشتر از`, `حداکثر`, `حداقل`, `زیر`, `بالای`.
2. **No thousands separator in Persian numbers** — neither a space nor `٬`.
   Write `۱۸۶۷` not `۱ ۸۶۷`; `۳۹۵۸۲` not `۳۹٬۵۸۲`; `۳۰۰۰۰` not `۳۰ ۰۰۰`.
   A space between digit groups breaks Persian number reading. (Decimals may keep `٬`: `۲۸۰۰٬۵۳`.)
3. Put each URL on its own line so it stays copy-pasteable, and link only to files that
   actually exist on GitHub (PDFs — the `.md` sources are gitignored).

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
