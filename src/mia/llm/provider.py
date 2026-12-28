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
    """Zero-key offline developmental response generator."""

    name = "local"

    async def generate(self, system_prompt: str, user_prompt: str, context: dict[str, Any] | None = None) -> str:
        ctx = context or {}
        stage_name = ctx.get("stage_name", "Newborn")
        mood = ctx.get("mood_label", "calm")
        facts = ctx.get("recalled_facts", [])
        prefix = ctx.get("tone_prefix", "")
        greeting = ctx.get("greeting", "")
        if ctx.get("intent") == "greeting":
            fact_tail = f" I remember: {facts[0]}." if facts else " Tell me your name or preferred language so I can learn about you."
            return f"{prefix}{greeting} (Stage: {stage_name}, mood: {mood}).{fact_tail}"
        if facts:
            return (
                f"{prefix}I noted your message ({mood} mood, {stage_name}). "
                f"Relevant memory: {'; '.join(facts[:2])}. "
                "How would you like to proceed or teach me next?"
            )
        return (
            f"{prefix}I'm listening and learning from every interaction ({stage_name}, mood: {mood}). "
            "You can ask me to control Android/smart-home devices, share preferences for me to remember, "
            "teach me a multi-step skill, or run sleep consolidation to grow my memory."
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
