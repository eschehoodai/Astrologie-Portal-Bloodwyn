"""Da Liu Ren (大六壬) — Zweite Kaiserliche Kunst: Himmel-/Erdscheibe, 4 Klassen, 3 Übertragungen & 12 Generäle."""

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

DALIUREN_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "daliuren_data.json"

BRANCH_ORDER = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
STEM_ORDER = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]

# Klassische Stamm-Wohnorte auf den 12 Erdzweigen (Ji Gong 寄宮)
STEM_JI_GONG = {
    "甲": "寅", "乙": "辰", "丙": "巳", "丁": "未", "戊": "巳",
    "己": "未", "庚": "申", "辛": "戌", "壬": "亥", "癸": "丑",
}

# Stamm-Kombination (Wu He) für Bie Ze
STEM_COMBINE = {
    "甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛",
    "辛": "丙", "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊",
}

# Klassische Straf-Beziehung (Xing 刑) für Fu Yin
XING_NEXT = {
    "寅": "巳", "巳": "申", "申": "寅",
    "丑": "戌", "戌": "未", "未": "丑",
    "子": "卯", "卯": "子",
    "辰": "辰", "午": "午", "酉": "酉", "亥": "亥",
}

# Reisepferd (Yi Ma) für Fan Yin (Wu Yi)
YI_MA_MAP = {
    "申": "寅", "子": "寅", "辰": "寅",
    "寅": "申", "午": "申", "戌": "申",
    "巳": "亥", "酉": "亥", "丑": "亥",
    "亥": "巳", "卯": "巳", "未": "巳",
}

# Tag- & Nacht-Gui-Ren (Edelmann) nach klassischer Jia-Wu-Geng-Niu-Yang-Regel
DAY_GUI_REN = {
    "甲": "丑", "戊": "丑", "庚": "丑",
    "乙": "子", "己": "子",
    "丙": "亥", "丁": "亥",
    "壬": "巳", "癸": "巳",
    "辛": "午",
}
NIGHT_GUI_REN = {
    "甲": "未", "戊": "未", "庚": "未",
    "乙": "申", "己": "申",
    "丙": "酉", "丁": "酉",
    "壬": "卯", "癸": "卯",
    "辛": "寅",
}

GENERALS_ORDER = [
    "贵人", "腾蛇", "朱雀", "六合", "勾陈", "青龙",
    "天空", "白虎", "太常", "玄武", "太阴", "天后",
]

# Fünf Elemente: Kontroll- & Erzeugungszyklus
CONTROLS = {"Holz": "Erde", "Erde": "Wasser", "Wasser": "Feuer", "Feuer": "Metall", "Metall": "Holz"}
GENERATES = {"Holz": "Feuer", "Feuer": "Erde", "Erde": "Metall", "Metall": "Wasser", "Wasser": "Holz"}

MENG_BRANCHES = {"寅", "申", "巳", "亥"}
ZHONG_BRANCHES = {"子", "午", "卯", "酉"}


@lru_cache(maxsize=1)
def _load_daliuren_data() -> dict[str, Any]:
    with DALIUREN_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _element_of(ch: str) -> str:
    if ch in STEMS:
        return STEMS[ch]["element"]
    return BRANCHES[ch]["element"]


def _polarity_of(ch: str) -> str:
    if ch in STEMS:
        return STEMS[ch]["polarity"]
    return "Yang" if BRANCH_ORDER.index(ch) % 2 == 0 else "Yin"


def _liu_qin(day_element: str, target_element: str) -> str:
    if target_element == day_element:
        return "Geschwister (兄弟)"
    if GENERATES[day_element] == target_element:
        return "Nachkommen (子孙)"
    if CONTROLS[day_element] == target_element:
        return "Wohlstand (妻财)"
    if CONTROLS[target_element] == day_element:
        return "Autorität (官鬼)"
    return "Eltern (父母)"


def _lesson_relation(top_el: str, bot_el: str) -> tuple[str, str]:
    if CONTROLS[bot_el] == top_el:
        return "zei", "Unten überwindet Oben (Zei · innerer Impuls)"
    if CONTROLS[top_el] == bot_el:
        return "ke", "Oben überwindet Unten (Ke · äußerer Druck)"
    if GENERATES[top_el] == bot_el:
        return "sheng_down", "Oben nährt Unten (Unterstützung)"
    if GENERATES[bot_el] == top_el:
        return "sheng_up", "Unten nährt Oben (Einsatz)"
    return "bi", "Gleichklang der Elemente (Harmonie)"


def _she_hai_depth(branch: str, heaven_on: dict[str, str], day_stem: str) -> int:
    """Zählt die Überwindungs-Schritte (She Hai) vom Erd-Heimatpalast bis zum Himmels-Standort."""
    earth_home = next(e for e, h in heaven_on.items() if h == branch)
    start_idx = BRANCH_ORDER.index(earth_home)
    end_idx = BRANCH_ORDER.index(branch)
    steps = (end_idx - start_idx) % 12
    b_el = _element_of(branch)
    count = 0
    for s in range(steps + 1):
        curr_e = BRANCH_ORDER[(start_idx + s) % 12]
        if CONTROLS[_element_of(curr_e)] == b_el or CONTROLS[b_el] == _element_of(curr_e):
            count += 1
        for st, jg in STEM_JI_GONG.items():
            if jg == curr_e and (CONTROLS[_element_of(st)] == b_el or CONTROLS[b_el] == _element_of(st)):
                count += 1
    return count


def _resolve_san_chuan(
    day_stem: str,
    day_branch: str,
    lessons: list[dict[str, Any]],
    heaven_on: dict[str, str],
    earth_under: dict[str, str],
    delta: int,
) -> tuple[list[str], str]:
    """Leitet die Drei Übertragungen (San Chuan) nach den klassischen 9 Zong Men ab."""
    day_pol = _polarity_of(day_stem)
    day_el = _element_of(day_stem)

    # 1. Fu Yin (Himmel == Erde)
    if delta == 0:
        zei_list = [l["top"] for l in lessons if l["rel_code"] == "zei"]
        ke_list = [l["top"] for l in lessons if l["rel_code"] == "ke"]
        if zei_list or ke_list:
            c1 = (zei_list or ke_list)[0]
        else:
            c1 = lessons[0]["top"] if day_pol == "Yang" else lessons[2]["top"]
        c2 = XING_NEXT[c1]
        if c2 == c1:  # Selbststrafe -> Gegenüber (Chong)
            c2 = BRANCH_ORDER[(BRANCH_ORDER.index(c1) + 6) % 12]
        c3 = XING_NEXT[c2]
        if c3 in (c1, c2):
            c3 = BRANCH_ORDER[(BRANCH_ORDER.index(c2) + 6) % 12]
        return [c1, c2, c3], "fu_yin"

    # Direkte Überwindungen sammeln (Dedupliziert nach Top-Zweig)
    zei_cands: list[str] = []
    ke_cands: list[str] = []
    for l in lessons:
        if l["rel_code"] == "zei" and l["top"] not in zei_cands:
            zei_cands.append(l["top"])
        elif l["rel_code"] == "ke" and l["top"] not in ke_cands:
            ke_cands.append(l["top"])

    # 2. Fan Yin (Himmel steht gegenüber, delta == 6)
    if delta == 6 and not zei_cands and not ke_cands:
        c1 = YI_MA_MAP[day_branch]
        c2 = lessons[2]["top"]
        c3 = lessons[0]["top"]
        return [c1, c2, c3], "fan_yin"

    # 3. Zei Ke / Bi Yong / She Hai
    active_cands = zei_cands if zei_cands else ke_cands
    if active_cands:
        if len(active_cands) == 1:
            c1 = active_cands[0]
            zong_key = "fan_yin" if delta == 6 else "zei_ke"
        else:
            same_pol = [b for b in active_cands if _polarity_of(b) == day_pol]
            if len(same_pol) == 1:
                c1 = same_pol[0]
                zong_key = "bi_yong"
            else:
                pool = same_pol if same_pol else active_cands
                c1 = max(
                    pool,
                    key=lambda b: (
                        _she_hai_depth(b, heaven_on, day_stem),
                        2 if b in MENG_BRANCHES else (1 if b in ZHONG_BRANCHES else 0),
                    ),
                )
                zong_key = "she_hai"
        c2 = heaven_on[c1]
        c3 = heaven_on[c2]
        return [c1, c2, c3], zong_key

    # 4. Yao Ke (Fernwirkung gegen Tagesstamm)
    hao_shi = [l["top"] for l in lessons[1:] if CONTROLS[_element_of(l["top"])] == day_el]
    tan_she = [l["top"] for l in lessons[1:] if CONTROLS[day_el] == _element_of(l["top"])]
    remote = list(dict.fromkeys(hao_shi if hao_shi else tan_she))
    if remote:
        if len(remote) == 1:
            c1 = remote[0]
        else:
            same_pol = [b for b in remote if _polarity_of(b) == day_pol]
            c1 = same_pol[0] if same_pol else remote[0]
        return [c1, heaven_on[c1], heaven_on[heaven_on[c1]]], "yao_ke"

    # Anzahl eindeutiger Klassen prüfen (für Ba Zhuan / Bie Ze / Mao Xing)
    unique_tops = set(l["top"] for l in lessons)
    if STEM_JI_GONG[day_stem] == day_branch:
        # 5. Ba Zhuan (Acht Exklusive)
        if day_pol == "Yang":
            c1 = BRANCH_ORDER[(BRANCH_ORDER.index(lessons[0]["top"]) + 2) % 12]
        else:
            c1 = BRANCH_ORDER[(BRANCH_ORDER.index(lessons[3]["top"]) - 2) % 12]
        return [c1, lessons[0]["top"], lessons[0]["top"]], "ba_zhuan"

    if len(unique_tops) < 4:
        # 6. Bie Ze (Besondere Verantwortung)
        if day_pol == "Yang":
            c1 = heaven_on[STEM_JI_GONG[STEM_COMBINE[day_stem]]]
        else:
            c1 = BRANCH_ORDER[(BRANCH_ORDER.index(day_branch) + 4) % 12]
        return [c1, lessons[0]["top"], lessons[0]["top"]], "bie_ze"

    # 7. Mao Xing (Plejaden)
    if day_pol == "Yang":
        c1 = heaven_on["酉"]
        return [c1, lessons[2]["top"], lessons[0]["top"]], "mao_xing"
    c1 = earth_under["酉"]
    return [c1, lessons[0]["top"], lessons[2]["top"]], "mao_xing"


def calculate_daliuren(
    utc_iso: str,
    jd_ut: float,
    latitude: float,
    longitude: float,
    question: str = "",
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet eine vollständige Da-Liu-Ren-Tafel (Monatsgeneral, 4 Klassen, 3 Übertragungen, 12 Generäle)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    data = _load_daliuren_data()

    utc_dt = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    beijing_dt = (utc_dt + timedelta(hours=8)).replace(tzinfo=None)
    solar_global = Solar.fromYmdHms(
        beijing_dt.year, beijing_dt.month, beijing_dt.day,
        beijing_dt.hour, beijing_dt.minute, beijing_dt.second,
    )
    ec_global = solar_global.getLunar().getEightChar()
    ec_global.setSect(2)

    tst_info = compute_true_solar_time(utc_iso, jd_ut, longitude)
    tst_dt = tst_info["tst_datetime"]
    solar_tst = Solar.fromYmdHms(
        tst_dt.year, tst_dt.month, tst_dt.day,
        tst_dt.hour, tst_dt.minute, tst_dt.second,
    )
    lunar_tst = solar_tst.getLunar()
    ec_tst = lunar_tst.getEightChar()
    ec_tst.setSect(2)

    year_gz = ec_global.getYearGan() + ec_global.getYearZhi()
    month_gz = ec_global.getMonthGan() + ec_global.getMonthZhi()
    day_stem = ec_tst.getDayGan()
    day_branch = ec_tst.getDayZhi()
    day_gz = day_stem + day_branch
    hour_stem = ec_tst.getTimeGan()
    hour_branch = ec_tst.getTimeZhi()
    hour_gz = hour_stem + hour_branch

    # Exakte Sonnenlänge -> Yue Jiang (Monatsgeneral nach Zhong Qi / 30°-Sektor)
    sun_lon = float(swe.calc_ut(jd_ut, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0
    yj_idx = int(sun_lon // 30.0) % 12
    yue_jiang_meta = data["yue_jiang"][yj_idx]
    yue_jiang_branch = yue_jiang_meta["branch"]

    # Tag vs. Nacht (klassisch Mao..Shen = Tag, You..Yin = Nacht)
    is_daytime = hour_branch in ("卯", "辰", "巳", "午", "未", "申")

    # Himmel-/Erdscheibe (Yue Jiang über Stundenzweig)
    delta = (BRANCH_ORDER.index(yue_jiang_branch) - BRANCH_ORDER.index(hour_branch)) % 12
    heaven_on: dict[str, str] = {}
    earth_under: dict[str, str] = {}
    for idx, e_br in enumerate(BRANCH_ORDER):
        h_br = BRANCH_ORDER[(idx + delta) % 12]
        heaven_on[e_br] = h_br
        earth_under[h_br] = e_br

    # 12 Himmlische Generäle platzieren
    gui_heaven_branch = DAY_GUI_REN[day_stem] if is_daytime else NIGHT_GUI_REN[day_stem]
    gui_earth_branch = earth_under[gui_heaven_branch]
    gui_earth_idx = BRANCH_ORDER.index(gui_earth_branch)
    # Vorwärts wenn Erdpalast in Hai..Chen (11,0,1,2,3,4), sonst rückwärts (Si..Xu: 5..10)
    generals_forward = gui_earth_branch in ("亥", "子", "丑", "寅", "卯", "辰")

    general_by_earth: dict[str, str] = {}
    general_by_heaven: dict[str, str] = {}
    for offset, gen_ch in enumerate(GENERALS_ORDER):
        e_idx = (gui_earth_idx + offset) % 12 if generals_forward else (gui_earth_idx - offset) % 12
        e_br = BRANCH_ORDER[e_idx]
        h_br = heaven_on[e_br]
        general_by_earth[e_br] = gen_ch
        general_by_heaven[h_br] = gen_ch

    # Xun Kong (Leere Zweige des Tages)
    xun_kong_str = lunar_tst.getDayXunKong()
    xun_kong_branches = list(xun_kong_str) if xun_kong_str else []

    # 4 Klassen (Si Ke)
    jg = STEM_JI_GONG[day_stem]
    k1_top = heaven_on[jg]
    k2_top = heaven_on[k1_top]
    k3_top = heaven_on[day_branch]
    k4_top = heaven_on[k3_top]

    raw_lessons = [
        (1, "1. Klasse · Stamm-Yang (Fragesteller außen)", k1_top, day_stem, jg),
        (2, "2. Klasse · Stamm-Yin (Fragesteller innen)", k2_top, k1_top, k1_top),
        (3, "3. Klasse · Zweig-Yang (Gegenüber / Sache außen)", k3_top, day_branch, day_branch),
        (4, "4. Klasse · Zweig-Yin (Gegenüber / Sache innen)", k4_top, k3_top, k3_top),
    ]
    lessons: list[dict[str, Any]] = []
    for idx_k, label, top_b, bot_sym, bot_branch_ref in raw_lessons:
        top_el = _element_of(top_b)
        bot_el = _element_of(bot_sym)
        rel_code, rel_text = _lesson_relation(top_el, bot_el)
        gen_ch = general_by_heaven[top_b]
        lessons.append({
            "index": idx_k,
            "label": label,
            "top": top_b,
            "top_animal": BRANCHES[top_b]["animal"],
            "top_element": top_el,
            "bottom": bot_sym,
            "bottom_label": STEMS[bot_sym]["name_de"] if bot_sym in STEMS else BRANCHES[bot_sym]["animal"],
            "bottom_element": bot_el,
            "bottom_branch": bot_branch_ref,
            "rel_code": rel_code,
            "relation": rel_text,
            "general": data["generals"][gen_ch],
            "is_xun_kong": top_b in xun_kong_branches,
        })

    # 3 Übertragungen (San Chuan)
    chuan_branches, zong_key = _resolve_san_chuan(
        day_stem, day_branch, lessons, heaven_on, earth_under, delta
    )
    day_el = _element_of(day_stem)
    phase_labels = [
        ("Anfang (初傳 · Auslöser)", "Zeigt den unmittelbaren Startimpuls und die Wurzel der Frage."),
        ("Mitte (中傳 · Verlauf)", "Beschreibt die Entwicklung, mögliche Hürden und Wendepunkte."),
        ("Ende (末傳 · Ergebnis)", "Zeigt das Resultat und den Zustand nach Abschluss des Zyklus."),
    ]
    transmissions: list[dict[str, Any]] = []
    for i, br in enumerate(chuan_branches):
        el = _element_of(br)
        gen_ch = general_by_heaven[br]
        gen_meta = data["generals"][gen_ch]
        lq = _liu_qin(day_el, el)
        transmissions.append({
            "step": i + 1,
            "phase": phase_labels[i][0],
            "phase_hint": phase_labels[i][1],
            "branch": br,
            "animal": BRANCHES[br]["animal"],
            "element": el,
            "liu_qin": lq,
            "liu_qin_meaning": data["liu_qin"][lq],
            "general": gen_meta,
            "is_xun_kong": br in xun_kong_branches,
        })

    # 12er Himmel-/Erdscheibe für Tafel-SVG
    plate: list[dict[str, Any]] = []
    for e_br in BRANCH_ORDER:
        h_br = heaven_on[e_br]
        gen_ch = general_by_earth[e_br]
        plate.append({
            "earth": e_br,
            "earth_animal": BRANCHES[e_br]["animal"],
            "earth_element": BRANCHES[e_br]["element"],
            "heaven": h_br,
            "heaven_animal": BRANCHES[h_br]["animal"],
            "heaven_element": BRANCHES[h_br]["element"],
            "general": data["generals"][gen_ch],
            "is_xun_kong": h_br in xun_kong_branches,
            "is_hour_palace": e_br == hour_branch,
            "is_day_palace": e_br == day_branch,
        })

    zong_meta = data["zong_men"][zong_key]
    final_tr = transmissions[2]
    verdict = (
        f"Die Konstellation folgt dem Muster „{zong_meta['name_de']}“. "
        f"Der Verlauf startet über {transmissions[0]['branch']} ({transmissions[0]['general']['name_de']} · {transmissions[0]['liu_qin']}), "
        f"wandelt sich über {transmissions[1]['branch']} ({transmissions[1]['general']['name_de']}) "
        f"und mündet in {final_tr['branch']} ({final_tr['general']['name_de']} · {final_tr['liu_qin']})"
        + (" — Achtung: Xun Kong (Leerzweig) am Ende deutet auf Offenheit oder Verzögerung." if final_tr["is_xun_kong"] else ".")
    )

    return {
        "source": "Da Liu Ren · Klassische 4 Klassen, 3 Übertragungen & 12 Generäle (Swiss Ephemeris + lunar-python)",
        "meta": data["meta"],
        "question": question.strip(),
        "true_solar_time": tst_info["tst_display"],
        "sun_longitude": round(sun_lon, 3),
        "pillars": {
            "year": year_gz,
            "month": month_gz,
            "day": day_gz,
            "hour": hour_gz,
        },
        "day_stem_info": STEMS[day_stem],
        "day_branch_info": BRANCHES[day_branch],
        "yue_jiang": yue_jiang_meta,
        "gui_ren_mode": "Tag-Edelmann (晝貴)" if is_daytime else "Nacht-Edelmann (夜貴)",
        "generals_direction": "Vorwärts (Uhrzeigersinn)" if generals_forward else "Rückwärts (Gegenuhrzeigersinn)",
        "xun_kong": xun_kong_branches,
        "zong_men": {
            "key": zong_key,
            **zong_meta,
        },
        "lessons": lessons,
        "transmissions": transmissions,
        "plate": plate,
        "verdict": verdict,
    }
