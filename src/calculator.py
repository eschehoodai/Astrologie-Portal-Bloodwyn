"""Astronomische und astrologische Berechnungs-Engine auf Basis von Swiss Ephemeris."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import swisseph as swe

from src.aspects import calculate_aspects
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

ZODIAC_SIGNS: tuple[tuple[str, str, str], ...] = (
    ("Widder", "♈\uFE0E", "Feuer"),
    ("Stier", "♉\uFE0E", "Erde"),
    ("Zwillinge", "♊\uFE0E", "Luft"),
    ("Krebs", "♋\uFE0E", "Wasser"),
    ("Löwe", "♌\uFE0E", "Feuer"),
    ("Jungfrau", "♍\uFE0E", "Erde"),
    ("Waage", "♎\uFE0E", "Luft"),
    ("Skorpion", "♏\uFE0E", "Wasser"),
    ("Schütze", "♐\uFE0E", "Feuer"),
    ("Steinbock", "♑\uFE0E", "Erde"),
    ("Wassermann", "♒\uFE0E", "Luft"),
    ("Fische", "♓\uFE0E", "Wasser"),
)

SIGN_MODALITIES: tuple[str, ...] = (
    "Kardinal",
    "Fix",
    "Veränderlich",
    "Kardinal",
    "Fix",
    "Veränderlich",
    "Kardinal",
    "Fix",
    "Veränderlich",
    "Kardinal",
    "Fix",
    "Veränderlich",
)

SIGN_RULERS: dict[str, dict[str, str]] = {
    "Widder": {"modern": "mars", "traditional": "mars"},
    "Stier": {"modern": "venus", "traditional": "venus"},
    "Zwillinge": {"modern": "mercury", "traditional": "mercury"},
    "Krebs": {"modern": "moon", "traditional": "moon"},
    "Löwe": {"modern": "sun", "traditional": "sun"},
    "Jungfrau": {"modern": "mercury", "traditional": "mercury"},
    "Waage": {"modern": "venus", "traditional": "venus"},
    "Skorpion": {"modern": "pluto", "traditional": "mars"},
    "Schütze": {"modern": "jupiter", "traditional": "jupiter"},
    "Steinbock": {"modern": "saturn", "traditional": "saturn"},
    "Wassermann": {"modern": "uranus", "traditional": "saturn"},
    "Fische": {"modern": "neptune", "traditional": "jupiter"},
}

CORE_TEN_KEYS: tuple[str, ...] = (
    "sun",
    "moon",
    "mercury",
    "venus",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
    "pluto",
)

LUNATION_PHASES: tuple[tuple[float, float, str, str], ...] = (
    (0.0, 45.0, "Neumond-Phase", "Impulsgebung, Neuanfang & unmittelbare Erkundung"),
    (45.0, 90.0, "Sichelmond-Phase", "Aufbau, Abgrenzung vom Herkömmlichen & erste Formgebung"),
    (90.0, 135.0, "Erstes Viertel (Zunehmend)", "Handlungskrise, aktive Gestaltung & Strukturaufbau"),
    (135.0, 180.0, "Zunehmender Dreiviertelmond", "Verfeinerung, Analyse & Vorbereitung auf Sichtbarkeit"),
    (180.0, 225.0, "Vollmond-Phase", "Spiegelerfahrung, Bewusstwerdung & Polarität Ich ↔ Du"),
    (225.0, 270.0, "Abnehmender Dreiviertelmond", "Weitergabe, Einordnung & Sinnvermittlung"),
    (270.0, 315.0, "Letztes Viertel (Abnehmend)", "Umorientierung, Werteprüfung & innerer Neubau"),
    (315.0, 360.0, "Balsamischer Mond", "Integration, Rückzug, Essenzbildung & Loslassen"),
)


@dataclass(frozen=True)
class BodySpec:
    key: str
    swe_id: int
    name_de: str
    symbol: str
    optional: bool = False
    horizons_command: str | None = None


BODIES: tuple[BodySpec, ...] = (
    BodySpec("sun", swe.SUN, "Sonne", "☉", False, "10"),
    BodySpec("moon", swe.MOON, "Mond", "☽", False, "301"),
    BodySpec("mercury", swe.MERCURY, "Merkur", "☿", False, "199"),
    BodySpec("venus", swe.VENUS, "Venus", "♀", False, "299"),
    BodySpec("mars", swe.MARS, "Mars", "♂", False, "499"),
    BodySpec("jupiter", swe.JUPITER, "Jupiter", "♃", False, "599"),
    BodySpec("saturn", swe.SATURN, "Saturn", "♄", False, "699"),
    BodySpec("uranus", swe.URANUS, "Uranus", "♅", False, "799"),
    BodySpec("neptune", swe.NEPTUNE, "Neptun", "♆", False, "899"),
    BodySpec("pluto", swe.PLUTO, "Pluto", "♇", False, "999"),
    BodySpec("true_node", swe.TRUE_NODE, "Wahrer Mondknoten", "☊", False, None),
    BodySpec("lilith", swe.OSCU_APOG, "Wahre Lilith (oskulierend)", "⚸", True, None),
    BodySpec("chiron", swe.CHIRON, "Chiron", "⚷", True, None),
    BodySpec("pholus", swe.PHOLUS, "Pholus", "Φ", True, None),
)

HOUSE_SYSTEM_NAMES: dict[bytes, str] = {
    b"P": "Placidus",
    b"K": "Koch",
    b"W": "Ganzzeichen (Whole Sign)",
    b"B": "Alcabitius",
    b"R": "Regiomontanus",
}


def normalize_house_system(house_system: str | bytes) -> bytes:
    """Normalisiert Haussysteme ('P', 'K', 'W', 'B', 'R' bzw. Namen) auf Swiss-Ephemeris-Bytes."""
    if isinstance(house_system, bytes):
        raw = house_system.decode("ascii").strip().upper()
    else:
        raw = str(house_system).strip().upper()

    mapping = {
        "P": b"P",
        "PLACIDUS": b"P",
        "K": b"K",
        "KOCH": b"K",
        "W": b"W",
        "WHOLE": b"W",
        "WHOLE_SIGN": b"W",
        "GANZZEICHEN": b"W",
        "B": b"B",
        "ALCABITIUS": b"B",
        "R": b"R",
        "REGIOMONTANUS": b"R",
    }
    if raw in mapping:
        return mapping[raw]
    raise ValueError(
        f"Nicht unterstütztes Haussystem '{house_system}'. Erlaubt: Placidus (P), Koch (K), Ganzzeichen (W), Alcabitius (B), Regiomontanus (R)."
    )


def format_zodiac_position(longitude: float) -> dict[str, Any]:
    """Wandelt eine ekliptikale Länge (0°–360°) exakt in Tierkreiszeichen, Grad, Minuten und Sekunden um."""
    lon_norm = float(longitude) % 360.0
    total_arcsec = round(lon_norm * 3600.0, 2)
    if total_arcsec >= 360.0 * 3600.0:
        total_arcsec -= 360.0 * 3600.0

    sign_index = int(total_arcsec // (30 * 3600)) % 12
    in_sign_arcsec = total_arcsec - sign_index * 30 * 3600

    deg = int(in_sign_arcsec // 3600)
    rem_arcsec = in_sign_arcsec - deg * 3600
    minute = int(rem_arcsec // 60)
    second = round(rem_arcsec - minute * 60, 2)

    if second >= 60.0:
        second = 0.0
        minute += 1
    if minute >= 60:
        minute = 0
        deg += 1
    if deg >= 30:
        deg = 0
        sign_index = (sign_index + 1) % 12

    sign_name, sign_symbol, element = ZODIAC_SIGNS[sign_index]
    dms_short = f"{deg:02d}° {minute:02d}' {int(round(second)) % 60:02d}\""
    dms_exact = f"{deg:02d}° {minute:02d}' {second:05.2f}\""

    return {
        "longitude": round(lon_norm, 6),
        "sign_index": sign_index,
        "sign": sign_name,
        "sign_symbol": sign_symbol,
        "element": element,
        "degree": deg,
        "minute": minute,
        "second": second,
        "dms": dms_short,
        "dms_exact": dms_exact,
        "formatted": f"{dms_short} {sign_name}",
    }


def assign_house_with_sixth_rule(longitude: float, cusps: list[float] | tuple[float, ...]) -> dict[str, Any]:
    """Bestimmt geometrisches Haus und Deutungshaus nach der Letztes-Sechstel-Regel (Roscher/Hamann)."""
    if len(cusps) != 12:
        raise ValueError(f"Es werden genau 12 Häuserspitzen erwartet, erhalten: {len(cusps)}")

    lon = float(longitude) % 360.0
    eps = 1e-9

    for idx in range(12):
        c_start = float(cusps[idx]) % 360.0
        c_end = float(cusps[(idx + 1) % 12]) % 360.0
        width = (c_end - c_start) % 360.0
        offset = (lon - c_start) % 360.0

        if offset >= 360.0 - eps:
            offset = 0.0

        if offset < width - eps:
            geometric_house = idx + 1
            fraction = offset / width if width > 0 else 0.0
            in_last_sixth = fraction >= (5.0 / 6.0 - 1e-12)
            interpretation_house = (geometric_house % 12) + 1 if in_last_sixth else geometric_house
            rule_note = (
                f"Im letzten Sechstel ({fraction * 100:.1f}%): Deutung in Haus {interpretation_house}"
                if in_last_sixth
                else ""
            )
            return {
                "geometric_house": geometric_house,
                "interpretation_house": interpretation_house,
                "in_last_sixth": in_last_sixth,
                "house_fraction": round(fraction, 4),
                "rule_note": rule_note,
            }

    raise RuntimeError(f"Konnte Länge {longitude} keinem Haus zuordnen (cusps={cusps}).")


def build_horizons_verification_url(utc_iso: str, command: str = "10") -> str:
    """Erstellt einen direkt aufrufbaren Prüf-Link zu NASA JPL Horizons für den exakten UTC-Zeitstempel."""
    dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    start_str = dt.strftime("%Y-%m-%d %H:%M")
    stop_str = (dt + timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M")
    params = {
        "format": "text",
        "COMMAND": f"'{command}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'OBSERVER'",
        "CENTER": "'500@399'",
        "START_TIME": f"'{start_str}'",
        "STOP_TIME": f"'{stop_str}'",
        "STEP_SIZE": "'1d'",
        "QUANTITIES": "'31'",
    }
    return f"https://ssd.jpl.nasa.gov/api/horizons.api?{urlencode(params)}"


def compute_rulerships_and_interceptions(
    houses: list[dict[str, Any]],
    planets: list[dict[str, Any]],
    angles: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Berechnet Häuserherrscher (modern & klassisch), Achsenherrscher, Dispositoren & abgefangene Zeichen."""
    planets_by_key = {p["key"]: p for p in planets}

    def _ruler_ref(planet_key: str) -> dict[str, Any]:
        p = planets_by_key.get(planet_key)
        if not p:
            return {
                "key": planet_key,
                "name": planet_key,
                "symbol": "",
                "sign": "",
                "house": None,
                "geometric_house": None,
            }
        return {
            "key": p["key"],
            "name": p["name"],
            "symbol": p["symbol"],
            "sign": p["sign"],
            "sign_symbol": p["sign_symbol"],
            "house": p["interpretation_house"],
            "geometric_house": p["geometric_house"],
            "formatted": p["formatted"],
            "is_retrograde": p["is_retrograde"],
        }

    house_rulers: list[dict[str, Any]] = []
    for h in houses:
        sign = h["sign"]
        pair = SIGN_RULERS[sign]
        mod_ref = _ruler_ref(pair["modern"])
        trad_ref = _ruler_ref(pair["traditional"])
        has_dual = pair["modern"] != pair["traditional"]
        axis_tag = f" ({h['axis']})" if h.get("axis") else ""
        if has_dual:
            summary = (
                f"Haus {h['house']}{axis_tag} ({sign}) → "
                f"mod. {mod_ref['name']} in H{mod_ref['house']} ({mod_ref['sign']}) · "
                f"klass. {trad_ref['name']} in H{trad_ref['house']} ({trad_ref['sign']})"
            )
        else:
            summary = (
                f"Haus {h['house']}{axis_tag} ({sign}) → "
                f"{mod_ref['name']} in H{mod_ref['house']} ({mod_ref['sign']})"
            )
        house_rulers.append(
            {
                "house": h["house"],
                "axis": h.get("axis"),
                "sign": sign,
                "sign_symbol": h["sign_symbol"],
                "has_dual_ruler": has_dual,
                "modern": mod_ref,
                "traditional": trad_ref,
                "summary": summary,
            }
        )

    def _dispositor_for(planet_key: str) -> dict[str, Any] | None:
        p = planets_by_key.get(planet_key)
        if not p:
            return None
        pair = SIGN_RULERS[p["sign"]]
        mod_ref = _ruler_ref(pair["modern"])
        trad_ref = _ruler_ref(pair["traditional"])
        has_dual = pair["modern"] != pair["traditional"]
        return {
            "planet_key": planet_key,
            "planet_name": p["name"],
            "planet_sign": p["sign"],
            "planet_house": p["interpretation_house"],
            "has_dual_ruler": has_dual,
            "modern": mod_ref,
            "traditional": trad_ref,
            "summary": (
                f"{p['name']} ({p['sign']}, H{p['interpretation_house']}) → "
                f"mod. {mod_ref['name']} (H{mod_ref['house']}) · klass. {trad_ref['name']} (H{trad_ref['house']})"
                if has_dual
                else f"{p['name']} ({p['sign']}, H{p['interpretation_house']}) → {mod_ref['name']} (H{mod_ref['house']})"
            ),
        }

    # Gegenseitige Rezeptionen (modern & klassisch) unter den 10 Kernplaneten
    mutual_receptions: list[dict[str, Any]] = []
    seen_rec: set[tuple[str, str, str]] = set()
    core_present = [planets_by_key[k] for k in CORE_TEN_KEYS if k in planets_by_key]
    for i, pa in enumerate(core_present):
        for pb in core_present[i + 1 :]:
            for mode in ("modern", "traditional"):
                ra = SIGN_RULERS[pa["sign"]][mode]
                rb = SIGN_RULERS[pb["sign"]][mode]
                if ra == pb["key"] and rb == pa["key"]:
                    sig = tuple(sorted((pa["key"], pb["key"]))) + (mode,)
                    if sig not in seen_rec:
                        seen_rec.add(sig)
                        mutual_receptions.append(
                            {
                                "planet_a": pa["name"],
                                "planet_b": pb["name"],
                                "mode": "modern" if mode == "modern" else "klassisch",
                                "label": f"{pa['name']} ({pa['sign']}) ↔ {pb['name']} ({pb['sign']}) [{mode}]",
                            }
                        )

    # Abgefangene (eingeschlossene) & doppelte Zeichen
    cusp_sign_counts: dict[int, list[int]] = {}
    for h in houses:
        cusp_sign_counts.setdefault(int(h["sign_index"]), []).append(int(h["house"]))

    cusp_lons = [float(h["longitude"]) for h in houses]
    intercepted_signs: list[dict[str, Any]] = []
    for sign_idx in range(12):
        if sign_idx not in cusp_sign_counts:
            sign_mid = (sign_idx * 30.0 + 15.0) % 360.0
            enclosing = assign_house_with_sixth_rule(sign_mid, cusp_lons)["geometric_house"]
            sign_name, sign_sym, sign_el = ZODIAC_SIGNS[sign_idx]
            pair = SIGN_RULERS[sign_name]
            intercepted_signs.append(
                {
                    "sign_index": sign_idx,
                    "sign": sign_name,
                    "sign_symbol": sign_sym,
                    "element": sign_el,
                    "enclosing_house": enclosing,
                    "modern_ruler": _ruler_ref(pair["modern"]),
                    "traditional_ruler": _ruler_ref(pair["traditional"]),
                    "summary": f"{sign_name} abgefangen in Haus {enclosing}",
                }
            )

    duplicated_signs = [
        {
            "sign_index": s_idx,
            "sign": ZODIAC_SIGNS[s_idx][0],
            "houses": h_list,
        }
        for s_idx, h_list in cusp_sign_counts.items()
        if len(h_list) > 1
    ]

    by_house = {hr["house"]: hr for hr in house_rulers}
    return {
        "chart_ruler": by_house.get(1),
        "ic_ruler": by_house.get(4),
        "dc_ruler": by_house.get(7),
        "mc_ruler": by_house.get(10),
        "sun_dispositor": _dispositor_for("sun"),
        "moon_dispositor": _dispositor_for("moon"),
        "houses": house_rulers,
        "mutual_receptions": mutual_receptions,
        "intercepted_signs": intercepted_signs,
        "duplicated_signs": duplicated_signs,
    }


def compute_structure_metrics(
    planets: list[dict[str, Any]],
    angles: dict[str, dict[str, Any]],
    houses: list[dict[str, Any]],
) -> dict[str, Any]:
    """Berechnet Kreuze/Modalitäten, Hemisphären, Quadranten, Lunationsphase & Mondknoten-Achse."""
    planets_by_key = {p["key"]: p for p in planets}

    # 1. Modalitäten (Kreuze) analog zur Elemente-Zählung (10 Kernplaneten + AC)
    mod_counts = {"Kardinal": 0, "Fix": 0, "Veränderlich": 0}
    total_mod = 0
    for key in CORE_TEN_KEYS:
        p = planets_by_key.get(key)
        if p:
            mod = SIGN_MODALITIES[int(p["sign_index"]) % 12]
            mod_counts[mod] += 1
            total_mod += 1
    ac_sign_idx = angles.get("AC", {}).get("sign_index")
    if ac_sign_idx is not None:
        mod_counts[SIGN_MODALITIES[int(ac_sign_idx) % 12]] += 1
        total_mod += 1

    modalities = [
        {
            "modality": name,
            "count": cnt,
            "percent": round((cnt / total_mod) * 100) if total_mod else 0,
        }
        for name, cnt in mod_counts.items()
    ]
    dom_mod = max(modalities, key=lambda x: x["count"])
    weak_mod = min(modalities, key=lambda x: x["count"])

    # 2. Hemisphären & Quadranten (10 Kernplaneten nach Deutungshaus)
    east_houses = {10, 11, 12, 1, 2, 3}
    south_houses = {7, 8, 9, 10, 11, 12}
    hemi = {"ost": 0, "west": 0, "sued": 0, "nord": 0}
    quadrants = {
        "Q1": {"label": "Q1 (H1–3 · Ich & Anlage)", "count": 0},
        "Q2": {"label": "Q2 (H4–6 · Basis & Alltag)", "count": 0},
        "Q3": {"label": "Q3 (H7–9 · Begegnung & Sinn)", "count": 0},
        "Q4": {"label": "Q4 (H10–12 · Berufung & Kollektiv)", "count": 0},
    }
    for key in CORE_TEN_KEYS:
        p = planets_by_key.get(key)
        if not p:
            continue
        h = int(p["interpretation_house"])
        hemi["ost" if h in east_houses else "west"] += 1
        hemi["sued" if h in south_houses else "nord"] += 1
        if 1 <= h <= 3:
            quadrants["Q1"]["count"] += 1
        elif 4 <= h <= 6:
            quadrants["Q2"]["count"] += 1
        elif 7 <= h <= 9:
            quadrants["Q3"]["count"] += 1
        else:
            quadrants["Q4"]["count"] += 1

    ew_summary = (
        f"Ost-Betonung ({hemi['ost']}:{hemi['west']} · Selbststeuerung & Eigeninitiative)"
        if hemi["ost"] > hemi["west"]
        else f"West-Betonung ({hemi['west']}:{hemi['ost']} · Begegnung & Resonanz mit dem Du)"
        if hemi["west"] > hemi["ost"]
        else f"Ausgeglichene Ost/West-Achse ({hemi['ost']}:{hemi['west']})"
    )
    sn_summary = (
        f"Süd/Oben-Betonung ({hemi['sued']}:{hemi['nord']} · Sichtbarkeit & Außenwirkung)"
        if hemi["sued"] > hemi["nord"]
        else f"Nord/Unten-Betonung ({hemi['nord']}:{hemi['sued']} · Verinnerlichung & Basis)"
        if hemi["nord"] > hemi["sued"]
        else f"Ausgeglichene Oben/Unten-Achse ({hemi['sued']}:{hemi['nord']})"
    )
    dom_quad = max(quadrants.values(), key=lambda q: q["count"])

    # 3. Lunationsphase (Sonne–Mond-Phasenwinkel)
    lunation_phase: dict[str, Any] | None = None
    sun = planets_by_key.get("sun")
    moon = planets_by_key.get("moon")
    if sun and moon:
        angle = round((float(moon["longitude"]) - float(sun["longitude"])) % 360.0, 1)
        phase_name, phase_theme = LUNATION_PHASES[-1][2], LUNATION_PHASES[-1][3]
        for lo, hi, pname, ptheme in LUNATION_PHASES:
            if lo <= angle < hi:
                phase_name, phase_theme = pname, ptheme
                break
        lunation_phase = {
            "angle": angle,
            "name": phase_name,
            "theme": phase_theme,
            "summary": f"{phase_name} ({angle:.1f}° · {phase_theme})",
        }

    # 4. Mondknoten-Achse (Nord- & Südknoten)
    lunar_nodes_axis: dict[str, Any] | None = None
    nn = planets_by_key.get("true_node")
    if nn:
        cusp_lons = [float(h["longitude"]) for h in houses]
        sn_lon = (float(nn["longitude"]) + 180.0) % 360.0
        sn_zod = format_zodiac_position(sn_lon)
        sn_house = assign_house_with_sixth_rule(sn_lon, cusp_lons)
        lunar_nodes_axis = {
            "north_node": {
                "sign": nn["sign"],
                "formatted": nn["formatted"],
                "house": nn["interpretation_house"],
            },
            "south_node": {
                "sign": sn_zod["sign"],
                "formatted": sn_zod["formatted"],
                "house": sn_house["interpretation_house"],
            },
            "summary": (
                f"Südknoten {sn_zod['sign']} (H{sn_house['interpretation_house']}) "
                f"→ Nordknoten {nn['sign']} (H{nn['interpretation_house']})"
            ),
        }

    return {
        "modalities": modalities,
        "dominant_modality": dom_mod,
        "weakest_modality": weak_mod,
        "hemispheres": {
            **hemi,
            "east_west_summary": ew_summary,
            "south_north_summary": sn_summary,
        },
        "quadrants": quadrants,
        "dominant_quadrant": dom_quad,
        "lunation_phase": lunation_phase,
        "lunar_nodes_axis": lunar_nodes_axis,
    }


def compute_time_sensitivity(
    jd_ut: float,
    latitude: float,
    longitude: float,
    hsys: bytes,
    angles: dict[str, dict[str, Any]],
    planets: list[dict[str, Any]],
    rulerships: dict[str, Any],
    delta_minutes: int = 10,
) -> dict[str, Any]:
    """Prüft, ob AC, MC, Mond oder Kernhäuser innerhalb ±delta_minutes kippen (Beratungs-Plausibilität)."""
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    planets_by_key = {p["key"]: p for p in planets}
    watch_keys = {"sun", "moon"}
    ac_r = rulerships.get("chart_ruler") or {}
    if ac_r.get("modern", {}).get("key"):
        watch_keys.add(ac_r["modern"]["key"])
    if ac_r.get("traditional", {}).get("key"):
        watch_keys.add(ac_r["traditional"]["key"])

    shifts: list[str] = []
    seen_shifts: set[str] = set()
    base_ac_sign = angles["AC"]["sign"]
    base_mc_sign = angles["MC"]["sign"]
    base_moon_sign = planets_by_key["moon"]["sign"] if "moon" in planets_by_key else None

    for sign_dir, label in ((-1, f"-{delta_minutes} Min."), (+1, f"+{delta_minutes} Min.")):
        test_jd = jd_ut + (sign_dir * delta_minutes) / 1440.0
        t_cusps_raw, t_ascmc = swe.houses(test_jd, float(latitude), float(longitude), hsys)
        t_cusps = [float(c) % 360.0 for c in t_cusps_raw[:12]]
        t_ac = format_zodiac_position(float(t_ascmc[0]) % 360.0)
        t_mc = format_zodiac_position(float(t_ascmc[1]) % 360.0)

        if t_ac["sign"] != base_ac_sign:
            msg = f"AC-Zeichenwechsel bei {label}: {base_ac_sign} → {t_ac['sign']}"
            if msg not in seen_shifts:
                seen_shifts.add(msg)
                shifts.append(msg)
        if t_mc["sign"] != base_mc_sign:
            msg = f"MC-Zeichenwechsel bei {label}: {base_mc_sign} → {t_mc['sign']}"
            if msg not in seen_shifts:
                seen_shifts.add(msg)
                shifts.append(msg)

        if base_moon_sign:
            m_vals, _ = swe.calc_ut(test_jd, swe.MOON, flags)
            t_moon = format_zodiac_position(float(m_vals[0]) % 360.0)
            if t_moon["sign"] != base_moon_sign:
                msg = f"Mond-Zeichenwechsel bei {label}: {base_moon_sign} → {t_moon['sign']}"
                if msg not in seen_shifts:
                    seen_shifts.add(msg)
                    shifts.append(msg)

        for wk in sorted(watch_keys):
            p = planets_by_key.get(wk)
            if not p:
                continue
            t_house = assign_house_with_sixth_rule(float(p["longitude"]), t_cusps)["interpretation_house"]
            if t_house != p["interpretation_house"]:
                msg = f"{p['name']} wechselt bei {label} das Deutungshaus: H{p['interpretation_house']} → H{t_house}"
                if msg not in seen_shifts:
                    seen_shifts.add(msg)
                    shifts.append(msg)

    is_sensitive = bool(shifts)
    summary = (
        f"Sensitivität innerhalb ±{delta_minutes} Min. erkannt: " + "; ".join(shifts[:4])
        if is_sensitive
        else f"Stabil: AC, MC, Mond und Kernhäuser bleiben innerhalb ±{delta_minutes} Min. unverändert."
    )
    return {
        "delta_minutes": delta_minutes,
        "is_sensitive": is_sensitive,
        "shifts": shifts,
        "summary": summary,
    }


def calculate_chart(
    jd_ut: float,
    latitude: float,
    longitude: float,
    house_system: str | bytes = b"P",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
    include_chiron: bool = True,
    include_pholus: bool = True,
    include_lilith: bool = True,
    include_aspects: bool = True,
    aspect_profile: str = "western",
    include_angle_aspects: bool | None = None,
) -> dict[str, Any]:
    """Berechnet Gestirne, Häuser, Achsen, Herrscher, Strukturmetriken, 1/6-Hausregel & Aspekte über Swiss Ephemeris."""
    resolved_files = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_ephe_dir = next(iter(resolved_files.values())).parent
    swe.set_ephe_path(str(actual_ephe_dir))

    hsys = normalize_house_system(house_system)
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED

    cusps_raw, ascmc = swe.houses(jd_ut, float(latitude), float(longitude), hsys)
    cusps = [float(c) % 360.0 for c in cusps_raw[:12]]

    ac_lon = float(ascmc[0]) % 360.0
    mc_lon = float(ascmc[1]) % 360.0
    dc_lon = (ac_lon + 180.0) % 360.0
    ic_lon = (mc_lon + 180.0) % 360.0
    vertex_lon = float(ascmc[3]) % 360.0

    axis_labels = {1: "AC", 4: "IC", 7: "DC", 10: "MC"}
    houses: list[dict[str, Any]] = []
    for idx, cusp_lon in enumerate(cusps, start=1):
        zod = format_zodiac_position(cusp_lon)
        houses.append(
            {
                "house": idx,
                "axis": axis_labels.get(idx),
                **zod,
            }
        )

    angles = {
        "AC": format_zodiac_position(ac_lon),
        "MC": format_zodiac_position(mc_lon),
        "DC": format_zodiac_position(dc_lon),
        "IC": format_zodiac_position(ic_lon),
        "Vertex": format_zodiac_position(vertex_lon),
    }

    optional_enabled = {
        "chiron": include_chiron,
        "pholus": include_pholus,
        "lilith": include_lilith,
    }

    planets: list[dict[str, Any]] = []
    for spec in BODIES:
        if spec.optional and not optional_enabled.get(spec.key, False):
            continue

        values, ret_flag = swe.calc_ut(jd_ut, spec.swe_id, flags)
        if not (ret_flag & swe.FLG_SWIEPH):
            raise RuntimeError(
                f"Swiss-Ephemeris-Tabellen (.se1) wurden für {spec.name_de} nicht verwendet (ret_flag={ret_flag})."
            )

        lon = float(values[0]) % 360.0
        lat_ecl = float(values[1])
        distance_au = float(values[2])
        speed_lon = float(values[3])
        is_retrograde = speed_lon < 0.0

        zod = format_zodiac_position(lon)
        house_info = assign_house_with_sixth_rule(lon, cusps)

        planets.append(
            {
                "key": spec.key,
                "name": spec.name_de,
                "symbol": spec.symbol,
                "optional": spec.optional,
                "latitude_ecl": round(lat_ecl, 6),
                "distance_au": round(distance_au, 6),
                "speed": round(speed_lon, 6),
                "is_retrograde": is_retrograde,
                "horizons_command": spec.horizons_command,
                **zod,
                **house_info,
            }
        )

    rulerships = compute_rulerships_and_interceptions(houses, planets, angles)
    structure_metrics = compute_structure_metrics(planets, angles, houses)
    time_sensitivity = compute_time_sensitivity(
        jd_ut=jd_ut,
        latitude=latitude,
        longitude=longitude,
        hsys=hsys,
        angles=angles,
        planets=planets,
        rulerships=rulerships,
    )

    result: dict[str, Any] = {
        "house_system": hsys.decode("ascii"),
        "house_system_name": HOUSE_SYSTEM_NAMES[hsys],
        "ephemeris_source": "Swiss Ephemeris (NASA JPL DE431/DE441)",
        "ephemeris_path": str(actual_ephe_dir),
        "swisseph_flags": ["FLG_SWIEPH", "FLG_SPEED"],
        "swisseph_version": str(swe.version),
        "angles": angles,
        "houses": houses,
        "planets": planets,
        "rulerships": rulerships,
        "intercepted_signs": rulerships["intercepted_signs"],
        "structure_metrics": structure_metrics,
        "time_sensitivity": time_sensitivity,
    }

    if include_aspects:
        use_angle_aspects = (
            include_angle_aspects
            if include_angle_aspects is not None
            else aspect_profile in ("western", "psychological")
        )
        aspect_points: list[dict[str, Any]] = list(planets)
        if use_angle_aspects:
            aspect_points.extend(
                [
                    {
                        "key": "ac",
                        "name": "Aszendent (AC)",
                        "symbol": "AC",
                        "longitude": angles["AC"]["longitude"],
                        "speed": 0.0,
                    },
                    {
                        "key": "mc",
                        "name": "Medium Coeli (MC)",
                        "symbol": "MC",
                        "longitude": angles["MC"]["longitude"],
                        "speed": 0.0,
                    },
                ]
            )
        asp = calculate_aspects(
            aspect_points,
            profile=aspect_profile,
            include_minor=True,
            core_patterns_only=True,
        )
        result["aspects"] = asp["aspects"]
        result["aspect_patterns"] = asp["patterns"]
        result["aspect_summary"] = {
            "profile": asp["profile"],
            "total": asp["total_aspects"],
            "counts_by_type": asp["counts_by_type"],
            "counts_by_color": asp["counts_by_color"],
        }

    return result


def calculate_moon_day_span(
    jd_start: float,
    jd_end: float,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet die Mond-Tagesspanne (00:00–23:59 Uhr) für Beratungen ohne bekannte Geburtszeit."""
    resolved_files = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_ephe_dir = next(iter(resolved_files.values())).parent
    swe.set_ephe_path(str(actual_ephe_dir))
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED

    v_start, _ = swe.calc_ut(float(jd_start), swe.MOON, flags)
    v_end, _ = swe.calc_ut(float(jd_end), swe.MOON, flags)
    m_start = format_zodiac_position(float(v_start[0]) % 360.0)
    m_end = format_zodiac_position(float(v_end[0]) % 360.0)
    changes_sign = m_start["sign"] != m_end["sign"]
    return {
        "moon_start": m_start,
        "moon_end": m_end,
        "moon_sign_changes_during_day": changes_sign,
        "span_text": (
            f"Mond {m_start['degree']:02d}° {m_start['sign']} (00:00) → {m_end['degree']:02d}° {m_end['sign']} (23:59)"
            + (" · Zeichenwechsel am Geburtstag!" if changes_sign else f" · Ganztägig in {m_start['sign']}")
        ),
    }
