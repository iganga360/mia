"""Defined toggleable domain skill categories for Mia (ON/OFF per category)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from mia.memory.store import MiaStore


@dataclass(frozen=True)
class SkillCategory:
    """Built-in domain capability category the user can toggle ON or OFF."""

    id: str
    label: str
    description: str
    keywords: tuple[str, ...]
    short_reply: str
    default_enabled: bool = True


SKILL_CATALOG: tuple[SkillCategory, ...] = (
    SkillCategory(
        id="web_search",
        label="Web Search",
        description="Search the web, fact-check, compare sources, summarize live info.",
        keywords=("search", "google", "look up", "lookup", "latest", "news", "find online", "web search"),
        short_reply="Search mode ready — drop the query.",
    ),
    SkillCategory(
        id="social_media",
        label="Social Media",
        description="Hooks, captions, comments, trend reads, audience reaction tuning.",
        keywords=(
            "instagram", "ig", "reels", "tiktok", "youtube", "shorts", "x ", "twitter",
            "caption", "hook", "viral", "hashtag", "post", "comment", "social media", "trending",
        ),
        short_reply="Social mode on — hooks, captions, or comment tone.",
    ),
    SkillCategory(
        id="reverse_engineering",
        label="Reverse Engineering",
        description="Break down apps, APIs, binaries, protocols, UI flows, and systems.",
        keywords=(
            "reverse engineer", "reverse engineering", "decompile", "disassemble", "apk",
            "binary", "protocol", "packet", "inspect api", "unpack", "strings", "trace flow", "rea",
        ),
        short_reply="RE mode ready — share the target or flow.",
    ),
    SkillCategory(
        id="coding_systems",
        label="Coding & Systems",
        description="Build, debug, refactor, automate, and architect software cleanly.",
        keywords=("code", "debug", "refactor", "bug", "python", "kotlin", "javascript", "api", "script", "git"),
        short_reply="Code mode on — show the bug or spec.",
    ),
    SkillCategory(
        id="device_control",
        label="Device & IoT",
        description="Control Android, Desktop, and Matter/Home Assistant devices safely.",
        keywords=("android", "phone", "light", "battery", "volume", "door", "iot", "smart home", "device"),
        short_reply="Devices linked and ready.",
    ),
    SkillCategory(
        id="security_safety",
        label="Security & Safety",
        description="Threat checks, rulesets, audit logs, permission reviews, kill switch.",
        keywords=("security", "ruleset", "protect", "vulnerability", "audit", "firewall", "token", "encrypt", "hack"),
        short_reply="Security lens on — let's check it.",
    ),
    SkillCategory(
        id="writing_design",
        label="Writing & Design",
        description="Clean copy, UI layout, UX clarity, concise docs, visual flow.",
        keywords=("design", "ui", "ux", "layout", "copy", "rewrite", "shorter", "clean up", "docs", "wiki"),
        short_reply="Design mode ready — send the draft.",
    ),
    SkillCategory(
        id="analytics_strategy",
        label="Analytics & Strategy",
        description="Metrics, retention, growth loops, experiments, prioritization.",
        keywords=("analytics", "metrics", "growth", "strategy", "kpi", "retention", "algorithm", "ranking", "plan"),
        short_reply="Strategy lens on — send the numbers or goal.",
    ),
)

_BY_ID: dict[str, SkillCategory] = {c.id: c for c in SKILL_CATALOG}


class SkillCategoryManager:
    """Manages persistent ON/OFF state and matching for defined skill categories."""

    _STATE_KEY = "skill_categories_enabled"

    def __init__(self, store: MiaStore) -> None:
        self.store = store

    def _state_map(self) -> dict[str, bool]:
        raw = self.store.get_state(self._STATE_KEY)
        if not isinstance(raw, dict):
            return {c.id: c.default_enabled for c in SKILL_CATALOG}
        return {c.id: bool(raw.get(c.id, c.default_enabled)) for c in SKILL_CATALOG}

    def list_categories(self) -> list[dict[str, Any]]:
        state = self._state_map()
        return [
            {
                "id": c.id,
                "label": c.label,
                "description": c.description,
                "enabled": state[c.id],
                "keywords": list(c.keywords[:5]),
            }
            for c in SKILL_CATALOG
        ]

    def is_enabled(self, skill_id: str) -> bool:
        return self._state_map().get(skill_id, False)

    def set_enabled(self, skill_id: str, enabled: bool) -> dict[str, Any] | None:
        cat = _BY_ID.get(skill_id)
        if cat is None:
            return None
        state = self._state_map()
        state[skill_id] = bool(enabled)
        self.store.set_state(self._STATE_KEY, state)
        self.store.append_audit("preferences", "skill_category_toggled", {"skill_id": skill_id, "enabled": bool(enabled)})
        return {
            "id": cat.id,
            "label": cat.label,
            "description": cat.description,
            "enabled": bool(enabled),
        }

    def match(self, text: str, *, include_disabled: bool = False) -> list[SkillCategory]:
        low = text.lower()
        state = self._state_map()
        hits: list[SkillCategory] = []
        for cat in SKILL_CATALOG:
            if not include_disabled and not state[cat.id]:
                continue
            for kw in cat.keywords:
                if kw.endswith(" "):
                    if kw in low:
                        hits.append(cat)
                        break
                elif " " in kw:
                    if kw in low:
                        hits.append(cat)
                        break
                elif re.search(rf"\b{re.escape(kw)}\b", low):
                    hits.append(cat)
                    break
        return hits

    def enabled_ids(self) -> list[str]:
        state = self._state_map()
        return [c.id for c in SKILL_CATALOG if state[c.id]]
