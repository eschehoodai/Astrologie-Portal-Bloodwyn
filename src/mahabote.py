from __future__ import annotations

import json
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

MAHABOTE_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "mahabote_houses.json"

# Python weekday(): 0=Mo, 1=Di, 2=Mi, 3=Do, 4=Fr, 5=Sa, 6=So
PY_WD_TO_MAHABOTE_PLANET = {6: 1, 0: 2, 1: 3, 2: 4, 3: 5, 4: 6, 5: 7}
PY_WD_TO_ANIMAL_KEY = {
    6: "sunday",
    0: "monday",
    1: "tuesday",
    3: "thursday",
    4: "friday",
    5: "saturday",
}
HOUSE_ORDER = ["Binga", "Atun", "Yaza", "Adipati", "Marana", "Thike", "Puti"]
THET_YAUK_ORDER = [
    "sunday",
    "monday",
    "tuesday",
    "wednesday_am",
    "saturday",
    "thursday",
    "wednesday_pm",
    "friday",
]


@lru_cache(maxsize=1)
def _load_mahabote_data() -> dict[str, Any]:
    with MAHABOTE_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_mahabote(
    day: int,
    month: int,
    year: int,
    hour: int | None = None,
    minute: int | None = None,
    target_date: str | None = None,
) -> dict[str, Any]:
    """Berechnet das burmesische Mahabote-System (Myanmar-Era, 8 Tiere inkl. Mittwoch AM/PM, 7 Häuser)."""
    birth_date = date(int(year), int(month), int(day))
    data = _load_mahabote_data()

    # Burmesisches Neujahr (Thingyan ~ 16. April)
    born_before_thingyan = (month < 4) or (month == 4 and day < 16)
    myanmar_year = (year - 639) if born_before_thingyan else (year - 638)

    py_wd = birth_date.weekday()
    birth_planet_num = PY_WD_TO_MAHABOTE_PLANET[py_wd]
    time_assumed = False
    if py_wd == 2:
        if hour is None:
            animal_key = "wednesday_am"
            time_assumed = True
        elif int(hour) >= 12:
            animal_key = "wednesday_pm"
        else:
            animal_key = "wednesday_am"
    else:
        animal_key = PY_WD_TO_ANIMAL_KEY[py_wd]

    animal_info = data["animals"][animal_key]

    # 7-Häuser-Konstruktion (Modulo 7, Rest 0 = 7 Saturn)
    rem = myanmar_year % 7
    base_planet_num = 7 if rem == 0 else rem

    house_meta = {h["key"]: h for h in data["houses"]}
    houses: list[dict[str, Any]] = []
    birth_house: dict[str, Any] | None = None
    for idx, h_key in enumerate(HOUSE_ORDER):
        p_num = ((base_planet_num - 1 + 3 * idx) % 7) + 1
        p_info = data["planets"][str(p_num)]
        is_birth = p_num == birth_planet_num
        entry = {
            **house_meta[h_key],
            "order": idx + 1,
            "planet_num": p_num,
            "planet_name": p_info["name"],
            "planet_burmese": p_info["burmese"],
            "planet_symbol": p_info["symbol"],
            "is_birth_house": is_birth,
        }
        houses.append(entry)
        if is_birth:
            birth_house = entry

    # Aktueller Alters-Zyklus (Thet-Yauk: 8-Jahres-Lauf ab Geburtsplanet)
    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()
    age_years = max(0, target_dt.year - birth_date.year - ((target_dt.month, target_dt.day) < (birth_date.month, birth_date.day)))
    running_year = age_years + 1
    start_idx = THET_YAUK_ORDER.index(animal_key)
    current_thet_key = THET_YAUK_ORDER[(start_idx + (running_year - 1)) % 8]
    current_thet = data["animals"][current_thet_key]

    return {
        "source": "Burmesische Mahabote-Astrologie ('Der kleine Schlüssel' · 8 Tiere & 7 Häuser)",
        "date_iso": birth_date.isoformat(),
        "myanmar_year": myanmar_year,
        "myanmar_year_mod7": rem,
        "base_planet": data["planets"][str(base_planet_num)],
        "born_before_thingyan": born_before_thingyan,
        "wednesday_split_applied": py_wd == 2,
        "time_assumed": time_assumed,
        "animal_key": animal_key,
        "animal": animal_info,
        "birth_house": birth_house,
        "houses": houses,
        "thet_yauk": {
            "target_date": target_dt.isoformat(),
            "age_years": age_years,
            "running_year": running_year,
            "current_key": current_thet_key,
            "current": current_thet,
        },
        "all_animals": data["animals"],
    }
