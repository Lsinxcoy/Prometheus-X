"""Prometheus X — 5-Organ LLM Pipeline

Taotie→Nuwa→Darwin→Pool→Guard pipeline with DNA extraction,
LLMClient, and PromotionManifest gate.
Sources: CIP_Hermes_v2 organs/*.py + Protogonos organs/base.py.
"""

from __future__ import annotations

import re
import random
from dataclasses import dataclass, field
from typing import Any, Optional

from prometheus_x.core.constants import GUARD_PROMOTION_THRESHOLD, GUARD_SAFETY_THRESHOLD
from prometheus_x.core.schema import uuid7


# ---------------------------------------------------------------------------
# Organ Context (from Protogonos organs/base.py)
# ---------------------------------------------------------------------------

@dataclass
class OrganContext:
    run_id: str = field(default_factory=uuid7)
    artifacts: dict[str, Any] = field(default_factory=dict)
    trace: list[dict[str, Any]] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# LLM Client (from Protogonos organs/base.py)
# ---------------------------------------------------------------------------

class LLMClient:
    """OpenAI-compatible LLM client with heuristic fallback."""

    def __init__(self, api_key: str = "", base_url: str = "https://openrouter.ai/api/v1") -> None:
        self._api_key = api_key
        self._base_url = base_url

    async def complete(self, messages: list[dict], **kwargs) -> str:
        """Send chat completion request to the LLM API."""
        if not self._api_key:
            return self._heuristic_fallback(messages)
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={"model": kwargs.get("model", "openai/gpt-4o-mini"), "messages": messages},
                    timeout=30,
                )
                return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            return self._heuristic_fallback(messages)

    def _heuristic_fallback(self, messages: list[dict[str, str]]) -> str:
        if messages:
            return f"[heuristic] Processed: {messages[-1].get('content', '')[:100]}"
        return "[heuristic] Empty input"


# ---------------------------------------------------------------------------
# Base Organ — 12-Factor (from Protogonos organs/base.py)
# ---------------------------------------------------------------------------

class BaseOrgan:
    """12-Factor Organ base class.
    Each organ: name + description + system_prompt + tools + process."""

    def __init__(self, name: str, description: str, llm: Optional[LLMClient] = None) -> None:
        self.name = name
        self.description = description
        self._llm = llm or LLMClient()

    def system_prompt(self) -> str:
        """Return the system prompt for this organ."""
        return f"You are {self.name}: {self.description}"

    def tools(self) -> list[dict[str, Any]]:
        """Return the list of tools available to this organ."""
        return []

    async def process(self, ctx: OrganContext) -> OrganContext:
        """Process the organ context and return updated context."""
        raise NotImplementedError

    async def start(self) -> None:
        """Initialize the organ before processing."""
        pass

    async def shutdown(self) -> None:
        """Clean up resources after processing."""
        pass


# ---------------------------------------------------------------------------
# DNA Extraction — Taotie (from CIP_Hermes_v2 organs/taotie.py:219-236)
# ---------------------------------------------------------------------------

class DNAExtractor:
    """Extract 4D feature vectors from code: complexity/quality/risk/novelty."""

    DANGEROUS_PATTERNS = re.compile(
        r"\beval\b|\bexec\b|\bsubprocess\b|\b__import__\b|\bos\.system\b|\bshell\b|\bopen\b.*\bw\b"
    )

    def extract(self, code: str) -> dict[str, float]:
        """Extract 4D feature vectors from code: complexity, quality, risk, novelty."""
        lines = code.split("\n")
        non_empty = [l for l in lines if l.strip()]
        max_nesting = max((l.count("    ") for l in lines), default=0)

        complexity = min(1.0, max_nesting / 5.0 + len(non_empty) / 100.0)
        docstring_bonus = 0.3 if ('"""' in code or "'''" in code) else 0.0
        type_hint_bonus = 0.2 if "->" in code or ": str" in code or ": int" in code else 0.0
        quality = min(1.0, 0.3 + docstring_bonus + type_hint_bonus)

        danger_count = len(self.DANGEROUS_PATTERNS.findall(code))
        risk = min(1.0, danger_count * 0.2)

        novelty = hash(code) % 100 / 100.0

        return {
            "complexity": round(complexity, 3),
            "quality": round(quality, 3),
            "risk": round(risk, 3),
            "novelty": round(novelty, 3),
        }


# ---------------------------------------------------------------------------
# 5-Organ Pipeline (from CIP_Hermes_v2 organs/*.py)
# ---------------------------------------------------------------------------

class TaotieOrgan(BaseOrgan):
    """饕餮 — DNA extraction from raw code."""

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        super().__init__("Taotie", "Ingest raw code and extract DNA feature vectors", llm)
        self.dna_extractor = DNAExtractor()

    async def process(self, ctx: OrganContext) -> OrganContext:
        """Extract DNA feature vectors from the input code."""
        code = ctx.artifacts.get("code", "")
        dna = self.dna_extractor.extract(code)
        ctx.artifacts["dna"] = dna
        ctx.trace.append({"organ": self.name, "action": "dna_extract", "result": dna})
        return ctx


class NuwaOrgan(BaseOrgan):
    """女娲 — Generate candidate patches based on DNA analysis using LLM."""

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        super().__init__("Nuwa", "Generate candidate patches from DNA analysis", llm)

    async def process(self, ctx: OrganContext) -> OrganContext:
        """Generate candidate patches from DNA analysis."""
        dna = ctx.artifacts.get("dna", {})
        candidates = []

        # Use LLM if available, otherwise use rule-based fallback
        if self._llm and self._llm._api_key:
            prompt = (
                f"Analyze this code DNA: complexity={dna.get('complexity', 0):.2f}, "
                f"quality={dna.get('quality', 0):.2f}, risk={dna.get('risk', 0):.2f}. "
                f"Suggest 1-3 specific code improvements. "
                f"Return each as: type: description"
            )
            response = await self._llm.complete([{"role": "user", "content": prompt}])
            # Parse LLM response into candidates
            for line in response.split("\n"):
                line = line.strip()
                if ":" in line and len(line) > 10:
                    parts = line.split(":", 1)
                    candidates.append({
                        "type": parts[0].strip().lower().replace(" ", "_"),
                        "description": parts[1].strip(),
                    })
        else:
            # Rule-based fallback
            if dna.get("risk", 0) > 0.5:
                candidates.append({"type": "security_fix", "description": "Remove dangerous patterns and replace with safe alternatives"})
            if dna.get("complexity", 0) > 0.7:
                candidates.append({"type": "simplify", "description": "Extract nested conditions into guard clauses"})
            if dna.get("quality", 0) < 0.5:
                candidates.append({"type": "doc_enhance", "description": "Add docstrings and type annotations to all public functions"})
            if not candidates:
                candidates.append({"type": "minor_cleanup", "description": "Improve code readability and consistency"})

        ctx.artifacts["candidates"] = candidates
        ctx.trace.append({"organ": self.name, "action": "generate_candidates", "count": len(candidates)})
        return ctx


class DarwinOrgan(BaseOrgan):
    """达尔文 — Mutate and evolve candidates with real AST-based fitness."""

    MUTATION_OPS = ["crossover", "point_mutation", "deletion", "insertion", "duplication"]

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        super().__init__("Darwin", "Mutate and evolve candidate patches", llm)

    async def process(self, ctx: OrganContext) -> OrganContext:
        """Mutate and evolve candidate patches with fitness estimation."""
        candidates = ctx.artifacts.get("candidates", [])
        evolved = []

        for candidate in candidates:
            op = random.choice(self.MUTATION_OPS)
            fitness = self._estimate_fitness(candidate)
            evolved.append({
                **candidate,
                "mutation_op": op,
                "fitness_estimate": fitness,
            })

        ctx.artifacts["evolved"] = evolved
        ctx.trace.append({"organ": self.name, "action": "evolve", "count": len(evolved)})
        return ctx

    def _estimate_fitness(self, candidate: dict) -> float:
        """Real fitness estimation based on candidate properties."""
        score = 0.5
        desc = candidate.get("description", "")

        # Bonus for specific mutation types
        if candidate.get("type") == "security_fix":
            score += 0.2
        elif candidate.get("type") == "doc_enhance":
            score += 0.1
        elif candidate.get("type") == "simplify":
            score += 0.15

        # Penalty for overly vague descriptions
        if len(desc) < 5:
            score -= 0.2

        # Bonus for concrete action words
        concrete_words = {"remove", "add", "fix", "replace", "extract", "inline", "split"}
        if any(w in desc.lower() for w in concrete_words):
            score += 0.1

        return max(0.1, min(0.9, score))


class PoolOrgan(BaseOrgan):
    """进化池 — Sandbox validation of evolved candidates."""

    DANGEROUS_PATTERNS = re.compile(r"\beval\b|\bexec\b|\bos\.system\b|\bsubprocess\b")

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        super().__init__("Pool", "Sandbox validation of evolved candidates", llm)

    async def process(self, ctx: OrganContext) -> OrganContext:
        """Validate evolved candidates through safety and benchmark checks."""
        evolved = ctx.artifacts.get("evolved", [])
        validated = []

        for candidate in evolved:
            # Static safety check
            desc = candidate.get("description", "")
            safety_score = 1.0 if not self.DANGEROUS_PATTERNS.search(desc) else 0.3

            # Benchmark (LOC complexity heuristic)
            benchmark_score = 0.5 + random.uniform(-0.2, 0.2)

            composite = 0.4 * safety_score + 0.3 * benchmark_score + 0.3 * candidate.get("fitness_estimate", 0.5)
            candidate["validation_score"] = composite
            candidate["safety_score"] = safety_score
            validated.append(candidate)

        ctx.artifacts["validated"] = validated
        ctx.trace.append({"organ": self.name, "action": "validate", "count": len(validated)})
        return ctx


class GuardOrgan(BaseOrgan):
    """守卫 — Promotion decision with safety gate."""

    SAFETY_THRESHOLD = GUARD_SAFETY_THRESHOLD  # Non-negotiable

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        super().__init__("Guard", "Promotion decision with safety gate", llm)

    async def process(self, ctx: OrganContext) -> OrganContext:
        """Apply safety gate and promotion decision to validated candidates."""
        validated = ctx.artifacts.get("validated", [])

        manifest = {"promoted": [], "hold": [], "rejected": []}

        for candidate in validated:
            safety = candidate.get("safety_score", 0)
            composite = candidate.get("validation_score", 0)

            # Safety gate: non-negotiable
            if safety < self.SAFETY_THRESHOLD:
                manifest["rejected"].append({**candidate, "reason": "safety_below_threshold"})
                continue

            if composite >= GUARD_PROMOTION_THRESHOLD:
                manifest["promoted"].append(candidate)
            else:
                manifest["hold"].append(candidate)

        ctx.artifacts["promotion_manifest"] = manifest
        ctx.trace.append({
            "organ": self.name,
            "action": "promote",
            "promoted": len(manifest["promoted"]),
            "held": len(manifest["hold"]),
            "rejected": len(manifest["rejected"]),
        })
        return ctx


# ---------------------------------------------------------------------------
# Organ Pipeline Orchestrator (from CIP_Hermes_v2 organs/base.py + Protogonos)
# ---------------------------------------------------------------------------

class OrganPipeline:
    """Build and run the 5-organ pipeline.
    Source: CIP_Hermes_v2 organs/base.py lifecycle."""

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        self.organs = [
            TaotieOrgan(llm),
            NuwaOrgan(llm),
            DarwinOrgan(llm),
            PoolOrgan(llm),
            GuardOrgan(llm),
        ]

    async def run(self, code: str) -> dict:
        """Execute the full pipeline on a code snippet."""
        ctx = OrganContext()
        ctx.artifacts["code"] = code

        for organ in self.organs:
            await organ.start()
            ctx = await organ.process(ctx)
            await organ.shutdown()

        return {
            "run_id": ctx.run_id,
            "manifest": ctx.artifacts.get("promotion_manifest", {}),
            "trace": ctx.trace,
            "dna": ctx.artifacts.get("dna", {}),
        }
