"""Live WebSocket hub and DeviceDriver for connected Android Companion App instances."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier


@dataclass
class ConnectedCompanion:
    """State tracked for one active Android companion WebSocket connection."""

    device_id: str
    device_name: str
    websocket: WebSocket
    state: dict[str, Any] = field(default_factory=dict)


class AndroidCompanionHub(DeviceDriver):
    """Bridges Mia's DeviceRegistry to real Android devices connected via /ws."""

    driver_name = "android_companion"

    def __init__(self, command_timeout: float = 12.0) -> None:
        self.command_timeout = command_timeout
        self._companions: dict[str, ConnectedCompanion] = {}
        self._pending: dict[str, asyncio.Future[dict[str, Any]]] = {}

    def register(
        self,
        device_id: str,
        device_name: str,
        websocket: WebSocket,
        state: dict[str, Any] | None = None,
    ) -> ConnectedCompanion:
        clean_id = device_id.strip() or "android-companion"
        comp = ConnectedCompanion(
            device_id=clean_id,
            device_name=device_name.strip() or "Mia Android Companion",
            websocket=websocket,
            state=dict(state or {}),
        )
        self._companions[clean_id] = comp
        return comp

    def unregister(self, device_id: str, websocket: WebSocket | None = None) -> None:
        existing = self._companions.get(device_id)
        if existing is None:
            return
        if websocket is not None and existing.websocket is not websocket:
            return
        self._companions.pop(device_id, None)

    def update_telemetry(self, device_id: str, payload: dict[str, Any]) -> None:
        comp = self._companions.get(device_id)
        if comp is not None:
            comp.state.update(payload)

    def resolve_result(self, request_id: str, payload: dict[str, Any]) -> bool:
        fut = self._pending.pop(request_id, None)
        if fut is not None and not fut.done():
            fut.set_result(payload)
            return True
        return False

    def connected_ids(self) -> list[str]:
        return list(self._companions.keys())

    def list_devices(self) -> list[DeviceInfo]:
        caps = [
            DeviceCapability(name="battery", description="Read real Android battery state.", risk_tier=RiskTier.READ_ONLY),
            DeviceCapability(name="read_screen", description="Read visible UI labels via AccessibilityService.", risk_tier=RiskTier.READ_ONLY),
            DeviceCapability(name="notifications", description="Read active notification summaries (opt-in).", risk_tier=RiskTier.READ_ONLY),
            DeviceCapability(name="global_nav", description="HOME, BACK, RECENTS, or NOTIFICATIONS.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"action": "string"}),
            DeviceCapability(name="open_app", description="Launch installed app by package or alias.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"app": "string"}),
            DeviceCapability(name="set_volume", description="Set media volume 0-100.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"level": "integer"}),
            DeviceCapability(name="tap", description="Tap screen coordinate (x, y).", risk_tier=RiskTier.SENSITIVE, parameters_schema={"x": "number", "y": "number"}),
            DeviceCapability(name="swipe", description="Swipe between screen coordinates.", risk_tier=RiskTier.SENSITIVE),
            DeviceCapability(name="type", description="Enter text into the focused field.", risk_tier=RiskTier.SENSITIVE, parameters_schema={"text": "string"}),
        ]
        return [
            DeviceInfo(
                id=c.device_id,
                name=c.device_name,
                kind="android",
                driver=self.driver_name,
                online=True,
                state=dict(c.state),
                capabilities=caps,
            )
            for c in self._companions.values()
        ]

    async def execute(self, request: ActionRequest) -> ActionResult:
        comp = self._companions.get(request.device_id)
        if comp is None:
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=request.action,
                ok=False,
                message=f"Android companion '{request.device_id}' is not connected.",
            )
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[dict[str, Any]] = loop.create_future()
        self._pending[request.id] = fut
        try:
            await comp.websocket.send_json(
                {
                    "type": "execute_action",
                    "request_id": request.id,
                    "action": request.action,
                    "params": request.params,
                    "risk_tier": request.risk_tier.value,
                }
            )
            reply = await asyncio.wait_for(fut, timeout=self.command_timeout)
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=request.action,
                ok=bool(reply.get("ok", False)),
                message=str(reply.get("message", "")),
                data=dict(reply.get("data") or {}),
            )
        except TimeoutError:
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=request.action,
                ok=False,
                message=f"Timed out waiting for Android companion '{request.device_id}' response.",
            )
        except Exception as exc:  # noqa: BLE001
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=request.action,
                ok=False,
                message=f"Companion dispatch error: {exc}",
            )
        finally:
            self._pending.pop(request.id, None)
