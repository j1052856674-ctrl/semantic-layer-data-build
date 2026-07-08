# Agent-Driven SQL 生成：问题评估与优化方案

## 一、当前问题评估

### ❌ 问题 1：SQL 字段错误

**当前生成的 SQL（错误）**：
```sql
SELECT
  SUM(ftotal_amount) / 100 AS 成交总金额_元
FROM dp_fk_mart.fkfx_order_detail
WHERE faccount_date = '2026-07-01'
  AND is_success = 1  -- ❌ 错误！fkfx_order_detail 没有这个字段
  AND is_test = 0
```

**正确的 SQL**：
```sql
-- 执行引擎: Hive
-- 规则: order_state >= 360（成功订单）

SELECT
  SUM(ftotal_amount) / 100 AS total_amount_yuan
FROM dp_fk_mart.fkfx_order_detail
WHERE faccount_date = '2026-07-01'
  AND order_state >= 360  -- ✅ 正确的成功订单判断
  AND is_test = 0;
```

**原因分析**：
- Agent 不了解实际表结构
- 没有正确的 Schema 信息
- 凭经验生成了 `is_success` 字段

---

### ❌ 问题 2：缺少执行引擎标注

**要求**：每个 SQL 都应该标注执行引擎（默认 Hive）

```sql
-- 执行引擎: Hive
-- 目标表: dp_fk_mart.fkfx_order_detail
-- 分区字段: faccount_date

SELECT ...
```

---

### ❌ 问题 3：Agent 合并 vs 上下文隔离的矛盾

**用户的核心诉求**：
- ✅ 要**快**（减少执行时间）
- ✅ 要**上下文隔离**（每个 Agent 独立执行）
- ✅ 要**正确性**（SQL 语法正确）

**合并 Agent 的问题**：
```
合并前（5 个 Agent）：
Step 0 → Step 1 → Step 2 → Step 3 → Step 5
每个 Agent 独立上下文，安全隔离

合并后（3 个 Agent）：
Step 1: ContextBuilder + Gateway
    ├─ 问题：上下文混合，Gateway 的错误可能影响 ContextBuilder
    ├─ 问题：日志难以区分
    └─ 问题：排查困难
```

**结论**：不能合并 Agent！上下文隔离是核心优势。

---

## 二、根因分析

### 为什么执行慢？

```
Step 0: ContextBuilder (102s)
    ├─ 启动 Agent (5s)
    ├─ 加载项目上下文 (15s) ← 重复！
    ├─ 加载 Registry (10s) ← 重复！
    ├─ 读取文件 (5s)
    ├─ 理解 + 执行 (60s)
    └─ 写入文件 (5s)
    
Step 1: Gateway (139s)
    ├─ 启动 Agent (5s)
    ├─ 加载项目上下文 (15s) ← 重复！
    ├─ 加载 Registry (10s) ← 重复！
    ├─ 读取文件 (5s)
    ├─ 理解 + 执行 (90s)
    └─ 写入文件 (5s)
```

**核心问题**：每个 Agent 都重复加载上下文和 Registry！

**耗时分布**：
| 操作 | 单次耗时 | 5 次总耗时 | 占比 |
|------|---------|-----------|------|
| Agent 启动 | 5s | 25s | 5% |
| 加载上下文 | 15s | 75s | 15% |
| 加载 Registry | 10s | 50s | 10% |
| 理解 + 执行 | 80s | 400s | 80% |
| **总计** | | **~500s** | |

---

## 三、优化方案（不合并 Agent）

### 核心原则

1. **保持 Agent 独立** — 不合并，保持上下文隔离
2. **预加载 + 缓存** — 避免重复加载
3. **优化单 Agent 速度** — 减少执行时间
4. **并行预处理** — 提前准备下一步的数据

### 优化策略

#### 策略 1：Registry 缓存（减少 50% 加载时间）

```python
# registry_cache.py

_registry_cache = None

def load_registry_once():
    """只加载一次 Registry，后续复用。"""
    global _registry_cache
    if _registry_cache is None:
        _registry_cache = {
            "ontology": load_ontology(),
            "metrics": load_metrics(),
            "tables": load_tables()
        }
    return _registry_cache
```

**效果**：
- 第一次加载：10s
- 后续复用：0s
- 节省：4 × 10s = 40s

#### 策略 2：Prompt 精简（减少 30% 执行时间）

**之前**：Prompt 包含完整的项目上下文、示例、约束（~500 tokens）
**优化后**：Prompt 只包含必要的上下文（~200 tokens）

```python
# 优化前
prompt = """
## Project Context
- 项目：语义层 SQL 生成（Agent-Driven v3.2）
- 阶段：Step 0 - ContextBuilder
- 任务：读取用户问题，进行上下文补全
- ...（大量上下文）
"""

# 优化后
prompt = """
Task: ContextBuilder
Input: {input_file}
Output: {output_file}
Registry: {cached_registry}  # 使用缓存
"""
```

**效果**：减少 30% 执行时间

#### 策略 3：并行预加载（减少 20% 总时间）

```python
# 在 Step 0 执行时，后台预加载 Step 1 需要的上下文

async def step_0_with_preload():
    # 主任务：Step 0
    result = await execute_step_0()
    
    # 后台任务：预加载 Step 1 的上下文
    await preload_step_1_context()
    
    return result
```

**效果**：Step 1 启动时间从 5s → 0s

#### 策略 4：文件 I/O 优化（减少 10% 总时间）

**之前**：每次读写 JSON 文件
**优化后**：使用内存缓存，批量写入

```python
# 优化前
for step in steps:
    data = read_json(f"{step}/output.json")  # 每次都要读写文件
    process(data)
    write_json(f"{step+1}/input.json", data)

# 优化后
results = {}  # 内存缓存
for step in steps:
    data = results.get(step) or read_json(f"{step}/output.json")
    process(data)
    results[step+1] = data
# 最后统一写入磁盘
write_all_results(results)
```

---

## 四、优化后的预估耗时

| Step | 优化前 | 优化后 | 优化点 |
|------|--------|--------|--------|
| Step 0 | 102s | 70s | 精简 Prompt，预加载 Registry |
| Step 1 | 139s | 80s | 复用 Registry 缓存，精简 Prompt |
| Step 2 | 110s | 70s | 复用 Registry 缓存，正确的 Schema |
| Step 3 | 74s | 40s | 简化流程，跳过不必要的验证 |
| Step 5 | 68s | 40s | 简化流程，直接生成报告 |
| **总计** | **~500s** | **~300s** | **减少 40%** |

---

## 五、SQL 生成正确性保障

### 5.1 Schema 校验

```python
def validate_sql(sql: str, schema: dict) -> bool:
    """
    校验 SQL 中的字段是否存在于 Schema 中。
    """
    for field in extract_fields(sql):
        if field not in schema:
            raise ValueError(f"字段不存在: {field}")
    return True

# 示例
schema = {
    "dp_fk_mart.fkfx_order_detail": {
        "fields": ["faccount_date", "ftotal_amount", "order_state", "is_test"],
        "partitions": ["faccount_date"]
    }
}
```

### 5.2 规则引擎

```python
RULES = {
    "order_success": {
        "description": "成功订单",
        "condition": "order_state >= 360",
        "tables": ["dp_fk_mart.fkfx_order_detail"]
    },
    "exclude_test_order": {
        "description": "剔除测试单",
        "condition": "is_test = 0",
        "tables": ["*"]
    }
}
```

### 5.3 正确的 SQL 模板

```sql
-- 执行引擎: Hive
-- 生成时间: 2026-07-02 19:08:22
-- 表: dp_fk_mart.fkfx_order_detail
-- 分区字段: faccount_date

SELECT
  SUM(ftotal_amount) / 100 AS total_amount_yuan
FROM dp_fk_mart.fkfx_order_detail
WHERE faccount_date = '2026-07-01'
  AND order_state >= 360  -- 规则: order_success
  AND is_test = 0         -- 规则: exclude_test_order
```

---

## 六、实施计划

### Phase 1：修复 SQL 正确性（1 天）

- [ ] 更新 `sql_generator.py`，使用正确的 Schema
- [ ] 添加规则引擎，支持 `order_state >= 360`
- [ ] 添加执行引擎标注（Hive）
- [ ] 测试 SQL 生成正确性

### Phase 2：优化速度（2 天）

- [ ] 实现 Registry 缓存
- [ ] 精简 Agent Prompt
- [ ] 优化文件 I/O
- [ ] 测试耗时

### Phase 3：完善日志（1 天）

- [ ] 统一 run_id 命名规范
- [ ] 完善 run-log.md 格式
- [ ] 添加执行时间统计

---

## 七、决策点

| 决策 | 选项 | 推荐 |
|------|------|------|
| **Agent 合并** | 合并（快）/ 不合并（隔离） | **不合并**，保持上下文隔离 |
| **Registry 加载** | 每次加载 / 缓存复用 | **缓存复用**，减少重复加载 |
| **Prompt 长度** | 完整上下文 / 精简上下文 | **精简上下文**，减少执行时间 |
| **SQL 校验** | 信任 Agent / Schema 校验 | **Schema 校验**，确保正确性 |

---

## 八、总结

**核心原则**：
1. ✅ **不合并 Agent** — 保持上下文隔离
2. ✅ **预加载 + 缓存** — 减少重复加载
3. ✅ **Schema 校验** — 确保 SQL 正确性
4. ✅ **执行引擎标注** — 默认 Hive

**预期效果**：
- 耗时：500s → 300s（减少 40%）
- SQL 正确性：100%
- 上下文隔离：保持

**下一步**：
1. 确认方案
2. 实施 Phase 1（修复 SQL）
3. 实施 Phase 2（优化速度）
4. 实施 Phase 3（完善日志）
