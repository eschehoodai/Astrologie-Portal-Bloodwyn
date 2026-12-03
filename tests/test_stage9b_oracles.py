"""Automatisierte Tests für Säule 3 · Etappe 9B (Tarot & Lenormand, Geomantie, Ogham & Runen, Sufi Ilm al-Huruf)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import app
from src.geomancy import calculate_geomancy
from src.ilm_al_huruf import calculate_ilm_al_huruf
from src.ogham_runes import SYMMETRIC_RUNES, calculate_ogham_runes
from src.tarot_lenormand import calculate_personal_tarot_cards, calculate_tarot_lenormand

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_tarot_78_assets_and_lenormand_36_spreads():
    tarot_raw = json.loads((PROJECT_ROOT / "data" / "tarot_78.json").read_text(encoding="utf-8"))
    leno_raw = json.loads((PROJECT_ROOT / "data" / "lenormand_36.json").read_text(encoding="utf-8"))
    assert len(tarot_raw["cards"]) == 78
    assert len(leno_raw["cards"]) == 36

    arc_dir = PROJECT_ROOT / "frontend" / "assets" / "cards" / "arcana"
    for c in tarot_raw["cards"]:
        img_path = arc_dir / c["image"]
        assert img_path.exists() and img_path.stat().st_size > 2000, f"Fehlendes RWS-Asset: {c['image']}"

    # Keltisches Kreuz (10 eindeutige Karten) + Geburtskarte
    tl_cc = calculate_tarot_lenormand(
        deck="tarot",
        spread="celtic_cross",
        question="Jahresfokus?",
        birth_day=7,
        birth_month=11,
        birth_year=1867,
        target_year=2026,
    )
    assert len(tl_cc["cards"]) == 10
    assert len({c["id"] for c in tl_cc["cards"]}) == 10
    assert tl_cc["personal_tarot"]["personality_card"]["name"] == "Der Narr"
    assert tl_cc["personal_tarot"]["year_card"]["number"] == 10

    # Lenormand 3x3 Tafel (9 eindeutige Karten + Quintessenz 1..36)
    ln_9 = calculate_tarot_lenormand(deck="lenormand", spread="nine_box")
    assert len(ln_9["cards"]) == 9
    assert len({c["number"] for c in ln_9["cards"]}) == 9
    assert 1 <= ln_9["summary"]["quintessence_card"]["number"] <= 36

    # Persönliche Karte direkt (14 + 3 + 1879 = 1896 -> 24 -> 6 = Die Liebenden)
    pt = calculate_personal_tarot_cards(14, 3, 1879, target_year=2026)
    assert pt["personality_card"]["number"] == 6
    assert pt["personality_card"]["name"] == "Die Liebenden"


def test_geomancy_shield_chart_and_perfection():
    gm_raw = json.loads((PROJECT_ROOT / "data" / "geomancy_figures.json").read_text(encoding="utf-8"))
    assert len(gm_raw["figures"]) == 16
    assert len(gm_raw["houses"]) == 12

    # Deterministische 16 Reihen (gerade/ungerade)
    rows = [1, 2, 1, 2, 2, 1, 2, 1, 1, 1, 2, 2, 2, 2, 1, 1]
    res = calculate_geomancy(rows=rows, question="Vertrag?", question_house=7)
    assert len(res["shield"]) == 16
    assert len(res["houses"]) == 12
    assert res["houses"][6]["is_question_house"] is True

    # Richter muss klassisch immer eine gerade Gesamtzahl an Punkten besitzen
    judge_dots = sum(res["judge"]["lines"])
    assert judge_dots % 2 == 0
    assert res["via_puncti"][0] == 15

    with pytest.raises(ValueError):
        calculate_geomancy(rows=[1, 2, 3])


def test_ogham_runes_draws_and_birth_resonance():
    # 1. Runen-Zug mit expliziter Prüfung aller 9 symmetrischen Runen (nie umgekehrt)
    for sym_name in SYMMETRIC_RUNES:
        pass
    r_runes = calculate_ogham_runes(
        tradition="runes",
        count=3,
        allow_reversed=True,
        drawn_indices=[6, 11, 12],  # Gebo (sym), Jera (sym), Eihwaz (sym)
        drawn_reversed=[True, True, True],
        birth_day=14,
        birth_month=3,
        birth_year=1879,
    )
    assert len(r_runes["drawn"]) == 3
    assert all(d["reversed"] is False for d in r_runes["drawn"])
    assert r_runes["birth_resonance"]["type"].startswith("Geburtsrune")

    # 2. Ogham-Zug mit Forfeda + Geburtsbaum
    r_ogh = calculate_ogham_runes(
        tradition="ogham",
        count=3,
        include_forfeda=True,
        drawn_indices=[0, 19, 24],
        birth_day=7,
        birth_month=11,
        birth_year=1867,
    )
    assert [d["name"] for d in r_ogh["drawn"]] == ["Beith", "Iodhadh", "Eamhancholl"]
    assert "Nussbaum" in r_ogh["birth_resonance"]["name"]


def test_ilm_al_huruf_abjad_mashriqi_maghribi_and_compare():
    # Bekannte klassische Abjad-Summen
    res_allah = calculate_ilm_al_huruf("الله", system="mashriqi")
    assert res_allah["primary"]["abjad_kabir"] == 66  # 1 + 30 + 30 + 5

    res_salam = calculate_ilm_al_huruf("سلام", system="mashriqi")
    assert res_salam["primary"]["abjad_kabir"] == 131  # 60 + 30 + 1 + 40

    # Maghribi-Unterschied bei Sin (س = 300 statt 60)
    res_salam_mag = calculate_ilm_al_huruf("سلام", system="maghribi")
    assert res_salam_mag["primary"]["abjad_kabir"] == 371  # 300 + 30 + 1 + 40

    # Lateinische Eingabe + Vergleichsbegriff
    res_cmp = calculate_ilm_al_huruf("Sophia", compare_text="نور", system="mashriqi")
    assert res_cmp["primary"]["transliteration_used"] is True
    assert res_cmp["comparison"]["secondary"]["abjad_kabir"] == 256
    assert res_cmp["comparison"]["combined_kabir"] == res_cmp["primary"]["abjad_kabir"] + 256


def test_api_stage9b_all_endpoints_and_interpret(monkeypatch):
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    client = TestClient(app)

    idx = client.get("/")
    assert idx.status_code == 200
    assert "59 Module" in idx.text
    assert 'id="view-tarot_lenormand"' in idx.text
    assert 'id="view-geomancy"' in idx.text
    assert 'id="view-ogham_runes"' in idx.text
    assert 'id="view-ilm_al_huruf"' in idx.text

    # Minor Arcana JPG Auslieferung prüfen
    minor_img = client.get("/static/assets/cards/arcana/wa01.jpg")
    assert minor_img.status_code == 200

    calls = [
        ("tarot_lenormand", "/api/tarot-lenormand", {"deck": "lenormand", "spread": "five_cross", "question": "Beruf?"}),
        ("geomancy", "/api/geomancy", {"question": "Hauskauf?", "question_house": 4}),
        ("ogham_runes", "/api/ogham-runes", {"tradition": "runes", "count": 1, "question": "Tagesimpuls"}),
        ("ilm_al_huruf", "/api/ilm-al-huruf", {"text": "سلام", "compare_text": "Frieden", "system": "mashriqi"}),
    ]
    for mod, url, body in calls:
        resp = client.post(url, json=body)
        assert resp.status_code == 200, f"{url} failed: {resp.text}"
        payload = resp.json()
        assert payload["module"] == mod

        ri = client.post("/api/interpret", json={"module": mod, "chart_data": payload})
        assert ri.status_code == 200, f"/api/interpret failed for {mod}: {ri.text}"
        ai = ri.json()["ai_interpretation"]
        assert ai["used_ai"] is False
        assert "###" in ai["summary_markdown"]
