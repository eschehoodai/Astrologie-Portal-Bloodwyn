"""Säule 2 Engine: Shem HaMephorash – Die 72 Engel der Kabbala (Schutz-, Herzens- & Geistesengel)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import DEFAULT_SWE_FLAGS, body_longitude
from src.calculator import DEFAULT_EPHE_DIR, format_zodiac_position
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

SHEM_PATH = Path(__file__).resolve().parent.parent / "data" / "shem_72_angels.json"
_SHEM_CACHE: dict[str, Any] | None = None

# 5 traditionelle Regentschafts-/Schalttage im 72-Tage-Herzensengel-Zyklus (MM-DD)
HEART_CYCLE_REGENT_DAYS: dict[tuple[int, int], int] = {
    (1, 6): 1,    # Vehuiah / Universelle Regentschaft
    (3, 20): 19,  # Leuviah
    (6, 1): 37,   # Aniel
    (8, 13): 55,  # Mebahiah
    (10, 25): 72, # Mumiah
}


def load_shem_data() -> dict[str, Any]:
    global _SHEM_CACHE
    if _SHEM_CACHE is None:
        _SHEM_CACHE = json.loads(SHEM_PATH.read_text(encoding="utf-8"))
    return _SHEM_CACHE


def _enrich_angel(angel: dict[str, Any], choirs_by_idx: dict[int, dict[str, Any]]) -> dict[str, Any]:
    num = int(angel["number"])
    start_deg = (num - 1) * 5
    end_deg = num * 5
    choir = choirs_by_idx[int(angel["choir_index"])]
    sign_start = format_zodiac_position(float(start_deg))
    sign_end = format_zodiac_position(float(end_deg - 0.01) % 360.0)
    return {
        **angel,
        "degree_range": f"{int(sign_start['degree'])}°–{int(sign_end['degree']) + 1}° {sign_start['sign']}",
        "ecliptic_start": start_deg,
        "ecliptic_end": end_deg,
        "choir_name": choir["name"],
        "sephira": choir["sephira"],
        "archangel": choir["archangel"],
        "choir_theme": choir["theme"],
    }


def _heart_angel_number(month: int, day: int, year: int) -> tuple[int, bool]:
    """Berechnet den Herzensengel im 72-Tage-Rotationszyklus (Start 21. März = Engel #1)."""
    if (month, day) in HEART_CYCLE_REGENT_DAYS:
        return HEART_CYCLE_REGENT_DAYS[(month, day)], True

    # Tage seit dem 21. März (ohne die 5 Regententage zu zählen -> exakt 5 × 72 = 360 Tage)
    d = date(int(year), int(month), int(day))
    anchor = date(int(year), 3, 21)
    if d < anchor:
        anchor = date(int(year) - 1, 3, 21)

    count = 0
    cur = anchor
    while cur < d:
        if (cur.month, cur.day) not in HEART_CYCLE_REGENT_DAYS and not (cur.month == 2 and cur.day == 29):
            count += 1
        cur = date.fromordinal(cur.toordinal() + 1)
    return (count % 72) + 1, False


def calculate_shem_angels(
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
    """Berechnet Schutzengel (5°-Sonnengrad), Herzensengel (72-Tage-Zyklus) & Geistesengel (20-Min-Fenster)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))

    has_time = hour is not None and minute is not None
    if has_time and timezone_name:
        t_info = convert_local_to_utc_and_jd(
            year=int(year),
            month=int(month),
            day=int(day),
            hour=int(hour),
            minute=int(minute),
            timezone_name=timezone_name,
        )
        jd_ut = float(t_info["jd_ut"])
    else:
        jd_ut = swe.julday(int(year), int(month), int(day), (int(hour) + int(minute) / 60.0) if has_time else 12.0)

    sun_lon = body_longitude(jd_ut, swe.SUN, DEFAULT_SWE_FLAGS)
    sun_pos = format_zodiac_position(sun_lon)

    data = load_shem_data()
    choirs_by_idx = {int(c["index"]): c for c in data["choirs"]}
    angels_by_num = {int(a["number"]): a for a in data["angels"]}

    # 1. Physischer / Schutzengel (exakte 5°-Sonnensegmente: 0° Widder = #1 .. 355°-360° = #72)
    guard_num = (int(sun_lon // 5.0) % 72) + 1
    guardian = _enrich_angel(angels_by_num[guard_num], choirs_by_idx)

    # 2. Herzens-/Emotionalengel (72-Tage-Rotationszyklus)
    heart_num, is_regent_day = _heart_angel_number(month, day, year)
    heart = _enrich_angel(angels_by_num[heart_num], choirs_by_idx)

    # 3. Geistes-/Intellektengel (20-Minuten-Zeitfenster 00:00..23:59 -> #1..#72)
    intellect: dict[str, Any] | None = None
    time_window = ""
    if has_time:
        total_min = int(hour) * 60 + int(minute)
        slot = (total_min // 20) % 72
        intel_num = slot + 1
        start_m = slot * 20
        end_m = start_m + 19
        time_window = f"{start_m // 60:02d}:{start_m % 60:02d} – {end_m // 60:02d}:{end_m % 60:02d} Uhr"
        intellect = _enrich_angel(angels_by_num[intel_num], choirs_by_idx)
        intellect["time_window"] = time_window

    return {
        "system": "shem_angels",
        "system_name": "Shem HaMephorash · Die 72 Engel der Kabbala",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "sun_longitude": round(sun_lon, 4),
        "sun_formatted": sun_pos["formatted"],
        "has_birth_time": has_time,
        "guardian_angel": guardian,
        "heart_angel": {**heart, "is_regent_day": is_regent_day},
        "intellect_angel": intellect,
        "choirs": data["choirs"],
    }
