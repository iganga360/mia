from pathlib import Path

from fastapi.testclient import TestClient

from mia.api.server import create_app
from mia.config import MiaSettings


def test_companion_register_telemetry_sleep_and_resume_over_ws(tmp_path: Path) -> None:
    app = create_app(MiaSettings(data_dir=tmp_path))
    client = TestClient(app)

    with client.websocket_connect("/ws") as ws:
        welcome = ws.receive_json()
        assert welcome["type"] == "welcome"

        ws.send_json(
            {
                "type": "register",
                "device_id": "pixel-ganga",
                "device_name": "Ganga's Android Phone",
                "state": {"battery": 91},
            }
        )
        reg = ws.receive_json()
        assert reg["type"] == "registered"
        assert "pixel-ganga" in reg["status"]["connected_companions"]

        devs = client.get("/api/devices").json()["devices"]
        assert any(d["id"] == "pixel-ganga" and d["driver"] == "android_companion" for d in devs)

        ws.send_json({"type": "telemetry", "device_id": "pixel-ganga", "payload": {"battery": 89}})
        assert ws.receive_json()["ok"] is True

        ws.send_json({"type": "sleep"})
        slp = ws.receive_json()
        assert slp["type"] == "sleep_report"
        assert slp["data"]["cycle_number"] == 1

        ws.send_json({"type": "kill"})
        assert ws.receive_json()["data"]["kill_switch_active"] is True

        ws.send_json({"type": "resume"})
        assert ws.receive_json()["data"]["kill_switch_active"] is False

        ws.send_json({"type": "chat", "message": "Unlock front door"})
        chat = ws.receive_json()
        assert chat["type"] == "chat_response"
        ticket_id = chat["data"]["pending_confirmations"][0]["id"]

        ws.send_json({"type": "confirm", "confirmation_id": ticket_id, "approved": False})
        cfm = ws.receive_json()
        assert cfm["type"] == "confirmation_update"
        assert cfm["data"]["status"] == "denied"

    # After disconnect, companion is cleanly unregistered.
    assert "pixel-ganga" not in client.get("/api/health").json()["connected_companions"]
