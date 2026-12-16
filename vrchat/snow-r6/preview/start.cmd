@echo off
pushd "%~dp0"
if errorlevel 1 exit /b 1
where py >nul 2>nul
if errorlevel 1 (
  python serve.py --port 0 --open
) else (
  py -3 serve.py --port 0 --open
)
popd
pause
