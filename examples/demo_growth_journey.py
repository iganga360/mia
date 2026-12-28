"""Runnable simulation showing Mia growing from Stage 1 (Newborn) to Stage 4 (Autonomous Partner)."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from mia.cognition.engine import MiaBrain
from mia.config import MiaSettings


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        brain = MiaBrain(MiaSettings(data_dir=Path(tmp)))
        try:
            print("== Stage 0 Prenatal Blueprint complete -> Mia is born! ==")
            print("Initial stage:", brain.growth_snapshot().stage_name)

            # Stage 1 -> Stage 2: Greetings, multilingual Indic cues, basic device reflexes
            utterances = [
                "Hello Mia! My name is Ganga.",
                "ನಮಸ್ಕಾರ ಮಿಯಾ, ನನಗೆ ಕನ್ನಡ ತುಂಬಾ ಇಷ್ಟ",
                "Check my battery",
                "Open youtube",
                "Turn on living room light",
                "I live in Bengaluru",
                "I sleep at 11:00 pm",
                "My preferred language is kannada",
                "I love robotics",
                "I like music",
            ]
            for msg in utterances:
                r = await brain.process(msg)
                print(f"  [{r.language} | {r.thought.mode}] {msg!r} -> {r.reply[:90]}")

            print("\nRunning Sleep Cycle #1...")
            s1 = brain.sleep()
            print(f"  {s1.stage_before} -> {s1.stage_after} (facts extracted: {s1.facts_extracted})")

            # Teach multi-step skills (Vygotsky ZPD scaffolding)
            skills = [
                ("study_mode", ["start study mode"], [{"device_id": "home-sim", "action": "set_light", "params": {"entity_id": "light.living_room", "state": "on"}}, {"device_id": "android-sim", "action": "set_volume", "params": {"level": 15}}]),
                ("movie_night", ["movie night"], [{"device_id": "home-sim", "action": "set_light", "params": {"entity_id": "light.living_room", "state": "off"}}, {"device_id": "android-sim", "action": "open_app", "params": {"app": "netflix"}}]),
                ("good_morning", ["good morning routine"], [{"device_id": "home-sim", "action": "set_light", "params": {"entity_id": "light.bedroom", "state": "on"}}, {"device_id": "android-sim", "action": "battery", "params": {}}]),
                ("focus_desk", ["focus on coding"], [{"device_id": "desktop-sim", "action": "open_app", "params": {"app": "vscode"}}, {"device_id": "android-sim", "action": "set_volume", "params": {"level": 0}}]),
            ]
            for name, triggers, steps in skills:
                brain.teach_skill(name=name, trigger_phrases=triggers, steps=steps)

            # Exercise skills + repeated device tasks + multilingual facts
            more = [
                "start study mode", "movie night", "good morning routine", "focus on coding",
                "Check my battery", "Check my battery", "Open spotify", "Open spotify",
                "Set volume to 35", "Turn off bedroom light", "Turn on bedroom light",
                "Go home", "Open camera", "Open maps", "Check my battery",
                "I moved to Mysuru", "My favorite drink is filter coffee",
                "I like morning walks", "I love cricket", "I like chess",
                "I love stargazing", "I like photography", "I love coding in Python",
                "What do you remember?", "I feel tired today", "Thank you Mia! 😊",
                "I love building AI!", "Turn on living room light", "Open terminal",
                "Good morning routine", "movie night",
            ]
            for msg in more:
                await brain.process(msg)

            s2 = brain.sleep()
            print(f"Sleep Cycle #2: {s2.stage_before} -> {s2.stage_after} | crystallized: {s2.skills_crystallized}")
            s3 = brain.sleep()
            print(f"Sleep Cycle #3: {s3.stage_before} -> {s3.stage_after}")

            # Safety test: CRITICAL action pauses for confirmation
            critical = await brain.process("Unlock front door")
            print("\nSafety Gate Test (CRITICAL):")
            print(f"  mode={critical.thought.mode} | reply={critical.reply}")

            final = brain.growth_snapshot()
            print(f"\nFinal Stage: {final.stage_name} ({final.experience_points} XP)")
            print(f"  Episodes: {final.episodes_total} | Active Facts: {final.semantic_facts_active} | Verified Skills: {final.skills_verified}")
            print(f"  Current city (bi-temporal update): {brain.memory.get_fact_value('user', 'home_city')}")
            print(f"  Historical facts preserved: {brain.memory.stats()['semantic_facts_historical']}")
        finally:
            brain.close()


if __name__ == "__main__":
    asyncio.run(main())
