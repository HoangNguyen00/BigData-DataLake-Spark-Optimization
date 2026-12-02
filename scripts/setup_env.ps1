$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Project Python .venv not found.' }
$sparkHome = Join-Path $projectRoot '.venv\Lib\site-packages\pyspark'
if (-not (Test-Path "$sparkHome\jars")) { throw 'Project PySpark not found.' }
$hadoopHome = Join-Path $projectRoot 'tools\hadoop-3.3.5'
$nativeSource = Join-Path $hadoopHome 'hadoop-3.3.5'
$nativeBin = Join-Path $hadoopHome 'bin'
New-Item -ItemType Directory -Force -Path $nativeBin | Out-Null
foreach ($name in @('hadoop.dll','winutils.exe')) {
    if (-not (Test-Path "$nativeBin\$name")) {
        if (-not (Test-Path "$nativeSource\$name")) { throw "Missing $name in extracted Hadoop archive." }
        Copy-Item "$nativeSource\$name" "$nativeBin\$name"
    }
}
# Process-scope environment only. No changes to user/system registry variables.
$env:HADOOP_HOME = $hadoopHome
$env:SPARK_HOME = $sparkHome
$env:PYSPARK_PYTHON = $python
$env:PYSPARK_DRIVER_PYTHON = $python
$env:SPARK_LOCAL_IP = '127.0.0.1'
$env:SPARK_CONF_DIR = Join-Path $projectRoot 'tools\spark-conf'
$env:SPARK_LOCAL_DIRS = Join-Path $projectRoot 'logs\spark-local'
New-Item -ItemType Directory -Force -Path $env:SPARK_CONF_DIR,$env:SPARK_LOCAL_DIRS | Out-Null
# Exclude inherited entries from the separate earlier assignment.
$oldRoot = Join-Path (Split-Path -Parent $projectRoot) 'BaiTapNhom'
$pathEntries = @($env:Path -split ';' | Where-Object { $_ -and -not $_.StartsWith($oldRoot+'\',[StringComparison]::OrdinalIgnoreCase) -and $_ -ne $nativeBin })
$env:Path = (@($nativeBin) + $pathEntries) -join ';'
if ($env:PYTHONPATH) {
    $env:PYTHONPATH = (@($env:PYTHONPATH -split ';' | Where-Object { $_ -and -not $_.StartsWith($oldRoot+'\',[StringComparison]::OrdinalIgnoreCase) })) -join ';'
}
$env:PYSPARK_SUBMIT_ARGS = '--driver-library-path "' + $nativeBin + '" --conf "spark.executor.extraLibraryPath=' + $nativeBin + '" pyspark-shell'
Write-Host "PROJECT_ROOT=$projectRoot"
Write-Host "PYSPARK_PYTHON=$env:PYSPARK_PYTHON"
Write-Host "SPARK_HOME=$env:SPARK_HOME"
Write-Host "HADOOP_HOME=$env:HADOOP_HOME"
Write-Host 'PROJECT_ENV=PASS'
$env:SPARK_SCALA_VERSION = "2.12"
