"""Hamburger Schule / Uranische Astrologie (8 Transneptuner, Halbsummen, Planetenbilder & 6 Häusersysteme)."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import signed_angle_diff
from src.calculator import format_zodiac_position
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_all_ephemeris_files

TNP_SPECS: tuple[tuple[str, int, str, str, str], ...] = (
    ("cupido", swe.CUPIDO, "Cupido", "Cu", "Familie, Kunst, Gemeinschaft & Gesellschaft"),
    ("hades", swe.HADES, "Hades", "Ha", "Tiefe, Vergangenheit, Mangel, Geheimnis & Heilung"),
    ("zeus", swe.ZEUS, "Zeus", "Ze", "Schöpferkraft, Zielstrebigkeit, Feuer & Führung"),
    ("kronos", swe.KRONOS, "Kronos", "Kr", "Autorität, Meisterschaft, Höhe & Verantwortung"),
    ("apollon", swe.APOLLON, "Apollon", "Ap", "Weite, Erfolg, Wissenschaft, Handel & Fülle"),
    ("admetos", swe.ADMETOS, "Admetos", "Ad", "Tiefe Verwurzelung, Konzentration, Verdichtung & Substanz"),
    ("vulkanus", swe.VULKANUS, "Vulkanus", "Vu", "Urgewalt, enorme Energie, Einfluss & Durchschlagskraft"),
    ("poseidon", swe.POSEIDON, "Poseidon", "Po", "Geist, Erkenntnis, Wahrheit, Ideal & Medien"),
)

BASE_PLANETS: tuple[tuple[str, int, str, str], ...] = (
    ("sun", swe.SUN, "Sonne", "☉"),
    ("moon", swe.MOON, "Mond", "☽"),
    ("mercury", swe.MERCURY, "Merkur", "☿"),
    ("venus", swe.VENUS, "Venus", "♀"),
    ("mars", swe.MARS, "Mars", "♂"),
    ("jupiter", swe.JUPITER, "Jupiter", "♃"),
    ("saturn", swe.SATURN, "Saturn", "♄"),
    ("uranus", swe.URANUS, "Uranus", "♅"),
    ("neptune", swe.NEPTUNE, "Neptun", "♆"),
    ("pluto", swe.PLUTO, "Pluto", "♇"),
    ("north_node", swe.TRUE_NODE, "Mondknoten", "☊"),
)

AXIS_FOCUS_KEYS = {"mc", "ac", "sun", "moon", "aries_point", "north_node"}
ALLOWED_MODULI = (360.0, 90.0, 22.5)


def _cyclic_dist(a: float, b: float, modulus: float) -> float:
    d = abs((a - b) % modulus)
    return min(d, modulus - d)


def _midpoint_lon(lon_a: float, lon_b: float) -> float:
    return (float(lon_a) + signed_angle_diff(lon_b, lon_a) * 0.5) % 360.0


def _build_equal_houses(start_lon: float, label: str, description: str, factors: list[dict[str, Any]]) -> dict[str, Any]:
    start = float(start_lon) % 360.0
    houses: list[dict[str, Any]] = []
    for h_num in range(1, 13):
        cusp = (start + (h_num - 1) * 30.0) % 360.0
        zod = format_zodiac_position(cusp)
        members = [
            f"{f['symbol']} {f['name']}"
            for f in factors
            if int(((f["longitude"] - start) % 360.0) // 30.0) + 1 == h_num
        ]
        houses.append(
            {
                "house": h_num,
                "cusp_formatted": zod["formatted"],
                "cusp_longitude": zod["longitude"],
                "factors": members,
            }
        )
    return {
        "name": label,
        "description": description,
        "start_position": format_zodiac_position(start)["formatted"],
        "houses": houses,
    }


def calculate_uranian(
    jd_ut: float,
    latitude: float,
    longitude: float,
    dial_modulus: float = 90.0,
    orb: float = 1.0,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das Uranische Horoskop (8 TNPs via seorbel.txt, Halbsummen, Planetenbilder & 6 Häusersysteme)."""
    resolved = ensure_all_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))

    modulus = float(dial_modulus)
    if modulus not in ALLOWED_MODULI:
        raise ValueError(f"Ungültiger Scheiben-Teiler {dial_modulus}. Erlaubt: 360, 90 oder 22.5.")
    max_orb = max(0.25, min(2.5, float(orb)))

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), b"P")
    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0

    factors: list[dict[str, Any]] = [
        {
            "key": "aries_point",
            "name": "Widderpunkt (Weltachse)",
            "symbol": "♈0",
            "group": "Achse",
            "speed": 0.0,
            "is_retrograde": False,
            **format_zodiac_position(0.0),
            "dial_deg": 0.0,
            "theme": "Öffentlichkeit, Allgemeinheit & Weltbühne",
        },
        {
            "key": "mc",
            "name": "Medium Coeli (MC)",
            "symbol": "MC",
            "group": "Achse",
            "speed": 0.0,
            "is_retrograde": False,
            **format_zodiac_position(mc_lon),
            "dial_deg": round(mc_lon % modulus, 4),
            "theme": "Ich-Kern, Ziel, Berufung & Augenblick",
        },
        {
            "key": "ac",
            "name": "Aszendent (AC)",
            "symbol": "AC",
            "group": "Achse",
            "speed": 0.0,
            "is_retrograde": False,
            **format_zodiac_position(ac_lon),
            "dial_deg": round(ac_lon % modulus, 4),
            "theme": "Umwelt, Begegnung & Ort",
        },
    ]

    for key, swe_id, name_de, sym in BASE_PLANETS:
        vals, _ = swe.calc_ut(jd_ut, swe_id, flags)
        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        factors.append(
            {
                "key": key,
                "name": name_de,
                "symbol": sym,
                "group": "Planet",
                "speed": round(speed, 6),
                "is_retrograde": speed < 0.0,
                **format_zodiac_position(lon),
                "dial_deg": round(lon % modulus, 4),
                "theme": "",
            }
        )

    transneptunians: list[dict[str, Any]] = []
    for key, swe_id, name_de, sym, theme in TNP_SPECS:
        vals, _ = swe.calc_ut(jd_ut, swe_id, flags)
        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        entry = {
            "key": key,
            "name": name_de,
            "symbol": sym,
            "group": "Transneptuner (TNP)",
            "speed": round(speed, 6),
            "is_retrograde": speed < 0.0,
            **format_zodiac_position(lon),
            "dial_deg": round(lon % modulus, 4),
            "theme": theme,
        }
        factors.append(entry)
        transneptunians.append(entry)

    # Halbsummen-Matrix & Treffer C = A / B (A + B = 2C mod M)
    pairs: list[tuple[dict[str, Any], dict[str, Any], float, float]] = []
    for fa, fb in combinations(factors, 2):
        mid360 = _midpoint_lon(fa["longitude"], fb["longitude"])
        pairs.append((fa, fb, mid360, mid360 % modulus))

    midpoint_hits: list[dict[str, Any]] = []
    for fa, fb, mid360, mid_dial in pairs:
        for fc in factors:
            if fc["key"] in (fa["key"], fb["key"]):
                continue
            d = _cyclic_dist(fc["dial_deg"], mid_dial, modulus)
            if d <= max_orb:
                midpoint_hits.append(
                    {
                        "axis_key": fc["key"],
                        "axis_name": fc["name"],
                        "axis_symbol": fc["symbol"],
                        "a_key": fa["key"],
                        "a_symbol": fa["symbol"],
                        "a_name": fa["name"],
                        "b_key": fb["key"],
                        "b_symbol": fb["symbol"],
                        "b_name": fb["name"],
                        "formula": f"{fc['symbol']} = {fa['symbol']}/{fb['symbol']}",
                        "midpoint_formatted": format_zodiac_position(mid360)["formatted"],
                        "orb": round(d, 3),
                        "priority": 0 if fc["key"] in AXIS_FOCUS_KEYS else 1,
                    }
                )
    midpoint_hits.sort(key=lambda x: (x["priority"], x["orb"]))

    # Symmetrische Planetenbilder A + B = C + D auf Kernachsen
    planetary_pictures: list[dict[str, Any]] = []
    seen_pics: set[tuple[str, str]] = set()
    focus_pairs = [p for p in pairs if p[0]["key"] in AXIS_FOCUS_KEYS or p[1]["key"] in AXIS_FOCUS_KEYS]
    for p1, p2 in combinations(focus_pairs, 2):
        k1 = {p1[0]["key"], p1[1]["key"]}
        k2 = {p2[0]["key"], p2[1]["key"]}
        if k1 & k2:
            continue
        d = _cyclic_dist(p1[3], p2[3], modulus)
        if d <= max_orb:
            left = f"{p1[0]['symbol']}+{p1[1]['symbol']}"
            right = f"{p2[0]['symbol']}+{p2[1]['symbol']}"
            sig = tuple(sorted((left, right)))
            if sig in seen_pics:
                continue
            seen_pics.add(sig)
            planetary_pictures.append(
                {
                    "equation": f"{left} = {right}",
                    "left_names": f"{p1[0]['name']} + {p1[1]['name']}",
                    "right_names": f"{p2[0]['name']} + {p2[1]['name']}",
                    "orb": round(d, 3),
                }
            )
    planetary_pictures.sort(key=lambda x: x["orb"])

    by_key = {f["key"]: f for f in factors}
    six_house_systems = [
        _build_equal_houses(0.0, "Erdhäuser (ab 0° Widder)", "Kollektives Umfeld & Erdbezug", factors),
        _build_equal_houses((mc_lon + 90.0) % 360.0, "Meridianhäuser (MC = H10)", "Individuelle Seele & Lebensweg", factors),
        _build_equal_houses(by_key["sun"]["longitude"], "Sonnenhäuser (ab Sonne)", "Körperliche Vitalität & Jahr", factors),
        _build_equal_houses(by_key["moon"]["longitude"], "Mondhäuser (ab Mond)", "Gefühlswelt, Volk & Stunde", factors),
        _build_equal_houses(by_key["north_node"]["longitude"], "Mondknotenhäuser (ab ☊)", "Verbindungen & Kontakte", factors),
        _build_equal_houses(ac_lon, "Aszendentenhäuser (ab AC)", "Begegnungen & Mitmenschen", factors),
    ]

    return {
        "ephemeris_source": "Swiss Ephemeris (NASA JPL + seorbel.txt Transneptuner)",
        "dial_modulus": modulus,
        "orb": max_orb,
        "factors": factors,
        "transneptunians": transneptunians,
        "midpoint_hits": midpoint_hits[:45],
        "planetary_pictures": planetary_pictures[:25],
        "six_house_systems": six_house_systems,
        "angles": {
            "AC": format_zodiac_position(ac_lon),
            "MC": format_zodiac_position(mc_lon),
            "Widderpunkt": format_zodiac_position(0.0),
        },
    }
