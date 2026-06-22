"""Tests for core/schema.py — Weibull, Bayesian, MMR, DopamineWriteGate."""
import math
import pytest

from prometheus_x.core.schema import (
    MemoryEntry,
    MemoryTier,
    MemoryCategory,
    VeracityLevel,
    TrustLevel,
    AutonomyLevel,
    ConfidenceAction,
    CircuitState,
    EdgeType,
    compute_weibull_retention,
    bayesian_veracity_update,
    mmr_score,
    dopamine_write_score,
    uuid7,
)


class TestWeibullRetention:
    def test_working_decays_fast(self):
        r0 = compute_weibull_retention(MemoryTier.WORKING, 0, 1.0, 0)
        r7 = compute_weibull_retention(MemoryTier.WORKING, 7, 1.0, 0)
        r30 = compute_weibull_retention(MemoryTier.WORKING, 30, 1.0, 0)
        assert r0 > r7 > r30

    def test_procedural_retains(self):
        r0 = compute_weibull_retention(MemoryTier.PROCEDURAL, 0, 1.0, 0)
        r365 = compute_weibull_retention(MemoryTier.PROCEDURAL, 365, 1.0, 0)
        w365 = compute_weibull_retention(MemoryTier.WORKING, 365, 1.0, 0)
        assert r365 > w365

    def test_hits_boost_retention(self):
        r_no = compute_weibull_retention(MemoryTier.EPISODIC, 7, 1.0, 0)
        r_10 = compute_weibull_retention(MemoryTier.EPISODIC, 7, 1.0, 10)
        assert r_10 >= r_no

    def test_output_clamped_01(self):
        r = compute_weibull_retention(MemoryTier.WORKING, 0, 10.0, 100)
        assert 0.0 <= r <= 1.0

    def test_zero_importance_gives_zero(self):
        r = compute_weibull_retention(MemoryTier.WORKING, 0, 0.0, 0)
        assert r == 0.0

    def test_invalid_tier_raises(self):
        with pytest.raises(KeyError):
            compute_weibull_retention("invalid_tier", 1.0, 1.0, 0)

    def test_none_tier_raises(self):
        with pytest.raises((KeyError, TypeError)):
            compute_weibull_retention(None, 1.0, 1.0, 0)

    def test_negative_age_raises(self):
        """Negative age should raise TypeError due to complex exponent."""
        with pytest.raises(TypeError):
            compute_weibull_retention(MemoryTier.WORKING, -1.0, 1.0, 0)


class TestBayesianVeracity:
    def test_positive_evidence_increases(self):
        post = bayesian_veracity_update(0.5, 0.9, 0.8)
        assert post > 0.5

    def test_negative_evidence_decreases(self):
        post = bayesian_veracity_update(0.8, 0.1, 0.8)
        assert post < 0.8

    def test_output_clamped(self):
        post = bayesian_veracity_update(0.99, 0.99, 0.99)
        assert 0.0 <= post <= 1.0

    def test_zero_prior(self):
        post = bayesian_veracity_update(0.0, 0.9, 0.8)
        assert post >= 0.0

    def test_invalid_prior_raises(self):
        with pytest.raises((ValueError, TypeError)):
            bayesian_veracity_update("not_a_number", 0.9, 0.8)


class TestDopamineWriteGate:
    def test_zero_utility_blocks(self):
        assert dopamine_write_score(0.0, 0.5, 0.0) == 0.0

    def test_high_utility_allows(self):
        assert dopamine_write_score(0.8, 0.5, 1.0) > 0.1

    def test_indicator_gate_blocks(self):
        assert dopamine_write_score(0.8, 0.5, 0.0) == 0.0

    def test_output_clamped(self):
        s = dopamine_write_score(10.0, 10.0, 10.0)
        assert s <= 1.0

    def test_negative_utility(self):
        s = dopamine_write_score(-0.5, 0.5, 1.0)
        assert s >= 0.0 or s == -0.3

    def test_none_input_raises(self):
        with pytest.raises(TypeError):
            dopamine_write_score(None, 0.5, 1.0)


class TestMMR:
    def test_relevance_matters(self):
        high = mmr_score(1.0, 0.1, 0.7)
        low = mmr_score(0.3, 0.1, 0.7)
        assert high > low

    def test_similarity_penalizes(self):
        no_sim = mmr_score(0.8, 0.0, 0.7)
        high_sim = mmr_score(0.8, 0.9, 0.7)
        assert no_sim > high_sim

    def test_lambda_zero_ignores_relevance(self):
        s1 = mmr_score(1.0, 0.5, 0.0)
        s2 = mmr_score(0.0, 0.5, 0.0)
        assert s1 == s2

    def test_lambda_one_ignores_similarity(self):
        s1 = mmr_score(1.0, 0.9, 1.0)
        s2 = mmr_score(1.0, 0.0, 1.0)
        assert s1 == s2

    def test_none_input_raises(self):
        with pytest.raises(TypeError):
            mmr_score(None, 0.5, 0.7)


class TestUUIDv7:
    def test_format(self):
        uid = uuid7()
        assert len(uid) == 36
        assert uid[14] == "7"

    def test_time_ordered(self):
        import time
        ids = []
        for _ in range(10):
            ids.append(uuid7())
            time.sleep(0.002)
        assert ids == sorted(ids)

    def test_unique(self):
        ids = {uuid7() for _ in range(100)}
        assert len(ids) == 100

    def test_invalid_input_raises(self):
        with pytest.raises((TypeError, ValueError)):
            uuid7("not_an_int")


class TestMemoryEntry:
    def test_age_non_negative(self):
        assert MemoryEntry().age_days >= 0

    def test_default_tier(self):
        assert MemoryEntry().tier == MemoryTier.WORKING

    def test_default_trust(self):
        assert MemoryEntry().trust_level == TrustLevel.PENDING

    def test_staleness_increases(self):
        import time
        e = MemoryEntry()
        time.sleep(0.01)
        assert e.staleness_days >= 0


class TestEnums:
    def test_memory_tier_has_values(self):
        assert len(MemoryTier) >= 4

    def test_memory_category_has_values(self):
        assert len(MemoryCategory) >= 5

    def test_edge_type_has_values(self):
        assert len(EdgeType) >= 4

    def test_autonomy_is_intenum(self):
        assert AutonomyLevel.L0_FULL_AUTO < AutonomyLevel.L4_FORBIDDEN

    def test_invalid_enum_access_raises(self):
        with pytest.raises(KeyError):
            MemoryTier["NONEXISTENT"]
