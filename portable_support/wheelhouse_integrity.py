"""Pinned wheel acquisition, source-verified PySpark builds and resumable venvs."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''): h.update(block)
    return h.hexdigest()

def obtain(target,url,expected,cache=None):
    target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists() and sha(target)==expected: return target
    if target.exists(): target.rename(target.with_name(target.name+'.rejected.'+uuid.uuid4().hex))
    part=target.with_name(target.name+'.partial')
    if cache is not None and Path(cache).is_file():
        if sha(cache)!=expected: raise RuntimeError('Cache checksum mismatch (cache preserved): '+str(cache))
        shutil.copy2(cache,part)
    else:
        with urllib.request.urlopen(url,timeout=120) as src,part.open('wb') as out: shutil.copyfileobj(src,out)
    if sha(part)!=expected: raise RuntimeError('Downloaded checksum mismatch: '+str(part))
    part.replace(target); return target

def prepare_wheels(root,cache=None):
    root=Path(root); downloads=root/'portable_build/downloads'; wheels=downloads/'wheels'; wheels.mkdir(parents=True,exist_ok=True)
    pins=json.loads((root/'docs/WHEEL_SOURCES.json').read_text(encoding='utf-8'))
    lock={x.split('==')[0].lower().replace('_','-'):x.split('==')[1] for x in (root/'requirements-lock.txt').read_text().splitlines() if '==' in x}
    assert {x['name'].lower().replace('_','-'):x['version'] for x in pins}==lock,'Wheel pins must cover complete requirements lock'
    records=[]
    for pin in pins:
        target=wheels/pin['wheel']
        if pin['name']!='pyspark':
            obtain(target,pin['url'],pin['wheel_sha256'],Path(cache)/'wheels'/pin['wheel'] if cache else None)
            records.append({'name':pin['name'],'version':pin['version'],'file':pin['wheel'],'sha256':sha(target),'provenance':'published wheel SHA-256 pinned in WHEEL_SOURCES.json'})
            continue
        source=pin['sdist'][0]; sdist=downloads/Path(source['url']).name
        obtain(sdist,source['url'],source['sha256'],Path(cache)/sdist.name if cache else None)
        receipt=wheels/(pin['wheel']+'.build.json')
        if not target.exists() and cache and (Path(cache)/'wheels'/pin['wheel']).exists():
            cached=Path(cache)/'wheels'/pin['wheel']
            # Only the known reviewed wheel is imported without a local build receipt.
            if sha(cached)==pin['wheel_sha256']: shutil.copy2(cached,target)
        historical=target.exists() and sha(target)==pin['wheel_sha256']
        local=False
        if target.exists() and receipt.exists():
            prior=json.loads(receipt.read_text(encoding='utf-8'))
            local=prior.get('source_sha256')==source['sha256'] and prior.get('wheel_sha256')==sha(target) and prior.get('built_from_verified_source') is True
        if not historical and not local:
            if target.exists(): target.rename(target.with_name(target.name+'.rejected.'+uuid.uuid4().hex))
            build=downloads/('pyspark_build_'+uuid.uuid4().hex); build.mkdir()
            subprocess.run([sys.executable,'-m','pip','wheel','--no-cache-dir','--no-deps','--wheel-dir',str(build),str(sdist)],check=True)
            assert sha(sdist)==source['sha256'],'sdist changed during build'
            built=build/pin['wheel']; assert built.is_file(),'Expected PySpark wheel was not built'
            shutil.copy2(built,target); local=True
        proof={'source_url':source['url'],'source_sha256':sha(sdist),'wheel_sha256':sha(target),
               'built_from_verified_source':local,'reviewed_historical_wheel':historical,
               'verified_at_unix':time.time(),'note':'New builds may differ in wheel SHA; source SHA is locked. Local receipt is not a signed attestation.'}
        # Preserve build provenance when re-validating an already built wheel.
        if local and receipt.exists(): proof['built_from_verified_source']=True
        receipt.write_text(json.dumps(proof,indent=2),encoding='utf-8')
        records.append({'name':pin['name'],'version':pin['version'],'file':pin['wheel'],'sha256':sha(target),
                        'provenance':proof})
    expected={p['wheel'] for p in pins}; unexpected={p.name for p in wheels.glob('*.whl')}-expected
    if unexpected: raise RuntimeError('Unexpected wheels (not installed): '+str(sorted(unexpected)))
    # Rehash immediately before generating pip's independent --require-hashes lock.
    for rec in records: assert sha(wheels/rec['file'])==rec['sha256']
    (downloads/'verified-wheels.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    hashed=downloads/'requirements-verified.txt'
    hashed.write_text('\n'.join(f"{r['name']}=={r['version']} --hash=sha256:{r['sha256']}" for r in records)+'\n',encoding='utf-8')
    return wheels,hashed

def environment_health(python,root):
    if not Path(python).is_file(): return False
    code="import importlib.metadata as m,json,sys; from pathlib import Path; assert sys.version_info[:3]==(3,11,9); a=Path('requirements-lock.txt').read_text().splitlines(); assert all(m.version(x.split('==')[0])==x.split('==')[1] for x in a if '==' in x); import pyspark,numpy,pandas,matplotlib,openpyxl"
    try:
        for args in [[str(python),'-c',code],[str(python),'-m','pip','check']]:
            if subprocess.run(args,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT).returncode: return False
        return True
    except OSError: return False

def verify_cached_wheels(cache,pins):
    cache=Path(cache)
    for pin in pins:
        wheel=cache/'wheels'/pin['wheel']; actual=sha(wheel)
        if pin['name']!='pyspark':
            assert actual==pin['wheel_sha256'],pin['wheel']; continue
        source=pin['sdist'][0]; sdist=cache/Path(source['url']).name
        assert sha(sdist)==source['sha256'],'PySpark sdist missing or not pinned'
        if actual!=pin['wheel_sha256']:
            proof=json.loads((cache/'wheels'/(pin['wheel']+'.build.json')).read_text(encoding='utf-8'))
            assert proof.get('built_from_verified_source') is True and proof['source_sha256']==source['sha256'] and proof['wheel_sha256']==actual,'Unverified locally built PySpark wheel'

def verify_prepared_wheels(root):
    root=Path(root); cache=root/'portable_build/downloads'
    pins=json.loads((root/'docs/WHEEL_SOURCES.json').read_text(encoding='utf-8'))
    verify_cached_wheels(cache,pins)
    records=json.loads((cache/'verified-wheels.json').read_text(encoding='utf-8'))
    assert {x['file'] for x in records}=={x['wheel'] for x in pins},'Incomplete wheel verification manifest'
    for row in records: assert sha(cache/'wheels'/row['file'])==row['sha256'],row['file']
    return records

def prepare_environment(root,wheels,hashed,simulate=None,replace_unhealthy=False):
    root=Path(root); active=root/'.venv'; python=active/'Scripts/python.exe'
    if environment_health(python,root):
        print('EXISTING_ENVIRONMENT_HEALTHY=PASS; not modified',flush=True); return python
    candidate=root/'.venv.preparing'; candidate_python=candidate/'Scripts/python.exe'
    if not candidate_python.exists(): subprocess.run([sys.executable,'-m','venv',str(candidate)],check=True)
    if simulate=='after-env-created': raise RuntimeError('SIMULATED_INTERRUPTION after candidate creation; rerun is safe')
    if not environment_health(candidate_python,root):
        subprocess.run([str(candidate_python),'-m','ensurepip','--upgrade'],check=True)
        subprocess.run([str(candidate_python),'-m','pip','install','--no-index','--no-cache-dir','--find-links',str(wheels),
                        '--require-hashes','--force-reinstall','-r',str(hashed)],check=True)
    if not environment_health(candidate_python,root): raise RuntimeError('Candidate environment unhealthy; existing environment preserved')
    if simulate=='after-install': raise RuntimeError('SIMULATED_INTERRUPTION after install; healthy candidate retained')
    if active.exists() and not replace_unhealthy:
        raise RuntimeError('Existing .venv is unhealthy but preserved; candidate ready. Stop its users, then pass --replace-unhealthy to archive and replace it.')
    backup=root/('.venv.failed.'+uuid.uuid4().hex)
    if active.exists(): active.rename(backup)
    try: candidate.rename(active)
    except OSError:
        if backup.exists(): backup.rename(active)
        raise
    if not environment_health(python,root): raise RuntimeError('Promoted environment check failed; previous environment remains archived')
    (root/'portable_build/environment-ready.json').write_text(json.dumps({'result':'PASS','python':str(python),'requirements_sha256':sha(root/'requirements-lock.txt')},indent=2),encoding='utf-8')
    return python
