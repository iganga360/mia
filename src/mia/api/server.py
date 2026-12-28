"""FastAPI HTTP + WebSocket API server powering Mia's Web PWA, MCP HTTP bridge, and Universal Companion Devices."""

from __future__ import annotations

import secrets
import socket
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from mia import __version__
from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings
from mia.devices.companion import UniversalCompanionHub
from mia.models import ActionRequest, RiskTier
from mia.protocols.mcp_server import MiaMcpServer

STATIC_DIR = Path(__file__).parent / "static"
ASSETS_DIR = Path(__file__).resolve().parents[3] / "assets"


def _detect_lan_ip() -> str:
    """Best-effort local LAN IP discovery without making any external request."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("10.255.255.255", 1))
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


class ChatPayload(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class TeachSkillPayload(BaseModel):
    name: str
    trigger_phrases: list[str]
    steps: list[dict[str, Any]]
    description: str = ""
    risk_tier: str = "low_impact"


class FeedbackPayload(BaseModel):
    score: float = Field(ge=-1.0, le=1.0)
    note: str = ""


class DeviceActionPayload(BaseModel):
    device_id: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class MemoryImportPayload(BaseModel):
    schema_name: str = Field(alias="schema")
    state: dict[str, Any] = Field(default_factory=dict)
    episodes: list[dict[str, Any]] = Field(default_factory=list)
    semantic_triples: list[dict[str, Any]] = Field(default_factory=list)
    skills: list[dict[str, Any]] = Field(default_factory=list)

    model_config = {"populate_by_name": True, "extra": "ignore"}


def create_app(settings: MiaSettings | None = None) -> FastAPI:
    cfg = settings or MiaSettings()
    brain = MiaBrain(cfg)
    companion_hub = UniversalCompanionHub(command_timeout=cfg.companion_command_timeout)
    brain.registry.register(companion_hub)
    mcp_server = MiaMcpServer(brain)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        brain.close()

    app = FastAPI(
        title="Mia Developmental AI Agent",
        version=__version__,
        description="Local-first, human-inspired developmental AI agent with universal device control & MCP.",
        lifespan=lifespan,
    )
    app.state.brain = brain
    app.state.settings = cfg
    app.state.companion_hub = companion_hub
    app.state.mcp_server = mcp_server

    if cfg.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def verify_token(authorization: str | None = Header(default=None)) -> None:
        if not cfg.bridge_token:
            return
        expected = f"Bearer {cfg.bridge_token}"
        if not authorization or not secrets.compare_digest(authorization, expected):
            raise HTTPException(status_code=401, detail="Invalid or missing bridge bearer token.")

    def _status_payload() -> dict[str, Any]:
        payload = brain.status()
        payload["version"] = __version__
        payload["connected_companions"] = companion_hub.connected_ids()
        payload["connected_devices"] = companion_hub.connected_summary()
        payload["pending_confirmations"] = [
            t.model_dump(mode="json") for t in brain.store.list_confirmations("pending")
        ]
        return payload

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    if ASSETS_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/manifest.webmanifest")
    async def manifest() -> FileResponse:
        return FileResponse(
            STATIC_DIR / "manifest.webmanifest",
            media_type="application/manifest+json",
        )

    @app.get("/sw.js")
    async def service_worker() -> FileResponse:
        return FileResponse(
            STATIC_DIR / "sw.js",
            media_type="application/javascript",
            headers={"Service-Worker-Allowed": "/"},
        )

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "agent": cfg.name,
            "version": __version__,
            "connected_companions": companion_hub.connected_ids(),
            "connected_devices": companion_hub.connected_summary(),
            "devices_total": len(brain.registry.list_devices()),
        }

    @app.get("/api/pair", dependencies=[Depends(verify_token)])
    async def pair_info() -> dict[str, Any]:
        lan_ip = _detect_lan_ip()
        display_host = lan_ip if cfg.host in {"0.0.0.0", "::"} else cfg.host
        http_url = f"http://{display_host}:{cfg.port}"
        ws_url = f"ws://{display_host}:{cfg.port}/ws"
        return {
            "agent": cfg.name,
            "version": __version__,
            "http_url": http_url,
            "ws_url": ws_url,
            "mcp_http_url": f"{http_url}/api/mcp",
            "auth_required": bool(cfg.bridge_token),
            "lan_host": display_host,
            "connected_companions": companion_hub.connected_ids(),
            "supported_devices": [
                "android",
                "ios",
                "ipados",
                "macos",
                "windows",
                "linux",
                "web/pwa",
                "wearable",
                "tv",
                "iot/matter",
                "mcp",
            ],
        }

    @app.get("/api/status", dependencies=[Depends(verify_token)])
    async def status() -> dict[str, Any]:
        return _status_payload()

    @app.post("/api/chat", dependencies=[Depends(verify_token)])
    async def chat(payload: ChatPayload) -> dict[str, Any]:
        resp = await brain.process(payload.message)
        await companion_hub.broadcast({"type": "status_update", "status": _status_payload()})
        return resp.model_dump(mode="json")

    @app.post("/api/sleep", dependencies=[Depends(verify_token)])
    async def sleep() -> dict[str, Any]:
        report = brain.sleep().model_dump(mode="json")
        await companion_hub.broadcast({"type": "sleep_report", "data": report, "status": _status_payload()})
        return report

    @app.get("/api/memory", dependencies=[Depends(verify_token)])
    async def memory(limit: int = 30) -> dict[str, Any]:
        episodes = brain.store.list_episodes(limit=min(limit, 100))
        facts = brain.store.list_triples(include_invalidated=False)
        historical = [t for t in brain.store.list_triples(include_invalidated=True) if not t.is_active]
        skills = brain.store.list_skills()
        return {
            "stats": brain.memory.stats(),
            "working": [
                {"role": w.role, "content": w.content, "salience": w.salience}
                for w in brain.memory.working.recent(10)
            ],
            "episodes": [e.model_dump(mode="json") for e in episodes],
            "facts_active": [f.model_dump(mode="json") for f in facts],
            "facts_historical": [h.model_dump(mode="json") for h in historical[:20]],
            "skills": [s.model_dump(mode="json") for s in skills],
        }

    @app.get("/api/export", dependencies=[Depends(verify_token)])
    async def export_memory() -> dict[str, Any]:
        return brain.export_backup()

    @app.post("/api/import", dependencies=[Depends(verify_token)])
    async def import_memory(payload: MemoryImportPayload) -> dict[str, Any]:
        raw = payload.model_dump(by_alias=True)
        try:
            counts = brain.import_backup(raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        await companion_hub.broadcast({"type": "status_update", "status": _status_payload()})
        return {"ok": True, "imported": counts}

    @app.post("/api/skills/teach", dependencies=[Depends(verify_token)])
    async def teach(payload: TeachSkillPayload) -> dict[str, Any]:
        skill = brain.teach_skill(
            name=payload.name,
            trigger_phrases=payload.trigger_phrases,
            steps=payload.steps,
            description=payload.description,
            risk_tier=payload.risk_tier,
        )
        await companion_hub.broadcast({"type": "status_update", "status": _status_payload()})
        return skill.model_dump(mode="json")

    @app.post("/api/episodes/{episode_id}/feedback", dependencies=[Depends(verify_token)])
    async def feedback(episode_id: str, payload: FeedbackPayload) -> dict[str, Any]:
        ep = brain.provide_feedback(episode_id, payload.score, payload.note)
        if ep is None:
            raise HTTPException(status_code=404, detail="Episode not found.")
        return ep.model_dump(mode="json")

    @app.get("/api/devices", dependencies=[Depends(verify_token)])
    async def devices() -> dict[str, Any]:
        return {"devices": [d.model_dump(mode="json") for d in brain.registry.list_devices()]}

    @app.post("/api/devices/action", dependencies=[Depends(verify_token)])
    async def device_action(payload: DeviceActionPayload) -> dict[str, Any]:
        req = ActionRequest(
            device_id=payload.device_id,
            action=payload.action,
            params=payload.params,
            risk_tier=RiskTier.LOW_IMPACT,
            rationale=f"Direct dashboard command: {payload.device_id}.{payload.action}",
        )
        req.risk_tier = brain.registry.infer_risk_tier(req)
        verdict, reason, ticket = brain.safety.evaluate(req)
        if verdict == "block":
            return {"ok": False, "blocked": True, "message": reason}
        if verdict == "confirm" and ticket is not None:
            await companion_hub.broadcast(
                {
                    "type": "confirmation_required",
                    "confirmation": ticket.model_dump(mode="json"),
                    "status": _status_payload(),
                }
            )
            return {
                "ok": False,
                "requires_confirmation": True,
                "confirmation": ticket.model_dump(mode="json"),
                "message": reason,
            }
        res = await brain.registry.execute(req)
        return res.model_dump(mode="json")

    @app.get("/api/confirmations", dependencies=[Depends(verify_token)])
    async def confirmations() -> dict[str, Any]:
        return {"pending": [t.model_dump(mode="json") for t in brain.store.list_confirmations("pending")]}

    @app.post("/api/confirmations/{confirmation_id}/approve", dependencies=[Depends(verify_token)])
    async def approve(confirmation_id: str) -> dict[str, Any]:
        res = await brain.resolve_confirmation(confirmation_id, approved=True)
        await companion_hub.broadcast({"type": "confirmation_update", "data": res, "status": _status_payload()})
        return res

    @app.post("/api/confirmations/{confirmation_id}/deny", dependencies=[Depends(verify_token)])
    async def deny(confirmation_id: str) -> dict[str, Any]:
        res = await brain.resolve_confirmation(confirmation_id, approved=False)
        await companion_hub.broadcast({"type": "confirmation_update", "data": res, "status": _status_payload()})
        return res

    @app.post("/api/safety/kill", dependencies=[Depends(verify_token)])
    async def kill() -> dict[str, Any]:
        brain.safety.activate_kill_switch("Activated via API")
        safety_state = brain.safety.status()
        await companion_hub.broadcast({"type": "safety", "data": safety_state, "status": _status_payload()})
        return safety_state

    @app.post("/api/safety/resume", dependencies=[Depends(verify_token)])
    async def resume() -> dict[str, Any]:
        brain.safety.deactivate_kill_switch("Resumed via API")
        safety_state = brain.safety.status()
        await companion_hub.broadcast({"type": "safety", "data": safety_state, "status": _status_payload()})
        return safety_state

    @app.get("/api/audit", dependencies=[Depends(verify_token)])
    async def audit(limit: int = 50) -> dict[str, Any]:
        return {"events": brain.store.list_audit(limit=min(limit, 200))}

    @app.post("/api/mcp", dependencies=[Depends(verify_token)])
    async def mcp_http(request: Request) -> JSONResponse:
        """Remote JSON-RPC 2.0 MCP endpoint for any cross-device agent or MCP client."""
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001
            return JSONResponse(
                status_code=400,
                content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid JSON"}},
            )
        resp = await mcp_server.handle_request(body)
        if resp is None:
            return JSONResponse(status_code=204, content={})
        return JSONResponse(content=resp)

    @app.websocket("/ws")
    async def websocket_bridge(ws: WebSocket) -> None:
        if cfg.bridge_token:
            token = ws.query_params.get("token", "")
            if not secrets.compare_digest(token, cfg.bridge_token):
                await ws.close(code=1008)
                return
        await ws.accept()
        companion_hub.attach_observer(ws)
        registered_id: str | None = None
        await ws.send_json({"type": "welcome", "status": _status_payload()})
        try:
            while True:
                data = await ws.receive_json()
                kind = data.get("type", "chat")
                if kind == "register":
                    registered_id = str(data.get("device_id") or "android-companion")
                    dev_name = str(data.get("device_name") or "Mia Companion Device")
                    dev_kind = str(data.get("kind") or "android")
                    dev_platform = str(data.get("platform") or dev_kind)
                    dev_caps = data.get("capabilities") if isinstance(data.get("capabilities"), list) else None
                    companion_hub.register(
                        registered_id,
                        dev_name,
                        ws,
                        dict(data.get("state") or {}),
                        kind=dev_kind,
                        platform=dev_platform,
                        capabilities=dev_caps,
                    )
                    snapshot = _status_payload()
                    await ws.send_json({"type": "registered", "device_id": registered_id, "status": snapshot})
                    await companion_hub.broadcast({"type": "status_update", "status": snapshot}, exclude=ws)
                elif kind == "action_result":
                    req_id = str(data.get("request_id", ""))
                    companion_hub.resolve_result(req_id, data)
                elif kind == "chat":
                    msg_text = str(data.get("message", "")).strip()
                    if msg_text:
                        resp = await brain.process(msg_text)
                        snapshot = _status_payload()
                        await ws.send_json({"type": "chat_response", "data": resp.model_dump(mode="json"), "status": snapshot})
                        await companion_hub.broadcast({"type": "status_update", "status": snapshot}, exclude=ws)
                elif kind == "sleep":
                    report = brain.sleep()
                    snapshot = _status_payload()
                    msg = {"type": "sleep_report", "data": report.model_dump(mode="json"), "status": snapshot}
                    await ws.send_json(msg)
                    await companion_hub.broadcast(msg, exclude=ws)
                elif kind == "confirm":
                    ticket_id = str(data.get("confirmation_id", ""))
                    approved = bool(data.get("approved", False))
                    res = await brain.resolve_confirmation(ticket_id, approved=approved)
                    snapshot = _status_payload()
                    msg = {"type": "confirmation_update", "data": res, "status": snapshot}
                    await ws.send_json(msg)
                    await companion_hub.broadcast(msg, exclude=ws)
                elif kind == "teach_skill":
                    skill = brain.teach_skill(
                        name=str(data.get("name", "custom_skill")),
                        trigger_phrases=list(data.get("trigger_phrases") or []),
                        steps=list(data.get("steps") or []),
                    )
                    snapshot = _status_payload()
                    await ws.send_json({"type": "skill_taught", "data": skill.model_dump(mode="json"), "status": snapshot})
                    await companion_hub.broadcast({"type": "status_update", "status": snapshot}, exclude=ws)
                elif kind == "ping":
                    if registered_id:
                        companion_hub.touch(registered_id)
                    await ws.send_json({"type": "pong", "safety": brain.safety.status()})
                elif kind == "status":
                    await ws.send_json({"type": "status", "data": _status_payload()})
                elif kind == "kill":
                    brain.safety.activate_kill_switch("Activated from connected device")
                    snapshot = _status_payload()
                    msg = {"type": "safety", "data": brain.safety.status(), "status": snapshot}
                    await ws.send_json(msg)
                    await companion_hub.broadcast(msg, exclude=ws)
                elif kind == "resume":
                    brain.safety.deactivate_kill_switch("Resumed from connected device")
                    snapshot = _status_payload()
                    msg = {"type": "safety", "data": brain.safety.status(), "status": snapshot}
                    await ws.send_json(msg)
                    await companion_hub.broadcast(msg, exclude=ws)
                elif kind == "telemetry":
                    dev_id = str(data.get("device_id") or registered_id or "android")
                    payload = dict(data.get("payload") or {})
                    companion_hub.update_telemetry(dev_id, payload)
                    brain.memory.working.push(
                        role="device",
                        content=f"Telemetry from {dev_id}: {payload}",
                        salience=0.45,
                    )
                    await ws.send_json({"type": "ack", "ok": True})
        except WebSocketDisconnect:
            pass
        finally:
            companion_hub.detach_observer(ws)
            if registered_id:
                companion_hub.unregister(registered_id, ws)
                await companion_hub.broadcast({"type": "status_update", "status": _status_payload()})

    return app


app = create_app()
