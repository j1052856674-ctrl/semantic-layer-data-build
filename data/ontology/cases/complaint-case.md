# Case: ComplaintCase 投诉工单

> id: `ont.case.complaint`
> type: `Case`
> subject: `ont.entity.user`
> status: `draft_from_existing_md`

## 定义

用户投诉相关的工单案例，包含创建、分类、处理、联系、和解、完结等生命周期信息。

## 子类型

| 子类型 | 节点 | 证据表 |
|---|---|---|
| 外部投诉 | `ont.case.complaint.external` | 外部投诉工单表 |
| 内部投诉 | `ont.case.complaint.internal` | 内部投诉工单表 |

## 关键语义

| 语义 | 字段示例 | 说明 |
|---|---|---|
| 工单 ID | `fticket_id` | 工单号 |
| 用户 ID | `fuid` | 用户唯一 ID |
| 订单 ID | `forder_id` | 关联订单 |
| 投诉分类 | `flevel_1` ~ `flevel_8`, `fcate_level_1` ~ `fcate_level_4` | 投诉分类路径 |
| 投诉渠道 | `ftousu_channel_reb`, `fchannel_group` | 投诉渠道 |
| 案件类型 | `fcase_type_reb`, `fnew_case_type` | 案件类型 |
| 严重程度 | `fseverity_reb` | 严重程度 |
| 工单状态 | `fticket_status` | 处理/完结状态 |
| 和解状态 | `fis_hj`, `fhj_final` | 是否和解 |
| 处理结果 | `fprocess_result` | 工单处理结果 |

## 生命周期时间

| 时间字段 | 语义 |
|---|---|
| `fcreate_time` | 创建时间 |
| `fnew_time` | 最新处理时间 |
| `ffirst_contact_time` | 首次联系时间 |
| `ffinal_contact_time` | 末次联系时间 |
| `fetl_time` | ETL 时间 |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 外部投诉工单表、内部投诉工单表 |
| 物理表 | `dp_fk_mart.t_newticket_external_all`, `dp_fk_mart.t_newticket_isr_all` |
| 证据文件 | `data/domains/risk-control/tables/外部投诉工单表.md`, `data/domains/risk-control/tables/内部投诉工单表.md` |

