"""Social Manager — Unified entry point.

Usage:
    uv run python main.py download telegram --channel @channel_name --type video
    uv run python main.py download bale --channel <id> --type all
    uv run python main.py status
    uv run python main.py platforms
    uv run python main.py serve
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

console = Console()


def _setup_logging() -> None:
    """Configure logging with sensible defaults."""
    from src.schemas.config import load_config

    try:
        config = load_config()
        level = config.logging.level
        fmt = config.logging.format
        log_dir = config.storage.logs_path
    except Exception:
        level = "INFO"
        fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        log_dir = Path("~/.social-manager/logs").expanduser()

    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=fmt,
        handlers=[
            logging.StreamHandler(sys.stderr),
            logging.FileHandler(log_dir / "social-manager.log", encoding="utf-8"),
        ],
    )
    # Suppress noisy libraries
    logging.getLogger("telethon").setLevel(logging.WARNING)
    logging.getLogger("balethon").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


# ─── App ──────────────────────────────────────────────
app = typer.Typer(
    name="social-manager",
    help="🌐 Unified Social Network Management Platform",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

# Register sub-apps
from src.cli.download import download_app  # noqa: E402
from src.cli.linkedin import linkedin_app  # noqa: E402
from src.cli.listen import listen_app  # noqa: E402
from src.cli.status import status_app  # noqa: E402

app.add_typer(download_app, name="download")
app.add_typer(listen_app, name="listen")
app.add_typer(linkedin_app, name="linkedin")
app.add_typer(status_app, name="status")


@app.command()
def platforms() -> None:
    """List all available platform connectors."""
    from src.core.plugin_registry import discover_builtin_platforms, list_platforms

    discover_builtin_platforms()
    names = list_platforms()

    table = Table(title="Available Platforms")
    table.add_column("Platform", style="cyan")
    table.add_column("Status", style="green")

    for name in names:
        table.add_row(name, "✅ registered")

    console.print(table)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host"),
    port: int = typer.Option(8000, "--port", help="Bind port"),
) -> None:
    """Start the FastAPI server."""
    _setup_logging()
    from src.api import create_app
    from src.core.plugin_registry import discover_builtin_platforms

    discover_builtin_platforms()
    fastapi_app = create_app()
    console.print(f"\n[bold]🚀 Starting Social Manager API on {host}:{port}[/]\n")
    uvicorn.run(fastapi_app, host=host, port=port)


@app.callback()
def main_callback() -> None:
    """Setup logging on every invocation."""
    _setup_logging()


if __name__ == "__main__":
    import sys

    if "--dev" in sys.argv:
        import os

        print("👀 Starting Dev Watchdog (Bale Listener)...")
        os.execvp(
            "uv",
            [
                "uv",
                "run",
                "watchmedo",
                "auto-restart",
                "--directory=./src",
                "--pattern=*.py",
                "--recursive",
                "--",
                "uv",
                "run",
                "python",
                "main.py",
                "listen",
                "bale",
                "--channel",
                "-1004917078823",
                "--type",
                "all",
            ],
        )
    app()
