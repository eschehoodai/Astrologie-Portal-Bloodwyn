from __future__ import annotations

from src.australian_emu import calculate_australian_emu
from src.babylonian import calculate_babylonian
from src.native_wheel import calculate_native_wheel
from src.nordic_runes import calculate_nordic_runes
from src.slavic_wheel import calculate_slavic_wheel
from src.zoroastrian import calculate_zoroastrian


def test_australian_emu_seasons_and_phases() -> None:
    jun = calculate_australian_emu(15, 6, 2024)
    dec = calculate_australian_emu(25, 12, 2024)
    assert len(jun["all_phases"]) == 6
    assert "Makuru" in jun["current_phase"]["noongar_season"]
    assert "Birak" in dec["current_phase"]["noongar_season"]


def test_native_wheel_solstices_and_polarity() -> None:
    dec = calculate_native_wheel(25, 12, 2024)
    jun = calculate_native_wheel(25, 6, 2024)
    assert dec["moon_totem"]["totem"] == "Schneegans"
    assert dec["opposite_totem"]["totem"] == "Specht"
    assert jun["moon_totem"]["totem"] == "Specht"
    assert len(dec["all_moons"]) == 12


def test_babylonian_mulapin_sidereal_kugler() -> None:
    bb = calculate_babylonian(1990, 6, 15, 12, 0, 52.52, 13.405, "Europe/Berlin")
    assert len(bb["all_constellations"]) == 17
    assert bb["sun_constellation"]["name"] in {c["name"] for c in bb["all_constellations"]}
    assert bb["moon_constellation"]["name"] in {c["name"] for c in bb["all_constellations"]}
    assert len(bb["planets"]) == 7
    assert bb["lunar_omen"]["phase"]


def test_zoroastrian_nowruz_jashan_and_gatha() -> None:
    mar21 = calculate_zoroastrian(21, 3, 2024)
    assert mar21["is_gatha"] is False
    assert mar21["mah"]["name"] == "Farvardin"

    # 19. Farvardin = Farvardigan (Jashan)
    jashan = calculate_zoroastrian(7, 4, 2024)
    assert jashan["is_gatha"] is False
    assert jashan["roz"]["day"] == 19
    assert jashan["is_jashan"] is True

    # Gatha-Tage vor Nowruz
    gatha = calculate_zoroastrian(17, 3, 2024)
    assert gatha["is_gatha"] is True
    assert gatha["gatha"] is not None


def test_nordic_runes_24_futhark_and_hour_rune() -> None:
    nr = calculate_nordic_runes(1, 7, 2024, hour=14, minute=0, timezone_name="Europe/Berlin")
    assert len(nr["all_runes"]) == 24
    assert nr["birth_rune"]["name"] == "Fehu"
    assert nr["birth_rune"]["glyph"] == "ᚠ"
    assert nr["hour_rune"] is not None
    assert nr["hour_rune"]["index"] == 14


def test_slavic_wheel_solstices() -> None:
    dec = calculate_slavic_wheel(22, 12, 2024)
    jun = calculate_slavic_wheel(22, 6, 2024)
    assert len(dec["all_months"]) == 12
    assert dec["festival"]["key"] == "koliada"
    assert jun["festival"]["key"] == "kupala"
    assert dec["slavic_month"]["deity"] == "Swarog"
    assert jun["slavic_month"]["deity"] == "Perun"
