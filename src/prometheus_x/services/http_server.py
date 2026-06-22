"""Prometheus X V2 — FastAPI HTTP Server

Provides RESTful API endpoints for all PrometheusX subsystems.
Each endpoint maps to a PrometheusX method with Pydantic request/response models.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from prometheus_x.services.api import PrometheusX


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Prometheus X API",
    version="2.0.0",
    description="HTTP interface for the self-evolving AI agent memory system.",
)

_server: PrometheusX | None = None


def get_server() -> PrometheusX:
    if _server is None:
        raise HTTPException(status_code=503, detail="Server not initialised")
    return _server


@app.on_event("startup")
def _startup() -> None:
    global _server
    if _server is None:
        _server = PrometheusX()


def create_app(server: PrometheusX | None = None) -> FastAPI:
    """Factory: create app with optional pre-built server instance."""
    global _server
    if server is not None:
        _server = server
    return app


# ---------------------------------------------------------------------------
# 1. POST /api/v1/memory/write
# ---------------------------------------------------------------------------

class MemoryWriteRequest(BaseModel):
    content: str = Field(..., description="Memory content to store")
    category: str = Field("fact", description="Memory category")
    importance: float = Field(0.5, ge=0.0, le=1.0, description="Importance score")
    tags: list[str] = Field(default_factory=list)


class MemoryWriteResponse(BaseModel):
    id: str
    content: str
    category: str
    trust_level: str
    blocked: bool


@app.post("/api/v1/memory/write", response_model=MemoryWriteResponse)
def memory_write(req: MemoryWriteRequest) -> MemoryWriteResponse:
    """Store a new memory with governance checks and DopamineWriteGate."""
    server = get_server()
    try:
        entry = server.remember(
            content=req.content,
            category=req.category,
            importance=req.importance,
            tags=req.tags,
        )
        blocked = entry.metadata.get("write_blocked", False) or entry.metadata.get("safety_blocked", False)
        return MemoryWriteResponse(
            id=entry.id,
            content=entry.content,
            category=entry.category.value,
            trust_level=entry.trust_level.value,
            blocked=blocked,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Memory write failed: {e}")


# ---------------------------------------------------------------------------
# 2. POST /api/v1/memory/recall
# ---------------------------------------------------------------------------

class MemoryRecallRequest(BaseModel):
    query: str = Field(..., description="Search query")
    limit: int = Field(10, ge=1, le=100, description="Max results")


class MemoryRecallItem(BaseModel):
    id: str
    content: str
    category: str
    importance: float
    confidence: float
    tier: str
    access_count: int


class MemoryRecallResponse(BaseModel):
    results: list[MemoryRecallItem]
    total: int


@app.post("/api/v1/memory/recall", response_model=MemoryRecallResponse)
def memory_recall(req: MemoryRecallRequest) -> MemoryRecallResponse:
    """Retrieve memories using Polyphonic 5-route retrieval."""
    server = get_server()
    try:
        entries = server.recall(query=req.query, limit=req.limit)
        items = [
            MemoryRecallItem(
                id=e.id,
                content=e.content,
                category=e.category.value,
                importance=e.importance,
                confidence=e.confidence,
                tier=e.tier.value,
                access_count=e.access_count,
            )
            for e in entries
        ]
        return MemoryRecallResponse(results=items, total=len(items))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Memory recall failed: {e}")


# ---------------------------------------------------------------------------
# 3. DELETE /api/v1/memory/{id}
# ---------------------------------------------------------------------------

class MemoryDeleteResponse(BaseModel):
    deleted: bool
    memory_id: str


@app.delete("/api/v1/memory/{memory_id}", response_model=MemoryDeleteResponse)
def memory_delete(memory_id: str) -> MemoryDeleteResponse:
    """Manually forget a memory by ID."""
    server = get_server()
    try:
        success = server.forget(memory_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"Memory {memory_id} not found")
        return MemoryDeleteResponse(deleted=True, memory_id=memory_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Memory delete failed: {e}")


# ---------------------------------------------------------------------------
# 4. POST /api/v1/maintenance
# ---------------------------------------------------------------------------

class MaintenanceResponse(BaseModel):
    forgotten: int
    migrated: int
    consolidated: int
    success: bool


@app.post("/api/v1/maintenance", response_model=MaintenanceResponse)
def run_maintenance() -> MaintenanceResponse:
    """Run full lifecycle maintenance (forgetting, migration, consolidation)."""
    server = get_server()
    try:
        result = server.maintain()
        return MaintenanceResponse(
            forgotten=result.get("forgotten", 0),
            migrated=result.get("migrated", 0),
            consolidated=result.get("consolidated", 0),
            success=True,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Maintenance failed: {e}")


# ---------------------------------------------------------------------------
# 5. GET /api/v1/stats
# ---------------------------------------------------------------------------

@app.get("/api/v1/stats")
def get_stats() -> dict:
    """Return system statistics across all subsystems."""
    server = get_server()
    try:
        return server.stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stats failed: {e}")


# ---------------------------------------------------------------------------
# 6. POST /api/v1/evolve
# ---------------------------------------------------------------------------

class EvolveRequest(BaseModel):
    population_size: int = Field(6, ge=1, le=50, description="Population size for evolution")


class EvolvedGenome(BaseModel):
    id: str
    code: str
    fitness: float
    age: int


class EvolveResponse(BaseModel):
    generation: int
    population: list[EvolvedGenome]
    stats: dict


@app.post("/api/v1/evolve", response_model=EvolveResponse)
def run_evolve(req: EvolveRequest) -> EvolveResponse:
    """Run one evolution cycle with UCB1 bandit selection and island parallel."""
    server = get_server()
    try:
        population = server.evolve()
        genomes = [
            EvolvedGenome(id=g.id, code=g.code, fitness=g.fitness, age=g.age)
            for g in population
        ]
        stats = server.evolution.stats()
        return EvolveResponse(
            generation=stats["generation"],
            population=genomes,
            stats=stats,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evolution failed: {e}")


# ---------------------------------------------------------------------------
# 7. POST /api/v1/dream/reflect
# ---------------------------------------------------------------------------

class ReflectRequest(BaseModel):
    task: str = Field(..., description="Task description")
    outcome: str = Field(..., description="Outcome: success/failure")
    insights: list[str] = Field(default_factory=list)
    mistakes: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)


class ReflectResponse(BaseModel):
    notes_count: int
    queued: bool


@app.post("/api/v1/dream/reflect", response_model=ReflectResponse)
def dream_reflect(req: ReflectRequest) -> ReflectResponse:
    """Record a reflection note for dream consolidation."""
    server = get_server()
    try:
        server.reflect(
            task=req.task,
            outcome=req.outcome,
            insights=req.insights,
            mistakes=req.mistakes,
            improvements=req.improvements,
        )
        notes_count = len(server.dream._notes)
        return ReflectResponse(notes_count=notes_count, queued=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reflect failed: {e}")


# ---------------------------------------------------------------------------
# 8. POST /api/v1/dream/consolidate
# ---------------------------------------------------------------------------

class SkillSummary(BaseModel):
    name: str
    description: str
    confidence: float
    patterns: list[str]


class DreamConsolidateResponse(BaseModel):
    new_skills: list[SkillSummary]
    total_skills: int


@app.post("/api/v1/dream/consolidate", response_model=DreamConsolidateResponse)
def dream_consolidate() -> DreamConsolidateResponse:
    """Execute the 7-step dream consolidation pipeline."""
    server = get_server()
    try:
        new_skills = server.dream_consolidate()
        skills = [
            SkillSummary(
                name=s.name,
                description=s.description,
                confidence=s.confidence,
                patterns=s.patterns,
            )
            for s in new_skills
        ]
        return DreamConsolidateResponse(
            new_skills=skills,
            total_skills=len(server.dream.get_skills()),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dream consolidation failed: {e}")


# ---------------------------------------------------------------------------
# 9. POST /api/v1/speculate
# ---------------------------------------------------------------------------

class SpeculateRequest(BaseModel):
    reasoning: str = Field(..., description="Reasoning text to scan for triggers")
    layer: str = Field("L4_Code", description="Evolution layer to target")


class ForkSummary(BaseModel):
    trigger: str
    category: str
    layer: str
    evaluated: bool


class SpeculateResponse(BaseModel):
    forks: list[ForkSummary]
    total_pending: int


@app.post("/api/v1/speculate", response_model=SpeculateResponse)
def run_speculate(req: SpeculateRequest) -> SpeculateResponse:
    """Scan reasoning output for evolutionary fork triggers."""
    server = get_server()
    try:
        forks = server.speculate(reasoning=req.reasoning, layer=req.layer)
        summaries = [
            ForkSummary(
                trigger=f.trigger,
                category=f.category,
                layer=f.layer,
                evaluated=f.evaluated,
            )
            for f in forks
        ]
        return SpeculateResponse(
            forks=summaries,
            total_pending=len(server.speculative.get_pending()),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Speculate failed: {e}")


# ---------------------------------------------------------------------------
# 10. POST /api/v1/preflect
# ---------------------------------------------------------------------------

class PreflectRequest(BaseModel):
    context: str = Field(..., description="Current execution context")
    action: str = Field(..., description="Proposed action")


class PreflectResponse(BaseModel):
    recommendation: str
    confidence: float
    risk: float
    reasoning: str


@app.post("/api/v1/preflect", response_model=PreflectResponse)
def run_preflect(req: PreflectRequest) -> PreflectResponse:
    """Preflect an action before execution — predict consequences."""
    server = get_server()
    try:
        result = server.predict_action(context=req.context, action=req.action)
        return PreflectResponse(
            recommendation=result["recommendation"],
            confidence=result["confidence"],
            risk=result["risk"],
            reasoning=result["reasoning"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preflection failed: {e}")


# ---------------------------------------------------------------------------
# 11. POST /api/v1/cantante/attribute
# ---------------------------------------------------------------------------

class AttributeRequest(BaseModel):
    query: str = Field(..., description="Query that was answered")
    results: dict[str, float] = Field(..., description="{agent_id: reward}")


class AttributeResponse(BaseModel):
    best: str | None
    credits: dict[str, float]


@app.post("/api/v1/cantante/attribute", response_model=AttributeResponse)
def cantante_attribute(req: AttributeRequest) -> AttributeResponse:
    """Attribute credit across agents for a query result."""
    server = get_server()
    try:
        result = server.attribute_credit(query=req.query, results=req.results)
        return AttributeResponse(
            best=result.get("best"),
            credits=result.get("credits", {}),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Credit attribution failed: {e}")


# ---------------------------------------------------------------------------
# 12. POST /api/v1/mars/belief
# ---------------------------------------------------------------------------

class MarsBeliefRequest(BaseModel):
    content: str = Field(..., description="Signal content to extract belief from")


class MarsBeliefResponse(BaseModel):
    signal_id: str
    buffered: bool


@app.post("/api/v1/mars/belief", response_model=MarsBeliefResponse)
def mars_belief(req: MarsBeliefRequest) -> MarsBeliefResponse:
    """Record a signal to MARS belief memory (EventBuffer)."""
    server = get_server()
    try:
        signal = server.mars.extract(req.content)
        return MarsBeliefResponse(signal_id=signal.id, buffered=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MARS belief failed: {e}")


# ---------------------------------------------------------------------------
# 13. GET /api/v1/mars/synthesize
# ---------------------------------------------------------------------------

class MarsSynthesizeResponse(BaseModel):
    narrative: str
    confidence: float
    preferences: int


@app.get("/api/v1/mars/synthesize", response_model=MarsSynthesizeResponse)
def mars_synthesize() -> MarsSynthesizeResponse:
    """Synthesize beliefs from accumulated MARS signals into narrative."""
    server = get_server()
    try:
        profile = server.mars.resynthesize()
        return MarsSynthesizeResponse(
            narrative=profile.narrative,
            confidence=profile.confidence,
            preferences=len(profile.preferences),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MARS synthesize failed: {e}")


# ---------------------------------------------------------------------------
# 14. POST /api/v1/ecosystem/register
# ---------------------------------------------------------------------------

class EcosystemRegisterRequest(BaseModel):
    name: str = Field(..., description="Skill name")
    interactions: dict[str, float] = Field(
        default_factory=dict,
        description="{other_skill: synergy_score}",
    )


class EcosystemRegisterResponse(BaseModel):
    registered: bool
    name: str


@app.post("/api/v1/ecosystem/register", response_model=EcosystemRegisterResponse)
def ecosystem_register(req: EcosystemRegisterRequest) -> EcosystemRegisterResponse:
    """Register a skill in the Lotka-Volterra ecosystem."""
    server = get_server()
    try:
        server.register_skill(name=req.name, interactions=req.interactions)
        return EcosystemRegisterResponse(registered=True, name=req.name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ecosystem register failed: {e}")


# ---------------------------------------------------------------------------
# 15. POST /api/v1/ecosystem/update
# ---------------------------------------------------------------------------

class EcosystemUpdateResponse(BaseModel):
    utilities: dict[str, float]


@app.post("/api/v1/ecosystem/update", response_model=EcosystemUpdateResponse)
def ecosystem_update() -> EcosystemUpdateResponse:
    """Update all skill utilities via Lotka-Volterra dynamics."""
    server = get_server()
    try:
        utilities = server.update_ecosystem()
        return EcosystemUpdateResponse(utilities=utilities)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ecosystem update failed: {e}")
