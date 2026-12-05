"""FastAPI-Router für Säule 4 (Körper, Raum, Konstitution & Psyche — Etappe 9A)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.alchemy import calculate_alchemy
from src.archetypes_journey import calculate_archetypes_journey
from src.ayurveda import calculate_ayurveda
from src.chakras import calculate_chakras
from src.enneagram import calculate_enneagram
from src.geocoding import convert_local_to_utc_and_jd
from src.tcm_clock import calculate_tcm_clock
from src.vastu import calculate_vastu

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EPHE_DIR = PROJECT_ROOT / "backend" / "ephe"

holistic_router = APIRouter()


class VastuRequest(BaseModel):
    entrance_deg: float = Field(default=45.0, ge=0.0, le=360.0)
    rooms_by_zone: dict[str, str] = Field(default_factory=dict)


class AyurvedaRequest(BaseModel):
    prakriti_answers: dict[str, str] = Field(default_factory=dict)
    vikriti_answers: dict[str, str] = Field(default_factory=dict)
    local_hour: int | None = Field(default=None, ge=0, le=23)
    month: int | None = Field(default=None, ge=1, le=12)


class TcmClockRequest(BaseModel):
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    day: int | None = Field(default=None, ge=1, le=31)
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=1800, le=2399)
    birth_hour: int | None = Field(default=None, ge=0, le=23)
    birth_minute: int | None = Field(default=None, ge=0, le=59)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone: str | None = Field(default=None, max_length=80)


class ChakrasRequest(BaseModel):
    use_radix: bool = Field(default=True)
    checkin_scores: dict[str, int] | None = Field(default=None)
    house_system: str = Field(default="P", min_length=1, max_length=2)
    day: int | None = Field(default=None, ge=1, le=31)
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=1800, le=2399)
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone: str | None = Field(default=None, max_length=80)


@holistic_router.post("/api/vastu")
def vastu_endpoint(req: VastuRequest) -> dict[str, Any]:
    try:
        va = calculate_vastu(entrance_deg=req.entrance_deg, rooms_by_zone=req.rooms_by_zone)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Vastu-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "vastu": va}


@holistic_router.post("/api/ayurveda")
def ayurveda_endpoint(req: AyurvedaRequest) -> dict[str, Any]:
    try:
        ay = calculate_ayurveda(
            prakriti_answers=req.prakriti_answers,
            vikriti_answers=req.vikriti_answers,
            local_hour=req.local_hour,
            month=req.month,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ayurveda-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "ayurveda": ay}


@holistic_router.post("/api/tcm-clock")
def tcm_clock_endpoint(req: TcmClockRequest) -> dict[str, Any]:
    try:
        tcm = calculate_tcm_clock(
            hour=req.hour,
            minute=req.minute,
            birth_day=req.day,
            birth_month=req.month,
            birth_year=req.year,
            birth_hour=req.birth_hour,
            birth_minute=req.birth_minute,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TCM-Organuhr-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "tcm_clock": tcm}


@holistic_router.post("/api/chakras")
def chakras_endpoint(req: ChakrasRequest) -> dict[str, Any]:
    jd_ut: float | None = None
    lat: float | None = None
    lon: float | None = None
    if req.use_radix and req.year and req.month and req.day and req.latitude is not None and req.longitude is not None:
        h = 12 if req.hour is None else req.hour
        m = 0 if req.minute is None else req.minute
        tz = req.timezone or "Europe/Berlin"
        try:
            datetime(req.year, req.month, req.day, h, m)
            ZoneInfo(tz)
        except (ValueError, ZoneInfoNotFoundError, KeyError) as exc:
            raise HTTPException(status_code=422, detail=f"Ungültige Geburtsdaten für Chakra-Radix: {exc}") from exc
        t_info = convert_local_to_utc_and_jd(year=req.year, month=req.month, day=req.day, hour=h, minute=m, timezone_name=tz)
        jd_ut = float(t_info["jd_ut"])
        lat = float(req.latitude)
        lon = float(req.longitude)

    if jd_ut is None and not req.checkin_scores:
        raise HTTPException(
            status_code=422,
            detail="Bitte entweder vollständige Geburtsdaten (für Radix-Analyse) eingeben oder den Check-in aktivieren.",
        )

    try:
        chk = calculate_chakras(
            jd_ut=jd_ut,
            latitude=lat,
            longitude=lon,
            checkin_scores=req.checkin_scores,
            house_system=req.house_system,
            ephe_path=EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chakra-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "chakras": chk}


class EnneagramRequest(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)
    direct_type: int | None = Field(default=None, ge=1, le=9)
    direct_wing: int | None = Field(default=None, ge=1, le=9)
    instinct: str = Field(default="SP", max_length=4)


class AlchemyRequest(BaseModel):
    day: int = Field(ge=1, le=31)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=1800, le=2399)
    hour: int = Field(default=12, ge=0, le=23)
    minute: int = Field(default=0, ge=0, le=59)
    latitude: float = Field(ge=-89.9, le=89.9)
    longitude: float = Field(ge=-180.0, le=180.0)
    timezone: str = Field(default="Europe/Berlin", max_length=80)
    house_system: str = Field(default="P", min_length=1, max_length=2)


class ArchetypesJourneyRequest(BaseModel):
    use_radix: bool = Field(default=True)
    self_scores: dict[str, int] | None = Field(default=None)
    day: int | None = Field(default=None, ge=1, le=31)
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=1800, le=2399)
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone: str | None = Field(default=None, max_length=80)
    target_date: str | None = Field(default=None, max_length=16)
    house_system: str = Field(default="P", min_length=1, max_length=2)


@holistic_router.post("/api/enneagram")
def enneagram_endpoint(req: EnneagramRequest) -> dict[str, Any]:
    try:
        enn = calculate_enneagram(
            answers=req.answers,
            direct_type=req.direct_type,
            direct_wing=req.direct_wing,
            instinct=req.instinct,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Enneagramm-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "enneagram": enn}


@holistic_router.post("/api/alchemy")
def alchemy_endpoint(req: AlchemyRequest) -> dict[str, Any]:
    try:
        datetime(req.year, req.month, req.day, req.hour, req.minute)
        ZoneInfo(req.timezone)
    except (ValueError, ZoneInfoNotFoundError, KeyError) as exc:
        raise HTTPException(status_code=422, detail=f"Ungültige Geburtsdaten für Alchemie: {exc}") from exc
    t_info = convert_local_to_utc_and_jd(
        year=req.year,
        month=req.month,
        day=req.day,
        hour=req.hour,
        minute=req.minute,
        timezone_name=req.timezone,
    )
    try:
        alc = calculate_alchemy(
            jd_ut=float(t_info["jd_ut"]),
            latitude=float(req.latitude),
            longitude=float(req.longitude),
            house_system=req.house_system,
            ephe_path=EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Alchemie-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "alchemy": alc}


@holistic_router.post("/api/archetypes-journey")
def archetypes_journey_endpoint(req: ArchetypesJourneyRequest) -> dict[str, Any]:
    jd_ut: float | None = None
    target_jd_ut: float | None = None
    lat: float | None = None
    lon: float | None = None

    if req.use_radix and req.year and req.month and req.day and req.latitude is not None and req.longitude is not None:
        h = 12 if req.hour is None else req.hour
        m = 0 if req.minute is None else req.minute
        tz = req.timezone or "Europe/Berlin"
        try:
            datetime(req.year, req.month, req.day, h, m)
            ZoneInfo(tz)
        except (ValueError, ZoneInfoNotFoundError, KeyError) as exc:
            raise HTTPException(status_code=422, detail=f"Ungültige Geburtsdaten für Archetypen: {exc}") from exc
        t_info = convert_local_to_utc_and_jd(year=req.year, month=req.month, day=req.day, hour=h, minute=m, timezone_name=tz)
        jd_ut = float(t_info["jd_ut"])
        lat = float(req.latitude)
        lon = float(req.longitude)
        if req.target_date:
            try:
                td = datetime.strptime(req.target_date.strip(), "%Y-%m-%d")
                td_info = convert_local_to_utc_and_jd(year=td.year, month=td.month, day=td.day, hour=12, minute=0, timezone_name=tz)
                target_jd_ut = float(td_info["jd_ut"])
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc

    if jd_ut is None and not req.self_scores:
        raise HTTPException(
            status_code=422,
            detail="Bitte entweder vollständige Geburtsdaten (für Radix & Zyklus) eingeben oder den 12-Stationen-Selbstcheck aktivieren.",
        )

    try:
        arc = calculate_archetypes_journey(
            jd_ut=jd_ut,
            latitude=lat,
            longitude=lon,
            target_jd_ut=target_jd_ut,
            self_scores=req.self_scores,
            house_system=req.house_system,
            ephe_path=EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Archetypen-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "archetypes_journey": arc}
