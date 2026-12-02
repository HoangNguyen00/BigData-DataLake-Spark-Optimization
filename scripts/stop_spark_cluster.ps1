$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$clusterDir = Join-Path $projectRoot 'logs\cluster'
foreach ($name in 'worker','master') {
    $pidFile = Join-Path $clusterDir "$name.pid"
    if (-not (Test-Path $pidFile)) { continue }
    $processId = [int](Get-Content $pidFile -Raw)
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    if ($proc) {
        if ($proc.CommandLine -and $proc.CommandLine.Contains("-Ddatalake.project=$projectRoot") -and $proc.CommandLine.Contains('org.apache.spark.deploy.')) {
            & taskkill.exe /PID $processId /T /F
            if ($LASTEXITCODE -ne 0) { throw "Could not stop $name PID $processId" }
        } else { throw "PID $processId does not belong to this project. No process was stopped." }
    }
    Remove-Item $pidFile
}
Write-Host 'CLUSTER_STOP=PASS'
