#!/bin/bash
# A watchdog wrapper to automatically restart the application when source files change
# Usage: ./dev.sh uv run python main.py listen bale --channel -1004917078823 --type all

echo "👀 Starting Watchdog..."
uv run watchmedo auto-restart \
    --directory="./src" \
    --pattern="*.py" \
    --recursive \
    -- "$@"
