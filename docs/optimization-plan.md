# Agent-Driven SQL 生成优化方案

## 问题 1：执行慢（耗时分析）

### 当前耗时

| Step | Agent | 耗时 | 说明 |
|------|-------|------|------|
| Step 0 | ContextBuilder | 102s | 上下文补全 |
| Step 1 | Gateway | 139s | 意图识别、Ontology 路由 |
| Step 2 | SQL Generator | 110s | SQL 生成 |
| Step 3 | Execution Sandbox | 74s | SQL 执行（skipped） |
| Step 5 | Report | 68s | 生成报告 |
| **总计** | | **~500s** | **≈ 8 分钟** |

### 耗时原因分析

```
用户输入: "昨天订单成交金额"
    │
    ▼
Step 0: ContextBuilder (102s)
    ├─ 启动 Agent 子进程 (5-10s)
    ├─ 加载项目上下文 (10-15s)
    ├─ 读取文件 (5s)
    ├─ 理解任务 + 执行 (60-80s)
    └─ 写入文件 (5s)
    │
    ▼
Step 1: Gateway (139s)
    ├─ 启动 Agent 子进程 (5-10s)
    ├─ 加载项目上下文 (10-15s)  ← 重复加载！
    ├─ 读取文件 (5s)
    ├─ 理解任务 + 执行 (90-110s)
    └─ 写入文件 (5s)
    │
    ▼
...以此类推
```

**核心问题**：
1. **Agent 启动开销** — 每个 Agent 都是独立子进程，启动需要时间
2. **上下文重复加载** — 每个 Agent 都重新加载项目上下文
3. **串行执行** — 必须等待前一个完成后才能执行下一个
4. **文件 I/O** — 频繁的读写文件

### 优化方案

#### 方案 A：合并短步骤（推荐）

将 Step 0 和 Step 1 合并为一个 Agent：

```
之前（5 个 Agent，~500s）:
Step 0 → Step 1 → Step 2 → Step 3 → Step 5

优化后（3 个 Agent，~300s）:
Step 0+1: ContextBuilder + Gateway → Step 2: SQL Generator → Step 3+5: Execution + Report
```

**预期效果**：减少 40% 耗时

#### 方案 B：并行执行

```
之前（串行，500s）:
Step 0 → Step 1 → Step 2 → Step 3 → Step 5

优化后（部分并行，350s）:
Step 0+1: ContextBuilder + Gateway
    │
    ▼
Step 2: SQL Generator
    │
    ▼
Step 3+5: Execution + Report（并行执行）
```

**预期效果**：减少 30% 耗时

#### 方案 C：预加载上下文

```
之前（每个 Agent 都加载上下文）:
Agent 1: 加载上下文 → 执行 → 卸载
Agent 2: 加载上下文 → 执行 → 卸载
Agent 3: 加载上下文 → 执行 → 卸载

优化后（上下文复用）:
加载上下文 → Agent 1 执行 → Agent 2 执行 → Agent 3 执行 → 卸载
```

**预期效果**：减少 20% 耗时

#### 方案 D：减少 Agent 数量 + 并行（最佳）

```
用户输入: "昨天订单成交金额"
    │
    ▼
Step 1: ContextBuilder + Gateway（合并）
    ├─ 上下文补全
    ├─ 意图识别
    └─ Ontology 路由
    │
    ▼
Step 2: SQL Generator
    ├─ 生成 SQL
    └─ 生成 SQLPlan
    │
    ▼
Step 3: Execution + Report（并行或合并）
    ├─ 执行 SQL（或标记 skipped）
    └─ 生成报告
```

**预期耗时**：~250s（减少 50%）

---

## 问题 2：Run 目录命名不规范

### 当前问题

| 目录名 | 是否符合规范 | 问题 |
|--------|-------------|------|
| `step0_20260702_190738` | ❌ 不符合 | 没有使用问题摘要，使用了 "step0" |
| `step0_20260702_190822` | ❌ 不符合 | 同上 |
| `昨天订单成交金额-20260702-174408` | ✅ 符合 | 问题 + 时间 |

### 规范命名

```python
# run_id_generator.py

def generate_run_id(question: str) -> str:
    """
    生成 run_id。
    
    格式: {问题摘要}-{timestamp}
    示例: 昨天订单成交金额-20260702-190822
    
    规则:
    1. 取问题前 20 个字符作为摘要
    2. 特殊字符替换为 "-"
    3. 添加时间戳 YYYYMMDD-HHMMSS
    4. 如果冲突，添加 counter
    """
    import re
    from datetime import datetime
    
    # 1. 提取问题摘要
    slug = question[:20]
    slug = re.sub(r'[^\w一-鿿]', '-', slug)
    
    # 2. 添加时间戳
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    
    # 3. 组合
    base_id = f"{slug}-{timestamp}"[:80]
    
    # 4. 检查冲突
    counter = 0
    run_id = base_id
    while (RUNS_DIR / run_id).exists():
        counter += 1
        run_id = f"{base_id}-{counter}"[:80]
    
    return run_id
```

### 修复方案

1. **更新 auto_dispatch.py**：使用 `run_id_generator.generate_run_id(question)`
2. **更新 Agent Prompt**：确保 Agent 也使用正确的命名
3. **统一入口**：所有创建 run 目录的地方都调用同一个函数

---

## 综合优化方案（推荐）

### 1. 合并 Agent（减少数量）

| 之前 | 优化后 | 说明 |
|------|--------|------|
| Step 0: ContextBuilder | Step 1: 预处理 | 合并上下文补全和意图识别 |
| Step 1: Gateway | | |
| Step 2: SQL Generator | Step 2: SQL 生成 | 保持不变 |
| Step 3: Execution Sandbox | Step 3: 执行与报告 | 合并执行和报告 |
| Step 5: Report | | |

### 2. 并行执行（部分并行）

```
用户输入: "昨天订单成交金额"
    │
    ▼
┌─────────────────────────────────────┐
│ Step 1: 预处理 Agent                 │
│ ├─ 上下文补全                         │
│ ├─ 意图识别                           │
│ └─ Ontology 路由                      │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ Step 2: SQL Generator                │
│ └─ 生成 SQL                           │
└─────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────┐
│ Step 3: 执行与报告 Agent              │
│ ├─ 执行 SQL（或标记 skipped）         │
│ └─ 生成 answer.md                     │
└─────────────────────────────────────┘
```

**预期耗时**：~250s（减少 50%）

### 3. 命名规范

```python
# run_id = "昨天订单成交金额-20260702-190822"
# 格式: {问题摘要}-{YYYYMMDD}-{HHMMSS}
```

### 4. 日志结构

```
runs/
└── 昨天订单成交金额-20260702-190822/    # ✅ 规范命名
    ├── prompt.md                           # 用户原始问题
    ├── state.yaml                          # 全局状态
    ├── run-log.md                          # 执行日志
    ├── step-1/
    │   └── output.json                     # 预处理输出
    ├── step-2/
    │   └── sql_plan.json                   # SQL 计划
    └── step-3/
        ├── result.json                     # 执行结果
        └── answer.md                       # 最终回答
```

---

## 实施计划

1. **更新 run_id_generator.py** — 修复命名规范
2. **合并 Agent Prompt** — 创建新的合并版 Prompt
3. **更新 auto_dispatch.py** — 使用合并后的流程
4. **测试** — 验证耗时和命名

需要我执行这个优化方案吗？
