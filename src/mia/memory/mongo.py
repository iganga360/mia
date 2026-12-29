"""Optional MongoDB persistence for a single MIA owner per database."""

from typing import Any

from pymongo import MongoClient, ReturnDocument

from mia.models import Episode, PendingConfirmation, ProceduralSkill, SemanticTriple, utc_now


class MongoStore:
    def __init__(self, uri: str, database: str | None = None):
        self.client = MongoClient(uri, timeoutMS=5000, serverSelectionTimeoutMS=4000)
        try:
            self.db = self.client[database] if database else self.client.get_default_database("mia")
            self.db.command("ping")
            self.db.episodes.create_index([("timestamp", -1)])
            self.db.facts.create_index([("subject_key", 1), ("predicate_key", 1)])
            self.db.confirmations.create_index([("status", 1), ("created_at", -1)])
        except Exception:
            self.close()
            raise

    def close(self):
        self.client.close()

    def get_state(self, key, default=None):
        doc = self.db.state.find_one({"_id": key})
        return doc["value"] if doc else default

    def set_state(self, key, value):
        self.db.state.replace_one({"_id": key}, {"value": value}, upsert=True)

    def save_episode(self, ep: Episode):
        self.db.episodes.replace_one({"_id": ep.id}, ep.model_dump(mode="json"), upsert=True)

    def get_episode(self, episode_id):
        row = self.db.episodes.find_one({"_id": episode_id})
        return Episode.model_validate(row) if row else None

    def list_episodes(self, limit=200):
        if limit <= 0:
            return []
        rows = self.db.episodes.find().sort("timestamp", -1).limit(limit)
        return [Episode.model_validate(row) for row in rows]

    def count_episodes(self):
        return self.db.episodes.count_documents({})

    def delete_episode(self, episode_id):
        self.db.episodes.delete_one({"_id": episode_id})

    def bump_episode_access(self, episode_id):
        self.db.episodes.update_one({"_id": episode_id}, {"$inc": {"access_count": 1}})

    def update_episode_feedback(self, episode_id, feedback, reflection=""):
        score = min(1.0, max(-1.0, feedback))
        fields = {"user_feedback": score}
        if reflection:
            fields["reflection"] = reflection
        row = self.db.episodes.find_one_and_update(
            {"_id": episode_id},
            {"$set": fields, "$max": {"importance": 0.65 + 0.25 * abs(score)}},
            return_document=ReturnDocument.AFTER,
        )
        return Episode.model_validate(row) if row else None

    def save_triple(self, triple: SemanticTriple):
        doc = triple.model_dump(mode="json")
        doc.update(subject_key=triple.subject.casefold(), predicate_key=triple.predicate.casefold())
        self.db.facts.replace_one({"_id": triple.id}, doc, upsert=True)

    def list_triples(self, *, subject=None, predicate=None, include_invalidated=False):
        query: dict[str, Any] = {}
        if subject is not None:
            query["subject_key"] = subject.casefold()
        if predicate is not None:
            query["predicate_key"] = predicate.casefold()
        if not include_invalidated:
            query.update(invalidated_at=None, valid_until=None)
        rows = self.db.facts.find(query).sort("valid_from", -1)
        return [SemanticTriple.model_validate(row) for row in rows]

    def save_skill(self, skill: ProceduralSkill):
        self.db.skills.replace_one(
            {"_id": skill.name.casefold()}, skill.model_dump(mode="json"), upsert=True
        )

    def get_skill_by_name(self, name):
        row = self.db.skills.find_one({"_id": name.casefold()})
        return ProceduralSkill.model_validate(row) if row else None

    def list_skills(self):
        rows = self.db.skills.find().sort([("verified", -1), ("success_count", -1), ("name", 1)])
        return [ProceduralSkill.model_validate(row) for row in rows]

    def save_confirmation(self, ticket: PendingConfirmation):
        self.db.confirmations.replace_one(
            {"_id": ticket.id}, ticket.model_dump(mode="json"), upsert=True
        )

    def get_confirmation(self, confirmation_id):
        row = self.db.confirmations.find_one({"_id": confirmation_id})
        return PendingConfirmation.model_validate(row) if row else None

    def list_confirmations(self, status="pending"):
        query = {} if status is None else {"status": status}
        rows = self.db.confirmations.find(query).sort("created_at", -1)
        if status is None:
            rows = rows.limit(100)
        return [PendingConfirmation.model_validate(row) for row in rows]

    def append_audit(self, category, event, details=None):
        counter = self.db.counters.find_one_and_update(
            {"_id": "audit"},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        self.db.audit.insert_one(
            {
                "_id": counter["seq"],
                "timestamp": utc_now().isoformat(),
                "category": category,
                "event": event,
                "details": details or {},
            }
        )

    def list_audit(self, limit=100):
        if limit <= 0:
            return []
        rows = list(self.db.audit.find().sort("_id", -1).limit(limit))
        for row in rows:
            row["id"] = row.pop("_id")
        return rows
