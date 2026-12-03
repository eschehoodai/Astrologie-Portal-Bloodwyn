"""Säule 2 Engine: Cards of Destiny (Die 52 Schicksalskarten · Authentische Olney-Richmond-Quadration)."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

CARDS_PATH = Path(__file__).resolve().parent.parent / "data" / "destiny_cards.json"
_CARDS_CACHE: dict[str, Any] | None = None

# Sonnenzeichen-Grenzen (MM-DD) -> Herrscher-Offset im Lebens-Spread (Merkur=1..Neptun=7)
ZODIAC_RULER_PERIOD: tuple[tuple[tuple[int, int], tuple[int, int], str, str, int], ...] = (
    ((3, 21), (4, 19), "Widder", "Mars", 3),
    ((4, 20), (5, 20), "Stier", "Venus", 2),
    ((5, 21), (6, 20), "Zwillinge", "Merkur", 1),
    ((6, 21), (7, 22), "Krebs", "Mond (Neptun-Brücke)", 7),
    ((7, 23), (8, 22), "Löwe", "Sonne (Geburtskarte)", 0),
    ((8, 23), (9, 22), "Jungfrau", "Merkur", 1),
    ((9, 23), (10, 22), "Waage", "Venus", 2),
    ((10, 23), (11, 21), "Skorpion", "Mars / Pluto", 3),
    ((11, 22), (12, 21), "Schütze", "Jupiter", 4),
    ((12, 22), (1, 19), "Steinbock", "Saturn", 5),
    ((1, 20), (2, 18), "Wassermann", "Uranus", 6),
    ((2, 19), (3, 20), "Fische", "Neptun", 7),
)


def load_destiny_cards_data() -> dict[str, Any]:
    global _CARDS_CACHE
    if _CARDS_CACHE is None:
        _CARDS_CACHE = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
    return _CARDS_CACHE


def solar_card_value(month: int, day: int) -> int:
    """Berechnet den Solaren Kartenwert (1..52 = A♥..K♠, 0 = Joker am 31. Dezember)."""
    val = 55 - (2 * int(month) + int(day))
    if val <= 0:
        return 0
    return min(52, val)


def quadrate_once(deck: list[int]) -> list[int]:
    """Authentische 2-stufige Olney-Richmond-Quadration (Ordnung 90; fixiert J♥, 8♣, K♠)."""
    # Schritt 1: 3 Karten pro Stapel (4 Runden) + je 1 Restkarte in 4 Stapel (oben aufgelegt), Stapel 4..1 abheben
    p4: list[list[int]] = [[], [], [], []]
    idx = 0
    for _ in range(4):
        for k in range(4):
            p4[k] = deck[idx : idx + 3] + p4[k]
            idx += 3
    for k in range(4):
        p4[k] = [deck[idx]] + p4[k]
        idx += 1
    mid: list[int] = []
    for pile in reversed(p4):
        mid.extend(pile)

    # Schritt 2: 1 Karte pro Stapel in 4 Stapel (oben aufgelegt), Stapel 4..1 abheben
    p4b: list[list[int]] = [[], [], [], []]
    for i, card in enumerate(mid):
        p4b[i % 4].insert(0, card)
    out: list[int] = []
    for pile in reversed(p4b):
        out.extend(pile)
    return out


_SPREAD_CACHE: dict[int, list[int]] = {}


def get_quadrated_spread(steps: int) -> list[int]:
    """Liefert die Kartenanordnung nach `steps` (mod 90) Quadrationen (0=Spirit, 1=Life Spread)."""
    n = int(steps) % 90
    if not _SPREAD_CACHE:
        cur = list(range(1, 53))
        _SPREAD_CACHE[0] = cur
        for k in range(1, 90):
            cur = quadrate_once(cur)
            _SPREAD_CACHE[k] = cur
    return _SPREAD_CACHE[n]


def _card_obj(val: int, data: dict[str, Any]) -> dict[str, Any]:
    prefix = data["meta"]["card_assets_prefix"]
    c = data["cards"][str(int(val))]
    suit_meta = data["suits"][c["suit"]]
    return {
        "solar_value": int(val),
        "code": c["code"],
        "name": c["name"],
        "suit": c["suit"],
        "suit_name_de": suit_meta["name_de"],
        "suit_symbol": suit_meta["symbol"],
        "element": suit_meta["element"],
        "rank": c["rank"],
        "image_url": f"{prefix}{c['image']}",
        "title": c["title"],
        "traits": c["traits"],
    }


def _zodiac_ruler(month: int, day: int) -> tuple[str, str, int]:
    md = (int(month), int(day))
    for start, end, sign, ruler, offset in ZODIAC_RULER_PERIOD:
        if start <= end:
            if start <= md <= end:
                return sign, ruler, offset
        else:
            if md >= start or md <= end:
                return sign, ruler, offset
    return "Steinbock", "Saturn", 5


def _extract_7_period_cards(spread: list[int], birth_val: int) -> list[int]:
    """Liest ab der Position der Geburtskarte im Spread die 7 nachfolgenden Planeten-Karten (Merkur..Neptun)."""
    if birth_val == 0:
        # Joker steht frei über dem Deck -> nutzt A♥ (1) als Anker für Periodenkarten
        anchor = 1
    else:
        anchor = birth_val
    pos = spread.index(anchor)
    return [spread[(pos + step) % 52] for step in range(1, 8)]


def calculate_cards_of_destiny(
    day: int,
    month: int,
    year: int,
    target_year: int | None = None,
) -> dict[str, Any]:
    """Berechnet Geburtskarte, PRC, Karma-Karten, Lebenspfad & 7×52-Tage-Jahresperioden."""
    data = load_destiny_cards_data()
    today = date.today()
    t_year = int(target_year) if target_year else today.year

    b_val = solar_card_value(month, day)
    birth_card = _card_obj(b_val, data)

    spirit_spread = get_quadrated_spread(0)
    life_spread = get_quadrated_spread(1)

    # Karma-Karten (Wechselbeziehung zwischen Spirit Spread & Life Spread)
    if b_val > 0:
        idx_in_life = life_spread.index(b_val)
        first_karma_val = spirit_spread[idx_in_life]  # Karte, deren Spirit-Platz du im Leben einnimmst
        second_karma_val = life_spread[b_val - 1]     # Karte, die im Leben deinen Spirit-Platz einnimmt
        is_fixed_card = b_val in (11, 21, 52)
        is_semi_fixed = b_val in (2, 14, 9, 33)
    else:
        first_karma_val = 0
        second_karma_val = 0
        is_fixed_card = True
        is_semi_fixed = False

    # Planetary Ruling Card (PRC) aus Sonnenzeichen-Herrscher im Lebens-Spread
    zodiac_sign, ruler_name, ruler_offset = _zodiac_ruler(month, day)
    life_path_vals = _extract_7_period_cards(life_spread, b_val)
    prc_val = b_val if (ruler_offset == 0 or b_val == 0) else life_path_vals[ruler_offset - 1]

    life_path = [
        {**period_meta, "card": _card_obj(c_val, data)}
        for period_meta, c_val in zip(data["periods"], life_path_vals)
    ]

    # Jahres-Spread (Grand Solar Spread für das Lebensalter im Zieljahr)
    # 29. Feb -> 28. Feb in Nicht-Schaltjahren für Geburtstags-Anker
    safe_day = 28 if (month == 2 and day == 29 and not (t_year % 4 == 0 and (t_year % 100 != 0 or t_year % 400 == 0))) else day
    bday_target = date(t_year, int(month), int(safe_day))
    age = max(0, t_year - int(year))
    yearly_spread = get_quadrated_spread(1 + age)
    yearly_vals = _extract_7_period_cards(yearly_spread, b_val)
    long_range_val = yearly_spread[(yearly_spread.index(b_val if b_val > 0 else 1) + 8) % 52]

    yearly_periods = []
    for idx, (period_meta, c_val) in enumerate(zip(data["periods"], yearly_vals)):
        p_start = bday_target + timedelta(days=idx * 52)
        p_end = p_start + timedelta(days=51)
        is_active = p_start <= today <= p_end
        yearly_periods.append(
            {
                **period_meta,
                "index": idx + 1,
                "start_date": p_start.strftime("%d.%m.%Y"),
                "end_date": p_end.strftime("%d.%m.%Y"),
                "is_active_today": is_active,
                "card": _card_obj(c_val, data),
            }
        )

    return {
        "system": "cards_of_destiny",
        "system_name": "Cards of Destiny (Die 52 Schicksalskarten)",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "target_year": t_year,
        "age_in_target_year": age,
        "zodiac_sign": zodiac_sign,
        "zodiac_ruler": ruler_name,
        "birth_card": birth_card,
        "planetary_ruling_card": _card_obj(prc_val, data),
        "first_karma_card": _card_obj(first_karma_val, data),
        "second_karma_card": _card_obj(second_karma_val, data),
        "long_range_card": _card_obj(long_range_val, data),
        "card_status": "Fixe Meisterkarte" if is_fixed_card else ("Semi-Fixe Zwillingskarte" if is_semi_fixed else "Dynamische Zykluskarte"),
        "life_path": life_path,
        "yearly_periods": yearly_periods,
    }
