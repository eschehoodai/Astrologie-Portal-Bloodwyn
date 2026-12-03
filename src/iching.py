"""I Ging (Buch der Wandlungen · 易經) — Authentisches Münz-, Schafgarben- & manuelles Linien-Orakel."""

from __future__ import annotations

import json
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Any

ICHING_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "iching_hexagrams.json"

# Schafgarbenstängel-Wahrscheinlichkeiten (klassisch exakt: 6=1/16, 7=5/16, 8=7/16, 9=3/16)
YARROW_POOL = [6] * 1 + [7] * 5 + [8] * 7 + [9] * 3

LINE_LABELS = {
    6: {"value": 6, "bit": "0", "target_bit": "1", "changing": True,  "name": "Altes Yin (wandelnd → Yang)", "symbol": "— × —"},
    7: {"value": 7, "bit": "1", "target_bit": "1", "changing": False, "name": "Junges Yang (stabil)",        "symbol": "—————"},
    8: {"value": 8, "bit": "0", "target_bit": "0", "changing": False, "name": "Junges Yin (stabil)",         "symbol": "—   —"},
    9: {"value": 9, "bit": "1", "target_bit": "0", "changing": True,  "name": "Altes Yang (wandelnd → Yin)", "symbol": "——○——"},
}

ELEMENT_GENERATES = {"Holz": "Feuer", "Feuer": "Erde", "Erde": "Metall", "Metall": "Wasser", "Wasser": "Holz"}
ELEMENT_CONTROLS = {"Holz": "Erde", "Erde": "Wasser", "Wasser": "Feuer", "Feuer": "Metall", "Metall": "Holz"}


@lru_cache(maxsize=1)
def _load_iching_data() -> dict[str, Any]:
    with ICHING_DATA_PATH.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    data["_by_binary"] = {h["binary"]: h for h in data["hexagrams"]}
    data["_by_number"] = {h["number"]: h for h in data["hexagrams"]}
    return data


def _cast_coin_line(rng: secrets.SystemRandom) -> tuple[int, list[int]]:
    coins = [rng.choice([2, 3]) for _ in range(3)]
    return sum(coins), coins


def _cast_yarrow_line(rng: secrets.SystemRandom) -> tuple[int, list[int] | None]:
    return rng.choice(YARROW_POOL), None


def _enrich_hexagram(raw: dict[str, Any], trigrams: dict[str, Any]) -> dict[str, Any]:
    return {
        "number": raw["number"],
        "unicode": raw["unicode"],
        "binary": raw["binary"],
        "chinese": raw["chinese"],
        "pinyin": raw["pinyin"],
        "name_de": raw["name_de"],
        "keywords": raw["keywords"],
        "judgment": raw["judgment"],
        "image": raw["image"],
        "advice": raw["advice"],
        "lower_trigram": trigrams[raw["lower"]],
        "upper_trigram": trigrams[raw["upper"]],
    }


def _describe_trigram_relation(lower_el: str, upper_el: str) -> dict[str, str]:
    if lower_el == upper_el:
        return {
            "relation": "Gleichklang (Bi He)",
            "summary": f"Inneres ({lower_el}) und Äußeres ({upper_el}) schwingen im selben Element — hohe innere Geschlossenheit.",
        }
    if ELEMENT_GENERATES[lower_el] == upper_el:
        return {
            "relation": "Inneres nährt Äußeres",
            "summary": f"Deine innere Kraft ({lower_el}) speist das äußere Geschehen ({upper_el}) — produktiver Einsatz.",
        }
    if ELEMENT_GENERATES[upper_el] == lower_el:
        return {
            "relation": "Äußeres nährt Inneres (Günstig)",
            "summary": f"Die Umstände ({upper_el}) unterstützen und stärken deinen Kern ({lower_el}) — spürbarer Rückenwind.",
        }
    if ELEMENT_CONTROLS[lower_el] == upper_el:
        return {
            "relation": "Inneres formt Äußeres",
            "summary": f"Du ({lower_el}) kannst die Lage ({upper_el}) aktiv gestalten und meistern, sofern du fokussiert bleibst.",
        }
    return {
        "relation": "Äußeres prüft Inneres",
        "summary": f"Die äußere Dynamik ({upper_el}) fordert dein inneres Element ({lower_el}) heraus — Anpassungsfähigkeit und Geduld zählen.",
    }


def calculate_iching(
    method: str = "coins",
    lines: list[int] | None = None,
    question: str = "",
) -> dict[str, Any]:
    """Berechnet eine vollständige I-Ging-Befragung (Primär-, Ziel- & Kern-Hexagramm + wandelnde Linien)."""
    data = _load_iching_data()
    trigrams = data["trigrams"]
    by_binary = data["_by_binary"]

    method_clean = method.strip().lower()
    if method_clean not in ("coins", "yarrow", "manual"):
        raise ValueError("Ungültige Methode. Erlaubt: 'coins', 'yarrow' oder 'manual'.")

    rng = secrets.SystemRandom()
    cast_lines: list[dict[str, Any]] = []

    if lines is not None:
        if len(lines) != 6 or any(v not in (6, 7, 8, 9) for v in lines):
            raise ValueError("Es müssen genau 6 Linien mit Werten 6, 7, 8 oder 9 übergeben werden.")
        for idx, val in enumerate(lines, start=1):
            meta = LINE_LABELS[int(val)]
            cast_lines.append({"position": idx, **meta, "coins": None})
        effective_method = "Manuelle / interaktive Linienwahl" if method_clean == "manual" else (
            "3-Münzen-Orakel (interaktiv geworfen)" if method_clean == "coins" else "Schafgarben-Orakel (übergeben)"
        )
    else:
        if method_clean == "manual":
            raise ValueError("Im manuellen Modus müssen 6 Linien (6/7/8/9) übergeben werden.")
        for idx in range(1, 7):
            if method_clean == "yarrow":
                val, coins = _cast_yarrow_line(rng)
            else:
                val, coins = _cast_coin_line(rng)
            meta = LINE_LABELS[val]
            cast_lines.append({"position": idx, **meta, "coins": coins})
        effective_method = (
            "Schafgarbenstängel-Methode (1:5:7:3)" if method_clean == "yarrow" else "3-Münzen-Methode (1:3:3:1)"
        )

    primary_bin = "".join(l["bit"] for l in cast_lines)
    target_bin = "".join(l["target_bit"] for l in cast_lines)
    # Kern-Hexagramm (Hu Gua): Linien 2-3-4 (unten) + Linien 3-4-5 (oben) -> 0-based [1,2,3] + [2,3,4]
    nuclear_bin = primary_bin[1:4] + primary_bin[2:5]

    primary_raw = by_binary[primary_bin]
    primary_hex = _enrich_hexagram(primary_raw, trigrams)
    nuclear_hex = _enrich_hexagram(by_binary[nuclear_bin], trigrams)

    changing_details: list[dict[str, Any]] = []
    for l in cast_lines:
        if l["changing"]:
            changing_details.append({
                "position": l["position"],
                "value": l["value"],
                "name": l["name"],
                "text": primary_raw["lines"][l["position"] - 1],
            })

    relating_hex = _enrich_hexagram(by_binary[target_bin], trigrams) if changing_details else None

    ti_yong = _describe_trigram_relation(
        primary_hex["lower_trigram"]["element"],
        primary_hex["upper_trigram"]["element"],
    )

    return {
        "source": f"I Ging · Buch der Wandlungen ({effective_method})",
        "meta": data["meta"],
        "method": method_clean,
        "method_label": effective_method,
        "question": question.strip(),
        "lines": cast_lines,
        "primary_hexagram": primary_hex,
        "changing_lines": changing_details,
        "has_changes": bool(changing_details),
        "relating_hexagram": relating_hex,
        "nuclear_hexagram": nuclear_hex,
        "ti_yong": ti_yong,
    }
