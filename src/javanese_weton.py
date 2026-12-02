from __future__ import annotations

import json
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

JAVANESE_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "javanese_weton.json"
WETON_EPOCH_JDN = 146


@lru_cache(maxsize=1)
def _load_javanese_data() -> dict[str, Any]:
    with JAVANESE_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _weton_snapshot(dt: date, data: dict[str, Any]) -> dict[str, Any]:
    jdn = int(round(swe.julday(dt.year, dt.month, dt.day, 12.0)))
    d = jdn - WETON_EPOCH_JDN
    sap_idx = d % 7
    pas_idx = (d + 1) % 5
    sap = data["saptawara"][sap_idx]
    pas = data["pasaran"][pas_idx]
    neptu = int(sap["neptu"]) + int(pas["neptu"])

    pancasuda = data["pancasuda"][neptu % 7]
    rakam = data["rakam"][neptu % 6]

    return {
        "date_iso": dt.isoformat(),
        "jdn": jdn,
        "label": f"{sap['name']} {pas['name']}",
        "saptawara": sap,
        "pasaran": pas,
        "neptu": neptu,
        "pancasuda": pancasuda,
        "rakam": rakam,
    }


def calculate_javanese_weton(
    day: int,
    month: int,
    year: int,
    target_date: str | None = None,
) -> dict[str, Any]:
    """Berechnet javanisches Weton (35-Tage-Selapan), Neptu & Primbon-Jawa-Klassen."""
    birth_dt = date(int(year), int(month), int(day))
    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()
    data = _load_javanese_data()

    birth_snap = _weton_snapshot(birth_dt, data)
    target_snap = _weton_snapshot(target_dt, data)
    days_diff = target_snap["jdn"] - birth_snap["jdn"]
    days_to_next_selapan = (35 - (days_diff % 35)) % 35

    return {
        "source": "Javanisches Weton & Primbon Jawa (35-Tage-Selapan-Zyklus)",
        "birth": birth_snap,
        "target": target_snap,
        "selapan": {
            "days_since_birth": days_diff,
            "days_until_next_selapan": days_to_next_selapan,
        },
        "saptawara_list": data["saptawara"],
        "pasaran_list": data["pasaran"],
    }
