"""Defined toggleable domain skill categories, auto-selection, infrastructure gates, and honest system limits."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from mia.memory.store import MiaStore


@dataclass(frozen=True)
class SkillCategory:
    """Built-in domain capability category the user can toggle ON/OFF or auto-select."""

    id: str
    code: str
    label: str
    description: str
    keywords: tuple[str, ...]
    short_reply: str
    default_enabled: bool = True


@dataclass(frozen=True)
class InfraGatedCapability:
    """Capability that requires external infrastructure, permissions, or qualified human authority."""

    id: str
    label: str
    requirement: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class SystemLimitation:
    """Explicit, honest operational boundary Mia discloses instead of hallucinating."""

    id: str
    claim: str
    reality: str
    keywords: tuple[str, ...]


SKILL_CATALOG: tuple[SkillCategory, ...] = (
    SkillCategory(
        id="web_search",
        code="01",
        label="Web Search",
        description="Search the web, fact-check, compare sources, summarize live info.",
        keywords=("search", "google", "look up", "lookup", "latest", "news", "find online", "web search"),
        short_reply="Search mode ready — drop the query.",
    ),
    SkillCategory(
        id="social_media",
        code="02",
        label="Social Media",
        description="Hooks, captions, comments, trend reads, audience reaction tuning.",
        keywords=(
            "instagram", "ig", "reels", "tiktok", "youtube", "shorts", "twitter",
            "caption", "hook", "viral", "hashtag", "post", "comment", "social media", "trending",
        ),
        short_reply="Social mode on — hooks, captions, or comment tone.",
    ),
    SkillCategory(
        id="reverse_engineering",
        code="03",
        label="Reverse Engineering",
        description="Break down apps, APIs, binaries, protocols, UI flows, and systems.",
        keywords=(
            "reverse engineer", "reverse engineering", "decompile", "disassemble", "apk",
            "binary", "protocol", "packet", "inspect api", "unpack", "strings", "trace flow",
        ),
        short_reply="RE mode ready — share the target or flow.",
    ),
    SkillCategory(
        id="coding_systems",
        code="04",
        label="Coding & Systems",
        description="Build, debug, refactor, automate, and architect software cleanly.",
        keywords=("code", "debug", "refactor", "bug", "python", "kotlin", "javascript", "api", "script", "git"),
        short_reply="Code mode on — show the bug or spec.",
    ),
    SkillCategory(
        id="device_control",
        code="05",
        label="Device & IoT",
        description="Control Android, Desktop, and Matter/Home Assistant devices safely.",
        keywords=("android", "phone", "light", "battery", "volume", "door", "iot", "smart home", "device"),
        short_reply="Devices linked and ready.",
    ),
    SkillCategory(
        id="security_safety",
        code="06",
        label="Security & Safety",
        description="Threat checks, rulesets, audit logs, permission reviews, kill switch.",
        keywords=("security", "ruleset", "protect", "vulnerability", "audit", "firewall", "token", "encrypt"),
        short_reply="Security lens on — let's check it.",
    ),
    SkillCategory(
        id="writing_design",
        code="07",
        label="Writing & Design",
        description="Clean copy, UI layout, UX clarity, concise docs, visual flow.",
        keywords=("design", "ui", "ux", "layout", "copy", "rewrite", "shorter", "clean up", "docs", "wiki"),
        short_reply="Design mode ready — send the draft.",
    ),
    SkillCategory(
        id="analytics_strategy",
        code="08",
        label="Analytics & Strategy",
        description="Metrics, retention, growth loops, experiments, prioritization.",
        keywords=("analytics", "metrics", "growth", "strategy", "kpi", "retention", "algorithm", "ranking"),
        short_reply="Strategy lens on — send the numbers or goal.",
    ),
    # --- Categories 35–40: Operations, Finance, Revenue & Multi-Agent ---
    SkillCategory(
        id="project_management",
        code="35",
        label="Project Management",
        description="Track tasks, dependencies and progress.",
        keywords=(
            "project", "task", "tasks", "milestone", "dependency", "dependencies",
            "roadmap", "sprint", "deadline", "progress", "blocker", "kanban",
        ),
        short_reply="Project mode on — tracking tasks, dependencies, and progress.",
    ),
    SkillCategory(
        id="business_intelligence",
        code="36",
        label="Business Intelligence",
        description="Generate operational insights.",
        keywords=(
            "business intelligence", "bi", "insight", "insights", "dashboard",
            "report", "forecast", "trend", "operational", "cohort", "benchmark",
        ),
        short_reply="BI mode on — ready to generate operational insights.",
    ),
    SkillCategory(
        id="inventory_management",
        code="37",
        label="Inventory Management",
        description="Track stock through connected systems.",
        keywords=(
            "inventory", "stock", "sku", "warehouse", "reorder", "restock",
            "supply chain", "out of stock", "quantity", "goods",
        ),
        short_reply="Inventory mode on — needs a connected stock system for live counts.",
    ),
    SkillCategory(
        id="financial_analysis",
        code="38",
        label="Financial Analysis",
        description="Analyse budgets, expenses and financial data.",
        keywords=(
            "finance", "financial", "budget", "budgets", "expense", "expenses",
            "revenue", "profit", "loss", "p&l", "cash flow", "cashflow", "margin", "invoice",
        ),
        short_reply="Finance mode on — send the budget or expense data.",
    ),
    SkillCategory(
        id="sales_automation",
        code="39",
        label="Sales Automation",
        description="Support lead management and follow-ups.",
        keywords=(
            "sales", "lead", "leads", "crm", "pipeline", "follow-up", "follow up",
            "prospect", "outreach", "deal", "conversion", "quote",
        ),
        short_reply="Sales mode on — tracking leads and follow-ups.",
    ),
    SkillCategory(
        id="multi_agent_coordination",
        code="40",
        label="Multi-Agent Coordination",
        description="Coordinate specialised agents and workflows where supported.",
        keywords=(
            "multi-agent", "multi agent", "subagent", "sub-agent", "orchestrate",
            "delegate", "agent team", "swarm", "workflow handoff", "specialised agents",
        ),
        short_reply="Multi-agent mode on — coordinating workflows where tools support it.",
    ),
)

INFRA_GATED_CAPABILITIES: tuple[InfraGatedCapability, ...] = (
    InfraGatedCapability(
        id="camera_vision",
        label="Camera feeds and vision infrastructure",
        requirement="Requires live camera streams and vision infrastructure.",
        keywords=("camera feed", "cctv", "rtsp", "live video feed", "surveillance", "vision stream"),
    ),
    InfraGatedCapability(
        id="industrial_control",
        label="Industrial machine control",
        requirement="Requires PLC, SCADA and safety systems.",
        keywords=("plc", "scada", "industrial machine", "factory machine", "robotic arm", "actuator safety"),
    ),
    InfraGatedCapability(
        id="unattended_phone",
        label="Unattended phone automation",
        requirement="Requires supported mobile automation software.",
        keywords=("unattended phone", "background phone automation", "fully automate phone"),
    ),
    InfraGatedCapability(
        id="guaranteed_24_7",
        label="Guaranteed 24/7 autonomous operations",
        requirement="Requires reliable hosting and monitoring infrastructure.",
        keywords=("24/7 autonomous", "guaranteed 24/7", "never go down", "always online forever"),
    ),
    InfraGatedCapability(
        id="live_gps_workforce",
        label="Live GPS workforce tracking",
        requirement="Requires a GPS application and location permissions.",
        keywords=("gps tracking", "workforce tracking", "track employees", "live location tracking"),
    ),
    InfraGatedCapability(
        id="auto_bank_transfers",
        label="Automatic bank transfers",
        requirement="Requires authorised banking integration.",
        keywords=("bank transfer", "auto transfer", "wire money", "automatic bank", "neft", "rtgs", "swift transfer"),
    ),
    InfraGatedCapability(
        id="production_scheduling",
        label="Production machine scheduling",
        requirement="Requires MES/ERP and live production data.",
        keywords=("mes/erp", "machine scheduling", "production schedule", "erp schedule"),
    ),
    InfraGatedCapability(
        id="legal_approval",
        label="Fully autonomous legal approval",
        requirement="Requires qualified human authority.",
        keywords=("legal approval", "sign contract", "approve contract", "binding legal"),
    ),
    InfraGatedCapability(
        id="error_free_decisions",
        label="Guaranteed error-free decisions",
        requirement="Requires human verification and quality controls.",
        keywords=("error-free", "error free", "zero mistakes", "100% guaranteed decision"),
    ),
)

SYSTEM_LIMITATIONS: tuple[SystemLimitation, ...] = (
    SystemLimitation(
        id="memory_limits",
        claim="Unlimited memory",
        reality="Memory and context have limits.",
        keywords=("unlimited memory", "remember everything forever", "infinite memory", "infinite context"),
    ),
    SystemLimitation(
        id="approval_required",
        claim="Autonomous decision-making",
        reality="Important decisions may require approval.",
        keywords=("without approval", "skip approval", "no confirmation"),
    ),
    SystemLimitation(
        id="private_accounts",
        claim="Access to private accounts",
        reality="Requires connection and permissions.",
        keywords=("access private account", "read my private", "login without permission"),
    ),
    SystemLimitation(
        id="video_rendering",
        claim="Guaranteed video rendering",
        reality="Depends on available video-generation tools.",
        keywords=("guaranteed video", "render video directly", "export mp4 guaranteed"),
    ),
    SystemLimitation(
        id="direct_phone_control",
        claim="Direct phone control",
        reality="Cannot freely control every Android application.",
        keywords=("control every app", "full phone control", "bypass android"),
    ),
    SystemLimitation(
        id="guaranteed_delivery",
        claim="Guaranteed delivery",
        reality="Cannot guarantee that external systems accept an action.",
        keywords=("guaranteed delivery", "guarantee message sent", "force delivery"),
    ),
    SystemLimitation(
        id="self_improvement",
        claim="Self-improvement",
        reality="Cannot independently rewrite its underlying model.",
        keywords=("rewrite your weights", "rewrite your model", "self-rewrite", "modify own weights"),
    ),
    SystemLimitation(
        id="multi_agent_limits",
        claim="Unlimited multi-agent teams",
        reality="Coordination depends on available tools and infrastructure.",
        keywords=("unlimited agents", "infinite agent team", "1000 agents"),
    ),
)

_BY_ID: dict[str, SkillCategory] = {c.id: c for c in SKILL_CATALOG}


class SkillCategoryManager:
    """Manages persistent ON/OFF state, auto-selection, infra gates, and system limits."""

    _STATE_KEY = "skill_categories_enabled"
    _AUTO_KEY = "skill_auto_select"

    def __init__(self, store: MiaStore) -> None:
        self.store = store

    def _state_map(self) -> dict[str, bool]:
        raw = self.store.get_state(self._STATE_KEY)
        if not isinstance(raw, dict):
            return {c.id: c.default_enabled for c in SKILL_CATALOG}
        return {c.id: bool(raw.get(c.id, c.default_enabled)) for c in SKILL_CATALOG}

    def is_auto_select_enabled(self) -> bool:
        val = self.store.get_state(self._AUTO_KEY)
        return True if val is None else bool(val)

    def set_auto_select(self, enabled: bool) -> bool:
        flag = bool(enabled)
        self.store.set_state(self._AUTO_KEY, flag)
        self.store.append_audit("preferences", "skill_auto_select_toggled", {"enabled": flag})
        return flag

    def list_categories(self) -> list[dict[str, Any]]:
        state = self._state_map()
        return [
            {
                "id": c.id,
                "code": c.code,
                "label": c.label,
                "description": c.description,
                "enabled": state[c.id],
                "keywords": list(c.keywords[:5]),
            }
            for c in SKILL_CATALOG
        ]

    @staticmethod
    def list_infra_capabilities() -> list[dict[str, Any]]:
        return [
            {"id": g.id, "label": g.label, "requirement": g.requirement}
            for g in INFRA_GATED_CAPABILITIES
        ]

    @staticmethod
    def list_limitations() -> list[dict[str, Any]]:
        return [
            {"id": lim.id, "claim": lim.claim, "reality": lim.reality}
            for lim in SYSTEM_LIMITATIONS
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
            "code": cat.code,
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
                if " " in kw or "-" in kw or "&" in kw or "/" in kw:
                    if kw in low:
                        hits.append(cat)
                        break
                elif re.search(rf"\b{re.escape(kw)}\b", low):
                    hits.append(cat)
                    break
        return hits

    def auto_select(self, text: str) -> list[SkillCategory]:
        """Automatically pick the best matching enabled skill(s) for a user utterance."""
        if not self.is_auto_select_enabled():
            return []
        return self.match(text, include_disabled=False)

    @staticmethod
    def detect_boundary(text: str) -> tuple[str, str] | None:
        """Detect if a request crosses an infra-gated capability or known system limitation."""
        low = text.lower()
        for gate in INFRA_GATED_CAPABILITIES:
            if any(kw in low for kw in gate.keywords):
                return ("infra_gate", f"{gate.label}: {gate.requirement}")
        for lim in SYSTEM_LIMITATIONS:
            if any(kw in low for kw in lim.keywords):
                return ("limitation", f"{lim.claim} — {lim.reality}")
        return None

    def enabled_ids(self) -> list[str]:
        state = self._state_map()
        return [c.id for c in SKILL_CATALOG if state[c.id]]
