"""Psychologische Astrologie-Engine (Elemente, Modalitäten, Hemisphären & C.G.-Jung-Archetypen)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.aspects import calculate_aspects
from src.calculator import calculate_chart
from src.ephemeris_setup import DEFAULT_EPHE_DIR

SIGN_MODALITIES: tuple[str, ...] = (
    "Kardinal", "Fix", "Veränderlich",
    "Kardinal", "Fix", "Veränderlich",
    "Kardinal", "Fix", "Veränderlich",
    "Kardinal", "Fix", "Veränderlich",
)

FOCUS_TOPICS: dict[str, dict[str, Any]] = {
    "gesamt": {"label": "Ganzheitliches Persönlichkeitsprofil", "houses": [1, 4, 7, 10]},
    "beruf": {"label": "Berufung, Sinn & Selbstverwirklichung", "houses": [2, 6, 10]},
    "beziehung": {"label": "Beziehung, Bindung & Projektion", "houses": [5, 7, 8, 11]},
    "schattenarbeit": {"label": "Schattenarbeit, Tiefenpsychologie & Heilung", "houses": [4, 8, 12]},
}


def calculate_psychological(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: str | bytes = b"P",
    focus_topic: str = "gesamt",
    include_chiron: bool = True,
    include_pholus: bool = True,
    include_lilith: bool = True,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet psychologische Strukturmerkmale (Balance, Hemisphären, Archetypen & Aspektfiguren)."""
    chart = calculate_chart(
        jd_ut=jd_ut,
        latitude=latitude,
        longitude=longitude,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=include_chiron,
        include_pholus=include_pholus,
        include_lilith=include_lilith,
        include_aspects=True,
        aspect_profile="psychological",
    )

    planets = chart["planets"]
    total = max(1, len(planets))

    # 1. Elemente & Modalitäten
    el_counts = {"Feuer": 0, "Erde": 0, "Luft": 0, "Wasser": 0}
    mod_counts = {"Kardinal": 0, "Fix": 0, "Veränderlich": 0}
    for p in planets:
        el_counts[p["element"]] = el_counts.get(p["element"], 0) + 1
        mod = SIGN_MODALITIES[p["sign_index"] % 12]
        mod_counts[mod] += 1

    max_el = max(el_counts.values())
    min_el = min(el_counts.values())
    dominant_elements = [k for k, v in el_counts.items() if v == max_el]
    inferior_elements = [k for k, v in el_counts.items() if v == min_el]

    max_mod = max(mod_counts.values())
    dominant_modalities = [k for k, v in mod_counts.items() if v == max_mod]

    # 2. Hemisphären & Quadranten (nach geometrischen Häusern)
    east_houses = {10, 11, 12, 1, 2, 3}
    south_houses = {7, 8, 9, 10, 11, 12}
    hemi = {"ost": 0, "west": 0, "sued": 0, "nord": 0}
    quadrants = {
        "Q1 (Ich & Anlage, H1–3)": 0,
        "Q2 (Seele & Schöpfung, H4–6)": 0,
        "Q3 (Du & Begegnung, H7–9)": 0,
        "Q4 (Welt & Berufung, H10–12)": 0,
    }
    for p in planets:
        h = int(p["geometric_house"])
        if h in east_houses:
            hemi["ost"] += 1
        else:
            hemi["west"] += 1
        if h in south_houses:
            hemi["sued"] += 1
        else:
            hemi["nord"] += 1
        if 1 <= h <= 3:
            quadrants["Q1 (Ich & Anlage, H1–3)"] += 1
        elif 4 <= h <= 6:
            quadrants["Q2 (Seele & Schöpfung, H4–6)"] += 1
        elif 7 <= h <= 9:
            quadrants["Q3 (Du & Begegnung, H7–9)"] += 1
        else:
            quadrants["Q4 (Welt & Berufung, H10–12)"] += 1

    if hemi["ost"] > hemi["west"]:
        ew_desc = "Ost-Betonung (Selbststeuerung & Eigeninitiative)"
    elif hemi["west"] > hemi["ost"]:
        ew_desc = "West-Betonung (Beziehung, Resonanz & Du-Orientierung)"
    else:
        ew_desc = "Ausgeglichene Ost/West-Achse"

    if hemi["sued"] > hemi["nord"]:
        sn_desc = "Süd-Betonung (Öffentliches Wirken & Sichtbarkeit)"
    elif hemi["nord"] > hemi["sued"]:
        sn_desc = "Nord-Betonung (Verinnerlichung, Wurzeln & Tiefenraum)"
    else:
        sn_desc = "Ausgeglichene Süd/Nord-Achse"

    # 3. C.G.-Jung-Archetypen
    by_key = {p["key"]: p for p in planets}
    house12 = [p["name"] for p in planets if p["geometric_house"] == 12]
    house8 = [p["name"] for p in planets if p["geometric_house"] == 8]
    retro_names = [p["name"] for p in planets if p["is_retrograde"] and p["key"] != "true_node"]

    archetypes = [
        {
            "archetype": "Persona (Außenwirkung & Schwelle)",
            "placement": f"Aszendent in {chart['angles']['AC']['formatted']}",
            "meaning": "Die intuitive Haltung, mit der du der Welt begegnest.",
        },
        {
            "archetype": "Bewusstes Ich (Selbstwerdung)",
            "placement": f"{by_key['sun']['formatted']} · Haus {by_key['sun']['interpretation_house']}",
            "meaning": "Kernidentität, Lebenswille und individueller Entwicklungsweg.",
        },
        {
            "archetype": "Innere Seele / Anima (Empfinden)",
            "placement": f"Mond {by_key['moon']['formatted']} (H{by_key['moon']['interpretation_house']}) · Venus {by_key['venus']['formatted']}",
            "meaning": "Emotionale Bedürfnisse, Geborgenheit und Beziehungsresonanz.",
        },
        {
            "archetype": "Tatkraft / Animus (Durchsetzung)",
            "placement": f"Mars {by_key['mars']['formatted']} · Haus {by_key['mars']['interpretation_house']}",
            "meaning": "Art der Willensentfaltung, Abgrenzung und aktiven Gestaltung.",
        },
        {
            "archetype": "Schatten & Transformation",
            "placement": (
                f"Pluto {by_key['pluto']['sign']} (H{by_key['pluto']['interpretation_house']}) · "
                f"Saturn {by_key['saturn']['sign']} (H{by_key['saturn']['interpretation_house']})"
                + (f" · Haus 12: {', '.join(house12)}" if house12 else "")
                + (f" · Haus 8: {', '.join(house8)}" if house8 else "")
            ),
            "meaning": "Verdrängte Kräfte, Reifungsaufgaben und unbewusstes Wachstumspotenzial.",
        },
    ]
    if "chiron" in by_key:
        archetypes.append(
            {
                "archetype": "Der verwundete Heiler",
                "placement": f"Chiron {by_key['chiron']['formatted']} · Haus {by_key['chiron']['interpretation_house']}",
                "meaning": "Sensible Verletzlichkeit, aus der tiefe Empathie und Heilkraft entstehen.",
            }
        )

    topic_key = focus_topic.strip().lower() if focus_topic else "gesamt"
    if topic_key not in FOCUS_TOPICS:
        topic_key = "gesamt"
    topic_info = FOCUS_TOPICS[topic_key]
    focus_planets = [
        f"{p['name']} ({p['sign']}, H{p['interpretation_house']})"
        for p in planets
        if p["interpretation_house"] in topic_info["houses"]
    ]

    asp = calculate_aspects(planets, profile="psychological", include_minor=True)

    return {
        **chart,
        "ephemeris_source": "Swiss Ephemeris (NASA JPL DE431/DE441) · Psychologische Archetypen-Synthese",
        "focus_topic": topic_key,
        "focus_topic_label": topic_info["label"],
        "focus_houses": topic_info["houses"],
        "focus_planets": focus_planets,
        "element_balance": {
            "counts": el_counts,
            "percentages": {k: round(v / total * 100.0, 1) for k, v in el_counts.items()},
            "dominant": dominant_elements,
            "inferior": inferior_elements,
        },
        "modality_balance": {
            "counts": mod_counts,
            "percentages": {k: round(v / total * 100.0, 1) for k, v in mod_counts.items()},
            "dominant": dominant_modalities,
        },
        "hemispheres": {
            **hemi,
            "east_west_summary": ew_desc,
            "south_north_summary": sn_desc,
            "quadrants": quadrants,
        },
        "archetypes": archetypes,
        "retrograde_count": len(retro_names),
        "retrograde_planets": retro_names,
        "aspects": asp["aspects"],
        "aspect_patterns": asp["patterns"],
        "aspect_summary": {
            "profile": asp["profile"],
            "total": asp["total_aspects"],
            "counts_by_type": asp["counts_by_type"],
            "counts_by_color": asp["counts_by_color"],
        },
    }
