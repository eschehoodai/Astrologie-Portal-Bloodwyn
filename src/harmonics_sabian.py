"""Profi-Engine: Harmonische Astrologie (H2–H12 nach John Addey) & 360 Sabische Symbole."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from src.aspects import calculate_aspects
from src.astro_math import angular_distance
from src.calculator import DEFAULT_EPHE_DIR, calculate_chart, format_zodiac_position

SABIAN_PATH = Path(__file__).resolve().parent.parent / "data" / "sabian_symbols.json"

HARMONIC_DESCRIPTIONS: dict[int, tuple[str, str]] = {
    2: ("Dualität & Polarität (H2)", "Spiegelt innere Spannungsachsen, Partnerschafts-Dynamik und Gegensätze, die Integration suchen."),
    3: ("Freude & Kreativer Fluss (H3)", "Trigon-Harmonik: leichte Begabung, Geselligkeit, Gestaltungslust und fließende Inspiration."),
    4: ("Einsatz, Wille & Manifestation (H4)", "Quadrat-Harmonik: Durchsetzung, innere Reibung als Motor, Ausdauer und handfeste Umsetzung."),
    5: ("Stil, Form & Meisterschaft (H5)", "Quintil-Harmonik: originelle Intelligenz, schöpferische Handschrift, Ästhetik und Talent zur Ordnung."),
    6: ("Dienst, Rhythmus & Praxis (H6)", "Sextil-Harmonik: wendiger Geist, alltagstaugliche Kompetenz und soziale Vernetzung."),
    7: ("Intuition, Mystik & Eigenweg (H7)", "Septil-Harmonik: geistige Eingebung, Sehnsucht, Künstlertum und unkonventionelle Tiefe."),
    8: ("Macht, Krisenbewältigung & Struktur (H8)", "Oktil-Harmonik: konzentrierte Entschlossenheit, Durchbruch in Drucksituationen."),
    9: ("Sinn, Freude & Vollendung / Navamsa (H9)", "Novil-Harmonik: innere Weisheit, geistige Reife, Ehe/Berufung und harmonische Synthese."),
    10: ("Verantwortung & Lebenswerk (H10)", "Dezil-Harmonik: strukturierte Karriere, Verwirklichung in der Öffentlichkeit."),
    11: ("Unruhe, Erneuerung & Durchbruch (H11)", "Undezil-Harmonik: schöpferischer Freiheitsdrang und Suche jenseits gewohnter Normen."),
    12: ("Auflösung, Mitgefühl & Ganzheit (H12)", "Duodezil-Harmonik: Aufarbeitung alter Muster, Empathie und universelles Verständnis."),
}

_SABIAN_CACHE: list[dict[str, Any]] | None = None


def load_sabian_symbols() -> list[dict[str, Any]]:
    global _SABIAN_CACHE
    if _SABIAN_CACHE is None:
        raw = json.loads(SABIAN_PATH.read_text(encoding="utf-8"))
        _SABIAN_CACHE = raw["symbols"]
    return _SABIAN_CACHE


def lookup_sabian_symbol(longitude: float) -> dict[str, Any]:
    """Ordnet einer ekliptikalen Länge [0, 360) ihr Sabisches Symbol (aufgerundeter Grad) zu."""
    symbols = load_sabian_symbols()
    lon = float(longitude) % 360.0
    deg_idx = int(math.floor(lon)) % 360
    entry = symbols[deg_idx]
    return {
        "degree_index": deg_idx,
        "sign": entry["sign"],
        "degree_in_sign": entry["degree_in_sign"],
        "label": f"{entry['degree_in_sign']}° {entry['sign']}",
        "title": entry["title"],
        "theme": entry["theme"],
    }


def _harmonic_strength_score(points: list[dict[str, Any]], harmonic_n: int) -> tuple[float, int]:
    """Bewertet die Resonanz einer Harmonischen H_n über enge Konjunktionen (<= 10°) & Oppositionen."""
    n = len(points)
    total_score = 0.0
    tight_conj = 0
    transformed = [((float(p["longitude"]) * harmonic_n) % 360.0) for p in points]
    for i in range(n):
        for j in range(i + 1, n):
            d = angular_distance(transformed[i], transformed[j])
            if d <= 12.0:
                total_score += (12.0 - d) * 1.6
                if d <= 6.0:
                    tight_conj += 1
            elif abs(d - 180.0) <= 8.0:
                total_score += (8.0 - abs(d - 180.0)) * 0.7
    return round(total_score, 1), tight_conj


def calculate_harmonics_sabian(
    jd_ut: float,
    latitude: float,
    longitude: float,
    harmonic: int = 5,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Harmonisches Horoskop (H2–H12), H2–H12-Stärkeranking & Sabische Symbole."""
    h_num = max(2, min(12, int(harmonic)))
    natal = calculate_chart(
        jd_ut=jd_ut,
        latitude=latitude,
        longitude=longitude,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )

    core_planets = [p for p in natal["planets"] if p["key"] in ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto", "true_node", "chiron")]

    # Harmonische Transformation des gewählten H_n
    harmonic_planets: list[dict[str, Any]] = []
    for p in core_planets:
        h_lon = (float(p["longitude"]) * h_num) % 360.0
        zod = format_zodiac_position(h_lon)
        harmonic_planets.append(
            {
                "key": p["key"],
                "name": p["name"],
                "symbol": p["symbol"],
                "natal_formatted": p["formatted"],
                "speed": float(p["speed"]) * h_num,
                "is_retrograde": p["is_retrograde"],
                **zod,
            }
        )

    harmonic_aspects = calculate_aspects(harmonic_planets, profile="western", include_minor=False)
    conjunctions = [a for a in harmonic_aspects["aspects"] if a["type"] == "conjunction"]

    # Dominanz-Analyse über alle Harmonischen H2..H12
    spectrum_pts = [p for p in core_planets if p["key"] != "chiron"]
    ranking: list[dict[str, Any]] = []
    for n in range(2, 13):
        sc, conj_cnt = _harmonic_strength_score(spectrum_pts, n)
        title, desc = HARMONIC_DESCRIPTIONS[n]
        ranking.append(
            {
                "harmonic": n,
                "code": f"H{n}",
                "title": title,
                "description": desc,
                "score": sc,
                "tight_conjunctions": conj_cnt,
            }
        )
    max_sc = max((r["score"] for r in ranking), default=1.0) or 1.0
    for r in ranking:
        r["percent"] = min(100, int(round((r["score"] / max_sc) * 100.0)))
    ranking_sorted = sorted(ranking, key=lambda r: (-r["score"], r["harmonic"]))

    # Sabische Symbole für alle Schlüsselfaktoren inkl. AC und MC
    sabian_factors: list[dict[str, Any]] = [
        {
            "factor_key": "ac",
            "factor_name": "Aszendent (AC)",
            "symbol": "AC",
            "formatted": natal["angles"]["AC"]["formatted"],
            "sabian": lookup_sabian_symbol(float(natal["angles"]["AC"]["longitude"])),
        },
        {
            "factor_key": "mc",
            "factor_name": "Medium Coeli (MC)",
            "symbol": "MC",
            "formatted": natal["angles"]["MC"]["formatted"],
            "sabian": lookup_sabian_symbol(float(natal["angles"]["MC"]["longitude"])),
        },
    ]
    for p in core_planets:
        sabian_factors.append(
            {
                "factor_key": p["key"],
                "factor_name": p["name"],
                "symbol": p["symbol"],
                "formatted": p["formatted"],
                "sabian": lookup_sabian_symbol(float(p["longitude"])),
            }
        )

    h_title, h_desc = HARMONIC_DESCRIPTIONS[h_num]
    return {
        "system": "harmonics_sabian",
        "system_name": f"Harmonische ({f'H{h_num}'}) & Sabische Symbole",
        "selected_harmonic": h_num,
        "selected_code": f"H{h_num}",
        "selected_title": h_title,
        "selected_description": h_desc,
        "harmonic_planets": harmonic_planets,
        "harmonic_aspects": harmonic_aspects["aspects"][:25],
        "harmonic_conjunctions": conjunctions,
        "harmonic_ranking": ranking,
        "dominant_harmonics": ranking_sorted[:3],
        "sabian_symbols": sabian_factors,
    }
