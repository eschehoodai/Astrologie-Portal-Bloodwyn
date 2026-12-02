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

AUSTRALIAN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "australian_emu.json"


@lru_cache(maxsize=1)
def _load_australian_data() -> dict[str, Any]:
    with AUSTRALIAN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_australian_emu(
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
    """Berechnet die australische First-Nations-Phase (Emu in the Sky & 6 Noongar-Jahreszeiten)."""
    datetime(int(year), int(month), int(day))
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_australian_data()

    if hour is not None and minute is not None and timezone_name:
        jd_ut = float(convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    phase_idx = int(sun_lon // 60.0) % 6
    current_phase = data["phases"][phase_idx]

    return {
        "source": "Australische First Nations – Emu in the Sky (Gugurmin) & 6 Noongar-Jahreszeiten",
        "cultural_note": data["meta"]["note"],
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "sun_longitude": round(sun_lon, 3),
        "current_phase": current_phase,
        "all_phases": data["phases"],
    }
