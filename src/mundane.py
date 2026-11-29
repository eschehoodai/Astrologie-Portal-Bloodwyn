"""Mundanastrologie-Engine: Kuratierte Staatshoroskope, Widder-Ingress, Finsternisse & Große Zyklen."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.aspects import calculate_aspects
from src.astro_math import angular_distance, find_body_longitude_jd, jd_to_utc_iso
from src.calculator import BODIES, assign_house_with_sixth_rule, format_zodiac_position
from src.ephemeris_setup import DEFAULT_EPHE_DIR, PROJECT_ROOT, ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

MUNDANE_STATES_PATH = PROJECT_ROOT / "data" / "mundane_charts.json"
OUTER_TRANSIT_BODIES = (
    ("jupiter", swe.JUPITER, "Jupiter", "♃"),
    ("saturn", swe.SATURN, "Saturn", "♄"),
    ("uranus", swe.URANUS, "Uranus", "♅"),
    ("neptune", swe.NEPTUNE, "Neptun", "♆"),
    ("pluto", swe.PLUTO, "Pluto", "♇"),
)


@lru_cache(maxsize=1)
def load_mundane_states() -> dict[str, Any]:
    """Lädt die kuratierten Staatsgründungsdaten aus data/mundane_charts.json."""
    return json.loads(MUNDANE_STATES_PATH.read_text(encoding="utf-8"))


def get_mundane_states_list() -> list[dict[str, Any]]:
    return load_mundane_states()["states"]


def _calc_mundane_chart(jd_ut: float, latitude: float, longitude: float, year_hint: int) -> dict[str, Any]:
    # Für Jahre vor 1800 (z. B. USA 1776) automatisch Moshier-Fallback nutzen, da sepl_18 1800-2399 abdeckt
    flags = (swe.FLG_SWIEPH if 1800 <= year_hint <= 2399 else swe.FLG_MOSEPH) | swe.FLG_SPEED
    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), b"P")
    cusps = [float(c) % 360.0 for c in cusps_raw[:12]]
    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0

    planets: list[dict[str, Any]] = []
    for spec in BODIES:
        if spec.optional and spec.key != "chiron":
            continue
        if year_hint < 1800 and spec.key == "chiron":
            continue
        vals, _ = swe.calc_ut(jd_ut, spec.swe_id, flags)
        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        planets.append(
            {
                "key": spec.key,
                "name": spec.name_de,
                "symbol": spec.symbol,
                "speed": round(speed, 6),
                "is_retrograde": speed < 0.0,
                **format_zodiac_position(lon),
                **assign_house_with_sixth_rule(lon, cusps),
            }
        )

    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    houses = [
        {"house": idx, "axis": axis_labels.get(idx), **format_zodiac_position(c)}
        for idx, c in enumerate(cusps, start=1)
    ]
    angles = {
        "AC": format_zodiac_position(ac_lon),
        "MC": format_zodiac_position(mc_lon),
        "DC": format_zodiac_position((ac_lon + 180.0) % 360.0),
        "IC": format_zodiac_position((mc_lon + 180.0) % 360.0),
    }
    asp = calculate_aspects(planets, profile="western", include_minor=False)
    return {
        "house_system": "P",
        "house_system_name": "Placidus",
        "angles": angles,
        "houses": houses,
        "planets": planets,
        "aspects": asp["aspects"],
        "aspect_patterns": asp["patterns"],
    }


def _classify_solar_eclipse(retflag: int) -> str:
    if retflag & getattr(swe, "ECL_TOTAL", 4):
        return "Totale Sonnenfinsternis"
    if retflag & getattr(swe, "ECL_ANNULAR_TOTAL", 32):
        return "Hybride Sonnenfinsternis"
    if retflag & getattr(swe, "ECL_ANNULAR", 8):
        return "Ringförmige Sonnenfinsternis"
    return "Partielle Sonnenfinsternis"


def _classify_lunar_eclipse(retflag: int) -> str:
    if retflag & getattr(swe, "ECL_TOTAL", 4):
        return "Totale Mondfinsternis"
    if retflag & getattr(swe, "ECL_PARTIAL", 16):
        return "Partielle Mondfinsternis"
    return "Halbschatten-Mondfinsternis"


def _find_year_eclipses(target_year: int) -> list[dict[str, Any]]:
    start_jd = float(swe.julday(target_year, 1, 1, 0.0))
    end_jd = float(swe.julday(target_year + 1, 1, 1, 0.0))
    flags = swe.FLG_SWIEPH
    eclipses: list[dict[str, Any]] = []

    # Sonnenfinsternisse
    cur = start_jd
    for _ in range(6):
        retflag, tret = swe.sol_eclipse_when_glob(cur, flags)
        max_jd = float(tret[0])
        if max_jd >= end_jd:
            break
        sun_lon = float(swe.calc_ut(max_jd, swe.SUN, flags)[0][0]) % 360.0
        eclipses.append(
            {
                "kind": "solar",
                "type_de": _classify_solar_eclipse(retflag),
                "jd_ut": round(max_jd, 6),
                "utc_iso": jd_to_utc_iso(max_jd),
                "zodiac": format_zodiac_position(sun_lon)["formatted"],
            }
        )
        cur = max_jd + 20.0

    # Mondfinsternisse
    cur = start_jd
    for _ in range(6):
        retflag, tret = swe.lun_eclipse_when(cur, flags)
        max_jd = float(tret[0])
        if max_jd >= end_jd:
            break
        moon_lon = float(swe.calc_ut(max_jd, swe.MOON, flags)[0][0]) % 360.0
        eclipses.append(
            {
                "kind": "lunar",
                "type_de": _classify_lunar_eclipse(retflag),
                "jd_ut": round(max_jd, 6),
                "utc_iso": jd_to_utc_iso(max_jd),
                "zodiac": format_zodiac_position(moon_lon)["formatted"],
            }
        )
        cur = max_jd + 20.0

    eclipses.sort(key=lambda e: e["jd_ut"])
    return eclipses


def _compute_major_cycles(target_year: int) -> list[dict[str, Any]]:
    mid_jd = float(swe.julday(target_year, 6, 21, 12.0))
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    pairs = (
        ("jupiter", swe.JUPITER, "Jupiter", "saturn", swe.SATURN, "Saturn", "Großer Gesellschaftszyklus (~20 J.)"),
        ("saturn", swe.SATURN, "Saturn", "uranus", swe.URANUS, "Uranus", "Ordnung vs. Umbruch (~45 J.)"),
        ("saturn", swe.SATURN, "Saturn", "neptune", swe.NEPTUNE, "Neptun", "Realität & Vision (~36 J.)"),
        ("uranus", swe.URANUS, "Uranus", "pluto", swe.PLUTO, "Pluto", "Epochenwandel (~127 J.)"),
    )
    cycles: list[dict[str, Any]] = []
    for _ka, id_a, na, _kb, id_b, nb, theme in pairs:
        la = float(swe.calc_ut(mid_jd, id_a, flags)[0][0]) % 360.0
        lb = float(swe.calc_ut(mid_jd, id_b, flags)[0][0]) % 360.0
        sep = (la - lb) % 360.0
        phase = "Zunehmend (Wachstum)" if sep < 180.0 else "Abnehmend (Konsolidierung)"
        cycles.append(
            {
                "pair": f"{na} – {nb}",
                "theme": theme,
                "pos_a": format_zodiac_position(la)["formatted"],
                "pos_b": format_zodiac_position(lb)["formatted"],
                "separation_deg": round(sep, 2),
                "phase": phase,
            }
        )
    return cycles


def calculate_mundane(
    mode: str = "state",
    state_id: str = "germany_1990",
    target_year: int = 2026,
    latitude: float = 52.52,
    longitude: float = 13.405,
    timezone_name: str = "Europe/Berlin",
    location_label: str = "Berlin, Deutschland",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Mundanhoroskope: Staatsgründung inkl. Transite (Modus A) oder Widder-Ingress & Finsternisse (Modus B)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))

    m_mode = "event" if str(mode).strip().lower() == "event" else "state"
    t_year = int(target_year)

    if m_mode == "state":
        states = get_mundane_states_list()
        state = next((s for s in states if s["id"] == state_id), states[0])
        time_info = convert_local_to_utc_and_jd(
            state["year"], state["month"], state["day"], state["hour"], state["minute"], state["timezone"]
        )
        chart = _calc_mundane_chart(time_info["jd_ut"], state["latitude"], state["longitude"], state["year"])

        # Transite für target_year (Mittsommer oder aktuell)
        now = datetime.now(timezone.utc)
        tr_jd = (
            float(swe.julday(now.year, now.month, now.day, 12.0))
            if t_year == now.year
            else float(swe.julday(t_year, 6, 21, 12.0))
        )
        flags = swe.FLG_SWIEPH | swe.FLG_SPEED
        transits: list[dict[str, Any]] = []
        aspect_defs = (("Konjunktion", "☌", 0.0), ("Quadrat", "□", 90.0), ("Trigon", "△", 120.0), ("Opposition", "☍", 180.0))
        for _tk, tid, tname, tsym in OUTER_TRANSIT_BODIES:
            tlon = float(swe.calc_ut(tr_jd, tid, flags)[0][0]) % 360.0
            for np in chart["planets"][:7]:
                dist = angular_distance(tlon, np["longitude"])
                for aname, asym, adeg in aspect_defs:
                    orb = abs(dist - adeg)
                    if orb <= 2.5:
                        transits.append(
                            {
                                "transit_planet": f"{tsym} {tname}",
                                "transit_pos": format_zodiac_position(tlon)["formatted"],
                                "aspect": f"{asym} {aname}",
                                "natal_planet": f"{np['symbol']} {np['name']}",
                                "orb": round(orb, 2),
                            }
                        )
        transits.sort(key=lambda x: x["orb"])

        return {
            "mode": "state",
            "mode_label": f"Staatshoroskop: {state['name']}",
            "state": state,
            "metadata": {**time_info, "latitude": state["latitude"], "longitude": state["longitude"]},
            "target_year": t_year,
            **chart,
            "transits": transits[:18],
            "eclipses": _find_year_eclipses(t_year),
            "major_cycles": _compute_major_cycles(t_year),
        }

    # Modus B: Widder-Ingress, Finsternisse & Große Zyklen am gewählten Ort
    lo = float(swe.julday(t_year, 3, 18, 0.0))
    hi = float(swe.julday(t_year, 3, 23, 0.0))
    ingress_jd = find_body_longitude_jd(swe.SUN, 0.0, lo, hi, tol_deg=1e-7)
    ingress_utc = jd_to_utc_iso(ingress_jd)
    chart = _calc_mundane_chart(ingress_jd, latitude, longitude, t_year)

    return {
        "mode": "event",
        "mode_label": f"Widder-Ingress & Zeitqualität {t_year} ({location_label or 'Gewählter Ort'})",
        "target_year": t_year,
        "location_label": location_label or f"{latitude:.2f}°, {longitude:.2f}°",
        "timezone": timezone_name,
        "aries_ingress": {
            "jd_ut": round(ingress_jd, 6),
            "utc_iso": ingress_utc,
            "sun_longitude": chart["planets"][0]["longitude"],
        },
        "metadata": {
            "jd_ut": ingress_jd,
            "utc_display": ingress_utc,
            "local_iso": ingress_utc,
            "dst_status": "UTC",
            "utc_offset": "+00:00",
            "latitude": latitude,
            "longitude": longitude,
        },
        **chart,
        "eclipses": _find_year_eclipses(t_year),
        "major_cycles": _compute_major_cycles(t_year),
    }
