# Agent-Driven SQL Generation — Agent 工具 Dispatch 方案

> **文档编号**: DECISION-2026-0702-AGENT-DISPATCH  
> **版本**: v1.0  
> **日期**: 2026-07-02  
> **状态**: 草案（待确认）  
> **关联**: SKILL.md v3.2, agents/orchestrator.md

---

## 一、核心结论

**Orchestrator 作为入口，内部用 `Agent` 工具 dispatch 子 Agent。** 这是最符合 Claude Code 能力的方案。

```
用户问题
    │
    ▼
┌──────────────────────────────┐
│  方式 A：Orchestrator 入口   │
│  主会话执行 python orchestrator.py "问题" │
│       │                      │
│       ▼                      │
│  Orchestrator Agent          │
│  └─ 用 Agent() tool dispatch  │
│      ├─ ContextBuilder        │
│      ├─ Gateway              │
│      ├─ SQL Generator        │
│      ├─ Execution Sandbox    │
│      └─ Report               │
└──────────────────────────────┘
```

---

## 二、方案架构

### 2.1 入口方式

```python
# 入口：主会话执行
python -m src.orchestrator "昨天订单成交金额"

# 内部：orchestrator.py 作为 Agent prompt 的"壳"
# 真正的调度逻辑在 orchestrator.md 的 prompt 中定义
```

**为什么 Orchestrator 需要作为 Agent 启动？**

因为 `Agent` 工具只能在 Agent 上下文内调用。Orchestrator 自己必须是 Agent（或主会话直接执行 `Agent` 工具），才能 dispatch 其他 Agent。

### 2.2 两种启动方式对比

| 方式 | 入口命令 | 适用场景 | 复杂度 |
|------|---------|---------|--------|
| **A. Orchestrator Agent** | `python -m src.orchestrator "问题"` | 完整流程 | 中 |
| **B. 主会话直接 dispatch** | 主会话依次 `Agent()` 调用 | 调试单步 | 低 |

**推荐方式 A**，因为：
- 方式 B 需要主会话维护状态机，违背了"主会话只做 transport/controller"的原则
- 方式 A 把状态管理交给 Orchestrator Agent，主会话只需等待结果

---

## 三、文件修改方案

### 3.1 修改 `agents/orchestrator.md`

在现有基础上，新增 **Agent Dispatch 规范** 章节：

#### Agent Dispatch

##### 调度方式

使用 Claude Code 的 `Agent` 工具 dispatch 子 Agent：

```python
Agent(
    description="Step N: Agent名称",
    prompt="读取 {agent-prompt}.md 和输入文件，执行后写入输出文件"
)
```

##### 调度流程

1. **读取 Agent Prompt**：
   - 读取 `agents/{agent-name}.md`
   - 读取输入文件（如 `step-0/contextualized_query.json`）

2. **构造 dispatch prompt**：
   - 包含 Agent 的 role、task、input、output 约束

3. **调用 Agent()**：
   - 等待子 Agent 完成
   - 解析输出文件

4. **日志采集**：
   - 解析子 Agent 的日志摘要
   - 写入 run-log.md

##### 具体调度示例

#### Step 0: ContextBuilder

```python
import time

# 1. 记录开始
start_time = time.time()
step = "step-0"

# 2. Dispatch Agent
result = Agent(
    description="Step 0: ContextBuilder",
    prompt="""
    你是 ContextBuilder Agent。
    
    ## 任务
    读取用户问题，进行上下文补全、时间补全、指代消解。
    
    ## 输入
    文件：runs/{run_id}/prompt.md
    
    ## 输出
    文件：runs/{run_id}/step-0/contextualized_query.json
    
    ## 约束
    - 只修改指定的输出文件
    - 输出必须符合 JSON 格式
    - 执行完成后输出日志摘要
    """
)

# 3. 解析日志
agent_log = parse_agent_log(result.output, step, start_time)

# 4. 写入日志
safe_write_log(run_id, format_log_entry(step, agent_log))
```

#### Step 1: Gateway

```python
result = Agent(
    description="Step 1: Gateway",
    prompt="""
    你是 Gateway Agent。
    
    ## 任务
    读取 contextualized_query.json，进行意图识别和 Ontology 路由。
    
    ## 输入
    文件：runs/{run_id}/step-0/contextualized_query.json
    
    ## 输出
    文件：runs/{run_id}/step-1/spec.json
    
    ## 约束
    - 如果意图不明确，返回 clarification_required
    - 输出必须符合 SemanticTaskSpec 格式
    """
)
```

#### Step 2: SQL Generator

```python
result = Agent(
    description="Step 2: SQL Generator",
    prompt="""
    你是 SQL Generator Agent。
    
    ## 任务
    读取 spec.json，生成 SQL 查询计划。
    
    ## 输入
    文件：runs/{run_id}/step-1/spec.json
    
    ## 输出
    文件：runs/{run_id}/step-2a/sql_plan.json
    
    ## 约束
    - SQL 必须符合项目 SQL 规范
    - 包含字段血缘信息
    """
)
```

#### Step 3: Execution Sandbox

```python
result = Agent(
    description="Step 3: Execution Sandbox",
    prompt="""
    你是 Execution Sandbox Agent。
    
    ## 任务
    读取 sql_plan.json，执行 SQL 并返回结果。
    
    ## 输入
    文件：runs/{run_id}/step-2a/sql_plan.json
    
    ## 输出
    文件：runs/{run_id}/step-3/result.json
    
    ## 约束
    - 执行前检查 SQL 安全性
    - 如果执行失败，尝试自愈重试
    """
)
```

#### Step 5: Report

```python
result = Agent(
    description="Step 5: Report",
    prompt="""
    你是 Report Agent。
    
    ## 任务
    读取 result.json，生成最终回答。
    
    ## 输入
    文件：runs/{run_id}/step-3/result.json
    
    ## 输出
    文件：runs/{run_id}/step-5/answer.md
    
    ## 约束
    - 包含 SQL 和执行结果的摘要
    - 安全输出，不暴露敏感信息
    """
)
```

---

### 3.2 新增 `scripts/orchestrator_runner.py`

这是 Python 入口脚本，负责：
1. 初始化 run 目录
2. 加载 orchestrator.md
3. 启动 Orchestrator Agent
4. 传递 run_id 和文件路径

```python
#!/usr/bin/env python3
"""
Orchestrator Runner - Agent-Driven 架构入口
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_id_generator import generate_run_id
from scripts.logger import get_logger


def initialize_run(question: str) -> str:
    """Initialize run directory and return run_id."""
    run_id = generate_run_id(question)
    run_dir = Path("runs") / run_id
    
    # Create directory structure
    for subdir in ["step-0", "step-1", "step-2a", "step-3", "step-5", "blocked", "logs/scripts"]:
        (run_dir / subdir).mkdir(parents=True, exist_ok=True)
    
    # Write prompt.md
    (run_dir / "prompt.md").write_text(question, encoding="utf-8")
    
    # Initialize state.yaml
    import yaml
    state = {
        "run_id": run_id,
        "status": "in_progress",
        "clarification_round": 0,
        "phases": {},
        "errors": []
    }
    (run_dir / "state.yaml").write_text(yaml.dump(state, allow_unicode=True), encoding="utf-8")
    
    return run_id


def main():
    parser = argparse.ArgumentParser(description="Agent-Driven SQL Generation Orchestrator")
    parser.add_argument("question", help="User question in natural language")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # 1. Initialize run
    run_id = initialize_run(args.question)
    print(f"[Orchestrator] Run initialized: {run_id}")
    
    # 2. Start Orchestrator Agent
    # Note: This is where the Agent tool would be called
    # In practice, this script would be executed by the main session
    
    print(f"[Orchestrator] Starting Agent dispatch...")
    print(f"[Orchestrator] Run directory: runs/{run_id}/")
    print(f"[Orchestrator] To dispatch manually, use Agent() tool with orchestrator.md")
    
    return run_id


if __name__ == "__main__":
    main()
```

---

### 3.3 修改 `SKILL.md`

在 SKILL.md 的使用方式部分，新增 **Agent Dispatch 方式**：

```markdown
## 使用方式

### 完整流程（Agent-Driven）

```bash
# 入口：启动 Orchestrator
python -m src.orchestrator "昨天订单成交金额"

# Orchestrator 内部会 dispatch 子 Agent
```

### 分步调试（手动 dispatch）

```bash
# Step 0: ContextBuilder
claude skill semantic-sql-generation/context-builder "runs/{run-id}/prompt.md"

# Step 1: Gateway
claude skill semantic-sql-generation/gateway "runs/{run-id}/step-0/contextualized_query.json"

# Step 2: SQL Generator
claude skill semantic-sql-generation/sql-generator "runs/{run-id}/step-1/spec.json"

# Step 3: Execution Sandbox
claude skill semantic-sql-generation/execution-sandbox "runs/{run-id}/step-2a/sql_plan.json"

# Step 5: Report
claude skill semantic-sql-generation/report "runs/{run-id}/step-3/result.json"
```
```

---

## 四、Dispatch 流程图

```
用户执行: python -m src.orchestrator "昨天订单成交金额"
    │
    ▼
┌─────────────────────────────────────────┐
│  orchestrator_runner.py                  │
│  ├─ 生成 run_id                         │
│  ├─ 创建 run 目录                        │
│  ├─ 写入 prompt.md                       │
│  └─ 初始化 state.yaml                    │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│  Orchestrator Agent (orchestrator.md)    │
│  ├─ 读取 state.yaml                      │
│  ├─ 按顺序 dispatch 子 Agent            │
│  │                                      │
│  │  Step 0: ContextBuilder             │
│  │    ├─ Agent(description, prompt)      │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 1: Gateway                     │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 2: SQL Generator                │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 3: Execution Sandbox           │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  │  Step 5: Report                       │
│  │    ├─ Agent(description, prompt)     │
│  │    ├─ 解析日志摘要                     │
│  │    └─ 写入 run-log.md                 │
│  │                                      │
│  ├─ 汇总最终结果                         │
│  └─ 更新 state.yaml 为 completed         │
└─────────────────────────────────────────┘
    │
    ▼
输出最终结果到 runs/{run-id}/step-5/answer.md
```

---

## 五、关键决策点

### 5.1 为什么用 `Agent()` 而不是函数调用？

| 方式 | 优势 | 劣势 |
|------|------|------|
| **`Agent()` 工具** | 真正的子 Agent 隔离、自动上下文管理 | 需要 Agent 上下文 |
| **函数调用** | 简单、直接 | 没有隔离、上下文污染 |

**选择 `Agent()` 工具**，因为：
1. 每个 Agent 需要独立的上下文（只读自己的输入文件）
2. Agent 之间需要隔离（避免状态污染）
3. Claude Code 原生支持，不需要额外实现

### 5.2 Orchestrator 的启动方式

| 方式 | 描述 | 推荐度 |
|------|------|--------|
| **A. Python 脚本入口** | `python -m src.orchestrator "问题"` | ⭐⭐⭐ |
| **B. 主会话 Agent()** | 主会话直接 `Agent(description, prompt)` | ⭐⭐ |
| **C. Skill 命令** | `claude skill semantic-sql-generation` | ⭐⭐ |

**选择 A**，因为：
- 最符合现有项目结构
- 可以集成到 CI/CD
- 用户最熟悉

---

## 六、修改文件清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `agents/orchestrator.md` | 修改 | 新增 Agent Dispatch 章节 |
| `scripts/orchestrator_runner.py` | 新增 | Orchestrator 入口脚本 |
| `SKILL.md` | 修改 | 更新使用方式 |

---

## 七、风险与应对

| 风险 | 影响 | 应对 |
|------|------|------|
| Agent() 工具调用失败 | 流程中断 | 实现 retry + fallback |
| Agent 上下文隔离不完善 | 状态污染 | 明确文件契约，禁止跨步访问 |
| 日志采集延迟 | 调试困难 | 三层兜底机制 |
| run_id 冲突 | 数据覆盖 | 自动递增机制 |

---

## 八、验收标准

- [ ] Orchestrator 能成功 dispatch 所有子 Agent
- [ ] 每个 Agent 的输入/输出符合文件契约
- [ ] 日志采集覆盖三层兜底
- [ ] Clarification 中断能正常恢复
- [ ] Error 处理能正确重试或 fallback

---

## 九、下一步行动

1. ✅ 修改 `agents/orchestrator.md`，添加 Agent Dispatch 规范
2. ✅ 创建 `scripts/orchestrator_runner.py`
3. ✅ 更新 `SKILL.md`
4. ✅ 运行测试验证

---

## 附录

### 附录 A：Agent Prompt 模板更新

每个 Agent 的 Prompt 末尾需要追加日志摘要约束（已完成）：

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

### 附录 B：三层兜底机制

| 层级 | 来源 | 内容 | 失败处理 |
|------|------|------|---------|
| Layer 1 | Agent | thinking_summary, status | Layer 2 |
| Layer 2 | Orchestrator | duration_ms, timestamp | Layer 3 |
| Layer 3 | Python | stderr + state.yaml | 标记 failed |

---

> 本文档是 Agent-Driven 架构 v3.2 的决策记录，记录了 `Agent` 工具 dispatch 方案的完整设计。
> 实施后请更新状态为 "已实施"。
