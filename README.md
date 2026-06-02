# 🤖 S.I.R. (Jarvis 2) — Personal AI Desktop Assistant
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLMs-orange.svg)](https://ollama.com/)

**S.I.R. (System Integrated Response / Jarvis 2)** is a lightweight, local, and completely free AI-powered desktop assistant built for Windows. It acts as an autonomous handler that runs locally on your PC, integrating natural language understanding with powerful OS-level execution capabilities.

With a black-and-white minimalist Consolas UI, S.I.R. can interact with you, execute key macros/task chains, view your screen using vision models, monitor system performance, and perform automation tasks—all while keeping your data private and asking for permissions on risky actions.

---

## 🌟 Key Features

### 💬 Natural Conversation (Fully Local)
* powered by local LLMs via Ollama.
* Remembers conversation history and context.
* Speak or type normally: S.I.R. will interpret your intent and call internal toolchains.

### ⚡ Instant Keyword Task Chains
Trigger instant complex automation routines without LLM latency using simple pre-configured trigger words:
* **Work Mode**: Launch VS Code + Chrome, close distractions (Spotify), max out power limits.
* **Chill Mode**: Open Spotify, start playing a lo-fi playlist, set balanced power.
* **Meeting Mode**: Pause media playback, open web browser, activate high performance.
* **Focus Mode**: Lock down environment to just VS Code; terminate Chrome/Spotify.
* **Clean Up**: Instantly terminate heavy background processes.

### 🗂 OS & App Control
* Automatically opens, controls, and closes target applications: Google Chrome, VS Code, Spotify, WhatsApp, MS Word/Excel, Notepad, Calculator, Paint, and Command Prompt/PowerShell.
* Runs native CLI commands and controls files (creation, deletion, opening directories).
* Direct simulation of keyboard/mouse inputs (clicking, typing, sending keystrokes).

### 📸 Screen Vision
* Equipped with OCR and visual parsing. Press the **"📸 Screen"** button or ask the assistant, and it will capture your active window, process it using a vision LLM, and answer questions or describe what is currently shown.

### 🔒 Interactive Permission System
* Security first: Actions categorized as risky (e.g., executing arbitrary command line statements, modifying folders/files, internet calls) trigger a visual pop-up asking you to **Allow** or **Deny** before execution.

### 📊 System Telemetry & Monitor
* Real-time tracking of CPU and RAM usage displayed cleanly on the application top-bar.
* Automatically issues warnings when system resource utilization crosses dangerous thresholds (e.g., > 90%).

---

## 🛠 Project Structure

```
Jarvis2/
├── sir.py               # Application entry point (runs the UI widget)
├── config.py            # Central settings, paths, custom models, and theme parameters
├── requirements.txt     # Python dependencies
├── core/
│   ├── brain.py         # AI interface communicating with local Ollama APIs
│   ├── executor.py      # Parses & executes internal command sets (App, CLI, Mouse/KB)
│   ├── monitor.py       # Asynchronous system performance (CPU/RAM) tracking thread
│   ├── screen.py        # Screenshot capturing utilities
│   └── search.py        # Local and web search index tools
├── tasks/
│   └── chains.py        # Configuration and mapping of instant Task Chains
├── ui/
│   └── widget.py        # Desktop widget GUI constructed with Tkinter
└── data/
    └── custom_chains.json # User-saved dynamic task chains
```

---

## 🚀 Installation & Setup

### Prerequisites
1. **Windows OS** (Tested on Windows 10/11)
2. **Python 3.8+**
3. **Display Scaling**: For best results with mouse-clicking automation, set your Windows display scaling to 100%.

### 1. Download & Start Ollama
1. Go to [ollama.com](https://ollama.com/) and download the Windows installer.
2. Install Ollama and run it.
3. Open a terminal and download the recommended chat and vision models:
   ```bash
   # Intelligent, lightweight chat models
   ollama pull llama3.2
   
   # Vision model for screenshot interpretation
   ollama pull moondream
   ```

### 2. Clone and Install Dependencies
1. Clone this repository:
   ```bash
   git clone https://github.com/Arshdeep2k5/Jarvis2.git
   cd Jarvis2
   ```
2. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

### 3. Running S.I.R.
1. Make sure Ollama is running (`ollama serve`).
2. Run the entrypoint script:
   ```bash
   python sir.py
   ```

---

## ⚙️ Configuration & Customization

### Central Configuration (`config.py`)
You can adjust general settings, target models, app paths, and theme elements inside [config.py](file:///D:/JARVIS2/config.py):
* `OLLAMA_URL`: Connection API URL for Ollama.
* `CHAT_MODEL` / `VISION_MODEL`: Default fallback models to fetch.
* `RISKY_ACTIONS`: Define what actions require explicit user permission dialogs.
* `APP_PATHS`: Absolute executables dictionary to map command-line triggers. Adjust these to point to your program paths.

### Adding Custom Task Chains (`tasks/chains.py`)
Task chains execute sequentially. You can define new ones in `DEFAULT_CHAINS` inside [tasks/chains.py](file:///D:/JARVIS2/tasks/chains.py):
```python
"gym mode": [
    "[SPOTIFY_PLAY workout playlist]",
    "[APP_CLOSE vscode]",
    "[NOTIFY Gym Mode|Get after it.]",
]
```

### 🚨 Fail-safe & Emergency Stop
* If S.I.R. is taking control of your mouse and executing actions, you can instantly abort all automated events by moving your mouse cursor to the **top-left corner** of your primary monitor. PyAutoGUI's `FAILSAFE` is active and will immediately raise an exception to stop execution.

---

## 📄 License
This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
