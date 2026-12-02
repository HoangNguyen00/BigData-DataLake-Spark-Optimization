"""Build portable staging without mutating any original project artifact."""
import hashlib
import json
import shutil
import zipfile
from wheelhouse_integrity import verify_prepared_wheels
from pathlib import Path

R=Path(__file__).resolve().parents[1]; D=R/'portable_build/downloads'; S=R/'portable_build/06_BaiTapNhom_Portable'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''): h.update(block)
    return h.hexdigest()
def tree(src,dst):
    shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','_parquet_smoke'))
def main():
    assert shutil.disk_usage(R).free>10*1024**3
    verified=verify_prepared_wheels(R)
    assert digest(D/'java.zip')==(D/'java.sha256.txt').read_text().split()[0]
    for name in ['src','scripts','docs','datalake','results','screenshots','reports']: tree(R/name,S/name)
    tree(R/'data/raw',S/'data/raw')
    (S/'logs/report_original').mkdir(parents=True,exist_ok=True)
    for p in (R/'logs').glob('*'):
        if p.is_file(): shutil.copy2(p,S/'logs/report_original'/p.name)
    for p in (R/'logs/events04').glob('*'):
        if p.is_file(): (S/'logs/report_original/events04').mkdir(exist_ok=True); shutil.copy2(p,S/'logs/report_original/events04'/p.name)
    for name in ['README.md','requirements.txt']: shutil.copy2(R/name,S/name)
    shutil.copy2(R/'portable_build/requirements-lock.txt',S/'requirements-lock.txt')
    runtime=S/'runtime'; runtime.mkdir(exist_ok=True)
    (runtime/'wheels').mkdir(parents=True,exist_ok=True)
    unexpected={p.name for p in (runtime/'wheels').glob('*.whl')}-{row['file'] for row in verified}
    if unexpected: raise RuntimeError('Unverified wheels in existing staging; use a fresh staging directory: '+str(sorted(unexpected)))
    for row in verified: shutil.copy2(D/'wheels'/row['file'],runtime/'wheels'/row['file'])
    shutil.copy2(D/'verified-wheels.json',runtime/'wheels/verified-wheels.json')
    java=runtime/'java'; java.mkdir(exist_ok=True)
    with zipfile.ZipFile(D/'java.zip') as z:
        prefix=z.namelist()[0].split('/')[0]+'/'
        for entry in z.infolist():
            rel=entry.filename.removeprefix(prefix)
            if not rel or entry.is_dir(): continue
            dest=java/rel; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(z.read(entry))
    python=runtime/'python'; python.mkdir(exist_ok=True)
    with zipfile.ZipFile(D/'python-3.11.9-embed-amd64.zip') as z: z.extractall(python)
    (python/'python311._pth').write_text('python311.zip\n.\nLib/site-packages\nimport site\n',encoding='ascii')
    native=runtime/'hadoop/bin'; native.mkdir(parents=True,exist_ok=True)
    for name,upstream in [('hadoop.dll','hadoop-upstream.dll'),('winutils.exe','winutils-upstream.exe')]:
        p=R/'tools/hadoop-3.3.5/bin'/name
        assert digest(p)==digest(D/upstream)
        shutil.copy2(p,native/name)
    for name in ['msvcr100','msvcp100']:
        shutil.copy2(D/'vc2010_cab'/f'F_CENTRAL_{name}_x64',native/(name+'.dll'))
        # Java's application directory is searched before Windows System32.
        shutil.copy2(D/'vc2010_cab'/f'F_CENTRAL_{name}_x64',java/'bin'/(name+'.dll'))
    licenses=runtime/'licenses'; licenses.mkdir(exist_ok=True)
    for name in ['python-LICENSE.txt','hadoop-Apache-LICENSE.txt','hadoop-Apache-NOTICE.txt','java.sha256.txt','python-release.json','sources.json']:
        shutil.copy2(D/name,licenses/name)
    shutil.copy2(D/'vc2010_extract/1033/eula.rtf',licenses/'VC2010-EULA.rtf')
    # Preserve exact wheel license files; Spark's bundled JAR licenses remain inside its wheel.
    for wheel in (runtime/'wheels').glob('*.whl'):
        with zipfile.ZipFile(wheel) as z:
            for name in z.namelist():
                lower=name.lower()
                if not name.endswith('/') and ('.dist-info/licenses/' in lower or lower.endswith(('/license','/license.txt','/copying','/notice','/notice.txt'))):
                    p=licenses/'wheels'/wheel.stem/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(z.read(name))
    for p in (R/'portable_support').glob('portable_*'):
        if p.is_file(): shutil.copy2(p,S/'scripts'/p.name)
    launchers={
       '01_SETUP':'portable_setup.ps1', '02_START_SPARK':'portable_cluster.ps1 start',
       '03_RUN_PRACTICES':'portable_menu.ps1','04_OPEN_SPARK_UI':'portable_ui.ps1',
       '05_STOP_SPARK':'portable_cluster.ps1 stop','06_CHECK_SYSTEM':'portable_check.ps1'}
    for name,command in launchers.items():
        script,*args=command.split()
        text='@echo off\r\nsetlocal\r\npushd "%~dp0"\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\\'+script+'" '+ ' '.join(args)+' %*\r\nset "result=%errorlevel%"\r\npopd\r\nif not "%PORTABLE_AUTOMATED%"=="1" pause\r\nexit /b %result%\r\n'
        (S/(name+'.bat')).write_bytes(text.encode('ascii'))
    manifest={str(p.relative_to(S)).replace('\\','/'):digest(p) for p in runtime.rglob('*') if p.is_file() and p.name!='checksums.json'}
    (runtime/'checksums.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    images=list((S/'screenshots').glob('*.png'))
    state={'image_count':len(images),'names':[p.name for p in images],
           'status':'Captured images supplied by user; name mapping pending; not a final submission',
           'canonical_numbers_present':[i for i in range(1,25) if any(p.name.startswith(f'Hinh_{i}_') for p in images)]}
    (S/'docs/SCREENSHOT_DELIVERY_STATUS.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    inventory=[{'path':k,'bytes':(S/k).stat().st_size,'sha256':v} for k,v in manifest.items()]
    (R/'portable_build/runtime_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    print('STAGING_READY='+str(S)); print('RUNTIME_BYTES='+str(sum(x['bytes'] for x in inventory)))
if __name__=='__main__': main()
