"""Profi-Engine: Elektionelle Astrologie (Terminwahl nach Thema, Mondlauf, Würden & VoC-Check)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import swisseph as swe

from src.aspects import calculate_cross_aspects
from src.astro_math import (
    DEFAULT_SWE_FLAGS,
    angular_distance,
    calculate_void_of_course_moon,
    jd_to_utc_iso,
)
from src.calculator import DEFAULT_EPHE_DIR, ZODIAC_SIGNS, calculate_chart
from src.traditional import evaluate_dignity

ELECTIONAL_TOPICS: dict[str, dict[str, Any]] = {
    "hochzeit": {
        "label": "Hochzeit & Partnerschaft",
        "significators": ("venus", "moon"),
        "focus_houses": (1, 5, 7),
        "good_signs": {1, 3, 4, 6, 11},  # Stier, Krebs, Löwe, Waage, Fische
        "description": "Günstige Venus- & Mondstellung, zunehmender oder harmonisch verbundener Mond, Vermeidung rückläufiger Venus und Mond-Leerlauf.",
    },
    "gruendung": {
        "label": "Gründung, Vertrag & Start",
        "significators": ("mercury", "jupiter", "sun"),
        "focus_houses": (1, 10, 11),
        "good_signs": {0, 1, 4, 8, 9},
        "description": "Direktläufiger Merkur, gestärkter 1./10.-Haus-Impuls, wachsende Mondphase und freie applikative Mondaspekte.",
    },
    "reise": {
        "label": "Reise & Ortswechsel",
        "significators": ("mercury", "jupiter", "moon"),
        "focus_houses": (3, 9),
        "good_signs": {2, 6, 8, 10},
        "description": "Flüssiger Merkur, wohlwollender Jupiter (9. Haus), stabiler AC und Vermeidung harter Mars-Saturn-Blockaden.",
    },
    "finanzen": {
        "label": "Finanzen & Investition",
        "significators": ("jupiter", "venus"),
        "focus_houses": (2, 8, 10),
        "good_signs": {1, 3, 4, 6, 9},
        "description": "Starke Wohltäter (Jupiter/Venus) in essenziellen Würden, aktives 2./10. Haus und unterstützender Mondlauf.",
    },
    "kreativitaet": {
        "label": "Kreativität & Veröffentlichung",
        "significators": ("sun", "venus", "mercury"),
        "focus_houses": (1, 5, 11),
        "good_signs": {0, 2, 4, 6, 8, 11},
        "description": "Ausdrucksstarke Sonne/Venus-Verbindung, freie Sichtbarkeit in Eckhäusern und lebendige Mondphase.",
    },
}

_HARMONIC_MOON_ANGLES = (0.0, 60.0, 120.0)
_HARD_MOON_ANGLES = (90.0, 180.0)
_SIGN_ELEMENT_MAP = {s[0]: s[2] for s in ZODIAC_SIGNS}


def _moon_phase_label(sun_lon: float, moon_lon: float) -> tuple[str, bool]:
    elong = (float(moon_lon) - float(sun_lon)) % 360.0
    is_waxing = elong < 180.0
    if elong < 45.0:
        return "Zunehmende Sichel (Neubeginn)", True
    if elong < 135.0:
        return "Zunehmender Mond (Aufbau)", True
    if elong < 225.0:
        return "Vollmond-Fenster (Höhepunkt)", elong < 185.0
    return "Abnehmender Mond (Reifung / Abschluss)", False


def _score_candidate(
    jd_ut: float,
    lat: float,
    lon: float,
    topic_key: str,
    house_system: str,
    ephe_path: str | Path,
    natal_planets: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    spec = ELECTIONAL_TOPICS[topic_key]
    chart = calculate_chart(
        jd_ut=jd_ut,
        latitude=lat,
        longitude=lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=False,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    by_key = {p["key"]: p for p in chart["planets"]}
    sun = by_key["sun"]
    moon = by_key["moon"]
    mercury = by_key["mercury"]
    venus = by_key["venus"]
    mars = by_key["mars"]
    jupiter = by_key["jupiter"]
    saturn = by_key["saturn"]

    is_day = int(sun.get("geometric_house", 1)) >= 7
    voc = calculate_void_of_course_moon(jd_ut, flags=DEFAULT_SWE_FLAGS)
    phase_name, is_waxing = _moon_phase_label(float(sun["longitude"]), float(moon["longitude"]))

    score = 56
    pros: list[str] = []
    cons: list[str] = []

    # 1. Void-of-Course-Mond Check
    if voc["is_void_of_course"]:
        score -= 22
        cons.append(f"Mond im Leerlauf (VoC in {voc['moon_sign']})")
    else:
        score += 10
        na = voc.get("next_aspect")
        if na:
            pros.append(f"Mond aktiv → {na['aspect_name']} zu {na['planet_name']}")
            if na["planet_key"] in ("jupiter", "venus", "sun"):
                score += 7
                pros.append("Nächster Mondaspekt zu Wohltäter/Sonne")
            elif na["planet_key"] in ("mars", "saturn"):
                score -= 5
                cons.append(f"Nächster Mondaspekt trifft {na['planet_name']}")

    # 2. Mondphase & Mondzeichen-Würde
    if is_waxing:
        score += 8
        pros.append("Zunehmender Mond unterstützt Wachstum")
    else:
        score -= 3
        cons.append("Abnehmender Mond (eher für Abschluss als Start)")

    moon_sign_idx = int(moon["sign_index"])
    if moon_sign_idx in (1, 3):  # Erhöhung im Stier, Domizil im Krebs
        score += 9
        pros.append(f"Starker Mond in {moon['sign']}")
    elif moon_sign_idx in (7, 9):  # Fall Skorpion, Exil Steinbock
        score -= 8
        cons.append(f"Anspruchsvoller Mond in {moon['sign']}")

    # 3. Rückläufigkeits-Checks der persönlichen Signifikatoren
    if topic_key in ("hochzeit", "finanzen", "kreativitaet") and venus["is_retrograde"]:
        score -= 18
        cons.append("Venus rückläufig (ungünstig für Liebe/Werte)")
    elif not venus["is_retrograde"] and "venus" in spec["significators"]:
        score += 5
        pros.append("Venus direktläufig")

    if topic_key in ("gruendung", "reise", "kreativitaet") and mercury["is_retrograde"]:
        score -= 16
        cons.append("Merkur rückläufig (Verträge/Reise prüfen)")
    elif not mercury["is_retrograde"] and "mercury" in spec["significators"]:
        score += 5
        pros.append("Merkur direktläufig")

    # 4. Essenzielle Würden des Themen-Signifikators
    for sig_key in spec["significators"]:
        p = by_key.get(sig_key)
        if not p:
            continue
        dig = evaluate_dignity(
            planet_key=sig_key,
            sign_index=int(p["sign_index"]),
            deg_in_sign=float(p["longitude"]) % 30.0,
            element=_SIGN_ELEMENT_MAP.get(p["sign"], "Feuer"),
            is_day=is_day,
        )
        d_score = int(dig["score"])
        if d_score >= 4:
            score += 8
            pros.append(f"{p['name']} in hoher Würde ({p['sign']})")
        elif d_score <= -4:
            score -= 8
            cons.append(f"{p['name']} geschwächt ({p['sign']})")
        # Themenhaus-Besetzung
        if int(p["interpretation_house"]) in spec["focus_houses"]:
            score += 5
            pros.append(f"{p['name']} im Themenhaus {p['interpretation_house']}")

    # 5. Übeltäter- & Wohltäter-Aspekte zum Mond / AC
    ac_lon = float(chart["angles"]["AC"]["longitude"])
    for mal in (mars, saturn):
        d_moon = angular_distance(float(moon["longitude"]), float(mal["longitude"]))
        if any(abs(d_moon - ang) <= 4.5 for ang in (0.0, 90.0, 180.0)):
            score -= 7
            cons.append(f"Spannung Mond – {mal['name']}")
        if angular_distance(ac_lon, float(mal["longitude"])) <= 5.0:
            score -= 5
            cons.append(f"{mal['name']} eng am Aszendenten")

    for ben in (jupiter, venus):
        d_moon = angular_distance(float(moon["longitude"]), float(ben["longitude"]))
        if any(abs(d_moon - ang) <= 6.0 for ang in _HARMONIC_MOON_ANGLES):
            score += 7
            pros.append(f"Harmonie Mond – {ben['name']}")
        if angular_distance(ac_lon, float(ben["longitude"])) <= 6.0:
            score += 6
            pros.append(f"{ben['name']} am Aszendenten")

    # 6. Optionaler Natal-Abgleich
    natal_bonus = 0
    if natal_planets:
        cross = calculate_cross_aspects(
            outer_points=[moon, sun, venus, jupiter],
            inner_points=natal_planets,
            profile="transit",
            include_minor=False,
        )
        for asp in cross["aspects"][:6]:
            if asp["nature"] == "harmonisch" or asp["type"] == "conjunction":
                natal_bonus += 3
            elif asp["nature"] == "spannend":
                natal_bonus -= 2
        if natal_bonus >= 6:
            pros.append("Starke Natal-Resonanz zu deinem Horoskop")
        elif natal_bonus <= -4:
            cons.append("Reibung mit Natal-Planeten")
        score += max(-8, min(12, natal_bonus))

    final_score = max(5, min(98, int(round(score))))
    return {
        "jd_ut": round(jd_ut, 6),
        "utc_iso": jd_to_utc_iso(jd_ut),
        "score": final_score,
        "moon_sign": moon["sign"],
        "moon_formatted": moon["formatted"],
        "moon_phase": phase_name,
        "is_void_of_course": voc["is_void_of_course"],
        "ac_formatted": chart["angles"]["AC"]["formatted"],
        "mc_formatted": chart["angles"]["MC"]["formatted"],
        "pros": pros[:5],
        "cons": cons[:4],
    }


def calculate_electional(
    start_year: int,
    start_month: int,
    start_day: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    topic: str = "hochzeit",
    window_days: int = 14,
    natal_jd_ut: float | None = None,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Scannt ein Zeitfenster im 4h-Raster und ermittelt die Top-5-Elektionstermine."""
    topic_key = topic if topic in ELECTIONAL_TOPICS else "hochzeit"
    spec = ELECTIONAL_TOPICS[topic_key]
    days_clamped = max(3, min(30, int(window_days)))
    hsys_str = house_system.decode("ascii") if isinstance(house_system, bytes) else str(house_system)

    tz = ZoneInfo(timezone_name)
    local_start = datetime(int(start_year), int(start_month), int(start_day), 8, 0, tzinfo=tz)
    utc_start = local_start.astimezone(timezone.utc)
    start_jd = swe.julday(
        utc_start.year,
        utc_start.month,
        utc_start.day,
        utc_start.hour + utc_start.minute / 60.0,
    )

    natal_planets: list[dict[str, Any]] | None = None
    if natal_jd_ut is not None:
        nc = calculate_chart(
            jd_ut=float(natal_jd_ut),
            latitude=latitude,
            longitude=longitude,
            house_system=hsys_str,
            ephe_path=ephe_path,
            include_chiron=False,
            include_pholus=False,
            include_lilith=False,
            include_aspects=False,
        )
        natal_planets = [p for p in nc["planets"] if p["key"] in ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn")]

    # Scan in 4-Stunden-Schritten (6 Slots/Tag: 08:00, 12:00, 16:00, 20:00, 00:00, 04:00)
    step_hours = 4
    total_steps = max(6, int((days_clamped * 24) / step_hours))
    candidates: list[dict[str, Any]] = []
    day_best: dict[str, dict[str, Any]] = {}

    for step in range(total_steps):
        cur_local = local_start + timedelta(hours=step * step_hours)
        cur_utc = cur_local.astimezone(timezone.utc)
        cur_jd = swe.julday(
            cur_utc.year,
            cur_utc.month,
            cur_utc.day,
            cur_utc.hour + cur_utc.minute / 60.0 + cur_utc.second / 3600.0,
        )
        cand = _score_candidate(
            jd_ut=cur_jd,
            lat=float(latitude),
            lon=float(longitude),
            topic_key=topic_key,
            house_system=hsys_str,
            ephe_path=ephe_path,
            natal_planets=natal_planets,
        )
        cand["local_iso"] = cur_local.strftime("%Y-%m-%d %H:%M")
        cand["local_date"] = cur_local.strftime("%d.%m.%Y")
        cand["local_time"] = cur_local.strftime("%H:%M")
        cand["weekday_de"] = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")[cur_local.weekday()]
        candidates.append(cand)

        dkey = cur_local.strftime("%Y-%m-%d")
        if dkey not in day_best or cand["score"] > day_best[dkey]["score"]:
            day_best[dkey] = cand

    # Top-5 aus unterschiedlichen Zeitslots (bevorzugt verschiedene Tage, falls verfügbar)
    sorted_all = sorted(candidates, key=lambda c: (-c["score"], c["jd_ut"]))
    top_dates: list[dict[str, Any]] = []
    used_days: set[str] = set()
    for c in sorted_all:
        if c["local_date"] not in used_days:
            top_dates.append(c)
            used_days.add(c["local_date"])
        if len(top_dates) >= 5:
            break
    if len(top_dates) < 5:
        for c in sorted_all:
            if c not in top_dates:
                top_dates.append(c)
            if len(top_dates) >= 5:
                break

    daily_curve = [
        {
            "date": v["local_date"],
            "weekday": v["weekday_de"],
            "best_time": v["local_time"],
            "score": v["score"],
            "moon_sign": v["moon_sign"],
            "is_void_of_course": v["is_void_of_course"],
        }
        for _, v in sorted(day_best.items(), key=lambda kv: kv[0])
    ]

    return {
        "system": "electional",
        "system_name": "Elektionelle Astrologie (Terminwahl)",
        "topic": topic_key,
        "topic_label": spec["label"],
        "topic_description": spec["description"],
        "timezone": timezone_name,
        "window_days": days_clamped,
        "evaluated_slots": len(candidates),
        "natal_alignment_used": natal_planets is not None,
        "start_date_iso": local_start.strftime("%Y-%m-%d"),
        "top_dates": top_dates,
        "daily_curve": daily_curve,
    }
