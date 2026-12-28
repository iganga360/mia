"""Tests for Mia's natural human-like short chat and merged chat+agent dialogue."""

from __future__ import annotations

import tempfile
from pathlib import Path

from mia.cognition.emotion import EmotionEngine
from mia.cognition.engine import MiaBrain
from mia.cognition.language import LanguageEngine
from mia.config import MiaSettings


async def test_human_chat_short_and_reactive() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            cases = [
                "hey mia",
                "lol that was wild 😂",
                "thanks tysm!",
                "how's it going?",
                "ugh rough day",
                "ok cool",
                "who are you",
                "bye!",
            ]
            for msg in cases:
                r = await brain.process(msg)
                assert r.reply.strip()
                # Every casual reply should stay short like real human texting.
                assert len(r.reply.split()) <= 18, f"Reply too long for {msg!r}: {r.reply!r}"
                assert "(Stage:" not in r.reply
                assert "mood:" not in r.reply
        finally:
            brain.close()


async def test_merged_chat_and_agent_uses_natural_memory() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            intro = await brain.process("My name is Ganga and I live in Bengaluru")
            assert "name = Ganga" in " ".join(intro.learned_facts)
            assert len(intro.reply.split()) <= 18

            greet = await brain.process("hey!")
            assert "Ganga" in greet.reply
            assert len(greet.reply.split()) <= 10

            recall = await brain.process("what do you remember?")
            assert "you're Ganga" in recall.reply
            assert "Bengaluru" in recall.reply

            bat = await brain.process("battery?")
            assert bat.actions and bat.actions[0].ok

            light = await brain.process("lights on")
            assert light.actions and light.actions[0].ok
        finally:
            brain.close()


def test_social_media_slang_and_greeting_boundaries() -> None:
    lang = LanguageEngine()
    # Short greeting tokens must not match substrings inside normal words.
    assert lang.parse("which one should I pick?").intent != "greeting"
    assert lang.parse("high five").intent != "greeting"
    assert lang.parse("lol 😂").intent == "laugh"
    assert lang.parse("tysm!").intent == "thanks"
    assert lang.parse("hru").intent == "how_are_you"
    assert lang.parse("ok").intent == "ack"
    assert lang.parse("gn").intent == "goodbye"
    assert lang.parse("this is fire 🔥").intent == "praise"

    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            emo = EmotionEngine(brain.store)
            hype = emo.detect_user_affect("that's fire 🔥 lol 😂")
            assert hype.pleasure > 0.5
            oof = emo.detect_user_affect("ugh stressed and stuck 😭")
            assert oof.pleasure < -0.35
        finally:
            brain.close()
