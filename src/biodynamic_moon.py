"""Säule 5 Engine 2: Biodynamischer Mond- & Alltagskalender (nach Maria Thun via pyswisseph)."""

from __future__ import annotations

import calendar
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import swisseph as swe

from src.astro_math import (
    DEFAULT_SWE_FLAGS,
    angular_distance,
    body_longitude,
    calculate_void_of_course_moon,
    find_previous_syzygy_jd,
    jd_to_utc_iso,
)
from src.calculator import DEFAULT_EPHE_DIR, ZODIAC_SIGNS, assign_house_with_sixth_rule, calculate_chart
from src.geocoding import convert_local_to_utc_and_jd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "chronotypes_data.json"
_CONST_CACHE: list[dict[str, Any]] | None = None

AU_TO_KM = 149_597_870.7
SYNODIC_MONTH_DAYS = 29.530588853

IMPULSE_COLORS = {
    "root": "#8f7149",
    "leaf": "#6e9678",
    "flower": "#c9a86a",
    "fruit": "#c76852",
}

SIDEREAL_30_ELEMENTS = [
    ("Wärme (Feuer)", "fruit", "Fruchttag", "Früchte & Samen"),
    ("Erde", "root", "Wurzeltag", "Wurzeln & Knollen"),
    ("Licht (Luft)", "flower", "Blütentag", "Blüten & Ölpflanzen"),
    ("Wasser", "leaf", "Blatttag", "Blätter & Stängel"),
]


def _load_constellations() -> list[dict[str, Any]]:
    global _CONST_CACHE
    if _CONST_CACHE is None:
        raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        _CONST_CACHE = raw["maria_thun_constellations"]
    return _CONST_CACHE


def _get_sidereal_moon(jd_ut: float) -> tuple[float, float]:
    """Gibt (siderische Mondlänge [0..360), siderische Geschwindigkeit °/Tag) via Lahiri zurück."""
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    res, _ = swe.calc_ut(jd_ut, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED)
    return float(res[0]) % 360.0, float(res[3])


def _get_constellation_for_lon(sid_lon: float, system: str = "thun_constellations") -> dict[str, Any]:
    lon = float(sid_lon) % 360.0
    consts = _load_constellations()
    if system == "sidereal_30":
        idx = int(lon // 30.0) % 12
        base = consts[idx]
        el_name, imp_key, imp_label, parts = SIDEREAL_30_ELEMENTS[idx % 4]
        return {
            **base,
            "name": ZODIAC_SIGNS[idx][0],
            "start_deg": idx * 30.0,
            "end_deg": (idx + 1) * 30.0,
            "element": el_name,
            "impulse_key": imp_key,
            "impulse_label": imp_label,
            "plant_parts": parts,
            "color": IMPULSE_COLORS[imp_key],
            "deg_in_section": round(lon - idx * 30.0, 2),
        }

    for c in consts:
        s = float(c["start_deg"])
        e = float(c["end_deg"])
        if e > 360.0:
            if lon >= s or lon < (e - 360.0):
                deg_in = (lon - s) if lon >= s else (lon + 360.0 - s)
                return {**c, "deg_in_section": round(deg_in, 2)}
        elif s <= lon < e:
            return {**c, "deg_in_section": round(lon - s, 2)}
    return {**consts[-1], "deg_in_section": 0.0}


def _jd_to_local_str(jd_ut: float, tz: ZoneInfo) -> str:
    y, m, d, fh = swe.revjul(jd_ut, swe.GREG_CAL)
    hh = int(fh)
    rem = (fh - hh) * 60.0
    mm = int(rem)
    ss = int(round((rem - mm) * 60.0))
    if ss >= 60:
        ss -= 60
        mm += 1
    if mm >= 60:
        mm -= 60
        hh += 1
    dt_utc = datetime(y, m, d, 0, 0, 0, tzinfo=timezone.utc) + timedelta(hours=hh, minutes=mm, seconds=ss)
    return dt_utc.astimezone(tz).strftime("%H:%M")


def _jd_to_local_iso(jd_ut: float, tz: ZoneInfo) -> str:
    y, m, d, fh = swe.revjul(jd_ut, swe.GREG_CAL)
    dt_utc = datetime(y, m, d, 0, 0, 0, tzinfo=timezone.utc) + timedelta(hours=fh)
    return dt_utc.astimezone(tz).strftime("%Y-%m-%d %H:%M")


def _find_impulse_transitions_in_day(
    jd_start: float,
    jd_end: float,
    system: str,
    tz: ZoneInfo,
) -> list[dict[str, Any]]:
    """Findet alle Impuls-/Sternbildwechsel innerhalb eines 24h-Tages per Bisektion auf ±1 Min."""
    steps = 24
    dt = (jd_end - jd_start) / steps
    transitions: list[dict[str, Any]] = []

    prev_jd = jd_start
    prev_lon, _ = _get_sidereal_moon(prev_jd)
    prev_c = _get_constellation_for_lon(prev_lon, system)

    for i in range(1, steps + 1):
        cur_jd = jd_start + i * dt
        cur_lon, _ = _get_sidereal_moon(cur_jd)
        cur_c = _get_constellation_for_lon(cur_lon, system)
        if cur_c["key"] != prev_c["key"]:
            lo, hi = prev_jd, cur_jd
            for _ in range(16):  # 60 Min / 2^16 < 0.1 Sekunde
                mid = 0.5 * (lo + hi)
                m_lon, _ = _get_sidereal_moon(mid)
                m_c = _get_constellation_for_lon(m_lon, system)
                if m_c["key"] == prev_c["key"]:
                    lo = mid
                else:
                    hi = mid
            hit_jd = 0.5 * (lo + hi)
            transitions.append({
                "jd_ut": hit_jd,
                "local_time": _jd_to_local_str(hit_jd, tz),
                "from_constellation": prev_c["name"],
                "from_impulse": prev_c["impulse_label"],
                "to_constellation": cur_c["name"],
                "to_impulse": cur_c["impulse_label"],
                "to_impulse_key": cur_c["impulse_key"],
            })
        prev_jd, prev_c = cur_jd, cur_c
    return transitions


def _moon_phase_details(jd_ut: float) -> dict[str, Any]:
    sun_lon = body_longitude(jd_ut, swe.SUN, DEFAULT_SWE_FLAGS)
    moon_lon = body_longitude(jd_ut, swe.MOON, DEFAULT_SWE_FLAGS)
    elong = (moon_lon - sun_lon) % 360.0
    illum = 50.0 * (1.0 - math_cos_deg(elong))
    moon_age = (elong / 360.0) * SYNODIC_MONTH_DAYS
    waxing = elong < 180.0

    if elong < 7.0 or elong > 353.0:
        phase_name = "Neumond"
    elif elong < 83.0:
        phase_name = "Zunehmende Sichel"
    elif elong < 97.0:
        phase_name = "Erstes Viertel (Zunehmend)"
    elif elong < 173.0:
        phase_name = "Zunehmender Mond"
    elif elong < 187.0:
        phase_name = "Vollmond"
    elif elong < 263.0:
        phase_name = "Abnehmender Mond"
    elif elong < 277.0:
        phase_name = "Letztes Viertel (Abnehmend)"
    else:
        phase_name = "Abnehmende Sichel"

    prev_syz = find_previous_syzygy_jd(jd_ut, DEFAULT_SWE_FLAGS)
    return {
        "elongation_deg": round(elong, 2),
        "illumination_pct": round(illum, 1),
        "moon_age_days": round(moon_age, 2),
        "is_waxing": waxing,
        "phase_name": phase_name,
        "cycle_direction": "Zunehmend" if waxing else "Abnehmend",
        "previous_syzygy": prev_syz,
    }


def math_cos_deg(deg: float) -> float:
    import math
    return math.cos(math.radians(deg))


def _analyze_lunar_hazards(jd_mid: float, tz: ZoneInfo) -> dict[str, Any]:
    """Berechnet Perigäum/Apogäum (km), Mondknoten-Durchgänge (±6h), Finsternisse (±24h) & Mond-Saturn-Opp."""
    m_trop, _ = swe.calc_ut(jd_mid, swe.MOON, DEFAULT_SWE_FLAGS)
    m_eq, _ = swe.calc_ut(jd_mid, swe.MOON, swe.FLG_SWIEPH | swe.FLG_EQUATORIAL | swe.FLG_SPEED)
    dist_km = float(m_trop[2]) * AU_TO_KM
    speed_dist = float(m_trop[5])  # AU/Tag: negativ = nähert sich der Erde (Richtung Perigäum)
    decl_deg = float(m_eq[1])
    speed_decl = float(m_eq[4])  # °/Tag: positiv = aufsteigender Mond (Steigmond / Erntezeit)

    is_ascending = speed_decl >= 0.0
    vertical_cycle = {
        "is_ascending": is_ascending,
        "label": "Aufsteigender Mond (Steigmond)" if is_ascending else "Absteigender Mond (Sinkmond)",
        "biodynamic_note": (
            "Säfte steigen in Stängel, Blüten & Früchte — ideal für Ernte, Veredelung und oberirdische Pflege."
            if is_ascending
            else "Kräfte ziehen in Boden & Wurzel — ideal für Aussaat, Pflanzen, Umpflanzen, Kompost & Schnitt."
        ),
        "declination_deg": round(decl_deg, 2),
        "declination_speed_deg_day": round(speed_decl, 3),
    }

    # Scan ±15 Tage für nächstes Perigäum/Apogäum & ±3 Tage für Knoten-Durchgang (lat == 0)
    warnings: list[dict[str, Any]] = []
    node_event = None
    step = 0.05  # ~72 Min
    t = jd_mid - 1.0
    prev_lat = float(swe.calc_ut(t, swe.MOON, swe.FLG_SWIEPH)[0][1])
    while t < jd_mid + 1.0:
        t1 = t + step
        cur_lat = float(swe.calc_ut(t1, swe.MOON, swe.FLG_SWIEPH)[0][1])
        if (prev_lat <= 0.0 <= cur_lat) or (cur_lat <= 0.0 <= prev_lat):
            lo, hi = t, t1
            flo = prev_lat
            for _ in range(18):
                mid = 0.5 * (lo + hi)
                fmid = float(swe.calc_ut(mid, swe.MOON, swe.FLG_SWIEPH)[0][1])
                if (flo <= 0.0 and fmid <= 0.0) or (flo > 0.0 and fmid > 0.0):
                    lo, flo = mid, fmid
                else:
                    hi = mid
            hit = 0.5 * (lo + hi)
            hours_diff = (hit - jd_mid) * 24.0
            kind = "Aufsteigender Mondknoten" if cur_lat > prev_lat else "Absteigender Mondknoten"
            node_event = {
                "kind": kind,
                "local_time": _jd_to_local_iso(hit, tz),
                "hours_from_noon": round(hours_diff, 1),
                "active_window": abs(hours_diff) <= 12.0,
            }
            if abs(hours_diff) <= 12.0:
                warnings.append({
                    "type": "node",
                    "severity": "warning",
                    "title": f"{kind} ({_jd_to_local_str(hit, tz)} Uhr)",
                    "detail": "Nach Maria Thun ±6 Stunden rund um den Knoten möglichst nicht säen oder pflanzen (ungünstige Impulskreuzung).",
                })
            break
        prev_lat = cur_lat
        t = t1

    # Perigäum / Apogäum über Vorzeichenwechsel von speed_dist in ±15 Tagen
    perigee_event = None
    apogee_event = None
    t = jd_mid - 15.0
    prev_sd = float(swe.calc_ut(t, swe.MOON, DEFAULT_SWE_FLAGS)[0][5])
    while t < jd_mid + 15.0:
        t1 = t + 0.25
        cur_sd = float(swe.calc_ut(t1, swe.MOON, DEFAULT_SWE_FLAGS)[0][5])
        if prev_sd < 0.0 <= cur_sd or prev_sd > 0.0 >= cur_sd:
            lo, hi = t, t1
            flo = prev_sd
            for _ in range(18):
                mid = 0.5 * (lo + hi)
                fmid = float(swe.calc_ut(mid, swe.MOON, DEFAULT_SWE_FLAGS)[0][5])
                if (flo < 0.0 and fmid < 0.0) or (flo > 0.0 and fmid > 0.0):
                    lo, flo = mid, fmid
                else:
                    hi = mid
            hit = 0.5 * (lo + hi)
            hit_km = round(float(swe.calc_ut(hit, swe.MOON, DEFAULT_SWE_FLAGS)[0][2]) * AU_TO_KM)
            days_diff = hit - jd_mid
            if prev_sd < 0.0 <= cur_sd:
                cand = {"local_time": _jd_to_local_iso(hit, tz), "distance_km": hit_km, "days_diff": round(days_diff, 2)}
                if perigee_event is None or abs(days_diff) < abs(perigee_event["days_diff"]):
                    perigee_event = cand
            else:
                cand = {"local_time": _jd_to_local_iso(hit, tz), "distance_km": hit_km, "days_diff": round(days_diff, 2)}
                if apogee_event is None or abs(days_diff) < abs(apogee_event["days_diff"]):
                    apogee_event = cand
        prev_sd = cur_sd
        t = t1

    if perigee_event and abs(perigee_event["days_diff"]) <= 0.75:
        warnings.append({
            "type": "perigee",
            "severity": "warning",
            "title": f"Perigäum / Erdnähe ({perigee_event['distance_km']:,} km)".replace(",", "."),
            "detail": "In ±12h um die Erdnähe keimen Saaten oft ungleichmäßig (erhöhte Pilz- & Fäulnisanfälligkeit).",
        })

    # Mond-Saturn-Opposition prüfen (±12h um Mittag)
    sat_lon = body_longitude(jd_mid, swe.SATURN, DEFAULT_SWE_FLAGS)
    moon_lon = float(m_trop[0]) % 360.0
    sat_opp_orb = abs(angular_distance(moon_lon, sat_lon) - 180.0)
    moon_saturn_opp = sat_opp_orb <= 7.0
    if moon_saturn_opp:
        warnings.append({
            "type": "saturn_opp",
            "severity": "info",
            "title": "Mond-Saturn-Opposition (Kalk-Kiesel-Ausgleich)",
            "detail": "Klassischer harmonischer Sonderimpuls nach Maria Thun — ausgleichend für Boden- und Pflanzenkraft.",
        })

    # Finsternis-Check (±24h)
    eclipse_flag = False
    try:
        lun_ecl = swe.lun_eclipse_when(jd_mid - 1.5, swe.FLG_SWIEPH, 0, False)
        if lun_ecl and len(lun_ecl) >= 2 and len(lun_ecl[1]) > 0:
            t_max = float(lun_ecl[1][0])
            if abs(t_max - jd_mid) <= 1.2:
                eclipse_flag = True
                warnings.append({
                    "type": "eclipse",
                    "severity": "warning",
                    "title": f"Mondfinsternis-Fenster ({_jd_to_local_iso(t_max, tz)})",
                    "detail": "Schwellentag: Ruhige Pflege & Beobachtung statt Neuanpflanzung oder großer Umbrüche.",
                })
    except Exception:
        pass
    try:
        sol_ecl = swe.sol_eclipse_when_glob(jd_mid - 1.5, swe.FLG_SWIEPH, 0, False)
        if sol_ecl and len(sol_ecl) >= 2 and len(sol_ecl[1]) > 0:
            t_max = float(sol_ecl[1][0])
            if abs(t_max - jd_mid) <= 1.2:
                eclipse_flag = True
                warnings.append({
                    "type": "eclipse",
                    "severity": "warning",
                    "title": f"Sonnenfinsternis-Fenster ({_jd_to_local_iso(t_max, tz)})",
                    "detail": "Bedeutendes Schwellenfenster — ideal für innere Klärung und Innehalten.",
                })
    except Exception:
        pass

    voc = calculate_void_of_course_moon(jd_mid, DEFAULT_SWE_FLAGS)
    if voc["is_void_of_course"]:
        warnings.append({
            "type": "voc",
            "severity": "info",
            "title": f"Void of Course (Mondpause bis {voc['next_sign']})",
            "detail": "Der Mond bildet keinen exakten Hauptaspekt mehr vor dem Zeichenwechsel — Routine pflegen, finale Vertragsabschlüsse vertagen.",
        })

    return {
        "distance_km": round(dist_km),
        "approaching_perigee": speed_dist < 0.0,
        "vertical_cycle": vertical_cycle,
        "node_event": node_event,
        "perigee_event": perigee_event,
        "apogee_event": apogee_event,
        "moon_saturn_opposition": moon_saturn_opp,
        "eclipse_window": eclipse_flag,
        "void_of_course": voc,
        "warnings": warnings,
        "is_disturbed": any(w["severity"] == "warning" for w in warnings),
    }


def _evaluate_day(
    target_date: date,
    tz: ZoneInfo,
    timezone_name: str,
    system: str,
) -> dict[str, Any]:
    local_noon = datetime(target_date.year, target_date.month, target_date.day, 12, 0, 0, tzinfo=tz)
    local_start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0, tzinfo=tz)
    local_end = local_start + timedelta(days=1)

    def _dt_to_jd(dt_obj: datetime) -> float:
        u = dt_obj.astimezone(timezone.utc)
        return swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60.0 + u.second / 3600.0)

    jd_start = _dt_to_jd(local_start)
    jd_noon = _dt_to_jd(local_noon)
    jd_end = _dt_to_jd(local_end)

    sid_lon, sid_speed = _get_sidereal_moon(jd_noon)
    const = _get_constellation_for_lon(sid_lon, system=system)
    transitions = _find_impulse_transitions_in_day(jd_start, jd_end, system=system, tz=tz)
    phase = _moon_phase_details(jd_noon)
    hazards = _analyze_lunar_hazards(jd_noon, tz)

    # Tagesfenster-Zusammenfassung
    if transitions:
        first_part = f"00:00–{transitions[0]['local_time']} Uhr: {transitions[0]['from_impulse']} ({transitions[0]['from_constellation']})"
        second_part = f"ab {transitions[0]['local_time']} Uhr: {transitions[0]['to_impulse']} ({transitions[0]['to_constellation']})"
        day_rhythm_text = f"{first_part} → {second_part}"
    else:
        day_rhythm_text = f"Ganztägig {const['impulse_label']} ({const['name']} · {const['element']})"

    return {
        "date": target_date.isoformat(),
        "day": target_date.day,
        "weekday_short": ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"][target_date.weekday()],
        "timezone": timezone_name,
        "sidereal_longitude": round(sid_lon, 3),
        "sidereal_speed_deg_day": round(sid_speed, 3),
        "constellation": const["name"],
        "constellation_key": const["key"],
        "deg_in_constellation": const["deg_in_section"],
        "element": const["element"],
        "impulse_key": const["impulse_key"],
        "impulse_label": const["impulse_label"],
        "plant_parts": const["plant_parts"],
        "color": const["color"],
        "day_rhythm_text": day_rhythm_text,
        "transitions": transitions,
        "phase": phase,
        "hazards": hazards,
        "practice": {
            "garden": const["garden_tips"],
            "household": const["household_tips"],
            "wellness": const["wellness_tips"],
            "consulting": const["consulting_tips"],
        },
    }


def _client_moon_natal_house(
    jd_noon: float,
    birth_data: dict[str, Any] | None,
    ephe_path: str | Path,
) -> dict[str, Any] | None:
    if not birth_data or not birth_data.get("year") or not birth_data.get("month") or not birth_data.get("day"):
        return None
    hour = int(birth_data.get("hour") if birth_data.get("hour") is not None else 12)
    minute = int(birth_data.get("minute") if birth_data.get("minute") is not None else 0)
    lat = float(birth_data.get("latitude") or 52.52)
    lon = float(birth_data.get("longitude") or 13.405)
    tz = str(birth_data.get("timezone") or "Europe/Berlin")

    t_info = convert_local_to_utc_and_jd(
        int(birth_data["year"]), int(birth_data["month"]), int(birth_data["day"]),
        hour, minute, tz,
    )
    chart = calculate_chart(
        jd_ut=t_info["jd_ut"],
        latitude=lat,
        longitude=lon,
        house_system=str(birth_data.get("house_system") or "P"),
        ephe_path=ephe_path,
        include_chiron=False,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )
    moon_trop = body_longitude(jd_noon, swe.MOON, DEFAULT_SWE_FLAGS)
    cusps = [float(h["longitude"]) for h in chart["houses"]]
    natal_house = int(assign_house_with_sixth_rule(moon_trop, cusps)["geometric_house"])

    house_topics = {
        1: "Ich-Impuls, Auftreten & vitale Selbstwahrnehmung",
        2: "Ressourcen, Werte, Körpergefühl & Materie",
        3: "Alltag, Gespräche, Lernen & Kurztrips",
        4: "Zuhause, Familie, Wurzeln & innerer Rückzug",
        5: "Kreativität, Lebensfreude, Herz & Kinder",
        6: "Alltagsroutine, Ordnung, Arbeit & Gesundheitspflege",
        7: "Partnerschaft, Du-Begegnungen & Verträge",
        8: "Tiefe Wandlung, gemeinsame Werte & Loslassen",
        9: "Sinnsuche, Weiterbildung & Weitblick",
        10: "Berufung, Sichtbarkeit & öffentliche Verantwortung",
        11: "Freunde, Netzwerke, Visionen & Zukunft",
        12: "Stille, Regeneration, Träume & spirituelle Integration",
    }
    return {
        "natal_house": natal_house,
        "house_topic": house_topics[natal_house],
        "house_system": chart["house_system_name"],
    }


def calculate_biodynamic_moon(
    target_date: str | None = None,
    timezone_name: str = "Europe/Berlin",
    system: str = "thun_constellations",
    include_month: bool = True,
    birth_data: dict[str, Any] | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet den biodynamischen Mond- & Alltagskalender inkl. Monatsmatrix und Beste-Tage-Finder."""
    swe.set_ephe_path(str(ephe_path))
    try:
        tz = ZoneInfo(timezone_name)
    except Exception:
        tz = ZoneInfo("Europe/Berlin")
        timezone_name = "Europe/Berlin"

    if target_date:
        t_date = date.fromisoformat(target_date)
    else:
        t_date = datetime.now(tz).date()

    sys_key = "sidereal_30" if system == "sidereal_30" else "thun_constellations"
    today_eval = _evaluate_day(t_date, tz, timezone_name, sys_key)

    month_days: list[dict[str, Any]] = []
    best_days_by_impulse: dict[str, list[str]] = {"root": [], "leaf": [], "flower": [], "fruit": [], "planting": []}
    if include_month:
        num_days = calendar.monthrange(t_date.year, t_date.month)[1]
        for d_num in range(1, num_days + 1):
            d_obj = date(t_date.year, t_date.month, d_num)
            ev = _evaluate_day(d_obj, tz, timezone_name, sys_key)
            month_days.append({
                "date": ev["date"],
                "day": ev["day"],
                "weekday_short": ev["weekday_short"],
                "constellation": ev["constellation"],
                "impulse_key": ev["impulse_key"],
                "impulse_label": ev["impulse_label"],
                "color": ev["color"],
                "is_ascending": ev["hazards"]["vertical_cycle"]["is_ascending"],
                "is_waxing": ev["phase"]["is_waxing"],
                "illumination_pct": ev["phase"]["illumination_pct"],
                "phase_name": ev["phase"]["phase_name"],
                "is_disturbed": ev["hazards"]["is_disturbed"],
                "has_transition": bool(ev["transitions"]),
                "first_transition": ev["transitions"][0]["local_time"] if ev["transitions"] else None,
                "warnings_short": [w["type"] for w in ev["hazards"]["warnings"]],
            })
            if not ev["hazards"]["is_disturbed"]:
                best_days_by_impulse[ev["impulse_key"]].append(ev["date"])
                if not ev["hazards"]["vertical_cycle"]["is_ascending"]:
                    best_days_by_impulse["planting"].append(ev["date"])

    # Persönliches Transithaus des Mondes (optional)
    local_noon = datetime(t_date.year, t_date.month, t_date.day, 12, 0, 0, tzinfo=tz).astimezone(timezone.utc)
    jd_noon = swe.julday(local_noon.year, local_noon.month, local_noon.day, local_noon.hour + local_noon.minute / 60.0)
    natal_house = _client_moon_natal_house(jd_noon, birth_data, ephe_path)

    return {
        "system": sys_key,
        "system_label": "Maria Thun (Astronomische Sternbildgrenzen, siderisch)" if sys_key == "thun_constellations" else "30°-Siderisch (Lahiri)",
        "target_date": t_date.isoformat(),
        "month_label": f"{t_date.month:02d}/{t_date.year}",
        "today": today_eval,
        "month_days": month_days,
        "best_days": {k: v[:6] for k, v in best_days_by_impulse.items()},
        "client_natal_house": natal_house,
        "disclaimer": (
            "Sämtliche Mondstände, Wechselzeiten, Knoten & Erdnähen werden exakt mit Swiss Ephemeris berechnet. "
            "Körper-/Wellness-Tipps dienen der Alltagsorientierung und ersetzen keine medizinische Beratung."
        ),
    }
