#!/usr/bin/env bash
# Lance le studio (macOS / Linux). Sur Mac : double-cliquez sur Lancer_Studio.command dans le Finder.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 n'est pas installé. Installez-le depuis https://www.python.org/downloads/ puis relancez."
  open "https://www.python.org/downloads/" 2>/dev/null
  read -r -p "Appuyez sur Entrée pour fermer."
  exit 1
fi
if [ ! -x .venv/bin/python ]; then
  echo "Première installation, patientez 1 à 2 minutes..."
  python3 -m venv .venv && .venv/bin/python -m pip install --upgrade pip >/dev/null \
    && .venv/bin/python -m pip install -r requirements.txt || {
      echo "Échec de l'installation : vérifiez la connexion internet puis relancez."; rm -rf .venv
      read -r -p "Appuyez sur Entrée pour fermer."; exit 1; }
fi
echo "Le studio s'ouvre dans votre navigateur. Laissez cette fenêtre ouverte pendant l'utilisation."
.venv/bin/python run.py
