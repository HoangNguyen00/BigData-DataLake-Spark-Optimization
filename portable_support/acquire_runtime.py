"""Acquire version-pinned official runtimes; build preparation only."""
import concurrent.futures
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'portable_build/downloads'
SOURCES={
 'vcredist2010_x64.exe':'https://download.microsoft.com/download/1/6/5/165255E7-1014-4D0A-B094-B6A430A6BFFC/vcredist_x64.exe',
 'java.zip':'https://aka.ms/download-jdk/microsoft-jdk-17.0.21.1-1-windows-x64.zip',
 'java.sha256.txt':'https://aka.ms/download-jdk/microsoft-jdk-17.0.21.1-1-windows-x64.zip.sha256sum.txt',
 'python-3.11.9-embed-amd64.zip':'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip',
 'python-release.json':'https://www.python.org/ftp/python/3.11.9/windows-3.11.9.json',
 'python-LICENSE.txt':'https://raw.githubusercontent.com/python/cpython/v3.11.9/LICENSE',
 'hadoop-Apache-LICENSE.txt':'https://raw.githubusercontent.com/apache/hadoop/rel/release-3.3.5/LICENSE.txt',
 'hadoop-Apache-NOTICE.txt':'https://raw.githubusercontent.com/apache/hadoop/rel/release-3.3.5/NOTICE.txt',
 'hadoop-upstream.dll':'https://raw.githubusercontent.com/cdarlint/winutils/master/hadoop-3.3.5/bin/hadoop.dll',
 'winutils-upstream.exe':'https://raw.githubusercontent.com/cdarlint/winutils/master/hadoop-3.3.5/bin/winutils.exe',
}
def fetch(item):
    name,url=item; p=D/name
    if not p.exists():
        req=urllib.request.Request(url,headers={'User-Agent':'DataLake-Portable-Build/1.0'})
        with urllib.request.urlopen(req,timeout=120) as src,p.with_suffix(p.suffix+'.partial').open('wb') as dst:
            shutil.copyfileobj(src,dst)
        p.with_suffix(p.suffix+'.partial').rename(p)
    return {'file':name,'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
if __name__=='__main__':
    assert shutil.disk_usage(ROOT).free>12*1024**3,'Need at least 12 GiB free during build'
    entries=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(fetch,item):item for item in SOURCES.items()}
        for future,item in futures.items():
            try: entries.append(future.result()); print(item[0],'OK',flush=True)
            except Exception as exc: entries.append({'file':item[0],'url':item[1],'error':str(exc)}); print(item[0],str(exc),flush=True)
    (D/'sources.json').write_text(json.dumps(entries,indent=2),encoding='utf-8')
