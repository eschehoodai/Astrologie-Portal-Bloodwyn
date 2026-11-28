"""Ortsauflösung über OpenStreetMap Nominatim und historische Zeitzonen via IANA zoneinfo/tzdata."""

from __future__ import annotations

from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any
from zoneinfo import ZoneInfo

from geopy.exc import GeopyError
from geopy.geocoders import Nominatim
import swisseph as swe
from timezonefinder import TimezoneFinder

NOMINATIM_USER_AGENT = "astro_primaerquellen_rechner_v1"


@lru_cache(maxsize=1)
def _get_geocoder() -> Nominatim:
    return Nominatim(user_agent=NOMINATIM_USER_AGENT, timeout=10)


@lru_cache(maxsize=1)
def _get_timezone_finder() -> TimezoneFinder:
    return TimezoneFinder()


def format_utc_offset(offset: timedelta | None) -> str:
    """Formatiert einen timedelta-Offset als ISO-Offset wie '+02:00' oder '+00:53:28'."""
    if offset is None:
        return "+00:00"
    total_seconds = int(round(offset.total_seconds()))
    sign = "+" if total_seconds >= 0 else "-"
    abs_seconds = abs(total_seconds)
    hours, rem = divmod(abs_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    if seconds:
        return f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{sign}{hours:02d}:{minutes:02d}"


def timezone_for_coordinates(latitude: float, longitude: float) -> str:
    """Ermittelt den IANA-Zeitzonennamen für geographische Koordinaten."""
    tf = _get_timezone_finder()
    tz_name = tf.timezone_at(lat=latitude, lng=longitude)
    if not tz_name:
        raise ValueError(
            f"Keine IANA-Zeitzone für Koordinaten ({latitude}, {longitude}) gefunden."
        )
    return tz_name


def search_locations(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Sucht Orte über Nominatim und reichert sie mit IANA-Zeitzonen an."""
    cleaned = query.strip()
    if not cleaned:
        return []

    geocoder = _get_geocoder()
    try:
        matches = geocoder.geocode(
            cleaned,
            exactly_one=False,
            limit=limit,
            addressdetails=True,
            language="de",
        )
    except GeopyError as exc:
        raise RuntimeError(f"Nominatim-Ortsabfrage fehlgeschlagen: {exc}") from exc

    if not matches:
        return []

    results: list[dict[str, Any]] = []
    for loc in matches:
        lat = float(loc.latitude)
        lon = float(loc.longitude)
        try:
            tz_name = timezone_for_coordinates(lat, lon)
        except ValueError:
            tz_name = "UTC"

        address = loc.raw.get("address", {})
        city_name = (
            address.get("city")
            or address.get("town")
            or address.get("village")
            or address.get("municipality")
            or address.get("county")
            or address.get("state")
            or cleaned
        )
        country_name = address.get("country", "")
        results.append(
            {
                "display_name": loc.address,
                "city": city_name,
                "country": country_name,
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "timezone": tz_name,
            }
        )
    return results


def convert_local_to_utc_and_jd(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    timezone_name: str,
    second: int = 0,
) -> dict[str, Any]:
    """Rechnet eine lokale Zeit über IANA ZoneInfo exakt in UTC, Offset, DST-Status und JD_UT um."""
    tz = ZoneInfo(timezone_name)
    local_dt = datetime(year, month, day, hour, minute, second, tzinfo=tz)
    utc_dt = local_dt.astimezone(ZoneInfo("UTC"))

    dst_delta = local_dt.dst()
    is_dst = bool(dst_delta is not None and dst_delta.total_seconds() != 0)
    dst_status = "Sommerzeit" if is_dst else "Normalzeit"

    utc_offset_delta = local_dt.utcoffset()
    utc_offset_str = format_utc_offset(utc_offset_delta)
    utc_offset_seconds = int(utc_offset_delta.total_seconds()) if utc_offset_delta else 0

    ut_hours = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = float(
        swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hours, swe.GREG_CAL)
    )
    delta_t_days = float(swe.deltat(jd_ut))
    delta_t_seconds = delta_t_days * 86400.0

    return {
        "timezone": timezone_name,
        "local_iso": local_dt.isoformat(),
        "utc_iso": utc_dt.isoformat(),
        "utc_display": utc_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "utc_offset": utc_offset_str,
        "utc_offset_seconds": utc_offset_seconds,
        "is_dst": is_dst,
        "dst_status": dst_status,
        "jd_ut": jd_ut,
        "delta_t_days": delta_t_days,
        "delta_t_seconds": delta_t_seconds,
    }


def resolve_location_and_time(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    city: str,
    country: str,
) -> dict[str, Any]:
    """Löst Stadt/Land in Koordinaten + IANA-Zeitzone auf und konvertiert in UTC & Julianisches Datum."""
    geocoder = _get_geocoder()
    query = f"{city}, {country}".strip(", ")
    location = geocoder.geocode(query, exactly_one=True, addressdetails=True, language="de")
    if location is None:
        raise ValueError(f"Ort konnte über Nominatim nicht aufgelöst werden: '{query}'")

    latitude = float(location.latitude)
    longitude = float(location.longitude)
    tz_name = timezone_for_coordinates(latitude, longitude)

    time_info = convert_local_to_utc_and_jd(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minute,
        timezone_name=tz_name,
    )

    return {
        "city": city,
        "country": country,
        "display_name": location.address,
        "latitude": latitude,
        "longitude": longitude,
        **time_info,
    }
