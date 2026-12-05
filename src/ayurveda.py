"""Säule 4 Engine: Ayurveda · Prakriti (Grundkonstitution), Vikriti (Momentzustand) & 24h-Dosha-Uhr."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

AYURVEDA_PATH = Path(__file__).resolve().parent.parent / "data" / "ayurveda_data.json"
_AYU_CACHE: dict[str, Any] | None = None

DOSHA_NAMES = ("Vata", "Pitta", "Kapha")


def load_ayurveda_data() -> dict[str, Any]:
    global _AYU_CACHE
    if _AYU_CACHE is None:
        _AYU_CACHE = json.loads(AYURVEDA_PATH.read_text(encoding="utf-8"))
    return _AYU_CACHE


def _tally_doshas(answers: dict[str, str], expected_ids: list[str]) -> dict[str, float]:
    counts = {d: 0 for d in DOSHA_NAMES}
    total = 0
    for qid in expected_ids:
        val = str(answers.get(qid, "")).strip().capitalize()
        if val in counts:
            counts[val] += 1
            total += 1
    if total == 0:
        return {d: 33.3 for d in DOSHA_NAMES}
    return {d: round((counts[d] / total) * 100.0, 1) for d in DOSHA_NAMES}


def _classify_constitution(pcts: dict[str, float]) -> str:
    ranked = sorted(pcts.items(), key=lambda kv: (-kv[1], kv[0]))
    top, second, third = ranked[0], ranked[1], ranked[2]
    if top[1] - third[1] <= 12.0:
        return "Tridosha (Sama · Ausgeglichen)"
    if top[1] - second[1] <= 15.0 and second[1] >= 25.0:
        return f"{top[0]}-{second[0]}"
    return top[0]


def _clock_for_hour(hour: int, daily_clock: list[dict[str, Any]]) -> dict[str, Any]:
    h = int(hour) % 24
    for slot in daily_clock:
        s, e = int(slot["start"]), int(slot["end"])
        if s < e:
            if s <= h < e:
                return slot
        else:
            if h >= s or h < e:
                return slot
    return daily_clock[0]


def _season_for_month(month: int, seasons: dict[str, str]) -> dict[str, str]:
    m = int(month)
    if m in (10, 11, 12, 1):
        return {"season": "Herbst / Frühwinter", "elevates": "Vata", "note": seasons["Vata"]}
    if m in (2, 3, 4, 5):
        return {"season": "Spätwinter / Frühling", "elevates": "Kapha", "note": seasons["Kapha"]}
    return {"season": "Sommer / Spätsommer", "elevates": "Pitta", "note": seasons["Pitta"]}


def calculate_ayurveda(
    prakriti_answers: dict[str, str] | None = None,
    vikriti_answers: dict[str, str] | None = None,
    local_hour: int | None = None,
    month: int | None = None,
) -> dict[str, Any]:
    """Berechnet Prakriti-%, Vikriti-Delta, Dosha-Typ, 24h-Dosha-Uhr & Ritucharya-Ausgleich."""
    data = load_ayurveda_data()
    now = datetime.now()
    h = now.hour if local_hour is None else int(local_hour) % 24
    m = now.month if month is None else max(1, min(12, int(month)))

    p_ids = [q["id"] for q in data["prakriti_questions"]]
    v_ids = [q["id"] for q in data["vikriti_questions"]]
    prakriti_pct = _tally_doshas(prakriti_answers or {}, p_ids)
    vikriti_pct = _tally_doshas(vikriti_answers or {}, v_ids) if vikriti_answers else dict(prakriti_pct)

    delta = {d: round(vikriti_pct[d] - prakriti_pct[d], 1) for d in DOSHA_NAMES}
    aggravated = max(DOSHA_NAMES, key=lambda d: (delta[d], vikriti_pct[d]))
    if delta[aggravated] < 5.0:
        # Kein starker Überschuss -> führendes Vikriti-Dosha balancieren
        aggravated = max(DOSHA_NAMES, key=lambda d: vikriti_pct[d])

    prakriti_type = _classify_constitution(prakriti_pct)
    vikriti_type = _classify_constitution(vikriti_pct)
    clock_now = _clock_for_hour(h, data["daily_clock"])
    season_info = _season_for_month(m, data["seasons"])

    return {
        "system": "ayurveda",
        "system_name": "Ayurveda · Prakriti, Vikriti & Dosha-Uhr",
        "disclaimer": data["meta"]["disclaimer"],
        "prakriti": {
            "type": prakriti_type,
            "percentages": prakriti_pct,
        },
        "vikriti": {
            "type": vikriti_type,
            "percentages": vikriti_pct,
            "delta": delta,
            "aggravated_dosha": aggravated,
        },
        "focus_dosha": aggravated,
        "doshas_meta": data["doshas"],
        "clock_hour": h,
        "current_dosha_clock": clock_now,
        "daily_clock": data["daily_clock"],
        "season": season_info,
    }
