"""Sufi Ilm al-Huruf (علم الحروف) — Abjad-Zahlenwert-, Element-, Mondstations- & Resonanz-Analyse."""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

ABJAD_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "abjad_letters.json"

ZODIAC_SIGNS_12 = [
    "Widder (Al-Hamal)", "Stier (Ath-Thawr)", "Zwillinge (Al-Jawza)", "Krebs (As-Saratan)",
    "Löwe (Al-Asad)", "Jungfrau (As-Sunbula)", "Waage (Al-Mizan)", "Skorpion (Al-Aqrab)",
    "Schütze (Al-Qaws)", "Steinbock (Al-Jady)", "Wassermann (Ad-Dalw)", "Fische (Al-Hut)",
]

SEVEN_PLANETS_7 = [
    "Sonne (Shams) · Strahlkraft",
    "Mond (Qamar) · Intuition & Wandel",
    "Mars (Mirrikh) · Mut & Tatkraft",
    "Merkur (Utarid) · Wissen & Sprache",
    "Jupiter (Mushtari) · Weisheit & Weite",
    "Venus (Zuhara) · Harmonie & Schönheit",
    "Saturn (Zuhal) · Struktur & Geduld",
]

SPIRITUAL_RESONANCES = {
    1: "Einheit (Al-Ahad) · Ursprung",
    19: "Wahid (Eins) · Einheit der Schöpfung",
    20: "Al-Wadud (Der Liebende)",
    66: "Allah (الله) · Höchste Sammlung",
    78: "Hakim (Weiser) · Klare Unterscheidung",
    92: "Muhammad (محمد) · Vollendetes Lob",
    131: "Salam (سلام) · Tiefer Friede",
    168: "Ruh (Geist) · Inspiration & Atem",
    256: "Nur (Licht) · Strahlende Klarheit",
    314: "Shaddai / Ordnung des Geistes",
    786: "Basmala (بسم الله الرحمن الرحيم)",
}


@lru_cache(maxsize=1)
def _load_abjad_data() -> dict[str, Any]:
    with ABJAD_DATA_PATH.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    data["_by_char"] = {l["char"]: l for l in data["letters"]}
    return data


def _reduce_1_to_9(num: int) -> int:
    if num <= 0:
        return 0
    r = num % 9
    return 9 if r == 0 else r


def _tokenize_to_arabic(text: str, data: dict[str, Any]) -> list[dict[str, str]]:
    """Zerlegt arabische oder lateinische Eingabe transparent in die 28 kanonischen arabischen Buchstaben."""
    # Arabische Diakritika (Tashkeel) & Tatweel entfernen
    cleaned = "".join(
        ch for ch in unicodedata.normalize("NFC", text)
        if unicodedata.category(ch) != "Mn" and ch != "\u0640"
    )
    by_char = data["_by_char"]
    aliases = data["arabic_aliases"]
    digraphs = data["latin_digraphs"]
    single = data["latin_single"]

    tokens: list[dict[str, str]] = []
    i = 0
    while i < len(cleaned):
        ch = cleaned[i]
        # 1. Direktes arabisches Zeichen
        canon = aliases.get(ch, ch)
        if canon in by_char:
            tokens.append({"source": ch, "arabic": canon, "mode": "arabisch"})
            i += 1
            continue

        # 2. Lateinischer Digraph (2 Zeichen)
        low2 = cleaned[i : i + 2].lower()
        if low2 in digraphs:
            tokens.append({"source": cleaned[i : i + 2], "arabic": digraphs[low2], "mode": "transliteriert"})
            i += 2
            continue

        # 3. Einzelner lateinischer Buchstabe
        low1 = ch.lower()
        if low1 in single:
            tokens.append({"source": ch, "arabic": single[low1], "mode": "transliteriert"})
        i += 1

    return tokens


def _analyze_single_term(text: str, system: str, data: dict[str, Any]) -> dict[str, Any]:
    tokens = _tokenize_to_arabic(text, data)
    if not tokens:
        raise ValueError(f"Der Begriff „{text}“ enthält keine auswertbaren arabischen oder lateinischen Buchstaben.")

    by_char = data["_by_char"]
    elem_counts = {"Feuer": 0, "Luft": 0, "Wasser": 0, "Erde": 0}
    elem_weights = {"Feuer": 0, "Luft": 0, "Wasser": 0, "Erde": 0}
    luminous_count = 0
    sun_count = 0

    letters_detail: list[dict[str, Any]] = []
    kabir = 0
    for idx, tok in enumerate(tokens, start=1):
        meta = by_char[tok["arabic"]]
        val = int(meta["maghribi"] if system == "maghribi" else meta["mashriqi"])
        kabir += val
        el = meta["element"]
        elem_counts[el] += 1
        elem_weights[el] += val
        if meta["luminous"]:
            luminous_count += 1
        if meta["sun_moon"] == "Sonne":
            sun_count += 1
        letters_detail.append({
            "pos": idx,
            "source": tok["source"],
            "mode": tok["mode"],
            "char": meta["char"],
            "name": meta["name"],
            "value": val,
            "element": el,
            "nature": meta["nature"],
            "luminous": meta["luminous"],
            "sun_moon": meta["sun_moon"],
            "mansion": meta["mansion"],
            "planet": meta["planet"],
            "meaning": meta["meaning"],
        })

    saghir = _reduce_1_to_9(kabir)
    mod12 = ((kabir - 1) % 12)
    mod7 = ((kabir - 1) % 7)
    mod28 = ((kabir - 1) % 28)
    dominant_el = max(elem_counts, key=lambda k: (elem_counts[k], elem_weights[k]))
    weakest_el = min(elem_counts, key=lambda k: (elem_counts[k], elem_weights[k]))

    # Temperament (Warm vs Kalt, Feucht vs Trocken)
    warm = elem_counts["Feuer"] + elem_counts["Luft"]
    cold = elem_counts["Wasser"] + elem_counts["Erde"]
    moist = elem_counts["Luft"] + elem_counts["Wasser"]
    dry = elem_counts["Feuer"] + elem_counts["Erde"]
    temp_label = (
        ("Warm" if warm >= cold else "Kalt")
        + " & "
        + ("Feucht" if moist >= dry else "Trocken")
    )

    total_letters = len(letters_detail)
    dark_count = total_letters - luminous_count
    mansion_entry = data["letters"][mod28]

    return {
        "input": text.strip(),
        "arabic_script": "".join(l["char"] for l in letters_detail),
        "transliteration_used": any(l["mode"] == "transliteriert" for l in letters_detail),
        "letter_count": total_letters,
        "abjad_kabir": kabir,
        "abjad_saghir": saghir,
        "luminous_count": luminous_count,
        "dark_count": dark_count,
        "sun_letters": sun_count,
        "moon_letters": total_letters - sun_count,
        "dominant_element": dominant_el,
        "weakest_element": weakest_el,
        "temperament": temp_label,
        "elements": [
            {
                "element": el,
                "count": elem_counts[el],
                "percent": round((elem_counts[el] / total_letters) * 100),
                "abjad_weight": elem_weights[el],
            }
            for el in ("Feuer", "Luft", "Wasser", "Erde")
        ],
        "zodiac_resonance": ZODIAC_SIGNS_12[mod12],
        "planet_resonance": SEVEN_PLANETS_7[mod7],
        "lunar_mansion": f"Station {mod28 + 1}/28 · {mansion_entry['mansion']} ({mansion_entry['char']} {mansion_entry['name']})",
        "spiritual_resonance": SPIRITUAL_RESONANCES.get(kabir),
        "letters": letters_detail,
    }


def calculate_ilm_al_huruf(
    text: str,
    compare_text: str = "",
    system: str = "mashriqi",
) -> dict[str, Any]:
    """Analysiert einen Namen oder Begriff (plus optionalen Vergleichsbegriff) nach Sufi Ilm al-Huruf."""
    sys_key = system.strip().lower()
    if sys_key not in ("mashriqi", "maghribi"):
        raise ValueError("Abjad-System muss 'mashriqi' oder 'maghribi' sein.")

    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("Bitte gib einen Namen oder Begriff zur Buchstaben-Analyse ein.")

    data = _load_abjad_data()
    primary = _analyze_single_term(clean_text, sys_key, data)

    comparison = None
    clean_cmp = (compare_text or "").strip()
    if clean_cmp:
        secondary = _analyze_single_term(clean_cmp, sys_key, data)
        combined_kabir = primary["abjad_kabir"] + secondary["abjad_kabir"]
        combined_saghir = _reduce_1_to_9(combined_kabir)
        el_pair = {primary["dominant_element"], secondary["dominant_element"]}
        if primary["dominant_element"] == secondary["dominant_element"]:
            harmony = "Starker Gleichklang (selbes Kernelement)"
        elif el_pair in ({"Feuer", "Luft"}, {"Wasser", "Erde"}):
            harmony = "Komplementäre Förderung (natürliche Ergänzung)"
        else:
            harmony = "Spannungsreiche Dynamik (schöpferischer Kontrast)"

        comparison = {
            "secondary": secondary,
            "combined_kabir": combined_kabir,
            "combined_saghir": combined_saghir,
            "combined_zodiac": ZODIAC_SIGNS_12[(combined_kabir - 1) % 12],
            "combined_planet": SEVEN_PLANETS_7[(combined_kabir - 1) % 7],
            "element_harmony": harmony,
        }

    return {
        "source": f"Sufi Ilm al-Huruf · {'Maschriqi (Standard-Ost)' if sys_key == 'mashriqi' else 'Maghribi (Nordafrika/Andalusien)'}",
        "meta": data["meta"],
        "system": sys_key,
        "primary": primary,
        "comparison": comparison,
    }
