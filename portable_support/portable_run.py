"""Deployment adapter: unchanged practice modules, isolated rerun directory."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
NAMES=['01_build_datalake','02_storage_optimization','03_spark_optimization','04_performance_monitoring','05_retail_analytics_app']
def main():
    p=argparse.ArgumentParser(); p.add_argument('choice',type=int,choices=range(1,7))
    p.add_argument('--hold-ui',action='store_true'); p.add_argument('--year',type=int); p.add_argument('--month',type=int); p.add_argument('--country')
    a=p.parse_args(); target=ROOT/'runs'/time.strftime('%Y%m%d_%H%M%S')
    if target.exists(): target=target.with_name(target.name+'_'+str(time.time_ns()))
    target.mkdir(parents=True)
    for folder in ['results','logs','data/raw','tools/hadoop-3.3.5/bin']: (target/folder).mkdir(parents=True,exist_ok=True)
    for file in (ROOT/'runtime/hadoop/bin').glob('*'): shutil.copy2(file,target/'tools/hadoop-3.3.5/bin'/file.name)
    for file in (ROOT/'data/raw').glob('*'): shutil.copy2(file,target/'data/raw'/file.name)
    if a.choice not in (1,6) and (ROOT/'datalake').is_dir(): shutil.copytree(ROOT/'datalake',target/'datalake')
    if (ROOT/'results/01_datalake_summary.json').exists(): shutil.copy2(ROOT/'results/01_datalake_summary.json',target/'results')
    # Resource/algorithm settings remain unchanged. Only deployment master is routed.
    from pyspark.sql import SparkSession
    original=SparkSession.Builder.master
    def route(builder,url): return original(builder,os.environ['PORTABLE_SPARK_MASTER'] if url.startswith('spark://') else url)
    SparkSession.Builder.master=route
    import practice_common
    practice_common.ROOT=target; practice_common.OUT=target/'results'; practice_common.SILVER=target/'datalake/silver/sales'
    sequence=list(range(1,6)) if a.choice==6 else [a.choice]
    if a.choice not in (1,6) and not (target/'datalake/silver/sales/_SUCCESS').exists(): sequence.insert(0,1)
    print('RERUN_DIRECTORY='+str(target),flush=True)
    for number in sequence:
        name=NAMES[number-1]; spec=importlib.util.spec_from_file_location(name,ROOT/'src'/(name+'.py'))
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        module.ROOT=target
        replacements={'SOURCE':target/'data/raw/online_retail.csv','BRONZE':target/'datalake/bronze/online_retail',
                      'SILVER':target/'datalake/silver/sales','REJECTED':target/'datalake/silver/excluded',
                      'GOLD':target/'datalake/gold','BENCH':target/'data/benchmark_storage','OUT':target/'results'}
        for key,value in replacements.items():
            if hasattr(module,key): setattr(module,key,value)
        sys.argv=[str(ROOT/'src'/(name+'.py'))]
        if number in (1,2): sys.argv+=['--master',os.environ['PORTABLE_SPARK_MASTER']]
        if number==4 and a.hold_ui: sys.argv+=['--hold-ui']
        if number==5:
            for option,value in [('year',a.year),('month',a.month),('country',a.country)]:
                if value is not None: sys.argv+=['--'+option,str(value)]
        module.main()
    (target/'run_manifest.json').write_text(json.dumps({'result':'PASS','practices':sequence,'master':os.environ['PORTABLE_SPARK_MASTER']},indent=2),encoding='utf-8')
    print('PORTABLE_RUN_RESULT=PASS',flush=True)
if __name__=='__main__': main()
