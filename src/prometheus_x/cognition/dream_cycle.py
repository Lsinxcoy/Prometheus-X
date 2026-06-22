"""Prometheus X V2 — DreamCycle 梦境记忆整合

7步梦境管线：SELECT → SIMULATE → EVALUATE → DISTILL → CONSOLIDATE → INTEGRATE → VERIFY
灵感来源：prometheus-v11 dream_cycle.py + MnemosyneV3 OME引擎
突破点：AI通过"做梦"整合记忆，从失败中学习而非重复错误
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from prometheus_x.core.constants import (
    DREAM_MIN_NOTES,
    DREAM_PATTERN_MIN_COUNT,
    DREAM_SKILL_CONFIDENCE_THRESHOLD,
)


class DreamPhase(Enum):
    SELECT = "select"
    SIMULATE = "simulate"
    EVALUATE = "evaluate"
    DISTILL = "distill"
    CONSOLIDATE = "consolidate"
    INTEGRATE = "integrate"
    VERIFY = "verify"


@dataclass
class DreamNote:
    task: str
    outcome: str
    insights: list[str] = field(default_factory=list)
    mistakes: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)


@dataclass
class ConsolidatedSkill:
    name: str
    description: str
    source_notes: list[str] = field(default_factory=list)
    confidence: float = 0.5
    patterns: list[str] = field(default_factory=list)


class DreamCycleEngine:
    """梦境记忆整合引擎：从经验中提炼可复用技能。

    7步管线：
    1. SELECT: 从记忆库选择高价值但未整合的片段
    2. SIMULATE: 反事实推理——"如果当时做了不同选择会怎样"
    3. EVALUATE: 评估每个模拟结果的效用
    4. DISTILL: 提取共同模式和可复用规则
    5. CONSOLIDATE: 合并相似模式为技能
    6. INTEGRATE: 将技能写入Procedural层
    7. VERIFY: 验证整合后的记忆一致性
    """

    def __init__(
        self,
        consolidation_interval: int = 10,
        entropy_threshold: float = 0.7,
        min_notes_for_consolidation: int = DREAM_MIN_NOTES,
    ) -> None:
        self._interval = consolidation_interval
        self._entropy_threshold = entropy_threshold
        self._min_notes = min_notes_for_consolidation
        self._notes: list[DreamNote] = []
        self._skills: list[ConsolidatedSkill] = []
        self._task_count = 0
        self._last_consolidation = 0
        self._dream_log: list[dict] = []

    def reflect(
        self,
        task: str,
        outcome: str,
        insights: list[str] | None = None,
        mistakes: list[str] | None = None,
        improvements: list[str] | None = None,
    ) -> None:
        """记录反思笔记（心跳1：写反思）"""
        note = DreamNote(
            task=task, outcome=outcome,
            insights=insights or [], mistakes=mistakes or [],
            improvements=improvements or [],
        )
        self._notes.append(note)
        self._task_count += 1

        if self._task_count - self._last_consolidation >= self._interval:
            self.dream()

    def dream(self) -> list[ConsolidatedSkill]:
        """执行完整的梦境整合管线"""
        if len(self._notes) < self._min_notes:
            return []

        # Phase 1: SELECT — 选择高价值笔记
        selected = self._phase_select()
        if not selected:
            return []

        # Phase 2: SIMULATE — 反事实推理
        simulations = self._phase_simulate(selected)

        # Phase 3: EVALUATE — 评估模拟结果
        evaluated = self._phase_evaluate(simulations)

        # Phase 4: DISTILL — 提取模式
        patterns = self._phase_distill(evaluated)

        # Phase 5: CONSOLIDATE — 合并为技能
        new_skills = self._phase_consolidate(patterns)

        # Phase 6: INTEGRATE — write to skill library
        skills_before = list(self._skills)
        self._phase_integrate(new_skills)

        # Phase 7: VERIFY — check consistency, rollback if contradictions found
        if not self._phase_verify(new_skills):
            self._skills = skills_before  # Rollback
            new_skills = []

        self._last_consolidation = self._task_count
        self._notes.clear()  # Clear processed notes to prevent re-selection
        return new_skills

    def _phase_select(self) -> list[DreamNote]:
        """选择高价值笔记：成功+有insight的优先"""
        scored = []
        for note in self._notes:
            score = 0.0
            if note.outcome == "success":
                score += 0.4
            score += len(note.insights) * 0.1
            score += len(note.mistakes) * 0.15  # 失败经验也有价值
            score += len(note.improvements) * 0.1
            scored.append((score, note))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [note for _, note in scored[:20]]

    def _phase_simulate(self, notes: list[DreamNote]) -> list[dict[str, Any]]:
        """Rule-based counterfactual reasoning with causal chains.

        For failures: generates alternative action paths with predicted outcomes.
        For successes: generates reinforcement + generalization paths.
        Confidence is computed from historical success rate of similar patterns.
        """
        simulations = []

        # Track success/failure rates for confidence estimation
        success_count = sum(1 for n in notes if n.outcome == "success")
        failure_count = sum(1 for n in notes if n.outcome == "failure")
        total = max(success_count + failure_count, 1)
        base_confidence = success_count / total

        for note in notes:
            sim = {"original": note, "counterfactuals": []}

            if note.outcome == "failure":
                # For each improvement, create a counterfactual with causal reasoning
                for improvement in note.improvements:
                    # Estimate confidence based on improvement specificity
                    specificity = len(improvement.split()) / 10.0  # More words = more specific
                    confidence = min(0.9, base_confidence + specificity * 0.3)

                    sim["counterfactuals"].append({
                        "action": improvement,
                        "predicted_outcome": "success",
                        "confidence": round(confidence, 2),
                        "causal_chain": f"Applying '{improvement}' addresses the root cause "
                                       f"identified in mistakes: {', '.join(note.mistakes[:2])}",
                    })

                # Also generate a "what if we avoided this entirely" counterfactual
                if note.mistakes:
                    sim["counterfactuals"].append({
                        "action": f"Avoid: {note.mistakes[0]}",
                        "predicted_outcome": "partial_success",
                        "confidence": round(base_confidence * 0.5, 2),
                        "causal_chain": "Avoiding the primary mistake reduces but doesn't eliminate risk",
                    })

            elif note.outcome == "success":
                # For successes, generate reinforcement + generalization
                for insight in note.insights:
                    confidence = min(0.95, base_confidence + 0.2)
                    sim["counterfactuals"].append({
                        "action": insight,
                        "predicted_outcome": "success",
                        "confidence": round(confidence, 2),
                        "causal_chain": f"Reinforcing successful pattern: '{insight}'",
                    })

                # Generalization: what made this succeed?
                if note.insights:
                    sim["counterfactuals"].append({
                        "action": f"Generalize: {note.insights[0]}",
                        "predicted_outcome": "success",
                        "confidence": round(base_confidence * 0.8, 2),
                        "causal_chain": "Successful patterns generalize to similar contexts",
                    })

            simulations.append(sim)
        return simulations

    def _phase_evaluate(self, simulations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """评估模拟结果的效用"""
        for sim in simulations:
            total_confidence = 0.0
            count = 0
            for cf in sim["counterfactuals"]:
                total_confidence += cf["confidence"]
                count += 1
            sim["avg_confidence"] = total_confidence / max(count, 1)
            sim["value"] = sim["avg_confidence"] * len(sim["counterfactuals"])
        return simulations

    def _phase_distill(self, evaluated: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """提取共同模式"""
        patterns = []
        # 从counterfactuals中提取高频action
        action_counts: dict[str, int] = {}
        for sim in evaluated:
            for cf in sim["counterfactuals"]:
                action = cf["action"]
                action_counts[action] = action_counts.get(action, 0) + 1

        # 高频action成为pattern
        for action, count in action_counts.items():
            if count >= DREAM_PATTERN_MIN_COUNT:
                patterns.append({
                    "pattern": action,
                    "frequency": count,
                    "confidence": min(1.0, count / len(evaluated)),
                })
        return patterns

    def _phase_consolidate(self, patterns: list[dict]) -> list[ConsolidatedSkill]:
        """合并模式为技能"""
        skills = []
        for p in patterns:
            if p["confidence"] >= DREAM_SKILL_CONFIDENCE_THRESHOLD:
                skill = ConsolidatedSkill(
                    name=f"skill_{len(self._skills)}",
                    description=p["pattern"],
                    confidence=p["confidence"],
                    patterns=[p["pattern"]],
                )
                skills.append(skill)
        return skills

    def _phase_integrate(self, skills: list[ConsolidatedSkill]) -> None:
        """将技能写入技能库"""
        for skill in skills:
            # 去重：检查是否已有相似技能
            is_duplicate = False
            for existing in self._skills:
                if self._similar(skill.description, existing.description):
                    existing.confidence = max(existing.confidence, skill.confidence)
                    is_duplicate = True
                    break
            if not is_duplicate:
                self._skills.append(skill)

    def _phase_verify(self, skills: list[ConsolidatedSkill]) -> bool:
        """验证整合后的记忆一致性"""
        for skill in skills:
            # 检查技能不与现有技能矛盾
            for existing in self._skills:
                if skill.name != existing.name:
                    if self._contradicts(skill, existing):
                        return False
        return True

    def _similar(self, a: str, b: str) -> bool:
        """简单相似度检查"""
        words_a = set(a.lower().split())
        words_b = set(b.lower().split())
        if not words_a or not words_b:
            return False
        overlap = len(words_a & words_b)
        return overlap / max(len(words_a), len(words_b)) > 0.5

    def _contradicts(self, a: ConsolidatedSkill, b: ConsolidatedSkill) -> bool:
        """检查两个技能是否矛盾"""
        # 简单检查：如果描述包含否定词的对立
        negations = {"不", "不要", "避免", "禁止", "不能"}
        a_words = set(a.description.lower().split())
        b_words = set(b.description.lower().split())
        a_has_neg = bool(a_words & negations)
        b_has_neg = bool(b_words & negations)
        # 如果一个有否定一个没有，且核心内容相似，则矛盾
        if a_has_neg != b_has_neg:
            core_a = a_words - negations
            core_b = b_words - negations
            if len(core_a & core_b) / max(len(core_a | core_b), 1) > 0.5:
                return True
        return False

    def get_skills(self) -> list[ConsolidatedSkill]:
        """Return a copy of all consolidated skills."""
        return list(self._skills)

    def get_dream_log(self) -> list[dict[str, Any]]:
        """Return a copy of the dream operation log."""
        return list(self._dream_log)

    def entropy(self) -> float:
        """计算知识熵：笔记多样性"""
        if not self._notes:
            return 0.0
        outcomes = {}
        for note in self._notes:
            outcomes[note.outcome] = outcomes.get(note.outcome, 0) + 1
        total = len(self._notes)
        ent = 0.0
        for count in outcomes.values():
            p = count / total
            if p > 0:
                ent -= p * math.log2(p)
        return ent
