"""Prometheus X — Unified Schema

Every data structure in the system flows through this schema.
Combines: MnemosyneV3 MemoryEntryV3 + Prometheus V6 NodeType/EdgeType + CIP_Hermes_v2 Genome.
"""

from __future__ import annotations

import math
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Optional


# ---------------------------------------------------------------------------
# UUIDv7 — time-ordered IDs (from Prometheus V3 schema.py)
# ---------------------------------------------------------------------------

def uuid7() -> str:
    """Generate a UUIDv7: 48-bit ms timestamp + 80-bit random.
    Sort order equals insertion order."""
    ts_ms = int(time.time() * 1000)
    rand_bits = uuid.uuid4().int >> 48  # 80 bits
    raw = (ts_ms << 80) | rand_bits
    h = format(raw, "032x")
    return f"{h[:8]}-{h[8:12]}-7{h[13:16]}-{h[16:20]}-{h[20:]}"


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class MemoryTier(Enum):
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
    ARCHIVE = "archive"


class MemoryCategory(Enum):
    ATOMIC_FACT = "atomic_fact"
    FACT = "fact"
    GIST = "gist"
    HALLWAY = "hallway"
    TUNNEL = "tunnel"
    BELIEF = "belief"
    CONFLICT = "conflict"
    CONSOLIDATED = "consolidated"
    SKILL = "skill"
    FORESIGHT = "foresight"
    CASE = "case"
    EXPERIMENT = "experiment"
    MECHANISM = "mechanism"
    USER_PROFILE = "user_profile"


class VeracityLevel(Enum):
    UNVERIFIED = 0.3
    PARTIAL = 0.5
    PROBABLE = 0.7
    CONFIRMED = 0.85
    HIGH_CONFIDENCE = 0.95
    CONFLICTED = 0.2


class EdgeType(Enum):
    CAUSAL = "causal"
    SEMANTIC = "semantic"
    TEMPORAL = "temporal"
    HIERARCHICAL = "hierarchical"
    HALLWAY = "hallway"
    TUNNEL = "tunnel"
    CONFLICT = "conflict"
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"


class TrustLevel(Enum):
    PENDING = "pending"
    HIGH_SIGNAL = "high_signal"
    VERIFIED = "verified"


class AutonomyLevel(IntEnum):
    L0_FULL_AUTO = 0
    L1_SEMI_AUTO = 1
    L2_CONFIRM = 2
    L3_APPROVAL = 3
    L4_FORBIDDEN = 4


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class ConfidenceAction(Enum):
    PROCEED = "proceed"
    ASK = "ask"
    DEFER = "defer"
    REJECT = "reject"


# ---------------------------------------------------------------------------
# Weibull Parameters — per-tier forgetting (from Prometheus V8 + MnemosyneV3)
# ---------------------------------------------------------------------------

WEIBULL_PARAMS: dict[MemoryTier, tuple[float, float, str]] = {
    MemoryTier.WORKING:   (7.0,   1.5, "rapid_decay_slow_tail"),
    MemoryTier.EPISODIC:  (30.0,  0.8, "exponential_like"),
    MemoryTier.SEMANTIC:  (90.0,  1.2, "resistant_then_rapid"),
    MemoryTier.PROCEDURAL:(365.0, 1.5, "skill_retention"),
    MemoryTier.ARCHIVE:   (1095.0, 2.0, "near_permanent"),
}


# ---------------------------------------------------------------------------
# Core Data Models
# ---------------------------------------------------------------------------

@dataclass
class MemoryEntry:
    """Unified memory entry — 15+ dimensions from MnemosyneV3,
    enriched with Prometheus governance fields."""
    # Identity
    id: str = field(default_factory=uuid7)
    content: str = ""
    category: MemoryCategory = MemoryCategory.ATOMIC_FACT
    tags: list[str] = field(default_factory=list)
    agent_id: str = ""
    source_memory_ids: list[str] = field(default_factory=list)

    # Vector (MiniLM 384d)
    embedding: Optional[list[float]] = None

    # Tiered storage
    tier: MemoryTier = MemoryTier.WORKING
    tier_score: float = 0.0
    last_tier_migration: float = field(default_factory=time.time)

    # Weibull forgetting
    weibull_lambda: float = 7.0
    weibull_k: float = 1.5
    consecutive_hits: int = 0
    last_accessed: float = field(default_factory=time.time)
    created_at: float = field(default_factory=time.time)

    # Importance / confidence
    importance: float = 0.5
    confidence: float = 0.5
    feedback_score: float = 0.0
    access_count: int = 0

    # Veracity (from MnemosyneV3)
    veracity: VeracityLevel = VeracityLevel.UNVERIFIED

    # Graph relationships
    depth: int = 0
    valence: float = 0.0  # -1.0 negative .. +1.0 positive

    # Hallway/Tunnel (from MnemosyneV3)
    entity_a: str = ""
    entity_b: str = ""
    wing_id: str = ""
    co_occurrence_count: int = 0

    # Belief/SHMR (from MnemosyneV3)
    belief_cluster_id: str = ""
    harmony_score: float = 0.0
    is_shmr_candidate: bool = False

    # Foresight
    foresight: str = ""
    unresolved: bool = False

    # Governance (from Prometheus V8/V11)
    trust_level: TrustLevel = TrustLevel.PENDING
    autonomy_level: AutonomyLevel = AutonomyLevel.L3_APPROVAL
    confidence_gate_action: ConfidenceAction = ConfidenceAction.DEFER

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def age_days(self) -> float:
        """Return the age of this memory in days."""
        return (time.time() - self.created_at) / 86400.0

    @property
    def staleness_days(self) -> float:
        """Return the number of days since this memory was last accessed."""
        return (time.time() - self.last_accessed) / 86400.0


@dataclass
class GraphEdge:
    """Typed edge between two memory nodes."""
    id: str = field(default_factory=uuid7)
    source_id: str = ""
    target_id: str = ""
    edge_type: EdgeType = EdgeType.SEMANTIC
    weight: float = 1.0
    confidence: float = 0.5
    created_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Belief:
    """Synthesized high-order belief from SHMR (from MnemosyneV3)."""
    id: str = field(default_factory=uuid7)
    topic: str = ""
    statement: str = ""
    confidence: float = 0.5
    harmony_score: float = 0.0
    source_memory_ids: list[str] = field(default_factory=list)
    veracity: VeracityLevel = VeracityLevel.UNVERIFIED
    created_at: float = field(default_factory=time.time)
    last_validated: float = 0.0


@dataclass
class EvolutionGenome:
    """Code genome for evolution (from CIP_Hermes_v2 + Prometheus V4)."""
    id: str = field(default_factory=uuid7)
    code: str = ""
    language: str = "python"
    fitness: float = 0.0
    age: int = 0
    lineage: list[str] = field(default_factory=list)
    sha256_fingerprint: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Weibull Forgetting Algorithm (from Prometheus V8 weibull.py + MnemosyneV3 models.py)
# ---------------------------------------------------------------------------

def compute_weibull_retention(
    tier: MemoryTier,
    age_days: float,
    base_importance: float,
    consecutive_hits: int,
) -> float:
    """Compute memory retention using Weibull survival function.

    S(t) = exp(-(t/λ)^k) * importance_boost * hit_boost

    Each tier has different λ/k parameters modeling distinct forgetting curves.
    """
    lam, k, _ = WEIBULL_PARAMS[tier]
    survival = math.exp(-((age_days / lam) ** k))
    hit_boost = min(1.0, 1.0 + consecutive_hits * 0.1)
    return min(1.0, max(0.0, base_importance * survival * hit_boost))


# ---------------------------------------------------------------------------
# Bayesian Veracity Update (from MnemosyneV3 models.py:432-453)
# ---------------------------------------------------------------------------

def bayesian_veracity_update(
    prior: float,
    likelihood: float,
    source_reliability: float,
) -> float:
    """Update confidence using Bayesian posterior.

    posterior = (prior * likelihood * source_reliability) /
                (prior * likelihood * source_reliability +
                 (1-prior) * (1-likelihood) * (1-source_reliability))
    """
    numerator = prior * likelihood * source_reliability
    denominator = numerator + (1 - prior) * (1 - likelihood) * (1 - source_reliability)
    if denominator == 0:
        return prior
    return numerator / denominator


# ---------------------------------------------------------------------------
# MMR Score (from MnemosyneV3 models.py:426-429)
# ---------------------------------------------------------------------------

def mmr_score(relevance: float, max_similarity: float, lambda_param: float = 0.7) -> float:
    """Maximal Marginal Relevance: balance relevance and diversity."""
    return lambda_param * relevance - (1 - lambda_param) * max_similarity


# ---------------------------------------------------------------------------
# DopamineWriteGate (from Prometheus V11 write_gate.py)
# ---------------------------------------------------------------------------

def dopamine_write_score(
    utility: float,
    surprise: float,
    indicator_utility: float,
    beta: float = 0.1,
) -> float:
    """Multiplicative gating: zero utility → zero write.

    score = min(1.0, indicator_utility * (utility * (surprise + beta)))
    """
    return min(1.0, indicator_utility * (utility * (surprise + beta)))
