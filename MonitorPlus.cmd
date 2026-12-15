@echo off
setlocal
set "PYTHONUTF8=1"
where py >nul 2>&1
if errorlevel 1 (
  python "%~dp0monitor.py" %*
) else (
  py -3 "%~dp0monitor.py" %*
)
if errorlevel 1 pause
