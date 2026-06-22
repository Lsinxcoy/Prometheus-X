from __future__ import annotations
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class LoopPhase(Enum):
    GOAL = "goal"
    EXECUTE = "execute"
    VERIFY = "verify"
    REMEMBER = "remember"
    DECIDE = "decide"


class CostType(Enum):
    VERIFICATION_DEBT = "verification_debt"    # Skipping verification accumulates debt
    COMPREHENSION_ROT = "comprehension_rot"    # Code/knowledge becomes incomprehensible over time
    TOKEN_BLOWOUT = "token_blowout"            # Token consumption grows unboundedly
    COGNITIVE_SURRENDER = "cognitive_surrender" # Agent stops thinking, relies on defaults


@dataclass
class CostGuardResult:
    cost_type: CostType
    detected: bool
    severity: float  # 0-1
    evidence: str
    recommendation: str


@dataclass
class LoopState:
    loop_id: str
    phase: LoopPhase
    goal: str
    steps_completed: int = 0
    tokens_consumed: int = 0
    started_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


class VerificationDebtGuard:
    """Detect verification debt: skipping tests/checks accumulates risk."""
    
    def __init__(self, debt_threshold: float = 0.3) -> None:
        self._debt_threshold = debt_threshold
        self._total_actions: int = 0
        self._verified_actions: int = 0
    
    def record_action(self, verified: bool) -> None:
        self._total_actions += 1
        if verified:
            self._verified_actions += 1
    
    def check(self) -> CostGuardResult:
        if self._total_actions == 0:
            return CostGuardResult(CostType.VERIFICATION_DEBT, False, 0.0, "No actions recorded", "N/A")
        debt = 1.0 - (self._verified_actions / self._total_actions)
        detected = debt > self._debt_threshold
        return CostGuardResult(
            cost_type=CostType.VERIFICATION_DEBT,
            detected=detected,
            severity=debt,
            evidence=f"Verification rate: {self._verified_actions}/{self._total_actions} ({self._verified_actions/self._total_actions:.0%})",
            recommendation="Add verification step to every action" if detected else "Healthy verification rate",
        )


class ComprehensionRotGuard:
    """Detect comprehension rot: code/knowledge becomes opaque over time."""
    
    def __init__(self) -> None:
        self._documents: dict[str, dict] = {}  # doc_id -> {age_days, last_read_days, complexity}
    
    def register_document(self, doc_id: str, complexity: float = 0.5) -> None:
        self._documents[doc_id] = {"created_at": time.time(), "last_read": time.time(), "complexity": complexity}
    
    def access_document(self, doc_id: str) -> None:
        if doc_id in self._documents:
            self._documents[doc_id]["last_read"] = time.time()
    
    def check(self) -> CostGuardResult:
        if not self._documents:
            return CostGuardResult(CostType.COMPREHENSION_ROT, False, 0.0, "No documents tracked", "N/A")
        now = time.time()
        rotting = []
        for doc_id, info in self._documents.items():
            age_days = (now - info["created_at"]) / 86400
            stale_days = (now - info["last_read"]) / 86400
            if stale_days > 7 and info["complexity"] > 0.7:
                rotting.append(doc_id)
        severity = len(rotting) / max(len(self._documents), 1)
        return CostGuardResult(
            cost_type=CostType.COMPREHENSION_ROT,
            detected=len(rotting) > 0,
            severity=severity,
            evidence=f"{len(rotting)}/{len(self._documents)} documents showing comprehension rot",
            recommendation="Review and simplify stale high-complexity documents" if rotting else "All documents are actively maintained",
        )


class TokenBlowoutGuard:
    """Detect token consumption growing unboundedly."""
    
    def __init__(self, max_tokens: int = 100000, blowout_ratio: float = 2.0) -> None:
        self._max_tokens = max_tokens
        self._blowout_ratio = blowout_ratio
        self._history: list[int] = []
    
    def record_usage(self, tokens: int) -> None:
        self._history.append(tokens)
    
    def check(self) -> CostGuardResult:
        if len(self._history) < 3:
            return CostGuardResult(CostType.TOKEN_BLOWOUT, False, 0.0, "Insufficient history", "N/A")
        recent_avg = sum(self._history[-3:]) / 3
        overall_avg = sum(self._history) / len(self._history)
        ratio = recent_avg / max(overall_avg, 1)
        detected = ratio > self._blowout_ratio or sum(self._history[-5:]) > self._max_tokens
        return CostGuardResult(
            cost_type=CostType.TOKEN_BLOWOUT,
            detected=detected,
            severity=min(1.0, ratio / 3.0),
            evidence=f"Recent avg: {recent_avg:.0f}, Overall avg: {overall_avg:.0f}, Ratio: {ratio:.1f}x",
            recommendation="Review loop for unnecessary token consumption" if detected else "Token usage stable",
        )


class CognitiveSurrenderGuard:
    """Detect cognitive surrender: agent stops thinking, relies on defaults."""
    
    def __init__(self) -> None:
        self._decisions: list[dict] = []
    
    def record_decision(self, decision: str, autonomous: bool, reasoning_effort: float = 0.5) -> None:
        self._decisions.append({
            "decision": decision,
            "autonomous": autonomous,
            "effort": reasoning_effort,
            "timestamp": time.time(),
        })
    
    def check(self) -> CostGuardResult:
        if len(self._decisions) < 5:
            return CostGuardResult(CostType.COGNITIVE_SURRENDER, False, 0.0, "Insufficient decisions", "N/A")
        recent = self._decisions[-10:]
        autonomous_rate = sum(1 for d in recent if d["autonomous"]) / len(recent)
        avg_effort = sum(d["effort"] for d in recent) / len(recent)
        detected = autonomous_rate < 0.3 or avg_effort < 0.2
        severity = 1.0 - max(autonomous_rate, avg_effort)
        return CostGuardResult(
            cost_type=CostType.COGNITIVE_SURRENDER,
            detected=detected,
            severity=severity,
            evidence=f"Autonomous rate: {autonomous_rate:.0%}, Avg effort: {avg_effort:.2f}",
            recommendation="Force agent to generate reasoning before actions" if detected else "Healthy autonomy",
        )


class LoopOrchestrator:
    """Unified loop orchestration with 5 building blocks + 4 cost guards.
    
    From Loop Engineering (cobusgreyling): goal, verification, memory, escalation, audit.
    From Orange Book (alchaincyf): 4 costs — verification debt, comprehension rot, token blowout, cognitive surrender.
    """
    
    def __init__(self) -> None:
        self._loops: dict[str, LoopState] = {}
        self._verif_debt = VerificationDebtGuard()
        self._comp_rot = ComprehensionRotGuard()
        self._token_blow = TokenBlowoutGuard()
        self._cog_surr = CognitiveSurrenderGuard()
    
    def start_loop(self, loop_id: str, goal: str) -> LoopState:
        """Start a new loop with a defined goal."""
        state = LoopState(loop_id=loop_id, phase=LoopPhase.GOAL, goal=goal)
        self._loops[loop_id] = state
        return state
    
    def advance(self, loop_id: str, phase: LoopPhase) -> LoopState:
        """Advance loop to next phase."""
        if loop_id not in self._loops:
            raise ValueError(f"Loop {loop_id} not found")
        self._loops[loop_id].phase = phase
        self._loops[loop_id].steps_completed += 1
        return self._loops[loop_id]
    
    def record_verification(self, verified: bool) -> None:
        """Record a verification action for debt tracking."""
        self._verif_debt.record_action(verified)
    
    def record_tokens(self, tokens: int) -> None:
        """Record token consumption."""
        self._token_blow.record_usage(tokens)
    
    def record_decision(self, decision: str, autonomous: bool, effort: float = 0.5) -> None:
        """Record a decision for cognitive surrender tracking."""
        self._cog_surr.record_decision(decision, autonomous, effort)
    
    def audit(self) -> dict[str, Any]:
        """Run all 4 cost guards and return audit report."""
        guards = [
            self._verif_debt.check(),
            self._comp_rot.check(),
            self._token_blow.check(),
            self._cog_surr.check(),
        ]
        total_severity = sum(g.severity for g in guards)
        return {
            "guards": [{"type": g.cost_type.value, "detected": g.detected, "severity": round(g.severity, 3), "evidence": g.evidence, "recommendation": g.recommendation} for g in guards],
            "total_severity": round(total_severity, 3),
            "overall_healthy": total_severity < 1.0,
            "active_loops": len(self._loops),
        }
    
    def summary(self) -> dict[str, Any]:
        return {
            "total_loops": len(self._loops),
            "audit": self.audit(),
        }
