"""Smoke test: actual native loading and partitioned Parquet write/read."""
import argparse
import os
import sys
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument('--master', default='local[2]')
args = parser.parse_args()
assert Path(os.environ['HADOOP_HOME']).resolve() == (root / 'tools' / 'hadoop-3.3.5').resolve()
assert Path(sys.executable).resolve() == (root / '.venv' / 'Scripts' / 'python.exe').resolve()
assert Path(os.environ['HADOOP_HOME'], 'bin', 'hadoop.dll').is_file()
spark = (SparkSession.builder.appName('DataLake-Parquet-Smoke-Test').master(args.master)
         .config('spark.driver.host', '127.0.0.1').config('spark.driver.bindAddress', '127.0.0.1')
         .config('spark.executor.memory', '1g').config('spark.executor.cores', '2')
         .config('spark.cores.max', '2').config('spark.sql.shuffle.partitions', '2')
         .config('spark.ui.showConsoleProgress', 'false').getOrCreate())
try:
    spark.sparkContext.setLogLevel('ERROR')
    jvm = spark.sparkContext._jvm
    native = jvm.org.apache.hadoop.util.NativeCodeLoader.isNativeCodeLoaded()
    print('PYTHON=' + sys.executable, flush=True)
    print('SPARK_VERSION=' + spark.version, flush=True)
    print('SPARK_MASTER=' + spark.sparkContext.master, flush=True)
    print('HADOOP_VERSION=' + jvm.org.apache.hadoop.util.VersionInfo.getVersion(), flush=True)
    print('HADOOP_NATIVE_LOADED=' + str(native), flush=True)
    if not native:
        raise RuntimeError('Hadoop native library could not load; check DLL dependencies and PATH.')
    path = root / 'results' / '_parquet_smoke'
    df = spark.range(100).withColumn('bucket', F.col('id') % 2)
    df.write.mode('overwrite').option('compression','snappy').partitionBy('bucket').parquet(path.as_uri())
    actual = spark.read.parquet(path.as_uri())
    rows = actual.count()
    total = actual.agg(F.sum('id')).first()[0]
    print('PARQUET_ROWS=' + str(rows))
    print('PARQUET_ID_SUM=' + str(total))
    actual.groupBy('bucket').count().orderBy('bucket').show()
    assert rows == 100 and total == 4950
    assert (path / 'bucket=0').is_dir() and (path / 'bucket=1').is_dir()
    print('PARQUET_TEST=PASS', flush=True)
finally:
    spark.stop()
