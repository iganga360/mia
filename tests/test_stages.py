from pathlib import Path

from mia.cognition.stages import PRENATAL_BLUEPRINT, StageEngine
from mia.memory.store import MiaStore
from mia.models import DevelopmentalStage, Episode


def test_prenatal_blueprint_has_nine_months(tmp_path: Path) -> None:
    store = MiaStore(tmp_path / "mia.db")
    try:
        stages = StageEngine(store)
        snap = stages.snapshot()
        assert len(PRENATAL_BLUEPRINT) == 9
        assert [m.month for m in snap.prenatal_blueprint] == list(range(1, 10))
        assert snap.stage == DevelopmentalStage.NEWBORN
        assert snap.episodes_total == 0
        assert snap.next_stage_name is not None
    finally:
        store.close()


def test_stage_advances_to_child_after_episodes_and_sleep(tmp_path: Path) -> None:
    store = MiaStore(tmp_path / "mia.db")
    try:
        stages = StageEngine(store)
        for i in range(6):
            store.save_episode(
                Episode(user_input=f"hi {i}", mia_response="hello", outcome="success")
            )
        assert stages.snapshot().stage == DevelopmentalStage.NEWBORN
        stages.increment_sleep_cycles()
        snap = stages.snapshot()
        assert snap.stage == DevelopmentalStage.CHILD
        assert snap.experience_points > 100
    finally:
        store.close()
