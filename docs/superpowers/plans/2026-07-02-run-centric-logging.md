# Run-Centric 统一日志采集 - 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 Run-Centric 统一日志采集，Agent 只输出主观信息，Orchestrator 补充客观指标，三层兜底机制保证日志不丢失。

**Architecture:** 在现有 Agent-Driven 架构（v3.2）基础上，增加日志采集层。Agent Prompt 追加日志摘要约束，Orchestrator 解析并汇总到 run-log.md，Script 层通过 run_id 写入统一目录。

**Tech Stack:** Python 3.11+, JSON, Markdown, 正则表达式

## Global Constraints

- **路径**: 所有文件路径相对于 `E:\语义层数据搭建\skills\semantic-sql-generation\`
- **Python**: 3.11+
- **编码**: UTF-8
- **向后兼容**: `scripts/logger.py` 支持 run_id 参数，不传入时保持原有行为
- **文件锁**: `state.yaml` 写入需使用文件锁（见 AGENTS.md §4.2）
- **命名**: 函数名使用 snake_case，类名使用 PascalCase

---

## Task 1: 基础设施 - 修改 `scripts/logger.py`

**Files:**
- Modify: `scripts/logger.py`
- Test: `tests/test_logger.py`

**Interfaces:**
- Consumes: 无
- Produces: `get_logger(phase, run_id=None)` 支持 run_id 参数

- [ ] **Step 1: 阅读现有代码**

读取 `scripts/logger.py`，确认当前结构。

- [ ] **Step 2: 修改 `SemanticLogger.__init__`**

```python
def __init__(self, phase: str, run_id: Optional[str] = None):
    self.phase = phase
    self.start_time = time.time()
    self.entries: list[dict] = []

    if run_id:
        # Run-Centric：写入 runs/{run-id}/logs/scripts/
        self.log_dir = Path("runs") / run_id / "logs" / "scripts"
    else:
        # Fallback：按日期归档（向后兼容）
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.log_dir = Path("logs") / today
        
    self.log_dir.mkdir(parents=True, exist_ok=True)
    self.log_file = self.log_dir / f"{phase}.log"
```

- [ ] **Step 3: 修改 `get_logger` 函数**

```python
def get_logger(phase: str, run_id: Optional[str] = None) -> SemanticLogger:
    """Get or create a logger for a given phase."""
    cache_key = f"{run_id or 'default'}:{phase}"
    if cache_key not in _loggers:
        _loggers[cache_key] = SemanticLogger(phase, run_id)
    return _loggers[cache_key]
```

- [ ] **Step 4: 验证向后兼容**

Run: `python -c "from scripts.logger import get_logger; logger = get_logger('test'); print('OK')"`
Expected: `OK`

- [ ] **Step 5: 验证 run_id 支持**

Run: `python -c "from scripts.logger import get_logger; logger = get_logger('test', 'run-001'); print('OK')"`
Expected: `OK`，且 `runs/run-001/logs/scripts/test.log` 被创建

- [ ] **Step 6: Commit**

```bash
git add skills/semantic-sql-generation/scripts/logger.py
git commit -m "feat(logger): support run_id for Run-Centric logging"
```

---

## Task 2: 基础设施 - 新增 `scripts/run_id_generator.py`

**Files:**
- Create: `scripts/run_id_generator.py`
- Test: `tests/test_run_id_generator.py`

**Interfaces:**
- Consumes: 无
- Produces: `generate_run_id(question: str) -> str`

- [ ] **Step 1: 创建文件**

```python
#!/usr/bin/env python3
"""Run ID generator with conflict detection."""

import re
from datetime import datetime
from pathlib import Path


def generate_run_id(question: str) -> str:
    """
    Generate a unique run-id from a user question.
    
    Format: {slug}-{timestamp}[-{counter}]
    - slug: first 20 chars of question, special chars replaced with '-'
    - timestamp: YYYYMMDD-HHMMSS
    - counter: auto-increment if conflict (rare)
    
    Args:
        question: The user's natural language question
        
    Returns:
        A unique run-id string
    """
    # 1. Generate base ID
    slug = question[:20]
    slug = re.sub(r'[^\w一-鿿]', '-', slug)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base_id = f"{slug}-{timestamp}"[:80]
    
    # 2. Check for conflicts and auto-increment
    counter = 0
    run_id = base_id
    while (Path("runs") / run_id).exists():
        counter += 1
        run_id = f"{base_id}-{counter}"[:80]
    
    return run_id


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(generate_run_id(sys.argv[1]))
    else:
        print(generate_run_id("昨天订单成交金额"))
```

- [ ] **Step 2: 测试基本生成**

Run: `python scripts/run_id_generator.py "测试问题"`
Expected: 类似 `测试问题-20260702-143052`

- [ ] **Step 3: 测试冲突检测**

```python
from pathlib import Path
from scripts.run_id_generator import generate_run_id

# Create a conflicting directory
Path("runs/test-20260702-143052").mkdir(parents=True, exist_ok=True)

# Generate again
run_id = generate_run_id("测试")
assert run_id == "测试-20260702-143052-1", f"Expected conflict resolution, got: {run_id}"
```

- [ ] **Step 4: Commit**

```bash
git add skills/semantic-sql-generation/scripts/run_id_generator.py
git commit -m "feat(run-id): add run_id generator with conflict detection"
```

---

## Task 3: 基础设施 - 新增 `scripts/cleanup.py`

**Files:**
- Create: `scripts/cleanup.py`
- Test: `tests/test_cleanup.py`

**Interfaces:**
- Consumes: 无
- Produces: `cleanup_runs(logs_dir: Path, older_than_days: int)`

- [ ] **Step 1: 创建文件**

```python
#!/usr/bin/env python3
"""Cleanup old run directories."""

import argparse
import shutil
from datetime import datetime, timedelta
from pathlib import Path


def cleanup_runs(logs_dir: Path, older_than_days: int):
    """Remove run directories older than N days, respecting retain flag."""
    cutoff = datetime.now() - timedelta(days=older_than_days)
    removed = 0
    
    for run_dir in logs_dir.iterdir():
        if not run_dir.is_dir():
            continue
            
        # Check retain flag
        state_file = run_dir / "state.yaml"
        if state_file.exists():
            content = state_file.read_text()
            if "retain: true" in content:
                continue
        
        # Check modification time
        mtime = datetime.fromtimestamp(run_dir.stat().st_mtime)
        if mtime < cutoff:
            shutil.rmtree(run_dir)
            removed += 1
            print(f"Removed: {run_dir}")
    
    print(f"Cleanup complete: {removed} runs removed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean up old run directories")
    parser.add_argument("--older-than", type=int, default=30, help="Remove runs older than N days")
    args = parser.parse_args()
    
    cleanup_runs(Path("runs"), args.older_than)
```

- [ ] **Step 2: 测试清理功能**

```bash
# Create an old run directory
mkdir -p runs/old-run-20260101-000000
python scripts/cleanup.py --older-than 1
# Expected: Removes the old directory
```

- [ ] **Step 3: 测试 retain 标记**

```bash
mkdir -p runs/important-run
echo "retain: true" > runs/important-run/state.yaml
python scripts/cleanup.py --older-than 0
# Expected: Does NOT remove important-run
```

- [ ] **Step 4: Commit**

```bash
git add skills/semantic-sql-generation/scripts/cleanup.py
git commit -m "feat(cleanup): add run directory cleanup script with retain flag"
```

---

## Task 4: Agent Prompt 改造 - 修改 `agents/_template.md`

**Files:**
- Modify: `agents/_template.md`
- Test: 手动验证

**Interfaces:**
- Consumes: 无
- Produces: Agent Prompt 包含日志摘要约束

- [ ] **Step 1: 读取现有模板**

读取 `agents/_template.md`，找到合适位置插入日志摘要约束。

- [ ] **Step 2: 追加日志摘要约束**

在 `## Constraints` 之前插入：

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要（Orchestrator 会解析此 section）。

⚠️ **重要**：你只需要输出你确定的信息，不要编造 duration_ms、token 数等客观指标。

```json
{
  "agent": "你的 Agent 名称",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "描述你的思考过程（≤200 字）...",
  "clarification_required": false,
  "errors": []
}
```
```

- [ ] **Step 3: Commit**

```bash
git add skills/semantic-sql-generation/agents/_template.md
git commit -m "feat(template): add log summary constraint to agent template"
```

---

## Task 5: Agent Prompt 改造 - 修改 `agents/context-builder.md`

**Files:**
- Modify: `agents/context-builder.md`

- [ ] **Step 1: 读取现有文件**

- [ ] **Step 2: 在末尾追加日志摘要**

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "context-builder",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "识别到时间词'昨天'，补全为 2026-07-01...",
  "clarification_required": false,
  "errors": []
}
```
```

- [ ] **Step 3: Commit**

```bash
git add skills/semantic-sql-generation/agents/context-builder.md
git commit -m "feat(context-builder): add log summary constraint"
```

---

## Task 6: Agent Prompt 改造 - 修改 `agents/gateway.md`

**Files:**
- Modify: `agents/gateway.md`

- [ ] **Step 1: 在末尾追加日志摘要**

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "gateway",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "路由到 Ontology: Order，命中表: fact_order...",
  "clarification_required": false,
  "errors": []
}
```
```

- [ ] **Step 2: Commit**

```bash
git add skills/semantic-sql-generation/agents/gateway.md
git commit -m "feat(gateway): add log summary constraint"
```

---

## Task 7: Agent Prompt 改造 - 修改 `agents/sql-generator.md`

**Files:**
- Modify: `agents/sql-generator.md`

- [ ] **Step 1: 在末尾追加日志摘要**

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "sql-generator",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "生成 SQL: SELECT SUM(order_amount) FROM fact_order WHERE dt='2026-07-01'",
  "clarification_required": false,
  "errors": []
}
```
```

- [ ] **Step 2: Commit**

```bash
git add skills/semantic-sql-generation/agents/sql-generator.md
git commit -m "feat(sql-generator): add log summary constraint"
```

---

## Task 8: Agent Prompt 改造 - 修改 `agents/execution-sandbox.md`

**Files:**
- Modify: `agents/execution-sandbox.md`

- [ ] **Step 1: 在末尾追加日志摘要**

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "execution-sandbox",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "SQL 执行成功，返回结果: 1,234,567.89",
  "clarification_required": false,
  "errors": []
}
```
```

- [ ] **Step 2: Commit**

```bash
git add skills/semantic-sql-generation/agents/execution-sandbox.md
git commit -m "feat(execution-sandbox): add log summary constraint"
```

---

## Task 9: Agent Prompt 改造 - 修改 `agents/report.md`

**Files:**
- Modify: `agents/report.md`

- [ ] **Step 1: 在末尾追加日志摘要**

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要：

```json
{
  "agent": "report",
  "version": "1.0",
  "status": "completed",
  "thinking_summary": "生成回答：昨天订单成交金额为 1,234,567.89 元",
  "clarification_required": false,
  "errors": []
}
```
```

- [ ] **Step 2: Commit**

```bash
git add skills/semantic-sql-generation/agents/report.md
git commit -m "feat(report): add log summary constraint"
```

---

## Task 10: Orchestrator 改造 - 修改 `agents/orchestrator.md`

**Files:**
- Modify: `agents/orchestrator.md`
- Test: `tests/test_orchestrator_log.py`

**Interfaces:**
- Consumes: Agent 输出（含日志摘要）、`scripts/run_id_generator.py`
- Produces: `parse_agent_log()`、`_fallback_log()`、`safe_write_log()`

- [ ] **Step 1: 追加日志解析函数**

在 `agents/orchestrator.md` 的 `## 统一日志` 之前插入：

```markdown
## 日志采集

### 三层兜底机制

1. **Layer 1**: Agent 输出日志摘要 → Orchestrator 解析
2. **Layer 2**: Agent 未输出 / JSON 错误 → Orchestrator 自动生成基础日志
3. **Layer 3**: 文件写入失败 → 记录到 stderr + 标记 state.yaml

### 解析函数

```python
import re
import json
import time
import sys
from datetime import datetime, timezone
from pathlib import Path

def parse_agent_log(agent_output: str, step: str, start_time: float) -> dict:
    """Parse agent log with fallback."""
    duration_ms = round((time.time() - start_time) * 1000, 2)
    timestamp = datetime.now(timezone.utc).isoformat()
    
    pattern = r'## 日志摘要.*?```json\s*(.*?)\s*```'
    match = re.search(pattern, agent_output, re.DOTALL)
    
    if match:
        try:
            agent_log = json.loads(match.group(1))
            required = ['agent', 'version', 'status', 'thinking_summary']
            missing = [f for f in required if f not in agent_log]
            if not missing:
                agent_log['duration_ms'] = duration_ms
                agent_log['timestamp'] = timestamp
                agent_log['source'] = 'agent'
                return agent_log
        except json.JSONDecodeError:
            pass
    
    return _fallback_log(step, start_time)

def _fallback_log(step: str, start_time: float) -> dict:
    """Layer 2 fallback log."""
    return {
        "agent": step,
        "version": "1.0",
        "status": "completed",
        "thinking_summary": "[日志采集失败]",
        "clarification_required": False,
        "errors": ["log_collection_failed"],
        "duration_ms": round((time.time() - start_time) * 1000, 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "orchestrator_fallback"
    }

def safe_write_log(run_id: str, content: str) -> bool:
    """Layer 3 safe log writing."""
    try:
        log_path = Path("runs") / run_id / "run-log.md"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(content)
        return True
    except Exception as e:
        print(f"[LOG-WARNING] Failed to write log: {e}", file=sys.stderr)
        return False
```

### 调度时集成

在每个 Agent dispatch 后：

```python
# 1. 记录开始时间
start_time = time.time()

# 2. Dispatch Agent
result = dispatch_agent(agent_prompt)

# 3. 解析日志
agent_log = parse_agent_log(result.output, step, start_time)

# 4. 安全写入
log_content = format_log_entry(step, agent_log)
safe_write_log(run_id, log_content)
```
```

- [ ] **Step 2: Commit**

```bash
git add skills/semantic-sql-generation/agents/orchestrator.md
git commit -m "feat(orchestrator): add three-layer log collection with fallback"
```

---

## Task 11: 文档更新

**Files:**
- Modify: `README.md`
- Modify: `SKILL.md`

- [ ] **Step 1: 更新 README.md 日志部分**

找到 README.md 中日志相关段落，更新为：

```markdown
## 日志

运行时日志按 Run 维度聚合，存储于 `runs/{run-id}/`：

```
runs/
  {run-id}/
    run-log.md              # 统一执行日志（Orchestrator 汇总）
    logs/
      step-0.jsonl           # Agent 日志
      step-1.jsonl
      scripts/               # Script 日志
        registry.log
        ...
```

- Agent 日志：Agent 输出主观信息（思考过程、状态），Orchestrator 补充客观指标（耗时、时间戳）
- Script 日志：Python 脚本通过 `get_logger(phase, run_id)` 写入
- 三层兜底：Agent 输出 → Orchestrator 自动生成 → stderr 记录
```

- [ ] **Step 2: 更新 SKILL.md 初始化说明**

找到 SKILL.md 中 "（可选）实现 `scripts/logger.py`"，更新为：

```markdown
- （可选）实现 `scripts/logger.py`，配置日志格式和存储
  - 必须支持 `get_logger(phase, run_id)` 接口
  - run_id 传入时，日志写入 `runs/{run-id}/logs/scripts/`
```

- [ ] **Step 3: Commit**

```bash
git add README.md skills/semantic-sql-generation/SKILL.md
git commit -m "docs: update logging docs for Run-Centric architecture"
```

---

## Task 12: 测试验证

**Files:**
- Create: `tests/test_run_centric_logging.py`

- [ ] **Step 1: 测试完整流程**

```python
def test_full_flow():
    from scripts.run_id_generator import generate_run_id
    from scripts.logger import get_logger
    
    # 1. 生成 run-id
    run_id = generate_run_id("测试问题")
    
    # 2. 创建 logger
    logger = get_logger("test", run_id)
    logger.info("测试日志")
    
    # 3. 验证文件
    log_file = Path(f"runs/{run_id}/logs/scripts/test.log")
    assert log_file.exists(), "Log file not created"
    
    # 4. 清理
    import shutil
    shutil.rmtree(f"runs/{run_id}")
```

- [ ] **Step 2: 测试 Agent 不输出日志摘要时的兜底**

```python
def test_fallback_no_log():
    from agents.orchestrator import parse_agent_log
    import time
    
    start = time.time()
    result = parse_agent_log("没有日志摘要的 Agent 输出", "step-0", start)
    
    assert result['source'] == 'orchestrator_fallback'
    assert result['thinking_summary'] == '[日志采集失败]'
```

- [ ] **Step 3: 测试 JSON 格式错误时的兜底**

```python
def test_fallback_json_error():
    from agents.orchestrator import parse_agent_log
    import time
    
    output = "## 日志摘要\n```json\n{invalid json\n```"
    start = time.time()
    result = parse_agent_log(output, "step-0", start)
    
    assert result['source'] == 'orchestrator_fallback'
```

- [ ] **Step 4: 测试 run-id 冲突自动递增**

```python
def test_run_id_conflict():
    from scripts.run_id_generator import generate_run_id
    from pathlib import Path
    
    # 创建冲突目录
    Path("runs/test-20260702-143052").mkdir(parents=True, exist_ok=True)
    
    run_id = generate_run_id("测试")
    assert run_id == "测试-20260702-143052-1"
    
    # 清理
    import shutil
    shutil.rmtree("runs/test-20260702-143052")
```

- [ ] **Step 5: 测试文件写入失败时的 Layer 3 兜底**

```python
def test_safe_write_log_failure():
    from agents.orchestrator import safe_write_log
    
    # 使用不可写的路径
    result = safe_write_log("/nonexistent/path", "test")
    assert result == False  # Should not raise
```

- [ ] **Step 6: 运行所有测试**

```bash
pytest tests/test_run_centric_logging.py -v
```

Expected: 所有测试通过

- [ ] **Step 7: Commit**

```bash
git add tests/test_run_centric_logging.py
git commit -m "test: add Run-Centric logging tests"
```

---

## Self-Review

**1. Spec coverage:**
- ✅ Run-Centric 目录结构 → Task 1-3
- ✅ Agent 只输出主观信息 → Task 4-9
- ✅ Orchestrator 三层兜底 → Task 10
- ✅ 边界情况处理 → Task 12
- ✅ 文档更新 → Task 11

**2. Placeholder scan:**
- 无 TBD/TODO
- 无 "implement later"
- 所有步骤都有具体代码

**3. Type consistency:**
- `get_logger(phase, run_id)` 签名一致
- `parse_agent_log(agent_output, step, start_time)` 签名一致
- `safe_write_log(run_id, content)` 签名一致

---

## Execution Options

**Plan complete and saved to `docs/superpowers/plans/2026-07-02-run-centric-logging-plan.md`.

**Two execution options:**

**1. Subagent-Driven (recommended)** - Dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
