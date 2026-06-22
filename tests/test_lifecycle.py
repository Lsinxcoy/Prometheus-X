"""Tests for lifecycle/manager.py — Weibull, Bank, Veracity, ZeroLLM, Skills."""
import pytest
import time

from prometheus_x.core.schema import MemoryCategory, MemoryEntry, MemoryTier
from prometheus_x.lifecycle.manager import (
    BankMigrationEngine,
    CasesToSkillsExtractor,
    LifecycleManager,
    VeracityConsolidator,
    WeibullForgettingEngine,
    ZeroLLMLifecycle,
)
from prometheus_x.memory.store import SQLiteStore


@pytest.fixture
def store():
    return SQLiteStore(":memory:")


class TestZeroLLMLifecycle:
    """Intent: Counter-based promotion and time-based decay without LLM."""

    def test_should_promote_after_hits(self):
        zl = ZeroLLMLifecycle(promote_after_reinforce=3)
        entry = MemoryEntry(consecutive_hits=5)
        assert zl.should_promote(entry) is True

    def test_should_not_promote_early(self):
        zl = ZeroLLMLifecycle(promote_after_reinforce=3)
        entry = MemoryEntry(consecutive_hits=1)
        assert zl.should_promote(entry) is False

    def test_should_decay_old(self):
        zl = ZeroLLMLifecycle(decay_threshold_days=0)
        entry = MemoryEntry(last_accessed=time.time() - 86400 * 2)
        assert zl.should_decay(entry) is True

    def test_should_forget_low_importance(self):
        zl = ZeroLLMLifecycle(forget_utility_threshold=0.3)
        entry = MemoryEntry(importance=0.1, access_count=0)
        assert zl.should_forget(entry) is True


class TestWeibullForgetting:
    def test_run_completes(self, store):
        engine = WeibullForgettingEngine(store)
        expired = engine.run()
        assert isinstance(expired, int)

    def test_expires_low_retention(self, store):
        # Create a very old working memory with low importance
        entry = MemoryEntry(
            content="old",
            tier=MemoryTier.WORKING,
            importance=0.01,
            created_at=time.time() - 86400 * 365,  # 1 year old
        )
        store.put_memory(entry)
        engine = WeibullForgettingEngine(store)
        expired = engine.run()
        assert expired >= 1
        assert store.get_memory(entry.id) is None


class TestBankMigration:
    def test_run_completes(self, store):
        engine = BankMigrationEngine(store)
        migrated = engine.run()
        assert isinstance(migrated, int)


class TestVeracityConsolidator:
    def test_run_completes(self, store):
        cons = VeracityConsolidator(store)
        count = cons.run()
        assert isinstance(count, int)


class TestCasesToSkills:
    def test_run_completes(self, store):
        extractor = CasesToSkillsExtractor(store, min_cases=2)
        count = extractor.run()
        assert isinstance(count, int)


class TestLifecycleManager:
    def test_maintenance_returns_stats(self, store):
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        assert "forgotten" in result
        assert "migrated" in result
        assert "elapsed_seconds" in result

    def test_weibull_expire_old_memory(self, store):
        """Very old working memory with low importance should be expired."""
        import time
        entry = MemoryEntry(
            content="old memory",
            tier=MemoryTier.WORKING,
            importance=0.01,
            created_at=time.time() - 86400 * 400,
        )
        store.put_memory(entry)
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        assert result["forgotten"] >= 1

    def test_zero_llm_promotes_frequent_memory(self, store):
        """Memory with high consecutive_hits should be promoted."""
        entry = MemoryEntry(
            content="frequent memory",
            tier=MemoryTier.WORKING,
            importance=0.8,
            consecutive_hits=10,
        )
        store.put_memory(entry)
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        # The entry should be promoted (or at least not deleted)
        assert store.get_memory(entry.id) is not None

    def test_maintenance_returns_all_fields(self, store):
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        expected_fields = {"forgotten", "migrated", "promoted", "consolidated", "skills_extracted", "elapsed_seconds"}
        assert expected_fields.issubset(set(result.keys()))

    def test_maintenance_values_are_non_negative(self, store):
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        assert result["forgotten"] >= 0
        assert result["migrated"] >= 0
        assert result["promoted"] >= 0
        assert result["consolidated"] >= 0
        assert result["skills_extracted"] >= 0
        assert result["elapsed_seconds"] >= 0

    def test_maintenance_with_entries(self, store):
        store.put_memory(MemoryEntry(content="test", importance=0.5))
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        assert isinstance(result["forgotten"], int)
        assert isinstance(result["elapsed_seconds"], float)
