"""Real local/standalone/native/scientific-library smoke test, isolated outputs."""
import argparse
import importlib.metadata as meta
import json
import os
from pathlib import Path
import sys
import time
import ctypes
from ctypes import wintypes

ROOT=Path(__file__).resolve().parents[1]
def loaded_msvcr(pid):
    kernel=ctypes.WinDLL('kernel32',use_last_error=True); api=ctypes.WinDLL('psapi',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]; kernel.OpenProcess.restype=wintypes.HANDLE
    handle=kernel.OpenProcess(0x410,False,pid)
    assert handle
    try:
        modules=(wintypes.HMODULE*2048)(); needed=wintypes.DWORD()
        api.EnumProcessModules.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.HMODULE),wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
        api.GetModuleFileNameExW.argtypes=[wintypes.HANDLE,wintypes.HMODULE,wintypes.LPWSTR,wintypes.DWORD]
        assert api.EnumProcessModules(handle,modules,ctypes.sizeof(modules),ctypes.byref(needed))
        paths=[]
        for module in modules[:needed.value//ctypes.sizeof(wintypes.HMODULE)]:
            text=ctypes.create_unicode_buffer(32768); api.GetModuleFileNameExW(handle,module,text,len(text))
            if text.value.lower().endswith('msvcr100.dll'): paths.append(text.value)
        assert paths and all(Path(x).resolve().is_relative_to(ROOT/'runtime') for x in paths),paths
        return paths
    finally:
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]; kernel.CloseHandle(handle)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--master',default='local[2]'); a=p.parse_args()
    assert Path(sys.executable).resolve()==(ROOT/'runtime/python/python.exe').resolve()
    assert sys.version_info[:3]==(3,11,9)
    import numpy as np
    import pandas as pd
    import openpyxl
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import pyspark
    from pyspark.sql import SparkSession, functions as F
    expected={line.split('==')[0]:line.split('==')[1] for line in (ROOT/'requirements-lock.txt').read_text().splitlines() if '==' in line}
    for name,version in expected.items(): assert meta.version(name)==version,(name,meta.version(name),version)
    assert np.arange(10).sum()==45 and pd.DataFrame({'x':[1,2]}).x.sum()==3
    out=ROOT/'logs/smoke'/str(time.time_ns()); out.mkdir(parents=True)
    book=openpyxl.Workbook(); book.active.append(['value',3]); book.save(out/'test.xlsx')
    assert openpyxl.load_workbook(out/'test.xlsx').active['B1'].value==3
    fig,ax=plt.subplots(); ax.plot([1,2],[3,4]); fig.savefig(out/'plot.png'); plt.close(fig)
    s=(SparkSession.builder.appName('Portable-System-Check').master(a.master)
       .config('spark.executor.memory','1g').config('spark.executor.cores','2').config('spark.cores.max','2')
       .config('spark.executorEnv.PYSPARK_PYTHON',sys.executable)
       .config('spark.driver.host','127.0.0.1').config('spark.driver.bindAddress','127.0.0.1')
       .config('spark.sql.shuffle.partitions','2').config('spark.ui.showConsoleProgress','false').getOrCreate())
    try:
        s.sparkContext.setLogLevel('ERROR'); jvm=s.sparkContext._jvm
        java_version=jvm.java.lang.System.getProperty('java.version')
        assert java_version=='17.0.21.1',java_version
        assert jvm.org.apache.hadoop.util.NativeCodeLoader.isNativeCodeLoaded()
        assert jvm.org.apache.hadoop.util.VersionInfo.getVersion()=='3.3.4'
        scala=jvm.scala.util.Properties.versionNumberString(); assert scala=='2.12.18',scala
        java_pid=int(jvm.java.lang.management.ManagementFactory.getRuntimeMXBean().getName().split('@')[0])
        vc_paths=loaded_msvcr(java_pid)
        # Force an actual Python worker on both local and standalone executors.
        worker=s.sparkContext.parallelize([1,2,3],2).map(lambda x:(__import__('numpy').int64(x).item(),__import__('sys').executable)).collect()
        assert sum(x[0] for x in worker)==6 and all(Path(x[1]).resolve()==Path(sys.executable).resolve() for x in worker)
        path=out/'partitioned'
        s.range(100).withColumn('bucket',F.col('id')%2).write.partitionBy('bucket').parquet(path.as_uri())
        d=s.read.parquet(path.as_uri()); assert d.count()==100 and d.agg(F.sum('id')).first()[0]==4950
        assert all((path/f'bucket={i}').is_dir() for i in range(2))
        result={'result':'PASS','python':sys.executable,'master':s.sparkContext.master,'java_home':os.environ['JAVA_HOME'],
                'spark':s.version,'java_version':java_version,'scala':scala,'hadoop_client':'3.3.4','native_loaded':True,'python_worker':worker,
                'versions':expected,'app_id':s.sparkContext.applicationId,'ui':s.sparkContext.uiWebUrl,'output':str(out),'loaded_msvcr100':vc_paths}
        (out/'smoke.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result,indent=2),flush=True); print('SYSTEM_CHECK=PASS',flush=True)
    finally: s.stop()
if __name__=='__main__': main()
