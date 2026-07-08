---
name: semantic-induction
description: >
  表级语义证据归纳（v2 管线 Phase 1）——将原始数据素材(Excel/CSV/TXT/文字)归纳为表级语义证据层
  标准 MD 文件，并输出待补充 Excel 驱动迭代补全。当用户提供数据字典、表结构、字段清单、
  业务数据描述，或说"归纳语义层""语义层数据搭建""生成语义层MD""字段语义标注"时使用此 Skill。
  也用于用户提交补全 Excel 后的迭代补全。
  产出为 Ontology 建模（v2 管线 Phase 2）的输入证据层，不直接产出 Ontology 节点。
provides: [表级语义证据归纳, MD文件生成, 待补充Excel导出, 迭代补全]
depends_on:
  - skill: ontology-modeling
    phases: [Phase 2]
    purpose: 表级语义证据层完成后，衔接进行 Ontology / Mapping / Analytics / AI Routing 构建
---

# 语义层数据归纳 Skill

将原始数据素材归纳为**表级语义证据层**标准 MD 文件，输出待补充 Excel 驱动迭代补全。
本 Skill 产出是 v2 四层架构管线的**第一阶段**，后续需衔接 `ontology-modeling` Skill 完成 Ontology / Mapping / Analytics / AI Routing 的构建。

## 核心铁律

**所有推测必须经用户确认后才写入 MD。未经确认的推测不入 MD。**

- 语义类型、PII等级、域归属、实体归属、表角色——全部是推测，全部需确认
- **高置信度例外**：单表 ≥60% 字段语义类型置信度为"高"时，该表所有高置信度字段的语义类型和 PII 等级可直接写入 MD，标注 `[待确认]`。这些字段在 Excel 中以浅绿底色标记为"仅需复核"，用户仍可修改，但不强制逐格填写
- 业务视图（§5）、路由表——不推断，用户未提供则留空标"待业务提供"
- 违反此铁律 = Skill 失效

---

## Phase 0: 新手引导

检查工作目录下 `data/_progress.json`：
- 文件不存在或 `phase0_completed` 不为 `true` → 展示引导
- 用户说"跳过引导" → 跳过，更新 `_progress.json`

引导内容（对话中展示）：

>  欢迎使用语义层数据归纳！30 秒了解 3 个核心概念：
>
> **1. 业务域（Domain）** = 数据属于哪个业务板块
> 例：user-credit(信贷域) / order(订单域)
>
> **2. 语义类型** = 字段代表什么类型的值
> 例：bill_status → 离散枚举 / bill_amount → 连续数值 / create_time → 时间
>
> **3. 口径（Caliber）** = 同一数据在不同业务场景下的统计规则
> 例："逾期率"在风控口径(排除已核销) vs 财务口径(全量)
>
>  不必现在就精通——每次归纳时我会帮你推测，你只需在 Excel 中打勾确认或修改。
>
> **4. 本阶段在整个管线中的位置**
> 
> 本 Skill 只是 v2 四层架构管线的**第一步**——生成表级语义证据层。完成后的表级 MD 将作为输入，供后续的 Ontology Modeling 阶段进一步提炼为本体模型。简要流程：
> 
> ```
> 原始数据 → 【你在这里：表级语义证据归纳】 → Ontology 建模 → 语义映射 → 分析层构建 → AI Routing
> ```
>
> 输入"开始"或直接给素材 → 进入归纳 / 输入"跳过引导" → 下次不再展示

引导完成后更新 `_progress.json` 中 `phase0_completed: true`。

---

## Phase 1: 解析与结构提取

### 1.1 输入识别

| 格式 | 检测方式 | 解析方法 |
|------|---------|---------|
| `.xlsx` / `.xls` | 文件后缀 | `python -c "import openpyxl; ..."` 读取 |
| `.csv` | 文件后缀 | `python -c "import csv; ..."` 读取，编码自动检测 |
| `.txt` | 文件后缀 | 直接读取文本 |
| 纯文字 | 对话中输入 | LLM 直接解析自然语言描述 |

**CSV/TXT 编码检测顺序**：UTF-8 → GBK → UTF-16 BOM。均失败则提示用户指定编码。

### 1.2 加载已有结构（增量场景）

检查 `data/` 目录：
- 存在 → 加载 `_schema.md`（已有域/实体列表）、所有 `domains/*/README.md` frontmatter、所有 `tables/*.md` frontmatter
- 不存在 → 首次归纳，无已有结构

### 1.3 字段提取

从输入中提取：
- 字段名、数据类型、注释/描述（有则提取）
- 主键识别
- 外键识别（字段名模式匹配）
- 行数估算（有则提取）

### 1.4 冲突检测

对照已有结构，按冲突矩阵（§冲突处理矩阵 参考）检测：
- 域名冲突、实体名冲突、表名冲突、口径名冲突
- 输出冲突列表

### 1.5 输出「已识别摘要」

对话中展示：

```
已识别: {N} 张表
├── {table_1}: {M} 字段，推测实体 {entity}，推测域 {domain}
│   ├── 主键标识: {n} 个
│   ├── 离散枚举: {n} 个
│   ├── 连续数值: {n} 个
│   ├── 时间: {n} 个
│   ├── 外键引用: {n} 个
│   └── 自由文本: {n} 个
├── {table_2}: ...
└── 冲突: {有/无，有则列出}
```

 本阶段不写入任何文件。

---

## Phase 2: 确认

### 2.1 快捷路径（对话开头提示）

用户可直接说：
- **"全部确认"** → 所有推测直接写入 MD，跳过 Excel 确认
- **"全部入 Excel"** → 所有推测入 Excel，Phase 3 仅写入用户明确提供的内容
- **"--auto-confirm"** → 同"全部入 Excel"，适用编排/自动化场景

### 2.2 对话确认（少量关键决策）

以下项目在对话中确认，不进入 Excel：

| 决策 | 处理方式 |
|------|---------|
| 业务域划分与命名 | 展示推测域列表，用户确认或修改 |
| 实体归属与命名 | 展示推测实体列表，用户确认或修改 |
| 口径定义 | 询问是否有风控/财务/监管等特殊口径 |
| 同名冲突裁决 | 按冲突矩阵，强制用户决策 |

### 2.3 Excel 确认（批量推测项）

导出**单 Sheet 按表分页**的 Excel，每个表一个 Sheet。每表 Sheet 结构：

**① 表级决策区（Sheet 顶部，3 行）**：

| 决策项 | 推测值 | 置信度 | ★ 你的决定 |
|--------|--------|:--:|----------|
| 域归属 | {推测域} | 高/中/低 | A)确认 B)改为__ C)不清楚 |
| 实体归属 | {推测实体} | 高/中/低 | A)确认 B)改为__ C)不清楚 |
| 表角色 | P0/P1/P2 | 高/中/低 | A)确认 B)改为__ C)不清楚 |

**② 字段语义表（主体区域，每字段 1 行）**。列设计对齐 MD table.md §2 字段语义表格：

| # | 字段名 | 数据类型 | 语义类型 | 置信度 | PII等级 | 必填 | 当前注释 | ★你的业务含义 | ★枚举值/分段 | ★同义词 | 完备性 | 缺口原因 | 备注 |
|---|--------|---------|---------|:--:|--------|:--:|---------|:----------:|:----------:|:-----:|:---:|--------|----|
| 1 | bill_id | bigint | 主键标识 | 高 | L0 普通 | Y | 账单唯一ID | | | | 已完整 | — | — |

列说明：
- `#`、`字段名`、`数据类型`、`必填`：从输入直接提取，只读背景色
- `语义类型`、`PII等级`：预填推测值，用户可修改（下拉选项）
- `置信度`：推测置信度（高=浅绿底，中=无色，低=浅橙底）
- `当前注释`：输入中已有的注释原文，灰色只读
- `★你的业务含义`：用户填写字段的业务含义（对应 MD §2 `业务含义` 列）
- `★枚举值/分段`：用户填写枚举值或分段区间
- `★同义词`：用户填写该字段的同义词/别名
- `完备性`、`缺口原因`、`备注`：自动计算/生成，只读

**高置信度行处理**：当某表 ≥60% 字段的语义类型置信度为"高"时，该表所有高置信度字段的语义类型和 PII 等级直接写入 MD 并标注 `[待确认]`。Excel 中这些行以浅绿底色标记为"仅需复核"，语义类型和 PII 列保留预填值，用户无需逐格重填。低置信度行仍需用户逐项确认。

---

## Phase 3: 预览 → 写入

### 3.1 展示写入计划

在写入前，对话中展示：

```
 写入计划：
  新建: data/domains/{domain}/tables/{table}.md
  新建/更新: data/domains/{domain}/README.md
  新建/更新: data/_schema.md
  新建: data/_calibers.md（如有口径）
   待补充 Excel: data/supplements/latest-待补充.xlsx
     (同时保存时间戳版本: data/supplements/{timestamp}-待补充.xlsx)
     共 {N} 个 Sheet，每表一个 Sheet
     字段行 {M} 行，其中高置信度复核 {H} 行，待确认 {L} 行

确认写入？(y/n)
```

### 3.2 写入规则

| 信息类别 | 行为 |
|---------|------|
| 用户明确提供（输入中直接给出） |  直接写入 MD |
| 用户已确认的推测（对话确认或 Excel 确认） |  写入 MD |
| 高置信度字段（单表 ≥60% 字段置信度"高"，且语义类型/PII 置信度为"高"） |  写入 MD，标注 `[待确认]` |
| Skill 推测未确认 |  不入 MD，留在 Excel |
| 无法推测的信息 |  留空标"待业务提供" |

### 3.3 完成信号

每次 Phase 3 写入完成后，**强制输出以下 JSON 到对话，同时写入 `data/_result.json`**：

```json
{
  "session": "<timestamp>",
  "status": "completed",
  "files_written": ["<path1>", "<path2>", ...],
  "supplement_excel": "data/supplements/<timestamp>-待补充.xlsx",
  "supplement_excel_stable": "data/supplements/latest-待补充.xlsx",
  "stats": {
    "tables_processed": <N>,
    "fields_total": <N>,
    "fields_complete": <N>,
    "fields_partial": <N>,
    "fields_high_confidence_written": <N>,
    "excel_fields_review": <H>,
    "excel_fields_confirm": <L>
  },
  "next_action": "打开 data/supplements/latest-待补充.xlsx 复核高置信度项或填写待确认项后，重新输入以继续归纳",
  "next_phase": "表级语义证据层已生成。如需构建 Ontology / Mapping / Analytics，请运行 `ontology-modeling` Skill 进入 v2 管线 Phase 2。"
}
```

- `fields_complete`：完备性为"已完整"的字段数
- `fields_partial`：完备性为"待补充"的字段数
- `fields_high_confidence_written`：高置信度直接写入 MD 的字段数
- `excel_fields_review`：Excel 中标记为"仅需复核"的行数
- `excel_fields_confirm`：Excel 中标记为"待确认"的行数
- `next_phase`：明确提示下一阶段操作

---

## Phase 4: 迭代补全

### 4.1 识别补全输入

用户输入为 `.xlsx` 文件 → 检查文件名含"待补充"或内容匹配字段语义表结构（含 `★你的业务含义`、`★枚举值/分段`、`★同义词` 列）→ 识别为补全输入。

### 4.2 自动匹配

- 读取 Excel 各 Sheet 中 `★你的业务含义`、`★枚举值/分段`、`★同义词` 列
- 读取表级决策区中的 `★ 你的决定` 列
- 按 Sheet 名（=表名）+ 字段名匹配到对应 MD 文件的对应位置
- 按决策项类型匹配到 frontmatter 字段

### 4.3 增量更新

- 字段语义列已填 → 更新 MD §2 对应字段的 `业务含义`、枚举定义(§3)、分段规则(§4)、同义词(§8)
- 表级决策已填 → 更新 MD frontmatter 的 `domain`、`entity`、`tags`
- 语义类型/PII 列被修改 → 更新 MD §2 对应字段的 `语义类型`、`PII`
- 完备性自动重新计算
- 只改变更部分，不改动已有其他内容

### 4.4 Excel 合并导出

重新导出待补充 Excel 时：
1. 读取旧 Excel，提取用户已填的行（`★你的业务含义`/`★枚举值/分段`/`★同义词` 列非空，或表级 `★ 你的决定` 列非空）
2. 扫描当前 MD，生成新的字段清单 + 推测清单
3. 合并：旧已填行保留填写内容，新出现的字段行追加
4. 完备性已变为"已完整"且无需用户再填的行 → 仍保留但以绿色标记为"已完成"
5. 导出到 `data/supplements/latest-待补充.xlsx`（覆盖），同时保存时间戳版本

### 4.5 独立提交

各 Sheet（各表）独立可提交，只填了部分表时 Skill 只处理已填表，未填表下次继续出现。同一表内部分字段已填、部分未填同样支持。

---

## Phase 5: LLM 后处理（脚本同步后的语义拆分）

### 5.1 定位

本阶段在 `sync_excel_to_md.py` 完成 Excel→MD 机械同步后执行。脚本负责 **§1~§4、§8** 的结构化字段映射，LLM 负责需要语义理解的内容拆分。

**在 v2 管线中的定位**：Phase 5 是对**表级语义证据层**的语义补全，产出仍然是 `domains/*/tables/*.md` 的补充章节（§5、§7、§10、§11），属于证据层的增强，不替代后续的 Ontology 建模。补全后的表级 MD 将作为 `ontology-modeling` Skill 的输入证据。

### 5.2 分工原则

| 内容 | 负责方 | 原因 |
|------|--------|------|
| §1 基础信息、§2 字段语义、§3 枚举定义、§4 分段规则、§8 同义词 | 脚本 `sync_excel_to_md.py` | 机械映射，无歧义 |
| §5 业务视图、§7 时间语义、§10 指标口径、§11 使用示例 | LLM | 需要语义理解和分类判断 |

### 5.3 LLM 后处理流程

**输入**：用户提供的 SQL 查询 + 已同步的 MD 文件

**Step 1 — 解析 SQL 中的 notes/注释**：
从 SQL 注释和 WHERE/CASE WHEN 条件中提取业务知识点：
- 分区字段和刷新周期（如 `f_p_date='2026-06-03' --取当前T0日期`）
- 状态阈值（如 `forder_state>=350`）
- 过滤条件及其业务原因（如 `fpay_way_desc<>'微信支付'`）
- 指标计算逻辑（如 `count(distinct forder_id)`）
- 单位约定（如 `--单位:分`）

**Step 2 — 语义分类**（LLM 判断每条的归属）：

| 分类 | 写入章节 | 判断标准 | 示例 |
|------|---------|---------|------|
| 时间语义 | §7 | 涉及分区字段、数据时间范围、时区、刷新周期 | `f_p_date 取 T+1`、`数据覆盖 2013 年以来` |
| 业务规则 | §5 | 涉及 WHERE 过滤的业务原因、状态判定的业务含义、数据范围约束 | `剔除微信支付（全款支付，本表关注分期）`、`forder_state>=350 为成功订单` |
| 指标口径 | §10 | 涉及聚合计算逻辑、指标定义 | `count(distinct forder_id)` |
| 使用示例 | §11 | 完整 SQL 查询 | 完整 SELECT 语句 |
| 单位约定 | §5 或 §1 | 金额/数值的单位约定 | `金额单位：分` |

**Step 3 — 写入 MD**：
- §5：以表格形式写入业务规则（规则名 + 说明 + 来源）
- §7：以列表形式写入时间语义（仅时间相关条目）
- §10：以表格形式写入指标口径
- §11：以代码块形式写入 SQL 示例
- §1：补充分区字段和刷新周期信息

### 5.4 后处理检查清单

LLM 完成每张表的后处理时，必须自检：

- [ ] §7 中是否混入了非时间语义的内容（如业务规则、单位约定）？
- [ ] §5 中的业务规则是否标注了来源（SQL WHERE / SQL 注释 / 用户口述）？
- [ ] 分区字段信息是否同时写入了 §1 和 §7？
- [ ] SQL 示例是否完整可读（保留原始注释）？

---

## 衔接：何时触发 Ontology Modeling

本 Skill 产出为**表级语义证据层**，完成 Phase 3（或 Phase 5 后处理）后，应触发 `ontology-modeling` Skill 进入 v2 管线的 Phase 2。

### 触发条件

满足以下任一条件即可触发：
- 用户明确说"继续做 Ontology 建模"
- 用户说"进入下一阶段"
- 表级 MD 证据层已完备（`fields_partial == 0` 或用户确认"不需要再补"）
- 新增表已稳定（连续两轮无新增字段或变更）

### 衔接输入

`ontology-modeling` Skill 需要的输入：
- `data/domains/*/tables/*.md`（本 Skill 的核心产物）
- `data/_ai-routing.md`（如有）
- 用户补充的 SQL 示例和指标口径（如有）

### 衔接边界

| 内容 | 归属本 Skill | 归属 `ontology-modeling` |
|------|------------|------------------------|
| 表级字段语义（§1~§4、§8） | ✅ | ❌ |
| 业务规则 / 时间语义 / 指标口径 / SQL 示例（§5、§7、§10、§11） | ✅（证据层） | ✅（提炼为本体/映射） |
| Entity / State / Event / Case / Observation / Rule 定义 | ❌ | ✅ |
| table-to-ontology / field-to-ontology 映射 | ❌ | ✅ |
| metrics / dimensions / features / derived-views | ❌ | ✅ |
| Registry 编译（ontology_nodes.jsonl 等） | ❌ | ✅ |

**重要**：本 Skill 不负责识别 Ontology 节点，禁止在表级 MD 中写入 Entity/State/Event 等分类推断。

---

## auto-confirm 模式

触发条件：
- 用户输入含 `--auto-confirm`
- 或环境变量 `SEMANTIC_INDUCTION_AUTO=1`

行为：
- Phase 0：跳过引导
- Phase 1：正常执行
- Phase 2：**完全跳过对话确认**
  - 同名冲突自动裁决（见下表）
  - 所有决策项全部入 Excel
  - 高置信度字段（≥60% 规则）仍正常执行直接写入
- Phase 3：写入用户明确提供的信息 + 高置信度字段（标注 `[待确认]`），其余推测项留空不入 MD，仍输出完成信号 JSON + 写入 `data/_result.json`
- Phase 4：正常执行

冲突自动裁决：

| 场景 | 默认行为 |
|------|---------|
| 新域名与已有域同名 | 归入已有 |
| 新实体与已有实体同名 | 归入已有 |
| 新表与已有表同名且同域 | 合并字段（不覆盖） |
| 新口径与已有口径同名 | 改名（追加 `_v2` 后缀） |
| 同名字段语义不同 | 入 Excel 字段语义表，不自动裁决 |

---

## 输出文件格式

### 目录结构

本 Skill 产出位于 v2 四层架构管线的**第一阶段（表级语义证据层）**。核心产物是 `domains/*/tables/*.md`，其他文件均为辅助或兼容用途。

```
{工作目录}/data/
├── _schema.md                          ← 【兼容索引】v2 已降级，不再作为全局权威索引
├── _calibers.md                        ← 口径索引（兼容入口）
├── _business-rules.md                  ← 业务规则汇总（可选）
├── _domain-readme-template.md          ← 域 README 模板
├── _progress.json                      ← 工作流进度
├── _result.json                        ← 本次运行结果摘要
├── domains/                            ← 【核心产物】表级语义证据层
│   └── {domain}/
│       ├── README.md                   ← 域级表目录与路由（指向 Ontology 归属）
│       └── tables/
│           └── {table}.md              ← 单表语义证据（本 Skill 的核心产出）
└── supplements/
    ├── latest-待补充.xlsx              ← 待补充 Excel（稳定别名）
    └── {timestamp}-待补充.xlsx        ← 时间戳版本（归档副本）
```

**v2 架构补充说明**：
- `domains/*/tables/*.md` 是**表级语义证据层**，为 Ontology 建模的输入，不是最终语义层交付物
- `_schema.md` 在 v1 中是全局限引，在 v2 中已降级为兼容索引，Ontology 的权威结构由 `ontology-modeling` 阶段生成
- 域 README (`domains/{domain}/README.md`) 在 v2 中作为表级证据目录，应指向各表对应的 Ontology 节点，不再承担路由表职责

### 表文件（table.md）格式

**Frontmatter（YAML）**：

```yaml
---
table: {逻辑表名，去掉 t_ 前缀}
domain: {主域}
cross_domains: [{关联域列表}]
entity: {实体名}
primary_key: {主键字段名}
source: {物理表路径}
description: {一句话职责描述}
row_count_estimate: {估算行数，有则填否则省略}
default_caliber: standard_view
updated_at: {YYYY-MM-DD}
updated_by: {用户提供的填写人，否则"待确认"}
aliases: [{中文别名}]
tags: [{P0/P1/P2}, {核心表/辅助表/映射表}]
calibers: [{适用口径列表，默认 standard_view}]
changelog:
  - date: {YYYY-MM-DD}
    by: {填写人}
    change: 初始归纳创建
---
```

**正文结构**：

```markdown
# {table_name}（{中文名}）

## 1. 基础信息
| 属性 | 值 |
|------|-----|
| 物理表名 | {source} |
| 主键 | {pk} |
| 所属域 | {主域} |
| 关联域 | {关联域列表，如无则省略此行} |
| ... |

## 2. 字段语义
| # | 字段名 | 数据类型 | 语义类型 | 业务含义 | 必填 | PII | 完备性 | 缺口原因 | 备注 |
|---|--------|---------|---------|---------|------|-----|--------|---------|------|
| 1 | {field} | {type} | {已确认的语义类型，或高置信度值+[待确认]，或留空} | {已确认的含义或"待补充"} | Y/N | {已确认的PII，或高置信度值+[待确认]，或留空} | 已完整/待补充/无 | {如待补充则说明} | - |

## 3. 枚举定义
（用户提供则填表格，否则：*待业务提供*）

## 4. 分段规则
（用户提供则填表格，否则：*待业务提供*）

## 5. ★ 业务视图
（用户提供则填，否则：*待业务提供*）

## 6. 口径适用声明
本表适用的口径（详见 `_calibers.md`）：
| 口径 | 本表行为摘要 | 设计理由 |
|------|------------|---------|
| standard_view | 全量数据，无过滤 | 通用查询 |

## 7. 时间语义
（时间字段在此说明时区和特殊规则）

## 8. 同义词
（用户提供则填，否则：*待业务提供*）

## 9. 使用示例
（后续补全）

## 10. 待补充清单
| 字段 | 当前完备性 | 缺失内容 | 优先级 | 预计完成 |
|------|-----------|---------|--------|---------|
| ... | 待补充 | ... | P0/P1/P2 | — |
```

**§2 完备性取值**（中文）：
- `已完整`：语义类型 + PII等级 + 业务含义 + 枚举/分段（离散枚举/时间字段时）均已确认
- `待补充`：存在未确认项
- `无`：该字段类型不需要业务含义（如纯技术字段，经确认后标记）

### 域摘要（README.md）格式

```yaml
---
domain: {域名}
description: {域描述，含关联域说明}
table_count: {N}
updated_at: {YYYY-MM-DD}
---
```

正文包含：

- **§一 表清单与职责**：本域所有表的基本信息
- **§二 路由表**：跨域数据定位指南（待业务提供）
- **§三 域内表关系**：ASCII 关系图，标注关联域和跨域引用
- **§四 跨域关联表**：本域表被其他域引用、或其他域表与本域共享数据模型的清单。每行含 表名、物理域、关联原因
- **§五 口径适用速查**
- **§六 维护说明**

### 多域归属处理规则

当一张表天然属于多个域（如会员VIP订单既属于 membership 又属于 order）：

1. **主域唯一**：每张表物理存放在一个主域目录下，主域按核心业务归属方判定（谁生产/谁主用）
2. **关联域声明**：在表 MD §1 添加 `关联域` 行，列出所有关联域及原因
3. **双向引用**：
   - 主域 README §三（域内表关系）标注"关联域 xxx：原因"
   - 关联域 README §四（跨域关联表）列出此表及关联原因
4. **不复制 MD**：禁止在多个域目录存放同一表的 MD 副本（违反单一事实源原则）

### 全局规范（_schema.md）格式（v2 兼容索引）

`_schema.md` 在 v2 中已降级为**兼容索引**，不再作为全局权威结构源。v2 的权威结构由 `ontology-modeling` 阶段在 `data/ontology/` 中生成。

如需维护，参考 ontology-research v1.1 的 `_schema.md` 格式，含：业务域表、业务实体表、语义类型表、PII等级表、完备性表。

**注意**：新增域/实体/表时，优先确保 `domains/*/README.md` 和 `domains/*/tables/*.md` 的 frontmatter 准确，`_schema.md` 仅作为向后兼容的汇总索引更新。

### 进度文件（_progress.json）格式

```json
{
  "induction_count": 1,
  "last_induction": "2026-06-12T17:00:00",
  "last_checkup": null,
  "domains": ["user-credit"],
  "entities": ["loan"],
  "pending_supplements": "data/supplements/latest-待补充.xlsx",
  "phase0_completed": false
}
```

### 结果文件（_result.json）格式

```json
{
  "session": "20260612-170000",
  "status": "completed",
  "files_written": ["data/domains/user-credit/tables/loan_bill.md"],
  "supplement_excel": "data/supplements/20260612-170000-待补充.xlsx",
  "supplement_excel_stable": "data/supplements/latest-待补充.xlsx",
  "stats": {
    "tables_processed": 1,
    "fields_total": 15,
    "fields_complete": 8,
    "fields_partial": 7,
    "fields_high_confidence_written": 10,
    "excel_fields_review": 10,
    "excel_fields_confirm": 5
  },
  "next_action": "打开 data/supplements/latest-待补充.xlsx 复核高置信度项或填写待确认项后，重新输入以继续归纳"
}
```

---

## Excel 导出

### 单 Sheet 按表分页结构

每个表一个 Sheet，Sheet 名 = 表名。

**① 填写指南**（首个 Sheet）：
列含义说明、枚举值定义、颜色标记含义、表级决策说明、业务含义与同义词的区别

**② 表级决策区**（每个数据 Sheet 顶部，第 1-6 行）：
- 行 1：标题行 "表级决策 — {原始来源}（逻辑名: {表名}）"（合并单元格，加粗）
- 行 2：列头 `| 决策项 | 推测值 | 置信度 | 你的决定 |`
- 行 3-6：原始来源(库名.表名) / 域归属 / 实体归属 / 表角色 各一行，置信度高=浅绿底，低=浅橙底
- 行 3-6 第4列：自由文本。写"确认"表示接受推测值；写"改为xxx"表示覆盖；写"字典待补充"表示暂时不确定

**③ 字段语义表**（表级决策区下方，空一行后开始）：
- 行 8：列头行（加粗，蓝底白字；必填列黄色列头 `#FFF2CC`）
- 行 9+：每字段一行

列头（与 MD §2 对齐）：
```
| # | 字段名 | 数据类型 | 语义类型 | 置信度 | PII等级 | 原表非空约束 | 当前注释 | [必填]业务含义 | [必填]枚举值/分段 | 同义词/别名 | 备注 |
```

列属性：
- `语义类型`：下拉选项（主键标识 / 外键引用 / 离散枚举 / 连续数值 / 时间 / 自由文本），预填推测值
- `PII等级`：下拉选项（L0 普通 / L1 业务敏感 / L2 弱PII / L3 强PII），预填推测值
- `置信度`：只读，高=浅绿底，中=无色，低=浅橙底
- `原表非空约束`：只读，Y=原表不允许空，N=原表允许为空
- `[必填]业务含义`、`[必填]枚举值/分段`：黄色列头，用户必填。白底（不覆盖行底色）
- `[必填]枚举值/分段` 特殊标记：
  - 正常填写：`1=男,2=女` 或 `0-100=低,100-300=中`
  - 值过多：`值过多见{字典表名}`
  - 找不到字典：`字典待补充`
- `同义词/别名`：用户填写区，白底
- `备注`：用户自由填写区。可写 `[P0]`/`[P1]`/`[P2]` 标记优先级
- 行底色反映完备性（绿=已完整 / 橙=待补充 / 灰=无）
- 高置信度复核行：`语义类型` 和 `PII等级` 以浅绿底色标记（表示已写入 MD `[待确认]`，用户仅需复核）

### 调用脚本

```bash
python .claude/skills/semantic-induction/scripts/export_excel.py '<json_args>'
```

JSON 参数结构（v3.2 单 Sheet 按表分页）：

```json
{
  "tables": [
    {
      "name": "loan_bill",
      "domain": "域名",
      "entity": "实体名",
      "table_role": "P0 核心表",
      "table_role_confidence": "高",
      "table_decisions": [
        {"item": "原始来源(库名.表名)", "inferred": "lx_dwd.dwd_usr_all_user_flag_df", "confidence": "高", "user_decision": ""},
        {"item": "域归属", "inferred": "user-credit", "confidence": "高", "user_decision": ""},
        {"item": "实体归属", "inferred": "loan", "confidence": "高", "user_decision": ""},
        {"item": "表角色", "inferred": "P0 核心表", "confidence": "高", "user_decision": ""}
      ],
      "fields": [
        {
          "seq": 1,
          "name": "bill_id",
          "type": "bigint",
          "semantic_type": "主键标识",
          "semantic_confidence": "高",
          "pii": "L0 普通",
          "pii_confidence": "高",
          "required": "Y",
          "comment": "账单唯一ID",
          "business_meaning": "",
          "enum_values": "",
          "synonyms": "",
          "remark": "",
          "high_confidence_review": true
        }
      ]
    }
  ],
  "merge_with": "data/supplements/latest-待补充.xlsx",
  "output_stable": "data/supplements/latest-待补充.xlsx"
}
```
> 注：`tables` 为数组格式（canonical）。`normalize_input()` 同时兼容旧版字典格式。

- `table_decisions`：表级决策区四行（原始来源(库名.表名)、域归属、实体归属、表角色）
- `fields`：字段语义表，每字段一行。列顺序对齐 MD §2
- `high_confidence_review`：`true` 表示该行属高置信度复核（浅绿底色，语义类型/PII 已写入 MD `[待确认]`），用户无需逐格重填
- `merge_with`：可选。指向旧 Excel 文件路径。提供时，脚本读取旧文件中已填的行，与新数据合并后导出
- 输出：
  - 稳定别名：`data/supplements/latest-待补充.xlsx`（始终指向最新导出，覆盖旧文件但内容已合并）
  - 时间戳版本：`data/supplements/{YYYYMMDD-HHmmss}-待补充.xlsx`（归档副本）
  - stdout 输出稳定别名路径

### 降级

openpyxl 不可用时，降级输出：
- 每表一个 CSV 文件：`data/supplements/{ts}-{table_name}-字段语义.csv`
- 额外一个表级决策汇总 CSV：`data/supplements/{ts}-表级决策.csv`

并提示用户安装 openpyxl：`pip install openpyxl`

---

## 推测规则

**推测规则详见 `scripts/inference_rules.json`，可通过修改该文件扩展规则而无需改动 SKILL.md。**

推测规则配置文件结构：

```
.claude/skills/semantic-induction/scripts/
├── export_excel.py
└── inference_rules.json    # 语义类型/PII/表角色 推测规则配置
```

`inference_rules.json` 包含三类规则：
- `semantic_type`：字段名模式 → 语义类型映射（主键标识/外键引用/离散枚举/连续数值/时间/自由文本）
- `pii_level`：字段名模式 → PII 等级映射（L0 普通/L1 业务敏感/L2 弱PII/L3 强PII）
- `table_role`：表特征 → 表角色映射（P0 核心表/P1 辅助表/P2 映射表）

每条规则含 `pattern`（匹配模式）、`condition`（附加条件，如 is_primary_key）、`infer`（推测值）、`confidence`（置信度：高/中/低）。

**这些规则仅用于生成 Excel 中的推测值，不作为自动写入 MD 的依据**（高置信度 ≥60% 规则除外，见核心铁律）。所有推测基于字段名模式匹配，属于启发式规则，非确定性算法。

---

## 冲突处理矩阵

| 场景 | 行为 | auto-confirm 默认 |
|------|------|------------------|
| 新域名与已有域同名 |  不允许，强制选：改名 or 归入已有 | 归入已有 |
| 新实体与已有实体同名 |  不允许，同上 | 归入已有 |
| 新表与已有表同名且同域 |  A)覆盖 B)合并字段 C)改名 | B) 合并字段 |
| 新表与已有表同名不同域 | 允许，弱提醒 | 允许 |
| 新口径与已有口径同名 |  不允许，强制改名 | 追加 _v2 后缀 |
| 同名字段语义不同 |  标记冲突，人工裁决 | 入 Excel 字段语义表 |

---

## 边界场景

| 场景 | 处理 |
|------|------|
| 输入 Excel 已有枚举值/分段 | 提取为用户明确提供 → 直接写入 MD |
| 字段注释无意义（"备注""其他"） | 标记 待补充，缺口原因="字段注释无业务含义"，入 Excel `★你的业务含义` 列待填写 |
| 两张表同名字段含义相同 | 各自独立定义 |
| 补全内容与已有 MD 冲突 | 冲突报告，用户裁决 |
| 已写过的表新增字段 | diff → 只追加新字段到 §2 |
| 纯文字输入 | LLM 解析，**所有产出入推测项** |
| 只填了部分表的 Excel Sheet | 只更新已填表对应的 MD，未填表下次继续出现 |
| 同一表只填了部分字段 | 只更新已填字段，未填字段保留在下次导出中 |
| "全部确认" | 所有推测直接写入 MD |
| "全部入 Excel" | 所有推测入 Excel，仅写入用户明确内容 + 高置信度字段 |
| CSV 编码不是 UTF-8 | 自动尝试 UTF-8 → GBK → UTF-16 BOM |
| openpyxl 不可用 | 降级为每表一个 CSV，提示安装 |
| 用户中断后重新开始 | 读 `_progress.json` 恢复上下文 |

---

## _schema.md 体检

触发条件（满足任一）：
- 累计归纳 ≥ 5 次
- 用户说"检查一下"/"体检"
- 检测到表文件被删除或重命名

体检逻辑：
1. 扫描 `domains/*/README.md` → 存活域集合
2. 扫描 `domains/*/tables/*.md` → 存活实体集合
3. 与 `_schema.md` diff
4. 输出体检报告（一致 / 孤儿引用 / 冲突）
5. 孤儿引用标记但**不自动删除**，用户确认后清理

---

## 术语对照表

本 Skill 面向用户的所有界面（对话、Excel 列名、MD 文件取值）统一使用中文术语：

| 英文原值 | 中文术语 | 使用场景 |
|---------|---------|---------|
| domain | 业务域 | 所有界面 |
| entity | 业务实体 | 所有界面 |
| discrete | 离散枚举 | 语义类型取值 |
| continuous | 连续数值 | 语义类型取值 |
| temporal | 时间 | 语义类型取值 |
| identifier | 主键标识 | 语义类型取值 |
| foreign_key | 外键引用 | 语义类型取值 |
| free_text | 自由文本 | 语义类型取值 |
| complete | 已完整 | 完备性取值 |
| partial | 待补充 | 完备性取值 |
| none | 无 | 完备性取值（无需业务含义） |
| confidence | 置信度 | Excel 列名 |
| caliber | 口径 | 所有界面 |
| P0/P1/P2 | P0 核心表 / P1 辅助表 / P2 映射表 / P2 归档/临时表 | 表角色取值 |
| L0/L1/L2/L3 | L0 普通 / L1 业务敏感 / L2 弱PII / L3 强PII | PII 等级取值 |

---

## 技术约束

- Python 脚本统一使用 `pathlib.Path` 处理路径（跨平台兼容）
- 所有文件读写通过 Write/Read/Bash 工具
- 工作目录为当前会话的工作目录
- 输出目录 `data/` 在工作目录下
- Excel 导出脚本位于 `.claude/skills/semantic-induction/scripts/export_excel.py`
- 推测规则配置位于 `.claude/skills/semantic-induction/scripts/inference_rules.json`
- 完成信号必须同时输出到对话和写入 `data/_result.json`
- Excel 稳定别名 `data/supplements/latest-待补充.xlsx` 始终指向最新导出
