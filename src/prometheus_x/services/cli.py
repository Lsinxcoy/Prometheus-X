"""Prometheus X — CLI (Typer)

Full CLI interface covering all PrometheusX subsystems.
"""

from __future__ import annotations

import json
from typing import Optional

import typer

from prometheus_x.services.api import PrometheusX

app = typer.Typer(
    name="prometheus",
    help="Prometheus X — Self-evolving AI agent memory system",
    no_args_is_help=True,
)
_server: PrometheusX | None = None


def _get_server() -> PrometheusX:
    global _server
    if _server is None:
        _server = PrometheusX()
    return _server


# ---------------------------------------------------------------------------
# Memory commands
# ---------------------------------------------------------------------------

@app.command()
def remember(
    content: str = typer.Argument(..., help="Memory content to store"),
    category: str = typer.Option("fact", help="Memory category"),
    importance: float = typer.Option(0.5, help="Importance score (0-1)"),
    tags: str = typer.Option("", help="Comma-separated tags"),
):
    """Store a new memory."""
    server = _get_server()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    entry = server.remember(content=content, category=category, importance=importance, tags=tag_list)
    blocked = entry.metadata.get("write_blocked", False) or entry.metadata.get("safety_blocked", False)
    status = "BLOCKED" if blocked else "OK"
    typer.echo(f"[{status}] id={entry.id}  category={entry.category.value}  trust={entry.trust_level.value}")
    typer.echo(f"  content: {entry.content[:80]}")


@app.command()
def recall(
    query: str = typer.Argument(..., help="Search query"),
    limit: int = typer.Option(10, help="Max results"),
):
    """Retrieve memories by query."""
    server = _get_server()
    results = server.recall(query=query, limit=limit)
    if not results:
        typer.echo("No memories found.")
        return
    typer.echo(f"Found {len(results)} memories:\n")
    for i, e in enumerate(results, 1):
        typer.echo(
            f"  [{i}] id={e.id}  tier={e.tier.value}  "
            f"category={e.category.value}  importance={e.importance:.2f}  "
            f"confidence={e.confidence:.2f}  access={e.access_count}"
        )
        typer.echo(f"      {e.content[:100]}")


@app.command()
def forget(
    memory_id: str = typer.Argument(..., help="Memory ID to forget"),
):
    """Manually forget a memory by ID."""
    server = _get_server()
    success = server.forget(memory_id)
    if success:
        typer.echo(f"Forgot memory {memory_id}")
    else:
        typer.echo(f"Memory {memory_id} not found", err=True)
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

@app.command()
def maintain():
    """Run full lifecycle maintenance cycle."""
    server = _get_server()
    result = server.maintain()
    typer.echo(json.dumps(result, indent=2))


@app.command()
def stats():
    """Show system statistics."""
    server = _get_server()
    data = server.stats()
    typer.echo(json.dumps(data, indent=2, default=str))


# ---------------------------------------------------------------------------
# Evolution
# ---------------------------------------------------------------------------

@app.command()
def evolve(
    population: int = typer.Option(6, help="Population size"),
):
    """Run one evolution cycle."""
    server = _get_server()
    genomes = server.evolve()
    typer.echo(f"Generation {server.evolution.generation}:")
    for g in genomes:
        typer.echo(f"  id={g.id}  fitness={g.fitness:.4f}  age={g.age}  code={g.code[:40]}")


# ---------------------------------------------------------------------------
# Dream / Cognition
# ---------------------------------------------------------------------------

@app.command()
def dream_reflect(
    task: str = typer.Argument(..., help="Task description"),
    outcome: str = typer.Option("success", help="Outcome: success/failure"),
    insights: list[str] = typer.Option([], help="Key insights"),
):
    """Record a reflection note for dream consolidation."""
    server = _get_server()
    server.reflect(task=task, outcome=outcome, insights=insights)
    notes_count = len(server.dream._notes)
    typer.echo(f"Reflected on '{task}' ({outcome}). Notes queued: {notes_count}")


@app.command(name="dream-consolidate")
def dream_consolidate_cmd():
    """Execute the 7-step dream consolidation pipeline."""
    server = _get_server()
    new_skills = server.dream_consolidate()
    if new_skills:
        typer.echo(f"New skills consolidated: {len(new_skills)}")
        for s in new_skills:
            typer.echo(f"  skill: {s.name}  confidence={s.confidence:.2f}  patterns={s.patterns}")
    else:
        typer.echo("No new skills consolidated.")
    typer.echo(f"Total skills: {len(server.dream.get_skills())}")


# ---------------------------------------------------------------------------
# Preflection
# ---------------------------------------------------------------------------

@app.command()
def preflect(
    context: str = typer.Argument(..., help="Current execution context"),
    action: str = typer.Argument(..., help="Proposed action"),
):
    """Predict consequences before executing an action."""
    server = _get_server()
    result = server.predict_action(context=context, action=action)
    typer.echo(f"Recommendation : {result['recommendation']}")
    typer.echo(f"Confidence     : {result['confidence']:.2f}")
    typer.echo(f"Risk           : {result['risk']:.2f}")
    typer.echo(f"Reasoning      : {result['reasoning']}")


# ---------------------------------------------------------------------------
# MARS Belief
# ---------------------------------------------------------------------------

@app.command(name="mars-belief")
def mars_belief_cmd(
    content: str = typer.Argument(..., help="Signal content to extract belief from"),
):
    """Record a signal to MARS belief memory."""
    server = _get_server()
    server.mars_belief(content)
    typer.echo(f"Signal buffered. Buffer size: {len(server.mars.get_event_buffer())}")


@app.command(name="mars-synthesize")
def mars_synthesize_cmd():
    """Synthesize beliefs from accumulated MARS signals."""
    server = _get_server()
    narrative = server.mars_synthesize()
    typer.echo(f"Narrative : {narrative}")
    prefs = server.mars.get_preferences()
    typer.echo(f"Preferences: {len(prefs)}")
    for p in prefs:
        typer.echo(f"  topic={p.topic}  stance={p.stance}  strength={p.strength:.2f}")


# ---------------------------------------------------------------------------
# Ecosystem
# ---------------------------------------------------------------------------

@app.command(name="ecosystem-register")
def ecosystem_register_cmd(
    name: str = typer.Argument(..., help="Skill name to register"),
):
    """Register a skill in the Lotka-Volterra ecosystem."""
    server = _get_server()
    server.register_skill(name=name)
    typer.echo(f"Registered skill '{name}'")


@app.command(name="ecosystem-update")
def ecosystem_update_cmd():
    """Update all skill utilities via Lotka-Volterra dynamics."""
    server = _get_server()
    utilities = server.update_ecosystem()
    typer.echo("Ecosystem updated:")
    for skill, u in sorted(utilities.items(), key=lambda x: x[1], reverse=True):
        typer.echo(f"  {skill}: {u:.4f}")


# ---------------------------------------------------------------------------
# HTTP Server
# ---------------------------------------------------------------------------

@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Host"),
    port: int = typer.Option(8000, help="Port"),
):
    """Start the HTTP API server."""
    import uvicorn
    from prometheus_x.services.http_server import create_app
    server = _get_server()
    create_app(server=server)
    typer.echo(f"Starting Prometheus X HTTP server on {host}:{port}")
    uvicorn.run("prometheus_x.services.http_server:app", host=host, port=port, reload=False)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app()
