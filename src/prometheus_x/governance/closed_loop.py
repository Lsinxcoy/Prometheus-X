"""Prometheus X V2 — Closed-Loop Diagnostics

Systematically diagnose which learning paths are open-loop vs closed-loop.
Source: hermes-evolution-kickoff.md (8 loops, 6 open).

Core principle: "规则写了不等于执行" — measure actual behavior, not declared intent.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class LoopStatus(Enum):
    CLOSED = "closed"     # Learning → Storage → Application → Effect → Strategy adjustment
    OPEN_LEARNING = "open_learning"      # Learning happens but not stored
    OPEN_APPLICATION = "open_application"  # Stored but never applied
    OPEN_EFFECT = "open_effect"          # Applied but effect not measured
    OPEN_STRATEGY = "open_strategy"      # Effect measured but no strategy adjustment


@dataclass
class LoopDiagnosis:
    name: str
    status: LoopStatus
    evidence: str
    recommendation: str


class ClosedLoopDiagnostics:
    """Diagnose which of 8 core loops are open vs closed.

    Source: hermes-evolution-kickoff.md — 8 loops, 6 open at diagnosis.
    The key insight: "规则写在AGENTS.md里不会被执行，写在cron prompt里才会".

    8 Loops:
    1. Learning → Storage (是否真的存了?)
    2. Learning → Application (存了是否用了?)
    3. Application → Effect (用了是否有效果?)
    4. Effect → Strategy (有效果是否调整策略?)
    5. Strategy → Learning (策略调整后是否学到新东西?)
    6. Failure → Learning (失败是否触发学习?)
    7. Memory → Decision (记忆是否影响决策?)
    8. Decision → Action (决策是否被执行?)
    """

    def __init__(self):
        self._diagnosis_history: list[dict] = []

    def diagnose(
        self,
        rules_count: int = 0,
        rules_triggered: int = 0,
        knowledge_count: int = 0,
        knowledge_applied: int = 0,
        applied_effective: int = 0,
        strategy_adjusted: int = 0,
        memories_written: int = 0,
        memories_recalled: int = 0,
        decisions_made: int = 0,
        actions_executed: int = 0,
    ) -> list[LoopDiagnosis]:
        """Run full closed-loop diagnosis."""
        loops = []

        # Loop 1: Learning → Storage
        if rules_count > 0 and rules_triggered == 0:
            loops.append(LoopDiagnosis(
                name="Learning→Storage",
                status=LoopStatus.OPEN_APPLICATION,
                evidence=f"{rules_count} rules written, {rules_triggered} triggered",
                recommendation="Add trigger tracking to every rule. 30 days no trigger → candidate for deletion.",
            ))
        else:
            loops.append(LoopDiagnosis(
                name="Learning→Storage",
                status=LoopStatus.CLOSED,
                evidence=f"{rules_count} rules, {rules_triggered} triggered",
                recommendation="Continue monitoring.",
            ))

        # Loop 2: Application → Effect
        if knowledge_count > 0 and knowledge_applied == 0:
            loops.append(LoopDiagnosis(
                name="Application→Effect",
                status=LoopStatus.OPEN_APPLICATION,
                evidence=f"{knowledge_count} knowledge items, 0 applied",
                recommendation="Add action_hook to every knowledge entry.",
            ))
        elif knowledge_applied > 0 and applied_effective == 0:
            loops.append(LoopDiagnosis(
                name="Application→Effect",
                status=LoopStatus.OPEN_EFFECT,
                evidence=f"{knowledge_applied} applied, 0 effective",
                recommendation="Add effectiveness measurement after each application.",
            ))
        else:
            loops.append(LoopDiagnosis(
                name="Application→Effect",
                status=LoopStatus.CLOSED,
                evidence=f"{knowledge_applied} applied, {applied_effective} effective",
                recommendation="Continue.",
            ))

        # Loop 3: Effect → Strategy
        if applied_effective > 0 and strategy_adjusted == 0:
            loops.append(LoopDiagnosis(
                name="Effect→Strategy",
                status=LoopStatus.OPEN_STRATEGY,
                evidence=f"{applied_effective} effective, 0 strategy adjustments",
                recommendation="Add strategy adjustment based on effectiveness metrics.",
            ))
        else:
            loops.append(LoopDiagnosis(
                name="Effect→Strategy",
                status=LoopStatus.CLOSED,
                evidence=f"{applied_effective} effective, {strategy_adjusted} adjustments",
                recommendation="Continue.",
            ))

        # Loop 4: Memory → Decision
        if memories_written > 0 and memories_recalled == 0:
            loops.append(LoopDiagnosis(
                name="Memory→Decision",
                status=LoopStatus.OPEN_APPLICATION,
                evidence=f"{memories_written} written, 0 recalled",
                recommendation="Check retrieval quality. Knowledge written but never accessed.",
            ))
        else:
            loops.append(LoopDiagnosis(
                name="Memory→Decision",
                status=LoopStatus.CLOSED,
                evidence=f"{memories_written} written, {memories_recalled} recalled",
                recommendation="Continue.",
            ))

        # Loop 5: Decision → Action
        if decisions_made > 0 and actions_executed == 0:
            loops.append(LoopDiagnosis(
                name="Decision→Action",
                status=LoopStatus.OPEN_APPLICATION,
                evidence=f"{decisions_made} decisions, 0 actions executed",
                recommendation="Decisions are being made but not executed. Check action pipeline.",
            ))
        else:
            loops.append(LoopDiagnosis(
                name="Decision→Action",
                status=LoopStatus.CLOSED,
                evidence=f"{decisions_made} decisions, {actions_executed} actions",
                recommendation="Continue.",
            ))

        # Additional loops based on available data
        if rules_count > 0:
            trigger_rate = rules_triggered / rules_count
            if trigger_rate < 0.1:
                loops.append(LoopDiagnosis(
                    name="Rule Activation",
                    status=LoopStatus.OPEN_APPLICATION,
                    evidence=f"Trigger rate: {trigger_rate:.1%} ({rules_triggered}/{rules_count})",
                    recommendation="Most rules are inert. Review and prune rules with <1 trigger in 30 days.",
                ))
            else:
                loops.append(LoopDiagnosis(
                    name="Rule Activation",
                    status=LoopStatus.CLOSED,
                    evidence=f"Trigger rate: {trigger_rate:.1%}",
                    recommendation="Healthy activation rate.",
                ))

        self._diagnosis_history.append({
            "timestamp": time.time(),
            "loops": [{"name": l.name, "status": l.status.value} for l in loops],
            "open_count": sum(1 for l in loops if l.status != LoopStatus.CLOSED),
        })

        return loops

    def get_history(self) -> list[dict]:
        return list(self._diagnosis_history)

    def summary(self) -> dict:
        if not self._diagnosis_history:
            return {"total_diagnoses": 0}
        latest = self._diagnosis_history[-1]
        return {
            "total_diagnoses": len(self._diagnosis_history),
            "latest_open_loops": latest["open_count"],
            "latest_timestamp": latest["timestamp"],
        }
