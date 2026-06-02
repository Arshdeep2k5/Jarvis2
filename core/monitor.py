"""
core/monitor.py — Real-time PC health monitor
Tracks CPU, RAM, and warns Sir when things get heavy.
"""

import psutil
import threading
import time

class PCMonitor:
    def __init__(self, on_warn=None):
        self.on_warn     = on_warn   # callback when resources spike
        self._running    = False
        self._thread     = None
        self.cpu         = 0.0
        self.ram         = 0.0
        self.ram_total   = psutil.virtual_memory().total // (1024**3)
        self._warn_cooldown = 0      # avoid spamming warnings

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _loop(self):
        while self._running:
            self.cpu = psutil.cpu_percent(interval=2)
            self.ram = psutil.virtual_memory().percent

            # Warn if things are critically high
            if self._warn_cooldown <= 0:
                if self.cpu > 90:
                    if self.on_warn:
                        self.on_warn(f"CPU at {self.cpu:.0f}% — Sir can kill background processes if needed.")
                    self._warn_cooldown = 30
                elif self.ram > 88:
                    if self.on_warn:
                        self.on_warn(f"RAM at {self.ram:.0f}% ({self.ram_used():.1f} GB used) — consider closing some apps.")
                    self._warn_cooldown = 30

            self._warn_cooldown -= 1
            time.sleep(3)

    def ram_used(self) -> float:
        return psutil.virtual_memory().used / (1024**3)

    def status_line(self) -> str:
        return f"CPU {self.cpu:.0f}%  ·  RAM {self.ram:.0f}%  ·  {self.ram_used():.1f}/{self.ram_total} GB"

    def top_processes(self, n: int = 5) -> list[dict]:
        procs = []
        for p in psutil.process_iter(["name", "cpu_percent", "memory_percent"]):
            try:
                procs.append(p.info)
            except Exception:
                pass
        procs.sort(key=lambda x: x.get("cpu_percent", 0), reverse=True)
        return procs[:n]
