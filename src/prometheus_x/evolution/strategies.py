"""Prometheus X — Evolution Strategies

UCB1 Bandit selection, Island parallel evolution, and 3-direction evolution.
Extracted from engine.py for modularity.
"""

from __future__ import annotations

import hashlib
import math
import random
import threading

from prometheus_x.core.schema import EvolutionGenome

from prometheus_x.evolution.layers import EvolutionLayer, MutationResult


# ---------------------------------------------------------------------------
# UCB1 Bandit Layer Selection (from Prometheus V9 layer_infra.py)
# ---------------------------------------------------------------------------

class UCB1Bandit:
    """UCB1 formula for learning-based layer selection."""

    def __init__(self, arm_names: list[str]) -> None:
        self._arms = arm_names
        self._stats: dict[str, dict] = {
            name: {"pulls": 1, "total_reward": 0.0}
            for name in arm_names
        }

    def select(self) -> str:
        """Select the best arm using the UCB1 formula."""
        total_pulls = sum(s["pulls"] for s in self._stats.values())
        best = max(
            self._arms,
            key=lambda arm: (
                self._stats[arm]["total_reward"] / self._stats[arm]["pulls"]
                + math.sqrt(2 * math.log(total_pulls) / self._stats[arm]["pulls"])
            ),
        )
        return best

    def update(self, arm: str, reward: float) -> None:
        """Update the reward statistics for a given arm."""
        self._stats[arm]["pulls"] += 1
        self._stats[arm]["total_reward"] += reward


# ---------------------------------------------------------------------------
# Island Parallel Evolution (from CIP_Hermes_v2 core/parallel.py:119-253)
# ---------------------------------------------------------------------------

class IslandEvolution:
    """Multi-island parallel evolution with ring migration."""

    def __init__(self, layers: list[EvolutionLayer], num_islands: int = 4, migration_interval: int = 10) -> None:
        self._layers = layers
        self._num_islands = num_islands
        self._migration_interval = migration_interval
        self._generation = 0
        self._populations: list[list[EvolutionGenome]] = [[] for _ in range(num_islands)]

    def evolve(self, initial_population: list[EvolutionGenome]) -> list[EvolutionGenome]:
        """Run island evolution for one generation."""
        self._generation += 1

        for i, genome in enumerate(initial_population):
            island_idx = i % self._num_islands
            self._populations[island_idx].append(genome)

        def evolve_island(idx: int) -> None:
            island_pop = self._populations[idx]
            for genome in island_pop:
                layer = random.choice(self._layers)
                result = layer.mutate(genome, island_pop)
                if result.success:
                    genome.fitness += result.delta_fitness

        threads = [threading.Thread(target=evolve_island, args=(i,)) for i in range(self._num_islands)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        if self._generation % self._migration_interval == 0:
            self._ring_migrate()

        all_genomes = []
        for pop in self._populations:
            all_genomes.extend(pop)
        return all_genomes

    def _ring_migrate(self) -> None:
        """Migrate top 10% from each island to the next (ring topology)."""
        for i in range(self._num_islands):
            if not self._populations[i]:
                continue
            sorted_pop = sorted(self._populations[i], key=lambda g: g.fitness, reverse=True)
            migrants = sorted_pop[:max(1, len(sorted_pop) // 10)]
            next_island = (i + 1) % self._num_islands
            self._populations[next_island].extend(migrants)


# ---------------------------------------------------------------------------
# 3-Direction Evolution (from CIP_Hermes_v2 core/direction.py:71-270)
# ---------------------------------------------------------------------------

class ForwardDirection:
    """Progressive refinement toward known objectives."""
    def apply(self, genome: EvolutionGenome, layers: list[EvolutionLayer]) -> MutationResult:
        """Apply forward mutation by selecting the best result across layers."""
        best_result = MutationResult(success=False)
        for layer in layers:
            result = layer.mutate(genome, [])
            if result.success and result.delta_fitness > best_result.delta_fitness:
                best_result = result
        return best_result


class LateralDirection:
    """Exploratory search maintaining diversity."""
    def __init__(self) -> None:
        self._seen_fingerprints: set[str] = set()

    def apply(self, genome: EvolutionGenome, layers: list[EvolutionLayer]) -> MutationResult:
        """Apply lateral mutation with duplicate detection via fingerprinting."""
        layer = random.choice(layers)
        result = layer.mutate(genome, [])
        if result.success:
            fp = hashlib.sha256(genome.code.encode()).hexdigest()[:16]
            if fp in self._seen_fingerprints:
                return MutationResult(success=False, mutation_type="duplicate")
            self._seen_fingerprints.add(fp)
        return result


class ReverseDirection:
    """Backtrack simplification — remove complexity.
    Unique to CIP_Hermes_v2, extremely rare in evolution systems."""

    def apply(self, genome: EvolutionGenome) -> MutationResult:
        """Apply reverse simplification by removing comments and blank lines."""
        if not genome.code:
            return MutationResult(success=False)
        lines = genome.code.split("\n")
        simplified = [l for l in lines if l.strip() and not l.strip().startswith("#")]
        if len(simplified) < len(lines):
            genome.code = "\n".join(simplified)
            return MutationResult(success=True, mutation_type="reverse_simplify")
        return MutationResult(success=False)
