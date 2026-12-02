"""Real regression runs in ignored fixtures; never writes the report baselines."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
original=ROOT.with_name('06_BaiTapNhom')
fixture=ROOT/'portable_build/review_fix/apps'
fixture.mkdir(parents=True,exist_ok=True)
for name in ['silver/sales','gold']:
    dest=fixture/'datalake'/name
    if not dest.exists(): shutil.copytree(original/'datalake'/name,dest)
out=fixture/'results'; out.mkdir(exist_ok=True)
for file in (original/'results').glob('05_*'):
    if file.is_file() and not (out/file.name).exists(): shutil.copy2(file,out/file.name)
shutil.copy2(original/'results/01_datalake_summary.json',out/'01_datalake_summary.json')
sys.path.insert(0,str(ROOT/'src'))
import practice_common as common
common.ROOT=fixture; common.OUT=out; common.SILVER=fixture/'datalake/silver/sales'
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'src'/(name+'.py'))
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
if '--03' in sys.argv:
    load('03_spark_optimization').main()
else:
    m=load('05_retail_analytics_app'); checks=[]
    cases=[('full',[]),('france',['--year','2011','--month','11','--country','France']),
           ('year',['--year','2011']),('month',['--month','11']),('empty',['--country','NO_SUCH_COUNTRY_REVIEW'])]
    for name,args in cases:
        previous={p:digest(p) for p in out.glob('05_*') if p.is_file()}
        old=set((out/'filtered').glob('*')) if (out/'filtered').exists() else set()
        sys.argv=['05',*args]; m.main()
        if args:
            new=set((out/'filtered').glob('*'))-old; assert len(new)==1
            actual=new.pop()
            assert all(digest(p)==h for p,h in previous.items()),'Filtered run overwrote full outputs'
        else: actual=out
        summary=json.loads((actual/'05_retail_summary.json').read_text(encoding='utf-8'))
        if name=='full': assert summary['kpi']['sales_rows']==530104 and summary['kpi']['positive_sales_revenue_gbp']=='10666684.544000'
        if name=='france': assert summary['kpi']['sales_rows']==1544 and summary['kpi']['positive_sales_revenue_gbp']=='31758.710000'
        if name=='year': assert all(x['year']==2011 for x in summary['monthly_sales'])
        if name=='month': assert all(x['month']==11 for x in summary['monthly_sales'])
        for table,fields in [('monthly_sales',['year','month','SalesRows','Revenue']),('country_sales',['Country','SalesRows','Revenue']),('product_sales',['StockCode','Units','Revenue'])]:
            with (actual/('05_'+table+'.csv')).open(encoding='utf-8-sig') as f:
                reader=csv.DictReader(f); assert reader.fieldnames==fields; rows=list(reader)
            if name=='empty': assert not rows and summary['kpi']['sales_rows']==0
        checks.append({'case':name,'result':'PASS','kpi':summary['kpi'],'output':str(actual.relative_to(fixture))})
    sys.argv=['05','--month','13']
    try: m.main(); raise AssertionError('Invalid month accepted')
    except SystemExit as exc: assert exc.code==2
    checks.append({'case':'invalid_month','result':'PASS','exit_code':2})
    (fixture/'05_regression.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print('F03_REGRESSION=PASS',flush=True)
