"""Prometheus X — HTTP Server Tests

Integration tests for the FastAPI HTTP service layer.
"""
import pytest

try:
    from fastapi.testclient import TestClient
    from prometheus_x.services.http_server import create_app
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


@pytest.mark.skipif(not HAS_FASTAPI, reason="fastapi not installed")
class TestHTTPServer:
    """Integration tests for the HTTP API layer."""

    @pytest.fixture
    def client(self):
        from prometheus_x.services.api import PrometheusX
        server = PrometheusX(db_path=":memory:")
        app = create_app(server)
        return TestClient(app)

    def test_stats_endpoint(self, client):
        resp = client.get("/api/v1/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_memories" in data
        assert data["total_memories"] == 0

    def test_write_and_recall(self, client):
        # Write
        resp = client.post("/api/v1/memory/write", json={
            "content": "test memory via HTTP",
            "category": "fact",
            "importance": 0.8,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert data["blocked"] is False

        # Recall
        resp = client.post("/api/v1/memory/recall", json={
            "query": "test memory",
            "limit": 5,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "results" in data
        assert isinstance(data["results"], list)

    def test_delete_nonexistent(self, client):
        resp = client.delete("/api/v1/memory/nonexistent-id")
        assert resp.status_code == 404

    def test_maintenance(self, client):
        resp = client.post("/api/v1/maintenance")
        assert resp.status_code == 200
        data = resp.json()
        assert "forgotten" in data

    def test_evolve(self, client):
        resp = client.post("/api/v1/evolve", json={"population_size": 6})
        assert resp.status_code == 200
        data = resp.json()
        assert "generation" in data

    def test_dream_reflect(self, client):
        resp = client.post("/api/v1/dream/reflect", json={
            "task": "test task",
            "outcome": "success",
            "insights": ["insight1"],
        })
        assert resp.status_code == 200

    def test_preflect(self, client):
        resp = client.post("/api/v1/preflect", json={
            "context": "production code",
            "action": "add type hints",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "recommendation" in data

    def test_cantante_attribute(self, client):
        resp = client.post("/api/v1/cantante/attribute", json={
            "query": "test query",
            "results": {"agent_a": 0.9, "agent_b": 0.3},
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "best" in data

    def test_mars_belief(self, client):
        resp = client.post("/api/v1/mars/belief", json={
            "content": "Python is great",
        })
        assert resp.status_code == 200

    def test_mars_synthesize(self, client):
        resp = client.get("/api/v1/mars/synthesize")
        assert resp.status_code == 200
        data = resp.json()
        assert "narrative" in data

    def test_ecosystem_register(self, client):
        resp = client.post("/api/v1/ecosystem/register", json={
            "name": "test_skill",
        })
        assert resp.status_code == 200

    def test_ecosystem_update(self, client):
        resp = client.post("/api/v1/ecosystem/update")
        assert resp.status_code == 200
