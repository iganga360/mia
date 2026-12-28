"""Bounded Working Memory (short-term attention buffer) for Mia."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from mia.models import utc_now


@dataclass
class WorkingItem:
    """Single active slot in Mia's attention window."""

    role: str  # user | mia | device | reflection | context
    content: str
    salience: float = 0.5
    timestamp: datetime = field(default_factory=utc_now)
    metadata: dict[str, Any] = field(default_factory=dict)


class WorkingMemory:
    """Fixed-capacity FIFO + salience attention buffer inspired by human working memory."""

    def __init__(self, capacity: int = 12) -> None:
        self.capacity = max(4, capacity)
        self._items: deque[WorkingItem] = deque(maxlen=self.capacity)

    def push(
        self,
        role: str,
        content: str,
        salience: float = 0.5,
        metadata: dict[str, Any] | None = None,
    ) -> WorkingItem:
        item = WorkingItem(
            role=role,
            content=content,
            salience=max(0.0, min(1.0, salience)),
            metadata=metadata or {},
        )
        self._items.append(item)
        return item

    def recent(self, limit: int | None = None) -> list[WorkingItem]:
        items = list(self._items)
        return items[-limit:] if limit else items

    def top_salient(self, k: int = 5) -> list[WorkingItem]:
        return sorted(self._items, key=lambda x: x.salience, reverse=True)[:k]

    def summary_text(self, limit: int = 6) -> str:
        return "\n".join(f"[{item.role}] {item.content}" for item in self.recent(limit))

    def clear(self) -> None:
        self._items.clear()
