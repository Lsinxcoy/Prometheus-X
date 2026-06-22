from __future__ import annotations
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SignalDirection(Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


@dataclass
class OperationEvidence:
    operation_id: str
    operation_type: str
    raw_signal: float
    batch_id: int
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AccumulatedEvidence:
    operation_id: str
    operation_type: str
    ema_evidence: float
    total_observations: int
    positive_count: int
    negative_count: int
    stability_score: float
    direction: SignalDirection
    last_updated: float


class EvidenceAccumulator:
    """Cross-batch operation-level evidence accumulation via EMA.

    Paper: MAA (2606.20475) - Marginal Advantage Accumulation.
    Key insight: Construct differential signals to make results comparable
    across batches, accumulate signed evidence per operation via EMA.

    This reduces optimization-phase token consumption by ~75%.
    """

    def __init__(self, alpha: float = 0.3, stability_window: int = 10) -> None:
        self._alpha = alpha
        self._stability_window = stability_window
        self._evidence: dict[str, AccumulatedEvidence] = {}
        self._raw_history: dict[str, list[tuple[float, int]]] = {}
        self._batch_count: int = 0

    def record(self, operation_id: str, operation_type: str, signal: float, batch_id: int | None = None, metadata: dict[str, Any] | None = None) -> AccumulatedEvidence:
        if batch_id is None:
            self._batch_count += 1
            batch_id = self._batch_count

        direction = SignalDirection.POSITIVE if signal > 0 else (SignalDirection.NEGATIVE if signal < 0 else SignalDirection.NEUTRAL)

        if operation_id not in self._raw_history:
            self._raw_history[operation_id] = []
        self._raw_history[operation_id].append((signal, batch_id))

        if operation_id in self._evidence:
            existing = self._evidence[operation_id]
            new_ema = self._alpha * signal + (1 - self._alpha) * existing.ema_evidence
            new_total = existing.total_observations + 1
            new_pos = existing.positive_count + (1 if signal > 0 else 0)
            new_neg = existing.negative_count + (1 if signal < 0 else 0)
            stability = self._compute_stability(operation_id)
            new_direction = SignalDirection.POSITIVE if new_ema > 0.1 else (SignalDirection.NEGATIVE if new_ema < -0.1 else SignalDirection.NEUTRAL)

            acc = AccumulatedEvidence(
                operation_id=operation_id,
                operation_type=operation_type,
                ema_evidence=new_ema,
                total_observations=new_total,
                positive_count=new_pos,
                negative_count=new_neg,
                stability_score=stability,
                direction=new_direction,
                last_updated=time.time(),
            )
        else:
            acc = AccumulatedEvidence(
                operation_id=operation_id,
                operation_type=operation_type,
                ema_evidence=signal,
                total_observations=1,
                positive_count=1 if signal > 0 else 0,
                negative_count=1 if signal < 0 else 0,
                stability_score=0.0,
                direction=direction,
                last_updated=time.time(),
            )

        self._evidence[operation_id] = acc
        return acc

    def get_evidence(self, operation_id: str) -> AccumulatedEvidence | None:
        return self._evidence.get(operation_id)

    def get_stable_operations(self, min_observations: int = 3, min_stability: float = 0.6) -> list[AccumulatedEvidence]:
        result = []
        for acc in self._evidence.values():
            if acc.total_observations >= min_observations and acc.stability_score >= min_stability:
                result.append(acc)
        return sorted(result, key=lambda x: abs(x.ema_evidence), reverse=True)

    def get_unreliable_operations(self, min_observations: int = 3) -> list[AccumulatedEvidence]:
        result = []
        for acc in self._evidence.values():
            if acc.total_observations >= min_observations and acc.stability_score < 0.3:
                result.append(acc)
        return sorted(result, key=lambda x: x.stability_score)

    def merge_semantic(self, op_id_a: str, op_id_b: str) -> AccumulatedEvidence | None:
        a = self._evidence.get(op_id_a)
        b = self._evidence.get(op_id_b)
        if a is None or b is None:
            return None

        total = a.total_observations + b.total_observations
        merged_ema = (a.ema_evidence * a.total_observations + b.ema_evidence * b.total_observations) / total
        merged_pos = a.positive_count + b.positive_count
        merged_neg = a.negative_count + b.negative_count

        acc = AccumulatedEvidence(
            operation_id=op_id_a,
            operation_type=a.operation_type,
            ema_evidence=merged_ema,
            total_observations=total,
            positive_count=merged_pos,
            negative_count=merged_neg,
            stability_score=0.0,
            direction=SignalDirection.POSITIVE if merged_ema > 0.1 else (SignalDirection.NEGATIVE if merged_ema < -0.1 else SignalDirection.NEUTRAL),
            last_updated=time.time(),
        )
        acc.stability_score = self._compute_stability(op_id_a)

        self._evidence[op_id_a] = acc
        del self._evidence[op_id_b]
        return acc

    def summary(self) -> dict[str, Any]:
        stable = self.get_stable_operations()
        unreliable = self.get_unreliable_operations()
        return {
            "total_operations": len(self._evidence),
            "total_observations": sum(a.total_observations for a in self._evidence.values()),
            "stable_count": len(stable),
            "unreliable_count": len(unreliable),
            "batch_count": self._batch_count,
        }

    def _compute_stability(self, operation_id: str) -> float:
        history = self._raw_history.get(operation_id, [])
        if len(history) < 2:
            return 0.0
        signals = [s for s, _ in history[-self._stability_window:]]
        mean = sum(signals) / len(signals)
        variance = sum((s - mean) ** 2 for s in signals) / len(signals)
        std = variance ** 0.5
        return max(0.0, 1.0 - std)
