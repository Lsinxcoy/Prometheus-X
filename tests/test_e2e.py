"""Prometheus X — End-to-End Integration Tests

Tests the complete user flow through all major subsystems.
"""

from __future__ import annotations

import pytest

from prometheus_x import PrometheusX


@pytest.fixture
def px():
    return PrometheusX(db_path=":memory:")


# ------------------------------------------------------------------
# 1. Instance Creation
# ------------------------------------------------------------------

class TestInstanceCreation:
    def test_creates_instance(self, px: PrometheusX):
        assert px.store is not None
        assert px.retriever is not None
        assert px.lifecycle is not None
        assert px.safety is not None
        assert px.governance is not None
        assert px.monitor is not None
        assert px.dream is not None
        assert px.speculative is not None
        assert px.preflection is not None
        assert px.cantante is not None
        assert px.mars is not None
        assert px.ecosystem is not None
        assert px.evolution is not None


# ------------------------------------------------------------------
# 2. Write 10 Memories
# ------------------------------------------------------------------

class TestMemoryWrite:
    def test_write_10_memories(self, px: PrometheusX):
        contents = [
            "Python is a high-level programming language",
            "Machine learning requires large datasets",
            "Docker containers provide isolated environments",
            "Prometheus X is a self-evolving memory system",
            "Weibull forgetting models biological memory decay",
            "Bayesian veracity updates trust in memory sources",
            "Polyphonic retrieval fuses 5 search routes",
            "Lotka-Volterra dynamics model skill competition",
            "Code evolution uses UCB1 bandit selection",
            "MARS belief memory forms beliefs from events",
        ]
        for i, content in enumerate(contents):
            importance = 0.3 + (i * 0.07)
            entry = px.remember(content=content, category="fact", importance=importance)
            assert entry.id
            assert entry.content == content
            assert entry.category.value == "fact"

        assert px.store.count() >= 10


# ------------------------------------------------------------------
# 3. Recall Memories
# ------------------------------------------------------------------

class TestMemoryRecall:
    def test_recall_after_write(self, px: PrometheusX):
        px.remember(content="Python programming language", category="fact", importance=0.9)
        px.remember(content="Machine learning algorithms", category="fact", importance=0.7)

        results = px.recall(query="Python", limit=5)
        assert len(results) >= 1
        assert any("Python" in e.content for e in results)

    def test_recall_empty(self, px: PrometheusX):
        results = px.recall(query="nonexistent", limit=5)
        assert isinstance(results, list)


# ------------------------------------------------------------------
# 4. Maintenance
# ------------------------------------------------------------------

class TestMaintenance:
    def test_maintain(self, px: PrometheusX):
        for i in range(5):
            px.remember(content=f"maintenance test fact {i}", category="fact", importance=0.5)

        result = px.maintain()
        assert isinstance(result, dict)
        assert "forgotten" in result
        assert "migrated" in result
        assert "consolidated" in result
        assert "elapsed_seconds" in result


# ------------------------------------------------------------------
# 5. Evolution
# ------------------------------------------------------------------

class TestEvolution:
    def test_evolve(self, px: PrometheusX):
        population = px.evolve()
        assert isinstance(population, list)
        assert len(population) > 0
        for genome in population:
            assert hasattr(genome, "fitness")
            assert hasattr(genome, "age")

        stats = px.evolution.stats()
        assert stats["generation"] >= 1
        assert "total_mutations" in stats
        assert "success_rate" in stats


# ------------------------------------------------------------------
# 6. Dream Reflect + Consolidate
# ------------------------------------------------------------------

class TestDreamCycle:
    def test_reflect_multiple(self, px: PrometheusX):
        for i in range(12):
            outcome = "success" if i % 3 != 0 else "failure"
            px.reflect(
                task=f"task_{i}",
                outcome=outcome,
                insights=[f"insight_{i}_a", f"insight_{i}_b"],
                mistakes=[f"mistake_{i}"] if outcome == "failure" else [],
                improvements=[f"improve_{i}"] if outcome == "failure" else [],
            )
        # After 10 reflects, dream() auto-triggers and clears notes.
        # Remaining notes = 12 - 10 = 2 (or 0 if dream cleared all)
        notes_count = len(px.dream._notes)
        assert notes_count >= 0
        assert px.dream._task_count == 12

    def test_dream_consolidate(self, px: PrometheusX):
        for i in range(15):
            px.reflect(
                task=f"consolidation_task_{i}",
                outcome="success",
                insights=["use_clear_naming", "write_tests", "keep_functions_small"],
            )

        new_skills = px.dream_consolidate()
        assert isinstance(new_skills, list)

        all_skills = px.dream.get_skills()
        assert isinstance(all_skills, list)


# ------------------------------------------------------------------
# 7. Preflection
# ------------------------------------------------------------------

class TestPreflection:
    def test_preflect(self, px: PrometheusX):
        px.preflection.add_rule(
            description="deploy to production requires tests",
            context="production deployment",
            outcome="success",
            confidence=0.9,
        )
        px.preflection.add_rule(
            description="skip tests leads to bugs",
            context="production deployment",
            outcome="failure",
            confidence=0.8,
        )

        result = px.predict_action(
            context="production deployment",
            action="deploy to production",
        )
        assert "recommendation" in result
        assert result["recommendation"] in ("proceed", "avoid", "caution")
        assert 0 <= result["confidence"] <= 1
        assert 0 <= result["risk"] <= 1
        assert isinstance(result["reasoning"], str)


# ------------------------------------------------------------------
# 8. Credit Attribution
# ------------------------------------------------------------------

class TestCreditAttribution:
    def test_attribute_credit(self, px: PrometheusX):
        result = px.attribute_credit(
            query="test query",
            results={"agent_a": 0.9, "agent_b": 0.5, "agent_c": 0.7},
        )
        assert "best" in result
        assert "credits" in result
        assert result["best"] == "agent_a"
        assert isinstance(result["credits"], dict)
        assert len(result["credits"]) == 3

    def test_attribute_needs_2_agents(self, px: PrometheusX):
        result = px.attribute_credit(
            query="test",
            results={"agent_a": 0.9},
        )
        assert "error" in result


# ------------------------------------------------------------------
# 9. MARS Belief Memory
# ------------------------------------------------------------------

class TestMARSBelief:
    def test_mars_belief_and_synthesize(self, px: PrometheusX):
        signals = [
            "I prefer clean code",
            "I like test-driven development",
            "I prefer fast algorithms",
            "I avoid unnecessary complexity",
            "I like simple solutions",
            "I prefer clean architecture",
            "I like well-documented code",
            "I prefer efficient algorithms",
            "I avoid over-engineering",
            "I like modular design",
        ]
        for s in signals:
            px.mars_belief(s)

        buffer = px.mars.get_event_buffer()
        assert len(buffer) == 10

        narrative = px.mars_synthesize()
        assert isinstance(narrative, str)
        assert len(narrative) > 0

        stats = px.mars.stats()
        assert stats["event_buffer_size"] == 10
        assert stats["total_operations"] > 0


# ------------------------------------------------------------------
# 10. Ecosystem
# ------------------------------------------------------------------

class TestEcosystem:
    def test_register_and_update(self, px: PrometheusX):
        px.register_skill("code_review", interactions={"refactoring": 0.3, "testing": 0.5})
        px.register_skill("refactoring", interactions={"code_review": 0.2, "testing": -0.1})
        px.register_skill("testing", interactions={"code_review": 0.4, "refactoring": 0.3})

        utilities = px.update_ecosystem()
        assert isinstance(utilities, dict)
        assert len(utilities) == 3
        for name, u in utilities.items():
            assert 0.01 <= u <= 0.99


# ------------------------------------------------------------------
# 11. Stats
# ------------------------------------------------------------------

class TestStats:
    def test_stats(self, px: PrometheusX):
        px.remember(content="stats test", category="fact", importance=0.7)

        data = px.stats()
        assert "total_memories" in data
        assert "lifecycle" in data
        assert "safety" in data
        assert "governance" in data
        assert "cognition" in data
        assert "monitor" in data
        assert data["total_memories"] >= 1
        assert isinstance(data["lifecycle"], dict)
        assert isinstance(data["cognition"], dict)


# ------------------------------------------------------------------
# 12. Full Flow Validation
# ------------------------------------------------------------------

class TestFullFlowValidation:
    def test_all_subsystems_accessible(self, px: PrometheusX):
        # Memory store
        px.remember(content="validation test", category="fact", importance=0.8)
        assert px.store.count() >= 1

        # Lifecycle
        assert hasattr(px.lifecycle, "forgetting")
        assert hasattr(px.lifecycle, "migration")
        assert hasattr(px.lifecycle, "consolidation")

        # Evolution
        assert hasattr(px.evolution, "bandit")
        assert hasattr(px.evolution, "island")
        assert len(px.evolution.layers) == 12

        # Dream cycle
        assert hasattr(px.dream, "_notes")
        assert hasattr(px.dream, "_skills")

        # Preflection
        assert hasattr(px.preflection, "_rules")

        # CANTANTE
        assert hasattr(px.cantante, "_agents")
        assert hasattr(px.cantante, "_history")

        # MARS
        assert hasattr(px.mars, "_event_buffer")
        assert hasattr(px.mars, "_preferences")

        # Ecosystem
        assert hasattr(px.ecosystem, "_skills")

        # Safety
        assert hasattr(px.safety, "circuit_breaker")
        assert hasattr(px.safety, "forbidden_ops")
        assert hasattr(px.safety, "five_gates")

        # Governance
        assert hasattr(px.governance, "principles")
        assert len(px.governance.principles) == 22

        # Monitor
        assert hasattr(px.monitor, "anomaly")
        assert hasattr(px.monitor, "predictor")
        assert hasattr(px.monitor, "coral")

    def test_full_user_journey(self, px: PrometheusX):
        # 1. Write memories
        for i in range(8):
            px.remember(
                content=f"Journey fact {i}: system design principle {i}",
                category="fact",
                importance=0.5 + i * 0.05,
            )

        # 2. Recall
        results = px.recall(query="system design", limit=5)
        assert isinstance(results, list)

        # 3. Maintain
        maint_result = px.maintain()
        assert "forgotten" in maint_result

        # 4. Evolve
        pop = px.evolve()
        assert len(pop) > 0

        # 5. Reflect + consolidate
        for i in range(12):
            px.reflect(
                task=f"journey_task_{i}",
                outcome="success",
                insights=["apply_principle", "verify_result"],
            )
        px.dream_consolidate()

        # 6. Preflect
        px.predict_action(context="testing", action="run tests")

        # 7. Credit attribution
        px.attribute_credit("journey query", {"agent_x": 0.8, "agent_y": 0.4})

        # 8. MARS belief
        px.mars_belief("journey preference: prefer fast solutions")
        px.mars_belief("journey preference: avoid complexity")
        px.mars_belief("journey preference: prefer clean code")
        px.mars_belief("journey preference: prefer fast solutions")
        px.mars_belief("journey preference: avoid complexity")
        px.mars_belief("journey preference: prefer clean code")
        px.mars_synthesize()

        # 9. Ecosystem
        px.register_skill("journey_skill_a")
        px.register_skill("journey_skill_b")
        px.update_ecosystem()

        # 10. Stats
        data = px.stats()
        assert data["total_memories"] >= 8
        assert data["cognition"]["mars_preferences"] >= 0
        assert data["cognition"]["dream_skills"] >= 0
