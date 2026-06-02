"""
core/executor.py — Parses and executes Sir's commands
Every [COMMAND] in the AI reply is caught and run here.
"""

import re
import os
import subprocess
import pyautogui
import psutil
from pathlib import Path

# ── Result object ─────────────────────────────────────────────────────────────

class ActionResult:
    def __init__(self, cmd: str, success: bool, message: str, risky: bool = False, risky_reason: str = ""):
        self.cmd         = cmd
        self.success     = success
        self.message     = message
        self.risky       = risky
        self.risky_reason = risky_reason

    def __str__(self):
        icon = "✓" if self.success else "✗"
        return f"{icon} {self.message}"


# ── App opener ────────────────────────────────────────────────────────────────

APP_ALIASES = {
    "chrome":    ["chrome", "google chrome"],
    "edge":      ["edge", "microsoft edge"],
    "whatsapp":  ["whatsapp"],
    "vscode":    ["vscode", "vs code", "code", "visual studio code"],
    "spotify":   ["spotify"],
    "word":      ["word", "microsoft word", "winword"],
    "excel":     ["excel", "microsoft excel"],
    "notepad":   ["notepad"],
    "explorer":  ["explorer", "file explorer", "files"],
    "taskmgr":   ["taskmgr", "task manager"],
    "calculator":["calculator", "calc"],
    "paint":     ["paint", "mspaint"],
    "settings":  ["settings"],
    "cmd":       ["cmd", "command prompt", "terminal"],
    "powershell":["powershell"],
}

def _resolve_app(name: str) -> str:
    """Resolve app alias to a runnable command."""
    n = name.lower().strip()
    for key, aliases in APP_ALIASES.items():
        if n in aliases or n == key:
            return key
    return n

def open_app(name: str) -> ActionResult:
    key = _resolve_app(name)
    try:
        commands = {
            "chrome":     "start chrome",
            "edge":       "start msedge",
            "whatsapp":   "start whatsapp:",
            "vscode":     "code",
            "spotify":    "start spotify:",
            "word":       "start winword",
            "excel":      "start excel",
            "notepad":    "notepad",
            "explorer":   "explorer",
            "taskmgr":    "taskmgr",
            "calculator": "calc",
            "paint":      "mspaint",
            "settings":   "start ms-settings:",
            "cmd":        "start cmd",
            "powershell": "start powershell",
        }
        cmd = commands.get(key, f"start {key}")
        subprocess.Popen(cmd, shell=True)
        return ActionResult("APP_OPEN", True, f"Opened {name}")
    except Exception as e:
        return ActionResult("APP_OPEN", False, f"Could not open {name}: {e}")

def close_app(name: str) -> ActionResult:
    key = _resolve_app(name)
    process_map = {
        "chrome": "chrome.exe", "edge": "msedge.exe",
        "whatsapp": "WhatsApp.exe", "vscode": "Code.exe",
        "spotify": "Spotify.exe", "word": "WINWORD.EXE",
        "excel": "EXCEL.EXE", "notepad": "notepad.exe",
        "explorer": "explorer.exe",
    }
    target = process_map.get(key, f"{name}.exe")
    killed = False
    for proc in psutil.process_iter(["name"]):
        if proc.info["name"] and proc.info["name"].lower() == target.lower():
            proc.kill()
            killed = True
    return ActionResult("APP_CLOSE", killed,
                        f"Closed {name}" if killed else f"{name} was not running")


# ── File operations ───────────────────────────────────────────────────────────

def file_open(path: str) -> ActionResult:
    try:
        os.startfile(path)
        return ActionResult("FILE_OPEN", True, f"Opened {path}")
    except Exception as e:
        return ActionResult("FILE_OPEN", False, f"Could not open {path}: {e}")

def file_create(path: str, content: str = "") -> ActionResult:
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return ActionResult("FILE_CREATE", True, f"Created {path}")
    except Exception as e:
        return ActionResult("FILE_CREATE", False, f"Could not create file: {e}")

def file_delete(path: str) -> ActionResult:
    try:
        Path(path).unlink()
        return ActionResult("FILE_DELETE", True, f"Deleted {path}")
    except Exception as e:
        return ActionResult("FILE_DELETE", False, f"Could not delete: {e}")

def folder_create(path: str) -> ActionResult:
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return ActionResult("FOLDER_CREATE", True, f"Created folder {path}")
    except Exception as e:
        return ActionResult("FOLDER_CREATE", False, f"Could not create folder: {e}")

def folder_open(path: str) -> ActionResult:
    try:
        subprocess.Popen(f'explorer "{path}"', shell=True)
        return ActionResult("FOLDER_OPEN", True, f"Opened folder {path}")
    except Exception as e:
        return ActionResult("FOLDER_OPEN", False, str(e))


# ── Browser ───────────────────────────────────────────────────────────────────

def browser_open(url: str) -> ActionResult:
    if not url.startswith("http"):
        url = "https://" + url
    try:
        subprocess.Popen(f'start "" "{url}"', shell=True)
        return ActionResult("BROWSER_OPEN", True, f"Opened {url}")
    except Exception as e:
        return ActionResult("BROWSER_OPEN", False, str(e))

def browser_search(query: str) -> ActionResult:
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    return browser_open(url)


# ── Input control ─────────────────────────────────────────────────────────────

def do_click(x: int, y: int) -> ActionResult:
    try:
        sw, sh = pyautogui.size()
        ax = int(x * sw / 1280)
        ay = int(y * sh / 720)
        pyautogui.click(ax, ay)
        return ActionResult("CLICK", True, f"Clicked ({ax},{ay})")
    except Exception as e:
        return ActionResult("CLICK", False, str(e))

def do_type(text: str) -> ActionResult:
    try:
        pyautogui.write(text, interval=0.04)
        return ActionResult("TYPE", True, f"Typed text")
    except Exception as e:
        return ActionResult("TYPE", False, str(e))

def do_key(keys: str) -> ActionResult:
    try:
        if "+" in keys:
            pyautogui.hotkey(*keys.split("+"))
        else:
            pyautogui.press(keys.strip())
        return ActionResult("KEY", True, f"Pressed [{keys}]")
    except Exception as e:
        return ActionResult("KEY", False, str(e))

def do_cmd(command: str) -> ActionResult:
    try:
        out = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=20)
        output = (out.stdout or out.stderr or "Done").strip()[:300]
        return ActionResult("CMD", True, output)
    except Exception as e:
        return ActionResult("CMD", False, str(e))


# ── Spotify ───────────────────────────────────────────────────────────────────

def spotify_play(query: str) -> ActionResult:
    try:
        subprocess.Popen(f'start spotify:search:{query.replace(" ", "%20")}', shell=True)
        return ActionResult("SPOTIFY_PLAY", True, f"Playing '{query}' on Spotify")
    except Exception as e:
        return ActionResult("SPOTIFY_PLAY", False, str(e))

def spotify_pause() -> ActionResult:
    pyautogui.hotkey("ctrl", "alt", "p") if False else None
    try:
        subprocess.run("powershell -c \"(New-Object -ComObject WScript.Shell).SendKeys([char]179)\"", shell=True)
        return ActionResult("SPOTIFY_PAUSE", True, "Spotify paused")
    except Exception as e:
        return ActionResult("SPOTIFY_PAUSE", False, str(e))

def spotify_volume(level: int) -> ActionResult:
    try:
        # Set system volume using nircmd (if available) or PowerShell
        vol = max(0, min(100, level))
        cmd = f'powershell -c "$obj = New-Object -ComObject WScript.Shell; ' \
              f'for ($i=0; $i -lt 50; $i++) {{$obj.SendKeys([char]174)}}; ' \
              f'for ($i=0; $i -lt {vol//2}; $i++) {{$obj.SendKeys([char]175)}}"'
        subprocess.Popen(cmd, shell=True)
        return ActionResult("SPOTIFY_VOLUME", True, f"Volume set to {vol}%")
    except Exception as e:
        return ActionResult("SPOTIFY_VOLUME", False, str(e))


# ── PC Optimiser ──────────────────────────────────────────────────────────────

def pc_performance() -> ActionResult:
    try:
        subprocess.run("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c", shell=True)
        return ActionResult("PC_PERFORMANCE", True, "PC switched to High Performance mode")
    except Exception as e:
        return ActionResult("PC_PERFORMANCE", False, str(e))

def pc_balanced() -> ActionResult:
    try:
        subprocess.run("powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e", shell=True)
        return ActionResult("PC_BALANCED", True, "PC switched to Balanced mode")
    except Exception as e:
        return ActionResult("PC_BALANCED", False, str(e))

def pc_kill(process_name: str) -> ActionResult:
    killed = False
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info["name"] and process_name.lower() in proc.info["name"].lower():
                proc.kill()
                killed = True
        except Exception:
            pass
    return ActionResult("PC_KILL", killed,
                        f"Killed {process_name}" if killed else f"{process_name} not found")


# ── Notification ──────────────────────────────────────────────────────────────

def notify(title: str, message: str) -> ActionResult:
    try:
        script = f'''
Add-Type -AssemblyName System.Windows.Forms
$notify = New-Object System.Windows.Forms.NotifyIcon
$notify.Icon = [System.Drawing.SystemIcons]::Information
$notify.Visible = $true
$notify.ShowBalloonTip(4000, "{title}", "{message}", [System.Windows.Forms.ToolTipIcon]::None)
Start-Sleep -Seconds 5
$notify.Dispose()
'''
        subprocess.Popen(["powershell", "-Command", script],
                         creationflags=subprocess.CREATE_NO_WINDOW)
        return ActionResult("NOTIFY", True, f"Notification: {title}")
    except Exception as e:
        return ActionResult("NOTIFY", False, str(e))


# ── Main parser ───────────────────────────────────────────────────────────────

RISKY_CMDS = {"BROWSER_OPEN", "BROWSER_SEARCH", "FILE_DELETE", "CMD"}

def parse_and_execute(text: str, permission_granted: bool = False) -> tuple[list, list]:
    """
    Parse all [COMMAND] blocks from AI text.
    Returns (results, pending_risky) where pending_risky are actions awaiting permission.
    """
    results = []
    pending_risky = []

    patterns = [
        ("APP_OPEN",       r"\[APP_OPEN\s+(.+?)\]"),
        ("APP_CLOSE",      r"\[APP_CLOSE\s+(.+?)\]"),
        ("FILE_OPEN",      r"\[FILE_OPEN\s+(.+?)\]"),
        ("FILE_CREATE",    r"\[FILE_CREATE\s+(.+?)\|(.+?)\]"),
        ("FILE_DELETE",    r"\[FILE_DELETE\s+(.+?)\]"),
        ("FOLDER_CREATE",  r"\[FOLDER_CREATE\s+(.+?)\]"),
        ("FOLDER_OPEN",    r"\[FOLDER_OPEN\s+(.+?)\]"),
        ("BROWSER_OPEN",   r"\[BROWSER_OPEN\s+(.+?)\]"),
        ("BROWSER_SEARCH", r"\[BROWSER_SEARCH\s+(.+?)\]"),
        ("CLICK",          r"\[CLICK\s+(\d+)\s*,\s*(\d+)\]"),
        ("TYPE",           r"\[TYPE\s+(.+?)\]"),
        ("KEY",            r"\[KEY\s+(.+?)\]"),
        ("CMD",            r"\[CMD\s+(.+?)\]"),
        ("SPOTIFY_PLAY",   r"\[SPOTIFY_PLAY\s+(.+?)\]"),
        ("SPOTIFY_PAUSE",  r"\[SPOTIFY_PAUSE\]"),
        ("SPOTIFY_VOLUME", r"\[SPOTIFY_VOLUME\s+(\d+)\]"),
        ("PC_PERFORMANCE", r"\[PC_PERFORMANCE\]"),
        ("PC_BALANCED",    r"\[PC_BALANCED\]"),
        ("PC_KILL",        r"\[PC_KILL\s+(.+?)\]"),
        ("NOTIFY",         r"\[NOTIFY\s+(.+?)\|(.+?)\]"),
        ("PERMISSION_REQUEST", r"\[PERMISSION_REQUEST\s+(.+?)\]"),
        ("SCREENSHOT",     r"\[SCREENSHOT\]"),
    ]

    for cmd, pattern in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
            is_risky = cmd in RISKY_CMDS

            if is_risky and not permission_granted:
                pending_risky.append((cmd, match))
                continue

            try:
                if cmd == "APP_OPEN":       results.append(open_app(match.group(1)))
                elif cmd == "APP_CLOSE":    results.append(close_app(match.group(1)))
                elif cmd == "FILE_OPEN":    results.append(file_open(match.group(1)))
                elif cmd == "FILE_CREATE":  results.append(file_create(match.group(1), match.group(2)))
                elif cmd == "FILE_DELETE":  results.append(file_delete(match.group(1)))
                elif cmd == "FOLDER_CREATE":results.append(folder_create(match.group(1)))
                elif cmd == "FOLDER_OPEN":  results.append(folder_open(match.group(1)))
                elif cmd == "BROWSER_OPEN": results.append(browser_open(match.group(1)))
                elif cmd == "BROWSER_SEARCH":results.append(browser_search(match.group(1)))
                elif cmd == "CLICK":        results.append(do_click(int(match.group(1)), int(match.group(2))))
                elif cmd == "TYPE":         results.append(do_type(match.group(1)))
                elif cmd == "KEY":          results.append(do_key(match.group(1)))
                elif cmd == "CMD":          results.append(do_cmd(match.group(1)))
                elif cmd == "SPOTIFY_PLAY": results.append(spotify_play(match.group(1)))
                elif cmd == "SPOTIFY_PAUSE":results.append(spotify_pause())
                elif cmd == "SPOTIFY_VOLUME":results.append(spotify_volume(int(match.group(1))))
                elif cmd == "PC_PERFORMANCE":results.append(pc_performance())
                elif cmd == "PC_BALANCED":  results.append(pc_balanced())
                elif cmd == "PC_KILL":      results.append(pc_kill(match.group(1)))
                elif cmd == "NOTIFY":       results.append(notify(match.group(1), match.group(2)))
                elif cmd == "PERMISSION_REQUEST":
                    results.append(ActionResult("PERMISSION_REQUEST", True,
                                                f"⚠ Permission needed: {match.group(1)}", risky=True))
                elif cmd == "SCREENSHOT":
                    results.append(ActionResult("SCREENSHOT", True, "Screenshot requested"))
            except Exception as e:
                results.append(ActionResult(cmd, False, f"{cmd} failed: {e}"))

    return results, pending_risky
