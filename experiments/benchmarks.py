"""Prometheus X V2 — Performance Benchmarks

Measurable performance baselines for regression detection.
"""
import time
import tempfile
from prometheus_x.core.schema import MemoryEntry, MemoryTier, EvolutionGenome
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
from prometheus_x.lifecycle.manager import LifecycleManager
from prometheus_x.evolution.engine import EvolutionEngine
from prometheus_x.services.api import PrometheusX


def benchmark_write(n: int = 100) -> float:
    """Measure write throughput (ms per write)."""
    store = SQLiteStore(":memory:")
    start = time.time()
    for i in range(n):
        store.put_memory(MemoryEntry(content=f"bench_{i}", importance=0.5))
    elapsed = (time.time() - start) * 1000
    return elapsed / n


def benchmark_recall(n: int = 100) -> float:
    """Measure recall throughput (ms per query)."""
    store = SQLiteStore(":memory:")
    for i in range(500):
        store.put_memory(MemoryEntry(content=f"item_{i}"))
    retriever = PolyphonicRetriever(store)
    start = time.time()
    for i in range(n):
        retriever.retrieve(f"item_{i % 500}", limit=10)
    elapsed = (time.time() - start) * 1000
    return elapsed / n


def benchmark_evolution(generations: int = 10) -> float:
    """Measure evolution throughput (ms per generation)."""
    engine = EvolutionEngine(num_islands=2)
    pop = [EvolutionGenome(code=f"x={i}", fitness=0.3) for i in range(10)]
    start = time.time()
    for _ in range(generations):
        pop = engine.evolve(pop)
    elapsed = (time.time() - start) * 1000
    return elapsed / generations


def benchmark_maintenance() -> float:
    """Measure maintenance cycle time (ms)."""
    store = SQLiteStore(":memory:")
    for i in range(200):
        store.put_memory(MemoryEntry(content=f"mem_{i}", importance=0.5))
    lm = LifecycleManager(store)
    start = time.time()
    lm.run_maintenance()
    return (time.time() - start) * 1000


def benchmark_full_workflow() -> float:
    """Measure complete workflow time (ms)."""
    px = PrometheusX(db_path=":memory:")
    start = time.time()
    for i in range(10):
        px.remember(f"bench_{i}", importance=0.5)
    for i in range(5):
        px.recall(f"bench_{i}")
    px.maintain()
    px.evolve()
    return (time.time() - start) * 1000


if __name__ == "__main__":
    print("Prometheus X V2 — Performance Benchmarks")
    print("=" * 50)

    # Warmup
    benchmark_write(50)

    # Benchmarks
    write_ms = benchmark_write(200)
    recall_ms = benchmark_recall(200)
    evolution_ms = benchmark_evolution(20)
    maintenance_ms = benchmark_maintenance()
    workflow_ms = benchmark_full_workflow()

    print(f"\nResults (ms per operation):")
    print(f"  Write (200 ops):     {write_ms:.2f}ms/op")
    print(f"  Recall (200 ops):    {recall_ms:.2f}ms/op")
    print(f"  Evolution (20 gens): {evolution_ms:.2f}ms/gen")
    print(f"  Maintenance:         {maintenance_ms:.2f}ms")
    print(f"  Full workflow:       {workflow_ms:.2f}ms")

    # Regression baselines
    baselines = {
        "write_ms": write_ms,
        "recall_ms": recall_ms,
        "evolution_ms": evolution_ms,
        "maintenance_ms": maintenance_ms,
        "workflow_ms": workflow_ms,
    }
    print(f"\nBaselines (save for regression detection):")
    for k, v in baselines.items():
        print(f"  {k}: {v:.2f}")

    # Pass/Fail criteria
    print(f"\nPass criteria:")
    print(f"  write < 1.0ms/op:    {'PASS' if write_ms < 1.0 else 'FAIL'}")
    print(f"  recall < 2.0ms/op:   {'PASS' if recall_ms < 2.0 else 'FAIL'}")
    print(f"  evolution < 5.0ms/g: {'PASS' if evolution_ms < 5.0 else 'FAIL'}")
    print(f"  maintenance < 100ms: {'PASS' if maintenance_ms < 100 else 'FAIL'}")
    print(f"  workflow < 1000ms:   {'PASS' if workflow_ms < 1000 else 'FAIL'}")
