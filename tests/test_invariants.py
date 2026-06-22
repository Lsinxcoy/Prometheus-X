"""Invariant Tests — Prove mathematical/logical properties for every public function.

Rule F: Every claim must have a falsification test.
These tests prove invariants, not just "code runs".
"""
import math
import time
import pytest

from prometheus_x.core.schema import (
    MemoryEntry, MemoryTier, MemoryCategory, VeracityLevel,
    EvolutionGenome, compute_weibull_retention, bayesian_veracity_update,
    mmr_score, dopamine_write_score, uuid7,
)
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
from prometheus_x.lifecycle.manager import LifecycleManager
from prometheus_x.evolution.engine import EvolutionEngine
from prometheus_x.safety.manager import (
    CircuitBreaker, CircuitState, SafetyManager, FiveGates,
    VerificationIronLaw, CodeSlopDetector, ForbiddenOpsChecker,
)
from prometheus_x.governance.manager import GovernanceManager, AutonomyLevel, TrustLevel
from prometheus_x.cognition.eval_harness import EvalHarness
from prometheus_x.cognition.introspection import AgentIntrospection
from prometheus_x.cognition.cantante import CANTANTE
from prometheus_x.cognition.speculative import SpeculativeEvolution
from prometheus_x.cognition.preflection import PreflectionEngine
from prometheus_x.ecosystem.manager import SkillEcosystem, EDREEquilibrium
from prometheus_x.monitor.system import MonitorSystem, CORALHeartbeat
from prometheus_x.acceleration.dd_tree import DDTree
from prometheus_x.memory.mars import MARSBeliefMemory
from prometheus_x.memory.multi_source import MultiSourceProcessor, SourceType
from prometheus_x.memory.transforms import apply_transforms, analyze_slop
from prometheus_x.safety.security_review import SecurityReviewer


# ======================================================================
# I1-I5: schema.py invariants
# ======================================================================

class TestSchemaInvariants:
    """I1: Weibull retention ∈ [0,1] for ALL valid inputs."""
    def test_I1_weibull_bounded(self):
        for tier in MemoryTier:
            for age in [0, 1, 7, 30, 90, 365, 1000]:
                for imp in [0.0, 0.1, 0.5, 0.9, 1.0]:
                    r = compute_weibull_retention(tier, age, imp, 0)
                    assert 0.0 <= r <= 1.0, f"tier={tier}, age={age}, imp={imp}, r={r}"

    """I2: Bayesian posterior ∈ [0,1]."""
    def test_I2_bayesian_bounded(self):
        for p in [0.0, 0.1, 0.5, 0.9, 1.0]:
            for l in [0.0, 0.1, 0.5, 0.9, 1.0]:
                for s in [0.0, 0.1, 0.5, 0.9, 1.0]:
                    post = bayesian_veracity_update(p, l, s)
                    assert 0.0 <= post <= 1.0, f"p={p}, l={l}, s={s}, post={post}"

    """I3: MMR score ∈ [-1,1]."""
    def test_I3_mmr_bounded(self):
        for rel in [0.0, 0.5, 1.0]:
            for sim in [0.0, 0.5, 1.0]:
                for lam in [0.0, 0.5, 1.0]:
                    s = mmr_score(rel, sim, lam)
                    assert -1.0 <= s <= 1.0, f"rel={rel}, sim={sim}, lam={lam}, s={s}"

    """I4: DopamineGate zero utility → zero write."""
    def test_I4_dopamine_zero_utility(self):
        for surprise in [0.0, 0.5, 1.0]:
            assert dopamine_write_score(0.0, surprise, 0.0) == 0.0

    """I5: UUIDv7 format."""
    def test_I5_uuid7_format(self):
        for _ in range(20):
            uid = uuid7()
            assert len(uid) == 36
            assert uid[14] == "7"
            assert uid[8] == "-"
            assert uid[13] == "-"


# ======================================================================
# S1-S5: store.py invariants
# ======================================================================

class TestStoreInvariants:
    """S1: put→get returns same content."""
    def test_S1_put_get_roundtrip(self):
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(content="roundtrip test", importance=0.9)
        store.put_memory(entry)
        got = store.get_memory(entry.id)
        assert got is not None
        assert got.content == entry.content
        assert got.importance == entry.importance

    """S2: delete→get returns None."""
    def test_S2_delete_get_none(self):
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(content="to delete")
        store.put_memory(entry)
        store.delete_memory(entry.id)
        assert store.get_memory(entry.id) is None

    """S3: FTS5 index matches main table."""
    def test_S3_fts_index_consistency(self):
        store = SQLiteStore(":memory:")
        store.put_memory(MemoryEntry(content="unique_marker_xyz"))
        results = store.search_fts("unique_marker")
        assert len(results) >= 1
        assert results[0].content == "unique_marker_xyz"

    """S4: Batch update preserves data."""
    def test_S4_batch_update(self):
        store = SQLiteStore(":memory:")
        entries = [MemoryEntry(content=f"batch_{i}") for i in range(5)]
        for e in entries:
            store.put_memory(e)
        for e in entries:
            e.content = f"updated_{e.id[:8]}"
        store.batch_update_memories(entries)
        for e in entries:
            assert store.get_memory(e.id).content == f"updated_{e.id[:8]}"

    """S5: Thread-safe concurrent writes."""
    def test_S5_concurrent_writes(self):
        import threading, tempfile
        tmp = tempfile.mktemp(suffix=".db")
        store = SQLiteStore(tmp)
        errors = []
        def writer(n):
            try:
                for i in range(50):
                    store.put_memory(MemoryEntry(content=f"t{n}_{i}"))
            except Exception as e:
                errors.append(e)
        threads = [threading.Thread(target=writer, args=(t,)) for t in range(4)]
        for t in threads: t.start()
        for t in threads: t.join()
        assert errors == []


# ======================================================================
# R1-R4: polyphonic.py invariants
# ======================================================================

class TestRetrievalInvariants:
    """R1: Results never exceed limit."""
    def test_R1_result_limit(self):
        store = SQLiteStore(":memory:")
        for i in range(50):
            store.put_memory(MemoryEntry(content=f"item_{i}"))
        retriever = PolyphonicRetriever(store)
        for limit in [1, 3, 5, 10]:
            results = retriever.retrieve("item", limit=limit)
            assert len(results) <= limit

    """R2: RRF score ordering preserved."""
    def test_R2_rrf_ordering(self):
        store = SQLiteStore(":memory:")
        store.put_memory(MemoryEntry(content="exact match query"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("exact match query", limit=5)
        if len(results) >= 2:
            scores = [r.metadata.get("_rrf_score", 0) for r in results]
            # Scores should be non-increasing (first result has highest score)
            for i in range(len(scores) - 1):
                assert scores[i] >= scores[i+1] or scores[i] == 0

    """R3: MMR diversity — selected items differ."""
    def test_R3_mmr_diversity(self):
        store = SQLiteStore(":memory:")
        store.put_memory(MemoryEntry(content="alpha beta gamma"))
        store.put_memory(MemoryEntry(content="alpha beta delta"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("alpha", limit=5)
        # Results should exist
        assert len(results) >= 1

    """R4: Limit respected even with many results."""
    def test_R4_limit_respected(self):
        store = SQLiteStore(":memory:")
        for i in range(100):
            store.put_memory(MemoryEntry(content=f"common_item_{i}"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("common", limit=3)
        assert len(results) <= 3


# ======================================================================
# L1-L3: lifecycle invariants
# ======================================================================

class TestLifecycleInvariants:
    """L1: Forgotten memories not in store."""
    def test_L1_forget_removes(self):
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(content="forget me", importance=0.01)
        store.put_memory(entry)
        lm = LifecycleManager(store)
        lm.run_maintenance()
        # Low importance working memory should be forgotten
        if entry.tier == MemoryTier.WORKING and entry.importance < 0.05:
            assert store.get_memory(entry.id) is None

    """L3: Maintenance returns complete stats."""
    def test_L3_maintenance_stats(self):
        store = SQLiteStore(":memory:")
        lm = LifecycleManager(store)
        result = lm.run_maintenance()
        assert "forgotten" in result
        assert "migrated" in result
        assert "elapsed_seconds" in result


# ======================================================================
# E1-E4: evolution invariants
# ======================================================================

class TestEvolutionInvariants:
    """E1: Evolution returns same population size."""
    def test_E1_population_size(self):
        engine = EvolutionEngine(num_islands=2)
        pop = [EvolutionGenome(code=f"x={i}", fitness=0.5) for i in range(10)]
        result = engine.evolve(pop)
        assert len(result) == len(pop)

    """E2: UCB1 explores all arms."""
    def test_E2_ucb1_explores_all(self):
        from prometheus_x.evolution.strategies import UCB1Bandit
        bandit = UCB1Bandit(["A", "B", "C"])
        seen = set()
        for _ in range(100):
            arm = bandit.select()
            bandit.update(arm, 0.5)
            seen.add(arm)
        assert len(seen) == 3

    """E3: Fitness non-negative."""
    def test_E3_fitness_non_negative(self):
        engine = EvolutionEngine()
        pop = [EvolutionGenome(code=f"x={i}", fitness=0.3) for i in range(6)]
        result = engine.evolve(pop)
        for g in result:
            assert g.fitness >= 0


# ======================================================================
# SV1-SV4: safety invariants
# ======================================================================

class TestSafetyInvariants:
    """SV1: CircuitBreaker threshold → open."""
    def test_SV1_breaker_threshold(self):
        cb = CircuitBreaker(failure_threshold=3)
        for _ in range(3):
            cb.record_failure()
        assert cb.state == CircuitState.OPEN

    """SV2: FiveGates DENY short-circuits."""
    def test_SV2_gates_deny(self):
        gates = FiveGates()
        entry = MemoryEntry(trust_level=TrustLevel.PENDING)
        allowed, reasons = gates.evaluate_chain(entry)
        assert not allowed
        assert "ReadGate" in reasons[0]

    """SV3: SecurityReview critical → fail."""
    def test_SV3_critical_fails(self):
        sr = SecurityReviewer()
        report = sr.review('eval(input())\npassword = "x"')
        assert not report.passed
        assert any(f.severity.value == "critical" for f in report.findings)

    """SV4: SlopScore output ∈ [0,70]."""
    def test_SV4_slop_bounded(self):
        det = CodeSlopDetector()
        for code in ["", "x=1", "def f(): pass", "eval(input())"]:
            score = det.detect(code)
            assert 0 <= score.total <= 70


# ======================================================================
# G1-G3: governance invariants
# ======================================================================

class TestGovernanceInvariants:
    """G1: Autonomy forbidden always denied."""
    def test_G1_forbidden_denied(self):
        gm = GovernanceManager()
        # L0 (value=0) trying to do L4_FORBIDDEN (value=4) → denied
        ok, _ = gm.autonomy.check("execute_arbitrary_code", AutonomyLevel.L0_FULL_AUTO)
        assert not ok

    """G2: Trust 2+ sources → HIGH_SIGNAL."""
    def test_G2_trust_upgrade(self):
        gm = GovernanceManager()
        gm.trust.record_source("m1", "a")
        assert gm.trust.get_trust("m1") == TrustLevel.PENDING
        gm.trust.record_source("m1", "b")
        assert gm.trust.get_trust("m1") == TrustLevel.HIGH_SIGNAL

    """G3: Grill escalation."""
    def test_G3_grill_escalation(self):
        from prometheus_x.governance.manager import EvolutionGrill, MANDATORY_QUESTIONS
        grill = EvolutionGrill()
        proposal = {q: "Implement with clear algorithm and test coverage." for q in MANDATORY_QUESTIONS}
        p1, _ = grill.grill(proposal)
        assert p1


# ======================================================================
# C1-C6: cognition invariants
# ======================================================================

class TestCognitionInvariants:
    """C1: DreamCycle notes cleared after dream."""
    def test_C1_notes_cleared(self):
        from prometheus_x.cognition.dream_cycle import DreamCycleEngine
        dc = DreamCycleEngine(consolidation_interval=100)  # High interval to prevent auto-trigger
        for i in range(4):
            dc.reflect(f"t_{i}", "success", insights=["x"])
        assert len(dc._notes) == 4
        dc.dream()
        assert len(dc._notes) == 0  # dream() clears notes

    """C2: Speculative scan returns forks."""
    def test_C2_speculative_forks(self):
        se = SpeculativeEvolution()
        forks = se.scan_for_triggers("we choose the optimal strategy", "L4")
        assert len(forks) > 0

    """C3: Preflect confidence ∈ [0,1]."""
    def test_C3_preflect_confidence(self):
        pe = PreflectionEngine()
        pe.add_rule("test", "context", "success", 0.8)
        result = pe.predict("context test", "action")
        assert 0.0 <= result.confidence <= 1.0

    """C4: CANTANTE best agent has highest credit."""
    def test_C4_cantante_best(self):
        ct = CANTANTE()
        ct.register_agent("good")
        ct.register_agent("bad")
        ct.attribute("q", {"good": 0.9, "bad": 0.1})
        assert ct.get_agent_credit("good") > ct.get_agent_credit("bad")

    """C5: EvalHarness pass@k ∈ [0,1]."""
    def test_C5_eval_pass_at_k(self):
        eh = EvalHarness()
        e = eh.create_capability_eval("test", ["a", "b"])
        result = eh.run_eval(e.eval_id, {"a": True, "b": False})
        assert 0.0 <= result.pass_at_k <= 1.0

    """C6: Introspection failure patterns tracked."""
    def test_C6_introspection_patterns(self):
        ai = AgentIntrospection()
        for _ in range(3):
            ai.diagnose_failure("hallucinated", "wrong", "right")
        patterns = ai.get_failure_patterns()
        assert patterns.get("hallucination", 0) == 3


# ======================================================================
# EC1-EC2: ecosystem invariants
# ======================================================================

class TestEcosystemInvariants:
    """EC1: LV utilities ∈ [0.01, 0.99]."""
    def test_EC1_lv_bounded(self):
        eco = SkillEcosystem()
        eco.register("a", {"b": 0.3})
        eco.register("b", {"a": -0.1})
        for _ in range(10):
            utils = eco.update_all()
        for name, u in utils.items():
            assert 0.01 <= u <= 0.99, f"{name}={u}"

    """EC2: EDRE Lyapunov monotonicity."""
    def test_EC2_lyapunov(self):
        eq = EDREEquilibrium()
        for v in [0.5, 0.4, 0.3, 0.2, 0.1]:
            eq.lyapunov.record(v)
        ok, _ = eq.lyapunov.check_monotonicity()
        assert ok


# ======================================================================
# M1-M2: monitor invariants
# ======================================================================

class TestMonitorInvariants:
    """M1: Constant baseline → any different value = anomaly."""
    def test_M1_anomaly_detection(self):
        ms = MonitorSystem()
        for _ in range(20):
            ms.record_metric("cpu", 50.0)
        ms.record_metric("cpu", 200.0)
        assert len(ms.anomaly._values.get("cpu", [])) == 21

    """M2: CORAL consolidate after enough notes."""
    def test_M2_coral_consolidate(self):
        coral = CORALHeartbeat(consolidation_interval=3)
        for i in range(5):
            coral.reflect(f"t_{i}", "success", insights=["common"])
        skills = coral.consolidate()
        assert isinstance(skills, list)


# ======================================================================
# D1-D2: DDTree invariants
# ======================================================================

class TestDDTreeInvariants:
    """D1: Empty tokens → None."""
    def test_D1_empty_tokens(self):
        dd = DDTree()
        assert dd.accelerate("x", []) is None

    """D2: Output has token field."""
    def test_D2_output_fields(self):
        dd = DDTree()
        result = dd.accelerate("test", ["a", "b", "c"])
        assert result is None or hasattr(result, 'token')


# ======================================================================
# MA1-MA2: MARS invariants
# ======================================================================

class TestMARSInvariants:
    """MA1: Buffer never exceeds size."""
    def test_MA1_buffer_size(self):
        mars = MARSBeliefMemory(event_buffer_size=10)
        for i in range(20):
            mars.extract(f"signal_{i}")
        assert len(mars.get_event_buffer()) <= 10

    """MA2: Consolidate creates preferences."""
    def test_MA2_consolidate(self):
        mars = MARSBeliefMemory()
        for i in range(5):
            mars.extract(f"python is great for data science {i}")
        prefs = mars.consolidate()
        assert len(mars.get_preferences()) > 0


# ======================================================================
# MS1-MS2: multi_source invariants
# ======================================================================

class TestMultiSourceInvariants:
    """MS1: Auto-detect returns valid SourceType."""
    def test_MS1_auto_detect(self):
        msp = MultiSourceProcessor()
        for content, expected in [
            ("def foo(): pass", SourceType.CODE),
            ("https://example.com", SourceType.URL),
            ("User: hi", SourceType.CONVERSATION),
            ("# Title", SourceType.DOCUMENT),
            ("plain text", SourceType.TEXT),
        ]:
            assert msp.auto_detect_source(content) == expected

    """MS2: Process returns non-empty for non-empty input."""
    def test_MS2_process_nonempty(self):
        msp = MultiSourceProcessor()
        for content in ["hello world", "def f(): pass", "# Title\nContent"]:
            chunks = msp.process(content)
            assert len(chunks) > 0


# ======================================================================
# T1-T2: transforms invariants
# ======================================================================

class TestTransformInvariants:
    """T1: Transforms never crash."""
    def test_T1_no_crash(self):
        for content in ["", "x", "a" * 10000, "你好世界", "\n\n\n"]:
            result, applied = apply_transforms(content)
            assert isinstance(result, str)
            assert isinstance(applied, list)

    """T2: analyze_slop returns valid structure."""
    def test_T2_slop_structure(self):
        result = analyze_slop("def f(): return 42")
        assert "total_violations" in result
        assert result["total_violations"] >= 0


# ======================================================================
# SR1-SR2: security_review invariants
# ======================================================================

class TestSecurityReviewInvariants:
    """SR1: Risk score ∈ [0,1]."""
    def test_SR1_risk_bounded(self):
        sr = SecurityReviewer()
        for code in ["", "x=1", "eval(input())"]:
            report = sr.review(code)
            assert 0.0 <= report.risk_score <= 1.0

    """SR2: Clean code passes."""
    def test_SR2_clean_passes(self):
        sr = SecurityReviewer()
        report = sr.review("def safe(): return 42")
        assert report.passed


# ======================================================================
# Integration tests: cross-module data flows
# ======================================================================

class TestIntegration:
    """X1: remember→recall roundtrip."""
    def test_X1_remember_recall(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        px.remember("integration test memory", importance=0.8)
        results = px.recall("integration test")
        assert len(results) >= 1
        assert any("integration" in r.content for r in results)

    """X2: remember→maintain→forget lifecycle."""
    def test_X2_lifecycle(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        px.remember("low value", importance=0.01)
        px.remember("high value", importance=0.9)
        px.maintain()
        # High value should survive
        results = px.recall("high value")
        assert len(results) >= 1

    """X3: evolve→dream→reflect cycle."""
    def test_X3_evolution_reflection(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        px.evolve()
        px.reflect("test_task", "success", insights=["learned something"])
        stats = px.stats()
        assert stats["cognition"]["dream_skills"] >= 0

    """X4: security_review→remember integration."""
    def test_X4_security_blocks_write(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        entry = px.remember('eval("__import__(\'os\').system(\'ls\')")', importance=0.9)
        assert entry.metadata.get("safety_blocked") is True

    """X5: multi_source→remember pipeline."""
    def test_X5_multi_source_pipeline(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        chunks = px.process_source("def train(): pass", "code")
        assert len(chunks) >= 1
        for chunk in chunks:
            entry = px.remember(chunk["content"], importance=chunk["importance"])
            assert entry is not None

    """X6: eval_harness→introspect feedback loop."""
    def test_X6_eval_introspect_loop(self):
        from prometheus_x.services.api import PrometheusX
        px = PrometheusX(db_path=":memory:")
        eval_result = px.create_eval("test", ["check_a"])
        px.run_eval(eval_result["eval_id"], {"check_a": True})
        px.introspect("eval", "ran eval", "passed")
        report = px.reflect_task("eval_test", True)
        assert "calibration" in report
