"""Klassische / Traditionelle Astrologie-Engine (7 Planeten, Sect, Würden, Glückspunkt, Profektionen)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.aspects import calculate_aspects
from src.calculator import (
    BODIES,
    HOUSE_SYSTEM_NAMES,
    ZODIAC_SIGNS,
    assign_house_with_sixth_rule,
    format_zodiac_position,
    normalize_house_system,
)
from src.ephemeris_setup import DEFAULT_EPHE_DIR, PROJECT_ROOT, ensure_ephemeris_files

CLASSICAL_KEYS = ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn")
CLASSICAL_BODIES = tuple(b for b in BODIES if b.key in CLASSICAL_KEYS)
PLANET_NAMES_DE = {b.key: b.name_de for b in CLASSICAL_BODIES}
PLANET_SYMBOLS = {b.key: b.symbol for b in CLASSICAL_BODIES}

DIGNITIES_PATH = PROJECT_ROOT / "data" / "dignities.json"


@lru_cache(maxsize=1)
def load_dignities() -> dict[str, Any]:
    """Lädt die statische Würden-Tabelle aus data/dignities.json."""
    return json.loads(DIGNITIES_PATH.read_text(encoding="utf-8"))


def evaluate_dignity(
    planet_key: str,
    sign_index: int,
    deg_in_sign: float,
    element: str,
    is_day: bool,
) -> dict[str, Any]:
    """Berechnet alle essentiellen Würden & Schwächen (Domizil, Erhöhung, Triplizität, Grenze, Dekan, Exil, Fall)."""
    table = load_dignities()
    scoring = table["scoring"]
    s_key = str(sign_index % 12)

    dom_ruler = table["domicile"][s_key]
    ex_info = table["exaltation"].get(s_key)
    det_ruler = table["detriment"][s_key]
    fall_ruler = table["fall"].get(s_key)
    trip_info = table["triplicity"][element]

    # Ägyptische Grenzen
    term_ruler = ""
    for end_deg, ruler in table["egyptian_terms"][s_key]:
        if deg_in_sign < float(end_deg) or end_deg == 30:
            term_ruler = ruler
            break

    # Chaldäischer Dekan (0..10, 10..20, 20..30)
    face_idx = min(2, max(0, int(deg_in_sign // 10.0)))
    face_ruler = table["faces"][s_key][face_idx]

    dignities: list[str] = []
    debilities: list[str] = []
    score = 0

    if dom_ruler == planet_key:
        dignities.append("Domizil (+5)")
        score += scoring["domicile"]
    if ex_info and ex_info["planet"] == planet_key:
        dignities.append(f"Erhöhung (+4, exakt {ex_info['degree']}°)")
        score += scoring["exaltation"]

    trip_active = trip_info["day"] if is_day else trip_info["night"]
    if planet_key in (trip_active, trip_info["participating"]):
        role = "Tag/Nacht-Triplizität" if planet_key == trip_active else "Teilnehmende Triplizität"
        dignities.append(f"{role} (+3)")
        score += scoring["triplicity"]

    if term_ruler == planet_key:
        dignities.append("Ägyptische Grenze (+2)")
        score += scoring["term"]

    if face_ruler == planet_key:
        dignities.append("Dekan/Face (+1)")
        score += scoring["face"]

    if det_ruler == planet_key:
        debilities.append("Exil (-5)")
        score += scoring["detriment"]
    if fall_ruler == planet_key:
        debilities.append("Fall (-4)")
        score += scoring["fall"]

    is_peregrine = len(dignities) == 0 and len(debilities) == 0
    if is_peregrine:
        debilities.append("Peregrin (keine essentielle Würde)")

    return {
        "score": score,
        "dignities": dignities,
        "debilities": debilities,
        "is_peregrine": is_peregrine,
        "dispositor_key": dom_ruler,
        "dispositor_name": PLANET_NAMES_DE.get(dom_ruler, dom_ruler),
        "term_ruler_key": term_ruler,
        "face_ruler_key": face_ruler,
    }


def _find_mutual_receptions(planets: list[dict[str, Any]]) -> list[dict[str, str]]:
    table = load_dignities()
    by_key = {p["key"]: p for p in planets}
    receptions: list[dict[str, str]] = []
    keys = list(by_key.keys())

    for i, k_a in enumerate(keys):
        for k_b in keys[i + 1 :]:
            p_a = by_key[k_a]
            p_b = by_key[k_b]
            s_a = str(p_a["sign_index"])
            s_b = str(p_b["sign_index"])

            a_in_b_dom = table["domicile"][s_a] == k_b
            b_in_a_dom = table["domicile"][s_b] == k_a
            ex_a = table["exaltation"].get(s_a, {}).get("planet") == k_b
            ex_b = table["exaltation"].get(s_b, {}).get("planet") == k_a

            if a_in_b_dom and b_in_a_dom:
                receptions.append(
                    {
                        "planet_a": p_a["name"],
                        "planet_b": p_b["name"],
                        "type": "Gegenseitige Rezeption (Domizil)",
                    }
                )
            elif (a_in_b_dom or ex_a) and (b_in_a_dom or ex_b):
                receptions.append(
                    {
                        "planet_a": p_a["name"],
                        "planet_b": p_b["name"],
                        "type": "Gemischte Rezeption (Domizil/Erhöhung)",
                    }
                )
    return receptions


def calculate_traditional(
    jd_ut: float,
    latitude: float,
    longitude: float,
    birth_year: int,
    house_system: str | bytes = b"W",
    target_year: int | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das klassische Horoskop (7 Planeten, Sect, Würden, Glückspunkt & Jahresprofektion)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))

    hsys = normalize_house_system(house_system)
    if hsys not in (b"W", b"B", b"R", b"P", b"K"):
        raise ValueError("Nicht unterstütztes Haussystem für Klassische Astrologie.")

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), hsys)
    cusps = [float(c) % 360.0 for c in cusps_raw[:12]]

    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0
    dc_lon = (ac_lon + 180.0) % 360.0
    ic_lon = (mc_lon + 180.0) % 360.0

    # 7 klassische Planeten berechnen (inkl. Sonnen-Check für Tag-/Nacht-Sect)
    raw_planets: list[tuple[Any, float, float]] = []
    sun_lon = 0.0
    moon_lon = 0.0
    for spec in CLASSICAL_BODIES:
        vals, ret_flag = swe.calc_ut(jd_ut, spec.swe_id, flags)
        if not (ret_flag & swe.FLG_SWIEPH):
            raise RuntimeError(f"FLG_SWIEPH nicht aktiv für {spec.name_de}.")
        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        if spec.key == "sun":
            sun_lon = lon
        elif spec.key == "moon":
            moon_lon = lon
        raw_planets.append((spec, lon, speed))

    # Oberhalb des Horizonts: Winkelabstand ab AC in Tierkreis-Richtung >= 180° (Häuser 7–12)
    is_day = ((sun_lon - ac_lon) % 360.0) >= 180.0
    sect = "Taggeburt (Diurnal)" if is_day else "Nachtgeburt (Nocturnal)"
    sect_light = "Sonne" if is_day else "Mond"

    planets: list[dict[str, Any]] = []
    for spec, lon, speed in raw_planets:
        zod = format_zodiac_position(lon)
        house_info = assign_house_with_sixth_rule(lon, cusps)
        deg_in_sign = zod["degree"] + zod["minute"] / 60.0 + zod["second"] / 3600.0
        dig = evaluate_dignity(spec.key, zod["sign_index"], deg_in_sign, zod["element"], is_day)
        planets.append(
            {
                "key": spec.key,
                "name": spec.name_de,
                "symbol": spec.symbol,
                "speed": round(speed, 6),
                "is_retrograde": speed < 0.0,
                **zod,
                **house_info,
                "dignity": dig,
            }
        )

    # Glückspunkt (Lot of Fortune)
    fortune_lon = ((ac_lon + moon_lon - sun_lon) if is_day else (ac_lon + sun_lon - moon_lon)) % 360.0
    fortune_zod = format_zodiac_position(fortune_lon)
    fortune_house = assign_house_with_sixth_rule(fortune_lon, cusps)
    table = load_dignities()
    fortune_ruler = table["domicile"][str(fortune_zod["sign_index"])]
    lot_of_fortune = {
        "name": "Glückspunkt (Pars Fortunae)",
        "symbol": "⊗",
        "formula": "AC + Mond - Sonne (Tag)" if is_day else "AC + Sonne - Mond (Nacht)",
        **fortune_zod,
        **fortune_house,
        "dispositor_key": fortune_ruler,
        "dispositor_name": PLANET_NAMES_DE[fortune_ruler],
    }

    # Jahresprofektionen (Annual Profections)
    prof_year = target_year if target_year is not None else datetime.now(timezone.utc).year
    age = max(0, int(prof_year) - int(birth_year))
    ac_zod = format_zodiac_position(ac_lon)
    prof_house = (age % 12) + 1
    prof_sign_idx = (ac_zod["sign_index"] + age) % 12
    prof_sign_name, prof_sign_sym, prof_el = ZODIAC_SIGNS[prof_sign_idx]
    time_lord_key = table["domicile"][str(prof_sign_idx)]
    time_lord_planet = next(p for p in planets if p["key"] == time_lord_key)

    profection = {
        "target_year": prof_year,
        "age": age,
        "profected_house": prof_house,
        "profected_sign": prof_sign_name,
        "profected_sign_symbol": prof_sign_sym,
        "profected_element": prof_el,
        "time_lord_key": time_lord_key,
        "time_lord_name": PLANET_NAMES_DE[time_lord_key],
        "time_lord_symbol": PLANET_SYMBOLS[time_lord_key],
        "time_lord_position": time_lord_planet["formatted"],
        "time_lord_house": time_lord_planet["geometric_house"],
        "time_lord_score": time_lord_planet["dignity"]["score"],
    }

    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    houses = [
        {"house": idx, "axis": axis_labels.get(idx), **format_zodiac_position(c)}
        for idx, c in enumerate(cusps, start=1)
    ]
    angles = {
        "AC": ac_zod,
        "MC": format_zodiac_position(mc_lon),
        "DC": format_zodiac_position(dc_lon),
        "IC": format_zodiac_position(ic_lon),
    }

    asp = calculate_aspects(planets, profile="traditional", include_minor=False)
    receptions = _find_mutual_receptions(planets)

    return {
        "house_system": hsys.decode("ascii"),
        "house_system_name": HOUSE_SYSTEM_NAMES[hsys],
        "ephemeris_source": "Swiss Ephemeris (NASA JPL DE431/DE441) · Traditionelle 7-Planeten-Schule",
        "is_day_chart": is_day,
        "sect": sect,
        "sect_light": sect_light,
        "angles": angles,
        "houses": houses,
        "planets": planets,
        "lot_of_fortune": lot_of_fortune,
        "annual_profection": profection,
        "mutual_receptions": receptions,
        "aspects": asp["aspects"],
        "aspect_patterns": asp["patterns"],
        "aspect_summary": {
            "profile": asp["profile"],
            "total": asp["total_aspects"],
            "counts_by_type": asp["counts_by_type"],
        },
    }
