"""Lanceur universel (Windows, Mac, Linux) : double-cliquez sur ce fichier.

Alternative au fichier .bat quand Windows le bloque (Contrôle intelligent des applications) :
Python est un programme signé, il n'est pas bloqué. Installe les composants au premier
lancement, puis ouvre le studio dans le navigateur.
"""
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main():
    os.chdir(ROOT)
    if not PY.exists():
        print("Première installation, patientez 1 à 2 minutes...")
        venv.create(VENV, with_pip=True)
        try:
            subprocess.check_call([str(PY), "-m", "pip", "install", "--upgrade", "pip", "-q"])
            subprocess.check_call([str(PY), "-m", "pip", "install", "-r", "requirements.txt"])
        except subprocess.CalledProcessError:
            print("Échec de l'installation : vérifiez la connexion internet, supprimez le dossier .venv puis relancez.")
            input("Appuyez sur Entrée pour fermer.")
            sys.exit(1)
    print("Le studio s'ouvre dans votre navigateur. Laissez cette fenêtre ouverte pendant l'utilisation.")
    subprocess.call([str(PY), "run.py"])
    input("Studio arrêté. Appuyez sur Entrée pour fermer.")


if __name__ == "__main__":
    main()
