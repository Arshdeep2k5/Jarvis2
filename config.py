# ── SIR CONFIGURATION ────────────────────────────────────────────────────────
# Central config. Edit this file to customise Sir's behaviour.

ASSISTANT_NAME  = "Sir"
USER_NAME       = "Arshdeep"

# ── AI Models (Ollama) ────────────────────────────────────────────────────────
OLLAMA_URL      = "http://localhost:11434/api/chat"
CHAT_MODEL      = "llama3.2"    # ollama pull llama3.2
VISION_MODEL    = "moondream"   # ollama pull moondream

# ── Widget ────────────────────────────────────────────────────────────────────
WIDGET_W        = 400
WIDGET_H        = 580
WIDGET_X        = 30
WIDGET_Y        = 60
WIDGET_OPACITY  = 0.97

# ── Theme: Black & White ──────────────────────────────────────────────────────
THEME = {
    "bg":           "#080808",   # near black background
    "bg2":          "#141414",   # slightly lighter panels
    "bg3":          "#1e1e1e",   # input box
    "text":         "#ffffff",   # primary text
    "text_dim":     "#888888",   # dimmed text
    "accent":       "#ffffff",   # white accent
    "accent2":      "#cccccc",   # soft grey
    "user_color":   "#ffffff",   # your messages
    "sir_color":    "#ffffff",   # Sir's messages
    "action_color": "#bbbbbb",   # action confirmations
    "warn_color":   "#ff4444",   # warnings / risky actions
    "ok_color":     "#ffffff",   # success
    "font_main":    ("Consolas", 9),
    "font_bold":    ("Consolas", 9, "bold"),
    "font_title":   ("Consolas", 13, "bold"),
    "font_small":   ("Consolas", 7),
}

# ── Permission System ─────────────────────────────────────────────────────────
# Actions that ALWAYS require your confirmation before executing
RISKY_ACTIONS = [
    "internet",     # browsing / fetching URLs
    "whatsapp",     # sending messages or calls
    "delete",       # deleting files
    "payment",      # anything financial
    "email",        # sending emails
    "download",     # downloading files
    "install",      # installing software
]

# ── App Paths (auto-detected, override if needed) ─────────────────────────────
APP_PATHS = {
    "chrome":    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge":      r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "whatsapp":  r"C:\Users\{user}\AppData\Local\WhatsApp\WhatsApp.exe",
    "vscode":    r"C:\Users\{user}\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "spotify":   r"C:\Users\{user}\AppData\Roaming\Spotify\Spotify.exe",
    "word":      r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
    "excel":     r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
    "notepad":   r"C:\Windows\System32\notepad.exe",
    "explorer":  r"C:\Windows\explorer.exe",
    "taskmgr":   r"C:\Windows\System32\Taskmgr.exe",
}
