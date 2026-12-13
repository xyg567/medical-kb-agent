#Requires -RunAsAdministrator
# 修复“病毒和威胁防护”打不开：移除阻止 MsMpEng.exe 加载的应用控制(WDAC)策略
# 生成于 2026-12-08，操作前会自动备份

$ErrorActionPreference = 'Stop'

$target    = 'C:\Windows\System32\CodeIntegrity\SiPolicy.p7b'
$backupDir = 'D:\medproject\_defender_fix'
$stamp     = Get-Date -Format 'yyyyMMdd-HHmmss'
$log       = Join-Path $backupDir "fix-$stamp.log"

New-Item -ItemType Directory -Path $backupDir -Force | Out-Null

function Log([string]$m) {
    $line = "[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $m
    Write-Host $line
    Add-Content -Path $log -Value $line -Encoding UTF8
}

try {
    Log "=== Defender 修复开始 ==="
    Log "Windows 版本: $((Get-CimInstance Win32_OperatingSystem).Caption) $((Get-CimInstance Win32_OperatingSystem).Version)"

    if (-not (Test-Path $target)) {
        Log "策略文件不存在，无需处理。"
        Log "如果 Defender 仍然不可用，请重启后再检查。"
        exit 0
    }

    $hash = (Get-FileHash $target -Algorithm SHA256).Hash
    Log "原文件 SHA256: $hash"

    $bak = Join-Path $backupDir "SiPolicy.p7b.bak-$stamp"
    Copy-Item $target $bak -Force
    Log "已备份到: $bak"

    # 取得所有权（takeown）+ 授予 Administrators 完全控制（用 SID，避免中文系统名差异）
    & takeown.exe /f $target | Out-Null
    & icacls.exe  $target /grant '*S-1-5-32-544:F' /c | Out-Null
    Log "已接管所有权并授权 Administrators"

    # 重命名（不直接删除，便于回滚）
    $disabled = "$target.disabled-$stamp"
    Rename-Item -Path $target -NewName (Split-Path $disabled -Leaf) -Force
    Log "已重命名为: $disabled"

    if (Test-Path $target) {
        Log "错误：原路径仍有文件残留，请手动检查。"
        exit 2
    }

    Log "=== 处理完成 ==="
    Log "请【重启电脑】。重启后 Defender 引擎会正常加载："
    Log "  - WinDefend 服务应为 RUNNING"
    Log "  - 安全中心“病毒和威胁防护”应能打开"
    Log "  - 病毒库会自动补更新"
    Log "回滚方法：把备份文件复制回 $target 后重启。"
    exit 0
}
catch {
    Log "失败: $($_.Exception.Message)"
    exit 1
}
