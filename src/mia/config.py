"""Environment-driven runtime configuration for Mia.

No secrets are ever hardcoded; all optional LLM and device credentials are
read from environment variables at startup.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str) -> list[str]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass
class MiaSettings:
    """Configuration for a Mia agent instance."""

    name: str = "Mia"
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("MIA_DATA_DIR", ".mia")))
    host: str = field(default_factory=lambda: os.getenv("MIA_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("MIA_PORT", "8765")))
    bridge_token: str | None = field(
        default_factory=lambda: os.getenv("MIA_BRIDGE_TOKEN") or None
    )

    # Pluggable LLM provider: local | gemini | openai | nvidia | ollama | anthropic
    llm_provider: str = field(
        default_factory=lambda: os.getenv("MIA_LLM_PROVIDER", "local").strip().lower()
    )
    llm_model: str = field(default_factory=lambda: os.getenv("MIA_LLM_MODEL", "").strip())

    gemini_api_key: str | None = field(default_factory=lambda: os.getenv("GEMINI_API_KEY") or None)
    openai_api_key: str | None = field(default_factory=lambda: os.getenv("OPENAI_API_KEY") or None)
    openai_base_url: str = field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    )
    nvidia_api_key: str | None = field(default_factory=lambda: os.getenv("NVIDIA_API_KEY") or None)
    nvidia_base_url: str = field(
        default_factory=lambda: os.getenv(
            "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"
        ).rstrip("/")
    )
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1").rstrip(
            "/"
        )
    )
    anthropic_api_key: str | None = field(
        default_factory=lambda: os.getenv("ANTHROPIC_API_KEY") or None
    )

    # Universal device drivers
    enable_simulator: bool = field(
        default_factory=lambda: _env_bool("MIA_ENABLE_SIMULATOR", True)
    )
    enable_adb: bool = field(default_factory=lambda: _env_bool("MIA_ENABLE_ADB", False))
    adb_serial: str | None = field(default_factory=lambda: os.getenv("MIA_ADB_SERIAL") or None)
    enable_desktop: bool = field(default_factory=lambda: _env_bool("MIA_ENABLE_DESKTOP", False))
    desktop_allowlist: list[str] = field(default_factory=lambda: _env_list("MIA_DESKTOP_ALLOWLIST"))
    home_assistant_url: str | None = field(
        default_factory=lambda: (os.getenv("HOME_ASSISTANT_URL") or "").rstrip("/") or None
    )
    home_assistant_token: str | None = field(
        default_factory=lambda: os.getenv("HOME_ASSISTANT_TOKEN") or None
    )

    # Safety gates
    require_confirmation_sensitive: bool = field(
        default_factory=lambda: _env_bool("MIA_REQUIRE_CONFIRMATION_SENSITIVE", True)
    )
    require_confirmation_critical: bool = field(
        default_factory=lambda: _env_bool("MIA_REQUIRE_CONFIRMATION_CRITICAL", True)
    )
    confirmation_ttl_seconds: int = 600

    # Cognitive parameters
    working_memory_capacity: int = 12
    base_memory_half_life_hours: float = 72.0
    scaffold_confidence_threshold: float = 0.45

    mongodb_uri: str | None = field(
        default_factory=lambda: os.getenv("MIA_MONGODB_URI") or None, repr=False
    )
    mongodb_database: str | None = field(
        default_factory=lambda: os.getenv("MIA_MONGODB_DATABASE") or None
    )

    @property
    def db_path(self) -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        return self.data_dir / "mia.db"
