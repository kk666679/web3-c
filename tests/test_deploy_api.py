import json
from pathlib import Path

from fastapi.testclient import TestClient

import app as app_module


def test_deploy_action_writes_local_artifact(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "BASE_DIR", tmp_path)
    client = TestClient(app_module.app)

    res = client.post("/api/actions/deploy", json={"network": "polygon-amoy", "file": "contracts/Escrow.sol"})
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["network"] == "polygon-amoy"
    assert body["file"] == "contracts/Escrow.sol"
    assert body["tx"].startswith("0x")

    artifact = tmp_path / body["artifact"]
    assert artifact.exists()
    saved = json.loads(artifact.read_text())
    assert saved["tx"] == body["tx"]

    log = tmp_path / "data" / "exports" / "deployments.jsonl"
    assert log.exists()
    lines = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
    assert any(row["tx"] == body["tx"] for row in lines)

    name = artifact.name
    fetched = client.get(f"/api/actions/export/{name}")
    assert fetched.status_code == 200
    assert fetched.json()["tx"] == body["tx"]
