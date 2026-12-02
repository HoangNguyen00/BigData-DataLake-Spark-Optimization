"""Missing-Silver dependency recovery, on the explicitly isolated test copy."""
import argparse
import json
import os
from pathlib import Path
import subprocess

R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--kit',required=True); a=p.parse_args()
kit=Path(a.kit).resolve(); assert kit.is_relative_to(R/'portable_build')
env=os.environ.copy(); env.update(PORTABLE_AUTOMATED='1',HTTP_PROXY='http://127.0.0.1:9',HTTPS_PROXY='http://127.0.0.1:9',NO_PROXY='127.0.0.1,localhost')
def run(command,log):
    with (R/'portable_build/logs'/log).open('w',encoding='utf-8') as stream:
        status=subprocess.run(['cmd.exe','/d','/c',*command],cwd=kit,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=240).returncode
    assert status==0,(command,status)
data=(kit/'datalake').resolve(); saved=(kit/'datalake_dependency_fixture_saved').resolve()
assert data.is_relative_to(kit) and saved.is_relative_to(kit) and data.exists() and not saved.exists()
run(['02_START_SPARK.bat'],'dependency_cluster_start.log')
data.rename(saved)
try:
    run(['03_RUN_PRACTICES.bat','-Choice','5','-Year','2011','-Month','11','-Country','France'],'dependency_recovery.log')
    newest=max((kit/'runs').glob('*/run_manifest.json'),key=lambda p:p.stat().st_mtime)
    result=json.loads(newest.read_text()); assert result['practices']==[1,5] and result['result']=='PASS',result
    summary=json.loads((newest.parent/'results/05_retail_summary.json').read_text())
    assert summary['kpi']['sales_rows']==1544 and summary['kpi']['positive_sales_revenue_gbp']=='31758.710000'
finally:
    assert not data.exists(); saved.rename(data)
    run(['05_STOP_SPARK.bat'],'dependency_cluster_stop.log')
(R/'portable_build/logs/dependency_validation.json').write_text(json.dumps({'result':'PASS','practices':[1,5],'filtered_sales_rows':1544},indent=2),encoding='utf-8')
print('DEPENDENCY_RECOVERY=PASS')
