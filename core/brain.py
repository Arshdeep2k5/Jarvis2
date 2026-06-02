"""
core/brain.py — Sir's AI brain
"""

import json
import requests
import os
from config import OLLAMA_URL, CHAT_MODEL, VISION_MODEL, ASSISTANT_NAME, USER_NAME

# Global active model — set at startup by pick_best_model()
ACTIVE_MODEL = None

def ollama_running() -> bool:
    """Check if Ollama is running."""
    try:
        r = requests.get("http://localhost:11434", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


def get_installed_models() -> list:
    """Get list of models installed in Ollama."""
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        data = r.json()
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return []


def pick_best_model() -> str:
    """
    Automatically pick the best model based on available RAM.
    Priority: smarter models first, but only if RAM allows.
    """
    import psutil

    available_ram_gb = psutil.virtual_memory().available / (1024 ** 3)
    installed = get_installed_models()

    # Model preference order: smartest first
    # Format: (model_name, min_ram_gb_needed)
    preferences = [
        ("qwen3:8b",         7.0),
        ("llama3.1:8b",      7.0),
        ("llama3.2:latest",  3.5),
        ("phi3.5:latest",    3.0),
        ("phi3:latest",      3.0),
        ("tinyllama:latest", 2.0),
    ]

    for model_name, min_ram in preferences:
        is_installed = any(m == model_name for m in installed)
        if is_installed and available_ram_gb >= min_ram:
            return model_name

    # Fallback: just use first installed model
    if installed:
        return installed[0]

    return CHAT_MODEL  # config fallback


def set_active_model(model: str):
    """Set the globally active model."""
    global ACTIVE_MODEL
    ACTIVE_MODEL = model


def get_active_model() -> str:
    """Get current active model, falling back to config."""
    return ACTIVE_MODEL if ACTIVE_MODEL else CHAT_MODEL


SYSTEM_PROMPT = f"""You are {ASSISTANT_NAME}, a highly intelligent personal AI assistant on {USER_NAME}'s Windows laptop.
You are calm, precise, and proactive. You speak like a butler — formal but warm.

━━ COMMANDS ━━
[APP_OPEN name]
[APP_CLOSE name]
[FILE_OPEN path]
[FILE_CREATE path|content]
[FILE_DELETE path]
[FOLDER_CREATE path]
[FOLDER_OPEN path]
[BROWSER_OPEN url]
[BROWSER_SEARCH query]
[CLICK x,y]
[TYPE text]
[KEY keys]
[CMD command]
[SPOTIFY_PLAY query]
[SPOTIFY_PAUSE]
[SPOTIFY_VOLUME n]
[PC_PERFORMANCE]
[PC_BALANCED]
[PC_KILL process]
[NOTIFY title|message]
[PERMISSION_REQUEST reason]
[SCREENSHOT]

━━ RULES ━━
1. Be brief and direct. Address user as "{USER_NAME}".
2. Always use full Windows paths like C:\\Users\\arshd\\Desktop\\file.txt
3. No spaces in filenames — use underscores.
4. For browser/delete actions, use [PERMISSION_REQUEST reason] first.
5. Never type into the user's input box. Never use [TYPE] unless explicitly asked to type somewhere.
"""


RESEARCH_PROMPT = """You are a research assistant. Using the web search results below, write a detailed, 
well-structured research report on the topic. Include headings, key facts, and thorough explanations.
If the search results are limited or the topic is unknown, say so honestly and only write what the results actually contain. Do not invent or hallucinate information. Output ONLY the report text — no commands, no preamble, just the report content.

TOPIC: {topic}

WEB SEARCH RESULTS:
{search_context}

Write the full report now:"""


def chat(messages: list, model: str = None) -> str:
    if model is None: model = get_active_model()
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": model, "messages": messages, "stream": True},
            stream=True, timeout=180
        )
        resp.raise_for_status()
        result = ""
        for line in resp.iter_lines():
            if line:
                data = json.loads(line)
                result += data.get("message", {}).get("content", "")
                if data.get("done"):
                    break
        return result.strip()
    except requests.exceptions.ConnectionError:
        import subprocess
        try:
            subprocess.Popen(
                'start cmd /K "echo Starting Ollama... && ollama serve"',
                shell=True
            )
        except Exception:
            pass
        return f"[NOTIFY Ollama Offline|Ollama is not running. A terminal has opened - wait for it to start then try again.]"
    except requests.exceptions.HTTPError as e:
        if "404" in str(e):
            return f"[NOTIFY Model Missing|Run in terminal: ollama pull {CHAT_MODEL}]"
        return f"[NOTIFY HTTP Error|{e}]"
    except Exception as e:
        return f"[NOTIFY Error|{e}]"


def write_research_report(topic: str, search_context: str, model: str = None) -> str:
    if model is None: model = get_active_model()
    """Ask AI to write ONLY the report content. Retries once if Ollama is unresponsive."""
    # Trim context to avoid overflowing llama3.2 context window (4096 tokens ~= 3000 chars safe limit)
    search_context = search_context[:6000]
    import subprocess, time
    prompt = RESEARCH_PROMPT.format(topic=topic, search_context=search_context)
    messages = [{"role": "user", "content": prompt}]

    for attempt in range(2):
        try:
            resp = requests.post(
                OLLAMA_URL,
                json={"model": model, "messages": messages, "stream": True},
                stream=True, timeout=180
            )
            resp.raise_for_status()
            result = ""
            for line in resp.iter_lines():
                if line:
                    data = json.loads(line)
                    result += data.get("message", {}).get("content", "")
                    if data.get("done"):
                        break
            return result.strip()
        except requests.exceptions.ConnectionError:
            if attempt == 0:
                # Genuine connection failure — open terminal to restart
                try:
                    subprocess.Popen(
                        'start cmd /K "echo Starting Ollama... && ollama serve"',
                        shell=True
                    )
                    time.sleep(5)
                except Exception:
                    pass
            else:
                return "Ollama is still not reachable. Check the terminal window that opened."
        except requests.exceptions.HTTPError as e:
            # 404 = model not found, not a connection issue
            if "404" in str(e):
                return (
                    f"Model '{model}' not found in Ollama.\n"
                    f"Please run in terminal: ollama pull {model}"
                )
            return f"Ollama HTTP error: {e}"
        except Exception as e:
            return f"Research failed: {e}"
    return "Unknown error in write_research_report"


def save_and_open_report(topic: str, content: str) -> tuple:
    """Save report to desktop and open it. Returns (filepath, success, error)."""
    try:
        safe_name = topic.strip().lower().replace(" ", "_").replace("/", "_").replace("\\", "_")[:40]
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        filepath = os.path.join(desktop, f"{safe_name}.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"Research Report: {topic.title()}\n")
            f.write("=" * 60 + "\n\n")
            f.write(content)
        os.startfile(filepath)
        return filepath, True, None
    except Exception as e:
        return None, False, str(e)


def expand_prompt(rough_prompt: str) -> str:
    """
    Take a rough prompt idea and expand it into a detailed, well-structured prompt.
    """
    model = get_active_model()
    messages = [{
        "role": "user",
        "content": (
            f"You are an expert prompt engineer. The user has given you a rough idea for a prompt.\n"
            f"Your job is to expand it into a detailed, clear, well-structured prompt that will get "
            f"the best possible results from an AI.\n\n"
            f"Rules:\n"
            f"- Keep the user's original intent\n"
            f"- Add context, constraints, format instructions, and examples where helpful\n"
            f"- Make it specific and actionable\n"
            f"- Output ONLY the expanded prompt — no explanation, no preamble\n\n"
            f"Rough idea: {rough_prompt}\n\n"
            f"Expanded prompt:"
        )
    }]
    try:
        resp = requests.post(
            "http://localhost:11434/api/chat",
            json={"model": model, "messages": messages, "stream": True},
            stream=True, timeout=120
        )
        resp.raise_for_status()
        result = ""
        for line in resp.iter_lines():
            if line:
                data = json.loads(line)
                result += data.get("message", {}).get("content", "")
                if data.get("done"):
                    break
        return result.strip()
    except Exception as e:
        return f"Prompt expansion failed: {e}"


def is_prompt_expansion(text: str) -> bool:
    """Detect if user wants a prompt expanded."""
    text = text.lower()
    triggers = [
        "expand this prompt", "expand prompt", "elaborate this prompt",
        "make this prompt better", "improve this prompt",
        "turn this into a prompt", "make a prompt for",
        "write a prompt for", "create a prompt for",
        "prompt for", "expand:", "prompt:"
    ]
    return any(t in text for t in triggers)


def extract_rough_prompt(text: str) -> str:
    """Extract the rough prompt idea from user message."""
    text_lower = text.lower()
    remove = [
        "expand this prompt", "expand prompt", "elaborate this prompt",
        "make this prompt better", "improve this prompt",
        "turn this into a prompt", "make a prompt for",
        "write a prompt for", "create a prompt for",
        "prompt for", "expand:", "prompt:", "sir",
    ]
    for phrase in sorted(remove, key=len, reverse=True):
        text_lower = text_lower.replace(phrase, " ")
    # Use original case for the actual content
    # Find what's left after removing trigger phrases
    result = " ".join(text_lower.split()).strip(" ,.")
    return result if result else text


def needs_search(text: str) -> bool:
    triggers = [
        "research", "search", "look up", "find out", "google",
        "what is", "who is", "latest", "news", "current",
        "how to", "explain", "tell me about", "information on",
        "facts about", "types of", "list of"
    ]
    return any(t in text.lower() for t in triggers)


def vision(image_b64: str, prompt: str) -> str:
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={
                "model": VISION_MODEL,
                "messages": [{"role": "user", "content": prompt, "images": [image_b64]}],
                "stream": False
            },
            timeout=120
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"].strip()
    except requests.exceptions.ConnectionError:
        return "Ollama is not running. Please start it with: ollama serve"
    except Exception as e:
        return f"Vision error: {e}"


def build_messages(history: list, system: str = SYSTEM_PROMPT) -> list:
    return [{"role": "system", "content": system}] + history
