"""Prometheus X — Agent Introspection

Self-reflection debugging for agent behavior.
Source: affaan-m/ECC agent-introspection-debugging skill.

Core principle: Agents should be able to examine their own reasoning,
identify failure modes, and suggest corrections.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class IntrospectionMode(Enum):
    TRACE = "trace"          # Trace reasoning steps
    DIAGNOSE = "diagnose"    # Diagnose failure mode
    REFLECT = "reflect"      # Reflect on outcome
    CALIBRATE = "calibrate"  # Calibrate confidence


@dataclass
class ReasoningStep:
    step_id: int
    action: str
    rationale: str
    outcome: str
    confidence: float = 0.5
    timestamp: float = field(default_factory=time.time)


@dataclass
class FailureMode:
    category: str  # "hallucination", "overconfidence", "tool_misuse", etc.
    description: str
    evidence: str
    severity: str  # "low", "medium", "high"
    suggested_fix: str


@dataclass
class IntrospectionReport:
    mode: IntrospectionMode
    steps: list[ReasoningStep]
    failure_modes: list[FailureMode]
    confidence_calibration: float  # 0-1, how well calibrated
    suggestions: list[str]
    timestamp: float = field(default_factory=time.time)


class AgentIntrospection:
    """Self-reflection engine for agent behavior.

    Helps agents:
    1. Trace their reasoning steps
    2. Diagnose failure modes
    3. Reflect on outcomes
    4. Calibrate confidence levels

    Source: affaan-m/ECC agent-introspection-debugging skill.
    """

    def __init__(self) -> None:
        self._history: list[IntrospectionReport] = []
        self._reasoning_trace: list[ReasoningStep] = []
        self._failure_patterns: dict[str, int] = {}

    def trace_reasoning(self, action: str, rationale: str, outcome: str) -> ReasoningStep:
        """Record a reasoning step."""
        step = ReasoningStep(
            step_id=len(self._reasoning_trace) + 1,
            action=action,
            rationale=rationale,
            outcome=outcome,
        )
        self._reasoning_trace.append(step)
        return step

    def diagnose_failure(self, context: str, observed: str, expected: str) -> FailureMode:
        """Diagnose a failure mode."""
        # Pattern matching against known failure modes
        category = "unknown"
        severity = "medium"
        fix = "Review the reasoning steps and identify where the deviation occurred."

        if "hallucinate" in context.lower() or "fabricat" in context.lower():
            category = "hallucination"
            severity = "high"
            fix = "Add verification step before claiming facts. Use Evidence Before Claims."
        elif "confident" in context.lower() or "certain" in context.lower():
            category = "overconfidence"
            severity = "medium"
            fix = "Add uncertainty markers. Use ConfidenceGate."
        elif "tool" in context.lower() or "call" in context.lower():
            category = "tool_misuse"
            severity = "high"
            fix = "Verify tool parameters before execution. Check return values."
        elif "forget" in context.lower() or "miss" in context.lower():
            category = "memory_gap"
            severity = "medium"
            fix = "Check recall before claiming. Use VerificationIronLaw."

        # Track failure patterns
        self._failure_patterns[category] = self._failure_patterns.get(category, 0) + 1

        return FailureMode(
            category=category,
            description=f"Observed: {observed}. Expected: {expected}.",
            evidence=context,
            severity=severity,
            suggested_fix=fix,
        )

    def reflect_on_outcome(self, task: str, success: bool, insights: list[str] | None = None) -> IntrospectionReport:
        """Reflect on the outcome of a task."""
        failure_modes = []
        if not success:
            fm = self.diagnose_failure(
                f"Task '{task}' failed",
                "Task did not complete successfully",
                "Task should complete successfully",
            )
            failure_modes.append(fm)

        # Calibrate confidence based on historical accuracy
        total = len(self._history)
        if total > 0:
            correct = sum(1 for h in self._history if h.confidence_calibration > 0.5)
            calibration = correct / total
        else:
            calibration = 0.5

        report = IntrospectionReport(
            mode=IntrospectionMode.REFLECT,
            steps=self._reasoning_trace[-10:],  # Last 10 steps
            failure_modes=failure_modes,
            confidence_calibration=calibration,
            suggestions=insights or [],
        )
        self._history.append(report)
        self._reasoning_trace.clear()  # Reset for next task
        return report

    def calibrate_confidence(self, predicted: float, actual: float) -> float:
        """Update confidence calibration based on prediction vs reality."""
        error = abs(predicted - actual)
        # Exponential moving average of calibration error
        if self._history:
            last = self._history[-1].confidence_calibration
            new_cal = last * 0.9 + (1 - error) * 0.1
        else:
            new_cal = 1 - error
        return max(0, min(1, new_cal))

    def get_failure_patterns(self) -> dict[str, int]:
        """Get frequency of each failure mode type."""
        return dict(self._failure_patterns)

    def get_suggestions(self) -> list[str]:
        """Get suggestions based on historical failure patterns."""
        suggestions = []
        if self._failure_patterns.get("hallucination", 0) > 2:
            suggestions.append("Add verification step before claiming facts")
        if self._failure_patterns.get("overconfidence", 0) > 2:
            suggestions.append("Add uncertainty markers to all claims")
        if self._failure_patterns.get("tool_misuse", 0) > 1:
            suggestions.append("Verify tool parameters before execution")
        if self._failure_patterns.get("memory_gap", 0) > 1:
            suggestions.append("Check recall before claiming knowledge")
        return suggestions

    def stats(self) -> dict:
        """Return introspection statistics including failure patterns."""
        return {
            "total_introspections": len(self._history),
            "failure_patterns": self._failure_patterns,
            "suggestions_count": len(self.get_suggestions()),
        }
