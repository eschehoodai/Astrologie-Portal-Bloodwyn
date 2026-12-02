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

INCA_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "inca_chakana.json"


@lru_cache(maxsize=1)
def _load_inca_data() -> dict[str, Any]:
    with INCA_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _festival_for_sun_lon(sun_lon: float) -> str:
    # Tropische Sonnenlänge: 90° ~ Juni (Inti Raymi), 180° ~ Sept (Coya Raymi),
    # 270° ~ Dez (Capac Raymi), 0° ~ März (Paucar Waray)
    if 45.0 <= sun_lon < 135.0:
        return "inti_raymi"
    if 135.0 <= sun_lon < 225.0:
        return "coya_raymi"
    if 225.0 <= sun_lon < 315.0:
        return "capac_raymi"
    return "paucar_waray"


def calculate_inca_anden(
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
    """Berechnet die Inka-/Anden-Kosmologie (Chakana, 4 Raymi-Sonnenfeste & 7 Milchstraßen-Dunkelwolken)."""
    datetime(int(year), int(month), int(day))
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_inca_data()

    if hour is not None and minute is not None and timezone_name:
        jd_ut = float(convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0

    # 12 Anden-Monate ab Wintersonnenwende Südhalbkugel bzw. Sommersonnenwende Dez (270°)
    offset_from_dec_solstice = (sun_lon - 270.0) % 360.0
    month_idx = int(offset_from_dec_solstice // 30.0) % 12
    anden_month = data["months"][month_idx]

    fest_key = _festival_for_sun_lon(sun_lon)
    festival = next(f for f in data["raymi_festivals"] if f["key"] == fest_key)

    # 7 Dunkelwolken-Sternbilder gleichmäßig über 360° Sonnenkreis
    const_idx = int((offset_from_dec_solstice * 7.0) // 360.0) % 7
    dark_constellation = data["dark_constellations"][const_idx]

    return {
        "source": "Inka- & Anden-Kosmologie (Chakana · Raymi-Sonnenkreis & Dunkelwolken)",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "sun_longitude": round(sun_lon, 3),
        "festival": festival,
        "anden_month": anden_month,
        "dark_constellation": dark_constellation,
        "all_festivals": data["raymi_festivals"],
        "all_constellations": data["dark_constellations"],
    }
