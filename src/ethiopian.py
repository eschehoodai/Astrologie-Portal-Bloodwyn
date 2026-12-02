from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

ETHIOPIAN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ethiopian_awde_negest.json"
ETHIOPIAN_EPOCH_JDN = 1724221  # 1. Meskerem Jahr 1 (29. Aug 8 n. Chr. jul.)


@lru_cache(maxsize=1)
def _load_ethiopian_data() -> dict[str, Any]:
    with ETHIOPIAN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_ethiopian(
    day: int,
    month: int,
    year: int,
    name: str = "",
) -> dict[str, Any]:
    """Konvertiert ins äthiopische 13-Monate-System (Epoche 1724221) & berechnet Awde Negest."""
    greg_dt = date(int(year), int(month), int(day))
    data = _load_ethiopian_data()

    jdn = int(round(swe.julday(greg_dt.year, greg_dt.month, greg_dt.day, 12.0)))
    d = jdn - ETHIOPIAN_EPOCH_JDN + 365
    cycles, r = divmod(d, 1461)
    n = (r % 365) + 365 * (r // 1460)
    eth_year = 4 * cycles + (r // 365) - (r // 1460)
    eth_month = (n // 30) + 1
    eth_day = (n % 30) + 1
    is_leap_year = (eth_year % 4) == 3

    month_info = data["months"][eth_month - 1]
    evangelist = data["evangelists"][eth_year % 4]
    weekday_info = data["weekdays"][greg_dt.weekday()]

    # Awde Negest: Monatszeichen + optionale Namens-Resonanz (Abjad/Ge'ez-Analogie)
    sign_idx = (eth_month - 1) % 12
    awde_sign = data["awde_signs"][sign_idx]
    clean_name = "".join(ch for ch in name.strip() if ch.isalpha())
    name_value = sum(ord(ch.upper()) - 64 for ch in clean_name) if clean_name else 0
    resonance_sign = data["awde_signs"][(sign_idx + name_value) % 12] if clean_name else None

    return {
        "source": "Äthiopischer 13-Monate-Kalender (Epoche 1724221) & Awde Negest",
        "date_iso": greg_dt.isoformat(),
        "jdn": jdn,
        "ethiopian_date": {
            "year": eth_year,
            "month": eth_month,
            "month_name": month_info["name"],
            "day": eth_day,
            "is_pagume": eth_month == 13,
            "is_leap_year": is_leap_year,
            "season": month_info["season"],
            "meaning": month_info["meaning"],
            "display": f"{eth_day}. {month_info['name']} {eth_year}",
        },
        "evangelist": evangelist,
        "weekday": weekday_info,
        "awde_sign": awde_sign,
        "name_resonance": {
            "has_name": bool(clean_name),
            "name_value": name_value,
            "sign": resonance_sign,
        },
        "all_months": data["months"],
    }
