"""Automatisierte Unit- und API-Integrationstests für Ausbaustufe 1."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
import swisseph as swe

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import BACKEND_EPHE_DIR, app
from src.aspects import calculate_aspects
from src.astro_math import (
    DEFAULT_SWE_FLAGS,
    body_longitude,
    find_body_longitude_jd,
    find_sign_ingress_jd,
    find_solar_arc_jd,
)
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files
from src.horary import calculate_horary
from src.huber import TROPICAL_YEAR_DAYS, calculate_huber
from src.human_design import find_design_jd
from src.karmic import calculate_karmic
from src.psychological import calculate_psychological
from src.traditional import calculate_traditional, evaluate_dignity


def _init_swe() -> None:
    resolved = ensure_ephemeris_files(DEFAULT_EPHE_DIR)
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))


def test_astro_math_ingress_and_solar_arc() -> None:
    _init_swe()
    # Widder-Ingress 2026 (~20. März 2026)
    lo = swe.julday(2026, 3, 19, 0.0)
    hi = swe.julday(2026, 3, 22, 0.0)
    vernal_jd = find_body_longitude_jd(swe.SUN, 0.0, lo, hi)
    sun_lon = body_longitude(vernal_jd, swe.SUN, DEFAULT_SWE_FLAGS)
    dist_zero = min(sun_lon, 360.0 - sun_lon)
    assert dist_zero < 1e-5

    # Konsistenz mit Human Design 88°-Bisektion
    birth_jd = swe.julday(1990, 5, 15, 12.5)
    assert abs(find_solar_arc_jd(birth_jd, -88.0) - find_design_jd(birth_jd, DEFAULT_SWE_FLAGS)) < 1e-9

    # Mond-Zeichenwechsel in den nächsten Tagen
    ingress = find_sign_ingress_jd(swe.MOON, birth_jd)
    assert ingress["jd_ut"] > birth_jd
    assert (ingress["from_sign_index"] + 1) % 12 == ingress["to_sign_index"]


def test_aspects_profiles_applying_and_patterns() -> None:
    # Synthetische Konstellation mit Großem Trigon (0°, 120°, 240°), T-Quadrat und Yod
    pts = [
        {"key": "sun", "name": "Sonne", "symbol": "☉", "longitude": 10.0, "speed": 1.0},
        {"key": "moon", "name": "Mond", "symbol": "☽", "longitude": 129.0, "speed": 13.2},
        {"key": "jupiter", "name": "Jupiter", "symbol": "♃", "longitude": 250.0, "speed": 0.1},
        {"key": "mars", "name": "Mars", "symbol": "♂", "longitude": 190.0, "speed": 0.6},
        {"key": "saturn", "name": "Saturn", "symbol": "♄", "longitude": 99.5, "speed": 0.05},
        {"key": "venus", "name": "Venus", "symbol": "♀", "longitude": 40.0, "speed": 1.2},
    ]
    res = calculate_aspects(pts, profile="huber", include_minor=True)
    assert res["total_aspects"] > 0

    pattern_types = {p["type"] for p in res["patterns"]}
    assert "Großes Trigon" in pattern_types
    assert "T-Quadrat" in pattern_types
    assert "Yod (Finger Gottes)" in pattern_types

    # Applikation: Mond (13.2°/d) bei 129° läuft auf exaktes Trigon (130°) zur Sonne (1.0°/d bei 10°) zu
    sun_moon = next(a for a in res["aspects"] if {a["planet_a_key"], a["planet_b_key"]} == {"sun", "moon"})
    assert sun_moon["type"] == "trine"
    assert sun_moon["huber_color"] == "blau"
    assert sun_moon["motion"] == "applying"

    # Lern-Dreieck: Quadrat (rot) + Trigon/Sextil (blau) + Quinkunx/Halbsextil (grün)
    lern_pts = [
        {"key": "sun", "name": "Sonne", "symbol": "☉", "longitude": 0.0, "speed": 1.0},
        {"key": "mars", "name": "Mars", "symbol": "♂", "longitude": 90.0, "speed": 0.5},
        {"key": "venus", "name": "Venus", "symbol": "♀", "longitude": 150.0, "speed": 1.1},
    ]
    lern_res = calculate_aspects(lern_pts, profile="huber", include_minor=True)
    assert any(p["type"] == "Lern-Dreieck" for p in lern_res["patterns"])


def test_traditional_dignities_sect_fortune_profections() -> None:
    _init_swe()
    # Würden-Check: Sonne in Widder (Erhöhung +4, Tag-Triplizität +3) & Sonne in Löwe (Domizil +5)
    sun_aries = evaluate_dignity("sun", 0, 19.0, "Feuer", is_day=True)
    assert sun_aries["score"] >= 7
    sun_leo = evaluate_dignity("sun", 4, 5.0, "Feuer", is_day=True)
    assert sun_leo["score"] >= 5

    # Taggeburt vs. Nachtgeburt (Zürich 15.05.1990 12:30 UTC vs. 00:30 UTC)
    day_jd = swe.julday(1990, 5, 15, 12.5)
    night_jd = swe.julday(1990, 5, 15, 0.5)

    tr_day = calculate_traditional(day_jd, 47.3769, 8.5417, birth_year=1990, house_system="W", target_year=2026)
    tr_night = calculate_traditional(night_jd, 47.3769, 8.5417, birth_year=1990, house_system="B", target_year=2026)

    assert len(tr_day["planets"]) == 7
    assert tr_day["is_day_chart"] is True
    assert tr_night["is_day_chart"] is False
    assert tr_day["house_system"] == "W"
    assert tr_night["house_system"] == "B"
    assert tr_day["annual_profection"]["age"] == 36
    assert tr_day["annual_profection"]["profected_house"] == (36 % 12) + 1
    assert tr_day["lot_of_fortune"]["longitude"] != tr_night["lot_of_fortune"]["longitude"]


def test_psychological_balances_and_focus() -> None:
    jd = swe.julday(1990, 5, 15, 12.5)
    ps = calculate_psychological(jd, 47.3769, 8.5417, focus_topic="schattenarbeit")
    n = len(ps["planets"])
    assert sum(ps["element_balance"]["counts"].values()) == n
    assert sum(ps["modality_balance"]["counts"].values()) == n
    assert ps["hemispheres"]["ost"] + ps["hemispheres"]["west"] == n
    assert ps["hemispheres"]["sued"] + ps["hemispheres"]["nord"] == n
    assert ps["focus_topic"] == "schattenarbeit"
    assert len(ps["archetypes"]) >= 5


def test_karmic_nodes_pluto_polarity_and_vertex() -> None:
    jd = swe.julday(1990, 5, 15, 12.5)
    km_true = calculate_karmic(jd, 47.3769, 8.5417, node_type="true")
    km_mean = calculate_karmic(jd, 47.3769, 8.5417, node_type="mean")

    nn = km_true["nodal_axis"]["north_node"]["longitude"]
    sn = km_true["nodal_axis"]["south_node"]["longitude"]
    assert abs(((sn - nn) % 360.0) - 180.0) < 1e-4

    pl = km_true["pluto_evolution"]["pluto"]["longitude"]
    pp = km_true["pluto_evolution"]["polarity_point"]["longitude"]
    assert abs(((pp - pl) % 360.0) - 180.0) < 1e-4

    assert km_true["karmic_keys"]["vertex"]["longitude"] > 0.0
    assert km_true["nodal_axis"]["north_node"]["longitude"] != km_mean["nodal_axis"]["north_node"]["longitude"]


def test_huber_age_point_koch_and_derived_charts() -> None:
    jd = swe.julday(1990, 5, 15, 12.5)
    hb0 = calculate_huber(jd, 47.3769, 8.5417, target_jd=jd)
    hb6 = calculate_huber(jd, 47.3769, 8.5417, target_jd=jd + 6.0 * TROPICAL_YEAR_DAYS)
    hb72 = calculate_huber(jd, 47.3769, 8.5417, target_jd=jd + 72.0 * TROPICAL_YEAR_DAYS)

    assert hb0["house_system"] == "K"
    assert hb0["age_point"]["house"] == 1
    assert abs(hb0["age_point"]["longitude"] - hb0["angles"]["AC"]["longitude"]) < 1e-4

    # Nach exakt 6 Jahren steht der Alterspunkt exakt auf Hausspitze 2
    assert hb6["age_point"]["house"] == 2
    assert abs(hb6["age_point"]["longitude"] - hb6["houses"][1]["longitude"]) < 1e-4

    # Nach 72 Jahren beginnt Zyklus 2 wieder am AC
    assert hb72["age_point"]["cycle_number"] == 2
    assert hb72["age_point"]["house"] == 1

    assert len(hb0["house_chart"]["planets"]) == 11
    assert len(hb0["nodal_chart"]["planets"]) == 11


def test_horary_regiomontanus_voc_and_considerations() -> None:
    # Realer Prüfzeitpunkt: Regiomontanus + Mond-Leerlauf-Struktur
    jd = swe.julday(2026, 5, 10, 10.0)
    hr = calculate_horary("Wird das Projekt erfolgreich?", jd, 52.52, 13.405, question_house=10)
    assert hr["house_system"] == "R"
    assert len(hr["planets"]) == 7
    assert hr["moon_motion"]["next_ingress_utc"].endswith("Z")
    assert hr["moon_motion"]["hours_until_ingress"] > 0.0
    assert isinstance(hr["moon_motion"]["is_void_of_course"], bool)

    # Mindestens ein Zeitpunkt über die nächsten 30 Tage muss echten Void-of-Course (True) & aktiven Mond (False) liefern
    voc_states = set()
    for day_offset in range(0, 14):
        sample = calculate_horary("Testfrage?", jd + day_offset * 0.85, 52.52, 13.405, question_house=7)
        voc_states.add(sample["moon_motion"]["is_void_of_course"])
        if len(voc_states) == 2:
            break
    assert False in voc_states


def test_stage1_api_endpoints_and_interpret_fallbacks() -> None:
    os.environ["NEAR_AI_API_KEY"] = ""
    client = TestClient(app)

    assert client.head("/").status_code == 200
    assert client.get("/favicon.ico").status_code == 204

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["data_files"]["dignities.json"] > 1000
    assert "horary" in health.json()["modules"]
    assert BACKEND_EPHE_DIR.is_dir()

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

    # Westlich mit Aspekten
    calc_res = client.post("/api/calculate", json={**base, "house_system": "P"})
    assert calc_res.status_code == 200
    assert "aspects" in calc_res.json()
    assert len(calc_res.json()["aspects"]) > 0

    endpoints = [
        ("traditional", "/api/traditional", {**base, "house_system": "W", "target_year": 2026}),
        ("psychological", "/api/psychological", {**base, "focus_topic": "beruf"}),
        ("karmic", "/api/karmic", {**base, "node_type": "mean"}),
        ("huber", "/api/huber", {**base, "target_date": "2026-05-15"}),
        ("horary", "/api/horary", {**base, "question": "Bekomme ich die Stelle?", "question_house": 10}),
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
