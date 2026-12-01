from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import find_sunrise_jd, jd_to_utc_iso
from src.calculator import DEFAULT_EPHE_DIR
from src.geocoding import convert_local_to_utc_and_jd
from src.ephemeris_setup import ensure_ephemeris_files

GMT_CORRELATION = 584283
AZTEC_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "aztec_tonalpohualli.json"


@lru_cache(maxsize=1)
def _load_aztec_data() -> dict[str, Any]:
    with AZTEC_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_aztec(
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
    """Berechnet aztekischen Tonalpohualli (260 Tage), Trecena, 9 Herren der Nacht & Xiuhpohualli (365 Tage)."""
    datetime(year, month, day)
    ensure_ephemeris_files(Path(ephe_path).resolve())
    data = _load_aztec_data()

    jdn = int(round(swe.julday(int(year), int(month), int(day), 12.0)))
    days = jdn - GMT_CORRELATION

    tone_num = ((days + 3) % 13) + 1
    sign_idx = (days + 19) % 20
    day_in_260 = ((days + 159) % 260) + 1
    trecena_sign_idx = (sign_idx - (tone_num - 1)) % 20

    sign_info = data["signs"][sign_idx]
    num_info = data["numbers"][tone_num - 1]
    trecena_sign = data["signs"][trecena_sign_idx]

    night_lord_idx = (days + 8) % 9
    night_lord = data["night_lords"][night_lord_idx]
    day_lord = data["day_lords"][tone_num - 1]
    sacred_bird = data["sacred_birds"][tone_num - 1]

    # Trecena-13-Tage-Übersicht
    trecena_days = [
        {
            "number": n + 1,
            "nahuatl": data["signs"][(trecena_sign_idx + n) % 20]["nahuatl"],
            "de": data["signs"][(trecena_sign_idx + n) % 20]["de"],
            "symbol": data["signs"][(trecena_sign_idx + n) % 20]["symbol"],
            "is_birth": (n + 1) == tone_num,
        }
        for n in range(13)
    ]

    # Xiuhpohualli (365-Tage-Sonnenkalender)
    doy = (days + 348) % 365
    xiuh_month_idx = doy // 20
    xiuh_day = (doy % 20) + 1
    xiuh_month = data["xiuhpohualli_months"][xiuh_month_idx]

    # Jahresträger (4 Zeichen × 13 Zahlen = 52-Jahre-Zyklus; 1979 = 7 Acatl)
    yb_idx = year % 4
    yb_info = data["year_bearers"][yb_idx]
    yb_number = ((year - 1973) % 13) + 1

    sunrise_info: dict[str, Any] | None = None
    if hour is not None and minute is not None and latitude is not None and longitude is not None and timezone_name:
        time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
        birth_jd = float(time_info["jd_ut"])
        day_start_jd = float(swe.julday(year, month, day, 0.0)) - float(longitude) / 360.0
        sr_jd = find_sunrise_jd(day_start_jd, latitude, longitude)
        if sr_jd is not None:
            before_sr = birth_jd < sr_jd
            sunrise_info = {
                "checked": True,
                "sunrise_utc": jd_to_utc_iso(sr_jd),
                "before_sunrise": before_sr,
                "note": (
                    "Geburt vor lokalem Sonnenaufgang: In manchen zentralmexikanischen Traditionen zählt der Tag erst ab Sonnenaufgang."
                    if before_sr
                    else "Geburt nach lokalem Sonnenaufgang: Tageszeichen gilt eindeutig für diesen Tag."
                ),
            }

    return {
        "source": f"Aztekischer Tonalpohualli & Xiuhpohualli (Mesoamerika-Korrelation {GMT_CORRELATION})",
        "correlation": GMT_CORRELATION,
        "jdn": jdn,
        "date_iso": f"{year:04d}-{month:02d}-{day:02d}",
        "tonalpohualli": {
            "day_in_cycle": day_in_260,
            "number": tone_num,
            "nahuatl_number": num_info["nahuatl"],
            "number_theme": num_info["theme"],
            "sign": sign_info,
            "label": f"{tone_num} {sign_info['nahuatl']} ({sign_info['de']})",
        },
        "trecena": {
            "number": ((day_in_260 - 1) // 13) + 1,
            "ruler": trecena_sign,
            "label": f"1 {trecena_sign['nahuatl']} ({trecena_sign['de']})",
            "days": trecena_days,
        },
        "companions": {
            "night_lord": night_lord,
            "day_lord": day_lord,
            "sacred_bird": sacred_bird,
        },
        "xiuhpohualli": {
            "day": xiuh_day,
            "month": xiuh_month,
            "is_nemontemi": xiuh_month == "Nemontemi",
            "label": f"{xiuh_day} {xiuh_month}",
            "year_bearer": {
                "number": yb_number,
                **yb_info,
                "label": f"{yb_number} {yb_info['nahuatl']} ({yb_info['de']})",
            },
        },
        "sunrise_check": sunrise_info,
    }
