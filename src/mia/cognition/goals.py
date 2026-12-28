"""Persistent step-by-step goal tracker for Mia."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from mia.memory.store import MiaStore

_VALID_STATUS = {"pending", "in_progress", "done", "blocked"}


class GoalTracker:
    """Tracks multi-step user goals with explicit per-step status updates."""

    _STATE_KEY = "user_goals"

    def __init__(self, store: MiaStore) -> None:
        self.store = store

    def _load(self) -> list[dict[str, Any]]:
        raw = self.store.get_state(self._STATE_KEY)
        return raw if isinstance(raw, list) else []

    def _save(self, goals: list[dict[str, Any]]) -> None:
        self.store.set_state(self._STATE_KEY, goals[-40:])

    def list_goals(self) -> list[dict[str, Any]]:
        return self._load()

    def create_goal(self, title: str, steps: list[str], *, auto_skills: list[str] | None = None) -> dict[str, Any]:
        clean_title = title.strip()
        clean_steps = [s.strip() for s in steps if s.strip()]
        goal = {
            "id": f"goal_{uuid.uuid4().hex[:8]}",
            "title": clean_title,
            "steps": [
                {"title": s, "status": "in_progress" if i == 0 else "pending"}
                for i, s in enumerate(clean_steps)
            ],
            "auto_skills": list(auto_skills or []),
            "status": "in_progress" if clean_steps else "pending",
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        goals = self._load()
        goals.append(goal)
        self._save(goals)
        self.store.append_audit("goals", "goal_created", {"id": goal["id"], "title": clean_title, "steps": len(clean_steps)})
        return goal

    def update_step(self, goal_id: str, step_index: int, status: str) -> dict[str, Any] | None:
        st = status.strip().lower()
        if st not in _VALID_STATUS:
            raise ValueError(f"Invalid step status: {status}")
        goals = self._load()
        for g in goals:
            if g.get("id") != goal_id:
                continue
            steps = g.get("steps") or []
            if step_index < 0 or step_index >= len(steps):
                return None
            steps[step_index]["status"] = st
            if st == "done" and step_index + 1 < len(steps) and steps[step_index + 1]["status"] == "pending":
                steps[step_index + 1]["status"] = "in_progress"
            if all(s["status"] == "done" for s in steps):
                g["status"] = "done"
            elif any(s["status"] == "blocked" for s in steps):
                g["status"] = "blocked"
            else:
                g["status"] = "in_progress"
            g["updated_at"] = datetime.now(UTC).isoformat()
            self._save(goals)
            self.store.append_audit("goals", "goal_step_updated", {"id": goal_id, "step": step_index, "status": st})
            return g
        return None
