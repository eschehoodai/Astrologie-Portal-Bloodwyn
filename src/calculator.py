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
) -> dict[str, Any]:
    """Berechnet Gestirne, Häuser, Achsen, 1/6-Hausregel und Aspekte über Swiss Ephemeris."""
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
    }

    if include_aspects:
        asp = calculate_aspects(planets, profile=aspect_profile, include_minor=True)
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
