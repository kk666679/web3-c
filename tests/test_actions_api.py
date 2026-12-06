from fastapi.testclient import TestClient

from app import app


def test_run_action_allows_only_allowlisted_commands():
    client = TestClient(app)
    ok = client.post('/api/actions/run', json={'command': 'python -m compileall app.py'})
    assert ok.status_code == 200
    assert ok.json()['ok'] is True

    blocked = client.post('/api/actions/run', json={'command': 'echo hacked'})
    assert blocked.status_code == 400
    body = blocked.json()
    assert body['ok'] is False
    assert 'not allowed' in body['error'].lower()


def test_demo_action_unknown_returns_error_state():
    client = TestClient(app)
    res = client.post('/api/ui/demo/action', json={'action': 'nope'})
    assert res.status_code == 200
    body = res.json()
    assert body['ok'] is False
    assert 'unknown action' in body['error']
    assert 'state' in body
