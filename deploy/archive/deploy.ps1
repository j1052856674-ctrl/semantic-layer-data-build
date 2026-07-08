# 语义层 SQL 生成项目 — 正式环境迁移脚本
# 生成时间: 2026-07-06
# 说明: 本脚本将项目核心运行时文件复制到 E:\semantic-sql-generation-prod\
#       排除 tests/（测试用例，开发/CI 阶段使用）
#       排除 scripts/（运维脚本，按需保留）
#       第一版仅保留 .claude/skills/semantic-sql-generation-workflow/ Skill 定义

param(
    [string]$SourceDir = ".",
    [string]$TargetDir = "E:\semantic-sql-generation-prod"
)

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  语义层 SQL 生成项目 — 正式环境迁移脚本" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 检查源目录是否存在
if (-not (Test-Path $SourceDir)) {
    Write-Error "源目录不存在: $SourceDir"
    exit 1
}

$SourceDir = Resolve-Path $SourceDir
Write-Host "源目录: $SourceDir" -ForegroundColor Yellow
Write-Host "目标目录: $TargetDir" -ForegroundColor Yellow
Write-Host ""

# 确认是否继续
$confirm = Read-Host "确认开始迁移? (y/n)"
if ($confirm -ne "y") {
    Write-Host "已取消迁移。" -ForegroundColor Red
    exit 0
}

# 创建目标目录
if (Test-Path $TargetDir) {
    Write-Host "目标目录已存在，将覆盖现有文件..." -ForegroundColor Yellow
} else {
    Write-Host "创建目标目录..." -ForegroundColor Green
    New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
}

Write-Host ""
Write-Host "开始复制核心文件..." -ForegroundColor Green
Write-Host ""

# ===========================
# 1. 根目录入口文件
# ===========================
Write-Host "[1/6] 复制根目录入口文件..." -ForegroundColor Cyan

$rootFiles = @(
    "main.py",
    "requirements.txt",
    "pytest.ini",
    ".env.example"
)

foreach ($file in $rootFiles) {
    $src = Join-Path $SourceDir $file
    if (Test-Path $src) {
        Copy-Item -Path $src -Destination $TargetDir -Force
        Write-Host "  ✓ $file" -ForegroundColor Green
    } else {
        Write-Warning "  ✗ $file (不存在)"
    }
}

# 如果 .env 存在，也复制（但通常是手动配置的）
$envFile = Join-Path $SourceDir ".env"
if (Test-Path $envFile) {
    Copy-Item -Path $envFile -Destination $TargetDir -Force
    Write-Host "  ✓ .env (生产环境配置)" -ForegroundColor Green
}

Write-Host ""

# ===========================
# 2. src/ 源码目录（完整保留）
# ===========================
Write-Host "[2/6] 复制 src/ 源码目录..." -ForegroundColor Cyan

$srcDir = Join-Path $SourceDir "src"
$targetSrcDir = Join-Path $TargetDir "src"

if (Test-Path $srcDir) {
    if (Test-Path $targetSrcDir) {
        Remove-Item -Path $targetSrcDir -Recurse -Force
    }
    Copy-Item -Path $srcDir -Destination $targetSrcDir -Recurse -Force
    $srcFileCount = (Get-ChildItem -Path $targetSrcDir -Recurse -File).Count
    Write-Host "  ✓ src/ 复制完成 ($srcFileCount 个文件)" -ForegroundColor Green
} else {
    Write-Warning "  ✗ src/ 目录不存在"
}

Write-Host ""

# ===========================
# 3. config/ 配置数据（完整保留，权威源）
# ===========================
Write-Host "[3/6] 复制 config/ 配置数据..." -ForegroundColor Cyan

$configDir = Join-Path $SourceDir "config"
$targetConfigDir = Join-Path $TargetDir "config"

if (Test-Path $configDir) {
    if (Test-Path $targetConfigDir) {
        Remove-Item -Path $targetConfigDir -Recurse -Force
    }
    Copy-Item -Path $configDir -Destination $targetConfigDir -Recurse -Force
    $configFileCount = (Get-ChildItem -Path $targetConfigDir -Recurse -File).Count
    Write-Host "  ✓ config/ 复制完成 ($configFileCount 个文件)" -ForegroundColor Green
} else {
    Write-Warning "  ✗ config/ 目录不存在"
}

Write-Host ""

# ===========================
# 4. data/ 数据目录（运行时自动生成，不需要复制）
# ===========================
Write-Host "[4/6] 跳过 data/ 目录..." -ForegroundColor Cyan
Write-Host "  ℹ data/ 运行时自动生成，无需复制" -ForegroundColor Gray
Write-Host ""

# ===========================
# 5. .claude/skills/semantic-sql-generation-workflow/ Skill 定义
# ===========================
Write-Host "[5/6] 复制 Skill 定义..." -ForegroundColor Cyan

$skillDir = Join-Path $SourceDir ".claude\skills\semantic-sql-generation-workflow"
$targetSkillDir = Join-Path $TargetDir ".claude\skills\semantic-sql-generation-workflow"

if (Test-Path $skillDir) {
    if (Test-Path $targetSkillDir) {
        Remove-Item -Path $targetSkillDir -Recurse -Force
    }
    New-Item -ItemType Directory -Path $targetSkillDir -Force | Out-Null
    Copy-Item -Path "$skillDir\*" -Destination $targetSkillDir -Recurse -Force
    $skillFileCount = (Get-ChildItem -Path $targetSkillDir -Recurse -File).Count
    Write-Host "  ✓ .claude/skills/semantic-sql-generation-workflow/ 复制完成 ($skillFileCount 个文件)" -ForegroundColor Green
} else {
    Write-Warning "  ✗ Skill 目录不存在: $skillDir"
}

Write-Host ""

# ===========================
# 6. 生成 README.md（部署说明）
# ===========================
Write-Host "[6/6] 生成部署说明..." -ForegroundColor Cyan

$readmeContent = @"
# 语义层 SQL 生成项目 — 正式环境

## 快速启动

### 1. 安装依赖

```bash
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，修改以下配置：
# - DATA_ROOT: 数据存储路径
# - SQLITE_PATH: SQLite 缓存路径
# - AUDIT_LOG_PATH: 审计日志路径
# - GIT_AUTO_PUSH: 生产环境建议设为 false
```

### 3. 启动服务

```bash
python main.py
```

服务将监听 http://0.0.0.0:8000

### 4. 验证

```bash
curl http://localhost:8000/api/v1/config/health
```

## 目录说明

| 目录 | 说明 | 是否必须 |
|------|------|---------|
| `src/` | API 服务端源码 | ✅ 必须 |
| `config/` | YAML 配置数据（表、规则、Ontology、指标） | ✅ 必须 |
| `data/` | 运行时数据（自动生成） | 运行时创建 |
| `.claude/skills/semantic-sql-generation-workflow/` | Skill 定义文件 | 如需 AI 编排 |

## 不包含的内容（第一版已排除）

- `tests/` — pytest 测试用例（开发/CI 阶段使用）
- `scripts/` — 运维辅助脚本（generate_index.py, search_table.py 等）

## 生产环境建议

1. **进程管理**: 使用 systemd/supervisor 管理 uvicorn 进程
2. **反向代理**: 前置 Nginx 做负载均衡和 SSL 终止
3. **日志**: 配置日志收集系统（如 ELK）
4. **监控**:  health check 端点 `/api/v1/config/health`
5. **Git**: 生产环境建议关闭 `GIT_AUTO_PUSH`，改为手动审批后推送

---

> 迁移时间: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")
> 源项目: $SourceDir
"@

$readmePath = Join-Path $TargetDir "README.md"
$readmeContent | Out-File -FilePath $readmePath -Encoding UTF8
Write-Host "  ✓ README.md 生成完成" -ForegroundColor Green

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  迁移完成!" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 统计结果
$totalFiles = (Get-ChildItem -Path $TargetDir -Recurse -File).Count
Write-Host "目标目录: $TargetDir" -ForegroundColor Yellow
Write-Host "文件总数: $totalFiles" -ForegroundColor Yellow
Write-Host ""
Write-Host "下一步:" -ForegroundColor Green
Write-Host "  1. 编辑 .env 文件，配置生产环境参数" -ForegroundColor White
Write-Host "  2. 运行: python -m venv venv && venv\Scripts\activate && pip install -r requirements.txt" -ForegroundColor White
Write-Host "  3. 启动: python main.py" -ForegroundColor White
Write-Host ""
