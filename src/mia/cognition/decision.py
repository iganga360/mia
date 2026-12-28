"""Decision planner combining CoALA utility, curiosity (ZPD), risk penalty, and skill matching."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from mia.cognition.language import ParsedUtterance
from mia.memory.manager import MemoryManager
from mia.models import (
    ActionRequest,
    DevelopmentalSnapshot,
    ProceduralSkill,
    RiskTier,
)

_RISK_PENALTY: dict[RiskTier, float] = {
    RiskTier.READ_ONLY: 0.0,
    RiskTier.LOW_IMPACT: 0.05,
    RiskTier.SENSITIVE: 0.25,
    RiskTier.CRITICAL: 0.55,
}


@dataclass
class Plan:
    """Selected execution plan returned by DecisionPlanner."""

    mode: str  # execute | scaffold | converse | confirm | kill_switch | status | recall | list_devices | sleep | learn
    confidence: float
    utility_score: float
    actions: list[ActionRequest] = field(default_factory=list)
    matched_skill: ProceduralSkill | None = None
    scaffold_prompt: str = ""
    rationale: str = ""


class DecisionPlanner:
    """Scores candidate actions and triggers Vygotsky ZPD scaffolding when uncertain."""

    def __init__(
        self,
        memory: MemoryManager,
        *,
        scaffold_threshold: float = 0.45,
        device_resolver: Callable[[str, str, str | None], str] | None = None,
    ) -> None:
        self.memory = memory
        self.scaffold_threshold = scaffold_threshold
        self.device_resolver = device_resolver

    def _resolve(self, kind: str, fallback: str, action: str | None = None) -> str:
        if self.device_resolver is None:
            return fallback
        return self.device_resolver(kind, fallback, action)

    def _utility_score(
        self,
        *,
        relevance: float,
        hist_success: float,
        risk_tier: RiskTier,
        stage_fit: float,
        curiosity_drive: float,
    ) -> float:
        uncertainty = max(0.0, 1.0 - relevance * hist_success)
        # Curiosity peaks inside Vygotsky's Zone of Proximal Development (moderate uncertainty).
        zpd_bonus = curiosity_drive * (1.0 - abs(uncertainty - 0.5) * 2.0) if 0.2 <= uncertainty <= 0.8 else 0.0
        penalty = _RISK_PENALTY.get(risk_tier, 0.1) * 0.45
        score = 0.40 * relevance + 0.30 * hist_success + 0.15 * max(0.0, zpd_bonus) + 0.15 * stage_fit - penalty
        return round(max(0.0, min(1.0, score)), 4)

    def plan(self, parsed: ParsedUtterance, snapshot: DevelopmentalSnapshot) -> Plan:
        curiosity = float(snapshot.drives.get("curiosity", 0.65))

        # Immediate meta/system intents
        if parsed.intent == "kill_switch":
            return Plan(mode="kill_switch", confidence=0.95, utility_score=1.0, rationale="Emergency safety stop requested.")
        if parsed.intent == "sleep_consolidate":
            return Plan(mode="sleep", confidence=0.92, utility_score=0.95, rationale="Offline sleep consolidation requested.")
        if parsed.intent == "status":
            return Plan(mode="status", confidence=0.90, utility_score=0.90, rationale="Developmental status inspection.")
        if parsed.intent == "recall":
            return Plan(mode="recall", confidence=0.88, utility_score=0.88, rationale="Long-term memory recall query.")
        if parsed.intent == "list_devices":
            return Plan(mode="list_devices", confidence=0.90, utility_score=0.90, rationale="List connected universal devices.")
        if parsed.intent == "share_fact":
            return Plan(mode="learn", confidence=0.90, utility_score=0.90, rationale="Record newly shared personal semantic fact.")

        # 1. Check learned / crystallized procedural skills first (compounding mastery!)
        skill, skill_score = self.memory.match_skill(parsed.raw_text, parsed.intent)
        if skill is not None and skill_score >= 0.55:
            actions = [
                ActionRequest(
                    device_id=step.device_id,
                    action=step.action,
                    params=dict(step.params),
                    risk_tier=skill.risk_tier,
                    rationale=f"Skill '{skill.name}' v{skill.version}: {step.description or step.action}",
                )
                for step in skill.steps
            ]
            u = self._utility_score(
                relevance=skill_score,
                hist_success=skill.success_rate,
                risk_tier=skill.risk_tier,
                stage_fit=1.0 if snapshot.stage >= skill.stage_required else 0.7,
                curiosity_drive=curiosity,
            )
            return Plan(
                mode="execute",
                confidence=round(skill_score, 3),
                utility_score=u,
                actions=actions,
                matched_skill=skill,
                rationale=f"Matched procedural skill '{skill.name}' ({skill.origin}, success={skill.success_rate:.0%}).",
            )

        # 2. Built-in reflex/innate device intents (Stage 1+)
        e = parsed.entities
        if parsed.intent == "device_battery":
            target = self._resolve("android", e.get("device_id", "android-sim"), "battery")
            req = ActionRequest(
                device_id=target,
                action="battery",
                params={},
                risk_tier=RiskTier.READ_ONLY,
                rationale="Read device battery state.",
            )
            return Plan("execute", 0.90, self._utility_score(relevance=0.90, hist_success=0.92, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate sensorimotor read.")

        if parsed.intent == "read_notifications":
            target = self._resolve("android", e.get("device_id", "android-sim"), "notifications")
            req = ActionRequest(
                device_id=target,
                action="notifications",
                params={},
                risk_tier=RiskTier.READ_ONLY,
                rationale="Read active notifications.",
            )
            return Plan("execute", 0.86, self._utility_score(relevance=0.86, hist_success=0.88, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate notification read.")

        if parsed.intent == "desktop_status":
            target = self._resolve("desktop", e.get("device_id", "desktop-sim"), "status")
            req = ActionRequest(
                device_id=target,
                action="status",
                params={},
                risk_tier=RiskTier.READ_ONLY,
                rationale="Read workstation status telemetry.",
            )
            return Plan("execute", 0.86, self._utility_score(relevance=0.86, hist_success=0.90, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate workstation status read.")

        if parsed.intent == "open_url":
            target = self._resolve("desktop", e.get("device_id", "desktop-local"), "open_url")
            req = ActionRequest(
                device_id=target,
                action="open_url",
                params={"url": e["url"]},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale=f"Open safe URL {e['url']}.",
            )
            return Plan("execute", 0.88, self._utility_score(relevance=0.88, hist_success=0.88, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Cross-device URL open.")

        if parsed.intent == "open_app":
            target = self._resolve("android", e.get("device_id", "android-sim"), "open_app")
            req = ActionRequest(
                device_id=target,
                action="open_app",
                params={"app": e["app"]},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale=f"Launch Android app '{e['app']}'.",
            )
            return Plan("execute", 0.88, self._utility_score(relevance=0.88, hist_success=0.85, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate app launch reflex.")

        if parsed.intent == "iot_light":
            target = self._resolve("iot", e.get("device_id", "home-sim"), "set_light")
            req = ActionRequest(
                device_id=target,
                action="set_light",
                params={"entity_id": e["entity_id"], "state": e["state"]},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale=f"Turn {e['entity_id']} {e['state']}.",
            )
            return Plan("execute", 0.88, self._utility_score(relevance=0.88, hist_success=0.88, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate smart-home light control.")

        if parsed.intent == "iot_climate":
            target = self._resolve("iot", e.get("device_id", "home-sim"), "set_climate")
            req = ActionRequest(
                device_id=target,
                action="set_climate",
                params={"entity_id": e.get("entity_id", "climate.living_room"), "target_c": e["target_c"]},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale=f"Set thermostat to {e['target_c']}°C.",
            )
            return Plan("execute", 0.86, self._utility_score(relevance=0.86, hist_success=0.88, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Smart-home climate control.")

        if parsed.intent == "iot_lock_door":
            target = self._resolve("iot", e.get("device_id", "home-sim"), "lock_door")
            req = ActionRequest(
                device_id=target,
                action="lock_door",
                params={"entity_id": e.get("entity_id", "lock.front_door")},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale="Lock physical front door lock.",
            )
            return Plan("execute", 0.88, self._utility_score(relevance=0.88, hist_success=0.90, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Safe smart-home door lock.")

        if parsed.intent == "set_volume":
            target = self._resolve("android", e.get("device_id", "android-sim"), "set_volume")
            req = ActionRequest(
                device_id=target,
                action="set_volume",
                params={"level": e["level"]},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale=f"Set volume to {e['level']}%.",
            )
            return Plan("execute", 0.88, self._utility_score(relevance=0.88, hist_success=0.90, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate media volume reflex.")

        if parsed.intent == "android_key":
            req = ActionRequest(
                device_id=e.get("device_id", "android-sim"),
                action="keyevent",
                params={"key": e["key"]},
                risk_tier=RiskTier.LOW_IMPACT,
                rationale=f"Send Android keyevent {e['key']}.",
            )
            return Plan("execute", 0.85, self._utility_score(relevance=0.85, hist_success=0.90, risk_tier=req.risk_tier, stage_fit=1.0, curiosity_drive=curiosity), [req], rationale="Innate Android navigation reflex.")

        if parsed.intent == "send_message":
            req = ActionRequest(
                device_id=e.get("device_id", "android-sim"),
                action="send_message",
                params={"recipient": e["recipient"], "text": e["text"]},
                risk_tier=RiskTier.SENSITIVE,
                rationale=f"Send message to {e['recipient']}: '{e['text']}'.",
            )
            return Plan("execute", 0.84, self._utility_score(relevance=0.84, hist_success=0.80, risk_tier=req.risk_tier, stage_fit=0.9, curiosity_drive=curiosity), [req], rationale="Sensitive communication requires human confirmation.")

        if parsed.intent == "iot_unlock_door":
            target = self._resolve("iot", e.get("device_id", "home-sim"), "unlock_door")
            req = ActionRequest(
                device_id=target,
                action="unlock_door",
                params={"entity_id": e.get("entity_id", "lock.front_door")},
                risk_tier=RiskTier.CRITICAL,
                rationale="Unlock physical front door lock.",
            )
            return Plan("execute", 0.90, self._utility_score(relevance=0.90, hist_success=0.85, risk_tier=req.risk_tier, stage_fit=0.9, curiosity_drive=curiosity), [req], rationale="Critical physical-security action.")

        if parsed.intent == "critical_payment":
            req = ActionRequest(
                device_id=e.get("device_id", "android-sim"),
                action="payment",
                params={"summary": e.get("summary", parsed.raw_text)},
                risk_tier=RiskTier.CRITICAL,
                rationale="Initiate financial payment/transfer.",
            )
            return Plan("execute", 0.85, self._utility_score(relevance=0.85, hist_success=0.75, risk_tier=req.risk_tier, stage_fit=0.9, curiosity_drive=curiosity), [req], rationale="Critical financial action.")

        if parsed.intent == "critical_delete":
            req = ActionRequest(
                device_id=e.get("device_id", "android-sim"),
                action="delete_data",
                params={"summary": e.get("summary", parsed.raw_text)},
                risk_tier=RiskTier.CRITICAL,
                rationale="Destructive delete/reset action.",
            )
            return Plan("execute", 0.85, self._utility_score(relevance=0.85, hist_success=0.75, risk_tier=req.risk_tier, stage_fit=0.9, curiosity_drive=curiosity), [req], rationale="Critical destructive action.")

        # 3. Low-confidence actionable request -> Vygotsky ZPD Scaffolding!
        if parsed.confidence < self.scaffold_threshold or parsed.intent == "unknown_workflow":
            prompt = (
                "I'm still learning that workflow (ZPD scaffolding). "
                "Please teach me the exact steps using `mia teach` or tell me which device and actions to chain, "
                "and I will remember and reuse it safely!"
            )
            return Plan(
                mode="scaffold",
                confidence=parsed.confidence,
                utility_score=0.45,
                scaffold_prompt=prompt,
                rationale="Confidence below scaffolding threshold; requesting guidance from More Knowledgeable Other (user).",
            )

        return Plan(mode="converse", confidence=parsed.confidence, utility_score=0.65, rationale="General conversation / reasoning turn.")
