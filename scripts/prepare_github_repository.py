"""Inventory first; curate a source-only sibling and reversible archive moves."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT.with_name('06_BaiTapNhom_GitHub')
DELIVERY=ROOT.with_name('06_BaiTapNhom_BanGiao')
AUDIT=ROOT/'organization_audit'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''): h.update(chunk)
    return h.hexdigest()
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def inventory(root):
    totals={}; files=[]
    for directory,dirs,names in os.walk(root):
        for name in names:
            p=Path(directory)/name; rel=p.relative_to(root)
            size=p.stat().st_size; key=rel.parts[0]
            totals[key]=totals.get(key,0)+size
            files.append({'path':rel.as_posix(),'bytes':size})
    return {'root':str(root),'total_bytes':sum(totals.values()),'top_level_bytes':totals,'files':files}
def clean_text(text):
    # Only curated copies are scrubbed; retain numbers and original evidence untouched.
    text=text.replace(str(ROOT),'${PROJECT_ROOT}').replace(str(ROOT).replace('\\','/'),'${PROJECT_ROOT}')
    text=re.sub(r'[A-Za-z]:[\\/]Users[\\/][^\\/\s"<>]+','${USER_HOME}',text)
    return text
def main():
    if DEST.exists() or DELIVERY.exists(): raise RuntimeError('Destination exists; review it before running again. No overwrite performed.')
    assert shutil.disk_usage(ROOT).free>2*1024**3
    AUDIT.mkdir(exist_ok=True)
    before=inventory(ROOT); write(AUDIT/'inventory_before.json',before)
    with (AUDIT/'inventory_before.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['path','bytes']); w.writeheader(); w.writerows(before['files'])
    protected={}
    for d in ['src','scripts','portable_support','docs','results','screenshots','data','datalake','tools']:
        for p in (ROOT/d).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts: protected[p.relative_to(ROOT).as_posix()]=sha(p)
    for name in ['README.md','requirements.txt','requirements-lock.txt']: protected[name]=sha(ROOT/name)
    packages=json.loads((ROOT/'portable_build/dist/PACKAGES.json').read_text())
    for x in packages:
        p=ROOT/'portable_build/dist'/x['file']; assert sha(p)==x['sha256']
        with zipfile.ZipFile(p) as z: assert z.testzip() is None
        protected[p.relative_to(ROOT).as_posix()]=x['sha256']
    write(AUDIT/'protected_before.json',protected)
    # Inventory and checksums above are completed before any filesystem move.
    for name in ['AllInOne','Source','ReportMaterials','Word','Archive']: (DELIVERY/name).mkdir(parents=True)
    linked=[]
    for item,folder in zip(packages,['AllInOne','Source','ReportMaterials']):
        source=ROOT/'portable_build/dist'/item['file']; target=DELIVERY/folder/source.name
        os.link(source,target)
        assert os.path.samefile(source,target) and sha(target)==item['sha256']
        with zipfile.ZipFile(target) as z: assert z.testzip() is None
        linked.append({'source':str(source),'destination':str(target),'method':'NTFS hard link; original retained; no duplicate data allocation','sha256':item['sha256'],'crc':'PASS'})
    for name in ['PACKAGES.json','FINAL_VERIFICATION.json']: shutil.copy2(ROOT/'portable_build/dist'/name,DELIVERY/name)
    write(DELIVERY/'DELIVERY_LOCATIONS.json',linked)
    moves=[]
    for relative in ['.deps','portable_build/Test%20Kit','portable_build/guard Test','portable_build/kiem_thu_Đường_dẫn','portable_build/Đường dẫn thử']:
        source=(ROOT/relative).resolve(); target=(DELIVERY/'Archive'/relative).resolve()
        assert source.is_relative_to(ROOT) and target.is_relative_to(DELIVERY/'Archive')
        if source.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            hashes={p.relative_to(source).as_posix():sha(p) for p in source.rglob('*') if p.is_file()}
            source.rename(target)
            assert all(sha(target/n)==h for n,h in hashes.items())
            moves.append({'source':str(source),'destination':str(target),'files':len(hashes),'bytes':sum(p.stat().st_size for p in target.rglob('*') if p.is_file()),'sha256_match':True})
    DEST.mkdir(); copied=[]; scrubbed=[]
    def copy(p,relative=None,scrub=False):
        rel=Path(relative) if relative else p.relative_to(ROOT); target=DEST/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        if scrub:
            raw=p.read_bytes(); encoding='utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
            original=raw.decode(encoding,errors='replace'); text=clean_text(original)
            target.write_text(text,encoding='utf-8')
            if text!=original or encoding!='utf-8-sig': scrubbed.append(rel.as_posix())
        else: shutil.copy2(p,target)
        copied.append({'source':str(p.relative_to(ROOT)),'destination':rel.as_posix(),'bytes':target.stat().st_size,'sha256':sha(target),'text_copy':scrub})
    for directory in ['src','scripts','portable_support']:
        for p in (ROOT/directory).rglob('*'):
            if p.is_file() and p.suffix in ['.py','.ps1','.bat','.json','.toml','.yaml','.yml'] and '__pycache__' not in p.parts: copy(p)
    for p in (ROOT/'docs').glob('*'):
        if p.is_file() and p.suffix in ['.md','.csv','.json']: copy(p,scrub=p.suffix in ['.md','.json'])
    for p in (ROOT/'results').rglob('*'):
        if p.is_file() and p.suffix in ['.json','.csv','.txt','.png'] and '_parquet_smoke' not in p.parts:
            copy(p,scrub=p.suffix in ['.json','.txt'])
    for name in ['requirements.txt','requirements-lock.txt']: copy(ROOT/name)
    # Only selected static evidence logs; no daemon logs, REST task dumps or credentials.
    for name in ['03_execution.log','04_execution.log','05_filtered_execution.log','remaining_validation.log','final_checks.log']:
        p=ROOT/'logs'/name
        if p.exists(): copy(p,scrub=True)
    for name in ['post_validation.json','relocated_validation.json','safety_validation.json','dependency_validation.json']:
        p=ROOT/'portable_build/logs'/name
        if p.exists(): copy(p,'logs/portable_validation/'+name,scrub=True)
    for p in (ROOT/'portable_build/06_BaiTapNhom_Portable').glob('*.bat'): copy(p,p.name)
    # BAT entrypoints need their adjacent deployment scripts; implementations are byte-identical.
    for p in (ROOT/'portable_support').glob('portable_*'):
        if p.is_file() and p.suffix in ['.py','.ps1']: copy(p,'scripts/'+p.name)
    copy(ROOT/'portable_support/export_packages.py','scripts/export_packages.py')
    for folder in ['data/raw','data/benchmark_storage','datalake','screenshots','reports']:
        (DEST/folder).mkdir(parents=True,exist_ok=True)
    shutil.copy2(ROOT/'portable_build/downloads/sources.json',DEST/'docs/PINNED_RUNTIME_SOURCES.json')
    shutil.copy2(ROOT/'portable_build/wheel_sources.json',DEST/'docs/WHEEL_SOURCES.json')
    source_info={'source':'UCI Online Retail','url':'https://archive.ics.uci.edu/dataset/352/online+retail',
                 'license':'CC BY 4.0; Chen (2015), DOI 10.24432/C5BW33',
                 'files':[{'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in (ROOT/'data/raw').glob('*') if p.is_file()],
                 'schema':json.loads((ROOT/'results/05_data_manifest.json').read_text())['schema']}
    write(DEST/'docs/DATA_SOURCE.json',source_info)
    write(AUDIT/'moves.json',moves); write(AUDIT/'delivery_links.json',linked)
    write(AUDIT/'copied_files.json',copied); write(AUDIT/'scrubbed_copies.json',scrubbed)
    after={p:sha(ROOT/p) for p in protected if (ROOT/p).is_file()}
    assert after==protected,'Protected files changed/missing'
    assert len(list((ROOT/'screenshots').glob('*.png')))==24
    write(AUDIT/'protected_after.json',after)
    write(AUDIT/'inventory_after_working.json',inventory(ROOT))
    write(AUDIT/'inventory_after_github.json',inventory(DEST))
    write(AUDIT/'inventory_after_delivery.json',inventory(DELIVERY))
    print(json.dumps({'copied':len(copied),'scrubbed_copies':len(scrubbed),'archived':moves,'protected_files':len(protected),'github':str(DEST)},ensure_ascii=True))
if __name__=='__main__': main()
