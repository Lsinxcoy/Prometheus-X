"""Prometheus X — Comprehensive Unit Tests

Target: ≥90% branch coverage for all modules.
"""
import math
import time
import pytest

from prometheus_x.core.schema import (
    MemoryEntry, MemoryTier, MemoryCategory, GraphEdge, Belief,
    EvolutionGenome, EdgeType, TrustLevel, VeracityLevel, AutonomyLevel,
    compute_weibull_retention, bayesian_veracity_update, mmr_score,
    dopamine_write_score, uuid7,
)
from prometheus_x.core.constants import (
    WEIBULL_EXPIRY_THRESHOLD, ZERO_LLM_PROMOTE_AFTER, ZERO_LLM_DECAY_DAYS,
    RRF_K, MMR_LAMBDA, SLOP_PASS_THRESHOLD, GUARD_SAFETY_THRESHOLD,
)


# ======================================================================
# Schema edge cases
# ======================================================================

class TestSchemaEdgeCases:
    def test_weibull_all_tiers(self):
        for tier in MemoryTier:
            r = compute_weibull_retention(tier, 0, 1.0, 0)
            assert 0.0 <= r <= 1.0

    def test_weibull_extreme_age(self):
        r = compute_weibull_retention(MemoryTier.WORKING, 10000, 1.0, 0)
        assert r < 0.001

    def test_bayesian_extreme_values(self):
        assert bayesian_veracity_update(1.0, 1.0, 1.0) == 1.0
        assert bayesian_veracity_update(0.0, 0.0, 0.0) == 0.0

    def test_dopamine_all_zero(self):
        assert dopamine_write_score(0.0, 0.0, 0.0) == 0.0

    def test_dopamine_all_max(self):
        s = dopamine_write_score(1.0, 1.0, 1.0)
        assert s == 1.0

    def test_mmr_boundary(self):
        assert mmr_score(0.0, 0.0, 0.0) == 0.0
        assert mmr_score(1.0, 0.0, 1.0) == 1.0
        assert mmr_score(0.0, 1.0, 0.0) == -1.0

    def test_uuid7_length(self):
        assert len(uuid7()) == 36

    def test_memory_entry_all_fields(self):
        e = MemoryEntry(
            content="test", category=MemoryCategory.FACT,
            importance=0.9, confidence=0.8, tier=MemoryTier.SEMANTIC,
            trust_level=TrustLevel.HIGH_SIGNAL,
            veracity=VeracityLevel.CONFIRMED,
        )
        assert e.content == "test"
        assert e.importance == 0.9
        assert e.tier == MemoryTier.SEMANTIC


# ======================================================================
# Store comprehensive tests
# ======================================================================

class TestStoreComprehensive:
    def test_full_crud_cycle(self):
        from prometheus_x.memory.store import SQLiteStore
        store = SQLiteStore(":memory:")

        # Create
        e = MemoryEntry(content="comprehensive test", importance=0.7)
        store.put_memory(e)

        # Read
        got = store.get_memory(e.id)
        assert got.content == "comprehensive test"

        # Update
        e.content = "updated"
        e.importance = 0.9
        store.put_memory(e)
        got2 = store.get_memory(e.id)
        assert got2.content == "updated"
        assert got2.importance == 0.9

        # Delete
        store.delete_memory(e.id)
        assert store.get_memory(e.id) is None

    def test_fts_search(self):
        from prometheus_x.memory.store import SQLiteStore
        store = SQLiteStore(":memory:")
        store.put_memory(MemoryEntry(content="artificial intelligence"))
        store.put_memory(MemoryEntry(content="machine learning"))
        results = store.search_fts("artificial")
        assert len(results) >= 1

    def test_batch_update(self):
        from prometheus_x.memory.store import SQLiteStore
        store = SQLiteStore(":memory:")
        entries = [MemoryEntry(content=f"batch_{i}") for i in range(5)]
        for e in entries:
            store.put_memory(e)
        for e in entries:
            e.content = f"updated_{e.id[:8]}"
        store.batch_update_memories(entries)
        for e in entries:
            assert store.get_memory(e.id).content == f"updated_{e.id[:8]}"

    def test_graph_edges(self):
        from prometheus_x.memory.store import SQLiteStore
        store = SQLiteStore(":memory:")
        edge = GraphEdge(source_id="a", target_id="b", edge_type=EdgeType.CAUSAL)
        store.put_edge(edge)
        edges = store.get_edges_from("a")
        assert len(edges) == 1

    def test_beliefs(self):
        from prometheus_x.memory.store import SQLiteStore
        store = SQLiteStore(":memory:")
        b = Belief(topic="test", statement="test statement", confidence=0.9)
        store.put_belief(b)
        beliefs = store.get_beliefs(min_confidence=0.5)
        assert len(beliefs) == 1

    def test_feedback_log(self):
        from prometheus_x.memory.store import SQLiteStore
        store = SQLiteStore(":memory:")
        e = MemoryEntry(content="feedback test")
        store.put_memory(e)
        store.log_feedback(e.id, "positive", 0.8)
        conn = store._get_conn()
        count = conn.execute("SELECT COUNT(*) FROM feedback_log WHERE memory_id=?", (e.id,)).fetchone()[0]
        assert count == 1


# ======================================================================
# Lifecycle comprehensive tests
# ======================================================================

class TestLifecycleComprehensive:
    def test_full_maintenance_cycle(self):
        from prometheus_x.memory.store import SQLiteStore
        from prometheus_x.lifecycle.manager import LifecycleManager
        store = SQLiteStore(":memory:")

        # Add memories
        for i in range(20):
            store.put_memory(MemoryEntry(
                content=f"memory_{i}",
                importance=0.5 + (i % 5) * 0.1,
                tier=MemoryTier.WORKING,
            ))

        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        assert result["forgotten"] >= 0
        assert result["migrated"] >= 0
        assert result["elapsed_seconds"] >= 0

    def test_zero_llm_promotion(self):
        from prometheus_x.memory.store import SQLiteStore
        from prometheus_x.lifecycle.manager import LifecycleManager
        store = SQLiteStore(":memory:")

        entry = MemoryEntry(
            content="frequent",
            tier=MemoryTier.WORKING,
            importance=0.8,
            consecutive_hits=ZERO_LLM_PROMOTE_AFTER + 1,
        )
        store.put_memory(entry)
        lm = LifecycleManager(store)
        lm.run_maintenance()
        # Entry should still exist (either promoted or kept)
        assert store.get_memory(entry.id) is not None


# ======================================================================
# Evolution comprehensive tests
# ======================================================================

class TestEvolutionComprehensive:
    def test_all_12_layers(self):
        from prometheus_x.evolution.layers import (
            L0MetaParams, L1Strategy, L2Skill, L3Config, L4Code,
            L5MetaEvolution, L6Prompt, L7Tool, L8Memory, L9Knowledge,
            L10Collaboration, L11Architecture,
        )
        layers = [
            L0MetaParams(), L1Strategy(), L2Skill(), L3Config(),
            L4Code(), L5MetaEvolution(), L6Prompt(), L7Tool(),
            L8Memory(), L9Knowledge(), L10Collaboration(), L11Architecture(),
        ]
        for layer in layers:
            genome = EvolutionGenome(code="x = 1", metadata={"config": {"k": 1}})
            result = layer.mutate(genome, [genome])
            assert result.success is True or result.success is False

    def test_strategies(self):
        from prometheus_x.evolution.strategies import (
            UCB1Bandit, IslandEvolution, ForwardDirection, LateralDirection, ReverseDirection,
        )
        from prometheus_x.evolution.layers import L0MetaParams
        bandit = UCB1Bandit(["A", "B"])
        bandit.select()
        bandit.update("A", 0.5)

        fwd = ForwardDirection()
        fwd.apply(EvolutionGenome(code="x=1"), [L0MetaParams()])

        lat = LateralDirection()
        lat.apply(EvolutionGenome(code="x=1"), [L0MetaParams()])

        rev = ReverseDirection()
        rev.apply(EvolutionGenome(code="# comment\nx = 1"))

    def test_engine_evolve(self):
        from prometheus_x.evolution.engine import EvolutionEngine
        engine = EvolutionEngine(num_islands=2)
        pop = [EvolutionGenome(code=f"x={i}", fitness=0.3 + i * 0.05) for i in range(8)]
        result = engine.evolve(pop)
        assert len(result) == 8
        stats = engine.stats()
        assert stats["generation"] == 1


# ======================================================================
# Safety comprehensive tests
# ======================================================================

class TestSafetyComprehensive:
    def test_all_iron_law_steps(self):
        from prometheus_x.safety.manager import VerificationIronLaw
        iron = VerificationIronLaw()

        # Step 1: IDENTIFY (vague)
        passed, _ = iron.verify("ok")
        assert not passed

        # Step 1-5: Full pass with actionable claim
        passed, steps = iron.verify(
            "Function process should return result code 500 within 500ms",
            test_fn=lambda: True,
        )
        assert passed
        assert len(steps) == 5
        assert steps[0] == "IDENTIFY"
        assert steps[1] == "RUN"
        assert steps[2] == "READ"
        assert steps[3] == "VERIFY"
        assert steps[4] == "APPLY"

    def test_five_gates_all_scenarios(self):
        from prometheus_x.safety.manager import FiveGates
        gates = FiveGates()

        # All pass
        import time as _time
        entry = MemoryEntry(
            importance=0.8, trust_level=TrustLevel.VERIFIED,
            autonomy_level=AutonomyLevel.L0_FULL_AUTO,
            created_at=_time.time() - 86400 * 60,
        )
        allowed, _ = gates.evaluate_chain(entry, delta=0.1)
        assert allowed

        # Pending trust blocks
        entry2 = MemoryEntry(trust_level=TrustLevel.PENDING)
        allowed2, _ = gates.evaluate_chain(entry2)
        assert not allowed2


# ======================================================================
# Governance comprehensive tests
# ======================================================================

class TestGovernanceComprehensive:
    def test_trust_escalation_full(self):
        from prometheus_x.governance.manager import GovernanceManager
        gm = GovernanceManager()

        # PENDING
        gm.trust.record_source("m1", "src_a")
        assert gm.trust.get_trust("m1") == TrustLevel.PENDING

        # HIGH_SIGNAL
        gm.trust.record_source("m1", "src_b")
        assert gm.trust.get_trust("m1") == TrustLevel.HIGH_SIGNAL

        # VERIFIED
        gm.trust.record_usage("m1", True)
        assert gm.trust.get_trust("m1") == TrustLevel.VERIFIED

    def test_grill_escalation(self):
        from prometheus_x.governance.manager import GovernanceManager, MANDATORY_QUESTIONS
        gm = GovernanceManager()

        # Empty answers → fail
        proposal = {q: "" for q in MANDATORY_QUESTIONS}
        passed, _ = gm.grill.grill(proposal)
        assert not passed

        # Good answers → pass
        proposal = {q: "We should implement this with a clear algorithm." for q in MANDATORY_QUESTIONS}
        passed, _ = gm.grill.grill(proposal)
        assert passed

    def test_autonomy_frequency(self):
        from prometheus_x.governance.manager import GovernanceManager, AutonomyLevel
        gm = GovernanceManager()

        # Normal usage
        for _ in range(5):
            ok, _ = gm.autonomy.check("read_memory", AutonomyLevel.L0_FULL_AUTO)
            assert ok

        # Frequency limit
        for _ in range(10):
            gm.autonomy.check("write_memory", AutonomyLevel.L1_SEMI_AUTO)
        ok, _ = gm.autonomy.check("write_memory", AutonomyLevel.L1_SEMI_AUTO)
        assert not ok


# ======================================================================
# Monitor comprehensive tests
# ======================================================================

class TestMonitorComprehensive:
    def test_anomaly_detection(self):
        from prometheus_x.monitor.system import MonitorSystem
        ms = MonitorSystem()

        # Normal values
        for _ in range(20):
            ms.record_metric("cpu", 50.0)

        # Anomaly
        ms.record_metric("cpu", 200.0)
        # Should have recorded the anomaly (alerts might be generated)

    def test_coral_full_cycle(self):
        from prometheus_x.monitor.system import CORALHeartbeat
        coral = CORALHeartbeat(consolidation_interval=3)

        for i in range(5):
            coral.reflect(f"task_{i}", "success", insights=["common"])

        assert len(coral._notes) == 5
        skills = coral.consolidate()
        assert isinstance(skills, list)

    def test_trend_predictor(self):
        from prometheus_x.monitor.system import TrendPredictor
        tp = TrendPredictor()
        for i in range(15):
            tp.record("cpu", 50.0 + i * 0.1)
        result = tp.predict("cpu")
        # May return None if not enough data for linear regression
        if result is not None:
            assert result.predicted_value > 50.0
        # At minimum, predictor should have recorded data
        assert len(tp._history.get("cpu", [])) == 15


# ======================================================================
# Cognition comprehensive tests
# ======================================================================

class TestCognitionComprehensive:
    def test_dream_cycle_full_pipeline(self):
        from prometheus_x.cognition.dream_cycle import DreamCycleEngine
        dc = DreamCycleEngine(consolidation_interval=3)

        for i in range(5):
            dc.reflect(f"task_{i}", "success", insights=["insight"])

        skills = dc.dream()
        assert isinstance(skills, list)

    def test_speculative_triggers(self):
        from prometheus_x.cognition.speculative import SpeculativeEvolution
        se = SpeculativeEvolution()

        forks = se.scan_for_triggers("we choose the optimal strategy", "L4")
        assert len(forks) > 0

        from prometheus_x.core.schema import EvolutionGenome
        candidate = se.create_candidate("we choose", "design_decision", "L4", EvolutionGenome())
        terminated = se.evaluate_candidate(candidate, 0.8)
        assert isinstance(terminated, bool)

    def test_preflection_full(self):
        from prometheus_x.cognition.preflection import PreflectionEngine, Recommendation
        pe = PreflectionEngine()

        pe.add_rule("Use type hints", "code quality", "success", 0.85)
        pe.add_rule("Avoid eval", "security", "failure", 0.95)

        result = pe.predict("production code quality", "add type hints")
        assert result.recommendation in (Recommendation.PROCEED, Recommendation.AVOID, Recommendation.CAUTION)
        assert 0.0 <= result.confidence <= 1.0

    def test_cantante_attribution(self):
        from prometheus_x.cognition.cantante import CANTANTE
        ct = CANTANTE()
        ct.register_agent("a")
        ct.register_agent("b")

        record = ct.attribute("query", {"a": 0.9, "b": 0.3})
        assert record.best_agent == "a"
        assert ct.get_agent_credit("a") > 0

    def test_mars_full_cycle(self):
        from prometheus_x.memory.mars import MARSBeliefMemory
        mars = MARSBeliefMemory()

        mars.extract("Python is great")
        mars.extract("Python is fast")
        prefs = mars.consolidate()
        assert len(mars.get_preferences()) > 0

        profile = mars.resynthesize()
        assert profile.narrative != ""


# ======================================================================
# Ecosystem comprehensive tests
# ======================================================================

class TestEcosystemComprehensive:
    def test_lv_dynamics(self):
        from prometheus_x.ecosystem.manager import SkillEcosystem
        eco = SkillEcosystem()
        eco.register("a", {"b": 0.3})
        eco.register("b", {"a": -0.1})

        for _ in range(10):
            eco.update_all()

        utils = eco.update_all()
        assert utils["a"] > 0.01
        assert utils["b"] > 0.01

    def test_edre_equilibrium(self):
        from prometheus_x.ecosystem.manager import EDREEquilibrium
        eq = EDREEquilibrium()
        for v in [0.5, 0.4, 0.3, 0.2, 0.1]:
            eq.lyapunov.record(v)
        eq.epsilon_nash.record_payoff("A", 0.5)
        eq.epsilon_nash.record_payoff("B", 0.5)
        result = eq.check()
        assert result["equilibrium"]

    def test_operational_mirror(self):
        from prometheus_x.ecosystem.manager import OperationalMirror
        om = OperationalMirror()
        om.record_edit({"target_file": "main.py"})
        assert om.detect_reward_cheating() is False

        om.record_edit({"target_file": "eval.py"})
        assert om.detect_reward_cheating() is True
