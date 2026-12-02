param([switch]$NoOpen)
. "$PSScriptRoot\portable_env.ps1"
$url="http://127.0.0.1:$($ports.master_ui)"
Write-Host "MASTER_UI=$url WORKER_UI=http://127.0.0.1:$($ports.worker_ui)"
Write-Host 'Application UI: read SPARK_WEB_UI printed by the running application; ports may vary. Use practice 4 --hold-ui to retain it.'
if (-not $NoOpen) { Start-Process $url }
