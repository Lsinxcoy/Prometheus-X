from __future__ import annotations
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class NodeState(Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    SKIPPED = "skipped"


class RecoveryAction(Enum):
    RETRY = "retry"
    FALLBACK = "fallback"
    ESCALATE = "escalate"
    HALT = "halt"


@dataclass
class DAGNode:
    node_id: str
    name: str
    layer: str  # "planning" | "execution" | "recovery"
    state: NodeState = NodeState.PENDING
    dependencies: list[str] = field(default_factory=list)
    max_retries: int = 1
    retry_count: int = 0
    result: Any = None
    error: str = ""
    started_at: float = 0.0
    completed_at: float = 0.0


@dataclass
class ExecutionPlan:
    plan_id: str
    version: int
    nodes: list[DAGNode] = field(default_factory=list)
    immutable: bool = True  # SGH: plans are immutable within version
    created_at: float = field(default_factory=time.time)


@dataclass
class RecoveryEscalation:
    node_id: str
    action: RecoveryAction
    reason: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class PlanVersion:
    version: int
    plan: ExecutionPlan
    status: str = "active"  # active | superseded | failed


class PlanningLayer:
    """Creates execution plans as static DAGs.
    SGH commitment: planning/execution/recovery separated into three layers.
    """
    
    def __init__(self) -> None:
        self._plans: list[PlanVersion] = []
    
    def create_plan(self, nodes: list[DAGNode], plan_id: str = "") -> ExecutionPlan:
        """Create a new immutable execution plan."""
        version = len(self._plans) + 1
        if not plan_id:
            plan_id = f"plan_v{version}"
        plan = ExecutionPlan(plan_id=plan_id, version=version, nodes=nodes, immutable=True)
        self._plans.append(PlanVersion(version=version, plan=plan))
        return plan
    
    def validate_dag(self, plan: ExecutionPlan) -> dict:
        """Validate that the plan forms a valid DAG (no cycles)."""
        node_ids = {n.node_id for n in plan.nodes}
        errors = []
        # Check all dependencies exist
        for node in plan.nodes:
            for dep in node.dependencies:
                if dep not in node_ids:
                    errors.append(f"Node {node.node_id} depends on unknown node {dep}")
        # Check for cycles using DFS
        visited = set()
        in_stack = set()
        adj: dict[str, list[str]] = {n.node_id: [] for n in plan.nodes}
        for node in plan.nodes:
            for dep in node.dependencies:
                if dep in adj:
                    adj[dep].append(node.node_id)
        def dfs(nid: str) -> bool:
            if nid in in_stack:
                return True  # cycle
            if nid in visited:
                return False
            visited.add(nid)
            in_stack.add(nid)
            for child in adj.get(nid, []):
                if dfs(child):
                    return True
            in_stack.remove(nid)
            return False
        has_cycle = any(dfs(nid) for nid in node_ids if nid not in visited)
        if has_cycle:
            errors.append("Cycle detected in DAG")
        return {"valid": len(errors) == 0, "errors": errors, "node_count": len(plan.nodes)}
    
    def get_execution_order(self, plan: ExecutionPlan) -> list[str]:
        """Topological sort of nodes for execution order."""
        adj: dict[str, list[str]] = {n.node_id: [] for n in plan.nodes}
        in_degree: dict[str, int] = {n.node_id: 0 for n in plan.nodes}
        for node in plan.nodes:
            for dep in node.dependencies:
                if dep in adj:
                    adj[dep].append(node.node_id)
                    in_degree[node.node_id] += 1
        queue = [nid for nid, deg in in_degree.items() if deg == 0]
        order = []
        while queue:
            queue.sort()  # deterministic
            nid = queue.pop(0)
            order.append(nid)
            for child in adj.get(nid, []):
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)
        return order


class ExecutionLayer:
    """Executes plan nodes respecting dependencies.
    SGH commitment: execution plans are immutable within a plan version.
    """
    
    def __init__(self) -> None:
        self._executions: list[dict] = []
    
    def execute_node(self, node: DAGNode, plan: ExecutionPlan, executor: Any = None) -> DAGNode:
        """Execute a single node if all dependencies are satisfied."""
        # Check dependencies
        dep_nodes = {n.node_id: n for n in plan.nodes}
        for dep_id in node.dependencies:
            dep = dep_nodes.get(dep_id)
            if dep and dep.state != NodeState.DONE:
                node.error = f"Dependency {dep_id} not done (state={dep.state.value})"
                return node
        # Execute
        node.state = NodeState.RUNNING
        node.started_at = time.time()
        try:
            if executor:
                node.result = executor(node)
            else:
                node.result = f"executed_{node.node_id}"
            node.state = NodeState.DONE
        except Exception as e:
            node.state = NodeState.FAILED
            node.error = str(e)
        node.completed_at = time.time()
        self._executions.append({"node_id": node.node_id, "state": node.state.value})
        return node
    
    def execute_plan(self, plan: ExecutionPlan, executor: Any = None) -> dict:
        """Execute all nodes in topological order."""
        planner = PlanningLayer()
        order = planner.get_execution_order(plan)
        results = []
        for node_id in order:
            node = next((n for n in plan.nodes if n.node_id == node_id), None)
            if node and node.state == NodeState.PENDING:
                result = self.execute_node(node, plan, executor)
                results.append({"node_id": node_id, "state": result.state.value})
        done = sum(1 for r in results if r["state"] == "done")
        failed = sum(1 for r in results if r["state"] == "failed")
        return {"results": results, "done": done, "failed": failed, "total": len(results)}


class RecoveryLayer:
    """Handles failures with strict escalation protocol.
    SGH commitment: recovery follows strict escalation protocol.
    Escalation: retry → fallback → escalate → halt
    """
    
    def __init__(self) -> None:
        self._escalations: list[RecoveryEscalation] = []
    
    def handle_failure(self, node: DAGNode, plan: ExecutionPlan) -> RecoveryEscalation:
        """Handle a failed node with strict escalation."""
        if node.retry_count < node.max_retries:
            # Step 1: RETRY
            action = RecoveryAction.RETRY
            reason = f"Retry {node.retry_count + 1}/{node.max_retries}"
            node.retry_count += 1
            node.state = NodeState.PENDING
            node.error = ""
        elif node.layer == "execution":
            # Step 2: FALLBACK — try alternative execution
            action = RecoveryAction.FALLBACK
            reason = f"Retries exhausted, attempting fallback for {node.node_id}"
            node.state = NodeState.SKIPPED
        elif node.layer == "planning":
            # Step 3: ESCALATE — planning failures escalate
            action = RecoveryAction.ESCALATE
            reason = f"Planning node {node.node_id} failed irrecoverably"
            node.state = NodeState.FAILED
        else:
            # Step 4: HALT
            action = RecoveryAction.HALT
            reason = f"Critical failure in {node.node_id}, halting pipeline"
            node.state = NodeState.FAILED
        
        escalation = RecoveryEscalation(node_id=node.node_id, action=action, reason=reason)
        self._escalations.append(escalation)
        return escalation
    
    def summary(self) -> dict[str, Any]:
        from collections import Counter
        action_counts = Counter(e.action.value for e in self._escalations)
        return {
            "total_escalations": len(self._escalations),
            "by_action": dict(action_counts),
        }


class DAGScheduler:
    """SGH-style 3-layer DAG scheduler.
    
    Paper: SGH (2604.11378) — Structured Graph Harness.
    Separates planning/execution/recovery into three layers.
    Execution plans are immutable within a plan version.
    Recovery follows strict escalation: retry → fallback → escalate → halt.
    """
    
    def __init__(self) -> None:
        self.planning = PlanningLayer()
        self.execution = ExecutionLayer()
        self.recovery = RecoveryLayer()
        self._current_plan: ExecutionPlan | None = None
    
    def create_plan(self, nodes: list[DAGNode], plan_id: str = "") -> ExecutionPlan:
        """Create a new plan and validate it."""
        plan = self.planning.create_plan(nodes, plan_id)
        validation = self.planning.validate_dag(plan)
        if not validation["valid"]:
            raise ValueError(f"Invalid DAG: {validation['errors']}")
        self._current_plan = plan
        return plan
    
    def execute(self, executor: Any = None) -> dict:
        """Execute the current plan with recovery handling."""
        if not self._current_plan:
            return {"error": "No plan set"}
        result = self.execution.execute_plan(self._current_plan, executor)
        # Handle failures
        for node in self._current_plan.nodes:
            if node.state == NodeState.FAILED:
                self.recovery.handle_failure(node, self._current_plan)
        return result
    
    def summary(self) -> dict[str, Any]:
        plan_info = {}
        if self._current_plan:
            plan_info = {
                "plan_id": self._current_plan.plan_id,
                "version": self._current_plan.version,
                "node_count": len(self._current_plan.nodes),
                "immutable": self._current_plan.immutable,
            }
        return {
            "current_plan": plan_info,
            "recovery": self.recovery.summary(),
        }
