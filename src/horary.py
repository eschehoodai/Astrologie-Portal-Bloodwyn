"""Stundenastrologie / Horary Engine: Regiomontanus-Häuser, 7 Planeten, Vorbedingungen & Void of Course."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import (
    angular_distance,
    find_next_exact_aspect_jd,
    find_sign_ingress_jd,
    jd_to_utc_iso,
)
from src.aspects import calculate_aspects
from src.calculator import (
    ZODIAC_SIGNS,
    assign_house_with_sixth_rule,
    format_zodiac_position,
)
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files
from src.traditional import (
    CLASSICAL_BODIES,
    PLANET_NAMES_DE,
    PLANET_SYMBOLS,
    evaluate_dignity,
    load_dignities,
)

HORARY_HOUSE_TOPICS: dict[int, str] = {
    1: "Haus 1 · Eigene Person, Gesundheit & Ausgangslage",
    2: "Haus 2 · Finanzen, Besitz & verlorene Gegenstände",
    3: "Haus 3 · Kommunikation, Verträge, Geschwister & kurze Reisen",
    4: "Haus 4 · Zuhause, Immobilien, Familie & Ausgang einer Sache",
    5: "Haus 5 · Liebe, Affären, Kinder & Kreativität",
    6: "Haus 6 · Arbeit, Alltag, Krankheit & Haustiere",
    7: "Haus 7 · Partnerschaft, Ehe, Verhandlung & Gegenüber",
    8: "Haus 8 · Gemeinsames Geld, Schulden, Krise & Erbe",
    9: "Haus 9 · Fernreisen, Studium, Recht & Sinnsuche",
    10: "Haus 10 · Beruf, Karriere, Ansehen & Behörden",
    11: "Haus 11 · Freunde, Netzwerke & Hoffnungen",
    12: "Haus 12 · Verborgenes, Rückzug & heimliche Widerstände",
}

PTOLEMAIC_ANGLES: tuple[tuple[str, str, float], ...] = (
    ("Konjunktion", "☌", 0.0),
    ("Sextil", "⚹", 60.0),
    ("Quadrat", "□", 90.0),
    ("Trigon", "△", 120.0),
    ("Opposition", "☍", 180.0),
)


def calculate_horary(
    question: str,
    jd_ut: float,
    latitude: float,
    longitude: float,
    question_house: int = 7,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet ein Stundenhoroskop (Regiomontanus, 7 Planeten, Vorbedingungen, Signifikatoren, Mond-Leerlauf)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))

    q_house = int(question_house)
    if q_house < 1 or q_house > 12:
        raise ValueError("Fragehaus muss zwischen 1 und 12 liegen.")

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    # Zwingend Regiomontanus-Häuser (b"R") für Stundenastrologie
    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), b"R")
    cusps = [float(c) % 360.0 for c in cusps_raw[:12]]

    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0
    dc_lon = (ac_lon + 180.0) % 360.0
    ic_lon = (mc_lon + 180.0) % 360.0

    # Erst rohe Positionen berechnen für Sect
    raw_list: list[tuple[Any, float, float]] = []
    sun_lon = 0.0
    for spec in CLASSICAL_BODIES:
        vals, ret_flag = swe.calc_ut(jd_ut, spec.swe_id, flags)
        if not (ret_flag & swe.FLG_SWIEPH):
            raise RuntimeError(f"FLG_SWIEPH nicht aktiv für {spec.name_de}.")
        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        if spec.key == "sun":
            sun_lon = lon
        raw_list.append((spec, lon, speed))

    is_day = ((sun_lon - ac_lon) % 360.0) >= 180.0
    planets: list[dict[str, Any]] = []
    for spec, lon, speed in raw_list:
        zod = format_zodiac_position(lon)
        h_info = assign_house_with_sixth_rule(lon, cusps)
        deg_in_sign = zod["degree"] + zod["minute"] / 60.0 + zod["second"] / 3600.0
        dig = evaluate_dignity(spec.key, zod["sign_index"], deg_in_sign, zod["element"], is_day)

        sun_dist = angular_distance(lon, sun_lon) if spec.key != "sun" else None
        solar_state = "Normal"
        if sun_dist is not None:
            if sun_dist <= 0.2833:
                solar_state = "Cazimi (im Herzen der Sonne · extrem gestärkt)"
            elif sun_dist <= 8.5:
                solar_state = "Verbrannt (Combust · stark geschwächt)"
            elif sun_dist <= 17.0:
                solar_state = "Unter den Strahlen (leicht geschwächt)"

        planets.append(
            {
                "key": spec.key,
                "name": spec.name_de,
                "symbol": spec.symbol,
                "speed": round(speed, 6),
                "is_retrograde": speed < 0.0,
                "solar_state": solar_state,
                **zod,
                **h_info,
                "dignity": dig,
            }
        )

    by_key = {p["key"]: p for p in planets}
    table = load_dignities()

    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    houses = [
        {"house": idx, "axis": axis_labels.get(idx), **format_zodiac_position(c)}
        for idx, c in enumerate(cusps, start=1)
    ]

    # Signifikatoren
    h1_sign_idx = houses[0]["sign_index"]
    qh_sign_idx = houses[q_house - 1]["sign_index"]
    querent_ruler_key = table["domicile"][str(h1_sign_idx)]
    quesited_ruler_key = table["domicile"][str(qh_sign_idx)]

    querent_planet = by_key[querent_ruler_key]
    quesited_planet = by_key[quesited_ruler_key]
    moon_planet = by_key["moon"]
    saturn_planet = by_key["saturn"]

    # Klassische Vorbedingungen / Considerations before Judgment
    ac_zod = format_zodiac_position(ac_lon)
    ac_deg_val = ac_zod["degree"] + ac_zod["minute"] / 60.0
    considerations: list[dict[str, str]] = []

    if ac_deg_val < 3.0:
        considerations.append(
            {
                "code": "early_ascendant",
                "severity": "warn",
                "title": f"Früher Aszendent ({ac_zod['dms']})",
                "detail": "AC unter 3°: Die Situation ist womöglich noch unreif oder entscheidende Fakten fehlen noch.",
            }
        )
    elif ac_deg_val > 27.0:
        considerations.append(
            {
                "code": "late_ascendant",
                "severity": "warn",
                "title": f"Später Aszendent ({ac_zod['dms']})",
                "detail": "AC über 27°: Die Angelegenheit ist möglicherweise bereits entschieden oder nicht mehr veränderbar.",
            }
        )

    if saturn_planet["geometric_house"] == 7:
        considerations.append(
            {
                "code": "saturn_in_7",
                "severity": "warn",
                "title": "Saturn im 7. Haus",
                "detail": "Klassische Vorsicht: Saturn im 7. Haus weist auf Blockaden beim Gegenüber oder erschwerte Deutung hin.",
            }
        )

    moon_lon = float(moon_planet["longitude"])
    in_via_combusta = 195.0 <= moon_lon <= 225.0
    if in_via_combusta:
        considerations.append(
            {
                "code": "via_combusta",
                "severity": "warn",
                "title": f"Mond in der Via Combusta ({moon_planet['formatted']})",
                "detail": "Der Mond steht zwischen 15° Waage und 15° Skorpion — emotionale Aufregung oder unvorhersehbare Wendung.",
            }
        )

    # Mond-Leerlauf (Void of Course) bis zum nächsten Zeichenwechsel via astro_math.py
    ingress = find_sign_ingress_jd(swe.MOON, jd_ut, flags=flags, max_days=3.5)
    ingress_jd = float(ingress["jd_ut"])
    next_sign_name = ZODIAC_SIGNS[ingress["to_sign_index"]][0]

    upcoming_moon_aspects: list[dict[str, Any]] = []
    for spec in CLASSICAL_BODIES:
        if spec.key == "moon":
            continue
        for asp_name, asp_sym, asp_deg in PTOLEMAIC_ANGLES:
            hit_jd = find_next_exact_aspect_jd(
                swe.MOON,
                spec.swe_id,
                asp_deg,
                jd_ut,
                ingress_jd,
                flags=flags,
            )
            if hit_jd is not None and hit_jd <= ingress_jd:
                upcoming_moon_aspects.append(
                    {
                        "target_key": spec.key,
                        "target_name": spec.name_de,
                        "target_symbol": spec.symbol,
                        "aspect": asp_name,
                        "symbol": asp_sym,
                        "exact_jd_ut": round(hit_jd, 6),
                        "exact_utc_iso": jd_to_utc_iso(hit_jd),
                        "hours_until_exact": round((hit_jd - jd_ut) * 24.0, 2),
                    }
                )
    upcoming_moon_aspects.sort(key=lambda item: item["exact_jd_ut"])
    is_voc = len(upcoming_moon_aspects) == 0

    if is_voc:
        considerations.append(
            {
                "code": "void_of_course",
                "severity": "warn",
                "title": "Mond im Leerlauf (Void of Course)",
                "detail": f"Der Mond bildet vor dem Eintritt in {next_sign_name} keinen exakten ptolemäischen Hauptaspekt mehr — 'nichts wird daraus' bzw. Stillstand.",
            }
        )

    asp = calculate_aspects(planets, profile="traditional", include_minor=False)
    direct_sig_aspect = next(
        (
            a
            for a in asp["aspects"]
            if {a["planet_a_key"], a["planet_b_key"]} == {querent_ruler_key, quesited_ruler_key}
        ),
        None,
    )
    last_moon_separating = next(
        (
            a
            for a in asp["aspects"]
            if "moon" in (a["planet_a_key"], a["planet_b_key"]) and a["motion"] == "separating"
        ),
        None,
    )

    angles = {
        "AC": ac_zod,
        "MC": format_zodiac_position(mc_lon),
        "DC": format_zodiac_position(dc_lon),
        "IC": format_zodiac_position(ic_lon),
    }

    return {
        "question": question.strip(),
        "question_house": q_house,
        "question_topic": HORARY_HOUSE_TOPICS[q_house],
        "house_system": "R",
        "house_system_name": "Regiomontanus (zwingend für Stundenastrologie)",
        "ephemeris_source": "Swiss Ephemeris (NASA JPL DE431/DE441) · Klassische Stundenastrologie",
        "is_day_chart": is_day,
        "angles": angles,
        "houses": houses,
        "planets": planets,
        "significators": {
            "querent": {
                "house": 1,
                "sign": houses[0]["sign"],
                "ruler_key": querent_ruler_key,
                "ruler_name": PLANET_NAMES_DE[querent_ruler_key],
                "ruler_symbol": PLANET_SYMBOLS[querent_ruler_key],
                "planet": querent_planet,
            },
            "quesited": {
                "house": q_house,
                "sign": houses[q_house - 1]["sign"],
                "ruler_key": quesited_ruler_key,
                "ruler_name": PLANET_NAMES_DE[quesited_ruler_key],
                "ruler_symbol": PLANET_SYMBOLS[quesited_ruler_key],
                "planet": quesited_planet,
            },
            "moon_cosignificator": moon_planet,
            "direct_aspect": direct_sig_aspect,
            "same_ruler": querent_ruler_key == quesited_ruler_key,
        },
        "moon_motion": {
            "current_sign": moon_planet["sign"],
            "next_sign": next_sign_name,
            "next_ingress_utc": ingress["utc_iso"],
            "hours_until_ingress": round((ingress_jd - jd_ut) * 24.0, 2),
            "is_void_of_course": is_voc,
            "in_via_combusta": in_via_combusta,
            "upcoming_aspects_before_ingress": upcoming_moon_aspects,
            "last_separating_aspect": last_moon_separating,
        },
        "considerations": considerations,
        "is_radical": len(considerations) == 0,
        "aspects": asp["aspects"],
        "aspect_summary": {
            "profile": "traditional",
            "total": asp["total_aspects"],
            "counts_by_type": asp["counts_by_type"],
        },
    }
