---
name: skill-llm-split-decision
description: 脚本与 LLM 分工决策——Excel→MD 同步中 §5/§7 的语义拆分应由 LLM 而非脚本负责
metadata:
  type: decision
  created: 2026-06-16
  bridge: true
---

# 脚本与 LLM 分工：§5/§7 语义拆分

## 背景

`write_sql_to_md.py` 最初将 SQL 注释/notes 全部写入 §7 时间语义，导致业务规则（如"剔除微信支付"、"forder_state>=350 为成功订单"）被错误归类到时间语义章节。

## 决策

| 内容 | 负责方 | 原因 |
|------|--------|------|
| §1~§4、§8 | 脚本 `sync_excel_to_md.py` | 机械映射，无歧义 |
| §5、§7、§10、§11 | LLM 后处理 | 需要语义理解和分类判断 |

脚本的 notes 默认全部写入 §5 业务视图（标注"后续由 LLM 后处理拆分"），LLM 从 §5 中提取时间相关内容移入 §7。

## 已落地

- SKILL.md 新增 Phase 5: LLM 后处理
- `write_sql_to_md.py` 已修改：notes → §5 而非 §7
- 电商订单整合宽表、用户购买超市卡明细表、用户账单宽表已按此分工修复
