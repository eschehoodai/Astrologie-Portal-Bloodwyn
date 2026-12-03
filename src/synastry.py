"""Profi-Engine: Partnerschaft – Synastrie (Bi-Wheel), Komposit-Horoskop & Davison-Chart."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.aspects import calculate_aspects, calculate_cross_aspects
from src.astro_math import circular_midpoint, jd_to_utc_iso, spherical_geo_midpoint
from src.calculator import (
    DEFAULT_EPHE_DIR,
    assign_house_with_sixth_rule,
    calculate_chart,
    format_zodiac_position,
)

OVERLAY_HOUSE_MEANINGS: dict[int, str] = {
    1: "Starke direkte Ausstrahlung & Identitäts-Spiegelung",
    2: "Gemeinsame Werte, Sicherheit & sinnliche Erdung",
    3: "Lebendiger Austausch, Neugier & geistige Nähe",
    4: "Vertrautheit, Geborgenheit & familiäres Ankommen",
    5: "Romantik, Spiel, Leidenschaft & kreative Freude",
    6: "Alltagstauglichkeit, Unterstützung & praktische Hilfe",
    7: "Klassische Partnerschafts- & Begegnungsachse",
    8: "Magnetismus, emotionale Tiefe & Transformation",
    9: "Gemeinsame Visionen, Reisen & Horizonterweiterung",
    10: "Gegenseitige Förderung von Zielen & Außenwirkung",
    11: "Freundschaftliche Basis, Freiheit & gemeinsame Ideale",
    12: "Subtile seelische Verbindung, Intuition & verborgene Themen",
}

DIMENSION_SPEC: tuple[tuple[str, str, set[str], str], ...] = (
    ("attraction", "Anziehung & Herz", {"sun", "moon", "venus", "mars", "ac"}, "Romantische Resonanz, Wärme und magnetische Chemie."),
    ("communication", "Kommunikation & Geist", {"mercury", "sun", "moon", "jupiter", "uranus"}, "Verständigung, Humor und geistige Wellenlänge."),
    ("stability", "Stabilität & Bindung", {"saturn", "sun", "moon", "venus", "mc"}, "Verlässlichkeit, Langfristigkeit und gemeinsames Fundament."),
    ("growth", "Wachstum & Sinn", {"jupiter", "true_node", "sun", "chiron"}, "Gegenseitige Inspiration, Heilung und Lebensrichtung."),
    ("dynamics", "Dynamik & Reibung", {"mars", "saturn", "uranus", "pluto"}, "Spannungspunkte mit hohem Wachstums- und Klärungspotenzial."),
)


def _chart_points_with_angles(chart: dict[str, Any]) -> list[dict[str, Any]]:
    pts = list(chart["planets"])
    pts.append(
        {
            "key": "ac",
            "name": "Aszendent (AC)",
            "symbol": "AC",
            "longitude": float(chart["angles"]["AC"]["longitude"]),
            "speed": 0.0,
        }
    )
    pts.append(
        {
            "key": "mc",
            "name": "Medium Coeli (MC)",
            "symbol": "MC",
            "longitude": float(chart["angles"]["MC"]["longitude"]),
            "speed": 0.0,
        }
    )
    return pts


def _compute_resonance_dimensions(cross_aspects: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dims: list[dict[str, Any]] = []
    for dim_key, label, keys, desc in DIMENSION_SPEC:
        matched = [a for a in cross_aspects if a["outer_key"] in keys or a["inner_key"] in keys]
        if dim_key == "dynamics":
            tense = [a for a in matched if a["nature"] == "spannend" or a["type"] in ("square", "opposition")]
            raw = sum(a["strength"] * (1.2 if (a["outer_key"] in keys and a["inner_key"] in keys) else 0.7) for a in tense)
            score = min(100, int(round(20 + raw * 0.14)))
            dims.append(
                {
                    "key": dim_key,
                    "label": label,
                    "score": score,
                    "aspect_count": len(tense),
                    "description": desc,
                }
            )
        else:
            harm = 0.0
            chal = 0.0
            for a in matched:
                both = a["outer_key"] in keys and a["inner_key"] in keys
                w = (1.3 if both else 0.65) * (a["strength"] / 100.0)
                if a["nature"] == "harmonisch" or a["type"] == "conjunction":
                    harm += w * 18.0
                elif a["nature"] == "spannend":
                    chal += w * 9.0
                else:
                    harm += w * 8.0
            score = max(18, min(98, int(round(48 + harm - chal * 0.45))))
            dims.append(
                {
                    "key": dim_key,
                    "label": label,
                    "score": score,
                    "aspect_count": len(matched),
                    "description": desc,
                }
            )
    return dims


def _build_house_overlays(planets_from: list[dict[str, Any]], cusps_into: list[float]) -> list[dict[str, Any]]:
    overlays: list[dict[str, Any]] = []
    for p in planets_from:
        if p["key"] in ("pholus", "lilith"):
            continue
        hi = assign_house_with_sixth_rule(float(p["longitude"]), cusps_into)
        hnum = int(hi["interpretation_house"])
        overlays.append(
            {
                "key": p["key"],
                "name": p["name"],
                "symbol": p["symbol"],
                "formatted": p["formatted"],
                "target_house": hnum,
                "theme": OVERLAY_HOUSE_MEANINGS.get(hnum, ""),
            }
        )
    return overlays


def _build_composite_chart(chart_a: dict[str, Any], chart_b: dict[str, Any]) -> dict[str, Any]:
    """Berechnet das Komposit-Horoskop über exakte Kürzeste-Bogen-Halbsummen."""
    by_a = {p["key"]: p for p in chart_a["planets"]}
    by_b = {p["key"]: p for p in chart_b["planets"]}

    comp_ac = circular_midpoint(float(chart_a["angles"]["AC"]["longitude"]), float(chart_b["angles"]["AC"]["longitude"]))
    comp_mc = circular_midpoint(float(chart_a["angles"]["MC"]["longitude"]), float(chart_b["angles"]["MC"]["longitude"]))
    comp_dc = (comp_ac + 180.0) % 360.0
    comp_ic = (comp_mc + 180.0) % 360.0

    # Äquale Häuser ab Komposit-AC (polar-stabil und branchenüblich für Komposits)
    comp_cusps = [(comp_ac + i * 30.0) % 360.0 for i in range(12)]
    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    comp_houses = [
        {"house": i + 1, "axis": axis_labels.get(i + 1), **format_zodiac_position(c)}
        for i, c in enumerate(comp_cusps)
    ]

    comp_planets: list[dict[str, Any]] = []
    for p_a in chart_a["planets"]:
        key = p_a["key"]
        p_b = by_b.get(key)
        if not p_b:
            continue
        mid_lon = circular_midpoint(float(p_a["longitude"]), float(p_b["longitude"]))
        zod = format_zodiac_position(mid_lon)
        hi = assign_house_with_sixth_rule(mid_lon, comp_cusps)
        comp_planets.append(
            {
                "key": key,
                "name": p_a["name"],
                "symbol": p_a["symbol"],
                "speed": 0.0,
                "is_retrograde": False,
                **zod,
                **hi,
            }
        )

    asp = calculate_aspects(comp_planets, profile="western", include_minor=False)
    return {
        "method": "Kürzeste-Bogen-Halbsummen (Midpoint Composite) · Äquale Häuser",
        "angles": {
            "AC": format_zodiac_position(comp_ac),
            "MC": format_zodiac_position(comp_mc),
            "DC": format_zodiac_position(comp_dc),
            "IC": format_zodiac_position(comp_ic),
        },
        "houses": comp_houses,
        "planets": comp_planets,
        "aspects": asp["aspects"],
        "aspect_patterns": asp["patterns"],
    }


def calculate_synastry(
    person_a: dict[str, Any],
    person_b: dict[str, Any],
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Synastrie (Bi-Wheel), Komposit-Horoskop und Davison-Beziehungschart."""
    chart_a = calculate_chart(
        jd_ut=float(person_a["jd_ut"]),
        latitude=float(person_a["latitude"]),
        longitude=float(person_a["longitude"]),
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=True,
        include_aspects=False,
    )
    chart_b = calculate_chart(
        jd_ut=float(person_b["jd_ut"]),
        latitude=float(person_b["latitude"]),
        longitude=float(person_b["longitude"]),
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=True,
        include_aspects=False,
    )

    pts_a = _chart_points_with_angles(chart_a)
    pts_b = _chart_points_with_angles(chart_b)
    # outer = Person B, inner = Person A (passend zum Bi-Wheel: innen A, außen B)
    cross = calculate_cross_aspects(
        outer_points=pts_b,
        inner_points=pts_a,
        profile="synastry",
        include_minor=False,
    )

    cusps_a = [float(h["longitude"]) for h in chart_a["houses"]]
    cusps_b = [float(h["longitude"]) for h in chart_b["houses"]]
    overlays_b_in_a = _build_house_overlays(chart_b["planets"], cusps_a)
    overlays_a_in_b = _build_house_overlays(chart_a["planets"], cusps_b)
    dimensions = _compute_resonance_dimensions(cross["aspects"])

    # Komposit
    composite = _build_composite_chart(chart_a, chart_b)

    # Davison-Beziehungshoroskop (echter Raum-Zeit-Mittelpunkt)
    dav_jd = 0.5 * (float(person_a["jd_ut"]) + float(person_b["jd_ut"]))
    dav_lat, dav_lon = spherical_geo_midpoint(
        float(person_a["latitude"]),
        float(person_a["longitude"]),
        float(person_b["latitude"]),
        float(person_b["longitude"]),
    )
    davison_chart = calculate_chart(
        jd_ut=dav_jd,
        latitude=dav_lat,
        longitude=dav_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=False,
        include_aspects=True,
    )

    return {
        "system": "synastry",
        "system_name": "Partnerschaft: Synastrie, Komposit & Davison",
        "house_system": chart_a["house_system"],
        "house_system_name": chart_a["house_system_name"],
        "person_a": {
            "name": person_a.get("name") or "Person A",
            "utc_iso": person_a.get("utc_iso") or jd_to_utc_iso(float(person_a["jd_ut"])),
            "location": person_a.get("location") or "",
            "sun_sign": next((p["sign"] for p in chart_a["planets"] if p["key"] == "sun"), ""),
            "moon_sign": next((p["sign"] for p in chart_a["planets"] if p["key"] == "moon"), ""),
            "ac_sign": chart_a["angles"]["AC"]["sign"],
        },
        "person_b": {
            "name": person_b.get("name") or "Person B",
            "utc_iso": person_b.get("utc_iso") or jd_to_utc_iso(float(person_b["jd_ut"])),
            "location": person_b.get("location") or "",
            "sun_sign": next((p["sign"] for p in chart_b["planets"] if p["key"] == "sun"), ""),
            "moon_sign": next((p["sign"] for p in chart_b["planets"] if p["key"] == "moon"), ""),
            "ac_sign": chart_b["angles"]["AC"]["sign"],
        },
        "chart_a": chart_a,
        "chart_b": chart_b,
        "synastry": {
            "cross_aspects": cross["aspects"],
            "total_aspects": cross["total_aspects"],
            "counts_by_nature": cross["counts_by_nature"],
            "dimensions": dimensions,
            "overlays_b_in_a": overlays_b_in_a,
            "overlays_a_in_b": overlays_a_in_b,
        },
        "composite": composite,
        "davison": {
            "jd_ut": round(dav_jd, 6),
            "utc_iso": jd_to_utc_iso(dav_jd),
            "latitude": dav_lat,
            "longitude": dav_lon,
            "angles": davison_chart["angles"],
            "houses": davison_chart["houses"],
            "planets": davison_chart["planets"],
            "aspects": davison_chart.get("aspects", [])[:30],
        },
    }
