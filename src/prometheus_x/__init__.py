"""Prometheus X — Package Init

Exports the unified API and all subsystems.
Uses lazy imports to avoid circular dependency issues.
"""

__version__ = "2.0.0"

# Lazy imports — only imported when accessed
__all__ = [
    "PrometheusX",
    "SQLiteStore",
    "PolyphonicRetriever",
    "LifecycleManager",
    "EvolutionEngine",
    "OrganPipeline",
    "SafetyManager",
    "GovernanceManager",
    "SkillEcosystem",
    "EDREEquilibrium",
    "OperationalMirror",
    "MonitorSystem",
    "MemoryEntry",
    "MemoryTier",
    "MemoryCategory",
    "GraphEdge",
    "Belief",
    "EvolutionGenome",
    "compute_weibull_retention",
    "bayesian_veracity_update",
    "mmr_score",
    "dopamine_write_score",
    "uuid7",
]


def __getattr__(name: str):
    """Lazy import mechanism to avoid circular dependencies."""
    if name == "PrometheusX":
        from prometheus_x.services.api import PrometheusX
        return PrometheusX
    elif name == "SQLiteStore":
        from prometheus_x.memory.store import SQLiteStore
        return SQLiteStore
    elif name == "PolyphonicRetriever":
        from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
        return PolyphonicRetriever
    elif name == "LifecycleManager":
        from prometheus_x.lifecycle.manager import LifecycleManager
        return LifecycleManager
    elif name == "EvolutionEngine":
        from prometheus_x.evolution.engine import EvolutionEngine
        return EvolutionEngine
    elif name == "OrganPipeline":
        from prometheus_x.organs.pipeline import OrganPipeline
        return OrganPipeline
    elif name == "SafetyManager":
        from prometheus_x.safety.manager import SafetyManager
        return SafetyManager
    elif name == "GovernanceManager":
        from prometheus_x.governance.manager import GovernanceManager
        return GovernanceManager
    elif name == "SkillEcosystem":
        from prometheus_x.ecosystem.manager import SkillEcosystem
        return SkillEcosystem
    elif name == "EDREEquilibrium":
        from prometheus_x.ecosystem.manager import EDREEquilibrium
        return EDREEquilibrium
    elif name == "OperationalMirror":
        from prometheus_x.ecosystem.manager import OperationalMirror
        return OperationalMirror
    elif name == "MonitorSystem":
        from prometheus_x.monitor.system import MonitorSystem
        return MonitorSystem
    elif name in ("MemoryEntry", "MemoryTier", "MemoryCategory", "GraphEdge",
                   "Belief", "EvolutionGenome", "compute_weibull_retention",
                   "bayesian_veracity_update", "mmr_score", "dopamine_write_score", "uuid7"):
        from prometheus_x.core import schema
        return getattr(schema, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
