from datetime import timedelta
from pathlib import Path

from mia.cognition.stages import StageEngine
from mia.memory.consolidation import SleepConsolidator
from mia.memory.manager import MemoryManager, ebbinghaus_retention
from mia.memory.store import MiaStore
from mia.models import Episode, utc_now


def test_bitemporal_semantic_invalidation(tmp_path: Path) -> None:
    store = MiaStore(tmp_path / "mia.db")
    try:
        mem = MemoryManager(store)
        _, sup1 = mem.upsert_fact("user", "home_city", "Bengaluru")
        assert not sup1
        _, sup2 = mem.upsert_fact("user", "home_city", "Mysuru")
        assert sup2
        assert mem.get_fact_value("user", "home_city") == "Mysuru"
        all_city = store.list_triples(subject="user", predicate="home_city", include_invalidated=True)
        assert len(all_city) == 2
        assert sum(1 for t in all_city if t.is_active) == 1
        assert sum(1 for t in all_city if not t.is_active) == 1
    finally:
        store.close()


def test_ebbinghaus_decay_and_sleep_consolidation_crystallizes_skill(tmp_path: Path) -> None:
    store = MiaStore(tmp_path / "mia.db")
    try:
        mem = MemoryManager(store)
        stages = StageEngine(store)
        consolidator = SleepConsolidator(mem, stages)

        now = utc_now()
        fresh = ebbinghaus_retention(now, importance=0.5, access_count=0, now=now)
        old = ebbinghaus_retention(now - timedelta(days=30), importance=0.1, access_count=0, now=now)
        assert fresh > old and old < 0.12

        # Add one stale low-salience episode that should be pruned during sleep.
        stale = Episode(
            timestamp=now - timedelta(days=45),
            user_input="random chatter",
            mia_response="ok",
            outcome="neutral",
            importance=0.1,
        )
        mem.record_episode(stale)

        # Add two repeated successful device trajectories -> should crystallize a procedural skill.
        for _ in range(2):
            mem.record_episode(
                Episode(
                    user_input="dim bedroom lamp",
                    mia_response="Done",
                    intent="iot_light",
                    outcome="success",
                    importance=0.7,
                    actions_taken=[
                        {
                            "device_id": "home-sim",
                            "action": "set_light",
                            "params": {"entity_id": "light.bedroom", "state": "off"},
                            "ok": True,
                        }
                    ],
                )
            )

        report = consolidator.consolidate()
        assert report.episodes_pruned == 1
        assert len(report.skills_crystallized) == 1
        skill = store.get_skill_by_name(report.skills_crystallized[0])
        assert skill is not None and skill.origin == "crystallized" and skill.verified
    finally:
        store.close()
