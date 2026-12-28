"""Tests for defined toggleable skill categories, Strong Memory ON/OFF, and Instagram-style mindset graph."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from mia.api.server import create_app
from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings


async def test_skill_categories_toggle_and_routing() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            ids = {c["id"] for c in brain.skill_catalog.list_categories()}
            assert {"web_search", "social_media", "reverse_engineering", "coding_systems", "security_safety"} <= ids

            r_re = await brain.process("reverse engineer this apk protocol")
            assert "RE mode" in r_re.reply

            r_soc = await brain.process("instagram reels viral hook")
            assert "Social mode" in r_soc.reply

            # Toggle Reverse Engineering OFF -> Mia respects the toggle.
            brain.skill_catalog.set_enabled("reverse_engineering", False)
            r_off = await brain.process("reverse engineer this apk")
            assert "off" in r_off.reply.lower()
        finally:
            brain.close()


async def test_strong_memory_on_off_switch() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            assert brain.is_strong_memory_enabled() is True
            r1 = await brain.process("My name is Ganga")
            assert r1.learned_facts

            # Turn Strong Memory OFF -> new facts aren't persisted, recall stays off.
            brain.set_strong_memory(False)
            assert brain.is_strong_memory_enabled() is False
            r2 = await brain.process("I live in Mumbai")
            assert r2.learned_facts == []
            assert "off" in r2.reply.lower()

            r3 = await brain.process("what do you remember?")
            assert "off" in r3.reply.lower()

            # Turn back ON -> previously stored Ganga is still safe and recalled.
            brain.set_strong_memory(True)
            r4 = await brain.process("what do you remember?")
            assert "Ganga" in r4.reply
            assert "Mumbai" not in r4.reply
        finally:
            brain.close()


async def test_instagram_style_interest_mindset_graph() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            await brain.process("instagram reels algorithm and viral captions 🔥")
            await brain.process("love social media trends and hooks")
            await brain.process("reverse engineer apk binary")
            snap = brain.interests.snapshot()
            assert snap["total_signals"] == 3
            assert snap["ranked_interests"][0]["id"] == "social_media"
            assert snap["ranked_interests"][0]["score"] > snap["ranked_interests"][-1]["score"]
            assert snap["wants_short"] is True

            wiped = brain.interests.reset()
            assert wiped["total_signals"] == 0
            assert all(item["score"] == 0.0 for item in wiped["ranked_interests"])
        finally:
            brain.close()


def test_preferences_and_interests_api() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(MiaSettings(data_dir=Path(tmp)))
        client = TestClient(app)

        prefs = client.get("/api/preferences")
        assert prefs.status_code == 200
        assert prefs.json()["strong_memory"] is True
        assert prefs.json()["auto_select"] is True
        assert len(prefs.json()["skills"]) == 14
        codes = {s["code"] for s in prefs.json()["skills"]}
        assert {"35", "36", "37", "38", "39", "40"} <= codes

        caps = client.get("/api/capabilities")
        assert caps.status_code == 200
        assert len(caps.json()["infra_gated"]) == 9
        assert len(caps.json()["limitations"]) == 8

        auto_off = client.post("/api/preferences/auto-select", json={"enabled": False})
        assert auto_off.status_code == 200 and auto_off.json()["auto_select"] is False
        client.post("/api/preferences/auto-select", json={"enabled": True})

        goal = client.post("/api/goals", json={"title": "Launch finance dashboard", "steps": ["Track expenses", "Review BI report"]})
        assert goal.status_code == 200
        gid = goal.json()["id"]
        assert goal.json()["steps"][0]["status"] == "in_progress"
        upd = client.post(f"/api/goals/{gid}/steps/0", json={"status": "done"})
        assert upd.status_code == 200 and upd.json()["steps"][1]["status"] == "in_progress"

        # Honest infra gate & limitation replies via chat
        r_plc = client.post("/api/chat", json={"message": "connect to plc scada industrial machine"})
        assert "PLC, SCADA" in r_plc.json()["reply"]
        r_lim = client.post("/api/chat", json={"message": "give me unlimited memory forever"})
        assert "limits" in r_lim.json()["reply"].lower()

        off = client.post("/api/preferences/strong-memory", json={"enabled": False})
        assert off.status_code == 200 and off.json()["strong_memory"] is False

        sk = client.post("/api/preferences/skills/web_search", json={"enabled": False})
        assert sk.status_code == 200 and sk.json()["enabled"] is False

        ig = client.get("/api/interests")
        assert ig.status_code == 200 and "ranked_interests" in ig.json()

        rst = client.post("/api/interests/reset")
        assert rst.status_code == 200 and rst.json()["total_signals"] == 0

        # Ensure HUD has no suggestion chips cluttering chat.
        html = client.get("/").text
        assert "quick-prompts" not in html
        assert "Skill Modes" in html
        assert "Goals" in html
        assert "Limits" in html
        assert "Mindset" in html
        assert "Auto-Select: ON" in html
        assert "Strong Memory: ON" in html
