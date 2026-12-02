from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import find_body_longitude_jd, jd_to_utc_iso
from src.calculator import DEFAULT_EPHE_DIR
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

ZOROASTRIAN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "zoroastrian_calendar.json"


@lru_cache(maxsize=1)
def _load_zoroastrian_data() -> dict[str, Any]:
    with ZOROASTRIAN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _nowruz_date_for_year(year: int) -> tuple[date, str]:
    low_jd = float(swe.julday(year, 3, 15, 0.0))
    high_jd = float(swe.julday(year, 3, 25, 0.0))
    eq_jd = find_body_longitude_jd(swe.SUN, 0.0, low_jd, high_jd, swe.FLG_SWIEPH)
    eq_iso = jd_to_utc_iso(eq_jd)
    # Astronomisches Nowruz in iranischer Standardzeit (UTC+3:30) bestimmt den kalendarischen Frühlingsanfang
    from datetime import datetime, timedelta
    eq_dt = datetime.fromisoformat(eq_iso.replace("Z", "+00:00")) + timedelta(hours=3, minutes=30)
    return eq_dt.date(), eq_iso


def calculate_zoroastrian(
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
    """Berechnet den zoroastrischen Fasli-Kalender (Nowruz, 30 Roz-Tages-Yazatas, 12 Mah, Gathas & Jashan)."""
    birth_dt = date(int(year), int(month), int(day))
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_zoroastrian_data()

    nowruz_this, nowruz_iso = _nowruz_date_for_year(int(year))
    if birth_dt < nowruz_this:
        active_nowruz, active_nowruz_iso = _nowruz_date_for_year(int(year) - 1)
        iran_year = int(year) - 622
        yazdegerdi_year = int(year) - 632
    else:
        active_nowruz, active_nowruz_iso = nowruz_this, nowruz_iso
        iran_year = int(year) - 621
        yazdegerdi_year = int(year) - 631

    doy = (birth_dt - active_nowruz).days

    if hour is not None and minute is not None and timezone_name:
        jd_ut = float(convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)["jd_ut"])
    else:
        jd_ut = float(swe.julday(int(year), int(month), int(day), 12.0))
    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    royal_star = data["royal_stars"][int(sun_lon // 90.0) % 4]

    if doy < 360:
        mah_idx = doy // 30
        roz_idx = doy % 30
        mah = data["months"][mah_idx]
        roz = data["roz_days"][roz_idx]
        is_jashan = (roz["day"] == mah["jashan_day"]) or (mah["month"] == 10 and roz["day"] in (1, 8, 15, 23))
        return {
            "source": "Altpersischer / Zoroastrischer Kalender (Fasli-Nowruz · 30 Roz & 12 Mah)",
            "date_iso": birth_dt.isoformat(),
            "nowruz_date": active_nowruz.isoformat(),
            "nowruz_utc": active_nowruz_iso,
            "iran_solar_year": iran_year,
            "yazdegerdi_year": yazdegerdi_year,
            "is_gatha": False,
            "mah": mah,
            "roz": roz,
            "gatha": None,
            "is_jashan": is_jashan,
            "display": f"{roz['day']}. ({roz['name']}) im Monat {mah['name']} · {yazdegerdi_year} Y.E.",
            "royal_star": royal_star,
            "all_roz": data["roz_days"],
        }

    gatha_idx = min(5, max(0, doy - 360))
    gatha = data["gatha_days"][gatha_idx]
    return {
        "source": "Altpersischer / Zoroastrischer Kalender (Fasli-Nowruz · 5 Gatha-Tage)",
        "date_iso": birth_dt.isoformat(),
        "nowruz_date": active_nowruz.isoformat(),
        "nowruz_utc": active_nowruz_iso,
        "iran_solar_year": iran_year,
        "yazdegerdi_year": yazdegerdi_year,
        "is_gatha": True,
        "mah": None,
        "roz": None,
        "gatha": gatha,
        "is_jashan": True,
        "display": f"{gatha['name']} · {yazdegerdi_year} Y.E.",
        "royal_star": royal_star,
        "all_roz": data["roz_days"],
    }
