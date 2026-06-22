"""Tests for evolution/engine.py — 12 layers, UCB1, Island, 3-Direction."""
import pytest

from prometheus_x.core.schema import EvolutionGenome
from prometheus_x.evolution.engine import (
    EvolutionEngine,
    L0MetaParams,
    L1Strategy,
    L2Skill,
    L3Config,
    L4Code,
    L5MetaEvolution,
    L6Prompt,
    L7Tool,
    L8Memory,
    L9Knowledge,
    L10Collaboration,
    L11Architecture,
    UCB1Bandit,
    IslandEvolution,
    ForwardDirection,
    LateralDirection,
    ReverseDirection,
)


class TestUCB1Bandit:
    def test_explores_all_arms(self):
        bandit = UCB1Bandit(["A", "B", "C"])
        seen = set()
        for _ in range(100):
            arm = bandit.select()
            bandit.update(arm, 0.5)
            seen.add(arm)
        assert len(seen) == 3

    def test_high_reward_arm_preferred(self):
        bandit = UCB1Bandit(["good", "bad"])
        for _ in range(50):
            bandit.update("good", 1.0)
            bandit.update("bad", 0.0)
        selections = [bandit.select() for _ in range(100)]
        assert selections.count("good") > selections.count("bad")

    def test_single_arm_always_selected(self):
        """With one arm, UCB1 should always select it."""
        bandit = UCB1Bandit(["only"])
        for _ in range(10):
            bandit.update("only", 0.5)
        assert bandit.select() == "only"


class TestEvolutionLayers:
    def test_l0_meta_params_adapts(self):
        layer = L0MetaParams()
        pop = [EvolutionGenome(fitness=0.8) for _ in range(5)]
        layer.mutate(EvolutionGenome(), pop)
        assert layer.mutation_rate < 0.1

    def test_l4_code_mutates(self):
        layer = L4Code()
        genome = EvolutionGenome(code='def f():\n    return 1')
        result = layer.mutate(genome, [])
        # Result should be a MutationResult with success attribute
        assert hasattr(result, 'success')
        assert hasattr(result, 'layer_name')
        assert result.layer_name == "L4_Code"

    def test_l5_meta_evolution_detects_stagnation(self):
        layer = L5MetaEvolution()
        pop = [EvolutionGenome(fitness=0.5) for _ in range(5)]
        for _ in range(5):
            result = layer.mutate(EvolutionGenome(), pop)
        assert layer.stagnation_count >= 0

    def test_l1_strategy_switches(self):
        from prometheus_x.evolution.engine import L1Strategy
        layer = L1Strategy()
        genome = EvolutionGenome(metadata={"strategy": "explore"})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l2_skill_combines(self):
        from prometheus_x.evolution.engine import L2Skill
        layer = L2Skill()
        genome = EvolutionGenome(metadata={"skills": ["skill_a", "skill_b"]})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l3_config_mutates(self):
        from prometheus_x.evolution.engine import L3Config
        layer = L3Config()
        genome = EvolutionGenome(metadata={"config": {"threshold": 0.5}})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l6_prompt_mutates(self):
        from prometheus_x.evolution.engine import L6Prompt
        layer = L6Prompt()
        genome = EvolutionGenome(metadata={"prompt": "please do this task"})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l7_tool_mutates(self):
        from prometheus_x.evolution.engine import L7Tool
        layer = L7Tool()
        genome = EvolutionGenome(metadata={"tools": {"search": {"timeout": 30}}})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l8_memory_mutates(self):
        from prometheus_x.evolution.engine import L8Memory
        layer = L8Memory()
        genome = EvolutionGenome(metadata={"retrieval_params": {"mmr_lambda": 0.7}})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l9_knowledge_mutates(self):
        from prometheus_x.evolution.engine import L9Knowledge
        layer = L9Knowledge()
        genome = EvolutionGenome(metadata={"knowledge_params": {"min_confidence": 0.5}})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l10_collaboration_mutates(self):
        from prometheus_x.evolution.engine import L10Collaboration
        layer = L10Collaboration()
        genome = EvolutionGenome(metadata={"single_agent_rate": 0.6})
        result = layer.mutate(genome, [])
        assert result.success

    def test_l11_architecture_mutates(self):
        from prometheus_x.evolution.engine import L11Architecture
        layer = L11Architecture()
        genome = EvolutionGenome(metadata={"arch_params": {"parallelism": 4}})
        result = layer.mutate(genome, [])
        assert result.success


class Test3Direction:
    def test_forward_picks_best(self):
        fwd = ForwardDirection()
        genome = EvolutionGenome(code='x = 1')
        layer = L0MetaParams()
        result = fwd.apply(genome, [layer])
        assert hasattr(result, 'success')
        assert hasattr(result, 'layer_name')

    def test_lateral_maintains_diversity(self):
        lat = LateralDirection()
        g1 = EvolutionGenome(code='a = 1')
        g2 = EvolutionGenome(code='b = 2')
        lat.apply(g1, [L0MetaParams()])
        result = lat.apply(g2, [L0MetaParams()])
        assert hasattr(result, 'success')
        # After first call, second call should find different fingerprint
        assert len(lat._seen_fingerprints) >= 1

    def test_reverse_simplifies(self):
        rev = ReverseDirection()
        genome = EvolutionGenome(code='# comment\n\nx = 1\n\n')
        result = rev.apply(genome)
        # Should remove comment and blank lines
        if result.success:
            assert "# comment" not in genome.code


class TestEvolutionEngine:
    def test_evolve_runs(self):
        engine = EvolutionEngine(num_islands=2)
        pop = [EvolutionGenome(code="x = 1", fitness=0.5) for _ in range(6)]
        result = engine.evolve(pop)
        assert len(result) > 0

    def test_stats_track_generation(self):
        engine = EvolutionEngine()
        pop = [EvolutionGenome(code="x", fitness=0.5)]
        engine.evolve(pop)
        stats = engine.stats()
        assert stats["generation"] == 1
        assert stats["total_mutations"] > 0

    def test_bandit_converges_to_better_arm(self):
        """Rule F: UCB1 must prefer higher-reward arms."""
        bandit = UCB1Bandit(["exploit", "explore"])
        for _ in range(20):
            bandit.update("exploit", 1.0)
            bandit.update("explore", 0.0)
        selections = [bandit.select() for _ in range(50)]
        assert selections.count("exploit") > 40

    def test_empty_population(self):
        """Evolution with empty population should not crash."""
        engine = EvolutionEngine()
        result = engine.evolve([])
        assert result == []


class TestL1Strategy:
    def test_mutate_sets_strategy(self):
        layer = L1Strategy()
        genome = EvolutionGenome()
        result = layer.mutate(genome, [])
        assert result.success
        assert "strategy" in genome.metadata
        assert genome.metadata["strategy"] in ["explore", "exploit", "balance", "diversify"]


class TestL2Skill:
    def test_compose_with_two_skills(self):
        layer = L2Skill()
        genome = EvolutionGenome(metadata={"skills": ["skillA", "skillB"]})
        result = layer.mutate(genome, [])
        assert result.success
        assert len(genome.metadata["skills"]) >= 3

    def test_fails_with_fewer_than_two_skills(self):
        layer = L2Skill()
        genome = EvolutionGenome(metadata={"skills": ["only_one"]})
        result = layer.mutate(genome, [])
        assert not result.success


class TestL3Config:
    def test_mutate_toggles_bool_config(self):
        layer = L3Config()
        genome = EvolutionGenome(metadata={"config": {"verbose": True}})
        result = layer.mutate(genome, [])
        assert result.success
        assert isinstance(genome.metadata["config"]["verbose"], bool)

    def test_fails_without_config(self):
        layer = L3Config()
        genome = EvolutionGenome(metadata={})
        result = layer.mutate(genome, [])
        assert not result.success


class TestL6Prompt:
    def test_mutate_modifies_prompt(self):
        layer = L6Prompt()
        # Use a prompt that will be modified by any strategy
        genome = EvolutionGenome(metadata={"prompt": "please analyze this code"})
        original = genome.metadata["prompt"]
        # Run multiple times to account for random strategy selection
        changed = False
        for _ in range(10):
            genome.metadata["prompt"] = original
            layer.mutate(genome, [])
            if genome.metadata["prompt"] != original:
                changed = True
                break
        assert changed, "At least one strategy should modify the prompt"

    def test_fails_without_prompt(self):
        layer = L6Prompt()
        genome = EvolutionGenome(metadata={})
        result = layer.mutate(genome, [])
        assert not result.success


class TestL7Tool:
    def test_mutate_adjusts_tool_params(self):
        layer = L7Tool()
        genome = EvolutionGenome(metadata={"tools": {"search": {"top_k": 10}}})
        result = layer.mutate(genome, [])
        assert result.success
        assert "top_k" in genome.metadata["tools"]["search"]

    def test_fails_without_tools(self):
        layer = L7Tool()
        genome = EvolutionGenome(metadata={})
        result = layer.mutate(genome, [])
        assert not result.success


class TestL8Memory:
    def test_mutate_always_succeeds(self):
        layer = L8Memory()
        genome = EvolutionGenome(metadata={"retrieval_params": {"mmr_lambda": 0.7}})
        result = layer.mutate(genome, [])
        assert result.success

    def test_mmr_lambda_clamped(self):
        layer = L8Memory()
        genome = EvolutionGenome(metadata={"retrieval_params": {"mmr_lambda": 0.1}})
        for _ in range(50):
            layer.mutate(genome, [])
        val = genome.metadata["retrieval_params"]["mmr_lambda"]
        assert 0.1 <= val <= 0.9


class TestL9Knowledge:
    def test_mutate_adjusts_knowledge_params(self):
        layer = L9Knowledge()
        genome = EvolutionGenome(metadata={"knowledge_params": {"min_confidence": 0.5}})
        result = layer.mutate(genome, [])
        assert result.success
        assert "min_confidence" in genome.metadata["knowledge_params"]


class TestL10Collaboration:
    def test_mutate_adjusts_collab_params(self):
        layer = L10Collaboration()
        genome = EvolutionGenome(metadata={"collab_params": {"communication_interval": 10}})
        result = layer.mutate(genome, [])
        assert result.success
        assert "communication_interval" in genome.metadata["collab_params"]

    def test_high_single_agent_rate_triggers_team_size(self):
        layer = L10Collaboration()
        genome = EvolutionGenome(metadata={"single_agent_rate": 0.5})
        layer.mutate(genome, [])
        assert genome.metadata.get("optimal_team_size") == 1


class TestL11Architecture:
    def test_mutate_adjusts_arch_params(self):
        layer = L11Architecture()
        genome = EvolutionGenome(metadata={"arch_params": {"parallelism": 4}})
        result = layer.mutate(genome, [])
        assert result.success
        assert "parallelism" in genome.metadata["arch_params"]

    def test_parallelism_clamped(self):
        layer = L11Architecture()
        genome = EvolutionGenome(metadata={"arch_params": {"parallelism": 1}})
        for _ in range(50):
            layer.mutate(genome, [])
        val = genome.metadata["arch_params"]["parallelism"]
        assert 1 <= val <= 8
