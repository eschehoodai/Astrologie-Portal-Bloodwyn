from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR, format_zodiac_position
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

BABYLONIAN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "babylonian_mulapin.json"

SWE_PLANET_IDS = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
    "mercury": swe.MERCURY,
    "mars": swe.MARS,
}
PY_WD_TO_BABYL_KEY = {6: "sun", 0: "moon", 1: "mars", 2: "mercury", 3: "jupiter", 4: "venus", 5: "saturn"}


@lru_cache(maxsize=1)
def _load_babylonian_data() -> dict[str, Any]:
    with BABYLONIAN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _mulapin_index(sid_lon: float) -> int:
    # Pfad des Mondes beginnt bei MUL.MUL (Plejaden, ~30° im babylonischen Tierkreis)
    offset = (float(sid_lon) - 30.0) % 360.0
    return int((offset * 17.0) // 360.0) % 17


def _lunar_omen(elong: float) -> dict[str, str]:
    if elong < 36.0:
        return {"phase": "Erste Mondsichel (Nanna)", "omen": "Neuer Ratschluss der Götter: günstige Zeit für Aussaat, Entschlüsse und Aufbruch."}
    if elong < 162.0:
        return {"phase": "Zunehmender Mond", "omen": "Wachsendes Licht: Bündnisse, Aufbau und Mehrung von Ansehen werden begünstigt."}
    if elong < 198.0:
        return {"phase": "Shapattu (Vollmond-Gleichgewicht)", "omen": "Sonne Shamash und Mond Sin stehen einander voll gegenüber: Klarheit, Erfüllung und Wahrheit."}
    if elong < 324.0:
        return {"phase": "Abnehmender Mond", "omen": "Zeit der Prüfung, Reinigung und des bewussten Bewahrens gegen Unruhe."}
    return {"phase": "Bubu (Dunkelmond-Schwelle)", "omen": "Verborgenheit vor der Neugeburt: Stille, Gebet und Schutz des Inneren."}


def calculate_babylonian(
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
    """Berechnet babylonische Astrologie (SIDM_BABYL_KUGLER1, 17 MUL.APIN-Sternbilder & Mond-Omina)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_babylonian_data()

    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    jd_ut = float(time_info["jd_ut"])

    swe.set_sid_mode(swe.SIDM_BABYL_KUGLER1)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
    ayanamsa = float(swe.get_ayanamsa_ut(jd_ut))

    planets_out: list[dict[str, Any]] = []
    sun_sid = 0.0
    moon_sid = 0.0
    for p_spec in data["planets"]:
        sid_lon = float(swe.calc_ut(jd_ut, SWE_PLANET_IDS[p_spec["key"]], flags)[0][0]) % 360.0
        if p_spec["key"] == "sun":
            sun_sid = sid_lon
        elif p_spec["key"] == "moon":
            moon_sid = sid_lon
        c_idx = _mulapin_index(sid_lon)
        zod = format_zodiac_position(sid_lon)
        planets_out.append(
            {
                **p_spec,
                "sidereal_longitude": round(sid_lon, 3),
                "formatted": zod["formatted"],
                "mulapin_constellation": data["constellations"][c_idx],
            }
        )

    sun_const = data["constellations"][_mulapin_index(sun_sid)]
    moon_const = data["constellations"][_mulapin_index(moon_sid)]
    elong = (moon_sid - sun_sid) % 360.0
    omen = _lunar_omen(elong)

    wd_key = PY_WD_TO_BABYL_KEY[date(int(year), int(month), int(day)).weekday()]
    day_deity = next(p for p in planets_out if p["key"] == wd_key)

    return {
        "source": "Mesopotamische / Babylonische Astrologie (MUL.APIN · SIDM_BABYL_KUGLER1)",
        "ayanamsa_deg": round(ayanamsa, 4),
        "sun_constellation": sun_const,
        "moon_constellation": moon_const,
        "elongation_deg": round(elong, 2),
        "lunar_omen": omen,
        "day_deity": day_deity,
        "planets": planets_out,
        "all_constellations": data["constellations"],
    }
