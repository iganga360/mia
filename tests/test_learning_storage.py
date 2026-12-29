import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from mia.api.server import create_app
from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings
from mia.models import Episode


@pytest.fixture(params=["sqlite", "mongodb"])
def settings(request, tmp_path):
    uri = None
    name = "mia_test_" + uuid4().hex
    if request.param == "mongodb":
        uri = os.getenv("MIA_TEST_MONGODB_URI")
        if not uri:
            pytest.skip("Provide a disposable MIA_TEST_MONGODB_URI")
    try:
        yield MiaSettings(
            data_dir=tmp_path, mongodb_uri=uri, mongodb_database=name, bridge_token=None
        )
    finally:
        if uri:
            from pymongo import MongoClient

            with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
                client.drop_database(name)


def test_learning_survives_restart(settings):
    with TestClient(create_app(settings)) as client:

        def say(message):
            response = client.post("/api/chat", json={"message": message})
            assert response.status_code == 200
            return response.json()

        assert client.get("/api/status").json()["storage"] == (
            "mongodb" if settings.mongodb_uri else "sqlite"
        )
        say("My favorite color is blue")
        say("My favorite color is green")
        note = say("Remember that unlock front door is an example")
        assert not note["actions"] and not note["pending_confirmations"]
        assert note["learned_facts"]
        key = note["episode_id"]
        assert client.post(f"/api/episodes/{key}/feedback", json={"score": -1}).is_success
        assert client.post("/api/sleep").is_success
        assert client.post("/api/safety/kill").is_success
    with TestClient(create_app(settings)) as client:
        mem = client.get("/api/memory").json()
        assert [f["object"] for f in mem["facts_active"] if f["predicate"] == "favorite_color"] == [
            "green"
        ]
        assert any(f["object"] == "blue" for f in mem["facts_historical"])
        assert any(e["id"] == key and e["user_feedback"] == -1 for e in mem["episodes"])
        assert client.get("/api/status").json()["safety"]["kill_switch_active"]
        assert client.get("/api/audit").json()["events"]


def test_feedback_controls_recall_and_consolidation(settings):
    brain = MiaBrain(settings)
    try:
        for i in range(2):
            ep = Episode(
                user_input="dim lamp",
                mia_response="ok",
                outcome="success",
                intent="iot_light",
                actions_taken=[{"device_id": "home-sim", "action": "set_light", "ok": True}],
            )
            brain.memory.record_episode(ep)
            brain.provide_feedback(ep.id, 1 if i == 0 else -1)
        assert len(brain.memory.recall_episodes("lamp")) == 1
        assert not brain.sleep().skills_crystallized
        brain.provide_feedback(ep.id, 1)
        assert len(brain.memory.recall_episodes("lamp")) == 2
        assert brain.sleep().skills_crystallized
        assert brain.store.list_skills()
    finally:
        brain.close()


def test_no_silent_fallback(tmp_path):
    settings = MiaSettings(data_dir=tmp_path, mongodb_uri="invalid://private-value")
    assert "private-value" not in repr(settings)
    with pytest.raises(RuntimeError) as error:
        MiaBrain(settings)
    assert "private-value" not in str(error.value)
    assert not (tmp_path / "mia.db").exists()
