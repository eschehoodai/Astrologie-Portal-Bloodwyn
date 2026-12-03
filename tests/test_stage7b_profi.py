"""Automatisierte Rechen-, Benchmark- & API-Tests für Säule 1 – Etappe 7B (Profi-Werkstatt)."""

from __future__ import annotations

import swisseph as swe
from fastapi.testclient import TestClient

from backend.app import app
from src.astro_math import angular_distance
from src.draconic_helio import calculate_draconic_helio
from src.electional import ELECTIONAL_TOPICS, calculate_electional
from src.harmonics_sabian import calculate_harmonics_sabian, load_sabian_symbols, lookup_sabian_symbol
from src.medical_declinations import calculate_medical_declinations

client = TestClient(app)


def test_electional_scan_produces_top5_and_valid_scores():
    natal_jd = swe.julday(1990, 6, 15, 10.5)
    for topic in ("hochzeit", "gruendung"):
        el = calculate_electional(
            start_year=2026,
            start_month=5,
            start_day=1,
            latitude=52.52,
            longitude=13.405,
            timezone_name="Europe/Berlin",
            topic=topic,
            window_days=7,
            natal_jd_ut=natal_jd,
        )
        assert el["topic"] == topic
        assert len(el["top_dates"]) == 5
        scores = [c["score"] for c in el["top_dates"]]
        assert scores == sorted(scores, reverse=True)
        for s in scores:
            assert 5 <= s <= 98
        assert len(el["daily_curve"]) >= 7
    assert len(ELECTIONAL_TOPICS) == 5


def test_draconic_node_zero_aries_and_helio_earth_opposite_sun():
    jd = swe.julday(1990, 6, 15, 10.5)
    dh = calculate_draconic_helio(jd, 52.52, 13.405)

    dr_node = next(p for p in dh["draconic"]["planets"] if p["key"] == "true_node")
    assert dr_node["longitude"] == 0.0
    assert dr_node["sign"] == "Widder"

    geo_sun = next(p for p in dh["tropical_chart"]["planets"] if p["key"] == "sun")
    helio_earth = next(p for p in dh["heliocentric"]["planets"] if p["key"] == "earth")
    assert abs(angular_distance(geo_sun["longitude"], helio_earth["longitude"]) - 180.0) < 0.05
    assert len(dh["heliocentric"]["planets"]) == 9


def test_harmonics_and_all_360_sabian_symbols():
    symbols = load_sabian_symbols()
    assert len(symbols) == 360
    assert [s["degree_index"] for s in symbols] == list(range(360))

    # 0.2° -> 1° Widder (Index 0); 359.9° -> 30° Fische (Index 359)
    s0 = lookup_sabian_symbol(0.2)
    assert s0["degree_index"] == 0 and s0["label"] == "1° Widder"
    s359 = lookup_sabian_symbol(359.9)
    assert s359["degree_index"] == 359 and s359["label"] == "30° Fische"

    jd = swe.julday(1990, 6, 15, 10.5)
    hs5 = calculate_harmonics_sabian(jd, 52.52, 13.405, harmonic=5)
    assert hs5["selected_harmonic"] == 5
    assert hs5["selected_code"] == "H5"
    assert len(hs5["harmonic_ranking"]) == 11  # H2..H12
    assert len(hs5["dominant_harmonics"]) == 3
    assert len(hs5["sabian_symbols"]) >= 12


def test_medical_declinations_oob_asteroids_and_15_behenian_stars():
    # Bekannter extremer Mond-Deklinations-Zeitpunkt (Major Lunar Standstill März 2025, > 28° Süd/Nord!)
    jd_oob = swe.julday(2025, 3, 22, 12.0)
    md = calculate_medical_declinations(jd_oob, 52.52, 13.405)

    moon_decl = next(d for d in md["declinations"] if d["key"] == "moon")
    assert moon_decl["is_oob"] is True
    assert moon_decl["abs_decl_deg"] > md["true_obliquity_deg"]

    ast_keys = {a["key"] for a in md["asteroids"]}
    assert ast_keys == {"ceres", "pallas", "juno", "vesta", "chiron"}
    assert len(md["behenian_stars"]) == 15
    assert "ersetzt keine medizinische" in md["temperaments"]["disclaimer"]
    assert len(md["temperaments"]["breakdown"]) == 4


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


def test_api_stage7b_endpoints_and_interpret(monkeypatch):
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)

    # 1. Electional (ohne Natal)
    r_el = client.post(
        "/api/electional",
        json={
            "topic": "gruendung",
            "start_day": 1,
            "start_month": 5,
            "start_year": 2026,
            "window_days": 7,
            "latitude": 52.52,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
            "location_label": "Berlin, Deutschland",
            "use_natal": False,
        },
    )
    assert r_el.status_code == 200
    el_data = r_el.json()
    assert len(el_data["electional"]["top_dates"]) == 5
    ri_el = client.post("/api/interpret", json={"module": "electional", "chart_data": el_data})
    assert ri_el.status_code == 200
    assert "###" in ri_el.json()["ai_interpretation"]["summary_markdown"]

    # 2. Draconic & Helio
    r_dh = client.post("/api/draconic-helio", json=BASE_BIRTH)
    assert r_dh.status_code == 200
    dh_data = r_dh.json()
    assert dh_data["draconic_helio"]["draconic"]["planets"][0]["key"] == "sun"
    ri_dh = client.post("/api/interpret", json={"module": "draconic_helio", "chart_data": dh_data})
    assert ri_dh.status_code == 200
    assert "###" in ri_dh.json()["ai_interpretation"]["summary_markdown"]

    # 3. Harmonics & Sabian
    r_hs = client.post("/api/harmonics-sabian", json={**BASE_BIRTH, "harmonic": 7})
    assert r_hs.status_code == 200
    hs_data = r_hs.json()
    assert hs_data["harmonics_sabian"]["selected_harmonic"] == 7
    ri_hs = client.post("/api/interpret", json={"module": "harmonics_sabian", "chart_data": hs_data})
    assert ri_hs.status_code == 200
    assert "###" in ri_hs.json()["ai_interpretation"]["summary_markdown"]

    # 4. Medical / Declinations / Asteroids / Fixed Stars
    r_md = client.post("/api/medical-declinations", json=BASE_BIRTH)
    assert r_md.status_code == 200
    md_data = r_md.json()
    assert len(md_data["medical_declinations"]["behenian_stars"]) == 15
    ri_md = client.post("/api/interpret", json={"module": "medical_declinations", "chart_data": md_data})
    assert ri_md.status_code == 200
    assert "###" in ri_md.json()["ai_interpretation"]["summary_markdown"]
