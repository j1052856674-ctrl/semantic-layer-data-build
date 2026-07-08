# 语义层数据搭建 — 长期治理机制（Phase 3）

> 版本: v1.0
> 最后更新: 2026-07-02
> 适用范围: 语义层数据搭建项目

---

## 1. 定期检查重复文件

### 1.1 检查频率

**每月一次**，由项目维护者执行。

### 1.2 检查命令

```bash
# 1. 扫描完全重复文件（MD5一致）
find . -type f -exec md5sum {} + | sort | uniq -w32 -d --all-repeated

# 2. 扫描同名不同内容的文件
find . -type f -name "*.md" | sed 's|.*/||' | sort | uniq -d

# 3. 扫描 .agents/ 和 .claude/skills/ 的一致性
diff -rq .claude/skills/ .agents/skills/
```

### 1.3 处理流程

| 情况 | 处理方式 |
|---|---|
| 完全重复（MD5一致） | 确认权威源后删除重复 |
| 同名不同内容 | 分析定位关系，确认是否需要合并或明确分工 |
| .agents/ 和 .claude/skills/ 不一致 | 执行同步：`cp -r .claude/skills/* .agents/skills/` |

---

## 2. 版本文档归档流程

### 2.1 归档时机

新版本发布后，立即归档旧版设计稿。

### 2.2 归档规则

| 文档类型 | 归档位置 | 示例 |
|---|---|---|
| 旧版架构设计稿 | `docs/archive/` | `architecture-v3.1.md` |
| 已完成的评审报告 | `memory-hub/reviews/` | `review-20260612-semantic-induction.md` |
| 已淘汰的决策 | `memory-hub/_archive/` | - |

### 2.3 归档检查清单

- [ ] 新版本文档是否已写入 `CHANGELOG.md`？
- [ ] 旧版设计稿是否已移入 `docs/archive/`？
- [ ] 旧版是否还在 `docs/` 根目录下？

---

## 3. Skill 同步机制

### 3.1 同步规则

```
权威源: .claude/skills/
镜像备份: .agents/skills/
方向: .claude/skills/ -> .agents/skills/（单向同步）
```

### 3.2 同步命令

```bash
# 完整同步
cp -r .claude/skills/* .agents/skills/

# 验证同步
diff -rq .claude/skills/ .agents/skills/
```

### 3.3 同步检查清单

- [ ] 修改 `.claude/skills/` 后是否执行了同步？
- [ ] 同步后是否验证了 `.agents/skills/` 的一致性？

---

## 4. memory-hub 与 data/governance 一致性检查

### 4.1 检查频率

**每季度一次**。

### 4.2 检查内容

1. `memory-hub/decisions/` 下的摘要是否与 `data/governance/` 下的完整规范一致？
2. `memory-hub/decisions/` 下的链接是否指向正确的 `data/governance/` 文件？
3. `data/governance/` 是否有新增文件需要同步到 `memory-hub/decisions/`？

### 4.3 检查命令

```bash
# 检查同名文件差异
for f in memory-hub/decisions/*.md; do
  base=$(basename "$f")
  if [ -f "data/governance/$base" ]; then
    echo "--- $base ---"
    diff "$f" "data/governance/$base" | wc -l
  fi
done
```

---

## 5. 表文件命名规范检查

### 5.1 检查规则

- [ ] 表文件名是否包含括号注释？（如 `内诉工单表（内部投诉记录）表.md`）
- [ ] 表文件名是否包含版本号或日期？
- [ ] 同一域下是否有内容高度相似的表文件？

### 5.2 检查命令

```bash
# 检查包含括号的文件名
find data/domains -name '*（*）*' -type f

# 检查包含版本号的文件名
find data/domains -name '*v[0-9]*' -type f
```

---

## 6. 执行记录

| 日期 | 执行人 | 任务 | 结果 |
|---|---|---|---|
| 2026-07-02 | AI Agent | Phase 1-2：归档、删除、合并、同步、建立规范 | ✅ 完成 |
| | | | |

---

> 本机制是活文档，随项目演进持续更新。
