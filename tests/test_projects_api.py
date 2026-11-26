import time

import pytest
from fastapi.testclient import TestClient

from studio.projects import store


def test_project_save_load_versions_restore(inputs):
    p = store.create_project("Mon projet", inputs)
    assert store.load(p.id).course.inputs.title == inputs.title
    store.snapshot(p, "v1")
    p.course.inputs.title = "Changé"
    store.save(p)
    restored = store.restore(p, 1)
    assert restored.course.inputs.title == "Manager avec l'IA générative"
    assert len(restored.versions) == 2      # la restauration conserve l'état remplacé
    dup = store.duplicate(restored)
    assert dup.id != p.id and len(store.list_projects()) == 2
    with pytest.raises(ValueError):
        store.project_dir("../etc")


@pytest.fixture
def client():
    from studio.web.app import app
    return TestClient(app)


def wait(client, pid, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        pr = client.get(f"/api/projects/{pid}/progress").json()
        if not pr["running"]:
            return pr
        time.sleep(0.2)
    raise TimeoutError


def test_api_full_flow(client, inputs):
    assert client.get("/").status_code == 200
    q = client.post("/api/check", json={"title": ""}).json()
    assert any(x["blocking"] for x in q)
    pid = client.post("/api/projects", json={"inputs": inputs.model_dump(mode="json"), "generator": "rules"}).json()["id"]
    client.post(f"/api/projects/{pid}/run/plan")
    assert wait(client, pid)["error"] == ""
    proj = client.get(f"/api/projects/{pid}").json()
    assert proj["status"] == "programme" and proj["schedule"]
    seq = proj["course"]["sequences"][1]
    r = client.put(f"/api/projects/{pid}/plan", json={"objectives": [{"id": "O1", "text": "Expliquer trois usages concrets"}],
                                                   "sequences": [{"id": seq["id"], "title": "Titre validé", "key_messages": ["A", "B"]}]})
    assert r.json()["course"]["objectives"][0]["text"] == "Expliquer trois usages concrets"
    client.post(f"/api/projects/{pid}/run/produce")
    assert wait(client, pid)["error"] == ""
    proj = client.get(f"/api/projects/{pid}").json()
    assert proj["course"]["quality"]["score"] > 0
    sid = proj["course"]["slides"][5]["id"]
    r = client.put(f"/api/projects/{pid}/element/slide/{sid}", json={"title": "Nouveau titre", "items": ["x"]})
    assert r.status_code == 200 and next(s for s in r.json()["course"]["slides"] if s["id"] == sid)["title"] == "Nouveau titre"
    aid = proj["course"]["activities"][0]["id"]
    r = client.put(f"/api/projects/{pid}/element/activity/{aid}", json={"duration_min": "abc"})
    assert r.status_code == 400
    r = client.put(f"/api/projects/{pid}/element/program/program", json={"context": "Nouveau contexte"})
    assert r.json()["course"]["program"]["context"] == "Nouveau contexte"
    client.post(f"/api/projects/{pid}/run/slides", json={"slide_ids": [sid]})
    assert wait(client, pid)["error"] == ""
    client.post(f"/api/projects/{pid}/run/export")
    pr = wait(client, pid, 180)
    assert pr["error"] == "" and pr["result"]["files"]
    z = client.get(f"/api/projects/{pid}/download")
    assert z.status_code == 200 and z.content[:2] == b"PK"
    f = pr["result"]["files"][0]
    assert client.get(f"/api/projects/{pid}/file", params={"path": f}).status_code == 200
    assert client.get(f"/api/projects/{pid}/file", params={"path": "../../project.json"}).status_code == 404
    versions = client.get(f"/api/projects/{pid}").json()["versions"]
    assert len(versions) >= 4
    assert client.post(f"/api/projects/{pid}/restore/1").status_code == 200


def test_api_demo_and_settings(client):
    d = client.post("/api/demo").json()
    assert d["course"]["quality"]["score"] >= 90
    s = client.post("/api/settings", json={"provider": "anthropic", "model": "claude-opus-5-5", "api_key": "sk-test-1234"}).json()
    assert s["ai"]["api_key"] == "••••1234" and s["ai"]["api_key_set"]
    assert client.get("/api/templates").json()[0]["name"] == "mind_impact"
