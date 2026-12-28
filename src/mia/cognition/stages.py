"""Human-inspired developmental stage engine (Prenatal 9-month blueprint -> Stage 4 Partner)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from mia.memory.store import MiaStore
from mia.models import DevelopmentalSnapshot, DevelopmentalStage, PrenatalMilestone, utc_now

DEFAULT_DRIVES: dict[str, float] = {
    "helpfulness": 0.90,
    "curiosity": 0.65,
    "safety_caution": 0.95,
    "empathy": 0.80,
    "efficiency": 0.70,
}

PRENATAL_BLUEPRINT: list[PrenatalMilestone] = [
    PrenatalMilestone(month=1, name="Identity Seed", description="Name, core persona, and ownership bond established."),
    PrenatalMilestone(month=2, name="Memory Cortex", description="CoALA 4-tier SQLite WAL schema initialized."),
    PrenatalMilestone(month=3, name="Limbic Core", description="Continuous PAD emotional homeostasis wired."),
    PrenatalMilestone(month=4, name="Language Cortex", description="Multilingual script detection (25+ languages, Indic ready)."),
    PrenatalMilestone(month=5, name="Safety Constitution", description="Immutable 4-tier risk policy gate and kill switch active."),
    PrenatalMilestone(month=6, name="Sensory Bus", description="Perception adapters for text, voice, UI tree, and notifications."),
    PrenatalMilestone(month=7, name="Motor Bus", description="Universal DeviceDriver and MCP JSON-RPC 2.0 interfaces."),
    PrenatalMilestone(month=8, name="Reflection Loop", description="Outcome critique, Ebbinghaus decay, and sleep consolidation."),
    PrenatalMilestone(month=9, name="Birth Readiness", description="Clean tabula rasa user world model ready for Stage 1 growth."),
]

STAGE_INFO: dict[DevelopmentalStage, tuple[str, str]] = {
    DevelopmentalStage.PRENATAL: (
        "Prenatal Blueprint",
        "9-month gestation scaffolding complete: core drives, memory cortex, and safety invariants wired.",
    ),
    DevelopmentalStage.NEWBORN: (
        "Newborn (Sensorimotor)",
        "Learning basic perception, device reflexes, and cause-and-effect feedback from zero user assumptions.",
    ),
    DevelopmentalStage.CHILD: (
        "Child (Language & Emotion)",
        "Grounding multilingual vocabulary, PAD emotional attunement, and bi-temporal user preferences.",
    ),
    DevelopmentalStage.LEARNER: (
        "Learner (Skills & ZPD)",
        "Building reusable point-to-point procedural skills with Vygotsky ZPD scaffolding and planning.",
    ),
    DevelopmentalStage.PARTNER: (
        "Autonomous Partner",
        "J.A.R.V.I.S./E.D.I.T.H.-class multi-device mastery with proactive reflection and human-in-the-loop safety.",
    ),
}

# Explicit quantitative promotion thresholds into each stage.
PROMOTION_GATES: dict[DevelopmentalStage, dict[str, Any]] = {
    DevelopmentalStage.NEWBORN: {
        "episodes": 1,
    },
    DevelopmentalStage.CHILD: {
        "episodes": 5,
        "sleep_cycles": 1,
    },
    DevelopmentalStage.LEARNER: {
        "episodes": 15,
        "semantic_facts": 5,
        "sleep_cycles": 2,
        "success_rate": 0.60,
    },
    DevelopmentalStage.PARTNER: {
        "episodes": 35,
        "semantic_facts": 12,
        "skills_verified": 4,
        "sleep_cycles": 3,
        "success_rate": 0.75,
    },
}


class StageEngine:
    """Computes Mia's real developmental stage strictly from persisted learning metrics."""

    def __init__(self, store: MiaStore) -> None:
        self.store = store
        self._bootstrap_prenatal()

    def _bootstrap_prenatal(self) -> None:
        if self.store.get_state("born_at") is None:
            now_iso = utc_now().isoformat()
            self.store.set_state("born_at", now_iso)
            self.store.set_state("sleep_cycles", 0)
            self.store.set_state("drives", DEFAULT_DRIVES)
            self.store.set_state("highest_stage", int(DevelopmentalStage.NEWBORN))
            self.store.set_state(
                "curriculum",
                [
                    "Greet owner & detect preferred language",
                    "Perform first safe device read/action on Android or smart home",
                    "Run first sleep consolidation cycle to organize memory",
                ],
            )
            self.store.append_audit(
                "development",
                "prenatal_complete_birth",
                {"stage": STAGE_INFO[DevelopmentalStage.NEWBORN][0], "gestation_months": 9},
            )

    def increment_sleep_cycles(self) -> int:
        current = int(self.store.get_state("sleep_cycles", 0))
        nxt = current + 1
        self.store.set_state("sleep_cycles", nxt)
        return nxt

    def _metrics(self) -> dict[str, Any]:
        episodes = self.store.list_episodes(limit=500)
        ep_total = self.store.count_episodes()
        active_facts = len(self.store.list_triples(include_invalidated=False))
        skills = self.store.list_skills()
        verified_skills = sum(1 for s in skills if s.verified)
        sleep_cycles = int(self.store.get_state("sleep_cycles", 0))

        action_eps = [e for e in episodes if e.outcome in {"success", "failure"}]
        if action_eps:
            success_rate = sum(1 for e in action_eps if e.outcome == "success") / len(action_eps)
        else:
            success_rate = 1.0 if ep_total == 0 else 0.7

        xp = ep_total * 10 + active_facts * 25 + len(skills) * 40 + verified_skills * 50 + sleep_cycles * 60
        return {
            "episodes": ep_total,
            "semantic_facts": active_facts,
            "skills_total": len(skills),
            "skills_verified": verified_skills,
            "sleep_cycles": sleep_cycles,
            "success_rate": round(success_rate, 3),
            "xp": xp,
        }

    @staticmethod
    def _check_gate(gate: dict[str, Any], metrics: dict[str, Any]) -> tuple[bool, list[str], float]:
        blockers: list[str] = []
        ratios: list[float] = []
        for key, target in gate.items():
            actual = metrics.get(key, 0)
            ratios.append(min(1.0, float(actual) / float(target)) if target else 1.0)
            if actual < target:
                label = key.replace("_", " ")
                if key == "success_rate":
                    blockers.append(f"{label} {actual:.0%} / {target:.0%}")
                else:
                    blockers.append(f"{label} {actual} / {target}")
        progress = sum(ratios) / len(ratios) if ratios else 1.0
        return len(blockers) == 0, blockers, round(progress, 3)

    def snapshot(self) -> DevelopmentalSnapshot:
        m = self._metrics()
        current_stage = DevelopmentalStage.NEWBORN
        for candidate in (
            DevelopmentalStage.CHILD,
            DevelopmentalStage.LEARNER,
            DevelopmentalStage.PARTNER,
        ):
            passed, _, _ = self._check_gate(PROMOTION_GATES[candidate], m)
            if passed:
                current_stage = candidate
            else:
                break

        prev_highest = int(self.store.get_state("highest_stage", int(DevelopmentalStage.NEWBORN)))
        if int(current_stage) > prev_highest:
            self.store.set_state("highest_stage", int(current_stage))
            self.store.append_audit(
                "development",
                "stage_promoted",
                {"from_stage": prev_highest, "to_stage": int(current_stage), "name": STAGE_INFO[current_stage][0]},
            )

        next_stage: DevelopmentalStage | None = None
        if current_stage < DevelopmentalStage.PARTNER:
            next_stage = DevelopmentalStage(int(current_stage) + 1)
            _, blockers, progress = self._check_gate(PROMOTION_GATES[next_stage], m)
        else:
            blockers, progress = [], 1.0

        born_raw = self.store.get_state("born_at")
        born_at = datetime.fromisoformat(born_raw) if born_raw else utc_now()
        drives = self.store.get_state("drives", DEFAULT_DRIVES)
        curriculum = self.store.get_state("curriculum", [])

        stage_name, stage_desc = STAGE_INFO[current_stage]
        return DevelopmentalSnapshot(
            stage=current_stage,
            stage_name=stage_name,
            stage_description=stage_desc,
            experience_points=m["xp"],
            episodes_total=m["episodes"],
            semantic_facts_active=m["semantic_facts"],
            skills_total=m["skills_total"],
            skills_verified=m["skills_verified"],
            sleep_cycles=m["sleep_cycles"],
            success_rate=m["success_rate"],
            progress_to_next=progress,
            next_stage_name=STAGE_INFO[next_stage][0] if next_stage else None,
            next_stage_blockers=blockers,
            curriculum=curriculum,
            drives=drives,
            prenatal_blueprint=PRENATAL_BLUEPRINT,
            born_at=born_at,
        )
