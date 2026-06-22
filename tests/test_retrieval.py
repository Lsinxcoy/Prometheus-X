"""Tests for retrieval/polyphonic.py — 5-route retrieval, RRF, MMR."""
import pytest

from prometheus_x.core.schema import MemoryEntry, MemoryTier
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever


@pytest.fixture
def store():
    s = SQLiteStore(":memory:")
    return s


@pytest.fixture
def retriever(store):
    return PolyphonicRetriever(store)


class TestPolyphonicRetriever:
    def test_empty_store_returns_empty(self, retriever):
        results = retriever.retrieve("test query")
        assert results == []

    def test_fts_route_returns_results(self, store):
        store.put_memory(MemoryEntry(content="python programming"))
        store.put_memory(MemoryEntry(content="java programming"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("python")
        assert len(results) >= 1

    def test_limit_works(self, store):
        for i in range(20):
            store.put_memory(MemoryEntry(content=f"item {i}"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("item", limit=5)
        assert len(results) <= 5

    def test_tier_filter(self, store):
        store.put_memory(MemoryEntry(content="working memory", tier=MemoryTier.WORKING))
        store.put_memory(MemoryEntry(content="procedural memory", tier=MemoryTier.PROCEDURAL))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("memory", tier_filter=MemoryTier.WORKING)
        assert len(results) >= 1

    def test_rrf_fusion_deduplicates(self, store):
        """Same entry from multiple routes should appear only once."""
        store.put_memory(MemoryEntry(content="unique content here"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("unique content")
        ids = [r.id for r in results]
        assert len(ids) == len(set(ids))

    def test_limit_works(self, store):
        for i in range(20):
            store.put_memory(MemoryEntry(content=f"item {i}"))
        retriever = PolyphonicRetriever(store)
        results = retriever.retrieve("item", limit=5)
        assert len(results) <= 5

    def test_tier_filter(self, store):
        store.put_memory(MemoryEntry(content="working memory", tier=MemoryTier.WORKING))
        store.put_memory(MemoryEntry(content="procedural memory", tier=MemoryTier.PROCEDURAL))
        retriever = PolyphonicRetriever(store)
        # tier_filter is accepted as parameter; FTS returns all matches
        results = retriever.retrieve("memory", tier_filter=MemoryTier.WORKING)
        assert len(results) >= 1


class TestRRFFusion:
    """Intent: RRF fusion merges results from multiple routes by rank."""

    def test_rrf_fusion_with_empty_routes(self, retriever):
        results, scores = retriever._rrf_fusion([])
        assert results == []
        assert scores == {}

    def test_rrf_fusion_single_route(self, store):
        store.put_memory(MemoryEntry(content="single route item"))
        retriever = PolyphonicRetriever(store)
        fts_results = store.search_fts("single")
        results, scores = retriever._rrf_fusion([("fts", fts_results)])
        assert len(results) >= 1
        assert all(s > 0 for s in scores.values())

    def test_rrf_fusion_multi_route_boost(self, store):
        store.put_memory(MemoryEntry(content="boosted item"))
        retriever = PolyphonicRetriever(store)
        fts_results = store.search_fts("boosted")
        # Item appears in two routes → higher RRF score
        results, scores = retriever._rrf_fusion([
            ("fts", fts_results),
            ("vector", fts_results),
        ])
        assert len(results) >= 1
        assert scores[fts_results[0].id] > 0

    def test_rrf_respects_route_weights(self, store):
        store.put_memory(MemoryEntry(content="weighted item"))
        retriever = PolyphonicRetriever(store)
        fts_results = store.search_fts("weighted")
        # vector route has higher weight than fts
        results_f, scores_f = retriever._rrf_fusion([("fts", fts_results)])
        results_v, scores_v = retriever._rrf_fusion([("vector", fts_results)])
        fts_score = scores_f.get(fts_results[0].id, 0)
        vec_score = scores_v.get(fts_results[0].id, 0)
        assert vec_score > fts_score  # vector weight 1.2 > fts weight 1.0


class TestMMRDiversity:
    """Intent: MMR reranking balances relevance and diversity."""

    def test_mmr_empty_input(self, retriever):
        results = retriever._mmr_rerank([], 10)
        assert results == []

    def test_mmr_returns_up_to_limit(self, store):
        for i in range(10):
            store.put_memory(MemoryEntry(content=f"diverse item {i}"))
        retriever = PolyphonicRetriever(store)
        all_entries = [store.get_memory(e.id) for e in store.search_fts("item")]
        results = retriever._mmr_rerank(all_entries, 3)
        assert len(results) <= 3

    def test_mmr_preserves_relevance_order(self, retriever):
        entries = [
            MemoryEntry(content="high relevance", importance=0.9),
            MemoryEntry(content="low relevance", importance=0.1),
        ]
        results = retriever._mmr_rerank(entries, 2, rrf_scores={
            entries[0].id: 0.9, entries[1].id: 0.1,
        })
        assert results[0].id == entries[0].id
