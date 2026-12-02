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
    if not (ROOT / "requirements.txt").exists() or not (ROOT / "run.py").exists():
        # double-clic depuis l'intérieur du ZIP : Windows n'extrait que ce fichier dans un dossier temporaire
        print("Le studio n'est pas extrait du fichier ZIP.\n"
              "1. Fermez cette fenêtre.\n"
              "2. Dans l'Explorateur, clic droit sur le fichier ZIP > « Extraire tout… » > « Extraire ».\n"
              "3. Dans le dossier extrait (sans fermeture éclair sur l'icône), double-cliquez sur Lancer_Studio.py.")
        input("Appuyez sur Entrée pour fermer.")
        sys.exit(1)
    if not PY.exists():
        print("Première installation, patientez 1 à 2 minutes...")
        venv.create(VENV, with_pip=True)
        try:
            subprocess.check_call([str(PY), "-m", "pip", "install", "--upgrade", "pip", "-q"])
            subprocess.check_call([str(PY), "-m", "pip", "install", "-r", "requirements.txt"])
        except subprocess.CalledProcessError:
            import shutil
            shutil.rmtree(VENV, ignore_errors=True)
            print("Échec de l'installation des composants (message ci-dessus). Vérifiez la connexion internet puis relancez.")
            input("Appuyez sur Entrée pour fermer.")
            sys.exit(1)
    print("Le studio s'ouvre dans votre navigateur. Laissez cette fenêtre ouverte pendant l'utilisation.")
    subprocess.call([str(PY), "run.py"])
    input("Studio arrêté. Appuyez sur Entrée pour fermer.")


if __name__ == "__main__":
    main()
