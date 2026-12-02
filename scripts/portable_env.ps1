$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$env:JAVA_HOME = Join-Path $root 'runtime\java'
$python = Join-Path $root 'runtime\python\python.exe'
$env:SPARK_HOME = Join-Path $root 'runtime\python\Lib\site-packages\pyspark'
$env:HADOOP_HOME = Join-Path $root 'runtime\hadoop'
$env:SPARK_SCALA_VERSION = '2.12'
$env:PYSPARK_PYTHON = $python
$env:PYSPARK_DRIVER_PYTHON = $python
$env:SPARK_LOCAL_IP = '127.0.0.1'
$env:PYTHONPATH = ''
$env:PYTHONHOME = ''
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONUNBUFFERED = '1'
$env:PYTHONUTF8 = '1'
$env:PIP_NO_INDEX = '1'
$env:PIP_NO_CACHE_DIR = '1'
$env:PIP_CONFIG_FILE = 'NUL'
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
# Deliberately remove inherited Java/Python/Spark/Hadoop PATH entries.
$env:Path = "$env:JAVA_HOME\bin;$env:HADOOP_HOME\bin;$root\runtime\python;$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\Wbem;$env:SystemRoot\System32\WindowsPowerShell\v1.0"
$env:TEMP = Join-Path $root 'logs\temp'
$env:TMP = $env:TEMP
$env:MPLCONFIGDIR = Join-Path $root 'logs\matplotlib'
$env:SPARK_CONF_DIR = Join-Path $root 'logs\spark-conf'
$env:SPARK_LOCAL_DIRS = Join-Path $root 'logs\spark-local'
New-Item -ItemType Directory -Force $env:TEMP,$env:MPLCONFIGDIR,$env:SPARK_CONF_DIR,$env:SPARK_LOCAL_DIRS | Out-Null
$ports = @{master=7077; master_ui=8080; worker_ui=8081}
if (Test-Path "$root\portable_ports.json") { $ports = Get-Content "$root\portable_ports.json" -Raw | ConvertFrom-Json }
$masterUrl = "spark://127.0.0.1:$($ports.master)"
$env:PORTABLE_SPARK_MASTER = $masterUrl
$native = Join-Path $env:HADOOP_HOME 'bin'
$env:PYSPARK_SUBMIT_ARGS = '--driver-library-path "' + $native + '" --conf "spark.executor.extraLibraryPath=' + $native + '" pyspark-shell'
function Invoke-Python([string[]]$Arguments) {
    $ErrorActionPreference = 'Continue'
    & $python @Arguments
    $code = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($code -ne 0) { throw "Python failed, exit=$code" }
}
function Assert-PortableLocation {
    if ($root -match '[^\x20-\x7E]' -or $root -match '[\s%!&^()]') {
        throw 'PATH_UNSUPPORTED: use a short ASCII path without spaces/CMD metacharacters, e.g. D:\DataLakeKit. Spark 3.5.8 Windows launcher TEMP quoting and URI-encoded native Parquet paths failed real tests.'
    }
}
