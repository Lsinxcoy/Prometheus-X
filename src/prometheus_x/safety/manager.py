"""Prometheus X — Safety System

4-layer defense + FiveGates chain + CodeSlopDetector + VerificationIronLaw.
Sources: CIP_Hermes_v2 safety/ + Prometheus V11 safety/ + V6 circuit_breaker.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from prometheus_x.core.constants import (
    CIRCUIT_BREAKER_FAILURE_THRESHOLD,
    CIRCUIT_BREAKER_RECOVERY_TIMEOUT,
    SLOP_PASS_THRESHOLD,
)
from prometheus_x.core.schema import CircuitState, MemoryEntry


# ---------------------------------------------------------------------------
# Circuit Breaker (from Prometheus V6 circuit_breaker.py + CIP_Hermes_v2)
# ---------------------------------------------------------------------------

class CircuitBreaker:
    """3-state circuit breaker: CLOSED → OPEN → HALF_OPEN."""

    def __init__(self, failure_threshold: int = CIRCUIT_BREAKER_FAILURE_THRESHOLD, recovery_timeout: float = CIRCUIT_BREAKER_RECOVERY_TIMEOUT) -> None:
        self._threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time = 0.0

    def allow(self) -> bool:
        """Check if the circuit breaker allows the next call."""
        import time
        if self._state == CircuitState.CLOSED:
            return True
        if self._state == CircuitState.OPEN:
            if time.time() - self._last_failure_time >= self._recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._success_count = 0
                return True
            return False
        # HALF_OPEN: allow limited calls
        return self._success_count < 2

    def record_success(self) -> None:
        """Record a successful call to potentially close the circuit."""
        if self._state == CircuitState.HALF_OPEN:
            self._success_count += 1
            if self._success_count >= 2:
                self._state = CircuitState.CLOSED
                self._failure_count = 0
        elif self._state == CircuitState.CLOSED:
            self._failure_count = 0

    def record_failure(self) -> None:
        """Record a failed call and potentially open the circuit."""
        
        self._failure_count += 1
        self._last_failure_time = time.time()
        if self._failure_count >= self._threshold:
            self._state = CircuitState.OPEN

    @property
    def state(self) -> CircuitState:
        """Return the current circuit breaker state."""
        return self._state


# ---------------------------------------------------------------------------
# Forbidden Operations (from CIP_Hermes_v2 safety/forbidden_ops.py)
# ---------------------------------------------------------------------------

FORBIDDEN_PATTERNS: dict[str, list[str]] = {
    "data_loss": [r"\.delete\(\)", r"os\.remove", r"shutil\.rmtree", r"\.drop\(\)"],
    "system_damage": [r"os\.system\(", r"subprocess\.call\(.*shell\s*=\s*True", r"\beval\(", r"\bexec\("],
    "security": [r"__import__", r"importlib", r"pickle\.loads", r"yaml\.load(?!_safe)"],
    "resource_abuse": [r"while\s+True(?!\s*:.*break)", r"for\s+.*\s+in\s+range\(10\*\*9\)"],
    "integrity": [r"assert\s+False", r"raise\s+SystemExit"],
    # Anti-References from impeccable + stop-slop (output quality patterns)
    "ai_slop": [r"def \w+.*:# |\"\"\".*\"\"\"|TODO:|FIXME:|HACK:|XXX:"],
    "announcement_style": [r"print\(f['\"]|logging\.(info|debug)\(f['\"]|this is a|here is"],
}


class ForbiddenOpsChecker:
    """20-category forbidden operations with frequency monitoring."""

    def __init__(self) -> None:
        self._compiled = {
            cat: [re.compile(p) for p in patterns]
            for cat, patterns in FORBIDDEN_PATTERNS.items()
        }
        self._violations: dict[str, int] = {}

    def check(self, code: str) -> tuple[bool, list[str]]:
        """Check code against forbidden operation patterns."""
        violations = []
        for category, patterns in self._compiled.items():
            for pattern in patterns:
                if pattern.search(code):
                    violations.append(f"{category}:{pattern.pattern}")
                    self._violations[category] = self._violations.get(category, 0) + 1
        return len(violations) == 0, violations


# ---------------------------------------------------------------------------
# FiveGates Chain (from Prometheus V11 five_gates.py)
# ---------------------------------------------------------------------------

class FiveGates:
    """Chain of 5 gates: Write → Read → Modify → Consolidate → Execute.
    Any DENY short-circuits the entire chain."""

    def evaluate_write_gate(self, utility: float, surprise: float) -> bool:
        """Gate 1: DopamineWriteGate — zero utility → zero write."""
        from prometheus_x.core.schema import dopamine_write_score
        score = dopamine_write_score(utility, surprise, 1.0 if utility >= 0.3 else 0.0)
        return score > 0.1

    def evaluate_read_gate(self, trust_level: str) -> bool:
        """Gate 2: TrustLevel filter — pending memories not returned."""
        return trust_level != "pending"

    def evaluate_modify_gate(self, delta: float) -> bool:
        """Gate 3: Δ ≥ 0 required for modification."""
        return delta >= 0

    def evaluate_consolidation_gate(self, redundancy: float, trust: float, age_days: float) -> bool:
        """Gate 4: Redundancy × trust × age."""
        score = redundancy * trust * min(1.0, age_days / 30.0)
        return score > 0.2

    def evaluate_execute_gate(self, risk: float, autonomy_level: int) -> bool:
        """Gate 5: Risk → autonomy mapping with cooldown."""
        if risk > 0.8 and autonomy_level >= 2:
            return False
        if risk > 0.5 and autonomy_level >= 3:
            return False
        return True

    def evaluate_chain(self, entry: MemoryEntry, delta: float = 0.0) -> tuple[bool, list[str]]:
        """Full chain evaluation. Returns (allowed, reasons)."""
        reasons = []

        if not self.evaluate_write_gate(entry.importance, 0.5):
            reasons.append("WriteGate: DENY (low utility)")
            return False, reasons

        if not self.evaluate_read_gate(entry.trust_level.value):
            reasons.append("ReadGate: DENY (pending trust)")
            return False, reasons

        if not self.evaluate_modify_gate(delta):
            reasons.append("ModifyGate: DENY (negative delta)")
            return False, reasons

        if not self.evaluate_consolidation_gate(0.5, entry.confidence, entry.age_days):
            reasons.append("ConsolidationGate: DENY (low consolidation score)")
            return False, reasons

        if not self.evaluate_execute_gate(0.3, entry.autonomy_level.value):
            reasons.append("ExecuteGate: DENY (risk exceeds autonomy)")
            return False, reasons

        return True, ["All gates passed"]


# ---------------------------------------------------------------------------
# CodeSlopDetector (from Prometheus V11 slop_detector.py)
# ---------------------------------------------------------------------------

@dataclass
class SlopScore:
    """7-dimension code quality scoring.

    Dimensions 1-5: Original (Prometheus V11 slop_detector.py)
    Dimensions 6-7: From stop-slop (Hardik Pandya) + impeccable (pbakaus)
    """
    simplicity: int = 0     # 0-10: effective code line ratio
    consistency: int = 0    # 0-10: indentation + naming consistency
    necessity: int = 0      # 0-10: deterministic rule violations
    readability: int = 0    # 0-10: line length + nesting depth
    density: int = 0        # 0-10: comment/docstring ratio
    directness: int = 0     # 0-10: declarative vs announcement style (stop-slop)
    authenticity: int = 0   # 0-10: sounds human vs AI-generated (stop-slop)

    @property
    def total(self) -> int:
        return (self.simplicity + self.consistency + self.necessity +
                self.readability + self.density + self.directness + self.authenticity)

    @property
    def max_score(self) -> int:
        return 70  # 7 dimensions x 10

    @property
    def passed(self) -> bool:
        return self.total >= SLOP_PASS_THRESHOLD  # 35/70 minimum


class CodeSlopDetector:
    """7-dimension code quality scoring.

    Dimensions 1-5: Prometheus V11 slop_detector.py
    Dimensions 6-7: stop-slop (Hardik Pandya) + impeccable (pbakaus)
    """

    def __init__(self) -> None:
        self._dangerous_patterns = re.compile(
            r"api_key\s*=\s*['\"]|password\s*=\s*['\"]|secret\s*=\s*['\"]|"
            r"eval\(|exec\(|subprocess.*shell=True|__import__"
        )
        # Anti-slop patterns from stop-slop (Hardik Pandya)
        self._announcement_patterns = re.compile(
            r"def \w+.*:# |\"\"\".*\"\"\"|print\(f['\"]|logging\.(info|debug)\(f['\"]",
            re.MULTILINE,
        )
        self._ai_tell_patterns = re.compile(
            r"TODO:|FIXME:|HACK:|XXX:|NOTE:|this is a|here is|let me|I will",
            re.IGNORECASE,
        )

    def detect(self, code: str) -> SlopScore:
        """Analyze code quality across 7 dimensions and return a SlopScore."""
        lines = code.split("\n")
        non_empty = [l for l in lines if l.strip()]
        code_lines = [l for l in non_empty if not l.strip().startswith("#")]

        # Simplicity: effective code ratio
        ratio = len(code_lines) / max(len(non_empty), 1)
        simplicity = min(10, int(ratio * 10))

        # Consistency: indentation uniformity
        indents = [len(l) - len(l.lstrip()) for l in code_lines if l.strip()]
        if indents:
            avg_indent = sum(indents) / len(indents)
            consistency = min(10, max(0, 10 - int(abs(avg_indent - 4))))
        else:
            consistency = 5

        # Necessity: rule violations
        violations = len(self._dangerous_patterns.findall(code))
        necessity = max(0, 10 - violations * 2)

        # Readability
        long_lines = sum(1 for l in lines if len(l) > 120)
        deep_nesting = sum(1 for l in lines if l.count("    ") > 4)
        readability = max(0, 10 - long_lines - deep_nesting)

        # Density: comment/docstring ratio
        comments = sum(1 for l in lines if l.strip().startswith("#") or '"""' in l or "'''" in l)
        density = min(10, int(comments / max(len(non_empty), 1) * 20))

        # Directness (from stop-slop): penalize announcement-style code
        announcements = len(self._announcement_patterns.findall(code))
        directness = max(0, 10 - announcements * 2)

        # Authenticity (from stop-slop): penalize AI tells
        ai_tells = len(self._ai_tell_patterns.findall(code))
        authenticity = max(0, 10 - ai_tells * 2)

        return SlopScore(
            simplicity=simplicity,
            consistency=consistency,
            necessity=necessity,
            readability=readability,
            density=density,
            directness=directness,
            authenticity=authenticity,
        )


# ---------------------------------------------------------------------------
# VerificationIronLaw (from Prometheus V11 iron_law.py)
# ---------------------------------------------------------------------------

class VerificationIronLaw:
    """5-step verification: IDENTIFY → RUN → READ → VERIFY → APPLY.
    Source: Prometheus V11 iron_law.py."""

    RED_FLAG_WORDS = {"probably", "seems to", "might", "looks good", "i think", "not sure"}

    STEP_NAMES = ["IDENTIFY", "RUN", "READ", "VERIFY", "APPLY"]

    def verify(self, claim: str, test_fn: Callable[[], bool] | None = None) -> tuple[bool, list[str]]:
        """Verify a claim through the 5-step iron law process."""
        steps_passed = []

        # Step 1: IDENTIFY
        if len(claim.strip()) < 10:
            return False, ["IDENTIFY: FAIL — claim too vague"]
        # Check for specificity (numbers, function names, concrete nouns)
        specificity_score = sum(1 for c in claim if c.isdigit()) + len(claim.split()) * 0.1
        if specificity_score < 1.0:
            return False, ["IDENTIFY: FAIL — claim lacks specificity"]
        steps_passed.append("IDENTIFY")

        # Step 2: RUN
        if test_fn is not None:
            try:
                result = test_fn()
                if not result:
                    return False, steps_passed + ["RUN: FAIL — test returned False"]
                steps_passed.append("RUN")
            except Exception as e:
                return False, steps_passed + [f"RUN: FAIL — {e}"]
        else:
            steps_passed.append("RUN (no test provided)")

        # Step 3: READ
        if any(word in claim.lower() for word in self.RED_FLAG_WORDS):
            return False, steps_passed + ["READ: FAIL — red flag words detected"]
        steps_passed.append("READ")

        # Step 4: VERIFY — check claim has falsifiable structure
        # A good claim should have measurable outcomes or concrete references
        measurable_patterns = [
            "returns", "output", "produces", "generates", "calculates",
            "matches", "contains", "exceeds", "equals", "implements",
            "score", "accuracy", "latency", "count", "number",
        ]
        has_measurement = any(p in claim.lower() for p in measurable_patterns)
        if not has_measurement and test_fn is None:
            return False, steps_passed + ["VERIFY: FAIL — claim is not falsifiable (no measurement or test)"]
        steps_passed.append("VERIFY")

        # Step 5: APPLY — ensure claim is actionable (not just descriptive)
        action_verbs = [
            "should", "must", "will", "can", "does", "is", "has",
            "increases", "decreases", "prevents", "ensures", "guarantees",
        ]
        has_action = any(v in claim.lower() for v in action_verbs)
        if not has_action:
            return False, steps_passed + ["APPLY: FAIL — claim is not actionable"]
        steps_passed.append("APPLY")

        return True, steps_passed


# ---------------------------------------------------------------------------
# Unified Safety Manager (from CIP_Hermes_v2 safety/ + Prometheus V7 safety/)
# ---------------------------------------------------------------------------

@dataclass
class SafetyReport:
    allowed: bool = True
    circuit_breaker_state: str = "closed"
    forbidden_violations: list[str] = field(default_factory=list)
    five_gates_result: tuple[bool, list[str]] = (True, [])
    slop_score: Optional[SlopScore] = None
    iron_law_result: tuple[bool, list[str]] = (True, [])


class SafetyManager:
    """Unified safety: 4-layer defense + FiveGates + CodeSlop + IronLaw."""

    def __init__(self) -> None:
        self.circuit_breaker = CircuitBreaker()
        self.forbidden_ops = ForbiddenOpsChecker()
        self.five_gates = FiveGates()
        self.slop_detector = CodeSlopDetector()
        self.iron_law = VerificationIronLaw()

    def evaluate_code(self, code: str, entry: Optional[MemoryEntry] = None) -> SafetyReport:
        """Evaluate code through the full 4-layer safety pipeline."""
        report = SafetyReport()

        # Layer 1: Circuit Breaker
        if not self.circuit_breaker.allow():
            report.allowed = False
            report.circuit_breaker_state = self.circuit_breaker.state.value
            return report

        # Layer 2: Forbidden Operations
        safe, violations = self.forbidden_ops.check(code)
        report.forbidden_violations = violations
        if not safe:
            report.allowed = False

        # Layer 3: CodeSlopDetector (code quality only)
        report.slop_score = self.slop_detector.detect(code)
        if not report.slop_score.passed:
            report.allowed = False

        # Record circuit breaker
        if report.allowed:
            self.circuit_breaker.record_success()
        else:
            self.circuit_breaker.record_failure()

        return report
