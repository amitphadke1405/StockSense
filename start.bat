@echo off
cd /d "%~dp0"
if not exist .venv\ready (
    echo First run, setting up. This takes a few minutes.
    python -m venv .venv
    .venv\Scripts\python -m pip install -e .
    if errorlevel 1 goto failed
    echo ok > .venv\ready
)
echo Checking price data...
.venv\Scripts\python scripts\download_data.py
.venv\Scripts\python -m stocksense.data.updater
.venv\Scripts\python -m streamlit run app\dashboard.py
pause
exit /b

:failed
echo Setup failed. Check that Python 3.11 or newer is installed and you are online.
pause