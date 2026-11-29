"""Karmische & Evolutionäre Astrologie-Engine (Mondknotenachse, Pluto-Polarität, Vertex, Rückläufigkeit)."""

from __future__ import annotations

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
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

MODERN_RULERS: dict[int, tuple[str, str]] = {
    0: ("mars", "Mars"),
    1: ("venus", "Venus"),
    2: ("mercury", "Merkur"),
    3: ("moon", "Mond"),
    4: ("sun", "Sonne"),
    5: ("mercury", "Merkur"),
    6: ("venus", "Venus"),
    7: ("pluto", "Pluto (klassisch: Mars)"),
    8: ("jupiter", "Jupiter"),
    9: ("saturn", "Saturn"),
    10: ("uranus", "Uranus (klassisch: Saturn)"),
    11: ("neptune", "Neptun (klassisch: Jupiter)"),
}

KARMIC_KEYS = {"north_node", "south_node", "pluto", "saturn", "chiron", "lilith", "vertex"}


def calculate_karmic(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: str | bytes = b"P",
    node_type: str = "true",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das karmisch-evolutionäre Horoskop (Wahrer/Mittlerer Knoten, Pluto-Polarität, Vertex, R-Analyse)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))

    hsys = normalize_house_system(house_system)
    node_mode = "mean" if str(node_type).strip().lower() == "mean" else "true"
    node_swe_id = swe.MEAN_NODE if node_mode == "mean" else swe.TRUE_NODE
    node_label = "Mittlerer Mondknoten" if node_mode == "mean" else "Wahrer Mondknoten"

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), hsys)
    cusps = [float(c) % 360.0 for c in cusps_raw[:12]]

    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0
    dc_lon = (ac_lon + 180.0) % 360.0
    ic_lon = (mc_lon + 180.0) % 360.0
    vertex_lon = float(ascmc[3]) % 360.0
    anti_vertex_lon = (vertex_lon + 180.0) % 360.0

    planets: list[dict[str, Any]] = []
    for spec in BODIES:
        swe_id = node_swe_id if spec.key == "true_node" else spec.swe_id
        key = "north_node" if spec.key == "true_node" else spec.key
        name = node_label if spec.key == "true_node" else spec.name_de

        vals, ret_flag = swe.calc_ut(jd_ut, swe_id, flags)
        if not (ret_flag & swe.FLG_SWIEPH):
            raise RuntimeError(f"FLG_SWIEPH nicht aktiv für {name}.")

        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        zod = format_zodiac_position(lon)
        house_info = assign_house_with_sixth_rule(lon, cusps)

        planets.append(
            {
                "key": key,
                "name": name,
                "symbol": spec.symbol,
                "speed": round(speed, 6),
                "is_retrograde": speed < 0.0,
                **zod,
                **house_info,
            }
        )

    by_key = {p["key"]: p for p in planets}
    north_node = by_key["north_node"]

    # Südknoten exakt 180° gegenüber
    south_lon = (float(north_node["longitude"]) + 180.0) % 360.0
    south_zod = format_zodiac_position(south_lon)
    south_house = assign_house_with_sixth_rule(south_lon, cusps)
    south_node = {
        "key": "south_node",
        "name": "Südknoten (Ketu / Herkunft)",
        "symbol": "☋",
        "speed": north_node["speed"],
        "is_retrograde": north_node["is_retrograde"],
        **south_zod,
        **south_house,
    }

    nn_ruler_key, nn_ruler_name = MODERN_RULERS[north_node["sign_index"]]
    sn_ruler_key, sn_ruler_name = MODERN_RULERS[south_node["sign_index"]]
    nn_ruler_pos = by_key.get(nn_ruler_key)
    sn_ruler_pos = by_key.get(sn_ruler_key)

    # Pluto & Pluto-Polaritätspunkt (Jeffrey Wolf Green)
    pluto = by_key["pluto"]
    pluto_pol_lon = (float(pluto["longitude"]) + 180.0) % 360.0
    pluto_polarity = {
        "key": "pluto_polarity",
        "name": "Pluto-Polaritätspunkt (Evolutionsziel)",
        "symbol": "♇*",
        **format_zodiac_position(pluto_pol_lon),
        **assign_house_with_sixth_rule(pluto_pol_lon, cusps),
    }

    # Vertex & Anti-Vertex
    vertex = {
        "key": "vertex",
        "name": "Vertex (Schicksalsachse)",
        "symbol": "Vx",
        "speed": 0.0,
        **format_zodiac_position(vertex_lon),
        **assign_house_with_sixth_rule(vertex_lon, cusps),
    }
    anti_vertex = {
        "key": "anti_vertex",
        "name": "Anti-Vertex",
        "symbol": "AVx",
        **format_zodiac_position(anti_vertex_lon),
        **assign_house_with_sixth_rule(anti_vertex_lon, cusps),
    }

    # Rückläufige Planeten (ohne Mondknoten)
    planetary_only = [p for p in planets if p["key"] != "north_node"]
    retrogrades = [
        {
            "key": p["key"],
            "name": p["name"],
            "symbol": p["symbol"],
            "sign": p["sign"],
            "house": p["interpretation_house"],
            "speed": p["speed"],
            "formatted": p["formatted"],
        }
        for p in planetary_only
        if p["is_retrograde"]
    ]

    # Aspekte mit Südknoten & Vertex erweitern und karmisch filtern
    extended_points = planets + [south_node, vertex]
    asp_all = calculate_aspects(extended_points, profile="western", include_minor=True)
    karmic_aspects = [
        a
        for a in asp_all["aspects"]
        if a["planet_a_key"] in KARMIC_KEYS or a["planet_b_key"] in KARMIC_KEYS
    ]

    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    houses = [
        {"house": idx, "axis": axis_labels.get(idx), **format_zodiac_position(c)}
        for idx, c in enumerate(cusps, start=1)
    ]
    angles = {
        "AC": format_zodiac_position(ac_lon),
        "MC": format_zodiac_position(mc_lon),
        "DC": format_zodiac_position(dc_lon),
        "IC": format_zodiac_position(ic_lon),
        "Vertex": format_zodiac_position(vertex_lon),
        "Anti-Vertex": format_zodiac_position(anti_vertex_lon),
    }

    return {
        "house_system": hsys.decode("ascii"),
        "house_system_name": HOUSE_SYSTEM_NAMES[hsys],
        "ephemeris_source": "Swiss Ephemeris (NASA JPL DE431/DE441) · Karmisch-Evolutionäre Astrologie",
        "node_type": node_mode,
        "node_type_label": node_label,
        "angles": angles,
        "houses": houses,
        "planets": planets,
        "nodal_axis": {
            "north_node": north_node,
            "south_node": south_node,
            "north_ruler": {
                "key": nn_ruler_key,
                "name": nn_ruler_name,
                "position": nn_ruler_pos["formatted"] if nn_ruler_pos else "",
                "house": nn_ruler_pos["interpretation_house"] if nn_ruler_pos else None,
            },
            "south_ruler": {
                "key": sn_ruler_key,
                "name": sn_ruler_name,
                "position": sn_ruler_pos["formatted"] if sn_ruler_pos else "",
                "house": sn_ruler_pos["interpretation_house"] if sn_ruler_pos else None,
            },
        },
        "pluto_evolution": {
            "pluto": pluto,
            "polarity_point": pluto_polarity,
        },
        "karmic_keys": {
            "saturn": by_key["saturn"],
            "chiron": by_key["chiron"],
            "lilith": by_key["lilith"],
            "vertex": vertex,
            "anti_vertex": anti_vertex,
        },
        "retrograde_analysis": {
            "count": len(retrogrades),
            "total_planets": len(planetary_only),
            "ratio_percent": round(len(retrogrades) / max(1, len(planetary_only)) * 100.0, 1),
            "planets": retrogrades,
        },
        "aspects": karmic_aspects,
        "aspect_patterns": asp_all["patterns"],
        "aspect_summary": {
            "profile": "karmic",
            "total": len(karmic_aspects),
            "counts_by_color": asp_all["counts_by_color"],
        },
    }
