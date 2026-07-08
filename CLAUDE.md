# 语义层数据搭建 — 项目规范

> 版本: v1.1
> 最后更新: 2026-07-03
> 适用范围: 语义层数据资产与 Text-to-SQL Runtime 项目

---

## 1. 文件生命周期管理

### 1.1 版本文档

- **设计稿**: `docs/*-v{版本号}.md`（如 `architecture-v3.1.md`）
- **定稿**: `docs/{主题}.md`（如 `agent-driven-architecture-v3.2.md`）
- **归档**: `docs/archive/`（历史版本存放处）

**规则**: 新版本发布后，旧版设计稿必须移入 `docs/archive/`。

### 1.2 表文件

- **权威源**: `data/domains/{domain}/tables/{表名}.md`
- **命名规范**: `{中文表名}.md`（不带括号注释）
- **旧版处理**: 新版完全覆盖旧版后，删除旧版

### 1.3 Skill 文件

- **权威源**: `.claude/skills/`
- **镜像备份**: `.agents/skills/`（单向同步）
- **同步规则**: `.claude/skills/` -> `.agents/skills/`
- **同步命令**:
  ```bash
  cp -r ".claude/skills/"* ".agents/skills/"
  ```

---

## 2. 单一事实源

| 主题 | 权威源 | 摘要/引用 |
|---|---|---|
| Ontology 变更门禁 | `data/governance/ontology-change-gate.md` | `memory-hub/decisions/ontology-change-gate.md` |
| Runtime 范围契约 | `data/governance/runtime-scope-contract.md` | `memory-hub/decisions/runtime-scope-contract.md` |
| 运行时交互规则 | `_agent-runtime-flow.md` | - |
| 架构方案 | `docs/agent-driven-architecture-v3.2.md` | - |
| 版本更新日志 | `CHANGELOG.md` | - |
| Ontology 建模标准 | `docs/standards/Ontology建模标准.md` | - |
| 表归属卡模板 | `docs/templates/表到Ontology归属卡模板.md` | - |
| 项目报告 | `docs/reports/` | - |

**规则**: `memory-hub/decisions/` 只保留决策摘要，完整规范必须在 `data/governance/`。

---

## 3. 命名规范

### 3.1 表文件

- ✅ `内部投诉工单表.md`
- ❌ `内诉工单表（内部投诉记录）表.md`

### 3.2 架构文档

- ✅ `agent-driven-architecture-v3.2.md`
- ❌ `architecture-v3.1.md`（已归档）

### 3.3 决策文件

- **memory-hub 格式**: 带 frontmatter（name, description, metadata）
- **data/governance 格式**: 标准 Markdown，不带 frontmatter

---

## 4. 目录结构

```
语义层数据搭建/
├── .agents/                    # .claude/skills/ 的镜像备份（单向同步）
├── .claude/
│   └── skills/                 # Skill 权威源
├── .obsidian/                  # Obsidian 配置（不参与版本管理）
├── data/
│   ├── analytics/              # 分析维度、指标、特征
│   ├── designs/                # 设计方案（原子层表资产等）
│   ├── domains/                # 业务域表文件（权威源）
│   ├── governance/             # 治理规范（权威源）
│   ├── mappings/               # 映射关系（table-cards, field-to-ontology 等）
│   ├── ontology/               # Ontology 定义
│   ├── semantic-registry/      # 语义注册表（JSONL）
│   └── supplements/            # 补充材料
├── docs/
│   ├── archive/                # 归档的历史版本文档
│   ├── reports/                # 项目报告（诊断、方案、总结）
│   ├── standards/              # 项目标准（Ontology建模标准等）
│   ├── templates/              # 项目模板（归属卡模板等）
│   └── *.md                    # 当前版本文档
├── logs/                       # 运行时日志
├── memory-hub/                 # 项目记忆、决策、评审、状态
├── skills/                     # 根目录 Skill（semantic-sql-generation）
├── tests/                      # 测试用例和报告
├── _agent-runtime-flow.md      # 运行时交互规则（v3.2）
├── AGENTS.md                   # 项目级 AGENTS 定义
├── CHANGELOG.md                # 版本更新日志
├── CLAUDE.md                   # 项目规范
└── README.md                   # 项目主入口
```

---

## 5. 目录写入边界

| 目录 | 允许写入 | 禁止写入 |
|---|---|---|
| `data/` | 语义资产、治理规范、注册表、YAML 配置 | 临时文件、日志、备份、调试脚本 |
| `docs/` | 设计方案、标准、模板、项目报告 | 运行时产物、测试报告、临时文件 |
| `memory-hub/` | 决策、踩坑、状态、评审、架构图 | 代码、脚本、临时文件、运行时产物 |
| `skills/` | Skill 定义、Prompt、脚本 | 运行时日志、备份、临时文件 |
| `src/` | API 源码、中间件、模型、路由、服务 | 非代码文件、配置文件、日志 |
| `tests/` | 测试用例、fixtures、测试数据 | 生产代码、文档、报告、临时文件 |
| `scripts/` | 运维脚本、数据迁移脚本、索引生成脚本 | 运行时产物、多版本脚本未归档 |
| `logs/` | 运行时日志、审计日志、访问日志 | 其他 |
| `runs/` | 运行时实例、run-log、state.yaml | 其他 |
| `tmp/` | 临时脚本、调试脚本、一次性提取脚本 | 长期保留文件、配置文件 |

**禁止清单**：
- ❌ 根目录禁止出现 `tmp_*.py`、`debug_*.py`、`_bak`、`_old`、`_v2` 等临时/备份文件
- ❌ `tests/` 禁止放入测试报告、评审文档、设计方案
- ❌ `data/` 禁止放入日志、备份、临时文件、调试脚本
- ❌ `skills/` 禁止放入运行时日志、备份文件

---

## 6. 根目录文件清单

根目录**只允许**存在以下文件和目录，新增文件必须通过评审：

| 文件/目录 | 定位 | 是否可删除 |
|---|---|---|
| `README.md` | 项目主入口 | ❌ |
| `CLAUDE.md` | 项目规范 | ❌ |
| `AGENTS.md` | 项目级 AGENTS 定义 | ❌ |
| `CHANGELOG.md` | 版本更新日志 | ❌ |
| `_agent_runtime_flow.md` | 运行时交互规则 | ❌ |
| `main.py` | 启动入口 | ❌ |
| `requirements.txt` | 依赖 | ❌ |
| `pytest.ini` | 测试配置 | ❌ |
| `.env.example` | 环境模板 | ❌ |
| `data/` | 生产语义资产 | ❌ |
| `docs/` | 项目文档 | ❌ |
| `memory-hub/` | 项目记忆 | ❌ |
| `skills/` | Skill 定义 | ❌ |
| `src/` | API 源码 | ❌ |
| `tests/` | 测试用例 | ❌ |
| `scripts/` | 运维脚本 | ❌ |
| `logs/` | 运行时日志 | ❌ |
| `runs/` | 运行时实例 | ❌ |
| `tmp/` | 临时文件 | 按需创建，任务完成后清理 |

**违规处理**：发现未授权文件，直接删除或移入对应目录。

---

## 7. 临时文件管理

### 7.1 临时文件目录

- 所有临时脚本、调试脚本、一次性提取脚本必须放入 `tmp/` 目录
- `tmp/` 目录**不提交 Git**，已在 `.gitignore` 中配置

### 7.2 命名规范

临时文件命名格式：

```
tmp_{YYYYMMDD}_{描述}.py
```

示例：
- `tmp_20260703_batch_extract.py`
- `tmp_20260703_debug_regex.py`

### 7.3 生命周期

| 阶段 | 规则 |
|---|---|
| 创建 | 放入 `tmp/`，按命名规范命名 |
| 使用 | 在 `tmp/` 中开发和调试 |
| 完成 | **任务完成后必须删除**，不得长期保留 |
| 版本历史 | Git 不追踪，如需保留历史，通过 Git commit message 记录 |

**红线**：禁止在根目录直接创建 `tmp_*.py` 文件。

---

## 8. 同步规则

### 8.1 Skill 同步

每次修改 `.claude/skills/` 后，必须同步到 `.agents/skills/`：

```bash
cp -r ".claude/skills/"* ".agents/skills/"
```

### 8.2 治理文件同步

`memory-hub/decisions/` 中的摘要必须与 `data/governance/` 保持一致。

---

## 9. 归档规则

| 文档类型 | 归档时机 | 归档位置 |
|---|---|---|
| 架构设计稿 | 新版本发布后 | `docs/archive/` |
| 评审报告 | 评审完成后 | `memory-hub/reviews/` |
| 历史决策 | 决策更新后 | `memory-hub/decisions/`（保留最新版） |
| 旧版表文件 | 新版完全覆盖后 | 删除（Git 保留历史） |
| **旧版运维脚本** | **版本升级后** | **`scripts/archive/`** |
| **评审 diff** | **评审完成后** | **`.superpowers/sdd/archive/`，只保留最近 3 次** |

### 9.1 Scripts 版本控制

`scripts/` 目录禁止长期保留多版本脚本：

| 规则 | 说明 |
|---|---|
| 禁止多版本并存 | 同一脚本不得同时存在 `xxx.py`、`xxx_v2.py`、`xxx_v3.py` |
| 旧版归档 | 版本升级后，旧版脚本移入 `scripts/archive/` |
| 保留最新版 | 只保留当前在生产环境运行的版本 |

### 9.2 评审 Diff 保留上限

`.superpowers/sdd/` 目录只保留最近 **3 次** 评审 diff：

- 每次评审完成后，将旧的评审 diff 移入 `.superpowers/sdd/archive/`
- 保留的 3 次 diff 应为时间最近的评审记录
- `progress.md`、`task-*-report.md` 等进度文件不受此限制

---

## 10. 风险检查清单

- [ ] 新增表文件是否遵循命名规范？
- [ ] 修改 `.claude/skills/` 后是否同步到 `.agents/skills/`？
- [ ] 新版本文档是否已归档旧版？
- [ ] `memory-hub/decisions/` 是否与 `data/governance/` 保持一致？
- [ ] 是否有重复文件未清理？
- [ ] **根目录是否出现未授权文件（如 `tmp_*.py`、`=` 等）？**
- [ ] **`tmp/` 是否残留已完成任务的脚本？**
- [ ] **`scripts/` 是否有多版本脚本未归档？**
- [ ] **`tests/` 是否误放入测试报告或文档？**
- [ ] **`.superpowers/sdd/` 是否超过 3 次评审 diff 未清理？**

---

> 本规范是活文档，随项目演进持续更新。

---

## 附录 A：Agent 协作规范（原 AGENTS.md）

> 以下内容原位于 `AGENTS.md`，已合并至此。

### A.1 项目定位

本项目是语义层数据资产与 Text-to-SQL Runtime 的混合仓库。

它同时包含：

1. `data/` 下的生产语义资产。
2. `.claude/skills/` 下的 Agent-Driven Skill 定义（Prompt、子 Skill、脚本接口）。
3. `memory-hub/` 下的项目记忆、决策、评审与状态索引。

### A.2 权威源与读取顺序

非平凡任务进入项目后，优先读取：

1. 本文件 `CLAUDE.md`
2. `memory-hub/MEMORY.md`
3. `memory-hub/status/project-status.md`
4. `data/README.md`
5. `.claude/skills/semantic-sql-generation/SKILL.md`
6. 任务相关的 `data/governance/*.md`、`data/mappings/*.md`、`data/domains/*/tables/*.md`

### A.3 目录边界

#### `data/`

`data/` 是生产语义资产区，只放会被 Agent、Registry、脚本或运行时当成事实读取的内容。

适合放入 `data/` 的内容：

1. `domains/` 证据层
2. `ontology/` 本体层
3. `mappings/` 映射层
4. `analytics/` 分析层
5. `governance/` 权威治理契约、Decision 台账、质量门禁

不适合长期放入 `data/` 的内容：

1. 临时计划
2. 草案版方案
3. 纯过程性评审笔记

#### `.claude/skills/`

`.claude/skills/` 是 Agent-Driven Skill 定义区，包含 Agent Prompt、子 Skill 和脚本接口。

适合放入：

1. `agents/` Agent Prompt 模板
2. `phases/` 子 Skill（被 Agent 引用）
3. `scripts/` Python 脚本接口定义（项目自己实现）

#### `memory-hub/`

`memory-hub/` 是项目级记忆权威源。

适合放入：

1. `decisions/` 项目长期决策
2. `lessons/` 重复踩坑与经验
3. `status/` 当前阶段进展
4. `reviews/` 评审报告

#### 文档分层建议

1. 最终会被运行时引用的方案，可放 `data/governance/`
2. 过程草案和 review 过程，优先放 `memory-hub/reviews/` 或未来的 `docs/`
3. 当前项目已启用 `docs/archive/` 归档历史方案草稿与阶段性测试报告，避免主路径堆积过程产物

### A.4 Runtime 改造纪律

当前问数 Runtime 已采用 **Agent-Driven 架构**（v3.2）：

#### Agent vs Script 分工

| 任务 | 负责方 | 原因 |
|------|--------|------|
| 意图识别 | **LLM（Agent）** | 需要理解自然语言语义 |
| 同义词归一 | **LLM（Agent）** | "逾期"、"超期"、"晚还" 语义等价 |
| 复杂时间解析 | **LLM（Agent）** | "上周一到周三" 需要理解 |
| Registry 查询 | **py（Script）** | 确定性查询 |
| SQL 生成 | **LLM（Agent）**（受约束） | 灵活拼装，但需结构化输入 |
| SQL 验证 | **py（Script）** | 确定性规则 |
| EXPLAIN 解析 | **py（Script）** | 结构化提取 |
| 自然语言翻译 | **LLM（Agent）**（受约束） | 灵活表达，禁止编造 |

#### Agent 调用 Script 方式

1. **Agent 执行**：`agents/*.md` 定义 Prompt，Claude 执行 Agent 逻辑
2. **Script 调用**：Agent 通过 `@tool` 或 `@script` 调用 Python 脚本
3. **文件传递**：Agent 之间通过文件（`step-N/output.json`）传递状态
4. **状态管理**：Orchestrator 维护 `state.yaml`，跟踪全局状态

#### Runtime 规则（保留）

1. 预计算表必须进入正式 Runtime Contract，不能只存在于示例流程里。
2. 预计算表没有独立 Evidence 时，必须降级到来源明细表。
3. 预计算表字段单位必须独立声明，不能直接沿用明细表单位。
4. 输出必须解释时间依据。
5. **LLM 输出必须经过 py 验证**，验证失败触发 Retry（最多2次）。
6. **LLM 不可用时自动回退到 py 脚本**，保证系统可用性。

时间语义分为四类：

1. `explicit_time`
2. `latest_snapshot`
3. `default_yesterday`
4. `no_time_filter`

不要把"未给时间"一律理解成"昨天"。

### A.5 变更后必跑校验

修改以下任一内容后，必须运行：

1. `data/governance/*`
2. `data/mappings/*`
3. `data/domains/*/tables/*`
4. `.claude/skills/semantic-sql-generation/scripts/build_semantic_registry.py`
5. `.claude/skills/semantic-sql-generation/scripts/validate_registry_quality.py`

校验顺序：

```bash
python .claude/skills/semantic-sql-generation/scripts/validate_decisions.py --root .
python .claude/skills/semantic-sql-generation/scripts/build_semantic_registry.py --root .
python .claude/skills/semantic-sql-generation/scripts/validate_registry_quality.py --root .
```

### A.6 修改风格

1. 优先小步精准修改，不做无关重构。
2. 文档变更要同步入口文件，不让 `README`、`data/README`、`memory-hub` 索引分叉。
3. 新增表若进入 Runtime，必须补 table-card；不要只补 Evidence 不补 Mapping。
