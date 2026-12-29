"""JSON 持久化。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_STORE: dict[str, Any] = {"users": {}, "jobs": {}, "next_user": 1, "next_job": 1}
STORE_SCHEMA = 2


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.save(DEFAULT_STORE.copy())

    def load(self) -> dict[str, Any]:
        with self.path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        if raw.get("schema") != STORE_SCHEMA or "payload" not in raw:
            raise ValueError("store schema mismatch")
        data = raw["payload"]
        for key, value in DEFAULT_STORE.items():
            data.setdefault(key, value if not isinstance(value, dict) else dict(value))
        return data

    def save(self, data: dict[str, Any]) -> None:
        tmp = self.path.with_suffix(".tmp")
        envelope = {"schema": STORE_SCHEMA, "payload": data}
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(envelope, fh, ensure_ascii=False, indent=2)
        tmp.replace(self.path)
