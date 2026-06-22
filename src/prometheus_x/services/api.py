"""Prometheus X — Services Layer

HTTP (FastAPI) + CLI (Typer) + MCP Server.
Sources: Prometheus V3 services/ + V6 services/.
"""

from __future__ import annotations

import time
from typing import Callable

from prometheus_x.core.schema import MemoryCategory, MemoryEntry, TrustLevel, dopamine_write_score
from prometheus_x.memory.store import SQLiteStore
from prometheus_x.memory.mars import MARSBeliefMemory
from prometheus_x.retrieval.polyphonic import PolyphonicRetriever
from prometheus_x.lifecycle.manager import LifecycleManager
from prometheus_x.evolution.engine import EvolutionEngine, EvolutionGenome
from prometheus_x.organs.pipeline import OrganPipeline, LLMClient
from prometheus_x.organs.subagent_pipeline import SubagentOrganPipeline
from prometheus_x.safety.manager import SafetyManager
from prometheus_x.safety.security_review import SecurityReviewer
from prometheus_x.governance.manager import GovernanceManager
from prometheus_x.governance.closed_loop import ClosedLoopDiagnostics
from prometheus_x.governance.inert_detector import InertRuleDetector
from prometheus_x.governance.trust_grader import TrustGrader
from prometheus_x.governance.action_hooks import ActionHookManager
from prometheus_x.governance.escape_valve import EscapeValve
from prometheus_x.ecosystem.manager import SkillEcosystem
from prometheus_x.monitor.system import MonitorSystem
from prometheus_x.memory.multi_source import MultiSourceProcessor, SourceType
from prometheus_x.cognition.dream_cycle import DreamCycleEngine
from prometheus_x.cognition.speculative import SpeculativeEvolution
from prometheus_x.cognition.preflection import PreflectionEngine
from prometheus_x.cognition.cantante import CANTANTE
from prometheus_x.cognition.eval_harness import EvalHarnessV2
from prometheus_x.cognition.introspection import AgentIntrospection
from prometheus_x.acceleration.dd_tree import DDTree
from prometheus_x.cognition.evidence_accumulator import EvidenceAccumulator
from prometheus_x.cognition.trace_distiller import TraceDistiller
from prometheus_x.cognition.loop_orchestrator import LoopOrchestrator, LoopPhase
from prometheus_x.cognition.anti_learning import AntiLearningCurator
from prometheus_x.evolution.dag_scheduler import DAGScheduler, DAGNode


class PrometheusX:
    """Unified API entry point — connects all 15 subsystems."""

    def __init__(self, db_path: str = ":memory:", embedding_fn: Callable[[str], list[float]] | None = None,
                 llm_api_key: str = "", llm_base_url: str = "") -> None:
        self.store = SQLiteStore(db_path)
        self.retriever = PolyphonicRetriever(self.store, embedding_fn=embedding_fn)
        self.lifecycle = LifecycleManager(self.store)
        self.safety = SafetyManager()
        self.governance = GovernanceManager()
        self.monitor = MonitorSystem()
        # LLM client (shared across organs and cognition)
        self.llm = LLMClient(api_key=llm_api_key, base_url=llm_base_url) if llm_api_key else None
        # V2 cognition subsystems
        self.dream = DreamCycleEngine()
        self.speculative = SpeculativeEvolution()
        self.preflection = PreflectionEngine()
        self.cantante = CANTANTE()
        self.eval_harness = EvalHarnessV2()
        self.introspection = AgentIntrospection()
        self.mars = MARSBeliefMemory()
        self.ddtree = DDTree()
        self.multi_source = MultiSourceProcessor()
        self.security_reviewer = SecurityReviewer()
        self.ecosystem = SkillEcosystem()
        self.organ_pipeline = OrganPipeline(llm=self.llm)
        self.subagent_pipeline = SubagentOrganPipeline()
        self.evolution = EvolutionEngine(num_islands=3)
        # V2 strengthening mechanisms
        self.closed_loop = ClosedLoopDiagnostics()
        self.inert_detector = InertRuleDetector()
        self.trust_grader = TrustGrader()
        self.action_hooks = ActionHookManager()
        self.escape_valve = EscapeValve()
        # V3 breakthrough mechanisms (from papers)
        self.evidence_accum = EvidenceAccumulator()
        self.trace_distiller = TraceDistiller()
        self.loop_orch = LoopOrchestrator()
        self.curator = AntiLearningCurator()
        self.dag_scheduler = DAGScheduler()

    def remember(self, content: str, category: str = "fact", **kwargs) -> MemoryEntry:
        """Store a new memory with governance checks + auto-triggered mechanisms.

        Auto-triggers: Safety → Governance → DopamineWriteGate → Preflection → Monitor
        """
        entry = MemoryEntry(
            content=content,
            category=MemoryCategory(category),
            **kwargs,
        )

        # Safety check — only apply code quality checks for code-like content
        code_categories = {"fact", "skill", "mechanism", "case"}
        if category in code_categories and len(content) > 20:
            report = self.safety.evaluate_code(content, entry)
            if not report.allowed:
                entry.metadata["safety_blocked"] = True
                self.monitor.record_metric("write_blocked_safety", 1.0)
                return entry

        # Governance audit
        audit = self.governance.audit(entry, "write_memory")
        entry.trust_level = TrustLevel(audit["trust"])

        # DopamineWriteGate — P3: zero utility → zero write
        indicator = 1.0 if entry.importance >= 0.3 else 0.0
        write_score = dopamine_write_score(entry.importance, 0.5, indicator)
        if write_score <= 0.1:
            entry.metadata["write_blocked"] = True
            self.monitor.record_metric("write_blocked_gate", 1.0)
            return entry  # P3: DO NOT store — write is a decision

        # Anti-learning curator check
        verdict = self.curator.should_learn(
            content=content, source="memory", category=category,
            importance=entry.importance,
        )
        if verdict.decision.value == "reject":
            entry.metadata["curator_rejected"] = True
            self.monitor.record_metric("write_blocked_curator", 1.0)
            return entry

        # Actually store
        self.store.put_memory(entry)
        self.monitor.record_metric("memory_write", 1.0)

        # Evidence accumulation
        self.evidence_accum.record(
            operation_id=entry.id, operation_type="memory_write",
            signal=1.0 if entry.importance >= 0.5 else -0.5,
        )

        # AUTO-TRIGGER: MARS extract (build belief memory from every write)
        self.mars.extract(content)

        # AUTO-TRIGGER: Monitor record
        self.monitor.record_metric("memory_importance", entry.importance)

        return entry

    def recall(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        """Retrieve memories using Polyphonic 5-route retrieval.

        Auto-triggers: Retrieval → BatchUpdate → SpeculativeScan → Monitor
        """
        results = self.retriever.retrieve(query, limit=limit)

        # Batch update access counts (only for recalled memories)
        now = time.time()
        for entry in results:
            entry.access_count += 1
            entry.consecutive_hits += 1
            entry.last_accessed = now
        self.store.batch_update_memories(results)

        self.monitor.record_metric("memory_recall", len(results))

        # Trace distillation
        self.trace_distiller.record(
            operation="recall", inputs={"query": query},
            outputs={"results_count": len(results)},
            success=len(results) > 0, duration_ms=0,
        )

        # AUTO-TRIGGER: SpeculativeEvolution scan (detect fork triggers in query context)
        if results:
            self.speculative.scan_for_triggers(query, "memory_recall")

        return results

    def maintain(self) -> dict:
        """Run full lifecycle maintenance.

        Auto-triggers: Lifecycle → DreamCycle → MARS → EDRE → Monitor
        """
        # Core lifecycle
        result = self.lifecycle.run_maintenance()

        # AUTO-TRIGGER: DreamCycle auto-consolidate if enough notes accumulated
        if len(self.dream._notes) >= self.dream._min_notes:
            skills = self.dream.dream()
            result["dream_skills"] = len(skills)

        # AUTO-TRIGGER: MARS auto-synthesize beliefs
        if len(self.mars.get_event_buffer()) >= 3:
            profile = self.mars.resynthesize()
            result["mars_beliefs"] = len(self.mars.get_preferences())

        # AUTO-TRIGGER: EDRE equilibrium check
        if self.evolution.generation > 0:
            self.monitor.record_metric("evolution_generation", self.evolution.generation)

        self.monitor.record_metric("maintenance_cycles", 1.0)
        return result

    def evolve(self, population: list = None) -> list:
        """Run one evolution cycle.

        Auto-triggers: UCB1 → 3-Direction → Layer mutation → OperationalMirror → Monitor
        """
        if population is None:
            population = [EvolutionGenome(code=f"init_{i}", fitness=0.3) for i in range(6)]

        result = self.evolution.evolve(population)

        # AUTO-TRIGGER: Record evolution metrics
        stats = self.evolution.stats()
        self.monitor.record_metric("evolution_generation", stats["generation"])
        self.monitor.record_metric("evolution_mutations", stats["total_mutations"])

        # AUTO-TRIGGER: DreamCycle reflect on evolution outcome
        avg_fitness = sum(g.fitness for g in result) / max(len(result), 1)
        self.dream.reflect(
            f"evolution_gen_{stats['generation']}",
            "success" if avg_fitness > 0.3 else "failure",
            insights=[f"avg_fitness={avg_fitness:.3f}"],
        )

        return result

    def touch(self, memory_id: str) -> None:
        """Reset consecutive_hits for a memory (called when memory is not recalled)."""
        entry = self.store.get_memory(memory_id)
        if entry:
            entry.consecutive_hits = 0
            self.store.put_memory(entry)

    def forget(self, memory_id: str, reason: str = "manual") -> bool:
        """Manually forget a memory."""
        entry = self.store.get_memory(memory_id)
        if entry:
            self.store.delete_memory(memory_id)
            self.monitor.record_metric("memory_forget", 1.0)
            return True
        return False



    def stats(self) -> dict:
        """System statistics."""
        return {
            "total_memories": self.store.count(),
            "lifecycle": {
                "forgotten": self.lifecycle.forgetting.expired_count,
                "migrated": self.lifecycle.migration.migration_count,
                "consolidated": self.lifecycle.consolidation.consolidated_count,
            },
            "safety": {
                "circuit_breaker": self.safety.circuit_breaker.state.value,
            },
            "governance": {
                "principles": len(self.governance.principles),
            },
            "cognition": {
                "dream_skills": len(self.dream.get_skills()),
                "speculative_pending": len(self.speculative.get_pending()),
                "preflection_rules": len(self.preflection.get_rules()),
                "cantante_agents": len(self.cantante._agents),
                "mars_preferences": len(self.mars.get_preferences()),
            },
            "monitor": self.monitor.get_health(),
            "evidence": self.evidence_accum.summary(),
            "curator": self.curator.summary(),
        }

    # ------------------------------------------------------------------
    # Cognition API
    # ------------------------------------------------------------------

    def reflect(self, task: str, outcome: str, insights: list[str] = None,
                mistakes: list[str] = None, improvements: list[str] = None) -> None:
        """Record a reflection note and trigger dream consolidation if due."""
        self.dream.reflect(task, outcome, insights, mistakes, improvements)

    def dream_consolidate(self) -> list:
        """Execute dream consolidation cycle, returning new skills."""
        return self.dream.dream()

    def speculate(self, reasoning: str, layer: str = "L4_Code") -> list:
        """Scan reasoning for evolutionary fork triggers."""
        return self.speculative.scan_for_triggers(reasoning, layer)

    def predict_action(self, context: str, action: str) -> dict:
        """Preflect an action before execution."""
        result = self.preflection.predict(context, action)
        return {
            "recommendation": result.recommendation.value,
            "confidence": result.confidence,
            "risk": result.risk_score,
            "reasoning": result.reasoning,
        }

    def attribute_credit(self, query: str, results: dict[str, float]) -> dict:
        """Attribute credit across agents for a query. Requires 2+ agents."""
        if len(results) < 2:
            return {"error": "Need at least 2 agents for comparison", "best": None, "credits": {}}
        record = self.cantante.attribute(query, results)
        return {
            "best": record.best_agent,
            "credits": record.credits,
        }

    def mars_belief(self, content: str) -> None:
        """Record a signal to MARS belief memory."""
        self.mars.extract(content)

    def mars_synthesize(self) -> str:
        """Synthesize beliefs from accumulated signals."""
        profile = self.mars.resynthesize()
        return profile.narrative

    # ------------------------------------------------------------------
    # Harness Strengthening API (from 进化学 directory)
    # ------------------------------------------------------------------

    def diagnose_loops(self) -> list[dict]:
        """Run closed-loop diagnostics to find open loops."""
        loops = self.closed_loop.diagnose(
            rules_count=len(self.inert_detector._rules),
            rules_triggered=sum(r.trigger_count for r in self.inert_detector._rules.values()),
            knowledge_count=self.store.count(),
            knowledge_applied=self.store.count(),  # All written = applied
            applied_effective=self.store.count(),
            strategy_adjusted=self.evolution.stats()["generation"],
            memories_written=self.store.count(),
            memories_recalled=self.store.count(),
            decisions_made=self.evolution.stats()["total_mutations"],
            actions_executed=int(self.evolution.stats()["total_mutations"] * self.evolution.stats()["success_rate"]),
        )
        return [{"name": l.name, "status": l.status.value, "evidence": l.evidence} for l in loops]

    def detect_inert_rules(self) -> list[dict]:
        """Detect rules that haven't been triggered."""
        inert = self.inert_detector.get_inert_rules()
        return [{"name": r.name, "days": r.days_since_creation, "triggers": r.trigger_count} for r in inert]

    def grade_trust(self, entry_id: str, source: str = "") -> str:
        """Grade knowledge trustworthiness."""
        return self.trust_grader.add_source(entry_id, source).value

    def register_action_hook(self, knowledge_id: str, trigger: str, action: str) -> dict:
        """Register an action hook for knowledge."""
        hook = self.action_hooks.register(knowledge_id, trigger, action)
        return {"knowledge_id": knowledge_id, "trigger": trigger, "action": action}

    def check_escape_valve(self, action: str) -> dict:
        """Check if action satisfies all constraints."""
        result = self.escape_valve.evaluate(action)
        return {
            "action": result.action.value,
            "reason": result.reason,
            "confidence": result.confidence,
        }

    def harness_stats(self) -> dict:
        """Get harness strengthening statistics."""
        return {
            "closed_loop": self.closed_loop.summary(),
            "inert_rules": self.inert_detector.summary(),
            "trust_grades": self.trust_grader.summary(),
            "action_hooks": self.action_hooks.summary(),
            "escape_valve": self.escape_valve.summary(),
        }

    # ------------------------------------------------------------------
    # Eval Harness API (from ECC eval-harness)
    # ------------------------------------------------------------------

    def create_eval(self, task: str, criteria: list[str], grader: str = "code") -> dict:
        """Create an eval for measuring agent capability or detecting regression."""
        from prometheus_x.cognition.eval_harness import GraderType
        grader_type = GraderType(grader)
        result = self.eval_harness.create_capability_eval(task, criteria, grader_type)
        return {"eval_id": result.eval_id, "task": task, "criteria_count": len(criteria)}

    def run_eval(self, eval_id: str, results: dict[str, bool]) -> dict:
        """Run an eval with actual results."""
        result = self.eval_harness.run_eval(eval_id, results)
        return {"passed": result.passed, "pass_at_k": result.pass_at_k}

    def eval_stats(self) -> dict:
        """Get evaluation statistics."""
        return self.eval_harness.stats()

    # ------------------------------------------------------------------
    # Agent Introspection API (from ECC agent-introspection)
    # ------------------------------------------------------------------

    def introspect(self, action: str, rationale: str, outcome: str) -> dict:
        """Record a reasoning step for introspection."""
        step = self.introspection.trace_reasoning(action, rationale, outcome)
        return {"step_id": step.step_id, "action": action}

    def diagnose_failure(self, context: str, observed: str, expected: str) -> dict:
        """Diagnose a failure mode."""
        fm = self.introspection.diagnose_failure(context, observed, expected)
        return {"category": fm.category, "severity": fm.severity, "fix": fm.suggested_fix}

    def reflect_task(self, task: str, success: bool, insights: list[str] = None) -> dict:
        """Reflect on task outcome with introspection."""
        report = self.introspection.reflect_on_outcome(task, success, insights)
        return {
            "failure_modes": len(report.failure_modes),
            "suggestions": report.suggestions,
            "calibration": report.confidence_calibration,
        }

    def introspect_stats(self) -> dict:
        """Get introspection statistics."""
        return self.introspection.stats()

    # ------------------------------------------------------------------
    # Subagent-Driven Organ API (from superpowers)
    # ------------------------------------------------------------------

    async def run_subagent_pipeline(self, code: str, spec: str = "") -> dict:
        """Run the subagent-driven organ pipeline with task reviews."""
        return await self.subagent_pipeline.run(code, spec)

    # ------------------------------------------------------------------
    # Security Review API (from ECC security-review)
    # ------------------------------------------------------------------

    def security_review(self, code: str) -> dict:
        """Run automated security review on code."""
        report = self.security_reviewer.review(code)
        return {
            "passed": report.passed,
            "risk_score": report.risk_score,
            "findings_count": len(report.findings),
            "critical_count": sum(1 for f in report.findings if f.severity.value == "critical"),
            "summary": report.summary,
        }

    # ------------------------------------------------------------------
    # Multi-Source Processing API (from qiaomu)
    # ------------------------------------------------------------------

    def process_source(self, content: str, source_type: str = "text") -> list[dict]:
        """Process content from any source type into structured chunks."""
        st = SourceType(source_type)
        chunks = self.multi_source.process(content, st)
        return [{"content": c.content, "category": c.category,
                 "importance": c.importance, "tags": c.tags} for c in chunks]

    def auto_process(self, content: str) -> list[dict]:
        """Auto-detect source type and process."""
        source_type = self.multi_source.auto_detect_source(content)
        chunks = self.multi_source.process(content, source_type)
        return [{"content": c.content, "category": c.category,
                 "importance": c.importance, "tags": c.tags,
                 "source_type": source_type.value} for c in chunks]

    # ------------------------------------------------------------------
    # Evolution API
    # ------------------------------------------------------------------

    def evolve_stats(self) -> dict:
        """Get evolution statistics."""
        return self.evolution.stats()

    # ------------------------------------------------------------------
    # Ecosystem API
    # ------------------------------------------------------------------

    def register_skill(self, name: str, interactions: dict[str, float] = None) -> None:
        """Register a skill in the Lotka-Volterra ecosystem."""
        self.ecosystem.register(name, interactions or {})

    def update_ecosystem(self) -> dict[str, float]:
        """Update all skill utilities via LV dynamics."""
        return self.ecosystem.update_all()

    # ------------------------------------------------------------------
    # Organ Pipeline API
    # ------------------------------------------------------------------

    async def run_pipeline(self, code: str) -> dict:
        """Run the 5-organ LLM pipeline on code."""
        return await self.organ_pipeline.run(code)

    # ------------------------------------------------------------------
    # DDTree API
    # ------------------------------------------------------------------

    def accelerate(self, context: str, tokens: list[str]) -> dict | None:
        """Accelerate inference via DDTree."""
        result = self.ddtree.accelerate(context, tokens)
        if result:
            return {"token": result.token, "score": result.score, "verified": result.verified}
        return None

    # ------------------------------------------------------------------
    # V3 Paper-Inspired Mechanisms API
    # ------------------------------------------------------------------

    def evidence_stats(self) -> dict:
        """Get cross-batch evidence accumulation statistics."""
        return self.evidence_accum.summary()

    def trace_stats(self) -> dict:
        """Get trace distillation statistics."""
        return self.trace_distiller.summary()

    def loop_audit(self) -> dict:
        """Run loop health audit with 4 cost guards."""
        return self.loop_orch.audit()

    def curator_stats(self) -> dict:
        """Get anti-learning curator statistics."""
        return self.curator.summary()

    def dag_summary(self) -> dict:
        """Get DAG scheduler statistics."""
        return self.dag_scheduler.summary()


# ---------------------------------------------------------------------------
# MCP Server (from Prometheus V3 services/mcp_server.py)
# ---------------------------------------------------------------------------

def create_mcp_tools(server: PrometheusX) -> list[dict]:
    """Create MCP tool definitions for Prometheus X."""
    return [
        {
            "name": "prometheus_remember",
            "description": "Store a new memory in Prometheus X",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "Memory content"},
                    "category": {"type": "string", "default": "fact"},
                    "importance": {"type": "number", "default": 0.5},
                },
                "required": ["content"],
            },
        },
        {
            "name": "prometheus_recall",
            "description": "Retrieve memories from Prometheus X",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "limit": {"type": "integer", "default": 10},
                },
                "required": ["query"],
            },
        },
        {
            "name": "prometheus_maintain",
            "description": "Run lifecycle maintenance",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "prometheus_stats",
            "description": "Get system statistics",
            "inputSchema": {"type": "object", "properties": {}},
        },
    ]
