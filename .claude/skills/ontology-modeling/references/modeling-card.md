# Ontology Modeling 判定卡

## 类型判定矩阵

| 问题 | 是 | 倾向类型 |
|---|---|---|
| 是否长期存在，可跨多张表追踪？ | 是 | Entity |
| 是否描述某主体当前/某日/某周期的属性？ | 是 | State |
| 是否有明确发生时间，表示一次行为？ | 是 | Event |
| 是否有创建、处理、完结、责任人、状态流转？ | 是 | Case |
| 是否是对文本/语音/图像/事件的识别打标？ | 是 | Observation |
| 是否是判定、过滤、单位换算、口径约束？ | 是 | Rule |

## 表模式线索

| 表特征 | 倾向类型 |
|---|---|
| `fuid` + 大量标签/额度/画像 + 分区日期 | State |
| `order_id` + create/pay/deal/close time + amount/status | Event |
| `ticket_id` + create/new/contact/final time + status/result | Case |
| `call_id` + call_time/duration/agent/hangup | Event |
| `text/emotion/intent/asr/score` | Observation |
| `level/segment/risk/status` + snapshot date | State |

## Entity 识别规则

优先认定为 Entity：

- 用户
- 商户/供应商
- 产品/SKU
- 资产/账户

谨慎认定为 Entity：

- 订单：大多数分析场景中是 Event；只有需要长期跟踪订单生命周期对象时才建 Entity。
- 工单：通常是 Case。
- 账单：通常是 State 或账期对象；是否 Entity 需看是否有稳定账单 ID 和生命周期。

## 关系命名

使用业务谓词：

- User `has_state` RiskLevelState
- User `places` EcommerceOrderEvent
- User `receives` CollectionCallEvent
- ComplaintCase `relates_to` EcommerceOrderEvent
- CollectionCallEvent `has_observation` CallInsightObservation

避免：

- `join_by_fuid`
- `left_join`
- `has_table`

这些放到 mapping / registry。

## 状态标记

| 状态 | 含义 |
|---|---|
| `draft_from_existing_md` | 从已有文档抽取，待业务复核 |
| `confirmed` | 业务已确认 |
| `deprecated` | 已废弃 |
| `conflict` | 存在冲突，不能作为权威事实 |

