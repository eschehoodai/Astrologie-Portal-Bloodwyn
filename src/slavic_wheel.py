from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

SLAVIC_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "slavic_wheel.json"


@lru_cache(maxsize=1)
def _load_slavic_data() -> dict[str, Any]:
    with SLAVIC_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _festival_key(sun_lon: float) -> str:
    if 225.0 <= sun_lon < 315.0:
        return "koliada"
    if 45.0 <= sun_lon < 135.0:
        return "kupala"
    if 135.0 <= sun_lon < 225.0:
        return "owsen"
    return "masleniza"


def calculate_slavic_wheel(
    day: int,
    month: int,
    year: int,
    hour: int | None = None,
    minute: int | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    timezone_name: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das altslawische Jahresrad (12 Naturmonate, Schutzgottheit & 4 Sonnenfeste)."""
    datetime(int(year), int(month), int(day))
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_slavic_data()

    if hour is not None and minute is not None and timezone_name:
        jd_ut = float(convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    m_idx = int(((sun_lon - 270.0) % 360.0) // 30.0) % 12
    slavic_month = data["months"][m_idx]

    f_key = _festival_key(sun_lon)
    festival = next(f for f in data["festivals"] if f["key"] == f_key)

    return {
        "source": "Altslawisches Jahresrad (12 Naturmonate & Schutzgottheiten)",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "sun_longitude": round(sun_lon, 3),
        "slavic_month": slavic_month,
        "festival": festival,
        "all_months": data["months"],
    }
