# 语义层 SQL 生成项目 — 增量更新脚本
# 说明: 只更新源码和配置，保留运行时数据（data/、.env、venv/ 等）

param(
    [string]$SourceDir = ".",
    [string]$TargetDir = "E:\semantic-sql-generation-prod"
)

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  语义层 SQL 生成项目 — 增量更新" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

$SourceDir = Resolve-Path $SourceDir
Write-Host "源目录: $SourceDir" -ForegroundColor Yellow
Write-Host "目标目录: $TargetDir" -ForegroundColor Yellow
Write-Host ""

# 检查目标目录是否存在
if (-not (Test-Path $TargetDir)) {
    Write-Error "目标目录不存在，请先执行首次部署 (deploy.ps1)"
    exit 1
}

$confirm = Read-Host "确认开始增量更新? (y/n)"
if ($confirm -ne "y") {
    Write-Host "已取消更新。" -ForegroundColor Red
    exit 0
}

Write-Host ""
Write-Host "开始增量更新..." -ForegroundColor Green
Write-Host ""

# ===========================
# 1. 复制根目录入口文件（覆盖）
# ===========================
Write-Host "[1/4] 更新根目录入口文件..." -ForegroundColor Cyan

$rootFiles = @("main.py", "requirements.txt", "pytest.ini")
foreach ($file in $rootFiles) {
    $src = Join-Path $SourceDir $file
    if (Test-Path $src) {
        Copy-Item -Path $src -Destination $TargetDir -Force
        Write-Host "  ✓ $file" -ForegroundColor Green
    }
}
Write-Host ""

# ===========================
# 2. 更新 src/ 源码（删除旧版 → 复制新版）
# ===========================
Write-Host "[2/4] 更新 src/ 源码..." -ForegroundColor Cyan

$srcDir = Join-Path $SourceDir "src"
$targetSrcDir = Join-Path $TargetDir "src"

if (Test-Path $srcDir) {
    if (Test-Path $targetSrcDir) {
        Remove-Item -Path $targetSrcDir -Recurse -Force
    }
    Copy-Item -Path $srcDir -Destination $targetSrcDir -Recurse -Force
    $count = (Get-ChildItem -Path $targetSrcDir -Recurse -File).Count
    Write-Host "  ✓ src/ 更新完成 ($count 个文件)" -ForegroundColor Green
} else {
    Write-Warning "  ✗ src/ 目录不存在于源目录"
}
Write-Host ""

# ===========================
# 3. 更新 config/ 配置（删除旧版 → 复制新版）
# ===========================
Write-Host "[3/4] 更新 config/ 配置..." -ForegroundColor Cyan

$configDir = Join-Path $SourceDir "config"
$targetConfigDir = Join-Path $TargetDir "config"

if (Test-Path $configDir) {
    if (Test-Path $targetConfigDir) {
        Remove-Item -Path $targetConfigDir -Recurse -Force
    }
    Copy-Item -Path $configDir -Destination $targetConfigDir -Recurse -Force
    $count = (Get-ChildItem -Path $targetConfigDir -Recurse -File).Count
    Write-Host "  ✓ config/ 更新完成 ($count 个文件)" -ForegroundColor Green
} else {
    Write-Warning "  ✗ config/ 目录不存在于源目录"
}
Write-Host ""

# ===========================
# 4. 更新 Skill 定义（删除旧版 → 复制新版）
# ===========================
Write-Host "[4/4] 更新 Skill 定义..." -ForegroundColor Cyan

$skillDir = Join-Path $SourceDir ".claude\skills\semantic-sql-generation-workflow"
$targetSkillDir = Join-Path $TargetDir ".claude\skills\semantic-sql-generation-workflow"

if (Test-Path $skillDir) {
    if (Test-Path $targetSkillDir) {
        Remove-Item -Path $targetSkillDir -Recurse -Force
    }
    New-Item -ItemType Directory -Path $targetSkillDir -Force | Out-Null
    Copy-Item -Path "$skillDir\*" -Destination $targetSkillDir -Recurse -Force
    $count = (Get-ChildItem -Path $targetSkillDir -Recurse -File).Count
    Write-Host "  ✓ Skill 更新完成 ($count 个文件)" -ForegroundColor Green
} else {
    Write-Warning "  ✗ Skill 目录不存在于源目录"
}
Write-Host ""

# ===========================
# 5. 保留的数据（不碰）
# ===========================
Write-Host "保留的数据（未改动）:" -ForegroundColor Gray
Write-Host "  ℹ data/         — 运行时数据、SQLite 缓存" -ForegroundColor Gray
Write-Host "  ℹ .env          — 生产环境配置" -ForegroundColor Gray
Write-Host "  ℹ venv/         — 虚拟环境（如果在项目内）" -ForegroundColor Gray
Write-Host "  ℹ logs/         — 日志文件" -ForegroundColor Gray
Write-Host "  ℹ README.md     — 部署说明" -ForegroundColor Gray
Write-Host ""

# 统计结果
$totalFiles = (Get-ChildItem -Path $TargetDir -Recurse -File).Count
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  增量更新完成!" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "目标目录: $TargetDir" -ForegroundColor Yellow
Write-Host "文件总数: $totalFiles" -ForegroundColor Yellow
Write-Host ""
Write-Host "下一步:" -ForegroundColor Green
Write-Host "  1. 如需更新依赖: pip install -r requirements.txt" -ForegroundColor White
Write-Host "  2. 重启服务: python main.py" -ForegroundColor White
Write-Host ""
