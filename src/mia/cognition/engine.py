"""MiaBrain — End-to-end human-inspired cognitive orchestrator."""

from __future__ import annotations

from typing import Any

from mia.cognition.decision import DecisionPlanner
from mia.cognition.emotion import EmotionEngine
from mia.cognition.goals import GoalTracker
from mia.cognition.interest_graph import InterestGraphEngine
from mia.cognition.language import LanguageEngine
from mia.cognition.reflection import ReflectionEngine
from mia.cognition.skills_catalog import SkillCategoryManager
from mia.cognition.stages import STAGE_INFO, StageEngine
from mia.config import MiaSettings
from mia.devices.registry import DeviceRegistry
from mia.llm.provider import LLMProvider, build_provider
from mia.memory.consolidation import SleepConsolidator
from mia.memory.manager import MemoryManager
from mia.memory.store import MiaStore
from mia.models import (
    ActionRequest,
    ActionResult,
    ChatResponse,
    ConsolidationReport,
    DevelopmentalSnapshot,
    Episode,
    PendingConfirmation,
    ProceduralSkill,
    SkillStep,
    ThoughtTrace,
)
from mia.safety.policy import SafetyPolicyGate


class MiaBrain:
    """Orchestrates Perception -> Affect -> Recall -> Plan -> Safety -> Act -> Reflect -> Learn."""

    def __init__(
        self,
        settings: MiaSettings | None = None,
        *,
        registry: DeviceRegistry | None = None,
        llm: LLMProvider | None = None,
    ) -> None:
        self.settings = settings or MiaSettings()
        self.store = MiaStore(self.settings.db_path)
        self.memory = MemoryManager(
            self.store,
            working_capacity=self.settings.working_memory_capacity,
            base_half_life_hours=self.settings.base_memory_half_life_hours,
        )
        self.stages = StageEngine(self.store)
        self.emotion = EmotionEngine(self.store)
        self.language = LanguageEngine()
        self.skill_catalog = SkillCategoryManager(self.store)
        self.interests = InterestGraphEngine(self.store)
        self.goals = GoalTracker(self.store)
        self.planner = DecisionPlanner(
            self.memory,
            scaffold_threshold=self.settings.scaffold_confidence_threshold,
        )
        self.reflector = ReflectionEngine()
        self.consolidator = SleepConsolidator(self.memory, self.stages)
        self.safety = SafetyPolicyGate(self.store, self.settings)
        self.registry = registry or DeviceRegistry.from_settings(self.settings)
        self.llm = llm or build_provider(self.settings)

    def close(self) -> None:
        self.store.close()

    def is_strong_memory_enabled(self) -> bool:
        val = self.store.get_state("strong_memory_enabled")
        return True if val is None else bool(val)

    def set_strong_memory(self, enabled: bool) -> bool:
        flag = bool(enabled)
        self.store.set_state("strong_memory_enabled", flag)
        self.store.append_audit("preferences", "strong_memory_toggled", {"enabled": flag})
        return flag

    def capabilities(self) -> dict[str, Any]:
        return {
            "auto_select": self.skill_catalog.is_auto_select_enabled(),
            "skills": self.skill_catalog.list_categories(),
            "infra_gated": self.skill_catalog.list_infra_capabilities(),
            "limitations": self.skill_catalog.list_limitations(),
        }

    def preferences(self) -> dict[str, Any]:
        return {
            "strong_memory": self.is_strong_memory_enabled(),
            "auto_select": self.skill_catalog.is_auto_select_enabled(),
            "skills": self.skill_catalog.list_categories(),
        }

    def status(self) -> dict[str, Any]:
        snap = self.stages.snapshot()
        return {
            "name": self.settings.name,
            "llm_provider": self.llm.name,
            "growth": snap.model_dump(mode="json"),
            "mood": self.emotion.current_mood().model_dump(mode="json"),
            "memory": self.memory.stats(),
            "safety": self.safety.status(),
            "devices_count": len(self.registry.list_devices()),
            "strong_memory": self.is_strong_memory_enabled(),
            "auto_select": self.skill_catalog.is_auto_select_enabled(),
            "enabled_skills": self.skill_catalog.enabled_ids(),
            "mindset": self.interests.snapshot(),
            "goals_count": len(self.goals.list_goals()),
        }

    def growth_snapshot(self) -> DevelopmentalSnapshot:
        return self.stages.snapshot()

    def sleep(self) -> ConsolidationReport:
        return self.consolidator.consolidate()

    def teach_skill(
        self,
        *,
        name: str,
        trigger_phrases: list[str],
        steps: list[dict[str, Any]],
        intent_key: str | None = None,
        description: str = "",
        risk_tier: str = "low_impact",
    ) -> ProceduralSkill:
        """Vygotsky MKO teaching API: user demonstrates a multi-step procedure Mia remembers."""
        parsed_steps = [
            SkillStep(
                device_id=str(s["device_id"]),
                action=str(s["action"]),
                params=dict(s.get("params") or {}),
                description=str(s.get("description") or ""),
            )
            for s in steps
        ]
        # Never allow a taught skill to silently downgrade a critical/sensitive device capability.
        order = ["read_only", "low_impact", "sensitive", "critical"]
        effective_tier = risk_tier
        for st in parsed_steps:
            probe = ActionRequest(device_id=st.device_id, action=st.action, params=st.params)
            inferred = self.registry.infer_risk_tier(probe).value
            if order.index(inferred) > order.index(effective_tier):
                effective_tier = inferred

        skill = self.memory.learn_skill(
            name=name.strip().lower().replace(" ", "_"),
            trigger_phrases=trigger_phrases,
            intent_key=(intent_key or name).strip().lower().replace(" ", "_"),
            steps=parsed_steps,
            description=description or f"Taught by owner ({len(parsed_steps)} step(s)).",
            origin="taught",
            risk_tier=effective_tier,
            verified=True,
        )
        self.store.append_audit(
            "learning",
            "skill_taught",
            {"name": skill.name, "steps": len(skill.steps), "risk_tier": skill.risk_tier.value},
        )
        return skill

    def provide_feedback(self, episode_id: str, score: float, note: str = "") -> Episode | None:
        return self.store.update_episode_feedback(episode_id, score, reflection=note)

    async def resolve_confirmation(self, confirmation_id: str, approved: bool) -> dict[str, Any]:
        ticket = self.safety.resolve_ticket(confirmation_id, approved)
        if ticket is None:
            return {"ok": False, "message": "Confirmation ticket not found."}
        if ticket.status == "expired":
            return {"ok": False, "status": "expired", "message": "Confirmation ticket expired."}
        if ticket.status == "denied":
            ep = Episode(
                user_input=f"[Denied confirmation {confirmation_id}] {ticket.action_request.rationale}",
                mia_response="Action canceled as requested.",
                intent="confirmation_denied",
                outcome="neutral",
                importance=0.72,
                reflection="Owner denied confirmation; respected safety boundary.",
            )
            self.memory.record_episode(ep)
            return {"ok": True, "status": "denied", "message": "Action canceled safely."}
        if ticket.status == "approved":
            if self.safety.is_killed():
                return {"ok": False, "status": "blocked", "message": "Kill switch is active; cannot execute."}
            result = await self.registry.execute(ticket.action_request)
            ep = Episode(
                user_input=f"[Approved confirmation {confirmation_id}] {ticket.action_request.rationale}",
                mia_response=result.message,
                intent="confirmation_executed",
                actions_taken=[
                    {
                        "device_id": result.device_id,
                        "action": result.action,
                        "params": ticket.action_request.params,
                        "ok": result.ok,
                    }
                ],
                outcome="success" if result.ok else "failure",
                importance=0.80,
                reflection=f"Executed confirmed {ticket.action_request.risk_tier.value} action.",
            )
            self.memory.record_episode(ep)
            return {"ok": result.ok, "status": "approved", "result": result.model_dump(mode="json")}
        return {"ok": False, "status": ticket.status, "message": f"Ticket already {ticket.status}."}

    async def process(self, text: str) -> ChatResponse:
        stage_before = self.stages.snapshot()
        parsed = self.language.parse(text)
        user_affect = self.emotion.detect_user_affect(text)

        strong_mem = self.is_strong_memory_enabled()
        matched_skills = self.skill_catalog.auto_select(text)
        all_matched_skills = self.skill_catalog.match(text, include_disabled=True)
        boundary = self.skill_catalog.detect_boundary(text)

        # Update local-first Instagram-style user mindset & interest affinities.
        mindset = self.interests.observe(
            text,
            matched_categories=all_matched_skills,
            affect=user_affect,
            strong_memory=strong_mem,
        )

        # Retrieve episodic & semantic context (CoALA Retrieve)
        recalled_eps = self.memory.recall_episodes(text, affect=user_affect, limit=4, touch=strong_mem) if strong_mem else []
        recalled_facts_objs = self.memory.recall_facts(text, limit=5) if strong_mem else []
        recalled_facts = [f"{t.subject} {t.predicate.replace('_', ' ')} {t.object}" for t in recalled_facts_objs]

        # Record any immediately stated personal facts when strong memory is ON.
        learned_facts: list[str] = []
        if strong_mem:
            for fact in parsed.candidate_facts:
                triple, superseded = self.memory.upsert_fact(
                    fact["subject"],
                    fact["predicate"],
                    str(fact["object"]),
                    confidence=float(fact.get("confidence", 0.85)),
                )
                tag = " (updated)" if superseded else ""
                learned_facts.append(f"{triple.subject} {triple.predicate.replace('_', ' ')} = {triple.object}{tag}")

        # Plan (CoALA Reason & Select)
        plan = self.planner.plan(parsed, stage_before)
        actions: list[ActionResult] = []
        pending: list[PendingConfirmation] = []
        tone_prefix = self.emotion.tone_prefix(user_affect, parsed.language)
        mode = plan.mode
        reply = ""

        if boundary is not None and plan.mode in {"converse", "scaffold"}:
            kind, note = boundary
            mode = "blocked" if kind == "infra_gate" else "converse"
            reply = f"{tone_prefix}{note}"

        elif plan.mode == "kill_switch":
            self.safety.activate_kill_switch("Activated via conversation command")
            reply = f"{tone_prefix}Paused everything. Just say resume whenever."
            mode = "blocked"

        elif plan.mode == "sleep":
            report = self.sleep()
            short_stage = report.stage_after.split("(", 1)[0].strip()
            reply = (
                f"{tone_prefix}Slept & sorted — {report.episodes_reviewed} reviewed, "
                f"{report.episodes_pruned} pruned, {len(report.skills_crystallized)} new skill(s). "
                f"Now {short_stage}."
            )

        elif plan.mode == "status":
            s = stage_before
            short_stage = s.stage_name.split("(", 1)[0].strip()
            mood_now = self.emotion.current_mood().mood_label
            if s.next_stage_name:
                next_short = s.next_stage_name.split("(", 1)[0].strip()
                tail = f"Next: {next_short} ({s.progress_to_next:.0%})."
            else:
                tail = "Max stage unlocked."
            reply = (
                f"{tone_prefix}Stage {int(s.stage)} ({short_stage}) · {s.experience_points} XP · "
                f"{s.semantic_facts_active} facts · {mood_now}. {tail}"
            )

        elif plan.mode == "recall":
            if not strong_mem:
                reply = f"{tone_prefix}Strong memory is off right now."
            elif recalled_facts_objs:
                bits: list[str] = []
                for t in recalled_facts_objs[:5]:
                    if t.predicate == "name":
                        bits.append(f"you're {t.object}")
                    elif t.predicate == "home_city":
                        bits.append(f"in {t.object}")
                    elif t.predicate == "prefers_language":
                        bits.append(f"prefer {t.object}")
                    elif t.predicate == "bedtime":
                        bits.append(f"sleep at {t.object}")
                    elif t.predicate == "likes":
                        bits.append(f"into {t.object}")
                    else:
                        bits.append(f"{t.subject} {t.predicate.replace('_', ' ')} {t.object}")
                reply = f"{tone_prefix}I remember: " + ", ".join(bits) + "."
            else:
                reply = f"{tone_prefix}Nothing saved yet."

        elif plan.mode == "list_devices":
            devs = self.registry.list_devices()
            names = [d.name for d in devs]
            reply = f"{tone_prefix}{len(devs)} online: " + ", ".join(names) + "."

        elif plan.mode == "learn":
            if not strong_mem:
                reply = f"{tone_prefix}Got it (not saved — strong memory is off)."
            else:
                name_fact = next((f["object"] for f in parsed.candidate_facts if f.get("predicate") == "name"), None)
                if name_fact and len(parsed.candidate_facts) == 1:
                    reply = f"{tone_prefix}Nice to meet you, {name_fact}."
                else:
                    bits = [f"{f['predicate'].replace('_', ' ')}: {f['object']}" for f in parsed.candidate_facts]
                    reply = f"{tone_prefix}Saved — " + ", ".join(bits) + "."

        elif plan.mode == "execute":
            msgs: list[str] = []
            for req in plan.actions:
                req.risk_tier = self.registry.infer_risk_tier(req)
                verdict, reason, ticket = self.safety.evaluate(req)
                if verdict == "block":
                    mode = "blocked"
                    actions.append(
                        ActionResult(
                            request_id=req.id,
                            device_id=req.device_id,
                            action=req.action,
                            ok=False,
                            blocked=True,
                            message=reason,
                        )
                    )
                    msgs.append(reason)
                    break
                if verdict == "confirm" and ticket is not None:
                    mode = "confirm"
                    pending.append(ticket)
                    actions.append(
                        ActionResult(
                            request_id=req.id,
                            device_id=req.device_id,
                            action=req.action,
                            ok=False,
                            requires_confirmation=True,
                            confirmation_id=ticket.id,
                            message=reason,
                        )
                    )
                    msgs.append(f"Need your okay first ({ticket.id}) — {reason}")
                    continue
                res = await self.registry.execute(req)
                actions.append(res)
                msgs.append(res.message)

            if plan.matched_skill and not pending and mode != "blocked":
                all_ok = all(a.ok for a in actions)
                self.memory.record_skill_outcome(plan.matched_skill.name, all_ok)

            reply = f"{tone_prefix}" + " ".join(msgs)

        elif plan.mode == "scaffold":
            reply = f"{tone_prefix}{plan.scaffold_prompt}"

        else:
            known_name = (
                next(
                    (t.object for t in self.store.list_triples(include_invalidated=False) if t.predicate == "name"),
                    None,
                )
                if strong_mem
                else None
            )
            disabled_hit = next((c for c in all_matched_skills if c not in matched_skills), None)
            skill_reply = matched_skills[0].short_reply if matched_skills else None
            if skill_reply is None and disabled_hit is not None and parsed.intent == "conversation":
                skill_reply = f"{disabled_hit.label} mode is off."

            top_wants = ", ".join(mindset.get("top_wants") or []) or "general"
            enabled_names = ", ".join(self.skill_catalog.enabled_ids()) or "none"
            system_prompt = (
                f"You are Mia. Talk like a real human: natural, short, simple, direct. "
                f"Do NOT add unsolicited suggestions, menus, or filler questions. "
                f"Style: {mindset.get('style_preference')}. Top user interests: {top_wants}. "
                f"Active skills: {enabled_names}. Strong memory: {'ON' if strong_mem else 'OFF'}. "
                f"Mood: {self.emotion.current_mood().mood_label}. Language: {parsed.language_name}. "
                f"Known facts: {', '.join(recalled_facts) or 'none'}."
            )
            try:
                reply = await self.llm.generate(
                    system_prompt,
                    text,
                    context={
                        "stage_name": stage_before.stage_name,
                        "mood_label": self.emotion.current_mood().mood_label,
                        "recalled_facts": recalled_facts,
                        "user_name": known_name,
                        "language": parsed.language,
                        "tone_prefix": tone_prefix,
                        "greeting": self.language.greeting(parsed.language),
                        "intent": parsed.intent,
                        "skill_reply": skill_reply,
                        "mindset": mindset,
                    },
                )
            except Exception as exc:  # noqa: BLE001 — graceful offline fallback
                reply = f"{tone_prefix}{self.language.greeting(parsed.language)} (Offline fallback: {type(exc).__name__}.)"

        # Reflect & update emotional homeostasis (CoALA Learn)
        outcome, reflection_note, importance = self.reflector.reflect(
            mode=mode,
            intent=parsed.intent,
            actions=actions,
            matched_skill=plan.matched_skill.name if plan.matched_skill else None,
        )
        if learned_facts:
            importance = max(importance, 0.80)
        mia_affect = self.emotion.update_mia_mood(user_affect, outcome=outcome)

        episode = Episode(
            user_input=text,
            mia_response=reply,
            language=parsed.language,
            intent=parsed.intent,
            user_affect=user_affect,
            mia_affect=mia_affect,
            actions_taken=[
                {
                    "device_id": a.device_id,
                    "action": a.action,
                    "params": req.params if i < len(plan.actions) else {},
                    "ok": a.ok,
                    "message": a.message,
                }
                for i, a in enumerate(actions)
                for req in ([plan.actions[i]] if i < len(plan.actions) else [ActionRequest(device_id=a.device_id, action=a.action)])
            ],
            outcome=outcome,
            importance=importance,
            reflection=reflection_note,
            metadata={"candidate_facts": parsed.candidate_facts},
        )
        self.memory.record_episode(episode)

        stage_after = self.stages.snapshot()
        promoted_to = STAGE_INFO[stage_after.stage][0] if stage_after.stage > stage_before.stage else None

        thought = ThoughtTrace(
            language=parsed.language,
            intent=parsed.intent,
            confidence=plan.confidence,
            mode=mode,
            user_affect=user_affect,
            mia_affect=mia_affect,
            recalled_episodes=len(recalled_eps),
            recalled_facts=recalled_facts,
            matched_skill=plan.matched_skill.name if plan.matched_skill else None,
            decision_score=plan.utility_score,
            reflection=reflection_note,
            llm_provider=self.llm.name,
        )
        return ChatResponse(
            episode_id=episode.id,
            reply=reply,
            language=parsed.language,
            thought=thought,
            actions=actions,
            pending_confirmations=pending,
            stage=stage_after.stage,
            stage_name=stage_after.stage_name,
            promoted_to=promoted_to,
            learned_facts=learned_facts,
        )
