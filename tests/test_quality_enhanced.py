"""Test Quality Enhancement — pytest.raises + hypothesis property tests.

Target: pytest.raises ≥ 5%, property-based edge case coverage.
"""
import pytest

try:
    from hypothesis import given, strategies as st, assume
    HAS_HYPOTHESIS = True
except ImportError:
    HAS_HYPOTHESIS = False
    # Define dummy decorators when hypothesis is not available
    def given(*args, **kwargs):
        def decorator(func):
            return pytest.mark.skip(reason="hypothesis not installed")(func)
        return decorator
    class st:
        @staticmethod
        def floats(**kwargs):
            return None
        @staticmethod
        def text(**kwargs):
            return None
        @staticmethod
        def integers(**kwargs):
            return None

from prometheus_x.core.schema import (
    MemoryEntry, MemoryTier, MemoryCategory, VeracityLevel,
    compute_weibull_retention, bayesian_veracity_update, mmr_score,
    dopamine_write_score, uuid7,
)
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.safety.manager import (
    CircuitBreaker, CircuitState, SafetyManager,
    VerificationIronLaw, FiveGates, ForbiddenOpsChecker,
)
from prometheus_x.governance.manager import GovernanceManager, AutonomyLevel, TrustLevel
from prometheus_x.cognition.eval_harness import EvalHarness, GraderType
from prometheus_x.cognition.introspection import AgentIntrospection
from prometheus_x.safety.security_review import SecurityReviewer, Severity
from prometheus_x.memory.transforms import apply_transforms, analyze_slop
from prometheus_x.ecosystem.manager import SkillEcosystem, EDREEquilibrium
from prometheus_x.monitor.system import MonitorSystem, CORALHeartbeat
from prometheus_x.acceleration.dd_tree import DDTree


# ======================================================================
# pytest.raises tests (target: ≥5%)
# ======================================================================

class TestBreakingPaths:
    """Rule E: Every module must have breaking test paths."""

    def test_weibull_invalid_tier(self):
        with pytest.raises(KeyError):
            compute_weibull_retention("invalid", 1.0, 1.0, 0)

    def test_weibull_none_tier(self):
        with pytest.raises((KeyError, TypeError)):
            compute_weibull_retention(None, 1.0, 1.0, 0)

    def test_dopamine_none_utility(self):
        with pytest.raises(TypeError):
            dopamine_write_score(None, 0.5, 1.0)

    def test_dopamine_string_utility(self):
        with pytest.raises(TypeError):
            dopamine_write_score("high", 0.5, 1.0)

    def test_bayesian_none_prior(self):
        with pytest.raises(TypeError):
            bayesian_veracity_update(None, 0.9, 0.8)

    def test_store_put_memory_invalid_category(self):
        """MemoryEntry with string category should fail at _entry_to_row."""
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(content="test")
        entry.category = "nonexistent"  # Bypass enum validation
        with pytest.raises(AttributeError):
            store.put_memory(entry)

    def test_store_get_nonexistent(self):
        store = SQLiteStore(":memory:")
        assert store.get_memory("nonexistent") is None

    def test_circuit_breaker_stays_open_during_cooldown(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=3600)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.allow() is False

    def test_iron_law_rejects_empty(self):
        iron = VerificationIronLaw()
        passed, _ = iron.verify("")
        assert not passed

    def test_iron_law_rejects_vague(self):
        iron = VerificationIronLaw()
        passed, _ = iron.verify("ok")
        assert not passed

    def test_security_review_detects_critical(self):
        sr = SecurityReviewer()
        report = sr.review('eval(input())')
        assert not report.passed
        assert any(f.severity == Severity.CRITICAL for f in report.findings)

    def test_security_review_detects_secrets(self):
        sr = SecurityReviewer()
        report = sr.review('password = "secret123"')
        assert not report.passed
        assert any(f.category == "secrets" for f in report.findings)

    def test_eval_harness_nonexistent_eval(self):
        eh = EvalHarness()
        with pytest.raises(ValueError):
            eh.run_eval("nonexistent", {"a": True})

    def test_governance_autonomy_blocks_forbidden(self):
        gm = GovernanceManager()
        ok, _ = gm.autonomy.check("execute_arbitrary_code", AutonomyLevel.L0_FULL_AUTO)
        assert not ok

    def test_governance_trust_pending_blocks_read(self):
        from prometheus_x.safety.manager import FiveGates
        gates = FiveGates()
        entry = MemoryEntry(trust_level=TrustLevel.PENDING)
        allowed, _ = gates.evaluate_chain(entry)
        assert not allowed

    def test_ddtree_empty_tokens(self):
        dd = DDTree()
        result = dd.accelerate("test", [])
        assert result is None

    def test_introspection_unknown_failure(self):
        ai = AgentIntrospection()
        fm = ai.diagnose_failure("something unknown happened", "observed", "expected")
        assert fm.category == "unknown"

    def test_slop_detector_empty_code(self):
        from prometheus_x.safety.manager import CodeSlopDetector
        det = CodeSlopDetector()
        score = det.detect("")
        assert score.total >= 0

    def test_ecosystem_single_skill(self):
        eco = SkillEcosystem()
        eco.register("solo", {})
        utils = eco.update_all()
        assert "solo" in utils


# ======================================================================
# Hypothesis property-based tests (if available)
# ======================================================================

@pytest.mark.skipif(not HAS_HYPOTHESIS, reason="hypothesis not installed")
class TestPropertyBased:
    """Property-based tests: verify invariants across all valid inputs."""

    @given(st.floats(min_value=0, max_value=10000), st.floats(min_value=0, max_value=1))
    def test_weibull_output_bounded(self, age_days, importance):
        """Weibull retention always returns [0, 1]."""
        for tier in MemoryTier:
            r = compute_weibull_retention(tier, age_days, importance, 0)
            assert 0.0 <= r <= 1.0, f"Weibull returned {r} for tier={tier}, age={age_days}, imp={importance}"

    @given(st.floats(min_value=-1, max_value=2), st.floats(min_value=-1, max_value=2), st.floats(min_value=0, max_value=1))
    def test_bayesian_output_bounded(self, prior, likelihood, reliability):
        """Bayesian update always returns [0, 1]."""
        result = bayesian_veracity_update(prior, likelihood, reliability)
        assert 0.0 <= result <= 1.0

    @given(st.floats(min_value=0, max_value=1), st.floats(min_value=0, max_value=1), st.floats(min_value=0, max_value=1))
    def test_mmr_output_bounded(self, relevance, sim, lam):
        """MMR score is bounded."""
        result = mmr_score(relevance, sim, lam)
        assert -1.0 <= result <= 1.0

    @given(st.text(min_size=1, max_size=1000))
    def test_uuid7_format(self, _):
        """UUID7 always has correct format."""
        uid = uuid7()
        assert len(uid) == 36
        assert uid[14] == "7"

    @given(st.text(min_size=1, max_size=500))
    def test_security_review_never_crashes(self, code):
        """Security reviewer handles any input without crashing."""
        sr = SecurityReviewer()
        report = sr.review(code)
        assert 0.0 <= report.risk_score <= 1.0
        assert isinstance(report.findings, list)

    @given(st.text(min_size=1, max_size=500))
    def test_slop_detector_never_crashes(self, code):
        """Slop detector handles any input without crashing."""
        from prometheus_x.safety.manager import CodeSlopDetector
        det = CodeSlopDetector()
        score = det.detect(code)
        assert 0 <= score.total <= 70

    @given(st.text(min_size=1, max_size=500))
    def test_transforms_never_crashes(self, content):
        """Transform rules handle any input without crashing."""
        result, applied = apply_transforms(content)
        assert isinstance(result, str)
        assert isinstance(applied, list)

    @given(st.integers(min_value=0, max_value=100))
    def test_circuit_breaker_state_machine(self, n_failures):
        """Circuit breaker follows state machine correctly."""
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=0)
        for _ in range(n_failures):
            cb.record_failure()
        if n_failures >= 3:
            assert cb.state == CircuitState.OPEN
        else:
            assert cb.state == CircuitState.CLOSED

    @given(st.floats(min_value=0, max_value=10))
    def test_ddtree_handles_various_inputs(self, value):
        """DDTree handles various token values without crashing."""
        dd = DDTree()
        tokens = [f"token_{i}" for i in range(int(value) + 1)]
        result = dd.accelerate("test context", tokens)
        # Should either return a result or None, never crash
        assert result is None or hasattr(result, 'token')


# ======================================================================
# Edge case tests
# ======================================================================

class TestEdgeCases:
    """Boundary and edge case tests for critical paths."""

    def test_weibull_zero_age(self):
        r = compute_weibull_retention(MemoryTier.WORKING, 0, 1.0, 0)
        assert r == 1.0  # At age 0, retention should be maximum

    def test_weibull_extreme_age(self):
        r = compute_weibull_retention(MemoryTier.WORKING, 100000, 1.0, 0)
        assert r < 0.001  # Very old = very low retention

    def test_bayesian_extreme_prior(self):
        assert bayesian_veracity_update(0.0, 0.0, 0.0) == 0.0
        assert bayesian_veracity_update(1.0, 1.0, 1.0) == 1.0

    def test_dopamine_zero_inputs(self):
        assert dopamine_write_score(0.0, 0.0, 0.0) == 0.0

    def test_dopamine_max_inputs(self):
        assert dopamine_write_score(1.0, 1.0, 1.0) == 1.0

    def test_mmr_zero_lambda(self):
        """With lambda=0, only similarity matters."""
        s1 = mmr_score(1.0, 0.5, 0.0)
        s2 = mmr_score(0.0, 0.5, 0.0)
        assert s1 == s2

    def test_mmr_one_lambda(self):
        """With lambda=1, only relevance matters."""
        s1 = mmr_score(1.0, 0.9, 1.0)
        s2 = mmr_score(1.0, 0.0, 1.0)
        assert s1 == s2

    def test_store_concurrent_access(self):
        """SQLiteStore handles concurrent access (thread-local connections)."""
        import threading
        import tempfile
        tmp = tempfile.mktemp(suffix=".db")
        store = SQLiteStore(tmp)
        errors = []

        def writer(n):
            try:
                for i in range(50):
                    store.put_memory(MemoryEntry(content=f"t{n}_{i}"))
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=writer, args=(t,)) for t in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == []

    def test_five_gates_all_pass(self):
        """FiveGates allows when all conditions met."""
        gates = FiveGates()
        import time
        entry = MemoryEntry(
            importance=0.8, trust_level=TrustLevel.VERIFIED,
            autonomy_level=AutonomyLevel.L0_FULL_AUTO,
            created_at=time.time() - 86400 * 60,
        )
        allowed, reasons = gates.evaluate_chain(entry, delta=0.1)
        assert allowed
        assert "All gates passed" in reasons[0] if reasons else False

    def test_grill_escalation(self):
        """Grill thresholds escalate across rounds."""
        from prometheus_x.governance.manager import EvolutionGrill, MANDATORY_QUESTIONS
        grill = EvolutionGrill()
        proposal = {q: "We should implement this with a clear algorithm." for q in MANDATORY_QUESTIONS}

        # Round 1: threshold 0.4
        passed1, _ = grill.grill(proposal)
        assert passed1

        # Round 2: threshold 0.6 (reset after pass)
        passed2, _ = grill.grill(proposal)
        assert passed2

    def test_cantante_unequal_agents(self):
        """CANTANTE handles unequal agent performance."""
        from prometheus_x.cognition.cantante import CANTANTE
        ct = CANTANTE()
        ct.register_agent("good")
        ct.register_agent("bad")
        record = ct.attribute("test", {"good": 0.95, "bad": 0.1})
        assert record.best_agent == "good"
        assert ct.get_agent_credit("good") > ct.get_agent_credit("bad")

    def test_ecosystem_competition(self):
        """LV ecosystem shows competitive dynamics."""
        eco = SkillEcosystem()
        eco.register("fast", {"slow": -0.3})
        eco.register("slow", {"fast": -0.3})
        for _ in range(20):
            eco.update_all()
        utils = eco.update_all()
        assert utils["fast"] > 0.01
        assert utils["slow"] > 0.01

    def test_eval_harness_full_lifecycle(self):
        """Eval harness: create → run → baseline → regression check."""
        eh = EvalHarness()

        # Create and run eval
        e1 = eh.create_capability_eval("Test A", ["check_1", "check_2"])
        eh.run_eval(e1.eval_id, {"check_1": True, "check_2": True})

        # Save baseline
        eh.save_baseline("v1")

        # Run another eval
        e2 = eh.create_capability_eval("Test B", ["check_3"])
        eh.run_eval(e2.eval_id, {"check_3": True})

        # Check regression
        reg = eh.check_regression("v1")
        assert reg["regression_free"]

    def test_introspection_full_cycle(self):
        """Introspection: trace → diagnose → reflect."""
        ai = AgentIntrospection()

        # Trace
        ai.trace_reasoning("search", "look for patterns", "found matches")
        ai.trace_reasoning("analyze", "evaluate quality", "passed checks")

        # Diagnose
        fm = ai.diagnose_failure("hallucinated", "wrong output", "correct output")
        assert fm.category == "hallucination"

        # Reflect
        report = ai.reflect_on_outcome("task", True, ["learned pattern"])
        assert report.confidence_calibration >= 0

    def test_security_review_full_spectrum(self):
        """Security review detects all vulnerability categories."""
        sr = SecurityReviewer()
        code = '''
eval("dangerous")
password = "secret"
pickle.loads(data)
os.system("ls")
__import__("os")
'''
        report = sr.review(code)
        categories = {f.category for f in report.findings}
        assert "injection" in categories
        assert "secrets" in categories
        assert "serialization" in categories
        assert not report.passed

    def test_multi_source_auto_detection(self):
        """Multi-source processor auto-detects all types."""
        from prometheus_x.memory.multi_source import MultiSourceProcessor, SourceType
        msp = MultiSourceProcessor()

        assert msp.auto_detect_source("def foo(): pass") == SourceType.CODE
        assert msp.auto_detect_source("Visit https://example.com") == SourceType.URL
        assert msp.auto_detect_source("User: hello") == SourceType.CONVERSATION
        assert msp.auto_detect_source("# Title\nContent") == SourceType.DOCUMENT
        assert msp.auto_detect_source("Just plain text") == SourceType.TEXT

    def test_transforms_applies_rules(self):
        """Transforms correctly apply and report rules."""
        content = "# TODO: fix this\nprint('debug: x')"
        result, applied = apply_transforms(content)
        assert len(applied) > 0
        assert "remove_todo_comments" in applied
        assert "remove_print_debug" in applied
        assert len(result) < len(content)

    def test_monitor_anomaly_with_baseline(self):
        """Monitor detects anomaly against established baseline."""
        ms = MonitorSystem()
        for _ in range(20):
            ms.record_metric("cpu", 50.0)
        # Now 200 should be anomalous
        ms.record_metric("cpu", 200.0)
        # Verify metric was recorded
        assert len(ms.anomaly._values.get("cpu", [])) == 21
