from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from iztro_py import astro

from src.bazi import compute_true_solar_time
from src.calculator import DEFAULT_EPHE_DIR
from src.geocoding import convert_local_to_utc_and_jd

PALACE_DE: dict[str, str] = {
    "soulPalace": "Lebenspalast (Ming)",
    "siblingsPalace": "Geschwister",
    "spousePalace": "Partnerschaft",
    "childrenPalace": "Kinder & Kreativität",
    "wealthPalace": "Reichtum",
    "healthPalace": "Gesundheit",
    "surfacePalace": "Reisen & Außenwelt",
    "friendsPalace": "Freunde & Netzwerk",
    "careerPalace": "Karriere & Berufung",
    "propertyPalace": "Eigentum & Zuhause",
    "spiritPalace": "Glück & Geist",
    "parentsPalace": "Eltern & Herkunft",
}

PALACE_ZH: dict[str, str] = {
    "soulPalace": "命宫",
    "siblingsPalace": "兄弟宫",
    "spousePalace": "夫妻宫",
    "childrenPalace": "子女宫",
    "wealthPalace": "财帛宫",
    "healthPalace": "疾厄宫",
    "surfacePalace": "迁移宫",
    "friendsPalace": "仆役宫",
    "careerPalace": "官禄宫",
    "propertyPalace": "田宅宫",
    "spiritPalace": "福德宫",
    "parentsPalace": "父母宫",
}

MAJOR_STAR_DE: dict[str, str] = {
    "ziweiMaj": "Zi Wei (Purpurstern)",
    "tianjiMaj": "Tian Ji (Berater)",
    "taiyangMaj": "Tai Yang (Sonne)",
    "wuquMaj": "Wu Qu (Finanz-General)",
    "tiantongMaj": "Tian Tong (Harmonie)",
    "lianzhenMaj": "Lian Zhen (Richter)",
    "tianfuMaj": "Tian Fu (Schatzkammer)",
    "taiyinMaj": "Tai Yin (Mond)",
    "tanlangMaj": "Tan Lang (Gieriger Wolf)",
    "jumenMaj": "Ju Men (Großes Tor)",
    "tianxiangMaj": "Tian Xiang (Minister)",
    "tianliangMaj": "Tian Liang (Weiser)",
    "qishaMaj": "Qi Sha (Sieben Mörder)",
    "pojunMaj": "Po Jun (Zerstörer)",
}

MINOR_STAR_DE: dict[str, str] = {
    "zuofuMin": "Zuo Fu (Linker Helfer)",
    "youbiMin": "You Bi (Rechter Helfer)",
    "wenchangMin": "Wen Chang (Gelehrter)",
    "wenquMin": "Wen Qu (Künstler)",
    "tiankuiMin": "Tian Kui (Tag-Gönner)",
    "tianyueMin": "Tian Yue (Nacht-Gönner)",
    "huoxingMin": "Huo Xing (Feuerstern)",
    "lingxingMin": "Ling Xing (Glockenstern)",
    "dikongMin": "Di Kong (Leere)",
    "dijieMin": "Di Jie (Bruch)",
    "lucunMin": "Lu Cun (Wohlstand)",
    "qingyangMin": "Qing Yang (Schafsklinge)",
    "tuoluoMin": "Tuo Luo (Wirbel)",
    "tianmaMin": "Tian Ma (Himmelspferd)",
}

STEM_DE: dict[str, str] = {
    "jiaHeavenly": "Jia (Holz +)",
    "yiHeavenly": "Yi (Holz -)",
    "bingHeavenly": "Bing (Feuer +)",
    "dingHeavenly": "Ding (Feuer -)",
    "wuHeavenly": "Wu (Erde +)",
    "jiHeavenly": "Ji (Erde -)",
    "gengHeavenly": "Geng (Metall +)",
    "xinHeavenly": "Xin (Metall -)",
    "renHeavenly": "Ren (Wasser +)",
    "guiHeavenly": "Gui (Wasser -)",
}

BRANCH_DE: dict[str, str] = {
    "ziEarthly": "Zi (Ratte)",
    "chouEarthly": "Chou (Büffel)",
    "yinEarthly": "Yin (Tiger)",
    "maoEarthly": "Mao (Hase)",
    "chenEarthly": "Chen (Drache)",
    "siEarthly": "Si (Schlange)",
    "wuEarthly": "Wu (Pferd)",
    "weiEarthly": "Wei (Ziege)",
    "shenEarthly": "Shen (Affe)",
    "youEarthly": "You (Hahn)",
    "xuEarthly": "Xu (Hund)",
    "haiEarthly": "Hai (Schwein)",
}

# Klassische 4x4-Anordnung (Zeile, Spalte) für alle 12 Zweige
BRANCH_GRID_POS: dict[str, tuple[int, int]] = {
    "siEarthly": (0, 0),
    "wuEarthly": (0, 1),
    "weiEarthly": (0, 2),
    "shenEarthly": (0, 3),
    "chenEarthly": (1, 0),
    "youEarthly": (1, 3),
    "maoEarthly": (2, 0),
    "xuEarthly": (2, 3),
    "yinEarthly": (3, 0),
    "chouEarthly": (3, 1),
    "ziEarthly": (3, 2),
    "haiEarthly": (3, 3),
}

BRIGHTNESS_DE: dict[str, str] = {
    "庙": "Tempel (Sehr hell)",
    "旺": "Blüte (Stark)",
    "得": "Günstig",
    "利": "Nützlich",
    "平": "Neutral",
    "不": "Schwach",
    "陷": "Tiefstand",
    "Temple": "Tempel (Sehr hell)",
    "Prosperous": "Blüte (Stark)",
    "Favorable": "Günstig",
    "Beneficial": "Nützlich",
    "Neutral": "Neutral",
    "Unfavorable": "Schwach",
    "Trapped": "Tiefstand",
}

MUTAGEN_DE: dict[str, str] = {
    "禄": "Lu (Fülle)",
    "权": "Quan (Macht)",
    "科": "Ke (Ruhm)",
    "忌": "Ji (Hemmung)",
}

FIVE_ELEMENTS_DE: dict[str, str] = {
    "water 2nd": "Wasser-Büro (2)",
    "wood 3rd": "Holz-Büro (3)",
    "metal 4th": "Metall-Büro (4)",
    "earth 5th": "Erde-Büro (5)",
    "fire 6th": "Feuer-Büro (6)",
    "水二局": "Wasser-Büro (2)",
    "木三局": "Holz-Büro (3)",
    "金四局": "Metall-Büro (4)",
    "土五局": "Erde-Büro (5)",
    "火六局": "Feuer-Büro (6)",
}

ZODIAC_DE: dict[str, str] = {
    "rat": "Ratte",
    "ox": "Büffel",
    "tiger": "Tiger",
    "rabbit": "Hase",
    "dragon": "Drache",
    "snake": "Schlange",
    "horse": "Pferd",
    "sheep": "Ziege",
    "monkey": "Affe",
    "rooster": "Hahn",
    "dog": "Hund",
    "pig": "Schwein",
}


def _translate_star_name(key: str) -> str:
    if key in MAJOR_STAR_DE:
        return MAJOR_STAR_DE[key]
    if key in MINOR_STAR_DE:
        return MINOR_STAR_DE[key]
    return key


def _tst_to_iztro_time_index(hour: int) -> int:
    if hour == 23:
        return 12
    if hour == 0:
        return 0
    return (hour + 1) // 2


def calculate_ziwei(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    gender: str = "weiblich",
    target_year: int | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das Zi-Wei-Dou-Shu-Horoskop (12 Paläste, 14 Hauptsterne, Dekaden & Jahrespalast)."""
    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    tst = compute_true_solar_time(time_info["utc_iso"], float(time_info["jd_ut"]), longitude)
    tst_dt = tst["tst_datetime"]
    time_index = _tst_to_iztro_time_index(tst_dt.hour)

    g_low = gender.strip().lower()
    gender_zh = "男" if g_low in ("männlich", "maennlich", "male", "m", "男") else "女"
    gender_label = "Männlich" if gender_zh == "男" else "Weiblich"

    solar_str = f"{tst_dt.year}-{tst_dt.month}-{tst_dt.day}"
    chart = astro.by_solar(solar_str, time_index, gender_zh, language="en-US")

    t_year = int(target_year) if target_year is not None else datetime.now(timezone.utc).year
    horo = chart.horoscope(f"{t_year}-{month:02d}-{day:02d}")
    yearly_branch_palace_idx = horo.yearly.index
    decadal_palace_idx = horo.decadal.index

    palaces: list[dict[str, Any]] = []
    for p in chart.palaces:
        surr = chart.surrounded_palaces(p.name)
        surrounded_keys = [
            surr.target.name,
            surr.opposite.name,
            surr.wealth.name,
            surr.career.name,
        ]
        major = [
            {
                "key": s.name,
                "name": _translate_star_name(s.name),
                "brightness_raw": s.brightness,
                "brightness": BRIGHTNESS_DE.get(s.brightness or "", s.brightness or "—"),
                "mutagen_raw": s.mutagen,
                "mutagen": MUTAGEN_DE.get(s.mutagen or "", s.mutagen) if s.mutagen else None,
            }
            for s in p.major_stars
        ]
        minor = [
            {
                "key": s.name,
                "name": _translate_star_name(s.name),
                "brightness": BRIGHTNESS_DE.get(s.brightness or "", s.brightness or "—"),
                "mutagen": MUTAGEN_DE.get(s.mutagen or "", s.mutagen) if s.mutagen else None,
            }
            for s in p.minor_stars
        ]
        row, col = BRANCH_GRID_POS.get(p.earthly_branch, (0, 0))
        palaces.append(
            {
                "index": p.index,
                "key": p.name,
                "name": PALACE_DE.get(p.name, p.name),
                "chinese_name": PALACE_ZH.get(p.name, p.name),
                "heavenly_stem": STEM_DE.get(p.heavenly_stem, p.heavenly_stem),
                "earthly_branch_key": p.earthly_branch,
                "earthly_branch": BRANCH_DE.get(p.earthly_branch, p.earthly_branch),
                "grid_row": row,
                "grid_col": col,
                "is_soul_palace": p.name == chart.get_soul_palace().name,
                "is_body_palace": bool(p.is_body_palace),
                "is_original_palace": bool(p.is_original_palace),
                "is_yearly_palace": p.index == yearly_branch_palace_idx,
                "is_decadal_palace": p.index == decadal_palace_idx,
                "decadal_range": list(p.decadal.range) if p.decadal else [],
                "ages": list(p.ages)[:8],
                "major_stars": major,
                "minor_stars": minor,
                "surrounded_keys": surrounded_keys,
            }
        )

    soul_p = chart.get_soul_palace()
    body_p = chart.get_body_palace()
    yearly_mutagens = [
        {"star": _translate_star_name(m), "transformation": label}
        for m, label in zip(horo.yearly.mutagen or [], ["Lu (Fülle)", "Quan (Macht)", "Ke (Ruhm)", "Ji (Hemmung)"])
    ]

    return {
        "source": "Zi Wei Dou Shu (Purpurstern-Astrologie via iztro-py · Wahre Sonnenzeit)",
        "gender": gender_label,
        "true_solar_time": tst["tst_display"],
        "time_index": time_index,
        "chinese_date": chart.chinese_date,
        "lunar_date": chart.lunar_date,
        "raw_lunar_date": {
            "year": chart.raw_lunar_date.year,
            "month": chart.raw_lunar_date.month,
            "day": chart.raw_lunar_date.day,
            "is_leap_month": chart.raw_lunar_date.is_leap_month,
        },
        "zodiac": ZODIAC_DE.get(str(chart.zodiac).lower(), str(chart.zodiac)),
        "five_elements_class": FIVE_ELEMENTS_DE.get(chart.five_elements_class, chart.five_elements_class),
        "soul_star": _translate_star_name(chart.soul),
        "body_star": _translate_star_name(chart.body),
        "soul_palace_name": PALACE_DE.get(soul_p.name, soul_p.name),
        "body_palace_name": PALACE_DE.get(body_p.name, body_p.name),
        "target_year": t_year,
        "yearly_palace_name": PALACE_DE.get(palaces[yearly_branch_palace_idx]["key"], ""),
        "yearly_mutagens": yearly_mutagens,
        "palaces": palaces,
    }
