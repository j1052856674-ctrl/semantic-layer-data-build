# Observation: CallInsightObservation 通话识别结果

> id: `ont.observation.call_insight`
> type: `Observation`
> observed_event: `ont.event.collection_call`
> status: `draft_from_existing_md`

## 定义

对客服/催收通话内容进行 ASR、意图、情绪、关键词等识别后的观测结果。

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 客服催收通话内容识别结果表 |
| 物理表 | `lx_dwd.dwd_col_all_collector_trans_result_df` |
| 证据文件 | `data/domains/risk-control/tables/客服催收通话内容识别结果表.md` |

## 待补充

- 需要进一步读取和确认字段，将识别结果拆成 `asr_text`、`intent`、`emotion`、`keyword`、`confidence` 等标准属性。

