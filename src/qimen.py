"""Qi Men Dun Jia (奇門遁甲) — Klassisches Chai-Bu-Stunden-Qi-Men (Zhuan Pan · 9 Paläste)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import swisseph as swe
from lunar_python import Solar

from src.bazi import BRANCHES, STEMS, compute_true_solar_time
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

QIMEN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "qimen_data.json"

STEM_ORDER = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
BRANCH_ORDER = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 60-Jiazi-Tafel
JIAZI_60 = [STEM_ORDER[i % 10] + BRANCH_ORDER[i % 12] for i in range(60)]

# 6 Instrumente + 3 Edle in klassischer Qi-Men-Folge
DI_PAN_SEQ = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]

# Äußerer Lo-Shu-Ring im Uhrzeigersinn (N=1 -> NO=8 -> O=3 -> SO=4 -> S=9 -> SW=2 -> W=7 -> NW=6)
OUTER_RING = [1, 8, 3, 4, 9, 2, 7, 6]

# Heim-Sterne & Heim-Türen der 9 Paläste (im Uhrzeigersinn entlang OUTER_RING)
HOME_STARS = {
    1: "天蓬",
    8: "天任",
    3: "天冲",
    4: "天辅",
    9: "天英",
    2: "天芮",
    7: "天柱",
    6: "天心",
    5: "天禽",
}
HOME_DOORS = {
    1: "休",
    8: "生",
    3: "伤",
    4: "杜",
    9: "景",
    2: "死",
    7: "惊",
    6: "开",
}
DEITY_ORDER = ["值符", "腾蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]

# 6 Xun-Köpfe -> verborgener Stamm (Yi/Instruments)
XUN_HEAD_TO_STEM = {
    0: "戊",   # 甲子
    10: "己",  # 甲戌
    20: "庚",  # 甲申
    30: "辛",  # 甲午
    40: "壬",  # 甲辰
    50: "癸",  # 甲寅
}

# Erdzweig -> Lo-Shu-Palast (für Xun Kong & Yi Ma)
BRANCH_TO_PALACE = {
    "子": 1,
    "丑": 8, "寅": 8,
    "卯": 3,
    "辰": 4, "巳": 4,
    "午": 9,
    "未": 2, "申": 2,
    "酉": 7,
    "戌": 6, "亥": 6,
}

# Reisepferd (Yi Ma) nach Stundenzweig-Triade
YI_MA_MAP = {
    "申": "寅", "子": "寅", "辰": "寅",
    "寅": "申", "午": "申", "戌": "申",
    "巳": "亥", "酉": "亥", "丑": "亥",
    "亥": "巳", "卯": "巳", "未": "巳",
}

# 24 Sonnenterme -> (is_yang_dun, (Shang_Ju, Zhong_Ju, Xia_Ju), Pinyin, Deutsch)
JIEQI_TABLE: dict[str, tuple[bool, tuple[int, int, int], str, str]] = {
    "冬至": (True,  (1, 7, 4), "Dōngzhì",   "Wintersonnenwende"),
    "小寒": (True,  (2, 8, 5), "Xiǎohán",   "Kleine Kälte"),
    "大寒": (True,  (3, 9, 6), "Dàhán",     "Große Kälte"),
    "立春": (True,  (8, 5, 2), "Lìchūn",    "Frühlingsbeginn"),
    "雨水": (True,  (9, 6, 3), "Yǔshuǐ",    "Regenwasser"),
    "惊蛰": (True,  (1, 7, 4), "Jīngzhé",   "Erwachen der Insekten"),
    "驚蟄": (True,  (1, 7, 4), "Jīngzhé",   "Erwachen der Insekten"),
    "春分": (True,  (3, 9, 6), "Chūnfēn",   "Frühlings-Tagundnachtgleiche"),
    "清明": (True,  (4, 1, 7), "Qīngmíng",  "Klar und Hell"),
    "谷雨": (True,  (5, 2, 8), "Gǔyǔ",      "Getreideregen"),
    "穀雨": (True,  (5, 2, 8), "Gǔyǔ",      "Getreideregen"),
    "立夏": (True,  (4, 1, 7), "Lìxià",     "Sommerbeginn"),
    "小满": (True,  (5, 2, 8), "Xiǎomǎn",   "Kleine Fülle"),
    "小滿": (True,  (5, 2, 8), "Xiǎomǎn",   "Kleine Fülle"),
    "芒种": (True,  (6, 3, 9), "Mángzhòng", "Korn in Ähren"),
    "芒種": (True,  (6, 3, 9), "Mángzhòng", "Korn in Ähren"),
    "夏至": (False, (9, 3, 6), "Xiàzhì",    "Sommersonnenwende"),
    "小暑": (False, (8, 2, 5), "Xiǎoshǔ",   "Kleine Hitze"),
    "大暑": (False, (7, 1, 4), "Dàshǔ",     "Große Hitze"),
    "立秋": (False, (2, 5, 8), "Lìqiū",     "Herbstbeginn"),
    "处暑": (False, (1, 4, 7), "Chǔshǔ",    "Ende der Hitze"),
    "處暑": (False, (1, 4, 7), "Chǔshǔ",    "Ende der Hitze"),
    "白露": (False, (9, 3, 6), "Báilù",     "Weißer Tau"),
    "秋分": (False, (7, 1, 4), "Qiūfēn",    "Herbst-Tagundnachtgleiche"),
    "寒露": (False, (6, 9, 3), "Hánlù",     "Kalter Tau"),
    "霜降": (False, (5, 8, 2), "Shuāngjiàng", "Reiffall"),
    "立冬": (False, (6, 9, 3), "Lìdōng",    "Winterbeginn"),
    "小雪": (False, (5, 8, 2), "Xiǎoxuě",   "Kleiner Schnee"),
    "大雪": (False, (4, 7, 1), "Dàxuě",     "Großer Schnee"),
}

THREE_NOBLES = {"乙", "丙", "丁"}

# Klassische Stamm-Kombinationen (Himmel über Erde)
SPECIAL_STEM_COMBOS: dict[tuple[str, str], tuple[str, str, int]] = {
    ("戊", "丙"): ("Qing Long Fan Shou (Grüner Drache wendet den Kopf)", "sehr günstig", 3),
    ("丙", "戊"): ("Fei Niao Die Xue (Vogel fällt ins Nest)", "sehr günstig", 3),
    ("乙", "丙"): ("Qi Yi Shun Sui (Edle Harmonie)", "günstig", 2),
    ("丙", "乙"): ("Ri Yue Bing Ming (Sonne & Mond leuchten gemeinsam)", "günstig", 2),
    ("丁", "丙"): ("Xing Sui Ru Que (Sternen-Klarheit)", "günstig", 2),
    ("乙", "丁"): ("Qi Xiang Zuo (Heilige Allianz der Edlen)", "günstig", 2),
    ("庚", "丙"): ("Tai Bai Ru Ying (Metall greift Feuer — Konfliktgefahr)", "herausfordernd", -2),
    ("丙", "庚"): ("Ying Ru Tai Bai (Feuer schmilzt Metall — Durchbruch unter Druck)", "neutral", 0),
    ("庚", "戊"): ("Tian Yi Fu Gong (Widerstand & Umweg)", "herausfordernd", -2),
    ("戊", "庚"): ("Zhi Fu Fei Gong (Verzögerung & Ortswechsel)", "herausfordernd", -2),
    ("辛", "乙"): ("Bai Hu Chang Kuang (Starke Reibung — Vorsicht)", "herausfordernd", -2),
    ("癸", "丁"): ("Teng She Yao Jiao (Unruhe & Missverständnis)", "herausfordernd", -1),
}


@lru_cache(maxsize=1)
def _load_qimen_data() -> dict[str, Any]:
    with QIMEN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _stem_info(ch: str) -> dict[str, str]:
    info = STEMS.get(ch, {"pinyin": ch, "element": "Erde", "polarity": "Yang", "name_de": ch})
    return {
        "chinese": ch,
        "pinyin": info["pinyin"],
        "element": info["element"],
        "polarity": info["polarity"],
        "name_de": info["name_de"],
        "is_noble": ch in THREE_NOBLES,
    }


def _chai_bu_yuan(day_gz: str) -> tuple[int, str, str]:
    """Bestimmt Oberes/Mittleres/Unteres Yuan (0/1/2) nach Chai-Bu-Fu-Tou-Zyklus."""
    d_idx = JIAZI_60.index(day_gz)
    fu_tou_idx = (d_idx // 5) * 5
    fu_tou_gz = JIAZI_60[fu_tou_idx]
    ft_branch = fu_tou_gz[1]
    if ft_branch in ("子", "午", "卯", "酉"):
        return 0, "Oberes Yuan (上元)", fu_tou_gz
    if ft_branch in ("寅", "申", "巳", "亥"):
        return 1, "Mittleres Yuan (中元)", fu_tou_gz
    return 2, "Unteres Yuan (下元)", fu_tou_gz


def calculate_qimen(
    utc_iso: str,
    jd_ut: float,
    longitude: float,
    question: str = "",
    topic: str = "allgemein",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet eine vollständige Qi-Men-Dun-Jia-Stundentafel (9 Paläste, 8 Türen, 9 Sterne, 8 Gottheiten)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_qimen_data()

    topic_key = topic if topic in data["topics"] else "allgemein"
    topic_meta = data["topics"][topic_key]

    utc_dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    beijing_dt = (utc_dt + timedelta(hours=8)).replace(tzinfo=None)
    solar_global = Solar.fromYmdHms(
        beijing_dt.year, beijing_dt.month, beijing_dt.day,
        beijing_dt.hour, beijing_dt.minute, beijing_dt.second,
    )
    lunar_global = solar_global.getLunar()
    prev_jq = lunar_global.getPrevJieQi(True)
    jq_name = prev_jq.getName()
    is_yang, ju_triple, jq_pinyin, jq_de = JIEQI_TABLE.get(
        jq_name, (True, (1, 7, 4), jq_name, jq_name)
    )

    # Wahre Sonnenzeit für Tages- & Stundensäule
    tst_info = compute_true_solar_time(utc_iso, jd_ut, longitude)
    tst_dt = tst_info["tst_datetime"]
    solar_tst = Solar.fromYmdHms(
        tst_dt.year, tst_dt.month, tst_dt.day,
        tst_dt.hour, tst_dt.minute, tst_dt.second,
    )
    lunar_tst = solar_tst.getLunar()
    ec_tst = lunar_tst.getEightChar()
    ec_tst.setSect(2)
    ec_global = lunar_global.getEightChar()
    ec_global.setSect(2)

    year_gz = ec_global.getYearGan() + ec_global.getYearZhi()
    month_gz = ec_global.getMonthGan() + ec_global.getMonthZhi()
    day_gz = ec_tst.getDayGan() + ec_tst.getDayZhi()
    hour_gz = ec_tst.getTimeGan() + ec_tst.getTimeZhi()

    yuan_idx, yuan_name, fu_tou_gz = _chai_bu_yuan(day_gz)
    ju_number = ju_triple[yuan_idx]
    dun_type = "Yang Dun (陽遁)" if is_yang else "Yin Dun (陰遁)"

    # 1. Erdplatte (Di Pan): 9 Paläste
    di_pan: dict[int, str] = {}
    for i, stem in enumerate(DI_PAN_SEQ):
        palace = ((ju_number - 1 + i) % 9) + 1 if is_yang else ((ju_number - 1 - i) % 9) + 1
        di_pan[palace] = stem

    # 2. Stunden-Xun-Kopf -> Zhi Fu (Stern) & Zhi Shi (Tür)
    h_idx = JIAZI_60.index(hour_gz)
    xun_idx = (h_idx // 10) * 10
    xun_head_gz = JIAZI_60[xun_idx]
    xun_stem = XUN_HEAD_TO_STEM[xun_idx]
    xun_palace = next(p for p, s in di_pan.items() if s == xun_stem)

    zhi_fu_star = HOME_STARS[xun_palace]
    zhi_shi_door = HOME_DOORS[2 if xun_palace == 5 else xun_palace]

    # Xun Kong (Leere Zweige der Stunde) & Yi Ma (Reisepferd)
    xun_kong_str = lunar_tst.getTimeXunKong()
    xun_kong_branches = list(xun_kong_str) if xun_kong_str else []
    xun_kong_palaces = sorted({BRANCH_TO_PALACE[b] for b in xun_kong_branches if b in BRANCH_TO_PALACE})
    hour_branch = hour_gz[1]
    yi_ma_branch = YI_MA_MAP[hour_branch]
    yi_ma_palace = BRANCH_TO_PALACE[yi_ma_branch]

    # 3. Himmelsplatte (Tian Pan) & 9 Sterne (Zhuan Pan)
    hour_stem = hour_gz[0]
    effective_hour_stem = xun_stem if hour_stem == "甲" else hour_stem
    target_palace = next(p for p, s in di_pan.items() if s == effective_hour_stem)

    src_ring_palace = 2 if xun_palace == 5 else xun_palace
    dst_ring_palace = 2 if target_palace == 5 else target_palace

    src_pos = OUTER_RING.index(src_ring_palace)
    dst_pos = OUTER_RING.index(dst_ring_palace)
    ring_shift = (dst_pos - src_pos) % 8

    tian_pan: dict[int, str] = {5: di_pan[5]}
    stars_by_palace: dict[int, str] = {5: "天禽"}
    tian_qin_palace = dst_ring_palace  # Tian Qin wandert gemeinsam mit Tian Rui (Heimat 2)

    for idx_in_ring, home_p in enumerate(OUTER_RING):
        dest_p = OUTER_RING[(idx_in_ring + ring_shift) % 8]
        star_name = HOME_STARS[home_p]
        stars_by_palace[dest_p] = star_name
        tian_pan[dest_p] = di_pan[home_p]
        if home_p == 2:
            tian_qin_palace = dest_p

    # 4. 8 Türen (Ba Men)
    steps_from_xun = h_idx - xun_idx
    if is_yang:
        raw_zhi_shi_p = ((xun_palace - 1 + steps_from_xun) % 9) + 1
    else:
        raw_zhi_shi_p = ((xun_palace - 1 - steps_from_xun) % 9) + 1
    zhi_shi_palace = 2 if raw_zhi_shi_p == 5 else raw_zhi_shi_p

    door_home_ring_order = [HOME_DOORS[p] for p in OUTER_RING]  # [休, 生, 伤, 杜, 景, 死, 惊, 开]
    zs_door_idx = door_home_ring_order.index(zhi_shi_door)
    zs_palace_idx = OUTER_RING.index(zhi_shi_palace)

    doors_by_palace: dict[int, str | None] = {5: None}
    for offset in range(8):
        p = OUTER_RING[(zs_palace_idx + offset) % 8]
        d_ch = door_home_ring_order[(zs_door_idx + offset) % 8]
        doors_by_palace[p] = d_ch

    # 5. 8 Gottheiten (Ba Shen) — Start am Zhi-Fu-Landepalast (dst_ring_palace)
    deities_by_palace: dict[int, str | None] = {5: None}
    for offset, deity_name in enumerate(DEITY_ORDER):
        ring_idx = (dst_pos + offset) % 8 if is_yang else (dst_pos - offset) % 8
        deities_by_palace[OUTER_RING[ring_idx]] = deity_name

    # Globale Muster prüfen (Fu Yin / Fan Yin)
    global_patterns: list[dict[str, str]] = []
    if ring_shift == 0:
        global_patterns.append({
            "name": "Sternen-Fu-Yin (星伏吟)",
            "meaning": "Alle Sterne stehen im eigenen Heimatpalast — stabile, aber langsame Lage; Geduld statt Hektik.",
        })
    elif ring_shift == 4:
        global_patterns.append({
            "name": "Sternen-Fan-Yin (星反吟)",
            "meaning": "Sterne stehen exakt gegenüber — rasche Wendungen, Dynamik und schnelle Entscheidungen.",
        })
    if doors_by_palace[1] == "休":
        global_patterns.append({
            "name": "Türen-Fu-Yin (门伏吟)",
            "meaning": "Alle 8 Türen stehen im Heimatpalast — gewohnte Bahnen sichern, keine abrupten Brüche.",
        })
    elif doors_by_palace[1] == "景":
        global_patterns.append({
            "name": "Türen-Fan-Yin (门反吟)",
            "meaning": "Alle 8 Türen stehen spiegelverkehrt — Rückkopplung, Kurswechsel oder Überraschung möglich.",
        })

    # Tagesstamm-Palast (Fragesteller) & Stundenstamm-Palast (Angelegenheit)
    day_stem = day_gz[0]
    effective_day_stem = xun_stem if day_stem == "甲" else day_stem
    day_stem_palace = next((p for p in OUTER_RING if tian_pan[p] == effective_day_stem), 2)
    hour_stem_palace = next((p for p in OUTER_RING if tian_pan[p] == effective_hour_stem), 2)

    # Paläste zusammenbauen und bewerten
    palaces: dict[str, dict[str, Any]] = {}
    outer_ranked: list[dict[str, Any]] = []

    for p_num in range(1, 10):
        p_meta = data["palaces"][str(p_num)]
        di_stem = di_pan[p_num]
        tian_stem = tian_pan[p_num]
        star_ch = stars_by_palace[p_num]
        door_ch = doors_by_palace[p_num]
        deity_ch = deities_by_palace[p_num]

        star_meta = data["stars"][star_ch]
        door_meta = data["doors"][door_ch] if door_ch else None
        deity_meta = data["deities"][deity_ch] if deity_ch else None

        formations: list[dict[str, Any]] = []
        score = 0
        if door_meta:
            score += door_meta["score"]
            if door_ch in topic_meta["preferred_doors"]:
                score += 2
        if star_meta:
            score += star_meta["score"]
        if deity_meta:
            score += deity_meta["score"]
            if deity_ch in topic_meta["preferred_deities"]:
                score += 1

        if tian_stem in THREE_NOBLES and door_ch in ("开", "休", "生"):
            formations.append({
                "name": f"San Qi De Shi ({tian_stem} + {door_meta['name_de']})",
                "nature": "sehr günstig",
            })
            score += 3
        elif tian_stem in THREE_NOBLES:
            formations.append({"name": f"Edler Himmelsstamm ({tian_stem})", "nature": "günstig"})
            score += 1

        combo = SPECIAL_STEM_COMBOS.get((tian_stem, di_stem))
        if combo:
            formations.append({"name": combo[0], "nature": combo[1]})
            score += combo[2]

        is_xk = p_num in xun_kong_palaces
        is_ym = p_num == yi_ma_palace
        if is_xk:
            score -= 2
        if is_ym and topic_key in ("reise", "karriere", "verhandlung"):
            score += 1

        if p_num == 5:
            rating = "Zentrum"
        elif score >= 8:
            rating = "Hervorragend"
        elif score >= 4:
            rating = "Günstig"
        elif score >= 0:
            rating = "Ausgewogen"
        else:
            rating = "Vorsicht"

        entry = {
            "number": p_num,
            "trigram": p_meta["trigram"],
            "chinese": p_meta["chinese"],
            "direction": p_meta["direction"],
            "direction_de": p_meta["direction_de"],
            "element": p_meta["element"],
            "theme": p_meta["theme"],
            "di_pan": _stem_info(di_stem),
            "tian_pan": _stem_info(tian_stem),
            "has_tian_qin": p_num == tian_qin_palace,
            "tian_qin_stem": _stem_info(di_pan[5]) if p_num == tian_qin_palace else None,
            "star": star_meta,
            "door": door_meta,
            "deity": deity_meta,
            "is_zhi_fu_palace": p_num == dst_ring_palace,
            "is_zhi_shi_palace": p_num == zhi_shi_palace,
            "is_xun_kong": is_xk,
            "is_yi_ma": is_ym,
            "is_day_stem_palace": p_num == day_stem_palace,
            "is_hour_stem_palace": p_num == hour_stem_palace,
            "formations": formations,
            "score": score,
            "rating": rating,
        }
        palaces[str(p_num)] = entry
        if p_num != 5:
            outer_ranked.append(entry)

    outer_ranked.sort(key=lambda x: x["score"], reverse=True)
    best_directions = [
        {
            "palace": p["number"],
            "direction": p["direction"],
            "direction_de": p["direction_de"],
            "door": p["door"]["name_de"] if p["door"] else "—",
            "star": p["star"]["name_de"],
            "deity": p["deity"]["name_de"] if p["deity"] else "—",
            "score": p["score"],
            "rating": p["rating"],
            "reason": (
                f"{p['door']['name_de']} mit {p['deity']['name_de']} und {p['star']['name_de']}"
                + (f" ({p['formations'][0]['name']})" if p["formations"] else "")
            ),
        }
        for p in outer_ranked[:3]
    ]
    avoid_directions = [
        {
            "palace": p["number"],
            "direction": p["direction"],
            "direction_de": p["direction_de"],
            "door": p["door"]["name_de"] if p["door"] else "—",
            "score": p["score"],
            "rating": p["rating"],
        }
        for p in outer_ranked[-2:]
    ]

    top = best_directions[0]
    strategy_summary = (
        f"Im {dun_type} · Ju {ju_number} ({jq_de}, {yuan_name}) bietet der Sektor "
        f"{top['direction_de']} ({top['direction']}, Palast {top['palace']}) mit {top['door']}, "
        f"{top['star']} und {top['deity']} die stärkste strategische Ausrichtung für „{topic_meta['label']}“."
    )

    return {
        "source": "Qi Men Dun Jia · Chai Bu Stunden-Tafel (Swiss Ephemeris + lunar-python)",
        "meta": data["meta"],
        "question": question.strip(),
        "topic": topic_key,
        "topic_label": topic_meta["label"],
        "true_solar_time": tst_info["tst_display"],
        "pillars": {
            "year": year_gz,
            "month": month_gz,
            "day": day_gz,
            "hour": hour_gz,
        },
        "solar_term": {
            "chinese": jq_name,
            "pinyin": jq_pinyin,
            "name_de": jq_de,
        },
        "dun_type": dun_type,
        "is_yang_dun": is_yang,
        "yuan": yuan_name,
        "fu_tou": fu_tou_gz,
        "ju_number": ju_number,
        "xun_head": f"{xun_head_gz} (verbirgt sich unter {xun_stem})",
        "zhi_fu": {
            "star": data["stars"][zhi_fu_star],
            "palace": dst_ring_palace,
            "direction_de": data["palaces"][str(dst_ring_palace)]["direction_de"],
        },
        "zhi_shi": {
            "door": data["doors"][zhi_shi_door],
            "palace": zhi_shi_palace,
            "direction_de": data["palaces"][str(zhi_shi_palace)]["direction_de"],
        },
        "xun_kong": {
            "branches": xun_kong_branches,
            "palaces": xun_kong_palaces,
        },
        "yi_ma": {
            "branch": yi_ma_branch,
            "animal": BRANCHES[yi_ma_branch]["animal"],
            "palace": yi_ma_palace,
            "direction_de": data["palaces"][str(yi_ma_palace)]["direction_de"],
        },
        "day_stem_palace": day_stem_palace,
        "hour_stem_palace": hour_stem_palace,
        "palaces": palaces,
        "lo_shu_grid": [[4, 9, 2], [3, 5, 7], [8, 1, 6]],
        "best_directions": best_directions,
        "avoid_directions": avoid_directions,
        "global_patterns": global_patterns,
        "strategy_summary": strategy_summary,
    }
