# Domain 定义与命名空间规范

> 版本: v1.0
> 最后更新: 2026-07-06
> 适用范围: 语义层数据资产命名空间管理

---

## 1. 概述

本文档是语义层项目中所有 Domain（业务域）的**权威定义**，规定了每个 Domain 的职责边界、命名规范和归属原则。所有表（Table）、规则（Rule）、指标（Metric）和本体（Ontology）的命名空间划分必须以本文档为准。

---

## 2. Domain 定义

### 2.1 Domain 列表

| Domain | 全称 | 职责边界 | 典型表 |
|--------|------|----------|--------|
| `eco` | 电商 | 电商业务相关：电商订单、礼品卡、超市卡、电商用户标签等 | `table.eco.order_detail`, `table.eco.giftcard_order` |
| `ord` | 订单 | 通用订单（跨业务线）：不特定于电商的通用订单属性、状态、金额等 | `table.ord.order_wide` |
| `usr` | 用户 | 用户画像、标签、维度、基础信息 | `table.usr.user_detail`, `table.usr.user_basic_tags` |
| `rsk` | 风控 | 投诉、催收、风险分层、通话识别等 | `table.rsk.risk_bill`, `table.rsk.user_risk_level` |
| `crd` | 授信 | 额度、授信事件、提额 | `table.crd.credit_limit`, `table.crd.credit_raise_event` |
| `bli` | 账单 | 还款、账单、逾期、本金剩余 | `table.bli.bill_backtrack`, `table.bli.bill_repay_detail` |
| `mb` | 会员 | VIP、会员历史、会员订单、会员费 | `table.mb.vip_history_purchase`, `table.mb.vip_order_detail` |

### 2.2 Domain 职责详解

#### `eco` — 电商（E-Commerce）

**核心职责**：电商业务场景下的数据资产

**包含范围**：
- 电商订单（`table.eco.order_detail`）
- 礼品卡订单（`table.eco.giftcard_order`）
- 礼品卡购买（`table.eco.giftcard_purchase`）
- 电商场景（`table.eco.order_scene`）
- 电商用户标签（`table.eco.user_label`）

**不包含**：
- 通用订单属性（归属 `ord`）
- 会员订单（归属 `mb`）

#### `ord` — 订单（Order）

**核心职责**：通用订单概念，跨业务线的订单公共属性

**包含范围**：
- 订单宽表（`table.ord.order_wide`）：整合各业务线订单的通用字段
- 通用订单规则：如交易成功判定、剔除测试单等

**特点**：
- `ord` 是**通用域**，可以引用 `eco`、`mb` 等具体业务域的表
- 通用订单规则（如 `rule.ord.order_trade_success`）适用于所有订单，不限于电商

#### `usr` — 用户（User）

**核心职责**：用户主体相关的数据资产

**包含范围**：
- 用户基础信息（`table.usr.user_detail`）
- 用户标签（`table.usr.user_basic_tags`）
- 用户维度评分（`table.usr.user_dimension_score`）
- 快速贷款（`table.usr.quick_loan`）

#### `rsk` — 风控（Risk）

**核心职责**：风险控制、催收、投诉相关数据

**包含范围**：
- 风险账单（`table.rsk.risk_bill`）
- 用户风险等级（`table.rsk.user_risk_level`）
- 投诉记录（`table.rsk.external_complaint`, `table.rsk.internal_complaint`）
- 催收通话（`table.rsk.collection_call`）
- 通话转录（`table.rsk.call_transcription`）
- 订单逾期（`table.rsk.order_overdue`）

#### `crd` — 授信（Credit）

**核心职责**：授信额度、提额事件

**包含范围**：
- 信用额度（`table.crd.credit_limit`）
- 提额事件（`table.crd.credit_raise_event`）

#### `bli` — 账单（Billing）

**核心职责**：还款、账单、逾期、本金

**包含范围**：
- 账单回溯（`table.bli.bill_backtrack`）
- 还款明细（`table.bli.bill_repay_detail`）
- 订单还款余额（`table.bli.order_repay_balance`）
- 用户账单（`table.bli.user_bill`）

#### `mb` — 会员（Membership）

**核心职责**：VIP、会员历史、会员订单

**包含范围**：
- VIP 历史购买（`table.mb.vip_history_purchase`）
- VIP 订单明细（`table.mb.vip_order_detail`）

---

## 3. 命名规范

### 3.1 表（Table）

```
table.{domain}.{entity_name}
```

**示例**：
- `table.eco.order_detail` — 电商订单详情表
- `table.ord.order_wide` — 订单宽表
- `table.usr.user_detail` — 用户详情表

### 3.2 规则（Rule）

```
rule.{domain}.{rule_name}
```

**示例**：
- `rule.ord.order_trade_success` — 订单交易成功判定
- `rule.ord.exclude_test_order` — 剔除测试单
- `rule.eco.giftcard_purchase_success` — 礼品卡购买成功

### 3.3 指标（Metric）

```
metric.{name}
或
metric.{domain}.{name}
```

**说明**：
- 通用指标（跨域）使用 `metric.{name}` 格式
- 特定域指标使用 `metric.{domain}.{name}` 格式

**示例**：
- `metric.成交总金额` — 跨域通用指标
- `metric.eco.超市卡购买次数` — 电商域特定指标

### 3.4 本体（Ontology）

```
ont.{type}.{name}
```

**type 取值**：
- `entity` — 实体
- `state` — 状态
- `event` — 事件
- `case` — 案件

**示例**：
- `ont.entity.order` — 订单实体
- `ont.state.order_state` — 订单状态
- `ont.event.ecommerce_order` — 电商订单事件

---

## 4. 归属原则

### 4.1 通用归属原则

1. **主域优先**：按业务归属的核心域确定命名空间
2. **通用域兜底**：跨业务线的通用属性归属到通用域（如 `ord`）
3. **避免重复**：同一概念不在多个域中重复定义

### 4.2 跨域兼容规则

| 规则 | 说明 |
|------|------|
| `ord` 可引用 `eco` | 通用订单域可以引用电商订单表（如 `table.eco.order_detail`） |
| `ord` 可引用 `mb` | 通用订单域可以引用会员订单表 |
| 其他域**不可**跨域引用 | 除非有明确的业务理由并通过评审 |

### 4.3 Metric 跨域引用

Metric 是**跨域概念**，可以：
- 关联任意 Domain 的 Table
- 引用任意 Domain 的 Rule
- 但必须保证引用的 Rule 与 Table 在业务逻辑上一致

**示例**：
```yaml
# metric.成交总金额 — 跨域指标
id: metric.成交总金额
table_id: table.ord.order_wide          # 通用订单表
ontology_id: ont.entity.order           # 订单实体
rule_ids:
  - rule.ord.order_trade_success        # 通用订单规则
  - rule.ord.exclude_test_order         # 通用订单规则
```

---

## 5. 与 data/domains/ 目录的映射

| config Domain | data/domains/ 目录 | 说明 |
|---------------|-------------------|------|
| `eco` | `data/domains/order/`（电商订单部分） | 电商相关表证据 |
| `ord` | `data/domains/order/`（通用订单部分） | 通用订单表证据 |
| `usr` | `data/domains/user-credit/`（用户部分） | 用户画像表证据 |
| `crd` | `data/domains/user-credit/`（授信部分） | 授信表证据 |
| `bli` | `data/domains/user-credit/`（账单部分） | 账单表证据 |
| `rsk` | `data/domains/risk-control/` | 风控表证据 |
| `mb` | `data/domains/membership/` | 会员表证据 |

**注意**：`data/domains/` 目录使用**长名称**（如 `user-credit`），而 config 文件使用**短代码**（如 `usr` / `crd` / `bli`）。两者的映射关系如上表所示。

---

## 6. 变更历史

| 版本 | 日期 | 变更内容 | 作者 |
|------|------|----------|------|
| v1.0 | 2026-07-06 | 初始版本：定义7个 Domain 的职责边界、命名规范和归属原则 | system |

---

> 本规范是活文档，随业务发展持续更新。新增 Domain 或修改现有 Domain 职责需经架构评审。
