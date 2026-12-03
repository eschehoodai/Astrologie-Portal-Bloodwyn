"""FastAPI-Router für Säule 3 (Orakel & San Shi — Stufe 9)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.daliuren import calculate_daliuren
from src.geocoding import convert_local_to_utc_and_jd
from src.geomancy import calculate_geomancy
from src.iching import calculate_iching
from src.ilm_al_huruf import calculate_ilm_al_huruf
from src.ogham_runes import calculate_ogham_runes
from src.qimen import calculate_qimen
from src.tarot_lenormand import calculate_tarot_lenormand

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EPHE_DIR = PROJECT_ROOT / "backend" / "ephe"
if not EPHE_DIR.exists():
    EPHE_DIR = PROJECT_ROOT / "ephe"

oracle_router = APIRouter(prefix="/api", tags=["oracles"])


class MomentOracleRequest(BaseModel):
    year: int | None = Field(None, ge=1850, le=2200)
    month: int | None = Field(None, ge=1, le=12)
    day: int | None = Field(None, ge=1, le=31)
    hour: int | None = Field(None, ge=0, le=23)
    minute: int | None = Field(None, ge=0, le=59)
    latitude: float = Field(52.52, ge=-90.0, le=90.0)
    longitude: float = Field(13.405, ge=-180.0, le=180.0)
    timezone: str = Field("Europe/Berlin")
    place_name: str = Field("Berlin, Deutschland")
    question: str = Field("", max_length=400)


class QiMenRequest(MomentOracleRequest):
    topic: str = Field("allgemein", description="Strategie-Fokus: allgemein, karriere, finanzen, verhandlung, beziehung, reise, gesundheit")


class DaLiuRenRequest(MomentOracleRequest):
    pass


class IChingRequest(BaseModel):
    method: str = Field("coins", description="coins | yarrow | manual")
    lines: list[int] | None = Field(None, description="Optional 6 Linien von unten nach oben (Werte 6, 7, 8 oder 9)")
    question: str = Field("", max_length=400)


class TarotLenormandRequest(BaseModel):
    deck: str = Field("tarot", description="tarot | lenormand")
    spread: str = Field("three", description="Tarot: daily, three, celtic_cross | Lenormand: daily, three, five_cross, nine_box")
    question: str = Field("", max_length=400)
    allow_reversed: bool = Field(True)
    drawn_indices: list[int] | None = Field(None)
    drawn_reversed: list[bool] | None = Field(None)
    birth_day: int | None = Field(None, ge=1, le=31)
    birth_month: int | None = Field(None, ge=1, le=12)
    birth_year: int | None = Field(None, ge=1850, le=2200)
    target_year: int | None = Field(None, ge=1850, le=2200)


class GeomancyRequest(BaseModel):
    rows: list[int] | None = Field(None, description="Optional 16 punktierte Reihen (je >= 1 Punkt)")
    question: str = Field("", max_length=400)
    question_house: int = Field(7, ge=1, le=12)


class OghamRunesRequest(BaseModel):
    tradition: str = Field("runes", description="runes | ogham")
    count: int = Field(3, description="1 oder 3 Zeichen")
    include_forfeda: bool = Field(False)
    allow_reversed: bool = Field(True)
    drawn_indices: list[int] | None = Field(None)
    drawn_reversed: list[bool] | None = Field(None)
    question: str = Field("", max_length=400)
    birth_day: int | None = Field(None, ge=1, le=31)
    birth_month: int | None = Field(None, ge=1, le=12)
    birth_year: int | None = Field(None, ge=1850, le=2200)


class IlmAlHurufRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=200)
    compare_text: str = Field("", max_length=200)
    system: str = Field("mashriqi", description="mashriqi | maghribi")


def _resolve_moment_time(req: MomentOracleRequest) -> tuple[dict[str, Any], dict[str, Any]]:
    tz_name = (req.timezone or "Europe/Berlin").strip()
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"Unbekannte IANA-Zeitzone: '{tz_name}'") from exc

    if None in (req.year, req.month, req.day, req.hour, req.minute):
        now_local = datetime.now(timezone.utc).astimezone(tz)
        y, m, d, h, mi = now_local.year, now_local.month, now_local.day, now_local.hour, now_local.minute
    else:
        y, m, d, h, mi = int(req.year), int(req.month), int(req.day), int(req.hour), int(req.minute)
        try:
            datetime(y, m, d, h, mi)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Datum oder Uhrzeit: {exc}") from exc

    time_info = convert_local_to_utc_and_jd(y, m, d, h, mi, tz_name)
    moment_meta = {
        "local_display": f"{d:02d}.{m:02d}.{y:04d} {h:02d}:{mi:02d}",
        "timezone": tz_name,
        "place_name": req.place_name or "Aktueller Standort",
        "latitude": req.latitude,
        "longitude": req.longitude,
        "utc_iso": time_info["utc_iso"],
    }
    return time_info, moment_meta


@oracle_router.post("/qimen")
def qimen_endpoint(req: QiMenRequest) -> dict[str, Any]:
    time_info, moment_meta = _resolve_moment_time(req)
    try:
        result = calculate_qimen(
            utc_iso=time_info["utc_iso"],
            jd_ut=float(time_info["jd_ut"]),
            longitude=req.longitude,
            question=req.question,
            topic=req.topic,
            ephe_path=EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "qimen",
        "moment": moment_meta,
        "qimen": result,
    }


@oracle_router.post("/daliuren")
def daliuren_endpoint(req: DaLiuRenRequest) -> dict[str, Any]:
    time_info, moment_meta = _resolve_moment_time(req)
    try:
        result = calculate_daliuren(
            utc_iso=time_info["utc_iso"],
            jd_ut=float(time_info["jd_ut"]),
            latitude=req.latitude,
            longitude=req.longitude,
            question=req.question,
            ephe_path=EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "daliuren",
        "moment": moment_meta,
        "daliuren": result,
    }


@oracle_router.post("/iching")
def iching_endpoint(req: IChingRequest) -> dict[str, Any]:
    try:
        result = calculate_iching(
            method=req.method,
            lines=req.lines,
            question=req.question,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "iching",
        "iching": result,
    }


@oracle_router.post("/tarot-lenormand")
def tarot_lenormand_endpoint(req: TarotLenormandRequest) -> dict[str, Any]:
    try:
        result = calculate_tarot_lenormand(
            deck=req.deck,
            spread=req.spread,
            question=req.question,
            allow_reversed=req.allow_reversed,
            drawn_indices=req.drawn_indices,
            drawn_reversed=req.drawn_reversed,
            birth_day=req.birth_day,
            birth_month=req.birth_month,
            birth_year=req.birth_year,
            target_year=req.target_year,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "tarot_lenormand",
        "tarot_lenormand": result,
    }


@oracle_router.post("/geomancy")
def geomancy_endpoint(req: GeomancyRequest) -> dict[str, Any]:
    try:
        result = calculate_geomancy(
            rows=req.rows,
            question=req.question,
            question_house=req.question_house,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "geomancy",
        "geomancy": result,
    }


@oracle_router.post("/ogham-runes")
def ogham_runes_endpoint(req: OghamRunesRequest) -> dict[str, Any]:
    try:
        result = calculate_ogham_runes(
            tradition=req.tradition,
            count=req.count,
            include_forfeda=req.include_forfeda,
            allow_reversed=req.allow_reversed,
            drawn_indices=req.drawn_indices,
            drawn_reversed=req.drawn_reversed,
            question=req.question,
            birth_day=req.birth_day,
            birth_month=req.birth_month,
            birth_year=req.birth_year,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "ogham_runes",
        "ogham_runes": result,
    }


@oracle_router.post("/ilm-al-huruf")
def ilm_al_huruf_endpoint(req: IlmAlHurufRequest) -> dict[str, Any]:
    try:
        result = calculate_ilm_al_huruf(
            text=req.text,
            compare_text=req.compare_text,
            system=req.system,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "module": "ilm_al_huruf",
        "ilm_al_huruf": result,
    }
