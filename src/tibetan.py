"""Tibetische Astrologie Engine: Nagtsi (Elementar-Astrologie) & Kartsi (Phugpa-Kalender).

Teil A – Nagtsi: Tierzeichen, 5 Elemente, Polarität, Mewa (Lo-Shu-Quadrat), Parkha (8 Trigramme)
und die 5 persönlichen Kräfte (Sog, Lu, Wangtang, Lungta, La) inkl. Jahresbilanz.

Teil B – Kartsi: Schlanke Eigenimplementierung des Phugpa-Kalenders nach den von Edward Henning
(kalacakra.org) dokumentierten und von Svante Janson ("Tibetan Calendar Mathematics", 2007)
formalisierten Formeln (Epoche E806: Y0=806, M0=3, β*=61, β=123). Mondmonate inkl. Schaltmonate,
Mondtage (Tithi) inkl. ausgelassener und doppelter Tage.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from fractions import Fraction
from typing import Any

# ---------------------------------------------------------------------------
# Kartsi – Phugpa-Kalenderkonstanten (Janson, Epoche E806)
# ---------------------------------------------------------------------------
YEAR_DIFF = 127  # Tibetisches Jahr = westliches Jahr + 127
RABJUNG_BEGINNING = 1027
YEAR0 = 806
MONTH0 = 3
BETA_STAR = 61
BETA = 123

M1 = Fraction(167025, 5656)
M2 = M1 / 30
M0 = 2015501 + Fraction(4783, 5656)
S1 = Fraction(65, 804)
S2 = S1 / 30
S0 = Fraction(743, 804)
A1 = Fraction(253, 3528)
A2 = Fraction(1, 28)
A0 = Fraction(475, 3528)
MOON_TAB = (0, 5, 10, 15, 19, 22, 24, 25)
SUN_TAB = (0, 6, 10, 11)


def _frac(x: Fraction) -> Fraction:
    return x - math.floor(x)


def _moon_tab_int(i: int) -> int:
    i %= 28
    if i <= 7:
        return MOON_TAB[i]
    if i <= 14:
        return MOON_TAB[14 - i]
    if i <= 21:
        return -MOON_TAB[i - 14]
    return -MOON_TAB[28 - i]


def _sun_tab_int(i: int) -> int:
    i %= 12
    if i <= 3:
        return SUN_TAB[i]
    if i <= 6:
        return SUN_TAB[6 - i]
    if i <= 9:
        return -SUN_TAB[i - 6]
    return -SUN_TAB[12 - i]


def _interp(tab_fn, x: Fraction) -> Fraction:
    lo = math.floor(x)
    a = Fraction(tab_fn(lo))
    f = x - lo
    if f:
        b = Fraction(tab_fn(lo + 1))
        a += (b - a) * f
    return a


def true_date(day: int, month_count: int) -> Fraction:
    """Wahres Datum (Julianischer Tag, gebrochen) am Ende des Mondtags `day` im Monat `month_count`."""
    mean_date = month_count * M1 + day * M2 + M0
    moon_anomaly = month_count * A1 + day * A2 + A0
    mean_sun = month_count * S1 + day * S2 + S0
    moon_equ = _interp(_moon_tab_int, 28 * _frac(moon_anomaly))
    sun_equ = _interp(_sun_tab_int, 12 * _frac(mean_sun - Fraction(1, 4)))
    return mean_date + moon_equ / 60 - sun_equ / 60


def jdn_from_day_count(day_count: int) -> int:
    """Julianische Tagesnummer (JDN) des Kalendertags, an dem der fortlaufende Mondtag endet."""
    month_count = (day_count - 1) // 30
    day = day_count % 30 or 30
    return math.floor(true_date(day, month_count))


def is_doubled_month(tib_year: int, month: int) -> bool:
    """True, wenn dem Monat ein Schaltmonat gleichen Namens vorausgeht."""
    mp = 12 * (tib_year - YEAR_DIFF - YEAR0) + month
    return (2 * mp) % 65 in (BETA % 65, (BETA + 1) % 65)


def month_count_from_tibetan(tib_year: int, month: int, is_leap_month: bool = False) -> int:
    w_year = tib_year - YEAR_DIFF
    solar_month = 12 * (w_year - YEAR0) + month - MONTH0
    leap = 1 if (is_leap_month and is_doubled_month(tib_year, month)) else 0
    return math.floor(Fraction(67 * solar_month + BETA_STAR + 17, 65)) - leap


def month_from_month_count(month_count: int) -> dict[str, Any]:
    x = math.ceil(Fraction(65 * month_count + BETA, 67))
    t_month = x % 12 or 12
    t_year = math.ceil(Fraction(x, 12)) - 1 + YEAR0 + YEAR_DIFF
    is_leap = math.ceil(Fraction(65 * (month_count + 1) + BETA, 67)) == x
    return {"year": t_year, "month": t_month, "is_leap_month": is_leap}


def jdn_from_tibetan(tib_year: int, month: int, is_leap_month: bool, day: int) -> int:
    return math.floor(true_date(day, month_count_from_tibetan(tib_year, month, is_leap_month)))


def date_to_jdn(d: date) -> int:
    return d.toordinal() + 1721425


def jdn_to_date(jdn: int) -> date:
    return date.fromordinal(jdn - 1721425)


def losar_jdn(tib_year: int) -> int:
    """Losar (tibetisches Neujahr) = Tag nach dem 30. Tag des 12. Monats des Vorjahres."""
    return jdn_from_tibetan(tib_year - 1, 12, False, 30) + 1


def tibetan_date_from_western(d: date) -> dict[str, Any]:
    """Wandelt ein westliches Kalenderdatum in das Phugpa-Datum (Jahr, Monat, Mondtag) um."""
    jdn = date_to_jdn(d)
    approx_month = math.floor((jdn - M0) / M1)
    lo = 30 * (approx_month - 2) + 1
    hi = 30 * (approx_month + 3)
    # Binärsuche: kleinster fortlaufender Mondtag D mit jdn_from_day_count(D) >= jdn
    while lo < hi:
        mid = (lo + hi) // 2
        if jdn_from_day_count(mid) < jdn:
            lo = mid + 1
        else:
            hi = mid
    day_count = lo
    end_jdn = jdn_from_day_count(day_count)
    prev_jdn = jdn_from_day_count(day_count - 1)
    month_count = (day_count - 1) // 30
    tib_day = day_count % 30 or 30
    m = month_from_month_count(month_count)
    is_doubled_day = end_jdn == prev_jdn + 2
    is_leap_day = is_doubled_day and jdn == end_jdn - 1
    skipped_before = prev_jdn == jdn_from_day_count(day_count - 2)
    return {
        "tib_year": m["year"],
        "month": m["month"],
        "is_leap_month": m["is_leap_month"],
        "day": tib_day,
        "is_doubled_day": is_doubled_day,
        "is_leap_day": is_leap_day,
        "previous_day_skipped": skipped_before,
        "month_count": month_count,
        "jdn": jdn,
    }


# ---------------------------------------------------------------------------
# Nagtsi – Elemente, Tiere, Mewa, Parkha, 5 Kräfte
# ---------------------------------------------------------------------------
ELEMENTS = ("Holz", "Feuer", "Erde", "Eisen", "Wasser")
ELEMENT_SYMBOLS = {"Holz": "🌳", "Feuer": "🔥", "Erde": "⛰️", "Eisen": "⚔️", "Wasser": "💧"}
GENERATES = {"Holz": "Feuer", "Feuer": "Erde", "Erde": "Eisen", "Eisen": "Wasser", "Wasser": "Holz"}
MOTHER_OF = {v: k for k, v in GENERATES.items()}
CONTROLS = {"Holz": "Erde", "Erde": "Wasser", "Wasser": "Feuer", "Feuer": "Eisen", "Eisen": "Holz"}

# Tibetische Reihenfolge der 12 Tiere (Maus-Jahr 1984)
ANIMALS: tuple[dict[str, str], ...] = (
    {"name": "Maus", "tibetan": "Byi ba", "symbol": "🐭", "element": "Wasser"},
    {"name": "Ochse", "tibetan": "Glang", "symbol": "🐂", "element": "Erde"},
    {"name": "Tiger", "tibetan": "sTag", "symbol": "🐅", "element": "Holz"},
    {"name": "Hase", "tibetan": "Yos", "symbol": "🐇", "element": "Holz"},
    {"name": "Drache", "tibetan": "’Brug", "symbol": "🐉", "element": "Erde"},
    {"name": "Schlange", "tibetan": "sBrul", "symbol": "🐍", "element": "Feuer"},
    {"name": "Pferd", "tibetan": "rTa", "symbol": "🐎", "element": "Feuer"},
    {"name": "Schaf", "tibetan": "Lug", "symbol": "🐑", "element": "Erde"},
    {"name": "Affe", "tibetan": "sPre’u", "symbol": "🐒", "element": "Eisen"},
    {"name": "Vogel", "tibetan": "Bya", "symbol": "🐦", "element": "Eisen"},
    {"name": "Hund", "tibetan": "Khyi", "symbol": "🐕", "element": "Erde"},
    {"name": "Schwein", "tibetan": "Phag", "symbol": "🐖", "element": "Wasser"},
)

# Lungta (Windpferd) nach Tier-Dreiergruppen
LUNGTA_BY_ANIMAL = {
    "Maus": "Holz", "Drache": "Holz", "Affe": "Holz",
    "Ochse": "Wasser", "Schlange": "Wasser", "Vogel": "Wasser",
    "Tiger": "Eisen", "Pferd": "Eisen", "Hund": "Eisen",
    "Hase": "Feuer", "Schaf": "Feuer", "Schwein": "Feuer",
}

# Klang-Element (Lu / Körper) der 30 Jahres-Paare im 60er-Zyklus (Nayin-Reihe)
LU_ELEMENT_PAIRS = (
    "Eisen", "Feuer", "Holz", "Erde", "Eisen", "Feuer", "Wasser", "Erde", "Eisen", "Holz",
    "Wasser", "Erde", "Feuer", "Holz", "Wasser", "Eisen", "Feuer", "Holz", "Erde", "Eisen",
    "Feuer", "Wasser", "Erde", "Eisen", "Holz", "Wasser", "Erde", "Feuer", "Holz", "Wasser",
)

MEWA_INFO = {
    1: {"color": "Weiß", "element": "Eisen", "hex": "#f1f5f9"},
    2: {"color": "Schwarz", "element": "Wasser", "hex": "#1f2937"},
    3: {"color": "Blau", "element": "Wasser", "hex": "#3b82f6"},
    4: {"color": "Grün", "element": "Holz", "hex": "#22c55e"},
    5: {"color": "Gelb", "element": "Erde", "hex": "#eab308"},
    6: {"color": "Weiß", "element": "Eisen", "hex": "#e2e8f0"},
    7: {"color": "Rot", "element": "Feuer", "hex": "#ef4444"},
    8: {"color": "Weiß", "element": "Eisen", "hex": "#cbd5e1"},
    9: {"color": "Rotbraun", "element": "Feuer", "hex": "#9f1239"},
}

# Lo-Shu-Grundquadrat (Süden oben, tibetische Darstellung): Zeilen [SO, S, SW], [O, Z, W], [NO, N, NW]
LO_SHU_BASE = ((4, 9, 2), (3, 5, 7), (8, 1, 6))
LO_SHU_DIRECTIONS = (("Südost", "Süd", "Südwest"), ("Ost", "Zentrum", "West"), ("Nordost", "Nord", "Nordwest"))

PARKHAS = {
    "Li": {"trigram": "☲", "element": "Feuer", "direction": "Süd", "meaning": "Klarheit, Ausstrahlung, Erkenntnis"},
    "Khon": {"trigram": "☷", "element": "Erde", "direction": "Südwest", "meaning": "Empfänglichkeit, Fürsorge, Mutterprinzip"},
    "Dha": {"trigram": "☱", "element": "Eisen", "direction": "West", "meaning": "Freude, Kommunikation, offener See"},
    "Khen": {"trigram": "☰", "element": "Himmel / Eisen", "direction": "Nordwest", "meaning": "Schöpferkraft, Führung, Vaterprinzip"},
    "Kham": {"trigram": "☵", "element": "Wasser", "direction": "Nord", "meaning": "Tiefe, Intuition, Wandlung durch Herausforderung"},
    "Gin": {"trigram": "☶", "element": "Berg / Erde", "direction": "Nordost", "meaning": "Stille, Beständigkeit, Innehalten"},
    "Zin": {"trigram": "☳", "element": "Holz (Donner)", "direction": "Ost", "meaning": "Aufbruch, Bewegung, Initiative"},
    "Zon": {"trigram": "☴", "element": "Holz (Wind)", "direction": "Südost", "meaning": "Sanftes Durchdringen, Wachstum, Diplomatie"},
}
MEWA_TO_PARKHA = {1: "Kham", 2: "Khon", 3: "Zin", 4: "Zon", 5: None, 6: "Khen", 7: "Dha", 8: "Gin", 9: "Li"}
PARKHA_MALE_SEQ = ("Li", "Khon", "Dha", "Khen", "Kham", "Gin", "Zin", "Zon")
PARKHA_FEMALE_SEQ = ("Kham", "Khen", "Dha", "Khon", "Li", "Zon", "Zin", "Gin")

FORCE_META = {
    "sog": {"name": "Sog", "label": "Lebenskraft", "tibetan": "srog"},
    "lu": {"name": "Lu", "label": "Körper & Gesundheit", "tibetan": "lus"},
    "wangtang": {"name": "Wangtang", "label": "Macht & Wohlstand", "tibetan": "dbang thang"},
    "lungta": {"name": "Lungta", "label": "Windpferd & Glück", "tibetan": "rlung rta"},
    "la": {"name": "La", "label": "Seelenkraft", "tibetan": "bla"},
}

WEEKDAYS = (
    {"name": "Sonntag", "tibetan": "gZa’ nyi ma", "planet": "Sonne", "element": "Feuer"},
    {"name": "Montag", "tibetan": "gZa’ zla ba", "planet": "Mond", "element": "Wasser"},
    {"name": "Dienstag", "tibetan": "gZa’ mig dmar", "planet": "Mars", "element": "Feuer"},
    {"name": "Mittwoch", "tibetan": "gZa’ lhag pa", "planet": "Merkur", "element": "Wasser"},
    {"name": "Donnerstag", "tibetan": "gZa’ phur bu", "planet": "Jupiter", "element": "Holz"},
    {"name": "Freitag", "tibetan": "gZa’ pa sangs", "planet": "Venus", "element": "Eisen"},
    {"name": "Samstag", "tibetan": "gZa’ spen pa", "planet": "Saturn", "element": "Erde"},
)

TITHI_GROUPS = {
    1: ("Nanda · dGa’ ba", "Freude – gut für Feste, Begegnungen & Neubeginn"),
    2: ("Bhadra · bZang po", "Güte – gut für heilsame, aufbauende Tätigkeiten"),
    3: ("Jaya · rGyal ba", "Sieg – gut für Durchsetzung & das Überwinden von Hindernissen"),
    4: ("Rikta · sTong pa", "Leere – eher für Loslassen, Reinigung & Rückzug geeignet"),
    0: ("Purna · rDzogs pa", "Vollendung – gut für Abschlüsse, Ernte & Vollendung"),
}

SPECIAL_DAYS = {
    8: "Medizin-Buddha- & Tara-Tag",
    10: "Guru-Rinpoche-Tag (Padmasambhava)",
    15: "Vollmond · Amitabha-Tag",
    25: "Dakini-Tag",
    29: "Dharmapala-Tag (Schützer)",
    30: "Neumond · Buddha-Shakyamuni-Tag",
}
DUCHEN = {
    (1, 15): "Chotrul Düchen – Tag der Wunder",
    (4, 15): "Saga Dawa Düchen – Geburt, Erleuchtung & Parinirvana Buddhas",
    (6, 4): "Chökhor Düchen – erstes Drehen des Dharma-Rades",
    (9, 22): "Lhabab Düchen – Herabkunft Buddhas aus dem Götterhimmel",
}


def _relation(natal: str, current: str) -> tuple[str, int]:
    """Beziehung des Jahres-Elements zum Geburts-Element (Mutter/Freund/Kind/Feind) mit Stärkewert 0–100."""
    if current == natal:
        return "Gleiches Element (stabil)", 75
    if GENERATES[current] == natal:
        return "Mutter (nährend)", 95
    if GENERATES[natal] == current:
        return "Kind (zehrend)", 50
    if CONTROLS[natal] == current:
        return "Freund (beherrscht)", 60
    return "Feind (schwächend)", 20


def year_attributes(w_year: int) -> dict[str, Any]:
    """Element, Tier, Polarität, Rabjung-Position, Mewa & Kräfte-Elemente eines (tibetisch beginnenden) Jahres."""
    cyc = (w_year - 4) % 60
    animal = ANIMALS[(w_year - 4) % 12]
    element = ELEMENTS[((w_year - 4) % 10) // 2]
    polarity = "Männlich (Yang)" if w_year % 2 == 0 else "Weiblich (Yin)"
    mewa = ((1990 - w_year) % 9) + 1
    sog = animal["element"]
    return {
        "western_year": w_year,
        "tibetan_year": w_year + YEAR_DIFF,
        "rabjung": (w_year - RABJUNG_BEGINNING) // 60 + 1,
        "year_in_rabjung": (w_year - RABJUNG_BEGINNING) % 60 + 1,
        "animal": animal,
        "element": element,
        "polarity": polarity,
        "title": f"{element}-{animal['name']} ({'männlich' if w_year % 2 == 0 else 'weiblich'})",
        "mewa": mewa,
        "forces": {
            "sog": sog,
            "lu": LU_ELEMENT_PAIRS[cyc // 2],
            "wangtang": element,
            "lungta": LUNGTA_BY_ANIMAL[animal["name"]],
            "la": MOTHER_OF[sog],
        },
    }


def mewa_square(center: int) -> list[list[dict[str, Any]]]:
    """Magisches Lo-Shu-Quadrat mit der Geburts-Mewa im Zentrum."""
    grid = []
    for r, row in enumerate(LO_SHU_BASE):
        out = []
        for c, base in enumerate(row):
            n = ((base - 5 + center - 1) % 9) + 1
            out.append({"number": n, "direction": LO_SHU_DIRECTIONS[r][c], **MEWA_INFO[n]})
        grid.append(out)
    return grid


def _parkha_dict(name: str) -> dict[str, Any]:
    return {"name": name, **PARKHAS[name]}


def _format_tib_date(td: dict[str, Any]) -> str:
    leap_m = "Schalt-" if td["is_leap_month"] else ""
    leap_d = " (erster des doppelten Tages)" if td["is_leap_day"] else ""
    return f"{td['day']}. Tag des {leap_m}{td['month']}. Monats, Jahr {td['tib_year']}{leap_d}"


def kartsi_day(d: date, natal_forces: dict[str, str] | None = None) -> dict[str, Any]:
    """Phugpa-Kalenderdaten & buddhistische Tagesqualität für einen Kalendertag."""
    td = tibetan_date_from_western(d)
    weekday = WEEKDAYS[(td["jdn"] + 1) % 7]
    group_name, group_desc = TITHI_GROUPS[td["day"] % 5]
    special = []
    if td["day"] in SPECIAL_DAYS:
        special.append(SPECIAL_DAYS[td["day"]])
    if not td["is_leap_month"] and (td["month"], td["day"]) in DUCHEN:
        special.append(DUCHEN[(td["month"], td["day"])])
    if td["month"] == 1 and td["day"] == 1 and not td["is_leap_month"]:
        special.append("Losar – Tibetisches Neujahr")

    personal = None
    if natal_forces:
        wd_el = weekday["element"]
        if wd_el == natal_forces["la"]:
            personal = ("La-Tag (Seelentag)", "sehr günstig")
        elif wd_el == natal_forces["sog"]:
            personal = ("Sog-Tag (Lebenskraft-Tag)", "günstig")
        elif CONTROLS[wd_el] == natal_forces["sog"]:
            personal = ("Shed-Tag (Hindernistag)", "ungünstig")
        else:
            personal = ("Neutraler Wochentag", "neutral")

    return {
        "western_date": d.isoformat(),
        "tibetan_year": td["tib_year"],
        "month": td["month"],
        "is_leap_month": td["is_leap_month"],
        "lunar_day": td["day"],
        "is_doubled_day": td["is_doubled_day"],
        "is_leap_day": td["is_leap_day"],
        "previous_day_skipped": td["previous_day_skipped"],
        "display": _format_tib_date(td),
        "weekday": weekday,
        "tithi_group": {"name": group_name, "description": group_desc},
        "special_days": special,
        "personal_day": {"type": personal[0], "quality": personal[1]} if personal else None,
        "month_doubled": is_doubled_month(td["tib_year"], td["month"]),
        "waxing": td["day"] <= 15,
    }


def calculate_tibetan(
    year: int,
    month: int,
    day: int,
    gender: str = "female",
    target_date: str | None = None,
) -> dict[str, Any]:
    """Berechnet Nagtsi (Elementar-Astrologie) und Kartsi (Phugpa-Kalender) für ein lokales Geburtsdatum."""
    birth = date(int(year), int(month), int(day))
    is_male = str(gender).strip().lower() in ("male", "m", "männlich", "mann")
    target = date.fromisoformat(target_date) if target_date else date.today()

    birth_td = tibetan_date_from_western(birth)
    birth_w_year = birth_td["tib_year"] - YEAR_DIFF  # Jahr ab Losar
    natal = year_attributes(birth_w_year)

    target_td = tibetan_date_from_western(target)
    target_w_year = target_td["tib_year"] - YEAR_DIFF
    current = year_attributes(target_w_year)

    # Mewa & Parkha
    birth_mewa = natal["mewa"]
    female_number = ((birth_w_year - 1990 + 4) % 9) + 1
    birth_parkha_num = birth_mewa if is_male else female_number
    birth_parkha = MEWA_TO_PARKHA[birth_parkha_num] or ("Khon" if is_male else "Gin")
    tib_age = target_w_year - birth_w_year + 1  # Tibetisches Alter: 1 bei Geburt
    seq = PARKHA_MALE_SEQ if is_male else PARKHA_FEMALE_SEQ
    year_parkha = seq[(max(tib_age, 1) - 1) % 8]

    # 5 Kräfte inkl. Jahresbilanz
    forces = []
    for key, meta in FORCE_META.items():
        natal_el = natal["forces"][key]
        year_el = current["forces"][key]
        rel, score = _relation(natal_el, year_el)
        forces.append(
            {
                "key": key,
                **meta,
                "element": natal_el,
                "element_symbol": ELEMENT_SYMBOLS[natal_el],
                "year_element": year_el,
                "relationship": rel,
                "strength": score,
            }
        )

    losar_this = jdn_to_date(losar_jdn(target_td["tib_year"]))
    losar_next = jdn_to_date(losar_jdn(target_td["tib_year"] + 1))
    born_before_losar = birth_w_year < birth.year

    return {
        "source": "Nagtsi (Elementar-Astrologie) & Kartsi (Phugpa-Kalender nach Henning/Janson)",
        "gender": "Männlich" if is_male else "Weiblich",
        "nagtsi": {
            "birth_year": natal,
            "born_before_losar": born_before_losar,
            "birth_losar": jdn_to_date(losar_jdn(birth_td["tib_year"])).isoformat(),
            "mewa": {
                "number": birth_mewa,
                **MEWA_INFO[birth_mewa],
                "square": mewa_square(birth_mewa),
            },
            "parkha": {
                "birth": _parkha_dict(birth_parkha),
                "birth_method": "Lo-Shu-Trigramm der Geburtszahl (Frauen: gegenläufige Zahl)",
                "current_year": _parkha_dict(year_parkha),
                "current_method": f"Lebensjahres-Parkha (Tibetisches Alter {tib_age}, {'Li im Uhrzeigersinn' if is_male else 'Kham gegen den Uhrzeigersinn'})",
            },
            "forces": forces,
        },
        "year_outlook": {
            "target_date": target.isoformat(),
            "tibetan_age": tib_age,
            "current_year": current,
            "losar": losar_this.isoformat(),
            "next_losar": losar_next.isoformat(),
            "current_mewa": {"number": current["mewa"], **MEWA_INFO[current["mewa"]]},
        },
        "kartsi": {
            "birth_day": kartsi_day(birth, natal["forces"]),
            "target_day": kartsi_day(target, natal["forces"]),
            "calendar_note": "Phugpa-Tradition: Mondmonate mit Schaltmonaten, Mondtage (Tithi) mit ausgelassenen und doppelten Tagen.",
        },
    }
