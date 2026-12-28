"""Pluggable LLM provider layer (Local Symbolic default + Gemini, OpenAI/NVIDIA NIM/Ollama, Anthropic)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import httpx

from mia.config import MiaSettings


class LLMProvider(ABC):
    """Unified generation interface so Mia is never locked into one model vendor."""

    name: str = "base"

    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, context: dict[str, Any] | None = None) -> str:
        """Return a natural-language response grounded in Mia's cognitive state."""


class LocalSymbolicProvider(LLMProvider):
    """Zero-key offline human-style short-chat response generator."""

    name = "local"

    @staticmethod
    def _pick(options: list[str], seed_text: str) -> str:
        idx = sum(ord(c) for c in seed_text) % len(options)
        return options[idx]

    @staticmethod
    def _extract_user_name(facts: list[str]) -> str | None:
        for f in facts:
            low = f.lower()
            if low.startswith("user name "):
                return f[10:].strip().split()[0]
        return None

    async def generate(self, system_prompt: str, user_prompt: str, context: dict[str, Any] | None = None) -> str:
        ctx = context or {}
        mood = ctx.get("mood_label", "calm")
        facts = ctx.get("recalled_facts", [])
        prefix = ctx.get("tone_prefix", "")
        greeting = ctx.get("greeting", "Hey! What's up?")
        intent = ctx.get("intent", "conversation")
        lang = ctx.get("language", "en")
        stage_name = ctx.get("stage_name", "Newborn")
        short_stage = stage_name.split("(", 1)[0].strip()
        user_name = ctx.get("user_name") or self._extract_user_name(facts)
        name_bit = f" {user_name}" if user_name else ""
        key = user_prompt.strip().lower()

        if intent == "greeting":
            if lang != "en":
                return greeting
            if user_name:
                return self._pick(
                    [f"Hey {user_name}! What's up?", f"Yo {user_name}, good to see you.", f"Hey {user_name}! Need anything?"],
                    key,
                )
            return self._pick(
                ["Hey! What's up?", "Hey there! How's it going?", "Hi! What are we doing?"],
                key,
            )

        if intent == "laugh":
            return self._pick(["Haha fair 😂", "Lol yeah", "Stoppp 😂", "Real tbh 😅"], key)

        if intent == "thanks":
            return self._pick([f"Anytime{name_bit}!", "Got you 👍", "No problem!", "Always."], key)

        if intent == "how_are_you":
            return self._pick(
                [f"Feeling {mood}. You?", f"All good here — pretty {mood}. How about you?", f"Chilling, {mood} vibes. You?"],
                key,
            )

        if intent == "goodbye":
            return self._pick([f"Later{name_bit}!", "Catch you later.", "Rest up — bye!", "See ya!"], key)

        if intent == "ack":
            return self._pick(["Cool.", "Got it.", "Bet.", "Sounds good."], key)

        if intent == "praise":
            return self._pick(["Appreciate that 🙌", "Thanks! Trying my best.", "Nice, glad that worked!"], key)

        if intent == "who_are_you":
            return f"I'm Mia — your learning AI buddy (Stage {short_stage}). Chat or toss me a task."

        if intent == "vent":
            lead = prefix or "Ugh, that sucks. "
            return f"{lead}" + self._pick(["Wanna vent or fix it?", "Tell me what happened.", "One step at a time."], key)

        if "?" in user_prompt:
            if facts:
                return self._pick(["Good question. What's the goal?", "Not totally sure yet — tell me more?"], key)
            return self._pick(["Not sure yet — tell me more?", "Good question. What do you think?", "Hmm, give me a little context?"], key)

        if prefix:
            return f"{prefix}What do you need?"

        return self._pick(
            ["Gotcha. What's next?", "I'm listening — go on.", "Makes sense. Need me to do anything?", "Heard you."],
            key,
        )


class GeminiProvider(LLMProvider):
    """Google Gemini REST API adapter (zero extra SDK dependency)."""

    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str, context: dict[str, Any] | None = None) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 512},
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()


class OpenAICompatibleProvider(LLMProvider):
    """Adapter for OpenAI, NVIDIA NIM (Nemotron), Ollama, vLLM, Groq, OpenRouter."""

    def __init__(self, name: str, base_url: str, api_key: str | None, model: str) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or "not-needed"
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str, context: dict[str, Any] | None = None) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.6,
            "max_tokens": 512,
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


class AnthropicProvider(LLMProvider):
    """Anthropic Messages API adapter."""

    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-latest") -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str, context: dict[str, Any] | None = None) -> str:
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 512,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return data["content"][0]["text"].strip()


def build_provider(settings: MiaSettings) -> LLMProvider:
    """Build configured LLM provider with graceful fallback to offline local mode."""
    p = settings.llm_provider
    if p == "gemini" and settings.gemini_api_key:
        return GeminiProvider(settings.gemini_api_key, settings.llm_model or "gemini-2.5-flash")
    if p == "nvidia" and settings.nvidia_api_key:
        return OpenAICompatibleProvider(
            "nvidia",
            settings.nvidia_base_url,
            settings.nvidia_api_key,
            settings.llm_model or "nvidia/llama-3.1-nemotron-70b-instruct",
        )
    if p == "openai" and settings.openai_api_key:
        return OpenAICompatibleProvider(
            "openai",
            settings.openai_base_url,
            settings.openai_api_key,
            settings.llm_model or "gpt-4o-mini",
        )
    if p == "ollama":
        return OpenAICompatibleProvider(
            "ollama",
            settings.ollama_base_url,
            None,
            settings.llm_model or "llama3.2",
        )
    if p == "anthropic" and settings.anthropic_api_key:
        return AnthropicProvider(settings.anthropic_api_key, settings.llm_model or "claude-3-5-sonnet-latest")
    return LocalSymbolicProvider()
