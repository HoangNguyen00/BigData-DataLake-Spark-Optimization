param([ValidateSet('start','stop','status')][string]$Action='status')
. "$PSScriptRoot\portable_env.ps1"
$clusterDir = Join-Path $root 'logs\portable-cluster'
New-Item -ItemType Directory -Force $clusterDir | Out-Null
function Owned($processId,$name) {
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$processId" -ErrorAction SilentlyContinue
    if (-not $proc) { return $false }
    if (-not $proc.CommandLine.Contains("-Ddatalake.portable=$root") -or -not $proc.CommandLine.Contains("org.apache.spark.deploy.$name")) { throw "PID $processId belongs to another process; refusing to stop/reuse." }
    return $true
}
function Status {
    foreach ($name in 'master','worker') {
        $pidFile = Join-Path $clusterDir "$name.pid"
        if (-not (Test-Path $pidFile)) { throw "No owned $name PID file. Start this portable cluster first." }
        if (-not (Owned ([int](Get-Content $pidFile -Raw)) $name)) { throw "$name is not running" }
    }
    $info = Invoke-RestMethod "http://127.0.0.1:$($ports.master_ui)/json/" -TimeoutSec 5
    if ($info.url -ne $masterUrl) { throw 'Unexpected master URL' }
    $workers = @($info.workers | Where-Object { $_.state -eq 'ALIVE' })
    if ($workers.Count -ne 1 -or $workers[0].cores -ne 2 -or $workers[0].memory -ne 2048) { throw 'Expected one worker: 2 cores, 2048 MiB.' }
    Write-Host "MASTER=$masterUrl MASTER_UI=http://127.0.0.1:$($ports.master_ui) WORKER_UI=http://127.0.0.1:$($ports.worker_ui)"
    Write-Host 'CLUSTER_CHECK=PASS'
}
try {
    if ($Action -eq 'status') { Status; exit 0 }
    if ($Action -eq 'stop') {
        foreach ($name in 'worker','master') {
            $pidFile = Join-Path $clusterDir "$name.pid"
            if (-not (Test-Path $pidFile)) { continue }
            $processId = [int](Get-Content $pidFile -Raw)
            if (Owned $processId $name) {
                & "$env:SystemRoot\System32\taskkill.exe" /PID $processId /T /F | Out-Host
                if ($LASTEXITCODE -ne 0) { throw "Cannot stop owned $name" }
                Start-Sleep -Milliseconds 500
                if (Owned $processId $name) { throw "$name still alive" }
            }
            Remove-Item -LiteralPath $pidFile
        }
        Write-Host 'CLUSTER_STOP=PASS'; exit 0
    }
    Assert-PortableLocation
    if (-not (Test-Path "$root\logs\setup_location.txt")) { throw 'Run 01_SETUP.bat first.' }
    if ((Get-Content "$root\logs\setup_location.txt" -Raw -Encoding UTF8).Trim() -ne $root) { throw 'Location changed: rerun 01_SETUP.bat.' }
    try { Status; Write-Host 'ALREADY_RUNNING=PASS'; exit 0 } catch { Write-Host 'Checking ports before start...' }
    foreach ($port in @($ports.master,$ports.master_ui,$ports.worker_ui)) {
        if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) { throw "Port $port busy. No process was stopped. Change portable_ports.json or stop its owner." }
    }
    $java = Join-Path $env:JAVA_HOME 'bin\java.exe'
    $common = @('-Xmx1g',('"-Djava.library.path='+$env:HADOOP_HOME+'\bin"'),('"-Ddatalake.portable='+$root+'"'),'-cp',('"'+$env:SPARK_HOME+'\jars\*"'))
    function Daemon($name,$class,$options) {
        # WMI detaches the daemon from BAT/native-pipeline handles, so BAT can return.
        # Store its cmd wrapper PID; taskkill /T stops only this owned process tree.
        $stamp=Get-Date -Format 'yyyyMMdd_HHmmss_fff'
        $line = '"'+$java+'" '+(($common + @($class) + $options) -join ' ')+' 1>"'+$clusterDir+'\'+$name+'.'+$stamp+'.out.log" 2>"'+$clusterDir+'\'+$name+'.'+$stamp+'.err.log"'
        $keys=@('SystemRoot','WINDIR','ComSpec','OS','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','USERPROFILE','APPDATA','LOCALAPPDATA','USERNAME','USERDOMAIN','TEMP','TMP','Path','JAVA_HOME','SPARK_HOME','HADOOP_HOME','SPARK_SCALA_VERSION','SPARK_LOCAL_IP','SPARK_LOCAL_DIRS','SPARK_CONF_DIR','PYSPARK_PYTHON','PYSPARK_DRIVER_PYTHON')
        [string[]]$startupEnv=@($keys | ForEach-Object { $_+'='+[Environment]::GetEnvironmentVariable($_) })
        $startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0;EnvironmentVariables=$startupEnv}
        $created = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine=($env:ComSpec+' /d /s /c "'+$line+'"');CurrentDirectory=$root;ProcessStartupInformation=$startup}
        if ($created.ReturnValue -ne 0) { throw "Cannot launch ${name}: WMI code $($created.ReturnValue)" }
        Set-Content "$clusterDir\$name.pid" $created.ProcessId -Encoding ascii
    }
    Daemon 'master' 'org.apache.spark.deploy.master.Master' @('--host','127.0.0.1','--port',"$($ports.master)",'--webui-port',"$($ports.master_ui)")
    $ready=$false
    for ($i=0;$i -lt 30;$i++) { try { $null=Invoke-RestMethod "http://127.0.0.1:$($ports.master_ui)/json/" -TimeoutSec 1; $ready=$true; break } catch { Start-Sleep -Milliseconds 500 } }
    if (-not $ready) { throw 'Master startup failed; inspect logs/portable-cluster' }
    Daemon 'worker' 'org.apache.spark.deploy.worker.Worker' @('--host','127.0.0.1','--webui-port',"$($ports.worker_ui)",'--cores','2','--memory','2g','--work-dir',('"'+$clusterDir+'\worker-data"'),$masterUrl)
    $ready=$false
    for ($i=0;$i -lt 40;$i++) { try { Status; $ready=$true; break } catch { Start-Sleep -Milliseconds 500 } }
    if (-not $ready) { throw 'Worker startup failed; inspect logs/portable-cluster' }
    Invoke-Python @("$PSScriptRoot\portable_smoke.py",'--master',$masterUrl)
    Write-Host 'CLUSTER_START=PASS'
} catch { Write-Host "CLUSTER_$($Action.ToUpper())=FAIL: $_"; exit 1 }
