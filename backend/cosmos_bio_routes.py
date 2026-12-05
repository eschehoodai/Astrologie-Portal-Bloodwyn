"""FastAPI-Router für Säule 5 (Weltraumwetter, Biodynamischer Mond, Biorhythmus/Chrono, Berater-Kompass)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.biodynamic_moon import calculate_biodynamic_moon
from src.biorhythm_chrono import calculate_biorhythm_chrono, load_chronotype_data
from src.cosmic_compass import calculate_cosmic_compass
from src.space_weather import calculate_space_weather

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EPHE_DIR = PROJECT_ROOT / "backend" / "ephe"
if not EPHE_DIR.exists():
    EPHE_DIR = PROJECT_ROOT / "ephe"

cosmos_bio_router = APIRouter()


class OptionalBirthData(BaseModel):
    day: int | None = Field(default=None, ge=1, le=31)
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=1800, le=2399)
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone: str | None = Field(default="Europe/Berlin", max_length=80)
    house_system: str = Field(default="P", min_length=1, max_length=2)


class SpaceWeatherRequest(OptionalBirthData):
    force_refresh: bool = False
    use_radix: bool = False


class BiodynamicMoonRequest(OptionalBirthData):
    target_date: str | None = Field(default=None, max_length=20)
    system: str = Field(default="thun_constellations", max_length=32)
    include_month: bool = True
    use_radix_house: bool = False


class BiorhythmChronoRequest(BaseModel):
    day: int = Field(..., ge=1, le=31)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=1800, le=2399)
    target_date: str | None = Field(default=None, max_length=20)
    include_secondary: bool = False
    partner_day: int | None = Field(default=None, ge=1, le=31)
    partner_month: int | None = Field(default=None, ge=1, le=12)
    partner_year: int | None = Field(default=None, ge=1800, le=2399)
    chronotype_preset: str | None = Field(default="bear", max_length=20)
    chronotype_answers: list[int] | None = None
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone: str | None = Field(default="Europe/Berlin", max_length=80)


class CosmicCompassRequest(OptionalBirthData):
    target_date: str | None = Field(default=None, max_length=20)
    moon_system: str = Field(default="thun_constellations", max_length=32)
    chronotype_preset: str = Field(default="bear", max_length=20)
    chronotype_answers: list[int] | None = None
    client_name: str = Field(default="", max_length=120)
    client_question: str = Field(default="", max_length=500)
    exclude_biorhythm_in_handout: bool = False
    force_refresh_weather: bool = False


@cosmos_bio_router.get("/api/chronotypes-meta")
def chronotypes_meta_endpoint() -> dict[str, Any]:
    data = load_chronotype_data()
    return {
        "chronotypes": data["chronotypes"],
        "assessment_questions": data["assessment_questions"],
    }


@cosmos_bio_router.get("/api/space-weather/live")
def space_weather_live_endpoint(force_refresh: bool = False) -> dict[str, Any]:
    try:
        sw = calculate_space_weather(force_refresh=force_refresh, birth_data=None, ephe_path=EPHE_DIR)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Weltraumwetter-Fehler: {exc}") from exc
    return {"input": {"force_refresh": force_refresh}, "space_weather": sw}


@cosmos_bio_router.post("/api/space-weather")
def space_weather_endpoint(req: SpaceWeatherRequest) -> dict[str, Any]:
    try:
        birth_data = req.model_dump() if (req.use_radix and req.year and req.month and req.day) else None
        sw = calculate_space_weather(force_refresh=req.force_refresh, birth_data=birth_data, ephe_path=EPHE_DIR)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Weltraumwetter-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "space_weather": sw}


@cosmos_bio_router.post("/api/biodynamic-moon")
def biodynamic_moon_endpoint(req: BiodynamicMoonRequest) -> dict[str, Any]:
    try:
        birth_data = req.model_dump() if (req.use_radix_house and req.year and req.month and req.day) else None
        bm = calculate_biodynamic_moon(
            target_date=req.target_date,
            timezone_name=req.timezone or "Europe/Berlin",
            system=req.system,
            include_month=req.include_month,
            birth_data=birth_data,
            ephe_path=EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Biodynamischer-Mond-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "biodynamic_moon": bm}


@cosmos_bio_router.post("/api/biorhythm-chrono")
def biorhythm_chrono_endpoint(req: BiorhythmChronoRequest) -> dict[str, Any]:
    try:
        bc = calculate_biorhythm_chrono(
            birth_day=req.day,
            birth_month=req.month,
            birth_year=req.year,
            target_date=req.target_date,
            include_secondary=req.include_secondary,
            partner_day=req.partner_day,
            partner_month=req.partner_month,
            partner_year=req.partner_year,
            chronotype_preset=req.chronotype_preset,
            chronotype_answers=req.chronotype_answers,
            birth_hour=req.hour,
            birth_minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Biorhythmus-/Chronobiologie-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "biorhythm_chrono": bc}


@cosmos_bio_router.post("/api/cosmic-compass")
def cosmic_compass_endpoint(req: CosmicCompassRequest) -> dict[str, Any]:
    try:
        cc = calculate_cosmic_compass(
            target_date=req.target_date,
            timezone_name=req.timezone or "Europe/Berlin",
            moon_system=req.moon_system,
            chronotype_preset=req.chronotype_preset,
            chronotype_answers=req.chronotype_answers,
            birth_day=req.day,
            birth_month=req.month,
            birth_year=req.year,
            birth_hour=req.hour,
            birth_minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            client_name=req.client_name,
            client_question=req.client_question,
            exclude_biorhythm_in_handout=req.exclude_biorhythm_in_handout,
            house_system=req.house_system,
            force_refresh_weather=req.force_refresh_weather,
            ephe_path=EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Berater-Kompass-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "cosmic_compass": cc}
