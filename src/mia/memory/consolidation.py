"""Sleep-time memory consolidation engine (replay, pruning, fact extraction, skill crystallization)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from mia.cognition.stages import StageEngine
from mia.memory.manager import MemoryManager, ebbinghaus_retention
from mia.models import ConsolidationReport, SkillStep, utc_now


class SleepConsolidator:
    """Offline consolidation cycle mirroring human slow-wave sleep & REM integration."""

    def __init__(self, memory: MemoryManager, stages: StageEngine) -> None:
        self.memory = memory
        self.stages = stages

    def consolidate(self) -> ConsolidationReport:
        now = utc_now()
        before_snap = self.stages.snapshot()
        episodes = self.memory.store.list_episodes(limit=500)

        pruned = 0
        facts_extracted = 0
        trajectory_groups: dict[tuple[str, tuple[tuple[str, str], ...]], list[dict[str, Any]]] = defaultdict(list)

        for ep in reversed(episodes):
            if (ep.user_feedback or 0) < 0:
                continue
            retention = ebbinghaus_retention(
                ep.timestamp,
                importance=ep.importance,
                access_count=ep.access_count,
                base_half_life_hours=self.memory.base_half_life_hours,
                now=now,
            )

            # Synaptic pruning: forget stale, unreinforced, low-salience chatter only.
            if (
                retention < 0.12
                and ep.importance < 0.45
                and ep.access_count == 0
                and ep.outcome == "neutral"
                and not ep.actions_taken
            ):
                self.memory.store.delete_episode(ep.id)
                pruned += 1
                continue

            # Replay: gently boost retention of important or corrected episodes.
            if ep.importance >= 0.7 or ep.user_feedback is not None or ep.outcome == "failure":
                self.memory.store.bump_episode_access(ep.id)

            # Extract pending semantic facts attached during perception.
            # Chat has already written these facts. Replaying them can undo a correction.
            pending_facts = [] if ep.metadata.get("facts_applied") else ep.metadata.get("candidate_facts", [])
            for fact in pending_facts:
                subject = fact.get("subject", "user")
                predicate = fact.get("predicate", "")
                obj = fact.get("object", "")
                if predicate and obj:
                    _, _ = self.memory.upsert_fact(
                        subject,
                        predicate,
                        str(obj),
                        confidence=float(fact.get("confidence", 0.78)),
                        source_episode_id=ep.id,
                    )
                    facts_extracted += 1

            # Group successful multi-step trajectories for skill crystallization (Voyager/XSkill-style).
            if ep.outcome == "success" and ep.actions_taken:
                sig_steps = tuple(
                    (str(a.get("device_id", "")), str(a.get("action", "")))
                    for a in ep.actions_taken
                    if a.get("ok", True)
                )
                if sig_steps:
                    trajectory_groups[(ep.intent, sig_steps)].append(
                        {"phrase": ep.user_input, "actions": ep.actions_taken}
                    )

        crystallized: list[str] = []
        for (intent_key, sig_steps), occurrences in trajectory_groups.items():
            if len(occurrences) >= 2 and intent_key not in {"conversation", "teach_skill"}:
                skill_name = f"auto_{intent_key}_{'_'.join(act for _, act in sig_steps[:2])}"
                sample_actions = occurrences[-1]["actions"]
                steps = [
                    SkillStep(
                        device_id=str(a.get("device_id", "android-sim")),
                        action=str(a.get("action", "status")),
                        params=dict(a.get("params") or {}),
                        description=f"Crystallized step: {a.get('action')}",
                    )
                    for a in sample_actions
                    if a.get("ok", True)
                ]
                phrases = list(dict.fromkeys(occ["phrase"].lower().strip() for occ in occurrences[:5]))
                existing = self.memory.store.get_skill_by_name(skill_name)
                if existing is None:
                    self.memory.learn_skill(
                        name=skill_name,
                        trigger_phrases=phrases,
                        intent_key=intent_key,
                        steps=steps,
                        description=f"Auto-crystallized from {len(occurrences)} successful episodes.",
                        origin="crystallized",
                        verified=len(occurrences) >= 2,
                    )
                    self.memory.record_skill_outcome(skill_name, ok=True)
                    self.memory.record_skill_outcome(skill_name, ok=True)
                    crystallized.append(skill_name)

        # Increment sleep cycle counter & generate updated ZPD curriculum.
        cycle_number = self.stages.increment_sleep_cycles()
        curriculum = self._generate_curriculum(episodes)
        self.memory.store.set_state("curriculum", curriculum)

        after_snap = self.stages.snapshot()
        promoted = after_snap.stage > before_snap.stage

        self.memory.store.append_audit(
            "consolidation",
            "sleep_cycle_complete",
            {
                "cycle": cycle_number,
                "reviewed": len(episodes),
                "pruned": pruned,
                "facts_extracted": facts_extracted,
                "skills_crystallized": crystallized,
                "stage_before": before_snap.stage_name,
                "stage_after": after_snap.stage_name,
                "promoted": promoted,
            },
        )

        return ConsolidationReport(
            cycle_number=cycle_number,
            episodes_reviewed=len(episodes),
            episodes_pruned=pruned,
            facts_extracted=facts_extracted,
            skills_crystallized=crystallized,
            curriculum_updated=curriculum,
            stage_before=before_snap.stage_name,
            stage_after=after_snap.stage_name,
            promoted=promoted,
        )

    def _generate_curriculum(self, episodes: list[Any]) -> list[str]:
        snap = self.stages.snapshot()
        goals: list[str] = []

        # Address recent failures or scaffolded unknowns first (Vygotsky ZPD).
        seen_intents: set[str] = set()
        for ep in episodes[:40]:
            if ep.outcome in {"failure", "scaffold"} and ep.intent not in seen_intents:
                seen_intents.add(ep.intent)
                goals.append(f"Practice & verify '{ep.intent}' with owner guidance (ZPD)")
            if len(goals) >= 2:
                break

        for blocker in snap.next_stage_blockers:
            goals.append(f"Unlock {snap.next_stage_name}: {blocker}")

        if not goals:
            goals.append("Refine multi-device proactive routines while honoring safety tiers")
        return goals[:5]
