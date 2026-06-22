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


@dataclass
class EvalSnapshot:
    snapshot_id: str
    eval_results: dict[str, float]  # eval_id -> pass_at_k
    timestamp: float
    generation: int
    metadata: dict = field(default_factory=dict)


class SnapshotManager:
    """Freeze validation sets and save/restore eval snapshots.
    
    SEAGym insight: useful intermediate snapshots may collapse later.
    This manager tracks snapshot quality over time.
    """
    
    def __init__(self) -> None:
        self._snapshots: list[EvalSnapshot] = []
        self._frozen_evals: dict[str, EvalResult] = {}  # frozen validation set
    
    def freeze_validation(self, evals: list[EvalResult]) -> None:
        """Freeze current eval results as a validation set."""
        for e in evals:
            self._frozen_evals[e.eval_id] = e
    
    def save_snapshot(self, eval_results: dict[str, float], generation: int, metadata: dict | None = None) -> EvalSnapshot:
        """Save current eval results as a snapshot."""
        import uuid
        snapshot = EvalSnapshot(
            snapshot_id=f"snap_{uuid.uuid4().hex[:8]}",
            eval_results=eval_results,
            timestamp=time.time(),
            generation=generation,
            metadata=metadata or {},
        )
        self._snapshots.append(snapshot)
        return snapshot
    
    def detect_collapse(self) -> list[dict]:
        """Detect if a previously-good snapshot has degraded."""
        if len(self._snapshots) < 2:
            return []
        collapses = []
        for i in range(1, len(self._snapshots)):
            prev = self._snapshots[i - 1]
            curr = self._snapshots[i]
            for eid in prev.eval_results:
                if eid in curr.eval_results:
                    prev_score = prev.eval_results[eid]
                    curr_score = curr.eval_results[eid]
                    if prev_score > 0.7 and curr_score < prev_score * 0.5:
                        collapses.append({
                            "eval_id": eid,
                            "from_snapshot": prev.snapshot_id,
                            "to_snapshot": curr.snapshot_id,
                            "from_score": prev_score,
                            "to_score": curr_score,
                            "severity": "critical" if curr_score < 0.3 else "warning",
                        })
        return collapses
    
    def get_best_snapshot(self) -> EvalSnapshot | None:
        """Return the snapshot with the highest average score."""
        if not self._snapshots:
            return None
        return max(self._snapshots, key=lambda s: sum(s.eval_results.values()) / max(len(s.eval_results), 1))
    
    def stats(self) -> dict:
        return {"snapshot_count": len(self._snapshots), "frozen_evals": len(self._frozen_evals)}


class OODTransferDetector:
    """Detect if evolution updates improve held-out (OOD) tasks.
    
    SEAGym insight: frequent updates may fail to improve held-out performance.
    """
    
    def __init__(self) -> None:
        self._held_out: dict[str, list[float]] = {}  # task_id -> [scores across updates]
        self._update_count: int = 0
    
    def register_update(self, in_distribution_scores: dict[str, float], ood_scores: dict[str, float]) -> dict:
        """Record one update's effect on ID and OOD tasks."""
        self._update_count += 1
        for task_id, score in ood_scores.items():
            if task_id not in self._held_out:
                self._held_out[task_id] = []
            self._held_out[task_id].append(score)
        
        id_avg = sum(in_distribution_scores.values()) / max(len(in_distribution_scores), 1)
        ood_avg = sum(ood_scores.values()) / max(len(ood_scores), 1)
        
        return {
            "update_number": self._update_count,
            "id_average": id_avg,
            "ood_average": ood_avg,
            "transfer_ratio": ood_avg / max(id_avg, 0.01),
            "regression_detected": ood_avg < 0.5 and id_avg > 0.7,
        }
    
    def detect_ood_regression(self) -> dict | None:
        """Check if OOD performance is declining while ID improves."""
        if self._update_count < 2:
            return None
        declining_tasks = []
        for task_id, scores in self._held_out.items():
            if len(scores) >= 3:
                recent = scores[-3:]
                if all(recent[i] < recent[i-1] for i in range(1, len(recent))):
                    declining_tasks.append({"task_id": task_id, "trend": "declining", "last_score": recent[-1]})
        if declining_tasks:
            return {"ood_regression": True, "declining_tasks": declining_tasks}
        return None
    
    def stats(self) -> dict:
        return {"held_out_tasks": len(self._held_out), "updates_tracked": self._update_count}


class CostTracker:
    """Track cost (time/tokens) per evolution update.
    
    SEAGym insight: evolution should track cost, not just quality.
    """
    
    def __init__(self) -> None:
        self._records: list[dict] = []
    
    def record_update(self, update_id: str, time_ms: float, tokens_used: int = 0, quality_delta: float = 0.0) -> dict:
        """Record cost of one update."""
        record = {
            "update_id": update_id,
            "time_ms": time_ms,
            "tokens_used": tokens_used,
            "quality_delta": quality_delta,
            "efficiency": quality_delta / max(tokens_used, 1),
            "timestamp": time.time(),
        }
        self._records.append(record)
        return record
    
    def get_efficiency_trend(self) -> list[dict]:
        """Return efficiency over time."""
        return [{"update_id": r["update_id"], "efficiency": r["efficiency"], "tokens": r["tokens_used"]} for r in self._records]
    
    def stats(self) -> dict:
        if not self._records:
            return {"total_updates": 0}
        return {
            "total_updates": len(self._records),
            "avg_time_ms": sum(r["time_ms"] for r in self._records) / len(self._records),
            "avg_tokens": sum(r["tokens_used"] for r in self._records) / len(self._records),
            "total_tokens": sum(r["tokens_used"] for r in self._records),
        }


class EvalHarnessV2(EvalHarness):
    """Extended eval harness with SEAGym's 5 evaluation views.
    
    Views: train, validate, test, replay, cost.
    Inherits all EvalHarness functionality + adds snapshot/OOD/cost tracking.
    """
    
    def __init__(self) -> None:
        super().__init__()
        self.snapshot_mgr = SnapshotManager()
        self.ood_detector = OODTransferDetector()
        self.cost_tracker = CostTracker()
    
    def full_report(self) -> dict:
        """Generate a 5-view evaluation report."""
        base_stats = self.stats()
        return {
            "train": base_stats,
            "validate": self.snapshot_mgr.stats(),
            "replay": {"collapses": len(self.snapshot_mgr.detect_collapse())},
            "ood": self.ood_detector.stats(),
            "cost": self.cost_tracker.stats(),
        }
