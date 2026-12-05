"""Säule 4 Engine: Chakra-Energiematrix · 7 Hauptchakren (Radix-Planeten &/oder Check-in-Regler)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.calculator import DEFAULT_EPHE_DIR, ZODIAC_SIGNS, calculate_chart
from src.traditional import evaluate_dignity

CHAKRA_PATH = Path(__file__).resolve().parent.parent / "data" / "chakras_data.json"
_CHK_CACHE: dict[str, Any] | None = None
_SIGN_EL = {s[0]: s[2] for s in ZODIAC_SIGNS}
CHECKIN_LEVEL_TO_SCORE = {1: 24, 2: 42, 3: 60, 4: 78, 5: 92}


def load_chakras_data() -> dict[str, Any]:
    global _CHK_CACHE
    if _CHK_CACHE is None:
        _CHK_CACHE = json.loads(CHAKRA_PATH.read_text(encoding="utf-8"))
    return _CHK_CACHE


def _status_from_score(score: float) -> str:
    if score < 46:
        return "Unteraktiv"
    if score > 74:
        return "Überaktiv"
    return "Balanciert"


def calculate_chakras(
    jd_ut: float | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    checkin_scores: dict[str, int] | None = None,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet die 7-Chakren-Energiematrix aus Geburtsradix, Check-in-Reglern oder kombiniert."""
    data = load_chakras_data()
    has_radix = jd_ut is not None and latitude is not None and longitude is not None
    has_checkin = bool(checkin_scores)

    radix_planets: dict[str, dict[str, Any]] = {}
    radix_aspects: list[dict[str, Any]] = []
    is_day = True
    if has_radix:
        chart = calculate_chart(
            jd_ut=float(jd_ut),
            latitude=float(latitude),
            longitude=float(longitude),
            house_system=house_system,
            ephe_path=ephe_path,
            include_chiron=False,
            include_pholus=False,
            include_lilith=False,
            include_aspects=True,
        )
        radix_planets = {p["key"]: p for p in chart["planets"]}
        radix_aspects = chart.get("aspects", [])
        sun = radix_planets.get("sun")
        is_day = int(sun.get("geometric_house", 1)) >= 7 if sun else True

    chakras_out: list[dict[str, Any]] = []
    for ch in data["chakras"]:
        pkey = ch["planet_key"]
        radix_score: float | None = None
        radix_note = "Kein Geburtschart übergeben."
        if has_radix and pkey in radix_planets:
            pl = radix_planets[pkey]
            dig = evaluate_dignity(
                planet_key=pkey,
                sign_index=int(pl["sign_index"]),
                deg_in_sign=float(pl["longitude"]) % 30.0,
                element=_SIGN_EL.get(pl["sign"], "Feuer"),
                is_day=is_day,
            )
            p_asps = [a for a in radix_aspects if a["planet_a_key"] == pkey or a["planet_b_key"] == pkey]
            harm = sum(1 for a in p_asps if a["nature"] == "harmonisch" or a["type"] == "conjunction")
            tense = sum(1 for a in p_asps if a["nature"] == "spannend")
            ang_bonus = 6 if int(pl["interpretation_house"]) in (1, 4, 7, 10) else 0
            retro_delta = -4 if pl["is_retrograde"] else 2
            raw_r = 56 + int(dig["score"]) * 3 + harm * 4 - tense * 3 + ang_bonus + retro_delta
            radix_score = float(max(20, min(95, raw_r)))
            radix_note = f"{pl['symbol']} {pl['name']} in {pl['sign']} (Haus {pl['interpretation_house']}, Würde {dig['score']:+d})"

        checkin_score: float | None = None
        if has_checkin and ch["key"] in checkin_scores:
            lvl = max(1, min(5, int(checkin_scores[ch["key"]])))
            checkin_score = float(CHECKIN_LEVEL_TO_SCORE[lvl])

        if radix_score is not None and checkin_score is not None:
            final_score = round(0.5 * radix_score + 0.5 * checkin_score, 1)
            mode_used = "Kombiniert (Radix + Check-in)"
        elif checkin_score is not None:
            final_score = round(checkin_score, 1)
            mode_used = "Moment-Check-in"
        elif radix_score is not None:
            final_score = round(radix_score, 1)
            mode_used = "Radix-Analyse"
        else:
            final_score = 60.0
            mode_used = "Standard"

        status = _status_from_score(final_score)
        status_desc = ch["underactive"] if status == "Unteraktiv" else (ch["overactive"] if status == "Überaktiv" else ch["balanced"])

        chakras_out.append(
            {
                **ch,
                "score": final_score,
                "radix_score": radix_score,
                "checkin_score": checkin_score,
                "radix_note": radix_note,
                "status": status,
                "status_description": status_desc,
            }
        )

    balanced_count = sum(1 for c in chakras_out if c["status"] == "Balanciert")
    focus_chakra = max(chakras_out, key=lambda c: abs(c["score"] - 60.0))

    return {
        "system": "chakras",
        "system_name": "Chakra-Energiematrix · Die 7 Hauptzentren",
        "disclaimer": data["meta"]["disclaimer"],
        "mode": mode_used,
        "has_radix": has_radix,
        "has_checkin": has_checkin,
        "balanced_count": balanced_count,
        "focus_chakra": focus_chakra,
        "chakras": chakras_out,
    }
