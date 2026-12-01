from __future__ import annotations

import json
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

PAWUKON_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "pawukon_cycles.json"
PAWUKON_EPOCH_JDN = 146  # Dershowitz & Reingold Pivot


@lru_cache(maxsize=1)
def _load_pawukon_data() -> dict[str, Any]:
    with PAWUKON_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _compute_day_snapshot(target_dt: date, data: dict[str, Any]) -> dict[str, Any]:
    jdn = int(round(swe.julday(target_dt.year, target_dt.month, target_dt.day, 12.0)))
    d = (jdn - PAWUKON_EPOCH_JDN) % 210
    wuku_idx = d // 7
    wuku = data["wuku"][wuku_idx]
    wew = data["wewaran"]

    saptawara_idx = d % 7
    pancawara_idx = (d + 1) % 5
    sadwara_idx = d % 6
    triwara_idx = d % 3

    saptawara = wew["saptawara"][saptawara_idx]
    pancawara = wew["pancawara"][pancawara_idx]
    urip_sum = int(saptawara["urip"]) + int(pancawara["urip"])

    # Nach Dershowitz & Reingold (Calendrical Calculations):
    ekawara_name = wew["ekawara"][0] if (urip_sum % 2 == 1) else "— (Leer)"
    dwiwara_name = wew["dwiwara"][0] if (urip_sum % 2 == 0) else wew["dwiwara"][1]
    triwara_name = wew["triwara"][triwara_idx]
    sadwara_name = wew["sadwara"][sadwara_idx]

    if d < 70:
        caturwara_idx = d % 4
        astawara_idx = d % 8
    elif d <= 72:
        caturwara_idx = 2  # Jaya
        astawara_idx = 6   # Kala
    else:
        caturwara_idx = (d - 2) % 4
        astawara_idx = (d - 2) % 8

    sangawara_idx = 0 if d <= 3 else (d - 3) % 9
    dasawara_idx = (urip_sum + 1) % 10

    # Rituelle Konjunktionen
    is_galungan = wuku["name"] == "Dungulan" and saptawara["name"] == "Buda" and pancawara["name"] == "Kliwon"
    is_kuningan = wuku["name"] == "Kuningan" and saptawara["name"] == "Saniscara" and pancawara["name"] == "Kliwon"
    is_kajeng_kliwon = triwara_name == "Kajeng" and pancawara["name"] == "Kliwon"
    is_anggara_kasih = saptawara["name"] == "Anggara" and pancawara["name"] == "Kliwon"
    is_buda_kliwon = saptawara["name"] == "Buda" and pancawara["name"] == "Kliwon"
    is_tumpek = saptawara["name"] == "Saniscara" and pancawara["name"] == "Kliwon"

    conjunctions: list[str] = []
    if is_galungan:
        conjunctions.append("Galungan (Sieg des Dharma · Tag 73)")
    if is_kuningan:
        conjunctions.append("Kuningan (Ahnensegen · Tag 83)")
    if is_kajeng_kliwon:
        conjunctions.append("Kajeng Kliwon (Schwellen- & Schutztag alle 15 Tage)")
    if is_anggara_kasih:
        conjunctions.append("Anggara Kasih (Dienstag + Kliwon · spirituelle Reinigung)")
    if is_buda_kliwon and not is_galungan:
        conjunctions.append("Buda Kliwon (Mittwoch + Kliwon · Dankbarkeitsfest)")
    if is_tumpek and not is_kuningan:
        conjunctions.append("Tumpek (Samstag + Kliwon · Segnungstag)")

    # Abstand zu Galungan (Tag 73 im 210-Tage-Zyklus)
    days_to_galungan = (73 - d) % 210

    return {
        "date_iso": target_dt.isoformat(),
        "jdn": jdn,
        "day_in_cycle": d,
        "day_number": d + 1,
        "wuku": wuku,
        "urip_sum": urip_sum,
        "wewaran": [
            {"cycle": "Ekawara (1-Tage)", "value": ekawara_name},
            {"cycle": "Dwiwara (2-Tage)", "value": dwiwara_name},
            {"cycle": "Triwara (3-Tage)", "value": triwara_name},
            {"cycle": "Caturwara (4-Tage)", "value": wew["caturwara"][caturwara_idx]},
            {"cycle": "Pancawara (5-Tage)", "value": f"{pancawara['name']} (Urip {pancawara['urip']})"},
            {"cycle": "Sadwara (6-Tage)", "value": sadwara_name},
            {"cycle": "Saptawara (7-Tage)", "value": f"{saptawara['name']} / {saptawara['weekday']} (Urip {saptawara['urip']})"},
            {"cycle": "Astawara (8-Tage)", "value": wew["astawara"][astawara_idx]},
            {"cycle": "Sangawara (9-Tage)", "value": wew["sangawara"][sangawara_idx]},
            {"cycle": "Dasawara (10-Tage)", "value": wew["dasawara"][dasawara_idx]},
        ],
        "saptawara": saptawara,
        "pancawara": pancawara,
        "triwara": triwara_name,
        "sadwara": sadwara_name,
        "is_galungan": is_galungan,
        "is_kuningan": is_kuningan,
        "is_kajeng_kliwon": is_kajeng_kliwon,
        "conjunctions": conjunctions,
        "days_until_next_galungan": days_to_galungan,
    }


def calculate_pawukon(
    day: int,
    month: int,
    year: int,
    target_date: str | None = None,
) -> dict[str, Any]:
    """Berechnet den balinesischen 210-Tage-Pawukon-Kalender (Wuku, 10 Wewaran, Urip & Konjunktionen)."""
    birth_dt = date(int(year), int(month), int(day))
    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()
    data = _load_pawukon_data()

    birth_snap = _compute_day_snapshot(birth_dt, data)
    target_snap = _compute_day_snapshot(target_dt, data)

    # Otonan-Hinweis: alle 210 Tage kehrt der exakte Geburts-Pawukon-Tag wieder
    days_since_birth = (target_snap["jdn"] - birth_snap["jdn"])
    days_to_next_otonan = (210 - (days_since_birth % 210)) % 210

    return {
        "source": "Balinesischer Pawukon-Kalender (Dershowitz & Reingold · 210-Tage-Zyklus)",
        "birth": birth_snap,
        "target": target_snap,
        "otonan_cycle": {
            "days_since_birth": days_since_birth,
            "days_until_next_otonan": days_to_next_otonan,
        },
    }
