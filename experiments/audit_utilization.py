"""Audit: Which modules are actually called during PrometheusX runtime?"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

# Track imports
modules_before = set(sys.modules.keys())

from prometheus_x.services.api import PrometheusX
px = PrometheusX(db_path=":memory:")

# Run ALL public API methods
px.remember("test memory", importance=0.8)
px.recall("test")
px.maintain()
px.evolve()
px.reflect("task", "success", insights=["x"])
px.dream_consolidate()
px.speculate("we choose the optimal strategy")
px.predict_action("ctx", "act")
px.attribute_credit("q", {"a": 0.9, "b": 0.3})
px.mars_belief("test belief")
px.mars_synthesize()
px.register_skill("test_skill")
px.update_ecosystem()

modules_after = set(sys.modules.keys())
new_modules = sorted(modules_after - modules_before)

print("=== Modules imported during full PrometheusX lifecycle ===")
prometheus_modules = [m for m in new_modules if "prometheus_x" in m]
for m in prometheus_modules:
    print(f"  {m}")

# Now check which source modules exist vs which were imported
print("\n=== Source modules vs Import status ===")
source_root = "src/prometheus_x"
for dirpath, dirs, files in os.walk(source_root):
    for f in files:
        if f.endswith(".py") and f != "__init__.py":
            rel = os.path.relpath(os.path.join(dirpath, f), "src").replace(os.sep, ".").replace(".py", "")
            imported = rel in sys.modules
            status = "IMPORTED" if imported else "NOT IMPORTED"
            print(f"  {status:15s} {rel}")

# Check which modules are instantiated but never called
print("\n=== Subsystem utilization check ===")
subsystems = {
    "dream": px.dream,
    "speculative": px.speculative,
    "preflection": px.preflection,
    "cantante": px.cantante,
    "mars": px.mars,
    "ddtree": px.ddtree,
    "ecosystem": px.ecosystem,
    "organ_pipeline": px.organ_pipeline,
    "evolution": px.evolution,
    "safety": px.safety,
    "governance": px.governance,
    "monitor": px.monitor,
    "lifecycle": px.lifecycle,
    "retriever": px.retriever,
}

for name, obj in subsystems.items():
    cls_name = type(obj).__name__
    # Check if the object has any state changes from the operations above
    has_state = False
    if hasattr(obj, "_notes"):
        has_state = len(obj._notes) > 0
    elif hasattr(obj, "_candidates"):
        has_state = len(obj._candidates) > 0
    elif hasattr(obj, "_rules"):
        has_state = len(obj._rules) > 0
    elif hasattr(obj, "_agents"):
        has_state = len(obj._agents) > 0
    elif hasattr(obj, "_event_buffer"):
        has_state = len(obj._event_buffer) > 0
    elif hasattr(obj, "_skills"):
        has_state = len(obj._skills) > 0
    elif hasattr(obj, "_layers"):
        has_state = True  # Evolution always has layers
    elif hasattr(obj, "store"):
        has_state = obj.store.count() > 0
    else:
        has_state = True  # Safety/governance always have state

    print(f"  {name:20s} ({cls_name:25s}) state_changed={has_state}")
