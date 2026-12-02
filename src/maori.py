from __future__ import annotations

import json
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

MAORI_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "maori_maramataka.json"


@lru_cache(maxsize=1)
def _load_maori_data() -> dict[str, Any]:
    with MAORI_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _season_for_date(dt: date) -> dict[str, str]:
    if dt.month in (6, 7, 8):
        return {"name": "Takurua (Winter)", "theme": "Matariki-Zeit, Ruhe, Einkehr und Geschichtenerzählen."}
    if dt.month in (9, 10, 11):
        return {"name": "Kōanga (Frühling)", "theme": "Aussaat, frischer Aufbruch und Bewegung."}
    if dt.month in (12, 1, 2):
        return {"name": "Raumati (Sommer)", "theme": "Fülle, Wärme, Gemeinschaft und äußere Aktivität."}
    return {"name": "Ngahuru (Herbst)", "theme": "Erntezeit, Dankbarkeit und Sammeln der Kräfte."}


def calculate_maori(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    target_date: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet den Māori-Mondkalender (Maramataka · 30 Mondnächte) & Matariki-Zyklus."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_maori_data()

    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    birth_jd = float(time_info["jd_ut"])

    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()
    target_jd = float(swe.julday(target_dt.year, target_dt.month, target_dt.day, 12.0))

    def _night_for_jd(jd: float) -> dict[str, Any]:
        sun_lon = float(swe.calc_ut(jd, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
        moon_lon = float(swe.calc_ut(jd, swe.MOON, swe.FLG_SWIEPH)[0][0]) % 360.0
        elong = (moon_lon - sun_lon) % 360.0
        idx = min(29, max(0, int(elong // 12.0)))
        return {
            "elongation_deg": round(elong, 2),
            "night_number": idx + 1,
            **data["nights"][idx],
        }

    birth_night = _night_for_jd(birth_jd)
    target_night = _night_for_jd(target_jd)

    next_matariki = date(target_dt.year, 6, 21)
    if target_dt > next_matariki:
        next_matariki = date(target_dt.year + 1, 6, 21)
    days_to_matariki = (next_matariki - target_dt).days

    return {
        "source": "Māori Maramataka (30 Mondnächte via Swiss Ephemeris) & Matariki",
        "birth_night": birth_night,
        "target_date": target_dt.isoformat(),
        "target_night": target_night,
        "season": _season_for_date(target_dt),
        "matariki": {
            "next_approx_date": next_matariki.isoformat(),
            "days_until": days_to_matariki,
        },
        "all_nights": data["nights"],
    }
