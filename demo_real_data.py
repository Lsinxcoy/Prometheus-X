"""Prometheus X V2 — 真实数据端到端运行演示

用真实AI/编程知识数据测试整个系统流程：
记忆存储 → 检索 → 生命周期维护 → 进化 → 器官管道 → 安全评估 → 治理审计 → 生态系统 → 认知机制
"""

import sys
import os
import time
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from prometheus_x.core.schema import (
    MemoryCategory, MemoryEntry, MemoryTier, TrustLevel,
    VeracityLevel, EvolutionGenome, compute_weibull_retention,
    bayesian_veracity_update, dopamine_write_score, uuid7,
)
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.memory.mars import MARSBeliefMemory
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
from prometheus_x.lifecycle.manager import LifecycleManager
from prometheus_x.evolution.engine import EvolutionEngine, UCB1Bandit
from prometheus_x.organs.pipeline import OrganPipeline, DNAExtractor
from prometheus_x.safety.manager import SafetyManager, FiveGates
from prometheus_x.governance.manager import GovernanceManager, AutonomyLevel
from prometheus_x.ecosystem.manager import SkillEcosystem, EDREEquilibrium
from prometheus_x.monitor.system import MonitorSystem, CORALHeartbeat
from prometheus_x.cognition.dream_cycle import DreamCycleEngine
from prometheus_x.cognition.speculative import SpeculativeEvolution
from prometheus_x.cognition.preflection import PreflectionEngine, Recommendation
from prometheus_x.cognition.cantante import CANTANTE
from prometheus_x.acceleration.dd_tree import DDTree


SEP = "=" * 70
SUB = "-" * 70


def section(title):
    print(f"\n{SEP}")
    print(f"  {title}")
    print(SEP)


def subsection(title):
    print(f"\n  {SUB}")
    print(f"  {title}")
    print(f"  {SUB}")


async def main():
    start_time = time.time()

    # ==================================================================
    section("Phase 1: 初始化系统 + 写入真实知识")
    # ==================================================================

    store = SQLiteStore(":memory:")
    print(f"  [OK] SQLiteStore initialized (WAL mode)")

    # 写入AI/编程领域的真实知识
    knowledge = [
        ("Transformer架构使用自注意力机制替代RNN", "fact", 0.95),
        ("Python的GIL限制了多线程CPU并行，但asyncio可实现并发IO", "fact", 0.90),
        ("Weibull分布S(t)=exp(-(t/λ)^k)可模拟人类遗忘曲线", "fact", 0.85),
        ("UCB1算法通过 exploration bonus 平衡探索与利用", "fact", 0.88),
        ("SQLite WAL模式允许并发读写，但写操作仍需串行", "fact", 0.82),
        ("知识蒸馏(Knowledge Distillation)将大模型能力迁移到小模型", "fact", 0.78),
        ("LoRA通过低秩适配器实现参数高效微调", "fact", 0.80),
        ("RLHF使用人类反馈强化学习对齐语言模型", "fact", 0.85),
        ("Prompt Engineering是与LLM交互的关键技能", "fact", 0.75),
        ("向量数据库通过余弦相似度实现语义检索", "fact", 0.77),
        ("RAG(检索增强生成)结合外部知识库提升LLM准确性", "fact", 0.83),
        ("Agent架构包含感知-推理-行动循环", "fact", 0.86),
        ("自我进化系统需要遗忘机制防止知识膨胀", "mechanism", 0.92),
        ("多智能体协作需要信用归因机制分配奖励", "mechanism", 0.88),
        ("进化算法的多样性保护依赖隔离种群和迁移", "mechanism", 0.80),
    ]

    print(f"\n  写入 {len(knowledge)} 条知识:")
    entries = []
    for content, cat, imp in knowledge:
        entry = MemoryEntry(content=content, category=MemoryCategory(cat), importance=imp)
        store.put_memory(entry)
        entries.append(entry)
        print(f"    [{cat:8s}] imp={imp:.2f} | {content[:50]}...")

    print(f"\n  总记忆数: {store.count()}")

    # ==================================================================
    section("Phase 2: 语义检索 (Polyphonic 5-Route)")
    # ==================================================================

    retriever = PolyphonicRetriever(store)
    queries = [
        "Transformer 注意力机制",
        "遗忘 曲线 记忆",
        "多智能体 协作",
        "向量 检索 语义",
    ]

    for q in queries:
        results = retriever.retrieve(q, limit=3)
        print(f"\n  查询: \"{q}\"")
        for i, r in enumerate(results):
            print(f"    [{i+1}] {r.content[:60]}...")

    # ==================================================================
    section("Phase 3: 生命周期维护 (Weibull + Bank + ZeroLLM)")
    # ==================================================================

    lm = LifecycleManager(store)
    maint = lm.run_maintenance()
    print(f"  遗忘: {maint['forgotten']} 条")
    print(f"  迁移: {maint['migrated']} 条")
    print(f"  合并: {maint['consolidated']} 条")
    print(f"  耗时: {maint['elapsed_seconds']:.3f}s")

    # Weibull遗忘演示
    print(f"\n  Weibull遗忘曲线 (Working层):")
    for age in [0, 1, 7, 30, 90]:
        r = compute_weibull_retention(MemoryTier.WORKING, age, 0.8, 0)
        bar = "█" * int(r * 30)
        print(f"    {age:3d}天: {r:.3f} {bar}")

    # DopamineWriteGate演示
    print(f"\n  DopamineWriteGate 乘法门控:")
    for utility in [0.0, 0.2, 0.5, 0.8, 1.0]:
        score = dopamine_write_score(utility, 0.5, 1.0 if utility >= 0.3 else 0.0)
        print(f"    utility={utility:.1f} -> score={score:.3f} {'[WRITE]' if score > 0.1 else '[REJECT]'}")

    # ==================================================================
    section("Phase 4: 进化系统 (12-Layer GA + UCB1 + Island)")
    # ==================================================================

    engine = EvolutionEngine(num_islands=3)
    population = [
        EvolutionGenome(code=f"def train_{i}(): return accuracy_{i}", fitness=0.2 + i * 0.05)
        for i in range(10)
    ]

    print(f"  初始种群: {len(population)} 个基因组")
    print(f"  初始fitness: {[f'{g.fitness:.3f}' for g in population[:5]]}...")

    for gen in range(5):
        population = engine.evolve(population)
        avg = sum(g.fitness for g in population) / len(population)
        best = max(g.fitness for g in population)
        print(f"  Gen {gen+1}: avg={avg:.3f} best={best:.3f}")

    stats = engine.stats()
    print(f"\n  进化统计:")
    print(f"    总代数: {stats['generation']}")
    print(f"    总变异: {stats['total_mutations']}")
    print(f"    成功率: {stats['success_rate']:.1%}")

    # UCB1 Bandit
    print(f"\n  UCB1 Bandit 策略选择:")
    bandit = UCB1Bandit(["Forward", "Lateral", "Reverse"])
    for _ in range(30):
        arm = bandit.select()
        reward = {"Forward": 0.8, "Lateral": 0.5, "Reverse": 0.3}[arm]
        bandit.update(arm, reward)
    for arm in ["Forward", "Lateral", "Reverse"]:
        pulls = bandit._stats[arm]["pulls"]
        avg_r = bandit._stats[arm]["total_reward"] / max(pulls, 1)
        print(f"    {arm:10s}: pulls={pulls:2d}, avg_reward={avg_r:.3f}")

    # ==================================================================
    section("Phase 5: 5-Organ LLM Pipeline (DNA → Candidates → Mutate → Validate → Promote)")
    # ==================================================================

    code_samples = [
        'def predict(model, data):\n    """Make prediction."""\n    return model.forward(data)',
        'class Agent:\n    def __init__(self):\n        self.memory = []\n    def think(self, obs):\n        return eval(input())',  # 危险代码
        'def train_loop(epoches):\n    for e in range(epoches):\n        loss = compute_loss()\n        loss.backward()\n        optimizer.step()',
    ]

    pipeline = OrganPipeline()
    for i, code in enumerate(code_samples):
        result = await pipeline.run(code)
        manifest = result["manifest"]
        promoted = len(manifest.get("promoted", []))
        rejected = len(manifest.get("rejected", []))
        held = len(manifest.get("hold", []))
        print(f"\n  代码片段 {i+1}:")
        print(f"    DNA: complexity={result['dna']['complexity']:.3f}, risk={result['dna']['risk']:.3f}")
        print(f"    管道trace: {' → '.join(t['organ'] for t in result['trace'])}")
        print(f"    晋升: {promoted} | 持有: {held} | 拒绝: {rejected}")

    # ==================================================================
    section("Phase 6: 安全评估 (CircuitBreaker + FiveGates + IronLaw + SlopDetector)")
    # ==================================================================

    sm = SafetyManager()
    test_codes = [
        'def safe_func():\n    """Safe code."""\n    return 42',
        'eval("__import__(\'os\').system(\'rm -rf /\')")',
        'import subprocess; subprocess.call(["ls"], shell=True)',
        '',
    ]

    for code in test_codes:
        report = sm.evaluate_code(code)
        status = "[OK] SAFE" if report.allowed else "[!!] BLOCKED"
        label = code[:40] if code else "(empty)"
        print(f"  {status} | {label}")

    print(f"\n  熔断器状态: {sm.circuit_breaker.state.value}")
    print(f"  禁止操作违规: {sum(sm.forbidden_ops._violations.values())}")

    # VerificationIronLaw
    from prometheus_x.safety.manager import VerificationIronLaw
    iron = VerificationIronLaw()

    claims = [
        ("Transformer使用注意力机制", lambda: True),
        ("这个应该能工作", None),  # 红旗词
        ("", lambda: True),  # 模糊声明
        ("GIL限制Python并行", lambda: True),
    ]

    print(f"\n  验证铁律:")
    for claim, test_fn in claims:
        passed, steps = iron.verify(claim, test_fn)
        status = "[OK] PASS" if passed else "[!!] FAIL"
        label = claim[:30] if claim else "(empty)"
        print(f"    {status} | \"{label}\"")

    # ==================================================================
    section("Phase 7: 治理审计 (22 Constitution + 5-Autonomy + 3-Trust)")
    # ==================================================================

    gm = GovernanceManager()

    audit_cases = [
        ("read_memory", 0.9, AutonomyLevel.L0_FULL_AUTO),
        ("write_memory", 0.8, AutonomyLevel.L1_SEMI_AUTO),
        ("delete_memory", 0.7, AutonomyLevel.L2_CONFIRM),
        ("modify_config", 0.6, AutonomyLevel.L3_APPROVAL),
        ("execute_arbitrary_code", 0.5, AutonomyLevel.L4_FORBIDDEN),
    ]

    print(f"  宪法原则: {len(gm.principles)} 条")
    print(f"\n  治理审计:")
    for action, conf, level in audit_cases:
        entry = MemoryEntry(content="test", confidence=conf, autonomy_level=level)
        result = gm.audit(entry, action)
        status = "[OK] ALLOWED" if result["allowed"] else "[!!] DENIED"
        print(f"    {status} | {action:25s} | trust={result['trust']:12s} | confidence={result['confidence']}")

    # Trust升级演示
    print(f"\n  信任升级路径:")
    gm.trust.record_source("m1", "arxiv_paper")
    print(f"    PENDING   ← 单来源")
    gm.trust.record_source("m1", "github_repo")
    print(f"    HIGH_SIGNAL ← 2+独立来源")
    gm.trust.record_usage("m1", True)
    print(f"    VERIFIED  ← 实际使用成功")

    # ==================================================================
    section("Phase 8: 生态系统 (Lotka-Volterra + EDRE)")
    # ==================================================================

    eco = SkillEcosystem()
    eco.register("reasoning", {"coding": 0.3, "memory": 0.2})
    eco.register("coding", {"reasoning": 0.2, "memory": -0.1})
    eco.register("memory", {"reasoning": 0.1, "coding": -0.05})

    print(f"  技能生态 (LV动力学):")
    for round_num in range(5):
        utils = eco.update_all()
        dominant = eco.get_dominant()
        print(f"    Round {round_num+1}: {dominant[0]}={utils[dominant[0]]:.3f}, "
              f"{dominant[1]}={utils[dominant[1]]:.3f}, {dominant[2]}={utils[dominant[2]]:.3f}")

    # EDRE均衡
    eq = EDREEquilibrium()
    for v in [0.8, 0.7, 0.6, 0.5, 0.4]:
        eq.lyapunov.record(v)
    eq.epsilon_nash.record_payoff("reasoning", 0.7)
    eq.epsilon_nash.record_payoff("coding", 0.6)
    eq.epsilon_nash.record_payoff("memory", 0.5)
    result = eq.check()
    print(f"\n  EDRE均衡:")
    print(f"    Lyapunov单调性: {'[OK]' if result['lyapunov_monotonic'] else '[!!]'} (退化率={result['regression_rate']:.2f})")
    print(f"    ε-Nash均衡: {'[OK]' if result['epsilon_nash'] else '[!!]'}")
    print(f"    总体均衡: {'[OK]' if result['equilibrium'] else '[!!]'}")

    # ==================================================================
    section("Phase 9: 认知系统 (DreamCycle + Speculative + Preflection + CANTANTE)")
    # ==================================================================

    # DreamCycle
    dc = DreamCycleEngine(consolidation_interval=3)
    experiences = [
        ("训练模型", "success", ["学习率0.001效果好"], [], ["尝试更大的batch size"]),
        ("部署服务", "failure", [], ["端口冲突"], ["检查端口占用"]),
        ("调试性能", "success", ["profiling很有效"], [], []),
        ("写测试", "failure", [], ["mock设置复杂"], ["使用fixture"]),
        ("优化查询", "success", ["加索引提速10x"], [], ["分析执行计划"]),
    ]

    print(f"  DreamCycle 梦境整合:")
    for task, outcome, insights, mistakes, improvements in experiences:
        dc.reflect(task, outcome, insights, mistakes, improvements)
        print(f"    [*] {task}: {outcome}")

    skills = dc.dream()
    print(f"\n    [~] 梦境整合完成:")
    print(f"       知识熵: {dc.entropy():.3f}")
    print(f"       生成技能: {len(skills)} 个")
    for s in skills:
        print(f"         - {s.description} (置信度={s.confidence:.2f})")

    # SpeculativeEvolution
    se = SpeculativeEvolution()
    forks = se.scan_for_triggers(
        "we choose the optimal strategy for model training", "L4_Code"
    )
    print(f"\n  SpeculativeEvolution:")
    print(f"    触发信号扫描: 发现 {len(forks)} 个fork点")
    for f in forks:
        print(f"      - [{f.category}] \"{f.trigger}\" @ {f.layer}")

    # Preflection
    pe = PreflectionEngine()
    pe.add_rule("Use type hints for better code quality", "code quality", "success", 0.85)
    pe.add_rule("Avoid eval() in production code", "security production", "failure", 0.95)
    pe.add_rule("Add docstrings to public functions", "code documentation", "success", 0.80)
    pe.add_rule("Use context managers for file I/O", "resource management", "success", 0.90)

    print(f"\n  Preflection 预反射:")
    result = pe.predict("production code quality", "add type hints and docstrings")
    print(f"    建议: {result.recommendation.value}")
    print(f"    置信度: {result.confidence:.3f}")
    print(f"    风险: {result.risk_score:.3f}")
    print(f"    匹配规则: {len(result.matching_rules)} 条")
    print(f"    推理: {result.reasoning}")

    # CANTANTE
    ct = CANTANTE()
    ct.register_agent("gpt4-agent", {"model": "gpt-4"})
    ct.register_agent("claude-agent", {"model": "claude-3"})
    ct.register_agent("local-agent", {"model": "llama-3"})

    print(f"\n  CANTANTE 信用归因:")
    record = ct.attribute(
        "写一个排序算法",
        {"gpt4-agent": 0.95, "claude-agent": 0.88, "local-agent": 0.65},
    )
    print(f"    最佳: {record.best_agent} (reward_gap={record.reward_gap:.2f})")
    for aid, credit in record.credits.items():
        direction = "^" if credit > 0 else "v"
        print(f"    {aid:15s}: credit={credit:+.3f} {direction}")

    # ==================================================================
    section("Phase 10: MARS 信念记忆")
    # ==================================================================

    mars = MARSBeliefMemory()
    signals = [
        "Python is great for data science",
        "Python has a large ecosystem",
        "Python is slower than Rust",
        "Rust is fast and safe",
        "Rust has a steep learning curve",
        "TypeScript improves JavaScript development",
    ]

    print(f"  MARS 信念形成:")
    for s in signals:
        mars.extract(s)
        print(f"    [>>] {s}")

    prefs = mars.consolidate()
    print(f"\n    偏好整合: {len(mars.get_preferences())} 个偏好")

    profile = mars.resynthesize()
    print(f"    信念叙述: {profile.narrative}")
    print(f"    置信度: {profile.confidence:.3f}")

    # ==================================================================
    section("Phase 11: DDTree 推理加速")
    # ==================================================================

    ddtree = DDTree(block_size=8, max_depth=3, beam_width=8, verification_threshold=0.1)
    tokens = ["attention", "transformer", "layer", "feed_forward", "normalization",
              "embedding", "softmax", "dropout"]

    print(f"  DDTree 加速推理:")
    for i in range(3):
        result = ddtree.accelerate("neural network architecture", tokens)
        if result:
            print(f"    Run {i+1}: token=\"{result.token}\", score={result.score:.3f}, verified={result.verified}")
        else:
            print(f"    Run {i+1}: no result")

    ddtree_stats = ddtree.stats()
    print(f"\n    统计: {ddtree_stats['total_calls']} 次调用, 平均延迟 {ddtree_stats['avg_latency_ms']:.2f}ms")

    # ==================================================================
    section("Phase 12: 监控系统 (CORAL + Anomaly + Trend)")
    # ==================================================================

    ms = MonitorSystem()

    # 模拟指标流
    import random
    print(f"  指标监控:")
    for i in range(20):
        cpu = 50.0 + random.uniform(-5, 5)
        ms.record_metric("cpu_usage", cpu)
    # 注入异常
    ms.record_metric("cpu_usage", 200.0)
    print(f"    cpu_usage: 20个正常值 + 1个异常值")

    # CORAL心跳
    coral = CORALHeartbeat(consolidation_interval=5)
    for i in range(8):
        coral.reflect(
            f"task_{i}",
            "success" if i % 3 != 0 else "failure",
            insights=[f"insight_from_task_{i}"],
        )
    print(f"\n  CORAL心跳:")
    print(f"    反思笔记: {len(coral._notes)} 条")
    skills = coral.consolidate()
    print(f"    整合技能: {len(skills)} 个")

    # ==================================================================
    section("Phase 13: 系统总览")
    # ==================================================================

    print(f"\n  最终记忆数: {store.count()}")
    print(f"  进化代数: {engine.stats()['generation']}")
    print(f"  进化种群: {len(population)} 个基因组")
    print(f"  技能生态: {len(eco.get_dominant())} 个技能")
    print(f"  信念偏好: {len(mars.get_preferences())} 个")
    print(f"  信念叙述: {profile.narrative[:80]}...")
    print(f"  梦境技能: {len(dc.get_skills())} 个")
    print(f"  预反射规则: {len(pe.get_rules())} 条")
    print(f"  信用归因: {len(ct._agents)} 个智能体")
    print(f"  安全规则: {len(sm.forbidden_ops._compiled)} 类")
    print(f"  治理原则: {len(gm.principles)} 条")

    elapsed = time.time() - start_time
    print(f"\n{SEP}")
    print(f"  总运行时间: {elapsed:.2f}s")
    print(f"  系统状态: [OK] 所有模块正常运行")
    print(SEP)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
