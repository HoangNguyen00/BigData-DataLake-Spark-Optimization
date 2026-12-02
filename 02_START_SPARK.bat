@echo off
setlocal
pushd "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\portable_cluster.ps1" start %*
set "result=%errorlevel%"
popd
if not "%PORTABLE_AUTOMATED%"=="1" pause
exit /b %result%
