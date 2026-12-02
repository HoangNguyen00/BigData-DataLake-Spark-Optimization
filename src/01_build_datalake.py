"""Bai 1: Build a local Bronze/Silver/Gold Data Lake with Apache Spark."""
import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'data' / 'raw' / 'online_retail.csv'
BRONZE = ROOT / 'datalake' / 'bronze' / 'online_retail'
SILVER = ROOT / 'datalake' / 'silver' / 'sales'
REJECTED = ROOT / 'datalake' / 'silver' / 'excluded'
GOLD = ROOT / 'datalake' / 'gold'
COLS = ['InvoiceNo', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'UnitPrice', 'CustomerID', 'Country']
EXPECTED = 541909


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--master', default='spark://127.0.0.1:7077')
    args = parser.parse_args()
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    if os.name == 'nt':
        native_home = ROOT / 'tools' / 'hadoop-3.3.5'
        native_bin = native_home / 'bin'
        if not all((native_bin / f).is_file() for f in ('hadoop.dll', 'winutils.exe')):
            raise RuntimeError('Run scripts/setup_env.ps1 first.')
        os.environ['HADOOP_HOME'] = str(native_home)
        os.environ['PATH'] = str(native_bin) + os.pathsep + os.environ.get('PATH', '')
    os.environ['PYSPARK_PYTHON'] = sys.executable
    os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
    if args.master.startswith('spark://127.0.0.1') or args.master.startswith('local'):
        os.environ['SPARK_LOCAL_IP'] = '127.0.0.1'
    from pyspark.sql import SparkSession, functions as F, types as T
    builder = (SparkSession.builder.appName('DataLake-Bai01-Bronze-Silver-Gold')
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
    raw = tagged = None
    try:
        print('SPARK_VERSION=' + spark.version, flush=True)
        print('SPARK_MASTER=' + spark.sparkContext.master, flush=True)
        print('SPARK_APP_ID=' + spark.sparkContext.applicationId, flush=True)
        print('SPARK_WEB_UI=' + str(spark.sparkContext.uiWebUrl), flush=True)

        # Bronze is an exact copy of the converted CSV, not a modified source.
        BRONZE.mkdir(parents=True, exist_ok=True)
        bronze_file = BRONZE / SOURCE.name
        shutil.copyfile(SOURCE, bronze_file)
        digest = sha256(SOURCE)
        assert sha256(bronze_file) == digest, 'Bronze copy checksum mismatch'
        schema = T.StructType([T.StructField(c, T.StringType(), True) for c in COLS])
        raw = (spark.read.schema(schema).option('header', True)
               .option('multiLine', True).option('quote', '"').option('escape', '"')
               .option('mode', 'FAILFAST').option('enforceSchema', False)
               .csv(bronze_file.as_uri()).cache())
        n_raw = raw.count()
        assert n_raw == EXPECTED, f'Expected {EXPECTED} rows, got {n_raw}'
        print('\n=== BRONZE - DU LIEU GOC ===')
        print('Path: datalake/bronze/online_retail/online_retail.csv')
        print('Rows:', n_raw, '| Columns:', len(raw.columns))
        print('Bytes:', bronze_file.stat().st_size)
        print('SHA-256:', digest)
        print('Source and Bronze checksum: MATCH')
        raw.select('InvoiceNo', 'StockCode', 'Quantity', 'InvoiceDate', 'UnitPrice', 'Country').show(5, truncate=20)

        # Retain the raw identifiers as strings; normalize types in Silver.
        typed = raw.select(
            F.trim('InvoiceNo').alias('InvoiceNo'), F.trim('StockCode').alias('StockCode'),
            F.trim('Description').alias('Description'), F.col('Quantity').cast('int').alias('Quantity'),
            F.to_timestamp('InvoiceDate', 'yyyy-MM-dd HH:mm:ss').alias('InvoiceDate'),
            F.col('UnitPrice').cast('decimal(18,6)').alias('UnitPrice'),
            F.trim('CustomerID').alias('CustomerID'), F.trim('Country').alias('Country'))
        def empty(col):
            return F.col(col).isNull() | (F.trim(F.col(col)) == '')
        invalid = (empty('InvoiceNo') | empty('StockCode') | empty('Country') |
                   F.col('InvoiceDate').isNull() | F.col('Quantity').isNull() | F.col('UnitPrice').isNull())
        tagged = typed.withColumn('quality_status',
            F.when(invalid, 'INVALID_REQUIRED_FIELD')
             .when(F.upper(F.col('InvoiceNo')).startswith('C'), 'CANCELLED_INVOICE')
             .when(F.col('Quantity') <= 0, 'NON_POSITIVE_QUANTITY')
             .when(F.col('UnitPrice') <= 0, 'NON_POSITIVE_PRICE')
             .otherwise('VALID_SALE')).cache()
        counts = {r['quality_status']: r['count'] for r in tagged.groupBy('quality_status').count().collect()}
        valid_count = counts.get('VALID_SALE', 0)
        assert valid_count > 0 and sum(counts.values()) == n_raw
        sales = (tagged.filter(F.col('quality_status') == 'VALID_SALE').drop('quality_status')
                 .withColumn('Revenue', (F.col('Quantity') * F.col('UnitPrice')).cast('decimal(28,6)'))
                 .withColumn('year', F.year('InvoiceDate')).withColumn('month', F.month('InvoiceDate')))
        missing_customer = sales.filter(empty('CustomerID')).count()
        missing_description = sales.filter(empty('Description')).count()
        print('\n=== SILVER - KIEM TRA VA LAM SACH DU LIEU ===')
        print('Bronze rows:', n_raw)
        for label in ['INVALID_REQUIRED_FIELD', 'CANCELLED_INVOICE', 'NON_POSITIVE_QUANTITY', 'NON_POSITIVE_PRICE', 'VALID_SALE']:
            print(f'{label}: {counts.get(label, 0)}')
        print('Excluded rows:', n_raw - valid_count)
        print('Valid sales without CustomerID:', missing_customer, '(retained)')
        print('Valid sales without Description:', missing_description, '(retained)')
        print('Exact duplicate rows are not automatically removed.')
        print('Row accounting: PASS')

        # Separate valid sales from other transaction types; all Bronze rows remain available.
        (sales.repartition('year', 'month').write.mode('overwrite')
         .option('compression', 'snappy').partitionBy('year', 'month').parquet(SILVER.as_uri()))
        (tagged.filter(F.col('quality_status') != 'VALID_SALE').write.mode('overwrite')
         .option('compression', 'snappy').parquet(REJECTED.as_uri()))
        silver = spark.read.parquet(SILVER.as_uri())
        excluded_count = spark.read.parquet(REJECTED.as_uri()).count()
        assert silver.count() == valid_count and excluded_count == n_raw - valid_count
        partition_dirs = sorted(p.relative_to(SILVER).as_posix() for p in SILVER.glob('year=*/month=*') if p.is_dir())
        print('\n=== SILVER - PARQUET VA PHAN VUNG ===')
        print('Path: datalake/silver/sales')
        print('Format: Parquet | Compression: Snappy')
        print('Partition columns: year, month')
        print('Number of month directories:', len(partition_dirs))
        print('Example directories:', ', '.join(partition_dirs[:3]))
        print('Readback rows:', valid_count, '| Excluded readback rows:', excluded_count)
        silver.groupBy('year', 'month').count().orderBy('year', 'month').show(20)

        # Gold: independent aggregates; all represent positive valid sales, not net sales.
        monthly = silver.groupBy('year', 'month').agg(F.count('*').alias('SalesRows'), F.sum('Revenue').alias('Revenue'))
        country = silver.groupBy('Country').agg(F.count('*').alias('SalesRows'), F.sum('Revenue').alias('Revenue'))
        product = silver.groupBy('StockCode').agg(F.sum('Quantity').alias('Units'), F.sum('Revenue').alias('Revenue'))
        for name, frame in [('monthly_sales', monthly), ('country_sales', country), ('product_sales', product)]:
            frame.coalesce(1).write.mode('overwrite').option('compression', 'snappy').parquet((GOLD / name).as_uri())
        monthly_saved = spark.read.parquet((GOLD / 'monthly_sales').as_uri())
        country_saved = spark.read.parquet((GOLD / 'country_sales').as_uri())
        product_saved = spark.read.parquet((GOLD / 'product_sales').as_uri())
        totals = silver.agg(F.count('*').alias('rows'), F.sum('Revenue').alias('revenue')).first()
        for frame in (monthly_saved, country_saved, product_saved):
            assert frame.agg(F.sum('Revenue')).first()[0] == totals['revenue'], 'Gold revenue mismatch'
        assert monthly_saved.agg(F.sum('SalesRows')).first()[0] == valid_count
        print('\n=== GOLD - DU LIEU TONG HOP ===')
        print('Tables: monthly_sales, country_sales, product_sales')
        print('Valid sales rows:', valid_count)
        print('Gross positive sales revenue (GBP):', totals['revenue'])
        print('Top 5 countries by revenue:')
        country_saved.orderBy(F.desc('Revenue'), 'Country').show(5, truncate=20)
        print('Gold revenue reconciliation: PASS')
        result = {'spark_version': spark.version, 'spark_master': spark.sparkContext.master,
                  'app_id': spark.sparkContext.applicationId, 'bronze_rows': n_raw,
                  'bronze_sha256': digest, 'quality_counts': counts, 'silver_rows': valid_count,
                  'excluded_rows': excluded_count, 'missing_customer_retained': missing_customer,
                  'missing_description_retained': missing_description, 'partition_dirs': partition_dirs,
                  'revenue_gbp': str(totals['revenue']), 'gold_reconciliation': 'PASS'}
        (ROOT / 'results').mkdir(exist_ok=True)
        (ROOT / 'results' / '01_datalake_summary.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print('PRACTICE_01_RESULT=PASS', flush=True)
    finally:
        if tagged is not None:
            tagged.unpersist()
        if raw is not None:
            raw.unpersist()
        spark.stop()


if __name__ == '__main__':
    main()
