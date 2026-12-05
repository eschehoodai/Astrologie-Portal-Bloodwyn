"""Tests für Säule 5 (Weltraumwetter, Biodynamischer Mond, Biorhythmus & Chronobiologie, Berater-Kompass)."""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import app
from src.biodynamic_moon import calculate_biodynamic_moon
from src.biorhythm_chrono import calculate_biorhythm_chrono
from src.cosmic_compass import calculate_cosmic_compass
from src.space_weather import calculate_space_weather, clear_space_weather_cache


def _mock_noaa_response(url: str, *args, **kwargs):
    class _Resp:
        status_code = 200

        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    if "noaa-planetary-k-index.json" in url:
        return _Resp([
            {"time_tag": "2026-12-03T18:00:00", "Kp": 2.33, "a_running": 9, "station_count": 8},
            {"time_tag": "2026-12-04T06:00:00", "Kp": 5.33, "a_running": 48, "station_count": 8},
        ])
    if "noaa-planetary-k-index-forecast.json" in url:
        return _Resp([
            {"time_tag": "2026-12-04T12:00:00", "kp": 4.67, "observed": "estimated", "noaa_scale": None},
            {"time_tag": "2026-12-05T00:00:00", "kp": 3.0, "observed": "predicted", "noaa_scale": None},
        ])
    if "xrays-1-day.json" in url:
        return _Resp([
            {"time_tag": "2026-12-04T09:00:00Z", "energy": "0.05-0.4nm", "flux": 9.9e-4},  # muss ignoriert werden
            {"time_tag": "2026-12-04T09:00:00Z", "energy": "0.1-0.8nm", "flux": 2.4e-5},
            {"time_tag": "2026-12-04T10:00:00Z", "energy": "0.1-0.8nm", "flux": 3.2e-6},
        ])
    if "noaa-scales.json" in url:
        return _Resp({
            "0": {
                "DateStamp": "2026-12-04",
                "TimeStamp": "10:42:00",
                "R": {"Scale": "1", "Text": "minor"},
                "S": {"Scale": "0", "Text": "none"},
                "G": {"Scale": "1", "Text": "minor"},
            },
            "1": {"DateStamp": "2026-12-05", "TimeStamp": "00:00:00", "R": {"Scale": "0", "Text": "none"}, "S": {"Scale": "0", "Text": "none"}, "G": {"Scale": "0", "Text": "none"}},
        })
    if "solar-wind-speed.json" in url:
        return _Resp([{"proton_speed": 585, "time_tag": "2026-12-04T10:38:00Z"}])
    if "solar-wind-mag-field.json" in url:
        return _Resp([{"bt": 11.2, "bz_gsm": -6.5, "time_tag": "2026-12-04T10:38:00Z"}])
    if "rtsw_wind_1m.json" in url:
        return _Resp([{"time_tag": "2026-12-04T10:37:00", "active": True, "source": "DSCOVR", "proton_speed": 580.0, "proton_density": 7.4, "proton_temperature": 140000}])
    if "rtsw_mag_1m.json" in url:
        return _Resp([{"time_tag": "2026-12-04T10:37:00", "active": True, "bt": 11.0, "bz_gsm": -6.2}])
    raise RuntimeError(f"Unbekannte URL im Test: {url}")


def test_space_weather_noaa_parsing_and_fallback():
    clear_space_weather_cache()
    with patch("src.space_weather.requests.get", side_effect=_mock_noaa_response):
        sw = calculate_space_weather(
            force_refresh=True,
            birth_data={"day": 15, "month": 5, "year": 1990, "hour": 14, "minute": 30, "latitude": 47.37, "longitude": 8.54, "timezone": "Europe/Zurich"},
        )
        assert sw["source_status"] == "live"
        assert sw["kp_current"] == 5.33
        assert sw["g_scale"] == "G1"
        assert sw["xrays"]["peak_24h"]["label"] == "M2.4"  # 0.05-0.4nm X9.9 wurde korrekt gefiltert!
        assert sw["solar_wind"]["speed_kms"] == 585.0
        assert sw["solar_wind"]["bz_gsm_nt"] == -6.5
        assert "Südlich" in sw["solar_wind"]["bz_coupling"]
        assert sw["astro_resonance"]["client_summary"]["sun_sign"] == "Stier"

        # Cache-Hit prüfen
        cached = calculate_space_weather(force_refresh=False)
        assert cached["from_cache"] is True

    # Offline-Fallback prüfen
    clear_space_weather_cache()
    with patch("src.space_weather.requests.get", side_effect=OSError("network down")):
        fb = calculate_space_weather(force_refresh=True)
        assert fb["source_status"] == "offline_fallback"
        assert fb["kp_current"] == 2.0


def test_biodynamic_moon_thun_vs_sidereal_and_hazards():
    thun = calculate_biodynamic_moon(
        target_date="2026-06-15",
        timezone_name="Europe/Berlin",
        system="thun_constellations",
        include_month=True,
        birth_data={"day": 15, "month": 5, "year": 1990, "hour": 14, "minute": 30, "latitude": 52.52, "longitude": 13.405, "timezone": "Europe/Berlin"},
    )
    sid30 = calculate_biodynamic_moon(
        target_date="2026-06-15",
        timezone_name="Europe/Berlin",
        system="sidereal_30",
        include_month=False,
    )
    assert thun["today"]["impulse_key"] in {"root", "leaf", "flower", "fruit"}
    assert len(thun["month_days"]) == 30
    assert 350_000 <= thun["today"]["hazards"]["distance_km"] <= 410_000
    assert thun["client_natal_house"] is not None
    assert 1 <= thun["client_natal_house"]["natal_house"] <= 12
    assert sid30["system"] == "sidereal_30"


def test_biorhythm_chrono_math_partner_and_quiz():
    # Tag 23 ab Geburt => Physisch exakt 0% & kritisch
    bc_crit = calculate_biorhythm_chrono(
        birth_day=1,
        birth_month=1,
        birth_year=2000,
        target_date="2000-01-24",
        include_secondary=True,
        partner_day=1,
        partner_month=1,
        partner_year=2000,
        chronotype_answers=[0] * 10,  # alles Löwe
        birth_hour=12,
        birth_minute=0,
        latitude=52.52,
        longitude=13.405,
        timezone_name="Europe/Berlin",
    )
    assert bc_crit["days_lived"] == 23
    assert len(bc_crit["today_cycles"]) == 7
    phys = bc_crit["today_cycles"][0]
    assert phys["key"] == "physical"
    assert abs(phys["value_pct"]) < 0.01
    assert phys["is_critical"] is True
    assert bc_crit["partner_compatibility"]["overall_harmony_pct"] == 100.0
    assert bc_crit["chronobiology"]["primary_id"] == "lion"
    assert len(bc_crit["chronobiology"]["profile"]["energy_curve_24h"]) == 24
    assert bc_crit["astro_sect"]["sect"].startswith("Taggeburt")
    assert len(bc_crit["series_31d"]) == 31


def test_cosmic_compass_synthesis_and_seriousness_toggle():
    clear_space_weather_cache()
    with patch("src.space_weather.requests.get", side_effect=_mock_noaa_response):
        cc_with_bio = calculate_cosmic_compass(
            target_date="2026-12-04",
            birth_day=14,
            birth_month=3,
            birth_year=1879,
            birth_hour=11,
            birth_minute=30,
            latitude=48.4,
            longitude=9.98,
            client_name="Albert",
            client_question="Fokus auf Forschungsprojekt?",
            exclude_biorhythm_in_handout=False,
        )
        assert 0.0 <= cc_with_bio["overall_score"] <= 100.0
        assert len(cc_with_bio["matrix_7d"]) == 7
        assert "Fokus auf Forschungsprojekt?" in cc_with_bio["handout_markdown"]
        assert "Biorhythmus (Reflexionsmodell)" in cc_with_bio["handout_markdown"]

        cc_strict = calculate_cosmic_compass(
            target_date="2026-12-04",
            birth_day=14,
            birth_month=3,
            birth_year=1879,
            client_name="Albert",
            exclude_biorhythm_in_handout=True,
        )
        assert "Biorhythmus (Reflexionsmodell)" not in cc_strict["handout_markdown"]


def test_api_stage10_cosmos_bio_endpoints_and_interpret(monkeypatch):
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    client = TestClient(app)
    clear_space_weather_cache()

    idx = client.get("/")
    assert idx.status_code == 200
    for view_id in ("view-space_weather", "view-biodynamic_moon", "view-biorhythm_chrono", "view-cosmic_compass"):
        assert f'id="{view_id}"' in idx.text

    r_meta = client.get("/api/chronotypes-meta")
    assert r_meta.status_code == 200
    assert len(r_meta.json()["assessment_questions"]) == 10

    with patch("src.space_weather.requests.get", side_effect=_mock_noaa_response):
        r_live = client.get("/api/space-weather/live")
        assert r_live.status_code == 200
        assert "space_weather" in r_live.json()

        r_sw = client.post("/api/space-weather", json={"use_radix": False})
        assert r_sw.status_code == 200
        r_sw_i = client.post("/api/interpret", json={"module": "space_weather", "chart_data": r_sw.json()})
        assert r_sw_i.status_code == 200
        assert r_sw_i.json()["ai_interpretation"]["summary_markdown"]

        r_bm = client.post("/api/biodynamic-moon", json={"target_date": "2026-06-15", "system": "thun_constellations"})
        assert r_bm.status_code == 200
        r_bm_i = client.post("/api/interpret", json={"module": "biodynamic_moon", "chart_data": r_bm.json()})
        assert r_bm_i.status_code == 200
        assert r_bm_i.json()["ai_interpretation"]["summary_markdown"]

        r_bc = client.post("/api/biorhythm-chrono", json={"day": 15, "month": 5, "year": 1990, "target_date": "2026-06-15", "chronotype_preset": "wolf"})
        assert r_bc.status_code == 200
        r_bc_i = client.post("/api/interpret", json={"module": "biorhythm_chrono", "chart_data": r_bc.json()})
        assert r_bc_i.status_code == 200
        assert r_bc_i.json()["ai_interpretation"]["summary_markdown"]

        r_cc = client.post(
            "/api/cosmic-compass",
            json={"target_date": "2026-12-04", "client_question": "Beruflicher Wechsel", "exclude_biorhythm_in_handout": True},
        )
        assert r_cc.status_code == 200
        r_cc_i = client.post("/api/interpret", json={"module": "cosmic_compass", "chart_data": r_cc.json()})
        assert r_cc_i.status_code == 200
        assert "Beruflicher Wechsel" in r_cc_i.json()["ai_interpretation"]["summary_markdown"]
