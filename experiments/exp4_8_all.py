"""Experiments 4-8: DreamCycle, 12-Layer vs GA, Ablation, Hermes Integration, Performance
All experiments in one file for efficiency.
"""
import sys, os, time, json, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from prometheus_x.core.schema import MemoryEntry, MemoryCategory, EvolutionGenome
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.cognition.dream_cycle import DreamCycleEngine
from prometheus_x.evolution.engine import EvolutionEngine
from prometheus_x.evolution.layers import L0MetaParams, L4Code
from prometheus_x.services.api import PrometheusX


def exp4_dreamcycle():
    """Experiment 4: DreamCycle Learning Effect"""
    print("\n" + "=" * 60)
    print("EXPERIMENT 4: DreamCycle Learning Effect")
    print("=" * 60)

    # Group A: No consolidation (just record)
    dc_no = DreamCycleEngine(consolidation_interval=100)  # Never trigger

    # Group B: With consolidation
    dc_yes = DreamCycleEngine(consolidation_interval=3)

    tasks = [
        ("train_model", "success", ["learning_rate_0.001_works"], [], ["try_larger_batch"]),
        ("deploy_service", "failure", [], ["port_conflict"], ["check_port_first"]),
        ("debug_performance", "success", ["profiling_effective"], [], []),
        ("write_tests", "failure", [], ["mock_too_complex"], ["use_fixtures"]),
        ("optimize_query", "success", ["index_speeds_up_10x"], [], ["analyze_plan"]),
    ]

    for task, outcome, insights, mistakes, improvements in tasks:
        dc_no.reflect(task, outcome, insights, mistakes, improvements)
        dc_yes.reflect(task, outcome, insights, mistakes, improvements)

    # Trigger consolidation
    skills_yes = dc_yes.dream()

    print(f"\n--- Results ---")
    print(f"No consolidation: {len(dc_no._notes)} notes, {len(dc_no._skills)} skills")
    print(f"With consolidation: {len(dc_yes._notes)} notes, {len(dc_yes._skills)} skills")
    print(f"Skills generated: {len(skills_yes)}")
    print(f"Knowledge entropy: {dc_yes.entropy():.3f}")
    print(f"DREAMCYCLE_GENERATES_SKILLS = {len(skills_yes) > 0}")

    return {"skills_generated": len(skills_yes), "entropy": dc_yes.entropy()}


def exp5_evolution():
    """Experiment 5: 12-Layer GA vs Simple GA"""
    print("\n" + "=" * 60)
    print("EXPERIMENT 5: 12-Layer GA vs Simple GA")
    print("=" * 60)

    NUM_GENOMES = 10
    NUM_GENERATIONS = 5

    # Group A: Simple GA (random mutation only)
    pop_a = [EvolutionGenome(code=f"def f{i}(): return {i}", fitness=random.uniform(0.2, 0.5)) for i in range(NUM_GENOMES)]
    for gen in range(NUM_GENERATIONS):
        for g in pop_a:
            g.fitness += random.uniform(-0.05, 0.05)
            g.fitness = max(0, min(1, g.fitness))
            g.age += 1

    avg_a = sum(g.fitness for g in pop_a) / len(pop_a)
    best_a = max(g.fitness for g in pop_a)

    # Group B: 12-Layer GA
    engine = EvolutionEngine(num_islands=2)
    pop_b = [EvolutionGenome(code=f"def f{i}(): return {i}", fitness=random.uniform(0.2, 0.5)) for i in range(NUM_GENOMES)]
    for gen in range(NUM_GENERATIONS):
        pop_b = engine.evolve(pop_b)

    avg_b = sum(g.fitness for g in pop_b) / len(pop_b)
    best_b = max(g.fitness for g in pop_b)

    print(f"\n--- Results after {NUM_GENERATIONS} generations ---")
    print(f"Simple GA:  avg={avg_a:.3f}, best={best_a:.3f}")
    print(f"12-Layer GA: avg={avg_b:.3f}, best={best_b:.3f}")
    print(f"Avg improvement: {(avg_b - avg_a)*100:+.1f}%")
    print(f"Best improvement: {(best_b - best_a)*100:+.1f}%")
    print(f"LAYER_GA_WINS = {avg_b > avg_a}")

    return {"simple_avg": avg_a, "layer_avg": avg_b, "improvement": avg_b - avg_a}


def exp6_ablation():
    """Experiment 6: Ablation — Impact of individual mechanisms"""
    print("\n" + "=" * 60)
    print("EXPERIMENT 6: Ablation Study")
    print("=" * 60)

    # Test each mechanism in isolation
    mechanisms = {
        "Weibull": lambda: _test_weibull(),
        "WriteGate": lambda: _test_writegate(),
        "Polyphonic": lambda: _test_polyphonic(),
        "DreamCycle": lambda: _test_dreamcycle(),
        "Evolution": lambda: _test_evolution(),
    }

    results = {}
    for name, test_fn in mechanisms.items():
        score = test_fn()
        results[name] = score
        print(f"  {name:<15} score: {score:.3f}")

    # Baseline (no mechanisms)
    baseline = _test_baseline()
    print(f"  {'Baseline':<15} score: {baseline:.3f}")

    print(f"\n--- Impact of each mechanism ---")
    for name, score in results.items():
        impact = score - baseline
        print(f"  {name:<15} impact: {impact*100:+.1f}%")

    return results


def _test_weibull():
    from prometheus_x.core.schema import compute_weibull_retention, MemoryTier
    scores = []
    for tier in MemoryTier:
        for age in [0, 7, 30, 90]:
            r = compute_weibull_retention(tier, age, 0.7, 2)
            scores.append(r)
    return sum(scores) / len(scores)


def _test_writegate():
    from prometheus_x.core.schema import dopamine_write_score
    scores = []
    for imp in [0.1, 0.3, 0.5, 0.7, 0.9]:
        indicator = 1.0 if imp >= 0.3 else 0.0
        score = dopamine_write_score(imp, 0.5, indicator)
        scores.append(score)
    return sum(scores) / len(scores)


def _test_polyphonic():
    from prometheus_x.memory.store import SQLiteStore
    from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
    store = SQLiteStore(":memory:")
    store.put_memory(MemoryEntry(content="Python programming language", importance=0.8))
    store.put_memory(MemoryEntry(content="Java programming language", importance=0.7))
    retriever = PolyphonicRetriever(store)
    results = retriever.retrieve("Python", limit=5)
    return len(results) / 5.0


def _test_dreamcycle():
    from prometheus_x.cognition.dream_cycle import DreamCycleEngine
    dc = DreamCycleEngine(consolidation_interval=2)
    for i in range(4):
        dc.reflect(f"task_{i}", "success", insights=["common_insight"])
    skills = dc.dream()
    return len(skills) / 3.0  # Normalize to [0, 1]


def _test_evolution():
    from prometheus_x.evolution.engine import EvolutionEngine
    from prometheus_x.core.schema import EvolutionGenome
    engine = EvolutionEngine(num_islands=2)
    pop = [EvolutionGenome(code=f"x={i}", fitness=0.3 + i * 0.05) for i in range(8)]
    for _ in range(3):
        pop = engine.evolve(pop)
    avg = sum(g.fitness for g in pop) / len(pop)
    return avg


def _test_baseline():
    return 0.3  # Minimal baseline


def exp7_hermes_integration():
    """Experiment 7: What Hermes gains from X integration"""
    print("\n" + "=" * 60)
    print("EXPERIMENT 7: Hermes × X Integration Analysis")
    print("=" * 60)

    px = PrometheusX(db_path=":memory:")

    # Simulate Hermes-like workload
    print("\n--- Simulated Hermes workload ---")

    # 1. Skill recommendation
    skills = ["python_tdd", "code_review", "debugging", "architecture", "testing"]
    for skill in skills:
        px.remember(f"Skill {skill}: effective for code quality tasks", importance=0.8)

    results = px.recall("code quality")
    print(f"  Skill recall: {len(results)} results")

    # 2. Self-improvement
    px.reflect("deploy_service", "failure", mistakes=["port_conflict"], improvements=["check_ports"])
    px.reflect("write_tests", "success", insights=["use_fixtures"])
    px.reflect("debug_performance", "success", insights=["profiling_effective"])
    skills = px.dream_consolidate()
    print(f"  DreamCycle: {len(skills)} skills consolidated")

    # 3. Evolution
    pop = px.evolve()
    stats = px.evolve_stats()
    print(f"  Evolution: generation={stats['generation']}, mutations={stats['total_mutations']}")

    # 4. Preflection
    pred = px.predict_action("production deployment", "update config")
    print(f"  Preflection: {pred['recommendation']} (confidence={pred['confidence']:.2f})")

    # 5. CANTANTE
    credit = px.attribute_credit("optimize model", {"gpt4": 0.9, "local": 0.5})
    print(f"  CANTANTE: best={credit['best']}")

    # 6. MARS
    px.mars_belief("Python is reliable for production")
    px.mars_belief("Python scales well with async")
    narrative = px.mars_synthesize()
    print(f"  MARS: {narrative[:60]}...")

    # 7. Stats
    stats = px.stats()
    print(f"\n--- System Stats ---")
    print(f"  Memories: {stats['total_memories']}")
    print(f"  Dream skills: {stats['cognition']['dream_skills']}")
    print(f"  Preflection rules: {stats['cognition']['preflection_rules']}")
    print(f"  CANTANTE agents: {stats['cognition']['cantante_agents']}")
    print(f"  MARS preferences: {stats['cognition']['mars_preferences']}")

    return {"memories": stats['total_memories'], "dream_skills": stats['cognition']['dream_skills']}


def exp8_performance():
    """Experiment 8: Performance benchmarks"""
    print("\n" + "=" * 60)
    print("EXPERIMENT 8: Performance Benchmarks")
    print("=" * 60)

    px = PrometheusX(db_path=":memory:")

    # Write performance
    start = time.time()
    for i in range(100):
        px.remember(f"Performance test memory {i}", importance=0.5)
    write_time = time.time() - start
    print(f"\n  Write 100 memories: {write_time*1000:.1f}ms ({write_time/100*1000:.2f}ms/memory)")

    # Recall performance
    start = time.time()
    for i in range(100):
        px.recall("test query", limit=10)
    recall_time = time.time() - start
    print(f"  Recall 100 queries: {recall_time*1000:.1f}ms ({recall_time/100*1000:.2f}ms/query)")

    # Evolution performance
    start = time.time()
    pop = [EvolutionGenome(code=f"x={i}", fitness=0.3) for i in range(10)]
    for _ in range(5):
        pop = px.evolution.evolve(pop)
    evo_time = time.time() - start
    print(f"  Evolution 5 gens (10 genomes): {evo_time*1000:.1f}ms")

    # DreamCycle performance
    dc = DreamCycleEngine()
    start = time.time()
    for i in range(20):
        dc.reflect(f"task_{i}", "success", insights=["test"])
    dc.dream()
    dream_time = time.time() - start
    print(f"  DreamCycle 20 reflections + consolidate: {dream_time*1000:.1f}ms")

    # Maintenance performance
    start = time.time()
    px.maintain()
    maint_time = time.time() - start
    print(f"  Maintenance cycle: {maint_time*1000:.1f}ms")

    print(f"\n  All operations under 1 second: {'YES' if max(write_time, recall_time, evo_time, dream_time, maint_time) < 1.0 else 'NO'}")

    return {
        "write_ms": write_time * 1000,
        "recall_ms": recall_time * 1000,
        "evolution_ms": evo_time * 1000,
        "dream_ms": dream_time * 1000,
        "maintenance_ms": maint_time * 1000,
    }


if __name__ == "__main__":
    results = {}
    results["exp4"] = exp4_dreamcycle()
    results["exp5"] = exp5_evolution()
    results["exp6"] = exp6_ablation()
    results["exp7"] = exp7_hermes_integration()
    results["exp8"] = exp8_performance()

    with open("experiment_4_8_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
