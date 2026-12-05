from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR, assign_house_with_sixth_rule, calculate_chart

ARC_PATH = Path(__file__).resolve().parent.parent / "data" / "archetypes_journey.json"
_ARC_CACHE: dict[str, Any] | None = None

PHASE_ARCHETYPES: dict[str, set[str]] = {
    "Aufbruch": {"innocent", "orphan", "explorer", "sage"},
    "Prüfung": {"hero", "rebel", "lover", "caregiver"},
    "Wandlung": {"magician", "creator", "hero", "rebel"},
    "Rückkehr": {"ruler", "sage", "caregiver", "jester"},
}


def load_archetypes_data() -> dict[str, Any]:
    global _ARC_CACHE
    if _ARC_CACHE is None:
        _ARC_CACHE = json.loads(ARC_PATH.read_text(encoding="utf-8"))
    return _ARC_CACHE


def _current_utc_jd() -> float:
    now = datetime.now(timezone.utc)
    return float(swe.julday(now.year, now.month, now.day, now.hour + now.minute / 60.0 + now.second / 3600.0))


def calculate_archetypes_journey(
    jd_ut: float | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    target_jd_ut: float | None = None,
    self_scores: dict[str, int] | None = None,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Top-3 Jung-Archetypen & aktuelle Heldenreise-Station aus Radix (+ Zyklus) und/oder Check-in."""
    data = load_archetypes_data()
    has_radix = jd_ut is not None and latitude is not None and longitude is not None
    has_checkin = bool(self_scores)

    radix_arch_scores: dict[str, float] = {a["key"]: 50.0 for a in data["archetypes"]}
    radix_station_scores: dict[int, float] = {int(s["step"]): 45.0 for s in data["stations"]}
    cycle_context: dict[str, Any] | None = None

    if has_radix:
        natal = calculate_chart(
            jd_ut=float(jd_ut),
            latitude=float(latitude),
            longitude=float(longitude),
            house_system=house_system,
            ephe_path=ephe_path,
            include_chiron=True,
            include_pholus=False,
            include_lilith=False,
            include_aspects=True,
        )
        t_jd = float(target_jd_ut) if target_jd_ut is not None else _current_utc_jd()
        transit = calculate_chart(
            jd_ut=t_jd,
            latitude=float(latitude),
            longitude=float(longitude),
            house_system=house_system,
            ephe_path=ephe_path,
            include_chiron=False,
            include_pholus=False,
            include_lilith=False,
            include_aspects=False,
        )
        planets = {p["key"]: p for p in natal["planets"]}
        aspects = natal.get("aspects", [])

        for arch in data["archetypes"]:
            score = 46.0
            for pkey in arch["planet_keys"]:
                pl = planets.get(pkey)
                if not pl:
                    continue
                score += 9.0
                if int(pl["sign_index"]) in arch["sign_indices"]:
                    score += 12.0
                if int(pl["interpretation_house"]) in (1, 4, 7, 10):
                    score += 8.0
                p_harm = sum(
                    1
                    for a in aspects
                    if (a["planet_a_key"] == pkey or a["planet_b_key"] == pkey) and (a["nature"] == "harmonisch" or a["type"] == "conjunction")
                )
                score += min(10.0, p_harm * 2.5)
            for p in natal["planets"]:
                if int(p["sign_index"]) in arch["sign_indices"] and p["key"] in ("sun", "moon", "mercury", "venus", "mars"):
                    score += 4.0
            radix_arch_scores[arch["key"]] = round(max(25.0, min(96.0, score)), 1)

        cusps = [float(h["longitude"]) for h in natal["houses"]]
        t_planets = {p["key"]: p for p in transit["planets"]}
        t_saturn = t_planets.get("saturn")
        t_jupiter = t_planets.get("jupiter")
        sat_house = assign_house_with_sixth_rule(t_saturn["longitude"], cusps)["interpretation_house"] if t_saturn else 1
        jup_house = assign_house_with_sixth_rule(t_jupiter["longitude"], cusps)["interpretation_house"] if t_jupiter else 5

        for step in range(1, 13):
            dist_sat = min((step - sat_house) % 12, (sat_house - step) % 12)
            dist_jup = min((step - jup_house) % 12, (jup_house - step) % 12)
            val = 62.0 - dist_sat * 5.0 + max(0.0, 18.0 - dist_jup * 5.0)
            if step == sat_house:
                val += 16.0
            radix_station_scores[step] = round(max(20.0, min(96.0, val)), 1)

        cycle_context = {
            "saturn_transit_house": sat_house,
            "saturn_transit_sign": t_saturn["sign"] if t_saturn else "Unbekannt",
            "jupiter_transit_house": jup_house,
            "jupiter_transit_sign": t_jupiter["sign"] if t_jupiter else "Unbekannt",
        }

    checkin_station_scores: dict[int, float] = {}
    checkin_arch_boost: dict[str, float] = {a["key"]: 50.0 for a in data["archetypes"]}
    if has_checkin:
        for st in data["stations"]:
            step = int(st["step"])
            raw_v = self_scores.get(st["key"], 3)
            try:
                lvl = max(1, min(5, int(raw_v)))
            except (TypeError, ValueError):
                lvl = 3
            sc = {1: 22.0, 2: 40.0, 3: 58.0, 4: 77.0, 5: 94.0}[lvl]
            checkin_station_scores[step] = sc
            for a_key in PHASE_ARCHETYPES.get(st["phase"], ()):
                checkin_arch_boost[a_key] = max(checkin_arch_boost[a_key], sc * 0.92)

    stations_out: list[dict[str, Any]] = []
    for st in data["stations"]:
        step = int(st["step"])
        if has_radix and has_checkin:
            sc = round(0.45 * radix_station_scores[step] + 0.55 * checkin_station_scores[step], 1)
            mode_used = "Kombiniert (Radix-Zyklus + Selbstcheck)"
        elif has_checkin:
            sc = round(checkin_station_scores[step], 1)
            mode_used = "Selbstcheck (12 Stationen)"
        elif has_radix:
            sc = round(radix_station_scores[step], 1)
            mode_used = "Radix & Saturn-/Jupiter-Zyklus"
        else:
            sc = 55.0
            mode_used = "Standard"
        stations_out.append({**st, "score": sc, "is_current": False})

    current_station = max(stations_out, key=lambda s: (s["score"], -int(s["step"])))
    for s in stations_out:
        s["is_current"] = s["step"] == current_station["step"]

    archetypes_out: list[dict[str, Any]] = []
    for arch in data["archetypes"]:
        k = arch["key"]
        if has_radix and has_checkin:
            sc = round(0.65 * radix_arch_scores[k] + 0.35 * checkin_arch_boost[k], 1)
        elif has_checkin:
            sc = round(checkin_arch_boost[k] + (10.0 if k in PHASE_ARCHETYPES.get(current_station["phase"], ()) else 0.0), 1)
        else:
            sc = round(radix_arch_scores[k], 1)
        archetypes_out.append({**arch, "score": min(99.0, sc)})

    ranked_arch = sorted(archetypes_out, key=lambda a: (-a["score"], int(a["index"])))
    top_archetypes = ranked_arch[:3]

    return {
        "system": "archetypes_journey",
        "system_name": "Jung-Archetypen & Heldenreise (12 Stationen)",
        "mode": mode_used,
        "has_radix": has_radix,
        "has_checkin": has_checkin,
        "top_archetypes": top_archetypes,
        "archetypes": archetypes_out,
        "current_station": current_station,
        "stations": stations_out,
        "cycle_context": cycle_context,
    }
