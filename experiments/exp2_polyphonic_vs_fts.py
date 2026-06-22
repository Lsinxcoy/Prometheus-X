"""Experiment 2: Polyphonic 5-Route vs Single FTS Retrieval

Hypothesis: 5-route retrieval outperforms single FTS in hit rate and precision.
"""
import sys, os, time, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from prometheus_x.core.schema import MemoryEntry, MemoryTier, MemoryCategory, GraphEdge, Belief, EdgeType
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever


def run_experiment():
    print("=" * 60)
    print("EXPERIMENT 2: Polyphonic 5-Route vs Single FTS Retrieval")
    print("=" * 60)

    store = SQLiteStore(":memory:")

    # Create diverse test data
    memories = [
        ("Python is a programming language", "fact", 0.8),
        ("Machine learning uses statistical methods", "fact", 0.7),
        ("Deep learning is a subset of ML", "fact", 0.75),
        ("Neural networks process data in layers", "fact", 0.7),
        ("Transformer uses self-attention mechanism", "fact", 0.85),
        ("Python GIL limits true parallelism", "fact", 0.8),
        ("SQLite supports FTS5 full-text search", "fact", 0.6),
        ("Redis provides in-memory caching", "fact", 0.65),
        ("Weibull distribution models forgetting", "fact", 0.9),
        ("UCB1 balances exploration and exploitation", "fact", 0.85),
        ("Lotka-Volterra models population dynamics", "fact", 0.8),
        ("Bayesian inference updates beliefs", "fact", 0.75),
        ("Attention mechanism weighs token importance", "fact", 0.8),
        ("Gradient descent optimizes loss function", "fact", 0.7),
        ("Dropout prevents overfitting", "fact", 0.65),
        ("Batch normalization stabilizes training", "fact", 0.6),
        ("ResNet uses skip connections", "fact", 0.7),
        ("GAN consists of generator and discriminator", "fact", 0.75),
        ("RLHF aligns models with human feedback", "fact", 0.85),
        ("LoRA uses low-rank adaptation", "fact", 0.8),
        ("RAG combines retrieval and generation", "fact", 0.85),
        ("Prompt engineering improves LLM outputs", "fact", 0.7),
        ("Vector databases enable semantic search", "fact", 0.8),
        ("Knowledge graphs represent relationships", "fact", 0.75),
        ("Reinforcement learning uses rewards", "fact", 0.7),
        ("Transfer learning reuses pretrained models", "fact", 0.75),
        ("Data augmentation increases training set", "fact", 0.65),
        ("Ensemble methods combine multiple models", "fact", 0.7),
        ("Cross-validation estimates generalization", "fact", 0.65),
        ("Regularization prevents overfitting", "fact", 0.7),
    ]

    for content, cat, imp in memories:
        store.put_memory(MemoryEntry(content=content, category=MemoryCategory(cat), importance=imp))

    # Add graph edges for some memories
    all_entries = store.get_by_tier(MemoryTier.WORKING, limit=100)
    if len(all_entries) >= 4:
        store.put_edge(GraphEdge(
            source_id=all_entries[0].id,
            target_id=all_entries[2].id,
            edge_type=EdgeType.SEMANTIC,
        ))

    # Add beliefs
    store.put_belief(Belief(topic="AI", statement="AI is transforming technology", confidence=0.9))
    store.put_belief(Belief(topic="ML", statement="ML requires large datasets", confidence=0.8))

    print(f"\nTest set: {len(memories)} memories + graph edges + beliefs")

    # --- Queries with known relevant memories ---
    queries = [
        ("Python programming", ["Python is a programming language", "Python GIL limits true parallelism"]),
        ("neural network architecture", ["Neural networks process data in layers", "Transformer uses self-attention mechanism"]),
        ("machine learning techniques", ["Machine learning uses statistical methods", "Deep learning is a subset of ML"]),
        ("overfitting prevention", ["Dropout prevents overfitting", "Regularization prevents overfitting"]),
        ("model optimization", ["Gradient descent optimizes loss function", "Batch normalization stabilizes training"]),
    ]

    # --- Group A: Single FTS ---
    fts_results = {}
    for query, expected in queries:
        results = store.search_fts(query, limit=10)
        hit_ids = set(r.id for r in results)
        expected_ids = set()
        for exp_content in expected:
            for entry in all_entries:
                if entry.content == exp_content:
                    expected_ids.add(entry.id)
        hits = len(hit_ids & expected_ids)
        fts_results[query] = {"hits": hits, "total": len(expected), "precision": hits / max(len(expected), 1)}

    # --- Group B: Polyphonic ---
    retriever = PolyphonicRetriever(store)
    poly_results = {}
    for query, expected in queries:
        results = retriever.retrieve(query, limit=10)
        hit_ids = set(r.id for r in results)
        expected_ids = set()
        for exp_content in expected:
            for entry in all_entries:
                if entry.content == exp_content:
                    expected_ids.add(entry.id)
        hits = len(hit_ids & expected_ids)
        poly_results[query] = {"hits": hits, "total": len(expected), "precision": hits / max(len(expected), 1)}

    # --- Results ---
    print(f"\n--- Per-Query Results ---")
    print(f"{'Query':<30} {'FTS hits':<10} {'Poly hits':<10} {'FTS prec':<10} {'Poly prec':<10}")
    fts_total_hits = 0
    poly_total_hits = 0
    fts_total_expected = 0
    poly_total_expected = 0
    for query, expected in queries:
        fts = fts_results[query]
        poly = poly_results[query]
        print(f"  {query:<28} {fts['hits']}/{fts['total']:<7} {poly['hits']}/{poly['total']:<7} {fts['precision']*100:<9.1f}% {poly['precision']*100:<9.1f}%")
        fts_total_hits += fts["hits"]
        poly_total_hits += poly["hits"]
        fts_total_expected += fts["total"]
        poly_total_expected += poly["total"]

    fts_avg_prec = fts_total_hits / max(fts_total_expected, 1)
    poly_avg_prec = poly_total_hits / max(poly_total_expected, 1)

    print(f"\n--- Aggregate ---")
    print(f"FTS  total: {fts_total_hits}/{fts_total_expected} hits, avg precision: {fts_avg_prec*100:.1f}%")
    print(f"Poly total: {poly_total_hits}/{poly_total_expected} hits, avg precision: {poly_avg_prec*100:.1f}%")
    print(f"Precision improvement: {(poly_avg_prec - fts_avg_prec)*100:+.1f}%")
    print(f"POLY_WINS = {poly_avg_prec > fts_avg_prec}")

    return {
        "fts_total_hits": fts_total_hits,
        "poly_total_hits": poly_total_hits,
        "fts_avg_precision": fts_avg_prec,
        "poly_avg_precision": poly_avg_prec,
        "improvement": poly_avg_prec - fts_avg_prec,
        "poly_wins": poly_avg_prec > fts_avg_prec,
    }


if __name__ == "__main__":
    result = run_experiment()
    with open("experiment_2_results.json", "w") as f:
        json.dump(result, f, indent=2)
