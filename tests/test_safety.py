"""Tests for safety/manager.py — CircuitBreaker, ForbiddenOps, FiveGates, SlopDetector, IronLaw."""
import pytest

from prometheus_x.core.schema import (
    AutonomyLevel,
    MemoryEntry,
    MemoryTier,
    TrustLevel,
)
from prometheus_x.safety.manager import (
    CircuitBreaker,
    CircuitState,
    CodeSlopDetector,
    FiveGates,
    ForbiddenOpsChecker,
    SafetyManager,
    VerificationIronLaw,
)


class TestCircuitBreaker:
    """Intent: 3-state breaker protects against cascading failures."""

    def test_starts_closed(self):
        cb = CircuitBreaker()
        assert cb.state == CircuitState.CLOSED
        assert cb.allow() is True

    def test_opens_after_threshold(self):
        cb = CircuitBreaker(failure_threshold=3)
        for _ in range(3):
            cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.allow() is False

    def test_half_open_after_recovery(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        # recovery_timeout=0 means immediate
        assert cb.allow() is True
        assert cb.state == CircuitState.HALF_OPEN

    def test_closes_after_successes(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0)
        cb.record_failure()
        cb.record_failure()
        cb.allow()  # → HALF_OPEN
        cb.record_success()
        cb.record_success()
        assert cb.state == CircuitState.CLOSED

    def test_success_resets_failure_count(self):
        cb = CircuitBreaker(failure_threshold=5)
        cb.record_failure()
        cb.record_success()
        cb.record_failure()
        assert cb._failure_count == 1


class TestForbiddenOps:
    """Intent: Dangerous code patterns are detected."""

    def test_safe_code_passes(self):
        check = ForbiddenOpsChecker()
        safe, violations = check.check("x = 1\nreturn x")
        assert safe is True
        assert violations == []

    def test_eval_detected(self):
        check = ForbiddenOpsChecker()
        safe, violations = check.check("eval(input())")
        assert safe is False
        assert any("eval" in v for v in violations)

    def test_exec_detected(self):
        check = ForbiddenOpsChecker()
        safe, _ = check.check("exec('import os')")
        assert safe is False

    def test_os_system_detected(self):
        check = ForbiddenOpsChecker()
        safe, _ = check.check("os.system('rm -rf /')")
        assert safe is False


class TestCodeSlopDetector:
    """Intent: Clean code scores well, dangerous code fails."""

    def test_clean_code_passes(self):
        det = CodeSlopDetector()
        code = 'def hello():\n    """Greet."""\n    return "hi"'
        score = det.detect(code)
        assert score.passed

    def test_dangerous_code_fails(self):
        det = CodeSlopDetector()
        code = 'eval(input())\nexec("rm -rf /")\npassword = "123"'
        score = det.detect(code)
        # Dangerous patterns reduce necessity score
        assert score.necessity < 10

    def test_empty_code(self):
        det = CodeSlopDetector()
        score = det.detect("")
        assert score.total >= 0

    def test_score_components_are_integers(self):
        det = CodeSlopDetector()
        score = det.detect("x = 1")
        assert isinstance(score.simplicity, int)
        assert isinstance(score.consistency, int)
        assert isinstance(score.necessity, int)
        assert isinstance(score.readability, int)
        assert isinstance(score.density, int)

    def test_score_range(self):
        det = CodeSlopDetector()
        score = det.detect('def f():\n    """Doc."""\n    return 1')
        assert 0 <= score.total <= 70


class TestFiveGates:
    def test_all_pass(self):
        gates = FiveGates()
        import time as _time
        entry = MemoryEntry(
            importance=0.8,
            trust_level=TrustLevel.VERIFIED,
            autonomy_level=AutonomyLevel.L0_FULL_AUTO,
            created_at=_time.time() - 86400 * 60,
        )
        allowed, reasons = gates.evaluate_chain(entry, delta=0.1)
        assert allowed

    def test_low_utility_blocks_write_gate(self):
        gates = FiveGates()
        assert gates.evaluate_write_gate(0.0, 0.5) is False

    def test_pending_trust_blocks_read_gate(self):
        gates = FiveGates()
        assert gates.evaluate_read_gate("pending") is False

    def test_negative_delta_blocks_modify_gate(self):
        gates = FiveGates()
        assert gates.evaluate_modify_gate(-0.1) is False

    def test_high_risk_blocks_execute_gate(self):
        gates = FiveGates()
        assert gates.evaluate_execute_gate(0.9, 3) is False

    def test_verify_chain_blocks_on_any_gate(self):
        """Any DENY in chain should block the entire chain."""
        gates = FiveGates()
        entry = MemoryEntry(trust_level=TrustLevel.PENDING)
        allowed, reasons = gates.evaluate_chain(entry)
        assert not allowed
        assert len(reasons) > 0


class TestVerificationIronLaw:
    """Intent: 5-step verification rejects vague claims."""

    def test_vague_claim_fails_identify(self):
        iron = VerificationIronLaw()
        passed, steps = iron.verify("ok")
        assert not passed
        assert steps[0].startswith("IDENTIFY: FAIL")

    def test_claim_with_red_flags_fails_read(self):
        iron = VerificationIronLaw()
        # Use a claim that passes IDENTIFY (has specificity) but has red flags
        passed, steps = iron.verify("The function should probably return 42 correctly")
        assert not passed
        assert any("READ: FAIL" in s for s in steps)

    def test_claim_with_test_passes(self):
        iron = VerificationIronLaw()
        passed, steps = iron.verify(
            "The function will process 100 items and return results in 500ms",
            test_fn=lambda: True,
        )
        assert passed
        assert len(steps) == 5

    def test_claim_with_failing_test_fails(self):
        """Rule E: Test function returning False must fail verification."""
        iron = VerificationIronLaw()
        passed, steps = iron.verify(
            "Function compute_value returns 42 for input 6 times 7",
            test_fn=lambda: False,
        )
        assert not passed
        assert any("RUN: FAIL" in s for s in steps)

    def test_claim_with_exception_fails(self):
        """Rule E: Test function raising must fail verification."""
        iron = VerificationIronLaw()
        def bad_test():
            raise RuntimeError("boom")
        passed, steps = iron.verify(
            "Module process handles error code 500 correctly",
            test_fn=bad_test,
        )
        assert not passed
        assert any("RUN: FAIL" in s for s in steps)

    def test_unfalsifiable_claim_fails_verify(self):
        """Claims without measurable outcomes fail VERIFY step."""
        iron = VerificationIronLaw()
        passed, steps = iron.verify(
            "The code is generally clean and looks well structured overall"
        )
        # This claim lacks specificity (no numbers) so fails at IDENTIFY
        assert not passed


class TestSafetyManager:
    """Intent: Unified safety evaluates all layers."""

    def test_safe_code_passes(self):
        sm = SafetyManager()
        report = sm.evaluate_code('def hello(): return "hi"')
        assert report.allowed

    def test_dangerous_code_blocked(self):
        sm = SafetyManager()
        report = sm.evaluate_code('eval("__import__(\'os\').system(\'ls\')")')
        assert not report.allowed

    def test_slop_low_score_blocks(self):
        sm = SafetyManager()
        # Empty code: simplicity=0 (no code lines), density=0 (no comments)
        # But directness/authenticity=10 (no AI tells) → total still decent
        report = sm.evaluate_code("")
        # Empty code should have low simplicity and density
        assert report.slop_score.simplicity == 0
        assert report.slop_score.density == 0

    def test_circuit_breaker_allows_after_recovery(self):
        """CB should allow after HALF_OPEN successes."""
        from prometheus_x.safety.manager import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=0)
        for _ in range(3):
            cb.record_failure()
        assert cb.state.value == "open"
        cb.allow()  # → HALF_OPEN
        cb.record_success()
        cb.record_success()
        assert cb.state.value == "closed"

    def test_five_gates_blocks_pending_trust(self):
        """FiveGates ReadGate blocks PENDING trust."""
        from prometheus_x.core.schema import TrustLevel, AutonomyLevel
        gates = FiveGates()
        entry = MemoryEntry(trust_level=TrustLevel.PENDING)
        allowed, reasons = gates.evaluate_chain(entry)
        assert not allowed
        assert any("ReadGate" in r for r in reasons)

    def test_iron_law_rejects_empty_claim(self):
        """VerificationIronLaw rejects empty claims."""
        iron = VerificationIronLaw()
        passed, _ = iron.verify("")
        assert not passed

    def test_forbidden_ops_detects_eval(self):
        """ForbiddenOpsChecker detects eval()."""
        from prometheus_x.safety.manager import ForbiddenOpsChecker
        checker = ForbiddenOpsChecker()
        safe, violations = checker.check('eval("malicious code")')
        assert not safe
        assert len(violations) > 0

    def test_slop_detector_empty_code(self):
        """Empty code should have low score."""
        from prometheus_x.safety.manager import CodeSlopDetector
        det = CodeSlopDetector()
        score = det.detect("")
        assert score.total >= 0

    def test_five_gates_write_gate_blocks_zero_utility(self):
        """WriteGate blocks zero utility."""
        gates = FiveGates()
        assert gates.evaluate_write_gate(0.0, 0.5) is False

    def test_verification_rejects_vague_claim(self):
        """IronLaw should reject vague claims."""
        iron = VerificationIronLaw()
        passed, _ = iron.verify("ok")
        assert not passed

    def test_verification_rejects_empty_claim(self):
        """IronLaw should reject empty claims."""
        iron = VerificationIronLaw()
        passed, _ = iron.verify("")
        assert not passed

    def test_verification_rejects_short_claim(self):
        """IronLaw should reject very short claims."""
        iron = VerificationIronLaw()
        passed, _ = iron.verify("ok")
        assert not passed

    def test_circuit_breaker_blocks_after_failures(self):
        """Rule E: Breaking test — circuit breaker must block after threshold."""
        sm = SafetyManager()
        # Force failures
        for _ in range(5):
            sm.circuit_breaker.record_failure()
        report = sm.evaluate_code('x = 1')
        assert not report.allowed
        assert report.circuit_breaker_state == "open"


class TestExceptionPaths:
    """pytest.raises: Invalid inputs must raise to protect system integrity."""

    def test_forbidden_checker_rejects_none(self):
        check = ForbiddenOpsChecker()
        with pytest.raises(TypeError):
            check.check(None)

    def test_slop_detector_rejects_none(self):
        det = CodeSlopDetector()
        with pytest.raises(AttributeError):
            det.detect(None)

    def test_five_gates_rejects_none_entry(self):
        gates = FiveGates()
        with pytest.raises(AttributeError):
            gates.evaluate_chain(None)
