#!/usr/bin/env bash
# Social Manager — Automated Setup Script
# Usage: chmod +x install.sh && ./install.sh

set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
DATA_DIR="$HOME/.social-manager"

info()  { echo -e "${GREEN}✅ $1${NC}"; }
warn()  { echo -e "${YELLOW}⚠️  $1${NC}"; }
fail()  { echo -e "${RED}❌ $1${NC}"; exit 1; }
header() { echo -e "\n${BOLD}─── $1 ───${NC}"; }

# ─── OS Detection ──────────────────────────────────────
header "System Detection"
OS="$(uname -s)"
case "$OS" in
    Darwin) info "macOS detected" ;;
    Linux)  info "Linux detected" ;;
    *)      fail "Unsupported OS: $OS" ;;
esac

# ─── Check uv ──────────────────────────────────────────
header "Package Manager"
if command -v uv &>/dev/null; then
    info "uv found: $(uv --version)"
else
    warn "uv not found. Installing..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    info "uv installed"
fi

# ─── Check ffmpeg ──────────────────────────────────────
header "System Dependencies"
if command -v ffmpeg &>/dev/null; then
    info "ffmpeg found: $(ffmpeg -version 2>&1 | head -1)"
else
    warn "ffmpeg not found"
    if [[ "$OS" == "Darwin" ]]; then
        echo "  Install with: brew install ffmpeg"
    else
        echo "  Install with: sudo apt install ffmpeg"
    fi
fi

# ─── Create Data Directories ──────────────────────────
header "Data Directories"
mkdir -p "$DATA_DIR"/{media,sessions,logs,temp}
info "Created $DATA_DIR/ structure"

# ─── Install Python Dependencies ──────────────────────
header "Python Dependencies"
cd "$PROJECT_DIR"
uv sync
info "Dependencies installed (uv sync)"

# ─── Setup .env ────────────────────────────────────────
header "Environment Configuration"
if [[ ! -f "$PROJECT_DIR/.env" ]]; then
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    warn ".env created from template — fill in your API keys!"
    echo ""
    echo "  Required credentials:"
    echo "    1. Telegram: api_id + api_hash from https://my.telegram.org"
    echo "    2. Bale: bot token from @BotFather in Bale"
    echo ""
    echo "  Edit: $PROJECT_DIR/.env"
else
    info ".env already exists — skipping"
fi

# ─── Final ─────────────────────────────────────────────
header "Setup Complete"
info "Run: uv run python main.py --help"
echo ""
