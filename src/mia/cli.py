"""Command-line interface for Mia (`mia`)."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings
from mia.protocols.mcp_server import MiaMcpServer


def _print_json(obj: object) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


async def _cmd_chat(args: argparse.Namespace, brain: MiaBrain) -> int:
    if args.message:
        resp = await brain.process(" ".join(args.message))
        print(f"Mia [{resp.stage_name} | {resp.thought.mia_affect.mood_label} | {resp.language}]: {resp.reply}")
        if resp.promoted_to:
            print(f"★ Developmental promotion unlocked: {resp.promoted_to}!")
        if resp.pending_confirmations:
            for cfm in resp.pending_confirmations:
                print(f"  Pending confirmation {cfm.id}: {cfm.reason}")
        return 0

    print("Mia Interactive Shell (type 'exit' to quit, 'sleep' to consolidate, 'status' for growth).")
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text.lower() in {"exit", "quit"}:
            break
        resp = await brain.process(text)
        print(f"mia [{resp.stage_name} | {resp.thought.mia_affect.mood_label}]> {resp.reply}")
        if resp.promoted_to:
            print(f"  ★ Promoted to {resp.promoted_to}!")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mia", description="Mia — Human-inspired developmental AI agent.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize Mia's prenatal memory cortex and print blueprint.")
    sub.add_parser("status", help="Show developmental stage, mood, memory, and safety status.")
    sub.add_parser("sleep", help="Run offline sleep consolidation cycle.")
    sub.add_parser("devices", help="List connected physical and virtual devices.")
    sub.add_parser("kill", help="Activate global emergency kill switch.")
    sub.add_parser("resume", help="Deactivate emergency kill switch and resume operations.")
    sub.add_parser("mcp", help="Run Mia as a JSON-RPC 2.0 MCP server over stdio.")

    p_chat = sub.add_parser("chat", help="Chat with Mia (one-shot or interactive).")
    p_chat.add_argument("message", nargs="*", help="Message to send to Mia.")

    p_serve = sub.add_parser("serve", help="Start FastAPI server and Web Command Center HUD.")
    p_serve.add_argument("--host", default=None)
    p_serve.add_argument("--port", type=int, default=None)

    p_teach = sub.add_parser("teach", help="Teach Mia a multi-step procedural skill.")
    p_teach.add_argument("--name", required=True)
    p_teach.add_argument("--trigger", required=True, action="append", help="Trigger phrase (repeatable).")
    p_teach.add_argument("--steps", required=True, help="JSON array of {device_id, action, params}.")

    p_cfm = sub.add_parser("confirm", help="Approve or deny a pending confirmation ticket.")
    p_cfm.add_argument("ticket_id")
    p_cfm.add_argument("--deny", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = MiaSettings()

    if args.command == "serve":
        import uvicorn

        host = args.host or settings.host
        port = args.port or settings.port
        uvicorn.run("mia.api.server:app", host=host, port=port, reload=False)
        return 0

    brain = MiaBrain(settings)
    try:
        if args.command == "init":
            snap = brain.growth_snapshot()
            _print_json(snap.model_dump(mode="json"))
            return 0
        if args.command == "status":
            _print_json(brain.status())
            return 0
        if args.command == "sleep":
            _print_json(brain.sleep().model_dump(mode="json"))
            return 0
        if args.command == "devices":
            _print_json([d.model_dump(mode="json") for d in brain.registry.list_devices()])
            return 0
        if args.command == "kill":
            brain.safety.activate_kill_switch("Activated via CLI")
            print("Emergency kill switch ACTIVATED.")
            return 0
        if args.command == "resume":
            brain.safety.deactivate_kill_switch("Resumed via CLI")
            print("Mia resumed.")
            return 0
        if args.command == "teach":
            steps = json.loads(args.steps)
            skill = brain.teach_skill(name=args.name, trigger_phrases=args.trigger, steps=steps)
            _print_json(skill.model_dump(mode="json"))
            return 0
        if args.command == "confirm":
            res = asyncio.run(brain.resolve_confirmation(args.ticket_id, approved=not args.deny))
            _print_json(res)
            return 0 if res.get("ok") else 1
        if args.command == "chat":
            return asyncio.run(_cmd_chat(args, brain))
        if args.command == "mcp":
            server = MiaMcpServer(brain)
            asyncio.run(server.serve_stdio())
            return 0
        return 1
    finally:
        brain.close()


if __name__ == "__main__":
    sys.exit(main())
