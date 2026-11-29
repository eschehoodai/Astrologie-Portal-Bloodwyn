"""Automatisierte Tests für Human Design, BaZi, Ba Zhai & Xuan Kong Fliegende Sterne."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient
import swisseph as swe

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import BACKEND_EPHE_DIR, app  # noqa: E402
from src.bazi import calculate_bazi, get_bazi_solar_year  # noqa: E402
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files  # noqa: E402
from src.fengshui import (  # noqa: E402
    calculate_ba_zhai,
    calculate_flying_stars,
    calculate_kua_number,
    get_san_yuan_period,
)
from src.geocoding import convert_local_to_utc_and_jd  # noqa: E402
from src.human_design import (  # noqa: E402
    CHANNELS,
    RAVE_MANDALA_GATES,
    calculate_human_design,
    find_design_jd,
    longitude_to_gate_line,
)


def test_human_design_mandala_and_88_deg_solar_arc() -> None:
    assert len(RAVE_MANDALA_GATES) == 64
    assert set(RAVE_MANDALA_GATES) == set(range(1, 65))
    assert len(CHANNELS) == 36

    # Tor 41.1 beginnt exakt bei 302.0° (2°00' Wassermann)
    g41 = longitude_to_gate_line(302.0)
    assert g41["gate"] == 41 and g41["line"] == 1
    # Tor 19.1 beginnt bei 302.0° + 5.625° = 307.625°
    g19 = longitude_to_gate_line(307.625)
    assert g19["gate"] == 19 and g19["line"] == 1

    # Exakter 88.0°-Sonnenbogen-Check via Swiss Ephemeris
    ensure_ephemeris_files(DEFAULT_EPHE_DIR)
    swe.set_ephe_path(str(DEFAULT_EPHE_DIR))
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    birth_jd = swe.julday(1990, 5, 15, 12.5, swe.GREG_CAL)
    design_jd = find_design_jd(birth_jd, flags)

    sun_birth = swe.calc_ut(birth_jd, swe.SUN, flags)[0][0] % 360.0
    sun_design = swe.calc_ut(design_jd, swe.SUN, flags)[0][0] % 360.0
    solar_arc = (sun_birth - sun_design) % 360.0
    assert abs(solar_arc - 88.0) < 1e-4

    hd = calculate_human_design(birth_jd, ephe_path=DEFAULT_EPHE_DIR)
    assert len(hd["personality"]) == 13
    assert len(hd["design"]) == 13
    assert hd["type"] in {
        "Generator",
        "Manifestierender Generator",
        "Manifestor",
        "Projektor",
        "Reflektor",
    }
    assert "/" in hd["profile"]


def test_bazi_li_chun_boundary_and_four_pillars() -> None:
    # 2024 Li Chun war am 4. Februar 2024 um ~08:27 UTC
    before = convert_local_to_utc_and_jd(2024, 2, 3, 12, 0, "Europe/Berlin")
    after = convert_local_to_utc_and_jd(2024, 2, 5, 12, 0, "Europe/Berlin")
    assert get_bazi_solar_year(before["utc_iso"], before["jd_ut"], DEFAULT_EPHE_DIR) == 2023
    assert get_bazi_solar_year(after["utc_iso"], after["jd_ut"], DEFAULT_EPHE_DIR) == 2024

    t_zurich = convert_local_to_utc_and_jd(1990, 5, 15, 14, 30, "Europe/Zurich")
    bz = calculate_bazi(
        utc_iso=t_zurich["utc_iso"],
        jd_ut=t_zurich["jd_ut"],
        longitude=8.5417,
        gender="female",
        ephe_path=DEFAULT_EPHE_DIR,
    )
    assert bz["bazi_solar_year"] == 1990
    assert len(bz["pillars"]) == 4
    assert len(bz["elements"]) == 5
    assert len(bz["luck_pillars"]) >= 5


def test_feng_shui_kua_and_flying_stars() -> None:
    # Klassische Kua-Prüfwerte über Jahrhundertgrenzen hinweg
    assert calculate_kua_number(1990, "male") == 1
    assert calculate_kua_number(1990, "female") == 8  # 5 -> 8 für weiblich
    assert calculate_kua_number(2000, "male") == 9
    assert calculate_kua_number(2000, "female") == 6
    assert calculate_kua_number(1985, "male") == 6
    assert calculate_kua_number(1985, "female") == 9
    assert calculate_kua_number(2024, "male") == 3
    assert calculate_kua_number(2024, "female") == 3

    for yr in (1985, 1990, 2000, 2024):
        for g in ("male", "female"):
            res = calculate_ba_zhai(yr, g)
            assert len(res["auspicious_directions"]) == 4
            assert len(res["inauspicious_directions"]) == 4

    assert get_san_yuan_period(2023)["period"] == 8
    assert get_san_yuan_period(2024)["period"] == 9

    fl = calculate_flying_stars(building_year=2024, facing_degree=180.0, target_year=2026)
    assert fl["period"]["period"] == 9
    assert fl["annual_center_star"] == 1
    assert len(fl["palaces"]) == 9
    assert any(p["is_facing"] and p["direction"] == "S" for p in fl["palaces"])
    assert any(p["is_sitting"] and p["direction"] == "N" for p in fl["palaces"])


def test_new_api_endpoints_end_to_end() -> None:
    base = {
        "name": "Portal-Check",
        "day": 15,
        "month": 5,
        "year": 1990,
        "hour": 14,
        "minute": 30,
        "latitude": 47.3769,
        "longitude": 8.5417,
        "timezone": "Europe/Zurich",
    }
    with TestClient(app) as client:
        hd_res = client.post("/api/human-design", json=base)
        assert hd_res.status_code == 200
        hd_data = hd_res.json()
        assert "human_design" in hd_data
        assert len(hd_data["human_design"]["centers"]) == 9

        bz_res = client.post("/api/bazi", json={**base, "gender": "female"})
        assert bz_res.status_code == 200
        assert len(bz_res.json()["bazi"]["pillars"]) == 4

        fs_res = client.post(
            "/api/fengshui",
            json={**base, "gender": "female", "building_year": 2024, "facing_degree": 180.0, "target_year": 2026},
        )
        assert fs_res.status_code == 200
        fs_data = fs_res.json()["feng_shui"]
        assert fs_data["ba_zhai"]["kua"] == 8
        assert len(fs_data["flying_stars"]["palaces"]) == 9

        # KI-Deutung für Human Design prüfen
        interp_res = client.post(
            "/api/interpret",
            json={"module": "human_design", "chart_data": hd_data},
        )
        assert interp_res.status_code == 200
        ai = interp_res.json()["ai_interpretation"]
        assert len(ai["summary_markdown"]) > 800
        assert "### 1." in ai["summary_markdown"]
