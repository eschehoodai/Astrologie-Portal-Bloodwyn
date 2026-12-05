"""Profi-Engine: Transite & Live-Himmel (Bi-Wheel, VoC-Mond, Rückläufigkeiten, 30-Tage-Vorschau)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import swisseph as swe

from src.aspects import calculate_cross_aspects
from src.astro_math import (
    DEFAULT_SWE_FLAGS,
    body_longitude,
    calculate_void_of_course_moon,
    jd_to_utc_iso,
    signed_angle_diff,
)
from src.calculator import (
    DEFAULT_EPHE_DIR,
    assign_house_with_sixth_rule,
    calculate_chart,
    format_zodiac_position,
)

TIMELINE_TRANSIT_BODIES: tuple[tuple[str, str, str, int], ...] = (
    ("sun", "Sonne", "☉", swe.SUN),
    ("mercury", "Merkur", "☿", swe.MERCURY),
    ("venus", "Venus", "♀", swe.VENUS),
    ("mars", "Mars", "♂", swe.MARS),
    ("jupiter", "Jupiter", "♃", swe.JUPITER),
    ("saturn", "Saturn", "♄", swe.SATURN),
    ("uranus", "Uranus", "♅", swe.URANUS),
    ("neptune", "Neptun", "♆", swe.NEPTUNE),
    ("pluto", "Pluto", "♇", swe.PLUTO),
)

SLOW_TRANSIT_BODIES: tuple[tuple[str, str, str, int], ...] = (
    ("jupiter", "Jupiter", "♃", swe.JUPITER),
    ("saturn", "Saturn", "♄", swe.SATURN),
    ("uranus", "Uranus", "♅", swe.URANUS),
    ("neptune", "Neptun", "♆", swe.NEPTUNE),
    ("pluto", "Pluto", "♇", swe.PLUTO),
)

TIMELINE_MAJOR_ASPECTS: tuple[tuple[str, str, str, float, str], ...] = (
    ("conjunction", "Konjunktion", "☌", 0.0, "neutral"),
    ("sextile", "Sextil", "⚹", 60.0, "harmonisch"),
    ("square", "Quadrat", "□", 90.0, "spannend"),
    ("trine", "Trigon", "△", 120.0, "harmonisch"),
    ("opposition", "Opposition", "☍", 180.0, "spannend"),
)

NATAL_HOUSE_TRANSIT_THEMES: dict[int, str] = {
    1: "Identität, Auftreten, persönlicher Neubeginn",
    2: "Werte, Ressourcen, Finanzen, Selbstwert",
    3: "Kommunikation, Lernen, Alltag, Umfeld",
    4: "Zuhause, Wurzeln, Familie, innere Basis",
    5: "Kreativität, Lebensfreude, Liebe, Ausdruck",
    6: "Alltag, Arbeit, Gesundheit, Routinen",
    7: "Beziehungen, Partnerschaft, Begegnung",
    8: "Transformation, Tiefe, gemeinsame Ressourcen",
    9: "Horizont, Reisen, Weltbild, Weiterbildung",
    10: "Berufung, Karriere, öffentliche Sichtbarkeit",
    11: "Freundschaften, Netzwerke, Zukunftsvisionen",
    12: "Rückzug, Intuition, Abschluss, innere Klärung",
}


def _signed_aspect_error(lon_moving: float, lon_fixed: float, target_angle: float) -> float:
    """Vorzeichenbehafteter Abstand zum Zielwinkel (+target_angle oder -target_angle)."""
    diff = signed_angle_diff(lon_moving, lon_fixed)
    if target_angle == 0.0:
        return diff
    if target_angle == 180.0:
        return signed_angle_diff(lon_moving, (lon_fixed + 180.0) % 360.0)
    err_pos = signed_angle_diff(diff, target_angle)
    err_neg = signed_angle_diff(diff, -target_angle)
    return err_pos if abs(err_pos) <= abs(err_neg) else err_neg


def _scan_exact_transits(
    start_jd: float,
    days: int,
    natal_targets: list[dict[str, Any]],
    bodies: list[tuple[str, str, str, int]] | None = None,
    step_days: float = 0.5,
) -> list[dict[str, Any]]:
    """Scannt das Zeitfenster [start_jd, start_jd + days] nach exakten Transit-zu-Natal-Aspekten."""
    scan_bodies = bodies or TIMELINE_TRANSIT_BODIES
    n_steps = max(2, int(days / step_days))
    jds = [start_jd + i * step_days for i in range(n_steps + 1)]

    series: dict[str, list[float]] = {}
    for key, _, _, swe_id in scan_bodies:
        series[key] = [body_longitude(t, swe_id, DEFAULT_SWE_FLAGS) for t in jds]

    events: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, int]] = set()

    for t_key, t_name, t_sym, swe_id in scan_bodies:
        lons = series[t_key]
        for nt in natal_targets:
            n_key = nt["key"]
            n_lon = float(nt["longitude"])
            for asp_key, asp_name, asp_sym, angle, nature in TIMELINE_MAJOR_ASPECTS:
                # Für 60/90/120 separat beide Zweige (+angle und -angle) prüfen,
                # um Sprünge an der Mittellinie zu vermeiden.
                target_lons = (
                    [(n_lon + angle) % 360.0]
                    if angle in (0.0, 180.0)
                    else [(n_lon + angle) % 360.0, (n_lon - angle) % 360.0]
                )
                for target_lon in target_lons:
                    prev_err = signed_angle_diff(lons[0], target_lon)
                    for idx in range(1, len(jds)):
                        cur_err = signed_angle_diff(lons[idx], target_lon)
                        if (
                            abs(prev_err) < 25.0
                            and abs(cur_err) < 25.0
                            and ((prev_err <= 0.0 <= cur_err) or (cur_err <= 0.0 <= prev_err))
                        ):
                            lo, hi = jds[idx - 1], jds[idx]
                            flo = prev_err
                            for _ in range(28):
                                mid = 0.5 * (lo + hi)
                                fmid = signed_angle_diff(body_longitude(mid, swe_id, DEFAULT_SWE_FLAGS), target_lon)
                                if abs(fmid) < 1e-4 or abs(hi - lo) < 1e-6:
                                    lo = hi = mid
                                    break
                                if (flo <= 0.0 and fmid <= 0.0) or (flo > 0.0 and fmid > 0.0):
                                    lo = mid
                                    flo = fmid
                                else:
                                    hi = mid
                            hit_jd = 0.5 * (lo + hi)
                            if start_jd <= hit_jd <= start_jd + days:
                                dedup_key = (t_key, n_key, asp_key, int(round(hit_jd * 2)))
                                if dedup_key not in seen:
                                    seen.add(dedup_key)
                                    hit_lon = body_longitude(hit_jd, swe_id, DEFAULT_SWE_FLAGS)
                                    events.append(
                                        {
                                            "jd_ut": round(hit_jd, 6),
                                            "utc_iso": jd_to_utc_iso(hit_jd),
                                            "days_from_now": round(hit_jd - start_jd, 2),
                                            "transit_key": t_key,
                                            "transit_name": t_name,
                                            "transit_symbol": t_sym,
                                            "natal_key": n_key,
                                            "natal_name": nt["name"],
                                            "natal_symbol": nt["symbol"],
                                            "aspect_type": asp_key,
                                            "aspect_name": asp_name,
                                            "aspect_symbol": asp_sym,
                                            "nature": nature,
                                            "position": format_zodiac_position(hit_lon)["formatted"],
                                        }
                                    )
                        prev_err = cur_err

    events.sort(key=lambda e: e["jd_ut"])
    return events


def scan_slow_planet_year(
    start_jd: float,
    natal_targets: list[dict[str, Any]],
    cross_aspects: list[dict[str, Any]],
    days: int = 365,
) -> dict[str, Any]:
    """Scannt Langsamläufer (Jupiter–Pluto) über 12 Monate inkl. Retrograd-Mehrfachüberläufen."""
    slow_keys = {b[0] for b in SLOW_TRANSIT_BODIES}
    active_now = [
        a for a in cross_aspects
        if a.get("outer_key") in slow_keys and float(a.get("orb", 99.0)) <= 2.5
    ]

    upcoming = _scan_exact_transits(
        start_jd=start_jd,
        days=days,
        natal_targets=natal_targets,
        bodies=SLOW_TRANSIT_BODIES,
        step_days=5.0,
    )

    # Mehrfachüberläufe (1/3, 2/3 R, 3/3) pro (transit_key, natal_key, aspect_type) markieren
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for ev in upcoming:
        gk = (ev["transit_key"], ev["natal_key"], ev["aspect_type"])
        groups.setdefault(gk, []).append(ev)

    for gk, items in groups.items():
        total = len(items)
        for idx, item in enumerate(items, start=1):
            item["pass_index"] = idx
            item["total_passes"] = total
            if total > 1:
                swe_id = next(b[3] for b in SLOW_TRANSIT_BODIES if b[0] == item["transit_key"])
                vals, _ = swe.calc_ut(item["jd_ut"], swe_id, DEFAULT_SWE_FLAGS)
                is_ret = float(vals[3]) < 0.0
                item["is_retrograde_pass"] = is_ret
                item["pass_label"] = f"Überlauf {idx}/{total}" + (" (Rückläufig)" if is_ret else "")
            else:
                item["is_retrograde_pass"] = False
                item["pass_label"] = "Einmaliger Überlauf"

    return {
        "active_now": active_now,
        "upcoming_12m": upcoming[:80],
        "upcoming_total": len(upcoming),
        "window_days": days,
    }


def calculate_transits(
    natal_jd_ut: float,
    natal_lat: float,
    natal_lon: float,
    transit_jd_ut: float,
    house_system: str | bytes = b"P",
    timeline_days: int = 30,
    include_yearly_slow: bool = True,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Live-/Ziel-Transite gegen das Geburtshoroskop inkl. Bi-Wheel-Daten & 30-Tage-Vorschau."""
    natal_chart = calculate_chart(
        jd_ut=natal_jd_ut,
        latitude=natal_lat,
        longitude=natal_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=True,
        include_aspects=False,
    )
    transit_chart = calculate_chart(
        jd_ut=transit_jd_ut,
        latitude=natal_lat,
        longitude=natal_lon,
        house_system=house_system,
        ephe_path=ephe_path,
        include_chiron=True,
        include_pholus=False,
        include_lilith=True,
        include_aspects=False,
    )

    natal_cusps = [float(h["longitude"]) for h in natal_chart["houses"]]
    natal_targets: list[dict[str, Any]] = list(natal_chart["planets"])
    natal_targets.append(
        {
            "key": "ac",
            "name": "Aszendent (AC)",
            "symbol": "AC",
            "longitude": float(natal_chart["angles"]["AC"]["longitude"]),
            "speed": 0.0,
        }
    )
    natal_targets.append(
        {
            "key": "mc",
            "name": "Medium Coeli (MC)",
            "symbol": "MC",
            "longitude": float(natal_chart["angles"]["MC"]["longitude"]),
            "speed": 0.0,
        }
    )

    cross = calculate_cross_aspects(
        outer_points=transit_chart["planets"],
        inner_points=natal_targets,
        profile="transit",
        include_minor=False,
    )

    # Transitplaneten in Natal-Häusern + Rückläufigkeits-/Stationsmonitor
    transit_in_natal_houses: list[dict[str, Any]] = []
    retrogrades: list[dict[str, Any]] = []
    for tp in transit_chart["planets"]:
        nh = assign_house_with_sixth_rule(float(tp["longitude"]), natal_cusps)
        house_num = int(nh["interpretation_house"])
        speed = float(tp.get("speed", 0.0))
        is_stationary = tp["key"] not in ("sun", "moon", "true_node", "lilith") and abs(speed) < 0.05
        transit_in_natal_houses.append(
            {
                "key": tp["key"],
                "name": tp["name"],
                "symbol": tp["symbol"],
                "longitude": tp["longitude"],
                "sign": tp["sign"],
                "formatted": tp["formatted"],
                "speed": tp["speed"],
                "is_retrograde": tp["is_retrograde"],
                "is_stationary": is_stationary,
                "natal_house": house_num,
                "natal_house_theme": NATAL_HOUSE_TRANSIT_THEMES.get(house_num, ""),
            }
        )
        if tp["key"] not in ("true_node", "lilith") and (tp["is_retrograde"] or is_stationary):
            retrogrades.append(
                {
                    "key": tp["key"],
                    "name": tp["name"],
                    "symbol": tp["symbol"],
                    "formatted": tp["formatted"],
                    "speed": tp["speed"],
                    "status": "Stationär" if is_stationary else "Rückläufig (R)",
                    "natal_house": house_num,
                }
            )

    voc_moon = calculate_void_of_course_moon(transit_jd_ut, flags=DEFAULT_SWE_FLAGS)

    # 30-Tage-Vorschau auf die Kern-Natalfaktoren (Sonne..Pluto + AC + MC)
    core_natal_keys = {"sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto", "ac", "mc"}
    core_natal = [p for p in natal_targets if p["key"] in core_natal_keys]
    timeline_clamped = max(7, min(60, int(timeline_days)))
    timeline = _scan_exact_transits(transit_jd_ut, timeline_clamped, core_natal)

    top_aspect = cross["aspects"][0] if cross["aspects"] else None
    return {
        "system": "transits",
        "system_name": "Transite & Live-Himmel",
        "natal_jd_ut": round(natal_jd_ut, 6),
        "transit_jd_ut": round(transit_jd_ut, 6),
        "transit_utc_iso": jd_to_utc_iso(transit_jd_ut),
        "house_system": natal_chart["house_system"],
        "house_system_name": natal_chart["house_system_name"],
        "natal_chart": natal_chart,
        "transit_chart": transit_chart,
        "transit_planets_in_natal_houses": transit_in_natal_houses,
        "cross_aspects": cross["aspects"],
        "aspect_summary": {
            "total": cross["total_aspects"],
            "counts_by_type": cross["counts_by_type"],
            "counts_by_nature": cross["counts_by_nature"],
            "strongest_aspect": top_aspect,
        },
        "retrogrades": retrogrades,
        "void_of_course_moon": voc_moon,
        "timeline_days": timeline_clamped,
        "timeline": timeline[:60],
        "timeline_total": len(timeline),
        "slow_year": (
            scan_slow_planet_year(transit_jd_ut, core_natal, cross["aspects"], days=365)
            if include_yearly_slow
            else None
        ),
    }
