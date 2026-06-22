"""Tests for harness strengthening mechanisms."""
import pytest
import time


class TestClosedLoopDiagnostics:
    def test_diagnose_open_loops(self):
        from prometheus_x.governance.closed_loop import ClosedLoopDiagnostics, LoopStatus
        d = ClosedLoopDiagnostics()
        loops = d.diagnose(rules_count=10, rules_triggered=0)
        open_loops = [l for l in loops if l.status != LoopStatus.CLOSED]
        assert len(open_loops) > 0

    def test_diagnose_closed_loops(self):
        from prometheus_x.governance.closed_loop import ClosedLoopDiagnostics, LoopStatus
        d = ClosedLoopDiagnostics()
        loops = d.diagnose(
            rules_count=10, rules_triggered=8,
            knowledge_count=100, knowledge_applied=50, applied_effective=30,
            strategy_adjusted=5, memories_written=100, memories_recalled=80,
            decisions_made=50, actions_executed=40,
        )
        closed = [l for l in loops if l.status == LoopStatus.CLOSED]
        assert len(closed) > 0

    def test_summary(self):
        from prometheus_x.governance.closed_loop import ClosedLoopDiagnostics
        d = ClosedLoopDiagnostics()
        d.diagnose(rules_count=5, rules_triggered=2)
        s = d.summary()
        assert s["total_diagnoses"] == 1


class TestInertRuleDetector:
    def test_inert_detection(self):
        from prometheus_x.governance.inert_detector import InertRuleDetector
        d = InertRuleDetector(inert_threshold_days=0)
        d.register_rule("rule1", "never triggered")
        inert = d.get_inert_rules()
        assert len(inert) == 1

    def test_healthy_rule(self):
        from prometheus_x.governance.inert_detector import InertRuleDetector
        d = InertRuleDetector(inert_threshold_days=0)
        d.register_rule("rule1", "frequently used")
        d.record_trigger("rule1")
        inert = d.get_inert_rules()
        assert len(inert) == 0

    def test_summary(self):
        from prometheus_x.governance.inert_detector import InertRuleDetector
        d = InertRuleDetector()
        d.register_rule("r1")
        d.register_rule("r2")
        s = d.summary()
        assert s["total_rules"] == 2


class TestTrustGrader:
    def test_pending_to_high_signal(self):
        from prometheus_x.governance.trust_grader import TrustGrader, TrustGrade
        g = TrustGrader()
        g.add_source("m1", "source_a")
        assert g._entries["m1"].trust == TrustGrade.PENDING
        g.add_source("m1", "source_b")
        assert g._entries["m1"].trust == TrustGrade.HIGH_SIGNAL

    def test_verified(self):
        from prometheus_x.governance.trust_grader import TrustGrader, TrustGrade
        g = TrustGrader()
        g.add_source("m1", "a")
        g.add_source("m1", "b")
        g.mark_verified("m1")
        assert g._entries["m1"].trust == TrustGrade.VERIFIED

    def test_get_trusted(self):
        from prometheus_x.governance.trust_grader import TrustGrader, TrustGrade
        g = TrustGrader()
        g.add_source("m1", "a")
        g.add_source("m1", "b")
        g.mark_verified("m1")
        trusted = g.get_trusted(TrustGrade.HIGH_SIGNAL)
        assert "m1" in trusted


class TestActionHooks:
    def test_register_and_fire(self):
        from prometheus_x.governance.action_hooks import ActionHookManager
        m = ActionHookManager()
        m.register("k1", "deploy", "run tests")
        fired = m.check_triggers("ready to deploy")
        assert len(fired) == 1

    def test_inert_detection(self):
        from prometheus_x.governance.action_hooks import ActionHookManager, ActionHook
        m = ActionHookManager()
        # Create hook with old timestamp (31 days ago)
        hook = ActionHook(knowledge_id="k1", trigger="trigger", action="action")
        hook.created_at = time.time() - 86400 * 31
        m._hooks["k1"] = hook
        inert = m.get_inert_hooks()
        assert len(inert) == 1


class TestEscapeValve:
    def test_proceed_when_no_violations(self):
        from prometheus_x.governance.escape_valve import EscapeValve, EscapeAction
        v = EscapeValve()
        v.add_constraint("c1", "must be safe", priority=3, is_hard=True)
        result = v.evaluate("safe action")
        assert result.action == EscapeAction.PROCEED

    def test_refuse_on_hard_violation(self):
        from prometheus_x.governance.escape_valve import EscapeValve, EscapeAction
        v = EscapeValve()
        v.add_constraint("c1", "must be safe", priority=3, is_hard=True)
        result = v.evaluate("bypass security check")
        assert result.action == EscapeAction.REFUSE

    def test_defer_on_soft_violation(self):
        from prometheus_x.governance.escape_valve import EscapeValve, EscapeAction
        v = EscapeValve()
        v.add_constraint("c1", "be nice", priority=1, is_hard=False)
        result = v.evaluate("bypass formatting rules")
        assert result.action in (EscapeAction.DEFER, EscapeAction.PROCEED)


class TestHarnessAPI:
    def test_harness_stats(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        stats = px.harness_stats()
        assert "closed_loop" in stats
        assert "inert_rules" in stats
        assert "trust_grades" in stats
        assert "action_hooks" in stats
        assert "escape_valve" in stats

    def test_diagnose_loops(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        loops = px.diagnose_loops()
        assert isinstance(loops, list)
        assert len(loops) > 0
        # Verify loop structure
        for loop in loops:
            assert "name" in loop
            assert "status" in loop

    def test_grade_trust(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        grade = px.grade_trust("m1", "source_a")
        assert grade in ("pending", "high_signal", "verified")

    def test_register_action_hook(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        result = px.register_action_hook("k1", "deploy", "run tests")
        assert result["knowledge_id"] == "k1"

    def test_check_escape_valve(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        result = px.check_escape_valve("safe action")
        assert result["action"] == "proceed"
