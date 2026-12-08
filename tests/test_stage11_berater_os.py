"""Tests für das Himmelsarchiv Berater-OS (Bausteine 1–4): 12-Monats-Langsamläufer, Geburtszeit unbekannt & UI-Hooks."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app import app
from src.geocoding import convert_local_to_utc_and_jd
from src.transits import calculate_transits


def test_transits_12_month_slow_planets_and_retrograde_passes():
    natal = convert_local_to_utc_and_jd(1990, 5, 15, 14, 30, "Europe/Berlin")
    transit = convert_local_to_utc_and_jd(2026, 1, 15, 12, 0, "Europe/Berlin")
    res = calculate_transits(
        natal_jd_ut=natal["jd_ut"],
        natal_lat=52.52,
        natal_lon=13.405,
        transit_jd_ut=transit["jd_ut"],
        house_system="W",
        timeline_days=30,
        include_yearly_slow=True,
    )
    slow = res["slow_year"]
    assert slow is not None
    assert slow["window_days"] == 365
    assert isinstance(slow["active_now"], list)
    assert len(slow["upcoming_12m"]) >= 1
    slow_keys = {"jupiter", "saturn", "uranus", "neptune", "pluto"}
    for ev in slow["upcoming_12m"]:
        assert ev["transit_key"] in slow_keys
        assert "pass_label" in ev


def test_unknown_birth_time_mode_and_moon_day_span():
    client = TestClient(app)
    r = client.post(
        "/api/calculate",
        json={
            "name": "Test Ohne Zeit",
            "day": 15,
            "month": 5,
            "year": 1990,
            "birth_time_unknown": True,
            "latitude": 52.52,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
            "house_system": "W",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["birth_time_unknown"] is True
    assert data["input"]["hour"] == 12
    assert data["input"]["minute"] == 0
    assert data["moon_day_span"] is not None
    assert "Mond" in data["moon_day_span"]["span_text"]
    assert data["house_system"] == "W"

    # Auch Transits ohne hour/minute im Request prüfen
    r_tr = client.post(
        "/api/transits",
        json={
            "day": 15,
            "month": 5,
            "year": 1990,
            "birth_time_unknown": True,
            "latitude": 52.52,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
            "house_system": "W",
            "include_yearly_slow": True,
        },
    )
    assert r_tr.status_code == 200
    assert r_tr.json()["transits"]["slow_year"]["window_days"] == 365


def test_frontend_berater_os_assets_and_hooks():
    client = TestClient(app)
    idx = client.get("/")
    assert idx.status_code == 200
    for marker in (
        'id="cd-active-pill"',
        'id="dossier-open-btn"',
        'id="dash-top-focus"',
        'id="active-pillar-header"',
        'id="birth-time-unknown"',
        'id="western-yod-banner"',
        'id="radix-isolation-chip"',
        'id="tr-slow-year-panel"',
        'id="client-desk-modal"',
        'id="dash-view-dossier"',
        'id="save-to-client-desk-btn"',
        "/static/client_desk.js",
        "/static/dossier_blocks.js",
        "/static/dossier_studio.js",
        "/static/dossier_studio.css",
    ):
        assert marker in idx.text

    cd_js = client.get("/static/client_desk.js")
    assert cd_js.status_code == 200
    for fn_marker in (
        "createVaultFile",
        "openVaultFile",
        "reconnectVaultFile",
        "saveClient",
        "saveCurrentFormAsClient",
        "addSessionNote",
    ):
        assert fn_marker in cd_js.text

    shell_js = client.get("/static/dashboard_shell.js")
    assert shell_js.status_code == 200
    for ui_marker in (
        "dash-vault-bar",
        "dash-session-bridge",
        "dash-client-editor-panel",
        "ov-save-as-client",
    ):
        assert ui_marker in shell_js.text
