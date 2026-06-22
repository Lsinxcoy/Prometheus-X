"""Tests for ecosystem/manager.py — Lotka-Volterra, EDRE, Speculative, HarnessX."""
import pytest

from prometheus_x.ecosystem.manager import (
    EDREEquilibrium,
    ForkController,
    HarnessDimension,
    HookPoint,
    LyapunovMonitor,
    OperationalMirror,
    SkillEcosystem,
    SkillState,
    ToolFitnessPredictor,
    TRIGGER_PATTERNS,
)


class TestSkillEcosystem:
    """Intent: Lotka-Volterra dynamics model competition and cooperation."""

    def test_register_and_update(self):
        eco = SkillEcosystem()
        eco.register("a", {"b": -0.1})
        eco.register("b", {"a": -0.1})
        utils = eco.update_all()
        assert "a" in utils
        assert 0.01 <= utils["a"] <= 0.99

    def test_dominant_ordering(self):
        eco = SkillEcosystem()
        eco.register("strong", {})
        eco.register("weak", {})
        eco._skills["strong"].utility = 0.9
        eco._skills["weak"].utility = 0.1
        assert eco.get_dominant()[0] == "strong"

    def test_synergy_increases(self):
        eco = SkillEcosystem()
        eco.register("a", {"b": 0.5})
        eco.register("b", {"a": 0.5})
        u_before = eco._skills["a"].utility
        eco.update_all()
        assert eco._skills["a"].utility > u_before

    def test_single_skill_no_crash(self):
        eco = SkillEcosystem()
        eco.register("solo", {})
        utils = eco.update_all()
        assert len(utils) == 1


class TestLyapunovMonitor:
    """Intent: Monotonicity check ensures evolution never regresses."""

    def test_monotonic_passes(self):
        lm = LyapunovMonitor(max_regression_rate=0.5)
        for v in [0.5, 0.4, 0.3, 0.2, 0.1]:
            lm.record(v)
        ok, rate = lm.check_monotonicity()
        assert ok
        assert rate == 0.0

    def test_regression_detected(self):
        lm = LyapunovMonitor(regression_window=5, max_regression_rate=0.1)
        for v in [0.5, 0.4, 0.5, 0.4, 0.5]:
            lm.record(v)
        ok, rate = lm.check_monotonicity()
        assert not ok

    def test_empty_history(self):
        lm = LyapunovMonitor()
        ok, _ = lm.check_monotonicity()
        assert ok


class TestENashMonitor:
    def test_equilibrium(self):
        eq = EDREEquilibrium()
        eq.epsilon_nash.record_payoff("A", 0.5)
        eq.epsilon_nash.record_payoff("B", 0.5)
        ok, _ = eq.epsilon_nash.check_equilibrium()
        assert ok

    def test_deviation(self):
        eq = EDREEquilibrium()
        eq.epsilon_nash.record_payoff("A", 0.5)
        eq.epsilon_nash.record_payoff("B", 0.9)
        ok, devs = eq.epsilon_nash.check_equilibrium()
        assert not ok

    def test_empty_equilibrium(self):
        eq = EDREEquilibrium()
        ok, _ = eq.epsilon_nash.check_equilibrium()
        assert ok


class TestForkController:
    def test_detects_design_decision(self):
        fc = ForkController()
        forks = fc.scan_for_triggers("we choose the optimal strategy", "L4")
        assert len(forks) > 0

    def test_no_trigger(self):
        fc = ForkController()
        forks = fc.scan_for_triggers("hello world", "L4")
        assert len(forks) == 0

    def test_early_termination(self):
        fc = ForkController()
        fc._elastic_pool_verify.append({"fitness": 0.3})
        fc._elastic_pool_verify.append({"fitness": 0.4})
        assert fc.evaluate_candidate({"fitness": 0.8}, 0.8) is True

    def test_no_early_termination_below_threshold(self):
        fc = ForkController()
        fc._elastic_pool_verify.append({"fitness": 0.5})
        assert fc.evaluate_candidate({"fitness": 0.3}, 0.3) is False

    def test_empty_pool_no_termination(self):
        fc = ForkController()
        assert fc.evaluate_candidate({}, 0.5) is False

    def test_multiple_triggers_detected(self):
        """Multiple patterns in text should produce multiple forks."""
        fc = ForkController()
        forks = fc.scan_for_triggers(
            "def train(): import torch\nclass Agent: def step():",
            "L4"
        )
        assert len(forks) >= 2


class TestToolFitnessPredictor:
    def test_rule_based_prediction(self):
        p = ToolFitnessPredictor()
        score = p.predict({"type": "refactor", "lines_changed": 5, "has_tests": True})
        assert 0.0 <= score <= 1.0

    def test_history_improves_prediction(self):
        p = ToolFitnessPredictor()
        p.record_outcome({"type": "refactor"}, 0.9)
        p.record_outcome({"type": "refactor"}, 0.8)
        score = p.predict({"type": "refactor"})
        assert score > 0.5


class TestOperationalMirror:
    def test_no_cheating(self):
        om = OperationalMirror()
        om.record_edit({"target_file": "src/main.py"})
        assert om.detect_reward_cheating() is False

    def test_cheating_detected(self):
        om = OperationalMirror()
        om.record_edit({"target_file": "src/eval.py"})
        assert om.detect_reward_cheating() is True

    def test_exploration_insufficient(self):
        om = OperationalMirror()
        for _ in range(15):
            om.record_edit({"type": "refactor"})
        assert om.detect_exploration_insufficiency() is True


class TestHarnessDimensions:
    def test_all_dimensions_exist(self):
        assert len(HarnessDimension) == 9

    def test_all_hook_points_exist(self):
        assert len(HookPoint) == 8
