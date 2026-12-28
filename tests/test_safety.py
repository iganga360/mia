from pathlib import Path

from mia.config import MiaSettings
from mia.memory.store import MiaStore
from mia.models import ActionRequest, RiskTier
from mia.safety.policy import SafetyPolicyGate


def test_safety_tiers_and_kill_switch(tmp_path: Path) -> None:
    cfg = MiaSettings(data_dir=tmp_path)
    store = MiaStore(cfg.db_path)
    try:
        gate = SafetyPolicyGate(store, cfg)

        verdict, _, ticket = gate.evaluate(
            ActionRequest(device_id="android-sim", action="battery", risk_tier=RiskTier.READ_ONLY)
        )
        assert verdict == "allow" and ticket is None

        verdict, _, ticket = gate.evaluate(
            ActionRequest(device_id="home-sim", action="unlock_door", risk_tier=RiskTier.CRITICAL, rationale="unlock")
        )
        assert verdict == "confirm" and ticket is not None

        resolved = gate.resolve_ticket(ticket.id, approved=False)
        assert resolved is not None and resolved.status == "denied"

        gate.activate_kill_switch("test")
        verdict_low, _, _ = gate.evaluate(
            ActionRequest(device_id="home-sim", action="set_light", risk_tier=RiskTier.LOW_IMPACT)
        )
        assert verdict_low == "block"

        # READ_ONLY remains allowed for inspection while kill switch is active.
        verdict_read, _, _ = gate.evaluate(
            ActionRequest(device_id="android-sim", action="battery", risk_tier=RiskTier.READ_ONLY)
        )
        assert verdict_read == "allow"

        gate.deactivate_kill_switch("done")
        verdict_resumed, _, _ = gate.evaluate(
            ActionRequest(device_id="home-sim", action="set_light", risk_tier=RiskTier.LOW_IMPACT)
        )
        assert verdict_resumed == "allow"
    finally:
        store.close()
