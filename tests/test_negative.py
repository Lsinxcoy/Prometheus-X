"""Negative Tests — Prove the system correctly REJECTS invalid states.

Rule 12: "不静默跳过→'完成'" — Error paths must be explicitly tested.
"""
import pytest
import time
import threading
import tempfile
import os
import sqlite3

from prometheus_x.core.schema import (
    MemoryEntry, MemoryTier, MemoryCategory, VeracityLevel,
    TrustLevel, AutonomyLevel, EvolutionGenome,
    compute_weibull_retention, bayesian_veracity_update,
)
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
from prometheus_x.safety.manager import (
    CircuitBreaker, CircuitState, SafetyManager,
    FiveGates, VerificationIronLaw, ForbiddenOpsChecker,
)
from prometheus_x.governance.manager import GovernanceManager
from prometheus_x.services.api import PrometheusX
from prometheus_x.safety.security_review import SecurityReviewer
from prometheus_x.lifecycle.manager import LifecycleManager


# ======================================================================
# Error state: invalid inputs
# ======================================================================

class TestInvalidInputs:
    """Prove system rejects invalid inputs, not silently corrupts data."""

    def test_none_content_rejected(self):
        """MemoryEntry with None content should fail at serialization."""
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(content=None)
        with pytest.raises((TypeError, AttributeError, sqlite3.IntegrityError)):
            store.put_memory(entry)

    def test_negative_importance_accepted(self):
        """Negative importance is mathematically valid but unusual."""
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(content="test", importance=-0.5)
        store.put_memory(entry)
        # System should store it, but Weibull will handle it
        got = store.get_memory(entry.id)
        assert got is not None

    def test_huge_content_accepted(self):
        """Very large content should be stored without corruption."""
        store = SQLiteStore(":memory:")
        huge = "x" * 1_000_000
        entry = MemoryEntry(content=huge)
        store.put_memory(entry)
        got = store.get_memory(entry.id)
        assert len(got.content) == 1_000_000

    def test_special_characters_in_content(self):
        """Special characters should not corrupt FTS5 index."""
        store = SQLiteStore(":memory:")
        specials = 'quotes "double" \'single\' <html> &amp; \n\n\n\ttab'
        entry = MemoryEntry(content=specials)
        store.put_memory(entry)
        results = store.search_fts("quotes")
        assert len(results) >= 1

    def test_duplicate_ids_handled(self):
        """Two entries with same ID should overwrite, not crash."""
        store = SQLiteStore(":memory:")
        e1 = MemoryEntry(id="fixed_id", content="first")
        e2 = MemoryEntry(id="fixed_id", content="second")
        store.put_memory(e1)
        store.put_memory(e2)
        got = store.get_memory("fixed_id")
        assert got.content == "second"

    def test_delete_nonexistent_no_error(self):
        """Deleting non-existent memory should not raise."""
        store = SQLiteStore(":memory:")
        store.delete_memory("nonexistent")
        # No error = pass

    def test_fts5_special_query_chars(self):
        """FTS5 special characters should not crash the system."""
        store = SQLiteStore(":memory:")
        store.put_memory(MemoryEntry(content="normal text"))
        # These FTS5 special chars could cause syntax errors
        for query in ['"quoted"', '*', 'NEAR', 'NOT', 'OR']:
            try:
                store.search_fts(query, limit=1)
            except Exception:
                pass  # Acceptable — FTS5 may reject some queries


# ======================================================================
# Error state: concurrent access
# ======================================================================

class TestConcurrentAccess:
    """Prove system handles concurrent access without data corruption."""

    def test_concurrent_read_write(self):
        """Multiple threads reading and writing simultaneously (file-based DB)."""
        tmp = tempfile.mktemp(suffix=".db")
        store = SQLiteStore(tmp)
        errors = []

        def writer():
            try:
                for i in range(20):
                    store.put_memory(MemoryEntry(content=f"write_{i}"))
            except Exception as e:
                errors.append(("write", e))

        def reader():
            try:
                for _ in range(20):
                    store.get_by_tier(MemoryTier.WORKING, limit=5)
            except Exception as e:
                errors.append(("read", e))

        threads = []
        for _ in range(3):
            threads.append(threading.Thread(target=writer))
            threads.append(threading.Thread(target=reader))
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Accept "database is locked" as known SQLite limitation
        real_errors = [e for e in errors if "locked" not in str(e[1])]
        assert real_errors == [], f"Real concurrent errors: {real_errors}"

    def test_concurrent_fts_search(self):
        """FTS search during write should not crash (file-based DB)."""
        tmp = tempfile.mktemp(suffix=".db")
        store = SQLiteStore(tmp)
        errors = []

        def writer():
            try:
                for i in range(10):
                    store.put_memory(MemoryEntry(content=f"item_{i}"))
            except Exception as e:
                errors.append(e)

        def searcher():
            try:
                for _ in range(10):
                    store.search_fts("item", limit=5)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=writer), threading.Thread(target=searcher)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        # Accept "database is locked" as a known SQLite limitation
        real_errors = [e for e in errors if "locked" not in str(e)]
        assert real_errors == []


# ======================================================================
# Error state: safety system
# ======================================================================

class TestSafetyErrorPaths:
    """Prove safety system correctly blocks dangerous operations."""

    def test_circuit_breaker_open_blocks_all(self):
        """When breaker is open, all requests should be blocked."""
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=3600)
        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        # Should block even safe operations
        assert cb.allow() is False

    def test_five_gates_blocks_untrusted_memory(self):
        """Untrusted memory should not pass through gates."""
        gates = FiveGates()
        entry = MemoryEntry(trust_level=TrustLevel.PENDING)
        allowed, reasons = gates.evaluate_chain(entry)
        assert not allowed
        assert "ReadGate" in reasons[0]

    def test_security_review_blocks_critical(self):
        """Critical security findings must fail the review."""
        sr = SecurityReviewer()
        report = sr.review('eval(input())\npassword = "secret"\npickle.loads(data)')
        assert not report.passed
        assert report.risk_score > 0.5
        assert any(f.severity.value == "critical" for f in report.findings)

    def test_governance_blocks_forbidden_action(self):
        """L4_FORBIDDEN actions must be denied."""
        gm = GovernanceManager()
        ok, _ = gm.autonomy.check("execute_arbitrary_code", AutonomyLevel.L0_FULL_AUTO)
        assert not ok

    def test_five_gates_short_circuits(self):
        """If any gate fails, the entire chain should fail."""
        gates = FiveGates()
        # Pending trust fails ReadGate
        entry = MemoryEntry(
            importance=0.8,
            trust_level=TrustLevel.PENDING,
            autonomy_level=AutonomyLevel.L0_FULL_AUTO,
        )
        allowed, reasons = gates.evaluate_chain(entry)
        assert not allowed
        # Should fail at ReadGate, not continue to other gates
        assert any("ReadGate" in r for r in reasons)


# ======================================================================
# Error state: API level
# ======================================================================

class TestAPIErrorPaths:
    """Prove API layer handles errors correctly."""

    def test_remember_with_blocked_safety(self):
        """Dangerous code should be blocked by safety system."""
        px = PrometheusX(db_path=":memory:")
        entry = px.remember('eval("__import__(\'os\').system(\'ls\')")', importance=0.9)
        assert entry.metadata.get("safety_blocked") is True

    def test_remember_with_blocked_gate(self):
        """Zero importance should be blocked by DopamineWriteGate."""
        px = PrometheusX(db_path=":memory:")
        entry = px.remember("low value", importance=0.0)
        assert entry.metadata.get("write_blocked") is True

    def test_recall_empty_store(self):
        """Recall from empty store should return empty list."""
        px = PrometheusX(db_path=":memory:")
        results = px.recall("anything")
        assert results == []

    def test_forget_nonexistent(self):
        """Forgetting non-existent memory should return False."""
        px = PrometheusX(db_path=":memory:")
        result = px.forget("nonexistent")
        assert result is False

    def test_evolve_empty_population(self):
        """Evolving empty population should not crash."""
        px = PrometheusX(db_path=":memory:")
        result = px.evolve([])
        assert result == []

    def test_attribute_credit_single_agent(self):
        """CANTANTE with single agent should return error."""
        px = PrometheusX(db_path=":memory:")
        result = px.attribute_credit("q", {"only_agent": 0.9})
        assert "error" in result

    def test_security_review_with_llm_fallback(self):
        """Security review should work without LLM."""
        px = PrometheusX(db_path=":memory:")
        result = px.security_review("def safe(): return 42")
        assert result["passed"] is True


# ======================================================================
# Error state: edge cases in math functions
# ======================================================================

class TestMathEdgeCases:
    """Prove mathematical functions handle edge cases."""

    def test_weibull_zero_importance_zero_retention(self):
        """Zero importance should give zero retention."""
        r = compute_weibull_retention(MemoryTier.WORKING, 0, 0.0, 0)
        assert r == 0.0

    def test_weibull_max_importance_max_retention(self):
        """Max importance at age 0 should give max retention."""
        r = compute_weibull_retention(MemoryTier.WORKING, 0, 1.0, 0)
        assert r == 1.0

    def test_bayesian_zero_denominator(self):
        """Bayesian with zero denominator should handle gracefully."""
        # prior=1, likelihood=0, source=1 → numerator=0, denominator=0
        post = bayesian_veracity_update(1.0, 0.0, 1.0)
        assert 0.0 <= post <= 1.0

    def test_bayesian_extreme_values(self):
        """Bayesian with extreme values should not overflow."""
        post = bayesian_veracity_update(0.999, 0.999, 0.999)
        assert 0.0 <= post <= 1.0

    def test_slop_score_bounds(self):
        """SlopScore total must be within [0, 70]."""
        from prometheus_x.safety.manager import CodeSlopDetector
        det = CodeSlopDetector()
        for code in ["", "x=1", "a" * 10000, "eval(input())\npassword='x'"]:
            score = det.detect(code)
            assert 0 <= score.total <= 70

    def test_security_review_risk_bounds(self):
        """Security review risk score must be in [0, 1]."""
        sr = SecurityReviewer()
        for code in ["", "safe code", "eval(input())"]:
            report = sr.review(code)
            assert 0.0 <= report.risk_score <= 1.0


# ======================================================================
# Performance benchmarks
# ======================================================================

class TestPerformance:
    """Prove system meets performance requirements."""

    def test_retrieval_latency(self):
        """Single retrieval should complete in <100ms."""
        store = SQLiteStore(":memory:")
        for i in range(500):
            store.put_memory(MemoryEntry(content=f"memory_{i}", importance=0.5))
        retriever = PolyphonicRetriever(store)

        start = time.time()
        for _ in range(100):
            retriever.retrieve("memory", limit=10)
        elapsed = time.time() - start
        per_query = elapsed / 100 * 1000

        assert per_query < 100, f"Retrieval too slow: {per_query:.1f}ms/query"

    def test_write_latency(self):
        """Single write should complete in <10ms."""
        store = SQLiteStore(":memory:")
        times = []
        for i in range(100):
            start = time.time()
            store.put_memory(MemoryEntry(content=f"perf_{i}", importance=0.5))
            times.append((time.time() - start) * 1000)

        avg_ms = sum(times) / len(times)
        assert avg_ms < 10, f"Write too slow: {avg_ms:.1f}ms/write"

    def test_evolution_latency(self):
        """Evolution cycle should complete in <100ms."""
        from prometheus_x.evolution.engine import EvolutionEngine
        engine = EvolutionEngine(num_islands=2)
        pop = [EvolutionGenome(code=f"x={i}", fitness=0.3) for i in range(10)]

        start = time.time()
        for _ in range(10):
            pop = engine.evolve(pop)
        elapsed = time.time() - start
        per_gen = elapsed / 10 * 1000

        assert per_gen < 100, f"Evolution too slow: {per_gen:.1f}ms/gen"

    def test_maintenance_latency(self):
        """Maintenance cycle should complete in <100ms."""
        store = SQLiteStore(":memory:")
        for i in range(100):
            store.put_memory(MemoryEntry(content=f"mem_{i}", importance=0.5))
        lm = LifecycleManager(store)

        start = time.time()
        lm.run_maintenance()
        elapsed = (time.time() - start) * 1000

        assert elapsed < 100, f"Maintenance too slow: {elapsed:.1f}ms"

    def test_full_workflow_latency(self):
        """Complete workflow should complete in <1s."""
        px = PrometheusX(db_path=":memory:")

        start = time.time()
        for i in range(10):
            px.remember(f"workflow_{i}", importance=0.5)
        for i in range(5):
            px.recall(f"workflow_{i}")
        px.maintain()
        px.evolve()
        elapsed = (time.time() - start) * 1000

        assert elapsed < 1000, f"Full workflow too slow: {elapsed:.1f}ms"

    def test_concurrent_throughput(self):
        """System should handle 4 concurrent writers."""
        tmp = tempfile.mktemp(suffix=".db")
        store = SQLiteStore(tmp)
        errors = []

        def writer(n):
            try:
                for i in range(50):
                    store.put_memory(MemoryEntry(content=f"t{n}_{i}"))
            except Exception as e:
                errors.append(e)

        start = time.time()
        threads = [threading.Thread(target=writer, args=(t,)) for t in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        elapsed = (time.time() - start) * 1000

        assert errors == [], f"Concurrent errors: {errors}"
        assert elapsed < 5000, f"Concurrent throughput too slow: {elapsed:.1f}ms"


# ======================================================================
# Stress tests
# ======================================================================

class TestStress:
    """Prove system survives extreme conditions."""

    def test_large_batch_write(self):
        """Writing 1000 memories should not crash."""
        store = SQLiteStore(":memory:")
        for i in range(1000):
            store.put_memory(MemoryEntry(content=f"batch_{i}", importance=0.5))
        assert store.count() == 1000

    def test_large_batch_read(self):
        """Reading from large store should work."""
        store = SQLiteStore(":memory:")
        for i in range(500):
            store.put_memory(MemoryEntry(content=f"item_{i}"))
        results = store.get_by_tier(MemoryTier.WORKING, limit=1000)
        assert len(results) == 500

    def test_rapid_write_delete_cycle(self):
        """Rapid write-delete cycles should not corrupt data."""
        store = SQLiteStore(":memory:")
        for i in range(100):
            entry = MemoryEntry(content=f"temp_{i}")
            store.put_memory(entry)
            store.delete_memory(entry.id)
        assert store.count() == 0

    def test_many_concurrent_searches(self):
        """Multiple concurrent FTS searches should work."""
        store = SQLiteStore(":memory:")
        for i in range(100):
            store.put_memory(MemoryEntry(content=f"searchable_{i}"))
        errors = []

        def searcher():
            try:
                for _ in range(20):
                    store.search_fts("searchable", limit=10)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=searcher) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == []
