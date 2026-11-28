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
