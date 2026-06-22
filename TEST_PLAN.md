# Prometheus X — 最高质量测试方案

> 原则：测试验证意图，不是验证"代码能跑"
> 目标：每个public函数至少一个证明不变量的测试

---

## 一、当前诊断

| 维度 | 当前 | 问题 |
|------|------|------|
| 测试数 | 396 | 数量达标 |
| pytest.raises | 26 (6.5%) | 达标 |
| 弱断言 | 18.1% | 偏高 |
| **不变量覆盖** | **未知** | **核心缺失** |
| **跨模块集成测试** | **0** | **核心缺失** |
| **mutation testing** | **无** | **无法证明测试有效性** |
| **覆盖率度量** | **无** | **无法知道缺什么** |

## 二、不变量清单（每个模块必须验证的数学/逻辑命题）

### core/schema.py
| # | 不变量 | 测试 |
|---|--------|------|
| I1 | Weibull retention ∈ [0,1] for all inputs | `∀tier,age,imp: 0 ≤ r ≤ 1` |
| I2 | Bayesian posterior ∈ [0,1] | `∀p,l,s: 0 ≤ post ≤ 1` |
| I3 | MMR score ∈ [-1,1] | `∀rel,sim,lam: -1 ≤ s ≤ 1` |
| I4 | DopamineGate: zero utility → zero write | `dopamine_write_score(0, x, 0) == 0` |
| I5 | UUIDv7 format: 36 chars, version=7 | `len(uid)==36 and uid[14]=='7'` |

### memory/store.py
| # | 不变量 | 测试 |
|---|--------|------|
| S1 | put→get returns same content | `put(e); get(e.id).content == e.content` |
| S2 | delete→get returns None | `delete(id); get(id) is None` |
| S3 | FTS5 index matches main table | `put; search_fts; count matches` |
| S4 | Batch update preserves data | `batch_update; verify all updated` |
| S5 | Thread-safe concurrent writes | `4 threads × 50 writes; no errors` |

### retrieval/polyphonic.py
| # | 不变量 | 测试 |
|---|--------|------|
| R1 | Results never exceed limit | `len(retrieve(q, limit=N)) ≤ N` |
| R2 | RRF score ordering preserved | `score[a] ≥ score[b] → rank[a] ≤ rank[b]` |
| R3 | MMR diversity: selected items differ | `cosine(selected[i], selected[j]) < threshold` |
| R4 | Empty query returns empty | `retrieve("") == []` |

### lifecycle/manager.py
| # | 不变量 | 测试 |
|---|--------|------|
| L1 | Forgotten memories not in store | `forget(id); get(id) is None` |
| L2 | Promoted memories move to higher tier | `consecutive_hits ≥ 5 → tier upgraded` |
| L3 | Maintenance returns complete stats | `all keys present in result dict` |

### evolution/engine.py + layers.py + strategies.py
| # | 不变量 | 测试 |
|---|--------|------|
| E1 | Evolution returns same population size | `len(evolve(pop)) == len(pop)` |
| E2 | UCB1 explores all arms eventually | `100 pulls → all arms tried` |
| E3 | Fitness non-negative | `∀genome: genome.fitness ≥ 0` |
| E4 | Layer mutate returns MutationResult | `hasattr(result, 'success')` |

### safety/manager.py
| # | 不变量 | 测试 |
|---|--------|------|
| SV1 | CircuitBreaker: threshold → open | `failures ≥ threshold → state == OPEN` |
| SV2 | FiveGates: DENY short-circuits | `any gate fail → overall deny` |
| SV3 | SecurityReview: critical → fail | `any CRITICAL finding → not passed` |
| SV4 | CodeSlopDetector: output ∈ [0,70] | `0 ≤ total ≤ 70` |

### governance/manager.py
| # | 不变量 | 测试 |
|---|--------|------|
| G1 | Autonomy: forbidden always denied | `L4_FORBIDDEN → denied` |
| G2 | Trust: 2+ sources → HIGH_SIGNAL | `record_source × 2 → HIGH_SIGNAL` |
| G3 | Grill: escalation thresholds increase | `round1 < round2 < round3` |

### cognition/ modules
| # | 不变量 | 测试 |
|---|--------|------|
| C1 | DreamCycle: notes cleared after dream | `dream(); len(notes) == 0` |
| C2 | Speculative: scan returns forks | `scan_for_triggers("we choose") → non-empty` |
| C3 | Preflect: confidence ∈ [0,1] | `predict().confidence ∈ [0,1]` |
| C4 | CANTANTE: best agent has highest credit | `get_best_agent() → max credit` |
| C5 | EvalHarness: pass@k ∈ [0,1] | `run_eval().pass_at_k ∈ [0,1]` |
| C6 | Introspection: failure patterns tracked | `diagnose × 3 → len(patterns) ≥ 1` |

### ecosystem/manager.py
| # | 不变量 | 测试 |
|---|--------|------|
| EC1 | LV utilities ∈ [0.01, 0.99] | `∀skill: 0.01 ≤ utility ≤ 0.99` |
| EC2 | EDRE: Lyapunov monotonicity check works | `decreasing sequence → ok=True` |

### monitor/system.py
| # | 不变量 | 测试 |
|---|--------|------|
| M1 | Z-score: constant baseline → any different value = anomaly | `50×50 + 200 → alert` |
| M2 | CORAL: consolidate after enough notes | `≥ min_notes → skills generated` |

### acceleration/dd_tree.py
| # | 不变量 | 测试 |
|---|--------|------|
| D1 | DDTree: empty tokens → None | `accelerate("x", []) == None` |
| D2 | DDTree: output has token field | `result.token is not None` |

### memory/mars.py
| # | 不变量 | 测试 |
|---|--------|------|
| MA1 | MARS: buffer never exceeds size | `len(buffer) ≤ buffer_size` |
| MA2 | MARS: consolidate creates preferences | `≥ 3 signals → len(prefs) > 0` |

### memory/multi_source.py
| # | 不变量 | 测试 |
|---|--------|------|
| MS1 | Auto-detect returns valid SourceType | `auto_detect → SourceType enum` |
| MS2 | Process returns non-empty for non-empty input | `process(x)[-1] is not None` |

### memory/transforms.py
| # | 不变量 | 测试 |
|---|--------|------|
| T1 | Transforms never crash | `apply_transforms(any_string) → (str, list)` |
| T2 | analyze_slop returns valid structure | `0 ≤ total_violations` |

### safety/security_review.py
| # | 不变量 | 测试 |
|---|--------|------|
| SR1 | Risk score ∈ [0,1] | `0 ≤ risk ≤ 1` |
| SR2 | Clean code passes | `no patterns → passed=True` |

## 三、跨模块集成测试

| # | 测试 | 验证 |
|---|------|------|
| X1 | remember→recall roundtrip | 写入后能检索到 |
| X2 | remember→maintain→forget | 维护后低价值记忆被遗忘 |
| X3 | evolve→dream→reflect | 进化后自动反思 |
| X4 | security_review→remember | 危险代码被安全系统拦截 |
| X5 | multi_source→remember | 多源处理后正确入库 |
| X6 | eval_harness→introspect | 评估后反思结果 |

## 四、实施优先级

| 优先级 | 任务 | 影响 |
|--------|------|------|
| **P0** | 为每个不变量写测试（~50个） | 核心正确性保证 |
| **P0** | 6个跨模块集成测试 | 端到端行为验证 |
| **P1** | 安装hypothesis并启用属性测试 | 边界case自动发现 |
| **P1** | 安装pytest-cov并测量覆盖率 | 量化测试完整性 |
| **P2** | 安装mutmut并运行变异测试 | 证明测试能杀死变异体 |

## 五、预期结果

| 指标 | 当前 | 目标 |
|------|------|------|
| 不变量测试 | 0 | **~50** |
| 集成测试 | 0 | **6** |
| pytest.raises | 26 (6.5%) | **35+ (8%)** |
| 测试总数 | 396 | **450+** |
| 覆盖率 | 未知 | **≥80%** |
| mutation score | 未知 | **≥70%** |
