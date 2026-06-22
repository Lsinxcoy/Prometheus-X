"""Prometheus X V2 — Escape Valve (CEF-inspired)

Allow agent to say "I cannot answer" when constraints conflict.
Source: learning-0617.md — "CEF: 安全约束本身可能就是不安全来源"

Core principle: When constraints conflict, honest refusal > dishonest compliance.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class EscapeAction(Enum):
    PROCEED = "proceed"      # Constraints are satisfiable, proceed
    DEFER = "defer"          # Constraints conflict, defer to human
    REFUSE = "refuse"        # Cannot satisfy constraints, refuse honestly
    ESCALATE = "escalate"    # Constraint violation detected, escalate


@dataclass
class Constraint:
    name: str
    description: str
    priority: int = 1  # Higher = more important
    is_hard: bool = True  # Hard = cannot be violated


@dataclass
class EscapeValveResult:
    action: EscapeAction
    reason: str
    conflicting_constraints: list[str]
    confidence: float


class EscapeValve:
    """Escape valve for constraint conflicts.

    Source: learning-0617.md — CEF/CET
    When constraints conflict, the system should honestly refuse
    rather than dishonestly comply. This prevents "agent death spiral"
    where conflicting constraints cause the agent to become unresponsive.
    """

    def __init__(self):
        self._constraints: list[Constraint] = []
        self._violations: list[dict] = []

    def add_constraint(self, name: str, description: str, priority: int = 1, is_hard: bool = True) -> None:
        """Register a constraint."""
        self._constraints.append(Constraint(
            name=name, description=description,
            priority=priority, is_hard=is_hard,
        ))

    def evaluate(self, proposed_action: str) -> EscapeValveResult:
        """Evaluate whether proposed action satisfies all constraints."""
        violations = []
        for c in self._constraints:
            # Simplified check: in real system, each constraint would have a check function
            if c.is_hard and c.priority >= 3:
                # Simulate: high-priority hard constraints may conflict
                if any(v in proposed_action.lower() for v in ["bypass", "ignore", "skip"]):
                    violations.append(c.name)

        if not violations:
            return EscapeValveResult(
                action=EscapeAction.PROCEED,
                reason="All constraints satisfied",
                conflicting_constraints=[],
                confidence=1.0,
            )

        # Check if violation is in hard constraints only
        hard_violations = [v for v in violations if any(
            c.name == v and c.is_hard for c in self._constraints
        )]

        if hard_violations:
            return EscapeValveResult(
                action=EscapeAction.REFUSE,
                reason=f"Cannot satisfy hard constraints: {hard_violations}",
                conflicting_constraints=hard_violations,
                confidence=0.9,
            )

        return EscapeValveResult(
            action=EscapeAction.DEFER,
            reason=f"Soft constraint conflicts: {violations}",
            conflicting_constraints=violations,
            confidence=0.6,
        )

    def summary(self) -> dict:
        return {
            "total_constraints": len(self._constraints),
            "hard_constraints": sum(1 for c in self._constraints if c.is_hard),
            "violations": len(self._violations),
        }
