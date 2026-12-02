"""Integrationstests für das FastAPI-Backend, KI-Deutung und Vercel-Entrypoint."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from api.index import app as vercel_app  # noqa: E402
from backend.app import BACKEND_EPHE_DIR, app  # noqa: E402
from src.ephemeris_setup import validate_ephemeris_file  # noqa: E402


def test_vercel_entrypoint_exports_fastapi_app() -> None:
    assert vercel_app is app


def test_api_health_and_backend_ephe() -> None:
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert "ai_configured" in data
        assert set(data["ephemeris_files"].keys()) == {
            "sepl_18.se1",
            "semo_18.se1",
            "seas_18.se1",
        }
        for fname in data["ephemeris_files"]:
            assert validate_ephemeris_file(BACKEND_EPHE_DIR / fname) > 100 * 1024


def test_api_calculate_zurich_1990_and_structured_summary() -> None:
    with TestClient(app) as client:
        res = client.post(
            "/api/calculate",
            json={
                "name": "Test Zürich",
                "day": 15,
                "month": 5,
                "year": 1990,
                "hour": 14,
                "minute": 30,
                "latitude": 47.3769,
                "longitude": 8.5417,
                "timezone": "Europe/Zurich",
                "house_system": "P",
                "include_chiron": True,
                "include_pholus": True,
                "include_lilith": True,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["metadata"]["utc_display"] == "1990-05-15 12:30:00 UTC"
        assert body["metadata"]["dst_status"] == "Sommerzeit"
        assert body["metadata"]["utc_offset"] == "+02:00"
        assert "FLG_SWIEPH" in body["metadata"]["swisseph_flags"]
        assert "horizons.api" in body["metadata"]["horizons_url"]
        assert len(body["houses"]) == 12
        assert len(body["planets"]) == 14
        assert any(p["in_last_sixth"] for p in body["planets"])

        summary = body["structured_summary"]
        assert len(summary["big_three"]) == 3
        assert len(summary["elements"]) == 4
        assert len(summary["sixth_rule_highlights"]) >= 1
        assert "sun" in summary["planet_descriptions"]
        assert 1 in summary["house_descriptions"] or "1" in summary["house_descriptions"]


def test_api_interpret_endpoint() -> None:
    with TestClient(app) as client:
        calc_res = client.post(
            "/api/calculate",
            json={
                "name": "Zürich Auswertung",
                "day": 15,
                "month": 5,
                "year": 1990,
                "hour": 14,
                "minute": 30,
                "latitude": 47.3769,
                "longitude": 8.5417,
                "timezone": "Europe/Zurich",
                "house_system": "P",
            },
        )
        assert calc_res.status_code == 200
        chart_data = calc_res.json()

        interp_res = client.post("/api/interpret", json={"chart_data": chart_data})
        assert interp_res.status_code == 200
        interp_body = interp_res.json()
        ai = interp_body["ai_interpretation"]
        assert len(ai["summary_markdown"]) > 1000
        assert "### 1." in ai["summary_markdown"]
        assert "### 5." in ai["summary_markdown"]
        assert ai["used_ai"] is True
        assert ai["provider"] == "NEAR AI Cloud"


def test_api_calculate_optional_toggle_and_koch() -> None:
    with TestClient(app) as client:
        res = client.post(
            "/api/calculate",
            json={
                "day": 15,
                "month": 5,
                "year": 1990,
                "hour": 14,
                "minute": 30,
                "latitude": 47.3769,
                "longitude": 8.5417,
                "timezone": "Europe/Zurich",
                "house_system": "K",
                "include_chiron": False,
                "include_pholus": False,
                "include_lilith": False,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["house_system"] == "K"
        assert body["house_system_name"] == "Koch"
        assert len(body["planets"]) == 11


def test_api_geocode_and_frontend_index() -> None:
    with TestClient(app) as client:
        idx = client.get("/")
        assert idx.status_code == 200
        assert "Dein Persönliches Horoskop" in idx.text

        geo = client.get("/api/geocode", params={"q": "Zürich"})
        assert geo.status_code == 200
        results = geo.json()["results"]
        assert len(results) >= 1
        assert results[0]["timezone"] == "Europe/Zurich"


def test_stage4_api_endpoints_and_interpret_fallbacks(monkeypatch) -> None:
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)
    birth_payload = {
        "name": "Testperson",
        "day": 15,
        "month": 6,
        "year": 1990,
        "hour": 12,
        "minute": 0,
        "latitude": 52.52,
        "longitude": 13.405,
        "timezone": "Europe/Berlin",
    }
    cal_payload = {"name": "Testperson", "day": 28, "month": 2, "year": 2024}

    endpoints = [
        ("ziwei", "/api/ziwei", {**birth_payload, "gender": "weiblich", "target_year": 2026}, "ziwei"),
        ("nine_star_ki", "/api/nine-star-ki", {**birth_payload, "target_date": "2026-06-01"}, "nine_star_ki"),
        ("aztec", "/api/aztec", cal_payload, "aztec"),
        ("mahabote", "/api/mahabote", {**cal_payload, "hour": 15, "minute": 0, "target_date": "2026-06-01"}, "mahabote"),
        ("pawukon", "/api/pawukon", {**cal_payload, "target_date": "2026-06-01"}, "pawukon"),
        ("kabbalah", "/api/kabbalah", birth_payload, "kabbalah"),
        ("persian_arabic", "/api/persian-arabic", {**birth_payload, "target_date": "2026-06-01"}, "persian_arabic"),
    ]

    with TestClient(app) as client:
        for mod_id, url, body, data_key in endpoints:
            res = client.post(url, json=body)
            assert res.status_code == 200, f"{url} failed: {res.text}"
            payload = res.json()
            assert data_key in payload

            interp = client.post("/api/interpret", json={"module": mod_id, "chart_data": payload})
            assert interp.status_code == 200, f"/api/interpret {mod_id} failed: {interp.text}"
            ai = interp.json()["ai_interpretation"]
            assert ai["summary_markdown"]
            assert "### 1." in ai["summary_markdown"]


def test_stage5_api_endpoints_and_interpret_fallbacks(monkeypatch) -> None:
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)
    birth_payload = {
        "name": "Weltbürger",
        "day": 15,
        "month": 6,
        "year": 1990,
        "hour": 12,
        "minute": 0,
        "latitude": 52.52,
        "longitude": 13.405,
        "timezone": "Europe/Berlin",
    }
    cal_payload = {"name": "Weltbürger", "day": 28, "month": 2, "year": 2024}

    endpoints = [
        ("ethiopian", "/api/ethiopian", cal_payload, "ethiopian"),
        ("malagasy", "/api/malagasy", birth_payload, "malagasy"),
        ("west_african", "/api/west-african", {**cal_payload, "gender": "weiblich"}, "west_african"),
        ("maori", "/api/maori", {**birth_payload, "target_date": "2026-06-01"}, "maori"),
        ("korean_tojeong", "/api/korean-tojeong", {**cal_payload, "target_year": 2026}, "korean_tojeong"),
        ("thai_thaksa", "/api/thai-thaksa", {**cal_payload, "hour": 21, "minute": 0, "target_date": "2026-06-01"}, "thai_thaksa"),
        ("javanese_weton", "/api/javanese-weton", {**cal_payload, "target_date": "2026-06-01"}, "javanese_weton"),
        ("inca_anden", "/api/inca-anden", cal_payload, "inca_anden"),
    ]

    with TestClient(app) as client:
        for mod_id, url, body, data_key in endpoints:
            res = client.post(url, json=body)
            assert res.status_code == 200, f"{url} failed: {res.text}"
            payload = res.json()
            assert data_key in payload

            interp = client.post("/api/interpret", json={"module": mod_id, "chart_data": payload})
            assert interp.status_code == 200, f"/api/interpret {mod_id} failed: {interp.text}"
            ai = interp.json()["ai_interpretation"]
            assert ai["summary_markdown"]
            assert "### 1." in ai["summary_markdown"]


def test_stage6_api_endpoints_and_interpret_fallbacks(monkeypatch) -> None:
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)
    birth_payload = {
        "name": "Weltkarte",
        "day": 15,
        "month": 6,
        "year": 1990,
        "hour": 12,
        "minute": 0,
        "latitude": 52.52,
        "longitude": 13.405,
        "timezone": "Europe/Berlin",
    }
    cal_payload = {"name": "Weltkarte", "day": 28, "month": 2, "year": 2024}

    endpoints = [
        ("australian_emu", "/api/australian-emu", cal_payload, "australian_emu"),
        ("native_wheel", "/api/native-wheel", cal_payload, "native_wheel"),
        ("babylonian", "/api/babylonian", birth_payload, "babylonian"),
        ("zoroastrian", "/api/zoroastrian", cal_payload, "zoroastrian"),
        ("nordic_runes", "/api/nordic-runes", {**cal_payload, "hour": 14, "minute": 0}, "nordic_runes"),
        ("slavic_wheel", "/api/slavic-wheel", cal_payload, "slavic_wheel"),
    ]

    with TestClient(app) as client:
        for mod_id, url, body, data_key in endpoints:
            res = client.post(url, json=body)
            assert res.status_code == 200, f"{url} failed: {res.text}"
            payload = res.json()
            assert data_key in payload

            interp = client.post("/api/interpret", json={"module": mod_id, "chart_data": payload})
            assert interp.status_code == 200, f"/api/interpret {mod_id} failed: {interp.text}"
            ai = interp.json()["ai_interpretation"]
            assert ai["summary_markdown"]
            assert "### 1." in ai["summary_markdown"]
