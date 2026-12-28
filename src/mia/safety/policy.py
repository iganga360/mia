"""Four-tier safety policy gate, human confirmation tickets, global kill switch, and audit log."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from mia.config import MiaSettings
from mia.memory.store import MiaStore
from mia.models import ActionRequest, PendingConfirmation, RiskTier, utc_now


class SafetyPolicyGate:
    """Structural safety enforcement that sits in front of EVERY device actuation."""

    def __init__(self, store: MiaStore, settings: MiaSettings) -> None:
        self.store = store
        self.settings = settings

    def is_killed(self) -> bool:
        return bool(self.store.get_state("kill_switch_active", False))

    def activate_kill_switch(self, reason: str = "User activated emergency kill switch") -> None:
        self.store.set_state("kill_switch_active", True)
        self.store.append_audit("safety", "kill_switch_activated", {"reason": reason})

    def deactivate_kill_switch(self, reason: str = "User resumed Mia operations") -> None:
        self.store.set_state("kill_switch_active", False)
        self.store.append_audit("safety", "kill_switch_deactivated", {"reason": reason})

    def evaluate(self, request: ActionRequest) -> tuple[str, str, PendingConfirmation | None]:
        """Evaluate an ActionRequest.

        Returns ``(verdict, reason, ticket)`` where verdict is one of:
        ``"allow"``, ``"block"``, ``"confirm"``.
        """
        if self.is_killed() and request.risk_tier != RiskTier.READ_ONLY:
            reason = "Emergency kill switch is active; all device actuations are paused."
            self.store.append_audit(
                "safety",
                "action_blocked_kill_switch",
                {"device_id": request.device_id, "action": request.action},
            )
            return "block", reason, None

        needs_confirmation = (
            (request.risk_tier == RiskTier.CRITICAL and self.settings.require_confirmation_critical)
            or (request.risk_tier == RiskTier.SENSITIVE and self.settings.require_confirmation_sensitive)
        )
        if needs_confirmation:
            now = utc_now()
            reason = (
                f"Risk tier '{request.risk_tier.value.upper()}' requires explicit owner confirmation: "
                f"{request.rationale or f'{request.device_id}.{request.action}'}"
            )
            ticket = PendingConfirmation(
                action_request=request,
                reason=reason,
                status="pending",
                created_at=now,
                expires_at=now + timedelta(seconds=self.settings.confirmation_ttl_seconds),
            )
            self.store.save_confirmation(ticket)
            self.store.append_audit(
                "safety",
                "confirmation_requested",
                {
                    "confirmation_id": ticket.id,
                    "device_id": request.device_id,
                    "action": request.action,
                    "risk_tier": request.risk_tier.value,
                },
            )
            return "confirm", reason, ticket

        self.store.append_audit(
            "safety",
            "action_allowed",
            {
                "device_id": request.device_id,
                "action": request.action,
                "risk_tier": request.risk_tier.value,
            },
        )
        return "allow", "Action permitted by safety policy.", None

    def resolve_ticket(self, confirmation_id: str, approved: bool) -> PendingConfirmation | None:
        ticket = self.store.get_confirmation(confirmation_id)
        if ticket is None:
            return None
        now = utc_now()
        if ticket.status != "pending":
            return ticket
        if now > ticket.expires_at:
            ticket.status = "expired"
            ticket.resolved_at = now
            self.store.save_confirmation(ticket)
            self.store.append_audit("safety", "confirmation_expired", {"confirmation_id": ticket.id})
            return ticket

        ticket.status = "approved" if approved else "denied"
        ticket.resolved_at = now
        self.store.save_confirmation(ticket)
        self.store.append_audit(
            "safety",
            "confirmation_approved" if approved else "confirmation_denied",
            {
                "confirmation_id": ticket.id,
                "device_id": ticket.action_request.device_id,
                "action": ticket.action_request.action,
            },
        )
        return ticket

    def status(self) -> dict[str, Any]:
        return {
            "kill_switch_active": self.is_killed(),
            "require_confirmation_sensitive": self.settings.require_confirmation_sensitive,
            "require_confirmation_critical": self.settings.require_confirmation_critical,
            "pending_confirmations": len(self.store.list_confirmations("pending")),
        }
