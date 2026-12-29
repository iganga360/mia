"""Unified CoALA 4-tier memory manager with Ebbinghaus decay and bi-temporal semantics."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any

from mia.memory.store import MiaStore
from mia.memory.working import WorkingMemory
from mia.models import AffectState, Episode, ProceduralSkill, SemanticTriple, SkillStep, utc_now

# Predicates where a new value supersedes the previous active value (single-valued world facts).
FUNCTIONAL_PREDICATES = {
    "name",
    "prefers_language",
    "location",
    "home_city",
    "bedtime",
    "wake_time",
    "active_mode",
    "theme",
    "default_device",
    "work_hours",
}

_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str) -> set[str]:
    """Unicode-aware word tokenizer that works cleanly across Latin and Indic/CJK scripts."""
    return {t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 1}


def ebbinghaus_retention(
    timestamp: datetime,
    *,
    importance: float,
    access_count: int,
    base_half_life_hours: float = 72.0,
    now: datetime | None = None,
) -> float:
    """Compute Ebbinghaus memory retention R(e, t) in (0, 1]."""
    ref = now or utc_now()
    age_hours = max(0.0, (ref - timestamp).total_seconds() / 3600.0)
    stability = max(1.0, base_half_life_hours * (1.0 + 0.65 * access_count) * (1.0 + 1.5 * importance))
    return math.exp(-age_hours / stability)


def lexical_overlap(query_tokens: set[str], doc_text: str) -> float:
    if not query_tokens:
        return 0.0
    doc_tokens = tokenize(doc_text)
    if not doc_tokens:
        return 0.0
    return len(query_tokens & doc_tokens) / len(query_tokens)


def affect_congruence(a: AffectState, b: AffectState) -> float:
    """1.0 when emotional states coincide in PAD space, decaying smoothly toward 0.0."""
    dist_sq = (
        (a.pleasure - b.pleasure) ** 2
        + (a.arousal - b.arousal) ** 2
        + (a.dominance - b.dominance) ** 2
    )
    max_dist_sq = 12.0  # diameter^2 of [-1, 1]^3 cube
    return max(0.0, 1.0 - math.sqrt(dist_sq / max_dist_sq))


class MemoryManager:
    """Facade uniting Working, Episodic, Bi-Temporal Semantic, and Procedural memory."""

    def __init__(
        self,
        store: MiaStore,
        *,
        working_capacity: int = 12,
        base_half_life_hours: float = 72.0,
    ) -> None:
        self.store = store
        self.working = WorkingMemory(capacity=working_capacity)
        self.base_half_life_hours = base_half_life_hours

    # --- Episodic ---

    def record_episode(self, episode: Episode) -> Episode:
        self.store.save_episode(episode)
        self.working.push(
            role="user",
            content=episode.user_input,
            salience=episode.importance,
            metadata={"episode_id": episode.id, "intent": episode.intent},
        )
        self.working.push(
            role="mia",
            content=episode.mia_response,
            salience=min(1.0, episode.importance * 0.9),
            metadata={"episode_id": episode.id, "outcome": episode.outcome},
        )
        return episode

    def recall_episodes(
        self,
        query: str,
        *,
        affect: AffectState | None = None,
        limit: int = 5,
        touch: bool = False,
    ) -> list[tuple[Episode, float]]:
        q_tokens = tokenize(query)
        now = utc_now()
        candidates = self.store.list_episodes(limit=250)
        scored: list[tuple[Episode, float]] = []
        for ep in candidates:
            if (ep.user_feedback or 0) < 0:
                continue
            lex = lexical_overlap(q_tokens, f"{ep.user_input} {ep.mia_response} {ep.intent}")
            ret = ebbinghaus_retention(
                ep.timestamp,
                importance=ep.importance,
                access_count=ep.access_count,
                base_half_life_hours=self.base_half_life_hours,
                now=now,
            )
            aff = affect_congruence(affect, ep.user_affect) if affect else 0.5
            score = 0.45 * lex + 0.25 * ret + 0.20 * ep.importance + 0.10 * aff
            if q_tokens and lex == 0.0 and score < 0.35:
                continue
            if lex > 0:
                score += 0.20 * (ep.user_feedback or 0)
            scored.append((ep, round(score, 4)))
        scored.sort(key=lambda pair: pair[1], reverse=True)
        top = scored[:limit]
        if touch:
            for ep, _ in top:
                self.store.bump_episode_access(ep.id)
        return top

    # --- Semantic (Bi-Temporal Knowledge Graph) ---

    def upsert_fact(
        self,
        subject: str,
        predicate: str,
        obj: str,
        *,
        confidence: float = 0.75,
        source_episode_id: str | None = None,
    ) -> tuple[SemanticTriple, bool]:
        """Insert or reinforce a bi-temporal fact.

        Returns ``(triple, superseded_previous)``.
        """
        s_clean = subject.strip().lower()
        p_clean = predicate.strip().lower().replace(" ", "_")
        o_clean = obj.strip()
        now = utc_now()

        active = self.store.list_triples(subject=s_clean, predicate=p_clean, include_invalidated=False)
        for existing in active:
            if existing.object.lower() == o_clean.lower():
                existing.reinforcement_count += 1
                existing.confidence = round(1.0 - (1.0 - existing.confidence) * 0.6, 4)
                if source_episode_id:
                    existing.source_episode_id = source_episode_id
                self.store.save_triple(existing)
                return existing, False

        superseded = False
        if p_clean in FUNCTIONAL_PREDICATES or p_clean.startswith("favorite_"):
            for existing in active:
                existing.valid_until = now
                existing.invalidated_at = now
                self.store.save_triple(existing)
                superseded = True

        new_triple = SemanticTriple(
            subject=s_clean,
            predicate=p_clean,
            object=o_clean,
            valid_from=now,
            confidence=max(0.1, min(1.0, confidence)),
            source_episode_id=source_episode_id,
        )
        self.store.save_triple(new_triple)
        return new_triple, superseded

    def recall_facts(self, query: str | None = None, *, limit: int = 8) -> list[SemanticTriple]:
        triples = self.store.list_triples(include_invalidated=False)
        if not query:
            return triples[:limit]
        q_tokens = tokenize(query)
        ranked = sorted(
            triples,
            key=lambda t: (
                lexical_overlap(q_tokens, f"{t.subject} {t.predicate.replace('_', ' ')} {t.object}")
                + 0.35 * t.confidence
            ),
            reverse=True,
        )
        return ranked[:limit]

    def get_fact_value(self, subject: str, predicate: str) -> str | None:
        triples = self.store.list_triples(
            subject=subject.strip().lower(),
            predicate=predicate.strip().lower().replace(" ", "_"),
            include_invalidated=False,
        )
        return triples[0].object if triples else None

    # --- Procedural (Skills) ---

    def learn_skill(
        self,
        *,
        name: str,
        trigger_phrases: list[str],
        intent_key: str,
        steps: list[SkillStep],
        description: str = "",
        origin: str = "taught",
        risk_tier: str = "low_impact",
        verified: bool = False,
    ) -> ProceduralSkill:
        from mia.models import RiskTier

        existing = self.store.get_skill_by_name(name)
        now = utc_now()
        if existing:
            merged_triggers = list(dict.fromkeys([*existing.trigger_phrases, *[p.lower() for p in trigger_phrases]]))
            existing.trigger_phrases = merged_triggers
            existing.intent_key = intent_key
            existing.steps = steps
            existing.description = description or existing.description
            existing.version += 1
            existing.verified = existing.verified or verified
            existing.origin = origin
            existing.risk_tier = RiskTier(risk_tier)
            existing.updated_at = now
            self.store.save_skill(existing)
            return existing

        skill = ProceduralSkill(
            name=name,
            trigger_phrases=[p.lower().strip() for p in trigger_phrases if p.strip()],
            intent_key=intent_key,
            description=description,
            steps=steps,
            risk_tier=RiskTier(risk_tier),
            verified=verified,
            origin=origin,
            created_at=now,
            updated_at=now,
        )
        self.store.save_skill(skill)
        return skill

    def record_skill_outcome(self, name: str, ok: bool) -> ProceduralSkill | None:
        skill = self.store.get_skill_by_name(name)
        if skill is None:
            return None
        if ok:
            skill.success_count += 1
            if skill.success_count >= 2:
                skill.verified = True
        else:
            skill.failure_count += 1
        skill.updated_at = utc_now()
        self.store.save_skill(skill)
        return skill

    def match_skill(self, text: str, intent_key: str | None = None) -> tuple[ProceduralSkill | None, float]:
        low = text.lower().strip()
        q_tokens = tokenize(low)
        best_skill: ProceduralSkill | None = None
        best_score = 0.0
        for skill in self.store.list_skills():
            phrase_hit = 0.0
            for phrase in skill.trigger_phrases:
                p_low = phrase.lower()
                if p_low and p_low in low:
                    phrase_hit = max(phrase_hit, 0.92)
                else:
                    phrase_hit = max(phrase_hit, lexical_overlap(tokenize(p_low), low) * 0.85)
            intent_hit = 0.8 if (intent_key and skill.intent_key == intent_key) else 0.0
            name_hit = lexical_overlap(q_tokens, skill.name.replace("_", " ")) * 0.7
            score = max(phrase_hit, intent_hit, name_hit)
            if score > best_score:
                best_score = score
                best_skill = skill
        if best_score < 0.45:
            return None, 0.0
        return best_skill, round(best_score, 4)

    def stats(self) -> dict[str, Any]:
        skills = self.store.list_skills()
        active_triples = self.store.list_triples(include_invalidated=False)
        all_triples = self.store.list_triples(include_invalidated=True)
        return {
            "working_items": len(self.working.recent()),
            "episodes_total": self.store.count_episodes(),
            "semantic_facts_active": len(active_triples),
            "semantic_facts_historical": len(all_triples) - len(active_triples),
            "skills_total": len(skills),
            "skills_verified": sum(1 for s in skills if s.verified),
        }
