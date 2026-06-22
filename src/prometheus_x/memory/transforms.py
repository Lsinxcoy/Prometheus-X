"""Prometheus X — Before/After Transform Rules

Transform rules for improving code/text quality.
Source: hardikpandya/stop-slop before/after transformations.

Core principle: Define what to remove and what to replace it with.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class TransformRule:
    name: str
    pattern: str
    replacement: str
    description: str
    category: str  # "phrase", "structure", "style"


# Rules from stop-slop references/phrases.md
BANNED_PHRASE_RULES: list[TransformRule] = [
    TransformRule(
        name="remove_throat_clearing",
        pattern=r"^\s*(It's important to note that|It's worth mentioning that|Just to be clear,|As we all know,)",
        replacement="",
        description="Remove throat-clearing openers",
        category="phrase",
    ),
    TransformRule(
        name="remove_emphasis_crutches",
        pattern=r"\b(very|really|extremely|incredibly|absolutely|totally|completely)\b",
        replacement="",
        description="Remove emphasis crutches",
        category="phrase",
    ),
    TransformRule(
        name="remove_business_jargon",
        pattern=r"\b(leverage|synergy|paradigm|ecosystem|scalable|robust|seamless|holistic)\b",
        replacement="",
        description="Remove business jargon",
        category="phrase",
    ),
    TransformRule(
        name="remove_meta_commentary",
        pattern=r"^\s*(In this section|Here's what|Let me explain|To summarize|In conclusion)",
        replacement="",
        description="Remove meta-commentary",
        category="phrase",
    ),
]

# Rules from stop-slop references/structures.md
STRUCTURAL_RULES: list[TransformRule] = [
    TransformRule(
        name="remove_binary_contrasts",
        pattern=r"not only.*but also|either.*or|on one hand.*on the other",
        replacement="[simplify contrast]",
        description="Replace binary contrasts with direct statements",
        category="structure",
    ),
    TransformRule(
        name="remove_dramatic_fragmentation",
        pattern=r"\.\.\.\s*$",
        replacement=".",
        description="Replace trailing ellipsis with period",
        category="structure",
    ),
    TransformRule(
        name="remove_passive_voice",
        pattern=r"\b(is|are|was|were)\s+(being\s+)?\w+ed\b",
        replacement="[convert to active voice]",
        description="Flag passive voice for conversion",
        category="style",
    ),
]

# Rules from impeccable (code quality)
CODE_QUALITY_RULES: list[TransformRule] = [
    TransformRule(
        name="remove_todo_comments",
        pattern=r"#\s*TODO:?\s*.*$",
        replacement="",
        description="Remove TODO comments (implement or remove)",
        category="code",
    ),
    TransformRule(
        name="remove_print_debug",
        pattern=r"print\(f?[\"']debug",
        replacement="# [debug removed]",
        description="Replace debug prints with proper logging",
        category="code",
    ),
]

ALL_RULES = BANNED_PHRASE_RULES + STRUCTURAL_RULES + CODE_QUALITY_RULES


def apply_transforms(content: str, rules: list[TransformRule] = None) -> tuple[str, list[str]]:
    """Apply transform rules to content.

    Returns (transformed_content, applied_rules).
    """
    if rules is None:
        rules = ALL_RULES

    applied = []
    result = content

    for rule in rules:
        new_result = re.sub(rule.pattern, rule.replacement, result, flags=re.MULTILINE)
        if new_result != result:
            applied.append(rule.name)
            result = new_result

    return result, applied


def analyze_slop(content: str) -> dict:
    """Analyze content for slop patterns."""
    violations = []
    for rule in ALL_RULES:
        matches = re.findall(rule.pattern, content, re.MULTILINE)
        if matches:
            violations.append({
                "rule": rule.name,
                "category": rule.category,
                "count": len(matches),
                "description": rule.description,
            })

    return {
        "total_violations": len(violations),
        "by_category": {v["category"]: v["count"] for v in violations},
        "violations": violations,
    }
