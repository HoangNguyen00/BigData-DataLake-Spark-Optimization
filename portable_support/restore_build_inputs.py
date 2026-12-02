"""Restore ignored build inputs for a source checkout; never run benchmarks.

Requires Windows x64 and Python 3.11.9. --check-cache is strictly read-only.
The original project environment is never copied into a checkout.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''): h.update(block)
    return h.hexdigest()
def same_or_copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        if sha(source)!=sha(target): raise RuntimeError('Existing file differs; preserved: '+str(target))
    else: shutil.copy2(source,target)
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--cache',type=Path); p.add_argument('--data',type=Path)
    p.add_argument('--check-cache',action='store_true'); a=p.parse_args()
    pins=json.loads((ROOT/'docs/PINNED_RUNTIME_SOURCES.json').read_text(encoding='utf-8'))
    data=json.loads((ROOT/'docs/DATA_SOURCE.json').read_text(encoding='utf-8'))
    if a.check_cache:
        if not a.cache or not a.data: p.error('--check-cache requires --cache and --data')
        for item in pins:
            assert sha(a.cache/item['file'])==item['sha256'],item['file']
        for item in data['files']: assert sha(a.data/item['file'])==item['sha256'],item['file']
        wheelpins=json.loads((ROOT/'docs/WHEEL_SOURCES.json').read_text())
        for item in wheelpins: assert sha(a.cache/'wheels'/item['wheel'])==item['wheel_sha256'],item['wheel']
        print('BUILD_INPUT_CACHE=PASS; read-only; no download/install/benchmark'); return
    if os.name!='nt' or sys.maxsize<2**32 or sys.version_info[:3]!=(3,11,9): raise RuntimeError('Use Windows x64 and Python 3.11.9; existing interpreters are not changed')
    if shutil.disk_usage(ROOT).free<12*1024**3: raise RuntimeError('Need 12 GiB free to restore/build inputs')
    downloads=ROOT/'portable_build/downloads'; downloads.mkdir(parents=True,exist_ok=True)
    for item in pins:
        target=downloads/item['file']
        if a.cache: same_or_copy(a.cache/item['file'],target)
        elif not target.exists():
            temp=target.with_suffix(target.suffix+'.partial')
            with urllib.request.urlopen(item['url'],timeout=120) as src,temp.open('wb') as out: shutil.copyfileobj(src,out)
            if sha(temp)!=item['sha256']: raise RuntimeError('Download differs from pinned SHA; partial kept: '+str(temp))
            temp.rename(target)
        if sha(target)!=item['sha256']: raise RuntimeError('Pinned checksum mismatch: '+str(target))
    (downloads/'sources.json').write_text(json.dumps(pins,indent=2),encoding='utf-8')
    envpython=ROOT/'.venv/Scripts/python.exe'; fresh=not envpython.exists()
    if fresh: subprocess.run([sys.executable,'-m','venv',str(ROOT/'.venv')],check=True)
    def run(*args): subprocess.run([str(envpython),*map(str,args)],check=True,cwd=ROOT)
    wheels=downloads/'wheels'; wheels.mkdir(exist_ok=True)
    if a.cache and (a.cache/'wheels').exists():
        for file in (a.cache/'wheels').glob('*.whl'): same_or_copy(file,wheels/file.name)
    elif fresh: run('-m','pip','wheel','--no-cache-dir','--wheel-dir',wheels,'-r',ROOT/'requirements-lock.txt')
    if fresh: run('-m','pip','install','--no-index','--no-cache-dir','--find-links',wheels,'-r',ROOT/'requirements-lock.txt')
    # Existing environments are checked, never upgraded or reinstalled.
    run('-c',"import importlib.metadata as m; from pathlib import Path; a=Path('requirements-lock.txt').read_text().splitlines(); assert all(m.version(x.split('==')[0])==x.split('==')[1] for x in a if '==' in x)")
    run('-m','pip','check')
    same_or_copy(ROOT/'requirements-lock.txt',ROOT/'portable_build/requirements-lock.txt')
    native=ROOT/'tools/hadoop-3.3.5/bin'
    for old,new in [('hadoop-upstream.dll','hadoop.dll'),('winutils-upstream.exe','winutils.exe')]: same_or_copy(downloads/old,native/new)
    java=ROOT/'runtime/java'
    if not java.exists():
        with zipfile.ZipFile(downloads/'java.zip') as z:
            prefix=z.namelist()[0].split('/')[0]+'/'
            for entry in z.infolist():
                rel=entry.filename.removeprefix(prefix)
                if rel and not entry.is_dir():
                    target=java/rel; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(z.read(entry))
    extract=downloads/'vc2010_extract'; cab=downloads/'vc2010_cab'
    extract.mkdir(exist_ok=True); cab.mkdir(exist_ok=True)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    if not (extract/'vc_red.cab').exists(): subprocess.run([str(downloads/'vcredist2010_x64.exe'),'/q','/x:'+str(extract)],check=True,creationflags=flags)
    if not (cab/'F_CENTRAL_msvcr100_x64').exists(): subprocess.run(['expand.exe','-F:*',str(extract/'vc_red.cab'),str(cab)],check=True,creationflags=flags)
    for name in ['msvcr100','msvcp100']:
        for folder in [native,java/'bin']: same_or_copy(cab/f'F_CENTRAL_{name}_x64',folder/(name+'.dll'))
    raw=ROOT/'data/raw'; raw.mkdir(parents=True,exist_ok=True)
    if a.data:
        for item in data['files']: same_or_copy(a.data/item['file'],raw/item['file'])
    elif not (raw/'Online Retail.xlsx').exists():
        archive=downloads/'online_retail_source.zip'
        with urllib.request.urlopen('https://archive.ics.uci.edu/static/public/352/online+retail.zip',timeout=120) as src,archive.open('wb') as out: shutil.copyfileobj(src,out)
        with zipfile.ZipFile(archive) as z:
            name=next(n for n in z.namelist() if Path(n).name=='Online Retail.xlsx')
            (raw/'Online Retail.xlsx').write_bytes(z.read(name))
    workbook=next(x for x in data['files'] if x['file']=='Online Retail.xlsx')
    assert sha(raw/workbook['file'])==workbook['sha256'],'Source workbook mismatch'
    if not (raw/'online_retail.csv').exists(): run(ROOT/'src/00_prepare_data.py')
    for item in data['files']: assert sha(raw/item['file'])==item['sha256'],item['file']
    for folder in ['datalake','screenshots','reports','logs/events04']: (ROOT/folder).mkdir(parents=True,exist_ok=True)
    print('BUILD_INPUTS_READY=PASS; set process JAVA_HOME to runtime/java before setup_env.ps1')
    print('No practices or benchmarks were run. Build staging: python portable_support/build_staging.py')
if __name__=='__main__': main()
