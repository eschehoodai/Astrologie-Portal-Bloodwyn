"""Automatisierte Rechen-, Benchmark-, Asset- & API-Tests für Säule 2 (Zahlen & Symbole · 6 Module)."""

from __future__ import annotations

from pathlib import Path

import swisseph as swe
from fastapi.testclient import TestClient

from backend.app import app
from src.cards_of_destiny import (
    calculate_cards_of_destiny,
    get_quadrated_spread,
    quadrate_once,
    solar_card_value,
)
from src.destiny_matrix import calculate_destiny_matrix, reduce22
from src.dreamspell import calculate_dreamspell
from src.gene_keys import calculate_gene_keys, load_gene_keys_data
from src.human_design import calculate_human_design
from src.numerology import calculate_numerology, normalize_name
from src.shem_angels import calculate_shem_angels, load_shem_data

client = TestClient(app)
ASSETS_CARDS_DIR = Path(__file__).resolve().parent.parent / "frontend" / "assets" / "cards"


# ---------------------------------------------------------------------------
# 1. Heruntergeladene echte Karten-Assets (54 Spielkarten SVG + 22 Arkana JPG)
# ---------------------------------------------------------------------------
def test_downloaded_card_assets_exist_and_serve():
    playing = list((ASSETS_CARDS_DIR / "playing").glob("*.svg"))
    major_arcana = list((ASSETS_CARDS_DIR / "arcana").glob("ar*.jpg"))
    all_arcana = list((ASSETS_CARDS_DIR / "arcana").glob("*.jpg"))
    assert len(playing) == 54
    assert len(major_arcana) == 22
    assert len(all_arcana) == 78

    r_play = client.get("/static/assets/cards/playing/ace_of_hearts.svg")
    assert r_play.status_code == 200 and "<svg" in r_play.text.lower()
    r_arc = client.get("/static/assets/cards/arcana/ar00.jpg")
    assert r_arc.status_code == 200 and len(r_arc.content) > 10_000


# ---------------------------------------------------------------------------
# 2. Gene Keys Benchmarks
# ---------------------------------------------------------------------------
def test_gene_keys_matches_human_design_and_has_64_keys():
    data = load_gene_keys_data()
    assert len(data["keys"]) == 64

    jd = swe.julday(1990, 6, 15, 10.5)
    gk = calculate_gene_keys(jd)
    hd = calculate_human_design(jd)

    hd_psun = next(p for p in hd["personality"] if p["key"] == "sun")
    hd_pearth = next(p for p in hd["personality"] if p["key"] == "earth")
    assert gk["spheres_by_id"]["life_work"]["key"] == hd_psun["gate"]
    assert gk["spheres_by_id"]["life_work"]["line"] == hd_psun["line"]
    assert gk["spheres_by_id"]["evolution"]["key"] == hd_pearth["gate"]
    # Programmierpartner der Sonne ist exakt die gegenüberliegende Erde!
    assert gk["spheres_by_id"]["life_work"]["partner_key"] == gk["spheres_by_id"]["evolution"]["key"]


# ---------------------------------------------------------------------------
# 3. Destiny Matrix Benchmarks
# ---------------------------------------------------------------------------
def test_destiny_matrix_reduce22_and_octagram_bounds():
    assert reduce22(22) == 22
    assert reduce22(23) == 5
    assert reduce22(29) == 11
    assert reduce22(0) == 22

    dm = calculate_destiny_matrix(29, 11, 1988)
    for k, val in dm["nodes"].items():
        assert 1 <= val <= 22, f"Node {k}={val} outside 1..22"
    assert dm["nodes"]["A"] == 11
    assert dm["nodes"]["B"] == 11
    assert len(dm["chakras"]) == 7
    assert len(dm["key_cards"]) == 7
    for c in dm["key_cards"]:
        assert c["image_url"].startswith("/static/assets/cards/arcana/ar")


# ---------------------------------------------------------------------------
# 4. Numerologie Benchmarks
# ---------------------------------------------------------------------------
def test_numerology_master_numbers_umlauts_and_matrix():
    assert normalize_name("Müller-Schön Weiß", "expand") == "MUELLERSCHOEN WEISS"
    assert normalize_name("Müller-Schön Weiß", "simple") == "MULLERSCHON WEIS"

    # 29.11.1980 -> Tag 11 + Monat 11 + Jahr (1+9+8+0=18->9) = 31 -> 4; Tag ist Meisterzahl 11
    nu = calculate_numerology(29, 11, 1980, full_name="Anna Müller", target_year=2026, umlaut_mode="expand")
    assert nu["birthday_number"]["value"] == 11
    assert nu["birthday_number"]["is_master"] is True
    assert len(nu["pinnacles"]) == 4
    assert sum(c["count"] for c in nu["birth_matrix"]) == 7  # 2,9,1,1,1,9,8 (0 wird nicht gezählt)
    assert nu["name_analysis"]["normalized_name"] == "ANNA MUELLER"
    assert nu["name_analysis"]["chaldean"]["compound"] > 0


# ---------------------------------------------------------------------------
# 5. Cards of Destiny (Authentische Olney-Richmond-Quadration) Benchmarks
# ---------------------------------------------------------------------------
def test_cards_of_destiny_solar_anchors_and_richmond_quadration():
    assert solar_card_value(1, 1) == 52   # 1. Jan = K♠
    assert solar_card_value(12, 30) == 1  # 30. Dez = A♥
    assert solar_card_value(12, 31) == 0  # 31. Dez = Joker

    # Authentische Quadration: bijektiv, fixiert exakt J♥(11), 8♣(21), K♠(52), Ordnung 90!
    life = quadrate_once(list(range(1, 53)))
    assert sorted(life) == list(range(1, 53))
    fixed = [c for idx, c in enumerate(life, 1) if c == idx]
    assert fixed == [11, 21, 52]
    assert get_quadrated_spread(0) == list(range(1, 53))

    cd = calculate_cards_of_destiny(15, 6, 1990, target_year=2026)
    assert len(cd["life_path"]) == 7
    assert len(cd["yearly_periods"]) == 7
    assert cd["birth_card"]["image_url"].startswith("/static/assets/cards/playing/")

    # Joker-Sonderfall (31. Dezember)
    cd_joker = calculate_cards_of_destiny(31, 12, 1995, target_year=2026)
    assert cd_joker["birth_card"]["code"] == "JK"
    assert cd_joker["birth_card"]["image_url"].endswith("red_joker.svg")


# ---------------------------------------------------------------------------
# 6. Shem HaMephorash (72 Engel) Benchmarks
# ---------------------------------------------------------------------------
def test_shem_72_angels_coverage_and_time_slots():
    data = load_shem_data()
    assert len(data["angels"]) == 72
    assert len(data["choirs"]) == 9

    # Frühlingspunkt (21. März mittags -> ~0° Widder -> #1 Vehuiah); 00:05 Uhr -> Geistesengel #1 Vehuiah
    sh_start = calculate_shem_angels(21, 3, 2000, hour=0, minute=5, timezone_name="UTC")
    assert sh_start["guardian_angel"]["number"] == 1
    assert sh_start["guardian_angel"]["name"] == "Vehuiah"
    assert sh_start["intellect_angel"]["number"] == 1

    # 23:55 Uhr -> letztes 20-Minuten-Fenster -> #72 Mumiah
    sh_end = calculate_shem_angels(19, 3, 2000, hour=23, minute=55, timezone_name="UTC")
    assert sh_end["intellect_angel"]["number"] == 72
    assert sh_end["intellect_angel"]["name"] == "Mumiah"


# ---------------------------------------------------------------------------
# 7. Dreamspell Benchmarks
# ---------------------------------------------------------------------------
def test_dreamspell_epochs_hunab_ku_and_day_out_of_time():
    # Bekannte Dreamspell-Jahresträger:
    assert calculate_dreamspell(26, 7, 1987)["signature"]["kin"] == 34   # Weißer Galaktischer Magier
    assert calculate_dreamspell(26, 7, 2013)["signature"]["kin"] == 164  # Gelber Galaktischer Samen
    assert calculate_dreamspell(26, 7, 2024)["signature"]["kin"] == 19   # Blauer Rhythmischer Sturm
    assert calculate_dreamspell(26, 7, 2025)["signature"]["kin"] == 124  # Gelber Resonanter Samen

    # 25. Juli = Tag außerhalb der Zeit
    dot = calculate_dreamspell(25, 7, 2025)
    assert dot["is_day_out_of_time"] is True

    # 29. Februar = 0.0 Hunab Ku (kein Kin-Vorschub am 1. März gegenüber 28. Februar + 1)
    d28 = calculate_dreamspell(28, 2, 2024)
    d29 = calculate_dreamspell(29, 2, 2024)
    d01 = calculate_dreamspell(1, 3, 2024)
    assert d29["is_hunab_ku"] is True
    assert d01["signature"]["kin"] == (d28["signature"]["kin"] % 260) + 1


# ---------------------------------------------------------------------------
# 8. API End-to-End & Offline-KI-Fallback für alle 6 Säule-2-Module
# ---------------------------------------------------------------------------
BASE_BIRTH = {
    "name": "Maria Müller",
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


def test_api_stage8_all_six_endpoints_and_interpret(monkeypatch):
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)

    cases = [
        ("gene_keys", "/api/gene-keys", BASE_BIRTH, "gene_keys"),
        ("destiny_matrix", "/api/destiny-matrix", {"name": "Maria", "day": 15, "month": 6, "year": 1990}, "destiny_matrix"),
        ("numerology", "/api/numerology", {"name": "Maria Müller", "day": 15, "month": 6, "year": 1990, "target_year": 2026, "umlaut_mode": "expand"}, "numerology"),
        ("cards_of_destiny", "/api/cards-of-destiny", {"name": "Maria", "day": 15, "month": 6, "year": 1990, "target_year": 2026}, "cards_of_destiny"),
        ("shem_angels", "/api/shem-angels", {"name": "Maria", "day": 15, "month": 6, "year": 1990, "hour": 12, "minute": 30, "timezone": "Europe/Berlin"}, "shem_angels"),
        ("dreamspell", "/api/dreamspell", {"name": "Maria", "day": 15, "month": 6, "year": 1990}, "dreamspell"),
    ]
    for mod, url, body, key in cases:
        r = client.post(url, json=body)
        assert r.status_code == 200, f"{url} failed: {r.text}"
        data = r.json()
        assert key in data
        ri = client.post("/api/interpret", json={"module": mod, "chart_data": data})
        assert ri.status_code == 200, f"/api/interpret {mod} failed: {ri.text}"
        assert "###" in ri.json()["ai_interpretation"]["summary_markdown"]
