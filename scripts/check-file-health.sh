#!/usr/bin/env bash
#
# 语义层数据搭建 — 文件重复与一致性检查脚本
# 用途：定期检查项目中的重复文件、版本文档、Skill同步等问题
# 执行频率：建议每月一次

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# 在当前项目目录下执行
cd "$PROJECT_ROOT"

echo "========================================"
echo "  语义层数据搭建 — 文件检查脚本"
echo "  执行时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "  项目路径: $PROJECT_ROOT"
echo "========================================"
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ISSUE_COUNT=0

# 1. 检查完全重复文件（MD5一致）
echo "## 1. 检查完全重复文件（MD5一致）"
echo "----------------------------------------"

DUPLICATES=$(find . -type f -not -path './.git/*' -not -path './.obsidian/*' -not -path '*/__pycache__/*' -not -path './.claude/*' -not -path './.agents/*' -not -path './logs/*' -not -path './data/semantic-registry/*' -not -path './node_modules/*' -not -path './工作资产库/*' -not -path './ai-cat-animation-ip/*' -not -path './日常仓库/*' -not -path './prd/*' -not -path './Projects/*' -not -path './claude-config/*' -not -path './semantic-layer-ontology-kit/*' -not -path './$RECYCLE.BIN/*' -not -path './localseed/*' -not -path './fl2py/*' -not -path './chrome/*' -exec md5sum {} + 2>/dev/null | sort | uniq -w32 -d --all-repeated 2>/dev/null || true)

if [ -n "$DUPLICATES" ]; then
    echo -e "${RED}发现重复文件:${NC}"
    echo "$DUPLICATES" | while read -r line; do
        echo "  $line"
    done
    ISSUE_COUNT=$((ISSUE_COUNT + 1))
else
    echo -e "${GREEN}未发现完全重复文件${NC}"
fi
echo ""

# 2. 检查同名不同内容的文件
echo "## 2. 检查同名不同内容的文件（*.md）"
echo "----------------------------------------"

DUPLICATE_NAMES=$(find . -type f -name "*.md" -not -path './.git/*' -not -path './.obsidian/*' | sed 's|.*/||' | sort | uniq -d)

if [ -n "$DUPLICATE_NAMES" ]; then
    echo -e "${YELLOW}发现同名文件:${NC}"
    echo "$DUPLICATE_NAMES" | while read -r name; do
        echo "  $name:"
        find . -name "$name" -not -path './.git/*' -not -path './.obsidian/*' | sed 's|^./|    |'
    done
    ISSUE_COUNT=$((ISSUE_COUNT + 1))
else
    echo -e "${GREEN}未发现同名不同内容的 .md 文件${NC}"
fi
echo ""

# 3. 检查 .agents/ 和 .claude/skills/ 的一致性
echo "## 3. 检查 .agents/ 和 .claude/skills/ 的一致性"
echo "----------------------------------------"

if [ -d ".agents/skills" ] && [ -d ".claude/skills" ]; then
    DIFF_RESULT=$(diff -rq .claude/skills/ .agents/skills/ 2>/dev/null || true)
    if [ -n "$DIFF_RESULT" ]; then
        echo -e "${RED}发现不一致:${NC}"
        echo "$DIFF_RESULT"
        ISSUE_COUNT=$((ISSUE_COUNT + 1))
    else
        echo -e "${GREEN}.agents/skills/ 和 .claude/skills/ 完全一致${NC}"
    fi
else
    echo -e "${YELLOW}警告: .agents/skills/ 或 .claude/skills/ 目录不存在${NC}"
fi
echo ""

# 4. 检查 docs/ 根目录下是否有带版本号的文件（应归档）
echo "## 4. 检查 docs/ 根目录下是否有带版本号的文件"
echo "----------------------------------------"

VERSION_FILES=$(find docs -maxdepth 1 -type f -name '*-v[0-9]*.md' 2>/dev/null || true)

if [ -n "$VERSION_FILES" ]; then
    echo -e "${YELLOW}发现未归档的版本文件:${NC}"
    echo "$VERSION_FILES" | sed 's|^|  |'
    ISSUE_COUNT=$((ISSUE_COUNT + 1))
else
    echo -e "${GREEN}docs/ 根目录下未发现未归档的版本文件${NC}"
fi
echo ""

# 5. 检查 data/domains/ 下是否有带括号的表文件名（旧版命名）
echo "## 5. 检查表文件名是否包含括号注释（旧版命名）"
echo "----------------------------------------"

PAREN_FILES=$(find data/domains -type f -name '*（*）*' 2>/dev/null || true)

if [ -n "$PAREN_FILES" ]; then
    echo -e "${YELLOW}发现包含括号的表文件名:${NC}"
    echo "$PAREN_FILES" | sed 's|^|  |'
    ISSUE_COUNT=$((ISSUE_COUNT + 1))
else
    echo -e "${GREEN}未发现包含括号的表文件名${NC}"
fi
echo ""

# 6. 检查 memory-hub 和 data/governance 的同名文件
echo "## 6. 检查 memory-hub/decisions/ 和 data/governance/ 的同名文件一致性"
echo "----------------------------------------"

if [ -d "memory-hub/decisions" ] && [ -d "data/governance" ]; then
    MISMATCH_COUNT=0
    for file in memory-hub/decisions/*.md; do
        if [ -f "$file" ]; then
            basename_file=$(basename "$file")
            if [ -f "data/governance/$basename_file" ]; then
                # 检查文件大小差异（如果差异过大，可能需要更新）
                size1=$(wc -l < "$file")
                size2=$(wc -l < "data/governance/$basename_file")
                # 如果 memory-hub 版本没有指向 data/governance 的链接，则提示
                if ! grep -q "data/governance/$basename_file" "$file" 2>/dev/null; then
                    echo "  $basename_file: memory-hub 版本缺少指向 data/governance 的引用链接"
                    MISMATCH_COUNT=$((MISMATCH_COUNT + 1))
                fi
            fi
        fi
    done

    if [ "$MISMATCH_COUNT" -gt 0 ]; then
        ISSUE_COUNT=$((ISSUE_COUNT + 1))
    else
        echo -e "${GREEN}memory-hub 和 data/governance 同名文件引用关系正常${NC}"
    fi
else
    echo -e "${YELLOW}警告: memory-hub/decisions/ 或 data/governance/ 目录不存在${NC}"
fi
echo ""

# 7. 检查 .pyc 缓存文件
echo "## 7. 检查 Python 缓存文件（__pycache__/）"
echo "----------------------------------------"

PYCACHE_COUNT=$(find . -type d -name '__pycache__' | wc -l)
PYCACHE_FILES=$(find . -type f -name '*.pyc' | wc -l)

echo "  __pycache__ 目录数: $PYCACHE_COUNT"
echo "  .pyc 文件数: $PYCACHE_FILES"

if [ "$PYCACHE_FILES" -gt 0 ]; then
    echo -e "${YELLOW}提示: 发现 $PYCACHE_FILES 个 .pyc 文件，建议定期清理${NC}"
fi
echo ""

# 总结
echo "========================================"
echo "  检查结果总结"
echo "========================================"

if [ "$ISSUE_COUNT" -gt 0 ]; then
    echo -e "${RED}发现 $ISSUE_COUNT 类问题，请根据上方详细输出进行处理${NC}"
    exit 1
else
    echo -e "${GREEN}未发现异常，项目文件状态良好${NC}"
    exit 0
fi
