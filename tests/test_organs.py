"""Tests for organs/pipeline.py — DNA extraction, 5-organ pipeline."""
import pytest

from prometheus_x.organs.pipeline import (
    DNAExtractor,
    LLMClient,
    OrganPipeline,
    TaotieOrgan,
    NuwaOrgan,
    DarwinOrgan,
    PoolOrgan,
    GuardOrgan,
    OrganContext,
)


class TestDNAExtractor:
    """Intent: Extract complexity/quality/risk/novelty from code."""

    def test_extracts_all_dimensions(self):
        ext = DNAExtractor()
        dna = ext.extract('def hello():\n    """Greet."""\n    return "hi"')
        assert "complexity" in dna
        assert "quality" in dna
        assert "risk" in dna
        assert "novelty" in dna

    def test_complex_increases_with_nesting(self):
        ext = DNAExtractor()
        simple = ext.extract("x = 1")
        nested = ext.extract("if x:\n    if y:\n        if z:\n            pass")
        assert nested["complexity"] > simple["complexity"]

    def test_docstring_increases_quality(self):
        ext = DNAExtractor()
        no_doc = ext.extract("def f(): return 1")
        with_doc = ext.extract('def f():\n    """Doc."""\n    return 1')
        assert with_doc["quality"] >= no_doc["quality"]

    def test_dangerous_code_increases_risk(self):
        ext = DNAExtractor()
        safe = ext.extract("x = 1")
        dangerous = ext.extract("eval(input())\nos.system('ls')")
        assert dangerous["risk"] > safe["risk"]

    def test_empty_code(self):
        ext = DNAExtractor()
        dna = ext.extract("")
        assert dna["complexity"] >= 0


class TestLLMClient:
    def test_heuristic_fallback(self):
        client = LLMClient(api_key="")
        result = client._heuristic_fallback([{"content": "hello"}])
        assert "heuristic" in result

    def test_empty_messages(self):
        client = LLMClient(api_key="")
        result = client._heuristic_fallback([])
        assert "heuristic" in result


class TestOrganPipeline:
    @pytest.mark.asyncio
    async def test_pipeline_completes(self):
        pipeline = OrganPipeline()
        result = await pipeline.run('def hello(): return "hi"')
        assert "manifest" in result
        assert "trace" in result
        assert len(result["trace"]) == 5

    @pytest.mark.asyncio
    async def test_pipeline_produces_dna(self):
        pipeline = OrganPipeline()
        result = await pipeline.run('def f(): return 1')
        assert "dna" in result
        assert "complexity" in result["dna"]

    @pytest.mark.asyncio
    async def test_empty_code_pipeline(self):
        pipeline = OrganPipeline()
        result = await pipeline.run("")
        assert "manifest" in result


class TestGuardOrgan:
    @pytest.mark.asyncio
    async def test_safety_gate_blocks(self):
        guard = GuardOrgan()
        ctx = OrganContext()
        ctx.artifacts["validated"] = [
            {"safety_score": 0.3, "validation_score": 0.8}
        ]
        ctx = await guard.process(ctx)
        manifest = ctx.artifacts["promotion_manifest"]
        assert len(manifest["rejected"]) == 1
        assert len(manifest["promoted"]) == 0

    @pytest.mark.asyncio
    async def test_high_score_promoted(self):
        guard = GuardOrgan()
        ctx = OrganContext()
        ctx.artifacts["validated"] = [
            {"safety_score": 0.9, "validation_score": 0.8}
        ]
        ctx = await guard.process(ctx)
        manifest = ctx.artifacts["promotion_manifest"]
        assert len(manifest["promoted"]) == 1

    @pytest.mark.asyncio
    async def test_empty_candidates(self):
        guard = GuardOrgan()
        ctx = OrganContext()
        ctx.artifacts["validated"] = []
        ctx = await guard.process(ctx)
        manifest = ctx.artifacts["promotion_manifest"]
        assert len(manifest["promoted"]) == 0
        assert len(manifest["rejected"]) == 0
