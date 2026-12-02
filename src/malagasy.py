from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR
from src.ephemeris_setup import ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

MALAGASY_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "malagasy_vintana.json"

SIKIDY_LABELS = [
    "Tale (Fragesteller)", "Maly (Reichtum)", "Fahatelo (Umfeld)", "Bilady (Erde/Heim)",
    "Fianahana (Nachkommen)", "Abily (Gesundheit)", "Alisay (Partnerschaft)", "Fahavalo (Widerstand)",
    "Fahasivy (Reise/Geist)", "Ombiasa (Weiser)", "Haja (Ergebnis)", "Zanahary (Schöpfer)",
    "Asorita (Volk)", "Tovolahy (Jugend)", "Lalana (Weg)", "Kiba (Zentrum)",
]


@lru_cache(maxsize=1)
def _load_malagasy_data() -> dict[str, Any]:
    with MALAGASY_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _bits_to_list(val: int) -> list[int]:
    return [(val >> 3) & 1, (val >> 2) & 1, (val >> 1) & 1, val & 1]


def _list_to_bits(bits: list[int]) -> int:
    return (bits[0] << 3) | (bits[1] << 2) | (bits[2] << 1) | bits[3]


def _build_sikidy_tableau(
    day: int,
    month: int,
    hour: int,
    moon_lon: float,
    figures_by_bits: dict[int, dict[str, Any]],
) -> list[dict[str, Any]]:
    # 4 Mutter-Spalten (4-Bit-Werte) deterministisch aus Geburtsdaten
    m1 = ((day * 3 + month) % 15) + 1
    m2 = ((hour * 5 + int(moon_lon // 24)) % 15) + 1
    m3 = ((day + hour + int(moon_lon) % 16) % 16)
    m4 = ((month * 7 + int(moon_lon // 12)) % 16)
    mothers = [m1, m2, m3, m4]
    m_rows = [_bits_to_list(m) for m in mothers]

    # 4 Tochter-Spalten durch Zeilen-Transposition
    daughters = [_list_to_bits([m_rows[0][i], m_rows[1][i], m_rows[2][i], m_rows[3][i]]) for i in range(4)]

    # 8 abgeleitete XOR-Spalten (klassisches Sikidy-Paarungsgesetz: 1^2, 3^4 -> ...)
    c9 = mothers[0] ^ mothers[1]
    c10 = mothers[2] ^ mothers[3]
    c11 = daughters[0] ^ daughters[1]
    c12 = daughters[2] ^ daughters[3]
    c13 = c9 ^ c10
    c14 = c11 ^ c12
    c15 = c13 ^ c14
    c16 = c15 ^ mothers[0]
    all_vals = mothers + daughters + [c9, c10, c11, c12, c13, c14, c15, c16]

    return [
        {
            **figures_by_bits[v],
            "position": idx + 1,
            "role": SIKIDY_LABELS[idx],
            "bits": _bits_to_list(v),
            "value": v,
        }
        for idx, v in enumerate(all_vals)
    ]


def calculate_malagasy(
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
    """Berechnet madagassisches Vintana (12 Himmelsrichtungen) & ein 16-Spalten-Sikidy-Tableau."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_malagasy_data()

    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    birth_jd = float(time_info["jd_ut"])
    sun_lon = float(swe.calc_ut(birth_jd, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    moon_lon = float(swe.calc_ut(birth_jd, swe.MOON, swe.FLG_SWIEPH)[0][0]) % 360.0

    moon_idx = int(moon_lon // 30.0) % 12
    sun_idx = int(sun_lon // 30.0) % 12
    lunar_vintana = data["vintana"][moon_idx]
    solar_vintana = data["vintana"][sun_idx]

    figures_by_bits = {f["bits"]: f for f in data["sikidy_figures"]}
    sikidy = _build_sikidy_tableau(day, month, hour, moon_lon, figures_by_bits)

    return {
        "source": "Madagassische Astrologie (Vintana-12-Richtungen & Sikidy-Geomantie)",
        "lunar_vintana": lunar_vintana,
        "solar_vintana": solar_vintana,
        "moon_longitude": round(moon_lon, 3),
        "sun_longitude": round(sun_lon, 3),
        "all_vintana": data["vintana"],
        "sikidy_tableau": sikidy,
    }
