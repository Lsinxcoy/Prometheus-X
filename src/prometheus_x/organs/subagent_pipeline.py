"""Prometheus X — Subagent-Driven Organ Pipeline

Each organ runs as an isolated subagent with crafted context.
Source: obra/superpowers subagent-driven-development skill.

Core principle: Fresh subagent per task + task review + broad final review.
"""

from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass, field
from typing import Optional

from prometheus_x.organs.pipeline import (
    BaseOrgan, LLMClient, OrganContext, DNAExtractor,
    TaotieOrgan, NuwaOrgan, DarwinOrgan, PoolOrgan, GuardOrgan,
)


@dataclass
class TaskReview:
    """Review result after each organ execution."""
    organ_name: str
    spec_compliant: bool
    code_quality: float  # 0-1
    issues: list[str] = field(default_factory=list)
    passed: bool = False


class SubagentOrganPipeline:
    """Subagent-Driven Development for organ pipeline.

    Each organ runs as an isolated "subagent" with precisely crafted context.
    After each organ, a task review checks spec compliance + code quality.
    After all organs, a broad final review checks the entire pipeline output.

    Source: obra/superpowers subagent-driven-development skill.

    Core principle: Fresh subagent per task + task review + broad final review = high quality.
    """

    def __init__(self, llm: Optional[LLMClient] = None):
        self.organs = [
            TaotieOrgan(llm),
            NuwaOrgan(llm),
            DarwinOrgan(llm),
            PoolOrgan(llm),
            GuardOrgan(llm),
        ]
        self._reviews: list[TaskReview] = []
        self._context_crafting = True  # Each organ gets isolated, crafted context

    async def run(self, code: str, spec: str = "") -> dict:
        """Execute the subagent-driven pipeline.

        1. Each organ runs as isolated subagent with crafted context
        2. Task review after each organ
        3. Broad final review after all organs
        """
        ctx = OrganContext()
        ctx.artifacts["code"] = code
        ctx.artifacts["spec"] = spec  # Spec for review compliance
        self._reviews = []

        # Execute each organ as isolated subagent
        for organ in self.organs:
            # Craft isolated context for this organ
            organ_ctx = OrganContext()
            organ_ctx.artifacts["code"] = ctx.artifacts.get("code", "")
            organ_ctx.artifacts["spec"] = spec
            organ_ctx.artifacts["previous_trace"] = ctx.trace.copy()

            # Run organ (subagent execution)
            await organ.start()
            organ_ctx = await organ.process(organ_ctx)
            await organ.shutdown()

            # Task review: check spec compliance + code quality
            review = self._review_task(organ.name, organ_ctx, spec)
            self._reviews.append(review)

            # Propagate results to next organ
            ctx.trace.extend(organ_ctx.trace)
            ctx.artifacts.update(organ_ctx.artifacts)

            # If review fails, log but continue (non-blocking)
            if not review.passed:
                ctx.artifacts.setdefault("review_warnings", []).append(
                    f"{organ.name}: {', '.join(review.issues)}"
                )

        # Broad final review
        final_review = self._review_pipeline(ctx)
        self._reviews.append(final_review)

        return {
            "run_id": ctx.run_id,
            "manifest": ctx.artifacts.get("promotion_manifest", {}),
            "trace": ctx.trace,
            "dna": ctx.artifacts.get("dna", {}),
            "reviews": [
                {"organ": r.organ_name, "passed": r.passed, "quality": r.code_quality}
                for r in self._reviews
            ],
            "final_review": {
                "passed": final_review.passed,
                "quality": final_review.code_quality,
                "issues": final_review.issues,
            },
        }

    def _review_task(self, organ_name: str, ctx: OrganContext, spec: str) -> TaskReview:
        """Review individual organ output against spec."""
        issues = []
        quality = 0.8  # Base quality

        # Check: organ produced output
        if not ctx.trace:
            issues.append("Organ produced no trace output")
            quality -= 0.3

        # Check: spec compliance (if spec provided)
        spec_compliant = True
        if spec:
            trace_text = str(ctx.trace).lower()
            spec_words = spec.lower().split()
            matches = sum(1 for w in spec_words if w in trace_text)
            if len(spec_words) > 0 and matches / len(spec_words) < 0.3:
                issues.append(f"Low spec compliance: {matches}/{len(spec_words)} keywords matched")
                spec_compliant = False
                quality -= 0.2

        # Check: no critical errors in artifacts
        if "error" in ctx.artifacts:
            issues.append(f"Artifacts contain error: {ctx.artifacts['error']}")
            quality -= 0.4

        return TaskReview(
            organ_name=organ_name,
            spec_compliant=spec_compliant,
            code_quality=max(0, min(1, quality)),
            issues=issues,
            passed=quality >= 0.5 and spec_compliant,
        )

    def _review_pipeline(self, ctx: OrganContext) -> TaskReview:
        """Broad final review of entire pipeline output."""
        issues = []

        # Check: all 5 organs produced output
        organ_names = {r.organ_name for r in self._reviews}
        expected = {"Taotie", "Nuwa", "Darwin", "Pool", "Guard"}
        missing = expected - organ_names
        if missing:
            issues.append(f"Missing organs: {missing}")

        # Check: promotion manifest exists
        manifest = ctx.artifacts.get("promotion_manifest", {})
        if not manifest:
            issues.append("No promotion manifest produced")

        # Check: DNA was extracted
        dna = ctx.artifacts.get("dna", {})
        if not dna:
            issues.append("No DNA extracted")

        # Calculate overall quality
        organ_qualities = [r.code_quality for r in self._reviews if r.organ_name in expected]
        avg_quality = sum(organ_qualities) / max(len(organ_qualities), 1)

        return TaskReview(
            organ_name="Pipeline Final Review",
            spec_compliant=not issues,
            code_quality=avg_quality,
            issues=issues,
            passed=len(issues) == 0 and avg_quality >= 0.5,
        )

    def get_reviews(self) -> list[TaskReview]:
        return list(self._reviews)
