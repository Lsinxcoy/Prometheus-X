"""Tests for governance/manager.py — Autonomy, Trust, ConfidenceGate, Grill, Constitution."""
import pytest

from prometheus_x.core.schema import (
    AutonomyLevel,
    ConfidenceAction,
    MemoryCategory,
    MemoryEntry,
    TrustLevel,
)
from prometheus_x.governance.manager import (
    CONSTITUTION_PRINCIPLES,
    ConfidenceGate,
    DriftDetector,
    EvolutionGrill,
    GovernanceManager,
    MANDATORY_QUESTIONS,
)


class TestAutonomyManager:
    def test_read_auto_allowed(self):
        gm = GovernanceManager()
        ok, _ = gm.autonomy.check("read_memory", AutonomyLevel.L0_FULL_AUTO)
        assert ok

    def test_forbidden_action_blocked(self):
        gm = GovernanceManager()
        ok, msg = gm.autonomy.check("execute_arbitrary_code", AutonomyLevel.L0_FULL_AUTO)
        assert not ok
        assert "insufficient" in msg

    def test_frequency_limit(self):
        gm = GovernanceManager()
        for _ in range(10):
            gm.autonomy.check("write_memory", AutonomyLevel.L1_SEMI_AUTO)
        ok, msg = gm.autonomy.check("write_memory", AutonomyLevel.L1_SEMI_AUTO)
        assert not ok
        assert "Frequency" in msg

    def test_unknown_action_uses_default(self):
        """Unknown actions should default to L3 approval."""
        gm = GovernanceManager()
        ok, msg = gm.autonomy.check("unknown_action", AutonomyLevel.L3_APPROVAL)
        assert ok  # L3 matches L3 default


class TestTrustManager:
    def test_pending_by_default(self):
        gm = GovernanceManager()
        assert gm.trust.get_trust("m1") == TrustLevel.PENDING

    def test_upgrade_to_high_signal(self):
        gm = GovernanceManager()
        gm.trust.record_source("m1", "source_a")
        assert gm.trust.get_trust("m1") == TrustLevel.PENDING
        gm.trust.record_source("m1", "source_b")
        assert gm.trust.get_trust("m1") == TrustLevel.HIGH_SIGNAL

    def test_upgrade_to_verified(self):
        gm = GovernanceManager()
        gm.trust.record_source("m1", "a")
        gm.trust.record_source("m1", "b")
        gm.trust.record_usage("m1", True)
        assert gm.trust.get_trust("m1") == TrustLevel.VERIFIED


class TestConfidenceGate:
    def test_high_confidence_proceeds(self):
        gate = ConfidenceGate()
        entry = MemoryEntry(confidence=0.9, category=MemoryCategory.FACT)
        assert gate.evaluate(entry) == ConfidenceAction.PROCEED

    def test_low_confidence_defers(self):
        gate = ConfidenceGate()
        entry = MemoryEntry(confidence=0.3, category=MemoryCategory.FACT)
        assert gate.evaluate(entry) == ConfidenceAction.DEFER

    def test_medium_confidence_asks(self):
        gate = ConfidenceGate()
        entry = MemoryEntry(confidence=0.6, category=MemoryCategory.FACT)
        assert gate.evaluate(entry) == ConfidenceAction.ASK


class TestEvolutionGrill:
    def test_passes_with_good_answers(self):
        grill = EvolutionGrill()
        proposal = {
            "Is this evolution truly necessary?": "Yes, because the current accuracy is 85% and target is 95%",
            "Is there a simpler solution?": "We could use a simpler approach with transfer learning instead",
            "What could this break?": "It might affect the existing API interface",
            "What is the rollback plan?": "We should implement feature flags and measure the impact",
            "Is the eval definition clear?": "Yes, we measure accuracy on the test set with specific threshold",
            "What is the expected fitness delta?": "We expect 85% to improve to 92% based on similar experiments",
            "Does this align with EvolutionKnobs?": "Yes, it uses moderate exploration and high verification",
        }
        passed, answers = grill.grill(proposal)
        assert passed
        assert len(answers) == len(MANDATORY_QUESTIONS)

    def test_fails_with_empty_answers(self):
        grill = EvolutionGrill()
        proposal = {q: "" for q in MANDATORY_QUESTIONS}
        passed, _ = grill.grill(proposal)
        assert not passed


class TestDriftDetector:
    def test_no_drift(self):
        dd = DriftDetector()
        dd.set_baseline("cpu", 50.0)
        dd.update("cpu", 52.0)
        drifts = dd.detect(threshold=0.2)
        assert not drifts.get("cpu", False)

    def test_detects_drift(self):
        dd = DriftDetector()
        dd.set_baseline("cpu", 50.0)
        dd.update("cpu", 80.0)
        drifts = dd.detect(threshold=0.2)
        assert drifts.get("cpu", False)

    def test_unknown_metric_no_drift(self):
        dd = DriftDetector()
        dd.set_baseline("known", 50.0)
        dd.update("unknown", 100.0)
        drifts = dd.detect()
        assert "unknown" not in drifts

    def test_trust_decay_reduces_verified(self):
        """TrustManager.decay should demote unused VERIFIED trusts."""
        import time
        gm = GovernanceManager()
        gm.trust.record_source("m1", "a")
        gm.trust.record_source("m1", "b")
        gm.trust.record_usage("m1", True)
        assert gm.trust.get_trust("m1") == TrustLevel.VERIFIED
        # Simulate old usage
        gm.trust._usage["m1"] = [time.time() - 86400 * 60]
        decayed = gm.trust.decay(max_age_days=30)
        assert len(decayed) >= 1


class TestConstitution:
    """Rule F: Every claim about constitution principles must be verifiable."""

    def test_principles_exist(self):
        assert len(CONSTITUTION_PRINCIPLES) >= 10

    def test_all_principles_have_id_and_rule(self):
        for p in CONSTITUTION_PRINCIPLES:
            assert "id" in p
            assert "rule" in p

    def test_mandatory_questions_exist(self):
        assert len(MANDATORY_QUESTIONS) == 7


class TestGovernanceAudit:
    def test_audit_returns_all_fields(self):
        gm = GovernanceManager()
        entry = MemoryEntry(content="test")
        result = gm.audit(entry, "read_memory")
        assert "allowed" in result
        assert "trust" in result
        assert "autonomy" in result
        assert "confidence" in result

    def test_forbidden_action_audited(self):
        gm = GovernanceManager()
        entry = MemoryEntry(content="test")
        result = gm.audit(entry, "execute_arbitrary_code")
        assert result["allowed"] is False

    def test_grill_rejects_empty_proposal(self):
        gm = GovernanceManager()
        passed, _ = gm.grill.grill({})
        assert not passed


class TestExceptionPaths:
    """pytest.raises: Invalid inputs must raise to protect system integrity."""

    def test_confidence_gate_rejects_none(self):
        gate = ConfidenceGate()
        with pytest.raises(AttributeError):
            gate.evaluate(None)

    def test_grill_rejects_none_proposal(self):
        grill = EvolutionGrill()
        with pytest.raises((TypeError, AttributeError)):
            grill.grill(None)
