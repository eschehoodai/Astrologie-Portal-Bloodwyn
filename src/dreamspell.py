"""Säule 2 Engine: Dreamspell / 13-Monde-Synchronometer (José Argüelles · Kin 1–260 & 5er-Orakel)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DREAMSPELL_PATH = Path(__file__).resolve().parent.parent / "data" / "dreamspell_data.json"
_DR_CACHE: dict[str, Any] | None = None

# Monatstage in einem Nicht-Schaltjahr (Dreamspell ignoriert den 29. Februar = 0.0 Hunab Ku)
_NON_LEAP_MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
# Epoche: 26. Juli 1987 = Kin 34 (Weißer Galaktischer Magier)
_ANCHOR_YEAR = 1987
_ANCHOR_KIN_JULY26 = 34


def load_dreamspell_data() -> dict[str, Any]:
    global _DR_CACHE
    if _DR_CACHE is None:
        _DR_CACHE = json.loads(DREAMSPELL_PATH.read_text(encoding="utf-8"))
    return _DR_CACHE


def _day_of_non_leap_year(month: int, day: int) -> int:
    """0-basierter Tag im 365-Tage-Jahr (1. Jan = 0, 26. Jul = 206, 31. Dez = 364)."""
    return sum(_NON_LEAP_MONTH_DAYS[: month - 1]) + (day - 1)


def _dreamspell_day_offset_from_july26(month: int, day: int) -> tuple[int, int]:
    """Gibt (dreamspell_year_offset, day_index_0_to_364) ab 26. Juli zurück."""
    doy = _day_of_non_leap_year(month, day)
    july26_doy = _day_of_non_leap_year(7, 26)  # 206
    if doy >= july26_doy:
        return 0, doy - july26_doy
    return -1, (365 - july26_doy) + doy


def _kin_components(kin: int, data: dict[str, Any]) -> dict[str, Any]:
    k = ((int(kin) - 1) % 260) + 1
    tone_num = ((k - 1) % 13) + 1
    seal_num = ((k - 1) % 20) + 1
    tone = data["tones"][tone_num - 1]
    seal = data["seals"][seal_num - 1]
    color_info = data["colors"][seal["color"]]
    return {
        "kin": k,
        "tone_number": tone_num,
        "tone_name": tone["name"],
        "tone_power": tone["power"],
        "tone_action": tone["action"],
        "tone_essence": tone["essence"],
        "seal_number": seal_num,
        "seal_name": seal["name"],
        "maya_name": seal["maya"],
        "color": seal["color"],
        "color_hex": color_info["hex"],
        "direction": color_info["direction"],
        "seal_power": seal["power"],
        "seal_action": seal["action"],
        "seal_essence": seal["essence"],
        "family": seal["family"],
        "full_title": f"Kin {k} · {seal['name']} ({tone['name']})",
    }


def _guide_seal(seal_num: int, tone_num: int) -> int:
    mod5 = tone_num % 5
    offsets = {1: 0, 2: 12, 3: 4, 4: 16, 0: 8}
    return ((seal_num - 1 + offsets[mod5]) % 20) + 1


def _build_oracle(kin: int, data: dict[str, Any]) -> dict[str, Any]:
    dest = _kin_components(kin, data)
    s = dest["seal_number"]
    t = dest["tone_number"]

    guide_s = _guide_seal(s, t)
    analog_s = ((19 - s) % 20) or 20
    antipode_s = ((s + 10 - 1) % 20) + 1
    occult_kin = 261 - dest["kin"]

    def _kin_for_seal_tone(seal_idx: int, tone_idx: int) -> int:
        # Chinesischer Restsatz auf 13 & 20 (eindeutiger Kin 1..260)
        for cand in range(1, 261):
            if ((cand - 1) % 20) + 1 == seal_idx and ((cand - 1) % 13) + 1 == tone_idx:
                return cand
        return 1

    return {
        "destiny": dest,
        "guide": _kin_components(_kin_for_seal_tone(guide_s, t), data),
        "analog": _kin_components(_kin_for_seal_tone(analog_s, t), data),
        "antipode": _kin_components(_kin_for_seal_tone(antipode_s, t), data),
        "occult": _kin_components(occult_kin, data),
    }


def calculate_dreamspell(day: int, month: int, year: int) -> dict[str, Any]:
    """Berechnet Dreamspell Kin (1–260), 13-Monde-Datum, 5er-Orakel, Welle, Schloss & GAP-Status."""
    data = load_dreamspell_data()
    is_hunab_ku = month == 2 and day == 29
    is_day_out_of_time = month == 7 and day == 25

    eff_month, eff_day = (2, 28) if is_hunab_ku else (int(month), int(day))
    yr_off, day_in_ds_year = _dreamspell_day_offset_from_july26(eff_month, eff_day)
    ds_year = int(year) + yr_off

    # Jedes Dreamspell-Jahr hat exakt 365 Tage (365 mod 260 = 105)
    year_bearer_kin = ((_ANCHOR_KIN_JULY26 - 1 + (ds_year - _ANCHOR_YEAR) * 105) % 260) + 1
    kin = ((year_bearer_kin - 1 + day_in_ds_year) % 260) + 1

    oracle = _build_oracle(kin, data)
    dest = oracle["destiny"]

    # Welle (Wavespell 1..20) & Schloss (1..5)
    wavespell_index = ((kin - 1) // 13) + 1
    wavespell_start_kin = (wavespell_index - 1) * 13 + 1
    wavespell_leader = _kin_components(wavespell_start_kin, data)
    castle_index = ((kin - 1) // 52) + 1
    castle = data["castles"][castle_index - 1]
    is_gap = kin in set(data["gap_kins"])

    # 13-Monde-Datum (26. Juli = Mond 1 Tag 1 ... 24. Juli = Mond 13 Tag 28; 25. Juli = Tag außerhalb der Zeit)
    if is_hunab_ku:
        moon_info = {
            "label": "0.0 Hunab Ku (Schalttag außerhalb des Kin-Zählers)",
            "moon_number": 8,
            "moon_name": data["moons"][7]["name"],
            "day_in_moon": 22,
            "plasma": "0.0 Hunab Ku · Herz der Galaxis",
        }
    elif is_day_out_of_time:
        moon_info = {
            "label": "Tag außerhalb der Zeit (Day Out of Time · 25. Juli)",
            "moon_number": 0,
            "moon_name": "Tag außerhalb der Zeit",
            "day_in_moon": 0,
            "plasma": "Grüner Tag der Kunst & Freiheit",
        }
    else:
        moon_num = (day_in_ds_year // 28) + 1
        day_in_moon = (day_in_ds_year % 28) + 1
        plasma = data["plasmas"][(day_in_moon - 1) % 7]
        moon_meta = data["moons"][min(12, moon_num - 1)]
        moon_info = {
            "label": f"{moon_meta['name']} · Tag {day_in_moon}",
            "moon_number": moon_num,
            "moon_name": moon_meta["name"],
            "day_in_moon": day_in_moon,
            "plasma": plasma,
        }

    return {
        "system": "dreamspell",
        "system_name": "Dreamspell · 13-Monde-Synchronometer",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "is_hunab_ku": is_hunab_ku,
        "is_day_out_of_time": is_day_out_of_time,
        "is_gap_portal": is_gap,
        "moon_date": moon_info,
        "year_bearer": _kin_components(year_bearer_kin, data),
        "signature": dest,
        "oracle": oracle,
        "wavespell": {
            "number": wavespell_index,
            "start_kin": wavespell_start_kin,
            "leader_seal": wavespell_leader["seal_name"],
            "leader_color": wavespell_leader["color"],
            "leader_power": wavespell_leader["seal_power"],
        },
        "castle": castle,
    }
