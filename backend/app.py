"""FastAPI-Backend für Westliche Astrologie, Human Design, BaZi, Feng Shui (Ba Zhai & Fliegende Sterne) & KI-Deutung."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
import os
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.bazi import calculate_bazi
from src.calculator import (
    build_horizons_verification_url,
    calculate_chart,
    normalize_house_system,
)
from src.ephemeris_setup import ensure_ephemeris_files
from src.fengshui import calculate_feng_shui
from src.geocoding import convert_local_to_utc_and_jd, search_locations
from src.human_design import calculate_human_design
from src.interpreter import (
    DEFAULT_NEAR_AI_MODEL,
    build_structured_summary,
    generate_ai_interpretation,
    generate_bazi_interpretation,
    generate_fengshui_interpretation,
    generate_human_design_interpretation,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_EPHE_DIR = PROJECT_ROOT / "backend" / "ephe"
FRONTEND_DIR = PROJECT_ROOT / "frontend"


def _load_local_env() -> None:
    """Lädt lokale .env-Variablen (ohne vorhandene Environment Variables zu überschreiben)."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_local_env()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_ephemeris_files(BACKEND_EPHE_DIR)
    yield


app = FastAPI(
    title="Astrologie- & Metaphysik-Portal API (Swiss Ephemeris, Human Design, BaZi & Feng Shui)",
    version="2.0.0",
    lifespan=lifespan,
)

if FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


class BaseBirthRequest(BaseModel):
    name: str = Field(default="", max_length=120)
    day: int = Field(..., ge=1, le=31)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=1800, le=2399)
    hour: int = Field(..., ge=0, le=23)
    minute: int = Field(..., ge=0, le=59)
    latitude: float = Field(..., ge=-89.9, le=89.9)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone: str = Field(..., min_length=1, max_length=80)
    location_label: str = Field(default="", max_length=200)


class CalculateRequest(BaseBirthRequest):
    house_system: str = Field(default="P")
    include_chiron: bool = Field(default=True)
    include_pholus: bool = Field(default=True)
    include_lilith: bool = Field(default=True)


class BaZiRequest(BaseBirthRequest):
    gender: str = Field(default="female")


class FengShuiRequest(BaseBirthRequest):
    gender: str = Field(default="female")
    building_year: int = Field(default=2024, ge=1864, le=2200)
    facing_degree: float = Field(default=180.0, ge=0.0, lt=360.0)
    target_year: int = Field(default=2026, ge=1900, le=2200)


class InterpretRequest(BaseModel):
    module: str = Field(default="western")
    chart_data: dict[str, Any]


def _validate_and_convert_time(req: BaseBirthRequest) -> dict[str, Any]:
    try:
        datetime(req.year, req.month, req.day, req.hour, req.minute)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Ungültiges Datum oder Uhrzeit: {exc}") from exc

    try:
        ZoneInfo(req.timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=422, detail=f"Unbekannte IANA-Zeitzone: '{req.timezone}'"
        ) from exc

    return convert_local_to_utc_and_jd(
        year=req.year,
        month=req.month,
        day=req.day,
        hour=req.hour,
        minute=req.minute,
        timezone_name=req.timezone,
    )


@app.get("/")
def serve_index() -> FileResponse:
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Frontend index.html nicht gefunden.")
    return FileResponse(index_path)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    paths = ensure_ephemeris_files(BACKEND_EPHE_DIR)
    api_key = os.getenv("NEAR_AI_API_KEY", "").strip()
    return {
        "status": "ok",
        "ephe_dir": str(BACKEND_EPHE_DIR),
        "ephemeris_files": {k: v.stat().st_size for k, v in paths.items()},
        "ai_configured": bool(api_key and api_key != "dein_near_ai_api_key_hier"),
        "ai_model": os.getenv("NEAR_AI_MODEL", DEFAULT_NEAR_AI_MODEL),
        "modules": ["western", "human_design", "bazi", "fengshui"],
    }


@app.get("/api/geocode")
def geocode_endpoint(q: str = Query(..., min_length=1, max_length=120)) -> dict[str, Any]:
    query = q.strip()
    if len(query) < 2:
        return {"query": query, "results": []}
    try:
        results = search_locations(query, limit=6)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"query": query, "results": results}


@app.post("/api/calculate")
def calculate_endpoint(req: CalculateRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)

    try:
        hsys_bytes = normalize_house_system(req.house_system)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        chart = calculate_chart(
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            house_system=hsys_bytes,
            ephe_path=BACKEND_EPHE_DIR,
            include_chiron=req.include_chiron,
            include_pholus=req.include_pholus,
            include_lilith=req.include_lilith,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Berechnungsfehler: {exc}") from exc

    utc_iso = time_info["utc_iso"]
    horizons_links = {
        "sun": build_horizons_verification_url(utc_iso, command="10"),
        "moon": build_horizons_verification_url(utc_iso, command="301"),
        "mars": build_horizons_verification_url(utc_iso, command="499"),
    }

    response_payload = {
        "input": {
            "name": req.name.strip(),
            "location_label": req.location_label.strip(),
            "day": req.day,
            "month": req.month,
            "year": req.year,
            "hour": req.hour,
            "minute": req.minute,
            "latitude": req.latitude,
            "longitude": req.longitude,
            "timezone": req.timezone,
            "house_system": chart["house_system"],
            "include_chiron": req.include_chiron,
            "include_pholus": req.include_pholus,
            "include_lilith": req.include_lilith,
        },
        "metadata": {
            **time_info,
            "latitude": req.latitude,
            "longitude": req.longitude,
            "ephemeris_source": chart["ephemeris_source"],
            "ephemeris_path": chart["ephemeris_path"],
            "swisseph_flags": chart["swisseph_flags"],
            "swisseph_version": chart["swisseph_version"],
            "horizons_url": horizons_links["sun"],
            "horizons_links": horizons_links,
        },
        "house_system": chart["house_system"],
        "house_system_name": chart["house_system_name"],
        "angles": chart["angles"],
        "houses": chart["houses"],
        "planets": chart["planets"],
    }
    response_payload["structured_summary"] = build_structured_summary(response_payload)
    return response_payload


@app.post("/api/human-design")
def human_design_endpoint(req: BaseBirthRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        hd = calculate_human_design(jd_ut=time_info["jd_ut"], ephe_path=BACKEND_EPHE_DIR)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Human-Design-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "human_design": hd,
    }


@app.post("/api/bazi")
def bazi_endpoint(req: BaZiRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        bazi = calculate_bazi(
            utc_iso=time_info["utc_iso"],
            jd_ut=time_info["jd_ut"],
            longitude=req.longitude,
            gender=req.gender,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"BaZi-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "bazi": bazi,
    }


@app.post("/api/fengshui")
def fengshui_endpoint(req: FengShuiRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        fs = calculate_feng_shui(
            utc_iso=time_info["utc_iso"],
            jd_ut=time_info["jd_ut"],
            gender=req.gender,
            building_year=req.building_year,
            facing_degree=req.facing_degree,
            target_year=req.target_year,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Feng-Shui-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "feng_shui": fs,
    }


@app.post("/api/interpret")
def interpret_endpoint(req: InterpretRequest) -> dict[str, Any]:
    module = req.module.strip().lower()
    chart_data = req.chart_data

    if module == "western":
        if "planets" not in chart_data or "houses" not in chart_data or "angles" not in chart_data:
            raise HTTPException(status_code=422, detail="Unvollständige Horoskopdaten für die Auswertung.")
        structured = chart_data.get("structured_summary") or build_structured_summary(chart_data)
        ai_result = generate_ai_interpretation(chart_data, structured=structured)
        return {"structured_summary": structured, "ai_interpretation": ai_result}

    if module == "human_design":
        ai_result = generate_human_design_interpretation(chart_data)
        return {"ai_interpretation": ai_result}

    if module == "bazi":
        ai_result = generate_bazi_interpretation(chart_data)
        return {"ai_interpretation": ai_result}

    if module == "fengshui":
        ai_result = generate_fengshui_interpretation(chart_data)
        return {"ai_interpretation": ai_result}

    raise HTTPException(status_code=422, detail=f"Unbekanntes Modul: '{req.module}'")
