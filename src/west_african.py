from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

WEST_AFRICAN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "west_african_akan_ifa.json"
PY_WD_TO_AKAN = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


@lru_cache(maxsize=1)
def _load_wa_data() -> dict[str, Any]:
    with WEST_AFRICAN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_west_african(
    day: int,
    month: int,
    year: int,
    gender: str = "weiblich",
    hour: int | None = None,
    minute: int | None = None,
) -> dict[str, Any]:
    """Berechnet westafrikanischen Akan-Seelennamen (Kradin) & Yoruba-Ifá-Odu (1..256)."""
    birth_dt = date(int(year), int(month), int(day))
    data = _load_wa_data()

    wd_key = PY_WD_TO_AKAN[birth_dt.weekday()]
    akan_info = data["akan_days"][wd_key]
    is_male = gender.strip().lower() in ("männlich", "maennlich", "male", "m")
    soul_name = akan_info["male"] if is_male else akan_info["female"]

    jdn = int(round(swe.julday(birth_dt.year, birth_dt.month, birth_dt.day, 12.0)))
    right_idx = (jdn + birth_dt.day) % 16
    left_idx = ((jdn // 16) + birth_dt.month + (int(hour) if hour is not None else 0)) % 16

    right_odu = data["ifa_principal_odus"][right_idx]
    left_odu = data["ifa_principal_odus"][left_idx]
    odu_number = right_idx * 16 + left_idx + 1
    is_double = right_idx == left_idx
    odu_name = f"Eji {right_odu['name']}" if is_double else f"{right_odu['name']}-{left_odu['name']}"

    return {
        "source": "Westafrikanische Traditionen (Akan Kradin & Yoruba Ifá 256 Odu)",
        "date_iso": birth_dt.isoformat(),
        "gender": "Männlich" if is_male else "Weiblich",
        "akan": {
            "weekday_key": wd_key,
            "soul_name": soul_name,
            **akan_info,
        },
        "ifa": {
            "odu_number": odu_number,
            "odu_name": odu_name,
            "is_principal_double": is_double,
            "right_leg": right_odu,
            "left_leg": left_odu,
        },
        "all_akan_days": data["akan_days"],
    }
