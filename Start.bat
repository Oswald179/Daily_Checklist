@echo off
cd /d "%~dp0"

py -c "import winotify" >nul 2>&1
if errorlevel 1 (
    echo Installing requirements...
    py -m pip install -r requirements.txt
)

where pyw >nul 2>&1
if %errorlevel%==0 (
    start "" pyw checklist_gui.py
) else (
    py checklist_gui.py
)