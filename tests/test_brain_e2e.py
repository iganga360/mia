from pathlib import Path

import pytest

from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings
from mia.models import DevelopmentalStage


@pytest.mark.asyncio
async def test_mia_human_growth_lifecycle_e2e(tmp_path: Path) -> None:
    brain = MiaBrain(MiaSettings(data_dir=tmp_path))
    try:
        # Newborn stage initially
        assert brain.growth_snapshot().stage == DevelopmentalStage.NEWBORN

        # Learn personal facts & Indic language
        r1 = await brain.process("Hello Mia! My name is Ganga and I live in Bengaluru.")
        assert "name = Ganga" in " ".join(r1.learned_facts)
        r2 = await brain.process("ನಮಸ್ಕಾರ ಮಿಯಾ")
        assert r2.language == "kn"

        # Unknown workflow triggers Vygotsky ZPD scaffolding instead of hallucinating
        r_unk = await brain.process("Configure my evening automated routine workflow")
        assert r_unk.thought.mode == "scaffold"

        # Teach a multi-step skill & invoke it
        brain.teach_skill(
            name="study_mode",
            trigger_phrases=["start study mode"],
            steps=[
                {"device_id": "home-sim", "action": "set_light", "params": {"entity_id": "light.living_room", "state": "on"}},
                {"device_id": "android-sim", "action": "set_volume", "params": {"level": 15}},
            ],
        )
        r_sk = await brain.process("Please start study mode")
        assert r_sk.thought.matched_skill == "study_mode"
        assert all(a.ok for a in r_sk.actions)

        # Critical action waits for explicit owner confirmation
        r_crit = await brain.process("Unlock front door")
        assert r_crit.thought.mode == "confirm"
        assert len(r_crit.pending_confirmations) == 1
        ticket_id = r_crit.pending_confirmations[0].id
        approved = await brain.resolve_confirmation(ticket_id, approved=True)
        assert approved["ok"] is True

        # Sleep consolidates and promotes stage
        report = brain.sleep()
        assert report.cycle_number == 1
        assert brain.growth_snapshot().stage >= DevelopmentalStage.CHILD

        # Kill switch freezes subsequent actuations
        await brain.process("emergency stop")
        r_blk = await brain.process("Turn on bedroom light")
        assert r_blk.thought.mode == "blocked"
    finally:
        brain.close()
