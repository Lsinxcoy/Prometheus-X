"""Mutation Testing Framework for Prometheus X

Proves that tests can catch real bugs by introducing mutations.
Each mutation is a small, targeted change to the source code.
If tests fail after mutation → test KILLED the mutation (good).
If tests pass after mutation → test SURVIVED the mutation (bad).

Rule: "Evidence before claims" — we prove tests work, not assume.
"""
import os
import sys
import subprocess
import time
import json
from dataclasses import dataclass, field
from enum import Enum


class MutationResult(Enum):
    KILLED = "killed"      # Test caught the bug
    SURVIVED = "survived"  # Test didn't catch the bug
    ERROR = "error"        # Mutation caused syntax error


@dataclass
class Mutation:
    name: str
    file: str
    description: str
    original: str
    mutated: str


# Define mutations for key functions
MUTATIONS = [
    # === schema.py mutations ===
    Mutation(
        name="weibull_remove_survival",
        file="src/prometheus_x/core/schema.py",
        description="Remove exponential decay (always return 1.0)",
        original='survival = math.exp(-((age_days / lam) ** k))',
        mutated='survival = 1.0',
    ),
    Mutation(
        name="weibull_swap_lambda_k",
        file="src/prometheus_x/core/schema.py",
        description="Swap lambda and k parameters",
        original='lam, k, _ = WEIBULL_PARAMS[tier]',
        mutated='k, lam, _ = WEIBULL_PARAMS[tier]',
    ),
    Mutation(
        name="bayesian_zero_numerator",
        file="src/prometheus_x/core/schema.py",
        description="Always return 0.5 (break Bayesian update)",
        original='return numerator / denominator',
        mutated='return 0.5',
    ),
    Mutation(
        name="dopamine_always_write",
        file="src/prometheus_x/core/schema.py",
        description="Remove write gate (always allow)",
        original='return min(1.0, indicator_utility * (utility * (surprise + beta)))',
        mutated='return 1.0',
    ),
    Mutation(
        name="mmr_ignore_relevance",
        file="src/prometheus_x/core/schema.py",
        description="MMR ignores relevance (lambda=0 always)",
        original='return lambda_param * relevance - (1 - lambda_param) * max_similarity',
        mutated='return - (1 - lambda_param) * max_similarity',
    ),

    # === safety/manager.py mutations ===
    Mutation(
        name="circuit_breaker_low_threshold",
        file="src/prometheus_x/safety/manager.py",
        description="Circuit breaker opens after 1 failure instead of 5",
        original='self._failure_count >= self._threshold',
        mutated='self._failure_count >= 1',
    ),
    Mutation(
        name="five_gates_always_pass",
        file="src/prometheus_x/safety/manager.py",
        description="FiveGates always allows (break safety)",
        original='return False, "DENY"',
        mutated='return True, "ALLOW"',
    ),
    Mutation(
        name="slop_score_max_100",
        file="src/prometheus_x/safety/manager.py",
        description="SlopScore max raised from 70 to 100",
        original='return self.total >= SLOP_PASS_THRESHOLD',
        mutated='return self.total >= 1',
    ),

    # === governance/manager.py mutations ===
    Mutation(
        name="autonomy_always_allow",
        file="src/prometheus_x/governance/manager.py",
        description="Autonomy manager always allows (break governance)",
        original='if current_level.value < required.value:',
        mutated='if current_level.value > required.value:',
    ),
    Mutation(
        name="trust_upgrade_too_easy",
        file="src/prometheus_x/governance/manager.py",
        description="Trust upgrades after 1 source instead of 2",
        original='if len(self._sources[memory_id]) >= 2:',
        mutated='if len(self._sources[memory_id]) >= 1:',
    ),

    # === evolution/engine.py mutations ===
    Mutation(
        name="ucb1_no_exploration",
        file="src/prometheus_x/evolution/strategies.py",
        description="UCB1 removes exploration bonus (pure exploitation)",
        original='math.sqrt(2 * math.log(total_pulls) / self._stats[arm]["pulls"])',
        mutated='0',
    ),
    Mutation(
        name="fitness_no_age_increment",
        file="src/prometheus_x/evolution/engine.py",
        description="Genome age never increments",
        original='genome.age += 1',
        mutated='pass',
    ),

    # === memory/mars.py mutations ===
    Mutation(
        name="mars_buffer_no_limit",
        file="src/prometheus_x/memory/mars.py",
        description="MARS buffer has no size limit",
        original='if len(self._event_buffer) > self._buffer_size:',
        mutated='if len(self._event_buffer) > 999999:',
    ),

    # === ecosystem/manager.py mutations ===
    Mutation(
        name="lv_no_carrying_capacity",
        file="src/prometheus_x/ecosystem/manager.py",
        description="LV removes carrying capacity (unlimited growth)",
        original='competition = self._updater._r * u * (1 - u / self._updater._K)',
        mutated='competition = self._updater._r * u',
    ),
]


def apply_mutation(mutation: Mutation) -> bool:
    """Apply a mutation to the source file. Returns True if successful."""
    filepath = os.path.join(os.path.dirname(__file__), "..", mutation.file)
    if not os.path.exists(filepath):
        return False

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    if mutation.original not in content:
        return False

    new_content = content.replace(mutation.original, mutation.mutated, 1)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    return True


def revert_mutation(mutation: Mutation):
    """Revert a mutation."""
    filepath = os.path.join(os.path.dirname(__file__), "..", mutation.file)
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    new_content = content.replace(mutation.mutated, mutation.original, 1)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)


def run_tests() -> tuple[bool, str]:
    """Run test suite. Returns (passed, output)."""
    python_exe = r"C:\Users\41228\AppData\Local\Python\bin\python.exe"
    try:
        result = subprocess.run(
            [python_exe, "-m", "pytest", "tests/", "-q", "--tb=no", "--no-header"],
            capture_output=True, text=True, timeout=120,
            cwd=r"Z:\Prometheus X",
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)


def run_mutation_testing():
    """Run mutation testing on all defined mutations."""
    print("=" * 70)
    print("  MUTATION TESTING — Proving tests catch real bugs")
    print("=" * 70)
    print()

    # First, verify base tests pass
    print("--- Baseline: verifying base tests pass ---")
    passed, output = run_tests()
    if not passed:
        print("  FATAL: Base tests don't pass! Cannot proceed.")
        return
    print("  [OK] Base tests pass")
    print()

    # Run mutations
    results = {"killed": 0, "survived": 0, "error": 0}
    details = []

    for mutation in MUTATIONS:
        # Apply mutation
        if not apply_mutation(mutation):
            results["error"] += 1
            details.append((mutation.name, MutationResult.ERROR, "Could not apply"))
            continue

        # Run tests
        try:
            passed, output = run_tests()
        except subprocess.TimeoutExpired:
            revert_mutation(mutation)
            results["error"] += 1
            details.append((mutation.name, MutationResult.ERROR, "Timeout"))
            continue

        # Revert mutation
        revert_mutation(mutation)

        # Check result
        if passed:
            results["survived"] += 1
            details.append((mutation.name, MutationResult.SURVIVED, "Tests still pass!"))
        else:
            results["killed"] += 1
            details.append((mutation.name, MutationResult.KILLED, "Tests caught the bug"))

    # Report
    total = len(MUTATIONS)
    print("--- Mutation Testing Results ---")
    print(f"  Total mutations: {total}")
    print(f"  Killed (tests caught bug): {results['killed']}")
    print(f"  Survived (tests missed bug): {results['survived']}")
    print(f"  Error (could not apply): {results['error']}")
    print()

    kill_rate = results["killed"] / max(total - results["error"], 1)
    print(f"  Mutation Kill Rate: {kill_rate*100:.1f}% (target: >=70%)")
    print()

    # Detail each mutation
    print("--- Mutation Details ---")
    for name, result, reason in details:
        symbol = "[KILLED]" if result == MutationResult.KILLED else \
                 "[SURVIVED]" if result == MutationResult.SURVIVED else "[ERROR]"
        print(f"  {symbol:12s} {name:35s} {reason}")

    # Survived mutations need better tests
    survived = [(n, r, reason) for n, r, reason in details if r == MutationResult.SURVIVED]
    if survived:
        print()
        print(f"--- {len(survived)} Survived Mutations (tests need improvement) ---")
        for name, _, reason in survived:
            print(f"  {name}: {reason}")

    return results


if __name__ == "__main__":
    results = run_mutation_testing()
    with open("mutation_testing_results.json", "w") as f:
        json.dump({k: v for k, v in results.items()}, f, indent=2)
