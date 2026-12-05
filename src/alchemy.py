from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.calculator import DEFAULT_EPHE_DIR, ZODIAC_SIGNS, calculate_chart
from src.traditional import evaluate_dignity

ALCHEMY_PATH = Path(__file__).resolve().parent.parent / "data" / "alchemy_data.json"
_ALC_CACHE: dict[str, Any] | None = None
_SIGN_EL = {s[0]: s[2] for s in ZODIAC_SIGNS}


def load_alchemy_data() -> dict[str, Any]:
    global _ALC_CACHE
    if _ALC_CACHE is None:
        _ALC_CACHE = json.loads(ALCHEMY_PATH.read_text(encoding="utf-8"))
    return _ALC_CACHE


def calculate_alchemy(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet die 7 alchemistischen Planetenmetalle, Tria Prima (100 %) & das Opus Magnum."""
    data = load_alchemy_data()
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
    planets_by_key = {p["key"]: p for p in chart["planets"]}
    aspects = chart.get("aspects", [])
    sun = planets_by_key.get("sun")
    is_day = int(sun.get("geometric_house", 1)) >= 7 if sun else True

    metals_out: list[dict[str, Any]] = []
    for m in data["metals"]:
        pkey = m["planet_key"]
        pl = planets_by_key.get(pkey)
        if pl:
            dig = evaluate_dignity(
                planet_key=pkey,
                sign_index=int(pl["sign_index"]),
                deg_in_sign=float(pl["longitude"]) % 30.0,
                element=_SIGN_EL.get(pl["sign"], "Feuer"),
                is_day=is_day,
            )
            p_asps = [a for a in aspects if a["planet_a_key"] == pkey or a["planet_b_key"] == pkey]
            harm = sum(1 for a in p_asps if a["nature"] == "harmonisch" or a["type"] == "conjunction")
            tense = sum(1 for a in p_asps if a["nature"] == "spannend")
            ang_bonus = 8 if int(pl["interpretation_house"]) in (1, 4, 7, 10) else 0
            retro_delta = -4 if pl["is_retrograde"] else 2
            score = max(20, min(98, int(round(52 + int(dig["score"]) * 3 + harm * 4 - tense * 2 + ang_bonus + retro_delta))))
            dignity_label = ", ".join(dig["dignities"]) if dig["dignities"] else (", ".join(dig["debilities"]) if dig["debilities"] else "Peregrin")
            placement = f"{pl['sign']} · Haus {pl['interpretation_house']}"
            dignity_score = int(dig["score"])
        else:
            score = 50
            dignity_label = "Standard"
            placement = "Unbekannt"
            dignity_score = 0

        metals_out.append(
            {
                **m,
                "score": score,
                "dignity_score": dignity_score,
                "dignity_label": dignity_label,
                "placement": placement,
            }
        )

    by_tria: dict[str, list[float]] = {"Sulfur": [], "Merkur": [], "Sal": []}
    for row in metals_out:
        by_tria[row["tria_prima"]].append(float(row["score"]))

    tria_avg = {k: (sum(vals) / len(vals) if vals else 50.0) for k, vals in by_tria.items()}
    total_avg = sum(tria_avg.values()) or 1.0
    p_sulfur = round((tria_avg["Sulfur"] / total_avg) * 100.0, 1)
    p_merkur = round((tria_avg["Merkur"] / total_avg) * 100.0, 1)
    p_sal = round(100.0 - p_sulfur - p_merkur, 1)
    tria_pct = {"Sulfur": p_sulfur, "Merkur": p_merkur, "Sal": p_sal}

    spread = max(tria_pct.values()) - min(tria_pct.values())
    if spread < 4.5:
        opus_key = "rubedo"
    elif tria_pct["Sulfur"] >= tria_pct["Merkur"] and tria_pct["Sulfur"] >= tria_pct["Sal"]:
        opus_key = "citrinitas"
    elif tria_pct["Merkur"] >= tria_pct["Sal"]:
        opus_key = "albedo"
    else:
        opus_key = "nigredo"

    opus_phase = next(p for p in data["opus_magnum"] if p["key"] == opus_key)
    dominant_metal = max(metals_out, key=lambda r: r["score"])
    weakest_metal = min(metals_out, key=lambda r: r["score"])

    return {
        "system": "alchemy",
        "system_name": "Hermetische Alchemie · 7 Metalle & Opus Magnum",
        "is_day_chart": is_day,
        "metals": metals_out,
        "dominant_metal": dominant_metal,
        "weakest_metal": weakest_metal,
        "tria_prima": {
            "percentages": tria_pct,
            "meta": data["tria_prima"],
            "dominant_principle": max(tria_pct, key=lambda k: tria_pct[k]),
        },
        "opus_phase": opus_phase,
        "opus_stages": data["opus_magnum"],
    }
