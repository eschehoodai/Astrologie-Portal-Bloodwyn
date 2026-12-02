from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import angular_distance
from src.calculator import DEFAULT_EPHE_DIR
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

NORDIC_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "nordic_runes.json"


@lru_cache(maxsize=1)
def _load_nordic_data() -> dict[str, Any]:
    with NORDIC_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_nordic_runes(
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
    """Berechnet die Geburtsrune im 24-Futhark-Sonnenkreis (15°-Schritte ab 97,5°) & optional Stundenrune."""
    datetime(int(year), int(month), int(day))
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_nordic_data()

    if hour is not None and minute is not None and timezone_name:
        jd_ut = float(convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    rune_idx = int(((sun_lon - 97.5) % 360.0) // 15.0) % 24
    birth_rune = data["runes"][rune_idx]

    hour_rune = data["runes"][int(hour) % 24] if hour is not None else None
    nearest_fest = min(data["festivals"], key=lambda f: angular_distance(sun_lon, float(f["sun_deg"])))

    return {
        "source": "Nordisch-Germanisches Runenrad (24 Älteres Futhark à 15° Sonnenlänge)",
        "cultural_note": data["meta"]["note"],
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "sun_longitude": round(sun_lon, 3),
        "birth_rune": birth_rune,
        "hour_rune": hour_rune,
        "nearest_festival": nearest_fest,
        "all_runes": data["runes"],
    }
