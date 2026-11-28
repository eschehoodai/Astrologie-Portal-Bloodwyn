"""Automatisierte Tests: NASA-JPL-Horizons-Gegencheck, 1/6-Hausregel und historische Zeitzonen."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
import requests
import swisseph as swe

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.calculator import (  # noqa: E402
    assign_house_with_sixth_rule,
    calculate_chart,
)
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files, validate_ephemeris_file  # noqa: E402
from src.geocoding import convert_local_to_utc_and_jd, resolve_location_and_time  # noqa: E402

HORIZONS_API_URL = "https://ssd.jpl.nasa.gov/api/horizons.api"


def fetch_nasa_horizons_ecliptic_lon(command_id: str) -> float:
    """Ruft die geozentrische ekliptikale Länge (ObsEcLon) für 2000-01-01 12:00 UTC von NASA JPL Horizons ab."""
    params = {
        "format": "json",
        "COMMAND": f"'{command_id}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'OBSERVER'",
        "CENTER": "'500@399'",
        "START_TIME": "'2000-01-01 12:00'",
        "STOP_TIME": "'2000-01-01 12:01'",
        "STEP_SIZE": "'1d'",
        "QUANTITIES": "'31'",
    }
    response = requests.get(HORIZONS_API_URL, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    result_text = payload.get("result", "")

    soe_idx = result_text.find("$$SOE")
    eoe_idx = result_text.find("$$EOE")
    assert soe_idx != -1 and eoe_idx != -1, f"Horizons-Antwort ohne $$SOE/$$EOE:\n{result_text[:600]}"

    block = result_text[soe_idx + 5 : eoe_idx].strip()
    match = re.search(r"2000-Jan-01\s+12:00\s+([+-]?\d+\.\d+)\s+([+-]?\d+\.\d+)", block)
    assert match is not None, f"Konnte ObsEcLon nicht parsen aus:\n{block}"
    return float(match.group(1)) % 360.0


def angular_diff_deg(lon_a: float, lon_b: float) -> float:
    """Kleinster Winkelabstand zwischen zwei ekliptikalen Längen in Grad."""
    return abs((lon_a - lon_b + 180.0) % 360.0 - 180.0)


def test_ephemeris_files_present_and_valid() -> None:
    paths = ensure_ephemeris_files(DEFAULT_EPHE_DIR)
    assert set(paths.keys()) == {"sepl_18.se1", "semo_18.se1", "seas_18.se1"}
    for path in paths.values():
        size = validate_ephemeris_file(path)
        assert size > 100 * 1024


@pytest.mark.parametrize(
    ("body_key", "nasa_command", "label"),
    [
        ("sun", "10", "Sonne"),
        ("moon", "301", "Mond"),
        ("mars", "499", "Mars"),
    ],
)
def test_nasa_horizons_verification_j2000(body_key: str, nasa_command: str, label: str) -> None:
    """Vergleicht Sonne, Mond und Mars am 2000-01-01 12:00 UTC mit Live-Daten der NASA JPL Horizons API."""
    nasa_lon = fetch_nasa_horizons_ecliptic_lon(nasa_command)

    jd_ut = swe.julday(2000, 1, 1, 12.0, swe.GREG_CAL)
    chart = calculate_chart(
        jd_ut=jd_ut,
        latitude=47.3769,
        longitude=8.5417,
        house_system=b"P",
        ephe_path=DEFAULT_EPHE_DIR,
    )
    bodies_by_key = {p["key"]: p for p in chart["planets"]}
    engine_lon = bodies_by_key[body_key]["longitude"]

    diff_deg = angular_diff_deg(engine_lon, nasa_lon)
    diff_arcsec = diff_deg * 3600.0
    print(
        f"\n[NASA Abgleich {label}] Engine={engine_lon:.6f}° | "
        f"NASA={nasa_lon:.6f}° | Δ={diff_deg:.6f}° ({diff_arcsec:.2f}\")"
    )
    assert diff_deg < 0.01, (
        f"Abweichung für {label} zu groß: Engine={engine_lon:.6f}°, NASA={nasa_lon:.6f}°, Δ={diff_deg:.6f}°"
    )


def test_all_14_bodies_and_house_systems() -> None:
    jd_ut = swe.julday(1990, 5, 15, 12.5, swe.GREG_CAL)
    for hsys in (b"P", b"K"):
        chart = calculate_chart(
            jd_ut=jd_ut,
            latitude=47.3769,
            longitude=8.5417,
            house_system=hsys,
            ephe_path=DEFAULT_EPHE_DIR,
        )
        assert len(chart["planets"]) == 14
        assert len(chart["houses"]) == 12
        assert "FLG_SWIEPH" in chart["swisseph_flags"]


def test_last_sixth_house_rule() -> None:
    # Gleichmäßige 30°-Häuser ab 0° für Grenzfallprüfungen
    even_cusps = [i * 30.0 for i in range(12)]

    # 24.5° im 1. Haus (< 5/6 = 25.0°) -> bleibt Haus 1
    before_boundary = assign_house_with_sixth_rule(24.5, even_cusps)
    assert before_boundary["geometric_house"] == 1
    assert before_boundary["interpretation_house"] == 1
    assert before_boundary["in_last_sixth"] is False

    # 25.0° im 1. Haus (exakt 5/6) -> geometrisch 1, Deutungshaus 2
    at_boundary = assign_house_with_sixth_rule(25.0, even_cusps)
    assert at_boundary["geometric_house"] == 1
    assert at_boundary["interpretation_house"] == 2
    assert at_boundary["in_last_sixth"] is True

    # Haus 12 über 360°->0°-Grenze: 330°..360° -> 357° liegt im letzten Sechstel, Deutungshaus = 1
    wrap_house_12 = assign_house_with_sixth_rule(357.0, even_cusps)
    assert wrap_house_12["geometric_house"] == 12
    assert wrap_house_12["interpretation_house"] == 1
    assert wrap_house_12["in_last_sixth"] is True

    # Ungleich breite Häuser (Placidus-Simulation): Haus 5 von 120° bis 144° (Breite 24°, 5/6 = +20° = 140°)
    unequal_cusps = [0, 30, 60, 90, 120, 144, 180, 210, 240, 270, 300, 330]
    assert assign_house_with_sixth_rule(139.9, unequal_cusps)["in_last_sixth"] is False
    res_unequal = assign_house_with_sixth_rule(140.0, unequal_cusps)
    assert res_unequal["geometric_house"] == 5
    assert res_unequal["interpretation_house"] == 6
    assert res_unequal["in_last_sixth"] is True


def test_historical_dst_berlin_and_zurich() -> None:
    # Winter (Normalzeit +01:00)
    berlin_winter = convert_local_to_utc_and_jd(1990, 1, 15, 12, 0, "Europe/Berlin")
    assert berlin_winter["dst_status"] == "Normalzeit"
    assert berlin_winter["utc_offset"] == "+01:00"
    assert berlin_winter["utc_display"] == "1990-01-15 11:00:00 UTC"

    # Sommer (Sommerzeit +02:00)
    zurich_summer = convert_local_to_utc_and_jd(1990, 5, 15, 14, 30, "Europe/Zurich")
    assert zurich_summer["dst_status"] == "Sommerzeit"
    assert zurich_summer["utc_offset"] == "+02:00"
    assert zurich_summer["utc_display"] == "1990-05-15 12:30:00 UTC"

    berlin_summer = convert_local_to_utc_and_jd(2020, 7, 15, 14, 0, "Europe/Berlin")
    assert berlin_summer["dst_status"] == "Sommerzeit"
    assert berlin_summer["utc_offset"] == "+02:00"

    # Historischer Unterschied 1980: Deutschland führte Sommerzeit 1980 ein, Schweiz erst 1981
    berlin_1980 = convert_local_to_utc_and_jd(1980, 5, 1, 12, 0, "Europe/Berlin")
    zurich_1980 = convert_local_to_utc_and_jd(1980, 5, 1, 12, 0, "Europe/Zurich")
    assert berlin_1980["dst_status"] == "Sommerzeit"
    assert berlin_1980["utc_offset"] == "+02:00"
    assert zurich_1980["dst_status"] == "Normalzeit"
    assert zurich_1980["utc_offset"] == "+01:00"


def test_resolve_location_and_time_live_geocoding() -> None:
    berlin = resolve_location_and_time(1990, 5, 15, 14, 30, "Berlin", "Deutschland")
    assert berlin["timezone"] == "Europe/Berlin"
    assert 52.0 < berlin["latitude"] < 53.0
    assert 13.0 < berlin["longitude"] < 14.0
    assert berlin["dst_status"] == "Sommerzeit"
    assert berlin["utc_offset"] == "+02:00"

    zurich = resolve_location_and_time(1990, 5, 15, 14, 30, "Zürich", "Schweiz")
    assert zurich["timezone"] == "Europe/Zurich"
    assert 47.0 < zurich["latitude"] < 48.0
    assert 8.0 < zurich["longitude"] < 9.0
    assert zurich["dst_status"] == "Sommerzeit"
    assert zurich["utc_offset"] == "+02:00"
