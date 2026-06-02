"""
ui/widget.py — Sir's main widget UI
Black & white theme. Always on top. Clean and minimal.
"""

import tkinter as tk
from tkinter import scrolledtext
import threading
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import THEME, ASSISTANT_NAME, USER_NAME, WIDGET_W, WIDGET_H, WIDGET_X, WIDGET_Y, WIDGET_OPACITY
from core.brain import chat, write_research_report, save_and_open_report, vision, build_messages, needs_search, ollama_running, pick_best_model, set_active_model, expand_prompt, is_prompt_expansion, extract_rough_prompt
from core.executor import parse_and_execute
from core.monitor import PCMonitor
from core.screen import capture
from core.search import search, deep_search, format_for_ai, extract_query, is_domain, fetch_domain
from tasks.chains import match_chain, list_chains


def is_research_task(text: str) -> bool:
    """Detect if user wants research written to a file."""
    text = text.lower()
    has_research = any(w in text for w in ["research", "reserch", "resarch", "find out", "look up", "search", "google"])
    has_file     = any(w in text for w in ["file", "write", "save", "document", "txt", "findings", "notes"])
    return has_research and has_file


class SirWidget:
    def __init__(self):
        self.root           = tk.Tk()
        self.history        = []
        self.monitor        = PCMonitor(on_warn=self._on_system_warn)
        self._busy          = False
        self._pending_risky = []

        self._build_ui()
        self.monitor.start()
        self.root.after(1000, self._update_stats)
        self.root.mainloop()

    def _build_ui(self):
        r = self.root
        T = THEME

        r.title(ASSISTANT_NAME)
        r.geometry(f"{WIDGET_W}x{WIDGET_H}+{WIDGET_X}+{WIDGET_Y}")
        r.attributes("-topmost", True)
        r.attributes("-alpha", WIDGET_OPACITY)
        r.configure(bg=T["bg"])
        r.resizable(True, True)

        # Top bar
        topbar = tk.Frame(r, bg=T["bg"], height=38)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        tk.Label(topbar, text="S I R",
                 font=T["font_title"], fg=T["accent"], bg=T["bg"]
                 ).pack(side="left", padx=14, pady=8)

        self.status_dot = tk.Label(topbar, text="●",
                                   font=("Arial", 10), fg=T["ok_color"], bg=T["bg"])
        self.status_dot.pack(side="right", padx=10)

        self.stats_label = tk.Label(topbar, text="",
                                    font=T["font_small"], fg=T["text_dim"], bg=T["bg"])
        self.stats_label.pack(side="right", padx=6)

        tk.Frame(r, bg="#222222", height=1).pack(fill="x", side="top")

        # Bottom section packed upward
        tk.Button(r, text="Send  ↵",
                  font=T["font_bold"],
                  bg="#1a1a1a", fg=T["accent"],
                  activebackground="#333", activeforeground="#fff",
                  relief="flat", cursor="hand2", pady=6,
                  command=self._send
                  ).pack(fill="x", padx=8, pady=(0, 8), side="bottom")

        input_wrap = tk.Frame(r, bg=T["bg3"], pady=2)
        input_wrap.pack(fill="x", padx=8, pady=(0, 4), side="bottom")

        self.entry = tk.Text(
            input_wrap, height=3,
            font=T["font_main"],
            bg=T["bg3"], fg=T["text"],
            insertbackground=T["accent"],
            relief="flat", wrap=tk.WORD
        )
        self.entry.pack(fill="x", padx=6, pady=4)
        self.entry.bind("<Return>",       self._on_enter)
        self.entry.bind("<Shift-Return>", lambda e: None)

        # Permission bar
        self.perm_frame = tk.Frame(r, bg="#1a0000")
        self.perm_label = tk.Label(self.perm_frame, text="",
                                   font=T["font_main"], fg="#ff4444", bg="#1a0000",
                                   wraplength=360, justify="left", anchor="w")
        self.perm_label.pack(fill="x", padx=10, pady=(6, 2))

        perm_btn_row = tk.Frame(self.perm_frame, bg="#1a0000")
        perm_btn_row.pack(fill="x", padx=10, pady=(0, 6))

        tk.Button(perm_btn_row, text="   ✓  Allow   ",
                  font=T["font_bold"], bg="#003300", fg="#00ff00",
                  activebackground="#005500", relief="flat", cursor="hand2", pady=6,
                  command=self._allow_risky).pack(side="left", padx=(0, 10))

        tk.Button(perm_btn_row, text="   ✗  Deny   ",
                  font=T["font_bold"], bg="#330000", fg="#ff4444",
                  activebackground="#550000", relief="flat", cursor="hand2", pady=6,
                  command=self._deny_risky).pack(side="left")

        # Quick buttons
        qbar = tk.Frame(r, bg=T["bg2"])
        qbar.pack(fill="x", side="bottom")

        qbtn = dict(font=T["font_small"], relief="flat",
                    cursor="hand2", padx=8, pady=5, bd=0, bg=T["bg2"])

        tk.Button(qbar, text="📸 Screen", fg=T["text_dim"],
                  command=self._look_at_screen, **qbtn).pack(side="left")
        tk.Button(qbar, text="⚡ Chains", fg=T["text_dim"],
                  command=self._show_chains, **qbtn).pack(side="left")
        tk.Button(qbar, text="📊 Stats", fg=T["text_dim"],
                  command=self._show_stats, **qbtn).pack(side="left")
        tk.Button(qbar, text="🗑 Clear", fg=T["text_dim"],
                  command=self._clear, **qbtn).pack(side="right")

        tk.Frame(r, bg="#222222", height=1).pack(fill="x", side="bottom")

        # Chat area
        self.chat = scrolledtext.ScrolledText(
            r, wrap=tk.WORD, font=T["font_main"],
            bg=T["bg"], fg=T["text"],
            insertbackground=T["accent"],
            relief="flat", borderwidth=0, state="disabled",
            selectbackground="#333", selectforeground="#fff"
        )
        self.chat.pack(fill="both", expand=True, padx=10, pady=(8, 4))

        self.chat.tag_config("you",    foreground=T["user_color"],  font=T["font_bold"])
        self.chat.tag_config("sir",    foreground=T["sir_color"],   font=T["font_bold"])
        self.chat.tag_config("msg",    foreground=T["text"])
        self.chat.tag_config("action", foreground=T["action_color"], font=T["font_small"])
        self.chat.tag_config("warn",   foreground=T["warn_color"],  font=T["font_bold"])
        self.chat.tag_config("dim",    foreground=T["text_dim"])
        self.chat.tag_config("chain",  foreground=T["accent2"],     font=T["font_bold"])
        self.chat.tag_config("search", foreground="#888888",        font=T["font_small"])

        # Pick best model at startup
        chosen_model = pick_best_model()
        set_active_model(chosen_model)

        self._append("dim",
                     f"{ASSISTANT_NAME} v2 [research build] is online, {USER_NAME}.\n"
                     f"Model: {chosen_model}\n"
                     f"Type anything, use a keyword like 'work mode', or press 📸 to analyse your screen.\n"
                     f"Emergency stop: move mouse to top-left corner.\n\n")

    # ── UI Helpers ────────────────────────────────────────────────────────────

    def _append(self, tag, text):
        self.chat.configure(state="normal")
        self.chat.insert(tk.END, text, tag)
        self.chat.see(tk.END)
        self.chat.configure(state="disabled")

    def _set_busy(self, busy):
        self._busy = busy
        self.status_dot.configure(fg="#888888" if busy else THEME["ok_color"])

    def _update_stats(self):
        self.stats_label.configure(text=self.monitor.status_line())
        self.root.after(3000, self._update_stats)

    def _on_system_warn(self, msg):
        self.root.after(0, lambda: self._append("warn", f"\n⚠ {msg}\n\n"))

    def _clear(self):
        self.chat.configure(state="normal")
        self.chat.delete("1.0", tk.END)
        self.chat.configure(state="disabled")
        self.history = []
        self._append("dim", "Conversation cleared.\n\n")

    def _on_enter(self, event):
        if not (event.state & 0x1):
            self._send()
            return "break"

    def _show_chains(self):
        self._append("chain", "⚡ Task Chains:\n")
        self._append("action", list_chains() + "\n\n")

    def _show_stats(self):
        procs = self.monitor.top_processes(5)
        self._append("chain", "📊 Top Processes:\n")
        for p in procs:
            name = p.get("name", "?")
            cpu  = p.get("cpu_percent", 0)
            mem  = p.get("memory_percent", 0)
            self._append("action", f"  {name:<30} CPU {cpu:.1f}%  RAM {mem:.1f}%\n")
        self._append("msg", "\n")

    # ── Permission system ─────────────────────────────────────────────────────

    def _request_permission(self, reason, pending):
        self._pending_risky = pending
        self.perm_label.configure(text=f"⚠  Permission needed: {reason}")
        self.perm_frame.pack(fill="x", padx=8, pady=(4, 0),
                             side="bottom", before=self.entry.master)

    def _allow_risky(self):
        self.perm_frame.pack_forget()
        self._append("action", "✓ Permission granted\n")
        for cmd, match in self._pending_risky:
            results, _ = parse_and_execute(match.group(0), permission_granted=True)
            for r in results:
                self._append("action", str(r) + "\n")
        self._pending_risky = []
        self._append("msg", "\n")

    def _deny_risky(self):
        self.perm_frame.pack_forget()
        self._append("warn", "✗ Action denied.\n\n")
        self._pending_risky = []

    # ── Core logic ────────────────────────────────────────────────────────────

    def _send(self):
        text = self.entry.get("1.0", tk.END).strip()
        if not text or self._busy:
            return
        self.entry.delete("1.0", tk.END)
        self._append("you", f"{USER_NAME}: ")
        self._append("msg", text + "\n\n")

        # 1. Keyword chain — instant, no AI
        chain_name, chain_cmds = match_chain(text)
        if chain_cmds:
            threading.Thread(target=self._run_chain,
                             args=(chain_name, chain_cmds), daemon=True).start()
            return

        # 2. Research + write to file — handled directly in Python
        if is_research_task(text):
            self.history.append({"role": "user", "content": text})
            threading.Thread(target=self._run_research, args=(text,), daemon=True).start()
            return

        # 3. Normal AI reply
        self.history.append({"role": "user", "content": text})
        threading.Thread(target=self._get_reply, args=(text,), daemon=True).start()

    def _run_research(self, user_text: str):
        """Full research pipeline: search → AI writes report → save → open."""
        self._set_busy(True)
        if not ollama_running():
            self._append("warn", "⚠ Ollama is not running!\nOpen a terminal and run: ollama serve\n\n")
            self._set_busy(False)
            return
        try:
            # Step 1: Extract topic
            query = extract_query(user_text)

            # Auto-expand the research intent
            self._append("search", "✨ Expanding research intent...\n")
            expanded = expand_prompt(user_text)
            self._append("dim", f"→ {expanded[:120]}...\n\n" if len(expanded) > 120 else f"→ {expanded}\n\n")

            self._append("search", f"🔍 Searching web for: \"{query}\"\n")

            # Step 2: If query is a domain, fetch it directly first
            page_contents = {}
            if is_domain(query):
                self._append("search", f"   visiting {query} directly...\n")
                domain_data = fetch_domain(query)
                if domain_data["success"]:
                    page_contents[domain_data["url"]] = {
                        "title":   domain_data["title"],
                        "content": domain_data["content"]
                    }
                    self._append("search", f"✓ Fetched {query} directly\n")

            # Also do web search for additional context
            self._append("search", "   searching web...\n")
            results, extra_pages = deep_search(query, max_results=4, fetch_pages=1)
            page_contents.update(extra_pages)
            search_context = format_for_ai(query, results, page_contents)
            pages_fetched = len(page_contents)
            self._append("search", f"✓ {len(results)} results · {pages_fetched} pages read — writing report...\n\n")

            # Step 3: AI writes ONLY the report content (no commands)
            report_content = write_research_report(query, search_context)

            # Step 4: Python saves the file and opens it directly
            filepath, success, error = save_and_open_report(query, report_content)

            if success:
                self._append("sir", f"{ASSISTANT_NAME}: ")
                self._append("msg",
                    f"Done, {USER_NAME}. I've researched \"{query}\", written the findings, "
                    f"and opened the file for you.\n\n")
                self._append("action", f"✓ Saved to: {filepath}\n")
                self._append("action", f"✓ File opened\n\n")
                self.history.append({"role": "assistant",
                                     "content": f"Research on '{query}' saved to {filepath} and opened."})
            else:
                self._append("warn", f"⚠ Could not save file: {error}\n\n")

        except Exception as e:
            self._append("warn", f"⚠ Research error: {e}\n\n")
        finally:
            self._set_busy(False)

    def _run_chain(self, name, commands):
        self._set_busy(True)
        self._append("chain", f"⚡ Running chain: \"{name}\"\n")
        results, pending = parse_and_execute("\n".join(commands))
        for r in results:
            self._append("warn" if not r.success else "action", str(r) + "\n")
        if pending:
            self.root.after(0, lambda: self._request_permission(
                "Chain contains risky actions", pending))
        self._append("msg", "\n")
        self._set_busy(False)

    def _look_at_screen(self):
        self._append("dim", "📸 Capturing screen...\n")
        threading.Thread(target=self._run_vision, daemon=True).start()

    def _run_vision(self):
        self._set_busy(True)
        try:
            img = capture()
            self._append("dim", "🔍 Analysing...\n\n")
            reply = vision(img,
                "Describe this screen concisely. What apps are open? "
                "What is the user doing? Any important info visible?")
            self._append("sir", f"{ASSISTANT_NAME}: ")
            self._append("msg", reply + "\n\n")
            self.history.append({"role": "assistant", "content": reply})
        except Exception as e:
            self._append("warn", f"⚠ {e}\n\n")
        finally:
            self._set_busy(False)

    def _get_reply(self, user_text: str):
        self._set_busy(True)
        try:
            # Auto-expand the prompt before sending to AI
            self._append("search", "✨ Expanding your prompt...\n")
            expanded_text = expand_prompt(user_text)
            self._append("dim", f"→ {expanded_text[:120]}...\n\n" if len(expanded_text) > 120 else f"→ {expanded_text}\n\n")

            # Use expanded prompt for AI, keep original in history display
            self.history[-1]["content"] = expanded_text
            messages = build_messages(self.history)
            reply = chat(messages)
            self.history.append({"role": "assistant", "content": reply})

            clean = re.sub(r"\[[A-Z_]+[^\]]*\]", "", reply).strip()
            self._append("sir", f"{ASSISTANT_NAME}: ")
            self._append("msg", clean + "\n\n")

            results, pending = parse_and_execute(reply)
            for r in results:
                self._append("warn" if (r.risky or not r.success) else "action", str(r) + "\n")
            if results:
                self._append("msg", "\n")
            if pending:
                reasons = [f"execute {cmd}" for cmd, m in pending]
                self.root.after(0, lambda: self._request_permission(
                    ", ".join(reasons), pending))
        except Exception as e:
            self._append("warn", f"⚠ Error: {e}\n\n")
        finally:
            self._set_busy(False)
