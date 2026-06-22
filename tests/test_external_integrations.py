"""Tests for SubagentPipeline, MultiSourceProcessor, SecurityReviewer, Transforms."""
import pytest

from prometheus_x.organs.subagent_pipeline import SubagentOrganPipeline, TaskReview
from prometheus_x.memory.multi_source import MultiSourceProcessor, SourceType, ProcessedChunk
from prometheus_x.safety.security_review import SecurityReviewer, Severity
from prometheus_x.memory.transforms import apply_transforms, analyze_slop, ALL_RULES


class TestSubagentPipeline:
    @pytest.mark.asyncio
    async def test_pipeline_completes(self):
        pipeline = SubagentOrganPipeline()
        result = await pipeline.run('def hello():\n    """Greet."""\n    return "hi"')
        assert "reviews" in result
        assert len(result["reviews"]) == 6  # 5 organs + 1 final review
        assert "final_review" in result

    @pytest.mark.asyncio
    async def test_pipeline_with_spec(self):
        pipeline = SubagentOrganPipeline()
        result = await pipeline.run('def f(): return 1', spec="function should return a number")
        assert result["final_review"]["passed"] is not None

    @pytest.mark.asyncio
    async def test_reviews_structure(self):
        pipeline = SubagentOrganPipeline()
        result = await pipeline.run('x = 1')
        for review in result["reviews"]:
            assert "organ" in review
            assert "passed" in review
            assert "quality" in review


class TestMultiSourceProcessor:
    def test_auto_detect_code(self):
        msp = MultiSourceProcessor()
        assert msp.auto_detect_source("def foo(): pass") == SourceType.CODE

    def test_auto_detect_url(self):
        msp = MultiSourceProcessor()
        assert msp.auto_detect_source("Visit https://example.com") == SourceType.URL

    def test_auto_detect_conversation(self):
        msp = MultiSourceProcessor()
        assert msp.auto_detect_source("User: hello\nAssistant: hi there") == SourceType.CONVERSATION

    def test_auto_detect_document(self):
        msp = MultiSourceProcessor()
        assert msp.auto_detect_source("# Title\n\nContent here") == SourceType.DOCUMENT

    def test_process_text(self):
        msp = MultiSourceProcessor()
        chunks = msp.process("This is a paragraph about AI.\n\nThis is another paragraph.", SourceType.TEXT)
        assert len(chunks) >= 1
        assert all(c.source_type == SourceType.TEXT for c in chunks)

    def test_process_code(self):
        msp = MultiSourceProcessor()
        code = "def hello():\n    return 'hi'\n\ndef goodbye():\n    return 'bye'"
        chunks = msp.process(code, SourceType.CODE)
        assert len(chunks) >= 1
        assert all(c.source_type == SourceType.CODE for c in chunks)

    def test_process_document(self):
        msp = MultiSourceProcessor()
        doc = "# Title\n\nFirst section.\n\n## Subtitle\n\nSecond section."
        chunks = msp.process(doc, SourceType.DOCUMENT)
        assert len(chunks) >= 1

    def test_process_conversation(self):
        msp = MultiSourceProcessor()
        conv = "User: What is AI?\nAssistant: AI is artificial intelligence."
        chunks = msp.process(conv, SourceType.CONVERSATION)
        assert len(chunks) >= 1


class TestSecurityReviewer:
    def test_clean_code(self):
        sr = SecurityReviewer()
        report = sr.review('def hello():\n    return "hi"')
        assert report.passed
        assert report.risk_score == 0.0

    def test_eval_detected(self):
        sr = SecurityReviewer()
        report = sr.review('eval(input())')
        assert not report.passed
        assert any(f.severity == Severity.CRITICAL for f in report.findings)

    def test_hardcoded_secret(self):
        sr = SecurityReviewer()
        report = sr.review('password = "secret123"')
        assert not report.passed
        assert any(f.category == "secrets" for f in report.findings)

    def test_pickle_detected(self):
        sr = SecurityReviewer()
        report = sr.review('data = pickle.loads(data)')
        assert any(f.category == "serialization" for f in report.findings)


class TestTransforms:
    def test_analyze_slop_clean(self):
        result = analyze_slop("def hello(): return 42")
        assert result["total_violations"] == 0

    def test_analyze_slop_with_todos(self):
        result = analyze_slop("# TODO: fix this later")
        assert result["total_violations"] >= 1

    def test_apply_transforms(self):
        content = "# TODO: fix this\nprint('debug: x')"
        transformed, applied = apply_transforms(content)
        assert len(applied) >= 1
