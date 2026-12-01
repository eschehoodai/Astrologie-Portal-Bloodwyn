from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe
from pyluach import dates, hebrewcal, parshios

from src.astro_math import find_sunset_jd, jd_to_utc_iso
from src.calculator import DEFAULT_EPHE_DIR, calculate_chart
from src.geocoding import convert_local_to_utc_and_jd
from src.ephemeris_setup import ensure_ephemeris_files

KABBALAH_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "kabbalah_sephiroth.json"

PILLAR_LABELS = {
    "rechts": "Säule der Gnade (Rechts · Expansiv)",
    "links": "Säule der Strenge (Links · Formend)",
    "mitte": "Säule des Gleichgewichts (Mitte · Bewusstsein)",
}

WORLD_ELEMENTS = {
    "Feuer": "Atziluth (Welt des Geistes / Ur-Impuls)",
    "Wasser": "Briah (Welt der Schöpfung / Seele)",
    "Luft": "Yetzirah (Welt der Formung / Intellekt)",
    "Erde": "Assiah (Welt der Tat / Manifestation)",
}


@lru_cache(maxsize=1)
def _load_kabbalah_data() -> dict[str, Any]:
    with KABBALAH_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_kabbalah(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet hebräisches Geburtsdatum (inkl. Sonnenuntergangs-Wechsel), Mazal, Lebensbaum & Tikkun."""
    data = _load_kabbalah_data()
    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    birth_jd = float(time_info["jd_ut"])

    chart = calculate_chart(
        jd_ut=birth_jd,
        latitude=latitude,
        longitude=longitude,
        ephe_path=ephe_path,
        include_chiron=False,
        include_pholus=False,
        include_lilith=False,
        include_aspects=False,
    )

    # Hebräischer Tag wechselt bei lokalem Sonnenuntergang
    local_noon_jd = float(swe.julday(year, month, day, 12.0)) - float(longitude) / 360.0
    sunset_jd = find_sunset_jd(local_noon_jd, latitude, longitude)
    after_sunset = sunset_jd is not None and birth_jd >= sunset_jd

    base_hd = dates.GregorianDate(int(year), int(month), int(day)).to_heb()
    heb_date = (base_hd + 1) if after_sunset else base_hd
    is_leap_year = bool(hebrewcal.Year(heb_date.year).leap)
    raw_month_name = heb_date.month_name()
    lookup_month = "Adar" if raw_month_name.startswith("Adar") else raw_month_name
    month_meta = data["months"].get(lookup_month, data["months"]["Nisan"])
    parsha = parshios.getparsha_string(heb_date, israel=False) or "Festtag / Besonderer Schabbat"

    # Planeten & Aszendent auf 10 Sephiroth mappen
    planet_lookup = {p["key"]: p for p in chart["planets"]}
    planet_lookup["ascendant"] = {
        "key": "ascendant",
        "name": "Aszendent",
        "symbol": "AC",
        "formatted": chart["angles"]["AC"]["formatted"],
        "sign": chart["angles"]["AC"]["sign"],
        "element": chart["angles"]["AC"]["element"],
    }

    sephiroth_nodes: list[dict[str, Any]] = []
    pillar_counts = {"rechts": 0, "links": 0, "mitte": 0}
    for seph in data["sephiroth"]:
        assigned: list[dict[str, str]] = []
        for p_key in seph["planets"]:
            p_obj = planet_lookup.get(p_key)
            if p_obj:
                assigned.append(
                    {
                        "key": p_key,
                        "name": p_obj["name"],
                        "symbol": p_obj["symbol"],
                        "formatted": p_obj["formatted"],
                        "sign": p_obj["sign"],
                    }
                )
        pillar_counts[seph["pillar"]] += len(assigned)
        sephiroth_nodes.append({**seph, "assigned_planets": assigned})

    # 4 Welten über Elemente der 10 Planeten
    worlds_count = {label: 0 for label in WORLD_ELEMENTS.values()}
    for p in chart["planets"]:
        if p["key"] in ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"):
            w_label = WORLD_ELEMENTS.get(p["element"])
            if w_label:
                worlds_count[w_label] += 1

    # Tikkun über Mondknoten
    n_node = planet_lookup.get("north_node")
    s_node = planet_lookup.get("south_node")
    tikkun_sign = n_node["sign"] if n_node else chart["angles"]["AC"]["sign"]
    tikkun_desc = data["tikkun"].get(tikkun_sign, "")

    pillars = [
        {"key": k, "label": PILLAR_LABELS[k], "count": v}
        for k, v in pillar_counts.items()
    ]
    worlds = [{"name": k, "count": v} for k, v in worlds_count.items()]

    return {
        "source": "Kabbalistische Astrologie (Sefer Yetzirah · Mazal, Etz Chaim & Tikkun)",
        "sunset_check": {
            "sunset_utc": jd_to_utc_iso(sunset_jd) if sunset_jd is not None else None,
            "after_sunset": after_sunset,
            "note": (
                "Geburt nach lokalem Sonnenuntergang: Im hebräischen Kalender zählt bereits der nächste Tag."
                if after_sunset
                else "Geburt vor lokalem Sonnenuntergang: Hebräischer Kalendertag bleibt derselbe."
            ),
        },
        "hebrew_date": {
            "year": heb_date.year,
            "month": heb_date.month,
            "month_name": raw_month_name,
            "day": heb_date.day,
            "is_leap_year": is_leap_year,
            "display": f"{heb_date.day}. {raw_month_name} {heb_date.year}",
            "parasha": parsha,
        },
        "mazal": month_meta,
        "sephiroth": sephiroth_nodes,
        "paths": data["paths"],
        "pillars": pillars,
        "worlds": worlds,
        "tikkun": {
            "north_node_sign": tikkun_sign,
            "north_node_formatted": n_node["formatted"] if n_node else "—",
            "south_node_sign": s_node["sign"] if s_node else "—",
            "south_node_formatted": s_node["formatted"] if s_node else "—",
            "lesson": tikkun_desc,
        },
    }
