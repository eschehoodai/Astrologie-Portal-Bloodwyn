"""Profi-Engine: Astrokartographie (MC/IC/AC/DC-Planetenlinien), Parans & Relokations-Check."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import DEFAULT_SWE_FLAGS, calc_equatorial_coords, signed_angle_diff
from src.calculator import DEFAULT_EPHE_DIR, calculate_chart

WORLD_MAP_PATH = Path(__file__).resolve().parent.parent / "data" / "world_map_simplified.json"

ACG_BODIES: tuple[tuple[str, str, str, int, str], ...] = (
    ("sun", "Sonne", "☉", swe.SUN, "#c98b2e"),
    ("moon", "Mond", "☽", swe.MOON, "#6f8db8"),
    ("mercury", "Merkur", "☿", swe.MERCURY, "#3f8f8b"),
    ("venus", "Venus", "♀", swe.VENUS, "#c45b82"),
    ("mars", "Mars", "♂", swe.MARS, "#c4473b"),
    ("jupiter", "Jupiter", "♃", swe.JUPITER, "#7a5ec7"),
    ("saturn", "Saturn", "♄", swe.SATURN, "#5f6473"),
    ("uranus", "Uranus", "♅", swe.URANUS, "#2d8eb5"),
    ("neptune", "Neptun", "♆", swe.NEPTUNE, "#4a6bc4"),
    ("pluto", "Pluto", "♇", swe.PLUTO, "#8b3d5c"),
    ("chiron", "Chiron", "⚷", swe.CHIRON, "#7e8a4b"),
)

LINE_MEANINGS: dict[str, dict[str, str]] = {
    "sun": {
        "MC": "Sichtbarkeit, Karriere-Durchbruch, Anerkennung und klare Führungskraft.",
        "IC": "Starkes Gefühl von Heimat, innerer Wärme und Familienmittelpunkt.",
        "AC": "Vitalität, Selbstvertrauen und strahlende persönliche Präsenz.",
        "DC": "Kraftvolle Partnerschaften und Begegnungen, die dich ins Licht stellen.",
    },
    "moon": {
        "MC": "Öffentliche Resonanz, Empathie im Beruf und starke intuitive Wahrnehmung.",
        "IC": "Tiefes seelisches Ankommen, Nestbau und emotionale Geborgenheit.",
        "AC": "Feinfühligkeit, Offenheit und intensives emotionales Erleben.",
        "DC": "Fürsorgliche, seelisch nahe Beziehungen und tiefe Verbundenheit.",
    },
    "mercury": {
        "MC": "Erfolg durch Kommunikation, Schreiben, Handel, Lehre und Netzwerke.",
        "IC": "Geistig anregendes Zuhause, Lernen und lebhafter Familiendialog.",
        "AC": "Wachheit, Neugier, Beweglichkeit und flinke Kontakte.",
        "DC": "Inspirierender Austausch mit klugen Partnern und Gesprächspartnern.",
    },
    "venus": {
        "MC": "Beliebtheit, Charme im Beruf, Ästhetik, Kunst und harmonische Erfolge.",
        "IC": "Schönes, friedvolles Zuhause, Genuss und liebevolle Atmosphäre.",
        "AC": "Anziehungskraft, Leichtigkeit, Wohlgefühl und künstlerische Ausstrahlung.",
        "DC": "Klassische Liebes- und Begegnungslinie für harmonische Partnerschaften.",
    },
    "mars": {
        "MC": "Hoher Ehrgeiz, Pioniergeist, Durchsetzungskraft und dynamische Karriere.",
        "IC": "Lebhaftes, aktives Umfeld; fordert bewussten Umgang mit innerer Unruhe.",
        "AC": "Mut, Energie, Tatendrang und direkte körperliche Präsenz.",
        "DC": "Leidenschaftliche, direkte und manchmal spannungsgeladene Begegnungen.",
    },
    "jupiter": {
        "MC": "Klassische Glücks-, Expansions- und Erfolgs-Linie für Berufung & Aufstieg.",
        "IC": "Großzügiges Lebensgefühl, innerer Reichtum und weiter Familienhorizont.",
        "AC": "Optimismus, Wachstum, glückliche Fügungen und persönliche Entfaltung.",
        "DC": "Bereichernde Beziehungen, Mentoren und großzügige Zusammenarbeit.",
    },
    "saturn": {
        "MC": "Langfristiger Aufbau, Meisterschaft, Verantwortung und nachhaltige Autorität.",
        "IC": "Feste Wurzeln, Ernsthaftigkeit und Prüfung der eigenen Lebensbasis.",
        "AC": "Disziplin, Reife, Klarheit und konzentrierte Selbstformung.",
        "DC": "Verbindliche, ernste Partnerschaften mit hohem Anspruch an Treue.",
    },
    "uranus": {
        "MC": "Unkonventionelle Karriere, Innovation, Freiheit und plötzliche Wendungen.",
        "IC": "Ungewöhnlicher Lebensstil, geistige Unabhängigkeit, wenig Routine.",
        "AC": "Originalität, Erwachen, Befreiung und überraschende Impulse.",
        "DC": "Elektrisierende, freie und inspirierend andersartige Begegnungen.",
    },
    "neptune": {
        "MC": "Kreativität, Spiritualität, Heilung, Film/Musik — klare Grenzen wichtig.",
        "IC": "Traumhafte, inspirierte Rückzugsoase mit hoher Intuition.",
        "AC": "Feine Antennen, Fantasie, Mitgefühl und künstlerische Durchlässigkeit.",
        "DC": "Romantisch-idealistische Begegnungen und tiefe seelische Sehnsucht.",
    },
    "pluto": {
        "MC": "Tiefgreifende Berufungs-Transformation, Einfluss und radikale Erneuerung.",
        "IC": "Intensive Innenschau, Wandlung familiärer Muster und tiefes Fundament.",
        "AC": "Enorme innere Kraft, Magnetismus und tiefgehende Selbstwandlung.",
        "DC": "Schicksalhafte, transformierende und extrem intensive Begegnungen.",
    },
    "chiron": {
        "MC": "Heiler- und Mentoren-Berufung: eigene Erfahrung wird zur Stärke für andere.",
        "IC": "Tiefe Aussöhnung mit Herkunft und inneren Verwundungen.",
        "AC": "Authentizität, Weisheit und heilsame Selbsterkenntnis.",
        "DC": "Heilsame Begegnungen, die alte Beziehungsmuster lösen können.",
    },
}

_WORLD_MAP_CACHE: list[dict[str, Any]] | None = None


def _load_world_map() -> list[dict[str, Any]]:
    global _WORLD_MAP_CACHE
    if _WORLD_MAP_CACHE is None and WORLD_MAP_PATH.exists():
        _WORLD_MAP_CACHE = json.loads(WORLD_MAP_PATH.read_text(encoding="utf-8"))
    return _WORLD_MAP_CACHE or []


def _norm_lon180(lon: float) -> float:
    return ((float(lon) + 180.0) % 360.0) - 180.0


def _split_antimeridian(points: list[list[float]]) -> list[list[list[float]]]:
    """Teilt eine [lon, lat]-Kurve an ±180°-Sprüngen sauber in einzelne SVG-Segmente."""
    if not points:
        return []
    segments: list[list[list[float]]] = [[points[0]]]
    for pt in points[1:]:
        prev = segments[-1][-1]
        if abs(pt[0] - prev[0]) > 150.0:
            segments.append([pt])
        else:
            segments[-1].append(pt)
    return [seg for seg in segments if len(seg) >= 2]


def _planet_angle_lons_at_lat(ra_deg: float, decl_deg: float, gmst_deg: float, lat_deg: float) -> dict[str, float | None]:
    lon_mc = _norm_lon180(ra_deg - gmst_deg)
    lon_ic = _norm_lon180(lon_mc + 180.0)
    cos_h = -math.tan(math.radians(lat_deg)) * math.tan(math.radians(decl_deg))
    if -1.0 <= cos_h <= 1.0:
        h_deg = math.degrees(math.acos(cos_h))
        lon_ac: float | None = _norm_lon180(ra_deg - h_deg - gmst_deg)
        lon_dc: float | None = _norm_lon180(ra_deg + h_deg - gmst_deg)
    else:
        lon_ac = None
        lon_dc = None
    return {"MC": lon_mc, "IC": lon_ic, "AC": lon_ac, "DC": lon_dc}


def _find_parans(
    body_eqs: list[dict[str, Any]],
    gmst_deg: float,
    focus_lat: float,
) -> list[dict[str, Any]]:
    """Erkennt Breitengrad-Parans (simultane Winkelkontakte zweier Planeten)."""
    lat_grid = list(range(-58, 60, 2))
    parans: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, str, int]] = set()

    # Vorberechnen aller Winkel-Längen auf dem Breitengrad-Raster
    grid_vals: dict[str, list[dict[str, float | None]]] = {}
    for b in body_eqs:
        grid_vals[b["key"]] = [
            _planet_angle_lons_at_lat(b["ra_deg"], b["decl_deg"], gmst_deg, lat) for lat in lat_grid
        ]

    n = len(body_eqs)
    for i in range(n):
        ba = body_eqs[i]
        for j in range(i + 1, n):
            bb = body_eqs[j]
            # Wir prüfen typische Kreuz-Parans (MC/IC x AC/DC sowie AC/DC x AC/DC)
            for ang_a in ("MC", "IC", "AC", "DC"):
                for ang_b in ("MC", "IC", "AC", "DC"):
                    if ang_a in ("MC", "IC") and ang_b in ("MC", "IC"):
                        continue  # Parallele Meridiane schneiden sich nicht breitenabhängig
                    prev_diff: float | None = None
                    for idx, lat in enumerate(lat_grid):
                        la = grid_vals[ba["key"]][idx][ang_a]
                        lb = grid_vals[bb["key"]][idx][ang_b]
                        if la is None or lb is None:
                            prev_diff = None
                            continue
                        cur_diff = signed_angle_diff(la, lb)
                        if (
                            prev_diff is not None
                            and abs(prev_diff) < 35.0
                            and abs(cur_diff) < 35.0
                            and ((prev_diff <= 0.0 <= cur_diff) or (cur_diff <= 0.0 <= prev_diff))
                        ):
                            frac = abs(prev_diff) / max(1e-6, abs(prev_diff) + abs(cur_diff))
                            hit_lat = round(lat_grid[idx - 1] + 2.0 * frac, 2)
                            sig = (ba["key"], bb["key"], ang_a, ang_b, int(round(hit_lat)))
                            if sig not in seen:
                                seen.add(sig)
                                dist_focus = abs(hit_lat - focus_lat)
                                parans.append(
                                    {
                                        "planet_a_key": ba["key"],
                                        "planet_a_name": ba["name"],
                                        "planet_a_symbol": ba["symbol"],
                                        "angle_a": ang_a,
                                        "planet_b_key": bb["key"],
                                        "planet_b_name": bb["name"],
                                        "planet_b_symbol": bb["symbol"],
                                        "angle_b": ang_b,
                                        "latitude": hit_lat,
                                        "hemisphere": "Nord" if hit_lat >= 0 else "Süd",
                                        "distance_to_focus_lat": round(dist_focus, 2),
                                        "near_focus": dist_focus <= 2.5,
                                        "label": f"{ba['name']} ({ang_a}) × {bb['name']} ({ang_b})",
                                    }
                                )
                        prev_diff = cur_diff

    parans.sort(key=lambda p: (p["distance_to_focus_lat"], abs(p["latitude"])))
    return parans[:24]


def calculate_astrocartography(
    jd_ut: float,
    natal_lat: float,
    natal_lon: float,
    relocation_lat: float | None = None,
    relocation_lon: float | None = None,
    relocation_name: str | None = None,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet globale MC/IC/AC/DC-Planetenlinien, Breitengrad-Parans & Relokations-Check."""
    # Ephemeridenpfad über calculate_chart absichern
    target_lat = float(relocation_lat) if relocation_lat is not None else float(natal_lat)
    target_lon = float(relocation_lon) if relocation_lon is not None else float(natal_lon)
    is_relocated = relocation_lat is not None and relocation_lon is not None

    relocated_chart = calculate_chart(
        jd_ut=jd_ut,
        latitude=target_lat,
        longitude=target_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    natal_chart = (
        calculate_chart(
            jd_ut=jd_ut,
            latitude=float(natal_lat),
            longitude=float(natal_lon),
            house_system=house_system,
            ephe_path=ephe_path,
            include_chiron=False,
            include_pholus=False,
            include_lilith=False,
            include_aspects=False,
        )
        if is_relocated
        else relocated_chart
    )

    gmst_hours = float(swe.sidtime(float(jd_ut)))
    gmst_deg = (gmst_hours * 15.0) % 360.0
    lat_samples = list(range(-62, 64, 2))

    body_eqs: list[dict[str, Any]] = []
    lines_out: list[dict[str, Any]] = []
    nearby_lines: list[dict[str, Any]] = []

    cos_target_lat = max(0.15, math.cos(math.radians(target_lat)))

    for key, name, sym, swe_id, color in ACG_BODIES:
        eq = calc_equatorial_coords(jd_ut, swe_id, DEFAULT_SWE_FLAGS)
        ra = float(eq["ra_deg"])
        decl = float(eq["decl_deg"])
        body_eqs.append(
            {
                "key": key,
                "name": name,
                "symbol": sym,
                "color": color,
                "ra_deg": ra,
                "decl_deg": decl,
            }
        )

        lon_mc = round(_norm_lon180(ra - gmst_deg), 3)
        lon_ic = round(_norm_lon180(lon_mc + 180.0), 3)

        ac_pts: list[list[float]] = []
        dc_pts: list[list[float]] = []
        for lat in lat_samples:
            angles_here = _planet_angle_lons_at_lat(ra, decl, gmst_deg, lat)
            if angles_here["AC"] is not None:
                ac_pts.append([round(angles_here["AC"], 3), float(lat)])
            if angles_here["DC"] is not None:
                dc_pts.append([round(angles_here["DC"], 3), float(lat)])

        lines_out.append(
            {
                "key": key,
                "name": name,
                "symbol": sym,
                "color": color,
                "ra_deg": round(ra, 3),
                "decl_deg": round(decl, 3),
                "mc_lon": lon_mc,
                "ic_lon": lon_ic,
                "ac_segments": _split_antimeridian(ac_pts),
                "dc_segments": _split_antimeridian(dc_pts),
            }
        )

        # Abstand aller 4 Linien zur Ziel-/Geburtsstadt am Breitengrad target_lat
        target_angles = _planet_angle_lons_at_lat(ra, decl, gmst_deg, target_lat)
        for ang_type in ("MC", "IC", "AC", "DC"):
            ang_lon = target_angles[ang_type]
            if ang_lon is None:
                continue
            dlon = abs(signed_angle_diff(target_lon, ang_lon))
            # Näherungsweise Ost-West-Distanz in km am Ziel-Breitengrad
            km = round(dlon * 111.32 * cos_target_lat)
            if dlon <= 8.0:
                nearby_lines.append(
                    {
                        "planet_key": key,
                        "planet_name": name,
                        "planet_symbol": sym,
                        "color": color,
                        "angle": ang_type,
                        "line_label": f"{name} · {ang_type}",
                        "distance_deg": round(dlon, 2),
                        "distance_km": km,
                        "intensity": "Sehr stark" if dlon <= 2.0 else ("Stark" if dlon <= 4.5 else "Spürbar"),
                        "meaning": LINE_MEANINGS.get(key, {}).get(ang_type, ""),
                    }
                )

    nearby_lines.sort(key=lambda x: x["distance_deg"])
    parans = _find_parans(body_eqs, gmst_deg, target_lat)

    return {
        "system": "astrocartography",
        "system_name": "Astrokartographie & Parans",
        "jd_ut": round(float(jd_ut), 6),
        "gmst_hours": round(gmst_hours, 5),
        "gmst_deg": round(gmst_deg, 4),
        "natal_location": {"latitude": round(float(natal_lat), 4), "longitude": round(float(natal_lon), 4)},
        "focus_location": {
            "is_relocated": is_relocated,
            "name": relocation_name if is_relocated and relocation_name else "Geburtsort",
            "latitude": round(target_lat, 4),
            "longitude": round(target_lon, 4),
        },
        "world_map": _load_world_map(),
        "planetary_lines": lines_out,
        "nearby_lines": nearby_lines[:15],
        "parans": parans,
        "relocation_comparison": {
            "natal_ac": natal_chart["angles"]["AC"]["formatted"],
            "natal_mc": natal_chart["angles"]["MC"]["formatted"],
            "focus_ac": relocated_chart["angles"]["AC"]["formatted"],
            "focus_mc": relocated_chart["angles"]["MC"]["formatted"],
            "focus_planets": [
                {
                    "key": p["key"],
                    "name": p["name"],
                    "symbol": p["symbol"],
                    "formatted": p["formatted"],
                    "house": p["interpretation_house"],
                }
                for p in relocated_chart["planets"]
            ],
        },
    }
