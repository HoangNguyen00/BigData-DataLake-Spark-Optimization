"""Exercise port/PID guards against a harmless process/socket owned by this test."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import shutil

R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--kit',required=True); a=p.parse_args()
kit=Path(a.kit).resolve(); assert kit.is_relative_to(R/'portable_build')
env=os.environ.copy(); env['PORTABLE_AUTOMATED']='1'
logs=R/'portable_build/logs'
for name in ['guard Test','kiem_thu_Đường_dẫn']:
    fixture=R/'portable_build'/name
    assert not fixture.exists()
    (fixture/'scripts').mkdir(parents=True)
    for script in ['portable_env.ps1','portable_setup.ps1']: shutil.copy2(kit/'scripts'/script,fixture/'scripts'/script)
    result=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(fixture/'scripts/portable_setup.ps1')],env=env,capture_output=True,timeout=30)
    (logs/('path_guard_spaces.log' if name=='guard Test' else 'path_guard_unicode.log')).write_bytes(result.stdout+result.stderr)
    assert result.returncode!=0 and b'PATH_UNSUPPORTED' in result.stdout
with socket.socket() as listener:
    listener.bind(('127.0.0.1',17077)); listener.listen()
    result=subprocess.run(['cmd.exe','/d','/c','02_START_SPARK.bat'],cwd=kit,env=env,capture_output=True,timeout=30)
    (logs/'port_conflict_guard.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode!=0 and b'busy' in result.stdout
    assert listener.getsockname()[1]==17077
pidfile=kit/'logs/portable-cluster/worker.pid'
assert not pidfile.exists()
pidfile.write_text(str(os.getpid()),encoding='ascii')
try:
    result=subprocess.run(['cmd.exe','/d','/c','05_STOP_SPARK.bat'],cwd=kit,env=env,capture_output=True,timeout=30)
    (logs/'foreign_pid_guard.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode!=0 and b'belongs to another process' in result.stdout
finally:
    # Only the PID fixture just created by this test is removed.
    assert pidfile.resolve().is_relative_to(kit) and pidfile.read_text()==str(os.getpid())
    pidfile.unlink()
(logs/'safety_validation.json').write_text(json.dumps({'result':'PASS','foreign_process_survived':True,'port_listener_survived':True}),encoding='utf-8')
print('SAFETY_GUARDS=PASS')
