# Pending Tables 待补充表台账

> 版本: v1.0
> 最后更新: 2026-06-25
> 用途: 记录 SQL 模板中涉及但 schema_json 中缺失 JSON Schema 的表，以及需要后续确认物理实例映射的表。

## 待补充表清单

| 序号 | 物理表名 | 所属域 | 字段数 | 缺失原因 | 优先级 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| 1 | `lx_dim.dim_usr_all_user_credit_df` | user-credit | 6 | schema_json 无对应 JSON | P2 | 待补充 | 用户信贷账户日快照候选来源 |
| 2 | `lx_dim.dim_usr_all_user_credit_limit_df` | user-credit | 8 | schema_json 无对应 JSON | P2 | 待补充 | 用户授信额度日快照候选来源 |
| 3 | `lx_dws.dws_cash_vip_order_detail` | membership | 26 | schema_json 无对应 JSON，疑似同 `dws_txn_all_cash_vip_order_detail_di` | P1 | 待确认 | 需确认与 `dws_txn_all_cash_vip_order_detail_di` 是否为同一逻辑表 |
| 4 | `lx_dws.dws_clk_fql_user_behavior_page_path_business_di` | user-credit | 8 | schema_json 无对应 JSON | P2 | 待补充 | 用户行为路径分析候选来源 |

## 已知映射关系（待确认）

| 逻辑表 | 已有物理实例 | 疑似对应物理实例 | 关系 | 确认人 | 确认时间 |
|---|---|---|---|---|---|
| 会员VIP订单明细表 | `lx_dws.dws_txn_all_cash_vip_order_detail_di` | `lx_dws.dws_cash_vip_order_detail` | 疑似同一表的不同命名 | 待确认 | - |

## 补充来源

- 序号 1-2 来源：`atomic-layer/recommended-atomic-table-list-20260624.md`
- 序号 3 来源：SQL 模板用户画像查询
- 序号 4 来源：SQL 模板用户画像查询

## 新发现待处理表（Ontology 节点细化过程中）

| 序号 | 物理表名 | 逻辑表名 | 所属域 | 字段数 | 待办事项 | 优先级 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|---|
| 5 | `dp_jckx_mart.jsjq_wide_order_id` | 极速借钱宽表 | order | 11 | 创建 table-card，添加 runtime scenario profile | P2 | 待处理 | 映射到 `ont.entity.order` |
| 6 | `dp_fk_cm_mart.jy_order_scenes_new_driver_2` | 订单场景流水表 | order | 38 | 创建 table-card，添加 runtime scenario profile | P2 | 待处理 | 映射到 `ont.entity.order` |
| 7 | `dp_jckx_mart.rmodel3_loanin_order_risk_label` | 订单级逾期标签表 | risk-control | 25 | 创建 table-card | P2 | 待处理 | 映射到 `ont.state.order_repayment_snapshot` |
| 8 | `dp_jckx_mart.rmodel3_daily_order_dz_score` | 订单维度评分宽表 | risk-control | 21 | 创建 table-card | P2 | 待处理 | 映射到 `ont.state.risk_level` |
| 9 | `dp_jckx_mart.rmodel3_daily_user_dz_score` | 用户维度评分宽表 | risk-control | 19 | 创建 table-card | P2 | 待处理 | 映射到 `ont.state.risk_level` |
| 10 | `lx_dwd.dwd_rsk_all_credit_detail_df` | 授信-各类型额度基础表 | user-credit | 24 | 创建 table-card | P2 | 待处理 | 映射到 `ont.state.user_profile_snapshot` |
| 11 | `dp_jckx_mart.mis_union` | 订单还款-余额月快照宽表 | user-credit | 11 | 创建 table-card | P2 | 待处理 | 映射到 `ont.state.order_repayment_snapshot` |

## 处理流程（Schema 补充）

1. 获取缺失表的 JSON Schema（如从数据仓库元数据导出）
2. 放入 `schema_json/` 目录
3. 运行 `python tools/generate_evidence_from_schema_json.py` 重新生成 Evidence
4. 更新本文件状态为 `已补充`

## 新增表处理流程（Ontology 映射后）

1. 在 `data/mappings/table-to-ontology.md` 中添加表映射
2. 创建 table-card（`data/mappings/table-cards/<物理表名>.md`）
3. 在 `data/governance/runtime-scope-contract.md` 中添加 runtime scenario profile（如映射到 `ont.entity.order`）
4. 运行 `python tools/build_semantic_registry.py --root .` 重建 registry
5. 运行 `python tools/validate_registry_quality.py --root .` 验证

## 使用纪律

1. 不在本文件预先占坑；只有 SQL 模板中实际用到的表才登记。
2. 新增表需确认物理实例（Hive/StarRocks）和存储引擎。
3. 补充后同步更新 `data/domains/<domain>/README.md` 表清单。
