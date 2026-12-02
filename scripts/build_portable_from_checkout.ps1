param([switch]$PlanOnly)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$python=Join-Path $root '.venv\Scripts\python.exe'
$required=@('portable_support\build_staging.py','portable_support\export_packages.py','requirements-lock.txt','portable_build\downloads\java.zip','portable_build\downloads\python-3.11.9-embed-amd64.zip','portable_build\downloads\vc2010_cab\F_CENTRAL_msvcr100_x64','tools\hadoop-3.3.5\bin\hadoop.dll','data\raw\online_retail.csv')
$missing=@($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $root $_)) })
if ($PlanOnly) { Write-Host "BUILD_PLAN_ONLY=PASS; Missing ignored inputs: $($missing -join ', ')"; return }
if ($missing.Count -or -not (Test-Path $python)) { throw 'Restore ignored inputs first; see docs/REBUILD_FROM_SOURCE.md.' }
Push-Location $root
try {
    & $python portable_support/build_staging.py
    if ($LASTEXITCODE -ne 0) { throw 'Staging failed.' }
    & $python portable_support/export_packages.py --staging portable_build/06_BaiTapNhom_Portable --output portable_build/dist
    if ($LASTEXITCODE -ne 0) { throw 'Export failed; earlier ZIPs are preserved.' }
} finally { Pop-Location }
Write-Host 'BUILD_PORTABLE=PASS; no practices or benchmarks were run.'
