"""FastAPI-Backend für Astrologie- & Metaphysik-Portal (Ausbaustufe 3 · 17 Module + Render.com)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime
import os
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.bazi import calculate_bazi
from src.calculator import (
    build_horizons_verification_url,
    calculate_chart,
    calculate_moon_day_span,
    normalize_house_system,
)
from src.celtic import CELTIC_PATH, calculate_celtic
from src.counselor_policy import (
    interpretation_context,
    normalize_counselor_depth,
    normalize_perspective,
    normalize_session_focus,
)
from src.chinese_astro import calculate_chinese_astro
from src.egyptian import EGYPTIAN_PATH, calculate_egyptian
from src.ephemeris_setup import ensure_aux_ephemeris_files, ensure_ephemeris_files
from src.fengshui import calculate_feng_shui
from src.geocoding import convert_local_to_utc_and_jd, search_locations
from src.horary import calculate_horary
from src.huber import calculate_huber
from src.human_design import calculate_human_design
from src.interpreter import (
    DEFAULT_NEAR_AI_MODEL,
    build_structured_summary,
    generate_ai_interpretation,
    generate_bazi_interpretation,
    generate_celtic_interpretation,
    generate_chinese_astro_interpretation,
    generate_egyptian_interpretation,
    generate_fengshui_interpretation,
    generate_horary_interpretation,
    generate_huber_interpretation,
    generate_human_design_interpretation,
    generate_karmic_interpretation,
    generate_maya_interpretation,
    generate_mundane_interpretation,
    generate_psychological_interpretation,
    generate_aztec_interpretation,
    generate_kabbalah_interpretation,
    generate_mahabote_interpretation,
    generate_nine_star_ki_interpretation,
    generate_pawukon_interpretation,
    generate_persian_arabic_interpretation,
    generate_tibetan_interpretation,
    generate_traditional_interpretation,
    generate_uranian_interpretation,
    generate_vedic_interpretation,
    generate_ziwei_interpretation,
    generate_ethiopian_interpretation,
    generate_malagasy_interpretation,
    generate_west_african_interpretation,
    generate_maori_interpretation,
    generate_korean_tojeong_interpretation,
    generate_thai_thaksa_interpretation,
    generate_javanese_weton_interpretation,
    generate_inca_anden_interpretation,
    generate_australian_emu_interpretation,
    generate_native_wheel_interpretation,
    generate_babylonian_interpretation,
    generate_zoroastrian_interpretation,
    generate_nordic_runes_interpretation,
    generate_slavic_wheel_interpretation,
    generate_transits_interpretation,
    generate_progressions_interpretation,
    generate_synastry_interpretation,
    generate_astrocartography_interpretation,
    generate_electional_interpretation,
    generate_draconic_helio_interpretation,
    generate_harmonics_sabian_interpretation,
    generate_medical_declinations_interpretation,
    generate_gene_keys_interpretation,
    generate_destiny_matrix_interpretation,
    generate_numerology_interpretation,
    generate_cards_of_destiny_interpretation,
    generate_shem_angels_interpretation,
    generate_dreamspell_interpretation,
)
from backend.oracle_routes import oracle_router
from backend.holistic_routes import holistic_router
from backend.cosmos_bio_routes import cosmos_bio_router
from backend.dossier_pdf import (
    PdfEngineUnavailableError,
    close_pdf_engine,
    get_pdf_capabilities,
    render_dossier_html_to_pdf,
    sanitize_pdf_filename,
)
from src.oracle_interpreter import ORACLE_INTERPRET_DISPATCH
from src.holistic_interpreter import HOLISTIC_INTERPRET_DISPATCH
from src.cosmos_bio_interpreter import COSMOS_BIO_INTERPRET_DISPATCH
from src.australian_emu import calculate_australian_emu
from src.babylonian import calculate_babylonian
from src.native_wheel import calculate_native_wheel
from src.nordic_runes import calculate_nordic_runes
from src.slavic_wheel import calculate_slavic_wheel
from src.zoroastrian import calculate_zoroastrian
from src.ethiopian import calculate_ethiopian
from src.malagasy import calculate_malagasy
from src.west_african import calculate_west_african
from src.maori import calculate_maori
from src.korean_tojeong import calculate_korean_tojeong
from src.thai_thaksa import calculate_thai_thaksa
from src.javanese_weton import calculate_javanese_weton
from src.inca_anden import calculate_inca_anden
from src.aztec import calculate_aztec
from src.kabbalah import calculate_kabbalah
from src.karmic import calculate_karmic
from src.mahabote import calculate_mahabote
from src.maya import calculate_maya
from src.mundane import MUNDANE_STATES_PATH, calculate_mundane, get_mundane_states_list
from src.nine_star_ki import calculate_nine_star_ki
from src.pawukon import calculate_pawukon
from src.persian_arabic import calculate_persian_arabic
from src.psychological import calculate_psychological
from src.tibetan import calculate_tibetan
from src.traditional import DIGNITIES_PATH, calculate_traditional
from src.uranian import calculate_uranian
from src.vedic import calculate_vedic
from src.ziwei import calculate_ziwei
from src.transits import calculate_transits
from src.progressions import calculate_progressions
from src.synastry import calculate_synastry
from src.astrocartography import calculate_astrocartography
from src.electional import calculate_electional
from src.draconic_helio import calculate_draconic_helio
from src.harmonics_sabian import calculate_harmonics_sabian
from src.medical_declinations import calculate_medical_declinations
from src.gene_keys import calculate_gene_keys
from src.destiny_matrix import calculate_destiny_matrix
from src.numerology import calculate_numerology
from src.cards_of_destiny import calculate_cards_of_destiny
from src.shem_angels import calculate_shem_angels
from src.dreamspell import calculate_dreamspell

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
    ensure_aux_ephemeris_files(BACKEND_EPHE_DIR)
    yield
    await close_pdf_engine()


app = FastAPI(
    title="Astrologie- & Metaphysik-Portal API",
    version="2.3.0",
    lifespan=lifespan,
)
app.include_router(oracle_router)
app.include_router(holistic_router)
app.include_router(cosmos_bio_router)

@app.middleware("http")
async def _no_stale_frontend_cache(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or (path.startswith("/static/") and path.endswith((".js", ".css"))):
        response.headers["Cache-Control"] = "no-cache"
    return response


if FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


class BaseBirthRequest(BaseModel):
    name: str = Field(default="", max_length=120)
    day: int = Field(..., ge=1, le=31)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=1800, le=2399)
    hour: int = Field(default=12, ge=0, le=23)
    minute: int = Field(default=0, ge=0, le=59)
    birth_time_unknown: bool = Field(default=False)
    latitude: float = Field(..., ge=-89.9, le=89.9)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone: str = Field(..., min_length=1, max_length=80)
    location_label: str = Field(default="", max_length=200)


class CalculateRequest(BaseBirthRequest):
    house_system: str = Field(default="P")
    include_chiron: bool = Field(default=True)
    include_pholus: bool = Field(default=True)
    include_lilith: bool = Field(default=True)


class TraditionalRequest(BaseBirthRequest):
    house_system: str = Field(default="W")
    target_year: int | None = Field(default=None, ge=1800, le=2399)


class PsychologicalRequest(BaseBirthRequest):
    house_system: str = Field(default="P")
    focus_topic: str = Field(default="gesamt", max_length=40)
    include_chiron: bool = Field(default=True)
    include_pholus: bool = Field(default=True)
    include_lilith: bool = Field(default=True)


class KarmicRequest(BaseBirthRequest):
    house_system: str = Field(default="P")
    node_type: str = Field(default="true", max_length=16)


class HuberRequest(BaseBirthRequest):
    target_date: str | None = Field(default=None, max_length=20)


class HoraryRequest(BaseBirthRequest):
    question: str = Field(..., min_length=3, max_length=400)
    question_house: int = Field(default=7, ge=1, le=12)


class BaZiRequest(BaseBirthRequest):
    gender: str = Field(default="female")


class FengShuiRequest(BaseBirthRequest):
    gender: str = Field(default="female")
    building_year: int = Field(default=2024, ge=1864, le=2200)
    facing_degree: float = Field(default=180.0, ge=0.0, lt=360.0)
    target_year: int = Field(default=2026, ge=1900, le=2200)


class UranianRequest(BaseBirthRequest):
    dial_modulus: float = Field(default=90.0)
    orb: float = Field(default=1.0, ge=0.25, le=2.5)


class MundaneRequest(BaseModel):
    mode: str = Field(default="state", max_length=20)
    state_id: str = Field(default="germany_1990", max_length=60)
    target_year: int = Field(default=2026, ge=1800, le=2399)
    latitude: float = Field(default=52.52, ge=-89.9, le=89.9)
    longitude: float = Field(default=13.405, ge=-180.0, le=180.0)
    timezone: str = Field(default="Europe/Berlin", min_length=1, max_length=80)
    location_label: str = Field(default="Berlin, Deutschland", max_length=200)


class ChineseAstroRequest(BaseBirthRequest):
    gender: str = Field(default="female")
    target_year: int = Field(default=2026, ge=1800, le=2399)


class VedicRequest(BaseBirthRequest):
    ayanamsa: str = Field(default="lahiri")
    target_date: str | None = Field(default=None)


class TibetanRequest(BaseBirthRequest):
    gender: str = Field(default="female")
    target_date: str | None = Field(default=None)


class CalendarDateRequest(BaseModel):
    name: str = Field(default="", max_length=120)
    day: int = Field(..., ge=1, le=31)
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=1800, le=2399)
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)
    latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone: str | None = Field(default=None, max_length=80)
    location_label: str = Field(default="", max_length=200)


class ZiWeiRequest(BaseBirthRequest):
    gender: str = Field(default="weiblich")
    target_year: int | None = Field(default=None, ge=1800, le=2399)


class NineStarKiRequest(BaseBirthRequest):
    target_date: str | None = Field(default=None)


class AztecRequest(CalendarDateRequest):
    pass


class MahaboteRequest(CalendarDateRequest):
    target_date: str | None = Field(default=None)


class PawukonRequest(CalendarDateRequest):
    target_date: str | None = Field(default=None)


class KabbalahRequest(BaseBirthRequest):
    pass


class PersianArabicRequest(BaseBirthRequest):
    target_date: str | None = Field(default=None)


class EthiopianRequest(CalendarDateRequest):
    pass


class MalagasyRequest(BaseBirthRequest):
    pass


class WestAfricanRequest(CalendarDateRequest):
    gender: str = Field(default="weiblich")


class MaoriRequest(BaseBirthRequest):
    target_date: str | None = Field(default=None)


class KoreanTojeongRequest(CalendarDateRequest):
    target_year: int | None = Field(default=None, ge=1800, le=2399)


class ThaiThaksaRequest(CalendarDateRequest):
    target_date: str | None = Field(default=None)


class JavaneseWetonRequest(CalendarDateRequest):
    target_date: str | None = Field(default=None)


class IncaAndenRequest(CalendarDateRequest):
    pass


class AustralianEmuRequest(CalendarDateRequest):
    pass


class NativeWheelRequest(CalendarDateRequest):
    pass


class BabylonianRequest(BaseBirthRequest):
    pass


class ZoroastrianRequest(CalendarDateRequest):
    pass


class NordicRunesRequest(CalendarDateRequest):
    pass


class SlavicWheelRequest(CalendarDateRequest):
    pass


class InterpretRequest(BaseModel):
    module: str = Field(default="western")
    chart_data: dict[str, Any]
    perspective: Literal["counselor", "client_handout"] = Field(default="counselor")
    counselor_depth: Literal["practitioner", "guided"] = Field(default="practitioner")
    session_focus: str | None = Field(default=None, max_length=280)
    include_current_transits: bool = Field(default=True)
    session_date: str | None = Field(default=None, max_length=20)


class TransitsRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)
    transit_year: int | None = Field(default=None, ge=1800, le=2399)
    transit_month: int | None = Field(default=None, ge=1, le=12)
    transit_day: int | None = Field(default=None, ge=1, le=31)
    transit_hour: int | None = Field(default=None, ge=0, le=23)
    transit_minute: int | None = Field(default=None, ge=0, le=59)
    timeline_days: int = Field(default=30, ge=7, le=60)
    include_yearly_slow: bool = Field(default=True)


class ProgressionsRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)
    target_year: int | None = Field(default=None, ge=1800, le=2399)
    target_month: int | None = Field(default=None, ge=1, le=12)
    target_day: int | None = Field(default=None, ge=1, le=31)
    return_year: int | None = Field(default=None, ge=1800, le=2399)
    relocation_latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    relocation_longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    relocation_label: str = Field(default="", max_length=200)


class SynastryRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)
    partner_name: str = Field(default="Person B", max_length=120)
    partner_day: int = Field(..., ge=1, le=31)
    partner_month: int = Field(..., ge=1, le=12)
    partner_year: int = Field(..., ge=1800, le=2399)
    partner_hour: int = Field(..., ge=0, le=23)
    partner_minute: int = Field(..., ge=0, le=59)
    partner_latitude: float = Field(..., ge=-89.9, le=89.9)
    partner_longitude: float = Field(..., ge=-180.0, le=180.0)
    partner_timezone: str = Field(..., min_length=1, max_length=80)
    partner_location_label: str = Field(default="", max_length=200)


class AstrocartographyRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)
    relocation_latitude: float | None = Field(default=None, ge=-89.9, le=89.9)
    relocation_longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    relocation_label: str = Field(default="", max_length=200)


class ElectionalRequest(BaseModel):
    topic: str = Field(default="hochzeit", max_length=40)
    start_day: int = Field(..., ge=1, le=31)
    start_month: int = Field(..., ge=1, le=12)
    start_year: int = Field(..., ge=1800, le=2399)
    window_days: int = Field(default=14, ge=3, le=30)
    latitude: float = Field(..., ge=-89.9, le=89.9)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    timezone: str = Field(..., min_length=1, max_length=80)
    location_label: str = Field(default="", max_length=200)
    house_system: str = Field(default="P", min_length=1, max_length=2)
    # Optionaler Geburtsabgleich
    use_natal: bool = Field(default=False)
    day: int | None = Field(default=None, ge=1, le=31)
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=1800, le=2399)
    hour: int | None = Field(default=None, ge=0, le=23)
    minute: int | None = Field(default=None, ge=0, le=59)


class DraconicHelioRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)


class HarmonicsSabianRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)
    harmonic: int = Field(default=5, ge=2, le=12)


class MedicalDeclinationsRequest(BaseBirthRequest):
    house_system: str = Field(default="P", min_length=1, max_length=2)


class GeneKeysRequest(BaseBirthRequest):
    pass


class DestinyMatrixRequest(CalendarDateRequest):
    pass


class NumerologyRequest(CalendarDateRequest):
    target_year: int | None = Field(default=None, ge=1800, le=2399)
    umlaut_mode: str = Field(default="expand", max_length=16)


class CardsOfDestinyRequest(CalendarDateRequest):
    target_year: int | None = Field(default=None, ge=1800, le=2399)


class ShemAngelsRequest(CalendarDateRequest):
    pass


class DreamspellRequest(CalendarDateRequest):
    pass


def _validate_and_convert_time(req: BaseBirthRequest) -> dict[str, Any]:
    eff_hour = 12 if req.birth_time_unknown else req.hour
    eff_min = 0 if req.birth_time_unknown else req.minute
    try:
        datetime(req.year, req.month, req.day, eff_hour, eff_min)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Ungültiges Datum oder Uhrzeit: {exc}") from exc

    try:
        ZoneInfo(req.timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=422, detail=f"Unbekannte IANA-Zeitzone: '{req.timezone}'"
        ) from exc

    info = convert_local_to_utc_and_jd(
        year=req.year,
        month=req.month,
        day=req.day,
        hour=eff_hour,
        minute=eff_min,
        timezone_name=req.timezone,
    )
    info["birth_time_unknown"] = bool(req.birth_time_unknown)
    return info


@app.api_route("/", methods=["GET", "HEAD"])
def serve_index() -> FileResponse:
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Frontend index.html nicht gefunden.")
    return FileResponse(index_path)


@app.get("/favicon.ico")
def favicon() -> Response:
    return Response(status_code=204)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    paths = ensure_ephemeris_files(BACKEND_EPHE_DIR)
    aux_paths = ensure_aux_ephemeris_files(BACKEND_EPHE_DIR)
    api_key = os.getenv("NEAR_AI_API_KEY", "").strip()
    data_files = {
        "dignities.json": DIGNITIES_PATH.stat().st_size if DIGNITIES_PATH.is_file() else 0,
        "mundane_charts.json": MUNDANE_STATES_PATH.stat().st_size if MUNDANE_STATES_PATH.is_file() else 0,
        "celtic_trees.json": CELTIC_PATH.stat().st_size if CELTIC_PATH.is_file() else 0,
        "egyptian_deities.json": EGYPTIAN_PATH.stat().st_size if EGYPTIAN_PATH.is_file() else 0,
    }
    return {
        "status": "ok",
        "ephe_dir": str(BACKEND_EPHE_DIR),
        "ephemeris_files": {k: v.stat().st_size for k, v in paths.items()},
        "aux_ephemeris_files": {k: v.stat().st_size for k, v in aux_paths.items()},
        "data_files": data_files,
        "ai_configured": bool(api_key and api_key != "dein_near_ai_api_key_hier"),
        "ai_model": os.getenv("NEAR_AI_MODEL", DEFAULT_NEAR_AI_MODEL),
        "modules": [
            "western",
            "traditional",
            "psychological",
            "karmic",
            "huber",
            "horary",
            "uranian",
            "mundane",
            "human_design",
            "bazi",
            "chinese_astro",
            "fengshui",
            "vedic",
            "tibetan",
            "maya",
            "celtic",
            "egyptian",
        ],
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

    moon_day_span = None
    if req.birth_time_unknown:
        t_start = convert_local_to_utc_and_jd(req.year, req.month, req.day, 0, 0, req.timezone)
        t_end = convert_local_to_utc_and_jd(req.year, req.month, req.day, 23, 59, req.timezone)
        moon_day_span = calculate_moon_day_span(t_start["jd_ut"], t_end["jd_ut"], ephe_path=BACKEND_EPHE_DIR)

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
            "hour": 12 if req.birth_time_unknown else req.hour,
            "minute": 0 if req.birth_time_unknown else req.minute,
            "birth_time_unknown": bool(req.birth_time_unknown),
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
            "birth_time_unknown": bool(req.birth_time_unknown),
            "moon_day_span": moon_day_span,
            "latitude": req.latitude,
            "longitude": req.longitude,
            "ephemeris_source": chart["ephemeris_source"],
            "ephemeris_path": chart["ephemeris_path"],
            "swisseph_flags": chart["swisseph_flags"],
            "swisseph_version": chart["swisseph_version"],
            "horizons_url": horizons_links["sun"],
            "horizons_links": horizons_links,
        },
        "birth_time_unknown": bool(req.birth_time_unknown),
        "moon_day_span": moon_day_span,
        "house_system": chart["house_system"],
        "house_system_name": chart["house_system_name"],
        "angles": chart["angles"],
        "houses": chart["houses"],
        "planets": chart["planets"],
        "rulerships": chart.get("rulerships", {}),
        "intercepted_signs": chart.get("intercepted_signs", []),
        "structure_metrics": chart.get("structure_metrics", {}),
        "time_sensitivity": chart.get("time_sensitivity", {}),
        "aspects": chart.get("aspects", []),
        "aspect_patterns": chart.get("aspect_patterns", []),
        "aspect_summary": chart.get("aspect_summary", {}),
    }
    response_payload["structured_summary"] = build_structured_summary(response_payload)
    return response_payload


@app.post("/api/traditional")
def traditional_endpoint(req: TraditionalRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        hsys = normalize_house_system(req.house_system)
        trad = calculate_traditional(
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            birth_year=req.year,
            house_system=hsys,
            target_year=req.target_year,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Klassik-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "traditional": trad,
    }


@app.post("/api/psychological")
def psychological_endpoint(req: PsychologicalRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        hsys = normalize_house_system(req.house_system)
        psych = calculate_psychological(
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            house_system=hsys,
            focus_topic=req.focus_topic,
            include_chiron=req.include_chiron,
            include_pholus=req.include_pholus,
            include_lilith=req.include_lilith,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Psychologie-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "psychological": psych,
    }


@app.post("/api/karmic")
def karmic_endpoint(req: KarmicRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        hsys = normalize_house_system(req.house_system)
        karmic = calculate_karmic(
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            house_system=hsys,
            node_type=req.node_type,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Karmik-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "karmic": karmic,
    }


@app.post("/api/huber")
def huber_endpoint(req: HuberRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        huber = calculate_huber(
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            target_date_iso=req.target_date,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Huber-Schule-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "huber": huber,
    }


@app.post("/api/horary")
def horary_endpoint(req: HoraryRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        horary = calculate_horary(
            question=req.question,
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            question_house=req.question_house,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Horary-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "horary": horary,
    }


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


@app.get("/api/mundane/states")
def mundane_states_endpoint() -> dict[str, Any]:
    return {"states": get_mundane_states_list()}


@app.post("/api/uranian")
def uranian_endpoint(req: UranianRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        ur = calculate_uranian(
            jd_ut=time_info["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            dial_modulus=req.dial_modulus,
            orb=req.orb,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Uranisch-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "uranian": ur,
    }


@app.post("/api/mundane")
def mundane_endpoint(req: MundaneRequest) -> dict[str, Any]:
    try:
        ZoneInfo(req.timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"Unbekannte IANA-Zeitzone: '{req.timezone}'") from exc
    try:
        md = calculate_mundane(
            mode=req.mode,
            state_id=req.state_id,
            target_year=req.target_year,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            location_label=req.location_label,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Mundan-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": md.get("metadata", {}),
        "mundane": md,
    }


@app.post("/api/chinese-astro")
def chinese_astro_endpoint(req: ChineseAstroRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        cn = calculate_chinese_astro(
            utc_iso=time_info["utc_iso"],
            jd_ut=time_info["jd_ut"],
            longitude=req.longitude,
            gender=req.gender,
            target_year=req.target_year,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chinesische-Astrologie-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "chinese_astro": cn,
    }


def _validate_calendar_date(req: CalendarDateRequest) -> None:
    try:
        datetime(req.year, req.month, req.day)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Ungültiges Datum: {exc}") from exc
    if req.timezone:
        try:
            ZoneInfo(req.timezone)
        except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=f"Unbekannte IANA-Zeitzone: '{req.timezone}'") from exc


@app.post("/api/maya")
def maya_endpoint(req: CalendarDateRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        my = calculate_maya(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Maya-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "maya": my}


@app.post("/api/celtic")
def celtic_endpoint(req: CalendarDateRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        ct = calculate_celtic(day=req.day, month=req.month, year=req.year)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Keltisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "celtic": ct}


@app.post("/api/egyptian")
def egyptian_endpoint(req: CalendarDateRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        eg = calculate_egyptian(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ägyptisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "egyptian": eg}


@app.post("/api/vedic")
def vedic_endpoint(req: VedicRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        vd = calculate_vedic(
            jd_ut=time_info["jd_ut"],
            utc_iso=time_info["utc_iso"],
            latitude=req.latitude,
            longitude=req.longitude,
            ayanamsa=req.ayanamsa,
            target_date=req.target_date,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Vedisch-Fehler: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Vedisch-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "vedic": vd,
    }


@app.post("/api/tibetan")
def tibetan_endpoint(req: TibetanRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        tb = calculate_tibetan(
            year=req.year,
            month=req.month,
            day=req.day,
            gender=req.gender,
            target_date=req.target_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Tibetisch-Fehler: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Tibetisch-Fehler: {exc}") from exc

    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "tibetan": tb,
    }


@app.post("/api/ziwei")
def ziwei_endpoint(req: ZiWeiRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        zw = calculate_ziwei(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            gender=req.gender,
            target_year=req.target_year,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Zi-Wei-Fehler: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Zi-Wei-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "ziwei": zw,
    }


@app.post("/api/nine-star-ki")
def nine_star_ki_endpoint(req: NineStarKiRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        nsk = calculate_nine_star_ki(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            target_date=req.target_date,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Nine-Star-Ki-Fehler: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Nine-Star-Ki-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "nine_star_ki": nsk,
    }


@app.post("/api/aztec")
def aztec_endpoint(req: AztecRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        az = calculate_aztec(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Aztekisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "aztec": az}


@app.post("/api/mahabote")
def mahabote_endpoint(req: MahaboteRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        mb = calculate_mahabote(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            target_date=req.target_date,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Mahabote-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "mahabote": mb}


@app.post("/api/pawukon")
def pawukon_endpoint(req: PawukonRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        pw = calculate_pawukon(
            day=req.day,
            month=req.month,
            year=req.year,
            target_date=req.target_date,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Pawukon-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "pawukon": pw}


@app.post("/api/kabbalah")
def kabbalah_endpoint(req: KabbalahRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        kb = calculate_kabbalah(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Kabbala-Fehler: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Kabbala-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "kabbalah": kb,
    }


@app.post("/api/persian-arabic")
def persian_arabic_endpoint(req: PersianArabicRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        pa = calculate_persian_arabic(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            target_date=req.target_date,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Arabisch-Persisch-Fehler: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Arabisch-Persisch-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "persian_arabic": pa,
    }


@app.post("/api/ethiopian")
def ethiopian_endpoint(req: EthiopianRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        et = calculate_ethiopian(day=req.day, month=req.month, year=req.year, name=req.name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Äthiopisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "ethiopian": et}


@app.post("/api/malagasy")
def malagasy_endpoint(req: MalagasyRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        mg = calculate_malagasy(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Madagaskar-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "malagasy": mg,
    }


@app.post("/api/west-african")
def west_african_endpoint(req: WestAfricanRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        wa = calculate_west_african(
            day=req.day,
            month=req.month,
            year=req.year,
            gender=req.gender,
            hour=req.hour,
            minute=req.minute,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Westafrika-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "west_african": wa}


@app.post("/api/maori")
def maori_endpoint(req: MaoriRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        mr = calculate_maori(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            target_date=req.target_date,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Māori-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "maori": mr,
    }


@app.post("/api/korean-tojeong")
def korean_tojeong_endpoint(req: KoreanTojeongRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        kr = calculate_korean_tojeong(
            day=req.day,
            month=req.month,
            year=req.year,
            target_year=req.target_year,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Tojeong-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "korean_tojeong": kr}


@app.post("/api/thai-thaksa")
def thai_thaksa_endpoint(req: ThaiThaksaRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        th = calculate_thai_thaksa(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            target_date=req.target_date,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Thai-Thaksa-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "thai_thaksa": th}


@app.post("/api/javanese-weton")
def javanese_weton_endpoint(req: JavaneseWetonRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    if req.target_date:
        try:
            datetime.fromisoformat(req.target_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
    try:
        jw = calculate_javanese_weton(
            day=req.day,
            month=req.month,
            year=req.year,
            target_date=req.target_date,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Javanisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "javanese_weton": jw}


@app.post("/api/inca-anden")
def inca_anden_endpoint(req: IncaAndenRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        inc = calculate_inca_anden(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Inka-Anden-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "inca_anden": inc}


@app.post("/api/australian-emu")
def australian_emu_endpoint(req: AustralianEmuRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        au = calculate_australian_emu(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Australien-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "australian_emu": au}


@app.post("/api/native-wheel")
def native_wheel_endpoint(req: NativeWheelRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        nw = calculate_native_wheel(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Medizinrad-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "native_wheel": nw}


@app.post("/api/babylonian")
def babylonian_endpoint(req: BabylonianRequest) -> dict[str, Any]:
    time_info = _validate_and_convert_time(req)
    try:
        bb = calculate_babylonian(
            year=req.year,
            month=req.month,
            day=req.day,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=time_info["timezone"],
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Babylonisch-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "metadata": {**time_info, "latitude": req.latitude, "longitude": req.longitude},
        "babylonian": bb,
    }


@app.post("/api/zoroastrian")
def zoroastrian_endpoint(req: ZoroastrianRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        zr = calculate_zoroastrian(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Zoroastrisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "zoroastrian": zr}


@app.post("/api/nordic-runes")
def nordic_runes_endpoint(req: NordicRunesRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        nr = calculate_nordic_runes(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Runen-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "nordic_runes": nr}


@app.post("/api/slavic-wheel")
def slavic_wheel_endpoint(req: SlavicWheelRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        sl = calculate_slavic_wheel(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Slawisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "slavic_wheel": sl}


def _resolve_optional_target_jd(
    year: int | None,
    month: int | None,
    day: int | None,
    hour: int | None,
    minute: int | None,
    timezone_name: str,
) -> dict[str, Any]:
    if year is not None and month is not None and day is not None:
        h = 12 if hour is None else hour
        m = 0 if minute is None else minute
        try:
            datetime(year, month, day, h, m)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Zieldatum: {exc}") from exc
        return convert_local_to_utc_and_jd(
            year=year, month=month, day=day, hour=h, minute=m, timezone_name=timezone_name
        )
    now_local = datetime.now(ZoneInfo(timezone_name))
    return convert_local_to_utc_and_jd(
        year=now_local.year,
        month=now_local.month,
        day=now_local.day,
        hour=now_local.hour,
        minute=now_local.minute,
        timezone_name=timezone_name,
    )


@app.post("/api/transits")
def transits_endpoint(req: TransitsRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    transit_time = _resolve_optional_target_jd(
        req.transit_year, req.transit_month, req.transit_day, req.transit_hour, req.transit_minute, req.timezone
    )
    try:
        tr = calculate_transits(
            natal_jd_ut=natal_time["jd_ut"],
            natal_lat=req.latitude,
            natal_lon=req.longitude,
            transit_jd_ut=transit_time["jd_ut"],
            house_system=req.house_system,
            timeline_days=req.timeline_days,
            include_yearly_slow=req.include_yearly_slow,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transit-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "time": natal_time,
        "transit_time": transit_time,
        "transits": tr,
    }


@app.post("/api/progressions")
def progressions_endpoint(req: ProgressionsRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    target_time = _resolve_optional_target_jd(
        req.target_year, req.target_month, req.target_day, 12, 0, req.timezone
    )
    try:
        pr = calculate_progressions(
            natal_jd_ut=natal_time["jd_ut"],
            natal_lat=req.latitude,
            natal_lon=req.longitude,
            target_jd_ut=target_time["jd_ut"],
            return_year=req.return_year,
            relocation_lat=req.relocation_latitude,
            relocation_lon=req.relocation_longitude,
            relocation_name=req.relocation_label or None,
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Progressionen-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "time": natal_time,
        "target_time": target_time,
        "progressions": pr,
    }


@app.post("/api/synastry")
def synastry_endpoint(req: SynastryRequest) -> dict[str, Any]:
    time_a = _validate_and_convert_time(req)
    try:
        datetime(req.partner_year, req.partner_month, req.partner_day, req.partner_hour, req.partner_minute)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Ungültiges Datum für Person B: {exc}") from exc
    try:
        ZoneInfo(req.partner_timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"Unbekannte Zeitzone für Person B: '{req.partner_timezone}'") from exc

    time_b = convert_local_to_utc_and_jd(
        year=req.partner_year,
        month=req.partner_month,
        day=req.partner_day,
        hour=req.partner_hour,
        minute=req.partner_minute,
        timezone_name=req.partner_timezone,
    )
    try:
        sy = calculate_synastry(
            person_a={
                "name": req.name or "Person A",
                "jd_ut": time_a["jd_ut"],
                "latitude": req.latitude,
                "longitude": req.longitude,
                "utc_iso": time_a["utc_iso"],
                "location": req.location_label,
            },
            person_b={
                "name": req.partner_name or "Person B",
                "jd_ut": time_b["jd_ut"],
                "latitude": req.partner_latitude,
                "longitude": req.partner_longitude,
                "utc_iso": time_b["utc_iso"],
                "location": req.partner_location_label,
            },
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Synastrie-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "time_a": time_a,
        "time_b": time_b,
        "synastry": sy,
    }


@app.post("/api/astrocartography")
def astrocartography_endpoint(req: AstrocartographyRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    try:
        acg = calculate_astrocartography(
            jd_ut=natal_time["jd_ut"],
            natal_lat=req.latitude,
            natal_lon=req.longitude,
            relocation_lat=req.relocation_latitude,
            relocation_lon=req.relocation_longitude,
            relocation_name=req.relocation_label or None,
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Astrokartographie-Fehler: {exc}") from exc
    return {
        "input": req.model_dump(),
        "time": natal_time,
        "astrocartography": acg,
    }


@app.post("/api/electional")
def electional_endpoint(req: ElectionalRequest) -> dict[str, Any]:
    try:
        datetime(req.start_year, req.start_month, req.start_day, 8, 0)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Ungültiges Startdatum: {exc}") from exc
    try:
        ZoneInfo(req.timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"Unbekannte Zeitzone: '{req.timezone}'") from exc

    natal_jd: float | None = None
    if req.use_natal and req.year and req.month and req.day:
        h = 12 if req.hour is None else req.hour
        m = 0 if req.minute is None else req.minute
        try:
            datetime(req.year, req.month, req.day, h, m)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=f"Ungültiges Geburtsdatum: {exc}") from exc
        natal_time = convert_local_to_utc_and_jd(
            year=req.year, month=req.month, day=req.day, hour=h, minute=m, timezone_name=req.timezone
        )
        natal_jd = float(natal_time["jd_ut"])

    try:
        el = calculate_electional(
            start_year=req.start_year,
            start_month=req.start_month,
            start_day=req.start_day,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            topic=req.topic,
            window_days=req.window_days,
            natal_jd_ut=natal_jd,
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Elektion-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "electional": el}


@app.post("/api/draconic-helio")
def draconic_helio_endpoint(req: DraconicHelioRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    try:
        dh = calculate_draconic_helio(
            jd_ut=natal_time["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Drakonisch/Helio-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "time": natal_time, "draconic_helio": dh}


@app.post("/api/harmonics-sabian")
def harmonics_sabian_endpoint(req: HarmonicsSabianRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    try:
        hs = calculate_harmonics_sabian(
            jd_ut=natal_time["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            harmonic=req.harmonic,
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Harmonische/Sabisch-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "time": natal_time, "harmonics_sabian": hs}


@app.post("/api/medical-declinations")
def medical_declinations_endpoint(req: MedicalDeclinationsRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    try:
        md = calculate_medical_declinations(
            jd_ut=natal_time["jd_ut"],
            latitude=req.latitude,
            longitude=req.longitude,
            house_system=req.house_system,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Deklination/Fixstern-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "time": natal_time, "medical_declinations": md}


@app.post("/api/gene-keys")
def gene_keys_endpoint(req: GeneKeysRequest) -> dict[str, Any]:
    natal_time = _validate_and_convert_time(req)
    try:
        gk = calculate_gene_keys(jd_ut=natal_time["jd_ut"], ephe_path=BACKEND_EPHE_DIR)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gene-Keys-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "time": natal_time, "gene_keys": gk}


@app.post("/api/destiny-matrix")
def destiny_matrix_endpoint(req: DestinyMatrixRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        dm = calculate_destiny_matrix(day=req.day, month=req.month, year=req.year)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Destiny-Matrix-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "destiny_matrix": dm}


@app.post("/api/numerology")
def numerology_endpoint(req: NumerologyRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        nu = calculate_numerology(
            day=req.day,
            month=req.month,
            year=req.year,
            full_name=req.name,
            target_year=req.target_year,
            umlaut_mode=req.umlaut_mode,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Numerologie-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "numerology": nu}


@app.post("/api/cards-of-destiny")
def cards_of_destiny_endpoint(req: CardsOfDestinyRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        cd = calculate_cards_of_destiny(
            day=req.day,
            month=req.month,
            year=req.year,
            target_year=req.target_year,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Cards-of-Destiny-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "cards_of_destiny": cd}


@app.post("/api/shem-angels")
def shem_angels_endpoint(req: ShemAngelsRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        sh = calculate_shem_angels(
            day=req.day,
            month=req.month,
            year=req.year,
            hour=req.hour,
            minute=req.minute,
            latitude=req.latitude,
            longitude=req.longitude,
            timezone_name=req.timezone,
            ephe_path=BACKEND_EPHE_DIR,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"72-Engel-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "shem_angels": sh}


@app.post("/api/dreamspell")
def dreamspell_endpoint(req: DreamspellRequest) -> dict[str, Any]:
    _validate_calendar_date(req)
    try:
        dr = calculate_dreamspell(day=req.day, month=req.month, year=req.year)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Dreamspell-Fehler: {exc}") from exc
    return {"input": req.model_dump(), "dreamspell": dr}


@app.post("/api/interpret")
def interpret_endpoint(req: InterpretRequest) -> dict[str, Any]:
    module = req.module.strip().lower()
    chart_data = req.chart_data
    perspective = normalize_perspective(req.perspective)
    counselor_depth = normalize_counselor_depth(req.counselor_depth)
    session_focus = normalize_session_focus(req.session_focus)

    with interpretation_context(
        module=module,
        perspective=perspective,
        session_focus=session_focus,
        counselor_depth=counselor_depth,
    ):
        if module == "western":
            if "planets" not in chart_data or "houses" not in chart_data or "angles" not in chart_data:
                raise HTTPException(status_code=422, detail="Unvollständige Horoskopdaten für die Auswertung.")
            existing_structured = chart_data.get("structured_summary")
            if isinstance(existing_structured, dict) and existing_structured.get("perspective") == perspective:
                structured = existing_structured
            else:
                structured = build_structured_summary(chart_data, perspective=perspective)
            ai_result = generate_ai_interpretation(
                chart_data,
                structured=structured,
                perspective=perspective,
                session_focus=session_focus,
                counselor_depth=counselor_depth,
                include_current_transits=bool(req.include_current_transits),
                session_date=req.session_date,
            )
            return {
                "structured_summary": structured,
                "ai_interpretation": ai_result,
                "perspective": perspective,
                "counselor_depth": counselor_depth,
                "session_focus": session_focus,
                "time_quality": ai_result.get("time_quality"),
            }

        dispatch = {
            "traditional": generate_traditional_interpretation,
            "psychological": generate_psychological_interpretation,
            "karmic": generate_karmic_interpretation,
            "huber": generate_huber_interpretation,
            "horary": generate_horary_interpretation,
            "uranian": generate_uranian_interpretation,
            "mundane": generate_mundane_interpretation,
            "chinese_astro": generate_chinese_astro_interpretation,
            "maya": generate_maya_interpretation,
            "celtic": generate_celtic_interpretation,
            "egyptian": generate_egyptian_interpretation,
            "vedic": generate_vedic_interpretation,
            "tibetan": generate_tibetan_interpretation,
            "human_design": generate_human_design_interpretation,
            "bazi": generate_bazi_interpretation,
            "fengshui": generate_fengshui_interpretation,
            "ziwei": generate_ziwei_interpretation,
            "nine_star_ki": generate_nine_star_ki_interpretation,
            "aztec": generate_aztec_interpretation,
            "mahabote": generate_mahabote_interpretation,
            "pawukon": generate_pawukon_interpretation,
            "kabbalah": generate_kabbalah_interpretation,
            "persian_arabic": generate_persian_arabic_interpretation,
            "ethiopian": generate_ethiopian_interpretation,
            "malagasy": generate_malagasy_interpretation,
            "west_african": generate_west_african_interpretation,
            "maori": generate_maori_interpretation,
            "korean_tojeong": generate_korean_tojeong_interpretation,
            "thai_thaksa": generate_thai_thaksa_interpretation,
            "javanese_weton": generate_javanese_weton_interpretation,
            "inca_anden": generate_inca_anden_interpretation,
            "australian_emu": generate_australian_emu_interpretation,
            "native_wheel": generate_native_wheel_interpretation,
            "babylonian": generate_babylonian_interpretation,
            "zoroastrian": generate_zoroastrian_interpretation,
            "nordic_runes": generate_nordic_runes_interpretation,
            "slavic_wheel": generate_slavic_wheel_interpretation,
            "transits": generate_transits_interpretation,
            "progressions": generate_progressions_interpretation,
            "synastry": generate_synastry_interpretation,
            "astrocartography": generate_astrocartography_interpretation,
            "electional": generate_electional_interpretation,
            "draconic_helio": generate_draconic_helio_interpretation,
            "harmonics_sabian": generate_harmonics_sabian_interpretation,
            "medical_declinations": generate_medical_declinations_interpretation,
            "gene_keys": generate_gene_keys_interpretation,
            "destiny_matrix": generate_destiny_matrix_interpretation,
            "numerology": generate_numerology_interpretation,
            "cards_of_destiny": generate_cards_of_destiny_interpretation,
            "shem_angels": generate_shem_angels_interpretation,
            "dreamspell": generate_dreamspell_interpretation,
            **ORACLE_INTERPRET_DISPATCH,
            **HOLISTIC_INTERPRET_DISPATCH,
            **COSMOS_BIO_INTERPRET_DISPATCH,
        }
        handler = dispatch.get(module)
        if handler is not None:
            return {
                "ai_interpretation": handler(chart_data),
                "perspective": perspective,
                "session_focus": session_focus,
            }

    raise HTTPException(status_code=422, detail=f"Unbekanntes Modul: '{req.module}'")


class DossierPdfRequest(BaseModel):
    html: str = Field(..., min_length=1, max_length=4_000_000)
    theme: str = Field(default="parchment", max_length=32)
    font_scale: str = Field(default="normal", max_length=24)
    page_margins: str = Field(default="normal", max_length=24)
    title: str = Field(default="Persönliches Astrologie-Dossier", max_length=160)
    practice_name: str = Field(default="Himmelsarchiv", max_length=160)
    practice_contact: str = Field(default="", max_length=160)
    filename: str = Field(default="Dossier.pdf", max_length=160)
    show_page_numbers: bool = Field(default=True)
    show_running_header: bool = Field(default=True)


@app.get("/api/dossier/pdf-capabilities")
def dossier_pdf_capabilities() -> dict[str, Any]:
    return get_pdf_capabilities()


@app.post("/api/dossier/pdf")
async def dossier_pdf_export(req: DossierPdfRequest) -> Response:
    if not req.html.strip():
        raise HTTPException(status_code=422, detail="Dossier-Inhalt ist leer.")
    filename = sanitize_pdf_filename(req.filename)
    try:
        pdf_bytes = await render_dossier_html_to_pdf(
            body_html=req.html,
            title=req.title,
            theme=req.theme,
            practice_name=req.practice_name,
            practice_contact=req.practice_contact,
            page_margins=req.page_margins,
            show_page_numbers=req.show_page_numbers,
            show_running_header=req.show_running_header,
        )
    except PdfEngineUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF-Erzeugung fehlgeschlagen: {exc}") from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
