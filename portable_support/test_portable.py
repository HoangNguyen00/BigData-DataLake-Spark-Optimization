"""Exercise BAT entrypoints in a clean test copy, without touching original cluster."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

R=Path(__file__).resolve().parents[1]; L=R/'portable_build/logs'
def main():
    p=argparse.ArgumentParser(); p.add_argument('--kit',required=True); p.add_argument('--phase',choices=['post','relocated'],default='post'); a=p.parse_args()
    kit=Path(a.kit).resolve(); assert kit.is_relative_to(R/'portable_build')
    env=os.environ.copy(); env.update(PORTABLE_AUTOMATED='1',HTTP_PROXY='http://127.0.0.1:9',HTTPS_PROXY='http://127.0.0.1:9',NO_PROXY='127.0.0.1,localhost')
    def run(args,label,expected=0,input=None):
        with (L/(label+'.log')).open('w',encoding='utf-8') as stream:
            code=subprocess.run(['cmd.exe','/d','/c',*args],cwd=kit,env=env,stdout=stream,stderr=subprocess.STDOUT,input=input,text=True,timeout=600).returncode
        assert (code==0)==(expected==0),(label,code)
        print(label,code,flush=True)
    if a.phase=='relocated':
        run(['01_SETUP.bat'],'relocated_setup')
        run(['02_START_SPARK.bat'],'relocated_start')
        run(['06_CHECK_SYSTEM.bat'],'relocated_system_check')
        run(['03_RUN_PRACTICES.bat','-Choice','5','-Year','2011','-Month','11','-Country','France'],'relocated_filtered')
        run(['05_STOP_SPARK.bat'],'relocated_stop')
    else:
        run(['02_START_SPARK.bat'],'duplicate_start')
        run(['03_RUN_PRACTICES.bat','-Choice','7'],'menu_system_check')
        run(['04_OPEN_SPARK_UI.bat','-NoOpen'],'ui_url_test')
        run(['03_RUN_PRACTICES.bat'],'menu_exit',input='0\n')
        run(['03_RUN_PRACTICES.bat','-Choice','9'],'invalid_menu_choice',expected=1)
        with (L/'portable_hold_ui.log').open('w',encoding='utf-8') as stream:
            proc=subprocess.Popen(['cmd.exe','/d','/c','03_RUN_PRACTICES.bat','-Choice','4','-HoldUI'],cwd=kit,env=env,stdin=subprocess.PIPE,stdout=stream,stderr=subprocess.STDOUT,text=True)
            try:
                until=time.monotonic()+180
                while time.monotonic()<until:
                    content=(L/'portable_hold_ui.log').read_text(encoding='utf-8',errors='replace')
                    if 'HOLD_UI_READY' in content: break
                    assert proc.poll() is None,'Hold UI exited early'
                    time.sleep(.5)
                else: raise TimeoutError('Hold UI readiness')
                line=next(x for x in content.splitlines() if x.startswith('HOLD_UI_READY'))
                parts=[x.strip() for x in line.split('|')]; url,app=parts[-2:]
                with urllib.request.urlopen(url+'/api/v1/applications/'+app+'/storage/rdd') as resp: storage=json.load(resp)
                assert storage and any(x['numCachedPartitions']>0 for x in storage)
                proc.communicate('\n',timeout=60); assert proc.returncode==0
            finally:
                if proc.poll() is None: proc.communicate('\n',timeout=60)
        run(['05_STOP_SPARK.bat'],'clean_final_stop')
        run(['05_STOP_SPARK.bat'],'idempotent_stop')
    (L/(a.phase+'_validation.json')).write_text(json.dumps({'result':'PASS','phase':a.phase,'kit':str(kit),'network':'pip no-index/no-cache; HTTP(S) proxies blackholed for this harness, loopback allowed; Windows network not disabled'},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': main()
