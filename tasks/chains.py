"""
tasks/chains.py — Keyword-triggered task chains
One word → Sir executes a full routine instantly (no AI delay).
Add your own chains below.
"""

import json
import os
from pathlib import Path

# ── Built-in chains ───────────────────────────────────────────────────────────
# Format: "keyword": [list of [COMMAND] strings to execute in order]

DEFAULT_CHAINS = {
    "work mode": [
        "[PC_PERFORMANCE]",
        "[APP_OPEN vscode]",
        "[APP_OPEN chrome]",
        "[APP_CLOSE spotify]",
        "[NOTIFY Work Mode|Sir has set up your workspace. Happy coding, Arshdeep.]",
    ],
    "chill mode": [
        "[PC_BALANCED]",
        "[APP_OPEN spotify]",
        "[SPOTIFY_PLAY lofi hip hop]",
        "[NOTIFY Chill Mode|Relax. Spotify is playing.]",
    ],
    "meeting mode": [
        "[PC_PERFORMANCE]",
        "[SPOTIFY_PAUSE]",
        "[APP_OPEN edge]",
        "[NOTIFY Meeting Mode|Spotify paused. Browser ready.]",
    ],
    "research mode": [
        "[PC_PERFORMANCE]",
        "[APP_OPEN chrome]",
        "[APP_OPEN notepad]",
        "[NOTIFY Research Mode|Chrome and Notepad are open. What are we researching?]",
    ],
    "shutdown routine": [
        "[NOTIFY Shutting Down|Sir is saving your work and closing apps.]",
        "[KEY ctrl+s]",
        "[APP_CLOSE vscode]",
        "[APP_CLOSE chrome]",
        "[APP_CLOSE spotify]",
        "[PC_BALANCED]",
        "[NOTIFY Goodbye|All done. Goodbye, Arshdeep.]",
    ],
    "focus mode": [
        "[PC_PERFORMANCE]",
        "[APP_CLOSE spotify]",
        "[APP_CLOSE chrome]",
        "[APP_OPEN vscode]",
        "[NOTIFY Focus Mode|Distractions removed. VS Code is ready.]",
    ],
    "clean up": [
        "[PC_KILL chrome]",
        "[PC_KILL spotify]",
        "[PC_BALANCED]",
        "[NOTIFY Cleanup Done|Background processes cleared. PC is lighter now.]",
    ],
}

# ── Persistence: user-defined chains saved to disk ────────────────────────────
CHAINS_FILE = Path(__file__).parent / "../data/custom_chains.json"

def load_chains() -> dict:
    """Load all chains (built-in + custom)."""
    chains = dict(DEFAULT_CHAINS)
    if CHAINS_FILE.exists():
        try:
            custom = json.loads(CHAINS_FILE.read_text())
            chains.update(custom)
        except Exception:
            pass
    return chains;
    

def save_chain(name: str, commands: list):
    """Save a new custom chain to disk."""
    CHAINS_FILE.parent.mkdir(exist_ok=True)
    existing = {}
    if CHAINS_FILE.exists():
        try:
            existing = json.loads(CHAINS_FILE.read_text())
        except Exception:
            pass
    existing[name.lower()] = commands
    CHAINS_FILE.write_text(json.dumps(existing, indent=2))

def delete_chain(name: str) -> bool:
    """Delete a custom chain."""
    if not CHAINS_FILE.exists():
        return False
    try:
        existing = json.loads(CHAINS_FILE.read_text())
        if name.lower() in existing:
            del existing[name.lower()]
            CHAINS_FILE.write_text(json.dumps(existing, indent=2))
            return True
    except Exception:
        pass
    return False

def match_chain(text: str) -> tuple[str, list] | tuple[None, None]:
    """Check if user input matches a keyword chain. Returns (name, commands) or (None, None)."""
    chains = load_chains()
    text_lower = text.lower().strip()
    for keyword, commands in chains.items():
        if keyword in text_lower:
            return keyword, commands
    return None, None

def list_chains() -> str:
    """Return a formatted list of all chains."""
    chains = load_chains()
    lines = []
    for name, cmds in chains.items():
        lines.append(f'  • "{name}" → {len(cmds)} actions')
    return "\n".join(lines) if lines else "No chains defined."
