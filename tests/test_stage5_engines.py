from __future__ import annotations

from src.ethiopian import calculate_ethiopian
from src.inca_anden import calculate_inca_anden
from src.javanese_weton import calculate_javanese_weton
from src.korean_tojeong import calculate_korean_tojeong
from src.malagasy import calculate_malagasy
from src.maori import calculate_maori
from src.thai_thaksa import calculate_thai_thaksa
from src.west_african import calculate_west_african


def test_ethiopian_calendar_leap_and_new_year() -> None:
    pag = calculate_ethiopian(11, 9, 2023, name="Abebe")
    ny16 = calculate_ethiopian(12, 9, 2023)
    ny17 = calculate_ethiopian(11, 9, 2024)

    assert pag["ethiopian_date"]["year"] == 2015
    assert pag["ethiopian_date"]["month_name"] == "Pagume"
    assert pag["ethiopian_date"]["day"] == 6
    assert pag["ethiopian_date"]["is_pagume"] is True
    assert pag["name_resonance"]["has_name"] is True

    assert ny16["ethiopian_date"]["display"] == "1. Meskerem 2016"
    assert ny17["ethiopian_date"]["display"] == "1. Meskerem 2017"


def test_malagasy_vintana_and_sikidy() -> None:
    mg = calculate_malagasy(1990, 6, 15, 12, 0, -18.8792, 47.5079, "Indian/Antananarivo")
    assert len(mg["all_vintana"]) == 12
    assert mg["lunar_vintana"]["name"] in {v["name"] for v in mg["all_vintana"]}
    assert len(mg["sikidy_tableau"]) == 16
    for col in mg["sikidy_tableau"]:
        assert len(col["bits"]) == 4
        assert all(b in (0, 1) for b in col["bits"])


def test_west_african_akan_and_ifa() -> None:
    # 15.06.1990 war ein Freitag
    fri_f = calculate_west_african(15, 6, 1990, gender="weiblich")
    fri_m = calculate_west_african(15, 6, 1990, gender="männlich")
    assert fri_f["akan"]["soul_name"] == "Afua"
    assert fri_m["akan"]["soul_name"] == "Kofi"

    # 16.06.1990 war ein Samstag
    sat_f = calculate_west_african(16, 6, 1990, gender="weiblich")
    sat_m = calculate_west_african(16, 6, 1990, gender="männlich")
    assert sat_f["akan"]["soul_name"] == "Ama"
    assert sat_m["akan"]["soul_name"] == "Kwame"
    assert 1 <= sat_f["ifa"]["odu_number"] <= 256


def test_maori_maramataka_phases() -> None:
    # Neumond 2024-02-09 22:59 UTC = 2024-02-10 11:59 NZDT
    before_nm = calculate_maori(2024, 2, 10, 0, 5, -41.2865, 174.7762, "Pacific/Auckland", target_date="2024-02-24")
    after_nm = calculate_maori(2024, 2, 10, 13, 0, -41.2865, 174.7762, "Pacific/Auckland", target_date="2024-02-24")
    assert before_nm["birth_night"]["name"] == "Mutuwhenua"
    assert after_nm["birth_night"]["name"] == "Whiro"
    assert after_nm["target_night"]["name"] in ("Turu", "Rākaunui")
    assert len(after_nm["all_nights"]) == 30


def test_korean_tojeong_bounds_and_determinism() -> None:
    kr1 = calculate_korean_tojeong(15, 6, 1990, target_year=2026)
    kr2 = calculate_korean_tojeong(15, 6, 1990, target_year=2026)
    assert kr1["code"] == kr2["code"]
    assert 1 <= kr1["sang_gwae"]["digit"] <= 8
    assert 1 <= kr1["jung_gwae"]["digit"] <= 6
    assert 1 <= kr1["ha_gwae"]["digit"] <= 3
    assert len(kr1["monthly_outlook"]) == 12


def test_thai_maha_thaksa_sunday_and_wednesday_night() -> None:
    # 17.06.1990 = Sonntag
    sun = calculate_thai_thaksa(17, 6, 1990, hour=12, minute=0, target_date="2026-06-01")
    assert sun["birth_planet"]["name"] == "Sonne"
    assert sun["lucky_si"]["name"] == "Merkur"
    assert sun["caution_kalakini"]["name"] == "Venus"

    # 15.08.1990 = Mittwoch 21:00 -> Rahu
    wed_night = calculate_thai_thaksa(15, 8, 1990, hour=21, minute=0, target_date="2026-06-01")
    assert wed_night["wednesday_night_rahu"] is True
    assert wed_night["birth_planet"]["key"] == "rahu"


def test_javanese_weton_rabu_kliwon_sync() -> None:
    jw = calculate_javanese_weton(28, 2, 2024, target_date="2024-04-03")
    assert jw["birth"]["saptawara"]["name"] == "Rabu"
    assert jw["birth"]["pasaran"]["name"] == "Kliwon"
    assert jw["birth"]["neptu"] == 15
    assert jw["selapan"]["days_until_next_selapan"] == 0


def test_inca_anden_solstices() -> None:
    jun = calculate_inca_anden(21, 6, 2024)
    dec = calculate_inca_anden(21, 12, 2024)
    assert jun["festival"]["name"] == "Inti Raymi"
    assert dec["festival"]["name"] == "Capac Raymi"
    assert len(jun["all_constellations"]) == 7
