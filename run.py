"""Lance le studio : python run.py  (ouvre le navigateur automatiquement)."""
import sys
import threading
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main():
    import uvicorn
    from studio import config
    s = config.load_settings()
    url = f"http://{s.host}:{s.port}"
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    print(f"Studio pédagogique disponible sur {url}  (fermez cette fenêtre pour arrêter)")
    uvicorn.run("studio.web.app:app", host=s.host, port=s.port, log_level="warning")


if __name__ == "__main__":
    main()
