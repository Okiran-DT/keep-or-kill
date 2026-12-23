@echo off
setlocal
cd /d "%~dp0"
title Keep or Kill Studio
set "flags="
if /i "%~1"=="--no-browser" set "flags=--no-browser"
python -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
  python -B dashboard.py %flags%
  goto done
)
py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.11 or newer and Git, then reopen this launcher.
  pause
  exit /b 1
)
py -3 -B dashboard.py %flags%
:done
if errorlevel 1 pause
