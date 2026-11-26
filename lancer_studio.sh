#!/usr/bin/env bash
# Lance le studio (macOS / Linux). Sur Mac, double-cliquez sur Lancer_Studio.command.
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Première installation, patientez 1 à 2 minutes..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip >/dev/null
  .venv/bin/python -m pip install -r requirements.txt
fi
.venv/bin/python run.py
