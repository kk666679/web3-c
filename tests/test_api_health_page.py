from fastapi.testclient import TestClient

from app import app


def test_api_health_page_renders():
    client = TestClient(app)
    r = client.get("/api-health")
    assert r.status_code == 200
    assert "health-summary" in r.text
    assert "health-grid" in r.text


def test_api_health_page_shows_every_check():
    client = TestClient(app)
    r = client.get("/api-health")
    for name in [
        "ai_elements", "workspace", "projects", "activity_log",
        "settings", "terminal", "llm", "mcp", "git", "python",
    ]:
        assert f'data-check="{name}"' in r.text


def test_api_health_page_reflects_current_status():
    client = TestClient(app)
    body = client.get("/api/health").json()
    html = client.get("/api-health").text
    assert f'data-status="{body["status"]}"' in html


def test_api_health_page_links_to_raw_json():
    client = TestClient(app)
    r = client.get("/api-health")
    assert 'href="/api/health"' in r.text


def test_api_health_in_nav():
    client = TestClient(app)
    for route in ["/dashboard", "/docs", "/settings"]:
        html = client.get(route).text
        assert 'href="/api-health"' in html, f"nav missing on {route}"


def test_api_health_active_state():
    client = TestClient(app)
    html = client.get("/api-health").text
    assert html.count('aria-current="page"') >= 1
    assert 'href="/api-health"' in html


def test_api_health_js_controls_present():
    client = TestClient(app)
    html = client.get("/api-health").text
    for marker in ["refresh-btn", "auto-refresh"]:
        assert marker in html
