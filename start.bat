@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist .env (
  copy .env.example .env >nul || exit /b 1
)

set "check=import sys; raise SystemExit(not (sys.version_info >= (3, 11)))"
py -3 -c "%check%" >nul 2>&1
if not errorlevel 1 (
  py -3 app.py --open-browser
  goto finish
)

set "localPython=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
if exist "%localPython%" (
  "%localPython%" -c "%check%" >nul 2>&1
  if not errorlevel 1 (
    "%localPython%" app.py --open-browser
    goto finish
  )
)

python -c "%check%" >nul 2>&1
if not errorlevel 1 (
  python app.py --open-browser
  goto finish
)

echo Python 3.11 or newer could not be started.
pause
exit /b 1

:finish
set "appExit=%errorlevel%"
pause
exit /b %appExit%
