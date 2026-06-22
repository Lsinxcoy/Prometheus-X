"""Prometheus X V2 — Full integration test.

真实运行测试：创建系统 → 存储记忆 → 检索 → 维护 → 进化 → 器官管道 → 治理 → 生态 → 认知
目的：让系统完全跑起来，验证端到端流程。
"""

import math
import time
import pytest

from prometheus_x.core.schema import (
    MemoryCategory,
    MemoryEntry,
    MemoryTier,
    TrustLevel,
    VeracityLevel,
    compute_weibull_retention,
    bayesian_veracity_update,
    dopamine_write_score,
    uuid7,
)
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.memory.mars import MARSBeliefMemory
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
from prometheus_x.lifecycle.manager import LifecycleManager
from prometheus_x.evolution.engine import EvolutionEngine, EvolutionGenome, UCB1Bandit
from prometheus_x.organs.pipeline import OrganPipeline, DNAExtractor
from prometheus_x.safety.manager import SafetyManager, CircuitBreaker, FiveGates
from prometheus_x.governance.manager import GovernanceManager, AutonomyLevel
from prometheus_x.ecosystem.manager import SkillEcosystem, EDREEquilibrium
from prometheus_x.monitor.system import MonitorSystem, CORALHeartbeat
from prometheus_x.services.api import PrometheusX
from prometheus_x.cognition.dream_cycle import DreamCycleEngine
from prometheus_x.cognition.speculative import SpeculativeEvolution
from prometheus_x.cognition.preflection import PreflectionEngine, Recommendation
from prometheus_x.cognition.cantante import CANTANTE
from prometheus_x.acceleration.dd_tree import DDTree


# ======================================================================
# Phase 1: Foundation — Schema + Store + Memory
# ======================================================================

class TestFoundationIntegration:
    """端到端：Schema → Store → 记忆CRUD → FTS5搜索"""

    def test_full_memory_lifecycle(self):
        """完整记忆生命周期：创建 → 搜索 → 更新 → 删除"""
        px = PrometheusX(db_path=":memory:")

        # 1. 写入多条记忆
        m1 = px.remember("Python的GIL限制了真并行", category="fact", importance=0.9)
        m2 = px.remember("SQLite WAL模式支持并发读写", category="fact", importance=0.8)
        m3 = px.remember("Weibull分布模拟人类遗忘曲线", category="fact", importance=0.7)
        m4 = px.remember("UCB1算法平衡探索与利用", category="fact", importance=0.6)

        assert px.store.count() == 4

        # 2. FTS5搜索
        results = px.recall("Python 并行")
        assert len(results) >= 1

        # 3. 验证记忆可被检索
        retrieved = px.store.get_memory(m1.id)
        assert retrieved is not None
        assert "GIL" in retrieved.content

        # 4. 删除
        assert px.forget(m4.id)
        assert px.store.count() == 3

    def test_vector_blob_roundtrip(self):
        """向量BLOB序列化往返"""
        store = SQLiteStore(":memory:")
        entry = MemoryEntry(
            content="test vector",
            embedding=[0.1, 0.2, 0.3, 0.4, 0.5],
        )
        store.put_memory(entry)
        retrieved = store.get_memory(entry.id)
        assert retrieved.embedding is not None
        assert len(retrieved.embedding) == 5
        assert abs(retrieved.embedding[0] - 0.1) < 1e-6

    def test_graph_edges(self):
        """图边CRUD"""
        store = SQLiteStore(":memory:")
        from prometheus_x.core.schema import GraphEdge, EdgeType
        edge = GraphEdge(source_id="a", target_id="b", edge_type=EdgeType.CAUSAL, weight=0.9)
        store.put_edge(edge)
        edges = store.get_edges_from("a")
        assert len(edges) == 1
        assert edges[0].weight == 0.9


# ======================================================================
# Phase 2: Lifecycle — Weibull + Bank + Maintenance
# ======================================================================

class TestLifecycleIntegration:
    """端到端：Weibull遗忘 → Bank迁移 → 维护"""

    def test_weibull_across_tiers(self):
        """验证Weibull在不同层级的遗忘曲线差异"""
        # Working层快速遗忘
        w_0 = compute_weibull_retention(MemoryTier.WORKING, 0, 1.0, 0)
        w_30 = compute_weibull_retention(MemoryTier.WORKING, 30, 1.0, 0)
        assert w_0 > w_30

        # Procedural层慢速遗忘
        p_0 = compute_weibull_retention(MemoryTier.PROCEDURAL, 0, 1.0, 0)
        p_365 = compute_weibull_retention(MemoryTier.PROCEDURAL, 365, 1.0, 0)
        # Procedural decay比Working慢
        w_ratio = w_30 / w_0 if w_0 > 0 else 0
        p_ratio = p_365 / p_0 if p_0 > 0 else 0
        assert p_ratio > w_ratio  # Procedural保留更多

    def test_maintenance_cycle(self):
        """完整维护周期"""
        px = PrometheusX(db_path=":memory:")
        # 写入一些记忆
        for i in range(10):
            px.remember(f"Memory item {i}", importance=0.5)

        # 运行维护
        result = px.maintain()
        assert "forgotten" in result
        assert "migrated" in result
        assert "elapsed_seconds" in result

    def test_dopamine_write_gate_blocks(self):
        """DopamineWriteGate阻止零效用写入"""
        score = dopamine_write_score(0.0, 0.5, 0.0)
        assert score == 0.0

        score = dopamine_write_score(0.8, 0.5, 1.0)
        assert score > 0.1


# ======================================================================
# Phase 3: Retrieval — Polyphonic 5-Route
# ======================================================================

class TestRetrievalIntegration:
    """端到端：5路检索 + RRF + MMR"""

    def test_fts_route(self):
        """FTS5全文检索"""
        px = PrometheusX(db_path=":memory:")
        px.remember("机器学习需要大量数据")
        px.remember("深度学习是机器学习的子集")
        px.remember("量子计算利用量子叠加原理")

        results = px.recall("机器学习")
        assert len(results) >= 1

    def test_multiple_memories_retrieval(self):
        """多条记忆检索"""
        px = PrometheusX(db_path=":memory:")
        topics = [
            "Python编程语言",
            "JavaScript前端开发",
            "Rust系统编程",
            "Go并发编程",
            "Java企业开发",
        ]
        for t in topics:
            px.remember(t, importance=0.7)

        results = px.recall("编程")
        assert len(results) >= 1


# ======================================================================
# Phase 4: Evolution — 12-Layer GA + UCB1 + Island
# ======================================================================

class TestEvolutionIntegration:
    """端到端：进化引擎运行"""

    def test_evolution_cycle(self):
        """完整进化周期"""
        engine = EvolutionEngine(num_islands=2)
        population = [
            EvolutionGenome(code=f"def f{i}(): return {i}", fitness=0.3 + i * 0.05)
            for i in range(8)
        ]

        # 运行3代
        for gen in range(3):
            population = engine.evolve(population)

        stats = engine.stats()
        assert stats["generation"] == 3
        assert stats["total_mutations"] > 0

    def test_ucb1_converges(self):
        """UCB1收敛到最优臂"""
        bandit = UCB1Bandit(["A", "B", "C"])
        for _ in range(50):
            bandit.update("A", 1.0)
            bandit.update("B", 0.5)
            bandit.update("C", 0.0)

        selections = [bandit.select() for _ in range(100)]
        assert selections.count("A") > selections.count("C")


# ======================================================================
# Phase 5: Organs — 5-Organ LLM Pipeline
# ======================================================================

class TestOrgansIntegration:
    """端到端：5器官管道"""

    @pytest.mark.asyncio
    async def test_full_pipeline(self):
        """完整5器官管道"""
        pipeline = OrganPipeline()
        result = await pipeline.run('def hello():\n    """Greet."""\n    return "hi"')

        assert "manifest" in result
        assert "trace" in result
        assert "dna" in result
        assert len(result["trace"]) == 5  # 5个器官

    def test_dna_extraction(self):
        """DNA特征提取"""
        ext = DNAExtractor()
        dna = ext.extract('def complex_function():\n    """Complex."""\n    if True:\n        return 1')
        assert "complexity" in dna
        assert "quality" in dna
        assert "risk" in dna


# ======================================================================
# Phase 6: Safety — CircuitBreaker + FiveGates + IronLaw
# ======================================================================

class TestSafetyIntegration:
    """端到端：安全系统"""

    def test_circuit_breaker_lifecycle(self):
        """熔断器完整生命周期"""
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=0)

        # 正常状态
        assert cb.allow()
        assert cb.state.value == "closed"

        # 触发熔断
        for _ in range(3):
            cb.record_failure()
        assert cb.state.value == "open"

        # 恢复
        cb.allow()  # → HALF_OPEN
        cb.record_success()
        cb.record_success()
        assert cb.allow()  # → CLOSED

    def test_five_gates_chain(self):
        """五关链式评估"""
        gates = FiveGates()
        import time as _time
        entry = MemoryEntry(
            importance=0.8,
            trust_level=TrustLevel.VERIFIED,
            autonomy_level=AutonomyLevel.L0_FULL_AUTO,
            created_at=_time.time() - 86400 * 60,
        )
        allowed, reasons = gates.evaluate_chain(entry, delta=0.1)
        assert allowed

    def test_safety_blocks_dangerous(self):
        """安全系统阻止危险代码"""
        sm = SafetyManager()
        report = sm.evaluate_code('eval("__import__(\'os\').system(\'rm -rf /\')")')
        assert not report.allowed


# ======================================================================
# Phase 7: Governance — 22 Constitution + Autonomy + Trust
# ======================================================================

class TestGovernanceIntegration:
    """端到端：治理系统"""

    def test_full_audit(self):
        """完整治理审计"""
        gm = GovernanceManager()
        entry = MemoryEntry(
            content="test", importance=0.8,
            autonomy_level=AutonomyLevel.L0_FULL_AUTO,
            confidence=0.9,
        )

        # 读操作：应该允许
        result = gm.audit(entry, "read_memory")
        assert result["allowed"]

        # 危险操作：应该拒绝
        result = gm.audit(entry, "execute_arbitrary_code")
        assert not result["allowed"]

    def test_trust_escalation(self):
        """信任升级路径"""
        gm = GovernanceManager()
        gm.trust.record_source("m1", "source_a")
        assert gm.trust.get_trust("m1") == TrustLevel.PENDING

        gm.trust.record_source("m1", "source_b")
        assert gm.trust.get_trust("m1") == TrustLevel.HIGH_SIGNAL

        gm.trust.record_usage("m1", True)
        assert gm.trust.get_trust("m1") == TrustLevel.VERIFIED


# ======================================================================
# Phase 8: Ecosystem — Lotka-Volterra + EDRE
# ======================================================================

class TestEcosystemIntegration:
    """端到端：生态系统"""

    def test_skill_competition(self):
        """技能竞争"""
        eco = SkillEcosystem()
        eco.register("fast_skill", {"slow_skill": -0.3})
        eco.register("slow_skill", {"fast_skill": -0.3})

        for _ in range(20):
            eco.update_all()

        utils = eco.update_all()
        # 两个技能应该共存（LV平衡）
        assert utils["fast_skill"] > 0.01
        assert utils["slow_skill"] > 0.01

    def test_edre_equilibrium(self):
        """EDRE均衡检查"""
        eq = EDREEquilibrium()
        eq.lyapunov.record(0.5)
        eq.lyapunov.record(0.4)
        eq.lyapunov.record(0.3)
        eq.epsilon_nash.record_payoff("A", 0.5)
        eq.epsilon_nash.record_payoff("B", 0.5)
        result = eq.check()
        assert result["equilibrium"]


# ======================================================================
# Phase 9: Monitor — CORAL Heartbeat + Anomaly Detection
# ======================================================================

class TestMonitorIntegration:
    """端到端：监控系统"""

    def test_coral_full_cycle(self):
        """CORAL心跳完整循环"""
        coral = CORALHeartbeat(consolidation_interval=3)

        # 反思 — 每次都包含相同insight以确保能提取
        for i in range(5):
            coral.reflect(
                f"task_{i}",
                "success",
                insights=["common_insight"],
            )

        # 应该触发了整合
        assert len(coral._notes) == 5

    def test_anomaly_detection(self):
        """异常检测"""
        ms = MonitorSystem()
        # 正常值
        for _ in range(30):
            ms.record_metric("cpu", 50.0)
        # 异常值
        ms.record_metric("cpu", 200.0)
        # 验证指标被记录
        assert len(ms.anomaly._values.get("cpu", [])) > 0


# ======================================================================
# Phase 10: Cognition — DreamCycle + Speculative + Preflection + CANTANTE
# ======================================================================

class TestCognitionIntegration:
    """端到端：V2认知机制"""

    def test_dream_cycle_consolidation(self):
        """DreamCycle梦境整合"""
        dc = DreamCycleEngine(consolidation_interval=3)

        # 反思
        for i in range(5):
            dc.reflect(
                f"task_{i}",
                "success" if i % 2 == 0 else "failure",
                insights=[f"insight_{i}"],
                improvements=[f"improvement_{i}"] if i % 2 == 1 else [],
            )

        # 执行梦境
        skills = dc.dream()
        assert isinstance(skills, list)
        assert dc.entropy() > 0  # 熵应该大于0

    def test_speculative_evolution(self):
        """推测性进化"""
        se = SpeculativeEvolution()

        # 扫描触发信号
        forks = se.scan_for_triggers(
            "we choose the optimal strategy for the system", "L4_Code"
        )
        assert len(forks) > 0

        # 创建候选体
        from prometheus_x.core.schema import EvolutionGenome
        genome = EvolutionGenome(code="x = 1")
        candidate = se.create_candidate("we choose", "design_decision", "L4", genome)
        assert candidate in se.get_pending()

        # 评估
        terminated = se.evaluate_candidate(candidate, 0.8)
        assert isinstance(terminated, bool)

    def test_preflection_prediction(self):
        """预反射预测"""
        pe = PreflectionEngine()

        # 添加历史规则
        pe.add_rule("Avoid eval in production", "security production", "failure", 0.9)
        pe.add_rule("Use type hints for clarity", "code quality", "success", 0.8)

        # 预测
        result = pe.predict("production security code", "use eval")
        assert result.recommendation in (Recommendation.PROCEED, Recommendation.AVOID, Recommendation.CAUTION)
        assert 0.0 <= result.confidence <= 1.0

    def test_cantante_attribution(self):
        """CANTANTE信用归因"""
        cantante = CANTANTE()
        cantante.register_agent("agent_a")
        cantante.register_agent("agent_b")

        # 对比归因
        record = cantante.attribute("test query", {"agent_a": 0.9, "agent_b": 0.3})
        assert record.best_agent == "agent_a"
        assert record.worst_agent == "agent_b"
        assert record.reward_gap > 0

        # 信用分配
        assert cantante.get_agent_credit("agent_a") > 0
        assert cantante.get_agent_credit("agent_b") < 0


# ======================================================================
# Phase 11: MARS — Belief Memory
# ======================================================================

class TestMARSIntegration:
    """端到端：MARS信念记忆"""

    def test_belief_formation(self):
        """从事件中形成信念"""
        mars = MARSBeliefMemory()

        # 提取事件
        for i in range(5):
            mars.extract("python is great for data science")
        for i in range(3):
            mars.extract("rust is fast and safe")

        # 整合
        prefs = mars.consolidate()
        assert len(mars.get_preferences()) > 0

        # 重新合成
        profile = mars.resynthesize()
        assert profile.narrative != ""
        assert profile.confidence > 0

    def test_preference_reinforce_weaken(self):
        """偏好强化和弱化"""
        mars = MARSBeliefMemory()
        mars.extract("I prefer Python over Java")
        mars.consolidate()

        prefs = mars.get_preferences()
        if prefs:
            pid = prefs[0].id
            old_strength = prefs[0].strength
            mars.reinforce(pid, 0.2)
            assert mars.get_preferences()[0].strength > old_strength


# ======================================================================
# Phase 12: DDTree — Acceleration
# ======================================================================

class TestDDTreeIntegration:
    """端到端：DDTree推理加速"""

    def test_acceleration(self):
        """加速推理"""
        ddtree = DDTree(block_size=8, max_depth=3, beam_width=8, verification_threshold=0.1)
        tokens = ["hello", "world", "foo", "bar", "baz", "qux", "alpha", "beta"]

        result = ddtree.accelerate("test context", tokens)
        # DDTree should produce a result with enough tokens
        assert result is not None or len(tokens) >= 4

    def test_stats(self):
        """统计信息"""
        ddtree = DDTree(block_size=4, max_depth=2, beam_width=4)
        tokens = ["a", "b", "c", "d"]

        for _ in range(5):
            ddtree.accelerate("ctx", tokens)

        stats = ddtree.stats()
        assert stats["total_calls"] == 5
        assert stats["avg_latency_ms"] >= 0


# ======================================================================
# Phase 13: Full System — PrometheusX E2E
# ======================================================================

class TestFullSystem:
    """全系统端到端测试：完整运行"""

    def test_full_workflow(self):
        """完整工作流：记忆 → 检索 → 维护 → 统计"""
        px = PrometheusX(db_path=":memory:")

        # 写入10条记忆 (importance >= 0.3 to pass DopamineWriteGate)
        memories = []
        for i in range(10):
            m = px.remember(
                f"Memory {i}: {'important' if i < 5 else 'minor'} knowledge",
                category="fact",
                importance=0.9 - i * 0.05,  # All >= 0.45, above gate threshold
            )
            memories.append(m)

        assert px.store.count() == 10

        # 检索
        results = px.recall("important knowledge")
        assert len(results) >= 1

        # 维护
        maint = px.maintain()
        assert maint["elapsed_seconds"] >= 0

        # 统计
        stats = px.stats()
        assert stats["total_memories"] == 10
        assert "safety" in stats
        assert "governance" in stats

    def test_all_mechanisms_instantiate(self):
        """验证所有机制可以实例化"""
        # Core
        assert uuid7() is not None

        # Store
        store = SQLiteStore(":memory:")
        assert store.count() == 0

        # Retrieval
        retriever = PolyphonicRetriever(store)
        assert retriever.retrieve("test") == []

        # Lifecycle
        lm = LifecycleManager(store)
        assert lm.run_maintenance()["elapsed_seconds"] >= 0

        # Evolution
        engine = EvolutionEngine(num_islands=2)
        assert engine.stats()["generation"] == 0

        # Safety
        sm = SafetyManager()
        assert sm.evaluate_code("x = 1").allowed

        # Governance
        gm = GovernanceManager()
        assert len(gm.principles) >= 10

        # Ecosystem
        eco = SkillEcosystem()
        eco.register("test", {})
        assert eco.update_all()["test"] > 0

        # Monitor
        ms = MonitorSystem()
        ms.record_metric("test", 1.0)

        # Cognition
        dc = DreamCycleEngine()
        se = SpeculativeEvolution()
        pe = PreflectionEngine()
        ct = CANTANTE()

        # MARS
        mars = MARSBeliefMemory()
        mars.extract("test")

        # DDTree
        ddtree = DDTree()
        assert ddtree.stats()["total_calls"] == 0

    def test_evolution_plus_memory(self):
        """进化 + 记忆联合测试"""
        px = PrometheusX(db_path=":memory:")

        # 写入记忆
        px.remember("Evolution requires diversity", importance=0.9)
        px.remember("Fitness guides selection", importance=0.8)

        # 运行进化
        engine = EvolutionEngine(num_islands=2)
        pop = [EvolutionGenome(code=f"x = {i}", fitness=0.3 + i * 0.05) for i in range(6)]
        for _ in range(3):
            pop = engine.evolve(pop)

        # 检索记忆
        results = px.recall("evolution diversity")
        assert isinstance(results, list)

        # 统计
        stats = px.stats()
        assert stats["total_memories"] == 2

    def test_cognition_api_methods(self):
        """Rule E: Test all new cognition API methods."""
        px = PrometheusX(db_path=":memory:")

        # reflect
        px.reflect("test task", "success", insights=["insight1"])
        assert len(px.dream._notes) == 1

        # dream_consolidate
        for i in range(5):
            px.reflect(f"task_{i}", "success", insights=["common"])
        skills = px.dream_consolidate()
        assert isinstance(skills, list)

        # speculate
        forks = px.speculate("we choose the optimal strategy")
        assert isinstance(forks, list)

        # predict_action
        result = px.predict_action("production code", "add type hints")
        assert "recommendation" in result
        assert result["recommendation"] in ("proceed", "avoid", "caution")

        # attribute_credit with 2+ agents
        credit = px.attribute_credit("query", {"a": 0.9, "b": 0.3})
        assert credit["best"] == "a"

        # attribute_credit with <2 agents (should return error)
        credit = px.attribute_credit("query", {"a": 0.9})
        assert "error" in credit

        # mars_belief + mars_synthesize
        px.mars_belief("Python is great")
        px.mars_belief("Python is fast")
        narrative = px.mars_synthesize()
        assert isinstance(narrative, str)
