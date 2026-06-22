"""Prometheus X V2 — Anti-Evolution Detector

4-step detection to prevent evolutionary regression.
Source: mimo-self-evolution-system.md — "反进化检测四步法"

Steps: (1) Dedup pre-check (2) Insight check (3) Application check (4) Consecutive improvement check
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class PathologyType(Enum):
    DUPLICATE = "duplicate"         # Same knowledge repeated
    NO_INSIGHT = "no_insight"       # Knowledge without actionable insight
    NO_APPLICATION = "no_application"  # Never used after creation
    NO_IMPROVEMENT = "no_improvement"  # No consecutive improvement
    REWARD_CHEATING = "reward_cheating"  # Gaming the fitness function
    CATASTROPHIC_FORGETTING = "catastrophic_forgetting"  # Fixing A breaks B


@dataclass
class PathologyFinding:
    pathology: PathologyType
    severity: str  # "low", "medium", "high"
    evidence: str
    recommendation: str


class AntiEvolutionDetector:
    """4-step detection to prevent evolutionary regression.

    Source: mimo-self-evolution-system.md

    Step 1: Dedup pre-check — detect duplicate knowledge
    Step 2: Insight check — verify knowledge has actionable insight
    Step 3: Application check — verify knowledge was actually used
    Step 4: Consecutive improvement check — verify fitness is improving
    """

    def __init__(self):
        self._findings: list[PathologyFinding] = []
        self._fitness_history: list[float] = []

    def detect(
        self,
        knowledge_texts: list[str] = None,
        knowledge_applied: dict[str, bool] = None,
        fitness_history: list[float] = None,
    ) -> list[PathologyFinding]:
        """Run all 4 detection steps."""
        findings = []

        # Step 1: Dedup pre-check
        if knowledge_texts:
            findings.extend(self._check_duplicates(knowledge_texts))

        # Step 2: Insight check
        if knowledge_texts:
            findings.extend(self._check_insights(knowledge_texts))

        # Step 3: Application check
        if knowledge_applied:
            findings.extend(self._check_application(knowledge_applied))

        # Step 4: Consecutive improvement check
        if fitness_history:
            self._fitness_history = fitness_history
            findings.extend(self._check_improvement(fitness_history))

        self._findings.extend(findings)
        return findings

    def _check_duplicates(self, texts: list[str]) -> list[PathologyFinding]:
        """Step 1: Detect duplicate knowledge."""
        findings = []
        seen = {}
        for i, text in enumerate(texts):
            normalized = text.lower().strip()
            if normalized in seen:
                findings.append(PathologyFinding(
                    pathology=PathologyType.DUPLICATE,
                    severity="medium",
                    evidence=f"Duplicate of entry {seen[normalized]}: '{text[:50]}...'",
                    recommendation="Remove duplicate and consolidate.",
                ))
            else:
                seen[normalized] = i
        return findings

    def _check_insights(self, texts: list[str]) -> list[PathologyFinding]:
        """Step 2: Verify knowledge has actionable insight."""
        findings = []
        for i, text in enumerate(texts):
            # Check for actionable verbs
            action_verbs = {"implement", "use", "add", "remove", "fix", "optimize",
                            "measure", "verify", "test", "deploy", "monitor"}
            has_action = any(v in text.lower() for v in action_verbs)
            if not has_action and len(text) > 20:
                findings.append(PathologyFinding(
                    pathology=PathologyType.NO_INSIGHT,
                    severity="low",
                    evidence=f"Entry {i} lacks actionable insight: '{text[:50]}...'",
                    recommendation="Add actionable verbs or mark as reference-only.",
                ))
        return findings

    def _check_application(self, applied: dict[str, bool]) -> list[PathologyFinding]:
        """Step 3: Verify knowledge was actually used."""
        findings = []
        unused = [k for k, v in applied.items() if not v]
        if len(unused) > len(applied) * 0.5:
            findings.append(PathologyFinding(
                pathology=PathologyType.NO_APPLICATION,
                severity="high",
                evidence=f"{len(unused)}/{len(applied)} knowledge items never applied",
                recommendation="Review knowledge relevance or improve retrieval.",
            ))
        return findings

    def _check_improvement(self, fitness_history: list[float]) -> list[PathologyFinding]:
        """Step 4: Verify consecutive improvement."""
        findings = []
        if len(fitness_history) < 5:
            return findings

        # Check for stagnation (no improvement in last 5 entries)
        recent = fitness_history[-5:]
        if max(recent) - min(recent) < 0.01:
            findings.append(PathologyFinding(
                pathology=PathologyType.NO_IMPROVEMENT,
                severity="medium",
                evidence=f"Fitness stagnated: {recent[-3:]}",
                recommendation="Consider strategy change or exploration.",
            ))

        # Check for catastrophic decline
        if len(fitness_history) >= 3:
            if fitness_history[-1] < fitness_history[-3] * 0.5:
                findings.append(PathologyFinding(
                    pathology=PathologyType.CATASTROPHIC_FORGETTING,
                    severity="high",
                    evidence=f"Fitness dropped from {fitness_history[-3]:.3f} to {fitness_history[-1]:.3f}",
                    recommendation="Immediate rollback to previous checkpoint.",
                ))

        return findings

    def summary(self) -> dict:
        total = len(self._findings)
        by_type = {}
        for f in self._findings:
            by_type[f.pathology.value] = by_type.get(f.pathology.value, 0) + 1
        return {"total_findings": total, "by_type": by_type}
