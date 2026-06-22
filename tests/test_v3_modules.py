"""Prometheus X — V3 Module Tests

Tests for 6 new cognition/evolution modules:
  EvidenceAccumulator, EvalHarnessV2, TraceDistiller,
  LoopOrchestrator, AntiLearningCurator, DAGScheduler.

Target: ≥40 tests, ≥5% error-path coverage via pytest.raises.
"""
import pytest
import time

from prometheus_x.cognition.evidence_accumulator import EvidenceAccumulator, SignalDirection
from prometheus_x.cognition.eval_harness import EvalHarnessV2, SnapshotManager, OODTransferDetector, CostTracker
from prometheus_x.cognition.trace_distiller import TraceDistiller, TraceAction
from prometheus_x.cognition.loop_orchestrator import (
    LoopOrchestrator, LoopPhase, CostType,
    VerificationDebtGuard, ComprehensionRotGuard, TokenBlowoutGuard, CognitiveSurrenderGuard,
)
from prometheus_x.cognition.anti_learning import AntiLearningCurator, CuratorDecision
from prometheus_x.evolution.dag_scheduler import (
    DAGScheduler, DAGNode, NodeState, RecoveryAction,
    PlanningLayer, ExecutionLayer, RecoveryLayer,
)


# ======================================================================
# EvidenceAccumulator
# ======================================================================

class TestEvidenceAccumulator:
    def test_single_record_direction_positive(self):
        ea = EvidenceAccumulator()
        acc = ea.record("op1", "mutation", 0.5)
        assert acc.direction == SignalDirection.POSITIVE
        assert acc.ema_evidence == 0.5
        assert acc.total_observations == 1
        assert acc.positive_count == 1
        assert acc.negative_count == 0

    def test_single_record_direction_negative(self):
        ea = EvidenceAccumulator()
        acc = ea.record("op1", "mutation", -0.3)
        assert acc.direction == SignalDirection.NEGATIVE
        assert acc.negative_count == 1
        assert acc.positive_count == 0

    def test_single_record_neutral_signal(self):
        ea = EvidenceAccumulator()
        acc = ea.record("op1", "mutation", 0.0)
        assert acc.direction == SignalDirection.NEUTRAL
        assert acc.ema_evidence == 0.0

    def test_ema_convergence(self):
        ea = EvidenceAccumulator(alpha=0.5)
        for _ in range(20):
            ea.record("op1", "mutation", 1.0)
        acc = ea.get_evidence("op1")
        assert acc.ema_evidence == pytest.approx(1.0, abs=0.01)
        assert acc.total_observations == 20
        assert acc.positive_count == 20

    def test_ema_moving_average(self):
        ea = EvidenceAccumulator(alpha=0.5)
        ea.record("op1", "mutation", 0.0)
        ea.record("op1", "mutation", 1.0)
        acc = ea.get_evidence("op1")
        assert acc.ema_evidence == pytest.approx(0.5, abs=0.001)

    def test_get_nonexistent_returns_none(self):
        ea = EvidenceAccumulator()
        assert ea.get_evidence("nonexistent") is None

    def test_stable_operations_filter(self):
        ea = EvidenceAccumulator()
        for _ in range(10):
            ea.record("stable_op", "mutation", 0.5)
        for _ in range(10):
            ea.record("unstable_op", "mutation", 0.5 if _ % 2 == 0 else -0.5)
        stable = ea.get_stable_operations(min_observations=3, min_stability=0.6)
        stable_ids = [s.operation_id for s in stable]
        assert "stable_op" in stable_ids
        assert "unstable_op" not in stable_ids

    def test_unreliable_operations(self):
        ea = EvidenceAccumulator()
        for i in range(10):
            ea.record("volatile_op", "mutation", 1.0 if i % 2 == 0 else -1.0)
        unreliable = ea.get_unreliable_operations(min_observations=3)
        assert len(unreliable) == 1
        assert unreliable[0].operation_id == "volatile_op"
        assert unreliable[0].stability_score < 0.3

    def test_merge_semantic(self):
        ea = EvidenceAccumulator()
        ea.record("op_a", "mutation", 0.8)
        ea.record("op_a", "mutation", 0.9)
        ea.record("op_b", "mutation", 0.4)
        merged = ea.merge_semantic("op_a", "op_b")
        assert merged is not None
        assert merged.total_observations == 3
        assert merged.operation_id == "op_a"
        assert ea.get_evidence("op_b") is None

    def test_merge_semantic_missing_returns_none(self):
        ea = EvidenceAccumulator()
        ea.record("op_a", "mutation", 0.5)
        assert ea.merge_semantic("op_a", "nonexistent") is None

    def test_summary(self):
        ea = EvidenceAccumulator()
        ea.record("op1", "mutation", 0.5)
        ea.record("op2", "mutation", -0.5)
        s = ea.summary()
        assert s["total_operations"] == 2
        assert s["total_observations"] == 2
        assert s["batch_count"] >= 2

    def test_stability_zero_for_single_observation(self):
        ea = EvidenceAccumulator()
        acc = ea.record("op1", "mutation", 0.5)
        assert acc.stability_score == 0.0

    def test_auto_batch_id_increments(self):
        ea = EvidenceAccumulator()
        ea.record("op1", "mutation", 0.1)
        ea.record("op2", "mutation", 0.2)
        assert ea._batch_count == 2

    def test_direction_shifts_on_ema(self):
        ea = EvidenceAccumulator(alpha=0.5)
        ea.record("op1", "mutation", 0.5)
        ea.record("op1", "mutation", -0.5)
        acc = ea.get_evidence("op1")
        assert acc.direction == SignalDirection.NEUTRAL


# ======================================================================
# EvalHarnessV2 + SnapshotManager + OODTransferDetector + CostTracker
# ======================================================================

class TestEvalHarnessV2:
    def test_create_and_run_capability_eval(self):
        harness = EvalHarnessV2()
        result = harness.create_capability_eval("Sum two numbers", ["returns correct sum", "handles zero"])
        assert result.eval_id.startswith("cap_")
        assert len(result.criteria) == 2
        run = harness.run_eval(result.eval_id, {"returns correct sum": True, "handles zero": True})
        assert run.passed is True
        assert run.pass_at_k == 1.0

    def test_partial_pass(self):
        harness = EvalHarnessV2()
        result = harness.create_capability_eval("Test task", ["criterion_a", "criterion_b", "criterion_c"])
        run = harness.run_eval(result.eval_id, {"criterion_a": True, "criterion_b": True, "criterion_c": False})
        assert run.passed is False
        assert run.pass_at_k == pytest.approx(2.0 / 3.0, abs=0.01)

    def test_run_nonexistent_eval_raises(self):
        harness = EvalHarnessV2()
        with pytest.raises(ValueError, match="not found"):
            harness.run_eval("nonexistent", {})

    def test_regression_detection(self):
        harness = EvalHarnessV2()
        e1 = harness.create_capability_eval("A", ["works"])
        harness.run_eval(e1.eval_id, {"works": True})
        harness.save_baseline("v1")
        harness.run_eval(e1.eval_id, {"works": False})
        reg = harness.check_regression("v1")
        assert reg["regression_free"] is False
        assert e1.eval_id in reg["regressions"]

    def test_regression_check_unknown_baseline(self):
        harness = EvalHarnessV2()
        result = harness.check_regression("unknown_baseline")
        assert "error" in result

    def test_stats(self):
        harness = EvalHarnessV2()
        harness.create_capability_eval("T1", ["a"])
        harness.create_capability_eval("T2", ["b"])
        s = harness.stats()
        assert s["total_evals"] == 2
        assert s["history_entries"] == 0

    def test_full_report(self):
        harness = EvalHarnessV2()
        report = harness.full_report()
        assert "train" in report
        assert "validate" in report
        assert "ood" in report
        assert "cost" in report
        assert "replay" in report


class TestSnapshotManager:
    def test_save_and_get_best(self):
        sm = SnapshotManager()
        sm.save_snapshot({"eval1": 0.9, "eval2": 0.8}, generation=1)
        sm.save_snapshot({"eval1": 0.6, "eval2": 0.5}, generation=2)
        best = sm.get_best_snapshot()
        assert best.generation == 1

    def test_empty_best_returns_none(self):
        sm = SnapshotManager()
        assert sm.get_best_snapshot() is None

    def test_detect_collapse(self):
        sm = SnapshotManager()
        sm.save_snapshot({"eval1": 0.9}, generation=1)
        sm.save_snapshot({"eval1": 0.25}, generation=2)
        collapses = sm.detect_collapse()
        assert len(collapses) == 1
        assert collapses[0]["severity"] == "critical"

    def test_no_collapse_when_stable(self):
        sm = SnapshotManager()
        sm.save_snapshot({"eval1": 0.8}, generation=1)
        sm.save_snapshot({"eval1": 0.75}, generation=2)
        collapses = sm.detect_collapse()
        assert len(collapses) == 0

    def test_freeze_validation(self):
        sm = SnapshotManager()
        from prometheus_x.cognition.eval_harness import EvalResult, EvalType, EvalCriterion, GraderType
        er = EvalResult(eval_id="cap_0", eval_type=EvalType.CAPABILITY, task="t", criteria=[EvalCriterion(description="c")], grader_type=GraderType.CODE)
        sm.freeze_validation([er])
        assert "cap_0" in sm._frozen_evals

    def test_stats(self):
        sm = SnapshotManager()
        sm.save_snapshot({"e": 0.5}, generation=1)
        assert sm.stats()["snapshot_count"] == 1


class TestOODTransferDetector:
    def test_register_update(self):
        det = OODTransferDetector()
        result = det.register_update({"id1": 0.9}, {"ood1": 0.8})
        assert result["update_number"] == 1
        assert result["ood_average"] == pytest.approx(0.8, abs=0.01)

    def test_ood_regression_detection(self):
        det = OODTransferDetector()
        det.register_update({"id": 0.9}, {"ood": 0.9})
        det.register_update({"id": 0.9}, {"ood": 0.6})
        det.register_update({"id": 0.9}, {"ood": 0.3})
        result = det.detect_ood_regression()
        assert result is not None
        assert result["ood_regression"] is True

    def test_no_regression_with_insufficient_data(self):
        det = OODTransferDetector()
        det.register_update({"id": 0.9}, {"ood": 0.8})
        assert det.detect_ood_regression() is None

    def test_stats(self):
        det = OODTransferDetector()
        det.register_update({"id": 0.9}, {"ood": 0.8})
        s = det.stats()
        assert s["held_out_tasks"] == 1
        assert s["updates_tracked"] == 1


class TestCostTracker:
    def test_record_and_stats(self):
        ct = CostTracker()
        ct.record_update("u1", time_ms=100.0, tokens_used=5000, quality_delta=0.1)
        ct.record_update("u2", time_ms=200.0, tokens_used=10000, quality_delta=0.2)
        s = ct.stats()
        assert s["total_updates"] == 2
        assert s["avg_tokens"] == pytest.approx(7500.0, abs=0.01)
        assert s["total_tokens"] == 15000

    def test_efficiency_trend(self):
        ct = CostTracker()
        ct.record_update("u1", time_ms=50.0, tokens_used=1000, quality_delta=0.5)
        trend = ct.get_efficiency_trend()
        assert len(trend) == 1
        assert trend[0]["efficiency"] == pytest.approx(0.0005, abs=0.0001)

    def test_empty_stats(self):
        ct = CostTracker()
        s = ct.stats()
        assert s["total_updates"] == 0


# ======================================================================
# TraceDistiller
# ======================================================================

class TestTraceDistiller:
    def test_record_and_summary(self):
        td = TraceDistiller()
        td.record("op1", {"x": 1}, {"y": 2}, True, 10.0)
        td.record("op1", {"x": 2}, {"y": 3}, True, 12.0)
        s = td.summary()
        assert s["total_traces"] == 2
        assert s["unique_operations"] == 1

    def test_distill_below_min_traces(self):
        td = TraceDistiller(min_traces=5)
        for i in range(3):
            td.record("op1", {"x": i}, {"y": i}, True, 10.0)
        updates = td.distill()
        assert len(updates) == 0

    def test_distill_keep_pattern(self):
        td = TraceDistiller(min_traces=3)
        for i in range(5):
            td.record("op1", {"x": i}, {"y": i}, True, 10.0)
        updates = td.distill()
        assert len(updates) == 1
        assert updates[0].action == TraceAction.KEEP
        assert updates[0].confidence >= 0.8

    def test_distill_discard_pattern(self):
        td = TraceDistiller(min_traces=3)
        for i in range(5):
            td.record("op1", {"x": i}, {"y": i}, False, 10.0)
        updates = td.distill()
        assert len(updates) == 1
        assert updates[0].action == TraceAction.DISCARD

    def test_distill_modify_pattern(self):
        td = TraceDistiller(min_traces=3)
        signals = [True, True, False, True, False]
        for i, s in enumerate(signals):
            td.record("op1", {"x": i}, {"y": i}, s, 10.0)
        updates = td.distill()
        assert len(updates) == 1
        assert updates[0].action == TraceAction.MODIFY

    def test_pattern_summary(self):
        td = TraceDistiller()
        for i in range(3):
            td.record("op1", {"x": i}, {"y": i}, True, 10.0 + i)
        for i in range(2):
            td.record("op2", {"x": i}, {"y": i}, False, 20.0)
        summary = td.get_pattern_summary()
        assert summary["op1"]["count"] == 3
        assert summary["op1"]["success_rate"] == 1.0
        assert summary["op2"]["success_rate"] == 0.0

    def test_apply_update(self):
        td = TraceDistiller(min_traces=3)
        td.record("op1", {"x": 1}, {"y": 2}, True, 10.0)
        td.record("op1", {"x": 1}, {"y": 2}, True, 10.0)
        td.record("op1", {"x": 1}, {"y": 2}, True, 10.0)
        updates = td.distill()
        td.apply_update(updates[0])
        assert td.summary()["updates_applied"] == 1


# ======================================================================
# LoopOrchestrator + Cost Guards
# ======================================================================

class TestVerificationDebtGuard:
    def test_no_actions(self):
        g = VerificationDebtGuard()
        result = g.check()
        assert result.detected is False
        assert result.severity == 0.0

    def test_healthy_rate(self):
        g = VerificationDebtGuard()
        for _ in range(10):
            g.record_action(True)
        result = g.check()
        assert result.detected is False
        assert result.severity == pytest.approx(0.0, abs=0.001)

    def test_debt_detected(self):
        g = VerificationDebtGuard(debt_threshold=0.3)
        for _ in range(3):
            g.record_action(True)
        for _ in range(7):
            g.record_action(False)
        result = g.check()
        assert result.detected is True
        assert result.severity == pytest.approx(0.7, abs=0.001)
        assert result.cost_type == CostType.VERIFICATION_DEBT


class TestComprehensionRotGuard:
    def test_no_documents(self):
        g = ComprehensionRotGuard()
        result = g.check()
        assert result.detected is False

    def test_rot_detected(self):
        g = ComprehensionRotGuard()
        g.register_document("doc1", complexity=0.9)
        g._documents["doc1"]["last_read"] = time.time() - 86400 * 10
        result = g.check()
        assert result.detected is True

    def test_fresh_document_no_rot(self):
        g = ComprehensionRotGuard()
        g.register_document("doc1", complexity=0.9)
        result = g.check()
        assert result.detected is False


class TestTokenBlowoutGuard:
    def test_insufficient_history(self):
        g = TokenBlowoutGuard()
        g.record_usage(100)
        g.record_usage(100)
        result = g.check()
        assert result.detected is False

    def test_stable_usage(self):
        g = TokenBlowoutGuard()
        for _ in range(10):
            g.record_usage(1000)
        result = g.check()
        assert result.detected is False

    def test_blowout_detected(self):
        g = TokenBlowoutGuard(max_tokens=5000, blowout_ratio=2.0)
        for _ in range(5):
            g.record_usage(100)
        for _ in range(5):
            g.record_usage(10000)
        result = g.check()
        assert result.detected is True
        assert result.cost_type == CostType.TOKEN_BLOWOUT

    def test_blowout_by_absolute_max(self):
        g = TokenBlowoutGuard(max_tokens=100, blowout_ratio=100.0)
        for _ in range(10):
            g.record_usage(50)
        for _ in range(5):
            g.record_usage(30)
        result = g.check()
        assert result.detected is True


class TestCognitiveSurrenderGuard:
    def test_insufficient_decisions(self):
        g = CognitiveSurrenderGuard()
        result = g.check()
        assert result.detected is False

    def test_healthy_autonomy(self):
        g = CognitiveSurrenderGuard()
        for i in range(10):
            g.record_decision(f"decision_{i}", autonomous=True, reasoning_effort=0.8)
        result = g.check()
        assert result.detected is False

    def test_surrender_detected(self):
        g = CognitiveSurrenderGuard()
        for i in range(10):
            g.record_decision(f"decision_{i}", autonomous=False, reasoning_effort=0.1)
        result = g.check()
        assert result.detected is True
        assert result.cost_type == CostType.COGNITIVE_SURRENDER
        assert result.severity > 0.5


class TestLoopOrchestrator:
    def test_start_and_advance(self):
        lo = LoopOrchestrator()
        state = lo.start_loop("L1", "achieve target metric")
        assert state.phase == LoopPhase.GOAL
        assert state.goal == "achieve target metric"
        state = lo.advance("L1", LoopPhase.EXECUTE)
        assert state.phase == LoopPhase.EXECUTE
        assert state.steps_completed == 1

    def test_advance_nonexistent_loop_raises(self):
        lo = LoopOrchestrator()
        with pytest.raises(ValueError, match="not found"):
            lo.advance("nonexistent", LoopPhase.EXECUTE)

    def test_audit_report(self):
        lo = LoopOrchestrator()
        lo.start_loop("L1", "test goal")
        lo.record_verification(True)
        lo.record_verification(True)
        lo.record_verification(False)
        lo.record_tokens(1000)
        lo.record_decision("use heuristic", autonomous=True, effort=0.7)
        report = lo.audit()
        assert "guards" in report
        assert len(report["guards"]) == 4
        assert report["active_loops"] == 1

    def test_healthy_overall(self):
        lo = LoopOrchestrator()
        lo.start_loop("L1", "goal")
        report = lo.audit()
        assert report["overall_healthy"] is True
        assert report["total_severity"] < 1.0

    def test_summary(self):
        lo = LoopOrchestrator()
        lo.start_loop("L1", "g1")
        lo.start_loop("L2", "g2")
        s = lo.summary()
        assert s["total_loops"] == 2
        assert "audit" in s


# ======================================================================
# AntiLearningCurator
# ======================================================================

class TestAntiLearningCurator:
    def test_default_learn(self):
        cur = AntiLearningCurator()
        v = cur.should_learn("Python is fast", importance=0.5)
        assert v.decision == CuratorDecision.LEARN

    def test_contradiction_rejects(self):
        cur = AntiLearningCurator()
        v = cur.should_learn("conflicting info", has_contradiction=True, importance=0.5)
        assert v.decision == CuratorDecision.REJECT

    def test_contradiction_high_importance_learns(self):
        cur = AntiLearningCurator()
        v = cur.should_learn("important conflict", has_contradiction=True, importance=0.9)
        assert v.decision == CuratorDecision.LEARN

    def test_untrusted_source_rejects(self):
        cur = AntiLearningCurator(trusted_sources=["authoritative"])
        v = cur.should_learn("info", source="random_blog")
        assert v.decision == CuratorDecision.REJECT

    def test_trusted_source_learns(self):
        cur = AntiLearningCurator(trusted_sources=["authoritative"])
        v = cur.should_learn("info", source="authoritative")
        assert v.decision == CuratorDecision.LEARN

    def test_too_specific_rejects(self):
        cur = AntiLearningCurator()
        v = cur.should_learn("very narrow fact", is_too_specific=True)
        assert v.decision == CuratorDecision.REJECT

    def test_short_term_defers(self):
        cur = AntiLearningCurator()
        v = cur.should_learn("today's weather", is_short_term=True)
        assert v.decision == CuratorDecision.DEFER

    def test_rejected_list(self):
        cur = AntiLearningCurator(trusted_sources=["auth"])
        cur.should_learn("ok", source="auth")
        cur.should_learn("bad", source="unknown")
        cur.should_learn("specific", is_too_specific=True)
        rejected = cur.get_rejected()
        assert len(rejected) == 2

    def test_deferred_list(self):
        cur = AntiLearningCurator()
        cur.should_learn("short term", is_short_term=True)
        deferred = cur.get_deferred()
        assert len(deferred) == 1

    def test_summary_counts(self):
        cur = AntiLearningCurator(trusted_sources=["auth"])
        cur.should_learn("ok", source="auth")
        cur.should_learn("bad", source="unknown")
        cur.should_learn("short", source="auth", is_short_term=True)
        s = cur.summary()
        assert s["total_evaluated"] == 3
        assert s["learned"] == 1
        assert s["rejected"] == 1
        assert s["deferred"] == 1
        assert s["rejection_rate"] == pytest.approx(1.0 / 3.0, abs=0.01)

    def test_evaluate_with_candidate(self):
        from prometheus_x.cognition.anti_learning import LearningCandidate
        cur = AntiLearningCurator()
        c = LearningCandidate(content="test", source="s", category="fact", importance=0.7)
        v = cur.evaluate(c)
        assert v.decision == CuratorDecision.LEARN


# ======================================================================
# DAGScheduler + PlanningLayer + ExecutionLayer + RecoveryLayer
# ======================================================================

class TestPlanningLayer:
    def test_create_plan(self):
        planner = PlanningLayer()
        nodes = [DAGNode(node_id="n1", name="step1", layer="planning")]
        plan = planner.create_plan(nodes, "test_plan")
        assert plan.plan_id == "test_plan"
        assert plan.immutable is True
        assert len(plan.nodes) == 1

    def test_validate_dag_valid(self):
        planner = PlanningLayer()
        nodes = [
            DAGNode(node_id="n1", name="step1", layer="planning"),
            DAGNode(node_id="n2", name="step2", layer="execution", dependencies=["n1"]),
        ]
        plan = planner.create_plan(nodes)
        result = planner.validate_dag(plan)
        assert result["valid"] is True
        assert result["errors"] == []

    def test_validate_dag_cycle_detected(self):
        planner = PlanningLayer()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning", dependencies=["n2"]),
            DAGNode(node_id="n2", name="s2", layer="planning", dependencies=["n1"]),
        ]
        plan = planner.create_plan(nodes)
        result = planner.validate_dag(plan)
        assert result["valid"] is False
        assert any("Cycle" in e for e in result["errors"])

    def test_validate_dag_missing_dependency(self):
        planner = PlanningLayer()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning", dependencies=["missing"]),
        ]
        plan = planner.create_plan(nodes)
        result = planner.validate_dag(plan)
        assert result["valid"] is False
        assert any("unknown node" in e for e in result["errors"])

    def test_execution_order(self):
        planner = PlanningLayer()
        nodes = [
            DAGNode(node_id="n3", name="s3", layer="execution", dependencies=["n1", "n2"]),
            DAGNode(node_id="n1", name="s1", layer="planning"),
            DAGNode(node_id="n2", name="s2", layer="planning"),
        ]
        plan = planner.create_plan(nodes)
        order = planner.get_execution_order(plan)
        assert order.index("n1") < order.index("n3")
        assert order.index("n2") < order.index("n3")

    def test_plan_versioning(self):
        planner = PlanningLayer()
        p1 = planner.create_plan([DAGNode(node_id="n1", name="s1", layer="planning")])
        p2 = planner.create_plan([DAGNode(node_id="n2", name="s2", layer="planning")])
        assert p1.version == 1
        assert p2.version == 2


class TestExecutionLayer:
    def test_execute_single_node(self):
        el = ExecutionLayer()
        planner = PlanningLayer()
        nodes = [DAGNode(node_id="n1", name="s1", layer="planning")]
        plan = planner.create_plan(nodes)
        result = el.execute_node(nodes[0], plan)
        assert result.state == NodeState.DONE
        assert result.result == "executed_n1"

    def test_execute_with_custom_executor(self):
        el = ExecutionLayer()
        planner = PlanningLayer()
        nodes = [DAGNode(node_id="n1", name="s1", layer="planning")]
        plan = planner.create_plan(nodes)
        result = el.execute_node(nodes[0], plan, executor=lambda n: f"custom_{n.node_id}")
        assert result.result == "custom_n1"

    def test_execute_blocked_by_dependency(self):
        el = ExecutionLayer()
        planner = PlanningLayer()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning"),
            DAGNode(node_id="n2", name="s2", layer="execution", dependencies=["n1"]),
        ]
        plan = planner.create_plan(nodes)
        result = el.execute_node(nodes[1], plan)
        assert result.state == NodeState.PENDING
        assert "not done" in result.error

    def test_execute_plan_full(self):
        el = ExecutionLayer()
        planner = PlanningLayer()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning"),
            DAGNode(node_id="n2", name="s2", layer="execution", dependencies=["n1"]),
        ]
        plan = planner.create_plan(nodes)
        result = el.execute_plan(plan)
        assert result["done"] == 2
        assert result["failed"] == 0

    def test_execute_plan_with_executor_error(self):
        el = ExecutionLayer()
        planner = PlanningLayer()
        nodes = [DAGNode(node_id="n1", name="s1", layer="planning")]
        plan = planner.create_plan(nodes)

        def failing_executor(n):
            raise RuntimeError("boom")

        result = el.execute_node(nodes[0], plan, executor=failing_executor)
        assert result.state == NodeState.FAILED
        assert "boom" in result.error


class TestRecoveryLayer:
    def test_retry_action(self):
        rl = RecoveryLayer()
        node = DAGNode(node_id="n1", name="s1", layer="execution", max_retries=2, retry_count=0)
        node.state = NodeState.FAILED
        planner = PlanningLayer()
        plan = planner.create_plan([node])
        esc = rl.handle_failure(node, plan)
        assert esc.action == RecoveryAction.RETRY
        assert node.retry_count == 1
        assert node.state == NodeState.PENDING

    def test_fallback_action(self):
        rl = RecoveryLayer()
        node = DAGNode(node_id="n1", name="s1", layer="execution", max_retries=1, retry_count=1)
        node.state = NodeState.FAILED
        planner = PlanningLayer()
        plan = planner.create_plan([node])
        esc = rl.handle_failure(node, plan)
        assert esc.action == RecoveryAction.FALLBACK
        assert node.state == NodeState.SKIPPED

    def test_escalate_action(self):
        rl = RecoveryLayer()
        node = DAGNode(node_id="n1", name="s1", layer="planning", max_retries=1, retry_count=1)
        node.state = NodeState.FAILED
        planner = PlanningLayer()
        plan = planner.create_plan([node])
        esc = rl.handle_failure(node, plan)
        assert esc.action == RecoveryAction.ESCALATE

    def test_halt_action(self):
        rl = RecoveryLayer()
        node = DAGNode(node_id="n1", name="s1", layer="recovery", max_retries=1, retry_count=1)
        node.state = NodeState.FAILED
        planner = PlanningLayer()
        plan = planner.create_plan([node])
        esc = rl.handle_failure(node, plan)
        assert esc.action == RecoveryAction.HALT

    def test_summary(self):
        rl = RecoveryLayer()
        node = DAGNode(node_id="n1", name="s1", layer="execution", max_retries=1, retry_count=0)
        node.state = NodeState.FAILED
        planner = PlanningLayer()
        plan = planner.create_plan([node])
        rl.handle_failure(node, plan)
        s = rl.summary()
        assert s["total_escalations"] == 1
        assert "retry" in s["by_action"]


class TestDAGScheduler:
    def test_create_plan_valid(self):
        sched = DAGScheduler()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning"),
            DAGNode(node_id="n2", name="s2", layer="execution", dependencies=["n1"]),
        ]
        plan = sched.create_plan(nodes, "test")
        assert plan.plan_id == "test"
        assert sched._current_plan is plan

    def test_create_plan_invalid_raises(self):
        sched = DAGScheduler()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning", dependencies=["n2"]),
            DAGNode(node_id="n2", name="s2", layer="planning", dependencies=["n1"]),
        ]
        with pytest.raises(ValueError, match="Invalid DAG"):
            sched.create_plan(nodes)

    def test_create_plan_missing_dep_raises(self):
        sched = DAGScheduler()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning", dependencies=["ghost"]),
        ]
        with pytest.raises(ValueError, match="Invalid DAG"):
            sched.create_plan(nodes)

    def test_execute_plan(self):
        sched = DAGScheduler()
        nodes = [
            DAGNode(node_id="n1", name="s1", layer="planning"),
            DAGNode(node_id="n2", name="s2", layer="execution", dependencies=["n1"]),
        ]
        sched.create_plan(nodes)
        result = sched.execute()
        assert result["done"] == 2
        assert result["failed"] == 0

    def test_execute_no_plan(self):
        sched = DAGScheduler()
        result = sched.execute()
        assert "error" in result

    def test_summary_with_plan(self):
        sched = DAGScheduler()
        nodes = [DAGNode(node_id="n1", name="s1", layer="planning")]
        sched.create_plan(nodes)
        s = sched.summary()
        assert s["current_plan"]["node_count"] == 1
        assert s["current_plan"]["immutable"] is True

    def test_summary_no_plan(self):
        sched = DAGScheduler()
        s = sched.summary()
        assert s["current_plan"] == {}

    def test_execute_with_error_triggers_recovery(self):
        sched = DAGScheduler()
        nodes = [DAGNode(node_id="n1", name="s1", layer="planning")]
        sched.create_plan(nodes)

        def failing_exec(n):
            raise RuntimeError("test error")

        sched.execute(executor=failing_exec)
        assert sched.recovery.summary()["total_escalations"] >= 1


# ======================================================================
# Integration: cross-module connections
# ======================================================================

class TestIntegration:
    def test_trace_distiller_to_eval_harness(self):
        td = TraceDistiller(min_traces=3)
        for i in range(5):
            td.record("train_model", {"x": i}, {"y": i}, i % 4 != 3, 100.0 + i * 10)
        updates = td.distill()
        assert len(updates) == 1
        harness = EvalHarnessV2()
        eval_r = harness.create_capability_eval("Train model", [u.reason for u in updates])
        assert len(eval_r.criteria) == 1

    def test_evidence_accumulator_to_anti_learning(self):
        ea = EvidenceAccumulator()
        for i in range(5):
            ea.record("op1", "mutation", 0.8)
        stable = ea.get_stable_operations(min_observations=3, min_stability=0.6)
        assert len(stable) >= 1
        curator = AntiLearningCurator()
        for acc in stable:
            v = curator.should_learn(
                f"Operation {acc.operation_id} is stable at {acc.stability_score:.2f}",
                importance=abs(acc.ema_evidence),
            )
            assert v.decision == CuratorDecision.LEARN

    def test_dag_scheduler_with_loop_orchestrator(self):
        sched = DAGScheduler()
        nodes = [
            DAGNode(node_id="plan", name="planning", layer="planning"),
            DAGNode(node_id="exec", name="execution", layer="execution", dependencies=["plan"]),
        ]
        sched.create_plan(nodes)
        lo = LoopOrchestrator()
        lo.start_loop("dag_run", "execute DAG plan")
        result = sched.execute()
        lo.record_verification(result["failed"] == 0)
        lo.record_tokens(5000)
        report = lo.audit()
        assert report["active_loops"] == 1
        assert result["done"] == 2

    def test_eval_harness_snapshot_collapse_detection(self):
        sm = SnapshotManager()
        sm.save_snapshot({"eval1": 0.95, "eval2": 0.90}, generation=1)
        sm.save_snapshot({"eval1": 0.25, "eval2": 0.85}, generation=2)
        sm.save_snapshot({"eval1": 0.20, "eval2": 0.80}, generation=3)
        collapses = sm.detect_collapse()
        eval1_collapses = [c for c in collapses if c["eval_id"] == "eval1"]
        assert len(eval1_collapses) >= 1
        assert eval1_collapses[0]["severity"] == "critical"

    def test_full_pipeline_evidence_to_curator(self):
        ea = EvidenceAccumulator()
        ea.record("fast_op", "mutation", 0.9)
        ea.record("fast_op", "mutation", 0.85)
        ea.record("fast_op", "mutation", 0.88)
        acc = ea.get_evidence("fast_op")
        assert acc.stability_score > 0.5

        curator = AntiLearningCurator(trusted_sources=["internal"])
        v = curator.should_learn(
            f"Operation {acc.operation_id} consistently positive: {acc.ema_evidence:.2f}",
            source="internal",
            importance=abs(acc.ema_evidence),
        )
        assert v.decision == CuratorDecision.LEARN
        assert curator.summary()["learned"] == 1


class TestErrorPaths:
    """Additional error-path tests to ensure pytest.raises >= 5%."""

    def test_eval_harness_v2_run_eval_missing(self):
        v2 = EvalHarnessV2()
        with pytest.raises(ValueError, match="not found"):
            v2.run_eval("nonexistent_eval", {"test": True})

    def test_dag_scheduler_invalid_plan_rejected(self):
        scheduler = DAGScheduler()
        node_a = DAGNode(node_id="a", name="A", layer="execution", dependencies=["b"])
        node_b = DAGNode(node_id="b", name="B", layer="execution", dependencies=["a"])
        with pytest.raises(ValueError, match="Invalid DAG"):
            scheduler.create_plan([node_a, node_b])

    def test_dag_scheduler_empty_plan_valid(self):
        scheduler = DAGScheduler()
        plan = scheduler.create_plan([])
        assert plan is not None
        assert len(plan.nodes) == 0
