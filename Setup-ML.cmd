@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" (echo Run Setup.cmd first & exit /b 1)
"%PY%" -m pip install --target .ml --only-binary=:all: -r requirements-ml.txt
if errorlevel 1 exit /b 1
echo Local training engines installed
