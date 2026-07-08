# Event: CollectionCallEvent 催收通话事件

> id: `ont.event.collection_call`
> type: `Event`
> actor: `ont.entity.user`
> status: `draft_from_existing_md`

## 定义

针对用户或资产发起的一次催收通话事件，包含拨打、接听、挂断、坐席、通话时长、催收案件状态等信息。

## 关键语义

| 语义 | 字段示例 | 说明 |
|---|---|---|
| 通话 ID | `fcall_id`, `frecord_id`, `fcall_record_seq` | 通话/录音记录标识 |
| 用户 ID | `fuid` | 用户唯一 ID |
| 坐席/催员 | `fagent_ch`, `fagent_us`, `fworker_id`, `fmid` | 坐席与催员信息 |
| 资产 | `fasset_id`, `fasset_name` | 关联资产 |
| 通话时间 | `fcall_time`, `fcall_hangup_time` | 拨打与挂断时间 |
| 接听状态 | `fanswer_status` | 接通/未接通 |
| 通话时长 | `fduration`, `fring_time` | 通话与振铃时长 |
| 催收状态 | `fcollection_case_status` | 催收案件状态 |
| 逾期天数 | `foverdue_day` | 通话时逾期天数 |

## 观测结果

| 关系 | 目标 |
|---|---|
| `has_observation` | `ont.observation.call_insight` |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 催收通话记录表 |
| 物理表 | `lx_dwd.dwd_col_rsk_cdr_sync_common_record_df` |
| 证据文件 | `data/domains/risk-control/tables/催收通话记录表.md` |

