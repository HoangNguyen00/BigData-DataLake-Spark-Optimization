$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\setup_env.ps1"
$projectRoot = Split-Path -Parent $PSScriptRoot
$clusterDir = Join-Path $projectRoot 'logs\cluster'
$workerDir = Join-Path $clusterDir 'worker-data'
New-Item -ItemType Directory -Force -Path $clusterDir,$workerDir | Out-Null
foreach ($port in 7077,8080,8081) {
    if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) { throw "Port $port already in use. Do not start a second cluster." }
}
$java = if ($env:JAVA_HOME -and (Test-Path "$env:JAVA_HOME\bin\java.exe")) { "$env:JAVA_HOME\bin\java.exe" } else { (Get-Command java.exe -ErrorAction Stop).Source }
$cp = '"' + (Join-Path $env:SPARK_HOME 'jars\*') + '"'
$nativeOpt = '"-Djava.library.path=' + (Join-Path $env:HADOOP_HOME 'bin') + '"'
$marker = '"-Ddatalake.project=' + $projectRoot + '"'
$common = @('-Xmx1g',$nativeOpt,$marker,'-cp',$cp)
function Start-Daemon($name,$class,$options) {
    $p = Start-Process -FilePath $java -ArgumentList ($common + @($class) + $options) -WorkingDirectory $projectRoot -RedirectStandardOutput "$clusterDir\$name.out.log" -RedirectStandardError "$clusterDir\$name.err.log" -WindowStyle Hidden -PassThru
    Set-Content -Path "$clusterDir\$name.pid" -Value $p.Id -Encoding ascii
    Write-Host "$name PID=$($p.Id)"
}
Start-Daemon 'master' 'org.apache.spark.deploy.master.Master' @('--host','127.0.0.1','--port','7077','--webui-port','8080')
$ready = $false
for ($i=0; $i -lt 30; $i++) {
    try { $null = Invoke-RestMethod 'http://127.0.0.1:8080/json/' -TimeoutSec 2; $ready = $true; break } catch { Start-Sleep -Seconds 1 }
}
if (-not $ready) { throw "Master did not respond. See $clusterDir\master.err.log" }
Start-Daemon 'worker' 'org.apache.spark.deploy.worker.Worker' @('--host','127.0.0.1','--webui-port','8081','--cores','2','--memory','2g','--work-dir',('"'+$workerDir+'"'),'spark://127.0.0.1:7077')
& "$PSScriptRoot\check_spark_cluster.ps1"
