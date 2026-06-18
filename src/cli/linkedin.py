"""LinkedIn CLI commands — auth, post, dry-run."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console

from src.schemas.content import Content

console = Console()
linkedin_app = typer.Typer(name="linkedin", help="LinkedIn post management", no_args_is_help=True)


@linkedin_app.command("auth")
def auth_cmd() -> None:
    """Run the OAuth2 flow and save the access token."""
    from src.schemas.config import load_config
    from src.services.linkedin.oauth import run_auth_flow

    config = load_config()
    if not config.linkedin.client_id or not config.linkedin.client_secret:
        console.print("[red]❌  Set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET in .env[/]")
        raise typer.Exit(1)

    token_path = config.storage.resolved_base / "linkedin_token.json"
    run_auth_flow(config.linkedin.client_id, config.linkedin.client_secret, token_path)
    console.print(f"[green]✅  Token saved to {token_path}[/]")


@linkedin_app.command("post")
def post_cmd(
    folder: Path = typer.Option(..., "--folder", "-f", help="Post folder (e.g. posts/01_IT_job_market)"),
    video: Path | None = typer.Option(None, "--video", "-v", help="MP4 video file (overrides carousel.pdf)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Parse and print without posting"),
) -> None:
    """Post a PDF carousel or video to LinkedIn."""
    from src.services.linkedin.connector import LinkedInConnector, parse_post_folder
    from src.schemas.config import load_config

    if not folder.exists():
        console.print(f"[red]❌  Folder not found: {folder}[/]")
        raise typer.Exit(1)

    title, post_text, pdf_path = parse_post_folder(folder)

    if video is not None and not video.exists():
        console.print(f"[red]❌  Video file not found: {video}[/]")
        raise typer.Exit(1)

    media_path = video if video is not None else pdf_path
    if media_path is None:
        console.print("[red]❌  No carousel.pdf found and no --video specified[/]")
        raise typer.Exit(1)

    mode = "video" if video else "carousel"
    console.print(f"[bold]Mode  :[/] {mode}")
    console.print(f"[bold]Title :[/] {title}")
    console.print(f"[bold]Media :[/] {media_path}")
    console.print(f"[bold]Text  :[/]\n{post_text[:200]}…" if len(post_text) > 200 else f"[bold]Text  :[/]\n{post_text}")

    if dry_run:
        console.print("\n[green]✅  Dry run complete — nothing posted.[/]")
        return

    config = load_config()
    connector = LinkedInConnector(config=config.linkedin, storage=config.storage)

    async def _run() -> None:
        if not await connector.authenticate():
            console.print("[red]❌  Not authenticated — run: social-manager linkedin auth[/]")
            raise typer.Exit(1)

        content = Content(text=post_text, media_paths=[media_path])
        await connector.post_content("", content)

    asyncio.run(_run())
    console.print("\n[green]✅  Post published to LinkedIn![/]")
