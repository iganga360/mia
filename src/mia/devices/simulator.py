"""Built-in stateful virtual devices so Mia works and demonstrates growth out of the box."""

from __future__ import annotations

from typing import Any

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier


class SimulatorDriver(DeviceDriver):
    """Virtual Android phone, workstation, and Matter-style smart home hub."""

    driver_name = "simulator"

    def __init__(self) -> None:
        self._states: dict[str, dict[str, Any]] = {
            "android-sim": {
                "battery": 84,
                "charging": False,
                "volume": 45,
                "current_app": "launcher",
                "screen_on": True,
                "last_key": None,
                "messages_sent": [],
                "payments": [],
                "notifications": [
                    {"app": "calendar", "title": "Evening study session at 7 PM"},
                    {"app": "messages", "title": "Reminder: buy fresh coffee beans"},
                ],
            },
            "desktop-sim": {
                "cpu_percent": 18,
                "ram_percent": 42,
                "active_window": "VS Code",
                "volume": 60,
                "clipboard": "",
                "open_apps": ["terminal", "vscode", "browser"],
            },
            "home-sim": {
                "entities": {
                    "light.living_room": {"state": "off", "brightness": 80},
                    "light.bedroom": {"state": "off", "brightness": 50},
                    "climate.living_room": {"state": "cool", "target_c": 23},
                    "fan.bedroom": {"state": "off"},
                    "lock.front_door": {"state": "locked"},
                    "media_player.speaker": {"state": "idle", "volume": 40},
                }
            },
        }

    def list_devices(self) -> list[DeviceInfo]:
        return [
            DeviceInfo(
                id="android-sim",
                name="Virtual Android Phone",
                kind="android",
                driver=self.driver_name,
                online=True,
                state=dict(self._states["android-sim"]),
                capabilities=[
                    DeviceCapability(name="battery", description="Read battery & charging level.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="notifications", description="Read recent notifications.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="open_app", description="Launch an Android app.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"app": "string"}),
                    DeviceCapability(name="set_volume", description="Set media volume 0-100.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"level": "integer"}),
                    DeviceCapability(name="keyevent", description="Send navigation key (HOME, BACK, RECENTS).", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"key": "string"}),
                    DeviceCapability(name="tap", description="Tap screen coordinate (x, y).", risk_tier=RiskTier.SENSITIVE, parameters_schema={"x": "integer", "y": "integer"}),
                    DeviceCapability(name="send_message", description="Send SMS/chat message.", risk_tier=RiskTier.SENSITIVE, parameters_schema={"recipient": "string", "text": "string"}),
                    DeviceCapability(name="payment", description="Execute payment (simulated).", risk_tier=RiskTier.CRITICAL, parameters_schema={"summary": "string"}),
                    DeviceCapability(name="delete_data", description="Destructive delete (simulated).", risk_tier=RiskTier.CRITICAL, parameters_schema={"summary": "string"}),
                ],
            ),
            DeviceInfo(
                id="desktop-sim",
                name="Virtual Workstation",
                kind="desktop",
                driver=self.driver_name,
                online=True,
                state=dict(self._states["desktop-sim"]),
                capabilities=[
                    DeviceCapability(name="status", description="Read CPU/RAM telemetry.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="open_app", description="Open workstation app.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"app": "string"}),
                    DeviceCapability(name="set_clipboard", description="Set clipboard text.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"text": "string"}),
                ],
            ),
            DeviceInfo(
                id="home-sim",
                name="Virtual Smart Home (Matter)",
                kind="iot",
                driver=self.driver_name,
                online=True,
                state=dict(self._states["home-sim"]),
                capabilities=[
                    DeviceCapability(name="status", description="List home entity states.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="set_light", description="Toggle or dim a room light.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "state": "on|off"}),
                    DeviceCapability(name="set_climate", description="Set thermostat target temperature.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string", "target_c": "number"}),
                    DeviceCapability(name="lock_door", description="Lock front door lock.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"entity_id": "string"}),
                    DeviceCapability(name="unlock_door", description="Unlock front door lock.", risk_tier=RiskTier.CRITICAL, parameters_schema={"entity_id": "string"}),
                ],
            ),
        ]

    async def execute(self, request: ActionRequest) -> ActionResult:
        dev_id = request.device_id
        action = request.action
        params = request.params
        if dev_id not in self._states:
            return ActionResult(
                request_id=request.id,
                device_id=dev_id,
                action=action,
                ok=False,
                message=f"Unknown simulated device '{dev_id}'.",
            )
        state = self._states[dev_id]

        # Android simulator
        if dev_id == "android-sim":
            if action == "battery":
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Battery is at {state['battery']}% ({'charging' if state['charging'] else 'discharging'}).", data={"battery": state["battery"], "charging": state["charging"]})
            if action == "notifications":
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"{len(state['notifications'])} notification(s).", data={"notifications": state["notifications"]})
            if action == "open_app":
                app = str(params.get("app", "home")).strip()
                state["current_app"] = app
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Opened '{app}' on Virtual Android Phone.", data={"current_app": app})
            if action == "set_volume":
                level = max(0, min(100, int(params.get("level", 50))))
                state["volume"] = level
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Set phone volume to {level}%.", data={"volume": level})
            if action == "keyevent":
                key = str(params.get("key", "HOME")).upper()
                state["last_key"] = key
                if key == "HOME":
                    state["current_app"] = "launcher"
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Sent keyevent {key}.", data={"key": key})
            if action == "tap":
                x, y = int(params.get("x", 0)), int(params.get("y", 0))
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Tapped ({x}, {y}).", data={"x": x, "y": y})
            if action == "send_message":
                entry = {"recipient": str(params.get("recipient", "")), "text": str(params.get("text", ""))}
                state["messages_sent"].append(entry)
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Message sent to {entry['recipient']}.", data=entry)
            if action == "payment":
                summary = str(params.get("summary", ""))
                state["payments"].append(summary)
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Confirmed simulated payment: {summary}", data={"summary": summary})
            if action == "delete_data":
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message="Confirmed simulated destructive action (no real data removed).", data=dict(params))

        # Desktop simulator
        if dev_id == "desktop-sim":
            if action == "status":
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Workstation CPU {state['cpu_percent']}%, RAM {state['ram_percent']}%.", data=dict(state))
            if action == "open_app":
                app = str(params.get("app", "terminal"))
                if app not in state["open_apps"]:
                    state["open_apps"].append(app)
                state["active_window"] = app
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Opened '{app}' on Virtual Workstation.", data={"active_window": app})
            if action == "set_clipboard":
                state["clipboard"] = str(params.get("text", ""))
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message="Updated clipboard.", data={"length": len(state["clipboard"])})

        # Smart home simulator
        if dev_id == "home-sim":
            entities = state["entities"]
            if action == "status":
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"{len(entities)} smart-home entities online.", data={"entities": entities})
            if action == "set_light":
                eid = str(params.get("entity_id", "light.living_room"))
                target = str(params.get("state", "on")).lower()
                if eid not in entities:
                    entities[eid] = {"state": target, "brightness": 80}
                else:
                    entities[eid]["state"] = target
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Turned {eid} {target}.", data={"entity_id": eid, "state": target})
            if action == "set_climate":
                eid = str(params.get("entity_id", "climate.living_room"))
                temp = float(params.get("target_c", 23))
                entities[eid] = {"state": "cool", "target_c": temp}
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Set {eid} target to {temp}°C.", data={"entity_id": eid, "target_c": temp})
            if action == "lock_door":
                eid = str(params.get("entity_id", "lock.front_door"))
                entities[eid] = {"state": "locked"}
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Locked {eid}.", data={"entity_id": eid, "state": "locked"})
            if action == "unlock_door":
                eid = str(params.get("entity_id", "lock.front_door"))
                entities[eid] = {"state": "unlocked"}
                return ActionResult(request_id=request.id, device_id=dev_id, action=action, ok=True, message=f"Unlocked {eid} (confirmed by owner).", data={"entity_id": eid, "state": "unlocked"})

        return ActionResult(
            request_id=request.id,
            device_id=dev_id,
            action=action,
            ok=False,
            message=f"Unsupported action '{action}' on '{dev_id}'.",
        )
