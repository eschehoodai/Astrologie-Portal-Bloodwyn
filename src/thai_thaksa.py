from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

THAI_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "thai_maha_thaksa.json"

# Python weekday(): 0=Mo..6=So
PY_WD_TO_THAI_KEY = {
    6: "sun",
    0: "moon",
    1: "mars",
    2: "mercury",
    3: "jupiter",
    4: "venus",
    5: "saturn",
}


@lru_cache(maxsize=1)
def _load_thai_data() -> dict[str, Any]:
    with THAI_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_thai_thaksa(
    day: int,
    month: int,
    year: int,
    hour: int | None = None,
    minute: int | None = None,
    target_date: str | None = None,
) -> dict[str, Any]:
    """Berechnet das thailändische Maha-Thaksa-Raster (8 Planeten im Uhrzeigersinn & Altersumlauf)."""
    birth_dt = date(int(year), int(month), int(day))
    data = _load_thai_data()

    # Thailändische Tagesgrenze ~ 06:00 Uhr; Mittwoch Nacht (18:00–06:00) = Rahu
    effective_dt = birth_dt
    before_6am = False
    if hour is not None and int(hour) < 6:
        effective_dt = birth_dt - timedelta(days=1)
        before_6am = True

    eff_wd = effective_dt.weekday()
    is_wed_night = eff_wd == 2 and hour is not None and (int(hour) >= 18 or before_6am)
    birth_planet_key = "rahu" if is_wed_night else PY_WD_TO_THAI_KEY[eff_wd]

    planets = data["clockwise_planets"]
    houses = data["thaksa_houses"]
    p_keys = [p["key"] for p in planets]
    start_idx = p_keys.index(birth_planet_key)

    natal_wheel: list[dict[str, Any]] = []
    for offset in range(8):
        p_info = planets[(start_idx + offset) % 8]
        h_info = houses[offset]
        natal_wheel.append(
            {
                **p_info,
                "house_key": h_info["key"],
                "house_de": h_info["de"],
                "house_polarity": h_info["polarity"],
                "house_meaning": h_info["meaning"],
            }
        )

    si_entry = next(item for item in natal_wheel if item["house_key"] == "Si")
    kalakini_entry = next(item for item in natal_wheel if item["house_key"] == "Kalakini")
    birth_planet_info = natal_wheel[0]

    # Jahres-Thaksa (Thaksa Jorn): Verschiebung nach Alter am Stichtag
    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()
    age_years = max(0, target_dt.year - birth_dt.year - ((target_dt.month, target_dt.day) < (birth_dt.month, birth_dt.day)))
    jorn_start_idx = (start_idx + age_years) % 8
    jorn_wheel = [
        {
            "planet_name": planets[(jorn_start_idx + i) % 8]["name"],
            "planet_symbol": planets[(jorn_start_idx + i) % 8]["symbol"],
            "color": planets[(jorn_start_idx + i) % 8]["color"],
            "house_key": houses[i]["key"],
            "house_de": houses[i]["de"],
        }
        for i in range(8)
    ]

    return {
        "source": "Thailändische Astrologie (Maha Thaksa · มหาทักษา)",
        "date_iso": birth_dt.isoformat(),
        "effective_date_iso": effective_dt.isoformat(),
        "before_6am_shifted": before_6am,
        "wednesday_night_rahu": is_wed_night,
        "birth_planet": birth_planet_info,
        "lucky_si": si_entry,
        "caution_kalakini": kalakini_entry,
        "natal_wheel": natal_wheel,
        "thaksa_jorn": {
            "target_date": target_dt.isoformat(),
            "age_years": age_years,
            "ruling_bariwan": jorn_wheel[0],
            "lucky_si": jorn_wheel[3],
            "caution_kalakini": jorn_wheel[7],
        },
    }
