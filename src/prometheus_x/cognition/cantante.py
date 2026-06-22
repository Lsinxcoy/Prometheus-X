"""Prometheus X V2 — CANTANTE 对比信用归因

多智能体系统中的对比信用归因：比较不同配置的rollout，将系统级奖励分解为每个智能体的更新信号
灵感来源：MSTAR-Pro-V4.0 cantante/
突破点：群体进化的公平性——谁该被奖励/惩罚
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class AgentContribution:
    agent_id: str
    config: dict
    rollout_rewards: list[float] = field(default_factory=list)
    credit: float = 0.0
    uses: int = 0

    @property
    def avg_reward(self) -> float:
        return sum(self.rollout_rewards) / max(len(self.rollout_rewards), 1)


@dataclass
class AttributionRecord:
    query: str
    best_agent: str
    worst_agent: str
    reward_gap: float
    credits: dict[str, float]
    timestamp: float = field(default_factory=time.time)


class CANTANTE:
    """对比信用归因引擎：公平分配多智能体系统的奖励。

    原理：
    1. 对同一查询，让多个智能体（不同配置）分别执行
    2. 比较它们的rollout结果
    3. 将系统级奖励分解为每个智能体的信用分数
    4. 信用分数用于指导后续配置选择
    """

    def __init__(self, credit_decay: float = 0.95) -> None:
        self._agents: dict[str, AgentContribution] = {}
        self._history: list[AttributionRecord] = []
        self._credit_decay = credit_decay

    def register_agent(self, agent_id: str, config: dict | None = None) -> None:
        """注册智能体"""
        if agent_id not in self._agents:
            self._agents[agent_id] = AgentContribution(
                agent_id=agent_id, config=config or {}
            )

    def attribute(
        self, query: str, results: dict[str, float]
    ) -> AttributionRecord:
        """对比归因：给定查询和各智能体的奖励，分配信用

        Args:
            query: 查询内容
            results: {agent_id: reward} 各智能体的奖励
        """
        if len(results) < 2:
            raise ValueError("Need at least 2 agents for comparison")

        # 找最佳和最差
        sorted_agents = sorted(results.items(), key=lambda x: x[1], reverse=True)
        best_id, best_reward = sorted_agents[0]
        worst_id, worst_reward = sorted_agents[-1]
        reward_gap = best_reward - worst_reward

        # 分配信用：对比学习
        credits = {}
        mean_reward = sum(results.values()) / len(results)
        for agent_id, reward in results.items():
            # 信用 = (奖励 - 均值) / 奖励差距
            if reward_gap > 0:
                credit = (reward - mean_reward) / reward_gap
            else:
                credit = 0.0
            credits[agent_id] = credit

            # 更新智能体
            if agent_id in self._agents:
                agent = self._agents[agent_id]
                agent.rollout_rewards.append(reward)
                agent.credit += credit
                agent.uses += 1

        record = AttributionRecord(
            query=query,
            best_agent=best_id,
            worst_agent=worst_id,
            reward_gap=reward_gap,
            credits=credits,
        )
        self._history.append(record)
        return record

    def get_agent_credit(self, agent_id: str) -> float:
        """获取智能体的累积信用"""
        if agent_id in self._agents:
            return self._agents[agent_id].credit
        return 0.0

    def get_best_agent(self) -> Optional[str]:
        """获取信用最高的智能体"""
        if not self._agents:
            return None
        return max(self._agents.keys(), key=lambda a: self._agents[a].credit)

    def decay_credits(self) -> None:
        """衰减所有智能体的信用"""
        for agent in self._agents.values():
            agent.credit *= self._credit_decay

    def stats(self) -> dict:
        """Return credit attribution statistics across all agents."""
        return {
            "total_agents": len(self._agents),
            "total_attributions": len(self._history),
            "agents": {
                aid: {"credit": a.credit, "uses": a.uses, "avg_reward": a.avg_reward}
                for aid, a in self._agents.items()
            },
        }
