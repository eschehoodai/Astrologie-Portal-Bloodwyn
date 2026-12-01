"""Gemeinsame astronomisch-mathematische Hilfsfunktionen auf Basis von Swiss Ephemeris."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import swisseph as swe

DEFAULT_SWE_FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED


def signed_angle_diff(lon_a: float, lon_b: float) -> float:
    """Vorzeichenbehaftete Winkeldifferenz (lon_a - lon_b) im Bereich [-180, +180)."""
    return ((float(lon_a) - float(lon_b) + 180.0) % 360.0) - 180.0


def angular_distance(lon_a: float, lon_b: float) -> float:
    """Kleinster ungerichteter Winkelabstand zweier ekliptikaler Längen [0, 180]."""
    return abs(signed_angle_diff(lon_a, lon_b))


def jd_to_utc_iso(jd_ut: float) -> str:
    """Wandelt ein Julianisches Datum (UT) in einen UTC-ISO-8601-String um."""
    year, month, day, hour_float = swe.revjul(float(jd_ut), swe.GREG_CAL)
    total_seconds = round(hour_float * 3600.0)
    hour = total_seconds // 3600
    rem = total_seconds % 3600
    minute = rem // 60
    second = rem % 60
    if hour >= 24:
        # Auf nächsten Tag überlaufen über erneut revjul auf gerundetes JD
        return jd_to_utc_iso(float(jd_ut) + 1e-6)
    dt = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second), tzinfo=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def body_longitude(jd_ut: float, swe_body: int, flags: int = DEFAULT_SWE_FLAGS) -> float:
    """Liefert die normierte ekliptikale Länge (0..360°) eines Körpers zum Zeitpunkt JD_UT."""
    values, _ = swe.calc_ut(float(jd_ut), swe_body, flags)
    return float(values[0]) % 360.0


def find_body_longitude_jd(
    swe_body: int,
    target_lon: float,
    low_jd: float,
    high_jd: float,
    flags: int = DEFAULT_SWE_FLAGS,
    tol_deg: float = 1e-8,
    max_iter: int = 60,
) -> float:
    """Findet per Bisektion im Intervall [low_jd, high_jd] das JD_UT, bei dem der Körper `target_lon` erreicht."""
    target = float(target_lon) % 360.0
    lo = float(low_jd)
    hi = float(high_jd)
    f_lo = signed_angle_diff(body_longitude(lo, swe_body, flags), target)

    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        f_mid = signed_angle_diff(body_longitude(mid, swe_body, flags), target)
        if abs(f_mid) < tol_deg or abs(hi - lo) < 1e-10:
            return mid
        if (f_lo <= 0.0 and f_mid <= 0.0) or (f_lo > 0.0 and f_mid > 0.0):
            lo = mid
            f_lo = f_mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def find_solar_arc_jd(birth_jd: float, arc_deg: float, flags: int = DEFAULT_SWE_FLAGS) -> float:
    """Berechnet per Bisektion exakt das JD_UT, an dem die Sonne `arc_deg` relativ zur Geburt stand."""
    sun_birth_lon = body_longitude(birth_jd, swe.SUN, flags)
    target_lon = (sun_birth_lon + float(arc_deg)) % 360.0
    approx_days = float(arc_deg) * (365.2425 / 360.0)
    low = float(birth_jd) + approx_days - 7.0
    high = float(birth_jd) + approx_days + 7.0
    return find_body_longitude_jd(swe.SUN, target_lon, low, high, flags=flags, tol_deg=1e-8)


def find_sign_ingress_jd(
    swe_body: int,
    start_jd: float,
    flags: int = DEFAULT_SWE_FLAGS,
    max_days: float = 4.0,
    step_days: float = 0.08,
) -> dict[str, Any]:
    """Findet den exakten Zeitpunkt des nächsten vorwärtsgerichteten Zeichenwechsels nach `start_jd`."""
    lon0 = body_longitude(start_jd, swe_body, flags)
    cur_sign = int(lon0 // 30.0) % 12
    next_sign = (cur_sign + 1) % 12
    target_lon = (next_sign * 30.0) % 360.0

    t_prev = float(start_jd)
    t_limit = t_prev + float(max_days)
    t_curr = t_prev + step_days

    while t_curr <= t_limit + 1e-9:
        t_probe = min(t_curr, t_limit)
        lon_curr = body_longitude(t_probe, swe_body, flags)
        sign_curr = int(lon_curr // 30.0) % 12
        if sign_curr != cur_sign:
            # Sicherstellen, dass der Vorwärts-Ingress über target_lon passiert ist
            ingress_jd = find_body_longitude_jd(swe_body, target_lon, t_prev, t_probe, flags=flags, tol_deg=1e-8)
            return {
                "jd_ut": ingress_jd,
                "utc_iso": jd_to_utc_iso(ingress_jd),
                "from_sign_index": cur_sign,
                "to_sign_index": next_sign,
                "target_longitude": target_lon,
            }
        t_prev = t_probe
        t_curr += step_days

    raise RuntimeError(f"Kein Zeichenwechsel für Körper {swe_body} innerhalb von {max_days} Tagen gefunden.")


def _aspect_error(jd_ut: float, body_a: int, body_b: int, signed_angle: float, flags: int) -> float:
    lon_a = body_longitude(jd_ut, body_a, flags)
    lon_b = body_longitude(jd_ut, body_b, flags)
    sep = (lon_a - lon_b) % 360.0
    return signed_angle_diff(sep, signed_angle % 360.0)


def find_next_exact_aspect_jd(
    body_a: int,
    body_b: int,
    aspect_deg: float,
    start_jd: float,
    end_jd: float,
    flags: int = DEFAULT_SWE_FLAGS,
    step_days: float = 0.04,
) -> float | None:
    """Sucht den frühesten exakten Aspekt `aspect_deg` zwischen `body_a` und `body_b` in (start_jd, end_jd]."""
    angle = float(aspect_deg) % 360.0
    target_angles = [angle] if angle in (0.0, 180.0) else [angle, (360.0 - angle) % 360.0]

    earliest_jd: float | None = None
    t_start = float(start_jd) + 1e-6  # Direkt aktuelle Exaktheit nicht doppelt zählen
    t_end = float(end_jd)
    if t_end <= t_start:
        return None

    for target in target_angles:
        t0 = t_start
        f0 = _aspect_error(t0, body_a, body_b, target, flags)
        while t0 < t_end:
            t1 = min(t0 + step_days, t_end)
            f1 = _aspect_error(t1, body_a, body_b, target, flags)
            # Nur echte Nulldurchgänge (keine ±180°-Sprünge) verfeinern
            if abs(f0) < 40.0 and abs(f1) < 40.0 and ((f0 <= 0.0 <= f1) or (f1 <= 0.0 <= f0)):
                lo, hi = t0, t1
                flo = f0
                for _ in range(45):
                    mid = 0.5 * (lo + hi)
                    fmid = _aspect_error(mid, body_a, body_b, target, flags)
                    if abs(fmid) < 1e-7 or abs(hi - lo) < 1e-9:
                        lo = hi = mid
                        break
                    if (flo <= 0.0 and fmid <= 0.0) or (flo > 0.0 and fmid > 0.0):
                        lo = mid
                        flo = fmid
                    else:
                        hi = mid
                hit_jd = 0.5 * (lo + hi)
                if earliest_jd is None or hit_jd < earliest_jd:
                    earliest_jd = hit_jd
                break
            t0, f0 = t1, f1

    return earliest_jd


def find_sunrise_jd(jd_ut: float, latitude: float, longitude: float) -> float | None:
    """Berechnet den Sonnenaufgang ab `jd_ut` über swe.rise_trans (oder None bei Polartag/-nacht)."""
    try:
        res_flag, tret = swe.rise_trans(
            float(jd_ut),
            swe.SUN,
            swe.CALC_RISE | swe.BIT_DISC_CENTER,
            (float(longitude), float(latitude), 0.0),
            0.0,
            0.0,
            swe.FLG_SWIEPH,
        )
        if res_flag == 0 and tret:
            return float(tret[0])
    except Exception:
        return None
    return None


def find_sunset_jd(jd_ut: float, latitude: float, longitude: float) -> float | None:
    """Berechnet den Sonnenuntergang ab `jd_ut` über swe.rise_trans (oder None bei Polartag/-nacht)."""
    try:
        res_flag, tret = swe.rise_trans(
            float(jd_ut),
            swe.SUN,
            swe.CALC_SET | swe.BIT_DISC_CENTER,
            (float(longitude), float(latitude), 0.0),
            0.0,
            0.0,
            swe.FLG_SWIEPH,
        )
        if res_flag == 0 and tret:
            return float(tret[0])
    except Exception:
        return None
    return None


def find_previous_syzygy_jd(jd_ut: float, flags: int = DEFAULT_SWE_FLAGS) -> dict[str, Any]:
    """Findet die jüngste Syzygie (Neumond oder Vollmond) streng vor `jd_ut` per Bisektion."""
    t_end = float(jd_ut) - 1e-6
    t_min = t_end - 18.0
    step = 0.5
    best_hit: tuple[float, str] | None = None

    def _syz_err(t: float, target_elong: float) -> float:
        sun_lon = body_longitude(t, swe.SUN, flags)
        moon_lon = body_longitude(t, swe.MOON, flags)
        return signed_angle_diff(moon_lon - sun_lon, target_elong)

    for target_elong, label in ((0.0, "Neumond"), (180.0, "Vollmond")):
        t_hi = t_end
        e_hi = _syz_err(t_hi, target_elong)
        while t_hi > t_min:
            t_lo = max(t_hi - step, t_min)
            e_lo = _syz_err(t_lo, target_elong)
            if abs(e_lo) < 40.0 and abs(e_hi) < 40.0 and ((e_lo <= 0.0 <= e_hi) or (e_hi <= 0.0 <= e_lo)):
                lo, hi = t_lo, t_hi
                flo = e_lo
                for _ in range(45):
                    mid = 0.5 * (lo + hi)
                    fmid = _syz_err(mid, target_elong)
                    if abs(fmid) < 1e-7 or abs(hi - lo) < 1e-9:
                        lo = hi = mid
                        break
                    if (flo <= 0.0 and fmid <= 0.0) or (flo > 0.0 and fmid > 0.0):
                        lo = mid
                        flo = fmid
                    else:
                        hi = mid
                hit_jd = 0.5 * (lo + hi)
                if best_hit is None or hit_jd > best_hit[0]:
                    best_hit = (hit_jd, label)
                break
            t_hi, e_hi = t_lo, e_lo

    if best_hit is None:
        raise RuntimeError("Keine vorangehende Syzygie im 18-Tage-Fenster gefunden.")

    syz_jd, syz_type = best_hit
    sun_lon = body_longitude(syz_jd, swe.SUN, flags)
    moon_lon = body_longitude(syz_jd, swe.MOON, flags)
    return {
        "jd_ut": syz_jd,
        "utc_iso": jd_to_utc_iso(syz_jd),
        "type": syz_type,
        "sun_longitude": sun_lon,
        "moon_longitude": moon_lon,
        "longitude": sun_lon if syz_type == "Neumond" else moon_lon,
    }
