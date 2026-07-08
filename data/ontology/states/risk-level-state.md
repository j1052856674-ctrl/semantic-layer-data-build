# State: RiskLevelState 用户风险分层状态

> id: `ont.state.risk_level`
> type: `State`
> subject: `ont.entity.user`
> status: `draft_from_existing_md`

## 定义

用户在某个日期上的风险分层和业务分类状态。

## 属性

| 属性 | 字段 | 说明 |
|---|---|---|
| 风险分层 | `cust_prime_level` | 用户风险分层 |
| 业务分类 | `fuser_business_type` | 用户业务分类 |

## 时间语义

| 时间字段 | 语义 |
|---|---|
| `f_p_date` | 分区日期 |
| `fetl_time` | 更新时间 |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 用户风险分层表 |
| 物理表 | `dp_fk_mart.all_user_risk_level_df` |
| 证据文件 | `data/domains/risk-control/tables/用户风险分层表.md` |

