"""Live Universal WebSocket hub and DeviceDriver for all connected companion devices.

Supports Android, iOS/iPadOS, Web/PWA, macOS, Windows, Linux, Wear OS / watches,
Smart TVs, Raspberry Pi, and custom MCP-aligned clients connected over ``/ws``.
Retains ``AndroidCompanionHub`` as the canonical class name for backward compatibility.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier, utc_now

KNOWN_DEVICE_KINDS: frozenset[str] = frozenset(
    {
        "android",
        "ios",
        "ipados",
        "web",
        "pwa",
        "desktop",
        "macos",
        "windows",
        "linux",
        "wearable",
        "tv",
        "iot",
        "browser",
        "raspberry_pi",
    }
)


def _default_android_capabilities() -> list[DeviceCapability]:
    return [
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


def _default_capabilities_for_kind(kind: str) -> list[DeviceCapability]:
    if kind == "android":
        return _default_android_capabilities()
    if kind in {"web", "pwa", "browser"}:
        return [
            DeviceCapability(name="notify", description="Show an in-app notification banner.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"message": "string"}),
            DeviceCapability(name="speak", description="Speak text aloud via Web SpeechSynthesis.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"text": "string"}),
            DeviceCapability(name="open_url", description="Open a safe http(s) URL in a new tab.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"url": "string"}),
        ]
    if kind in {"ios", "ipados", "wearable", "tv"}:
        return [
            DeviceCapability(name="battery", description="Read battery status if exposed.", risk_tier=RiskTier.READ_ONLY),
            DeviceCapability(name="notify", description="Display a companion notification.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"message": "string"}),
            DeviceCapability(name="open_url", description="Open a safe http(s) link or shortcut.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"url": "string"}),
        ]
    return [
        DeviceCapability(name="status", description="Read device status telemetry.", risk_tier=RiskTier.READ_ONLY),
        DeviceCapability(name="battery", description="Read battery level if available.", risk_tier=RiskTier.READ_ONLY),
        DeviceCapability(name="notify", description="Show a system notification.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"message": "string"}),
        DeviceCapability(name="open_url", description="Open a safe http(s) URL.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"url": "string"}),
    ]


def _parse_capabilities(raw_caps: list[dict[str, Any]] | None, kind: str) -> list[DeviceCapability]:
    if not raw_caps:
        return _default_capabilities_for_kind(kind)
    parsed: list[DeviceCapability] = []
    for item in raw_caps:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        tier_raw = str(item.get("risk_tier", "low_impact")).strip().lower()
        try:
            tier = RiskTier(tier_raw)
        except ValueError:
            tier = RiskTier.SENSITIVE
        parsed.append(
            DeviceCapability(
                name=str(item["name"]).strip(),
                description=str(item.get("description") or f"Companion capability '{item['name']}'."),
                risk_tier=tier,
                parameters_schema=dict(item.get("parameters_schema") or {}),
            )
        )
    return parsed or _default_capabilities_for_kind(kind)


@dataclass
class ConnectedCompanion:
    """State tracked for one active cross-platform companion WebSocket connection."""

    device_id: str
    device_name: str
    websocket: WebSocket
    kind: str = "android"
    platform: str = ""
    capabilities: list[DeviceCapability] = field(default_factory=_default_android_capabilities)
    state: dict[str, Any] = field(default_factory=dict)
    connected_at: str = field(default_factory=lambda: utc_now().isoformat())
    last_seen: str = field(default_factory=lambda: utc_now().isoformat())


class AndroidCompanionHub(DeviceDriver):
    """Bridges Mia's DeviceRegistry to any companion device connected via ``/ws``."""

    driver_name = "android_companion"

    def __init__(self, command_timeout: float = 12.0) -> None:
        self.command_timeout = command_timeout
        self._companions: dict[str, ConnectedCompanion] = {}
        self._observers: set[WebSocket] = set()
        self._pending: dict[str, asyncio.Future[dict[str, Any]]] = {}

    def attach_observer(self, websocket: WebSocket) -> None:
        """Track a WebSocket client (such as a browser HUD tab) for live broadcasts."""
        self._observers.add(websocket)

    def detach_observer(self, websocket: WebSocket) -> None:
        self._observers.discard(websocket)

    def register(
        self,
        device_id: str,
        device_name: str,
        websocket: WebSocket,
        state: dict[str, Any] | None = None,
        *,
        kind: str = "android",
        platform: str = "",
        capabilities: list[dict[str, Any]] | None = None,
    ) -> ConnectedCompanion:
        clean_id = device_id.strip() or "android-companion"
        raw_kind = (kind or "android").strip().lower()
        clean_kind = raw_kind if raw_kind in KNOWN_DEVICE_KINDS else "android"
        now_iso = utc_now().isoformat()
        comp = ConnectedCompanion(
            device_id=clean_id,
            device_name=device_name.strip() or f"Mia {clean_kind.title()} Companion",
            websocket=websocket,
            kind=clean_kind,
            platform=platform.strip() or clean_kind,
            capabilities=_parse_capabilities(capabilities, clean_kind),
            state=dict(state or {}),
            connected_at=now_iso,
            last_seen=now_iso,
        )
        self._companions[clean_id] = comp
        self._observers.add(websocket)
        return comp

    def unregister(self, device_id: str, websocket: WebSocket | None = None) -> None:
        existing = self._companions.get(device_id)
        if existing is None:
            return
        if websocket is not None and existing.websocket is not websocket:
            return
        self._companions.pop(device_id, None)
        if websocket is not None:
            self._observers.discard(websocket)

    def touch(self, device_id: str) -> None:
        comp = self._companions.get(device_id)
        if comp is not None:
            comp.last_seen = utc_now().isoformat()

    def update_telemetry(self, device_id: str, payload: dict[str, Any]) -> None:
        comp = self._companions.get(device_id)
        if comp is not None:
            comp.state.update(payload)
            comp.last_seen = utc_now().isoformat()

    def resolve_result(self, request_id: str, payload: dict[str, Any]) -> bool:
        fut = self._pending.pop(request_id, None)
        if fut is not None and not fut.done():
            fut.set_result(payload)
            return True
        return False

    def connected_ids(self) -> list[str]:
        return list(self._companions.keys())

    def connected_summary(self) -> list[dict[str, Any]]:
        return [
            {
                "id": c.device_id,
                "name": c.device_name,
                "kind": c.kind,
                "platform": c.platform,
                "connected_at": c.connected_at,
                "last_seen": c.last_seen,
            }
            for c in self._companions.values()
        ]

    async def broadcast(self, message: dict[str, Any], *, exclude: WebSocket | None = None) -> int:
        """Broadcast a real-time event to all connected companion & HUD WebSockets."""
        targets = set(self._observers) | {c.websocket for c in self._companions.values()}
        sent = 0
        stale: list[WebSocket] = []
        for ws in list(targets):
            if exclude is not None and ws is exclude:
                continue
            try:
                await ws.send_json(message)
                sent += 1
            except Exception:  # noqa: BLE001 — prune dead sockets safely
                stale.append(ws)
        for ws in stale:
            self._observers.discard(ws)
        return sent

    def list_devices(self) -> list[DeviceInfo]:
        return [
            DeviceInfo(
                id=c.device_id,
                name=c.device_name,
                kind=c.kind,
                driver=self.driver_name if c.kind == "android" else "universal_companion",
                online=True,
                state={
                    **c.state,
                    "platform": c.platform,
                    "connected_at": c.connected_at,
                    "last_seen": c.last_seen,
                },
                capabilities=list(c.capabilities),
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
                message=f"Companion device '{request.device_id}' is not connected.",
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
            comp.last_seen = utc_now().isoformat()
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
                message=f"Timed out waiting for companion '{request.device_id}' response.",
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


# Canonical alias for multi-platform companion orchestration.
UniversalCompanionHub = AndroidCompanionHub
