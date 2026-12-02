"""Clean source-checkout restore, interrupted install and corrupted-wheel recovery."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]; base=ROOT/'portable_build/review_fix'; kit=base/'clean_checkout'
original=ROOT.with_name('06_BaiTapNhom'); cache=original/'portable_build/downloads'
kit.mkdir(parents=True,exist_ok=True)
for name in ['src','scripts','portable_support','docs','results']:
    shutil.copytree(ROOT/name,kit/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
for name in ['requirements-lock.txt','requirements.txt','README.md']: shutil.copy2(ROOT/name,kit/name)
env=os.environ.copy(); env['PYTHONUTF8']='1'; env['PYTHONDONTWRITEBYTECODE']='1'
command=[sys.executable,str(kit/'portable_support/restore_build_inputs.py'),'--cache',str(cache),'--data',str(original/'data/raw')]
def run(label,extra=(),expected=0):
    with (base/(label+'.log')).open('w',encoding='utf-8') as f:
        status=subprocess.run(command+list(extra),cwd=kit,env=env,stdout=f,stderr=subprocess.STDOUT).returncode
    assert (status==0)==(expected==0),(label,status)
    print(label,status,flush=True)
resume='--resume' in sys.argv
if not resume:
    run('restore_interrupted_creation',['--simulate-interruption','after-env-created'],1)
    assert not (kit/'.venv').exists() and (kit/'.venv.preparing/Scripts/python.exe').exists()
# Mutate only private fixture copies; the reviewed external cache stays untouched.
if not resume:
    for pattern in ['cycler-*.whl','pyspark-*.whl']:
        file=next((kit/'portable_build/downloads/wheels').glob(pattern))
        with file.open('ab') as f: f.write(b'REVIEW_TEST_CORRUPTION')
    run('restore_interrupted_install',['--simulate-interruption','after-install'],1)
    assert not (kit/'.venv').exists()
run('restore_resumed')
assert (kit/'.venv/Scripts/python.exe').exists()
metadata=list((kit/'.venv/Lib/site-packages').glob('*.dist-info/METADATA'))
before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in metadata}
run('restore_healthy_rerun')
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in before.items())
proof=json.loads((kit/'portable_build/downloads/wheels/pyspark-3.5.8-py2.py3-none-any.whl.build.json').read_text())
assert proof['built_from_verified_source'] and proof['source_sha256']=='54cca0767b21b40e3953ad1d30f8601c53abf9cbda763653289cdcfcac52313c'
assert list((kit/'portable_build/downloads/wheels').glob('*.rejected.*'))
result={'result':'PASS','new_checkout':True,'interrupted_creation_recovered':True,'interrupted_install_recovered':True,
        'corrupt_wheels_quarantined':True,'healthy_env_metadata_preserved':True,'pyspark_build':proof}
(base/'restore_regression.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('F04_F05_RESTORE=PASS',flush=True)
