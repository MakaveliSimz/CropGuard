import csv
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import climate
from app.main import app, screener

ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)
needs_model = pytest.mark.skipif(not screener.available(), reason="model not downloaded")


def png(color=(40, 140, 40), size=(300, 300), noise=True):
    import numpy as np
    rng = np.random.default_rng(0)
    array = np.full((*size, 3), color, dtype=np.uint8)
    if noise:
        array = np.clip(array + rng.integers(-60, 60, array.shape), 0, 255).astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, format="PNG")
    return buffer.getvalue()


def test_all_16_sadc_countries_selectable_with_separate_coverage():
    rows = client.get("/api/countries").json()
    assert len(rows) == 16 and {r["country"] for r in rows} == set(climate.SADC)
    assert all(r["chemical_advice"] == "withheld" for r in rows)
    assert all(r["climate_points"] >= 1 for r in rows)
    by = {r["country"]: r for r in rows}
    assert by["Zimbabwe"]["extension_referral"] == "pathway_identified"
    assert by["Angola"]["extension_referral"] == "not_verified"


def test_climate_summary_uses_real_normals():
    data = client.get("/api/climate", params=dict(country="Zambia", locality="Choma")).json()
    assert len(data["normals"]) == 12
    assert data["annual_rain_mm"] == pytest.approx(784.8, abs=0.1)  # Phase 1B reported value
    assert data["place"]["request_url"].startswith("https://power.larc.nasa.gov/")
    assert len(data["spread"]) == 12
    assert all(s["rain_p10"] <= s["rain_p90"] and s["temperature_min"] <= n["temperature_c"] <= s["temperature_max"]
               for s, n in zip(data["spread"], data["normals"]))


def test_all_localities_for_map():
    places = client.get("/api/localities").json()
    assert len(places) == 23 and {p["country"] for p in places} == set(climate.SADC)


def test_seasons_cross_year_end():
    data = client.get("/api/climate/seasons", params=dict(country="Zimbabwe", locality="Marondera",
                                                         start_month=11, length=5)).json()
    assert data["months"] == ["Nov", "Dec", "Jan", "Feb", "Mar"]
    assert len(data["seasons"]) == 29  # 1991/92 ... 2019/20


def test_advisory_levels_and_disclaimers():
    body = dict(country="Zimbabwe", locality="Marondera", crop="tomato", start_month=11, months=5, system="rainfed")
    data = client.post("/api/advisory", json=body).json()
    assert {d["key"] for d in data["diseases"]} == {"tomato_early_blight", "tomato_late_blight"}
    assert all(m["level"] in {"higher", "moderate", "lower"} for d in data["diseases"] for m in d["months"])
    assert "not a forecast" in data["method"]["not_a_forecast"]
    assert data["assistance"]["chemical_advice"]["status"] == "withheld"
    irrigated = client.post("/api/advisory", json=dict(body, system="irrigated")).json()
    assert irrigated["notes"]


def test_duplicate_grid_cell_flagged():
    places = {p["locality"]: p for p in client.get("/api/countries/Zimbabwe/localities").json()}
    assert places["Harare"]["same_grid_cell_as"] == "Marondera"


def test_unknown_country_rejected():
    assert client.get("/api/assistance/Kenya").status_code == 404
    assert client.get("/api/countries/Kenya/localities").status_code == 404


def test_nearest_locality():
    data = client.get("/api/nearest", params=dict(latitude=-17.9, longitude=31.0, country="Zimbabwe")).json()
    assert data["locality"] in {"Harare", "Marondera"}


@needs_model
def test_poor_photo_requests_retake():
    data = client.post("/api/assess", files={"image": ("a.png", png(size=(60, 60)), "image/png")},
                       data=dict(crop="maize", country="Zambia")).json()
    assert data["decision"] == "retake" and "too_small" in data["quality"]["problems"]
    dark = client.post("/api/assess", files={"image": ("b.png", png(color=(5, 5, 5), noise=False), "image/png")},
                       data=dict(crop="maize", country="Zambia")).json()
    assert dark["decision"] == "retake"


def test_non_image_rejected():
    response = client.post("/api/assess", files={"image": ("x.png", b"not an image", "image/png")},
                           data=dict(crop="tomato", country="Zimbabwe"))
    assert response.status_code in {400, 503}


@needs_model
def test_service_reproduces_locked_phase1b_holdout_decisions():
    """The deployed rule must make the same accept/reject decisions as the measured Phase 1B rule."""
    csv_path = ROOT / "data/processed/phase1b/holdout-tiny.csv"
    folder = ROOT / "data/raw/phase1b/holdout"
    if not csv_path.exists() or not folder.exists():
        pytest.skip("local research data not present")
    with csv_path.open(encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["variant"] == "original"]
    assert len(rows) == 42
    accepted = 0
    for row in rows:
        payload = (folder / row["file"]).read_bytes()
        for crop in ("maize", "tomato"):
            result = screener.assess(payload, crop)
            expected = row[f"{crop}_screened_pass"] == "True"
            assert (result["decision"] == "preliminary_match") == expected, (row["file"], crop, result["decision"])
            accepted += expected
    assert accepted == 15  # 14 correct pilot acceptances + 1 known potato false acceptance
