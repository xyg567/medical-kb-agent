#Requires -RunAsAdministrator
# 系统组件存储清理（安全模式：不做 ResetBase，保留更新卸载能力）
$log = 'D:\medproject\_defender_fix\winsxs-cleanup.log'
Set-Content -Path $log -Value "=== 开始 $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" -Encoding UTF8

$out = & Dism.exe /Online /Cleanup-Image /StartComponentCleanup 2>&1
$out | Add-Content -Path $log -Encoding UTF8

Add-Content -Path $log -Value "=== 结束 $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') 退出码=$LASTEXITCODE ===" -Encoding UTF8
