"""Prometheus X — Lifecycle Manager

4-engine lifecycle: Weibull forgetting + Bank migration + Veracity consolidation + ZeroLLM.
Sources: MnemosyneV3 lifecycle/manager.py + Prometheus V8/V11 + CIP_Hermes_v2 memory/.
"""

from __future__ import annotations

import sqlite3
import time

from prometheus_x.core.constants import (
    WEIBULL_EXPIRY_THRESHOLD,
    ZERO_LLM_DECAY_DAYS,
    ZERO_LLM_PROMOTE_AFTER,
)

# Fallback for ZERO_LLM_FORGET_UTILITY in case of import issues
try:
    from prometheus_x.core.constants import ZERO_LLM_FORGET_UTILITY
except ImportError:
    ZERO_LLM_FORGET_UTILITY = 0.3
from prometheus_x.core.schema import (
    MemoryCategory,
    MemoryEntry,
    MemoryTier,
    VeracityLevel,
    WEIBULL_PARAMS,
    bayesian_veracity_update,
    compute_weibull_retention,
)
from prometheus_x.memory.store import SQLiteStore


# Bank migration thresholds (from MnemosyneV3 lifecycle/manager.py:153-208)
BANK_MIGRATION_THRESHOLDS = {
    MemoryTier.WORKING: (0.5, 2, 1),       # → Episodic
    MemoryTier.EPISODIC: (0.7, 3, 3),      # → Semantic
    MemoryTier.SEMANTIC: (0.8, 5, 7),      # → Procedural
    MemoryTier.PROCEDURAL: (0.9, 10, 30),  # → Archive
}


class WeibullForgettingEngine:
    """Batch Weibull retention computation and auto-expiration.
    Source: MnemosyneV3 lifecycle/manager.py:19-55."""

    def __init__(self, store: SQLiteStore) -> None:
        self._store = store
        self.expired_count = 0

    def run(self) -> int:
        """Compute retention for all memories, expire those below threshold."""
        now = time.time()
        expired = 0

        for tier in MemoryTier:
            entries = self._store.get_by_tier(tier, limit=10000)
            for entry in entries:
                age_days = (now - entry.created_at) / 86400.0
                retention = compute_weibull_retention(
                    tier, age_days, entry.importance, entry.consecutive_hits
                )
                # Procedural memories are never auto-expired
                if retention < WEIBULL_EXPIRY_THRESHOLD and tier != MemoryTier.PROCEDURAL:
                    self._log_forgetting(entry, retention)
                    self._store.delete_memory(entry.id)
                    expired += 1

        self.expired_count += expired
        return expired

    def _log_forgetting(self, entry: MemoryEntry, retention: float) -> None:
        conn = self._store._get_conn()
        conn.execute(
            "INSERT INTO forget_log (memory_id, reason, tier_at_forget, retention_at_forget, timestamp) "
            "VALUES (?, ?, ?, ?, ?)",
            (entry.id, "weibull_retention_below_threshold", entry.tier.value, retention, time.time()),
        )
        conn.commit()


class BankMigrationEngine:
    """4-layer bank auto-migration with tier-specific Weibull params.
    Source: MnemosyneV3 lifecycle/manager.py:153-208."""

    def __init__(self, store: SQLiteStore) -> None:
        self._store = store
        self.migration_count = 0

    def run(self) -> int:
        """Migrate memories upward based on confidence, access, and age thresholds."""
        now = time.time()
        migrated = 0
        tier_order = [MemoryTier.WORKING, MemoryTier.EPISODIC, MemoryTier.SEMANTIC, MemoryTier.PROCEDURAL]

        for i in range(len(tier_order) - 1):
            current_tier = tier_order[i]
            next_tier = tier_order[i + 1]
            min_conf, min_access, min_age_days = BANK_MIGRATION_THRESHOLDS[current_tier]

            entries = self._store.get_by_tier(current_tier, limit=10000)
            for entry in entries:
                age_days = (now - entry.created_at) / 86400.0
                if (entry.confidence >= min_conf
                        and entry.access_count >= min_access
                        and age_days >= min_age_days):
                    # Migrate: switch tier and Weibull params
                    entry.tier = next_tier
                    lam, k, _ = WEIBULL_PARAMS[next_tier]
                    entry.weibull_lambda = lam
                    entry.weibull_k = k
                    entry.last_tier_migration = now
                    self._store.put_memory(entry)
                    migrated += 1

        self.migration_count += migrated
        return migrated


class VeracityConsolidator:
    """Bayesian confidence merge for conflicting memories.
    Source: MnemosyneV3 lifecycle/manager.py:58-151."""

    def __init__(self, store: SQLiteStore) -> None:
        self._store = store
        self.consolidated_count = 0

    def run(self) -> int:
        """Merge memories with high semantic similarity using Bayesian update."""
        now = time.time()
        consolidated = 0
        deleted_ids: set[str] = set()

        for tier in [MemoryTier.SEMANTIC, MemoryTier.PROCEDURAL]:
            entries = self._store.get_by_tier(tier, limit=5000)
            for i, entry_a in enumerate(entries):
                if entry_a.id in deleted_ids:
                    continue
                if entry_a.veracity == VeracityLevel.CONFLICTED:
                    continue
                for entry_b in entries[i + 1:]:
                    if entry_b.id in deleted_ids:
                        continue
                    if self._is_similar(entry_a, entry_b):
                        new_confidence = bayesian_veracity_update(
                            entry_a.confidence, entry_b.confidence, 0.8,
                        )
                        entry_a.confidence = new_confidence
                        entry_a.source_memory_ids.append(entry_b.id)
                        if new_confidence >= 0.95:
                            entry_a.veracity = VeracityLevel.HIGH_CONFIDENCE
                        elif new_confidence >= 0.85:
                            entry_a.veracity = VeracityLevel.CONFIRMED
                        self._store.put_memory(entry_a)
                        self._store.delete_memory(entry_b.id)
                        deleted_ids.add(entry_b.id)
                        consolidated += 1
                        break

        self.consolidated_count += consolidated
        return consolidated

    def _is_similar(self, a: MemoryEntry, b: MemoryEntry) -> bool:
        """Check semantic similarity via embedding cosine > 0.95."""
        if a.embedding and b.embedding:
            import numpy as np
            va = np.array(a.embedding, dtype=np.float32)
            vb = np.array(b.embedding, dtype=np.float32)
            cos = float(np.dot(va, vb) / (np.linalg.norm(va) * np.linalg.norm(vb) + 1e-8))
            return cos > 0.95
        return False


class ZeroLLMLifecycle:
    """Counter+timestamp based lifecycle decisions — zero LLM calls.
    Source: Prometheus V11 zero_llm_lifecycle.py."""

    def __init__(
        self,
        promote_after_reinforce: int = ZERO_LLM_PROMOTE_AFTER,
        decay_threshold_days: int = ZERO_LLM_DECAY_DAYS,
        forget_utility_threshold: float = ZERO_LLM_FORGET_UTILITY,
    ) -> None:
        self._promote_after = promote_after_reinforce
        self._decay_days = decay_threshold_days
        self._forget_threshold = forget_utility_threshold

    def should_promote(self, entry: MemoryEntry) -> bool:
        """Determine if a memory should be promoted to the next tier."""
        return entry.consecutive_hits >= self._promote_after

    def should_decay(self, entry: MemoryEntry) -> bool:
        """Determine if a memory should be marked for decay."""
        days_since_access = (time.time() - entry.last_accessed) / 86400.0
        return days_since_access > self._decay_days

    def should_forget(self, entry: MemoryEntry) -> bool:
        """Determine if a memory is a candidate for forgetting."""
        return entry.importance < self._forget_threshold and entry.access_count == 0


class CasesToSkillsExtractor:
    """Auto-extract Procedural Skills from successful cases.
    Source: MnemosyneV3 agent/experience.py:54-64."""

    def __init__(self, store: SQLiteStore, min_cases: int = 3) -> None:
        self._store = store
        self._min_cases = min_cases

    def run(self) -> int:
        """Find task types with ≥ min_cases successful cases, extract skill."""
        conn = self._store._get_conn()
        rows = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM memories "
            "WHERE category='case' AND confidence > 0.7 "
            "GROUP BY category HAVING cnt >= ?",
            (self._min_cases,),
        ).fetchall()
        extracted = 0
        for row in rows:
            # Get successful cases for this type
            cases = conn.execute(
                "SELECT * FROM memories WHERE category='case' AND confidence > 0.7 "
                "ORDER BY created_at DESC LIMIT ?",
                (self._min_cases * 2,),
            ).fetchall()
            if len(cases) >= self._min_cases:
                self._create_skill_from_cases(cases)
                extracted += 1
        return extracted

    def _create_skill_from_cases(self, cases: list[sqlite3.Row]) -> None:
        """Create a Procedural skill from successful cases."""
        contents = [dict(c)["content"] for c in cases]
        skill = MemoryEntry(
            content=f"Skill from {len(cases)} cases: {'; '.join(contents[:3])}",
            category=MemoryCategory.SKILL,
            tier=MemoryTier.PROCEDURAL,
            importance=0.8,
            confidence=0.7,
            tags=["auto_extracted", "procedural"],
            metadata={"source_case_ids": [dict(c)["id"] for c in cases]},
        )
        self._store.put_memory(skill)


class LifecycleManager:
    """Unified lifecycle orchestrator — runs all 4 engines + ZeroLLM + Skills.
    Source: MnemosyneV3 lifecycle/manager.py run_maintenance()."""

    def __init__(self, store: SQLiteStore) -> None:
        self._store = store
        self.forgetting = WeibullForgettingEngine(store)
        self.migration = BankMigrationEngine(store)
        self.consolidation = VeracityConsolidator(store)
        self.zero_llm = ZeroLLMLifecycle()
        self.skill_extractor = CasesToSkillsExtractor(store)

    def run_maintenance(self) -> dict:
        """Run full lifecycle maintenance cycle.

        Integrates ZeroLLMLifecycle for counter-based decisions:
        - should_promote: reinforce_count >= threshold → promote tier
        - should_decay: time since last access > threshold → mark for decay
        - should_forget: importance < threshold + no access → forget candidate
        """
        start = time.time()

        # Phase 1: Weibull forgetting (biological decay)
        forgotten = self.forgetting.run()

        # Phase 2: ZeroLLM decisions (counter-based, no LLM)
        zero_llm_promoted = 0
        zero_llm_forgotten = 0
        for tier in [MemoryTier.WORKING, MemoryTier.EPISODIC, MemoryTier.SEMANTIC]:
            entries = self._store.get_by_tier(tier, limit=500)
            for entry in entries:
                if self.zero_llm.should_promote(entry):
                    # Promote to next tier
                    tier_order = [MemoryTier.WORKING, MemoryTier.EPISODIC,
                                  MemoryTier.SEMANTIC, MemoryTier.PROCEDURAL]
                    idx = tier_order.index(tier) if tier in tier_order else -1
                    if 0 <= idx < len(tier_order) - 1:
                        entry.tier = tier_order[idx + 1]
                        self._store.put_memory(entry)
                        zero_llm_promoted += 1
                elif self.zero_llm.should_forget(entry):
                    self._store.delete_memory(entry.id)
                    zero_llm_forgotten += 1

        # Phase 3: Bank migration
        migrated = self.migration.run()

        # Phase 4: Veracity consolidation
        consolidated = self.consolidation.run()

        # Phase 5: Cases → Skills extraction
        skills = self.skill_extractor.run()

        elapsed = time.time() - start
        return {
            "forgotten": forgotten + zero_llm_forgotten,
            "migrated": migrated,
            "promoted": zero_llm_promoted,
            "consolidated": consolidated,
            "skills_extracted": skills,
            "elapsed_seconds": round(elapsed, 3),
        }
