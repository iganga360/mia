"""Local-first Instagram-style Interest & User Mindset ranking engine.

Learns what the user cares about from real interactions:
- Topic frequency + recency exponential decay
- Dwell/depth proxy (longer, detailed messages raise affinity)
- Positive reactions (🔥, love, nice, awesome, goat, lol) boost current topic
- Negative signals (ugh, hate, meh, skip, stop, boring) decay current topic
- Style/length preference (short & direct vs detailed)

100% local in SQLite, fully inspectable, and resettable anytime.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from mia.cognition.skills_catalog import SKILL_CATALOG, SkillCategory
from mia.memory.store import MiaStore
from mia.models import AffectState

_DECAY = 0.94
_POS_CUES = {"love", "like", "nice", "awesome", "amazing", "fire", "goat", "great", "perfect", "cool", "yes", "🔥", "❤️", "💯", "🙌"}
_NEG_CUES = {"hate", "boring", "meh", "skip", "stop", "annoying", "bad", "worst", "ugh", "don't want", "dont want"}
_BREVITY_CUES = {"short", "simple", "clean", "brief", "quick", "concise", "tl;dr", "tldr", "no suggestions"}


class InterestGraphEngine:
    """Tracks ranked topic affinities and inferred user mindset locally."""

    _STATE_KEY = "user_interest_graph"

    def __init__(self, store: MiaStore) -> None:
        self.store = store

    def _load(self) -> dict[str, Any]:
        raw = self.store.get_state(self._STATE_KEY)
        if isinstance(raw, dict):
            return raw
        return {
            "scores": {c.id: 0.0 for c in SKILL_CATALOG},
            "last_topic": None,
            "total_signals": 0,
            "avg_words": 0.0,
            "wants_short": True,
            "prefers_no_suggestions": True,
            "energy_counts": {"chill": 0, "focused": 0, "hyped": 0},
            "updated_at": None,
        }

    def _save(self, data: dict[str, Any]) -> None:
        data["updated_at"] = datetime.now(UTC).isoformat()
        self.store.set_state(self._STATE_KEY, data)

    def reset(self) -> dict[str, Any]:
        data = {
            "scores": {c.id: 0.0 for c in SKILL_CATALOG},
            "last_topic": None,
            "total_signals": 0,
            "avg_words": 0.0,
            "wants_short": True,
            "prefers_no_suggestions": True,
            "energy_counts": {"chill": 0, "focused": 0, "hyped": 0},
            "updated_at": datetime.now(UTC).isoformat(),
        }
        self._save(data)
        self.store.append_audit("preferences", "interest_graph_reset", {})
        return self.snapshot()

    def observe(
        self,
        text: str,
        *,
        matched_categories: list[SkillCategory],
        affect: AffectState,
        strong_memory: bool = True,
    ) -> dict[str, Any]:
        """Update the user's ranked interest affinities and mindset profile from one turn."""
        data = self._load()
        scores: dict[str, float] = {
            c.id: round(float(data.get("scores", {}).get(c.id, 0.0)) * _DECAY, 4)
            for c in SKILL_CATALOG
        }
        low = text.lower()
        words = text.split()
        n_words = len(words)

        # Dwell / depth proxy: longer input indicates stronger investment in that topic.
        depth_weight = 1.0 + min(0.8, n_words / 25.0)
        if not strong_memory:
            # Lightweight session decay when strong memory is OFF.
            depth_weight *= 0.35

        is_pos = affect.pleasure >= 0.35 or any(cue in low for cue in _POS_CUES)
        is_neg = affect.pleasure <= -0.35 or any(cue in low for cue in _NEG_CUES)
        sentiment_mult = 1.35 if is_pos else (-0.65 if is_neg else 1.0)

        targets = [c.id for c in matched_categories]
        if not targets and data.get("last_topic") and (is_pos or is_neg):
            targets = [str(data["last_topic"])]

        for cat_id in targets:
            delta = 0.24 * depth_weight * sentiment_mult
            scores[cat_id] = round(max(0.0, min(1.0, scores.get(cat_id, 0.0) + delta)), 4)

        if matched_categories:
            data["last_topic"] = matched_categories[0].id

        # Rolling average message length -> style inference.
        total = int(data.get("total_signals", 0)) + 1
        prev_avg = float(data.get("avg_words", 0.0))
        data["avg_words"] = round(((prev_avg * (total - 1)) + n_words) / total, 2)
        data["total_signals"] = total

        if any(cue in low for cue in _BREVITY_CUES) or data["avg_words"] <= 14.0:
            data["wants_short"] = True
        elif data["avg_words"] > 28.0:
            data["wants_short"] = False

        if any(p in low for p in ("no suggestions", "don't add suggestions", "dont add suggestions", "just simple")):
            data["prefers_no_suggestions"] = True

        energy = data.get("energy_counts") or {"chill": 0, "focused": 0, "hyped": 0}
        if affect.arousal >= 0.45 and affect.pleasure >= 0.2:
            energy["hyped"] = int(energy.get("hyped", 0)) + 1
        elif n_words >= 8 or matched_categories:
            energy["focused"] = int(energy.get("focused", 0)) + 1
        else:
            energy["chill"] = int(energy.get("chill", 0)) + 1
        data["energy_counts"] = energy
        data["scores"] = scores
        self._save(data)
        return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        """Return ranked interest graph + human-readable user mindset summary."""
        data = self._load()
        raw_scores: dict[str, float] = data.get("scores", {})
        labels = {c.id: c.label for c in SKILL_CATALOG}

        ranked = sorted(
            [
                {"id": c.id, "label": labels[c.id], "score": round(float(raw_scores.get(c.id, 0.0)), 3)}
                for c in SKILL_CATALOG
            ],
            key=lambda item: item["score"],
            reverse=True,
        )
        top_wants = [item["label"] for item in ranked if item["score"] >= 0.15][:3]
        energy_counts = data.get("energy_counts") or {"chill": 0, "focused": 0, "hyped": 0}
        dominant_energy = max(energy_counts, key=lambda k: int(energy_counts.get(k, 0)))

        wants_short = bool(data.get("wants_short", True))
        no_sugg = bool(data.get("prefers_no_suggestions", True))
        style_pref = "short, clean, no suggestions" if (wants_short and no_sugg) else ("short & direct" if wants_short else "detailed")

        return {
            "ranked_interests": ranked,
            "top_wants": top_wants,
            "style_preference": style_pref,
            "wants_short": wants_short,
            "prefers_no_suggestions": no_sugg,
            "dominant_energy": dominant_energy,
            "total_signals": int(data.get("total_signals", 0)),
            "avg_words": float(data.get("avg_words", 0.0)),
            "last_topic": data.get("last_topic"),
            "updated_at": data.get("updated_at"),
        }
