"""Prometheus X V2 — SpeculativeEvolution 推测性进化

在推理输出中检测触发信号 → 分叉推测候选体 → 前缀条件化 → 弹性资源池 → 早终止
灵感来源：prometheus-v10 speculative_evolution.py + SpecGen (arXiv:2606.17518)
突破点：先猜后验证范式，大幅加速进化
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

from prometheus_x.core.constants import SPECULATIVE_EARLY_TERMINATION_THRESHOLD
from prometheus_x.core.schema import EvolutionGenome


TRIGGER_PATTERNS: dict[str, list[str]] = {
    "design_decision": ["therefore", "we choose", "optimal strategy", "the best approach"],
    "code_block": ["def ", "class ", "```", "import ", "async def "],
    "parameter_choice": ["alpha=", "threshold=", "ratio=", "learning_rate=", "batch_size="],
    "architecture_choice": ["we use", "the architecture", "the design", "we adopt"],
}


@dataclass
class ForkCandidate:
    trigger: str
    category: str
    layer: str
    genome: Optional[EvolutionGenome] = None
    fitness: Optional[float] = None
    created_at: float = field(default_factory=time.time)
    evaluated: bool = False


class SpeculativeEvolution:
    """推测性进化引擎：在推理过程中fork候选，而非串行等待。

    流程：
    1. 扫描推理输出中的触发信号
    2. 在触发点fork推测性候选
    3. 候选进入弹性资源池
    4. 早终止：候选适应度超过历史均值+阈值
    """

    def __init__(self, early_termination_threshold: float = SPECULATIVE_EARLY_TERMINATION_THRESHOLD) -> None:
        self._threshold = early_termination_threshold
        self._candidates: list[ForkCandidate] = []
        self._completed: list[ForkCandidate] = []
        self._fitness_history: list[float] = []

    def scan_for_triggers(
        self, reasoning_prefix: str, layer: str
    ) -> list[ForkCandidate]:
        """扫描推理输出中的触发信号，fork候选"""
        forks = []
        for category, patterns in TRIGGER_PATTERNS.items():
            for pattern in patterns:
                if pattern in reasoning_prefix.lower():
                    candidate = ForkCandidate(
                        trigger=pattern,
                        category=category,
                        layer=layer,
                    )
                    forks.append(candidate)
                    self._candidates.append(candidate)
        return forks

    def create_candidate(
        self, trigger: str, category: str, layer: str, genome: EvolutionGenome
    ) -> ForkCandidate:
        """创建推测性候选体"""
        candidate = ForkCandidate(
            trigger=trigger,
            category=category,
            layer=layer,
            genome=genome,
        )
        self._candidates.append(candidate)
        return candidate

    def evaluate_candidate(
        self, candidate: ForkCandidate, fitness: float
    ) -> bool:
        """评估候选体，检查是否触发早终止"""
        candidate.fitness = fitness
        candidate.evaluated = True
        self._completed.append(candidate)
        self._fitness_history.append(fitness)

        # 早终止：超过历史均值+阈值
        if len(self._fitness_history) >= 3:
            mean_fitness = sum(self._fitness_history[:-1]) / len(self._fitness_history[:-1])
            if fitness > mean_fitness + self._threshold:
                return True  # 早终止
        return False

    def get_pending(self) -> list[ForkCandidate]:
        """获取待评估的候选体"""
        return [c for c in self._candidates if not c.evaluated]

    def get_best(self) -> Optional[ForkCandidate]:
        """获取适应度最高的已评估候选"""
        evaluated = [c for c in self._completed if c.fitness is not None]
        if not evaluated:
            return None
        return max(evaluated, key=lambda c: c.fitness)

    def stats(self) -> dict:
        """Return statistics on speculative evolution candidates."""
        return {
            "total_candidates": len(self._candidates),
            "pending": len(self.get_pending()),
            "completed": len(self._completed),
            "avg_fitness": (
                sum(self._fitness_history) / len(self._fitness_history)
                if self._fitness_history else 0.0
            ),
        }
