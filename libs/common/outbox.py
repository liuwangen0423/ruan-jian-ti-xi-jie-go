from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class JsonlOutbox:
    """Tiny file-backed outbox used to demonstrate edge offline buffering."""

    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def append(self, topic: str, event: dict[str, Any]) -> None:
        with self._lock:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"topic": topic, "event": event}, ensure_ascii=False) + "\n")

    def drain(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            if not self.path.exists():
                return []
            lines = self.path.read_text(encoding="utf-8").splitlines()
            selected = lines[:limit]
            remaining = lines[limit:]
            self.path.write_text("\n".join(remaining) + ("\n" if remaining else ""), encoding="utf-8")
        items = []
        for line in selected:
            if not line.strip():
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return items

    def requeue_front(self, items: list[dict[str, Any]]) -> None:
        if not items:
            return
        with self._lock:
            existing = self.path.read_text(encoding="utf-8") if self.path.exists() else ""
            prefix = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items)
            self.path.write_text(prefix + existing, encoding="utf-8")

    def pending_count(self) -> int:
        with self._lock:
            if not self.path.exists():
                return 0
            return sum(1 for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip())
