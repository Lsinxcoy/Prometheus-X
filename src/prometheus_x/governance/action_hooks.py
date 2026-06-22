"""Prometheus X V2 — Action Hook System

Every knowledge entry must have an action hook: "When X is encountered, do Y".
Source: knowledge-conversion-solution.md — "行动钩子"

Core principle: Knowledge without action hooks is inert — stored but never applied.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class ActionHook:
    """A trigger-action pair attached to knowledge."""
    knowledge_id: str
    trigger: str       # "When X is encountered"
    action: str        # "Do Y"
    confidence: float = 0.5
    created_at: float = field(default_factory=time.time)
    last_fired: float = 0.0
    fire_count: int = 0

    @property
    def days_since_creation(self) -> float:
        return (time.time() - self.created_at) / 86400

    @property
    def is_inert(self) -> bool:
        """Rule is inert if never triggered after 30 days."""
        return self.days_since_creation > 30 and self.fire_count == 0


class ActionHookManager:
    """Manage action hooks for all knowledge entries.

    Source: knowledge-conversion-solution.md
    - 每条知识必须有 action_hook
    - 30天未触发 → inert 候选删除
    """

    def __init__(self):
        self._hooks: dict[str, ActionHook] = {}

    def register(self, knowledge_id: str, trigger: str, action: str, confidence: float = 0.5) -> ActionHook:
        """Register an action hook for a knowledge entry."""
        hook = ActionHook(
            knowledge_id=knowledge_id,
            trigger=trigger,
            action=action,
            confidence=confidence,
        )
        self._hooks[knowledge_id] = hook
        return hook

    def check_triggers(self, context: str) -> list[ActionHook]:
        """Check if any hooks should fire based on current context."""
        fired = []
        for hook in self._hooks.values():
            if hook.trigger.lower() in context.lower():
                hook.fire_count += 1
                hook.last_fired = time.time()
                fired.append(hook)
        return fired

    def get_inert_hooks(self) -> list[ActionHook]:
        """Find hooks that haven't fired in 30+ days."""
        return [h for h in self._hooks.values() if h.is_inert]

    def get_active_hooks(self) -> list[ActionHook]:
        """Find hooks that have been recently used."""
        return [h for h in self._hooks.values() if not h.is_inert]

    def summary(self) -> dict:
        total = len(self._hooks)
        inert = len(self.get_inert_hooks())
        return {"total": total, "inert": inert, "active": total - inert}
