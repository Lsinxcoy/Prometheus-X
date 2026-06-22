from __future__ import annotations
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TraceAction(Enum):
    KEEP = "keep"        # This pattern should be repeated
    MODIFY = "modify"    # This pattern needs adjustment
    DISCARD = "discard"  # This pattern should be abandoned


@dataclass
class TraceEntry:
    operation: str
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    success: bool
    duration_ms: float
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class HarnessUpdate:
    target_operation: str
    action: TraceAction
    reason: str
    evidence: list[str]
    confidence: float


class TraceDistiller:
    """Turn execution traces into harness update suggestions.
    
    Paper: HarnessX AEGIS (2606.14249).
    Operational mirror: trace execution → extract patterns → suggest harness changes.
    
    X gap: traces are collected but never distilled into improvement signals.
    """
    
    def __init__(self, min_traces: int = 5) -> None:
        self._min_traces = min_traces
        self._traces: list[TraceEntry] = []
        self._updates_suggested: list[HarnessUpdate] = []
        self._updates_applied: list[HarnessUpdate] = []
    
    def record(self, operation: str, inputs: dict[str, Any], outputs: dict[str, Any], success: bool, duration_ms: float, metadata: dict[str, Any] | None = None) -> TraceEntry:
        """Record an execution trace."""
        entry = TraceEntry(
            operation=operation,
            inputs=inputs,
            outputs=outputs,
            success=success,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )
        self._traces.append(entry)
        return entry
    
    def distill(self) -> list[HarnessUpdate]:
        """Analyze traces and generate harness update suggestions."""
        updates = []
        
        # Group traces by operation
        by_op: dict[str, list[TraceEntry]] = {}
        for t in self._traces:
            if t.operation not in by_op:
                by_op[t.operation] = []
            by_op[t.operation].append(t)
        
        for op, traces in by_op.items():
            if len(traces) < self._min_traces:
                continue
            
            # Success rate
            success_rate = sum(1 for t in traces if t.success) / len(traces)
            
            # Duration trend
            durations = [t.duration_ms for t in traces]
            recent_durations = durations[-5:]
            avg_recent = sum(recent_durations) / len(recent_durations)
            avg_all = sum(durations) / len(durations)
            duration_trend = avg_recent - avg_all
            
            # Evidence collection
            evidence = [
                f"success_rate={success_rate:.2%}",
                f"sample_count={len(traces)}",
                f"avg_duration={avg_all:.1f}ms",
                f"duration_trend={duration_trend:+.1f}ms",
            ]
            
            # Decision
            if success_rate >= 0.8 and duration_trend <= 0:
                action = TraceAction.KEEP
                reason = f"High success rate ({success_rate:.0%}) and stable/improving duration"
                confidence = min(1.0, success_rate)
            elif success_rate < 0.3:
                action = TraceAction.DISCARD
                reason = f"Very low success rate ({success_rate:.0%}), pattern may be harmful"
                confidence = 1.0 - success_rate
            else:
                action = TraceAction.MODIFY
                reason = f"Moderate success ({success_rate:.0%}), needs adjustment. Duration trend: {duration_trend:+.1f}ms"
                confidence = 0.5
            
            update = HarnessUpdate(
                target_operation=op,
                action=action,
                reason=reason,
                evidence=evidence,
                confidence=confidence,
            )
            updates.append(update)
        
        self._updates_suggested.extend(updates)
        return updates
    
    def apply_update(self, update: HarnessUpdate) -> None:
        """Mark an update as applied."""
        self._updates_applied.append(update)
    
    def get_pattern_summary(self) -> dict[str, Any]:
        """Summarize execution patterns across all operations."""
        by_op: dict[str, list[TraceEntry]] = {}
        for t in self._traces:
            if t.operation not in by_op:
                by_op[t.operation] = []
            by_op[t.operation].append(t)
        
        summary = {}
        for op, traces in by_op.items():
            success_rate = sum(1 for t in traces if t.success) / len(traces)
            avg_duration = sum(t.duration_ms for t in traces) / len(traces)
            summary[op] = {
                "count": len(traces),
                "success_rate": round(success_rate, 3),
                "avg_duration_ms": round(avg_duration, 1),
            }
        return summary
    
    def summary(self) -> dict[str, Any]:
        """Return summary statistics."""
        return {
            "total_traces": len(self._traces),
            "updates_suggested": len(self._updates_suggested),
            "updates_applied": len(self._updates_applied),
            "unique_operations": len(set(t.operation for t in self._traces)),
        }
