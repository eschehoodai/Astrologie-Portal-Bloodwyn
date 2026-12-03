"""Profi-Engine: Deklinationen (Out-of-Bounds & Parallelen), 4 Temperamente, 4 Asteroiden & 15 Behenische Fixsterne."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import swisseph as swe

from src.aspects import calculate_cross_aspects
from src.astro_math import DEFAULT_SWE_FLAGS, angular_distance, calc_equatorial_coords
from src.calculator import (
    DEFAULT_EPHE_DIR,
    ZODIAC_SIGNS,
    assign_house_with_sixth_rule,
    calculate_chart,
    format_zodiac_position,
)

BEHENIAN_PATH = Path(__file__).resolve().parent.parent / "data" / "behenian_stars.json"
MEDICAL_PATH = Path(__file__).resolve().parent.parent / "data" / "medical_temperaments.json"

DECLINATION_BODIES: tuple[tuple[str, str, str, int], ...] = (
    ("sun", "Sonne", "☉", swe.SUN),
    ("moon", "Mond", "☽", swe.MOON),
    ("mercury", "Merkur", "☿", swe.MERCURY),
    ("venus", "Venus", "♀", swe.VENUS),
    ("mars", "Mars", "♂", swe.MARS),
    ("jupiter", "Jupiter", "♃", swe.JUPITER),
    ("saturn", "Saturn", "♄", swe.SATURN),
    ("uranus", "Uranus", "♅", swe.URANUS),
    ("neptune", "Neptun", "♆", swe.NEPTUNE),
    ("pluto", "Pluto", "♇", swe.PLUTO),
    ("chiron", "Chiron", "⚷", swe.CHIRON),
)

ASTEROID_SPECS: tuple[tuple[str, str, str, int, str], ...] = (
    ("ceres", "Ceres", "⚳", swe.CERES, "Fürsorge, Nährung, Loslassen & erdige Fruchtbarkeit."),
    ("pallas", "Pallas Athene", "⚴", swe.PALLAS, "Strategische Weisheit, Mustererkennung & kreative Gerechtigkeit."),
    ("juno", "Juno", "⚵", swe.JUNO, "Verbindliche Partnerschaft, Gleichberechtigung & Loyalität."),
    ("vesta", "Vesta", "⚶", swe.VESTA, "Innere Hingabe, heiliges Feuer, Fokus & Integrität."),
    ("chiron", "Chiron", "⚷", swe.CHIRON, "Verwundeter Heiler, weise Erfahrung & Brücke zur Wandlung."),
)

ELEMENT_TO_TEMPERAMENT: dict[str, str] = {
    "Luft": "Sanguinisch",
    "Feuer": "Cholerisch",
    "Erde": "Melancholisch",
    "Wasser": "Phlegmatisch",
}
SIGN_ELEMENT_BY_NAME = {s[0]: s[2] for s in ZODIAC_SIGNS}
DOMICILE_RULER_DE: dict[str, str] = {
    "Widder": "Mars", "Stier": "Venus", "Zwillinge": "Merkur", "Krebs": "Mond",
    "Löwe": "Sonne", "Jungfrau": "Merkur", "Waage": "Venus", "Skorpion": "Mars",
    "Schütze": "Jupiter", "Steinbock": "Saturn", "Wassermann": "Saturn", "Fische": "Jupiter",
}
PLANET_TEMPERAMENT: dict[str, str] = {
    "Sonne": "Cholerisch",
    "Mars": "Cholerisch",
    "Jupiter": "Sanguinisch",
    "Mond": "Phlegmatisch",
    "Venus": "Phlegmatisch",
    "Saturn": "Melancholisch",
    "Merkur": "Sanguinisch",
}


def _load_behenian() -> list[dict[str, Any]]:
    return json.loads(BEHENIAN_PATH.read_text(encoding="utf-8"))["stars"]


def _load_medical() -> dict[str, Any]:
    return json.loads(MEDICAL_PATH.read_text(encoding="utf-8"))


def _compute_four_temperaments(natal: dict[str, Any], medical_data: dict[str, Any]) -> dict[str, Any]:
    scores: dict[str, float] = {"Sanguinisch": 0.0, "Cholerisch": 0.0, "Melancholisch": 0.0, "Phlegmatisch": 0.0}
    notes: list[str] = []

    def _add_sign(sign_name: str, weight: float, reason: str) -> None:
        el = SIGN_ELEMENT_BY_NAME.get(sign_name)
        if not el:
            return
        t = ELEMENT_TO_TEMPERAMENT[el]
        scores[t] += weight
        notes.append(f"{reason}: {sign_name} ({el}) → {t} (+{weight:.0f})")

    # 1. Aszendent (starkes Gewicht nach Lilly)
    ac_sign = natal["angles"]["AC"]["sign"]
    _add_sign(ac_sign, 3.0, "Aszendent")

    # 2. Herrscher des Aszendenten
    ac_ruler_name = DOMICILE_RULER_DE.get(ac_sign, "Sonne")
    ac_ruler_p = next((p for p in natal["planets"] if p["name"] == ac_ruler_name), None)
    if ac_ruler_p:
        _add_sign(ac_ruler_p["sign"], 2.0, f"AC-Herrscher ({ac_ruler_name})")
        rt = PLANET_TEMPERAMENT.get(ac_ruler_name)
        if rt:
            scores[rt] += 1.5

    # 3. Sonne (Jahreszeiten-Qualität) & Mond
    sun = next(p for p in natal["planets"] if p["key"] == "sun")
    moon = next(p for p in natal["planets"] if p["key"] == "moon")
    _add_sign(sun["sign"], 2.5, "Sonnenzeichen")
    _add_sign(moon["sign"], 2.5, "Mondzeichen")

    # 4. Mondphase nach Galen (1. Viertel warm/feucht=Sanguinisch, 2. warm/trocken=Cholerisch, 3. kalt/trocken=Melancholisch, 4. kalt/feucht=Phlegmatisch)
    elong = (float(moon["longitude"]) - float(sun["longitude"])) % 360.0
    if elong < 90.0:
        phase_t = "Sanguinisch"
    elif elong < 180.0:
        phase_t = "Cholerisch"
    elif elong < 270.0:
        phase_t = "Melancholisch"
    else:
        phase_t = "Phlegmatisch"
    scores[phase_t] += 2.0
    notes.append(f"Mondphase ({elong:.0f}° Elongation) → {phase_t} (+2)")

    # 5. Persönliche Planeten (Merkur, Venus, Mars, Jupiter, Saturn)
    for key in ("mercury", "venus", "mars", "jupiter", "saturn"):
        p = next((pl for pl in natal["planets"] if pl["key"] == key), None)
        if p:
            el = SIGN_ELEMENT_BY_NAME.get(p["sign"])
            if el:
                scores[ELEMENT_TO_TEMPERAMENT[el]] += 1.0

    total = sum(scores.values()) or 1.0
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    breakdown = []
    for t_name, val in ranked:
        meta = medical_data["temperaments"][t_name]
        breakdown.append(
            {
                "name": t_name,
                "score": round(val, 1),
                "percent": int(round((val / total) * 100.0)),
                "element": meta["element"],
                "qualities": meta["qualities"],
                "humor": meta["humor"],
                "planet_ruler": meta["planet_ruler"],
                "traits": meta["traits"],
                "balance_tip": meta["balance_tip"],
            }
        )

    # Persönliche Melothesia-Schwerpunkte (AC, Sonne, Mond, Stellium-Zeichen)
    mel_by_sign = {m["sign"]: m for m in medical_data["melothesia"]}
    highlighted_signs = []
    for lbl, s_name in (("Aszendent", ac_sign), ("Sonne", sun["sign"]), ("Mond", moon["sign"])):
        if s_name in mel_by_sign:
            highlighted_signs.append({"source": lbl, **mel_by_sign[s_name]})

    return {
        "dominant": breakdown[0]["name"],
        "secondary": breakdown[1]["name"],
        "breakdown": breakdown,
        "factors": notes,
        "melothesia_highlights": highlighted_signs,
        "melothesia_all": medical_data["melothesia"],
        "disclaimer": medical_data["disclaimer"],
    }


def calculate_medical_declinations(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Deklinationen/OOB/Parallelen, 4 Temperamente, 4 Asteroiden + Chiron & 15 Behenische Fixsterne."""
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
    cusps = [float(h["longitude"]) for h in natal["houses"]]

    # 1. Deklinationen, Out-of-Bounds (OOB) & Parallelen/Kontraparallelen
    declinations: list[dict[str, Any]] = []
    obliquity = 23.439
    for key, name, sym, swe_id in DECLINATION_BODIES:
        eq = calc_equatorial_coords(jd_ut, swe_id, DEFAULT_SWE_FLAGS)
        obliquity = float(eq["true_obliquity_deg"])
        decl = float(eq["decl_deg"])
        declinations.append(
            {
                "key": key,
                "name": name,
                "symbol": sym,
                "decl_deg": round(decl, 3),
                "abs_decl_deg": round(abs(decl), 3),
                "hemisphere": "Nord (+)" if decl >= 0 else "Süd (-)",
                "is_oob": bool(eq["is_oob"]),
                "oob_excess_deg": float(eq["oob_excess_deg"]),
            }
        )

    oob_planets = [d for d in declinations if d["is_oob"]]
    parallels: list[dict[str, Any]] = []
    for i in range(len(declinations)):
        for j in range(i + 1, len(declinations)):
            da = declinations[i]
            db = declinations[j]
            diff_p = abs(da["decl_deg"] - db["decl_deg"])
            diff_cp = abs(da["decl_deg"] + db["decl_deg"])
            if diff_p <= 1.2:
                parallels.append(
                    {
                        "planet_a": da["name"],
                        "symbol_a": da["symbol"],
                        "planet_b": db["name"],
                        "symbol_b": db["symbol"],
                        "type": "Parallel",
                        "orb": round(diff_p, 2),
                        "meaning": "Wirkt wie eine Konjunktion in der Deklination (verstärktes Zusammenspiel).",
                    }
                )
            elif diff_cp <= 1.2:
                parallels.append(
                    {
                        "planet_a": da["name"],
                        "symbol_a": da["symbol"],
                        "planet_b": db["name"],
                        "symbol_b": db["symbol"],
                        "type": "Kontraparallel",
                        "orb": round(diff_cp, 2),
                        "meaning": "Wirkt wie eine Opposition in der Deklination (dynamische Polarität).",
                    }
                )
    parallels.sort(key=lambda x: x["orb"])

    # 2. Vier Haupt-Asteroiden (Ceres, Pallas, Juno, Vesta) + Chiron
    asteroids: list[dict[str, Any]] = []
    for key, name, sym, swe_id, theme in ASTEROID_SPECS:
        vals, _ = swe.calc_ut(float(jd_ut), swe_id, swe.FLG_SWIEPH | swe.FLG_SPEED)
        lon = float(vals[0]) % 360.0
        spd = float(vals[3])
        zod = format_zodiac_position(lon)
        hi = assign_house_with_sixth_rule(lon, cusps)
        asteroids.append(
            {
                "key": key,
                "name": name,
                "symbol": sym,
                "speed": round(spd, 5),
                "is_retrograde": spd < 0.0,
                "theme": theme,
                **zod,
                **hi,
            }
        )
    asteroid_cross = calculate_cross_aspects(
        outer_points=asteroids,
        inner_points=[p for p in natal["planets"] if p["key"] in ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn")],
        profile="transit",
        include_minor=False,
        max_orb_override=3.0,
    )

    # 3. Alle 15 Behenischen Fixsterne (präzessionsgenau zu jd_ut)
    behenian_catalog = _load_behenian()
    natal_targets = [p for p in natal["planets"] if p["key"] in ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto")] + [
        {"key": "ac", "name": "Aszendent (AC)", "symbol": "AC", "longitude": float(natal["angles"]["AC"]["longitude"])},
        {"key": "mc", "name": "Medium Coeli (MC)", "symbol": "MC", "longitude": float(natal["angles"]["MC"]["longitude"])},
    ]

    all_stars: list[dict[str, Any]] = []
    star_conjunctions: list[dict[str, Any]] = []
    for st in behenian_catalog:
        res, _, _ = swe.fixstar2_ut(st["lookup"], float(jd_ut), swe.FLG_SWIEPH)
        st_lon = float(res[0]) % 360.0
        st_lat = float(res[1])
        zod = format_zodiac_position(st_lon)
        star_entry = {
            "lookup": st["lookup"],
            "name": st["name"],
            "constellation": st["constellation"],
            "planet_nature": st["planet_nature"],
            "stone": st["stone"],
            "plant": st["plant"],
            "archetype": st["archetype"],
            "latitude_ecl": round(st_lat, 3),
            **zod,
        }
        all_stars.append(star_entry)

        for nt in natal_targets:
            orb = angular_distance(st_lon, float(nt["longitude"]))
            if orb <= 1.5:
                star_conjunctions.append(
                    {
                        "star_name": st["name"],
                        "star_formatted": zod["formatted"],
                        "constellation": st["constellation"],
                        "planet_nature": st["planet_nature"],
                        "stone": st["stone"],
                        "plant": st["plant"],
                        "archetype": st["archetype"],
                        "natal_key": nt["key"],
                        "natal_name": nt["name"],
                        "natal_symbol": nt["symbol"],
                        "orb": round(orb, 2),
                    }
                )
    star_conjunctions.sort(key=lambda x: x["orb"])

    # 4. Vier Temperamente & Melothesia
    medical_data = _load_medical()
    temperament_profile = _compute_four_temperaments(natal, medical_data)

    return {
        "system": "medical_declinations",
        "system_name": "Deklinationen, Temperamente, Asteroiden & Fixsterne",
        "house_system": natal["house_system"],
        "house_system_name": natal["house_system_name"],
        "true_obliquity_deg": round(obliquity, 4),
        "declinations": declinations,
        "oob_planets": oob_planets,
        "parallels": parallels,
        "temperaments": temperament_profile,
        "asteroids": asteroids,
        "asteroid_aspects": asteroid_cross["aspects"][:20],
        "behenian_stars": all_stars,
        "behenian_conjunctions": star_conjunctions,
    }
