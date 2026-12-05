"""Säule 5 Engine 1: Live-Weltraumwetter & Geomagnetik (NOAA SWPC + Astro-Resonanz)."""

from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
import swisseph as swe

from src.astro_math import DEFAULT_SWE_FLAGS, angular_distance, body_longitude
from src.calculator import DEFAULT_EPHE_DIR, ZODIAC_SIGNS, calculate_chart, format_zodiac_position
from src.geocoding import convert_local_to_utc_and_jd

NOAA_FEEDS: dict[str, str] = {
    "kp": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json",
    "kp_forecast": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json",
    "xrays": "https://services.swpc.noaa.gov/json/goes/primary/xrays-1-day.json",
    "scales": "https://services.swpc.noaa.gov/products/noaa-scales.json",
    "wind_summary": "https://services.swpc.noaa.gov/products/summary/solar-wind-speed.json",
    "mag_summary": "https://services.swpc.noaa.gov/products/summary/solar-wind-mag-field.json",
    "rtsw_wind": "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json",
    "rtsw_mag": "https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json",
}

CACHE_TTL_SECONDS = 600  # 10 Minuten TTL gemäß Implementierungsplan
_CACHE: dict[str, Any] = {"timestamp": 0.0, "data": None}


def clear_space_weather_cache() -> None:
    """Leert den In-Memory-Cache (hilfreich für Tests & explizites Live-Refresh)."""
    _CACHE["timestamp"] = 0.0
    _CACHE["data"] = None


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        num = float(val)
        return num if math.isfinite(num) else None
    except (TypeError, ValueError):
        return None


def _kp_to_g_scale(kp: float) -> tuple[str, str]:
    if kp >= 9.0:
        return "G5", "Extremer geomagnetischer Sturm"
    if kp >= 8.0:
        return "G4", "Schwerer geomagnetischer Sturm"
    if kp >= 7.0:
        return "G3", "Starker geomagnetischer Sturm"
    if kp >= 6.0:
        return "G2", "Moderater geomagnetischer Sturm"
    if kp >= 5.0:
        return "G1", "Leichter geomagnetischer Sturm"
    if kp >= 4.0:
        return "G0 (Aktiv)", "Unruhige Magnetosphäre"
    return "G0", "Ruhige bis ausgeglichene Magnetosphäre"


def _flux_to_flare_class(flux: float | None) -> dict[str, Any]:
    """Klassifiziert GOES 0.1–0.8 nm Röntgenfluss (W/m²) nach A/B/C/M/X."""
    if flux is None or flux <= 0:
        return {"class_letter": "A", "label": "A0.0", "r_scale": "R0", "flux": 0.0}
    if flux < 1e-7:
        sub = max(0.1, round(flux / 1e-8, 1))
        return {"class_letter": "A", "label": f"A{sub:.1f}", "r_scale": "R0", "flux": flux}
    if flux < 1e-6:
        sub = round(flux / 1e-7, 1)
        return {"class_letter": "B", "label": f"B{sub:.1f}", "r_scale": "R0", "flux": flux}
    if flux < 1e-5:
        sub = round(flux / 1e-6, 1)
        return {"class_letter": "C", "label": f"C{sub:.1f}", "r_scale": "R0", "flux": flux}
    if flux < 1e-4:
        sub = round(flux / 1e-5, 1)
        r_scale = "R2" if flux >= 5e-5 else "R1"
        return {"class_letter": "M", "label": f"M{sub:.1f}", "r_scale": r_scale, "flux": flux}
    sub = round(flux / 1e-4, 1)
    if flux >= 2e-3:
        r_scale = "R5"
    elif flux >= 1e-3:
        r_scale = "R4"
    else:
        r_scale = "R3"
    return {"class_letter": "X", "label": f"X{sub:.1f}", "r_scale": r_scale, "flux": flux}


def _aurora_latitude(kp: float) -> dict[str, Any]:
    """Schätzt die südlichste Polarlicht-Sichtbarkeitsbreite (geomagnetisch) ab."""
    if kp >= 8.0:
        lat = 45
        dach = "Hohe Chance bis in den Alpenraum / Süddeutschland (bei klarem Himmel)"
    elif kp >= 7.0:
        lat = 48
        dach = "Gute Sichtchance in Nord- & Mitteldeutschland, fotografisch bis Alpenraum"
    elif kp >= 6.0:
        lat = 52
        dach = "Mögliche Sichtung an Nord-/Ostsee & Norddeutschland"
    elif kp >= 5.0:
        lat = 56
        dach = "Vorwiegend Skandinavien / Schottland (fotografisch selten an der Küste)"
    else:
        lat = 62
        dach = "Nur Polarkreis (Nord-Skandinavien, Island, Alaska)"
    return {"min_latitude_deg": lat, "dach_visibility": dach}


def _parse_kp_rows(raw: Any) -> list[dict[str, Any]]:
    """Parst sowohl list[dict] (`Kp` / `kp`) als auch 2D-Header-Arrays der NOAA."""
    if not isinstance(raw, list) or not raw:
        return []
    rows: list[dict[str, Any]] = []
    if isinstance(raw[0], list):
        headers = [str(h).strip() for h in raw[0]]
        for item in raw[1:]:
            if isinstance(item, list) and len(item) >= 2:
                rec = {headers[i]: item[i] for i in range(min(len(headers), len(item)))}
                rows.append(rec)
    else:
        rows = [item for item in raw if isinstance(item, dict)]

    parsed: list[dict[str, Any]] = []
    for rec in rows:
        kp_val = _safe_float(rec.get("Kp") if "Kp" in rec else rec.get("kp"))
        t_tag = str(rec.get("time_tag") or "").strip()
        if kp_val is None or not t_tag:
            continue
        parsed.append({
            "time_tag": t_tag,
            "kp": round(kp_val, 2),
            "a_running": _safe_float(rec.get("a_running")),
            "station_count": rec.get("station_count"),
            "observed": str(rec.get("observed") or "observed"),
            "noaa_scale": rec.get("noaa_scale"),
        })
    parsed.sort(key=lambda r: r["time_tag"])
    return parsed


def _parse_xrays(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, list):
        return {"current": _flux_to_flare_class(None), "peak_24h": _flux_to_flare_class(None), "series": []}
    long_band = [
        r for r in raw
        if isinstance(r, dict) and str(r.get("energy") or "").strip() == "0.1-0.8nm"
        and _safe_float(r.get("flux")) is not None
    ]
    if not long_band:
        long_band = [r for r in raw if isinstance(r, dict) and _safe_float(r.get("flux")) is not None]
    long_band.sort(key=lambda r: str(r.get("time_tag") or ""))
    if not long_band:
        return {"current": _flux_to_flare_class(None), "peak_24h": _flux_to_flare_class(None), "series": []}

    latest = long_band[-1]
    peak = max(long_band, key=lambda r: float(r["flux"]))
    # Kompakt auf ~96 Punkte (ca. 15-Minuten-Takt) herunterrechnen für schnelle SVGs
    step = max(1, len(long_band) // 96)
    sampled = long_band[::step]
    if sampled[-1] is not long_band[-1]:
        sampled.append(long_band[-1])

    series = [
        {
            "time_tag": str(r.get("time_tag") or ""),
            "flux": float(r["flux"]),
            "log_flux": round(math.log10(max(float(r["flux"]), 1e-9)), 3),
            "label": _flux_to_flare_class(float(r["flux"]))["label"],
        }
        for r in sampled
    ]
    return {
        "current": {**_flux_to_flare_class(float(latest["flux"])), "time_tag": str(latest.get("time_tag") or "")},
        "peak_24h": {**_flux_to_flare_class(float(peak["flux"])), "time_tag": str(peak.get("time_tag") or "")},
        "series": series,
    }


def _parse_solar_wind(
    wind_sum: Any,
    mag_sum: Any,
    rtsw_wind: Any,
    rtsw_mag: Any,
) -> dict[str, Any]:
    speed = None
    density = None
    temperature = None
    bt = None
    bz = None
    wind_time = None
    mag_time = None
    source_spacecraft = "DSCOVR/ACE"

    if isinstance(wind_sum, list) and wind_sum and isinstance(wind_sum[-1], dict):
        speed = _safe_float(wind_sum[-1].get("proton_speed"))
        wind_time = wind_sum[-1].get("time_tag")

    if isinstance(mag_sum, list) and mag_sum and isinstance(mag_sum[-1], dict):
        bt = _safe_float(mag_sum[-1].get("bt"))
        bz = _safe_float(mag_sum[-1].get("bz_gsm"))
        mag_time = mag_sum[-1].get("time_tag")

    if isinstance(rtsw_wind, list) and rtsw_wind:
        valid_w = [
            r for r in rtsw_wind
            if isinstance(r, dict) and _safe_float(r.get("proton_speed")) is not None
        ]
        if valid_w:
            active_w = [r for r in valid_w if r.get("active") is True] or valid_w
            active_w.sort(key=lambda r: str(r.get("time_tag") or ""))
            last_w = active_w[-1]
            if speed is None:
                speed = _safe_float(last_w.get("proton_speed"))
                wind_time = last_w.get("time_tag")
            density = _safe_float(last_w.get("proton_density"))
            temperature = _safe_float(last_w.get("proton_temperature"))
            if last_w.get("source"):
                source_spacecraft = str(last_w.get("source"))

    if isinstance(rtsw_mag, list) and rtsw_mag:
        valid_m = [
            r for r in rtsw_mag
            if isinstance(r, dict) and _safe_float(r.get("bt")) is not None
        ]
        if valid_m:
            active_m = [r for r in valid_m if r.get("active") is True] or valid_m
            active_m.sort(key=lambda r: str(r.get("time_tag") or ""))
            last_m = active_m[-1]
            if bt is None:
                bt = _safe_float(last_m.get("bt"))
                mag_time = last_m.get("time_tag")
            if bz is None:
                bz = _safe_float(last_m.get("bz_gsm"))

    bz_coupling = "Neutral / nach Norden"
    if bz is not None:
        if bz <= -10.0:
            bz_coupling = "Stark südlich (hohe Magnetosphären-Kopplung)"
        elif bz <= -5.0:
            bz_coupling = "Südlich ausgerichtet (erhöhte Kopplung)"
        elif bz < 0.0:
            bz_coupling = "Leicht südlich"

    speed_regime = "Unbekannt"
    if speed is not None:
        if speed >= 700:
            speed_regime = "Sehr schneller Sonnenwind-Strom"
        elif speed >= 500:
            speed_regime = "Erhöhter Sonnenwind (koronales Loch / CME-Flanke)"
        elif speed >= 380:
            speed_regime = "Moderater Sonnenwind"
        else:
            speed_regime = "Ruhiger langsamer Sonnenwind"

    return {
        "speed_kms": round(speed, 1) if speed is not None else None,
        "density_pcm3": round(density, 2) if density is not None else None,
        "temperature_k": round(temperature) if temperature is not None else None,
        "bt_nt": round(bt, 1) if bt is not None else None,
        "bz_gsm_nt": round(bz, 1) if bz is not None else None,
        "bz_coupling": bz_coupling,
        "speed_regime": speed_regime,
        "source": source_spacecraft,
        "wind_time_tag": wind_time,
        "mag_time_tag": mag_time,
    }


def _parse_scales(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return {}
    today = raw.get("0") if isinstance(raw.get("0"), dict) else {}
    def _extract_scale(obj: dict[str, Any], key: str) -> dict[str, Any]:
        sub = obj.get(key) if isinstance(obj.get(key), dict) else {}
        return {
            "scale": f"{key}{sub.get('Scale', '0') or '0'}",
            "level": int(_safe_float(sub.get("Scale")) or 0),
            "text": str(sub.get("Text") or "none"),
            "minor_prob": sub.get("MinorProb"),
            "major_prob": sub.get("MajorProb"),
            "prob": sub.get("Prob"),
        }

    forecast_days = []
    for day_key, label in (("1", "Morgen (+1 Tag)"), ("2", "Übermorgen (+2 Tage)"), ("3", "+3 Tage")):
        d_obj = raw.get(day_key)
        if isinstance(d_obj, dict):
            forecast_days.append({
                "day_key": day_key,
                "label": label,
                "date": d_obj.get("DateStamp"),
                "G": _extract_scale(d_obj, "G"),
                "R": _extract_scale(d_obj, "R"),
                "S": _extract_scale(d_obj, "S"),
            })

    return {
        "stamp": f"{today.get('DateStamp', '')} {today.get('TimeStamp', '')}".strip(),
        "G": _extract_scale(today, "G"),
        "R": _extract_scale(today, "R"),
        "S": _extract_scale(today, "S"),
        "forecast_3d": forecast_days,
    }


def _build_cosmic_weather_report(
    kp_now: float,
    flare_peak_letter: str,
    speed_kms: float | None,
    bz_nt: float | None,
) -> dict[str, Any]:
    """Erstellt die ruhige, reflektierte Einordnung ('Kosmischer Wetterbericht')."""
    score = kp_now * 10.0
    if flare_peak_letter == "M":
        score += 12.0
    elif flare_peak_letter == "X":
        score += 24.0
    elif flare_peak_letter == "C":
        score += 4.0
    if speed_kms is not None and speed_kms >= 550:
        score += 8.0
    if bz_nt is not None and bz_nt <= -5.0:
        score += 8.0
    score = round(max(0.0, min(100.0, score)))

    if score >= 75:
        level = "Hochspannung"
        color = "#c85a4b"
        summary = (
            "Deutliche geomagnetische bzw. solare Aktivität. Sensible Menschen nehmen solche Tage oft als "
            "innere Unruhe, intensivere Träume oder erhöhte Reizoffenheit wahr."
        )
        counselor_note = (
            "In der Beratung bewusst langsamer sprechen, Erdungsanker anbieten und keine unnötige Dramatik verstärken."
        )
        self_care = "Viel stilles Wasser, reizreduzierter Abend, Barfuß- oder Naturkontakt und bewusste Bildschirmpausen."
    elif score >= 52:
        level = "Elektrisiert"
        color = "#c76852"
        summary = (
            "Erhöhte Sonnenwind- oder Magnetfelddynamik. Eine wache, leicht prickelnde Tagesatmosphäre, "
            "die Kreativität und Erkenntnisse fördert, aber auch schnelle Ermüdung bringen kann."
        )
        counselor_note = (
            "Klare Struktur im Gespräch halten; ideal für Aha-Momente, wenn genügend Pausen zwischen den Themen bleiben."
        )
        self_care = "Koffein nach Mittag reduzieren, Atem vertiefen und Abendsonne oder warmes Licht bevorzugen."
    elif score >= 32:
        level = "Verdichtet"
        color = "#c9a86a"
        summary = (
            "Leicht bewegte Magnetosphäre bei moderatem solaren Hintergrund. Gute Mischung aus Präsenz "
            "und feiner Wahrnehmung ohne spürbare Übersteuerung."
        )
        counselor_note = "Normales Sitzungstempo; gute Bedingungen für konzentrierte Radix- und Transit-Analysen."
        self_care = "Kurze Bewegungspausen an der frischen Luft stabilisieren den Biorhythmus."
    elif score >= 16:
        level = "Belebt"
        color = "#6e9678"
        summary = (
            "Ausgeglichenes Weltraumwetter mit sanfter solarer Brise. Das Nervensystem findet leicht in einen "
            "klaren, geerdeten Rhythmus."
        )
        counselor_note = "Tragfähige Grundatmosphäre für anspruchsvolle Beratungsgespräche und tiefgehende Reflexion."
        self_care = "Guter Tag für gleichmäßige Routinen und ungestörten Schlaf."
    else:
        level = "Ruhig"
        color = "#5d84a6"
        summary = (
            "Sehr ruhiges Erdmagnetfeld und niedriger Röntgenhintergrund. Ideales kosmisches Klima für "
            "feine Intuition, tiefe Regeneration und ruhige Innenschau."
        )
        counselor_note = "Perfekt für stille, meditative Beratungsformate, Familien- oder Traumdeutung."
        self_care = "Tiefe Erholung nutzen und feine innere Impulse ungestört wahrnehmen."

    return {
        "sensitivity_score": score,
        "level": level,
        "color": color,
        "summary": summary,
        "counselor_note": counselor_note,
        "self_care": self_care,
    }


def _compute_solar_astro_resonance(
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
    birth_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verknüpft aktuelles Sonnenwetter mit dem ekliptikalen Sonnen-/Mondstand (optional + Klienten-Radix)."""
    swe.set_ephe_path(str(ephe_path))
    now_utc = datetime.now(timezone.utc)
    jd_now = swe.julday(
        now_utc.year,
        now_utc.month,
        now_utc.day,
        now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
    )
    sun_lon = body_longitude(jd_now, swe.SUN, DEFAULT_SWE_FLAGS)
    moon_lon = body_longitude(jd_now, swe.MOON, DEFAULT_SWE_FLAGS)
    sun_fmt = format_zodiac_position(sun_lon)
    moon_fmt = format_zodiac_position(moon_lon)

    aspect_targets = [
        ("mars", "Mars", swe.MARS),
        ("uranus", "Uranus", swe.URANUS),
        ("neptune", "Neptun", swe.NEPTUNE),
        ("pluto", "Pluto", swe.PLUTO),
        ("saturn", "Saturn", swe.SATURN),
    ]
    major_angles = ((0.0, "Konjunktion"), (90.0, "Quadrat"), (120.0, "Trigon"), (180.0, "Opposition"))
    solar_aspects: list[dict[str, Any]] = []
    for p_key, p_name, swe_id in aspect_targets:
        p_lon = body_longitude(jd_now, swe_id, DEFAULT_SWE_FLAGS)
        dist = angular_distance(sun_lon, p_lon)
        for ang, ang_name in major_angles:
            orb = abs(dist - ang)
            if orb <= 3.5:
                solar_aspects.append({
                    "planet": p_name,
                    "planet_key": p_key,
                    "aspect": ang_name,
                    "orb": round(orb, 2),
                })

    radix_hits: list[dict[str, Any]] = []
    client_summary = None
    if birth_data and birth_data.get("year") and birth_data.get("month") and birth_data.get("day"):
        hour = int(birth_data.get("hour") if birth_data.get("hour") is not None else 12)
        minute = int(birth_data.get("minute") if birth_data.get("minute") is not None else 0)
        lat = float(birth_data.get("latitude") or 52.52)
        lon = float(birth_data.get("longitude") or 13.405)
        tz = str(birth_data.get("timezone") or "Europe/Berlin")
        time_info = convert_local_to_utc_and_jd(
            int(birth_data["year"]), int(birth_data["month"]), int(birth_data["day"]),
            hour, minute, tz,
        )
        chart = calculate_chart(
            jd_ut=time_info["jd_ut"],
            latitude=lat,
            longitude=lon,
            house_system=str(birth_data.get("house_system") or "P"),
            ephe_path=ephe_path,
            include_chiron=False,
            include_pholus=False,
            include_lilith=False,
            include_aspects=False,
        )
        focus_keys = {"sun", "moon", "mercury", "mars", "uranus"}
        natal_points = [
            {"key": p["key"], "label": p["name"], "lon": float(p["longitude"])}
            for p in chart["planets"]
            if p["key"] in focus_keys
        ]
        natal_points.append({"key": "ac", "label": "Aszendent (AC)", "lon": float(chart["angles"]["AC"]["longitude"])})
        natal_points.append({"key": "mc", "label": "Himmelsmitte (MC)", "lon": float(chart["angles"]["MC"]["longitude"])})

        for sky_label, sky_lon in (("Transit-Sonne", sun_lon), ("Transit-Mond", moon_lon)):
            for np_item in natal_points:
                d = angular_distance(sky_lon, np_item["lon"])
                for ang, ang_name in major_angles:
                    orb = abs(d - ang)
                    if orb <= 3.0:
                        radix_hits.append({
                            "transit": sky_label,
                            "natal": np_item["label"],
                            "aspect": ang_name,
                            "orb": round(orb, 2),
                        })
        radix_hits.sort(key=lambda x: x["orb"])
        client_summary = {
            "sun_sign": chart["planets"][0]["sign"],
            "moon_sign": chart["planets"][1]["sign"],
            "ascendant": chart["angles"]["AC"]["sign"],
        }

    return {
        "utc_iso": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sun_position": sun_fmt["formatted"],
        "moon_position": moon_fmt["formatted"],
        "solar_aspects": solar_aspects,
        "radix_hits": radix_hits[:8],
        "client_summary": client_summary,
    }


def _fetch_one_feed(key: str, url: str, timeout: float = 5.0) -> tuple[str, Any, str | None]:
    try:
        resp = requests.get(url, timeout=timeout, headers={"Accept": "application/json", "User-Agent": "Himmelsarchiv/2.3"})
        resp.raise_for_status()
        return key, resp.json(), None
    except Exception as exc:
        return key, None, str(exc)


def _offline_fallback_snapshot() -> dict[str, Any]:
    return {
        "kp_current": 2.0,
        "kp_time_tag": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:00:00Z"),
        "g_scale": "G0",
        "g_label": "Ruhige bis ausgeglichene Magnetosphäre",
        "kp_history_48h": [],
        "kp_forecast_72h": [],
        "xrays": {
            "current": {"class_letter": "B", "label": "B2.0", "r_scale": "R0", "flux": 2e-7, "time_tag": ""},
            "peak_24h": {"class_letter": "B", "label": "B5.0", "r_scale": "R0", "flux": 5e-7, "time_tag": ""},
            "series": [],
        },
        "solar_wind": {
            "speed_kms": 400.0,
            "density_pcm3": 4.5,
            "temperature_k": 90000,
            "bt_nt": 5.0,
            "bz_gsm_nt": 0.5,
            "bz_coupling": "Neutral / nach Norden",
            "speed_regime": "Moderater Sonnenwind (Referenzwert)",
            "source": "Offline-Referenz",
            "wind_time_tag": None,
            "mag_time_tag": None,
        },
        "scales": {
            "stamp": "",
            "G": {"scale": "G0", "level": 0, "text": "none"},
            "R": {"scale": "R0", "level": 0, "text": "none"},
            "S": {"scale": "S0", "level": 0, "text": "none"},
            "forecast_3d": [],
        },
        "source_status": "offline_fallback",
        "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "feeds_ok": 0,
        "feeds_total": len(NOAA_FEEDS),
        "feed_errors": {"all": "NOAA SWPC aktuell nicht erreichbar – Offline-Referenzwerte aktiv."},
    }


def fetch_noaa_snapshot(force_refresh: bool = False, timeout: float = 5.0) -> dict[str, Any]:
    """Ruft alle verifizierten NOAA-SWPC-Feeds parallel ab (mit 10-Minuten-TTL-Cache & Fallback)."""
    now_ts = time.time()
    if not force_refresh and _CACHE["data"] is not None and (now_ts - float(_CACHE["timestamp"])) < CACHE_TTL_SECONDS:
        cached = dict(_CACHE["data"])
        cached["from_cache"] = True
        return cached

    results: dict[str, Any] = {}
    errors: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=len(NOAA_FEEDS)) as pool:
        futures = [pool.submit(_fetch_one_feed, k, u, timeout) for k, u in NOAA_FEEDS.items()]
        for fut in futures:
            k, payload, err = fut.result()
            if err is None and payload is not None:
                results[k] = payload
            else:
                errors[k] = err or "Keine Daten"

    if not results:
        if _CACHE["data"] is not None:
            stale = dict(_CACHE["data"])
            stale["source_status"] = "cached_stale"
            stale["from_cache"] = True
            stale["feed_errors"] = errors
            return stale
        return _offline_fallback_snapshot()

    kp_obs = _parse_kp_rows(results.get("kp"))
    kp_fc = _parse_kp_rows(results.get("kp_forecast"))
    kp_now = kp_obs[-1]["kp"] if kp_obs else (kp_fc[0]["kp"] if kp_fc else 2.0)
    kp_time_tag = kp_obs[-1]["time_tag"] if kp_obs else (kp_fc[0]["time_tag"] if kp_fc else "")
    g_scale, g_label = _kp_to_g_scale(kp_now)

    xrays = _parse_xrays(results.get("xrays"))
    solar_wind = _parse_solar_wind(
        results.get("wind_summary"),
        results.get("mag_summary"),
        results.get("rtsw_wind"),
        results.get("rtsw_mag"),
    )
    scales = _parse_scales(results.get("scales"))

    # Wenn Scales-Feed ein höheres/offizielles G hat, übernehmen wir dessen Text ergänzend
    if scales.get("G", {}).get("level", 0) > 0 and g_scale == "G0":
        g_scale = scales["G"]["scale"]

    snapshot = {
        "kp_current": round(kp_now, 2),
        "kp_time_tag": kp_time_tag,
        "g_scale": g_scale,
        "g_label": g_label,
        "kp_history_48h": kp_obs[-16:],
        "kp_forecast_72h": [r for r in kp_fc if r.get("observed") != "observed"][:24] or kp_fc[-24:],
        "xrays": xrays,
        "solar_wind": solar_wind,
        "scales": scales,
        "source_status": "live" if not errors else "partial",
        "from_cache": False,
        "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "feeds_ok": len(results),
        "feeds_total": len(NOAA_FEEDS),
        "feed_errors": errors,
    }
    _CACHE["timestamp"] = now_ts
    _CACHE["data"] = snapshot
    return snapshot


def calculate_space_weather(
    force_refresh: bool = False,
    birth_data: dict[str, Any] | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das vollständige Live-Weltraumwetter inkl. Kosmischem Wetterbericht & Astro-Resonanz."""
    snap = fetch_noaa_snapshot(force_refresh=force_refresh)
    kp_now = float(snap["kp_current"])
    peak_letter = str(snap["xrays"]["peak_24h"].get("class_letter") or "B")
    wind_speed = snap["solar_wind"].get("speed_kms")
    bz_nt = snap["solar_wind"].get("bz_gsm_nt")

    report = _build_cosmic_weather_report(kp_now, peak_letter, wind_speed, bz_nt)
    aurora = _aurora_latitude(kp_now)
    astro = _compute_solar_astro_resonance(ephe_path=ephe_path, birth_data=birth_data)

    return {
        **snap,
        "aurora": aurora,
        "report": report,
        "astro_resonance": astro,
        "disclaimer": (
            "Physikalische Messdaten stammen von NOAA Space Weather Prediction Center (SWPC). "
            "Der 'Kosmische Wetterbericht' ist eine ruhige Einordnung für Achtsamkeit & Beratung, keine medizinische Aussage."
        ),
    }
