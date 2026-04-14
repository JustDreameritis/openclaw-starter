"""Persistent memory store for OpenClaw agents."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class Memory:
    """Persistent key-value store that survives across sessions."""

    def __init__(self, path: str = "state/memory.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, Any] = {}
        self._load()

    def _load(self):
        """Load state from disk."""
        if self.path.exists():
            try:
                with open(self.path, "r") as f:
                    self._data = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._data = {}

    def _save(self):
        """Save state to disk."""
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2, default=str)

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from memory."""
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a value in memory and persist."""
        self._data[key] = value
        self._data["_last_updated"] = datetime.now().isoformat()
        self._save()

    def delete(self, key: str) -> bool:
        """Delete a key from memory."""
        if key in self._data:
            del self._data[key]
            self._save()
            return True
        return False

    def increment(self, key: str, amount: int = 1) -> int:
        """Increment a numeric value."""
        current = self.get(key, 0)
        new_value = current + amount
        self.set(key, new_value)
        return new_value

    def append(self, key: str, value: Any) -> list:
        """Append to a list value."""
        current = self.get(key, [])
        if not isinstance(current, list):
            current = [current]
        current.append(value)
        self.set(key, current)
        return current

    def keys(self) -> list[str]:
        """Get all keys in memory."""
        return [k for k in self._data.keys() if not k.startswith("_")]

    def all(self) -> dict[str, Any]:
        """Get all data (excluding internal keys)."""
        return {k: v for k, v in self._data.items() if not k.startswith("_")}

    def clear(self) -> None:
        """Clear all data."""
        self._data = {}
        self._save()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._save()


class SessionMemory:
    """In-memory store for current session only."""

    def __init__(self):
        self._data: dict[str, Any] = {}
        self._created_at = datetime.now()

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value

    def clear(self) -> None:
        self._data = {}
