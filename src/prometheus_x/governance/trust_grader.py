"""Prometheus X V2 — Trust Grading System

Three-level trust: verified > high-signal > pending.
Source: knowledge-conversion-solution.md — "存储≠信任"

Core principle: Storage ≠ Trust. Decision-making only references verified knowledge.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum


class TrustGrade(Enum):
    PENDING = "pending"           # Just stored, not yet validated
    HIGH_SIGNAL = "high_signal"   # 2+ independent sources confirm
    VERIFIED = "verified"         # Actually used and proven effective


@dataclass
class TrustGradedEntry:
    """Memory entry with explicit trust grading."""
    entry_id: str
    trust: TrustGrade = TrustGrade.PENDING
    sources: list[str] = field(default_factory=list)
    last_validation: float = 0.0
    usage_count: int = 0
    last_used: float = 0.0


class TrustGrader:
    """Grade knowledge trustworthiness.

    Source: knowledge-conversion-solution.md
    - Storage ≠ Trust
    - 3-level grading: verified > high-signal > pending
    - Decision-making only references verified knowledge
    """

    def __init__(self):
        self._entries: dict[str, TrustGradedEntry] = {}

    def grade(self, entry_id: str, source: str = "") -> TrustGrade:
        """Grade a memory entry's trust level."""
        if entry_id not in self._entries:
            self._entries[entry_id] = TrustGradedEntry(entry_id=entry_id)
        entry = self._entries[entry_id]
        if source:
            entry.sources.append(source)
        return entry.trust

    def add_source(self, entry_id: str, source: str) -> TrustGrade:
        """Add an independent source. 2+ sources → HIGH_SIGNAL."""
        if entry_id not in self._entries:
            self._entries[entry_id] = TrustGradedEntry(entry_id=entry_id)
        entry = self._entries[entry_id]
        entry.sources.append(source)
        if len(set(entry.sources)) >= 2:
            entry.trust = TrustGrade.HIGH_SIGNAL
        return entry.trust

    def mark_verified(self, entry_id: str) -> TrustGrade:
        """Mark as verified (actually used and proven effective)."""
        if entry_id not in self._entries:
            self._entries[entry_id] = TrustGradedEntry(entry_id=entry_id)
        self._entries[entry_id].trust = TrustGrade.VERIFIED
        self._entries[entry_id].last_validation = time.time()
        return TrustGrade.VERIFIED

    def record_usage(self, entry_id: str, success: bool) -> None:
        """Record that knowledge was used successfully."""
        if entry_id in self._entries:
            entry = self._entries[entry_id]
            entry.usage_count += 1
            entry.last_used = time.time()
            if success and entry.trust == TrustGrade.HIGH_SIGNAL:
                entry.trust = TrustGrade.VERIFIED

    def get_trusted(self, min_grade: TrustGrade = TrustGrade.HIGH_SIGNAL) -> list[str]:
        """Get entry IDs with trust >= min_grade."""
        grade_order = {TrustGrade.PENDING: 0, TrustGrade.HIGH_SIGNAL: 1, TrustGrade.VERIFIED: 2}
        min_val = grade_order[min_grade]
        return [
            eid for eid, entry in self._entries.items()
            if grade_order[entry.trust] >= min_val
        ]

    def summary(self) -> dict:
        counts = {g.value: 0 for g in TrustGrade}
        for entry in self._entries.values():
            counts[entry.trust.value] += 1
        return {"total": len(self._entries), "by_grade": counts}
