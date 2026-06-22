"""Prometheus X V2 — Inert Rule Detector

Detect rules that were written but never triggered.
Source: hermes-evolution-kickoff.md — "规则写了不等于执行"

Core principle: 30 days no trigger → candidate for deletion.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class RuleStatus:
    name: str
    description: str
    created_at: float = field(default_factory=time.time)
    last_triggered: float = 0.0
    trigger_count: int = 0
    is_inert: bool = False

    @property
    def days_since_creation(self) -> float:
        return (time.time() - self.created_at) / 86400

    @property
    def days_since_trigger(self) -> float:
        if self.last_triggered == 0:
            return self.days_since_creation
        return (time.time() - self.last_triggered) / 86400

    @property
    def trigger_rate(self) -> float:
        days = self.days_since_creation
        if days <= 0:
            return 0.0
        return self.trigger_count / days


class InertRuleDetector:
    """Detect rules that were written but never triggered.

    Source: hermes-evolution-kickoff.md — "inert rule" concept.
    A rule is inert if: trigger_count == 0 AND days_since_creation > 30.
    """

    def __init__(self, inert_threshold_days: int = 30):
        self._rules: dict[str, RuleStatus] = {}
        self._inert_threshold = inert_threshold_days

    def register_rule(self, name: str, description: str = "") -> RuleStatus:
        """Register a rule for tracking."""
        rule = RuleStatus(name=name, description=description)
        self._rules[name] = rule
        return rule

    def record_trigger(self, rule_name: str) -> None:
        """Record that a rule was triggered."""
        if rule_name in self._rules:
            self._rules[rule_name].trigger_count += 1
            self._rules[rule_name].last_triggered = time.time()

    def get_inert_rules(self) -> list[RuleStatus]:
        """Find rules that haven't been triggered in threshold days."""
        inert = []
        for rule in self._rules.values():
            if rule.days_since_creation > self._inert_threshold and rule.trigger_count == 0:
                rule.is_inert = True
                inert.append(rule)
        return inert

    def get_healthy_rules(self) -> list[RuleStatus]:
        """Find rules that are being actively used."""
        return [r for r in self._rules.values() if not r.is_inert]

    def summary(self) -> dict:
        total = len(self._rules)
        inert = len(self.get_inert_rules())
        return {
            "total_rules": total,
            "inert_rules": inert,
            "healthy_rules": total - inert,
            "inert_rate": inert / max(total, 1),
        }
