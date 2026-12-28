from pathlib import Path

from fastapi.testclient import TestClient

from mia.api.server import create_app
from mia.config import MiaSettings


def test_api_rest_and_token_auth(tmp_path: Path) -> None:
    app = create_app(MiaSettings(data_dir=tmp_path, bridge_token="secret-test-token"))
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    assert client.get("/").status_code == 200
    assert client.get("/api/status").status_code == 401

    headers = {"Authorization": "Bearer secret-test-token"}
    st = client.get("/api/status", headers=headers)
    assert st.status_code == 200
    assert st.json()["name"] == "Mia"

    chat = client.post("/api/chat", headers=headers, json={"message": "Check my battery"})
    assert chat.status_code == 200
    assert chat.json()["actions"][0]["ok"] is True

    sleep = client.post("/api/sleep", headers=headers)
    assert sleep.status_code == 200
    assert sleep.json()["cycle_number"] == 1

    kill = client.post("/api/safety/kill", headers=headers)
    assert kill.json()["kill_switch_active"] is True
    resume = client.post("/api/safety/resume", headers=headers)
    assert resume.json()["kill_switch_active"] is False

    with client.websocket_connect("/ws?token=secret-test-token") as ws:
        welcome = ws.receive_json()
        assert welcome["type"] == "welcome"
        ws.send_json({"type": "ping"})
        assert ws.receive_json()["type"] == "pong"
