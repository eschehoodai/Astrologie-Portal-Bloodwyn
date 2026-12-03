"""Tarot (78 Karten · RWS 1909) & Petit Lenormand (36 Karten) inkl. persönlicher Geburts- & Jahreskarte."""

from __future__ import annotations

import json
import secrets
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

TAROT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "tarot_78.json"
LENORMAND_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "lenormand_36.json"

TAROT_SPREADS: dict[str, list[dict[str, str]]] = {
    "daily": [
        {"pos": 1, "role": "Tageskarte · Impuls des Moments", "hint": "Zentrale Energie und Thema für heute."},
    ],
    "three": [
        {"pos": 1, "role": "1 · Vergangenheit / Wurzel", "hint": "Was diese Situation hervorgebracht hat."},
        {"pos": 2, "role": "2 · Gegenwart / Fokus",      "hint": "Wo du genau jetzt stehst."},
        {"pos": 3, "role": "3 · Zukunft / Ausblick",     "hint": "Wohin sich der Pfad als Nächstes bewegt."},
    ],
    "celtic_cross": [
        {"pos": 1,  "role": "1 · Die Gegenwart (Kern)",       "hint": "Herzstück und unmittelbare Situation."},
        {"pos": 2,  "role": "2 · Die Kreuzung (Impuls)",      "hint": "Was quer liegt — Herausforderung oder Verstärkung."},
        {"pos": 3,  "role": "3 · Das Fundament (Unbewusst)",  "hint": "Tiefe Basis, Wurzel und verborgener Antrieb."},
        {"pos": 4,  "role": "4 · Jüngste Vergangenheit",      "hint": "Einfluss, der gerade abklingt."},
        {"pos": 5,  "role": "5 · Die Krone (Ziel / Ideal)",   "hint": "Bewusstes Streben und bestmögliche Ausrichtung."},
        {"pos": 6,  "role": "6 · Nahe Zukunft",               "hint": "Was als Nächstes auf dich zukommt."},
        {"pos": 7,  "role": "7 · Deine Haltung (Selbst)",     "hint": "Wie du innerlich zu der Frage stehst."},
        {"pos": 8,  "role": "8 · Das Umfeld",                 "hint": "Einfluss von Menschen und äußeren Umständen."},
        {"pos": 9,  "role": "9 · Hoffnungen & Befürchtungen","hint": "Worauf du hoffst oder was du innerlich scheust."},
        {"pos": 10, "role": "10 · Das Ergebnis (Synthese)",   "hint": "Wahrscheinlicher Ausgang bei aktuellem Kurs."},
    ],
}

LENORMAND_SPREADS: dict[str, list[dict[str, str]]] = {
    "daily": [
        {"pos": 1, "role": "Tageskarte", "hint": "Alltagsthema und konkreter Hinweis für heute."},
    ],
    "three": [
        {"pos": 1, "role": "1 · Impuls / Ausgangspunkt", "hint": "Beginn der Handlungskette."},
        {"pos": 2, "role": "2 · Kern / Brücke",          "hint": "Zentrales Thema, verbindet Karte 1 und 3."},
        {"pos": 3, "role": "3 · Richtung / Ergebnis",    "hint": "Konkrete Entwicklung und Ausgang."},
    ],
    "five_cross": [
        {"pos": 1, "role": "1 · Thema (Mitte)",          "hint": "Kern der Frage im Zentrum des Kreuzes."},
        {"pos": 2, "role": "2 · Vergangenheit (Links)",  "hint": "Was zur aktuellen Lage führte."},
        {"pos": 3, "role": "3 · Zukunft (Rechts)",       "hint": "Wohin sich die Lage entwickelt."},
        {"pos": 4, "role": "4 · Bewusst / Ziel (Oben)",  "hint": "Was obenauf liegt und angestrebt wird."},
        {"pos": 5, "role": "5 · Basis / Wurzel (Unten)", "hint": "Was trägt oder im Hintergrund wirkt."},
    ],
    "nine_box": [
        {"pos": 1, "role": "1 · Oben Links (Vergangenheit/Geist)", "hint": "Gedanken & Herkunft."},
        {"pos": 2, "role": "2 · Oben Mitte (Kopf / Fokus)",        "hint": "Was aktuell im Blick steht."},
        {"pos": 3, "role": "3 · Oben Rechts (Zukunft / Idee)",     "hint": "Kommender Impuls."},
        {"pos": 4, "role": "4 · Mitte Links (Einfluss)",           "hint": "Was von außen herantritt."},
        {"pos": 5, "role": "5 · Zentrum (Herz der Frage)",         "hint": "Dreh- und Angelpunkt der 3×3-Tafel."},
        {"pos": 6, "role": "6 · Mitte Rechts (Reaktion)",          "hint": "Unmittelbare Folge."},
        {"pos": 7, "role": "7 · Unten Links (Wurzel)",             "hint": "Tieferes Fundament."},
        {"pos": 8, "role": "8 · Unten Mitte (Alltag / Praxis)",    "hint": "Konkrete Umsetzung."},
        {"pos": 9, "role": "9 · Unten Rechts (Ergebnis)",          "hint": "Schlussakkord der Tafel."},
    ],
}


@lru_cache(maxsize=1)
def _load_tarot() -> dict[str, Any]:
    with TAROT_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def _load_lenormand() -> dict[str, Any]:
    with LENORMAND_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _reduce_greer_22(total: int) -> int:
    """Reduziert nach Mary K. Greer auf eine Arkana-Zahl 1..22 (wobei 22 = 0 Der Narr)."""
    n = abs(int(total))
    while n > 22:
        n = sum(int(ch) for ch in str(n))
    return n


def _digit_sum(n: int) -> int:
    return sum(int(ch) for ch in str(abs(int(n))))


def calculate_personal_tarot_cards(
    day: int,
    month: int,
    year: int,
    target_year: int | None = None,
) -> dict[str, Any]:
    """Berechnet Persönlichkeits-, Seelen- & Jahreskarte aus dem Geburtsdatum (22 Große Arkana)."""
    datetime(int(year), int(month), int(day))
    tarot = _load_tarot()
    majors = {c["id"]: c for c in tarot["cards"] if c["arcana"] == "major"}

    def _card_for(num: int) -> dict[str, Any]:
        cid = 0 if num == 22 else num
        c = majors[cid]
        return {
            "number": num,
            "roman": "XXII / 0" if num == 22 else c["roman"],
            "name": c["name"],
            "image": f"/static/assets/cards/arcana/{c['image']}",
            "element": c["element"],
            "astro": c["astro"],
            "meaning": c["upright"],
        }

    # Greer-Summe: DD + MM + YYYY (hier als Ziffernsumme der Datumsbestandteile bzw. volle Zahl)
    full_sum = int(day) + int(month) + int(year)
    personality_num = _reduce_greer_22(full_sum)
    soul_num = _reduce_greer_22(_digit_sum(personality_num) if personality_num > 9 else personality_num)
    if personality_num == 22:
        soul_num = 4  # 2+2 = 4 (Der Herrscher)

    ty = int(target_year) if target_year else datetime.now().year
    year_num = _reduce_greer_22(int(day) + int(month) + ty)

    return {
        "date_display": f"{int(day):02d}.{int(month):02d}.{int(year)}",
        "target_year": ty,
        "personality_card": _card_for(personality_num),
        "soul_card": _card_for(soul_num),
        "year_card": _card_for(year_num),
    }


def calculate_tarot_lenormand(
    deck: str = "tarot",
    spread: str = "three",
    question: str = "",
    allow_reversed: bool = True,
    drawn_indices: list[int] | None = None,
    drawn_reversed: list[bool] | None = None,
    birth_day: int | None = None,
    birth_month: int | None = None,
    birth_year: int | None = None,
    target_year: int | None = None,
) -> dict[str, Any]:
    """Berechnet eine interaktive Tarot- (78) oder Lenormand-Legung (36) + optionale Geburts-/Jahreskarte."""
    deck_key = deck.strip().lower()
    if deck_key not in ("tarot", "lenormand"):
        raise ValueError("Deck muss 'tarot' oder 'lenormand' sein.")

    spread_map = TAROT_SPREADS if deck_key == "tarot" else LENORMAND_SPREADS
    spread_key = spread.strip().lower()
    if spread_key not in spread_map:
        spread_key = "three"
    positions = spread_map[spread_key]
    needed = len(positions)

    rng = secrets.SystemRandom()

    if deck_key == "tarot":
        data = _load_tarot()
        cards_pool = data["cards"]
        max_idx = len(cards_pool)
        if drawn_indices is not None:
            if len(drawn_indices) != needed or len(set(drawn_indices)) != needed:
                raise ValueError(f"Für '{spread_key}' müssen {needed} eindeutige Karten-IDs (0–77) übergeben werden.")
            if any(i < 0 or i >= max_idx for i in drawn_indices):
                raise ValueError("Karten-ID außerhalb des gültigen Bereichs (0–77).")
            chosen_ids = list(drawn_indices)
        else:
            chosen_ids = rng.sample(range(max_idx), needed)

        rev_flags: list[bool] = []
        for idx in range(needed):
            if not allow_reversed:
                rev_flags.append(False)
            elif drawn_reversed is not None and idx < len(drawn_reversed):
                rev_flags.append(bool(drawn_reversed[idx]))
            else:
                rev_flags.append(rng.random() < 0.25)

        drawn_cards = []
        element_counts: dict[str, int] = {"Feuer": 0, "Wasser": 0, "Luft": 0, "Erde": 0}
        major_count = 0
        for pos_meta, cid, is_rev in zip(positions, chosen_ids, rev_flags):
            c = cards_pool[cid]
            element_counts[c["element"]] = element_counts.get(c["element"], 0) + 1
            if c["arcana"] == "major":
                major_count += 1
            drawn_cards.append({
                "pos": pos_meta["pos"],
                "role": pos_meta["role"],
                "hint": pos_meta["hint"],
                "id": c["id"],
                "arcana": c["arcana"],
                "suit": c["suit"],
                "roman": c["roman"],
                "name": c["name"],
                "image": f"/static/assets/cards/arcana/{c['image']}",
                "element": c["element"],
                "astro": c["astro"],
                "reversed": is_rev,
                "active_meaning": c["reversed"] if is_rev else c["upright"],
                "upright": c["upright"],
                "reversed_meaning": c["reversed"],
            })

        summary_stats = {
            "major_arcana_count": major_count,
            "element_balance": element_counts,
            "dominant_element": max(element_counts, key=lambda k: element_counts[k]),
        }
    else:
        data = _load_lenormand()
        cards_pool = data["cards"]
        max_idx = len(cards_pool)
        if drawn_indices is not None:
            if len(drawn_indices) != needed or len(set(drawn_indices)) != needed:
                raise ValueError(f"Für '{spread_key}' müssen {needed} eindeutige Lenormand-Indizes (0–35) übergeben werden.")
            if any(i < 0 or i >= max_idx for i in drawn_indices):
                raise ValueError("Lenormand-Index außerhalb des gültigen Bereichs (0–35).")
            chosen_ids = list(drawn_indices)
        else:
            chosen_ids = rng.sample(range(max_idx), needed)

        drawn_cards = []
        polarity_counts = {"positiv": 0, "neutral": 0, "kritisch": 0}
        for pos_meta, cid in zip(positions, chosen_ids):
            c = cards_pool[cid]
            polarity_counts[c["polarity"]] = polarity_counts.get(c["polarity"], 0) + 1
            drawn_cards.append({
                "pos": pos_meta["pos"],
                "role": pos_meta["role"],
                "hint": pos_meta["hint"],
                "id": c["number"] - 1,
                "number": c["number"],
                "name": c["name"],
                "skat": c["skat"],
                "polarity": c["polarity"],
                "motif": c["motif"],
                "keywords": c["keywords"],
                "active_meaning": c["meaning"],
                "reversed": False,
            })

        # Klassische Quersumme der gelegten Lenormand-Nummern mod 36
        total_num = sum(c["number"] for c in drawn_cards)
        quint_num = ((total_num - 1) % 36) + 1
        quint_card = cards_pool[quint_num - 1]
        summary_stats = {
            "polarity_counts": polarity_counts,
            "quintessence_card": {
                "number": quint_card["number"],
                "name": quint_card["name"],
                "skat": quint_card["skat"],
                "meaning": quint_card["meaning"],
            },
        }

    personal_cards = None
    if birth_day is not None and birth_month is not None and birth_year is not None:
        personal_cards = calculate_personal_tarot_cards(
            day=birth_day,
            month=birth_month,
            year=birth_year,
            target_year=target_year,
        )

    return {
        "source": f"{data['meta']['title']} · Legesystem '{spread_key}'",
        "meta": data["meta"],
        "deck": deck_key,
        "spread": spread_key,
        "question": question.strip(),
        "cards": drawn_cards,
        "summary": summary_stats,
        "personal_tarot": personal_cards,
    }
