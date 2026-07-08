# Agent Template

## Structure

```markdown
# Agent: {Agent Name}

## Role

{Agent 的职责描述}

## Input

{输入文件}

## Output

{输出文件}

## Process

{详细步骤}

## Rules

{关键规则}

## Output Format

{输出 JSON 格式}

## Clarification Gate

{何时 STOP 并询问}
```

## Required Sections

| Section | Required | Description |
|---------|----------|-------------|
| `Role` | ✅ Yes | Agent 职责 |
| `Input` | ✅ Yes | 输入文件 |
| `Output` | ✅ Yes | 输出文件 |
| `Process` | ✅ Yes | 详细步骤 |
| `Rules` | ✅ Yes | 关键规则 |
| `Output Format` | ✅ Yes | 输出 JSON 格式 |
| `Clarification Gate` | ⚠️ Optional | 何时 STOP 并询问 |

## Example

See `agents/planner.md` for a complete example.

## Prompt Template

```
You are the {Agent Name} Agent.

## Task
{Task description}

## Input
File: {input_file}

## Output
File: {output_file}

## Rules
{Rules}

## Process
{Process}
```
