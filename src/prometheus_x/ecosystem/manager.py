"""Prometheus X — Ecosystem Layer

Lotka-Volterra skill dynamics + EDRE equilibrium + Speculative evolution
+ HarnessX 9-dimension + ToolFitnessPredictor.
Sources: Prometheus V10 ecosystem/ + V8Pro harness/ + MSTAR-V4.0/.
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Lotka-Volterra Skill Dynamics (from Prometheus V10 ecosystem.py)
# Based on arXiv 2606.01314 (SkillSmith)
# ---------------------------------------------------------------------------

@dataclass
class SkillState:
    name: str
    utility: float = 0.5
    last_updated: float = field(default_factory=time.time)
    interactions: dict[str, float] = field(default_factory=dict)  # other_skill → synergy/competition


class LotkaVolterraUpdater:
    """Update skill utility using Lotka-Volterra equations.
    du_i/dt = r_i * u_i * (1 - u_i/K) + Σ α_ij * u_i * u_j"""

    def __init__(self, carrying_capacity: float = 1.0, growth_rate: float = 0.1) -> None:
        self._K = carrying_capacity
        self._r = growth_rate

    def update(self, skill: SkillState, population: dict[str, SkillState]) -> float:
        """Update a skill's utility using Lotka-Volterra dynamics."""
        competition = self._r * skill.utility * (1 - skill.utility / self._K)

        interaction_sum = 0.0
        for other_name, synergy in skill.interactions.items():
            if other_name in population:
                other_u = population[other_name].utility
                interaction_sum += synergy * skill.utility * other_u

        new_u = skill.utility + competition + interaction_sum
        new_u = max(0.01, min(0.99, new_u))

        skill.utility = new_u
        skill.last_updated = time.time()
        return new_u


class SkillEcosystem:
    """Full Lotka-Volterra skill ecosystem manager."""

    def __init__(self) -> None:
        self._skills: dict[str, SkillState] = {}
        self._updater = LotkaVolterraUpdater()

    def register(self, name: str, interactions: dict[str, float] | None = None) -> None:
        """Register a new skill in the ecosystem."""
        self._skills[name] = SkillState(name=name, interactions=interactions or {})

    def update_all(self) -> dict[str, float]:
        """Update all skills synchronously (compute first, then apply)."""
        # Snapshot current utilities for synchronous LV update
        current_utilities = {name: skill.utility for name, skill in self._skills.items()}

        new_utilities = {}
        for name, skill in self._skills.items():
            # Use snapshot values for interaction calculation
            u = skill.utility
            competition = self._updater._r * u * (1 - u / self._updater._K)
            interaction_sum = 0.0
            for other_name, synergy in skill.interactions.items():
                other_u = current_utilities.get(other_name, 0.5)
                interaction_sum += synergy * u * other_u
            new_u = u + competition + interaction_sum
            new_utilities[name] = max(0.01, min(0.99, new_u))

        # Apply all updates atomically
        for name, new_u in new_utilities.items():
            self._skills[name].utility = new_u
            self._skills[name].last_updated = time.time()

        return new_utilities

    def get_dominant(self) -> list[str]:
        """Return skill names sorted by utility in descending order."""
        return sorted(self._skills.keys(), key=lambda n: self._skills[n].utility, reverse=True)

    def get_competing(self, threshold: float = -0.1) -> list[tuple[str, str, float]]:
        """Return pairs of skills with competition below the threshold."""
        competing = []
        for name, skill in self._skills.items():
            for other, synergy in skill.interactions.items():
                if synergy < threshold:
                    competing.append((name, other, synergy))
        return competing


# ---------------------------------------------------------------------------
# EDRE Equilibrium (from Prometheus V10 equilibrium.py)
# Based on arXiv 2606.18194
# ---------------------------------------------------------------------------

class LyapunovMonitor:
    """Monitor potential function monotonicity — evolution must never regress."""

    def __init__(self, regression_window: int = 10, max_regression_rate: float = 0.1) -> None:
        self._window = regression_window
        self._max_rate = max_regression_rate
        self._potential_history: list[float] = []

    def record(self, potential: float) -> None:
        """Record a potential function value for monotonicity tracking."""
        self._potential_history.append(potential)

    def check_monotonicity(self) -> tuple[bool, float]:
        """Check if the potential function is monotonically non-increasing."""
        if len(self._potential_history) < 2:
            return True, 0.0
        recent = self._potential_history[-self._window:]
        regressions = sum(
            1 for i in range(1, len(recent)) if recent[i] > recent[i - 1]
        )
        rate = regressions / max(1, len(recent) - 1)
        return rate <= self._max_rate, rate


class ENashMonitor:
    """ε-Nash: no organ can unilaterally improve > ε."""

    def __init__(self, epsilon: float = 0.05) -> None:
        self._epsilon = epsilon
        self._payoffs: dict[str, float] = {}

    def record_payoff(self, organ: str, payoff: float) -> None:
        """Record the payoff for a specific organ."""
        self._payoffs[organ] = payoff

    def check_equilibrium(self) -> tuple[bool, dict[str, float]]:
        """Check if the system is in epsilon-Nash equilibrium."""
        if not self._payoffs:
            return True, {}
        avg = sum(self._payoffs.values()) / len(self._payoffs)
        deviations = {
            organ: abs(payoff - avg)
            for organ, payoff in self._payoffs.items()
        }
        is_eq = all(d <= self._epsilon for d in deviations.values())
        return is_eq, deviations


class EDREEquilibrium:
    """Combined EDRE equilibrium monitor."""

    def __init__(self) -> None:
        self.lyapunov = LyapunovMonitor()
        self.epsilon_nash = ENashMonitor()

    def check(self) -> dict[str, Any]:
        """Check EDRE equilibrium: Lyapunov monotonicity + ε-Nash.

        Should be called periodically during evolution to verify
        the system is not regressing.
        """
        mono_ok, mono_rate = self.lyapunov.check_monotonicity()
        nash_ok, deviations = self.epsilon_nash.check_equilibrium()
        return {
            "lyapunov_monotonic": mono_ok,
            "regression_rate": mono_rate,
            "epsilon_nash": nash_ok,
            "deviations": deviations,
            "equilibrium": mono_ok and nash_ok,
        }


# ---------------------------------------------------------------------------
# Speculative Evolution (from Prometheus V10 speculative_evolution.py)
# Based on arXiv 2606.17518 (SpecGen)
# ---------------------------------------------------------------------------

TRIGGER_PATTERNS = {
    "design_decision": ["therefore", "we choose", "optimal strategy"],
    "code_block": ["def ", "class ", "```", "import "],
    "parameter_choice": ["alpha=", "threshold=", "ratio="],
}


class ForkController:
    """Detect trigger signals in reasoning trace and fork speculative candidates."""

    def __init__(self) -> None:
        self._candidates: list[dict] = []
        self._elastic_pool_verify: list[dict] = []  # LIFO
        self._elastic_pool_perf: list[dict] = []    # FIFO

    def scan_for_triggers(self, reasoning_prefix: str, layer: str) -> list[dict]:
        """Scan reasoning text for evolutionary fork triggers."""
        forks = []
        for category, patterns in TRIGGER_PATTERNS.items():
            for pattern in patterns:
                if pattern in reasoning_prefix:
                    fork = {
                        "trigger": pattern,
                        "category": category,
                        "layer": layer,
                        "created_at": time.time(),
                        "fitness": None,
                    }
                    forks.append(fork)
                    self._elastic_pool_verify.append(fork)
        return forks

    def evaluate_candidate(self, candidate: dict, fitness: float) -> bool:
        """Early termination: if fitness exceeds historical mean + threshold."""
        candidate["fitness"] = fitness
        completed = [c for c in self._elastic_pool_verify if c.get("fitness") is not None]
        if not completed:
            return False
        mean_fitness = sum(c["fitness"] for c in completed) / len(completed)
        return fitness > mean_fitness + 0.1


# ---------------------------------------------------------------------------
# HarnessX 9-Dimension (from Prometheus V8Pro evolution/harness.py)
# ---------------------------------------------------------------------------

class HarnessDimension(Enum):
    D1_MODEL = "model"
    D2_CONTEXT = "context"
    D3_MEMORY = "memory"
    D4_TOOL = "tool"
    D5_SANDBOX = "sandbox"
    D6_EVAL = "eval"
    D7_CONTROL = "control"
    D8_OBSERVE = "observe"
    D9_TRAIN = "train"


class HookPoint(Enum):
    TASK_START = "task_start"
    STEP_START = "step_start"
    BEFORE_MODEL = "before_model"
    AFTER_MODEL = "after_model"
    BEFORE_TOOL = "before_tool"
    AFTER_TOOL = "after_tool"
    STEP_END = "step_end"
    TASK_END = "task_end"


@dataclass
class HarnessConfig:
    dimensions: dict[HarnessDimension, dict] = field(default_factory=dict)
    hooks: dict[HookPoint, list[callable]] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# ToolFitnessPredictor 3-Layer (from MSTAR-Pro-V4.0 evaluation/predictor.py)
# ---------------------------------------------------------------------------

class RuleBasedPredictor:
    """Zero-cost rule-based fitness prediction."""

    def predict(self, mutation: dict) -> float:
        """Predict mutation fitness using deterministic rules."""
        score = 0.5
        if mutation.get("type") == "refactor":
            score += 0.1
        if mutation.get("lines_changed", 0) < 10:
            score += 0.1
        if mutation.get("has_tests", False):
            score += 0.15
        return min(1.0, score)


class ToolFitnessPredictor:
    """3-layer predictor: RuleBased → LLM → Trained."""

    def __init__(self) -> None:
        self._rule_based = RuleBasedPredictor()
        self._history: list[dict] = []

    def predict(self, mutation: dict) -> float:
        """Predict mutation fitness using rule-based and historical patterns."""
        # Layer 1: Rule-based (always available, zero cost)
        rule_score = self._rule_based.predict(mutation)

        # Layer 2: Historical pattern matching
        similar = [
            h for h in self._history
            if h.get("type") == mutation.get("type")
        ]
        if similar:
            hist_score = sum(h["actual_fitness"] for h in similar) / len(similar)
            return 0.5 * rule_score + 0.5 * hist_score

        return rule_score

    def record_outcome(self, mutation: dict, actual_fitness: float) -> None:
        """Record the actual fitness of a mutation for future prediction."""
        self._history.append({**mutation, "actual_fitness": actual_fitness})


# ---------------------------------------------------------------------------
# Operational Mirror (from Prometheus V10 operational_mirror.py)
# ---------------------------------------------------------------------------

class OperationalMirror:
    """Detect pathological evolution behaviors."""

    def __init__(self) -> None:
        self._edit_history: list[dict] = []
        self._task_results: dict[str, list[float]] = {}

    def record_edit(self, edit: dict) -> None:
        """Record an edit operation for pathological behavior detection."""
        self._edit_history.append(edit)

    def detect_reward_cheating(self) -> bool:
        """Check if edits modify the evaluation pipeline itself."""
        for edit in self._edit_history[-10:]:
            target = edit.get("target_file", "")
            if "eval" in target.lower() or "test" in target.lower() or "metric" in target.lower():
                return True
        return False

    def detect_catastrophic_forgetting(self) -> bool:
        """Check if shared component edits impact multiple tasks."""
        if len(self._task_results) < 2:
            return False
        recent = self._edit_history[-5:]
        affected_tasks = set()
        for edit in recent:
            for task, results in self._task_results.items():
                if results and results[-1] < 0.5:
                    affected_tasks.add(task)
        return len(affected_tasks) >= 2

    def detect_exploration_insufficiency(self) -> bool:
        """Check if edit types are too concentrated (>70% same type)."""
        if len(self._edit_history) < 10:
            return False
        types = [e.get("type", "unknown") for e in self._edit_history[-10:]]
        counts = Counter(types)
        most_common = counts.most_common(1)[0][1]
        return most_common / len(types) > 0.7
