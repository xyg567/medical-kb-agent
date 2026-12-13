# 重启后自检：确认 Defender 引擎与安全中心恢复正常（普通权限即可运行）
$ErrorActionPreference = 'Continue'

Write-Host "=== 1. 服务状态 ===" -ForegroundColor Cyan
$svc = Get-Service WinDefend, SecurityHealthService, wscsvc
$svc | Select-Object Name, Status, StartType | Format-Table -AutoSize

Write-Host "=== 2. Defender 运行状态 ===" -ForegroundColor Cyan
try {
    Get-MpComputerStatus |
        Select-Object AMServiceEnabled, AntivirusEnabled, RealTimeProtectionEnabled,
                      AntivirusSignatureVersion, AntivirusSignatureLastUpdated |
        Format-List
} catch {
    Write-Host "读取失败（可能需要管理员）：$($_.Exception.Message)" -ForegroundColor Yellow
}

Write-Host "=== 3. 最近 2 小时是否还有策略拦截 ===" -ForegroundColor Cyan
$blocked = Get-WinEvent -LogName 'Microsoft-Windows-CodeIntegrity/Operational' -MaxEvents 500 -ErrorAction SilentlyContinue |
    Where-Object { $_.Id -eq 3077 -and $_.TimeCreated -gt (Get-Date).AddHours(-2) }
if ($blocked) { $blocked | Select-Object TimeCreated, Id | Format-Table -AutoSize } else { Write-Host "无新的拦截记录 — 正常" -ForegroundColor Green }

Write-Host "=== 4. 安全中心是否登记了 Defender ===" -ForegroundColor Cyan
$av = Get-CimInstance -Namespace root\SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction SilentlyContinue
if ($av) { $av | Select-Object displayName, productState | Format-Table -AutoSize } else { Write-Host "查询不到（普通权限常被拒绝，可忽略）" -ForegroundColor Yellow }

Write-Host ""
Write-Host "判定标准：WinDefend = Running，AMServiceEnabled/RealTimeProtectionEnabled = True，且无新的 3077 拦截。" -ForegroundColor Green
Write-Host ""
Read-Host "按回车关闭"
