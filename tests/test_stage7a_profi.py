"""Automatisierte Rechen-, Benchmark- & API-Tests für Säule 1 – Etappe 7A (Profi-Werkstatt)."""

from __future__ import annotations

import pytest
import swisseph as swe
from fastapi.testclient import TestClient

from backend.app import app
from src.astro_math import (
    DEFAULT_SWE_FLAGS,
    angular_distance,
    body_longitude,
    calculate_void_of_course_moon,
    circular_midpoint,
    spherical_geo_midpoint,
)
from src.astrocartography import calculate_astrocartography
from src.progressions import calculate_progressions
from src.synastry import calculate_synastry
from src.transits import calculate_transits

client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Shared Math Benchmarks
# ---------------------------------------------------------------------------
def test_circular_midpoint_across_zero_aries():
    # Kürzester Bogen zwischen 355° und 5° ist 0° (nicht 180°!)
    mid = circular_midpoint(355.0, 5.0)
    assert angular_distance(mid, 0.0) < 1e-6

    mid2 = circular_midpoint(10.0, 350.0)
    assert angular_distance(mid2, 0.0) < 1e-6

    mid3 = circular_midpoint(30.0, 90.0)
    assert abs(mid3 - 60.0) < 1e-6


def test_spherical_geo_midpoint_symmetry():
    lat, lon = spherical_geo_midpoint(52.52, 13.405, 48.2082, 16.3738)
    assert 50.0 < lat < 51.0
    assert 14.5 < lon < 15.5
    # Identische Punkte bleiben unverändert
    lat2, lon2 = spherical_geo_midpoint(40.7128, -74.006, 40.7128, -74.006)
    assert abs(lat2 - 40.7128) < 1e-4
    assert abs(lon2 - (-74.006)) < 1e-4


def test_void_of_course_moon_structure():
    jd = swe.julday(2026, 4, 15, 12.0)
    voc = calculate_void_of_course_moon(jd)
    assert isinstance(voc["is_void_of_course"], bool)
    assert voc["moon_sign"] != voc["next_sign"]
    assert 0.0 <= voc["hours_to_ingress"] <= 72.0


# ---------------------------------------------------------------------------
# 2. Engine Benchmarks (Transite, Progressionen/Returns, Synastrie, ACG)
# ---------------------------------------------------------------------------
def test_transits_identical_date_produces_exact_conjunctions():
    jd = swe.julday(1990, 6, 15, 10.5)
    tr = calculate_transits(jd, 52.52, 13.405, jd, timeline_days=14)
    sun_conj = [
        a for a in tr["cross_aspects"]
        if a["outer_key"] == "sun" and a["inner_key"] == "sun" and a["type"] == "conjunction"
    ]
    assert len(sun_conj) == 1
    assert sun_conj[0]["orb"] < 0.01
    assert len(tr["transit_planets_in_natal_houses"]) >= 10
    assert tr["timeline_days"] == 14


def test_progressions_solar_and_lunar_return_precision():
    natal_jd = swe.julday(1990, 6, 15, 10.5)
    target_jd = swe.julday(2026, 4, 15, 12.0)
    pr = calculate_progressions(natal_jd, 52.52, 13.405, target_jd, return_year=2026)

    natal_sun = next(p["longitude"] for p in pr["natal_chart"]["planets"] if p["key"] == "sun")
    sr_sun = body_longitude(pr["solar_return"]["exact_jd_ut"], swe.SUN, DEFAULT_SWE_FLAGS)
    assert angular_distance(natal_sun, sr_sun) < 0.002

    natal_moon = next(p["longitude"] for p in pr["natal_chart"]["planets"] if p["key"] == "moon")
    lr_moon = body_longitude(pr["lunar_return"]["exact_jd_ut"], swe.MOON, DEFAULT_SWE_FLAGS)
    assert angular_distance(natal_moon, lr_moon) < 0.005

    assert 34.0 < pr["age_years"] < 37.0
    assert 30.0 < pr["solar_arc"]["arc_degrees"] < 40.0
    assert pr["secondary_progressions"]["moon_phase"]["phase_name"]


def test_synastry_composite_and_davison_invariants():
    jd_a = swe.julday(1990, 6, 15, 10.5)
    jd_b = swe.julday(1992, 9, 14, 14.6667)
    sy = calculate_synastry(
        {"name": "Anna", "jd_ut": jd_a, "latitude": 52.52, "longitude": 13.405},
        {"name": "Clara", "jd_ut": jd_b, "latitude": 48.2082, "longitude": 16.3738},
    )
    assert sy["synastry"]["total_aspects"] > 0
    assert len(sy["synastry"]["dimensions"]) == 5
    for d in sy["synastry"]["dimensions"]:
        assert 0 <= d["score"] <= 100

    # Davison-Zeitpunkt exakt in der Mitte
    assert abs(sy["davison"]["jd_ut"] - 0.5 * (jd_a + jd_b)) < 1e-5
    # Komposit-Sonne exakt auf Kürzeste-Bogen-Midpoint der beiden Sonnen
    sun_a = next(p["longitude"] for p in sy["chart_a"]["planets"] if p["key"] == "sun")
    sun_b = next(p["longitude"] for p in sy["chart_b"]["planets"] if p["key"] == "sun")
    sun_c = next(p["longitude"] for p in sy["composite"]["planets"] if p["key"] == "sun")
    assert angular_distance(sun_c, circular_midpoint(sun_a, sun_b)) < 0.01


def test_astrocartography_noon_greenwich_sun_mc_near_zero():
    # Am 20. März 2000 um 12:00 UTC steht die Sonne nahe dem Greenwich-Meridian (0° ± ~2° Zeitgleichung)
    jd = swe.julday(2000, 3, 20, 12.0)
    acg = calculate_astrocartography(jd, 51.4769, 0.0, relocation_lat=40.7128, relocation_lon=-74.006, relocation_name="New York")
    sun_line = next(pl for pl in acg["planetary_lines"] if pl["key"] == "sun")
    assert abs(sun_line["mc_lon"]) < 3.0
    assert len(sun_line["ac_segments"]) >= 1
    assert len(sun_line["dc_segments"]) >= 1
    assert len(acg["planetary_lines"]) == 11
    assert len(acg["world_map"]) >= 8
    assert acg["focus_location"]["is_relocated"] is True


# ---------------------------------------------------------------------------
# 3. API End-to-End & Offline-KI-Fallback-Tests
# ---------------------------------------------------------------------------
BASE_BIRTH = {
    "name": "Testperson",
    "day": 15,
    "month": 6,
    "year": 1990,
    "hour": 12,
    "minute": 30,
    "latitude": 52.52,
    "longitude": 13.405,
    "timezone": "Europe/Berlin",
    "location_label": "Berlin, Deutschland",
}


def test_api_stage7a_endpoints_and_interpret(monkeypatch):
    # NEAR AI abschalten, um deterministischen Offline-Fallback zu testen
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)

    # 1. Transits
    r_tr = client.post("/api/transits", json={**BASE_BIRTH, "transit_year": 2026, "transit_month": 4, "transit_day": 15, "transit_hour": 12, "transit_minute": 0, "timeline_days": 14})
    assert r_tr.status_code == 200
    tr_data = r_tr.json()
    assert "transits" in tr_data
    ri_tr = client.post("/api/interpret", json={"module": "transits", "chart_data": tr_data})
    assert ri_tr.status_code == 200
    assert "###" in ri_tr.json()["ai_interpretation"]["summary_markdown"]

    # 2. Progressions
    r_pr = client.post("/api/progressions", json={**BASE_BIRTH, "target_year": 2026, "target_month": 4, "target_day": 15, "return_year": 2026})
    assert r_pr.status_code == 200
    pr_data = r_pr.json()
    assert pr_data["progressions"]["solar_return"]["year"] == 2026
    ri_pr = client.post("/api/interpret", json={"module": "progressions", "chart_data": pr_data})
    assert ri_pr.status_code == 200
    assert "###" in ri_pr.json()["ai_interpretation"]["summary_markdown"]

    # 3. Synastry
    r_sy = client.post(
        "/api/synastry",
        json={
            **BASE_BIRTH,
            "partner_name": "Clara",
            "partner_day": 14,
            "partner_month": 9,
            "partner_year": 1992,
            "partner_hour": 16,
            "partner_minute": 40,
            "partner_latitude": 48.2082,
            "partner_longitude": 16.3738,
            "partner_timezone": "Europe/Vienna",
            "partner_location_label": "Wien, Österreich",
        },
    )
    assert r_sy.status_code == 200
    sy_data = r_sy.json()
    assert sy_data["synastry"]["person_b"]["name"] == "Clara"
    ri_sy = client.post("/api/interpret", json={"module": "synastry", "chart_data": sy_data})
    assert ri_sy.status_code == 200
    assert "###" in ri_sy.json()["ai_interpretation"]["summary_markdown"]

    # 4. Astrocartography
    r_acg = client.post(
        "/api/astrocartography",
        json={**BASE_BIRTH, "relocation_latitude": 38.7223, "relocation_longitude": -9.1393, "relocation_label": "Lissabon"},
    )
    assert r_acg.status_code == 200
    acg_data = r_acg.json()
    assert acg_data["astrocartography"]["focus_location"]["name"] == "Lissabon"
    ri_acg = client.post("/api/interpret", json={"module": "astrocartography", "chart_data": acg_data})
    assert ri_acg.status_code == 200
    assert "###" in ri_acg.json()["ai_interpretation"]["summary_markdown"]
