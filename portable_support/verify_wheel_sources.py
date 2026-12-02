import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

R=Path(__file__).resolve().parents[1]
def check(line):
    name,version=line.split('=='); url=f'https://pypi.org/pypi/{name}/{version}/json'
    with urllib.request.urlopen(url,timeout=30) as response: meta=json.load(response)
    files=meta['urls']; local=list((R/'portable_build/downloads/wheels').glob(name.replace('-','_')+'-'+version+'-*.whl'))
    if not local: local=list((R/'portable_build/downloads/wheels').glob(name+'-'+version+'-*.whl'))
    assert len(local)==1,(line,local)
    file=local[0]; digest=hashlib.sha256(file.read_bytes()).hexdigest()
    match=[x for x in files if x['filename']==file.name and x['digests']['sha256']==digest]
    if name!='pyspark': assert match,(name,'PyPI digest mismatch')
    result={'name':name,'version':version,'wheel':file.name,'wheel_sha256':digest,'pypi_json':url,
            'published_wheel_digest_match':bool(match),'distribution_license':meta['info'].get('license_expression') or meta['info'].get('license')}
    if name=='pyspark': result['build']='Locally built wheel from exact-version PyPI sdist; see wheelhouse_build.log'; result['sdist']=[{'url':x['url'],'sha256':x['digests']['sha256']} for x in files if x['packagetype']=='sdist']
    elif match: result['url']=match[0]['url']
    return result
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(check,(R/'requirements-lock.txt').read_text().splitlines()))
(R/'portable_build/wheel_sources.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print('WHEEL_PYPI_PROVENANCE=PASS',len(results))
