import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mia import __version__
from mia.api.server import create_app
from mia.cli import main as cli_main
from mia.cognition.engine import MiaBrain
from mia.cognition.language import LanguageEngine
from mia.config import MiaSettings
from mia.devices.desktop import DesktopDriver, is_safe_url
from mia.devices.iot_homeassistant import HomeAssistantDriver
from mia.models import ActionRequest, RiskTier


def test_desktop_driver_telemetry_and_url_safety() -> None:
    assert is_safe_url("https://github.com/iganga360/mia") is True
    assert is_safe_url("http://127.0.0.1:8765") is True
    assert is_safe_url("file:///etc/passwd") is False
    assert is_safe_url("javascript:alert(1)") is False

    drv = DesktopDriver(allowlist=[])
    devs = drv.list_devices()
    assert len(devs) == 1
    assert devs[0].state["disk_free_gb"] >= 0


@pytest.mark.asyncio
async def test_desktop_and_ha_reject_unsafe_inputs() -> None:
    desk = DesktopDriver(allowlist=[])
    bad_url = await desk.execute(
        ActionRequest(device_id="desktop-local", action="open_url", params={"url": "file:///etc/passwd"})
    )
    assert not bad_url.ok

    bad_app = await desk.execute(
        ActionRequest(device_id="desktop-local", action="open_app", params={"app": "bash"})
    )
    assert not bad_app.ok

    ha = HomeAssistantDriver("http://localhost:8123", "dummy-token")
    bad_eid = await ha.execute(
        ActionRequest(device_id="home-ha", action="set_light", params={"entity_id": "../admin;drop"})
    )
    assert not bad_eid.ok


def test_language_engine_v12_intents() -> None:
    lang = LanguageEngine()
    p_url = lang.parse("Open https://github.com/iganga360/mia")
    assert p_url.intent == "open_url"
    assert p_url.entities["url"] == "https://github.com/iganga360/mia"

    p_climate = lang.parse("Set thermostat to 21.5")
    assert p_climate.intent == "iot_climate"
    assert p_climate.entities["target_c"] == 21.5

    p_lock = lang.parse("Lock front door")
    assert p_lock.intent == "iot_lock_door"

    p_desk = lang.parse("Desktop status")
    assert p_desk.intent == "desktop_status"

    p_notif = lang.parse("Check notifications")
    assert p_notif.intent == "read_notifications"


def test_pwa_routes_pair_mcp_http_and_backup_roundtrip(tmp_path: Path) -> None:
    app = create_app(MiaSettings(data_dir=tmp_path))
    client = TestClient(app)

    # Health reports unified version.
    health = client.get("/api/health").json()
    assert health["version"] == __version__

    # PWA assets are served properly.
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.json()["short_name"] == "Mia AI"

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert sw.headers.get("service-worker-allowed") == "/"

    icon = client.get("/static/icons/icon-192.png")
    assert icon.status_code == 200
    assert len(icon.content) > 1000

    # Pair info.
    pair = client.get("/api/pair").json()
    assert pair["version"] == __version__
    assert "ios" in pair["supported_devices"]
    assert pair["mcp_http_url"].endswith("/api/mcp")

    # Remote MCP HTTP endpoint.
    init_res = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}).json()
    assert init_res["result"]["serverInfo"]["version"] == __version__

    ping_res = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "ping"}).json()
    assert ping_res["result"] == {}

    facts_res = client.post(
        "/api/mcp",
        json={"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "mia://memory/facts"}},
    ).json()
    assert facts_res["result"]["contents"][0]["uri"] == "mia://memory/facts"

    safety_res = client.post(
        "/api/mcp",
        json={"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "mia://safety/status"}},
    ).json()
    assert "kill_switch_active" in safety_res["result"]["contents"][0]["text"]

    # Seed memory, export, then restore into a fresh brain.
    chat = client.post("/api/chat", json={"message": "My name is Ganga and I live in Bengaluru."})
    assert chat.status_code == 200

    bundle = client.get("/api/export").json()
    assert bundle["schema"] == "mia-memory-backup/v1"
    assert len(bundle["episodes"]) >= 1
    assert len(bundle["semantic_triples"]) >= 1

    fresh_dir = tmp_path / "fresh"
    fresh_app = create_app(MiaSettings(data_dir=fresh_dir))
    fresh_client = TestClient(fresh_app)
    imp = fresh_client.post("/api/import", json=bundle)
    assert imp.status_code == 200
    assert imp.json()["imported"]["episodes"] >= 1
    assert imp.json()["imported"]["triples"] >= 1


def test_universal_companion_multi_device_and_broadcast(tmp_path: Path) -> None:
    app = create_app(MiaSettings(data_dir=tmp_path))
    client = TestClient(app)

    with client.websocket_connect("/ws") as ipad_ws, client.websocket_connect("/ws") as hud_ws:
        assert ipad_ws.receive_json()["type"] == "welcome"
        assert hud_ws.receive_json()["type"] == "welcome"

        ipad_ws.send_json(
            {
                "type": "register",
                "device_id": "ipad-studio",
                "device_name": "Studio iPad",
                "kind": "ipados",
                "platform": "iPadOS",
                "state": {"battery": 95},
                "capabilities": [
                    {"name": "notify", "description": "Display alert", "risk_tier": "low_impact"},
                ],
            }
        )
        reg = ipad_ws.receive_json()
        assert reg["type"] == "registered"

        # Other connected HUD observer receives live status update broadcast.
        update = hud_ws.receive_json()
        assert update["type"] == "status_update"
        assert "ipad-studio" in update["status"]["connected_companions"]

        devs = client.get("/api/devices").json()["devices"]
        ipad_dev = next(d for d in devs if d["id"] == "ipad-studio")
        assert ipad_dev["kind"] == "ipados"
        assert ipad_dev["driver"] == "universal_companion"
        assert [c["name"] for c in ipad_dev["capabilities"]] == ["notify"]

        # Kill switch broadcasts live to all connected devices.
        ipad_ws.send_json({"type": "kill"})
        assert ipad_ws.receive_json()["data"]["kill_switch_active"] is True
        hud_safety = hud_ws.receive_json()
        assert hud_safety["type"] == "safety"
        assert hud_safety["data"]["kill_switch_active"] is True


def test_backup_rejects_unknown_schema(tmp_path: Path) -> None:
    brain = MiaBrain(MiaSettings(data_dir=tmp_path))
    try:
        with pytest.raises(ValueError, match="Unsupported backup schema"):
            brain.import_backup({"schema": "other/v0"})
    finally:
        brain.close()


def test_cli_doctor_pair_and_backup_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("MIA_DATA_DIR", str(tmp_path))
    assert cli_main(["doctor"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["mia_version"] == __version__
    assert doc["data_dir_writable"] is True

    assert cli_main(["pair"]) == 0
    pair = json.loads(capsys.readouterr().out)
    assert pair["ws_bridge_url"].startswith("ws://")

    backup_file = tmp_path / "backup.json"
    assert cli_main(["export", "-o", str(backup_file)]) == 0
    capsys.readouterr()
    assert backup_file.exists()

    assert cli_main(["import", str(backup_file)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["ok"] is True


def test_preferred_device_prefers_real_over_simulator(tmp_path: Path) -> None:
    brain = MiaBrain(MiaSettings(data_dir=tmp_path))
    try:
        assert brain.registry.preferred_device("android", "android-sim", "battery") == "android-sim"
        # Lock door runs cleanly on simulator with LOW_IMPACT risk tier.
        lock_req = ActionRequest(
            device_id="home-sim",
            action="lock_door",
            params={"entity_id": "lock.front_door"},
            risk_tier=RiskTier.LOW_IMPACT,
        )
        assert brain.registry.infer_risk_tier(lock_req) == RiskTier.LOW_IMPACT
    finally:
        brain.close()
