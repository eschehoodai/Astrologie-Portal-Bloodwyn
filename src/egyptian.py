"""Ägyptische Astrologie Engine: 12 Gottheiten, 36 historische Dekane & Fixstern Sirius (sefstars.txt)."""

from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import angular_distance
from src.calculator import format_zodiac_position
from src.ephemeris_setup import DEFAULT_EPHE_DIR, PROJECT_ROOT, ensure_all_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

EGYPTIAN_PATH = PROJECT_ROOT / "data" / "egyptian_deities.json"


@lru_cache(maxsize=1)
def load_egyptian_data() -> dict[str, Any]:
    """Lädt die 12 Gottheiten und 36 Dekane aus data/egyptian_deities.json."""
    return json.loads(EGYPTIAN_PATH.read_text(encoding="utf-8"))


def _date_in_range(month: int, day: int, start: list[int], end: list[int]) -> bool:
    sm, sd = int(start[0]), int(start[1])
    em, ed = int(end[0]), int(end[1])
    cur = (month, day)
    if (sm, sd) <= (em, ed):
        return (sm, sd) <= cur <= (em, ed)
    return cur >= (sm, sd) or cur <= (em, ed)


def calculate_egyptian(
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
    """Berechnet ägyptische Gottheit, historischen Dekan (10°-Sektor) und Leitstern Sirius."""
    datetime(year, month, day)
    resolved = ensure_all_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))

    data = load_egyptian_data()
    matched = None
    for deity in data["deities"]:
        if any(_date_in_range(month, day, r["start"], r["end"]) for r in deity["ranges"]):
            matched = deity
            break
    if matched is None:
        raise ValueError(f"Keine ägyptische Gottheit für {day:02d}.{month:02d}. gefunden.")

    has_exact_time = (
        hour is not None
        and minute is not None
        and latitude is not None
        and longitude is not None
        and bool(timezone_name)
    )
    if has_exact_time:
        time_info = convert_local_to_utc_and_jd(year, month, day, int(hour), int(minute), str(timezone_name))
        jd_ut = float(time_info["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))
        time_info = None

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    sun_zod = format_zodiac_position(sun_lon)
    sun_decan_idx = int(sun_lon // 10.0) % 36
    sun_decan = data["decans"][sun_decan_idx]

    asc_decan: dict[str, Any] | None = None
    if has_exact_time:
        _, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), b"P")
        ac_lon = float(ascmc[0]) % 360.0
        ac_zod = format_zodiac_position(ac_lon)
        ac_decan = data["decans"][int(ac_lon // 10.0) % 36]
        asc_decan = {"position": ac_zod["formatted"], **ac_decan}

    # Fixstern Sirius (Sopdet) über sefstars.txt
    sirius_vals, sirius_name, _ = swe.fixstar2_ut("Sirius", jd_ut, swe.FLG_SWIEPH)
    sirius_lon = float(sirius_vals[0]) % 360.0
    sirius_zod = format_zodiac_position(sirius_lon)
    sun_sirius_dist = round(angular_distance(sun_lon, sirius_lon), 2)

    if sun_sirius_dist <= 3.0:
        sirius_note = "Sonne steht in enger Konjunktion zu Sirius (Sopdet) — starke Verbindung zum Nil-Neujahrs-Mythos."
    elif sun_sirius_dist <= 20.0:
        sirius_note = "Sonne steht in der Nähe von Sirius (heliakische Aufgangsphase im Sommer)."
    else:
        sirius_note = f"Winkelabstand Sonne–Sirius: {sun_sirius_dist}°."

    return {
        "source": "Swiss Ephemeris (sefstars.txt / Sirius) & Ägyptische Dekan-Tradition",
        "date_display": f"{day:02d}.{month:02d}.{year}",
        "has_exact_time": has_exact_time,
        "deity": {
            "key": matched["key"],
            "name": matched["name"],
            "symbol": matched["symbol"],
            "archetype": matched["archetype"],
            "element": matched["element"],
            "traits": matched["traits"],
            "compatible": matched["compatible"],
            "summary": matched["summary"],
        },
        "solar_decan": {
            "sun_position": sun_zod["formatted"],
            **sun_decan,
        },
        "ascendant_decan": asc_decan,
        "sirius": {
            "star_name": str(sirius_name),
            "position": sirius_zod["formatted"],
            "longitude": sirius_zod["longitude"],
            "sun_distance_deg": sun_sirius_dist,
            "note": sirius_note,
        },
    }
