from __future__ import annotations

from datetime import date

from src.aztec import calculate_aztec
from src.kabbalah import calculate_kabbalah
from src.mahabote import calculate_mahabote
from src.maya import calculate_maya
from src.nine_star_ki import calculate_nine_star_ki
from src.pawukon import calculate_pawukon
from src.persian_arabic import calculate_persian_arabic
from src.ziwei import calculate_ziwei


def test_nine_star_ki_li_chun_boundary() -> None:
    before = calculate_nine_star_ki(1990, 2, 3, 12, 0, 52.52, 13.405, "Europe/Berlin", target_date="2026-06-01")
    after = calculate_nine_star_ki(1990, 2, 5, 12, 0, 52.52, 13.405, "Europe/Berlin", target_date="2026-06-01")
    assert before["born_before_lichun"] is True
    assert before["solar_year"] == 1989
    assert before["principal"]["number"] == 2

    assert after["born_before_lichun"] is False
    assert after["solar_year"] == 1990
    assert after["principal"]["number"] == 1

    y2000 = calculate_nine_star_ki(2000, 6, 15, 12, 0, 52.52, 13.405, "Europe/Berlin", target_date="2026-06-01")
    assert y2000["principal"]["number"] == 9
    assert len(y2000["loshu_matrix"]) == 3


def test_aztec_tonalpohualli_and_maya_sync() -> None:
    az = calculate_aztec(15, 6, 1990, 12, 0, 52.52, 13.405, "Europe/Berlin")
    my = calculate_maya(15, 6, 1990, 12, 0, 52.52, 13.405, "Europe/Berlin")

    assert az["tonalpohualli"]["number"] == my["tzolkin"]["tone"]
    assert az["tonalpohualli"]["sign"]["index"] == my["tzolkin"]["sign_index"]
    assert az["tonalpohualli"]["day_in_cycle"] == my["tzolkin"]["kin"]
    assert len(az["trecena"]["days"]) == 13
    assert az["companions"]["night_lord"]["name"]
    assert az["xiuhpohualli"]["month"]


def test_mahabote_wednesday_split_and_thingyan() -> None:
    wed_am = calculate_mahabote(15, 8, 1990, hour=9, minute=0, target_date="2026-06-01")
    wed_pm = calculate_mahabote(15, 8, 1990, hour=15, minute=0, target_date="2026-06-01")
    assert wed_am["wednesday_split_applied"] is True
    assert wed_am["animal_key"] == "wednesday_am"
    assert wed_am["animal"]["planet"] == "Merkur"
    assert wed_pm["animal_key"] == "wednesday_pm"
    assert "Rahu" in wed_pm["animal"]["planet"]

    before_ny = calculate_mahabote(14, 4, 1990)
    after_ny = calculate_mahabote(18, 4, 1990)
    assert before_ny["born_before_thingyan"] is True
    assert before_ny["myanmar_year"] == 1990 - 639
    assert after_ny["born_before_thingyan"] is False
    assert after_ny["myanmar_year"] == 1990 - 638
    assert len({h["key"] for h in after_ny["houses"]}) == 7
    assert sum(1 for h in after_ny["houses"] if h["is_birth_house"]) == 1


def test_pawukon_galungan_reference() -> None:
    for g_date in ((28, 2, 2024), (25, 9, 2024)):
        res = calculate_pawukon(*g_date, target_date="2026-06-01")
        b = res["birth"]
        assert b["wuku"]["name"] == "Dungulan"
        assert b["saptawara"]["name"] == "Buda"
        assert b["pancawara"]["name"] == "Kliwon"
        assert b["is_galungan"] is True
        assert len(b["wewaran"]) == 10
        assert b["urip_sum"] == 15


def test_ziwei_twelve_palaces_and_stars() -> None:
    zw = calculate_ziwei(1990, 6, 15, 12, 0, 52.52, 13.405, "Europe/Berlin", gender="weiblich", target_year=2026)
    assert len(zw["palaces"]) == 12
    assert sum(1 for p in zw["palaces"] if p["is_soul_palace"]) == 1
    assert sum(1 for p in zw["palaces"] if p["is_body_palace"]) == 1
    total_major = sum(len(p["major_stars"]) for p in zw["palaces"])
    assert total_major == 14
    for p in zw["palaces"]:
        assert not p["name"].endswith("Palace")
        assert len(p["surrounded_keys"]) == 4


def test_kabbalah_sunset_rollover() -> None:
    day_birth = calculate_kabbalah(1990, 6, 15, 12, 0, 52.52, 13.405, "Europe/Berlin")
    night_birth = calculate_kabbalah(1990, 6, 15, 22, 30, 52.52, 13.405, "Europe/Berlin")

    assert day_birth["sunset_check"]["after_sunset"] is False
    assert night_birth["sunset_check"]["after_sunset"] is True
    assert night_birth["hebrew_date"]["day"] == day_birth["hebrew_date"]["day"] + 1
    assert len(day_birth["sephiroth"]) == 10
    assert len(day_birth["pillars"]) == 3
    assert len(day_birth["worlds"]) == 4


def test_persian_arabic_firdaria_and_almuten() -> None:
    day_pa = calculate_persian_arabic(1990, 6, 15, 12, 0, 52.52, 13.405, "Europe/Berlin", target_date="2026-06-01")
    night_pa = calculate_persian_arabic(1990, 6, 15, 2, 0, 52.52, 13.405, "Europe/Berlin", target_date="2026-06-01")

    assert day_pa["is_day_chart"] is True
    assert day_pa["firdaria"]["periods"][0]["key"] == "sun"
    assert sum(p["duration_years"] for p in day_pa["firdaria"]["periods"]) == 75

    assert night_pa["is_day_chart"] is False
    assert night_pa["firdaria"]["periods"][0]["key"] == "moon"
    assert sum(p["duration_years"] for p in night_pa["firdaria"]["periods"]) == 75

    # Pränatale Syzygie liegt streng vor Geburtszeitpunkt
    assert day_pa["prenatal_syzygy"]["type"] in ("Neumond", "Vollmond")
    assert len(day_pa["hermetic_lots"]) == 7

    day_fortuna = next(l for l in day_pa["hermetic_lots"] if l["key"] == "fortuna")
    night_fortuna = next(l for l in night_pa["hermetic_lots"] if l["key"] == "fortuna")
    assert day_fortuna["formula"] != night_fortuna["formula"]

    matrix = day_pa["almuten_figuris"]["matrix"]
    assert len(matrix) == 7
    assert day_pa["almuten_figuris"]["winner"]["total"] == max(r["total"] for r in matrix)
