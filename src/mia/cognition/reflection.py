"""Self-reflection and error attribution engine."""

from __future__ import annotations

from mia.models import ActionResult


class ReflectionEngine:
    """Evaluates turn outcomes and generates concise lessons stored in episodic memory."""

    def reflect(
        self,
        *,
        mode: str,
        intent: str,
        actions: list[ActionResult],
        matched_skill: str | None = None,
    ) -> tuple[str, str, float]:
        """Return ``(outcome, reflection_text, importance)``."""
        if mode == "blocked":
            return "failure", "Blocked by safety kill switch; wait for explicit owner resume.", 0.85
        if mode == "scaffold":
            return (
                "scaffold",
                f"Low confidence on '{intent}'; asked owner for ZPD demonstration to expand procedural memory.",
                0.78,
            )
        if any(a.requires_confirmation for a in actions):
            return (
                "pending_confirmation",
                "High-impact action paused behind human confirmation ticket (E.D.I.T.H. protocol).",
                0.80,
            )
        if actions:
            failures = [a for a in actions if not a.ok]
            if failures:
                reasons = "; ".join(f"{f.device_id}.{f.action}: {f.message}" for f in failures)
                note = f"Failure on '{intent}' ({reasons})."
                if matched_skill:
                    note += f" Skill '{matched_skill}' reliability downgraded for review."
                return "failure", note, 0.90
            skill_note = f" via skill '{matched_skill}'" if matched_skill else ""
            return (
                "success",
                f"Completed {len(actions)} action(s) for '{intent}'{skill_note}; trajectory reinforced.",
                0.68,
            )
        if mode in {"learn", "sleep"}:
            return "success", f"Internal cognitive update '{mode}' succeeded.", 0.82
        return "neutral", f"Conversational turn ({intent}) integrated into working memory.", 0.42
