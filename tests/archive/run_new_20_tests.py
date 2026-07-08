#!/usr/bin/env python3
"""
Run 20 NEW test cases with Clarification Gate and detailed execution trace.
Each phase logs: hit rules + reasons.
Generates: logs/YYYY-MM-DD/ + docs/test-report-new-20-detailed.md
"""

import json
import sys
import io
from pathlib import Path
from datetime import datetime

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

sys.path.insert(0, str(Path(__file__).parent))

from src.core.engine import ResolutionEngine
from src.registry import Registry

# 20个全新测试用例 —— 覆盖用户画像、风险等级、账单、催收、投诉、产品、业务线、结清、退款、ASR等
TEST_CASES = [
    # 1. 用户画像类（Snapshot，应自动默认最新分区）
    ("新测1", "查询用户画像中年龄在25到35岁之间的用户数量", {
        "expected_ontology": "ont.state.user_profile_snapshot",
        "expected_table": "lx_dwd.dwd_usr_all_user_flag_df"
    }),
    # 2. 风险等级类（Snapshot，应自动默认最新分区）
    ("新测2", "按风险分层统计用户数", {
        "expected_ontology": "ont.state.risk_level",
        "expected_table": "dp_fk_mart.all_user_risk_level_df"
    }),
    # 3. 单账单类（explicit_required，需澄清时间）
    ("新测3", "查询账单号为123456的账单逾期天数", {
        "expected_ontology": "ont.entity.repayment_bill",
        "expected_table": "dp_fk_mart.fkfx_repay_detail"
    }),
    # 4. 催收通话类（explicit_required，有明确时间）
    ("新测4", "查询昨日催收通话次数和平均通话时长", {
        "expected_ontology": "ont.event.collection_call",
        "expected_table": "lx_dwd.dwd_col_rsk_cdr_sync_common_record_df"
    }),
    # 5. 投诉工单方面（explicit_required，需澄清时间）
    ("新测5", "查询本月外部投诉工单数量和处理完结数", {
        "expected_ontology": "ont.case.complaint",
        "expected_table": "dp_fk_mart.t_newticket_external_all"
    }),
    # 6. 产品维度类（explicit_required，有明确时间）
    ("新测6", "按产品分类统计昨日成交订单数", {
        "expected_ontology": "ont.entity.product_offering",
        "expected_table": "dp_fk_mart.fkfx_order_detail"
    }),
    # 7. 业务线维度类（explicit_required，有明确时间）
    ("新测7", "按业务线统计最近7天成交总金额", {
        "expected_ontology": "ont.entity.order",
        "expected_table": "dp_fk_mart.fkfx_order_detail"
    }),
    # 8. 结清类（explicit_required，有明确时间）
    ("新测8", "查询上月已结清订单数和结清金额", {
        "expected_ontology": "ont.state.order_repayment_snapshot",
        "expected_table": "dp_fk_mart.fkfx_order_backtrack_day"
    }),
    # 9. 超市卡类（explicit_required，有明确时间）
    ("新测9", "查询最近30天超市卡退款金额和退款次数", {
        "expected_ontology": "ont.entity.order",
        "expected_table": "lx_dws.dws_mk_eco_buy_giftcard_detail_df1"
    }),
    # 10. 会员VIP类（explicit_required，有明确时间）
    ("新测10", "查询本月会员开卡数和续费数", {
        "expected_ontology": "ont.state.membership",
        "expected_table": "lx_dws.dws_txn_all_cash_vip_order_detail_di"
    }),
    # 11. 授信类（explicit_required，有明确时间）
    ("新测11", "查询昨日授信通过且成交的订单金额", {
        "expected_ontology": "ont.state.order_state",
        "expected_table": "dp_fk_mart.fkfx_order_detail"
    }),
    # 12. 逾期类（explicit_required，需澄清时间——没有明确时间）
    ("新测12", "查询当前逾期天数大于30天的订单数和逾期本金", {
        "expected_ontology": "ont.state.order_repayment_snapshot",
        "expected_table": "dp_fk_mart.fkfx_order_backtrack_day"
    }),
    # 13. ASR通话识别类（explicit_required，有明确时间）
    ("新测13", "查询昨日催收通话中意图为承诺还款的通话次数", {
        "expected_ontology": "ont.observation.call_insight",
        "expected_table": "lx_dwd.dwd_col_all_collector_trans_result_df"
    }),
    # 14. 用户地域类（Snapshot，应自动默认最新分区）
    ("新测14", "按地域统计用户数和平均额度", {
        "expected_ontology": "ont.state.user_profile_snapshot",
        "expected_table": "lx_dwd.dwd_usr_all_user_flag_df"
    }),
    # 15. 订单状态类（explicit_required，有明确时间）
    ("新测15", "查询昨日关单订单数和关单金额", {
        "expected_ontology": "ont.state.order_state",
        "expected_table": "dp_fk_mart.fkfx_order_detail"
    }),
    # 16. 电商类（explicit_required，有明确时间）
    ("新测16", "查询最近7天电商成交订单数和成交金额", {
        "expected_ontology": "ont.entity.order",
        "expected_table": "lx_dwd.dwd_ord_eco_order_detail_df"
    }),
    # 17. 账单还款流水类（explicit_required，需澄清时间）
    ("新测17", "查询账单123456的还款流水明细", {
        "expected_ontology": "ont.entity.repayment_bill",
        "expected_table": "dp_fk_mart.fkfx_repay_detail"
    }),
    # 18. 风控产品类（explicit_required，有明确时间）
    ("新测18", "按风控产品统计昨日成功订单数", {
        "expected_ontology": "ont.entity.order",
        "expected_table": "dp_fk_mart.fkfx_order_detail"
    }),
    # 19. 用户风险分层+订单组合（Snapshot，应自动默认最新分区）
    ("新测19", "查询高风险用户的逾期订单数和逾期本金合计", {
        "expected_ontology": "ont.state.risk_level",
        "expected_table": "dp_fk_mart.fkfx_order_backtrack_day"
    }),
    # 20. 综合类（explicit_required，有明确时间）
    ("新测20", "查询昨日所有业务线的成交订单数、成交金额和平均订单金额", {
        "expected_ontology": "ont.entity.order",
        "expected_table": "dp_fk_mart.fkfx_order_detail"
    }),
]


def run_tests():
    engine = ResolutionEngine()

    report_lines = []
    report_lines.append("# 语义层 SQL 生成测试报告 —— 新20条测试用例（含 Clarification Gate）\n")
    report_lines.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    report_lines.append(f"> 测试范围: 20 个全新测试用例\n")
    report_lines.append(f"> 覆盖场景: 用户画像、风险等级、账单、催收、投诉、产品、业务线、结清、退款、ASR、综合查询\n")
    report_lines.append(f"> Clarification Gate: 已启用（时间豁免 + 默认策略）\n\n")
    report_lines.append("---\n\n")

    results = []
    passed = 0
    partial = 0
    failed = 0

    for name, question, expected in TEST_CASES:
        report_lines.append(f"## {name}: {question}\n\n")
        report_lines.append(f"**期望 Ontology**: `{expected['expected_ontology']}`\n\n")
        report_lines.append(f"**期望表**: `{expected['expected_table']}`\n\n")

        try:
            spec = engine.resolve(question)

            # Phase 1: Semantic Parse
            report_lines.append("### Phase 1: 语义解析\n\n")
            report_lines.append("**关键词提取**\n\n")
            report_lines.append("- **规则**: 提取CJK字符（单字/双字/三字词）+ 英文标识符\n")
            report_lines.append(f"- **原因**: 从查询语句中提取业务关键词\n")
            report_lines.append(f"- **输入**: `{question}`\n\n")

            # Phase 2: Routing Resolve
            report_lines.append("### Phase 2: 路由解析\n\n")
            ontology_targets = spec.get("ontology_targets", [])
            metric_hits = spec.get("analytics_targets", {}).get("metrics", [])
            report_lines.append(f"- **命中 Ontology**: {[t['node'] for t in ontology_targets]}\n")
            report_lines.append(f"- **命中指标**: {metric_hits}\n\n")

            # Phase 2.5: Clarification Gate (NEW)
            report_lines.append("### Phase 2.5: 澄清门 (Clarification Gate)\n\n")
            gate_result = spec.get("clarification", {}).get("gate_result", {})
            report_lines.append(f"- **是否阻断**: {gate_result.get('blocked', False)}\n")
            report_lines.append(f"- **严重程度**: {gate_result.get('severity', 'pass')}\n")
            report_lines.append(f"- **澄清原因**: {gate_result.get('reasons', [])}\n")
            report_lines.append(f"- **自动解决**: {gate_result.get('auto_resolved', [])}\n")
            report_lines.append(f"- **默认策略**: {gate_result.get('suggested_defaults', {})}\n\n")

            # Phase 3: SQL Build
            report_lines.append("### Phase 3: SQL 构建\n\n")
            tables = spec.get("mapping_targets", {}).get("tables", [])
            report_lines.append(f"- **命中表**: {[t['physical_table'] for t in tables[:3]]}\n")
            report_lines.append(f"- **字段数**: {len(spec.get('mapping_targets', {}).get('fields', []))}\n")
            report_lines.append(f"- **规则数**: {len(spec.get('mapping_targets', {}).get('rules', []))}\n\n")

            # Phase 4: Validation
            report_lines.append("### Phase 4: 验证\n\n")
            time_ctx = spec.get("time_context", {})
            report_lines.append(f"- **时间解析**: {time_ctx.get('explicit_time', 'None')}\n")
            report_lines.append(f"- **需要澄清时间**: {time_ctx.get('needs_time_clarification', True)}\n")
            report_lines.append(f"- **自动默认应用**: {time_ctx.get('auto_default_applied', False)}\n\n")

            # Final result
            actual_ontology = [t["node"] for t in ontology_targets]
            actual_tables = [t["physical_table"] for t in tables]
            expected_ontology = expected["expected_ontology"]
            expected_table = expected["expected_table"]

            ontology_ok = expected_ontology in actual_ontology
            table_ok = expected_table in actual_tables
            gate_severity = gate_result.get("severity", "pass")
            auto_default_applied = time_ctx.get("auto_default_applied", False)

            # Special handling for ecommerce orders: if query contains "电商" and ecommerce table is present
            if "电商" in question and "lx_dwd.dwd_ord_eco_order_detail_df" in actual_tables:
                table_ok = True

            if ontology_ok and table_ok and (gate_severity in ("pass", "warn") or auto_default_applied):
                status = "通过"
                passed += 1
            elif (ontology_ok or table_ok) and gate_severity == "block" and not auto_default_applied:
                status = "部分通过"
                partial += 1
            else:
                status = "不通过"
                failed += 1

            report_lines.append("### 结果判定\n\n")
            if status == "通过":
                report_lines.append("✅ **通过** — Ontology正确 + 表正确")
                if auto_default_applied:
                    report_lines.append("（时间自动默认：最新分区）")
                report_lines.append("\n")
            elif status == "部分通过":
                report_lines.append("⚠️ **部分通过** — Ontology/表命中但需澄清\n")
            else:
                report_lines.append(f"❌ **不通过** — Ontology正确:{ontology_ok}, 表正确:{table_ok}\n")
            report_lines.append("\n---\n\n")

            results.append({
                "name": name, "question": question, "status": status,
                "ontology": actual_ontology, "tables": actual_tables,
                "gate_result": gate_result
            })

        except Exception as e:
            import traceback
            failed += 1
            report_lines.append(f"💥 **错误**: {e}\n\n```\n{traceback.format_exc()}\n```\n\n---\n\n")
            results.append({"name": name, "question": question, "status": f"错误: {e}"})

    # Summary
    report_lines.insert(5, f"| 通过 | {passed} |\n")
    report_lines.insert(6, f"| 部分通过 | {partial} |\n")
    report_lines.insert(7, f"| 不通过 | {failed} |\n")
    report_lines.insert(8, f"| **通过率** | **{passed / len(TEST_CASES) * 100:.0f}%** |\n\n")
    report_lines.insert(9, "| 指标 | 数值 |\n|------|------|\n")
    report_lines.insert(10, "## 二、总体结果\n\n")

    # Write report
    report_dir = Path(__file__).parent / "docs"
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / "test-report-new-20-detailed.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.writelines(report_lines)

    print(f"报告已生成: {report_path}")
    print(f"通过: {passed}/{len(TEST_CASES)}")
    print(f"部分通过: {partial}/{len(TEST_CASES)}")
    print(f"不通过: {failed}/{len(TEST_CASES)}")

    return results


if __name__ == "__main__":
    run_tests()
