"""Profi-Engine: Sekundärprogressionen, Sonnenbogen-Direktionen (Solar Arc), Solar Return & Lunar Return."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import swisseph as swe

from src.aspects import calculate_cross_aspects
from src.astro_math import (
    DEFAULT_SWE_FLAGS,
    find_body_longitude_jd,
    jd_to_utc_iso,
)
from src.calculator import (
    DEFAULT_EPHE_DIR,
    assign_house_with_sixth_rule,
    calculate_chart,
    format_zodiac_position,
)

TROPICAL_YEAR_DAYS = 365.24219

PROGRESSED_MOON_PHASES: tuple[tuple[float, float, str, str], ...] = (
    (0.0, 45.0, "Neumond-Phase", "Keimphase, instinktiver Aufbruch und neues 29,5-Jahres-Kapitel."),
    (45.0, 90.0, "Sichelmond-Phase", "Aufbau, erste Klärung und mutiges Herauslösen aus alten Mustern."),
    (90.0, 135.0, "Erstes Viertel", "Krise der Tat: Entscheidungen treffen, Strukturen aktiv formen."),
    (135.0, 180.0, "Zunehmende Buckelphase", "Verfeinerung, Reifung und bewusste Ausrichtung vor dem Höhepunkt."),
    (180.0, 225.0, "Vollmond-Phase", "Kulmination, Klarheit, Sichtbarkeit und Ernte in Beziehungen/Berufung."),
    (225.0, 270.0, "Verteilende Phase", "Erfahrung weitergeben, Sinn teilen und Erkenntnisse einordnen."),
    (270.0, 315.0, "Letztes Viertel", "Krise des Bewusstseins: Überholtes abbauen, Werte neu justieren."),
    (315.0, 360.0, "Balsamische Phase", "Innere Einkehr, Loslassen, Integration und stille Vorbereitung auf Neues."),
)


def _classify_moon_phase(sun_lon: float, moon_lon: float) -> dict[str, Any]:
    elong = (float(moon_lon) - float(sun_lon)) % 360.0
    for lo, hi, name, theme in PROGRESSED_MOON_PHASES:
        if lo <= elong < hi:
            return {"elongation_deg": round(elong, 2), "phase_name": name, "theme": theme}
    return {
        "elongation_deg": round(elong, 2),
        "phase_name": PROGRESSED_MOON_PHASES[0][2],
        "theme": PROGRESSED_MOON_PHASES[0][3],
    }


def _build_natal_targets(natal_chart: dict[str, Any]) -> list[dict[str, Any]]:
    targets = list(natal_chart["planets"])
    targets.append(
        {
            "key": "ac",
            "name": "Aszendent (AC)",
            "symbol": "AC",
            "longitude": float(natal_chart["angles"]["AC"]["longitude"]),
            "speed": 0.0,
        }
    )
    targets.append(
        {
            "key": "mc",
            "name": "Medium Coeli (MC)",
            "symbol": "MC",
            "longitude": float(natal_chart["angles"]["MC"]["longitude"]),
            "speed": 0.0,
        }
    )
    return targets


def _find_body_return_jd(
    swe_body: int,
    target_lon: float,
    start_jd: float,
    max_days: float,
    step_days: float,
) -> float:
    """Sucht den ersten vorwärtsgerichteten Durchgang von `swe_body` durch `target_lon` ab `start_jd`."""
    from src.astro_math import body_longitude, signed_angle_diff

    t_prev = float(start_jd)
    f_prev = signed_angle_diff(body_longitude(t_prev, swe_body, DEFAULT_SWE_FLAGS), target_lon)
    t_limit = t_prev + float(max_days)
    t_curr = t_prev + step_days

    while t_curr <= t_limit + 1e-9:
        t_probe = min(t_curr, t_limit)
        f_curr = signed_angle_diff(body_longitude(t_probe, swe_body, DEFAULT_SWE_FLAGS), target_lon)
        if abs(f_prev) < 60.0 and abs(f_curr) < 60.0 and f_prev <= 0.0 <= f_curr:
            return find_body_longitude_jd(swe_body, target_lon, t_prev, t_probe, flags=DEFAULT_SWE_FLAGS, tol_deg=1e-7)
        t_prev, f_prev = t_probe, f_curr
        t_curr += step_days

    raise RuntimeError(f"Kein Return für Körper {swe_body} im Fenster [{start_jd}, {t_limit}] gefunden.")


def _find_solar_return_jd(natal_sun_lon: float, natal_jd_ut: float, return_year: int) -> float:
    _, birth_month, birth_day, birth_hour = swe.revjul(float(natal_jd_ut), swe.GREG_CAL)
    safe_day = 28 if (birth_month == 2 and birth_day == 29) else birth_day
    approx_jd = swe.julday(int(return_year), int(birth_month), int(safe_day), float(birth_hour))
    return _find_body_return_jd(swe.SUN, natal_sun_lon, approx_jd - 3.0, max_days=7.0, step_days=0.5)


def _find_lunar_return_jds(natal_moon_lon: float, target_jd_ut: float) -> tuple[float, float]:
    """Findet die aktuell laufende (jüngste vor target_jd_ut) und die nächste Mondwiederkehr."""
    prev_jd = _find_body_return_jd(swe.MOON, natal_moon_lon, float(target_jd_ut) - 27.6, max_days=28.5, step_days=0.25)
    if prev_jd > float(target_jd_ut):
        prev_jd = _find_body_return_jd(swe.MOON, natal_moon_lon, prev_jd - 28.0, max_days=28.5, step_days=0.25)
    next_jd = _find_body_return_jd(swe.MOON, natal_moon_lon, prev_jd + 26.2, max_days=3.5, step_days=0.2)
    return prev_jd, next_jd


def calculate_progressions(
    natal_jd_ut: float,
    natal_lat: float,
    natal_lon: float,
    target_jd_ut: float,
    return_year: int | None = None,
    relocation_lat: float | None = None,
    relocation_lon: float | None = None,
    relocation_name: str | None = None,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Sekundärprogressionen, Sonnenbogen-Direktionen, Solar Return & Lunar Return."""
    natal_chart = calculate_chart(
        jd_ut=natal_jd_ut,
        latitude=natal_lat,
        longitude=natal_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    natal_by_key = {p["key"]: p for p in natal_chart["planets"]}
    natal_cusps = [float(h["longitude"]) for h in natal_chart["houses"]]
    natal_targets = _build_natal_targets(natal_chart)

    age_years = (float(target_jd_ut) - float(natal_jd_ut)) / TROPICAL_YEAR_DAYS
    jd_prog = float(natal_jd_ut) + age_years

    # 1. Sekundärprogressionen (1 Tag = 1 Lebensjahr)
    prog_chart = calculate_chart(
        jd_ut=jd_prog,
        latitude=natal_lat,
        longitude=natal_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    prog_by_key = {p["key"]: p for p in prog_chart["planets"]}
    prog_moon_phase = _classify_moon_phase(
        float(prog_by_key["sun"]["longitude"]),
        float(prog_by_key["moon"]["longitude"]),
    )

    prog_planets_detail: list[dict[str, Any]] = []
    for pp in prog_chart["planets"]:
        np = natal_by_key.get(pp["key"])
        nh = assign_house_with_sixth_rule(float(pp["longitude"]), natal_cusps)
        sign_changed = bool(np and np["sign"] != pp["sign"])
        motion_changed = bool(np and np["is_retrograde"] != pp["is_retrograde"])
        prog_planets_detail.append(
            {
                "key": pp["key"],
                "name": pp["name"],
                "symbol": pp["symbol"],
                "longitude": pp["longitude"],
                "sign": pp["sign"],
                "formatted": pp["formatted"],
                "is_retrograde": pp["is_retrograde"],
                "natal_sign": np["sign"] if np else pp["sign"],
                "natal_formatted": np["formatted"] if np else pp["formatted"],
                "natal_house": int(nh["interpretation_house"]),
                "sign_changed": sign_changed,
                "motion_changed": motion_changed,
            }
        )

    prog_cross = calculate_cross_aspects(
        outer_points=prog_chart["planets"],
        inner_points=natal_targets,
        profile="progression",
        include_minor=False,
    )

    # 2. Sonnenbogen-Direktionen (Solar Arc)
    natal_sun_lon = float(natal_by_key["sun"]["longitude"])
    prog_sun_lon = float(prog_by_key["sun"]["longitude"])
    solar_arc_deg = (prog_sun_lon - natal_sun_lon) % 360.0 if age_years >= 0 else -((natal_sun_lon - prog_sun_lon) % 360.0)

    solar_arc_points: list[dict[str, Any]] = []
    for nt in natal_targets:
        sa_lon = (float(nt["longitude"]) + solar_arc_deg) % 360.0
        zod = format_zodiac_position(sa_lon)
        nh = assign_house_with_sixth_rule(sa_lon, natal_cusps)
        solar_arc_points.append(
            {
                "key": nt["key"],
                "name": nt["name"],
                "symbol": nt["symbol"],
                "longitude": zod["longitude"],
                "sign": zod["sign"],
                "formatted": zod["formatted"],
                "natal_formatted": format_zodiac_position(float(nt["longitude"]))["formatted"],
                "natal_house": int(nh["interpretation_house"]),
                "speed": 0.0,
            }
        )

    sa_cross = calculate_cross_aspects(
        outer_points=solar_arc_points,
        inner_points=natal_targets,
        profile="progression",
        include_minor=False,
        max_orb_override=1.2,
    )

    # 3. Solar Return & 4. Lunar Return
    sr_year = int(return_year) if return_year is not None else int(swe.revjul(float(target_jd_ut), swe.GREG_CAL)[0])
    ret_lat = float(relocation_lat) if relocation_lat is not None else float(natal_lat)
    ret_lon = float(relocation_lon) if relocation_lon is not None else float(natal_lon)
    is_relocated = relocation_lat is not None and relocation_lon is not None

    sr_jd = _find_solar_return_jd(natal_sun_lon, natal_jd_ut, sr_year)
    sr_chart = calculate_chart(
        jd_ut=sr_jd,
        latitude=ret_lat,
        longitude=ret_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=False,
        include_aspects=True,
    )
    sr_sun_house = next((int(p["interpretation_house"]) for p in sr_chart["planets"] if p["key"] == "sun"), 1)
    sr_ac_in_natal = assign_house_with_sixth_rule(float(sr_chart["angles"]["AC"]["longitude"]), natal_cusps)
    sr_cross = calculate_cross_aspects(
        outer_points=sr_chart["planets"],
        inner_points=natal_targets,
        profile="transit",
        include_minor=False,
    )

    natal_moon_lon = float(natal_by_key["moon"]["longitude"])
    lr_jd, next_lr_jd = _find_lunar_return_jds(natal_moon_lon, target_jd_ut)
    lr_chart = calculate_chart(
        jd_ut=lr_jd,
        latitude=ret_lat,
        longitude=ret_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=False,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    lr_moon_house = next((int(p["interpretation_house"]) for p in lr_chart["planets"] if p["key"] == "moon"), 1)

    return {
        "system": "progressions",
        "system_name": "Progressionen, Sonnenbogen & Returns",
        "target_jd_ut": round(float(target_jd_ut), 6),
        "target_utc_iso": jd_to_utc_iso(target_jd_ut),
        "age_years": round(age_years, 3),
        "house_system": natal_chart["house_system"],
        "house_system_name": natal_chart["house_system_name"],
        "natal_chart": natal_chart,
        "secondary_progressions": {
            "progressed_jd_ut": round(jd_prog, 6),
            "progressed_ephemeris_utc": jd_to_utc_iso(jd_prog),
            "moon_phase": prog_moon_phase,
            "progressed_angles": prog_chart["angles"],
            "planets": prog_planets_detail,
            "chart": prog_chart,
            "cross_aspects": prog_cross["aspects"],
        },
        "solar_arc": {
            "arc_degrees": round(solar_arc_deg, 4),
            "points": solar_arc_points,
            "cross_aspects": sa_cross["aspects"],
        },
        "solar_return": {
            "year": sr_year,
            "exact_jd_ut": round(sr_jd, 6),
            "exact_utc_iso": jd_to_utc_iso(sr_jd),
            "is_relocated": is_relocated,
            "location_label": relocation_name if is_relocated and relocation_name else "Geburtsort",
            "latitude": ret_lat,
            "longitude": ret_lon,
            "sr_sun_house": sr_sun_house,
            "sr_ac_in_natal_house": int(sr_ac_in_natal["interpretation_house"]),
            "angles": sr_chart["angles"],
            "planets": sr_chart["planets"],
            "aspects": sr_chart.get("aspects", [])[:25],
            "cross_aspects": sr_cross["aspects"][:25],
        },
        "lunar_return": {
            "exact_jd_ut": round(lr_jd, 6),
            "exact_utc_iso": jd_to_utc_iso(lr_jd),
            "next_lunar_return_utc": jd_to_utc_iso(next_lr_jd),
            "lr_moon_house": lr_moon_house,
            "angles": lr_chart["angles"],
            "planets": lr_chart["planets"],
        },
    }
