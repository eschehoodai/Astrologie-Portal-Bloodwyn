"""Säule 2 Engine: Numerologie (Pythagoräisch, Chaldäisch, Gematria, 4 Pinnacles & 3×3-Geburtsmatrix)."""

from __future__ import annotations

import json
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any

NUM_PATH = Path(__file__).resolve().parent.parent / "data" / "numerology_meanings.json"
_NUM_CACHE: dict[str, Any] | None = None

PYTHAGOREAN_MAP: dict[str, int] = {
    "A": 1, "J": 1, "S": 1,
    "B": 2, "K": 2, "T": 2,
    "C": 3, "L": 3, "U": 3,
    "D": 4, "M": 4, "V": 4,
    "E": 5, "N": 5, "W": 5,
    "F": 6, "O": 6, "X": 6,
    "G": 7, "P": 7, "Y": 7,
    "H": 8, "Q": 8, "Z": 8,
    "I": 9, "R": 9,
}

CHALDEAN_MAP: dict[str, int] = {
    "A": 1, "I": 1, "J": 1, "Q": 1, "Y": 1,
    "B": 2, "K": 2, "R": 2,
    "C": 3, "G": 3, "L": 3, "S": 3,
    "D": 4, "M": 4, "T": 4,
    "E": 5, "H": 5, "N": 5, "X": 5,
    "U": 6, "V": 6, "W": 6,
    "O": 7, "Z": 7,
    "F": 8, "P": 8,
}

# Klassische lateinisch-hebräische Mispar-Gadol-Entsprechung für Gematria-Brücke
GEMATRIA_MAP: dict[str, int] = {
    "A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "G": 7, "H": 8, "I": 9,
    "J": 10, "K": 20, "L": 30, "M": 40, "N": 50, "O": 60, "P": 70, "Q": 80, "R": 90,
    "S": 100, "T": 200, "U": 300, "V": 400, "W": 500, "X": 600, "Y": 700, "Z": 800,
}

VOWELS = {"A", "E", "I", "O", "U"}
MASTER_NUMBERS = {11, 22, 33}
KARMIC_DEBTS = {13, 14, 16, 19}


def load_numerology_data() -> dict[str, Any]:
    global _NUM_CACHE
    if _NUM_CACHE is None:
        _NUM_CACHE = json.loads(NUM_PATH.read_text(encoding="utf-8"))
    return _NUM_CACHE


def normalize_name(name: str, umlaut_mode: str = "expand") -> str:
    """Normalisiert deutsche Namen gemäß Umlaut-Standard (AE/OE/UE/SS oder A/O/U/S)."""
    raw = (name or "").strip()
    if umlaut_mode == "simple":
        raw = raw.replace("ß", "S").replace("ẞ", "S")
        s = raw.upper()
        rep = {"Ä": "A", "Ö": "O", "Ü": "U"}
    else:
        raw = raw.replace("ß", "SS").replace("ẞ", "SS")
        s = raw.upper()
        rep = {"Ä": "AE", "Ö": "OE", "Ü": "UE"}
    for k, v in rep.items():
        s = s.replace(k, v)
    # Sonstige Akzente abstreifen (é -> E etc.)
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    return "".join(ch for ch in s if "A" <= ch <= "Z" or ch == " ")


def _reduce_number(n: int, preserve_master: bool = True) -> dict[str, Any]:
    val = abs(int(n))
    chain = [val]
    karmic: int | None = val if val in KARMIC_DEBTS else None
    while val > 9:
        if preserve_master and val in MASTER_NUMBERS:
            break
        val = sum(int(d) for d in str(val))
        chain.append(val)
        if karmic is None and val in KARMIC_DEBTS:
            karmic = val
    return {
        "value": val,
        "raw": chain[0],
        "chain": " → ".join(str(x) for x in chain),
        "is_master": val in MASTER_NUMBERS,
        "karmic_debt": karmic,
    }


def _reduce_single(n: int) -> int:
    val = abs(int(n))
    while val > 9:
        val = sum(int(d) for d in str(val))
    return val


def _enrich(res: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    core = data["core_numbers"].get(str(res["value"]), data["core_numbers"]["1"])
    kd = data["karmic_debts"].get(str(res["karmic_debt"])) if res["karmic_debt"] else None
    return {
        **res,
        "title": core["title"],
        "keywords": core["keywords"],
        "description": core["description"],
        "karmic_debt_info": kd,
    }


def _is_vowel_at(word: str, idx: int) -> bool:
    ch = word[idx]
    if ch in VOWELS:
        return True
    if ch == "Y":
        # Y gilt als Vokal, wenn kein direkter Vokal daneben steht
        prev_v = idx > 0 and word[idx - 1] in VOWELS
        next_v = idx + 1 < len(word) and word[idx + 1] in VOWELS
        return not (prev_v or next_v)
    return False


def calculate_numerology(
    day: int,
    month: int,
    year: int,
    full_name: str = "",
    target_year: int | None = None,
    umlaut_mode: str = "expand",
) -> dict[str, Any]:
    """Berechnet Pythagoräische, Chaldäische & Gematria-Numerologie inkl. 4 Pinnacles & 3×3-Matrix."""
    data = load_numerology_data()
    t_year = int(target_year) if target_year else date.today().year
    u_mode = "simple" if umlaut_mode == "simple" else "expand"

    # 1. Lebenszahl (Komponenten-Methode: Tag + Monat + Jahr reduziert)
    r_day = _reduce_number(day, preserve_master=True)
    r_mon = _reduce_number(month, preserve_master=True)
    r_yr = _reduce_number(sum(int(c) for c in str(year)), preserve_master=True)
    lp_sum = r_day["value"] + r_mon["value"] + r_yr["value"]
    life_path = _enrich(_reduce_number(lp_sum, preserve_master=True), data)
    life_path["components"] = f"Tag {r_day['value']} + Monat {r_mon['value']} + Jahr {r_yr['value']} = {lp_sum}"

    birthday_num = _enrich(_reduce_number(day, preserve_master=True), data)

    # 2. Persönliches Jahr
    py_raw = _reduce_single(day) + _reduce_single(month) + _reduce_single(t_year)
    py_val = _reduce_single(py_raw)
    personal_year = {
        "year": t_year,
        "number": py_val,
        "theme": data["personal_years"][str(py_val)],
    }

    # 3. 4 Lebensgipfel (Pinnacles) & 4 Herausforderungen (Challenges)
    d_s = _reduce_single(day)
    m_s = _reduce_single(month)
    y_s = _reduce_single(year)
    lp_single = _reduce_single(life_path["value"])
    p1_end = 36 - lp_single

    p_specs = [
        (1, f"0 – {p1_end} Jahre", _reduce_number(m_s + d_s, preserve_master=True), abs(m_s - d_s)),
        (2, f"{p1_end + 1} – {p1_end + 9} Jahre", _reduce_number(d_s + y_s, preserve_master=True), abs(d_s - y_s)),
        (3, f"{p1_end + 10} – {p1_end + 18} Jahre", _reduce_number(_reduce_single(m_s + d_s) + _reduce_single(d_s + y_s), preserve_master=True), abs(abs(m_s - d_s) - abs(d_s - y_s))),
        (4, f"ab {p1_end + 19} Jahre", _reduce_number(m_s + y_s, preserve_master=True), abs(m_s - y_s)),
    ]
    pinnacles = []
    for num, span, p_res, chal in p_specs:
        p_enr = _enrich(p_res, data)
        pinnacles.append(
            {
                "index": num,
                "age_span": span,
                "pinnacle_number": p_enr["value"],
                "pinnacle_title": p_enr["title"],
                "pinnacle_keywords": p_enr["keywords"],
                "challenge_number": chal,
            }
        )

    # 4. 3x3 Geburtsmatrix (Pythagoras-Quadrat 1..9 aus DDMMYYYY)
    digits_str = f"{int(day):02d}{int(month):02d}{int(year):04d}"
    counts = {str(d): digits_str.count(str(d)) for d in range(1, 10)}
    birth_matrix = [
        {"digit": d, "count": counts[str(d)], "display": str(d) * counts[str(d)] if counts[str(d)] > 0 else "—"}
        for d in (1, 4, 7, 2, 5, 8, 3, 6, 9)
    ]

    # 5. Namensanalyse (Pythagoräisch + Chaldäisch + Gematria)
    norm = normalize_name(full_name, umlaut_mode=u_mode)
    letters_only = norm.replace(" ", "")
    name_analysis: dict[str, Any] | None = None
    if letters_only:
        pyth_total = 0
        vowel_total = 0
        cons_total = 0
        chald_total = 0
        gem_total = 0
        ord_total = 0
        letter_breakdown = []

        for word in norm.split():
            for idx, ch in enumerate(word):
                pv = PYTHAGOREAN_MAP[ch]
                cv = CHALDEAN_MAP[ch]
                gv = GEMATRIA_MAP[ch]
                ov = ord(ch) - ord("A") + 1
                is_v = _is_vowel_at(word, idx)
                pyth_total += pv
                chald_total += cv
                gem_total += gv
                ord_total += ov
                if is_v:
                    vowel_total += pv
                else:
                    cons_total += pv
                letter_breakdown.append({"letter": ch, "pyth": pv, "chald": cv, "gem": gv, "is_vowel": is_v})

        expression = _enrich(_reduce_number(pyth_total, preserve_master=True), data)
        soul_urge = _enrich(_reduce_number(vowel_total, preserve_master=True), data) if vowel_total > 0 else None
        personality = _enrich(_reduce_number(cons_total, preserve_master=True), data) if cons_total > 0 else None
        maturity = _enrich(_reduce_number(life_path["value"] + expression["value"], preserve_master=True), data)

        chald_red = _reduce_number(chald_total, preserve_master=True)
        chald_comp_key = str(chald_total) if str(chald_total) in data["chaldean_compounds"] else str(sum(int(c) for c in str(chald_total)))
        chald_comp_text = data["chaldean_compounds"].get(chald_comp_key, "Individuelle chaldäische Namensschwingung.")

        name_analysis = {
            "raw_name": full_name.strip(),
            "normalized_name": norm,
            "umlaut_mode": u_mode,
            "expression": expression,
            "soul_urge": soul_urge,
            "personality": personality,
            "maturity": maturity,
            "chaldean": {
                "compound": chald_total,
                "reduced": chald_red["value"],
                "chain": chald_red["chain"],
                "compound_meaning": chald_comp_text,
            },
            "gematria": {
                "ordinal_sum": ord_total,
                "mispar_gadol_sum": gem_total,
                "mispar_reduced": _reduce_single(gem_total),
                "letter_count": len(letters_only),
            },
            "letters": letter_breakdown[:40],
        }

    return {
        "system": "numerology",
        "system_name": "Numerologie (Pythagoräisch, Chaldäisch & Gematria)",
        "date_iso": f"{int(year):04d}-{int(month):02d}-{int(day):02d}",
        "umlaut_mode": u_mode,
        "life_path": life_path,
        "birthday_number": birthday_num,
        "personal_year": personal_year,
        "pinnacles": pinnacles,
        "birth_matrix": birth_matrix,
        "name_analysis": name_analysis,
    }
