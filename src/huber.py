"""Huber-Schule (API) Engine: Zwingend Koch-Häuser, Alterspunkt, Talpunkt-Kurve, Häuser- & Mondknotenhoroskop."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import angular_distance
from src.aspects import calculate_aspects
from src.calculator import (
    BODIES,
    assign_house_with_sixth_rule,
    format_zodiac_position,
)
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

HUBER_BODY_KEYS = (
    "sun", "moon", "mercury", "venus", "mars",
    "jupiter", "saturn", "uranus", "neptune", "pluto", "true_node",
)
HUBER_BODIES = tuple(b for b in BODIES if b.key in HUBER_BODY_KEYS)

# Goldener Schnitt für Huber-Intensitätskurve im Koch-Haus
INVERTPUNKT_FRACTION = 0.381966
TALPUNKT_FRACTION = 0.618034
TROPICAL_YEAR_DAYS = 365.2425

AP_ASPECT_ANGLES: tuple[tuple[str, str, float, str], ...] = (
    ("Konjunktion", "☌", 0.0, "gelb"),
    ("Halbsextil", "⚺", 30.0, "gruen"),
    ("Sextil", "⚹", 60.0, "blau"),
    ("Quadrat", "□", 90.0, "rot"),
    ("Trigon", "△", 120.0, "blau"),
    ("Quinkunx", "⚻", 150.0, "gruen"),
    ("Opposition", "☍", 180.0, "rot"),
)


def _classify_house_zone(fraction: float) -> str:
    if fraction < 0.14:
        return "Hausspitze (starke Außenwirkung)"
    if fraction < 0.33:
        return "Aktive Expansionszone"
    if fraction < 0.44:
        return "Invertpunkt (~38,2% · Wendepunkt)"
    if fraction < 0.56:
        return "Übergang zum Talpunkt"
    if fraction < 0.72:
        return "Talpunkt (~61,8% · Verinnerlichung)"
    if fraction < 5.0 / 6.0:
        return "Aufstiegszone"
    return "Stressbereich vor nächster Spitze"


def _resolve_target_jd(birth_jd: float, target_date_iso: str | None, target_jd: float | None) -> tuple[float, str]:
    if target_jd is not None:
        yr, mo, dy, hr = swe.revjul(float(target_jd), swe.GREG_CAL)
        return float(target_jd), f"{int(yr):04d}-{int(mo):02d}-{int(dy):02d}"
    if target_date_iso and target_date_iso.strip():
        dt = datetime.strptime(target_date_iso.strip()[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        t_jd = float(swe.julday(dt.year, dt.month, dt.day, 12.0))
        return t_jd, dt.strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc)
    t_jd = float(swe.julday(now.year, now.month, now.day, now.hour + now.minute / 60.0))
    return t_jd, now.strftime("%Y-%m-%d")


def _coherence_analysis(planets: list[dict[str, Any]], aspects: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [p["key"] for p in planets]
    adj: dict[str, set[str]] = {k: set() for k in keys}
    for asp in aspects:
        a, b = asp["planet_a_key"], asp["planet_b_key"]
        if a in adj and b in adj:
            adj[a].add(b)
            adj[b].add(a)

    visited: set[str] = set()
    components: list[list[str]] = []
    for k in keys:
        if k in visited:
            continue
        comp: list[str] = []
        q = deque([k])
        visited.add(k)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        components.append(comp)

    isolated = [c[0] for c in components if len(c) == 1]
    connected_groups = [c for c in components if len(c) > 1]
    if len(connected_groups) <= 1 and not isolated:
        coherence_label = "Geschlossenes Aspektbild (hohe innere Kohärenz)"
    elif isolated and len(connected_groups) <= 1:
        coherence_label = f"Fast geschlossen ({len(isolated)} unangeschlossener Punkt)"
    else:
        coherence_label = f"Geteiltes Aspektbild ({len(connected_groups)} Teilfiguren, {len(isolated)} isoliert)"

    return {
        "component_count": len(connected_groups),
        "isolated_keys": isolated,
        "isolated_names": [p["name"] for p in planets if p["key"] in isolated],
        "coherence_label": coherence_label,
    }


def calculate_huber(
    jd_ut: float,
    latitude: float,
    longitude: float,
    target_date_iso: str | None = None,
    target_jd: float | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das vollständige Huber-Schule-Horoskop (Koch-Häuser, Alterspunkt, Talpunkte, HH & MKH)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    # Zwingend Koch-Häuser (b"K") gemäß Huber-Schule (API)
    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), b"K")
    cusps = [float(c) % 360.0 for c in cusps_raw[:12]]

    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0
    dc_lon = (ac_lon + 180.0) % 360.0
    ic_lon = (mc_lon + 180.0) % 360.0

    planets: list[dict[str, Any]] = []
    for spec in HUBER_BODIES:
        vals, ret_flag = swe.calc_ut(jd_ut, spec.swe_id, flags)
        if not (ret_flag & swe.FLG_SWIEPH):
            raise RuntimeError(f"FLG_SWIEPH nicht aktiv für {spec.name_de}.")
        lon = float(vals[0]) % 360.0
        speed = float(vals[3])
        zod = format_zodiac_position(lon)
        h_info = assign_house_with_sixth_rule(lon, cusps)
        zone = _classify_house_zone(h_info["house_fraction"])
        planets.append(
            {
                "key": spec.key,
                "name": spec.name_de,
                "symbol": spec.symbol,
                "speed": round(speed, 6),
                "is_retrograde": speed < 0.0,
                **zod,
                **h_info,
                "huber_zone": zone,
            }
        )

    # 1. Häuser mit Invertpunkt & Talpunkt
    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    houses: list[dict[str, Any]] = []
    for idx, cusp_lon in enumerate(cusps, start=1):
        next_cusp = cusps[idx % 12]
        span = (next_cusp - cusp_lon) % 360.0
        inv_lon = (cusp_lon + span * INVERTPUNKT_FRACTION) % 360.0
        tal_lon = (cusp_lon + span * TALPUNKT_FRACTION) % 360.0
        houses.append(
            {
                "house": idx,
                "axis": axis_labels.get(idx),
                "span_deg": round(span, 2),
                **format_zodiac_position(cusp_lon),
                "invertpunkt": format_zodiac_position(inv_lon)["formatted"],
                "talpunkt": format_zodiac_position(tal_lon)["formatted"],
            }
        )

    # 2. Alterspunkt (AP): 6 Jahre pro Koch-Haus ab AC (inkl. IEEE-754-Epsilon für exakte 6J-/72J-Grenzen)
    eff_target_jd, eff_date_str = _resolve_target_jd(jd_ut, target_date_iso, target_jd)
    age_years = max(0.0, (eff_target_jd - float(jd_ut)) / TROPICAL_YEAR_DAYS)
    age_eps = age_years + 1e-8
    cycle_number = int(age_eps // 72.0) + 1
    age_in_cycle = age_eps % 72.0
    ap_house = min(12, int(age_in_cycle // 6.0) + 1)
    ap_frac = max(0.0, (age_in_cycle % 6.0) / 6.0)

    cusp_start = cusps[ap_house - 1]
    cusp_next = cusps[ap_house % 12]
    ap_span = (cusp_next - cusp_start) % 360.0
    ap_lon = (cusp_start + ap_frac * ap_span) % 360.0
    ap_zod = format_zodiac_position(ap_lon)
    ap_zone = _classify_house_zone(ap_frac)

    # Aktuelle AP-Aspekte (Orbis <= 2.0°)
    ap_aspects: list[dict[str, Any]] = []
    for p in planets:
        dist = angular_distance(ap_lon, p["longitude"])
        for asp_name, asp_sym, asp_deg, color in AP_ASPECT_ANGLES:
            orb = abs(dist - asp_deg)
            if orb <= 2.0:
                ap_aspects.append(
                    {
                        "planet_key": p["key"],
                        "planet_name": p["name"],
                        "planet_symbol": p["symbol"],
                        "aspect": asp_name,
                        "symbol": asp_sym,
                        "huber_color": color,
                        "orb": round(orb, 2),
                    }
                )
    ap_aspects.sort(key=lambda x: x["orb"])

    age_point = {
        "target_date": eff_date_str,
        "age_years": round(age_years, 3),
        "cycle_number": cycle_number,
        "house": ap_house,
        "house_fraction": round(ap_frac, 4),
        "years_in_house": round(age_in_cycle % 6.0, 2),
        "years_until_next_house": round(6.0 - (age_in_cycle % 6.0), 2),
        "zone": ap_zone,
        **ap_zod,
        "active_aspects": ap_aspects,
    }

    # 3. Häuserhoroskop (äquale Transformation auf 12x 30°-Häuser)
    house_chart_planets: list[dict[str, Any]] = []
    for p in planets:
        hh_lon = ((p["geometric_house"] - 1) * 30.0 + p["house_fraction"] * 30.0) % 360.0
        house_chart_planets.append(
            {
                "key": p["key"],
                "name": p["name"],
                "symbol": p["symbol"],
                "speed": p["speed"],
                "geometric_house": p["geometric_house"],
                **format_zodiac_position(hh_lon),
            }
        )
    hh_aspects = calculate_aspects(house_chart_planets, profile="huber", include_minor=True)

    # 4. Mondknotenhoroskop (Spiegelung am Wahren Mondknoten als 0° Widder / H1)
    nn_lon = next(p["longitude"] for p in planets if p["key"] == "true_node")
    mkh_planets: list[dict[str, Any]] = []
    for p in planets:
        mkh_lon = (nn_lon - p["longitude"]) % 360.0
        mkh_house = int(mkh_lon // 30.0) + 1
        mkh_planets.append(
            {
                "key": p["key"],
                "name": p["name"],
                "symbol": p["symbol"],
                "mkh_house": mkh_house,
                **format_zodiac_position(mkh_lon),
            }
        )

    # 5. Radix-Aspektbild (Huber-Farben)
    asp = calculate_aspects(planets, profile="huber", include_minor=True)
    coherence = _coherence_analysis(planets, asp["aspects"])

    angles = {
        "AC": format_zodiac_position(ac_lon),
        "MC": format_zodiac_position(mc_lon),
        "DC": format_zodiac_position(dc_lon),
        "IC": format_zodiac_position(ic_lon),
    }

    return {
        "house_system": "K",
        "house_system_name": "Koch (zwingend für Huber-Schule / API)",
        "ephemeris_source": "Swiss Ephemeris (NASA JPL DE431/DE441) · Huber-Schule (API)",
        "angles": angles,
        "houses": houses,
        "planets": planets,
        "age_point": age_point,
        "house_chart": {
            "description": "Äquale Transformation der Koch-Häuser auf 30°-Felder (Umwelt-/Prägungsbild)",
            "planets": house_chart_planets,
            "aspect_summary": {
                "total": hh_aspects["total_aspects"],
                "counts_by_color": hh_aspects["counts_by_color"],
                "patterns": hh_aspects["patterns"],
            },
        },
        "nodal_chart": {
            "description": "Mondknotenhoroskop (Spiegelung am Wahren Mondknoten · unbewusste Schatten-/Vergangenheitsstruktur)",
            "planets": mkh_planets,
        },
        "aspects": asp["aspects"],
        "aspect_patterns": asp["patterns"],
        "aspect_summary": {
            "profile": "huber",
            "total": asp["total_aspects"],
            "counts_by_type": asp["counts_by_type"],
            "counts_by_color": asp["counts_by_color"],
            **coherence,
        },
    }
