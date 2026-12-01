from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import find_previous_syzygy_jd, find_sunrise_jd, find_sunset_jd, jd_to_utc_iso
from src.calculator import DEFAULT_EPHE_DIR, calculate_chart, format_zodiac_position
from src.geocoding import convert_local_to_utc_and_jd
from src.traditional import PLANET_NAMES_DE, PLANET_SYMBOLS, load_dignities

CHALDEAN_ORDER = ["saturn", "jupiter", "mars", "sun", "venus", "mercury", "moon"]
PY_WD_TO_DAY_RULER = {6: "sun", 0: "moon", 1: "mars", 2: "mercury", 3: "jupiter", 4: "venus", 5: "saturn"}

FIRDARIA_DURATIONS = {
    "sun": 10,
    "venus": 8,
    "mercury": 13,
    "moon": 9,
    "saturn": 11,
    "jupiter": 12,
    "mars": 7,
    "north_node": 3,
    "south_node": 2,
}

DIURNAL_FIRDARIA = ["sun", "venus", "mercury", "moon", "saturn", "jupiter", "mars", "north_node", "south_node"]
NOCTURNAL_FIRDARIA = ["moon", "saturn", "jupiter", "mars", "sun", "venus", "mercury", "north_node", "south_node"]

BODY_NAMES_DE = {
    **PLANET_NAMES_DE,
    "north_node": "Caput Draconis (Nordknoten)",
    "south_node": "Cauda Draconis (Südknoten)",
}
BODY_SYMBOLS = {
    **PLANET_SYMBOLS,
    "north_node": "☊",
    "south_node": "☋",
}


def _compute_planetary_hour(
    year: int,
    month: int,
    day: int,
    birth_jd: float,
    latitude: float,
    longitude: float,
) -> dict[str, Any]:
    local_midnight_jd = float(swe.julday(year, month, day, 0.0)) - float(longitude) / 360.0
    sr_today = find_sunrise_jd(local_midnight_jd - 0.1, latitude, longitude)
    ss_today = find_sunset_jd(local_midnight_jd + 0.3, latitude, longitude)
    py_wd = date(year, month, day).weekday()

    if sr_today is None or ss_today is None:
        day_ruler = PY_WD_TO_DAY_RULER[py_wd]
        return {
            "day_ruler_key": day_ruler,
            "day_ruler_name": PLANET_NAMES_DE[day_ruler],
            "hour_ruler_key": day_ruler,
            "hour_ruler_name": PLANET_NAMES_DE[day_ruler],
            "hour_number": 1,
            "is_day_hour": True,
            "note": "Polarregion: Tagesherrscher verwendet.",
        }

    if sr_today <= birth_jd < ss_today:
        is_day_hour = True
        astro_wd = py_wd
        hour_len = (ss_today - sr_today) / 12.0
        hour_idx = min(11, max(0, int((birth_jd - sr_today) / hour_len)))
        steps_from_sunrise = hour_idx
        span_start, span_end = sr_today, ss_today
    elif birth_jd >= ss_today:
        is_day_hour = False
        astro_wd = py_wd
        sr_next = find_sunrise_jd(ss_today + 0.01, latitude, longitude) or (sr_today + 1.0)
        hour_len = (sr_next - ss_today) / 12.0
        hour_idx = min(11, max(0, int((birth_jd - ss_today) / hour_len)))
        steps_from_sunrise = 12 + hour_idx
        span_start, span_end = ss_today, sr_next
    else:
        is_day_hour = False
        astro_wd = (py_wd - 1) % 7
        ss_prev = find_sunset_jd(local_midnight_jd - 0.7, latitude, longitude) or (ss_today - 1.0)
        hour_len = (sr_today - ss_prev) / 12.0
        hour_idx = min(11, max(0, int((birth_jd - ss_prev) / hour_len)))
        steps_from_sunrise = 12 + hour_idx
        span_start, span_end = ss_prev, sr_today

    day_ruler = PY_WD_TO_DAY_RULER[astro_wd]
    start_idx = CHALDEAN_ORDER.index(day_ruler)
    hour_ruler = CHALDEAN_ORDER[(start_idx + steps_from_sunrise) % 7]

    return {
        "day_ruler_key": day_ruler,
        "day_ruler_name": PLANET_NAMES_DE[day_ruler],
        "day_ruler_symbol": PLANET_SYMBOLS[day_ruler],
        "hour_ruler_key": hour_ruler,
        "hour_ruler_name": PLANET_NAMES_DE[hour_ruler],
        "hour_ruler_symbol": PLANET_SYMBOLS[hour_ruler],
        "hour_number": hour_idx + 1,
        "is_day_hour": is_day_hour,
        "period_label": "Tagstunde" if is_day_hour else "Nachtstunde",
        "span_start_utc": jd_to_utc_iso(span_start),
        "span_end_utc": jd_to_utc_iso(span_end),
    }


def _build_firdaria(
    birth_date: date,
    target_dt: date,
    is_day: bool,
) -> dict[str, Any]:
    seq = DIURNAL_FIRDARIA if is_day else NOCTURNAL_FIRDARIA
    age_years_raw = max(0.0, (target_dt - birth_date).days / 365.2425)
    cycle_num = int(age_years_raw // 75.0) + 1
    age_in_cycle = age_years_raw % 75.0

    periods: list[dict[str, Any]] = []
    cursor_yr = 0.0
    active_major: dict[str, Any] | None = None
    active_sub: dict[str, Any] | None = None

    for key in seq:
        dur = float(FIRDARIA_DURATIONS[key])
        end_yr = cursor_yr + dur
        is_active = cursor_yr <= age_in_cycle < end_yr

        sub_periods: list[dict[str, Any]] = []
        if key in CHALDEAN_ORDER:
            c_idx = CHALDEAN_ORDER.index(key)
            sub_dur = dur / 7.0
            for s_i in range(7):
                sub_key = CHALDEAN_ORDER[(c_idx + s_i) % 7]
                s_start = cursor_yr + s_i * sub_dur
                s_end = s_start + sub_dur
                sub_active = is_active and (s_start <= age_in_cycle < s_end)
                sub_entry = {
                    "key": sub_key,
                    "name": BODY_NAMES_DE[sub_key],
                    "symbol": BODY_SYMBOLS[sub_key],
                    "start_age": round(s_start, 2),
                    "end_age": round(s_end, 2),
                    "start_date": (birth_date + timedelta(days=round((s_start + (cycle_num - 1) * 75.0) * 365.2425))).isoformat(),
                    "end_date": (birth_date + timedelta(days=round((s_end + (cycle_num - 1) * 75.0) * 365.2425))).isoformat(),
                    "is_active": sub_active,
                }
                sub_periods.append(sub_entry)
                if sub_active:
                    active_sub = sub_entry

        entry = {
            "key": key,
            "name": BODY_NAMES_DE[key],
            "symbol": BODY_SYMBOLS[key],
            "duration_years": int(dur),
            "start_age": round(cursor_yr, 2),
            "end_age": round(end_yr, 2),
            "start_date": (birth_date + timedelta(days=round((cursor_yr + (cycle_num - 1) * 75.0) * 365.2425))).isoformat(),
            "end_date": (birth_date + timedelta(days=round((end_yr + (cycle_num - 1) * 75.0) * 365.2425))).isoformat(),
            "is_active": is_active,
            "sub_periods": sub_periods,
        }
        periods.append(entry)
        if is_active:
            active_major = entry
        cursor_yr = end_yr

    return {
        "cycle_number": cycle_num,
        "total_years": 75,
        "age_years": round(age_years_raw, 2),
        "target_date": target_dt.isoformat(),
        "sequence_type": "Tag-Firdaria (ab Sonne)" if is_day else "Nacht-Firdaria (ab Mond)",
        "active_major": active_major,
        "active_sub": active_sub,
        "periods": periods,
    }


def _score_place_dignities(lon: float, table: dict[str, Any]) -> dict[str, int]:
    zod = format_zodiac_position(lon)
    s_key = str(zod["sign_index"])
    deg_in_sign = zod["degree"] + zod["minute"] / 60.0 + zod["second"] / 3600.0
    scores = {p: 0 for p in CHALDEAN_ORDER}

    # Domizil (+5)
    dom = table["domicile"][s_key]
    scores[dom] += table["scoring"]["domicile"]

    # Erhöhung (+4)
    ex = table["exaltation"].get(s_key)
    if ex:
        scores[ex["planet"]] += table["scoring"]["exaltation"]

    # Triplizität (+3 für alle drei klassischen Triplizitätsherrscher nach Ibn Ezra)
    trip = table["triplicity"][zod["element"]]
    for role_key in ("day", "night", "participating"):
        scores[trip[role_key]] += table["scoring"]["triplicity"]

    # Ägyptische Grenze (+2)
    for end_deg, ruler in table["egyptian_terms"][s_key]:
        if deg_in_sign < float(end_deg) or end_deg == 30:
            scores[ruler] += table["scoring"]["term"]
            break

    # Chaldäischer Dekan (+1)
    face_idx = min(2, max(0, int(deg_in_sign // 10.0)))
    face_ruler = table["faces"][s_key][face_idx]
    scores[face_ruler] += table["scoring"]["face"]

    return scores


def calculate_persian_arabic(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    target_date: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Arabisch-Persische Astrologie: Firdaria (75 J.), Almuten Figuris (Ibn Ezra), Planetenstunde & 7 Hermetische Lose."""
    birth_date = date(int(year), int(month), int(day))
    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()

    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    birth_jd = float(time_info["jd_ut"])

    chart = calculate_chart(
        jd_ut=birth_jd,
        latitude=latitude,
        longitude=longitude,
        ephe_path=ephe_path,
        include_chiron=False,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    table = load_dignities()

    p_map = {p["key"]: p for p in chart["planets"]}
    sun_lon = float(p_map["sun"]["longitude"])
    moon_lon = float(p_map["moon"]["longitude"])
    venus_lon = float(p_map["venus"]["longitude"])
    mercury_lon = float(p_map["mercury"]["longitude"])
    mars_lon = float(p_map["mars"]["longitude"])
    jupiter_lon = float(p_map["jupiter"]["longitude"])
    saturn_lon = float(p_map["saturn"]["longitude"])
    ac_lon = float(chart["angles"]["AC"]["longitude"])

    is_day = ((sun_lon - ac_lon) % 360.0) >= 180.0
    sect_label = "Taggeburt (Diurnal)" if is_day else "Nachtgeburt (Nocturnal)"

    # 1. Planetenstunde & Tagesherrscher
    planetary_hour = _compute_planetary_hour(year, month, day, birth_jd, latitude, longitude)

    # 2. 7 Hermetische Lose (inkl. Fortuna & Spirit)
    fortuna_lon = ((ac_lon + moon_lon - sun_lon) if is_day else (ac_lon + sun_lon - moon_lon)) % 360.0
    spirit_lon = ((ac_lon + sun_lon - moon_lon) if is_day else (ac_lon + moon_lon - sun_lon)) % 360.0
    eros_lon = ((ac_lon + venus_lon - spirit_lon) if is_day else (ac_lon + spirit_lon - venus_lon)) % 360.0
    necessity_lon = ((ac_lon + fortuna_lon - mercury_lon) if is_day else (ac_lon + mercury_lon - fortuna_lon)) % 360.0
    courage_lon = ((ac_lon + fortuna_lon - mars_lon) if is_day else (ac_lon + mars_lon - fortuna_lon)) % 360.0
    victory_lon = ((ac_lon + jupiter_lon - spirit_lon) if is_day else (ac_lon + spirit_lon - jupiter_lon)) % 360.0
    nemesis_lon = ((ac_lon + fortuna_lon - saturn_lon) if is_day else (ac_lon + saturn_lon - fortuna_lon)) % 360.0

    lot_specs = [
        ("fortuna", "Glückslos (Pars Fortunae)", "⊗", fortuna_lon, "AC + Mond - Sonne" if is_day else "AC + Sonne - Mond", "Körper, Gesundheit, materielle Fügung"),
        ("spirit", "Geistlos (Pars Spiritus)", "☉", spirit_lon, "AC + Sonne - Mond" if is_day else "AC + Mond - Sonne", "Wille, Geist, Berufung und Handlungskraft"),
        ("eros", "Liebeslos (Pars Amoris)", "♡", eros_lon, "AC + Venus - Geist" if is_day else "AC + Geist - Venus", "Anziehung, Verlangen, Herzensverbindung"),
        ("necessity", "Los der Notwendigkeit", "⚖", necessity_lon, "AC + Fortuna - Merkur" if is_day else "AC + Merkur - Fortuna", "Pflicht, Bindung, karmische Rahmenbedingungen"),
        ("courage", "Los des Mutes (Pars Audaciae)", "⚔", courage_lon, "AC + Fortuna - Mars" if is_day else "AC + Mars - Fortuna", "Entschlossenheit, Durchsetzung, Tatkraft"),
        ("victory", "Los des Sieges (Pars Victoriae)", "🏆", victory_lon, "AC + Jupiter - Geist" if is_day else "AC + Geist - Jupiter", "Erfolg, Gelingen, Vertrauen und Aufstieg"),
        ("nemesis", "Schicksalslos (Pars Nemesis)", "♄", nemesis_lon, "AC + Fortuna - Saturn" if is_day else "AC + Saturn - Fortuna", "Prüfungen, Verborgenes, Ausgleich"),
    ]
    hermetic_lots: list[dict[str, Any]] = []
    for l_key, l_name, l_sym, l_lon, l_formula, l_theme in lot_specs:
        zod = format_zodiac_position(l_lon)
        disp = table["domicile"][str(zod["sign_index"])]
        hermetic_lots.append(
            {
                "key": l_key,
                "name": l_name,
                "symbol": l_sym,
                "formula": l_formula,
                "theme": l_theme,
                **zod,
                "dispositor_key": disp,
                "dispositor_name": PLANET_NAMES_DE[disp],
            }
        )

    # 3. Almuten Figuris (Abraham Ibn Ezra)
    syzygy = find_previous_syzygy_jd(birth_jd)
    syzygy_lon = float(syzygy["sun_longitude"] if is_day else syzygy["moon_longitude"]) if syzygy["type"] == "Vollmond" else float(syzygy["sun_longitude"])
    syzygy_zod = format_zodiac_position(syzygy_lon)

    vital_places = [
        ("sun", "Sonne", sun_lon),
        ("moon", "Mond", moon_lon),
        ("ascendant", "Aszendent", ac_lon),
        ("fortuna", "Glückslos", fortuna_lon),
        ("syzygy", f"Syzygie ({syzygy['type']})", syzygy_lon),
    ]

    place_scores = {p_id: _score_place_dignities(p_lon, table) for p_id, _, p_lon in vital_places}
    almuten_rows: list[dict[str, Any]] = []
    for planet in CHALDEAN_ORDER:
        vital_sum = sum(place_scores[p_id][planet] for p_id, _, _ in vital_places)
        day_bonus = 7 if planetary_hour["day_ruler_key"] == planet else 0
        hour_bonus = 6 if planetary_hour["hour_ruler_key"] == planet else 0
        total = vital_sum + day_bonus + hour_bonus
        almuten_rows.append(
            {
                "key": planet,
                "name": PLANET_NAMES_DE[planet],
                "symbol": PLANET_SYMBOLS[planet],
                "sun": place_scores["sun"][planet],
                "moon": place_scores["moon"][planet],
                "ascendant": place_scores["ascendant"][planet],
                "fortuna": place_scores["fortuna"][planet],
                "syzygy": place_scores["syzygy"][planet],
                "day_bonus": day_bonus,
                "hour_bonus": hour_bonus,
                "vital_total": vital_sum,
                "total": total,
            }
        )
    almuten_rows.sort(key=lambda r: (r["total"], r["vital_total"]), reverse=True)
    winner = almuten_rows[0]

    # 4. Firdaria-Lebenszeitachse (75 Jahre)
    firdaria = _build_firdaria(birth_date, target_dt, is_day)

    return {
        "source": "Arabisch-Persische Astrologie (Abu Ma'shar Firdaria · Ibn Ezra Almuten Figuris · Hermetische Lose)",
        "is_day_chart": is_day,
        "sect": sect_label,
        "planetary_hour": planetary_hour,
        "prenatal_syzygy": {
            "type": syzygy["type"],
            "utc_iso": syzygy["utc_iso"],
            "jd_ut": syzygy["jd_ut"],
            **syzygy_zod,
        },
        "almuten_figuris": {
            "winner": winner,
            "matrix": almuten_rows,
            "vital_places": [
                {"key": p_id, "label": p_lbl, **format_zodiac_position(p_lon)}
                for p_id, p_lbl, p_lon in vital_places
            ],
        },
        "hermetic_lots": hermetic_lots,
        "firdaria": firdaria,
    }
