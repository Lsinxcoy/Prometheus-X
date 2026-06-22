"""Prometheus X V2 — MARS Belief Memory 信念记忆

三层信念状态：EventBuffer → PreferenceMemory → ProfileMemory
灵感来源：MSTAR-Pro-V4.0 mars_belief.py
突破点：AI不只记忆事实，而是形成"信念"
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from prometheus_x.core.constants import MARS_CONSOLIDATE_MIN_SIGNALS, MARS_EVENT_BUFFER_SIZE
from prometheus_x.core.schema import uuid7


@dataclass
class EventSignal:
    id: str = field(default_factory=uuid7)
    content: str = ""
    strength: float = 1.0
    timestamp: float = field(default_factory=time.time)
    source: str = ""


@dataclass
class Preference:
    id: str = field(default_factory=uuid7)
    topic: str = ""
    stance: str = ""  # "prefer" | "avoid" | "neutral"
    strength: float = 0.5
    evidence: list[str] = field(default_factory=list)
    confidence: float = 0.5
    last_updated: float = field(default_factory=time.time)


@dataclass
class BeliefProfile:
    id: str = field(default_factory=uuid7)
    narrative: str = ""
    preferences: list[Preference] = field(default_factory=list)
    confidence: float = 0.5
    last_synthesized: float = field(default_factory=time.time)


class MARSBeliefMemory:
    """MARS信念记忆：从原始信号中形成信念。

    三层架构：
    1. EventBuffer: 原始信号缓冲区（最近事件）
    2. PreferenceMemory: 可变偏好块（经验证的倾向）
    3. ProfileMemory: 自然语言叙述（高层次信念）

    6种操作：extract / reinforce / weaken / consolidate / forget / resynthesize
    """

    def __init__(self, event_buffer_size: int = MARS_EVENT_BUFFER_SIZE) -> None:
        self._event_buffer: list[EventSignal] = []
        self._buffer_size = event_buffer_size
        self._preferences: list[Preference] = []
        self._profile: BeliefProfile = BeliefProfile()
        self._operation_log: list[dict] = []

    def extract(self, content: str, source: str = "") -> EventSignal:
        """提取信号到EventBuffer"""
        signal = EventSignal(content=content, source=source)
        self._event_buffer.append(signal)
        # 超出容量时淘汰最弱的
        if len(self._event_buffer) > self._buffer_size:
            self._event_buffer.sort(key=lambda s: s.strength)
            self._event_buffer.pop(0)
        self._log("extract", signal.id)
        return signal

    def reinforce(self, preference_id: str, amount: float = 0.1) -> bool:
        """强化偏好"""
        for pref in self._preferences:
            if pref.id == preference_id:
                pref.strength = min(1.0, pref.strength + amount)
                pref.confidence = min(1.0, pref.confidence + amount * 0.5)
                pref.last_updated = time.time()
                self._log("reinforce", preference_id)
                return True
        return False

    def weaken(self, preference_id: str, amount: float = 0.1) -> bool:
        """弱化偏好"""
        for pref in self._preferences:
            if pref.id == preference_id:
                pref.strength = max(0.0, pref.strength - amount)
                pref.confidence = max(0.0, pref.confidence - amount * 0.3)
                pref.last_updated = time.time()
                self._log("weaken", preference_id)
                return True
        return False

    def consolidate(self) -> list[Preference]:
        """从EventBuffer中提取偏好，合并相似偏好。

        Uses simple keyword extraction: stopwords filtered, length > 2,
        case-insensitive, deduplicated.
        """
        STOPWORDS = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "can", "shall",
            "to", "of", "in", "for", "on", "with", "at", "by", "from",
            "as", "into", "through", "during", "before", "after", "and",
            "but", "or", "nor", "not", "so", "yet", "both", "either",
            "neither", "each", "every", "all", "any", "few", "more",
            "most", "other", "some", "such", "no", "only", "own", "same",
            "than", "too", "very", "just", "about", "above", "below",
            "up", "down", "out", "off", "over", "under", "again",
            "further", "then", "once", "here", "there", "when", "where",
            "why", "how", "all", "this", "that", "these", "those",
            "i", "me", "my", "myself", "we", "our", "ours", "you",
            "your", "he", "him", "his", "she", "her", "it", "its",
            "they", "them", "their", "what", "which", "who", "whom",
        }

        # 从事件中提取有意义的词
        word_counts: dict[str, list[EventSignal]] = {}
        for signal in self._event_buffer:
            words = signal.content.lower().split()
            for word in words:
                clean = word.strip(".,;:!?\"'()-")
                if len(clean) > 2 and clean not in STOPWORDS:
                    word_counts.setdefault(clean, []).append(signal)

        # 为高频词创建偏好
        new_prefs = []
        for word, signals in word_counts.items():
            if len(signals) >= MARS_CONSOLIDATE_MIN_SIGNALS:
                existing = next((p for p in self._preferences if p.topic == word), None)
                if existing:
                    existing.strength = min(1.0, existing.strength + 0.05)
                    existing.evidence.extend([s.id for s in signals])
                    existing.confidence = min(1.0, existing.confidence + 0.03)
                else:
                    pref = Preference(
                        topic=word,
                        stance="prefer",
                        strength=min(1.0, len(signals) * 0.1),
                        evidence=[s.id for s in signals],
                        confidence=min(1.0, len(signals) * 0.1),
                    )
                    self._preferences.append(pref)
                    new_prefs.append(pref)

        self._log("consolidate", f"{len(new_prefs)} new preferences")
        return new_prefs

    def forget(self, threshold: float = 0.1) -> int:
        """遗忘低强度偏好"""
        before = len(self._preferences)
        self._preferences = [p for p in self._preferences if p.strength >= threshold]
        forgotten = before - len(self._preferences)
        if forgotten:
            self._log("forget", f"{forgotten} preferences")
        return forgotten

    def resynthesize(self) -> BeliefProfile:
        """重新合成Profile叙述"""
        if not self._preferences:
            self._profile.narrative = "No beliefs formed yet."
            return self._profile

        # 按强度排序
        sorted_prefs = sorted(self._preferences, key=lambda p: p.strength, reverse=True)
        top_prefs = sorted_prefs[:5]

        narratives = []
        for p in top_prefs:
            if p.strength > 0.7:
                narratives.append(f"Strongly {p.stance} {p.topic}")
            elif p.strength > 0.4:
                narratives.append(f"Moderately {p.stance} {p.topic}")
            else:
                narratives.append(f"Slightly {p.stance} {p.topic}")

        self._profile.narrative = "; ".join(narratives)
        self._profile.preferences = list(self._preferences)
        self._profile.confidence = sum(p.confidence for p in self._preferences) / max(len(self._preferences), 1)
        self._profile.last_synthesized = time.time()

        self._log("resynthesize", self._profile.narrative)
        return self._profile

    def get_profile(self) -> BeliefProfile:
        """Return the current belief profile."""
        return self._profile

    def get_preferences(self) -> list[Preference]:
        """Return a copy of all current preferences."""
        return list(self._preferences)

    def get_event_buffer(self) -> list[EventSignal]:
        """Return a copy of the event buffer contents."""
        return list(self._event_buffer)

    def _log(self, operation: str, detail: str) -> None:
        self._operation_log.append({
            "operation": operation,
            "detail": detail,
            "timestamp": time.time(),
        })

    def stats(self) -> dict[str, int | float]:
        """Return operational statistics for the belief memory."""
        return {
            "event_buffer_size": len(self._event_buffer),
            "preferences": len(self._preferences),
            "profile_confidence": self._profile.confidence,
            "total_operations": len(self._operation_log),
        }
