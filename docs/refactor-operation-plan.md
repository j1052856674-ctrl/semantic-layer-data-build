# 项目目录重构操作文档

> 基于用户提供的 7 条重构建议，结合代码依赖分析后生成  
> 版本: v1.0  |  日期: 2026-07-08  |  风险等级: 低风险（关键路径已规避）

---

## 前置依赖

- [ ] Git 仓库状态干净（`git status` 无未提交变更，或已提交当前进度）
- [ ] Python 3.14 环境可用（用于验证步骤）
- [ ] 备份当前分支：`git branch backup-20260708-refactor`

---

## 阶段一：立即清理（零风险，先执行）

### 1.1 清理 Python 缓存（已在 .gitignore，但从 Git 历史中移除）

```bash
# 1. 从工作区删除所有 __pycache__ 和 .pyc 文件
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
find . -type f -name "*.pyc" -delete 2>/dev/null
find . -type f -name "*.pyo" -delete 2>/dev/null

# 2. 从 Git 索引中移除（不影响文件本身，只是不再追踪）
git rm -r --cached src/__pycache__ tests/__pycache__ .pytest_cache 2>/dev/null || true
```

### 1.2 删除根目录临时文件

```bash
# 删除临时输出文件
rm -f output.md result-summary.md

# 移动 check_api.py 到 scripts/
mv check_api.py scripts/check_api.py

# 删除根目录冗余测试报告
rm -f "API测试报告.md"
```

### 1.3 清理 runs/ 历史实例（保留最近 3 次）

```bash
# 查看 runs/ 下所有目录，按时间排序
ls -1dt runs/*/ 2>/dev/null

# 保留最近 3 个目录，其余删除（请手动确认后再执行）
# 注意：保留的目录应包含最近的测试和生产查询实例
cd runs
ls -1dt */ | tail -n +4 | xargs -I {} rm -rf {}
cd ..
```

### 1.4 统一日志目录

```bash
# 1. 将 logs/ 内容合并到 runtime/logs/（如存在）
mkdir -p runtime/logs
mv logs/*.log runtime/logs/ 2>/dev/null || true

# 2. 删除根目录 logs/ 目录
rm -rf logs/

# 3. 更新 config.py 中的日志路径（如存在硬编码）
# 需要手动检查 src/config.py 中是否有 LOG_DIR = "logs/"
```

### 1.5 清理 runtime 临时目录

```bash
# 清空运行时缓存和暂存区（可重生）
rm -rf runtime/cache/* runtime/staging/*

# 确认 .gitignore 已包含（应已有）
# runtime/
```

---

## 阶段二：根目录外科手术

### 2.1 移动根目录文档到 docs/

```bash
# 创建子目录
mkdir -p docs/agents docs/api

# 移动 AGENTS.md → docs/agents/AGENTS.md
mv AGENTS.md docs/agents/AGENTS.md

# 移动 MIGRATION-PACKAGE.md → docs/archive/（历史文档）
mv MIGRATION-PACKAGE.md docs/archive/MIGRATION-PACKAGE.md

# 移动 API.md → docs/api/API.md
mv API.md docs/api/API.md

# 移动 _agent_runtime_flow.md → docs/agents/runtime-flow.md
mv _agent_runtime_flow.md docs/agents/runtime-flow.md
```

### 2.2 创建部署脚本目录

```bash
# 创建 deploy/ 目录
mkdir -p deploy/utils deploy/archive

# 移动所有部署脚本到 deploy/archive/（旧版归档）
mv deploy.ps1 deploy-incremental.ps1 deploy/archive/
mv deploy_v2.py do_deploy.py do_deploy_incremental.py deploy/archive/

# 创建新的统一入口（内容见下方 2.3）
touch deploy/deploy.py
touch deploy/sync_prod.py
```

### 2.3 deploy/deploy.py（统一入口模板）

```python
#!/usr/bin/env python3
"""统一部署入口：支持全量/增量部署。"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from deploy.utils.common import run_deploy  # 假设存在

MODES = {
    "full": "全量部署",
    "incremental": "增量部署",
}

def main():
    parser = argparse.ArgumentParser(description="语义层项目统一部署工具")
    parser.add_argument("--mode", choices=MODES.keys(), default="incremental",
                        help="部署模式 (default: incremental)")
    parser.add_argument("--env", default="prod", help="目标环境")
    args = parser.parse_args()

    print(f"[deploy] 模式: {MODES[args.mode]}, 环境: {args.env}")
    run_deploy(mode=args.mode, env=args.env)

if __name__ == "__main__":
    main()
```

> **注意**：`deploy/utils/` 和具体逻辑需要根据现有脚本提炼，本步骤仅建立目录结构和入口。旧脚本保留在 `deploy/archive/` 中供参考。

---

## 阶段三：Skill / Agent 层版本瘦身（⚠️ 关键路径）

### 3.1 修复 .claude/skills/semantic-induction/ 中的硬编码引用

**关键文件**：`.claude/skills/semantic-induction/SKILL.md` 第 619 行

**当前内容**（行号 619）：
```markdown
python .agents/skills/semantic-induction/scripts/export_excel.py '<json_args>'
```

**修复为**：
```markdown
python .claude/skills/semantic-induction/scripts/export_excel.py '<json_args>'
```

**关键文件**：`.claude/skills/semantic-induction/scripts/inference_rules.json`

搜索所有 `.agents/skills/semantic-induction` 替换为 `.claude/skills/semantic-induction`。

```bash
# 在 .claude/skills/semantic-induction/ 目录下执行
sed -i 's|\.agents/skills/semantic-induction|\.claude/skills/semantic-induction|g' \
  .claude/skills/semantic-induction/SKILL.md \
  .claude/skills/semantic-induction/scripts/inference_rules.json
```

### 3.2 删除 .agents/skills/ 镜像目录

```bash
# 删除整个镜像目录
rm -rf .agents/skills/

# 更新 .gitignore，将 .agents/skills/ 加入忽略列表
echo ".agents/skills/" >> .gitignore
```

### 3.3 semantic-sql-generation 变体治理

**保留**：
- `semantic-sql-generation-workflow/` — 部署脚本 `deploy_v2.py` 引用了此目录

**删除**（确认无引用后）：
- `semantic-sql-generation-workflow.old/` — 旧版，无引用

**待确认**（需要你决策）：
- `semantic-sql-generation-agent/` — 请检查是否还在使用

```bash
# 删除旧版 Workflow（安全）
rm -rf .claude/skills/semantic-sql-generation-workflow.old/
rm -rf .agents/skills/semantic-sql-generation-workflow.old/

# agent 版请先确认后再执行：
# rm -rf .claude/skills/semantic-sql-generation-agent/
```

---

## 阶段四：测试目录重构

### 4.1 创建新目录结构

```bash
mkdir -p tests/unit tests/integration tests/fixtures tests/utils
```

### 4.2 移动文件

```bash
# 单元测试 → tests/unit/
mv tests/test_models.py tests/test_audit.py tests/test_health.py \
   tests/test_git_service.py tests/test_sqlite_service.py tests/test_sync.py \
   tests/test_rules.py tests/unit/

# 集成测试 → tests/integration/
mv tests/test_integration.py tests/test_pipeline.py tests/test_resolve_with_intent.py \
   tests/test_run_centric_logging.py tests/integration/

# 测试数据 → tests/fixtures/
mv tests/intent_example.json tests/fixtures/

# 工具脚本 → tests/utils/
mv tests/generate_report.py tests/summary_report.py tests/collect_api_samples.py tests/utils/

# 临时/一次性测试 → 归档或删除
mv tests/api_real_test.py tests/run_new_20_tests.py tests/archive/ 2>/dev/null || mkdir -p tests/archive && mv tests/api_real_test.py tests/run_new_20_tests.py tests/archive/
```

### 4.3 将测试报告加入 .gitignore

```bash
# 测试报告目录不应版本化
echo "tests/reports/" >> .gitignore
```

### 4.4 shadow_test 保留

```bash
# shadow_test/ 是标准测试套件，保留但确保它是 pytest 可发现的
# 检查 shadow_test/shadow_runner.py 是否有 if __name__ == '__main__': pytest.main() 结构
```

---

## 阶段五：文档与记忆层归档

### 5.1 docs/archive/ 索引

```bash
# 创建归档索引
cat > docs/archive/README.md << 'EOF'
# 文档归档目录

本目录存放已废弃或已替代的历史文档。保留目的：追溯决策过程。

| 文件名 | 原版本 | 替代版本 | 归档日期 |
|--------|--------|----------|----------|
| architecture-v3.1.md | v3.1 | v3.2 | 2026-07 |
| llm-py-hybrid-architecture-v3.md | v3 | v3.2 | 2026-07 |
| three-layer-join-support*.md | v2~v5.0 | v5.1 | 2026-07 |
EOF
```

### 5.2 memory-hub 压缩建议（手动执行）

当 `memory-hub/decisions/` 超过 20 篇时，建议按主题合并：

```bash
# 示例：合并 Ontology 相关决策
# cat memory-hub/decisions/ontology-*.md > memory-hub/decisions/ontology-decisions-consolidated.md
# 然后删除被合并的分散文件
```

---

## 阶段六：数据层与运行时边界清晰化

### 6.1 data/semantic-registry/ 处理

```bash
# 1. 确认 .gitignore 已包含（应已有）
# data/semantic-registry/

# 2. 清空目录（可重生）
rm -f data/semantic-registry/*.jsonl

# 3. 在部署/启动流程中自动重建（需要在 deploy/deploy.py 或 main.py 中加入）
# python scripts/generate_index.py
```

### 6.2 data/governance/feedback-log.jsonl 迁移

```bash
# 1. 移动运行时数据到 runtime/feedback/
mkdir -p runtime/feedback
mv data/governance/feedback-log.jsonl runtime/feedback/ 2>/dev/null || true

# 2. 更新任何引用路径（如 config.py 或 services/ 中硬编码的路径）
grep -r "feedback-log.jsonl" src/ data/ docs/ --include="*.py" --include="*.md" --include="*.yml"

# 3. 如果路径在配置中，更新为 runtime/feedback/feedback-log.jsonl
```

### 6.3 data/supplements/ 清理

```bash
# Excel 是补充材料，可保留但建议：
# - 如有 Git LFS，移入 LFS 管理
# - 如无 LFS，保留但确保 .gitignore 中不忽略 data/supplements/
# 当前无需操作
```

---

## 阶段七：验证步骤

### 7.1 基础验证

```bash
# 1. 确认无残留缓存
find . -type d -name "__pycache__" | wc -l  # 应返回 0
find . -type f -name "*.pyc" | wc -l        # 应返回 0

# 2. 确认根目录清爽
ls -1 *.md *.py 2>/dev/null || echo "根目录已清理"

# 3. 确认 pytest 仍可发现测试
pytest --collect-only 2>&1 | head -20

# 4. 确认 API 可启动
python -c "from src.app import app; print('✅ 应用导入成功')"
```

### 7.2 Skill 引用验证

```bash
# 确认 .agents/skills/ 不再被硬编码引用
grep -r "\.agents/skills" .claude/skills/ --include="*.md" --include="*.json" --include="*.py"
# 应只返回 inference_rules.json 和 SKILL.md 中的修正结果（即指向 .claude/skills/）
```

### 7.3 部署脚本验证

```bash
# 确认 deploy_v2.py 引用的路径仍存在
ls -d .claude/skills/semantic-sql-generation-workflow/  # 应存在
```

---

## 回滚预案

如果重构后出现异常，按以下顺序回滚：

```bash
# 1. 切回备份分支
git checkout backup-20260708-refactor

# 2. 或从备份分支恢复特定文件
git checkout backup-20260708-refactor -- .agents/skills/
git checkout backup-20260708-refactor -- AGENTS.md API.md _agent_runtime_flow.md

# 3. 恢复日志目录
mkdir -p logs
# 手动将 runtime/logs/ 中的日志移回
```

---

## 执行顺序建议

| 顺序 | 阶段 | 预计耗时 | 风险 |
|------|------|----------|------|
| 1 | 阶段一：立即清理 | 5 min | 无 |
| 2 | 阶段二：根目录手术 | 10 min | 无 |
| 3 | 阶段三：Skill 瘦身 | 15 min | 低（关键路径已标注） |
| 4 | 阶段四：测试重构 | 10 min | 无 |
| 5 | 阶段五：文档归档 | 5 min | 无 |
| 6 | 阶段六：数据边界 | 10 min | 无 |
| 7 | 阶段七：验证 | 5 min | — |
| **合计** | | **~60 min** | |

---

## 待你确认事项

1. **`.agents/skills/` 删除策略**：选择方案 A（修复引用后删除）还是方案 B（保留但加入 .gitignore）？
2. **`semantic-sql-generation-agent/`**：是否还在使用？如确认废弃，可一并删除。
3. **`data/semantic-registry/` 自动重建**：是否在 `main.py` 启动时自动执行 `generate_index.py`？如是，则可安全清理。
4. **`AGENTS.md` 合并**：是否将 `AGENTS.md` 内容合并到 `CLAUDE.md` 中，还是单独保留在 `docs/agents/`？

---

> 确认以上事项后，我可以直接按步骤执行全部操作。
