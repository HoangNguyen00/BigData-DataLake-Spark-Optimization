"""Three purpose-specific ZIPs. Never silently overwrite an earlier export."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

def main():
    p=argparse.ArgumentParser(); p.add_argument('--staging',required=True); p.add_argument('--output',required=True); a=p.parse_args()
    root=Path(a.staging).resolve(); out=Path(a.output).resolve(); out.mkdir(parents=True,exist_ok=True)
    assert (root/'01_SETUP.bat').exists() and (root/'runtime/checksums.json').exists()
    names={'all':'06_BaiTapNhom_AllInOne_Windows_x64.zip','source':'06_BaiTapNhom_Source.zip','report':'DataLake_Spark_Report_Materials.zip'}
    for name in names.values():
        if (out/name).exists(): raise FileExistsError('Existing ZIP preserved: '+str(out/name))
    if shutil.disk_usage(out).free<3*1024**3: raise RuntimeError('Need >=3 GiB free for ZIP creation')
    files=[x for x in root.rglob('*') if x.is_file() and not any(s in x.parts for s in ['__pycache__','.venv','runs']) and x.suffix!='.pyc'
           and (x.suffix!='.zip' or x.relative_to(root).parts[0]=='runtime')]
    results=[]
    for kind,name in names.items():
        selected=[]
        for file in files:
            parts=file.relative_to(root).parts
            if kind!='all' and parts[0] in ['runtime','datalake']: continue
            if kind=='report' and parts[0] in ['data']: continue
            if 'site-packages' in parts: continue
            selected.append(file)
        destination=out/name
        with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
            for file in selected: z.write(file,'06_BaiTapNhom_Portable/'+file.relative_to(root).as_posix())
            status=json.loads((root/'docs/SCREENSHOT_DELIVERY_STATUS.json').read_text(encoding='utf-8')); z.writestr('DELIVERY_STATUS.txt', 'Draft source build; images included: '+str(status['image_count'])+'. Not a final submission. See docs/SCREENSHOT_DELIVERY_STATUS.json and docs/RUNTIME_MANIFEST.md.\n')
        with zipfile.ZipFile(destination) as z:
            assert z.testzip() is None
            members=z.namelist()
            assert not any('/.venv/' in n or '/__pycache__/' in n for n in members)
            if kind=='all':
                for required in ['runtime/python/python311.zip','runtime/python/python.exe','runtime/java/bin/java.exe','runtime/hadoop/bin/hadoop.dll']:
                    assert '06_BaiTapNhom_Portable/'+required in members,required
            if kind!='all': assert not any('/runtime/' in n for n in members)
            if kind=='report': assert not any('/data/' in n or '/datalake/' in n or n.endswith(('.jar','.dll','.whl','.exe')) for n in members)
        h=hashlib.sha256()
        with destination.open('rb') as f:
            for block in iter(lambda:f.read(1024**2),b''): h.update(block)
        results.append({'kind':kind,'file':name,'bytes':destination.stat().st_size,'sha256':h.hexdigest(),'entries':len(selected)+1,'zip_crc_check':'PASS'})
        print(results[-1],flush=True)
    (out/'PACKAGES.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
if __name__=='__main__': main()
