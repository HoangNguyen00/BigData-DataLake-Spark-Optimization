"""Shared runtime and report helpers; never writes Data Lake inputs."""
import csv
import json
import sys
from pathlib import Path
from pyspark.sql import SparkSession, functions as F

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results'
SILVER = ROOT / 'datalake/silver/sales'

def session(name, event=False):
    b = (SparkSession.builder.master('spark://127.0.0.1:7077').appName(name)
         .config('spark.executor.memory', '1g').config('spark.executor.cores', '2')
         .config('spark.cores.max', '2').config('spark.executorEnv.PYSPARK_PYTHON', sys.executable)
         .config('spark.driver.host', '127.0.0.1').config('spark.driver.bindAddress', '127.0.0.1')
         .config('spark.sql.shuffle.partitions', '8').config('spark.sql.session.timeZone', 'Europe/London')
         .config('spark.ui.showConsoleProgress', 'false'))
    if event:
        p = ROOT / 'logs/events04'; p.mkdir(parents=True, exist_ok=True)
        b = b.config('spark.eventLog.enabled', 'true').config('spark.eventLog.compress', 'false').config('spark.eventLog.dir', p.as_uri())
    s = b.getOrCreate(); s.sparkContext.setLogLevel('ERROR')
    print('SPARK_APP_ID=' + s.sparkContext.applicationId, flush=True)
    print('SPARK_MASTER=' + s.sparkContext.master, flush=True)
    print('SPARK_WEB_UI=' + str(s.sparkContext.uiWebUrl), flush=True)
    return s

def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str), encoding='utf-8')

def save_csv(path, rows, fieldnames=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        fields = fieldnames or (list(rows[0]) if rows else None)
        if fields:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def signature(df):
    return tuple(df.agg(F.count('*'), F.sum('Revenue'), F.sum('Quantity'),
                        F.sum(F.xxhash64(*df.columns).cast('decimal(38,0)'))).first())

def collect(df):
    return [r.asDict() for r in df.collect()]

def plot_setup():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    return plt
