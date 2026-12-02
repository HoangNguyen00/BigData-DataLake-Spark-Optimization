param([string]$Choice='', [switch]$HoldUI, [string]$Year='', [string]$Month='', [string]$Country='')
. "$PSScriptRoot\portable_env.ps1"
function Run-Choice([string]$selection) {
    if ($selection -eq '0') { return }
    if ($selection -eq '7') { & "$PSScriptRoot\portable_check.ps1"; if ($LASTEXITCODE -ne 0) { throw 'System check failed' }; return }
    if ($selection -notmatch '^[1-6]$') { throw 'Invalid choice' }
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\portable_cluster.ps1" status
    if ($LASTEXITCODE -ne 0) { throw 'Start cluster with 02_START_SPARK.bat first.' }
    if (-not (Test-Path "$root\logs\setup_location.txt")) { throw 'Run 01_SETUP.bat first.' }
    $argsList=@("$PSScriptRoot\portable_run.py",$selection)
    if ($HoldUI) { $argsList+='--hold-ui' }
    if ($Year) { $argsList+=@('--year',$Year) }
    if ($Month) { $argsList+=@('--month',$Month) }
    if ($Country) { $argsList+=@('--country',$Country) }
    $log=Join-Path $root ('logs\practice_run_'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff')+'.log')
    $ErrorActionPreference='Continue'
    & $python @argsList 2>&1 | Tee-Object -FilePath $log
    $code=$LASTEXITCODE; $ErrorActionPreference='Stop'
    if ($code -ne 0) { throw "Practice failed: $log (exit $code)" }
}
try {
    Assert-PortableLocation
    if ($Choice -ne '') { Run-Choice $Choice; exit 0 }
    do {
        $HoldUI=$false; $Year=''; $Month=''; $Country=''
        Write-Host "`nDATA LAKE & SPARK OPTIMIZATION`n[1] To chuc du lieu trong Data Lake`n[2] Toi uu luu tru du lieu`n[3] Toi uu ung dung Spark`n[4] Theo doi hieu nang he thong`n[5] Ung dung tong hop`n[6] Chay toan bo 5 bai`n[7] Kiem tra he thong`n[0] Thoat"
        $selection=Read-Host 'Chon'
        if ($selection -eq '4') { $HoldUI=((Read-Host 'Giu UI de chup thu cong? y/N') -eq 'y') }
        if ($selection -eq '5') { $Year=Read-Host 'Nam (Enter=tat ca)'; $Month=Read-Host 'Thang (Enter=tat ca)'; $Country=Read-Host 'Quoc gia (Enter=tat ca)' }
        Run-Choice $selection
    } while ($selection -ne '0')
} catch { Write-Host "PORTABLE_RUN_RESULT=FAIL: $_"; exit 1 }
