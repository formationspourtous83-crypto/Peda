@echo off
REM Double-cliquez sur ce fichier pour lancer le studio (Windows).
cd /d "%~dp0"
if not exist .venv (
  echo Premiere installation, patientez 1 a 2 minutes...
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip >nul
  .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\python run.py
pause
