# Run-Centric 统一日志采集方案设计

> **日期**: 2026-07-02
> **版本**: v1.0
> **状态**: 已批准，待实现

---

## 1. 背景与目标

### 1.1 当前问题

在 Agent-Driven 架构（v3.2）中，日志采集存在以下问题：

| 层级 | 当前机制 | 问题 |
|------|---------|------|
| **Script 层** (`logger.py`) | 按日期分目录 `logs/2026-07-02/phase.log`，JSON Lines 格式 | 不知道属于哪个 run，散落 |
| **Agent 层** | 没有统一约束，Agent 自己想写啥写啥 | 每个 Agent 日志格式不统一 |
| **Orchestrator 层** | 只有 `run-log.md` 概念，但没有具体实现 | 只是文件契约，没有写入逻辑 |

**核心矛盾**：一个 run 的日志散落在各处，事后难以追溯。

### 1.2 设计目标

1. **Run-Centric**：以 Run 为维度聚合日志，而不是以日期
2. **统一采集**：Agent 日志 + Script 日志 统一汇总到 `run-log.md`
3. **可追溯**：通过 run-id 快速定位完整执行链路
4. **可审计**：每个 Step 的输入、输出、耗时、Token 消耗一目了然

---

## 2. Run 目录结构

```
runs/
  {run-id}/                           # 命名标准见 §3
    state.yaml                        # 全局状态（Orchestrator 维护）
    prompt.md                         # 用户原始问题
    run-log.md                        # 统一执行日志（汇总）
    
    step-0/                           # ContextBuilder
      output.json                     # Agent 输出
      agent-log.json                  # Agent 日志摘要（Agent 生成，Orchestrator 解析）
      
    step-1/                           # Gateway
      output.json
      agent-log.json
      
    step-2a/                          # SQL Generator
      output.json
      agent-log.json
      
    step-3/                           # Execution Sandbox
      output.json
      agent-log.json
      result.json                     # SQL 执行结果
      
    step-5/                           # Report
      output.json
      agent-log.json
      answer.md                       # 最终回答
      
    logs/
      scripts/
        registry.log                  # Script 日志（JSON Lines）
        sql_generator.log
        execution_sandbox.log
        ...
        
    blocked/                          # Clarification 中断保存
      state.json
      questions.json
```

---

## 3. Run 命名标准

### 3.1 格式

```
{slug}-{timestamp}
```

### 3.2 示例

```
zuo-tian-ding-dan-cheng-jiao-jin-e-20260702-143052
```

### 3.3 生成规则

1. 取用户问题前 20 个字符（中文按字计）
2. 转为拼音（或保留原样，视 OS 兼容性）
3. 替换空格和特殊字符为 `-`
4. 追加时间戳 `YYYYMMDD-HHMMSS`
5. 总长度不超过 80 字符

### 3.4 生成函数

```python
def generate_run_id(question: str) -> str:
    """生成 run-id，支持冲突检测和自动递增"""
    import re
    from datetime import datetime
    from pathlib import Path
    
    # 1. 生成基础 ID
    slug = question[:20]
    slug = re.sub(r'[^\w一-鿿]', '-', slug)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base_id = f"{slug}-{timestamp}"[:80]
    
    # 2. 检查冲突并自动递增
    counter = 0
    run_id = base_id
    while (Path("runs") / run_id).exists():
        counter += 1
        run_id = f"{base_id}-{counter}"[:80]
    
    return run_id

---

## 4. Agent Prompt 日志摘要约束

### 4.1 核心原则

**Agent 只输出主观信息，客观指标由 Orchestrator 采集。**

| 信息类型 | 来源 | 原因 |
|----------|------|------|
| `thinking_summary` | **Agent** | Agent 知道自己的思考过程 |
| `status` | **Agent** | Agent 知道执行结果 |
| `clarification_required` | **Agent** | Agent 知道是否需要澄清 |
| `errors` | **Agent** | Agent 知道遇到的错误 |
| `duration_ms` | **Orchestrator** | Orchestrator 计时，Agent 会幻觉 |
| `input_tokens` / `output_tokens` | **Orchestrator** | API 返回真实值，Agent 会编造 |
| `timestamp` | **Orchestrator** | Orchestrator 生成，避免时间漂移 |

### 4.2 约束位置

在每个 Agent Prompt 末尾追加 `## 日志摘要` section：

```markdown
## 日志摘要

执行完成后，请在最终回答前输出以下日志摘要（Orchestrator 会解析此 section）。

⚠️ **重要**：你只需要输出你确定的信息，不要编造 duration_ms、token 数等客观指标。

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

### 4.3 字段说明

| 字段 | 类型 | 必填 | 来源 | 说明 |
|------|------|------|------|------|
| `agent` | string | 是 | Agent | Agent 标识，如 `context-builder` |
| `version` | string | 是 | Agent | 日志格式版本，如 `1.0` |
| `status` | string | 是 | Agent | `completed` / `failed` / `clarification_required` |
| `thinking_summary` | string | 是 | Agent | 思考过程摘要（≤200 字） |
| `clarification_required` | boolean | 是 | Agent | 是否需要澄清 |
| `errors` | array | 否 | Agent | 错误列表 |

---

## 5. Orchestrator 解析逻辑

### 5.1 三层兜底机制

```
Layer 1: Agent 输出日志摘要
    ↓ 失败（未输出 / 格式错误 / 幻觉数据）
Layer 2: Orchestrator 自动生成基础日志
    （包含：step、status、timestamp、duration_ms）
    ↓ 失败（文件写入失败 / 磁盘满）
Layer 3: 记录到 stderr + 标记 run 状态为 "log_incomplete"
```

### 5.2 解析 Agent 日志

```python
def parse_agent_log(agent_output: str, *, step: str, start_time: float) -> dict:
    """
    从 Agent 输出中解析 ## 日志摘要 section
    
    Args:
        agent_output: Agent 的完整输出
        step: 当前步骤（如 step-0）
        start_time: Agent 开始执行的时间戳（time.time()）
    
    Returns:
        解析后的日志字典，包含原始 Agent 输出和 Orchestrator 补充的客观指标
    """
    import re
    import json
    import time
    from datetime import datetime, timezone
    
    # 计算客观指标（Orchestrator  side）
    duration_ms = round((time.time() - start_time) * 1000, 2)
    timestamp = datetime.now(timezone.utc).isoformat()
    
    # 尝试解析 Agent 输出的日志摘要
    pattern = r'## 日志摘要.*?```json\s*(.*?)\s*```'
    match = re.search(pattern, agent_output, re.DOTALL)
    
    if match:
        try:
            agent_log = json.loads(match.group(1))
            # 验证必填字段
            required_fields = ['agent', 'version', 'status', 'thinking_summary']
            missing = [f for f in required_fields if f not in agent_log]
            if missing:
                return _fallback_log(step, start_time, f"missing_fields: {missing}")
            
            # 补充客观指标（覆盖 Agent 可能编造的数据）
            agent_log['duration_ms'] = duration_ms
            agent_log['timestamp'] = timestamp
            agent_log['source'] = 'agent'
            return agent_log
            
        except json.JSONDecodeError:
            return _fallback_log(step, start_time, "json_parse_error")
    
    return _fallback_log(step, start_time, "no_log_found")


def _fallback_log(step: str, start_time: float, reason: str) -> dict:
    """Layer 2 兜底：生成基础日志"""
    import time
    from datetime import datetime, timezone
    
    duration_ms = round((time.time() - start_time) * 1000, 2)
    
    return {
        "agent": step,
        "version": "1.0",
        "status": "completed",
        "thinking_summary": f"[日志采集失败: {reason}]",
        "clarification_required": False,
        "errors": [reason],
        "duration_ms": duration_ms,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "orchestrator_fallback"
    }
```

### 5.3 写入日志（带异常处理）

```python
def safe_write_log(run_id: str, step: str, log_data: dict) -> bool:
    """
    安全写入日志，带三层兜底
    
    Returns:
        True: 写入成功
        False: 写入失败，已记录到 stderr
    """
    import sys
    from pathlib import Path
    
    try:
        # Layer 1: 写入 run 目录
        log_path = Path("runs") / run_id / "logs" / "orchestrator.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_data, ensure_ascii=False) + "\n")
        return True
        
    except (IOError, OSError) as e:
        # Layer 2: 写入 stderr
        import sys
        print(f"[LOG-WARNING] Failed to write log for run {run_id}: {e}", 
              file=sys.stderr)
        
        # Layer 3: 标记 state.yaml
        try:
            state_path = Path("runs") / run_id / "state.yaml"
            if state_path.exists():
                with open(state_path, "a", encoding="utf-8") as f:
                    f.write(f"\n# LOG_INCOMPLETE: {e}\n")
        except Exception:
            pass
        
        return False
```

### 5.4 汇总到 run-log.md

```python
def append_run_log(run_id: str, step: str, agent_log: dict, script_logs: list = None):
    """
    将 Agent 日志和 Script 日志汇总到 run-log.md
    """
    from pathlib import Path
    
    log_entry = f"""
### [{step}] {agent_log.get('agent', 'unknown')}
- **状态**: {agent_log.get('status', 'unknown')}
- **耗时**: {agent_log.get('duration_ms', 'N/A')} ms
- **摘要**: {agent_log.get('thinking_summary', 'N/A')}
"""
    # 如果是兜底日志，添加标记
    if agent_log.get('source') == 'orchestrator_fallback':
        log_entry += "- **⚠️ 注意**: 此为 Orchestrator 自动生成的兜底日志\n"
    
    if script_logs:
        log_entry += f"- **Script 日志**:\n"
        for log in script_logs:
            log_entry += f"  - {log}\n"
    
    # 安全写入
    run_log_path = Path("runs") / run_id / "run-log.md"
    safe_write_log_entry(run_log_path, log_entry)


def safe_write_log_entry(log_path: Path, content: str):
    """安全写入日志条目"""
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        import sys
        print(f"[LOG-WARNING] Failed to write run-log: {e}", file=sys.stderr)

---

## 6. Script 层改造（`scripts/logger.py`）

### 6.1 改造后代码

```python
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


class SemanticLogger:
    """Structured logger for a single phase of the SQL generation pipeline."""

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

    def _write(self, entry: dict):
        """Append a structured log entry."""
        entry["timestamp"] = datetime.now(timezone.utc).isoformat()
        entry["phase"] = self.phase
        self.entries.append(entry)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def step(self, step_name: str, *, input_data: Any = None, output_data: Any = None,
             status: str = "success", duration_ms: Optional[float] = None,
             extra: Optional[dict] = None):
        entry = {
            "step": step_name,
            "status": status,
        }
        if input_data is not None:
            entry["input"] = input_data
        if output_data is not None:
            entry["output"] = output_data
        if duration_ms is not None:
            entry["duration_ms"] = duration_ms
        if extra:
            entry.update(extra)
        self._write(entry)

    def info(self, message: str, **kwargs):
        self._write({"level": "info", "message": message, **kwargs})

    def warning(self, message: str, **kwargs):
        self._write({"level": "warning", "message": message, **kwargs})

    def error(self, message: str, **kwargs):
        self._write({"level": "error", "message": message, **kwargs})

    def finalize(self) -> dict:
        total_duration_ms = (time.time() - self.start_time) * 1000
        summary = {
            "phase": self.phase,
            "total_steps": len(self.entries),
            "total_duration_ms": round(total_duration_ms, 2),
            "log_file": str(self.log_file),
        }
        self._write({"step": "_finalize", "status": "complete", "summary": summary})
        return summary


# Global logger cache
_loggers: dict[str, SemanticLogger] = {}


def get_logger(phase: str, run_id: Optional[str] = None) -> SemanticLogger:
    """Get or create a logger for a given phase."""
    cache_key = f"{run_id or 'default'}:{phase}"
    if cache_key not in _loggers:
        _loggers[cache_key] = SemanticLogger(phase, run_id)
    return _loggers[cache_key]


def reset_loggers():
    """Reset all loggers (useful for testing)."""
    global _loggers
    _loggers = {}
```

---

## 7. `run-log.md` 汇总格式

### 7.1 完整示例

```markdown
# Run: zuo-tian-ding-dan-cheng-jiao-jin-e-20260702-143052

## 基本信息
- **用户问题**: 昨天订单成交金额
- **开始时间**: 2026-07-02 14:30:52
- **总耗时**: 15.2s
- **最终状态**: completed

## 时间线

### [step-0] context-builder
- **状态**: completed
- **耗时**: 5,230 ms
- **摘要**: 识别到时间词"昨天"，补全为 2026-07-01...
- **Script 日志**: 无

### [step-1] gateway
- **状态**: completed
- **耗时**: 3,100 ms
- **摘要**: 路由到 Ontology: Order，命中表: fact_order...
- **Script 日志**:
  - scripts/registry.log: 查询 Ontology 节点，返回 3 条记录

### [step-2a] sql-generator
- **状态**: completed
- **耗时**: 4,500 ms
- **摘要**: 生成 SQL: SELECT SUM(order_amount) FROM fact_order WHERE dt='2026-07-01'
- **Script 日志**: 无

### [step-3] execution-sandbox
- **状态**: completed
- **耗时**: 1,200 ms
- **摘要**: SQL 执行成功，返回结果: 1,234,567.89
- **Script 日志**:
  - scripts/execution_sandbox.log: SQL 执行成功，耗时 0.8s

### [step-5] report
- **状态**: completed
- **耗时**: 2,000 ms
- **摘要**: 生成回答：昨天订单成交金额为 1,234,567.89 元
- **Script 日志**: 无

### [兜底示例] step-2a
- **状态**: completed
- **耗时**: 4,500 ms
- **⚠️ 注意**: 此为 Orchestrator 自动生成的兜底日志
- **摘要**: [日志采集失败: json_parse_error]
- **Script 日志**: 无
```

### 7.2 日志来源标记

| 标记 | 说明 |
|------|------|
| `source: agent` | Agent 主动输出的日志摘要 |
| `source: orchestrator_fallback` | Orchestrator 自动生成的兜底日志 |
| `source: script` | Python 脚本写入的日志 |

---

## 8. 日志保留策略

| 策略 | 说明 |
|------|------|
| **保留时间** | 默认保留 30 天 |
| **自动清理** | Orchestrator 启动时检查，删除 30 天前的 run |
| **重要标记** | 支持在 `state.yaml` 中标记 `retain: true`，跳过自动清理 |
| **手动清理** | 提供 CLI: `python scripts/cleanup.py --older-than 30` |

### 8.1 清理脚本

```python
#!/usr/bin/env python3
"""
cleanup.py - 清理过期 run 目录

Usage:
    python cleanup.py --older-than 30
"""
import argparse
import shutil
from datetime import datetime, timedelta
from pathlib import Path


def cleanup_runs(logs_dir: Path, older_than_days: int):
    """清理超过指定天数的 run 目录。"""
    cutoff = datetime.now() - timedelta(days=older_than_days)
    
    for run_dir in logs_dir.iterdir():
        if not run_dir.is_dir():
            continue
            
        # 检查是否标记为保留
        state_file = run_dir / "state.yaml"
        if state_file.exists():
            # 简单检查 state.yaml 中是否有 retain: true
            content = state_file.read_text()
            if "retain: true" in content:
                continue
        
        # 检查修改时间
        mtime = datetime.fromtimestamp(run_dir.stat().st_mtime)
        if mtime < cutoff:
            shutil.rmtree(run_dir)
            print(f"Removed: {run_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="清理过期 run 目录")
    parser.add_argument("--older-than", type=int, default=30, help="删除超过 N 天的 run")
    args = parser.parse_args()
    
    cleanup_runs(Path("runs"), args.older_than)
```

---

## 9. 待办清单

### Phase 1: 基础设施
- [ ] 修改 `scripts/logger.py`，支持 `run_id` 参数 + 三层兜底
- [ ] 创建 `scripts/run_id_generator.py`，实现 run-id 生成（含冲突检测）
- [ ] 创建 `scripts/cleanup.py`，实现日志清理

### Phase 2: Agent Prompt 改造
- [ ] 修改 `agents/_template.md`，追加日志摘要约束（Agent 只输出主观信息）
- [ ] 修改 `agents/context-builder.md`，追加日志摘要约束
- [ ] 修改 `agents/gateway.md`，追加日志摘要约束
- [ ] 修改 `agents/sql-generator.md`，追加日志摘要约束
- [ ] 修改 `agents/execution-sandbox.md`，追加日志摘要约束
- [ ] 修改 `agents/report.md`，追加日志摘要约束

### Phase 3: Orchestrator 改造
- [ ] 修改 `agents/orchestrator.md`，追加日志解析逻辑
- [ ] 实现 `parse_agent_log()` 函数（含正则提取 + 异常捕获）
- [ ] 实现 `_fallback_log()` 函数（Layer 2 兜底）
- [ ] 实现 `safe_write_log()` 函数（Layer 3 兜底）
- [ ] 实现 `generate_run_id()` 函数（含冲突检测）

### Phase 4: 测试验证
- [ ] 测试完整流程，验证日志采集
- [ ] 测试 Agent 不输出日志摘要时的兜底
- [ ] 测试 JSON 格式错误时的兜底
- [ ] 测试 run-id 冲突自动递增
- [ ] 测试文件写入失败时的 Layer 3 兜底
- [ ] 测试日志清理功能
- [ ] 更新文档（README.md、SKILL.md 等）

---

## 10. 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| **Agent 幻觉** | 日志数据不可信 | 客观指标（duration/token）由 Orchestrator 采集，Agent 只输出主观信息 |
| **Agent 不输出日志摘要** | 日志缺失 | 三层兜底：Layer 2 自动生成基础日志 |
| **Agent JSON 格式错误** | 解析失败 | 正则提取 + 异常捕获 + fallback |
| **run-id 冲突** | 覆盖旧日志 | 追加 `-N` 后缀（如 `xxx-20260702-143052-1`） |
| **文件写入失败（磁盘满/权限）** | 日志丢失 | Layer 3 兜底：记录到 stderr + 标记 state.yaml |
| **并发 run** | 竞态条件 | run-id 唯一，目录隔离，无共享文件写入 |
| **日志文件过大** | 磁盘占用 | 限制 `thinking_summary` 长度（≤200 字） |

### 10.1 边界情况处理

#### 情况 1：Agent 不输出日志摘要

```python
# 触发：Agent 未按要求输出 ## 日志摘要
# 处理：
log_data = {
    "status": "completed",
    "thinking_summary": "[日志采集失败: no_log_found]",
    "source": "orchestrator_fallback"
}
# 原因：可能是 Agent 忽略了 Prompt 约束，或输出被截断
```

#### 情况 2：Agent JSON 格式错误

```python
# 触发：Agent 输出的 JSON 格式不对（如缺少引号、多余的逗号）
# 处理：
try:
    # 尝试正则提取
    json_str = re.search(r'```json\s*(.*?)\s*```', agent_output, re.DOTALL)
    # 尝试 json.loads
    data = json.loads(json_str)
except json.JSONDecodeError:
    # 降级为 fallback
    log_data = _fallback_log(step, start_time, "json_parse_error")
```

#### 情况 3：run-id 冲突

```python
def generate_run_id(question: str) -> str:
    base_id = _generate_base_id(question)
    
    # 检查冲突
    counter = 0
    run_id = base_id
    while (Path("runs") / run_id).exists():
        counter += 1
        run_id = f"{base_id}-{counter}"
    
    return run_id
```

#### 情况 4：文件写入失败

```python
# 触发：磁盘满、权限不足、文件被占用
try:
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(content)
except (IOError, OSError) as e:
    # Layer 3: 记录到 stderr
    print(f"[LOG-WARNING] {e}", file=sys.stderr)
    # 标记 state.yaml
    mark_state_incomplete(run_id, f"log_write_failed: {e}")
```

#### 情况 5：并发 run

```python
# 虽然 Orchestrator 串行调度单 run，但需考虑多 run 并发
# 处理：
# 1. 每个 run 独立目录，无共享文件
# 2. state.yaml 使用文件锁（见 AGENTS.md §4.2）
# 3. 日志写入使用 append 模式（原子性由 OS 保证）
```

---

## 附录 A: 变更影响范围

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `scripts/logger.py` | 修改 | 增加 `run_id` 参数 + 三层兜底写入 |
| `scripts/run_id_generator.py` | 新增 | run-id 生成（含冲突检测） |
| `scripts/cleanup.py` | 新增 | 日志清理脚本 |
| `agents/_template.md` | 修改 | 追加日志摘要约束（Agent 只输出主观信息） |
| `agents/context-builder.md` | 修改 | 追加日志摘要约束 |
| `agents/gateway.md` | 修改 | 追加日志摘要约束 |
| `agents/sql-generator.md` | 修改 | 追加日志摘要约束 |
| `agents/execution-sandbox.md` | 修改 | 追加日志摘要约束 |
| `agents/report.md` | 修改 | 追加日志摘要约束 |
| `agents/orchestrator.md` | 修改 | 追加日志解析逻辑 + 三层兜底 |
| `README.md` | 更新 | 更新日志说明 |
| `SKILL.md` | 更新 | 更新初始化说明 |

---

## 附录 B: 相关文档

- [AGENTS.md](../AGENTS.md) — Agent 配置
- [SKILL.md](../skills/semantic-sql-generation/SKILL.md) — Skill 主入口
- [memory-hub/arch/architecture-map.md](../memory-hub/arch/architecture-map.md) — 架构图
