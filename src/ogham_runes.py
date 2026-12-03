"""Keltisches Ogham- & Nordisches Runen-Orakel (1 oder 3 Zeichen + optionale Geburts-Resonanz)."""

from __future__ import annotations

import json
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.celtic import calculate_celtic
from src.nordic_runes import NORDIC_DATA_PATH, calculate_nordic_runes

OGHAM_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ogham_feda.json"

# Die 9 symmetrischen Runen des Älteren Futhark (keine echte Umkehrlage)
SYMMETRIC_RUNES = {"Gebo", "Hagalaz", "Nauthiz", "Isa", "Jera", "Eihwaz", "Sowilo", "Ingwaz", "Dagaz"}

RUNE_REVERSED_HINTS = {
    "Fehu": "Verzögerung bei Ressourcen, Festhalten aus Verlustangst oder ungenutzte Energie.",
    "Uruz": "Erschöpfung, gezügelte Kraft oder Bedürfnis nach bewusster Regeneration.",
    "Thurisaz": "Unbesonnene Abwehr, innerer Druck oder Warnung vor übereiltem Konflikt.",
    "Ansuz": "Missverständnis, überhörter Rat oder Blockade im freien Ausdruck.",
    "Raidho": "Stockende Pläne, Umweg oder Notwendigkeit, den eigenen Kurs zu prüfen.",
    "Kenaz": "Gedämpftes Feuer, mangelnde Klarheit — suche Ruhe, bis der Funke zurückkehrt.",
    "Wunjo": "Getrübte Freude, Ungeduld oder Sehnsucht nach echter Harmonie.",
    "Perthro": "Verdecktes Geheimnis, noch unreifes Schicksal — nicht zu früh enthüllen.",
    "Algiz": "Verletzlichkeit durch fehlende Grenzen — Selbstschutz wieder stärken.",
    "Tiwaz": "Zweifel an der Richtung, geschwächte Entschlossenheit oder fehlendes Maß.",
    "Berkano": "Verzögertes Wachstum, innere Unruhe oder Bedarf an Geduld mit dem Keimen.",
    "Ehwaz": "Mismatch im Tempo, stockende Partnerschaft oder fehlendes Vertrauen.",
    "Mannaz": "Rückzug von anderen, Selbstkritik oder Bedarf an ehrlicher Selbstschau.",
    "Laguz": "Gefühlsstau, trübe Intuition oder Überforderung durch Stimmungen.",
    "Othala": "Lösung von starren alten Mustern oder Konflikt um Heimat und Zugehörigkeit.",
}

SPREAD_POSITIONS = {
    1: [{"pos": 1, "role": "Tages- & Moment-Zeichen", "hint": "Zentraler Impuls und Wesenskern deiner Frage."}],
    3: [
        {"pos": 1, "role": "1 · Herkunft / Wurzel (Urd)",     "hint": "Was aus der Vergangenheit wirkt und dich hergeführt hat."},
        {"pos": 2, "role": "2 · Gegenwart / Schwelle (Verdandi)","hint": "Die zentrale Aufgabe und Energie im Jetzt."},
        {"pos": 3, "role": "3 · Richtung / Werden (Skuld)",   "hint": "Was heranwächst und sich als Konsequenz entfaltet."},
    ],
}


@lru_cache(maxsize=1)
def _load_nordic() -> dict[str, Any]:
    with NORDIC_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def _load_ogham() -> dict[str, Any]:
    with OGHAM_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def calculate_ogham_runes(
    tradition: str = "runes",
    count: int = 3,
    include_forfeda: bool = False,
    allow_reversed: bool = True,
    drawn_indices: list[int] | None = None,
    drawn_reversed: list[bool] | None = None,
    question: str = "",
    birth_day: int | None = None,
    birth_month: int | None = None,
    birth_year: int | None = None,
) -> dict[str, Any]:
    """Zieht 1 oder 3 Runen (Älteres Futhark) bzw. Ogham-Feda mit optionaler Geburts-Resonanz."""
    trad = tradition.strip().lower()
    if trad not in ("runes", "ogham"):
        raise ValueError("Tradition muss 'runes' oder 'ogham' sein.")

    n_draw = int(count)
    if n_draw not in (1, 3):
        raise ValueError("Anzahl der Zeichen muss 1 oder 3 sein.")

    positions = SPREAD_POSITIONS[n_draw]
    rng = secrets.SystemRandom()

    if trad == "runes":
        data = _load_nordic()
        pool = data["runes"]
        pool_len = len(pool)
        if drawn_indices is not None:
            if len(drawn_indices) != n_draw or len(set(drawn_indices)) != n_draw:
                raise ValueError(f"Es müssen {n_draw} eindeutige Runen-Indizes (0–{pool_len - 1}) übergeben werden.")
            if any(i < 0 or i >= pool_len for i in drawn_indices):
                raise ValueError("Runen-Index außerhalb des gültigen Bereichs.")
            chosen = list(drawn_indices)
        else:
            chosen = rng.sample(range(pool_len), n_draw)

        drawn: list[dict[str, Any]] = []
        for idx, (pos_meta, r_idx) in enumerate(zip(positions, chosen)):
            r = pool[r_idx]
            is_sym = r["name"] in SYMMETRIC_RUNES
            if is_sym or not allow_reversed:
                rev = False
            elif drawn_reversed is not None and idx < len(drawn_reversed):
                rev = bool(drawn_reversed[idx])
            else:
                rev = rng.random() < 0.25

            drawn.append({
                "pos": pos_meta["pos"],
                "role": pos_meta["role"],
                "hint": pos_meta["hint"],
                "index": r["index"],
                "glyph": r["glyph"],
                "name": r["name"],
                "aett": r["aett"],
                "element": r["element"],
                "deity": r["deity"],
                "phoneme": r["phoneme"],
                "symmetric": is_sym,
                "reversed": rev,
                "active_meaning": RUNE_REVERSED_HINTS.get(r["name"], r["meaning"]) if rev else r["meaning"],
                "upright_meaning": r["meaning"],
            })

        birth_resonance = None
        if birth_day is not None and birth_month is not None and birth_year is not None:
            br = calculate_nordic_runes(birth_day, birth_month, birth_year)
            birth_rune = br["birth_rune"]
            birth_resonance = {
                "type": "Geburtsrune (24-Futhark-Sonnenkreis)",
                "name": birth_rune["name"],
                "glyph": birth_rune["glyph"],
                "element": birth_rune["element"],
                "meaning": birth_rune["meaning"],
                "is_drawn": any(d["name"] == birth_rune["name"] for d in drawn),
            }

        return {
            "source": "Nordisches Runen-Orakel (24 Älteres Futhark)",
            "tradition": "runes",
            "tradition_label": "Nordische Runen (Älteres Futhark)",
            "count": n_draw,
            "question": question.strip(),
            "drawn": drawn,
            "birth_resonance": birth_resonance,
        }

    # Ogham
    data = _load_ogham()
    all_feda = data["feda"]
    pool = all_feda if include_forfeda else all_feda[:20]
    pool_len = len(pool)

    if drawn_indices is not None:
        if len(drawn_indices) != n_draw or len(set(drawn_indices)) != n_draw:
            raise ValueError(f"Es müssen {n_draw} eindeutige Ogham-Indizes (0–{pool_len - 1}) übergeben werden.")
        if any(i < 0 or i >= pool_len for i in drawn_indices):
            raise ValueError("Ogham-Index außerhalb des gültigen Bereichs.")
        chosen = list(drawn_indices)
    else:
        chosen = rng.sample(range(pool_len), n_draw)

    drawn = []
    for pos_meta, o_idx in zip(positions, chosen):
        f = pool[o_idx]
        drawn.append({
            "pos": pos_meta["pos"],
            "role": pos_meta["role"],
            "hint": pos_meta["hint"],
            "index": o_idx,
            "number": f["index"],
            "glyph": f["glyph"],
            "name": f["name"],
            "tree": f["tree"],
            "aicme": f["aicme"],
            "side": f["side"],
            "strokes": f["strokes"],
            "element": f["element"],
            "reversed": False,
            "active_meaning": f["meaning"],
        })

    birth_resonance = None
    if birth_day is not None and birth_month is not None and birth_year is not None:
        ct = calculate_celtic(birth_day, birth_month, birth_year)
        tree = ct["tree"]
        birth_resonance = {
            "type": "Keltisches Geburts-Baumzeichen",
            "name": tree["name"],
            "glyph": tree["symbol"],
            "element": tree["element_quality"],
            "meaning": tree["summary"],
            "is_drawn": any(d["tree"].lower() in tree["name"].lower() or tree["name"].lower() in d["tree"].lower() for d in drawn),
        }

    return {
        "source": f"Keltisches Ogham-Orakel ({'25 Feda inkl. Forfeda' if include_forfeda else '20 klassische Feda'})",
        "tradition": "ogham",
        "tradition_label": "Keltisches Ogham (Baumalphabet)",
        "count": n_draw,
        "include_forfeda": include_forfeda,
        "question": question.strip(),
        "drawn": drawn,
        "birth_resonance": birth_resonance,
    }
