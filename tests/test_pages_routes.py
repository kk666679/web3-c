from fastapi.testclient import TestClient

from app import app


def test_primary_pages_render():
    client = TestClient(app)
    paths = [
        "/dashboard",
        "/projects",
        "/projects/new",
        "/repositories",
        "/agents",
        "/models",
        "/ai-elements",
        "/playground",
        "/workflows",
        "/mcp",
        "/tools",
        "/files",
        "/terminal",
        "/deployments",
        "/activity",
        "/settings",
        "/integrations",
        "/docs",
    ]
    for path in paths:
        r = client.get(path, headers={"Accept": "text/html"})
        assert r.status_code == 200, (path, r.status_code)
        assert "Web3Coders" in r.text


def test_unknown_page_returns_404_html():
    client = TestClient(app)
    r = client.get("/no-such-page", headers={"Accept": "text/html"})
    assert r.status_code == 404
    assert "Not Found" in r.text or "not found" in r.text.lower()


def test_api_status_endpoints():
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] in ("ok", "degraded")
    assert "checks" in body
    assert client.get("/api/config").status_code == 200
    assert client.get("/api/llm/status").status_code == 200
    assert client.get("/api/integrations/status").status_code == 200
    assert client.get("/api/repositories").status_code == 200
    assert client.get("/api/activity").status_code == 200


def test_project_crud_api(tmp_path, monkeypatch):
    import projects_store

    store = projects_store.ProjectsStore(tmp_path)
    monkeypatch.setattr("app.projects_store", store)
    # also patch the page module store reference used by router
    import app_pages
    monkeypatch.setattr("app_pages.projects_store", store)

    client = TestClient(app)
    created = client.post("/api/projects", json={"name": "Demo", "description": "x"})
    assert created.status_code == 200
    body = created.json()
    pid = body["project"]["id"]

    listed = client.get("/api/projects")
    assert listed.status_code == 200
    assert any(p["id"] == pid for p in listed.json()["projects"])

    got = client.get(f"/api/projects/{pid}")
    assert got.status_code == 200

    upd = client.put(f"/api/projects/{pid}", json={"description": "y"})
    assert upd.status_code == 200
    assert upd.json()["project"]["description"] == "y"

    deleted = client.delete(f"/api/projects/{pid}")
    assert deleted.status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404
