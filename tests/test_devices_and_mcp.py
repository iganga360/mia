from pathlib import Path

import pytest

from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings
from mia.devices.android_adb import AndroidAdbDriver
from mia.models import ActionRequest, RiskTier
from mia.protocols.mcp_server import MiaMcpServer


@pytest.mark.asyncio
async def test_adb_rejects_malicious_inputs() -> None:
    with pytest.raises(ValueError):
        AndroidAdbDriver(serial="bad; rm -rf /")

    drv = AndroidAdbDriver()
    res = await drv.execute(
        ActionRequest(
            device_id="adb:default",
            action="open_app",
            params={"app": "com.bad;reboot"},
            risk_tier=RiskTier.LOW_IMPACT,
        )
    )
    assert not res.ok


@pytest.mark.asyncio
async def test_mcp_server_initialize_tools_and_safety(tmp_path: Path) -> None:
    brain = MiaBrain(MiaSettings(data_dir=tmp_path))
    try:
        mcp = MiaMcpServer(brain)
        init_resp = await mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init_resp["result"]["serverInfo"]["name"] == "mia-agent"

        tools_resp = await mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
        assert "mia_chat" in tool_names and "mia_execute_device_action" in tool_names

        # CRITICAL action over MCP must still stop behind confirmation gate.
        exec_resp = await mcp.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "mia_execute_device_action",
                    "arguments": {"device_id": "home-sim", "action": "unlock_door", "params": {}},
                },
            }
        )
        assert "requires_confirmation" in exec_resp["result"]["content"][0]["text"]

        res_resp = await mcp.handle_request(
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "mia://state/growth"}}
        )
        assert "Newborn" in res_resp["result"]["contents"][0]["text"]
    finally:
        brain.close()
