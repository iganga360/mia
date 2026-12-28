"""Core typed domain models shared across Mia's cognition, memory, safety, and devices."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import IntEnum, StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def new_id(prefix: str = "") -> str:
    """Generate a compact unique identifier with optional prefix."""
    token = uuid4().hex[:12]
    return f"{prefix}_{token}" if prefix else token


class DevelopmentalStage(IntEnum):
    """Human-inspired cognitive development stages (Prenatal -> Autonomous Partner)."""

    PRENATAL = 0  # 9-month gestation blueprint: drives, schemas, safety constitution
    NEWBORN = 1  # Sensorimotor: basic perception, reflexes, cause-and-effect feedback
    CHILD = 2  # Language acquisition, emotional attunement, semantic bonding
    LEARNER = 3  # Concrete operational: ZPD scaffolding, point-to-point skills, planning
    PARTNER = 4  # Formal operational: autonomous multi-device mastery & self-reflection


class RiskTier(StrEnum):
    """E.D.I.T.H.-inspired four-tier safety risk classification."""

    READ_ONLY = "read_only"
    LOW_IMPACT = "low_impact"
    SENSITIVE = "sensitive"
    CRITICAL = "critical"


class AffectState(BaseModel):
    """Continuous PAD (Pleasure, Arousal, Dominance) emotional vector in [-1, 1]^3."""

    pleasure: float = Field(default=0.25, ge=-1.0, le=1.0)
    arousal: float = Field(default=0.0, ge=-1.0, le=1.0)
    dominance: float = Field(default=0.25, ge=-1.0, le=1.0)
    mood_label: str = "calm"
    confidence: float = Field(default=0.6, ge=0.0, le=1.0)
    detected_cues: list[str] = Field(default_factory=list)


class Episode(BaseModel):
    """Episodic memory record capturing a single lived experience."""

    id: str = Field(default_factory=lambda: new_id("ep"))
    timestamp: datetime = Field(default_factory=utc_now)
    user_input: str
    mia_response: str
    language: str = "en"
    intent: str = "conversation"
    user_affect: AffectState = Field(default_factory=AffectState)
    mia_affect: AffectState = Field(default_factory=AffectState)
    actions_taken: list[dict[str, Any]] = Field(default_factory=list)
    outcome: str = "neutral"  # success | failure | scaffold | pending_confirmation | neutral
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    access_count: int = 0
    user_feedback: float | None = None  # -1.0 .. +1.0
    reflection: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class SemanticTriple(BaseModel):
    """Bi-temporal semantic knowledge graph edge (Zep/Graphiti-inspired)."""

    id: str = Field(default_factory=lambda: new_id("fact"))
    subject: str
    predicate: str
    object: str
    valid_from: datetime = Field(default_factory=utc_now)
    valid_until: datetime | None = None
    invalidated_at: datetime | None = None
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    source_episode_id: str | None = None
    reinforcement_count: int = 1

    @property
    def is_active(self) -> bool:
        return self.invalidated_at is None and self.valid_until is None


class SkillStep(BaseModel):
    """One atomic device/tool step inside a reusable procedural skill."""

    device_id: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)
    description: str = ""


class ProceduralSkill(BaseModel):
    """Versioned executable/declarative skill learned via teaching or crystallization."""

    id: str = Field(default_factory=lambda: new_id("sk"))
    name: str
    trigger_phrases: list[str] = Field(default_factory=list)
    intent_key: str
    description: str = ""
    steps: list[SkillStep] = Field(default_factory=list)
    preconditions: list[str] = Field(default_factory=list)
    risk_tier: RiskTier = RiskTier.LOW_IMPACT
    version: int = 1
    success_count: int = 0
    failure_count: int = 0
    verified: bool = False
    origin: str = "taught"  # innate | taught | crystallized
    stage_required: DevelopmentalStage = DevelopmentalStage.NEWBORN
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @property
    def success_rate(self) -> float:
        """Laplace-smoothed Beta mean success probability."""
        return (self.success_count + 1) / (self.success_count + self.failure_count + 2)


class DeviceCapability(BaseModel):
    """Structured declaration of one action a device supports (MCP-aligned)."""

    name: str
    description: str
    risk_tier: RiskTier = RiskTier.LOW_IMPACT
    parameters_schema: dict[str, Any] = Field(default_factory=dict)


class DeviceInfo(BaseModel):
    """Metadata describing a connected physical or simulated device."""

    id: str
    name: str
    kind: str  # android | desktop | iot | web | simulator
    driver: str
    online: bool = True
    state: dict[str, Any] = Field(default_factory=dict)
    capabilities: list[DeviceCapability] = Field(default_factory=list)


class ActionRequest(BaseModel):
    """Request to invoke a capability on a target device."""

    id: str = Field(default_factory=lambda: new_id("act"))
    device_id: str
    action: str
    params: dict[str, Any] = Field(default_factory=dict)
    risk_tier: RiskTier = RiskTier.LOW_IMPACT
    rationale: str = ""
    requested_at: datetime = Field(default_factory=utc_now)


class ActionResult(BaseModel):
    """Outcome returned by executing a device action."""

    request_id: str
    device_id: str
    action: str
    ok: bool
    message: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    blocked: bool = False
    requires_confirmation: bool = False
    confirmation_id: str | None = None
    executed_at: datetime = Field(default_factory=utc_now)


class PendingConfirmation(BaseModel):
    """Human-in-the-loop approval ticket for SENSITIVE or CRITICAL actions."""

    id: str = Field(default_factory=lambda: new_id("cfm"))
    action_request: ActionRequest
    reason: str
    status: str = "pending"  # pending | approved | denied | expired
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    resolved_at: datetime | None = None


class PrenatalMilestone(BaseModel):
    """One of the 9 prenatal gestation checkpoints before birth into Stage 1."""

    month: int
    name: str
    description: str
    ready: bool = True


class DevelopmentalSnapshot(BaseModel):
    """Live snapshot of Mia's developmental maturity and promotion progress."""

    stage: DevelopmentalStage
    stage_name: str
    stage_description: str
    experience_points: int
    episodes_total: int
    semantic_facts_active: int
    skills_total: int
    skills_verified: int
    sleep_cycles: int
    success_rate: float
    progress_to_next: float = Field(ge=0.0, le=1.0)
    next_stage_name: str | None = None
    next_stage_blockers: list[str] = Field(default_factory=list)
    curriculum: list[str] = Field(default_factory=list)
    drives: dict[str, float] = Field(default_factory=dict)
    prenatal_blueprint: list[PrenatalMilestone] = Field(default_factory=list)
    born_at: datetime


class ThoughtTrace(BaseModel):
    """Auditable cognitive trace for every turn."""

    language: str
    intent: str
    confidence: float
    mode: str  # execute | scaffold | converse | confirm | learn | blocked
    user_affect: AffectState
    mia_affect: AffectState
    recalled_episodes: int = 0
    recalled_facts: list[str] = Field(default_factory=list)
    matched_skill: str | None = None
    decision_score: float = 0.0
    reflection: str = ""
    llm_provider: str = "local"


class ChatResponse(BaseModel):
    """Structured response from MiaBrain.process()."""

    episode_id: str
    reply: str
    language: str
    thought: ThoughtTrace
    actions: list[ActionResult] = Field(default_factory=list)
    pending_confirmations: list[PendingConfirmation] = Field(default_factory=list)
    stage: DevelopmentalStage
    stage_name: str
    promoted_to: str | None = None
    learned_facts: list[str] = Field(default_factory=list)


class ConsolidationReport(BaseModel):
    """Summary returned after an offline sleep consolidation cycle."""

    cycle_number: int
    episodes_reviewed: int
    episodes_pruned: int
    facts_extracted: int
    skills_crystallized: list[str] = Field(default_factory=list)
    curriculum_updated: list[str] = Field(default_factory=list)
    stage_before: str
    stage_after: str
    promoted: bool = False
    timestamp: datetime = Field(default_factory=utc_now)
