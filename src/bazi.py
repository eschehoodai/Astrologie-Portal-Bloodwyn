"""BaZi (Vier Säulen des Schicksals) Engine auf Basis von Swiss Ephemeris & lunar-python."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from lunar_python import Solar
import swisseph as swe

from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

# 10 Himmelsstämme (Tian Gan 天干)
STEMS: dict[str, dict[str, str]] = {
    "甲": {"pinyin": "Jia", "element": "Holz", "polarity": "Yang", "name_de": "Yang-Holz (Baum)"},
    "乙": {"pinyin": "Yi", "element": "Holz", "polarity": "Yin", "name_de": "Yin-Holz (Blume)"},
    "丙": {"pinyin": "Bing", "element": "Feuer", "polarity": "Yang", "name_de": "Yang-Feuer (Sonne)"},
    "丁": {"pinyin": "Ding", "element": "Feuer", "polarity": "Yin", "name_de": "Yin-Feuer (Flamme)"},
    "戊": {"pinyin": "Wu", "element": "Erde", "polarity": "Yang", "name_de": "Yang-Erde (Berg)"},
    "己": {"pinyin": "Ji", "element": "Erde", "polarity": "Yin", "name_de": "Yin-Erde (Gartenerde)"},
    "庚": {"pinyin": "Geng", "element": "Metall", "polarity": "Yang", "name_de": "Yang-Metall (Schwert)"},
    "辛": {"pinyin": "Xin", "element": "Metall", "polarity": "Yin", "name_de": "Yin-Metall (Juwel)"},
    "壬": {"pinyin": "Ren", "element": "Wasser", "polarity": "Yang", "name_de": "Yang-Wasser (Ozean)"},
    "癸": {"pinyin": "Gui", "element": "Wasser", "polarity": "Yin", "name_de": "Yin-Wasser (Regen)"},
}

# 12 Erdzweige (Di Zhi 地支)
BRANCHES: dict[str, dict[str, str]] = {
    "子": {"pinyin": "Zi", "animal": "Ratte", "element": "Wasser", "polarity": "Yang"},
    "丑": {"pinyin": "Chou", "animal": "Büffel", "element": "Erde", "polarity": "Yin"},
    "寅": {"pinyin": "Yin", "animal": "Tiger", "element": "Holz", "polarity": "Yang"},
    "卯": {"pinyin": "Mao", "animal": "Hase", "element": "Holz", "polarity": "Yin"},
    "辰": {"pinyin": "Chen", "animal": "Drache", "element": "Erde", "polarity": "Yang"},
    "巳": {"pinyin": "Si", "animal": "Schlange", "element": "Feuer", "polarity": "Yin"},
    "午": {"pinyin": "Wu", "animal": "Pferd", "element": "Feuer", "polarity": "Yang"},
    "未": {"pinyin": "Wei", "animal": "Ziege", "element": "Erde", "polarity": "Yin"},
    "申": {"pinyin": "Shen", "animal": "Affe", "element": "Metall", "polarity": "Yang"},
    "酉": {"pinyin": "You", "animal": "Hahn", "element": "Metall", "polarity": "Yin"},
    "戌": {"pinyin": "Xu", "animal": "Hund", "element": "Erde", "polarity": "Yang"},
    "亥": {"pinyin": "Hai", "animal": "Schwein", "element": "Wasser", "polarity": "Yin"},
}

SHISHEN_DE: dict[str, str] = {
    "比肩": "Gleichgesinnter (Freund)",
    "劫财": "Rivale (Wettbewerb)",
    "食神": "Genussgeist (Kreativität)",
    "伤官": "Ausdruckskraft (Rebellion)",
    "偏财": "Indirekter Wohlstand",
    "正财": "Direkter Wohlstand",
    "七杀": "Sieben-Töter (Durchsetzung)",
    "正官": "Direkter Einfluss (Ordnung)",
    "偏印": "Indirekte Ressource (Intuition)",
    "正印": "Direkte Ressource (Wissen)",
    "日主": "Tagesmeister (Ich)",
}

FIVE_ELEMENTS_DE: dict[str, str] = {
    "Holz": "Wachstum, Vision, Kreativität, Flexibilität und Tatendrang",
    "Feuer": "Wärme, Begeisterung, Ausstrahlung, Lebensfreude und Leidenschaft",
    "Erde": "Stabilität, Vertrauen, Fürsorge, Verlässlichkeit und Bodenhaftung",
    "Metall": "Klarheit, Struktur, Präzision, Gerechtigkeit und Entschlusskraft",
    "Wasser": "Weisheit, Intuition, Fluss, Anpassungsfähigkeit und Tiefgang",
}


def compute_true_solar_time(utc_iso: str, jd_ut: float, longitude: float) -> dict[str, Any]:
    """Berechnet die Wahre Sonnenzeit (True Solar Time) über Längengrad und Zeitgleichung (swe.time_equ)."""
    utc_dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    eot_days = float(swe.time_equ(jd_ut))
    eot_minutes = eot_days * 1440.0
    lon_minutes = float(longitude) * 4.0  # 15° = 60 Minuten

    tst_dt = (utc_dt + timedelta(minutes=lon_minutes + eot_minutes)).replace(tzinfo=None)
    return {
        "tst_datetime": tst_dt,
        "tst_display": tst_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "longitude_offset_min": round(lon_minutes, 2),
        "equation_of_time_min": round(eot_minutes, 2),
    }


def get_bazi_solar_year(utc_iso: str, jd_ut: float, ephe_path: str | Path = DEFAULT_EPHE_DIR) -> int:
    """Bestimmt das exakte chinesische Sonnenjahr (Wechsel bei Li Chun = 315° Sonnenlänge via Swiss Ephemeris)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))

    utc_dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0

    # Im Januar/Februar gilt das Vorjahr, solange die Sonne noch zwischen 270° (Wintersonnenwende) und 315° (Li Chun) steht
    if utc_dt.month <= 2 and (270.0 <= sun_lon < 315.0):
        return utc_dt.year - 1
    return utc_dt.year


def _format_pillar(
    label: str,
    domain: str,
    gan: str,
    zhi: str,
    hide_gan: list[str],
    shishen_gan: str,
    nayin: str,
) -> dict[str, Any]:
    s_info = STEMS[gan]
    b_info = BRANCHES[zhi]
    hidden_formatted = [
        {
            "char": h,
            "pinyin": STEMS[h]["pinyin"],
            "element": STEMS[h]["element"],
            "polarity": STEMS[h]["polarity"],
        }
        for h in hide_gan
        if h in STEMS
    ]
    return {
        "label": label,
        "domain": domain,
        "chinese": f"{gan}{zhi}",
        "stem": {
            "char": gan,
            "pinyin": s_info["pinyin"],
            "element": s_info["element"],
            "polarity": s_info["polarity"],
            "name_de": s_info["name_de"],
        },
        "branch": {
            "char": zhi,
            "pinyin": b_info["pinyin"],
            "animal": b_info["animal"],
            "element": b_info["element"],
            "polarity": b_info["polarity"],
        },
        "hidden_stems": hidden_formatted,
        "ten_god": SHISHEN_DE.get(shishen_gan, shishen_gan),
        "nayin": nayin,
    }


def calculate_bazi(
    utc_iso: str,
    jd_ut: float,
    longitude: float,
    gender: str = "female",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet die Vier Säulen des Schicksals (BaZi), 5 Elemente & 10-Jahres-Glückszyklen."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))

    utc_dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    # Für globale Sonnenterme (Jie-Qi) benötigt lunar-python die exakte UTC+8-Zeit (Peking-Standardzeit)
    beijing_dt = (utc_dt + timedelta(hours=8)).replace(tzinfo=None)
    solar_global = Solar.fromYmdHms(
        beijing_dt.year, beijing_dt.month, beijing_dt.day,
        beijing_dt.hour, beijing_dt.minute, beijing_dt.second,
    )
    ec_global = solar_global.getLunar().getEightChar()
    ec_global.setSect(2)  # Klassische Tagesgrenze um 00:00

    # Wahre Sonnenzeit für Tag- & Stundensäule
    tst_info = compute_true_solar_time(utc_iso, jd_ut, longitude)
    tst_dt = tst_info["tst_datetime"]
    solar_tst = Solar.fromYmdHms(
        tst_dt.year, tst_dt.month, tst_dt.day,
        tst_dt.hour, tst_dt.minute, tst_dt.second,
    )
    ec_tst = solar_tst.getLunar().getEightChar()
    ec_tst.setSect(2)

    # Jahres- & Monatssäule aus globalem Sonnenterm, Tag- & Stundensäule aus Wahrer Sonnenzeit
    pillars = [
        _format_pillar(
            "Jahressäule",
            "Wurzeln, Ahnen & äußeres Umfeld",
            ec_global.getYearGan(),
            ec_global.getYearZhi(),
            list(ec_global.getYearHideGan()),
            ec_global.getYearShiShenGan(),
            ec_global.getYearNaYin(),
        ),
        _format_pillar(
            "Monatssäule",
            "Beruf, Eltern & Lebensphase Jugend/Erwachsenenalter",
            ec_global.getMonthGan(),
            ec_global.getMonthZhi(),
            list(ec_global.getMonthHideGan()),
            ec_global.getMonthShiShenGan(),
            ec_global.getMonthNaYin(),
        ),
        _format_pillar(
            "Tagessäule (Ich)",
            "Tagesmeister (Dein Wesenskern) & Partnerschaft",
            ec_tst.getDayGan(),
            ec_tst.getDayZhi(),
            list(ec_tst.getDayHideGan()),
            "日主",
            ec_tst.getDayNaYin(),
        ),
        _format_pillar(
            "Stundensäule",
            "Träume, Kinder, Kreativität & spätere Lebensjahre",
            ec_tst.getTimeGan(),
            ec_tst.getTimeZhi(),
            list(ec_tst.getTimeHideGan()),
            ec_tst.getTimeShiShenGan(),
            ec_tst.getTimeNaYin(),
        ),
    ]

    # 5-Elemente-Verteilung (sichtbare 8 Zeichen + gewichtete verborgene Stämme)
    weights = {"Holz": 0.0, "Feuer": 0.0, "Erde": 0.0, "Metall": 0.0, "Wasser": 0.0}
    raw_counts = {"Holz": 0, "Feuer": 0, "Erde": 0, "Metall": 0, "Wasser": 0}
    for p in pillars:
        s_el = p["stem"]["element"]
        b_el = p["branch"]["element"]
        weights[s_el] += 1.0
        weights[b_el] += 1.0
        raw_counts[s_el] += 1
        raw_counts[b_el] += 1
        for idx, h in enumerate(p["hidden_stems"]):
            weights[h["element"]] += 0.5 if idx == 0 else 0.25

    total_w = sum(weights.values()) or 1.0
    elements = [
        {
            "element": el,
            "count": raw_counts[el],
            "weight": round(weights[el], 2),
            "percent": round((weights[el] / total_w) * 100),
            "description": FIVE_ELEMENTS_DE[el],
        }
        for el in ("Holz", "Feuer", "Erde", "Metall", "Wasser")
    ]
    dominant_el = max(elements, key=lambda x: x["weight"])
    weakest_el = min(elements, key=lambda x: x["weight"])

    # 10-Jahres-Glückszyklen (Da Yun)
    gender_int = 1 if gender.lower() in ("m", "male", "männlich") else 0
    yun = ec_global.getYun(gender_int)
    luck_pillars: list[dict[str, Any]] = []
    for dy in yun.getDaYun()[1:8]:
        gz = dy.getGanZhi()
        if len(gz) == 2 and gz[0] in STEMS and gz[1] in BRANCHES:
            luck_pillars.append(
                {
                    "start_year": dy.getStartYear(),
                    "end_year": dy.getEndYear(),
                    "start_age": dy.getStartAge(),
                    "chinese": gz,
                    "stem_de": STEMS[gz[0]]["name_de"],
                    "animal": BRANCHES[gz[1]]["animal"],
                    "branch_element": BRANCHES[gz[1]]["element"],
                }
            )

    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    bazi_solar_year = get_bazi_solar_year(utc_iso, jd_ut, ephe_path=ephe_path)
    day_master = pillars[2]["stem"]

    return {
        "source": "Swiss Ephemeris (Wahre Sonnenzeit & Jie-Sonnenterme) + lunar-python",
        "bazi_solar_year": bazi_solar_year,
        "sun_longitude": round(sun_lon, 4),
        "gender": "männlich" if gender_int == 1 else "weiblich",
        "true_solar_time": {
            "display": tst_info["tst_display"],
            "longitude_offset_min": tst_info["longitude_offset_min"],
            "equation_of_time_min": tst_info["equation_of_time_min"],
        },
        "day_master": day_master,
        "pillars": pillars,
        "elements": elements,
        "dominant_element": dominant_el,
        "weakest_element": weakest_el,
        "luck_pillars": luck_pillars,
    }
