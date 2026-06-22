# Prometheus X

**The Ultimate Self-Evolving AI Agent Memory System**

> 70+ mechanisms unified from 34 source projects into one coherent architecture.

---

## Quick Start

```bash
cd "Z:\Prometheus X"
pip install -e ".[dev]"
pytest tests/
```

```python
from prometheus_x import PrometheusX

# Initialize
px = PrometheusX(db_path="prometheus_x.db")

# Remember
entry = px.remember("Python GIL limits true parallelism", category="fact", importance=0.8)

# Recall (5-route Polyphonic retrieval)
results = px.recall("Python concurrency")

# Maintain (lifecycle: forget + migrate + consolidate)
stats = px.maintain()

# Stats
print(px.stats())
```

---

## Architecture (12 Layers)

```
L11  Ecosystem       Lotka-Volterra + EDRE + Speculative Evolution + HarnessX
L10  Collaboration   Multi-agent + CIP EventBus + Hallway/Tunnel + CAS
L9   Monitor         Z-score + Trend Prediction + CORAL Heartbeat + Alerting
L8   Governance      22-Constitution + 5-Level Autonomy + 3-Level Trust
L7   Safety          4-Layer Defense + FiveGates + CodeSlop + IronLaw
L6   Organs          Taotie→Nuwa→Darwin→Pool→Guard (12-Factor LLM Pipeline)
L5   Evolution       12-Layer GA + UCB1 Bandit + CGP + Island Parallel
L4   Lifecycle       Weibull Forgetting + Bank Migration + ZeroLLM
L3   Retrieval       Polyphonic 5-Route + RRF + MMR + Cascading Fetch
L2   Memory          Unified Entry (15 dimensions) + 13-Table Store + FTS5
L1   Services        HTTP(FastAPI) + CLI(Typer) + MCP Server
L0   Foundation      Schema + Config + EventBus + Provenance
```

---

## Mechanism Provenance (70+ mechanisms)

| # | Mechanism | Source Project | Layer |
|---|-----------|---------------|-------|
| 1 | UUIDv7 time-ordered IDs | Prometheus V3 | L0 |
| 2 | 42 NodeType + 40 EdgeType | Prometheus V6 | L0 |
| 3 | DeterministicRuleEngine (44+ rules) | Prometheus V11 | L0 |
| 4 | MemoryEntryV3 15-dimension dataclass | MnemosyneV3 | L2 |
| 5 | 13-table SQLite + FTS5 | MnemosyneV3 | L2 |
| 6 | OME 7+1 offline memory engine | MnemosyneV3 | L2 |
| 7 | Weibull forgetting (5-tier params) | Prometheus V8 | L4 |
| 8 | 4-layer Bank auto-migration | MnemosyneV3 | L4 |
| 9 | Veracity Bayesian confidence merge | MnemosyneV3 | L4 |
| 10 | ZeroLLMLifecycle (counter+timestamp) | Prometheus V11 | L4 |
| 11 | DopamineWriteGate multiplication gating | Prometheus V11 | L4 |
| 12 | Cases→Skills auto-learning | MnemosyneV3 | L4 |
| 13 | Polyphonic 5-route recall | MnemosyneV3 + Prometheus V3 | L3 |
| 14 | RRF (Reciprocal Rank Fusion) | Prometheus V3 | L3 |
| 15 | MMR diversity fusion | MnemosyneV3 | L3 |
| 16 | Hallway/Tunnel entity knowledge flow | MnemosyneV3 | L3 |
| 17 | 12-layer GA (mutate→validate→evaluate) | CIP_Hermes_v2 | L5 |
| 18 | UCB1 Bandit layer selection | Prometheus V9 | L5 |
| 19 | AdaptiveLayer meta-evolution | CIP_Hermes_v2 | L5 |
| 20 | Island parallel + ring migration | CIP_Hermes_v2 | L5 |
| 21 | 3-direction (Forward/Lateral/Reverse) | CIP_Hermes_v2 | L5 |
| 22 | L5 MetaEvolution interaction matrix | CIP_Hermes_v2 | L5 |
| 23 | CGP Cartesian genetic programming | CIP-Zhazhazhu | L5 |
| 24 | AST Mutator (4 operations) | Protogonos | L5 |
| 25 | Speculative evolution (fork triggers) | Prometheus V10 | L5 |
| 26 | 3-Stage Fitness | Prometheus V8 | L5 |
| 27 | Task-Specific Fitness (4 domains) | Hermes-MSTAR-V2.0 | L5 |
| 28 | Perturbation-Robust Fitness (Bootstrap CI) | MSTAR-V4.0 | L5 |
| 29 | 5-organ pipeline | CIP_Hermes_v2 | L6 |
| 30 | 12-Factor BaseOrgan | Protogonos | L6 |
| 31 | DNA extraction (4D features) | CIP_Hermes_v2 | L6 |
| 32 | PromotionManifest gate (safety≥0.7) | CIP_Hermes_v2 | L6 |
| 33 | 4-layer defense-in-depth | CIP_Hermes_v2 | L7 |
| 34 | FiveGates chain circuit-breaking | Prometheus V11 | L7 |
| 35 | CodeSlopDetector 5-dimension | Prometheus V11 | L7 |
| 36 | VerificationIronLaw 5-step | Prometheus V11 | L7 |
| 37 | 3-state CircuitBreaker | Prometheus V6 | L7 |
| 38 | Dynamic security auto-level | CIP_Hermes_v2 | L7 |
| 39 | 20 ForbiddenOps | CIP_Hermes_v2 | L7 |
| 40 | 22 Constitutional Principles | Prometheus V11 | L8 |
| 41 | 5-level Autonomy (L0-L4) | Prometheus V8 | L8 |
| 42 | 3-level Trust | Prometheus V8 | L8 |
| 43 | ConfidenceGate (CCSIL) | Prometheus V8 | L8 |
| 44 | EvolutionGrill 7 questions | Prometheus V11 | L8 |
| 45 | DriftDetector 4-dimension | Prometheus V11 | L8 |
| 46 | Z-score + monotonic anomaly | CIP_Hermes_v2 | L9 |
| 47 | Trend extrapolation predictor | CIP_Hermes_v2 | L9 |
| 48 | CORAL heartbeat (Reflect→Consolidate→Redirect) | Prometheus V8 | L9 |
| 49 | Self-healing engine | CIP-Zhazhazhu | L9 |
| 50 | Lotka-Volterra skill dynamics | Prometheus V10 | L11 |
| 51 | EDRE equilibrium (Lyapunov + ε-Nash) | Prometheus V10 | L11 |
| 52 | Speculative evolution fork | Prometheus V10 | L11 |
| 53 | HarnessX 9-dimension + 8 hooks | Prometheus V8Pro | L11 |
| 54 | ToolFitnessPredictor 3-layer | MSTAR-V4.0 | L11 |
| 55 | Operational Mirror (pathology detection) | Prometheus V10 | L11 |
| 56 | FGGM version control | MSTAR-V4.0 | L11 |
| 57 | EvolveMem self-evolving retrieval | MSTAR-V4.0 | L11 |
| 58 | Experience Recall trajectory memory | MSTAR-V4.0 | L11 |
| 59 | MARS belief state tracking | MSTAR-V4.0 | L11 |
| 60 | LIFE failure attribution | MSTAR-V4.0 | L11 |
| 61 | RTK Token 3-layer cache | hermes-mstar | L11 |
| 62 | SkillClaw PRM 4-level routing | hermes-agent | L11 |
| 63 | Self-Improving UCB1 bandit | hermes-scripts | L11 |
| 64 | VectorClock causal ordering | CIP-Zhazhazhu | L10 |
| 65 | CausalKnowledgeGraph | CIP-Zhazhazhu | L10 |
| 66 | CollectiveAttention heat ranking | CIP-Zhazhazhu | L10 |
| 67 | KnowledgeBridge cross-agent transfer | MnemosyneV3 | L10 |
| 68 | CAS+WAL concurrent claim | hermes-kanban-cip | L10 |
| 69 | EVO 5-Agent dedicated memory | MnemosyneV3 | L10 |
| 70 | SHMR synthetic beliefs | MnemosyneV3 | L3 |

---

## Source Projects (34)

| Family | Projects | Key Contribution |
|--------|---------|-----------------|
| Prometheus (13) | V1→V11 + Protogonos | Memory platform, governance, constitution |
| MSTAR (6) | v1→v4.0 | Self-evolving memory, DDTree, FGGM |
| Hermes (7) | agent, skills, scripts, CI | Agent integration, SkillClaw, Self-Improving |
| CIP (3) | Darwin, Kanban | Collective intelligence, event bus |
| Local (2) | CIP_Hermes_v2, MnemosyneV3 | 5-organ pipeline, Polyphonic retrieval |

---

## Code Consistency Principles

1. Single underscore for private (never double)
2. `dataclass` for all data models
3. `Enum` for all fixed categories
4. `async/await` for all I/O
5. Type hints on all public methods
6. Google-style docstrings
7. No global state
8. Composition over inheritance
9. No bare except
10. No file > 500 lines
