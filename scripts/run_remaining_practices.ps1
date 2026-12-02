$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\setup_env.ps1"
& "$PSScriptRoot\check_spark_cluster.ps1"
Set-Location $projectRoot
$env:PYTHONUNBUFFERED = '1'
foreach ($item in @(@('03','03_spark_optimization.py'),@('04','04_performance_monitoring.py'),@('05','05_retail_analytics_app.py'))) {
    $log = Join-Path $projectRoot ('logs\' + $item[0] + '_run_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.log')
    # Windows PowerShell wraps native stderr as ErrorRecord, even for Spark WARN.
    $ErrorActionPreference = 'Continue'
    & $python (Join-Path $projectRoot ('src\' + $item[1])) 2>&1 | Tee-Object -FilePath $log
    $code = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($code -ne 0) { throw "Practice $($item[0]) failed (exit $code). Log: $log" }
    if (-not (Select-String -LiteralPath $log -SimpleMatch "PRACTICE_$($item[0])_RESULT=PASS" -Quiet)) { throw "Missing PASS: $log" }
}
Write-Host 'REMAINING_PRACTICES=PASS; cluster remains running.'
