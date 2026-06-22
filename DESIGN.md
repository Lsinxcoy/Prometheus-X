# Prometheus X — 宪法驱动的自主进化AI智能体操作系统

> **"让AI从被训练的模型变成能自我进化的生命体"**
>
> 融合 32 个 GitHub 仓库 + 2 个本地项目的全部优势机制，构建终极自进化系统。

---

## 一、设计哲学

### 1.1 三条宪法原则（继承自 V11 的 22 条，提炼为 3 条元原则）

| # | 原则 | 来源 | 含义 |
|---|------|------|------|
| **P1** | 记忆是决策，不是存储 | D-MEM / V11 P3 | 每次写入都是一次门控决策，不是数据落盘 |
| **P2** | 进化必须有均衡保证 | EDRE / V10 | Lyapunov 单调性：进化永不退化 |
| **P3** | 确定性优先，LLM 兜底 | V11 P5/P7 | 能用规则/计数器解决的，绝不调用 LLM |

### 1.2 核心目标

构建一个**单进程、零外部依赖、SQLite 原生**的 AI Agent 操作系统，具备：
- **自进化记忆**：4 层 Weibull 遗忘 + 贝叶斯置信度 + Polyphonic 四路检索
- **自进化能力**：12 层 GA 进化 + UCB1 Bandit 策略选择 + Lotka-Volterra 生态动力学
- **自进化治理**：5 级自治 + 3 级信任 + 宪法约束 + 5 重门控
- **多智能体协作**：CIP 事件总线 + CAS 并发 + 知识传递 + 集体注意力

---

## 二、架构总览

```
Prometheus X
├── L0 Foundation          # 基础层：Schema + Config + EventBus + WAL
├── L1 Memory              # 记忆层：4-Bank + Weibull + Polyphonic + Veracity
├── L2 Evolution           # 进化层：12-Layer GA + UCB1 + LV-Ecosystem + Speculative
├── L3 Organs              # 器官层：5-Organ Pipeline (LLM-Driven)
├── L4 Lifecycle           # 生命周期：Metabolism + Dream + Consolidation
├── L5 Governance          # 治理层：5-Autonomy + 3-Trust + Constitution + 5-Gates
├── L6 Safety              # 安全层：CircuitBreaker + ForbiddenOps + ChainValidator + Sandbox
├── L7 Collaboration       # 协作层：CIP EventBus + CAS + KnowledgeBridge + CollectiveAttention
├── L8 Services            # 服务层：HTTP(FastAPI) + CLI(Typer) + MCP(FastMCP)
└── L9 Observability       # 可观测：Dashboard + Prometheus Metrics + AnomalyDetection
```

**代码约束**：
- Python 3.10+，纯 `dataclass`（不用 Pydantic）
- `setuptools.build_meta` 作为 build-backend
- 所有模型统一 `snake_case`，所有枚举统一 `UPPER_SNAKE_CASE`
- 异步优先：I/O 操作全部 `async/await`
- 测试框架：`pytest` + `pytest-asyncio`

---

## 三、模块详细设计

### 3.1 L0 Foundation — 基础层

#### 3.1.1 Schema（统一数据模型）

融合来源：Prometheus V11 (42 NodeType + 40 EdgeType) + MnemosyneV3 (MemoryEntryV3 453行) + CIP_Hermes_v2 (Genome/LayerResult)

```python
# schema.py — 统一 Schema

class NodeType(Enum):
    """16 核心节点类型（V11 精简 + MnemosyneV3 扩展）"""
    # 记忆节点
    MEMORY = "memory"               # 通用记忆条目
    FACT = "fact"                   # S-P-O 原子事实
    GIST = "gist"                   # 情景摘要
    CONSOLIDATED_FACT = "consolidated_fact"  # 合并高置信度事实
    BELIEF = "belief"               # SHMR 合成信念
    SKILL = "skill"                 # Procedural 技能
    # 进化节点
    GENOME = "genome"               # 进化基因组
    VARIANT = "variant"             # 变异体
    CANDIDATE = "candidate"         # 候选方案
    EXPERIMENT = "experiment"       # 实验记录
    MECHANISM = "mechanism"         # 机制知识
    # 协作节点
    AGENT = "agent"                 # 智能体
    HALLWAY = "hallway"             # 实体共现连接
    TUNNEL = "tunnel"               # 跨 Wing 隧道
    # 治理节点
    CONSTITUTION = "constitution"   # 宪法原则
    IMPROVEMENT_CARD = "improvement_card"  # 改进卡片


class EdgeType(Enum):
    """12 核心边类型"""
    CAUSAL = "causal"               # 因果关系
    TEMPORAL = "temporal"           # 时间顺序
    SEMANTIC = "semantic"           # 语义相似
    CONTRADICTION = "contradiction" # 冲突
    SUPPORTS = "supports"           # 支撑
    EVOLVES_FROM = "evolves_from"   # 进化来源
    TRANSFERS_TO = "transfers_to"   # 知识传递
    COOCCURS_WITH = "cooccurs_with" # 共现
    DEPENDS_ON = "depends_on"       # 依赖
    VALIDATES = "validates"         # 验证
    REPLACES = "replaces"           # 替代
    INSPIRES = "inspires"           # 启发
```

#### 3.1.2 EventBus（事件总线）

融合来源：CIP-Zhazhazhu (Redis双模式) + Prometheus V6 (EventBus) + MnemosyneV3 (Polyphonic)

```python
# event_bus.py — 单进程内存 EventBus（零外部依赖）

class EventType(Enum):
    MEMORY_WRITTEN = "memory_written"
    MEMORY_RECALLED = "memory_recalled"
    MEMORY_FORGOTTEN = "memory_forgotten"
    EVOLUTION_STEP = "evolution_step"
    EVOLUTION_GENERATION = "evolution_generation"
    ORGAN_PIPELINE_START = "organ_pipeline_start"
    ORGAN_PIPELINE_END = "organ_pipeline_end"
    SAFETY_BREACH = "safety_breach"
    CIRCUIT_BREAKER_OPEN = "circuit_breaker_open"
    GOAL_ACHIEVED = "goal_achieved"
    MILESTONE_REACHED = "milestone_reached"
    CONSTITUTION_VIOLATION = "constitution_violation"
    KNOWLEDGE_TRANSFER = "knowledge_transfer"
    ANOMALY_DETECTED = "anomaly_detected"


@dataclass
class Event:
    event_type: EventType
    source: str
    payload: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)
    event_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])


class EventBus:
    """内存事件总线，支持同步/异步订阅者，带背压控制"""

    def __init__(self, max_history: int = 50000, max_subscribers: int = 100):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        self._history: deque[Event] = deque(maxlen=max_history)
        self._max_subscribers = max_subscribers
        self._backpressure_threshold = 1000
        self._drop_count = 0

    def publish(self, event: Event) -> None:
        self._history.append(event)
        for callback in self._subscribers.get(event.event_type, []):
            try:
                callback(event)
            except Exception:
                self._drop_count += 1

    def subscribe(self, event_type: EventType, callback: Callable) -> None:
        subs = self._subscribers.setdefault(event_type, [])
        if len(subs) < self._max_subscribers:
            subs.append(callback)

    def get_history(self, event_type: Optional[EventType] = None, limit: int = 100) -> List[Event]:
        events = list(self._history)
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]
```

#### 3.1.3 Store（SQLite 持久化）

融合来源：MnemosyneV3 (830行完整Schema) + Prometheus V7 (ACID+LRU+FTS5) + V11 (WAL)

```python
# store.py — SQLite WAL 持久化层

class PrometheusStore:
    """SQLite WAL 模式持久化，支持 FTS5 全文检索"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = str(Path.home() / ".prometheus_x" / "prometheus_x.db")
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, timeout=30)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        """13 张核心表（精简自 MnemosyneV3 的 13 表 + Prometheus 的进化表）"""
        # 核心：memories, facts, gists, graph_edges, hallways, tunnels,
        #       beliefs, conflicts, consolidated_facts
        # 进化：genomes, variants, experiments, cycle_stats
        # 治理：constitution_log, improvement_cards
        # 系统：feedback_log, forget_log, knowledge_transfer_log
        ...
```

---

### 3.2 L1 Memory — 记忆层

融合来源：MnemosyneV3 (4-Bank + Weibull + Veracity + Polyphonic) + Prometheus V11 (DopamineWriteGate + FiveGates) + hermes-skills (Strategic Memory v2.4)

#### 3.2.1 四层记忆银行

```python
# memory/bank.py — 4层记忆银行

class MemoryTier(Enum):
    WORKING = "working"        # 热存储：对话事件、临时上下文 (λ=7, k=1.5)
    EPISODIC = "episodic"      # 温存储：Gist+Fact、Cases (λ=30, k=1.2)
    SEMANTIC = "semantic"      # 冷存储：Consolidated Facts (λ=180, k=0.8)
    PROCEDURAL = "procedural"  # 恒存储：Skills、Patterns (λ=365, k=0.5)
```

#### 3.2.2 Weibull 遗忘引擎

融合来源：MnemosyneV3 (`compute_weibull_retention`) + Prometheus V8 (5层独立参数) + V11 (ZeroLLM)

```python
# memory/weibull.py

WEIBULL_PARAMS = {
    MemoryTier.WORKING:    {"lambda": 7.0,   "k": 1.5},   # 快速遗忘
    MemoryTier.EPISODIC:   {"lambda": 30.0,  "k": 1.2},   # 中等
    MemoryTier.SEMANTIC:   {"lambda": 180.0, "k": 0.8},   # k<1 遗忘减速
    MemoryTier.PROCEDURAL: {"lambda": 365.0, "k": 0.5},   # 几乎不遗忘
}


def compute_weibull_retention(
    tier: MemoryTier,
    age_days: float,
    importance: float = 1.0,
    consecutive_hits: int = 0,
) -> float:
    """P = exp(-(t/λ)^k) * importance_boost * hit_boost"""
    params = WEIBULL_PARAMS[tier]
    lam, k = params["lambda"], params["k"]
    if lam <= 0:
        return 1.0
    retention = math.exp(-((age_days / lam) ** k))
    retention *= (0.5 + 0.5 * importance)
    hit_boost = 1.0 + min(consecutive_hits * 0.1, 0.5)
    retention *= hit_boost
    return min(1.0, max(0.0, retention))
```

#### 3.2.3 DopamineWriteGate（乘法写入门控）

来源：Prometheus V11 (`write_gate.py`) + LongMINT 论文

```python
# memory/write_gate.py

class DopamineWriteGate:
    """乘法门控：零效用 → 零写入

    score = min(1.0, indicator_utility * (utility * (surprise + beta)))
    来自 LongMINT: "7个主流AI记忆系统平均准确率27.9%，76.8%的insert bias"
    """

    def __init__(self, beta: float = 0.1, utility_threshold: float = 0.3):
        self.beta = beta
        self.utility_threshold = utility_threshold
        self._write_count = 0
        self._reject_count = 0

    def evaluate(self, content: str, utility: float, surprise: float) -> Tuple[bool, float]:
        indicator = 1.0 if utility >= self.utility_threshold else 0.0
        score = min(1.0, indicator * (utility * (surprise + self.beta)))
        allowed = score > 0.0
        if allowed:
            self._write_count += 1
        else:
            self._reject_count += 1
        return allowed, score
```

#### 3.2.4 Polyphonic 四路检索

融合来源：MnemosyneV3 (`PolyphonicRetriever`) + Prometheus V3 (4-way hybrid) + V11 (CascadingFetch)

```python
# memory/retrieval.py

class PolyphonicRetriever:
    """四路召回 + MMR 融合 + 多层降级"""

    def search(self, query: str, top_k: int = 10, **filters) -> List[MemoryEntry]:
        # Route 1: FTS5 关键词检索
        fts5_results = self._route_fts5(query, top_k * 3, **filters)
        # Route 2: 向量语义检索 (sentence-transformers all-MiniLM-L6-v2)
        vector_results = self._route_vector(query, top_k * 3, **filters)
        # Route 3: 图谱遍历 (Hallway + Tunnel)
        graph_results = self._route_graph(query, top_k * 3, **filters)
        # Route 4: 知识库 (Beliefs + ConsolidatedFacts)
        kb_results = self._route_knowledge_base(query, top_k * 3, **filters)
        # MMR 融合去重
        return self._mmr_fusion(
            [fts5_results, vector_results, graph_results, kb_results],
            query, top_k, lambda_param=0.7,
        )
```

#### 3.2.5 Veracity 贝叶斯合并

来源：MnemosyneV3 (`compute_veracity_bayes` + `VeracityConsolidator`)

```python
# memory/veracity.py

class VeracityLevel(Enum):
    UNVERIFIED = "unverified"   # 0.3
    LOW = "low"                 # 0.4
    MEDIUM = "medium"           # 0.6
    HIGH = "high"               # 0.8
    CONFIRMED = "confirmed"     # 0.95
    CONFLICTED = "conflicted"   # 0.2


def compute_veracity_bayes(
    prior: float,
    evidence_veracity: str,
    source_reliability: float = 0.8,
) -> float:
    """贝叶斯更新：posterior ∝ prior * likelihood"""
    veracity_map = {
        "unverified": 0.3, "low": 0.4, "medium": 0.6,
        "high": 0.8, "confirmed": 0.95, "conflicted": 0.2,
    }
    likelihood = veracity_map.get(evidence_veracity, 0.5)
    posterior = (prior * likelihood * source_reliability) / (
        prior * likelihood * source_reliability +
        (1 - prior) * (1 - likelihood) * (1 - source_reliability) + 1e-8
    )
    return min(1.0, max(0.0, posterior))
```

#### 3.2.6 OME 离线记忆引擎

来源：MnemosyneV3 (`OMEEngineV3` — 7+1 提取策略)

```python
# memory/ome.py

class OMEEngine:
    """离线记忆引擎：自动从对话提取 7 种记忆类型

    策略：
    1. atomic_facts — 原子事实（启发式正则）
    2. fact_extraction — S-P-O 结构化事实
    3. gist_extraction — 情景摘要
    4. hallway_extraction — 实体共现连接
    5. belief_synthesis — SHMR 预备（重复话题标记）
    6. conflict_detection — 冲突检测
    7. agent_experience — Agent Cases + Skills + Foresight
    """
    ...
```

---

### 3.3 L2 Evolution — 进化层

融合来源：CIP_Hermes_v2 (EvolutionEngine + ParallelIsland + GuidedEvolution) + Prometheus V10 (Lotka-Volterra + Speculative + EDRE) + MSTAR V2.0 (PopulationPool Softmax) + V11 (Eval-Driven + GraderRouter)

#### 3.3.1 12 层进化引擎

```python
# evolution/engine.py

class EvolutionLayer(ABC):
    """进化层基类"""
    layer_id: int
    name: str
    description: str

    @abstractmethod
    def apply(self, genome: Genome, population: List[Genome]) -> LayerResult:
        ...

    @abstractmethod
    def get_fitness_contribution(self) -> float:
        ...


class L0MetaParams(EvolutionLayer):
    """自动调整 mutation_rate / crossover_rate"""
    ...

class L1Strategy(EvolutionLayer):
    """策略变异：方向选择（Forward/Lateral/Reverse）"""
    ...

class L2Skill(EvolutionLayer):
    """技能变异：14 种变异类型"""
    ...

class L3Config(EvolutionLayer):
    """配置变异：高斯噪声"""
    ...

class L4Code(EvolutionLayer):
    """代码变异：AST 级 4 操作符 (refactor/optimize/simplify/add_types)"""
    ...

class L5MetaEvolution(EvolutionLayer):
    """元进化：进化策略本身的变异"""
    ...

class L6Prompt(EvolutionLayer):
    """Prompt 变异"""
    ...

class L7Tool(EvolutionLayer):
    """工具变异"""
    ...

class L8Memory(EvolutionLayer):
    """记忆变异：检索参数自进化 (EvolveMem)"""
    ...

class L9Knowledge(EvolutionLayer):
    """知识变异：本体生成 + 图谱扩展"""
    ...

class L10Collaboration(EvolutionLayer):
    """协作变异：45% Agent Ceiling 检测"""
    ...

class L11Architecture(EvolutionLayer):
    """架构变异：模块化 + 依赖管理"""
    ...
```

#### 3.3.2 UCB1 Bandit 策略选择

融合来源：Prometheus V9 (`UCB1Bandit`) + hermes-scripts (`self_improving.py` UCB1)

```python
# evolution/bandit.py

class UCB1Bandit:
    """UCB1 学习型策略选择（替代 random.choice）"""

    def __init__(self, arms: List[str]):
        self._arms = arms
        self._stats = {
            arm: {"pulls": 0, "total_reward": 0.0}
            for arm in arms
        }

    def select(self) -> str:
        total_pulls = sum(s["pulls"] for s in self._stats.values())
        if total_pulls == 0:
            return random.choice(self._arms)
        return max(self._arms, key=lambda arm: (
            self._stats[arm]["total_reward"] / self._stats[arm]["pulls"] +
            math.sqrt(2 * math.log(total_pulls) / self._stats[arm]["pulls"])
        ))

    def update(self, arm: str, reward: float) -> None:
        self._stats[arm]["pulls"] += 1
        self._stats[arm]["total_reward"] += reward
```

#### 3.3.3 Lotka-Volterra 技能生态

来源：Prometheus V10 (`ecosystem.py`) + SkillSmith (arXiv:2606.01314)

```python
# evolution/ecosystem.py

class LotkaVolterraUpdater:
    """技能间互补(+)/冲突(-)动态建模

    du_i/dt = r_i * u_i * (1 - u_i/K) + Σ α_ij * u_i * u_j
    """

    def __init__(self, K: float = 1.0, base_rate: float = 0.1):
        self._K = K
        self._base_rate = base_rate

    def update(
        self, skill_name: str, observed_residual: float,
        interactions: Dict[str, float], population: Dict[str, float],
    ) -> float:
        u = population.get(skill_name, 0.5)
        r = self._base_rate
        competition = r * u * (1 - u / self._K)
        interaction_sum = sum(
            synergy * u * population.get(other, 0.5)
            for other, synergy in interactions.items()
        )
        new_u = u + competition + interaction_sum + observed_residual
        return max(0.01, min(0.99, new_u))
```

#### 3.3.4 推测性进化

来源：Prometheus V10 (`speculative_evolution.py`) + SpecGen (arXiv:2606.17518)

```python
# evolution/speculative.py

class SpeculativeEvolution:
    """推理 trace 中检测触发信号 → fork 候选 → 早终止

    触发模式：
    - design_decision: "therefore", "we choose", "optimal strategy"
    - code_block: "def ", "class ", "```", "import "
    - parameter_choice: "alpha=", "threshold=", "ratio="
    """

    TRIGGER_PATTERNS = {
        "design_decision": ["therefore", "we choose", "optimal strategy"],
        "code_block": ["def ", "class ", "```", "import "],
        "parameter_choice": ["alpha=", "threshold=", "ratio="],
    }

    def scan_and_fork(self, reasoning_prefix: str, layer: str) -> Optional[Genome]:
        ...
```

#### 3.3.5 EDRE 均衡保证

来源：Prometheus V10 (`equilibrium.py`) + EDRE (arXiv:2606.18194)

```python
# evolution/equilibrium.py

class LyapunovMonitor:
    """Lyapunov 单调性：进化永不退化

    潜在函数非递增 = fitness 历史窗口内退化率 ≤ max_regression_rate
    """

    def __init__(self, regression_window: int = 20, max_regression_rate: float = 0.1):
        self._regression_window = regression_window
        self._max_regression_rate = max_regression_rate
        self._potential_history: deque[float] = deque(maxlen=regression_window)

    def check_monotonicity(self) -> Tuple[bool, float]:
        window = list(self._potential_history)
        if len(window) < 2:
            return True, 0.0
        regressions = sum(
            1 for i in range(1, len(window)) if window[i] > window[i - 1]
        )
        regression_rate = regressions / max(1, len(window) - 1)
        return regression_rate <= self._max_regression_rate, regression_rate
```

---

### 3.4 L3 Organs — 器官层

融合来源：CIP_Hermes_v2 (12-Factor BaseOrgan + 5-Organ Pipeline) + Prometheus V7 (LLM-driven organs) + Protogonos (LLMClient + Tool)

#### 3.4.1 5-Organ 管道

```
饕餮(Taotie) → 女娲(Nuwa) → 达尔文(Darwin) → 进化池(Pool) → 守卫(Guard)
  DNA提取        候选生成        变异操作        沙箱验证        晋升决策
```

```python
# organs/base.py — 12-Factor BaseOrgan

class BaseOrgan(ABC):
    """12-Factor LLM-Driven Organ

    Factors:
    1. One codebase, one organ class
    2. Dependencies declared via OrganRegistry
    3. Config stored in OrganEnv (frozen dataclass)
    4. Backing services (LLM, tools) as attached resources
    5. Build → Release → Run lifecycle
    6. Stateless: state in OrganContext, not organ
    7. Port binding: async process() entry point
    8. Concurrency via asyncio
    9. Fast startup, graceful shutdown
    10. Dev/prod parity
    11. Structured event stream logging
    12. Admin tasks as one-off hooks
    """

    name: str
    description: str

    @abstractmethod
    async def process(self, ctx: OrganContext) -> OrganContext: ...

    @abstractmethod
    def system_prompt(self) -> str: ...

    @abstractmethod
    def tools(self) -> List[Tool]: ...
```

---

### 3.5 L4 Lifecycle — 生命周期层

融合来源：MnemosyneV3 (LifecycleManagerV3 + ConsolidatorV3) + Prometheus V11 (ZeroLLM + FiveGates) + hermes-collective-intelligence (Metabolism)

#### 3.5.1 代谢式记忆管理

```python
# lifecycle/metabolism.py

class MemoryMetabolism:
    """代谢式记忆管理：TRIAGE 分类 + 记忆重力 + 相似合并

    TRIAGE:
    - retention ≥ 0.8 → PROMOTE (提升到更高层)
    - retention ≥ 0.5 → KEEP (保持)
    - retention ≥ 0.3 → DECAY (衰减)
    - retention < 0.3 → DELETE (遗忘)

    记忆重力: gravity = dependency×0.2 + importance×0.3 + recency×0.3 + access×0.2
    """

    def triage(self, entry: MemoryEntry) -> str:
        retention = compute_weibull_retention(
            MemoryTier(entry.tier),
            (time.time() - entry.created_at) / 86400,
            entry.importance,
            entry.consecutive_hits,
        )
        if retention >= 0.8:
            return "PROMOTE"
        elif retention >= 0.5:
            return "KEEP"
        elif retention >= 0.3:
            return "DECAY"
        else:
            return "DELETE"
```

#### 3.5.2 FiveGates 五重门控

来源：Prometheus V11 (`five_gates.py`)

```python
# lifecycle/five_gates.py

class FiveGates:
    """五重门控链：Write→Read→Modify→Consolidation→Execute

    任何 DENY → 短路返回
    """

    def evaluate_chain(self, node: MemoryEntry, delta: float, action: str, risk: str) -> GateResult:
        # Gate 1: WriteGate — DopamineWriteGate 乘法门控
        # Gate 2: ReadGate — TrustLevel 过滤 (pending 不返回)
        # Gate 3: ModifyGate — Δ≥0 才允许修改
        # Gate 4: ConsolidationGate — 冗余度×信任×年龄
        # Gate 5: ExecuteGate — 风险→自治级别映射 + 冷却期 + 频率限制
        ...
```

---

### 3.6 L5 Governance — 治理层

融合来源：Prometheus V8 (5-Autonomy + 3-Trust + Curiosity) + V11 (22 Constitution + EvolutionGrill + VerificationIronLaw)

#### 3.6.1 5 级自治

来源：Prometheus V8 (`autonomy.py`)

```python
# governance/autonomy.py

class AutonomyLevel(Enum):
    L0_FULL_AUTO = "l0_full_auto"      # 无需审批
    L1_SEMI_AUTO = "l1_semi_auto"      # 执行后报告
    L2_CONFIRM = "l2_confirm"          # 执行前确认
    L3_APPROVAL = "l3_approval"        # 需要审批
    L4_FORBIDDEN = "l4_forbidden"      # 永不执行
```

#### 3.6.2 3 级信任

来源：Prometheus V8 (`trust.py`)

```python
# governance/trust.py

class TrustLevel(Enum):
    PENDING = "pending"           # 单来源，未验证
    HIGH_SIGNAL = "high_signal"   # 2+ 独立交叉验证来源
    VERIFIED = "verified"         # 实际使用且证明有效
```

#### 3.6.3 VerificationIronLaw 5 步验证

来源：Prometheus V11 (`iron_law.py`)

```python
# governance/iron_law.py

class VerificationIronLaw:
    """Evidence Before Claims — 5 步验证铁律

    Step 1: IDENTIFY — 明确验证目标（拒绝模糊标识）
    Step 2: RUN — 执行验证（拒绝无可运行测试）
    Step 3: READ — 精确读取（拒绝 "looks good"）
    Step 4: VERIFY — 精确匹配（拒绝 red flag 词）
    Step 5: APPLY — 验证通过后才 apply

    RED_FLAG_WORDS: "should", "probably", "seems to", "might"
    """

    STEP_NAMES = ["IDENTIFY", "RUN", "READ", "VERIFY", "APPLY"]
    RED_FLAG_WORDS = {"should", "probably", "seems to", "might", "maybe", "likely"}
```

#### 3.6.4 EvolutionGrill 无情追问

来源：Prometheus V11 (`grill.py`)

```python
# governance/grill.py

MANDATORY_QUESTIONS = [
    "Is this evolution truly necessary?",
    "Is there a simpler solution?",
    "What could this break?",
    "What is the rollback plan?",
    "Is the eval definition clear?",
    "What is the expected fitness delta?",
    "Does this align with EvolutionKnobs?",
]

class EvolutionGrill:
    """多轮评估，每轮提高标准 (0.4→0.6→0.8)"""
    ...
```

---

### 3.7 L6 Safety — 安全层

融合来源：CIP_Hermes_v2 (CircuitBreaker + ForbiddenOps + ChainValidator + DynamicSecurity) + Prometheus V11 (CodeSlopDetector) + hermes-agent (SafeHarbor)

#### 3.7.1 CircuitBreaker

```python
# safety/circuit_breaker.py

class CircuitBreaker:
    """3 状态熔断器：CLOSED→OPEN→HALF_OPEN

    - 连续 5 次失败 → OPEN
    - 30s 冷却 → HALF_OPEN
    - 连续 2 次成功 → CLOSED
    - 支持状态变更回调
    - 滑动窗口失败计数
    """
    ...
```

#### 3.7.2 ForbiddenOps

```python
# safety/forbidden_ops.py

class ForbiddenOps:
    """20 种禁止操作模式，5 大类别

    DATA_LOSS: mkfs, dd, format, > /dev/sda
    SYSTEM_DAMAGE: rm -rf /, chmod -R 777
    SECURITY_BREACH: eval, exec, __import__, curl|sh
    RESOURCE_ABUSE: subprocess, os.system, fork bomb
    INTEGRITY_VIOLATION: DROP TABLE, DELETE FROM, TRUNCATE
    """
    ...
```

#### 3.7.3 ChainValidator

```python
# safety/validator.py

class ChainValidator:
    """7 维链式验证器

    1. INPUT_SAFETY — 输入长度 + 内容安全
    2. OUTPUT_SAFETY — 输出长度 + 数据泄露检测
    3. RESOURCE_LIMITS — 内存 + CPU 时间
    4. PERMISSION_CHECK — 权限校验
    5. INTEGRITY_VERIFY — SHA-256 完整性
    6. RATE_LIMITING — 速率限制
    7. DEPENDENCY_CHECK — 依赖安全
    """
    ...
```

#### 3.7.4 CodeSlopDetector

来源：Prometheus V11 (`slop_detector.py`)

```python
# safety/slop_detector.py

class CodeSlopDetector:
    """5 维代码味道检测

    simplicity: 有效代码行占比
    consistency: 缩进 + 命名一致性
    necessity: 确定性规则违反扣分
    readability: 行长度 + 嵌套深度
    density: 注释/docstring 占比

    总分 < 35/50 = 拒绝
    """
    ...
```

---

### 3.8 L7 Collaboration — 协作层

融合来源：CIP-Zhazhazhu (EventBus + CollectiveAttention) + hermes-kanban-cip (CAS + Claim) + MnemosyneV3 (KnowledgeBridge)

#### 3.8.1 CAS 并发控制

来源：hermes-kanban-cip (`kanban_db.py`)

```python
# collaboration/cas.py

class CASController:
    """Compare-And-Swap 并发控制

    - SQLite WAL + BEGIN IMMEDIATE
    - 任务 Claim：原子 CAS 更新 status + claim_lock
    - Claim TTL：默认 15 分钟，超时自动释放
    - 无需分布式锁
    """
    ...
```

#### 3.8.2 CollectiveAttention

来源：CIP-Zhazhazhu (`collective_attention.py`)

```python
# collaboration/attention.py

class CollectiveAttention:
    """全局注意力管理：热度排序 + 优先级队列

    热度公式: weight × (1 + access_count × 0.1) × time_decay
    超 1000 项自动淘汰低优先级
    """
    ...
```

---

### 3.9 L8 Services — 服务层

融合来源：Prometheus V7 (HTTP/MCP/CLI) + V3 (FastAPI + Typer + FastMCP)

```python
# services/http_server.py

from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="Prometheus X", version="1.0.0")

@app.post("/api/v1/memory/write")
async def write_memory(request: WriteMemoryRequest) -> JSONResponse: ...

@app.post("/api/v1/memory/recall")
async def recall_memory(request: RecallRequest) -> JSONResponse: ...

@app.get("/api/v1/evolution/status")
async def evolution_status() -> JSONResponse: ...

@app.post("/api/v1/evolution/step")
async def evolution_step() -> JSONResponse: ...

@app.get("/api/v1/governance/status")
async def governance_status() -> JSONResponse: ...
```

---

### 3.10 L9 Observability — 可观测层

融合来源：Prometheus V6 (Dashboard 5 视图) + CIP-Zhazhazhu (Prometheus metrics)

```python
# observability/dashboard.py

class PrometheusDashboard:
    """5 视图 Dashboard：Overview / Memory / Evolution / Organs / Safety

    28 个 Widget，中文 UI，纯 CSS 图表，30s 轮询
    """
    ...
```

---

## 四、全部优势机制索引

| # | 机制名称 | 来源项目 | 模块位置 | 创新度 |
|---|---------|---------|---------|--------|
| 1 | 4-Bank Weibull 遗忘 | MnemosyneV3 + V8 | L1/memory/weibull | ★★★★ |
| 2 | DopamineWriteGate 乘法门控 | V11 + LongMINT | L1/memory/write_gate | ★★★★★ |
| 3 | Veracity 贝叶斯合并 | MnemosyneV3 | L1/memory/veracity | ★★★★ |
| 4 | Polyphonic 四路检索 + MMR | MnemosyneV3 + V3 | L1/memory/retrieval | ★★★★ |
| 5 | OME 7+1 离线提取 | MnemosyneV3 | L1/memory/ome | ★★★★ |
| 6 | S-P-O Fact 提取 | MnemosyneV3 | L1/memory/ome | ★★★ |
| 7 | Gist 情景摘要 | MnemosyneV3 | L1/memory/ome | ★★★ |
| 8 | Hallway 实体共现 | MnemosyneV3 + MemPalace | L1/memory | ★★★★ |
| 9 | Tunnel 跨 Wing 隧道 | MnemosyneV3 + MemPalace | L1/memory | ★★★★ |
| 10 | SHMR 信念合成 | MnemosyneV3 | L1/memory | ★★★★ |
| 11 | 冲突检测+解决 | MnemosyneV3 | L1/memory/lifecycle | ★★★ |
| 12 | ConsolidatedFact 合并 | MnemosyneV3 | L1/memory | ★★★ |
| 13 | 12层 GA 进化引擎 | CIP_Hermes_v2 + V1-V11 | L2/evolution | ★★★★ |
| 14 | UCB1 Bandit 策略选择 | V9 + hermes-scripts | L2/evolution/bandit | ★★★★ |
| 15 | Lotka-Volterra 技能生态 | V10 + SkillSmith | L2/evolution/ecosystem | ★★★★★ |
| 16 | 推测性进化 | V10 + SpecGen | L2/evolution/speculative | ★★★★★ |
| 17 | EDRE 均衡保证 | V10 + EDRE | L2/evolution/equilibrium | ★★★★★ |
| 18 | 3方向进化 | CIP_Hermes_v2 | L2/evolution/direction | ★★★ |
| 19 | 并行岛屿进化+迁移 | CIP_Hermes_v2 | L2/evolution/parallel | ★★★★ |
| 20 | 目标驱动进化+里程碑 | CIP_Hermes_v2 | L2/evolution/guided | ★★★ |
| 21 | PopulationPool Softmax | MSTAR V2.0 | L2/evolution/population | ★★★★ |
| 22 | k-means 验证集 | MSTAR V2.0 | L2/evolution/validation | ★★★★ |
| 23 | Eval-Driven 进化 | V11 | L2/evolution/engine | ★★★★ |
| 24 | GraderRouter 3种评分 | V11 | L2/evolution/grader | ★★★★ |
| 25 | 5-Organ LLM 管道 | CIP_Hermes_v2 + Protogonos | L3/organs | ★★★★ |
| 26 | 12-Factor BaseOrgan | CIP_Hermes_v2 | L3/organs/base | ★★★★ |
| 27 | DNA 特征向量提取 | CIP_Hermes_v2/Taotie | L3/organs/taotie | ★★★ |
| 28 | 候选生成+Delta估计 | CIP_Hermes_v2/Nuwa | L3/organs/nuwa | ★★★ |
| 29 | 5种变异算子 | CIP_Hermes_v2/Darwin | L3/organs/darwin | ★★★ |
| 30 | 沙箱验证+安全检查 | CIP_Hermes_v2/Pool | L3/organs/pool | ★★★ |
| 31 | 晋升决策+复合评分 | CIP_Hermes_v2/Guard | L3/organs/guard | ★★★ |
| 32 | 代谢式 TRIAGE | Prometheus + hermes-collective | L4/lifecycle | ★★★★ |
| 33 | FiveGates 五重门控 | V11 + SAGE + MemGate | L4/lifecycle | ★★★★★ |
| 34 | VerificationIronLaw 5步验证 | V11 + superpowers | L5/governance | ★★★★★ |
| 35 | EvolutionGrill 无情追问 | V11 | L5/governance | ★★★★ |
| 36 | 5级自治 | V8 | L5/governance/autonomy | ★★★★ |
| 37 | 3级信任 | V8 | L5/governance/trust | ★★★★ |
| 38 | 22条宪法原则 | V11 | L5/governance | ★★★★★ |
| 39 | CodeSlopDetector 5维评分 | V11 | L6/safety/slop | ★★★★ |
| 40 | 3状态 CircuitBreaker | CIP_Hermes_v2 + V6 | L6/safety | ★★★ |
| 41 | 20 ForbiddenOps | CIP_Hermes_v2 + V6 | L6/safety | ★★★ |
| 42 | 7维 ChainValidator | CIP_Hermes_v2 + V6 | L6/safety | ★★★★ |
| 43 | DynamicSecurity 自适应 | CIP_Hermes_v2 | L6/safety | ★★★ |
| 44 | CAS 并发控制 | hermes-kanban-cip | L7/collaboration | ★★★★ |
| 45 | CollectiveAttention 热度 | CIP-Zhazhazhu | L7/collaboration | ★★★ |
| 46 | KnowledgeBridge 跨Agent | MnemosyneV3 | L7/collaboration | ★★★★ |
| 47 | RTK Token 优化 | hermes-mstar | L2/evolution | ★★★★ |
| 48 | SelfImproving UCB1 | hermes-scripts | L5/governance | ★★★★ |
| 49 | SkillClaw PRM 路由 | hermes-agent | L8/services | ★★★★ |
| 50 | Strategic Memory v2.4 | hermes-skills | L1/memory | ★★★★ |
| 51 | Homunculus 观察学习 | hermes-skills | L4/lifecycle | ★★★ |
| 52 | CORAL 心跳 | V8 | L4/lifecycle | ★★★★ |
| 53 | Confidence Gate | V8 + CCSIL | L5/governance | ★★★★ |
| 54 | AgentCaseManager | MnemosyneV3 | L3/organs | ★★★ |
| 55 | AgentSkillManager 自提取 | MnemosyneV3 | L3/organs | ★★★★ |
| 56 | ForesightManager 预见性 | MnemosyneV3 | L1/memory | ★★★ |
| 57 | UserProfileManager | MnemosyneV3 | L8/services | ★★★ |
| 58 | MechanismKnowledgeManager | MnemosyneV3 | L2/evolution | ★★★★ |
| 59 | ExperimentRecordManager | MnemosyneV3 | L2/evolution | ★★★ |
| 60 | ZeroLLM 生命周期 | V11 | L4/lifecycle | ★★★★★ |
| 61 | Perturbation-Robust Fitness | V4.0 | L2/evolution | ★★★★ |
| 62 | LIFE 归因 | V4.0 | L6/safety | ★★★★ |
| 63 | FGGM 版本控制 | V4.0 | L6/safety | ★★★★ |
| 64 | DDTree 加速 | V4.0 | L2/evolution | ★★★★ |
| 65 | EvolveMem 自进化检索 | V4.0 | L1/memory | ★★★★ |
| 66 | Experience Recall 轨迹 | V4.0 | L1/memory | ★★★★ |
| 67 | MARS 信念状态 | V4.0 | L5/governance | ★★★★ |

---

## 五、目录结构

```
Z:\Prometheus X\
├── DESIGN.md                    # 本文件
├── pyproject.toml               # 项目配置
├── prometheus_x/
│   ├── __init__.py
│   ├── L0_foundation/
│   │   ├── __init__.py
│   │   ├── schema.py            # NodeType + EdgeType + 数据模型
│   │   ├── config.py            # 统一配置
│   │   ├── event_bus.py         # 内存 EventBus
│   │   └── store.py             # SQLite WAL 持久化
│   ├── L1_memory/
│   │   ├── __init__.py
│   │   ├── bank.py              # 4层记忆银行
│   │   ├── weibull.py           # Weibull 遗忘引擎
│   │   ├── write_gate.py        # DopamineWriteGate
│   │   ├── retrieval.py         # Polyphonic 四路检索
│   │   ├── veracity.py          # 贝叶斯置信度
│   │   ├── ome.py               # 离线记忆引擎
│   │   ├── knowledge_graph.py   # 因果知识图谱
│   │   └── forget.py            # 遗忘管理
│   ├── L2_evolution/
│   │   ├── __init__.py
│   │   ├── engine.py            # 12层 GA 进化引擎
│   │   ├── bandit.py            # UCB1 Bandit
│   │   ├── ecosystem.py         # Lotka-Volterra
│   │   ├── speculative.py       # 推测性进化
│   │   ├── equilibrium.py       # EDRE 均衡保证
│   │   ├── direction.py         # 3方向进化
│   │   ├── parallel.py          # 并行岛屿
│   │   ├── guided.py            # 目标驱动
│   │   ├── fitness.py           # 适应度函数
│   │   ├── mutator.py           # 变异算子
│   │   ├── population.py        # 种群管理
│   │   └── grader.py            # GraderRouter
│   ├── L3_organs/
│   │   ├── __init__.py
│   │   ├── base.py              # 12-Factor BaseOrgan
│   │   ├── taotie.py            # 饕餮：DNA 提取
│   │   ├── nuwa.py              # 女娲：候选生成
│   │   ├── darwin.py            # 达尔文：变异操作
│   │   ├── pool.py              # 进化池：沙箱验证
│   │   ├── guard.py             # 守卫：晋升决策
│   │   └── life.py              # Life：管道编排
│   ├── L4_lifecycle/
│   │   ├── __init__.py
│   │   ├── metabolism.py        # 代谢式管理
│   │   ├── five_gates.py        # 五重门控
│   │   ├── dream.py             # 梦境合成
│   │   ├── consolidation.py     # 记忆巩固
│   │   └── coral.py             # CORAL 心跳
│   ├── L5_governance/
│   │   ├── __init__.py
│   │   ├── autonomy.py          # 5级自治
│   │   ├── trust.py             # 3级信任
│   │   ├── constitution.py      # 22条宪法
│   │   ├── iron_law.py          # 5步验证铁律
│   │   ├── grill.py             # 无情追问
│   │   └── confidence_gate.py   # 置信度门控
│   ├── L6_safety/
│   │   ├── __init__.py
│   │   ├── circuit_breaker.py   # 熔断器
│   │   ├── forbidden_ops.py     # 禁止操作
│   │   ├── validator.py         # 7维链式验证
│   │   ├── slop_detector.py     # 代码味道检测
│   │   ├── dynamic_security.py  # 动态安全
│   │   └── sandbox.py           # 安全沙箱
│   ├── L7_collaboration/
│   │   ├── __init__.py
│   │   ├── cas.py               # CAS 并发控制
│   │   ├── attention.py         # 集体注意力
│   │   ├── knowledge_bridge.py  # 跨Agent知识传递
│   │   └── vector_clock.py      # 向量时钟
│   ├── L8_services/
│   │   ├── __init__.py
│   │   ├── http_server.py       # FastAPI HTTP
│   │   ├── cli.py               # Typer CLI
│   │   ├── mcp_server.py        # FastMCP
│   │   └── prm_router.py        # Skill PRM 路由
│   └── L9_observability/
│       ├── __init__.py
│       ├── dashboard.py         # Web Dashboard
│       ├── metrics.py           # Prometheus 指标
│       └── anomaly.py           # 异常检测
├── tests/
│   ├── __init__.py
│   ├── test_L0_foundation.py
│   ├── test_L1_memory.py
│   ├── test_L2_evolution.py
│   ├── test_L3_organs.py
│   ├── test_L4_lifecycle.py
│   ├── test_L5_governance.py
│   ├── test_L6_safety.py
│   ├── test_L7_collaboration.py
│   ├── test_integration.py
│   └── conftest.py
└── docs/
    ├── architecture.md
    ├── constitution.md          # 22条宪法原则
    └── mechanism_index.md       # 67个机制索引
```

---

## 六、与前代版本对比

| 维度 | V11 | Prometheus X | 提升 |
|------|-----|-------------|------|
| 代码一致性 | 部分文件风格不一 | 统一 dataclass + snake_case | ★★★★ |
| 外部依赖 | sentence-transformers | 零外部依赖（SQLite原生） | ★★★★★ |
| 记忆系统 | 单层 retention | 4-Bank Weibull + Veracity + Polyphonic | ★★★★★ |
| 进化系统 | Eval-Driven + 3 Grader | +LV生态+推测性进化+EDRE均衡 | ★★★★★ |
| 治理系统 | 22宪法+5门控 | +5级自治+3级信任+5步铁律 | ★★★★ |
| 协作系统 | 无 | +CAS+集体注意力+知识传递 | ★★★★★ |
| 本地项目融合 | 无 | +MnemosyneV3全部+CIP_Hermes_v2全部 | ★★★★★ |
| 机制总数 | 58 注册 | 67 提取（含本地项目） | +15% |
| 测试覆盖 | 99+50轮 | 目标：100% 核心模块覆盖 | ★★★★ |

---

## 七、实施路线图

### Phase 1: Foundation (Week 1-2)
- [ ] L0: Schema + Config + EventBus + Store
- [ ] L1: Bank + Weibull + WriteGate + Retrieval + Veracity
- [ ] 50% 核心测试

### Phase 2: Evolution (Week 3-4)
- [ ] L2: 12层引擎 + UCB1 + LV + Speculative + EDRE
- [ ] L3: 5-Organ Pipeline + 12-Factor BaseOrgan
- [ ] 70% 核心测试

### Phase 3: Governance (Week 5-6)
- [ ] L4: Metabolism + FiveGates + Dream + Consolidation
- [ ] L5: Autonomy + Trust + Constitution + IronLaw + Grill
- [ ] L6: CircuitBreaker + ForbiddenOps + Validator + SlopDetector

### Phase 4: Services (Week 7-8)
- [ ] L7: CAS + Attention + KnowledgeBridge
- [ ] L8: HTTP + CLI + MCP + PRM Router
- [ ] L9: Dashboard + Metrics + Anomaly
- [ ] 100% 核心测试 + E2E 测试

---

*Prometheus X — 融合 34 个项目的 67 个优势机制，构建终极自进化AI智能体操作系统。*
