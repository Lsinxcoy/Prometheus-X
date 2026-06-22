from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CuratorDecision(Enum):
    LEARN = "learn"        # Accept this knowledge
    REJECT = "reject"      # Reject this knowledge
    DEFER = "defer"        # Hold for more evidence


@dataclass
class CuratorVerdict:
    decision: CuratorDecision
    reason: str
    confidence: float  # 0-1, how confident in this decision
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LearningCandidate:
    content: str
    source: str
    category: str
    importance: float
    has_contradiction: bool = False
    is_short_term_observation: bool = False
    is_too_specific: bool = False
    existing_knowledge_count: int = 0


class AntiLearningCurator:
    """Hermes-inspired curator: decides what NOT to learn.
    
    "Curator = what NOT to learn is as important as what to learn."
    
    Rules:
    1. Short-term success + long-term unknown → DEFER (wait for more evidence)
    2. Contradicts existing knowledge → check veracity → REJECT if unverified
    3. Source is untrusted → REJECT
    4. Too specific (poor generalization) → REJECT
    5. Otherwise → LEARN
    """
    
    def __init__(self, trusted_sources: list[str] | None = None, specific_threshold: int = 10) -> None:
        self._trusted_sources = set(trusted_sources or [])
        self._specific_threshold = specific_threshold
        self._verdicts: list[CuratorVerdict] = []
        self._rejected_count: int = 0
        self._learned_count: int = 0
        self._deferred_count: int = 0
    
    def evaluate(self, candidate: LearningCandidate) -> CuratorVerdict:
        """Evaluate a learning candidate and return verdict."""
        # Rule 2: Contradiction without verification → REJECT
        if candidate.has_contradiction and candidate.importance < 0.8:
            verdict = CuratorVerdict(
                decision=CuratorDecision.REJECT,
                reason="Contradicts existing knowledge without high confidence",
                confidence=0.8,
                metadata={"rule": "contradiction"},
            )
            self._record_verdict(verdict)
            return verdict
        
        # Rule 3: Untrusted source → REJECT
        if self._trusted_sources and candidate.source not in self._trusted_sources:
            verdict = CuratorVerdict(
                decision=CuratorDecision.REJECT,
                reason=f"Source '{candidate.source}' is not in trusted list",
                confidence=0.7,
                metadata={"rule": "untrusted_source"},
            )
            self._record_verdict(verdict)
            return verdict
        
        # Rule 4: Too specific → REJECT
        if candidate.is_too_specific:
            verdict = CuratorVerdict(
                decision=CuratorDecision.REJECT,
                reason="Too specific, poor generalization potential",
                confidence=0.6,
                metadata={"rule": "too_specific"},
            )
            self._record_verdict(verdict)
            return verdict
        
        # Rule 1: Short-term observation → DEFER
        if candidate.is_short_term_observation:
            verdict = CuratorVerdict(
                decision=CuratorDecision.DEFER,
                reason="Short-term observation, needs more evidence before learning",
                confidence=0.6,
                metadata={"rule": "short_term"},
            )
            self._record_verdict(verdict)
            return verdict
        
        # Rule 5: Default → LEARN
        verdict = CuratorVerdict(
            decision=CuratorDecision.LEARN,
            reason="Passed all filters",
            confidence=0.9,
            metadata={"rule": "default_accept"},
        )
        self._record_verdict(verdict)
        return verdict
    
    def should_learn(self, content: str, source: str = "", category: str = "fact", importance: float = 0.5, has_contradiction: bool = False, is_short_term: bool = False, is_too_specific: bool = False) -> CuratorVerdict:
        """Simplified API: returns LEARN/REJECT/DEFER verdict."""
        candidate = LearningCandidate(
            content=content,
            source=source,
            category=category,
            importance=importance,
            has_contradiction=has_contradiction,
            is_short_term_observation=is_short_term,
            is_too_specific=is_too_specific,
        )
        return self.evaluate(candidate)
    
    def get_rejected(self) -> list[CuratorVerdict]:
        """Return all rejected verdicts."""
        return [v for v in self._verdicts if v.decision == CuratorDecision.REJECT]
    
    def get_deferred(self) -> list[CuratorVerdict]:
        """Return all deferred verdicts."""
        return [v for v in self._verdicts if v.decision == CuratorDecision.DEFER]
    
    def summary(self) -> dict[str, Any]:
        return {
            "total_evaluated": len(self._verdicts),
            "learned": self._learned_count,
            "rejected": self._rejected_count,
            "deferred": self._deferred_count,
            "rejection_rate": self._rejected_count / max(len(self._verdicts), 1),
        }
    
    def _record_verdict(self, verdict: CuratorVerdict) -> None:
        self._verdicts.append(verdict)
        if verdict.decision == CuratorDecision.LEARN:
            self._learned_count += 1
        elif verdict.decision == CuratorDecision.REJECT:
            self._rejected_count += 1
        elif verdict.decision == CuratorDecision.DEFER:
            self._deferred_count += 1
