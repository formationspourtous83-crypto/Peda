@echo off
REM Double-cliquez sur ce fichier DANS L EXPLORATEUR WINDOWS pour lancer le studio.
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo Python n est pas installe sur cet ordinateur.
  echo Installez-le depuis https://www.python.org/downloads/
  echo en cochant la case "Add Python to PATH", puis relancez ce fichier.
  start "" https://www.python.org/downloads/
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe (
  echo Premiere installation, patientez 1 a 2 minutes...
  %PY% -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip >nul
  .venv\Scripts\python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Echec de l installation des composants : verifiez la connexion internet puis relancez.
    rmdir /s /q .venv
    pause
    exit /b 1
  )
)
echo Le studio s ouvre dans votre navigateur. Laissez cette fenetre ouverte pendant l utilisation.
.venv\Scripts\python run.py
pause
