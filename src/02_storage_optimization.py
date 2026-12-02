"""Bai 2 - Storage optimization: CSV, Parquet, Snappy, partitioning."""
import argparse
import csv
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SILVER = ROOT / 'datalake' / 'silver' / 'sales'
BENCH = ROOT / 'data' / 'benchmark_storage'
OUT = ROOT / 'results'
CASES = [('A_CSV', 'csv', None, False),
         ('B_Parquet_None', 'parquet', 'uncompressed', False),
         ('C_Parquet_Snappy', 'parquet', 'snappy', False),
         ('D_Snappy_Partition', 'parquet', 'snappy', True)]
COLS = ['InvoiceNo', 'StockCode', 'Description', 'Quantity', 'InvoiceDate',
        'UnitPrice', 'CustomerID', 'Country', 'Revenue', 'year', 'month']
CSV_OPTS = {'header': 'true', 'encoding': 'UTF-8', 'quote': '"', 'escape': '"',
            'nullValue': '__DATALAKE_NULL_2026__', 'emptyValue': '',
            'timestampFormat': "yyyy-MM-dd'T'HH:mm:ss.SSSXXX",
            'ignoreLeadingWhiteSpace': 'false', 'ignoreTrailingWhiteSpace': 'false'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--master', default='spark://127.0.0.1:7077')
    args = parser.parse_args()
    if not (SILVER / '_SUCCESS').is_file():
        raise RuntimeError('Silver is not ready. Complete Bai 1 first.')
    if os.name == 'nt':
        native = ROOT / 'tools' / 'hadoop-3.3.5'
        native_bin = native / 'bin'
        if not all((native_bin / n).is_file() for n in ('hadoop.dll', 'winutils.exe')):
            raise RuntimeError('Run scripts/setup_env.ps1 first.')
        os.environ['HADOOP_HOME'] = str(native)
        os.environ['PATH'] = str(native_bin) + os.pathsep + os.environ.get('PATH', '')
    os.environ['PYSPARK_PYTHON'] = sys.executable
    os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
    os.environ['SPARK_LOCAL_IP'] = '127.0.0.1'
    from pyspark.sql import SparkSession, functions as F
    builder = (SparkSession.builder.appName('DataLake-Bai02-Storage-Optimization')
               .master(args.master)
               .config('spark.executor.memory', '1g')
               .config('spark.executor.cores', '2')
               .config('spark.cores.max', '2')
               .config('spark.executorEnv.PYSPARK_PYTHON', sys.executable)
               .config('spark.sql.shuffle.partitions', '8')
               .config('spark.sql.adaptive.enabled', 'true')
               .config('spark.sql.session.timeZone', 'Europe/London')
               .config('spark.sql.ansi.enabled', 'false')
               .config('spark.ui.showConsoleProgress', 'false'))
    if args.master.startswith('spark://127.0.0.1'):
        builder = builder.config('spark.driver.host', '127.0.0.1').config('spark.driver.bindAddress', '127.0.0.1')
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel('ERROR')
    source = None
    try:
        print('SPARK_VERSION=' + spark.version, flush=True)
        print('SPARK_MASTER=' + spark.sparkContext.master, flush=True)
        print('SPARK_APP_ID=' + spark.sparkContext.applicationId, flush=True)
        print('SPARK_WEB_UI=' + str(spark.sparkContext.uiWebUrl), flush=True)
        OUT.mkdir(exist_ok=True)
        BENCH.mkdir(parents=True, exist_ok=True)
        source = spark.read.parquet(SILVER.as_uri()).select(*COLS)
        schema = source.schema

        def signature(df):
            # Order-independent check: row count, exact decimal revenue, quantity,
            # and sum of per-row hashes over all columns (not a proof against collisions).
            return tuple(df.agg(F.count('*'), F.sum('Revenue'), F.sum('Quantity'),
                                F.sum(F.xxhash64(*COLS).cast('decimal(38,0)'))).first())

        ref = signature(source)
        assert ref[0] == 530104 and str(ref[1]) == '10666684.544000', ref
        # Protect the CSV null marker from collision with a real string value.
        collision = None
        for field in schema.fields:
            if field.dataType.simpleString() == 'string':
                expr = F.col(field.name) == CSV_OPTS['nullValue']
                collision = expr if collision is None else collision | expr
        if collision is not None:
            assert not source.filter(collision).limit(1).count(), 'CSV null marker collision'

        def load(case):
            name, fmt, _, _ = case
            path = (BENCH / name).as_uri()
            if fmt == 'csv':
                return (spark.read.schema(schema).options(**CSV_OPTS)
                        .option('multiLine', 'true').option('mode', 'FAILFAST')
                        .option('enforceSchema', 'false').csv(path).select(*COLS))
            return spark.read.parquet(path).select(*COLS)

        print('\n=== TAO 4 PHUONG AN LUU TRU ===', flush=True)
        print(f'Source rows: {ref[0]} | Revenue (GBP): {ref[1]}', flush=True)
        print('Writing benchmark copies only: data/benchmark_storage', flush=True)
        # Same two output partitions for A/B/C. D groups by year/month.
        base = source.repartition(2)
        for case in CASES:
            name, fmt, codec, partitioned = case
            path = (BENCH / name).as_uri()
            if fmt == 'csv':
                base.write.mode('overwrite').options(**CSV_OPTS).csv(path)
            else:
                frame = source.repartition('year', 'month') if partitioned else base
                writer = frame.write.mode('overwrite').option('compression', codec)
                if partitioned:
                    writer = writer.partitionBy('year', 'month')
                writer.parquet(path)
            print(name + ': WRITTEN', flush=True)

        records = []
        print('\n=== DUNG LUONG VA KIEM TRA DU LIEU ===', flush=True)
        print('Data files only (excluding _SUCCESS and CRC files).', flush=True)
        for case in CASES:
            name, fmt, _, _ = case
            files = sorted((BENCH / name).rglob('part-*.' + fmt))
            assert files, f'No output data files for {name}'
            actual = signature(load(case))
            assert actual == ref, f'Data signature mismatch for {name}: {actual} != {ref}'
            size = sum(p.stat().st_size for p in files)
            records.append({'name': name, 'format': fmt, 'compression': case[2] or 'none',
                            'partitioned': case[3], 'rows': actual[0], 'revenue_gbp': str(actual[1]),
                            'quantity_sum': actual[2], 'row_hash_sum': str(actual[3]),
                            'data_files': len(files), 'bytes': size, 'MiB': size / 1048576,
                            'signature_match': True, 'times_seconds': []})
        baseline = records[0]['bytes']
        print(f'{"Method":<21} {"Files":>5} {"Bytes":>12} {"MiB":>9} {"Saved%":>8} {"Rows":>9}')
        for r in records:
            r['saving_vs_csv_percent'] = 100 * (1 - r['bytes'] / baseline)
            print(f'{r["name"]:<21} {r["data_files"]:>5} {r["bytes"]:>12} {r["MiB"]:>9.3f} '
                  f'{r["saving_vs_csv_percent"]:>8.2f} {r["rows"]:>9}')
        print('All row counts, revenue, quantity and row-hash sums: MATCH', flush=True)

        def query(df):
            return (df.filter((F.col('year') == 2011) & (F.col('month') == 11))
                    .groupBy('Country').agg(F.count('*').alias('SalesRows'),
                                            F.sum('Revenue').alias('Revenue')).orderBy('Country'))

        expected = [tuple(r) for r in query(source).collect()]
        assert sum(r[1] for r in expected) == 83369
        # Each timed run constructs a fresh read/query and forces execution with collect.
        # No Spark DataFrame cache is used. OS/JVM caching is not reset.
        print('\n=== DO THOI GIAN TRUY VAN ===', flush=True)
        print('Query: year=2011 AND month=11; GROUP BY Country; COUNT, SUM(Revenue)', flush=True)
        print('Warm-up: 1 per method | Measured: 5 per method | Unit: seconds', flush=True)
        for case in CASES:
            assert [tuple(r) for r in query(load(case)).collect()] == expected, case[0]
        for i in range(5):
            for j in range(len(CASES)):
                idx = (i + j) % len(CASES)
                case = CASES[idx]
                t0 = time.perf_counter()
                actual = [tuple(r) for r in query(load(case)).collect()]
                elapsed = time.perf_counter() - t0
                assert actual == expected, f'Query mismatch: {case[0]}'
                records[idx]['times_seconds'].append(elapsed)
            print(f'Round {i + 1}/5: PASS', flush=True)
        print(f'{"Method":<21} {"Run1":>7} {"Run2":>7} {"Run3":>7} {"Run4":>7} {"Run5":>7} {"Median":>8}')
        for r in records:
            r['median_seconds'] = statistics.median(r['times_seconds'])
            print(f'{r["name"]:<21} ' + ' '.join(f'{t:7.3f}' for t in r['times_seconds']) + f' {r["median_seconds"]:8.3f}')
        for r in records:
            r['speedup_vs_csv'] = records[0]['median_seconds'] / r['median_seconds']
        print(f'Query result: MATCH | Sales rows: {sum(r[1] for r in expected)} | Countries: {len(expected)}', flush=True)
        print('November revenue (GBP):', sum(r[2] for r in expected), flush=True)

        print('\n=== PARTITION PRUNING ===', flush=True)
        plan_text = []
        for idx in (2, 3):
            case = CASES[idx]
            plan = query(load(case))._jdf.queryExecution().executedPlan().toString()
            plan_text.append(case[0] + '\n' + plan)
            match = re.search(r'PartitionFilters: \[([^\]]*)\]', plan)
            filters = match.group(1) if match else '(not shown in plan)'
            records[idx]['partition_filters'] = filters
            print(case[0] + ': PartitionFilters: [' + filters + ']')
        all_d = records[3]['data_files']
        selected_d = len(list((BENCH / CASES[3][0] / 'year=2011' / 'month=11').glob('part-*.parquet')))
        assert selected_d > 0 and selected_d < all_d
        assert re.search(r'year#\d+\s*=\s*2011', records[3]['partition_filters']) and re.search(r'month#\d+\s*=\s*11', records[3]['partition_filters']), 'Expected partition filters not found'
        print(f'C (no partition): {records[2]["data_files"]} candidate data files')
        print(f'D (year/month): {selected_d}/{all_d} candidate data files in target folder')
        print('Candidate files from directory layout, not measured physical I/O.')
        print('Partition pruning plan: PASS', flush=True)
        (OUT / '02_partition_plans.txt').write_text('\n\n'.join(plan_text), encoding='utf-8')
        result = {'spark_version': spark.version, 'spark_master': spark.sparkContext.master,
                  'app_id': spark.sparkContext.applicationId, 'source_rows': ref[0],
                  'query': '2011-11; group by Country; count and sum Revenue',
                  'query_rows': sum(r[1] for r in expected), 'query_revenue_gbp': str(sum(r[2] for r in expected)),
                  'runs': 5, 'warmup_per_method': 1, 'os_cache_reset': False,
                  'candidate_files_partitioned': selected_d, 'methods': records}
        (OUT / '02_storage_metrics.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        with (OUT / '02_storage_metrics.csv').open('w', newline='', encoding='utf-8-sig') as f:
            fields = ['name', 'rows', 'data_files', 'bytes', 'MiB', 'saving_vs_csv_percent', 'median_seconds', 'speedup_vs_csv']
            w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
            w.writeheader(); w.writerows(records)
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        labels = ['CSV', 'Parquet\nuncompressed', 'Parquet\nSnappy', 'Snappy\npartitioned']
        fig, axes = plt.subplots(1, 2, figsize=(12, 5))
        for ax, key, title, ylabel in [(axes[0], 'MiB', 'Data file size', 'MiB'),
                                       (axes[1], 'median_seconds', 'Query time (median of 5)', 'Seconds')]:
            vals = [r[key] for r in records]
            bars = ax.bar(labels, vals)
            ax.bar_label(bars, fmt='%.3f', padding=3)
            ax.set_ylim(0, max(vals) * 1.20)
            ax.set_title(title); ax.set_ylabel(ylabel)
            ax.grid(axis='y', alpha=.2)
        fig.suptitle('Online Retail - Storage optimization (530,104 rows)')
        fig.tight_layout()
        fig.savefig(OUT / '02_storage_comparison.png', dpi=160, bbox_inches='tight')
        plt.close(fig)
        print('\nResults: results/02_storage_metrics.json, .csv')
        print('Plans: results/02_partition_plans.txt')
        print('Chart: results/02_storage_comparison.png')
        print('PRACTICE_02_RESULT=PASS', flush=True)
    finally:
        spark.stop()


if __name__ == '__main__':
    main()
