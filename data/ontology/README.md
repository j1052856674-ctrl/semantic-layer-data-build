# Ontology 语义本体层

> 版本: v2.0
> 最后更新: 2026-06-17
> 状态: draft_pending_business_review

## 一、定位

Ontology 层定义业务世界里的稳定对象、状态快照、事件、案件、观测结果和规则。

本项目当前的输入多数不是原始流水，而是已经加工过的主键宽表、日快照表和分析明细表。因此 v2 建模不再简单按表名判断 Entity/Event/State，而是先判断表粒度和主键对象，再把字段拆到语义切面。

Ontology 回答：

- 业务世界里有哪些可识别对象？
- 一张加工表的一行代表什么？
- 字段描述的是主对象本身，还是关联对象、快照、规则或分析切片？
- 哪些对象有独立 ID 和生命周期，值得升级为独立 Entity？
- 哪些规则让状态、分类、指标口径成立？

Ontology 不直接回答：

- 指标怎么聚合。
- SQL 怎么写。
- 每个分析特征是否需要物理落表。

这些分别放在 `data/analytics/`、`data/mappings/` 和 `data/semantic-registry/`。

## 二、v2 建模原则

1. 表是证据容器，不是本体本身。
2. 加工后的主键宽表优先按“表粒度主对象”建模：一行一个用户就先识别 User，一行一个订单就先识别 Order，一行一个用户-订单-日期就先识别 Snapshot。
3. 宽表字段多不等于本体节点多。字段先归入主对象的语义切面，只有存在独立 ID、独立生命周期、独立明细表时，才升级为独立 Entity/Event/Case。
4. 订单有稳定 `order_id` 时，订单应建为业务对象 `Order`；下单、支付、成交、关单等是订单生命周期节点或状态机含义，不再把订单宽表整体归为 Event。
5. 账单已有稳定账单号 `frepay_id`，来源表为 `dp_fk_mart.fkfx_repay_detail`，可建为 `RepaymentBill`；但 `dp_fk_mart.fkfx_order_backtrack_day` 仍是订单还款状态日快照，不等于单个账单明细。
6. 风控宽表里的风险产品、RR 等级、可信环境等字段，多数是下单时或观察日的风控快照，不是订单的永久核心属性。
7. 指标、维度、特征、衍生视图不进入 Ontology 核心层，放入 `data/analytics/`。
8. 所有从现有 MD 推断出的判断默认是 `draft_pending_business_review`，业务复核后才能升级为 `confirmed`。

## 三、对象类型

| 类型 | 中文 | 定义 | 本项目例子 |
|---|---|---|---|
| Entity | 实体 / 业务对象 | 有稳定 ID、可被长期追踪和反复引用的对象 | User、Order、RepaymentBill、ProductOffering、Merchant |
| State / Snapshot | 状态 / 快照 | 某个对象在某个时间点、观察日或加工口径下的状态 | OrderState、OrderRepaymentSnapshot、UserProfileSnapshot、RiskLevelState |
| Event | 事件 | 真实发生的动作、流水或生命周期节点 | CollectionCallEvent、OrderLifecycleEvent、RepaymentEvent |
| Case | 案件 / 工单 | 围绕问题或请求创建，有处理和关闭过程 | ComplaintCase、CollectionCase |
| Observation | 观测 / 识别结果 | 模型、规则或人工对事件/文本/行为的识别结果 | CallInsightObservation、RiskDecisionSnapshot |
| Rule | 规则 | 分类、过滤、状态判定、单位换算、口径约束 | 成功订单判定、金额单位换算、产品分类规则 |

## 四、标准表归属流程

每张表先填一张表到 Ontology 归属卡：

1. 确认表粒度：一行代表用户、订单、账单、工单、通话，还是用户-订单-日期快照。
2. 确认主键/准主键：是否有稳定业务 ID，是否有快照日期。
3. 确认主 Ontology 节点：Entity、State/Snapshot、Event、Case、Observation 或 Analytical View。
4. 拆字段语义切面：identity、lifecycle、state、amount、classification、product、risk_snapshot、repayment、payment、merchant、environment、technical_metadata 等。
5. 抽取规则：成功、有效、剔除、分类、单位换算等规则进入 Rule。
6. 标注 Analytics 候选：维度、指标、特征、衍生视图只作为候选，不写进 Ontology 核心节点。

模板见 `data/ontology/_table-ontology-template.md`，具体表卡见 `data/mappings/table-cards/`。

## 五、当前文件

| 路径 | 内容 |
|---|---|
| `ontology-model.md` | v2 业务本体总图 |
| `entities/` | 稳定业务对象：User、Order、RepaymentBill、ProductOffering、Merchant |
| `states/` | 状态/快照：OrderState、OrderRepaymentSnapshot、UserProfileSnapshot、RiskLevelState、MembershipState |
| `events/` | 事件和生命周期节点：OrderLifecycleEvent、CollectionCallEvent 等 |
| `cases/` | 工单/案件模型 |
| `observations/` | 识别/观测结果 |
| `rules/` | 业务规则、分类规则、口径规则 |

