# State: UserProfileState 用户画像状态

> id: `ont.state.user_profile_snapshot`
> type: `State`
> subject: `ont.entity.user`
> status: `draft_from_existing_md`

## 定义

用户在某个数据日期上的基础画像、授信、额度、职业、资产、收入等状态快照。

## 关键属性组

| 属性组 | 字段示例 | 说明 |
|---|---|---|
| 基础身份 | `fage`, `fsex`, `fdomicile_provice`, `fdomicile_city`, `fdomicile_area` | 年龄、性别、籍贯 |
| 获客渠道 | `fgroup_first_name_new`, `fgroup_second_name_new`, `fgroup_three_name_new` | 获客渠道层级 |
| 授信状态 | `fpocket_auth_time_first`, `fec_auth_time`, `fcash_auth_time` | 首次/专项/取现授信时间 |
| 额度状态 | `fusable_credit`, `fec_credit_limit`, `fpocket_credit_limit`, `fcredit_limit` | 可用额度、总授信额度等 |
| 用户标签 | `fuser_type_desc`, `fuser_new_tag`, `fuser_tag`, `ffkstudent_flag` | 职业、新老客、学生等标签 |
| 资产收入 | `fhouse_flag`, `fcar_flag`, `fhas_child`, `fxf_income_grp`, `fjy_income_grp` | 房车孩、消费/经营收入 |

## 时间语义

| 时间字段 | 语义 |
|---|---|
| `f_p_date` | 分区日期，T+1 数据快照 |
| `fetl_time` | ETL 更新时间 |

## 来源映射

| 来源 | 值 |
|---|---|
| 逻辑表 | 用户基础信息标签宽表 |
| 物理表 | `lx_dwd.dwd_usr_all_user_flag_df` |
| 证据文件 | `data/domains/user-credit/tables/用户基础信息标签宽表.md` |
