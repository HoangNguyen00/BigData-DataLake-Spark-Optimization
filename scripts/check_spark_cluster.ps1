$ErrorActionPreference = 'Stop'
for ($i=0; $i -lt 30; $i++) {
    try {
        $master = Invoke-RestMethod 'http://127.0.0.1:8080/json/' -TimeoutSec 2
        $workers = @($master.workers | Where-Object { $_.state -eq 'ALIVE' })
        if ($workers.Count -eq 1) {
            Write-Host 'MASTER=spark://127.0.0.1:7077'
            Write-Host 'MASTER_UI=http://127.0.0.1:8080'
            Write-Host 'WORKER_UI=http://127.0.0.1:8081'
            Write-Host "ALIVE_WORKERS=$($workers.Count)"
            $workers | Select-Object id,host,cores,memory,state | Format-Table -AutoSize
            Write-Host 'CLUSTER_CHECK=PASS'
            return
        }
    } catch { }
    Start-Sleep -Seconds 1
}
throw 'Cluster check failed. Inspect logs/cluster/*.err.log.'
