"""Durable SQLite (WAL mode) persistence store for Mia's 4-tier memory and audit logs."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from mia.models import (
    AffectState,
    Episode,
    PendingConfirmation,
    ProceduralSkill,
    SemanticTriple,
    SkillStep,
    utc_now,
)


def _dt_to_iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt is not None else None


def _iso_to_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    return datetime.fromisoformat(raw)


class MiaStore:
    """Thread-safe SQLite store backing episodic, semantic, procedural, safety, and state tables."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._init_schema()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _init_schema(self) -> None:
        """Prenatal memory cortex schema initialization."""
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS episodes (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                user_input TEXT NOT NULL,
                mia_response TEXT NOT NULL,
                language TEXT NOT NULL,
                intent TEXT NOT NULL,
                user_affect TEXT NOT NULL,
                mia_affect TEXT NOT NULL,
                actions_taken TEXT NOT NULL,
                outcome TEXT NOT NULL,
                importance REAL NOT NULL,
                access_count INTEGER NOT NULL DEFAULT 0,
                user_feedback REAL,
                reflection TEXT NOT NULL DEFAULT '',
                metadata TEXT NOT NULL DEFAULT '{}'
            );

            CREATE INDEX IF NOT EXISTS idx_episodes_ts ON episodes(timestamp DESC);
            CREATE INDEX IF NOT EXISTS idx_episodes_intent ON episodes(intent);

            CREATE TABLE IF NOT EXISTS semantic_triples (
                id TEXT PRIMARY KEY,
                subject TEXT NOT NULL,
                predicate TEXT NOT NULL,
                object TEXT NOT NULL,
                valid_from TEXT NOT NULL,
                valid_until TEXT,
                invalidated_at TEXT,
                confidence REAL NOT NULL,
                source_episode_id TEXT,
                reinforcement_count INTEGER NOT NULL DEFAULT 1
            );

            CREATE INDEX IF NOT EXISTS idx_triples_sp ON semantic_triples(subject, predicate);

            CREATE TABLE IF NOT EXISTS skills (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                trigger_phrases TEXT NOT NULL,
                intent_key TEXT NOT NULL,
                description TEXT NOT NULL,
                steps TEXT NOT NULL,
                preconditions TEXT NOT NULL,
                risk_tier TEXT NOT NULL,
                version INTEGER NOT NULL,
                success_count INTEGER NOT NULL,
                failure_count INTEGER NOT NULL,
                verified INTEGER NOT NULL,
                origin TEXT NOT NULL,
                stage_required INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pending_confirmations (
                id TEXT PRIMARY KEY,
                action_request TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                resolved_at TEXT
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                category TEXT NOT NULL,
                event TEXT NOT NULL,
                details TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    # --- Key-Value State ---

    def get_state(self, key: str, default: Any = None) -> Any:
        with self._lock:
            row = self._conn.execute("SELECT value FROM state WHERE key = ?", (key,)).fetchone()
        if row is None:
            return default
        return json.loads(row["value"])

    def set_state(self, key: str, value: Any) -> None:
        now = _dt_to_iso(utc_now())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO state (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, json.dumps(value), now),
            )
            self._conn.commit()

    # --- Episodic Memory ---

    def save_episode(self, ep: Episode) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO episodes (
                    id, timestamp, user_input, mia_response, language, intent,
                    user_affect, mia_affect, actions_taken, outcome, importance,
                    access_count, user_feedback, reflection, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ep.id,
                    _dt_to_iso(ep.timestamp),
                    ep.user_input,
                    ep.mia_response,
                    ep.language,
                    ep.intent,
                    ep.user_affect.model_dump_json(),
                    ep.mia_affect.model_dump_json(),
                    json.dumps(ep.actions_taken),
                    ep.outcome,
                    ep.importance,
                    ep.access_count,
                    ep.user_feedback,
                    ep.reflection,
                    json.dumps(ep.metadata),
                ),
            )
            self._conn.commit()

    def _row_to_episode(self, row: sqlite3.Row) -> Episode:
        return Episode(
            id=row["id"],
            timestamp=_iso_to_dt(row["timestamp"]) or utc_now(),
            user_input=row["user_input"],
            mia_response=row["mia_response"],
            language=row["language"],
            intent=row["intent"],
            user_affect=AffectState.model_validate_json(row["user_affect"]),
            mia_affect=AffectState.model_validate_json(row["mia_affect"]),
            actions_taken=json.loads(row["actions_taken"]),
            outcome=row["outcome"],
            importance=float(row["importance"]),
            access_count=int(row["access_count"]),
            user_feedback=row["user_feedback"],
            reflection=row["reflection"],
            metadata=json.loads(row["metadata"]),
        )

    def get_episode(self, episode_id: str) -> Episode | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM episodes WHERE id = ?", (episode_id,)
            ).fetchone()
        return self._row_to_episode(row) if row else None

    def list_episodes(self, limit: int = 200) -> list[Episode]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM episodes ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row_to_episode(r) for r in rows]

    def count_episodes(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) AS c FROM episodes").fetchone()
        return int(row["c"])

    def delete_episode(self, episode_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM episodes WHERE id = ?", (episode_id,))
            self._conn.commit()

    def bump_episode_access(self, episode_id: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE episodes SET access_count = access_count + 1 WHERE id = ?", (episode_id,)
            )
            self._conn.commit()

    def update_episode_feedback(self, episode_id: str, feedback: float, reflection: str = "") -> Episode | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM episodes WHERE id = ?", (episode_id,)
            ).fetchone()
            if row is None:
                return None
            new_importance = min(1.0, max(float(row["importance"]), 0.65 + 0.25 * abs(feedback)))
            combined_reflection = reflection or row["reflection"]
            self._conn.execute(
                "UPDATE episodes SET user_feedback = ?, importance = ?, reflection = ? WHERE id = ?",
                (max(-1.0, min(1.0, feedback)), new_importance, combined_reflection, episode_id),
            )
            self._conn.commit()
        return self.get_episode(episode_id)

    # --- Semantic Memory (Bi-Temporal Triples) ---

    def save_triple(self, triple: SemanticTriple) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO semantic_triples (
                    id, subject, predicate, object, valid_from, valid_until,
                    invalidated_at, confidence, source_episode_id, reinforcement_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    triple.id,
                    triple.subject,
                    triple.predicate,
                    triple.object,
                    _dt_to_iso(triple.valid_from),
                    _dt_to_iso(triple.valid_until),
                    _dt_to_iso(triple.invalidated_at),
                    triple.confidence,
                    triple.source_episode_id,
                    triple.reinforcement_count,
                ),
            )
            self._conn.commit()

    def _row_to_triple(self, row: sqlite3.Row) -> SemanticTriple:
        return SemanticTriple(
            id=row["id"],
            subject=row["subject"],
            predicate=row["predicate"],
            object=row["object"],
            valid_from=_iso_to_dt(row["valid_from"]) or utc_now(),
            valid_until=_iso_to_dt(row["valid_until"]),
            invalidated_at=_iso_to_dt(row["invalidated_at"]),
            confidence=float(row["confidence"]),
            source_episode_id=row["source_episode_id"],
            reinforcement_count=int(row["reinforcement_count"]),
        )

    def list_triples(
        self,
        *,
        subject: str | None = None,
        predicate: str | None = None,
        include_invalidated: bool = False,
    ) -> list[SemanticTriple]:
        clauses: list[str] = []
        params: list[Any] = []
        if subject is not None:
            clauses.append("LOWER(subject) = LOWER(?)")
            params.append(subject)
        if predicate is not None:
            clauses.append("LOWER(predicate) = LOWER(?)")
            params.append(predicate)
        if not include_invalidated:
            clauses.append("invalidated_at IS NULL AND valid_until IS NULL")
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT * FROM semantic_triples {where} ORDER BY valid_from DESC", params
            ).fetchall()
        return [self._row_to_triple(r) for r in rows]

    # --- Procedural Memory (Skills) ---

    def save_skill(self, skill: ProceduralSkill) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO skills (
                    id, name, trigger_phrases, intent_key, description, steps,
                    preconditions, risk_tier, version, success_count, failure_count,
                    verified, origin, stage_required, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    trigger_phrases = excluded.trigger_phrases,
                    intent_key = excluded.intent_key,
                    description = excluded.description,
                    steps = excluded.steps,
                    preconditions = excluded.preconditions,
                    risk_tier = excluded.risk_tier,
                    version = excluded.version,
                    success_count = excluded.success_count,
                    failure_count = excluded.failure_count,
                    verified = excluded.verified,
                    origin = excluded.origin,
                    stage_required = excluded.stage_required,
                    updated_at = excluded.updated_at
                """,
                (
                    skill.id,
                    skill.name,
                    json.dumps(skill.trigger_phrases),
                    skill.intent_key,
                    skill.description,
                    json.dumps([s.model_dump() for s in skill.steps]),
                    json.dumps(skill.preconditions),
                    skill.risk_tier.value,
                    skill.version,
                    skill.success_count,
                    skill.failure_count,
                    1 if skill.verified else 0,
                    skill.origin,
                    int(skill.stage_required),
                    _dt_to_iso(skill.created_at),
                    _dt_to_iso(skill.updated_at),
                ),
            )
            self._conn.commit()

    def _row_to_skill(self, row: sqlite3.Row) -> ProceduralSkill:
        return ProceduralSkill(
            id=row["id"],
            name=row["name"],
            trigger_phrases=json.loads(row["trigger_phrases"]),
            intent_key=row["intent_key"],
            description=row["description"],
            steps=[SkillStep.model_validate(s) for s in json.loads(row["steps"])],
            preconditions=json.loads(row["preconditions"]),
            risk_tier=row["risk_tier"],
            version=int(row["version"]),
            success_count=int(row["success_count"]),
            failure_count=int(row["failure_count"]),
            verified=bool(row["verified"]),
            origin=row["origin"],
            stage_required=int(row["stage_required"]),
            created_at=_iso_to_dt(row["created_at"]) or utc_now(),
            updated_at=_iso_to_dt(row["updated_at"]) or utc_now(),
        )

    def get_skill_by_name(self, name: str) -> ProceduralSkill | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM skills WHERE LOWER(name) = LOWER(?)", (name,)
            ).fetchone()
        return self._row_to_skill(row) if row else None

    def list_skills(self) -> list[ProceduralSkill]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM skills ORDER BY verified DESC, success_count DESC, name ASC"
            ).fetchall()
        return [self._row_to_skill(r) for r in rows]

    # --- Pending Confirmations ---

    def save_confirmation(self, ticket: PendingConfirmation) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO pending_confirmations (
                    id, action_request, reason, status, created_at, expires_at, resolved_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ticket.id,
                    ticket.action_request.model_dump_json(),
                    ticket.reason,
                    ticket.status,
                    _dt_to_iso(ticket.created_at),
                    _dt_to_iso(ticket.expires_at),
                    _dt_to_iso(ticket.resolved_at),
                ),
            )
            self._conn.commit()

    def _row_to_confirmation(self, row: sqlite3.Row) -> PendingConfirmation:
        from mia.models import ActionRequest

        return PendingConfirmation(
            id=row["id"],
            action_request=ActionRequest.model_validate_json(row["action_request"]),
            reason=row["reason"],
            status=row["status"],
            created_at=_iso_to_dt(row["created_at"]) or utc_now(),
            expires_at=_iso_to_dt(row["expires_at"]) or utc_now(),
            resolved_at=_iso_to_dt(row["resolved_at"]),
        )

    def get_confirmation(self, confirmation_id: str) -> PendingConfirmation | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM pending_confirmations WHERE id = ?", (confirmation_id,)
            ).fetchone()
        return self._row_to_confirmation(row) if row else None

    def list_confirmations(self, status: str | None = "pending") -> list[PendingConfirmation]:
        with self._lock:
            if status is None:
                rows = self._conn.execute(
                    "SELECT * FROM pending_confirmations ORDER BY created_at DESC LIMIT 100"
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM pending_confirmations WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                ).fetchall()
        return [self._row_to_confirmation(r) for r in rows]

    # --- Immutable Audit Log ---

    def append_audit(self, category: str, event: str, details: dict[str, Any] | None = None) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO audit_log (timestamp, category, event, details) VALUES (?, ?, ?, ?)",
                (_dt_to_iso(utc_now()), category, event, json.dumps(details or {})),
            )
            self._conn.commit()

    def list_audit(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            {
                "id": int(r["id"]),
                "timestamp": r["timestamp"],
                "category": r["category"],
                "event": r["event"],
                "details": json.loads(r["details"]),
            }
            for r in rows
        ]
