# 7个外部项目深度分析 + Prometheus X 集成方案

> 分析日期：2026-06-20 | 原则：兼容并蓄，不一味否定

---

## 一、逐项目分析

### 1. pbakaus/impeccable — AI设计语言

**定位**：为AI编码代理提供设计指导的skill系统，23个命令+44条确定性检测规则。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **44条确定性检测规则** | 无需LLM的前端设计反模式检测 | ✅ 可扩展CodeSlopDetector |
| **23个设计命令** | polish/critique/distill/bolder/quieter等 | ✅ 可作为X的进化操作符 |
| **PRODUCT.md + DESIGN.md** | 项目级设计上下文 | ✅ 可作为记忆系统的项目元数据 |
| **Live browser iteration** | 实时视觉反馈循环 | ❌ 不适用于记忆系统 |
| **Anti-references** | 明确"不要做什么" | ✅ 可增强ForbiddenOps |

**独特价值**：44条确定性检测规则的设计思路——**用规则而非LLM做质量检测**——与X的CodeSlopDetector理念一致，但规则更丰富（覆盖颜色、排版、动效等）。

---

### 2. obra/superpowers — Agent技能框架

**定位**：完整的软件开发方法论，包含14个可组合skill。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **Subagent-Driven Development** | 每个任务一个独立子代理，隔离上下文 | ✅ 可增强OrganPipeline |
| **Verification Before Completion** | 声称完成前必须运行验证命令 | ✅ 与VerificationIronLaw完全对齐 |
| **Test-Driven Development** | 红绿重构循环 | ✅ 可作为进化评估的一部分 |
| **Writing Plans** | 结构化实施计划 | ✅ 可增强Grill追问 |
| **Brainstorming** | 可视化头脑风暴 | ❌ 不直接适用 |
| **Systematic Debugging** | 结构化调试流程 | ✅ 可增强DreamCycle反事实推理 |

**独特价值**：
- **"Evidence before claims"** 原则与X的VerificationIronLaw完全一致——这是跨项目的共识
- **Subagent-Driven Development**的"每个任务独立子代理"模式，可直接用于X的OrganPipeline——每个器官作为独立子代理运行
- **Verification Before Completion**的5步门控（IDENTIFY→RUN→READ→VERIFY→APPLY）与X的IronLaw完全相同

---

### 3. Leonxlnx/taste-skill — AI品味框架

**定位**：为AI提供"品味"——停止生成样板UI，提升布局、排版、动效质量。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **Anti-Slop原则** | 明确定义什么是"AI味"并避免 | ✅ 可增强CodeSlopDetector |
| **Stronger Layout** | 更强的布局指导 | ❌ UI专用 |
| **Typography Standards** | 排版标准 | ❌ UI专用 |
| **Portable Agent Skills** | 跨平台可移植的skill | ✅ X的skill系统可借鉴 |

**独特价值**：Anti-Slop的设计哲学——**不是教AI做什么，而是教AI不做什么**——可直接用于X的进化系统。X的ForbiddenOps是"禁止操作"，taste-skill是"禁止输出模式"，两者互补。

---

### 4. hardikpandya/stop-slop — 去AI味

**定位**：去除AI写作中的可预测模式。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **Banned Phrases** | 清除开场白、强调词、商业行话 | ✅ 可扩展CodeSlopDetector |
| **Structural Clichés** | 二元对比、否定列表、戏剧化碎片 | ✅ 可作为进化约束 |
| **5维评分** | Directness/Rhythm/Trust/Authenticity/Density | ✅ 可扩展SlopScore |
| **Before/After变换** | 从AI味到人类味的转换示例 | ✅ 可作为DreamCycle反事实的训练数据 |

**独特价值**：5维评分体系（Directness/Rhythm/Trust/Authenticity/Density）比X的CodeSlopDetector（simplicity/consistency/necessity/readability/density）更全面——增加了**信任度**和**真实性**维度。

---

### 5. mattpocock/skills — 工程师技能

**定位**：真实工程场景的agent技能集，强调可组合性和实用性。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **Grill Session** | 让AI问你详细问题，消除歧义 | ✅ 与EvolutionGrill互补 |
| **TDD Workflow** | 红绿重构循环 | ✅ 可增强进化评估 |
| **Git Worktrees** | 工作树隔离 | ❌ 不直接适用 |
| **Verification Loop** | 验证循环 | ✅ 可增强VerificationIronLaw |

**独特价值**：Grill Session的"让AI主动提问"模式——X的Grill是"追问人类"，mattpocock的是"AI问人类"——两者结合可以实现双向澄清。

---

### 6. joeseesun/qiaomu — 多源内容处理器

**定位**：多源内容处理器，将各种格式转换为NotebookLM格式。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **Multi-source processing** | 支持多种输入格式 | ✅ 可增强OME离线记忆引擎 |
| **Content transformation** | 格式转换管道 | ✅ 可作为记忆格式化的参考 |
| **NotebookLM integration** | 输出到NotebookLM | ❌ 特定产品 |

**独特价值**：多源处理的管道设计——X的OME引擎目前只处理对话，可以扩展到处理文档、代码、网页等多种输入源。

---

### 7. affaan-m/ECC — Agent操作系统

**定位**：最全面的agent harness操作系统，211K+ stars，230+ contributors。

**核心机制**：
| 机制 | 描述 | X系统可借鉴 |
|------|------|-----------|
| **Eval Harness** | 评估驱动开发（EDD），pass@k指标 | ✅ 可增强X的测试框架 |
| **Agent Introspection Debugging** | 自我反思调试 | ✅ 可增强DreamCycle |
| **Agent Sort** | 智能体分类 | ✅ 可用于organ选择 |
| **Security Review** | 安全审查skill | ✅ 可增强SafetyManager |
| **Benchmark Methodology** | 基准测试方法论 | ✅ 可用于实验设计 |
| **Backend Patterns** | 后端模式库 | ✅ 可作为进化知识库 |
| **Strategic Compact** | 战略压缩 | ✅ 可增强上下文压缩 |
| **Verification Loop** | 验证循环 | ✅ 可增强VerificationIronLaw |

**独特价值**：ECC是最成熟的agent操作系统，其**Eval Harness**（评估驱动开发）和**Agent Introspection Debugging**（自我反思调试）是X最应该吸收的机制。

---

## 二、跨项目共性发现

### 所有7个项目都强调的3个原则

1. **Evidence before claims**（验证先于声明）
   - impeccable: 44条确定性检测规则
   - superpowers: Verification Before Completion
   - stop-slop: 5维评分必须≥35/50
   - mattpocock: Verification Loop
   - ECC: Eval Harness pass@k
   - **X系统已有**: VerificationIronLaw ✅

2. **Deterministic > LLM**（确定性优先于LLM）
   - impeccable: 44条规则无需LLM
   - stop-slop: 禁止短语列表是确定性的
   - ECC: Eval Harness用代码做grader
   - **X系统已有**: 44+确定性规则 ✅

3. **Composability**（可组合性）
   - superpowers: 14个可组合skill
   - ECC: 36个可组合skill
   - mattpocock: 小型、易修改、可组合
   - **X系统已有**: 机制可组合但不够显式 ⚠️

---

## 三、X系统应吸收的10个机制

| # | 机制 | 来源 | 集成位置 | 优先级 |
|---|------|------|---------|--------|
| 1 | **5维Slop评分** | stop-slop | CodeSlopDetector扩展 | P0 |
| 2 | **Anti-References** | impeccable | ForbiddenOps扩展 | P0 |
| 3 | **Subagent-Driven Organ** | superpowers | OrganPipeline改造 | P1 |
| 4 | **Eval Harness pass@k** | ECC | 测试框架升级 | P1 |
| 5 | **Agent Introspection** | ECC | DreamCycle增强 | P1 |
| 6 | **Grill双向澄清** | mattpocock | EvolutionGrill增强 | P1 |
| 7 | **多源内容处理** | qiaomu | OME引擎扩展 | P2 |
| 8 | **Before/After变换** | stop-slop | DreamCycle训练数据 | P2 |
| 9 | **Security Review Skill** | ECC | SafetyManager增强 | P2 |
| 10 | **Benchmark Methodology** | ECC | 实验框架标准化 | P2 |

---

## 四、集成方案

### 优先级P0：扩展CodeSlopDetector（5维评分）

**来源**：stop-slop的5维评分 + impeccable的44条规则

**当前X的SlopScore**：simplicity/consistency/necessity/readability/density

**扩展为7维**：
```python
class SlopScore:
    simplicity: int      # 有效代码行占比
    consistency: int     # 缩进+命名一致性
    necessity: int       # 确定性规则违反
    readability: int     # 行长度+嵌套深度
    density: int         # 注释/docstring占比
    directness: int      # 新增：声明式vs公告式（stop-slop）
    authenticity: int    # 新增：是否听起来像人类（stop-slop）
```

### 优先级P0：扩展ForbiddenOps（Anti-References）

**来源**：impeccable的Anti-references概念

**当前X**：20种禁止操作模式（代码级）

**扩展为**：20种代码禁止 + 10种输出模式禁止（stop-slop的banned phrases）

### 优先级P1：Subagent-Driven Organ Pipeline

**来源**：superpowers的Subagent-Driven Development

**当前X**：5个器官串行执行

**改造为**：每个器官作为独立子代理运行，隔离上下文，任务完成后审查

### 优先级P1：Eval Harness集成

**来源**：ECC的eval-harness skill

**改造X的测试框架**：
- 添加Capability Eval（能力评估）
- 添加Regression Eval（回归评估）
- 添加pass@k指标
- Grader分3层：Code-Based → Model-Based → Human

### 优先级P1：Grill双向澄清

**来源**：mattpocock的Grill Session

**改造EvolutionGrill**：
- 当前：7个固定问题追问人类
- 改造：AI主动提问 + 人类回答 + AI追问，形成对话式澄清

---

## 五、不应吸收的机制

| 机制 | 来源 | 不吸收原因 |
|------|------|-----------|
| Live browser iteration | impeccable | UI专用，不适用于记忆系统 |
| Brainstorming可视化 | superpowers | 需要前端，不适用于CLI系统 |
| NotebookLM集成 | qiaomu | 特定产品绑定 |
| Brand Voice/Discovery | ECC | 营销专用，不适用于技术系统 |
| Video Editing | ECC | 媒体专用，不适用于记忆系统 |
| Frontend Patterns | ECC | UI专用 |
