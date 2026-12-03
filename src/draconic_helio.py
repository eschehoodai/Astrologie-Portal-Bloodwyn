"""Profi-Engine: Drakonische Astrologie (Nordknoten = 0° Widder) & Heliozentrisches Horoskop (inkl. Erde)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import swisseph as swe

from src.aspects import calculate_aspects, calculate_cross_aspects
from src.astro_math import angular_distance
from src.calculator import (
    DEFAULT_EPHE_DIR,
    ZODIAC_SIGNS,
    assign_house_with_sixth_rule,
    calculate_chart,
    format_zodiac_position,
)

HELIO_BODIES: tuple[tuple[str, str, str, int], ...] = (
    ("earth", "Erde (Helio)", "⊕", swe.EARTH),
    ("mercury", "Merkur", "☿", swe.MERCURY),
    ("venus", "Venus", "♀", swe.VENUS),
    ("mars", "Mars", "♂", swe.MARS),
    ("jupiter", "Jupiter", "♃", swe.JUPITER),
    ("saturn", "Saturn", "♄", swe.SATURN),
    ("uranus", "Uranus", "♅", swe.URANUS),
    ("neptune", "Neptun", "♆", swe.NEPTUNE),
    ("pluto", "Pluto", "♇", swe.PLUTO),
)

ELEMENT_NAMES = ("Feuer", "Erde", "Luft", "Wasser")
SIGN_ELEMENT_BY_NAME = {s[0]: s[2] for s in ZODIAC_SIGNS}


def _element_distribution(items: list[dict[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for p in items:
        el = SIGN_ELEMENT_BY_NAME.get(p["sign"])
        if el:
            counts[el] += 1
    return {el: counts.get(el, 0) for el in ELEMENT_NAMES}


def calculate_draconic_helio(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Drakonisches Seelenhoroskop (Nordknoten = 0° Widder) & Heliozentrisches Horoskop."""
    tropical = calculate_chart(
        jd_ut=jd_ut,
        latitude=latitude,
        longitude=longitude,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=True,
        include_aspects=False,
    )

    # 1. Drakonisches Chart: exakt um den wahren Nordknoten (swe.TRUE_NODE) verschieben
    node_vals, _ = swe.calc_ut(float(jd_ut), swe.TRUE_NODE, swe.FLG_SWIEPH | swe.FLG_SPEED)
    true_node_lon = float(node_vals[0]) % 360.0

    draconic_cusps = [(float(h["longitude"]) - true_node_lon) % 360.0 for h in tropical["houses"]]
    draconic_angles = {
        k: format_zodiac_position((float(v["longitude"]) - true_node_lon) % 360.0)
        for k, v in tropical["angles"].items()
    }
    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    draconic_houses = [
        {"house": i + 1, "axis": axis_labels.get(i + 1), **format_zodiac_position(c)}
        for i, c in enumerate(draconic_cusps)
    ]

    draconic_planets: list[dict[str, Any]] = []
    for p in tropical["planets"]:
        if p["key"] == "true_node":
            dr_lon = 0.0
        else:
            dr_lon = (float(p["longitude"]) - true_node_lon) % 360.0
        zod = format_zodiac_position(dr_lon)
        hi = assign_house_with_sixth_rule(dr_lon, draconic_cusps)
        draconic_planets.append(
            {
                "key": p["key"],
                "name": p["name"],
                "symbol": p["symbol"],
                "speed": p["speed"],
                "is_retrograde": p["is_retrograde"],
                "tropical_sign": p["sign"],
                "tropical_formatted": p["formatted"],
                **zod,
                **hi,
            }
        )

    # Drakonisch <-> Tropisch Kreuzaspekte (Seelen-Signatur im Dialog mit Alltags-Ich)
    trop_targets = list(tropical["planets"]) + [
        {"key": "ac", "name": "Aszendent (AC)", "symbol": "AC", "longitude": float(tropical["angles"]["AC"]["longitude"]), "speed": 0.0},
        {"key": "mc", "name": "Medium Coeli (MC)", "symbol": "MC", "longitude": float(tropical["angles"]["MC"]["longitude"]), "speed": 0.0},
    ]
    dr_targets = [p for p in draconic_planets if p["key"] not in ("lilith",)] + [
        {"key": "ac", "name": "Drakonischer AC", "symbol": "DrAC", "longitude": float(draconic_angles["AC"]["longitude"]), "speed": 0.0},
        {"key": "mc", "name": "Drakonischer MC", "symbol": "DrMC", "longitude": float(draconic_angles["MC"]["longitude"]), "speed": 0.0},
    ]
    draconic_cross = calculate_cross_aspects(
        outer_points=dr_targets,
        inner_points=trop_targets,
        profile="synastry",
        include_minor=False,
        max_orb_override=4.5,
    )

    # 2. Heliozentrisches Chart (Sonne im Zentrum -> Erde als Planet sichtbar)
    helio_flags = swe.FLG_SWIEPH | swe.FLG_HELCTR | swe.FLG_SPEED
    geo_by_key = {p["key"]: p for p in tropical["planets"]}
    helio_planets: list[dict[str, Any]] = []
    for key, name, sym, swe_id in HELIO_BODIES:
        vals, ret_flag = swe.calc_ut(float(jd_ut), swe_id, helio_flags)
        if not (ret_flag & swe.FLG_HELCTR):
            raise RuntimeError(f"Heliozentrischer Modus fehlgeschlagen für {name}.")
        h_lon = float(vals[0]) % 360.0
        h_lat = float(vals[1])
        h_dist = float(vals[2])
        h_spd = float(vals[3])
        zod = format_zodiac_position(h_lon)

        if key == "earth":
            geo_ref = f"Gegenüber Trop. Sonne ({geo_by_key['sun']['formatted']})"
            geo_shift = round(angular_distance(h_lon, float(geo_by_key["sun"]["longitude"])), 3)
        else:
            gp = geo_by_key.get(key)
            geo_ref = gp["formatted"] if gp else "—"
            geo_shift = round(angular_distance(h_lon, float(gp["longitude"])), 2) if gp else 0.0

        helio_planets.append(
            {
                "key": key,
                "name": name,
                "symbol": sym,
                "latitude_ecl": round(h_lat, 5),
                "distance_au": round(h_dist, 5),
                "speed": round(h_spd, 6),
                "is_retrograde": h_spd < 0.0,
                "geo_comparison": geo_ref,
                "geo_helio_diff_deg": geo_shift,
                **zod,
            }
        )

    helio_asp = calculate_aspects(helio_planets, profile="western", include_minor=False)

    return {
        "system": "draconic_helio",
        "system_name": "Drakonische & Heliozentrische Astrologie",
        "house_system": tropical["house_system"],
        "house_system_name": tropical["house_system_name"],
        "true_node_longitude": round(true_node_lon, 6),
        "true_node_formatted": format_zodiac_position(true_node_lon)["formatted"],
        "tropical_chart": tropical,
        "draconic": {
            "angles": draconic_angles,
            "houses": draconic_houses,
            "planets": draconic_planets,
            "elements": _element_distribution(draconic_planets),
            "tropical_elements": _element_distribution(tropical["planets"]),
            "draconic_to_tropical_aspects": draconic_cross["aspects"][:25],
        },
        "heliocentric": {
            "planets": helio_planets,
            "elements": _element_distribution(helio_planets),
            "aspects": helio_asp["aspects"],
            "patterns": helio_asp["patterns"],
        },
    }
