"""Final coverage push — target 90%+.
Focus on uncovered paths in existing modules.
"""
import pytest
import time
from prometheus_x.core.schema import MemoryEntry, MemoryTier, MemoryCategory

try:
    from typer.testing import CliRunner
    HAS_TYPER_TEST = True
except ImportError:
    HAS_TYPER_TEST = False


# ======================================================================
# Coverage for remaining gaps in lifecycle/manager.py
# ======================================================================

class TestLifecycleGaps:
    def test_veracity_with_similar_memories(self):
        from prometheus_x.memory.store import SQLiteStore
        from prometheus_x.lifecycle.manager import VeracityConsolidator
        store = SQLiteStore(":memory:")
        # Create two very similar memories
        e1 = MemoryEntry(content="Python is fast", tier=MemoryTier.SEMANTIC, confidence=0.8)
        e2 = MemoryEntry(content="Python is fast", tier=MemoryTier.SEMANTIC, confidence=0.6)
        store.put_memory(e1)
        store.put_memory(e2)
        cons = VeracityConsolidator(store)
        count = cons.run()
        assert isinstance(count, int)

    def test_bank_migration_with_eligible_entry(self):
        from prometheus_x.memory.store import SQLiteStore
        from prometheus_x.lifecycle.manager import BankMigrationEngine
        store = SQLiteStore(":memory:")
        e = MemoryEntry(content="migrate", tier=MemoryTier.WORKING,
                       confidence=0.9, access_count=10)
        e.created_at = time.time() - 86400 * 10
        store.put_memory(e)
        engine = BankMigrationEngine(store)
        count = engine.run()
        assert isinstance(count, int)


# ======================================================================
# Coverage for mars.py remaining paths
# ======================================================================

class TestMARSGaps:
    def test_full_cycle(self):
        from prometheus_x.memory.mars import MARSBeliefMemory
        mars = MARSBeliefMemory()
        mars.extract("signal 1")
        mars.extract("signal 2")
        mars.consolidate()
        prefs = mars.get_preferences()
        if prefs:
            mars.reinforce(prefs[0].id, 0.2)
            mars.weaken(prefs[0].id, 0.1)
        mars.forget(threshold=1.0)
        profile = mars.resynthesize()
        assert profile.narrative is not None


# ======================================================================
# Coverage for dream_cycle.py remaining paths
# ======================================================================

class TestDreamCycleGaps:
    def test_contradiction_detection(self):
        from prometheus_x.cognition.dream_cycle import DreamCycleEngine, ConsolidatedSkill
        dc = DreamCycleEngine(consolidation_interval=9999)
        s1 = ConsolidatedSkill(name="a", description="don't use eval", confidence=0.9)
        s2 = ConsolidatedSkill(name="b", description="use eval for input", confidence=0.8)
        result = dc._contradicts(s1, s2)
        assert isinstance(result, bool)

    def test_verify_with_contradictions(self):
        from prometheus_x.cognition.dream_cycle import DreamCycleEngine, ConsolidatedSkill
        dc = DreamCycleEngine(consolidation_interval=9999)
        s1 = ConsolidatedSkill(name="a", description="don't use eval", confidence=0.9)
        s2 = ConsolidatedSkill(name="b", description="use eval for input", confidence=0.8)
        result = dc._phase_verify([s1, s2])
        assert isinstance(result, bool)


# ======================================================================
# Coverage for speculat ive.py remaining paths
# ======================================================================

class TestSpeculativeGaps:
    def test_full_lifecycle(self):
        from prometheus_x.cognition.speculative import SpeculativeEvolution
        from prometheus_x.core.schema import EvolutionGenome
        se = SpeculativeEvolution()
        forks = se.scan_for_triggers("we choose the optimal", "L4")
        for f in forks:
            candidate = se.create_candidate(f.trigger, f.category, f.layer, EvolutionGenome())
            terminated = se.evaluate_candidate(candidate, 0.8)
        best = se.get_best()
        stats = se.stats()
        pending = se.get_pending()
        assert isinstance(pending, list)


# ======================================================================
# Coverage for api.py remaining paths
# ======================================================================

class TestAPIGaps:
    def test_all_methods_with_edge_cases(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")

        # recall with non-matching query
        results = px.recall("nonexistent_query_xyz")
        assert isinstance(results, list)

        # dream_consolidate with no notes
        skills = px.dream_consolidate()
        assert isinstance(skills, list)

        # evolve with default population
        pop = px.evolve()
        assert len(pop) > 0

        # introspect and reflect
        px.introspect("a", "r", "o")
        report = px.reflect_task("t", False)
        assert "failure_modes" in report

        # security review with various inputs
        px.security_review("")
        px.security_review("eval(x)")
        px.security_review("safe code")


# ======================================================================
# Coverage for http_server.py remaining paths
# ======================================================================

class TestHTTPGaps:
    def test_all_endpoints_with_data(self):
        from fastapi.testclient import TestClient
        from prometheus_x.services.http_server import create_app
        from prometheus_x.services.api import PrometheusX

        server = PrometheusX(db_path=":memory:")
        app = create_app(server)
        client = TestClient(app)

        # Write multiple memories with high importance
        for i in range(5):
            client.post("/api/v1/memory/write", json={"content": f"mem_{i}", "importance": 0.9})

        # Recall
        r = client.post("/api/v1/memory/recall", json={"query": "mem", "limit": 3})
        assert r.status_code == 200

        # Dream
        client.post("/api/v1/dream/reflect", json={"task": "t", "outcome": "success"})
        client.post("/api/v1/dream/consolidate")

        # Evolve
        client.post("/api/v1/evolve", json={"population_size": 6})

        # CANTANTE
        client.post("/api/v1/cantante/attribute", json={"query": "q", "results": {"a": 0.9, "b": 0.3}})

        # Stats
        r = client.get("/api/v1/stats")
        assert r.status_code == 200
        # Stats should return valid structure
        assert "total_memories" in r.json()


# ======================================================================
# CLI tests (cli.py: 32% → target 60%+)
# ======================================================================

@pytest.mark.skipif(not HAS_TYPER_TEST, reason="typer.testing not available")
class TestCLIRunner:
    """Test CLI commands using Typer's CliRunner."""

    def test_remember_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["remember", "test memory content", "--importance", "0.8"])
        assert result.exit_code == 0
        assert "OK" in result.output or "BLOCKED" in result.output

    def test_recall_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["recall", "test query"])
        assert result.exit_code == 0

    def test_stats_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["stats"])
        assert result.exit_code == 0

    def test_maintain_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["maintain"])
        assert result.exit_code == 0

    def test_evolve_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["evolve"])
        assert result.exit_code == 0

    def test_dream_reflect_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["dream-reflect", "test task", "--outcome", "success"])
        assert result.exit_code == 0

    def test_dream_consolidate_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["dream-consolidate"])
        assert result.exit_code == 0

    def test_preflect_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["preflect", "context", "action"])
        assert result.exit_code == 0

    def test_mars_belief_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["mars-belief", "Python is great"])
        assert result.exit_code == 0

    def test_mars_synthesize_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["mars-synthesize"])
        assert result.exit_code == 0

    def test_ecosystem_register_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["ecosystem-register", "test_skill"])
        assert result.exit_code == 0

    def test_ecosystem_update_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        result = runner.invoke(app, ["ecosystem-update"])
        assert result.exit_code == 0

    def test_forget_command(self):
        from prometheus_x.services.cli import app
        runner = CliRunner()
        # Write with high importance to bypass gate
        runner.invoke(app, ["remember", "to forget", "--importance", "0.9"])
        # Try to forget non-existent (should not crash)
        result = runner.invoke(app, ["forget", "nonexistent"])
        # Accept either success or error
        assert result.exit_code in (0, 1)
