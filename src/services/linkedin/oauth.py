"""LinkedIn OAuth2 authorization code flow."""

from __future__ import annotations

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import requests

_REDIRECT_URI = "http://localhost:8765/callback"
_SCOPES = "openid profile w_member_social"


def run_auth_flow(client_id: str, client_secret: str, token_path: Path) -> dict:  # type: ignore[type-arg]
    """Open browser for OAuth2, capture redirect, exchange code for token, save to disk."""
    if not client_id or not client_secret:
        sys.exit("Set LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET in .env first.")

    auth_url = "https://www.linkedin.com/oauth/v2/authorization?" + urlencode({
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": _REDIRECT_URI,
        "scope": _SCOPES,
    })
    print(f"Opening browser for LinkedIn authorization…\n{auth_url}")
    webbrowser.open(auth_url)

    code_holder: dict[str, str | None] = {}

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            qs = parse_qs(urlparse(self.path).query)
            code_holder["code"] = qs.get("code", [None])[0]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<h2>Authorization complete. You can close this tab.</h2>")

        def log_message(self, *_: object) -> None:
            pass

    server = HTTPServer(("localhost", 8765), _Handler)
    print("Waiting for authorization (approve in browser)…")
    server.handle_request()

    code = code_holder.get("code")
    if not code:
        sys.exit("No authorization code received.")

    resp = requests.post(
        "https://www.linkedin.com/oauth/v2/accessToken",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": _REDIRECT_URI,
            "client_id": client_id,
            "client_secret": client_secret,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    resp.raise_for_status()
    token_data = resp.json()

    me = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
        timeout=10,
    ).json()
    token_data["sub"] = me["sub"]

    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(json.dumps(token_data, indent=2))
    return token_data
