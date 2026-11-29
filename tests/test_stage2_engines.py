"""Automatisierte Unit- und API-Integrationstests für Ausbaustufe 2."""

from __future__ import annotations

import datetime
import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
import swisseph as swe

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import BACKEND_EPHE_DIR, app
from src.celtic import CELTIC_PATH, calculate_celtic
from src.chinese_astro import calculate_chinese_astro
from src.egyptian import EGYPTIAN_PATH, calculate_egyptian
from src.ephemeris_setup import ensure_all_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd
from src.maya import calculate_maya
from src.mundane import MUNDANE_STATES_PATH, calculate_mundane
from src.uranian import calculate_uranian


def test_aux_ephemeris_and_stage2_data_files() -> None:
    paths = ensure_all_ephemeris_files(BACKEND_EPHE_DIR)
    assert set(paths.keys()) == {
        "sepl_18.se1",
        "semo_18.se1",
        "seas_18.se1",
        "seorbel.txt",
        "sefstars.txt",
    }
    assert paths["seorbel.txt"].stat().st_size > 1500
    assert paths["sefstars.txt"].stat().st_size > 20000

    mundane_data = json.loads(MUNDANE_STATES_PATH.read_text(encoding="utf-8"))
    assert len(mundane_data["states"]) >= 6

    celtic_data = json.loads(CELTIC_PATH.read_text(encoding="utf-8"))
    assert len(celtic_data["trees"]) == 21
    assert "Robert Graves" in celtic_data["meta"]["historical_note"]

    egyptian_data = json.loads(EGYPTIAN_PATH.read_text(encoding="utf-8"))
    assert len(egyptian_data["deities"]) == 12
    assert len(egyptian_data["decans"]) == 36


def test_uranian_transneptunians_midpoints_and_6_houses() -> None:
    jd = swe.julday(1990, 5, 15, 12.5)
    ur90 = calculate_uranian(jd, 47.3769, 8.5417, dial_modulus=90.0, orb=1.0, ephe_path=BACKEND_EPHE_DIR)
    ur22 = calculate_uranian(jd, 47.3769, 8.5417, dial_modulus=22.5, orb=1.0, ephe_path=BACKEND_EPHE_DIR)

    assert len(ur90["transneptunians"]) == 8
    tnp_keys = [t["key"] for t in ur90["transneptunians"]]
    assert tnp_keys == ["cupido", "hades", "zeus", "kronos", "apollon", "admetos", "vulkanus", "poseidon"]
    assert all(0.0 <= t["dial_deg"] < 90.0 for t in ur90["transneptunians"])
    assert all(0.0 <= t["dial_deg"] < 22.5 for t in ur22["transneptunians"])
    assert all(h["orb"] <= 1.0 for h in ur90["midpoint_hits"])
    assert len(ur90["six_house_systems"]) == 6


def test_mundane_states_ingress_and_eclipses() -> None:
    md_state = calculate_mundane(mode="state", state_id="germany_1990", target_year=2026, ephe_path=BACKEND_EPHE_DIR)
    assert md_state["mode"] == "state"
    assert md_state["state"]["id"] == "germany_1990"
    assert len(md_state["planets"]) >= 10
    assert len(md_state["eclipses"]) >= 4

    # Auch USA 1776 (vor 1800) darf über Moshier-Fallback nicht abstürzen
    md_usa = calculate_mundane(mode="state", state_id="usa_1776", target_year=2026, ephe_path=BACKEND_EPHE_DIR)
    assert len(md_usa["planets"]) >= 10

    md_event = calculate_mundane(mode="event", target_year=2026, ephe_path=BACKEND_EPHE_DIR)
    sun_lon = md_event["aries_ingress"]["sun_longitude"]
    assert min(sun_lon, 360.0 - sun_lon) < 1e-4
    solar_count = sum(1 for e in md_event["eclipses"] if e["kind"] == "solar")
    lunar_count = sum(1 for e in md_event["eclipses"] if e["kind"] == "lunar")
    assert solar_count >= 2
    assert lunar_count >= 2
    assert len(md_event["major_cycles"]) == 4


def test_chinese_astro_lunar_new_year_and_compatibility() -> None:
    t_before = convert_local_to_utc_and_jd(1990, 1, 15, 12, 0, "Europe/Berlin")
    t_after = convert_local_to_utc_and_jd(1990, 5, 15, 14, 30, "Europe/Zurich")

    cn_before = calculate_chinese_astro(t_before["utc_iso"], t_before["jd_ut"], 13.405, "male", 2026, BACKEND_EPHE_DIR)
    cn_after = calculate_chinese_astro(t_after["utc_iso"], t_after["jd_ut"], 8.5417, "female", 2026, BACKEND_EPHE_DIR)

    assert cn_before["lunar_date"]["born_before_cny"] is True
    assert cn_before["year_sign"]["animal"] == "Schlange"
    assert cn_after["lunar_date"]["born_before_cny"] is False
    assert cn_after["lunar_date"]["chinese_new_year_date"] == "1990-01-27"
    assert cn_after["year_sign"]["animal"] == "Pferd"
    assert "Tiger" in cn_after["compatibility"]["san_he"]
    assert cn_after["compatibility"]["liu_he"] == "Ziege"
    assert cn_after["compatibility"]["chong"] == "Ratte"


def test_maya_tzolkin_gmt_584283_reference() -> None:
    # Historisches Referenzdatum 21.12.2012 -> 13.0.0.0.0, 4 Ahau (Kin 160), 3 Kankin
    my = calculate_maya(21, 12, 2012, ephe_path=BACKEND_EPHE_DIR)
    assert my["correlation"] == 584283
    assert my["long_count"] == "13.0.0.0.0"
    assert my["tzolkin"]["kin"] == 160
    assert my["tzolkin"]["tone"] == 4
    assert my["tzolkin"]["sign_yucatec"] == "Ahau"
    assert my["haab"]["label"] == "3 Kankin"
    assert my["sunrise_check"] is None

    # Optionaler Sonnenaufgangs-Check mit Uhrzeit & Koordinaten
    my_sr = calculate_maya(15, 5, 1990, hour=5, minute=0, latitude=47.3769, longitude=8.5417, timezone_name="Europe/Zurich", ephe_path=BACKEND_EPHE_DIR)
    assert my_sr["sunrise_check"] is not None
    assert my_sr["sunrise_check"]["checked"] is True


def test_celtic_trees_solstices_and_notice() -> None:
    assert calculate_celtic(21, 3, 2026)["tree"]["key"] == "oak"
    assert calculate_celtic(24, 6, 2026)["tree"]["key"] == "birch"
    assert calculate_celtic(23, 9, 2026)["tree"]["key"] == "olive"
    assert calculate_celtic(21, 12, 2026)["tree"]["key"] == "beech"

    # Schaltjahr 29.02. + vollständige 366-Tage-Abdeckung
    leap = calculate_celtic(29, 2, 2024)
    assert leap["tree"]["key"] == "pine"
    assert "Robert Graves" in leap["historical_note"]

    d = datetime.date(2024, 1, 1)
    while d.year == 2024:
        res = calculate_celtic(d.day, d.month, d.year)
        assert res["tree"]["name"]
        d += datetime.timedelta(days=1)


def test_egyptian_deities_decans_and_sirius_fixstar() -> None:
    eg_date = calculate_egyptian(15, 5, 1990, ephe_path=BACKEND_EPHE_DIR)
    assert eg_date["deity"]["key"] == "anubis"
    assert 1 <= eg_date["solar_decan"]["index"] <= 36
    assert eg_date["ascendant_decan"] is None
    # Sirius liegt tropisch in der Gegenwart bei ca. 103°-105° (ca. 14° Krebs)
    assert 102.0 <= eg_date["sirius"]["longitude"] <= 106.0

    eg_full = calculate_egyptian(15, 5, 1990, hour=14, minute=30, latitude=47.3769, longitude=8.5417, timezone_name="Europe/Zurich", ephe_path=BACKEND_EPHE_DIR)
    assert eg_full["has_exact_time"] is True
    assert eg_full["ascendant_decan"] is not None
    assert 1 <= eg_full["ascendant_decan"]["index"] <= 36


def test_stage2_api_endpoints_and_interpret_fallbacks() -> None:
    os.environ["NEAR_AI_API_KEY"] = ""
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    hdata = health.json()
    assert set(hdata["ephemeris_files"].keys()) == {"sepl_18.se1", "semo_18.se1", "seas_18.se1"}
    assert set(hdata["aux_ephemeris_files"].keys()) == {"seorbel.txt", "sefstars.txt"}
    assert len(hdata["modules"]) >= 15

    states_res = client.get("/api/mundane/states")
    assert states_res.status_code == 200
    assert len(states_res.json()["states"]) >= 6

    base = {
        "name": "Test",
        "day": 15,
        "month": 5,
        "year": 1990,
        "hour": 14,
        "minute": 30,
        "latitude": 47.3769,
        "longitude": 8.5417,
        "timezone": "Europe/Zurich",
        "location_label": "Zürich",
    }

    endpoints = [
        ("uranian", "/api/uranian", {**base, "dial_modulus": 90.0, "orb": 1.0}),
        ("mundane", "/api/mundane", {"mode": "state", "state_id": "germany_1990", "target_year": 2026}),
        ("chinese_astro", "/api/chinese-astro", {**base, "gender": "female", "target_year": 2026}),
        ("maya", "/api/maya", {"day": 21, "month": 12, "year": 2012}),
        ("celtic", "/api/celtic", {"day": 21, "month": 3, "year": 1990}),
        ("egyptian", "/api/egyptian", {"day": 15, "month": 5, "year": 1990}),
    ]

    for mod, url, payload in endpoints:
        res = client.post(url, json=payload)
        assert res.status_code == 200, f"{url} failed: {res.text}"
        body = res.json()
        assert mod in body

        interp = client.post("/api/interpret", json={"module": mod, "chart_data": body})
        assert interp.status_code == 200, f"/api/interpret ({mod}) failed: {interp.text}"
        ai = interp.json()["ai_interpretation"]
        assert ai["used_ai"] is False
        assert "### " in ai["summary_markdown"]
