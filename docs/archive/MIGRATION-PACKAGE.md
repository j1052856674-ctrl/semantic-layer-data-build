# 语义层 SQL 生成项目 — 正式环境迁移包

> 迁移目标：将当前 `.claude/skills/semantic-sql-generation-workflow` 及关联运行时打包到正式环境。

---

## 一、迁移包目录结构

```
semantic-sql-generation/          # 项目根目录
├── main.py                       # API 服务入口（uvicorn 启动）
├── requirements.txt              # Python 依赖清单
├── pytest.ini                  # 测试配置
├── .env.example                # 环境变量模板
├── .env                        # 生产环境配置（由 .env.example 复制修改）
│
├── src/                          # API 服务端源码（完整保留）
│   ├── __init__.py
│   ├── app.py                    # FastAPI app 实例
│   ├── config.py                 # 配置加载、目录初始化
│   ├── models/                   # Pydantic 模型
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── metric.py
│   │   ├── ontology.py
│   │   ├── rule.py
│   │   ├── table.py
│   │   └── feedback.py
│   ├── routers/                  # FastAPI 路由
│   │   ├── __init__.py
│   │   ├── health.py             # /api/v1/config/health
│   │   ├── query.py              # /api/v1/query/search
│   │   ├── tables.py             # /api/v1/config/tables
│   │   ├── rules.py              # /api/v1/config/rules
│   │   ├── ontologies.py         # /api/v1/config/ontologies
│   │   ├── metrics.py            # /api/v1/config/metrics
│   │   ├── feedback.py           # /api/v1/feedback
│   │   └── sync.py               # /api/v1/sync
│   ├── services/                 # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── config_service.py     # 配置读取、YAML 解析
│   │   ├── query_normalizer.py   # 查询规范化
│   │   ├── feedback_collector.py # 反馈收集
│   │   ├── sync_service.py       # 同步服务
│   │   ├── sqlite_service.py     # SQLite 缓存
│   │   └── git_service.py        # Git 版本管理
│   ├── middleware/
│   │   ├── __init__.py
│   │   └── audit_middleware.py   # 审计中间件
│   └── utils/
│       ├── __init__.py
│       ├── errors.py             # 异常定义
│       └── filelock.py           # 文件锁


├── tests/                        # 测试用例（pytest）
│   ├── conftest.py
│   ├── test_health.py
│   ├── test_models.py
│   ├── test_rules.py
│   ├── test_sync.py
│   ├── test_audit.py
│   ├── test_git_service.py
│   ├── test_sqlite_service.py
│   ├── test_integration.py
│   └── generate_report.py
│
└── scripts/                        # 可选：运维脚本
    ├── generate_index.py
    ├── search_table.py
    └── rewrite_to_logical_id.py
```

---

## 二、必须同步的文件清单

### 2.1 根目录文件（5 个）

| 文件 | 用途 | 是否必须 |
|------|------|---------|
| `main.py` | uvicorn 启动入口 | ✅ 必须 |
| `requirements.txt` | pip 依赖 | ✅ 必须 |
| `pytest.ini` | 测试配置 | ✅ 必须 |
| `.env.example` | 环境变量模板 | ✅ 必须 |
| `.env` | 生产环境变量（从 .env.example 复制修改） | ✅ 必须 |

### 2.2 src/ 源码目录（完整迁移）

```bash
src/
├── __init__.py
├── app.py
├── config.py
├── models/
│   ├── __init__.py
│   ├── common.py
│   ├── metric.py
│   ├── ontology.py
│   ├── rule.py
│   ├── table.py
│   └── feedback.py
├── routers/
│   ├── __init__.py
│   ├── health.py
│   ├── query.py
│   ├── tables.py
│   ├── rules.py
│   ├── ontologies.py
│   ├── metrics.py
│   ├── feedback.py
│   └── sync.py
├── services/
│   ├── __init__.py
│   ├── config_service.py
│   ├── query_normalizer.py
│   ├── feedback_collector.py
│   ├── sync_service.py
│   ├── sqlite_service.py
│   └── git_service.py
├── middleware/
│   ├── __init__.py
│   └── audit_middleware.py
└── utils/
    ├── __init__.py
    ├── errors.py
    └── filelock.py
```

### 2.3 config/ 配置数据目录（完整迁移）

```bash
config/
├── tables/          # 表定义 YAML（当前约 33 个文件）
├── rules/           # 规则定义 YAML（当前约 2 个文件）
├── ontologies/      # Ontology 定义 YAML（当前约 13 个文件）
└── metrics/         # 指标定义 YAML（当前约 14 个文件）
```

> ⚠️ **注意**：`config/` 目录中的 YAML 是语义层的**权威数据源**，正式环境必须完整保留。

### 2.4 测试目录（可选但建议保留）

```bash
tests/
├── conftest.py
├── test_health.py
├── test_models.py
├── test_rules.py
├── test_sync.py
├── test_audit.py
├── test_git_service.py
├── test_sqlite_service.py
├── test_integration.py
└── generate_report.py
```

---

## 三、Skill 定义文件（可选，如需保留 AI 编排能力）

如果正式环境仍需要保留 Claude Skill 调用能力，额外同步以下目录：

### 3.1 主 Skill

```bash
.claude/skills/semantic-sql-generation-workflow/
├── SKILL.md
├── workflow.md
└── references/
    ├── api-contracts.md
    └── file-contracts.md
```

### 3.2 配套 Agent Skill

```bash
.claude/skills/semantic-sql-generation-agent/
├── SKILL.md
├── agents/
│   ├── context-builder.md
│   ├── planner.md
│   ├── sql-builder.md
│   ├── diagnostics.md
│   ├── hit-process-formatter.md
│   └── orchestrator.md
└── references/
    ├── api-contracts.md
    ├── file-contracts.md
    ├── state-machine.md
    └── agent-template.md
```

### 3.3 基础 Skill（含脚本）

```bash
.claude/skills/semantic-sql-generation/
├── SKILL.md
├── README.md
├── orchestrator.md
├── agents/
│   ├── _template.md
│   ├── context-builder.md
│   ├── gateway.md
│   ├── sql-generator.md
│   ├── execution-sandbox.md
│   └── report.md
├── phases/
│   ├── semantic-parse.md
│   ├── synonym-normalization.md
│   ├── routing-resolve.md
│   ├── clarification-gate.md
│   ├── field-scoping.md
│   ├── retry-context.md
│   ├── validate.md
│   └── safe-output.md
└── scripts/
    ├── registry.py
    ├── safety_check.py
    ├── cleanup.py
    ├── logger.py
    ├── run_id_generator.py
    ├── orchestrator_runner.py
    ├── engine.py
    ├── sql_generator.py
    └── synonym_normalizer.py
```

---

## 四、迁移步骤（复制命令参考）

假设源目录为 `E:\语义层数据搭建\`，目标目录为 `E:\semantic-sql-generation-prod\`：

### 步骤 1：创建目标目录

```bash
mkdir -p E:\semantic-sql-generation-prod
```

### 步骤 2：复制根目录文件

```bash
cp E:\语义层数据搭建\main.py                E:\semantic-sql-generation-prod\
cp E:\语义层数据搭建\requirements.txt       E:\semantic-sql-generation-prod\
cp E:\语义层数据搭建\pytest.ini            E:\semantic-sql-generation-prod\
cp E:\语义层数据搭建\.env.example          E:\semantic-sql-generation-prod\
```

### 步骤 3：复制源码目录

```bash
# 递归复制 src/
xcopy /E /I "E:\语义层数据搭建\src" "E:\semantic-sql-generation-prod\src"
```

### 步骤 4：复制配置数据

```bash
# 递归复制 config/
xcopy /E /I "E:\语义层数据搭建\config" "E:\semantic-sql-generation-prod\config"
```

### 步骤 5：复制测试用例（可选）

```bash
xcopy /E /I "E:\语义层数据搭建\tests" "E:\semantic-sql-generation-prod\tests"
```

### 步骤 6：初始化环境并安装依赖

```bash
cd E:\semantic-sql-generation-prod

# 1. 创建虚拟环境（推荐）
python -m venv venv
venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 创建 .env（从模板复制并修改）
copy .env.example .env
# 编辑 .env，将路径改为生产环境路径
```

### 步骤 7：启动服务

```bash
python main.py
```

服务默认监听 `http://0.0.0.0:8000`，可通过以下端点验证：

```bash
curl http://localhost:8000/api/v1/config/health
```

---

## 五、生产环境注意事项

| 项 | 建议 |
|---|---|
| **数据目录** | `.env` 中 `DATA_ROOT` 指向持久化目录，避免使用临时目录 |
| **SQLite 缓存** | `SQLITE_PATH` 应指向生产环境的持久化存储 |
| **Git 推送** | 生产环境建议关闭 `GIT_AUTO_PUSH`，改为手动审批后推送 |
| **日志** | `AUDIT_LOG_PATH` 应配置到生产日志收集路径 |
| **端口** | 默认 8000，可通过 `main.py` 或 uvicorn 参数修改 |
| **进程管理** | 建议使用 `systemd` 或 `supervisor` 管理 uvicorn 进程 |
| **反向代理** | 建议前置 Nginx 做负载均衡和 SSL 终止 |

---

## 六、文件数量统计

| 目录/文件 | 文件数 | 备注 |
|-----------|--------|------|
| `main.py` + `requirements.txt` + `pytest.ini` + `.env.example` | 4 | 根目录入口 |
| `src/` | ~25 | 源码（含 models, routers, services, middleware, utils） |
| `config/` | ~62 | YAML 配置（tables, rules, ontologies, metrics） |
| `tests/` | ~10 | 测试用例 |
| **核心合计** | **~101** | **不包含 Skill 文件** |
| `.claude/skills/semantic-sql-generation-workflow/` | 4 | Skill 定义 + 契约 |
| `.claude/skills/semantic-sql-generation-agent/` | 6 | Agent Prompt + 契约 |
| `.claude/skills/semantic-sql-generation/` | ~18 | 基础 Skill + 脚本 + Phases |
| **含 Skill 合计** | **~129** | **完整迁移** |

---

> 本迁移包清单由项目当前状态自动生成，执行迁移前请核对实际文件列表。
