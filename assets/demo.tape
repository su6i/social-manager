# ─── Social Manager — README demo ───────────────────────────────────────────
# Regenerate:  vhs assets/demo.tape   (outputs assets/demo.gif)
# Requires:    vhs (brew install vhs) + a synced uv env (uv sync)
# KEEP IN SYNC: update this script whenever a user-facing command changes.

Output assets/demo.gif

Require uv

Set Shell "zsh"
Set FontSize 15
Set Width 1300
Set Height 760
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms
Set WindowBar Colorful

# ── hidden setup: clean prompt + enable `#` narration lines ──
Hide
Type "cd ~/@-github/social-manager && setopt interactive_comments && clear"
Enter
Sleep 500ms
Show

# ── intro ──
Type "#  🌐 Social Manager — one CLI for Telegram · Bale · LinkedIn"
Enter
Sleep 1500ms

# ── 1. the command surface ──
Type "uv run python main.py --help"
Sleep 400ms
Enter
Sleep 3500ms

# ── 2. plugin connectors (PlatformConnector protocol) ──
Type "#  Each platform is a plug-in implementing one protocol:"
Enter
Sleep 800ms
Type "uv run python main.py platforms"
Sleep 400ms
Enter
Sleep 3500ms

# ── 3. downloading content ──
Type "#  Download media + build a catalog:"
Enter
Sleep 800ms
Type "uv run python main.py download --help"
Sleep 400ms
Enter
Sleep 3500ms

# ── 4. LinkedIn post management ──
Type "#  Publish trilingual LinkedIn carousels:"
Enter
Sleep 800ms
Type "uv run python main.py linkedin --help"
Sleep 400ms
Enter
Sleep 4000ms

Type "#  → github.com/su6i/social-manager"
Enter
Sleep 2500ms
