# Task Output: 修复 SQL Builder 表映射逻辑

## 完成范围

修改 `sql_generator.py` 的 `assemble` 方法中 `primary_table` 的解析逻辑，从原先的单级（直接取 mapping_targets.tables[0].physical_table）改为三级优先级映射。

## 修改文件

- `E:\语义层数据搭建\.claude\skills\semantic-sql-generation\scripts\sql_generator.py` (主修改)
- `E:\语义层数据搭建\.agents\skills\semantic-sql-generation\scripts\sql_generator.py` (镜像同步)

## 修改逻辑说明

### 原逻辑（第 42-43 行）
```python
tables = mapping_targets.get("tables", [])
primary_table = tables[0].get("physical_table") if tables else None
```
直接从 `mapping_targets`（ontology 关联）取第一个表的 `physical_table`，可能映射到错误的物理表。

### 新逻辑（三级优先级）

**Priority 1 — metric_table_id**：
- 从 spec 顶层或 `analytics_targets.metric_table_id` 获取逻辑表 ID
- 通过 `ConfigService.load("table", metric_table_id)` 加载逻辑表
- 通过 `_find_primary_instance(table_data)` 查找 role=primary 的物理实例
- 如果找到，返回该物理实例的 `physical_name`

**Priority 2 — metric_primary_table**：
- 从 spec 顶层或 `analytics_targets.metric_primary_table` 获取物理表名
- 通过 `ConfigService.get_table_by_physical_name(metric_primary_table)` 反向查找逻辑表
- 同样查找 primary role 物理实例
- 如果找到，返回该物理实例的 `physical_name`

**Priority 3 — mapping_targets fallback**：
- 与原逻辑完全一致，取 `mapping_targets.tables[0].physical_table`

### 关键设计决策

1. **延迟导入 ConfigService**：使用 `from src.services.config_service import ConfigService` 在方法内部导入，避免 Skill 脚本在无 src/ 环境下崩溃
2. **异常不吞**：每个优先级层的 ConfigService 调用都有 try/except，异常时 log warning 并优雅 fallback 到下一优先级
3. **无 primary role 兜底**：`_find_primary_instance` 在没有 role=primary 的实例时，返回第一个实例作为隐式 primary
4. **resolution_source 追踪**：返回值增加 `resolution_source` 字段（值为 `metric_table_id`/`metric_primary_table`/`mapping_targets_fallback`），写入 context dict 供调试
5. **向后兼容**：当 spec 中无 `metric_table_id` 和 `metric_primary_table` 时，自动 fallback 到原逻辑

## VC 自检结果

- VC-01: metric_table_id 存在时通过 ConfigService.load 查找逻辑表 → 取 primary role 实例 ✅
- VC-02: metric_table_id 为空或查找失败时 fallback 到 metric_primary_table → ConfigService.get_table_by_physical_name 反查 ✅
- VC-03: 以上都失败时使用 mapping_targets.tables[0].physical_table ✅
- VC-04: 接口不变（assemble 方法签名未变，返回 dict 结构仅增加 resolution_source）✅
- VC-05: 异常不吞（每个 ConfigService 调用都有 catch + log + fallback）✅

## Verification Commands and Observed Results

```bash
# Syntax check
cd E:/语义层数据搭建 && python -c "import ast; ast.parse(open('.claude/skills/semantic-sql-generation/scripts/sql_generator.py', encoding='utf-8').read()); print('Syntax OK')"
# Result: Syntax OK

# ConfigService import + lookup test
cd E:/语义层数据搭建 && python -c "from src.services.config_service import ConfigService; cs = ConfigService(); t = cs.load('table', 'table.eco.order_detail'); pi = [i for i in t.get('physical_instances', []) if i.get('role') == 'primary']; print('Primary instance:', pi[0] if pi else 'None'); t2 = cs.get_table_by_physical_name('lx_dwd.dwd_ord_eco_order_detail_df'); print('Reverse lookup:', t2.get('id') if t2 else 'None')"
# Result:
#   Primary instance: {'physical_name': 'lx_dwd.dwd_ord_eco_order_detail_df', 'engine': 'hive', 'database': 'lx_dwd', ...role: 'primary'}
#   Reverse lookup: table.eco.order_detail
```

## 未运行验证项

- 未运行完整 engine + sql_generator 集成测试（需要完整 Registry 数据）
- 原因：项目无 pytest 集成测试覆盖 sql_generator 模块

## 残留风险

- `metric_table_id` 和 `metric_primary_table` 字段尚未在 engine.py 的 spec 构建中传递（当前 `analytics_targets.metrics` 只存 ID 列表）。上游需要在 engine 中补充这些字段的注入，否则三级优先级中 Priority 1 和 Priority 2 当前不会被触发，始终 fallback 到 Priority 3
- ConfigService 每次调用都新建实例，若高频调用可考虑缓存优化（当前非瓶颈）

## How To Use / Fan Manual Verification

1. 在 spec 中手动注入 `metric_table_id: "table.eco.order_detail"` 或 `metric_primary_table: "lx_dwd.dwd_ord_eco_order_detail_df"`，调用 `assemble_sql_generation_context(spec)` 检查返回的 `primary_table` 和 `resolution_source` 是否正确
2. 不注入上述字段时，验证 fallback 行为与原逻辑一致

## Skill 同步确认

- `.claude/skills/` → `.agents/skills/` 同步已执行 ✅
