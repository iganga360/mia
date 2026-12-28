"""FastAPI HTTP + WebSocket API server powering Mia's Web HUD and Android Companion App."""

from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings
from mia.devices.companion import AndroidCompanionHub
from mia.models import ActionRequest, RiskTier

STATIC_DIR = Path(__file__).parent / "static"
ASSETS_DIR = Path(__file__).resolve().parents[3] / "assets"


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


def create_app(settings: MiaSettings | None = None) -> FastAPI:
    cfg = settings or MiaSettings()
    brain = MiaBrain(cfg)
    companion_hub = AndroidCompanionHub()
    brain.registry.register(companion_hub)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        brain.close()

    app = FastAPI(title="Mia Developmental AI Agent", version="1.1.0", lifespan=lifespan)
    app.state.brain = brain
    app.state.settings = cfg
    app.state.companion_hub = companion_hub

    def verify_token(authorization: str | None = Header(default=None)) -> None:
        if not cfg.bridge_token:
            return
        expected = f"Bearer {cfg.bridge_token}"
        if not authorization or not secrets.compare_digest(authorization, expected):
            raise HTTPException(status_code=401, detail="Invalid or missing bridge bearer token.")

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    if ASSETS_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "agent": cfg.name,
            "version": "1.1.0",
            "connected_companions": companion_hub.connected_ids(),
        }

    @app.get("/api/status", dependencies=[Depends(verify_token)])
    async def status() -> dict[str, Any]:
        payload = brain.status()
        payload["connected_companions"] = companion_hub.connected_ids()
        return payload

    @app.post("/api/chat", dependencies=[Depends(verify_token)])
    async def chat(payload: ChatPayload) -> dict[str, Any]:
        resp = await brain.process(payload.message)
        return resp.model_dump(mode="json")

    @app.post("/api/sleep", dependencies=[Depends(verify_token)])
    async def sleep() -> dict[str, Any]:
        return brain.sleep().model_dump(mode="json")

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

    @app.post("/api/skills/teach", dependencies=[Depends(verify_token)])
    async def teach(payload: TeachSkillPayload) -> dict[str, Any]:
        skill = brain.teach_skill(
            name=payload.name,
            trigger_phrases=payload.trigger_phrases,
            steps=payload.steps,
            description=payload.description,
            risk_tier=payload.risk_tier,
        )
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
        return await brain.resolve_confirmation(confirmation_id, approved=True)

    @app.post("/api/confirmations/{confirmation_id}/deny", dependencies=[Depends(verify_token)])
    async def deny(confirmation_id: str) -> dict[str, Any]:
        return await brain.resolve_confirmation(confirmation_id, approved=False)

    @app.post("/api/safety/kill", dependencies=[Depends(verify_token)])
    async def kill() -> dict[str, Any]:
        brain.safety.activate_kill_switch("Activated via API")
        return brain.safety.status()

    @app.post("/api/safety/resume", dependencies=[Depends(verify_token)])
    async def resume() -> dict[str, Any]:
        brain.safety.deactivate_kill_switch("Resumed via API")
        return brain.safety.status()

    @app.get("/api/audit", dependencies=[Depends(verify_token)])
    async def audit(limit: int = 50) -> dict[str, Any]:
        return {"events": brain.store.list_audit(limit=min(limit, 200))}

    @app.get("/api/preferences", dependencies=[Depends(verify_token)])
    async def preferences() -> dict[str, Any]:
        return brain.preferences()

    @app.post("/api/preferences/strong-memory", dependencies=[Depends(verify_token)])
    async def set_strong_memory(payload: dict[str, Any]) -> dict[str, Any]:
        enabled = bool(payload.get("enabled", True))
        return {"strong_memory": brain.set_strong_memory(enabled)}

    @app.post("/api/preferences/auto-select", dependencies=[Depends(verify_token)])
    async def set_auto_select(payload: dict[str, Any]) -> dict[str, Any]:
        enabled = bool(payload.get("enabled", True))
        return {"auto_select": brain.skill_catalog.set_auto_select(enabled)}

    @app.get("/api/capabilities", dependencies=[Depends(verify_token)])
    async def capabilities() -> dict[str, Any]:
        return brain.capabilities()

    @app.get("/api/goals", dependencies=[Depends(verify_token)])
    async def list_goals() -> dict[str, Any]:
        return {"goals": brain.goals.list_goals()}

    @app.post("/api/goals", dependencies=[Depends(verify_token)])
    async def create_goal(payload: dict[str, Any]) -> dict[str, Any]:
        title = str(payload.get("title", "")).strip()
        steps = [str(s) for s in (payload.get("steps") or []) if str(s).strip()]
        if not title:
            raise HTTPException(status_code=400, detail="Goal title is required.")
        auto = [c.id for c in brain.skill_catalog.auto_select(title + " " + " ".join(steps))]
        return brain.goals.create_goal(title, steps or [title], auto_skills=auto)

    @app.post("/api/goals/{goal_id}/steps/{step_idx}", dependencies=[Depends(verify_token)])
    async def update_goal_step(goal_id: str, step_idx: int, payload: dict[str, Any]) -> dict[str, Any]:
        status_val = str(payload.get("status", "done"))
        try:
            updated = brain.goals.update_step(goal_id, step_idx, status_val)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if updated is None:
            raise HTTPException(status_code=404, detail="Goal or step not found.")
        return updated

    @app.post("/api/preferences/skills/{skill_id}", dependencies=[Depends(verify_token)])
    async def toggle_skill(skill_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        enabled = bool(payload.get("enabled", True))
        updated = brain.skill_catalog.set_enabled(skill_id, enabled)
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Unknown skill category: {skill_id}")
        return updated

    @app.get("/api/interests", dependencies=[Depends(verify_token)])
    async def interests() -> dict[str, Any]:
        return brain.interests.snapshot()

    @app.post("/api/interests/reset", dependencies=[Depends(verify_token)])
    async def reset_interests() -> dict[str, Any]:
        return brain.interests.reset()

    def _status_payload() -> dict[str, Any]:
        payload = brain.status()
        payload["connected_companions"] = companion_hub.connected_ids()
        payload["pending_confirmations"] = [
            t.model_dump(mode="json") for t in brain.store.list_confirmations("pending")
        ]
        return payload

    @app.websocket("/ws")
    async def websocket_bridge(ws: WebSocket) -> None:
        if cfg.bridge_token:
            token = ws.query_params.get("token", "")
            if not secrets.compare_digest(token, cfg.bridge_token):
                await ws.close(code=1008)
                return
        await ws.accept()
        registered_id: str | None = None
        await ws.send_json({"type": "welcome", "status": _status_payload()})
        try:
            while True:
                data = await ws.receive_json()
                kind = data.get("type", "chat")
                if kind == "register":
                    registered_id = str(data.get("device_id") or "android-companion")
                    dev_name = str(data.get("device_name") or "Mia Android Companion")
                    companion_hub.register(registered_id, dev_name, ws, dict(data.get("state") or {}))
                    await ws.send_json({"type": "registered", "device_id": registered_id, "status": _status_payload()})
                elif kind == "action_result":
                    req_id = str(data.get("request_id", ""))
                    companion_hub.resolve_result(req_id, data)
                elif kind == "chat":
                    msg_text = str(data.get("message", "")).strip()
                    if msg_text:
                        resp = await brain.process(msg_text)
                        await ws.send_json({"type": "chat_response", "data": resp.model_dump(mode="json"), "status": _status_payload()})
                elif kind == "sleep":
                    report = brain.sleep()
                    await ws.send_json({"type": "sleep_report", "data": report.model_dump(mode="json"), "status": _status_payload()})
                elif kind == "confirm":
                    ticket_id = str(data.get("confirmation_id", ""))
                    approved = bool(data.get("approved", False))
                    res = await brain.resolve_confirmation(ticket_id, approved=approved)
                    await ws.send_json({"type": "confirmation_update", "data": res, "status": _status_payload()})
                elif kind == "teach_skill":
                    skill = brain.teach_skill(
                        name=str(data.get("name", "custom_skill")),
                        trigger_phrases=list(data.get("trigger_phrases") or []),
                        steps=list(data.get("steps") or []),
                    )
                    await ws.send_json({"type": "skill_taught", "data": skill.model_dump(mode="json"), "status": _status_payload()})
                elif kind == "ping":
                    await ws.send_json({"type": "pong", "safety": brain.safety.status()})
                elif kind == "status":
                    await ws.send_json({"type": "status", "data": _status_payload()})
                elif kind == "kill":
                    brain.safety.activate_kill_switch("Activated from connected device")
                    await ws.send_json({"type": "safety", "data": brain.safety.status(), "status": _status_payload()})
                elif kind == "resume":
                    brain.safety.deactivate_kill_switch("Resumed from connected device")
                    await ws.send_json({"type": "safety", "data": brain.safety.status(), "status": _status_payload()})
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
            if registered_id:
                companion_hub.unregister(registered_id, ws)

    return app


app = create_app()
