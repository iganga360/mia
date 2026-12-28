"""Standards-compliant Model Context Protocol (MCP) JSON-RPC 2.0 server over stdio."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from mia.cognition.engine import MiaBrain
from mia.models import ActionRequest, RiskTier


class MiaMcpServer:
    """Exposes Mia's cognition, 4-tier memory, and universal devices to any MCP host."""

    PROTOCOL_VERSION = "2024-11-05"

    def __init__(self, brain: MiaBrain) -> None:
        self.brain = brain

    def _tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "mia_chat",
                "description": "Talk to Mia in any of 25+ languages; triggers perception, affect, memory, planning, and safe device control.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"message": {"type": "string"}},
                    "required": ["message"],
                },
            },
            {
                "name": "mia_status",
                "description": "Inspect Mia's developmental stage (0-4), PAD mood, memory counts, and safety status.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "mia_sleep_consolidate",
                "description": "Run offline sleep consolidation (replay, Ebbinghaus decay, fact extraction, skill crystallization).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "mia_list_devices",
                "description": "List all connected physical and virtual devices and their capabilities.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "mia_execute_device_action",
                "description": "Request a device action routed through Mia's 4-tier safety policy gate.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string"},
                        "action": {"type": "string"},
                        "params": {"type": "object"},
                    },
                    "required": ["device_id", "action"],
                },
            },
            {
                "name": "mia_recall_memory",
                "description": "Search Mia's episodic and bi-temporal semantic memory.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
            },
            {
                "name": "mia_teach_skill",
                "description": "Teach Mia a reusable multi-step procedural skill (Vygotsky MKO scaffolding).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "trigger_phrases": {"type": "array", "items": {"type": "string"}},
                        "steps": {"type": "array", "items": {"type": "object"}},
                    },
                    "required": ["name", "trigger_phrases", "steps"],
                },
            },
            {
                "name": "mia_safety_toggle",
                "description": "Activate or deactivate Mia's global emergency kill switch.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"kill_switch": {"type": "boolean"}},
                    "required": ["kill_switch"],
                },
            },
        ]

    def _resources(self) -> list[dict[str, Any]]:
        return [
            {"uri": "mia://state/growth", "name": "Growth Snapshot", "mimeType": "application/json"},
            {"uri": "mia://state/affect", "name": "PAD Affect State", "mimeType": "application/json"},
            {"uri": "mia://devices/inventory", "name": "Device Inventory", "mimeType": "application/json"},
        ]

    async def handle_request(self, message: dict[str, Any]) -> dict[str, Any] | None:
        req_id = message.get("id")
        method = message.get("method", "")
        params = message.get("params") or {}

        if method == "notifications/initialized":
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": self.PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {"name": "mia-agent", "version": "1.0.0"},
                },
            }

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self._tools()}}

        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": self._resources()}}

        if method == "resources/read":
            uri = params.get("uri", "")
            if uri == "mia://state/growth":
                payload = self.brain.growth_snapshot().model_dump(mode="json")
            elif uri == "mia://state/affect":
                payload = self.brain.emotion.current_mood().model_dump(mode="json")
            elif uri == "mia://devices/inventory":
                payload = [d.model_dump(mode="json") for d in self.brain.registry.list_devices()]
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": f"Unknown resource: {uri}"}}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(payload, indent=2)}]},
            }

        if method == "tools/call":
            name = params.get("name", "")
            args = params.get("arguments") or {}
            try:
                data = await self._call_tool(name, args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(data, indent=2, default=str)}]},
                }
            except Exception as exc:  # noqa: BLE001
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
                }

        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

    async def _call_tool(self, name: str, args: dict[str, Any]) -> Any:
        if name == "mia_chat":
            return (await self.brain.process(str(args["message"]))).model_dump(mode="json")
        if name == "mia_status":
            return self.brain.status()
        if name == "mia_sleep_consolidate":
            return self.brain.sleep().model_dump(mode="json")
        if name == "mia_list_devices":
            return [d.model_dump(mode="json") for d in self.brain.registry.list_devices()]
        if name == "mia_execute_device_action":
            req = ActionRequest(
                device_id=str(args["device_id"]),
                action=str(args["action"]),
                params=dict(args.get("params") or {}),
                risk_tier=RiskTier.LOW_IMPACT,
                rationale="Invoked via MCP tool call",
            )
            req.risk_tier = self.brain.registry.infer_risk_tier(req)
            verdict, reason, ticket = self.brain.safety.evaluate(req)
            if verdict == "block":
                return {"ok": False, "blocked": True, "message": reason}
            if verdict == "confirm" and ticket is not None:
                return {"ok": False, "requires_confirmation": True, "confirmation_id": ticket.id, "message": reason}
            return (await self.brain.registry.execute(req)).model_dump(mode="json")
        if name == "mia_recall_memory":
            q = str(args["query"])
            eps = self.brain.memory.recall_episodes(q, limit=5)
            facts = self.brain.memory.recall_facts(q, limit=8)
            return {
                "episodes": [{"score": s, "input": e.user_input, "reply": e.mia_response} for e, s in eps],
                "facts": [f.model_dump(mode="json") for f in facts],
            }
        if name == "mia_teach_skill":
            skill = self.brain.teach_skill(
                name=str(args["name"]),
                trigger_phrases=list(args["trigger_phrases"]),
                steps=list(args["steps"]),
            )
            return skill.model_dump(mode="json")
        if name == "mia_safety_toggle":
            if bool(args["kill_switch"]):
                self.brain.safety.activate_kill_switch("Activated via MCP")
            else:
                self.brain.safety.deactivate_kill_switch("Resumed via MCP")
            return self.brain.safety.status()
        raise ValueError(f"Unknown MCP tool: {name}")

    async def serve_stdio(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            resp = await self.handle_request(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
