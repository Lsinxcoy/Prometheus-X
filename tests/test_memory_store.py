"""Tests for memory/store.py — SQLiteStore CRUD, FTS5, edge cases."""
import pytest
import time

from prometheus_x.core.schema import (
    Belief,
    EdgeType,
    GraphEdge,
    MemoryCategory,
    MemoryEntry,
    MemoryTier,
    TrustLevel,
    VeracityLevel,
)
from prometheus_x.memory.store import SQLiteStore


@pytest.fixture
def store():
    return SQLiteStore(":memory:")


class TestMemoryCRUD:
    """Intent: put/get/delete work correctly."""

    def test_put_and_get(self, store):
        entry = MemoryEntry(content="hello", importance=0.8)
        store.put_memory(entry)
        got = store.get_memory(entry.id)
        assert got is not None
        assert got.content == "hello"
        assert got.importance == 0.8

    def test_count(self, store):
        store.put_memory(MemoryEntry(content="a"))
        store.put_memory(MemoryEntry(content="b"))
        assert store.count() == 2

    def test_delete(self, store):
        entry = MemoryEntry(content="x")
        store.put_memory(entry)
        store.delete_memory(entry.id)
        assert store.get_memory(entry.id) is None

    def test_get_nonexistent_returns_none(self, store):
        assert store.get_memory("nonexistent-id") is None

    def test_put_replaces_existing(self, store):
        entry = MemoryEntry(content="v1")
        store.put_memory(entry)
        entry.content = "v2"
        store.put_memory(entry)
        assert store.get_memory(entry.id).content == "v2"

    def test_get_by_tier(self, store):
        store.put_memory(MemoryEntry(content="w", tier=MemoryTier.WORKING))
        store.put_memory(MemoryEntry(content="p", tier=MemoryTier.PROCEDURAL))
        working = store.get_by_tier(MemoryTier.WORKING)
        assert len(working) == 1
        assert working[0].content == "w"

    def test_fts5_special_characters(self, store):
        """FTS5 should handle special query characters."""
        store.put_memory(MemoryEntry(content="hello world"))
        results = store.search_fts('"hello"')
        assert len(results) >= 1

    def test_delete_nonexistent_no_error(self, store):
        """Deleting a nonexistent memory should not raise."""
        store.delete_memory("nonexistent-id")

    def test_fts5_special_characters(self, store):
        """FTS5 should handle special query characters."""
        store.put_memory(MemoryEntry(content="hello world"))
        results = store.search_fts('"hello"')
        assert len(results) >= 1

    def test_batch_update_memories(self, store):
        """batch_update_memories updates multiple entries in one transaction."""
        entries = [MemoryEntry(content=f"batch_{i}") for i in range(5)]
        for e in entries:
            store.put_memory(e)
        # Modify and batch update
        for e in entries:
            e.content = f"updated_{e.id[:8]}"
        store.batch_update_memories(entries)
        # Verify all updated
        for e in entries:
            retrieved = store.get_memory(e.id)
            assert retrieved.content == f"updated_{e.id[:8]}"

    def test_log_feedback(self, store):
        """log_feedback records feedback in the database."""
        entry = MemoryEntry(content="feedback test")
        store.put_memory(entry)
        store.log_feedback(entry.id, "positive", 0.8)
        # Verify no crash and feedback is stored
        conn = store._get_conn()
        count = conn.execute("SELECT COUNT(*) FROM feedback_log WHERE memory_id=?", (entry.id,)).fetchone()[0]
        assert count == 1

    def test_invalid_enum_value_raises(self, store):
        """Rule E: Invalid enum value must raise."""
        entry = MemoryEntry(content="test")
        # Manually corrupt the tier value in a row
        conn = store._get_conn()
        conn.execute("INSERT INTO memories (id, content, category, tier) VALUES (?, ?, ?, ?)",
                      ("bad", "test", "fact", "INVALID_TIER"))
        conn.commit()
        with pytest.raises((ValueError, KeyError)):
            store.get_memory("bad")


class TestBatchUpdate:
    """Intent: batch_update_memories stores multiple entries atomically."""

    def test_batch_stores_all_entries(self, store):
        entries = [MemoryEntry(content=f"batch_{i}") for i in range(5)]
        store.batch_update_memories(entries)
        for e in entries:
            assert store.get_memory(e.id) is not None
        assert store.count() == 5

    def test_batch_empty_list(self, store):
        store.batch_update_memories([])
        assert store.count() == 0

    def test_batch_overwrites_existing(self, store):
        e = MemoryEntry(content="original")
        store.put_memory(e)
        e.content = "updated"
        store.batch_update_memories([e])
        assert store.get_memory(e.id).content == "updated"

    def test_batch_fts_searchable(self, store):
        entries = [
            MemoryEntry(content="alpha"),
            MemoryEntry(content="beta"),
            MemoryEntry(content="gamma"),
        ]
        store.batch_update_memories(entries)
        results = store.search_fts("beta")
        assert len(results) >= 1
        assert any("beta" in r.content for r in results)

    def test_batch_with_various_tiers(self, store):
        entries = [
            MemoryEntry(content="w", tier=MemoryTier.WORKING),
            MemoryEntry(content="e", tier=MemoryTier.EPISODIC),
            MemoryEntry(content="s", tier=MemoryTier.SEMANTIC),
            MemoryEntry(content="p", tier=MemoryTier.PROCEDURAL),
        ]
        store.batch_update_memories(entries)
        for tier in [MemoryTier.WORKING, MemoryTier.EPISODIC, MemoryTier.SEMANTIC, MemoryTier.PROCEDURAL]:
            items = store.get_by_tier(tier)
            assert len(items) >= 1


class TestLogFeedback:
    """Intent: feedback_log records user feedback for memories."""

    def test_log_feedback_stores(self, store):
        entry = MemoryEntry(content="feedback_target")
        store.put_memory(entry)
        store.log_feedback(entry.id, "positive", 1.0)
        conn = store._get_conn()
        rows = conn.execute("SELECT * FROM feedback_log WHERE memory_id=?", (entry.id,)).fetchall()
        assert len(rows) == 1
        assert rows[0]["feedback_type"] == "positive"
        assert rows[0]["score"] == 1.0

    def test_log_multiple_feedbacks(self, store):
        entry = MemoryEntry(content="multi_feedback")
        store.put_memory(entry)
        store.log_feedback(entry.id, "positive", 1.0)
        store.log_feedback(entry.id, "negative", -1.0)
        store.log_feedback(entry.id, "neutral", 0.0)
        conn = store._get_conn()
        rows = conn.execute("SELECT * FROM feedback_log WHERE memory_id=?", (entry.id,)).fetchall()
        assert len(rows) == 3

    def test_log_feedback_different_memories(self, store):
        e1 = MemoryEntry(content="m1")
        e2 = MemoryEntry(content="m2")
        store.put_memory(e1)
        store.put_memory(e2)
        store.log_feedback(e1.id, "positive", 1.0)
        store.log_feedback(e2.id, "negative", -1.0)
        conn = store._get_conn()
        assert conn.execute("SELECT COUNT(*) FROM feedback_log WHERE memory_id=?", (e1.id,)).fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM feedback_log WHERE memory_id=?", (e2.id,)).fetchone()[0] == 1

    def test_log_feedback_zero_score(self, store):
        entry = MemoryEntry(content="zero_score")
        store.put_memory(entry)
        store.log_feedback(entry.id, "neutral", 0.0)
        conn = store._get_conn()
        row = conn.execute("SELECT score FROM feedback_log WHERE memory_id=?", (entry.id,)).fetchone()
        assert row["score"] == 0.0
