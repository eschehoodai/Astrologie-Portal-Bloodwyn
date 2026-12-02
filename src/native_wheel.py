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

NATIVE_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "native_medicine_wheel.json"


@lru_cache(maxsize=1)
def _load_native_data() -> dict[str, Any]:
    with NATIVE_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_native_wheel(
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
    """Berechnet das nordamerikanische Medizinrad (12 Monde / Totemtiere ab Wintersonnenwende)."""
    datetime(int(year), int(month), int(day))
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_native_data()

    if hour is not None and minute is not None and timezone_name:
        jd_ut = float(convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    offset = (sun_lon - 270.0) % 360.0
    idx = int(offset // 30.0) % 12

    moon_totem = data["moons"][idx]
    opposite_totem = data["moons"][(idx + 6) % 12]
    dir_idx = idx // 3
    direction_info = data["directions"][dir_idx]

    return {
        "source": "Nordamerikanisches Medizinrad (12 Monde & 4 Himmelsrichtungen)",
        "cultural_note": data["meta"]["note"],
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "sun_longitude": round(sun_lon, 3),
        "moon_totem": moon_totem,
        "opposite_totem": opposite_totem,
        "direction_info": direction_info,
        "all_moons": data["moons"],
        "all_directions": data["directions"],
    }
