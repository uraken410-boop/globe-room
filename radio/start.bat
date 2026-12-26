@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv (
  py -3 -m venv .venv || goto :err
  .venv\Scripts\python -m pip install -r requirements.txt || goto :err
)
.venv\Scripts\python rf_pipeline.py %*
pause
exit /b
:err
echo Python 3.10以上を入れてから、もう一度開いてください。
pause
