"""Home Assistant / Matter REST bridge driver for universal smart-home IoT control."""

from __future__ import annotations

import re

import httpx

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier

_ENTITY_ID_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


def _valid_entity_id(entity_id: str) -> bool:
    return bool(_ENTITY_ID_RE.match(entity_id.strip().lower()))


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
                    DeviceCapability(name="set_light", description="Turn a light on or off (optional brightness 0-255).", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "state": "on|off", "brightness": "integer"}),
                    DeviceCapability(name="set_climate", description="Set thermostat target temperature (°C).", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "target_c": "number"}),
                    DeviceCapability(name="set_fan", description="Turn a smart fan on or off.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "state": "on|off"}),
                    DeviceCapability(name="set_media_volume", description="Set smart speaker/TV volume (0-100).", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "level": "integer"}),
                    DeviceCapability(name="call_scene", description="Activate a Home Assistant scene.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string"}),
                    DeviceCapability(name="lock_door", description="Lock a smart door lock.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string"}),
                    DeviceCapability(name="unlock_door", description="Unlock a smart lock (always confirms).", risk_tier=RiskTier.CRITICAL, parameters_schema={"entity_id": "string"}),
                ],
            )
        ]

    async def execute(self, request: ActionRequest) -> ActionResult:
        action = request.action
        params = request.params
        if action != "status":
            eid = str(params.get("entity_id", "")).strip().lower()
            if not _valid_entity_id(eid):
                return ActionResult(
                    request_id=request.id,
                    device_id=request.device_id,
                    action=action,
                    ok=False,
                    message=f"Invalid Home Assistant entity_id: {eid!r}.",
                )
        else:
            eid = ""

        async with httpx.AsyncClient(timeout=15.0) as client:
            if action == "status":
                resp = await client.get(f"{self.base_url}/api/states", headers=self._headers())
                resp.raise_for_status()
                items = resp.json()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Discovered {len(items)} Home Assistant entities.", data={"count": len(items)})
            if action == "set_light":
                service = "turn_on" if str(params.get("state", "on")).lower() == "on" else "turn_off"
                body: dict[str, object] = {"entity_id": eid}
                if service == "turn_on" and "brightness" in params:
                    body["brightness"] = max(0, min(255, int(params["brightness"])))
                resp = await client.post(
                    f"{self.base_url}/api/services/light/{service}",
                    headers=self._headers(),
                    json=body,
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Called light.{service} on {eid}.")
            if action == "set_climate":
                temp = float(params.get("target_c", 22))
                resp = await client.post(
                    f"{self.base_url}/api/services/climate/set_temperature",
                    headers=self._headers(),
                    json={"entity_id": eid, "temperature": temp},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Set {eid} target temperature to {temp}°C.")
            if action == "set_fan":
                service = "turn_on" if str(params.get("state", "on")).lower() == "on" else "turn_off"
                resp = await client.post(
                    f"{self.base_url}/api/services/fan/{service}",
                    headers=self._headers(),
                    json={"entity_id": eid},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Called fan.{service} on {eid}.")
            if action == "set_media_volume":
                level = max(0, min(100, int(params.get("level", 40))))
                resp = await client.post(
                    f"{self.base_url}/api/services/media_player/volume_set",
                    headers=self._headers(),
                    json={"entity_id": eid, "volume_level": round(level / 100.0, 2)},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Set {eid} volume to {level}%.")
            if action == "call_scene":
                resp = await client.post(
                    f"{self.base_url}/api/services/scene/turn_on",
                    headers=self._headers(),
                    json={"entity_id": eid},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Activated scene {eid}.")
            if action == "lock_door":
                resp = await client.post(
                    f"{self.base_url}/api/services/lock/lock",
                    headers=self._headers(),
                    json={"entity_id": eid},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Locked {eid}.")
            if action == "unlock_door":
                resp = await client.post(
                    f"{self.base_url}/api/services/lock/unlock",
                    headers=self._headers(),
                    json={"entity_id": eid},
                )
                resp.raise_for_status()
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Unlocked {eid}.")
        return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Unsupported IoT action '{action}'.")
