"""Chinesische Astrologie (Mondkalender, Chinesisches Neujahr, 12 Tiere, Harmonie-Gruppen & Jahresausblick)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from lunar_python import Lunar, Solar

from src.bazi import STEMS, compute_true_solar_time
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

ANIMAL_MAP: dict[str, dict[str, Any]] = {
    "鼠": {"name": "Ratte", "symbol": "🐀", "element": "Wasser", "polarity": "Yang", "san_he": ["Drache", "Affe"], "liu_he": "Büffel", "chong": "Pferd", "traits": "Geistesgegenwärtig, einfallsreich, gesellig & geschäftstüchtig"},
    "牛": {"name": "Büffel", "symbol": "🐂", "element": "Erde", "polarity": "Yin", "san_he": ["Schlange", "Hahn"], "liu_he": "Ratte", "chong": "Ziege", "traits": "Ausdauernd, zuverlässig, bodenständig & methodisch"},
    "虎": {"name": "Tiger", "symbol": "🐅", "element": "Holz", "polarity": "Yang", "san_he": ["Pferd", "Hund"], "liu_he": "Schwein", "chong": "Affe", "traits": "Mutig, unabhängig, charismatisch & abenteuerlustig"},
    "兔": {"name": "Hase", "symbol": "🐇", "element": "Holz", "polarity": "Yin", "san_he": ["Ziege", "Schwein"], "liu_he": "Hund", "chong": "Hahn", "traits": "Diplomatisch, feinfühlig, ästhetisch & friedliebend"},
    "龙": {"name": "Drache", "symbol": "🐉", "element": "Erde", "polarity": "Yang", "san_he": ["Ratte", "Affe"], "liu_he": "Hahn", "chong": "Hund", "traits": "Visionär, stolz, vital & großmütig"},
    "蛇": {"name": "Schlange", "symbol": "🐍", "element": "Feuer", "polarity": "Yin", "san_he": ["Büffel", "Hahn"], "liu_he": "Affe", "chong": "Schwein", "traits": "Weise, intuitiv, tiefgründig & strategisch"},
    "马": {"name": "Pferd", "symbol": "🐎", "element": "Feuer", "polarity": "Yang", "san_he": ["Tiger", "Hund"], "liu_he": "Ziege", "chong": "Ratte", "traits": "Lebendig, freiheitsliebend, herzlich & direkt"},
    "羊": {"name": "Ziege", "symbol": "🐐", "element": "Erde", "polarity": "Yin", "san_he": ["Hase", "Schwein"], "liu_he": "Pferd", "chong": "Büffel", "traits": "Künstlerisch, mitfühlend, sanft & einfallsreich"},
    "猴": {"name": "Affe", "symbol": "🐒", "element": "Metall", "polarity": "Yang", "san_he": ["Ratte", "Drache"], "liu_he": "Schlange", "chong": "Tiger", "traits": "Witzig, neugierig, flexibel & technisch begabt"},
    "鸡": {"name": "Hahn", "symbol": "🐓", "element": "Metall", "polarity": "Yin", "san_he": ["Büffel", "Schlange"], "liu_he": "Drache", "chong": "Hase", "traits": "Präzise, stolz, wachsam & pflichtbewusst"},
    "狗": {"name": "Hund", "symbol": "🐕", "element": "Erde", "polarity": "Yang", "san_he": ["Tiger", "Pferd"], "liu_he": "Hase", "chong": "Drache", "traits": "Loyal, gerechtigkeitsliebend, ehrlich & beschützend"},
    "猪": {"name": "Schwein", "symbol": "🐖", "element": "Wasser", "polarity": "Yin", "san_he": ["Hase", "Ziege"], "liu_he": "Tiger", "chong": "Schlange", "traits": "Großzügig, herzlich, genussfähig & ehrlich"},
}

DEFAULT_ANIMAL = {"name": "Unbekannt", "symbol": "✨", "element": "Erde", "polarity": "Yang", "san_he": [], "liu_he": "", "chong": "", "traits": ""}


def _stem_info(gan_char: str) -> dict[str, str]:
    info = STEMS.get(gan_char)
    if info:
        return info
    return {"name_de": gan_char, "element": "Erde", "polarity": "Yang"}


def _year_relationship(birth_animal: dict[str, Any], target_animal_name: str) -> tuple[str, str]:
    if target_animal_name == birth_animal["name"]:
        return "Ben Ming Nian (Eigenes Tierjahr / Tai Sui)", "Besonderes Wende- und Prüfungsjahr; Fokus auf Ruhe und Achtsamkeit."
    if target_animal_name in birth_animal["san_he"]:
        return "San He (Große Harmonie · Trine-Allianz)", "Sehr unterstützende Jahresenergie für Kooperation, Rückenwind und Wachstum."
    if target_animal_name == birth_animal["liu_he"]:
        return "Liu He (Geheimer Freund · Sechsfache Harmonie)", "Vertrauensvolle Begegnungen, stille Hilfe und harmonischer Fluss."
    if target_animal_name == birth_animal["chong"]:
        return "Chong (Gegenüber / Dynamischer Wandel)", "Ein Jahr der Bewegung, Umbrüche und bewussten Neuausrichtung."
    return "Neutral / Ausgewogen", "Freier Gestaltungsraum ohne starke harmonische oder konflikthafte Spannung."


def calculate_chinese_astro(
    utc_iso: str,
    jd_ut: float,
    longitude: float,
    gender: str = "female",
    target_year: int = 2026,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet chinesische Mondkalender-Astrologie (Mond-Neujahr, 4 Tiere, Elemente & Jahresausblick)."""
    ensure_ephemeris_files(Path(ephe_path).resolve())
    tst = compute_true_solar_time(utc_iso, jd_ut, longitude)
    tst_dt = tst["tst_datetime"]

    solar = Solar.fromYmdHms(tst_dt.year, tst_dt.month, tst_dt.day, tst_dt.hour, tst_dt.minute, tst_dt.second)
    lunar = solar.getLunar()

    lunar_year = int(lunar.getYear())
    lunar_month = int(lunar.getMonth())
    lunar_day = int(lunar.getDay())
    is_leap_month = lunar_month < 0

    cny_solar = Lunar.fromYmd(lunar_year, 1, 1).getSolar()
    cny_date = cny_solar.toYmd()
    greg_year = tst_dt.year
    before_cny = lunar_year < greg_year

    year_gz = lunar.getYearInGanZhi()
    year_stem = _stem_info(year_gz[0])
    year_animal = ANIMAL_MAP.get(lunar.getYearShengXiao(), DEFAULT_ANIMAL)
    month_animal = ANIMAL_MAP.get(lunar.getMonthShengXiao(), DEFAULT_ANIMAL)
    day_animal = ANIMAL_MAP.get(lunar.getDayShengXiao(), DEFAULT_ANIMAL)
    hour_animal = ANIMAL_MAP.get(lunar.getTimeShengXiao(), DEFAULT_ANIMAL)

    # Zieljahr-Tier bestimmen (Mitte des Zieljahres garantiert nach Mond-Neujahr)
    target_lunar = Solar.fromYmdHms(int(target_year), 6, 15, 12, 0, 0).getLunar()
    target_gz = target_lunar.getYearInGanZhi()
    target_stem = _stem_info(target_gz[0])
    target_animal = ANIMAL_MAP.get(target_lunar.getYearShengXiao(), DEFAULT_ANIMAL)
    target_cny = Lunar.fromYmd(int(target_year), 1, 1).getSolar().toYmd()
    rel_label, rel_desc = _year_relationship(year_animal, target_animal["name"])

    four_animals = [
        {"domain": "Jahr (Außenwelt & Generation)", "animal": year_animal["name"], "symbol": year_animal["symbol"], "element": year_stem["element"], "polarity": year_stem["polarity"], "traits": year_animal["traits"]},
        {"domain": "Monat (Beruf & Eltern)", "animal": month_animal["name"], "symbol": month_animal["symbol"], "element": month_animal["element"], "polarity": month_animal["polarity"], "traits": month_animal["traits"]},
        {"domain": "Tag (Inneres Selbst & Ehe)", "animal": day_animal["name"], "symbol": day_animal["symbol"], "element": day_animal["element"], "polarity": day_animal["polarity"], "traits": day_animal["traits"]},
        {"domain": "Stunde (Kinder, Träume & Alter)", "animal": hour_animal["name"], "symbol": hour_animal["symbol"], "element": hour_animal["element"], "polarity": hour_animal["polarity"], "traits": hour_animal["traits"]},
    ]

    return {
        "source": "lunar-python · Chinesischer Mondkalender & Wahre Sonnenzeit",
        "gender": "Weiblich" if str(gender).lower() == "female" else "Männlich",
        "true_solar_time": tst["tst_display"],
        "lunar_date": {
            "year": lunar_year,
            "month": abs(lunar_month),
            "day": lunar_day,
            "is_leap_month": is_leap_month,
            "display": f"{abs(lunar_month)}. {'Schalt-' if is_leap_month else ''}Mondmonat, Tag {lunar_day} (Jahr {lunar_year})",
            "chinese_new_year_date": cny_date,
            "born_before_cny": before_cny,
        },
        "year_sign": {
            "gan_zhi": year_gz,
            "animal": year_animal["name"],
            "symbol": year_animal["symbol"],
            "element": year_stem["element"],
            "polarity": year_stem["polarity"],
            "full_title": f"{year_stem['polarity']}-{year_stem['element']}-{year_animal['name']}",
            "traits": year_animal["traits"],
        },
        "compatibility": {
            "san_he": year_animal["san_he"],
            "liu_he": year_animal["liu_he"],
            "chong": year_animal["chong"],
        },
        "four_animals": four_animals,
        "year_outlook": {
            "target_year": int(target_year),
            "chinese_new_year_date": target_cny,
            "gan_zhi": target_gz,
            "full_title": f"{target_stem['polarity']}-{target_stem['element']}-{target_animal['name']}",
            "symbol": target_animal["symbol"],
            "relationship": rel_label,
            "description": rel_desc,
        },
    }
