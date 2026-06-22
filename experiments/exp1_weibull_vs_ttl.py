"""Experiment 1: Weibull Forgetting vs Simple TTL

Hypothesis: Weibull 5-tier forgetting retains more high-value memories than fixed TTL.
"""
import sys, os, time, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from prometheus_x.core.schema import MemoryEntry, MemoryTier, compute_weibull_retention
from prometheus_x.memory.store import SQLiteStore


def run_experiment():
    print("=" * 60)
    print("EXPERIMENT 1: Weibull Forgetting vs Simple TTL")
    print("=" * 60)

    NUM_MEMORIES = 200
    SIMULATION_DAYS = 60
    HIGH_IMPORTANCE_THRESHOLD = 0.7

    # Generate test memories with varying importance
    import random
    random.seed(42)
    memories = []
    for i in range(NUM_MEMORIES):
        importance = random.uniform(0.0, 1.0)
        age_days = random.uniform(0, 60)
        memories.append({
            "id": f"mem_{i}",
            "importance": importance,
            "age_days": age_days,
            "tier": MemoryTier.WORKING,
            "is_high_value": importance >= HIGH_IMPORTANCE_THRESHOLD,
        })

    high_value_count = sum(1 for m in memories if m["is_high_value"])
    print(f"\nTest set: {NUM_MEMORIES} memories, {high_value_count} high-value (>={HIGH_IMPORTANCE_THRESHOLD})")

    # --- Group A: Simple TTL (7-day fixed) ---
    ttl_retained = []
    for m in memories:
        if m["age_days"] <= 7:
            ttl_retained.append(m)
    ttl_high = sum(1 for m in ttl_retained if m["is_high_value"])

    # --- Group B: Weibull 5-tier ---
    weibull_retained = []
    for m in memories:
        retention = compute_weibull_retention(
            m["tier"], m["age_days"], m["importance"], 0
        )
        if retention >= 0.05:
            m["retention"] = retention
            weibull_retained.append(m)
    weibull_high = sum(1 for m in weibull_retained if m["is_high_value"])

    # --- Results ---
    print(f"\n--- Results after {SIMULATION_DAYS} days simulation ---")
    print(f"Simple TTL (7-day):")
    print(f"  Retained: {len(ttl_retained)}/{NUM_MEMORIES} ({len(ttl_retained)/NUM_MEMORIES*100:.1f}%)")
    print(f"  High-value retained: {ttl_high}/{high_value_count} ({ttl_high/high_value_count*100:.1f}%)")
    print(f"  Precision (high-value/retained): {ttl_high/max(len(ttl_retained),1)*100:.1f}%")

    print(f"\nWeibull 5-tier:")
    print(f"  Retained: {len(weibull_retained)}/{NUM_MEMORIES} ({len(weibull_retained)/NUM_MEMORIES*100:.1f}%)")
    print(f"  High-value retained: {weibull_high}/{high_value_count} ({weibull_high/high_value_count*100:.1f}%)")
    print(f"  Precision (high-value/retained): {weibull_high/max(len(weibull_retained),1)*100:.1f}%")

    # Detailed breakdown by importance range
    print(f"\n--- Retention by importance range ---")
    print(f"{'Range':<15} {'TTL retained':<15} {'Weibull retained':<15} {'Weibull avg retention':<20}")
    for low, high in [(0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)]:
        subset = [m for m in memories if low <= m["importance"] < high]
        ttl_count = sum(1 for m in subset if m["age_days"] <= 7)
        weibull_count = sum(1 for m in subset if m.get("retention", 0) >= 0.05)
        avg_ret = sum(m.get("retention", 0) for m in subset) / max(len(subset), 1)
        print(f"  [{low:.1f}-{high:.1f})  {ttl_count}/{len(subset):<10} {weibull_count}/{len(subset):<10} {avg_ret:.3f}")

    # Conclusion
    precision_improvement = (weibull_high / max(len(weibull_retained), 1)) - (ttl_high / max(len(ttl_retained), 1))
    print(f"\n--- Conclusion ---")
    print(f"Weibull precision improvement over TTL: {precision_improvement*100:+.1f}%")
    print(f"WEIBULL_WINS = {weibull_high > ttl_high}")

    return {
        "ttl_retained": len(ttl_retained),
        "ttl_high_value": ttl_high,
        "ttl_precision": ttl_high / max(len(ttl_retained), 1),
        "weibull_retained": len(weibull_retained),
        "weibull_high_value": weibull_high,
        "weibull_precision": weibull_high / max(len(weibull_retained), 1),
        "precision_improvement": precision_improvement,
        "weibull_wins": weibull_high > ttl_high,
    }


if __name__ == "__main__":
    result = run_experiment()
    with open("experiment_1_results.json", "w") as f:
        json.dump(result, f, indent=2)
