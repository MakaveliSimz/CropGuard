from app import main, suppliers
from app.model import Screener
from fastapi.testclient import TestClient
import io
import json


def test_missing_and_corrupt_model(tmp_path, monkeypatch):
    screen = Screener(tmp_path)
    monkeypatch.setattr(main, "screener", screen)
    client = TestClient(main.app)
    assert not client.get("/api/health").json()["model_available"]
    for name in ("config.json", "model_xai.onnx"):
        (tmp_path / name).write_bytes(b"corrupt")
    assert not screen.available()
    assert client.get("/api/countries").status_code == 200


def test_supplier_response(monkeypatch):
    monkeypatch.setattr(suppliers, "SUPPLIER_LOOKUPS", True)
    monkeypatch.setattr(suppliers, "_CACHE", {})
    payload = {"elements": [{"type": "node", "id": 123, "lat": -18, "lon": 31,
                             "tags": {"name": "Fixture", "shop": "agrarian"}}]}
    monkeypatch.setattr(suppliers, "urlopen", lambda *a, **kw: io.BytesIO(json.dumps(payload).encode()))
    client = TestClient(main.app)
    path = "/api/suppliers?latitude=-18&longitude=31"
    result = client.get(path).json()
    assert result["status"] == "community_mapped_unverified"
    assert result["results"][0]["osm_url"] == "https://www.openstreetmap.org/node/123"
    monkeypatch.setattr(suppliers, "SUPPLIER_LOOKUPS", False)
    assert client.get(path).status_code == 502
