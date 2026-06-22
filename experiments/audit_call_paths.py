"""Deep audit: Trace actual call paths during PrometheusX operations."""
import sys, os, ast

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

# For each source module, find all public classes and methods
source_root = "src/prometheus_x"
all_methods = {}  # module -> [methods]

for dirpath, dirs, files in os.walk(source_root):
    for f in files:
        if not f.endswith(".py") or f == "__init__.py":
            continue
        fp = os.path.join(dirpath, f)
        rel = os.path.relpath(fp, "src").replace(os.sep, ".").replace(".py", "")
        try:
            with open(fp, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
        except:
            continue
        methods = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith("_"):
                    methods.append(node.name)
        all_methods[rel] = methods

# Now trace what PrometheusX actually calls
print("=== Method call tracing ===\n")

# Key operations and their call chains
operations = {
    "remember()": [
        "prometheus_x.services.api.PrometheusX.remember",
        "prometheus_x.safety.manager.SafetyManager.evaluate_code",
        "prometheus_x.governance.manager.GovernanceManager.audit",
        "prometheus_x.memory.store.SQLiteStore.put_memory",
    ],
    "recall()": [
        "prometheus_x.services.api.PrometheusX.recall",
        "prometheus_x.retrieval.polyphonic.PolyphonicRetriever.retrieve",
        "prometheus_x.memory.store.SQLiteStore.search_fts",
        "prometheus_x.memory.store.SQLiteStore.batch_update_memories",
    ],
    "maintain()": [
        "prometheus_x.lifecycle.manager.LifecycleManager.run_maintenance",
        "prometheus_x.lifecycle.manager.WeibullForgettingEngine.run",
        "prometheus_x.lifecycle.manager.BankMigrationEngine.run",
        "prometheus_x.lifecycle.manager.VeracityConsolidator.run",
        "prometheus_x.lifecycle.manager.CasesToSkillsExtractor.run",
        "prometheus_x.lifecycle.manager.ZeroLLMLifecycle.should_promote",
        "prometheus_x.lifecycle.manager.ZeroLLMLifecycle.should_forget",
    ],
    "evolve()": [
        "prometheus_x.evolution.engine.EvolutionEngine.evolve",
        "prometheus_x.evolution.strategies.UCB1Bandit.select",
        "prometheus_x.evolution.strategies.ForwardDirection.apply",
        "prometheus_x.evolution.strategies.LateralDirection.apply",
        "prometheus_x.evolution.strategies.ReverseDirection.apply",
    ],
    "dream_consolidate()": [
        "prometheus_x.cognition.dream_cycle.DreamCycleEngine.dream",
        "prometheus_x.cognition.dream_cycle.DreamCycleEngine._phase_select",
        "prometheus_x.cognition.dream_cycle.DreamCycleEngine._phase_simulate",
        "prometheus_x.cognition.dream_cycle.DreamCycleEngine._phase_consolidate",
    ],
    "reflect()": [
        "prometheus_x.cognition.dream_cycle.DreamCycleEngine.reflect",
    ],
    "speculate()": [
        "prometheus_x.cognition.speculative.SpeculativeEvolution.scan_for_triggers",
    ],
    "predict_action()": [
        "prometheus_x.cognition.preflection.PreflectionEngine.predict",
    ],
    "attribute_credit()": [
        "prometheus_x.cognition.cantante.CANTANTE.attribute",
    ],
    "mars_belief()": [
        "prometheus_x.memory.mars.MARSBeliefMemory.extract",
    ],
    "register_skill()": [
        "prometheus_x.ecosystem.manager.SkillEcosystem.register",
    ],
    "update_ecosystem()": [
        "prometheus_x.ecosystem.manager.SkillEcosystem.update_all",
    ],
}

# Methods that are NEVER called during normal operations
never_called = []
for module, methods in all_methods.items():
    for method in methods:
        full_name = f"{module}.{method}"
        found = False
        for op, call_chain in operations.items():
            if any(full_name in call for call in call_chain):
                found = True
                break
        if not found:
            never_called.append(full_name)

print("=== Methods NEVER called during normal PrometheusX operations ===\n")
for m in sorted(never_called):
    print(f"  {m}")

print(f"\nTotal never-called methods: {len(never_called)}")

# Count by module
module_counts = {}
for m in never_called:
    mod = m.rsplit(".", 1)[0]
    module_counts[mod] = module_counts.get(mod, 0) + 1

print(f"\n=== By module ===")
for mod, count in sorted(module_counts.items(), key=lambda x: -x[1]):
    total = len(all_methods.get(mod, []))
    print(f"  {mod:45s} {count}/{total} never called ({count/max(total,1)*100:.0f}%)")
