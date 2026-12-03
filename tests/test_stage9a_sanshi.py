"""Automatisierte Tests für Säule 3 · Etappe 9A (Qi Men Dun Jia, Da Liu Ren, I Ging)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from src.daliuren import calculate_daliuren
from src.geocoding import convert_local_to_utc_and_jd
from src.iching import calculate_iching
from src.qimen import OUTER_RING, calculate_qimen

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_qimen_yang_and_yin_dun_structure():
    # Winter (Januar -> Yang Dun)
    t_win = convert_local_to_utc_and_jd(2026, 1, 15, 10, 30, "Europe/Berlin")
    qm_win = calculate_qimen(t_win["utc_iso"], t_win["jd_ut"], 13.405, question="Jahresstart?", topic="karriere")
    assert qm_win["is_yang_dun"] is True
    assert 1 <= qm_win["ju_number"] <= 9
    assert len(qm_win["palaces"]) == 9

    # Sommer nach Sommersonnenwende (Juni 21, 14:30 Berlin -> Yin Dun Ju 9/3/6)
    t_sum = convert_local_to_utc_and_jd(2026, 6, 21, 14, 30, "Europe/Berlin")
    qm_sum = calculate_qimen(t_sum["utc_iso"], t_sum["jd_ut"], 13.405, question="Sommer-Strategie?", topic="finanzen")
    assert qm_sum["is_yang_dun"] is False
    assert qm_sum["ju_number"] in (9, 3, 6)

    # Alle 8 äußeren Paläste haben eindeutige Türen, Sterne & Gottheiten
    doors = [qm_sum["palaces"][str(p)]["door"]["chinese"] for p in OUTER_RING]
    stars = [qm_sum["palaces"][str(p)]["star"]["chinese"] for p in OUTER_RING]
    deities = [qm_sum["palaces"][str(p)]["deity"]["chinese"] for p in OUTER_RING]
    assert len(set(doors)) == 8
    assert len(set(stars)) == 8
    assert len(set(deities)) == 8
    assert sum(1 for p in OUTER_RING if qm_sum["palaces"][str(p)]["has_tian_qin"]) == 1
    assert len(qm_sum["best_directions"]) == 3


def test_daliuren_plate_lessons_and_transmissions():
    # Mehrere Termine über das Jahr prüfen (verschiedene Yue Jiang & Zong Men)
    dates = [
        (2026, 1, 10, 9, 15),
        (2026, 4, 2, 15, 45),
        (2026, 6, 21, 14, 30),  # Fu Yin Fall
        (2026, 10, 18, 22, 10),  # Nacht-Gui-Ren
    ]
    seen_yue_jiang = set()
    for y, m, d, h, mi in dates:
        ti = convert_local_to_utc_and_jd(y, m, d, h, mi, "Europe/Berlin")
        res = calculate_daliuren(ti["utc_iso"], ti["jd_ut"], 52.52, 13.405, question="Verlauf prüfen?")
        seen_yue_jiang.add(res["yue_jiang"]["branch"])
        assert len(res["plate"]) == 12
        assert len({p["heaven"] for p in res["plate"]}) == 12
        assert len({p["general"]["chinese"] for p in res["plate"]}) == 12
        assert len(res["lessons"]) == 4
        assert len(res["transmissions"]) == 3
        assert res["zong_men"]["key"] in (
            "zei_ke", "bi_yong", "she_hai", "yao_ke", "mao_xing", "bie_ze", "ba_zhuan", "fu_yin", "fan_yin"
        )
    assert len(seen_yue_jiang) == 4


def test_iching_64_hexagrams_and_transformations():
    raw = json.loads((PROJECT_ROOT / "data" / "iching_hexagrams.json").read_text(encoding="utf-8"))
    assert len(raw["hexagrams"]) == 64
    assert len({h["binary"] for h in raw["hexagrams"]}) == 64

    # 1. Stabiles Hexagramm #1 (Qian: 6× Junges Yang = 7)
    res_qian = calculate_iching(method="manual", lines=[7, 7, 7, 7, 7, 7], question="Kraft?")
    assert res_qian["primary_hexagram"]["number"] == 1
    assert res_qian["has_changes"] is False
    assert res_qian["relating_hexagram"] is None
    assert res_qian["nuclear_hexagram"]["number"] == 1

    # 2. Vollständige Wandlung #1 (6× Altes Yang = 9) -> #2 (Kun)
    res_flip = calculate_iching(method="manual", lines=[9, 9, 9, 9, 9, 9], question="Umbruch?")
    assert res_flip["primary_hexagram"]["number"] == 1
    assert res_flip["relating_hexagram"]["number"] == 2
    assert len(res_flip["changing_lines"]) == 6

    # 3. Zufällige Münz- & Schafgarben-Ziehungen
    for m in ("coins", "yarrow"):
        res_rnd = calculate_iching(method=m, question="Impuls")
        assert 1 <= res_rnd["primary_hexagram"]["number"] <= 64
        assert len(res_rnd["lines"]) == 6

    # 4. Ungültige Linienzahl -> ValueError
    with pytest.raises(ValueError):
        calculate_iching(method="manual", lines=[7, 7, 7])


def test_api_stage9a_endpoints_interpret_and_assets(monkeypatch):
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    client = TestClient(app)

    # Frontend Assets & Workspace 4
    idx = client.get("/")
    assert idx.status_code == 200
    assert 'data-workspace="oracles"' in idx.text
    assert "/static/oracles.js" in idx.text

    js = client.get("/static/oracles.js")
    assert js.status_code == 200
    assert "PortalOracles" in js.text

    # 1. Qi Men (auch ohne Datum -> nutzt Jetzt-Zeit)
    r_qm = client.post("/api/qimen", json={"topic": "verhandlung", "question": "Gutes Timing?"})
    assert r_qm.status_code == 200
    qm_payload = r_qm.json()
    assert qm_payload["module"] == "qimen"
    assert len(qm_payload["qimen"]["palaces"]) == 9

    # 2. Da Liu Ren
    r_dlr = client.post(
        "/api/daliuren",
        json={"year": 2026, "month": 5, "day": 12, "hour": 11, "minute": 20, "question": "Vertrag?"},
    )
    assert r_dlr.status_code == 200
    dlr_payload = r_dlr.json()
    assert dlr_payload["module"] == "daliuren"
    assert len(dlr_payload["daliuren"]["transmissions"]) == 3

    # 3. I Ging
    r_ic = client.post("/api/iching", json={"method": "yarrow", "question": "Was wandelt sich?"})
    assert r_ic.status_code == 200
    ic_payload = r_ic.json()
    assert ic_payload["module"] == "iching"
    assert 1 <= ic_payload["iching"]["primary_hexagram"]["number"] <= 64

    # 4. Deterministische Fallback-Deutung für alle 3 Module
    for mod, payload in [("qimen", qm_payload), ("daliuren", dlr_payload), ("iching", ic_payload)]:
        ri = client.post("/api/interpret", json={"module": mod, "chart_data": payload})
        assert ri.status_code == 200, f"interpret failed for {mod}: {ri.text}"
        ai = ri.json()["ai_interpretation"]
        assert ai["used_ai"] is False
        assert "###" in ai["summary_markdown"]
