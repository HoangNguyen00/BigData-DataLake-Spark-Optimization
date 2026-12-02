. "$PSScriptRoot\portable_env.ps1"
try {
    Assert-PortableLocation
    & "$env:JAVA_HOME\bin\java.exe" -version
    if (-not (Test-Path "$root\data\raw\online_retail.csv") -or -not (Test-Path "$root\data\raw\Online Retail.xlsx")) { throw 'Missing raw dataset.' }
    Invoke-Python @('-m','pip','check')
    Invoke-Python @("$PSScriptRoot\portable_smoke.py",'--master','local[2]')
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\portable_cluster.ps1" status
    if ($LASTEXITCODE -eq 0) { Invoke-Python @("$PSScriptRoot\portable_smoke.py",'--master',$masterUrl) }
    else { Write-Host 'STANDALONE=N/A: portable cluster not running; start with 02_START_SPARK.bat.' }
    Write-Host 'CHECK_SYSTEM_RESULT=PASS'
} catch { Write-Host "CHECK_SYSTEM_RESULT=FAIL: $_"; exit 1 }
