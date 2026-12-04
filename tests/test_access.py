"""Protection par mot de passe quand le studio est en ligne."""
import base64

from fastapi.testclient import TestClient


def _auth(u, p):
    return {"Authorization": "Basic " + base64.b64encode(f"{u}:{p}".encode()).decode()}


def test_local_mode_has_no_password(monkeypatch):
    monkeypatch.delenv("STUDIO_PASSWORD", raising=False)
    from studio.web.app import app
    assert TestClient(app).get("/api/projects").status_code == 200


def test_online_mode_requires_password(monkeypatch):
    monkeypatch.setenv("STUDIO_PASSWORD", "Tr3s-solide!")
    monkeypatch.setenv("STUDIO_USER", "frederic")
    from studio.web.app import app
    c = TestClient(app)
    r = c.get("/")
    assert r.status_code == 401 and "Basic" in r.headers["www-authenticate"]
    assert c.get("/api/projects", headers=_auth("frederic", "faux")).status_code == 401
    assert c.get("/api/projects", headers=_auth("frederic", "Tr3s-solide!")).status_code == 200
    assert c.get("/static/app.js").status_code == 401
