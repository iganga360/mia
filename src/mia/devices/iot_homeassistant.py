"""Home Assistant / Matter REST bridge driver for universal smart-home IoT control."""

from __future__ import annotations

import httpx

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier


class HomeAssistantDriver(DeviceDriver):
    """Controls Matter, Zigbee, Wi-Fi, and Z-Wave devices via Home Assistant REST API."""

    driver_name = "home_assistant"

    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}

    def list_devices(self) -> list[DeviceInfo]:
        return [
            DeviceInfo(
                id="home-ha",
                name="Home Assistant / Matter Hub",
                kind="iot",
                driver=self.driver_name,
                online=True,
                state={"url": self.base_url},
                capabilities=[
                    DeviceCapability(name="status", description="Fetch entity states from Home Assistant.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="set_light", description="Turn a light on or off.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "state": "on|off"}),
                    DeviceCapability(name="unlock_door", description="Unlock a smart lock (always confirms).", risk_tier=RiskTier.CRITICAL, parameters_schema={"entity_id": "string"}),
                ],
            )
        ]

    async def execute(self, request: ActionRequest) -> ActionResult:
        action = request.action
        params = request.params
        async with httpx.AsyncClient(timeout=15.0) as client:
            if action == "status":
                resp = await client.get(f"{self.base_url}/api/states", headers=self._headers())
                resp.raise_for_status()
                items = resp.json()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Discovered {len(items)} Home Assistant entities.", data={"count": len(items)})
            if action == "set_light":
                eid = str(params.get("entity_id", ""))
                service = "turn_on" if str(params.get("state", "on")).lower() == "on" else "turn_off"
                resp = await client.post(
                    f"{self.base_url}/api/services/light/{service}",
                    headers=self._headers(),
                    json={"entity_id": eid},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Called light.{service} on {eid}.")
            if action == "unlock_door":
                eid = str(params.get("entity_id", ""))
                resp = await client.post(
                    f"{self.base_url}/api/services/lock/unlock",
                    headers=self._headers(),
                    json={"entity_id": eid},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Unlocked {eid}.")
        return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Unsupported IoT action '{action}'.")
