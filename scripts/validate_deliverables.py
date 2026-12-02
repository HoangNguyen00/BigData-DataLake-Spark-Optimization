"""Read-only artifact checks and a real --hold-ui lifecycle integration test."""
import hashlib
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]

def hold_test():
    log=ROOT/'logs/04_hold_ui_test.log'
    with log.open('w',encoding='utf-8') as output:
        proc=subprocess.Popen([sys.executable,str(ROOT/'src/04_performance_monitoring.py'),'--hold-ui'],
                              cwd=ROOT,stdin=subprocess.PIPE,stdout=output,stderr=subprocess.STDOUT,text=True)
        try:
            deadline=time.monotonic()+180
            while time.monotonic()<deadline:
                content=log.read_text(encoding='utf-8')
                if 'HOLD_UI_READY' in content: break
                if proc.poll() is not None: raise RuntimeError('hold process exited early; inspect '+str(log))
                time.sleep(.5)
            else: raise TimeoutError('hold-ui readiness timeout')
            line=next(x for x in content.splitlines() if x.startswith('SPARK_WEB_UI='))
            ui=line.split('=',1)[1]
            app=next(x.split('=',1)[1] for x in content.splitlines() if x.startswith('SPARK_APP_ID='))
            with urllib.request.urlopen(ui+'/api/v1/applications/'+app+'/storage/rdd',timeout=10) as response:
                cache=json.load(response)
            assert cache and any(x['numCachedPartitions']>0 for x in cache),cache
            assert proc.poll() is None
            proc.communicate('\n',timeout=60)
            assert proc.returncode==0
            assert 'HOLD_UI_RELEASED' in log.read_text(encoding='utf-8')
            result={'result':'PASS','cache_retained_before_enter':True,'session_live_before_enter':True,
                    'exit_code_after_enter':proc.returncode,'app_id':app,'ui':ui}
            (ROOT/'logs/hold_ui_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            print(result)
        finally:
            if proc.poll() is None:
                proc.communicate('\n',timeout=60)

def artifacts():
    before=json.loads((ROOT/'logs/protected_before.json').read_text())
    changed=[name for name,h in before.items() if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h]
    assert not changed,changed
    for n,name in [('03','optimization_metrics'),('04','performance_metrics'),('05','retail_summary')]:
        obj=json.loads((ROOT/f'results/{n}_{name}.json').read_text(encoding='utf-8'))
        assert obj['result']=='PASS'
    from PIL import Image
    for name in ['03_optimization_comparison.png','05_retail_dashboard.png']:
        with Image.open(ROOT/'results'/name) as im: im.verify()
    for folder in ['results','results/filtered_france']:
        summary=json.loads((ROOT/folder/'05_retail_summary.json').read_text(encoding='utf-8'))
        expected=Decimal(summary['kpi']['positive_sales_revenue_gbp'])
        for table in ['monthly_sales','country_sales','product_sales']:
            with (ROOT/folder/f'05_{table}.csv').open(encoding='utf-8-sig',newline='') as stream:
                rows=list(csv.DictReader(stream))
            assert sum((Decimal(r['Revenue']) for r in rows),Decimal(0))==expected
            if table!='product_sales': assert sum(int(r['SalesRows']) for r in rows)==summary['kpi']['sales_rows']
            else: assert sum(int(r['Units']) for r in rows)==summary['kpi']['units']
        with Image.open(ROOT/folder/'05_retail_dashboard.png') as im: im.verify()
    events=list((ROOT/'logs/events04').glob('app-*'))
    assert events
    for event in events:
        if event.name.endswith('.inprogress'): continue
        with event.open(encoding='utf-8') as f:
            records=[json.loads(line) for line in f]
        assert any(x['Event']=='SparkListenerApplicationEnd' for x in records)
    result={'protected_files_verified':len(before),'changed':changed,'json_and_png':'PASS','event_logs':'PASS'}
    (ROOT/'logs/artifact_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(result)

if __name__=='__main__':
    if '--hold-test' in sys.argv: hold_test()
    else: artifacts()
