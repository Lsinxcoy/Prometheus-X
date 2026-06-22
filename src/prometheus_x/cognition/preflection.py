"""Prometheus X V2 — PreflectionEngine 预反射引擎

动作执行前预测后果。RuleBank + UCB检索 → 语义信用分配 → 风险评估
灵感来源：prometheus-v11 preflection.py
突破点：先想再做的数学实现，从自身经验中学习规则
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from enum import Enum

from prometheus_x.core.constants import PREFLECTION_UCB_EXPLORATION


class Recommendation(Enum):
    PROCEED = "proceed"
    AVOID = "avoid"
    CAUTION = "caution"


@dataclass
class Rule:
    id: str = ""
    description: str = ""
    context: str = ""
    outcome: str = ""  # "success" | "failure"
    confidence: float = 0.5
    uses: int = 0
    last_used: float = field(default_factory=time.time)
    reward: float = 0.0


@dataclass
class PreflectionResult:
    recommendation: Recommendation
    confidence: float
    matching_rules: list[Rule]
    risk_score: float
    reasoning: str


class PreflectionEngine:
    """预反射引擎：在执行前预测后果。

    流程：
    1. RuleBank存储历史规则（经验）
    2. UCB检索匹配当前上下文的规则
    3. 语义信用分配计算每个规则的权重
    4. 综合评估给出proceed/avoid/caution建议
    """

    def __init__(self, ucb_exploration: float = PREFLECTION_UCB_EXPLORATION) -> None:
        self._rules: list[Rule] = []
        self._ucb_exploration = ucb_exploration
        self._total_uses = 0
        self._rule_counter = 0

    def add_rule(
        self, description: str, context: str, outcome: str, confidence: float = 0.5
    ) -> Rule:
        """添加新规则到RuleBank"""
        rule = Rule(
            id=f"rule_{self._rule_counter}",
            description=description,
            context=context,
            outcome=outcome,
            confidence=confidence,
        )
        self._rules.append(rule)
        self._rule_counter += 1
        return rule

    def predict(self, context: str, action: str) -> PreflectionResult:
        """执行前预测：给定上下文和动作，预测后果"""
        # 1. UCB检索匹配的规则
        matching = self._ucb_retrieve(context)

        # 2. 语义信用分配
        weights = self._credit_assignment(matching, context)

        # 3. 综合评估
        if not matching:
            return PreflectionResult(
                recommendation=Recommendation.CAUTION,
                confidence=0.3,
                matching_rules=[],
                risk_score=0.5,
                reasoning="No matching rules found — proceed with caution",
            )

        # 计算加权得分
        success_weight = sum(
            w for r, w in zip(matching, weights) if r.outcome == "success"
        )
        failure_weight = sum(
            w for r, w in zip(matching, weights) if r.outcome == "failure"
        )
        total = success_weight + failure_weight

        if total == 0:
            confidence = 0.3
        else:
            confidence = success_weight / total

        # 风险评估
        risk = 1.0 - confidence

        # 决策
        if confidence >= 0.7:
            rec = Recommendation.PROCEED
        elif confidence <= 0.3:
            rec = Recommendation.AVOID
        else:
            rec = Recommendation.CAUTION

        reasoning = (
            f"{len(matching)} rules matched. "
            f"Success weight: {success_weight:.2f}, Failure weight: {failure_weight:.2f}. "
            f"Confidence: {confidence:.2f}"
        )

        return PreflectionResult(
            recommendation=rec,
            confidence=confidence,
            matching_rules=matching,
            risk_score=risk,
            reasoning=reasoning,
        )

    def record_outcome(self, rule_id: str, success: bool) -> None:
        """记录执行结果，更新规则置信度"""
        for rule in self._rules:
            if rule.id == rule_id:
                rule.uses += 1
                rule.last_used = time.time()
                self._total_uses += 1
                if success:
                    rule.reward += 1.0
                    rule.confidence = min(1.0, rule.confidence + 0.1)
                else:
                    rule.reward -= 0.5
                    rule.confidence = max(0.0, rule.confidence - 0.15)
                break

    def _ucb_retrieve(self, context: str) -> list[Rule]:
        """UCB1检索：平衡探索和利用"""
        if not self._rules:
            return []

        # 简单的上下文匹配（关键词）
        context_words = set(context.lower().split())
        scored_rules = []
        for rule in self._rules:
            rule_words = set(rule.description.lower().split())
            overlap = len(context_words & rule_words)
            if overlap > 0:
                # UCB1分数
                if rule.uses == 0:
                    ucb_score = float("inf")  # 未探索的优先
                else:
                    avg_reward = rule.reward / rule.uses
                    ucb_score = avg_reward + self._ucb_exploration * math.sqrt(
                        math.log(self._total_uses + 1) / rule.uses
                    )
                scored_rules.append((ucb_score + overlap * 0.1, rule))

        scored_rules.sort(key=lambda x: x[0], reverse=True)
        return [rule for _, rule in scored_rules[:5]]

    def _credit_assignment(
        self, rules: list[Rule], context: str
    ) -> list[float]:
        """语义信用分配：计算每个规则的权重"""
        if not rules:
            return []

        weights = []
        context_words = set(context.lower().split())
        for rule in rules:
            rule_words = set(rule.description.lower().split())
            overlap = len(context_words & rule_words)
            # 权重 = 相似度 × 置信度 × 使用频率
            similarity = overlap / max(len(context_words | rule_words), 1)
            frequency = min(1.0, rule.uses / 10)
            weight = similarity * rule.confidence * (0.5 + 0.5 * frequency)
            weights.append(weight)

        # 归一化
        total = sum(weights)
        if total > 0:
            weights = [w / total for w in weights]
        return weights

    def get_rules(self) -> list[Rule]:
        """Return a copy of all rules in the RuleBank."""
        return list(self._rules)

    def stats(self) -> dict:
        """Return operational statistics for the preflection engine."""
        return {
            "total_rules": len(self._rules),
            "total_uses": self._total_uses,
            "avg_confidence": (
                sum(r.confidence for r in self._rules) / len(self._rules)
                if self._rules else 0.0
            ),
        }
