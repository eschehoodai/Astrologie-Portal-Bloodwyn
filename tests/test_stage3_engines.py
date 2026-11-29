"""Automatisierte Tests für Ausbaustufe 3 (Vedisch / Jyotish & Tibetisch).

Prüft:
- Vedisch: Ayanamsa (Lahiri / Raman / KP), 9 Grahas (Rahu/Ketu 180°), Lagna & Ganzzeichen-Bhavas
- Vedisch: 27 Nakshatras & Padas, D9 Navamsha & Vargottama-Erkennung
- Vedisch: 120-Jahres-Vimshottari-Dasha (9 Mahadashas × 9 Antardashas, Geburtsrest)
- Tibetisch Kartsi (Phugpa): exakte Losar-Daten & Schaltmonat/ausgelassener/doppelter Tag
- Tibetisch Nagtsi: Mewa 3×3-Quadrat, geschlechtsabhängiges Parkha, 5 Kräfte & Vor-Losar-Regel
- FastAPI-E2E: /api/vedic, /api/tibetan, /api/interpret & /api/health (17 Module)
"""

from __future__ import annotations

import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app import BACKEND_EPHE_DIR, app  # noqa: E402
from src.geocoding import convert_local_to_utc_and_jd  # noqa: E402
from src.tibetan import calculate_tibetan, jdn_to_date, losar_jdn, tibetan_date_from_western  # noqa: E402
from src.vedic import (  # noqa: E402
    calculate_vedic,
    calculate_vimshottari,
    nakshatra_info,
    navamsa_sign,
)

# Hinweis: NEAR_AI_API_KEY wird nur gezielt per monkeypatch in Fallback-Tests überschrieben.


def test_vedic_lahiri_vs_raman_kp() -> None:
    ti = convert_local_to_utc_and_jd(2000, 1, 1, 12, 0, "UTC")
    lahiri = calculate_vedic(ti["jd_ut"], ti["utc_iso"], 28.6139, 77.2090, ayanamsa="lahiri", ephe_path=BACKEND_EPHE_DIR)
    raman = calculate_vedic(ti["jd_ut"], ti["utc_iso"], 28.6139, 77.2090, ayanamsa="raman", ephe_path=BACKEND_EPHE_DIR)
    kp = calculate_vedic(ti["jd_ut"], ti["utc_iso"], 28.6139, 77.2090, ayanamsa="krishnamurti", ephe_path=BACKEND_EPHE_DIR)

    # Lahiri-Ayanamsa am 01.01.2000 ≈ 23.85°
    assert 23.80 < lahiri["ayanamsa"]["value"] < 23.92
    assert raman["ayanamsa"]["value"] != lahiri["ayanamsa"]["value"]
    assert kp["ayanamsa"]["value"] != lahiri["ayanamsa"]["value"]

    assert len(lahiri["grahas"]) == 9
    assert len(lahiri["bhavas"]) == 12
    rahu = next(g for g in lahiri["grahas"] if g["key"] == "rahu")
    ketu = next(g for g in lahiri["grahas"] if g["key"] == "ketu")
    diff = abs((ketu["longitude"] - rahu["longitude"]) % 360.0 - 180.0)
    assert diff < 1e-4


def test_vedic_nakshatras_and_navamsa() -> None:
    n0 = nakshatra_info(0.1)
    assert n0["index"] == 1 and n0["name"] == "Ashwini" and n0["pada"] == 1 and n0["lord"] == "ketu"

    n_mid = nakshatra_info(13.4)
    assert n_mid["index"] == 2 and n_mid["name"] == "Bharani" and n_mid["pada"] == 1 and n_mid["lord"] == "venus"

    n_end = nakshatra_info(359.9)
    assert n_end["index"] == 27 and n_end["name"] == "Revati" and n_end["pada"] == 4 and n_end["lord"] == "mercury"

    # Widder 0°–3°20' -> Navamsha Widder (0) -> Vargottama; Widder 3°20'–6°40' -> Navamsha Stier (1)
    assert navamsa_sign(1.0) == 0
    assert navamsa_sign(4.0) == 1
    # Krebs (90°..120°) letztes Navamsha -> Fische (11)
    assert navamsa_sign(119.5) == 11


def test_vedic_vimshottari_dasha() -> None:
    birth_utc = datetime(1990, 5, 14, 8, 30, tzinfo=timezone.utc)
    target_utc = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
    # 193.333333° = exakte Mitte von Swati (Nakshatra #15, 186.667°..200° -> Rahu 18 Jahre)
    dasha = calculate_vimshottari(moon_longitude=193.333333, birth_utc=birth_utc, target_utc=target_utc)

    assert len(dasha["mahadashas"]) == 9
    assert sum(m["years"] for m in dasha["mahadashas"]) == 120
    assert dasha["start_lord"] == "rahu"
    assert 8.5 < dasha["balance_at_birth_years"] < 9.5
    assert dasha["current_mahadasha"] is not None
    assert dasha["current_antardasha"] is not None
    for md in dasha["mahadashas"]:
        assert len(md["antardashas"]) == 9


def test_tibetan_phugpa_losar_and_anomalies() -> None:
    # Historisch bestätigte Phugpa-Losar-Daten
    assert jdn_to_date(losar_jdn(2024 + 127)) == date(2024, 2, 10)
    assert jdn_to_date(losar_jdn(2025 + 127)) == date(2025, 2, 28)
    assert jdn_to_date(losar_jdn(2026 + 127)) == date(2026, 2, 18)

    d_losar = tibetan_date_from_western(date(2024, 2, 10))
    assert d_losar["tib_year"] == 2151 and d_losar["month"] == 1 and d_losar["day"] == 1

    d_eve = tibetan_date_from_western(date(2024, 2, 9))
    assert d_eve["tib_year"] == 2150 and d_eve["month"] == 12 and d_eve["day"] == 30

    # Innerhalb eines 3-Jahres-Fensters müssen Phugpa-Schaltmonat, doppelter Tag und ausgelassener Tag vorkommen
    cur = date(2023, 1, 1)
    seen_leap_month = False
    seen_doubled_day = False
    seen_skipped_day = False
    for _ in range(1100):
        td = tibetan_date_from_western(cur)
        seen_leap_month |= td["is_leap_month"]
        seen_doubled_day |= td["is_doubled_day"]
        seen_skipped_day |= td["previous_day_skipped"]
        cur += timedelta(days=1)
    assert seen_leap_month and seen_doubled_day and seen_skipped_day


def test_tibetan_nagtsi_mewa_parkha_forces() -> None:
    male = calculate_tibetan(1984, 6, 15, gender="male", target_date="2026-11-29")
    female = calculate_tibetan(1984, 6, 15, gender="female", target_date="2026-11-29")

    assert male["nagtsi"]["birth_year"]["title"] == "Holz-Maus (männlich)"
    assert male["nagtsi"]["mewa"]["number"] == 7
    nums = sorted(c["number"] for row in male["nagtsi"]["mewa"]["square"] for c in row)
    assert nums == list(range(1, 10))

    # Geburts-Parkha (1984: Mewa 7 Dha vs. Frauen-Zahl 8 Gin) & Stichtag 2025 unterscheiden sich nach Geschlecht
    assert male["nagtsi"]["parkha"]["birth"]["name"] != female["nagtsi"]["parkha"]["birth"]["name"]
    male_2025 = calculate_tibetan(1984, 6, 15, gender="male", target_date="2025-06-15")
    female_2025 = calculate_tibetan(1984, 6, 15, gender="female", target_date="2025-06-15")
    assert male_2025["nagtsi"]["parkha"]["current_year"]["name"] != female_2025["nagtsi"]["parkha"]["current_year"]["name"]
    assert len(male["nagtsi"]["forces"]) == 5
    for f in male["nagtsi"]["forces"]:
        assert f["strength"] in (20, 50, 60, 75, 95)

    # Geburtsdatum Anfang Januar vor Losar zählt zum tibetischen Vorjahr
    pre_losar = calculate_tibetan(2024, 1, 15, gender="female", target_date="2026-11-29")
    assert pre_losar["nagtsi"]["born_before_losar"] is True
    assert pre_losar["nagtsi"]["birth_year"]["western_year"] == 2023


def test_api_vedic_and_interpret(monkeypatch) -> None:
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    with TestClient(app) as client:
        payload = {
            "name": "Jyotish Test",
            "day": 14,
            "month": 5,
            "year": 1990,
            "hour": 10,
            "minute": 30,
            "latitude": 52.52,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
            "ayanamsa": "lahiri",
            "target_date": "2026-11-29",
        }
        res = client.post("/api/vedic", json=payload)
        assert res.status_code == 200
        vd = res.json()["vedic"]
        assert len(vd["grahas"]) == 9
        assert "d1" in vd["charts"] and "d9" in vd["charts"]

        interp = client.post("/api/interpret", json={"module": "vedic", "chart_data": res.json()})
        assert interp.status_code == 200
        assert "Lagna" in interp.json()["ai_interpretation"]["summary_markdown"]

        bad = client.post("/api/vedic", json={**payload, "ayanamsa": "unbekannt"})
        assert bad.status_code == 422


def test_api_tibetan_and_interpret(monkeypatch) -> None:
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    with TestClient(app) as client:
        payload = {
            "name": "Tibet Test",
            "day": 15,
            "month": 6,
            "year": 1984,
            "hour": 12,
            "minute": 0,
            "latitude": 29.65,
            "longitude": 91.1,
            "timezone": "Asia/Shanghai",
            "gender": "female",
            "target_date": "2026-11-29",
        }
        res = client.post("/api/tibetan", json=payload)
        assert res.status_code == 200
        tb = res.json()["tibetan"]
        assert tb["nagtsi"]["birth_year"]["animal"]["name"] == "Maus"
        assert "target_day" in tb["kartsi"]

        interp = client.post("/api/interpret", json={"module": "tibetan", "chart_data": res.json()})
        assert interp.status_code == 200
        summary = interp.json()["ai_interpretation"]["summary_markdown"]
        assert "Mewa" in summary and "Kartsi" in summary

        bad = client.post("/api/tibetan", json={**payload, "target_date": "kein-datum"})
        assert bad.status_code == 422


def test_api_health_all_17_modules() -> None:
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        hdata = health.json()
        assert hdata["status"] == "ok"
        assert len(hdata["modules"]) == 17
        assert {"vedic", "tibetan"}.issubset(set(hdata["modules"]))
        assert all(sz > 1000 for sz in hdata["ephemeris_files"].values())
        assert all(sz > 1000 for sz in hdata["aux_ephemeris_files"].values())
        assert all(sz > 1000 for sz in hdata["data_files"].values())
