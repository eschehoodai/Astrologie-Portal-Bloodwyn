"""Säule 4 Engine: TCM-Organuhr (24h-Meridiansystem) & 5 Wandlungsphasen (inkl. BaZi-Brücke)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from src.bazi import calculate_bazi
from src.calculator import DEFAULT_EPHE_DIR
from src.geocoding import convert_local_to_utc_and_jd

TCM_PATH = Path(__file__).resolve().parent.parent / "data" / "tcm_organ_clock.json"
_TCM_CACHE: dict[str, Any] | None = None


def load_tcm_data() -> dict[str, Any]:
    global _TCM_CACHE
    if _TCM_CACHE is None:
        _TCM_CACHE = json.loads(TCM_PATH.read_text(encoding="utf-8"))
    return _TCM_CACHE


def hour_to_meridian_index(hour: int) -> int:
    """Ordnet Stunde [0..23] exakt dem Meridian-Block (0=Lunge 03–05 .. 11=Leber 01–03) zu."""
    h = int(hour) % 24
    return ((h - 3) % 24) // 2


def calculate_tcm_clock(
    hour: int | None = None,
    minute: int | None = None,
    birth_day: int | None = None,
    birth_month: int | None = None,
    birth_year: int | None = None,
    birth_hour: int | None = None,
    birth_minute: int | None = None,
    longitude: float | None = None,
    timezone_name: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet die aktive TCM-Organuhr-Phase, 12h-Minimalphase & optionale BaZi-5-Elemente-Brücke."""
    data = load_tcm_data()
    now = datetime.now()
    h = now.hour if hour is None else int(hour) % 24
    m = now.minute if minute is None else max(0, min(59, int(minute)))

    meridians = data["meridians"]
    elements_meta = data["elements"]
    active_idx = hour_to_meridian_index(h)
    opposite_idx = (active_idx + 6) % 12

    active_meridian = meridians[active_idx]
    opposite_meridian = meridians[opposite_idx]
    active_elem = elements_meta[active_meridian["element"]]

    bazi_bridge: dict[str, Any] | None = None
    if birth_day and birth_month and birth_year and birth_hour is not None and birth_minute is not None:
        try:
            t_info = convert_local_to_utc_and_jd(
                year=int(birth_year),
                month=int(birth_month),
                day=int(birth_day),
                hour=int(birth_hour),
                minute=int(birth_minute),
                timezone_name=timezone_name or "Europe/Berlin",
            )
            bz = calculate_bazi(
                utc_iso=t_info["utc_iso"],
                jd_ut=float(t_info["jd_ut"]),
                longitude=float(longitude if longitude is not None else 13.405),
                gender="female",
                ephe_path=ephe_path,
            )
            counts = {el["element"]: el["percent"] for el in bz.get("elements", [])}
            bazi_bridge = {
                "day_master": f"{bz['day_master']['char']} {bz['day_master']['pinyin']} ({bz['day_master']['name_de']})",
                "day_master_element": bz["day_master"]["element"],
                "counts": counts,
                "strongest_element": bz["dominant_element"]["element"],
                "weakest_element": bz["weakest_element"]["element"],
            }
        except Exception:
            bazi_bridge = None

    return {
        "system": "tcm_clock",
        "system_name": "TCM-Organuhr & 5 Wandlungsphasen",
        "disclaimer": data["meta"]["disclaimer"],
        "time_formatted": f"{h:02d}:{m:02d} Uhr",
        "hour": h,
        "minute": m,
        "active_index": active_idx,
        "active_meridian": {**active_meridian, **active_elem},
        "opposite_meridian": opposite_meridian,
        "meridians": meridians,
        "elements_meta": elements_meta,
        "bazi_bridge": bazi_bridge,
    }
