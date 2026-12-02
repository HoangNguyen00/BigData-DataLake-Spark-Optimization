"""Read PE import tables to detect non-OS C runtime dependencies missing from kit."""
import json
from pathlib import Path
import struct

R=Path(__file__).resolve().parents[1]; K=R/'portable_build/test_relocated/kit_v2/runtime'
def imports(p):
    d=p.read_bytes()
    try:
        pe=struct.unpack_from('<I',d,0x3c)[0]; assert d[pe:pe+4]==b'PE\0\0'
        count=struct.unpack_from('<H',d,pe+6)[0]; optsize=struct.unpack_from('<H',d,pe+20)[0]
        opt=pe+24; magic=struct.unpack_from('<H',d,opt)[0]; dirs=opt+(112 if magic==0x20b else 96)
        imp=struct.unpack_from('<I',d,dirs+8)[0]
        sections=[]
        for i in range(count):
            h=opt+optsize+40*i; vs,va,rs,ptr=struct.unpack_from('<IIII',d,h+8); sections.append((va,max(vs,rs),ptr))
        def off(rva):
            for va,size,ptr in sections:
                if va<=rva<va+size: return ptr+rva-va
            return rva
        pos=off(imp); result=[]
        if not imp: return []
        while any(d[pos:pos+20]):
            name=off(struct.unpack_from('<I',d,pos+12)[0]); result.append(d[name:d.index(b'\0',name)].decode('ascii').lower()); pos+=20
        return result
    except (ValueError,struct.error,AssertionError): return []
local={p.name.lower() for p in K.rglob('*') if p.suffix.lower() in ['.dll','.pyd']}
records=[]
for p in K.rglob('*'):
    if p.suffix.lower() in ['.exe','.pyd','.dll']:
        deps=imports(p)
        cdeps=[x for x in deps if x.startswith(('msvc','vcruntime','vcomp','concrt','libgcc','libstdc','libgfortran'))]
        if cdeps: records.append({'file':str(p.relative_to(K)),'c_runtime_imports':cdeps,'not_bundled':[x for x in cdeps if x not in local]})
missing=sorted({x for r in records for x in r['not_bundled']})
result={'missing_non_os_c_runtime_names':missing,'imports':records}
(R/'portable_build/logs/pe_dependency_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('C_RUNTIME_IMPORT_AUDIT',missing)
assert not missing,missing
