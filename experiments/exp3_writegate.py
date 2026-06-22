"""Experiment 3: DopamineWriteGate Effect

Hypothesis: WriteGate filtering improves retrieval precision by reducing noise.
"""
import sys, os, time, json, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from prometheus_x.core.schema import MemoryEntry, MemoryCategory, dopamine_write_score
from prometheus_x.memory.store import SQLiteStore


def run_experiment():
    print("=" * 60)
    print("EXPERIMENT 3: DopamineWriteGate Effect")
    print("=" * 60)

    random.seed(42)
    NUM_MEMORIES = 300
    QUERIES = ["Python programming", "machine learning", "data science", "web development", "system design"]

    # Generate memories with varying importance
    all_memories = []
    for i in range(NUM_MEMORIES):
        importance = random.uniform(0.0, 1.0)
        content_templates = [
            f"Python is used for data analysis and machine learning task {i}",
            f"Machine learning algorithms include neural networks and decision trees {i}",
            f"Data science involves statistics and visualization for insight {i}",
            f"Web development uses HTML CSS JavaScript and frameworks {i}",
            f"System design covers architecture scalability and reliability {i}",
        ]
        content = random.choice(content_templates)
        all_memories.append({
            "id": f"mem_{i}",
            "content": content,
            "importance": importance,
            "category": "fact",
        })

    high_importance = [m for m in all_memories if m["importance"] >= 0.5]
    print(f"\nTest set: {NUM_MEMORIES} memories, {len(high_importance)} high-importance (>0.5)")

    # --- Group A: No Gate (write all) ---
    store_a = SQLiteStore(":memory:")
    for m in all_memories:
        store_a.put_memory(MemoryEntry(
            content=m["content"],
            category=MemoryCategory(m["category"]),
            importance=m["importance"],
        ))

    # --- Group B: With DopamineWriteGate ---
    store_b = SQLiteStore(":memory:")
    gate_blocked = 0
    for m in all_memories:
        indicator = 1.0 if m["importance"] >= 0.3 else 0.0
        score = dopamine_write_score(m["importance"], 0.5, indicator)
        if score > 0.1:
            store_b.put_memory(MemoryEntry(
                content=m["content"],
                category=MemoryCategory(m["category"]),
                importance=m["importance"],
            ))
        else:
            gate_blocked += 1

    print(f"\n--- Write Stats ---")
    print(f"No Gate:   {store_a.count()} memories written")
    print(f"With Gate: {store_b.count()} memories written (blocked: {gate_blocked})")

    # --- Retrieval test ---
    print(f"\n--- Retrieval Results ---")
    for query in QUERIES:
        results_a = store_a.search_fts(query, limit=5)
        results_b = store_b.search_fts(query, limit=5)

        avg_imp_a = sum(r.importance for r in results_a) / max(len(results_a), 1)
        avg_imp_b = sum(r.importance for r in results_b) / max(len(results_b), 1)

        print(f"  {query:<25} No Gate: {len(results_a)} results (avg imp: {avg_imp_a:.3f}) | "
              f"With Gate: {len(results_b)} results (avg imp: {avg_imp_b:.3f})")

    # Aggregate
    total_imp_a = 0
    total_imp_b = 0
    total_count_a = 0
    total_count_b = 0
    for query in QUERIES:
        results_a = store_a.search_fts(query, limit=5)
        results_b = store_b.search_fts(query, limit=5)
        total_imp_a += sum(r.importance for r in results_a)
        total_count_a += len(results_a)
        total_imp_b += sum(r.importance for r in results_b)
        total_count_b += len(results_b)

    avg_a = total_imp_a / max(total_count_a, 1)
    avg_b = total_imp_b / max(total_count_b, 1)

    print(f"\n--- Aggregate ---")
    print(f"No Gate avg importance:   {avg_a:.3f}")
    print(f"With Gate avg importance: {avg_b:.3f}")
    print(f"Improvement: {(avg_b - avg_a)*100:+.1f}%")
    print(f"GATE_IMPROVES = {avg_b > avg_a}")

    return {
        "no_gate_count": store_a.count(),
        "with_gate_count": store_b.count(),
        "blocked": gate_blocked,
        "no_gate_avg_importance": avg_a,
        "with_gate_avg_importance": avg_b,
        "improvement": avg_b - avg_a,
        "gate_improves": avg_b > avg_a,
    }


if __name__ == "__main__":
    result = run_experiment()
    with open("experiment_3_results.json", "w") as f:
        json.dump(result, f, indent=2)
