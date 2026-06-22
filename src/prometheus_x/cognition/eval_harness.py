"""Prometheus X — Eval Harness

Eval-Driven Development framework for agent performance measurement.
Source: affaan-m/ECC eval-harness skill.

Core principle: Define expected behavior BEFORE implementation, run evals continuously.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EvalType(Enum):
    CAPABILITY = "capability"  # Can the agent do X?
    REGRESSION = "regression"  # Does change Y break existing functionality?


class GraderType(Enum):
    CODE = "code"        # Deterministic code-based checks
    MODEL = "model"      # LLM-based evaluation
    HUMAN = "human"      # Human review required


@dataclass
class EvalCriterion:
    description: str
    passed: bool = False
    evidence: str = ""


@dataclass
class EvalResult:
    eval_id: str
    eval_type: EvalType
    task: str
    criteria: list[EvalCriterion]
    grader_type: GraderType
    passed: bool = False
    pass_at_k: float = 0.0  # pass@k metric
    timestamp: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)


@dataclass
class RegressionBaseline:
    name: str
    results: dict[str, bool]  # test_name -> passed


class EvalHarness:
    """Formal evaluation framework implementing Eval-Driven Development.

    Philosophy: Define pass/fail BEFORE implementation, run continuously,
    track regressions with pass@k metrics.

    Source: affaan-m/ECC eval-harness skill.
    """

    def __init__(self) -> None:
        self._evals: list[EvalResult] = []
        self._baselines: dict[str, RegressionBaseline] = {}
        self._history: list[dict] = []

    def create_capability_eval(
        self, task: str, criteria: list[str], grader: GraderType = GraderType.CODE
    ) -> EvalResult:
        """Create a capability eval: can the agent do X?"""
        eval_result = EvalResult(
            eval_id=f"cap_{len(self._evals)}",
            eval_type=EvalType.CAPABILITY,
            task=task,
            criteria=[EvalCriterion(description=c) for c in criteria],
            grader_type=grader,
        )
        self._evals.append(eval_result)
        return eval_result

    def create_regression_eval(
        self, baseline_name: str, tests: dict[str, bool]
    ) -> EvalResult:
        """Create a regression eval: does change Y break existing functionality?"""
        eval_result = EvalResult(
            eval_id=f"reg_{len(self._evals)}",
            eval_type=EvalType.REGRESSION,
            task=f"Regression against {baseline_name}",
            criteria=[
                EvalCriterion(description=name, passed=passed)
                for name, passed in tests.items()
            ],
            grader_type=GraderType.CODE,
        )
        self._evals.append(eval_result)
        return eval_result

    def run_eval(self, eval_id: str, results: dict[str, bool]) -> EvalResult:
        """Run an eval with actual results."""
        for eval_result in self._evals:
            if eval_result.eval_id == eval_id:
                for criterion in eval_result.criteria:
                    if criterion.description in results:
                        criterion.passed = results[criterion.description]
                        criterion.evidence = f"Result: {'PASS' if criterion.passed else 'FAIL'}"

                passed_count = sum(1 for c in eval_result.criteria if c.passed)
                total = len(eval_result.criteria)
                eval_result.passed = passed_count == total
                eval_result.pass_at_k = passed_count / max(total, 1)

                self._history.append({
                    "eval_id": eval_id,
                    "passed": eval_result.passed,
                    "pass_at_k": eval_result.pass_at_k,
                    "timestamp": eval_result.timestamp,
                })
                return eval_result
        raise ValueError(f"Eval {eval_id} not found")

    def save_baseline(self, name: str) -> RegressionBaseline:
        """Save current eval results as a regression baseline."""
        baseline = RegressionBaseline(
            name=name,
            results={
                e.eval_id: e.passed for e in self._evals if e.eval_id.startswith("cap_")
            },
        )
        self._baselines[name] = baseline
        return baseline

    def check_regression(self, baseline_name: str) -> dict[str, Any]:
        """Check if current evals match a baseline."""
        if baseline_name not in self._baselines:
            return {"error": f"Baseline {baseline_name} not found"}

        baseline = self._baselines[baseline_name]
        regressions = []
        for eval_id, was_passing in baseline.results.items():
            current = next((e for e in self._evals if e.eval_id == eval_id), None)
            if current and was_passing and not current.passed:
                regressions.append(eval_id)

        return {
            "baseline": baseline_name,
            "total": len(baseline.results),
            "regressions": regressions,
            "regression_free": len(regressions) == 0,
        }

    def stats(self) -> dict:
        """Get evaluation statistics."""
        if not self._evals:
            return {"total_evals": 0}

        passed = sum(1 for e in self._evals if e.passed)
        total = len(self._evals)
        avg_pass_at_k = sum(e.pass_at_k for e in self._evals) / total

        return {
            "total_evals": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": passed / total,
            "avg_pass_at_k": avg_pass_at_k,
            "baselines": len(self._baselines),
            "history_entries": len(self._history),
        }
