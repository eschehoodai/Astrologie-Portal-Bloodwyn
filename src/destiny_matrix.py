"""Säule 2 Engine: Destiny Matrix (Schicksalsmatrix · 22 Große Arkana nach Natalia Ladini)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ARCANA_PATH = Path(__file__).resolve().parent.parent / "data" / "destiny_matrix_arcana.json"
_DM_CACHE: dict[str, Any] | None = None


def load_destiny_matrix_data() -> dict[str, Any]:
    global _DM_CACHE
    if _DM_CACHE is None:
        _DM_CACHE = json.loads(ARCANA_PATH.read_text(encoding="utf-8"))
    return _DM_CACHE


def reduce22(n: int) -> int:
    """Reduziert jede Zahl durch wiederholte Quersumme auf ein Arkana im Bereich [1, 22]."""
    val = abs(int(n))
    if val == 0:
        return 22
    while val > 22:
        val = sum(int(ch) for ch in str(val))
    return val if val > 0 else 22


def _arcana_obj(num: int, by_num: dict[int, dict[str, Any]], prefix: str) -> dict[str, Any]:
    a = by_num[reduce22(num)]
    return {
        "number": a["number"],
        "roman": a["roman"],
        "name": a["name"],
        "image_url": f"{prefix}{a['image']}",
        "plus": a["plus"],
        "minus": a["minus"],
        "money": a["money"],
        "love": a["love"],
    }


def calculate_destiny_matrix(day: int, month: int, year: int) -> dict[str, Any]:
    """Berechnet das vollständige Oktagramm der Destiny Matrix (22 Arkana, Karmaschwanz, Geld-/Liebeslinie, 7 Chakren)."""
    data = load_destiny_matrix_data()
    prefix = data["meta"]["card_assets_prefix"]
    by_num = {int(a["number"]): a for a in data["arcana"]}

    # Haupt-Quadrat (Persönliches Quadrat)
    A = reduce22(day)
    B = reduce22(month)
    C = reduce22(sum(int(ch) for ch in str(abs(int(year)))))
    D = reduce22(A + B + C)
    E = reduce22(A + B + C + D)  # Komfortzone / Zentrum

    # Ahnen-Quadrat (Diagonalen)
    F = reduce22(A + B)  # Männlich spirituell (Oben-Links)
    G = reduce22(B + C)  # Weiblich spirituell (Oben-Rechts)
    H = reduce22(C + D)  # Männlich materiell (Unten-Rechts)
    I = reduce22(D + A)  # Weiblich materiell (Unten-Links)

    # Innere Achsenpunkte
    a1 = reduce22(A + E)
    a2 = reduce22(A + a1)
    b1 = reduce22(B + E)
    b2 = reduce22(B + b1)
    c1 = reduce22(C + E)
    c2 = reduce22(C + c1)
    d1 = reduce22(D + E)
    d2 = reduce22(D + d1)

    # Karmaschwanz (untere 3 Punkte: D - d2 - d1)
    tail_seq = [D, d2, d1]
    tail_key_a = f"{D}-{d2}-{d1}"
    tail_key_b = f"{d1}-{d2}-{D}"
    tail_key_c = f"{D}-{d1}-{d2}"
    tail_meta = (
        data["karmic_tail_archetypes"].get(tail_key_a)
        or data["karmic_tail_archetypes"].get(tail_key_b)
        or data["karmic_tail_archetypes"].get(tail_key_c)
        or {
            "name": f"Karmische Triade {D}–{d2}–{d1}",
            "theme": f"Verbindet die Lernaufgabe von {by_num[D]['name']} ({D}) über {by_num[d2]['name']} ({d2}) zur bewussten Integration in {by_num[d1]['name']} ({d1}).",
        }
    )

    # Geld- & Liebeslinie (zwischen c1 und d1)
    m_center = reduce22(c1 + d1)
    money_mid = reduce22(c1 + m_center)
    love_mid = reduce22(d1 + m_center)

    # 3 Lebensbestimmungen
    sky = reduce22(B + D)
    earth = reduce22(A + C)
    personal_purpose = reduce22(sky + earth)

    male_line = reduce22(F + H)
    female_line = reduce22(G + I)
    social_purpose = reduce22(male_line + female_line)

    spiritual_purpose = reduce22(personal_purpose + social_purpose)

    # 7 Chakren-Gesundheitskarte (Sahasrara bis Muladhara)
    chakra_pairs = [
        (A, B),
        (a2, b2),
        (a1, b1),
        (reduce22(a1 + E), reduce22(b1 + E)),
        (E, E),
        (c1, d1),
        (C, D),
    ]
    chakras_out = []
    for meta_ch, (phys, ener) in zip(data["chakras"], chakra_pairs):
        emo = reduce22(phys + ener)
        chakras_out.append(
            {
                "name": meta_ch["name"],
                "theme": meta_ch["theme"],
                "physics": phys,
                "energy": ener,
                "emotion": emo,
                "emotion_arcana": by_num[emo]["name"],
            }
        )

    nodes = {
        "A": A, "B": B, "C": C, "D": D, "E": E,
        "F": F, "G": G, "H": H, "I": I,
        "a1": a1, "a2": a2, "b1": b1, "b2": b2,
        "c1": c1, "c2": c2, "d1": d1, "d2": d2,
        "m": m_center, "money_mid": money_mid, "love_mid": love_mid,
    }

    key_cards = [
        {"role": "Visitenkarte / Porträt (A)", "slot": "A", **_arcana_obj(A, by_num, prefix)},
        {"role": "Talent & Spiritualität (B)", "slot": "B", **_arcana_obj(B, by_num, prefix)},
        {"role": "Komfortzone / Seelenkern (E)", "slot": "E", **_arcana_obj(E, by_num, prefix)},
        {"role": "Materielles Tor (C)", "slot": "C", **_arcana_obj(C, by_num, prefix)},
        {"role": "Karmaschwanz-Anker (D)", "slot": "D", **_arcana_obj(D, by_num, prefix)},
        {"role": "Geld-Schlüssel", "slot": "money_mid", **_arcana_obj(money_mid, by_num, prefix)},
        {"role": "Liebes-Schlüssel", "slot": "love_mid", **_arcana_obj(love_mid, by_num, prefix)},
    ]

    return {
        "system": "destiny_matrix",
        "system_name": "Destiny Matrix (22 Große Arkana)",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "nodes": nodes,
        "key_cards": key_cards,
        "karmic_tail": {
            "sequence": tail_seq,
            "code": tail_key_a,
            "name": tail_meta["name"],
            "theme": tail_meta["theme"],
            "cards": [_arcana_obj(n, by_num, prefix) for n in tail_seq],
        },
        "money_channel": {
            "sequence": [c1, money_mid, m_center],
            "cards": [_arcana_obj(n, by_num, prefix) for n in (c1, money_mid, m_center)],
        },
        "love_channel": {
            "sequence": [d1, love_mid, m_center],
            "cards": [_arcana_obj(n, by_num, prefix) for n in (d1, love_mid, m_center)],
        },
        "purposes": {
            "personal": {"age_span": "20–40 Jahre", "sky": sky, "earth": earth, "result": personal_purpose, "arcana": _arcana_obj(personal_purpose, by_num, prefix)},
            "social": {"age_span": "40–60 Jahre", "male": male_line, "female": female_line, "result": social_purpose, "arcana": _arcana_obj(social_purpose, by_num, prefix)},
            "spiritual": {"age_span": "ab 60 Jahre / Gesamt", "result": spiritual_purpose, "arcana": _arcana_obj(spiritual_purpose, by_num, prefix)},
        },
        "chakras": chakras_out,
    }
