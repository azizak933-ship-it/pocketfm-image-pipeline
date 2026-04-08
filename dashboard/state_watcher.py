"""
File-based state watcher — polls state.json and tails audit.log.

Used when the dashboard runs separately from the pipeline process.
Also serves as a backup when running in-process.
"""

import asyncio
import json
from pathlib import Path

from dashboard.event_bus import bus

STATE_FILE = Path("data/state.json")
AUDIT_FILE = Path("data/audit.log")


class StateWatcher:
    def __init__(self, poll_interval: float = 0.5):
        self.poll_interval = poll_interval
        self._last_state_mtime: float = 0
        self._audit_position: int = 0
        self._running = False

    async def start(self):
        self._running = True
        # Seek to end of audit log on startup (only emit new events)
        if AUDIT_FILE.exists():
            self._audit_position = AUDIT_FILE.stat().st_size
        await self._poll_loop()

    async def stop(self):
        self._running = False

    async def _poll_loop(self):
        while self._running:
            try:
                self._check_state()
                self._tail_audit()
            except Exception:
                pass  # Don't crash the watcher on transient errors
            await asyncio.sleep(self.poll_interval)

    def _check_state(self):
        if not STATE_FILE.exists():
            return
        mtime = STATE_FILE.stat().st_mtime
        if mtime <= self._last_state_mtime:
            return
        self._last_state_mtime = mtime
        try:
            data = json.loads(STATE_FILE.read_text())
            bus.emit({"type": "state_update", "data": data})
        except (json.JSONDecodeError, OSError):
            pass

    def _tail_audit(self):
        if not AUDIT_FILE.exists():
            return
        size = AUDIT_FILE.stat().st_size
        if size <= self._audit_position:
            return
        try:
            with open(AUDIT_FILE, "r") as f:
                f.seek(self._audit_position)
                new_lines = f.read()
                self._audit_position = f.tell()
            for line in new_lines.strip().split("\n"):
                if line.strip():
                    entry = json.loads(line)
                    bus.emit({"type": "audit_event", "data": entry})
        except (json.JSONDecodeError, OSError):
            pass

    def get_recent_audit(self, count: int = 50) -> list[dict]:
        """Read the last N audit entries from the log file."""
        if not AUDIT_FILE.exists():
            return []
        lines = AUDIT_FILE.read_text().strip().split("\n")
        entries = []
        for line in lines[-count:]:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        return entries
