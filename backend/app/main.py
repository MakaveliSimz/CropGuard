"""CropGuard API. The backend owns all model inference; the Streamlit client only calls HTTP."""

import json
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from . import climate, suppliers
from .model import ModelUnavailable, Screener
from .settings import DATA_DIR, MAX_UPLOAD_BYTES

app = FastAPI(title="CropGuard API", version="0.2.0",
              description="Climate-Smart Agricultural Intelligence. Identify diseases. Anticipate risks. Protect your harvest.")
screener = Screener()
COUNTRIES = json.loads((DATA_DIR / "countries.json").read_text(encoding="utf-8"))
EVALUATION = json.loads((DATA_DIR / "evaluation.json").read_text(encoding="utf-8"))
KNOWLEDGE = climate.KNOWLEDGE
REFERRAL = ("Please confirm this with an agricultural extension officer before buying or applying any chemical, "
            "and always follow the current local product label.")


def _country(name):
    if name not in climate.SADC:
        raise HTTPException(404, f"Unknown SADC country: {name}")
    return COUNTRIES["countries"].get(name, {})


def coverage(name):
    entry = _country(name)
    return dict(
        country=name, selectable=True,
        image_screening="experimental",
        climate_points=len(climate.localities(name)),
        climate_advisory="historical_screening",
        extension_referral="pathway_identified" if "extension" in entry else "not_verified",
        regulator="pathway_identified" if "regulator" in entry else "not_reviewed",
        chemical_advice="withheld",
    )


@app.get("/api/health")
def health():
    return dict(status="ok", model_available=screener.available(), climate_localities=len(climate.LOCALITIES))


@app.get("/api/countries")
def countries():
    return [coverage(name) for name in climate.SADC]


@app.get("/api/localities")
def all_localities():
    return [{k: p[k] for k in ("country", "locality", "latitude", "longitude", "same_grid_cell_as")}
            for p in climate.LOCALITIES]


@app.get("/api/countries/{country}/localities")
def country_localities(country: str):
    _country(country)
    return climate.localities(country)


@app.get("/api/nearest")
def nearest(latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180),
            country: str | None = None):
    if country:
        _country(country)
    return climate.nearest(latitude, longitude, country)


@app.get("/api/climate")
def climate_summary(country: str, locality: str):
    try:
        return climate.summary(country, locality)
    except climate.NotFound as error:
        raise HTTPException(404, str(error))


@app.get("/api/climate/seasons")
def climate_seasons(country: str, locality: str, start_month: int = Query(ge=1, le=12),
                    length: int = Query(ge=1, le=12)):
    try:
        return climate.season_by_year(country, locality, start_month, length)
    except climate.NotFound as error:
        raise HTTPException(404, str(error))


class AdvisoryRequest(BaseModel):
    country: str
    locality: str
    crop: Literal["maize", "tomato"]
    start_month: int = Field(ge=1, le=12)
    months: int = Field(ge=1, le=8)
    system: Literal["rainfed", "irrigated"]


@app.post("/api/advisory")
def advisory(request: AdvisoryRequest):
    _country(request.country)
    try:
        result = climate.advisory(request.country, request.locality, request.crop, request.start_month,
                                  request.months, request.system)
    except climate.NotFound as error:
        raise HTTPException(404, str(error))
    return dict(result, assistance=assistance(request.country))


@app.get("/api/assistance/{country}")
def assistance(country: str):
    entry = _country(country)
    return dict(
        coverage=coverage(country), extension=entry.get("extension"), regulator=entry.get("regulator"),
        chemical_advice=dict(status="withheld", reason=(
            f"CropGuard has not verified any currently authorised product and approved label for {country}. "
            "Named chemicals, rates and schedules are not shown.")),
        referral=REFERRAL, reviewed=COUNTRIES["reviewed"],
    )


@app.post("/api/assess")
async def assess(image: UploadFile = File(...), crop: Literal["maize", "tomato"] = Form(...),
                 country: str = Form(...)):
    _country(country)
    payload = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Photo is larger than 10 MB.")
    try:
        result = screener.assess(payload, crop)
    except ModelUnavailable as error:
        raise HTTPException(503, str(error))
    except Exception:
        raise HTTPException(400, "This file could not be read as a photo. Please upload a JPG or PNG image.")
    condition = KNOWLEDGE["conditions"].get(result["condition"]) if result["condition"] else None
    return dict(result, info=condition,
                sources=[KNOWLEDGE["sources"][s] for s in condition["sources"]] if condition else [],
                assistance=assistance(country), status="experimental",
                notice="Experimental research feature. This is a preliminary possibility, not a diagnosis.")


@app.get("/api/suppliers")
def find_suppliers(latitude: float = Query(ge=-35, le=6), longitude: float = Query(ge=10, le=64),
                   radius_km: int = Query(25, ge=5, le=50)):
    try:
        return suppliers.find(latitude, longitude, radius_km)
    except suppliers.LookupFailed as error:
        raise HTTPException(502, str(error))


@app.get("/api/evidence")
def evidence():
    return dict(EVALUATION, climate_method=KNOWLEDGE["climate_screen"],
                localities=[{k: p[k] for k in ("country", "locality", "latitude", "longitude", "phase",
                                                "same_grid_cell_as", "retrieved")} for p in climate.LOCALITIES])
