param([string]$Staging='', [string]$Output='')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
if (-not $Staging) { $Staging=Join-Path $projectRoot 'portable_build\06_BaiTapNhom_Portable' }
if (-not $Output) { $Output=Join-Path $projectRoot 'portable_build\dist' }
$python=Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python=Join-Path $Staging 'runtime\python\python.exe' }
$exporter=Join-Path $projectRoot 'portable_support\export_packages.py'
if (-not (Test-Path $exporter)) { $exporter=Join-Path $PSScriptRoot 'export_packages.py' }
& $python $exporter --staging $Staging --output $Output
if ($LASTEXITCODE -ne 0) { throw 'Portable ZIP export failed.' }
