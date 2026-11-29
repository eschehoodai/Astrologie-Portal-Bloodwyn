"""Feng-Shui-Berechnungs-Engine: Ba Zhai (Acht Häuser / Kua-Zahl) & Xuan Kong Fliegende Sterne."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.bazi import get_bazi_solar_year
from src.ephemeris_setup import DEFAULT_EPHE_DIR

# ---------------------------------------------------------------------------
# 1. Ba Zhai (Acht Häuser / Kompass-Schule) — Persönliche Kua-Zahl (Ming Gua)
# ---------------------------------------------------------------------------

KUA_INFO: dict[int, dict[str, str]] = {
    1: {"trigram": "Kan (☵)", "element": "Wasser", "group": "Ostgruppe", "summary": "Fließend, tiefgründig, anpassungsfähig und diplomatisch."},
    2: {"trigram": "Kun (☷)", "element": "Erde", "group": "Westgruppe", "summary": "Fürsorglich, beständig, verbindend und praktisch geerdet."},
    3: {"trigram": "Zhen (☳)", "element": "Holz", "group": "Ostgruppe", "summary": "Dynamisch, mutig, initiativ und wachstumsorientiert."},
    4: {"trigram": "Xun (☴)", "element": "Holz", "group": "Ostgruppe", "summary": "Feinfühlig, kommunikativ, kreativ und harmonisierend."},
    6: {"trigram": "Qian (☰)", "element": "Metall", "group": "Westgruppe", "summary": "Führungsstark, strukturiert, verantwortungsbewusst und klar."},
    7: {"trigram": "Dui (☱)", "element": "Metall", "group": "Westgruppe", "summary": "Lebensfroh, charmant, ausdrucksstark und genussfähig."},
    8: {"trigram": "Gen (☶)", "element": "Erde", "group": "Westgruppe", "summary": "Ruhig, verlässlich, reflektiert und stark verwurzelt."},
    9: {"trigram": "Li (☲)", "element": "Feuer", "group": "Ostgruppe", "summary": "Strahlend, inspirierend, klarsichtig und begeisterungsfähig."},
}

BA_ZHAI_STARS: dict[str, dict[str, Any]] = {
    "Sheng Qi": {"auspicious": True, "rank": 1, "label_de": "Lebensenergie & Erfolg", "tip": "Beste Richtung für Schreibtisch, Karriere, Vitalität und Wachstum."},
    "Tian Yi": {"auspicious": True, "rank": 2, "label_de": "Himmlischer Arzt (Gesundheit)", "tip": "Ideal für Schlafplatz, Erholung, Regeneration und unterstützende Mentoren."},
    "Yan Nian": {"auspicious": True, "rank": 3, "label_de": "Harmonie & Beziehungen", "tip": "Stärkt Partnerschaft, Familie, Teamgeist und langfristige Stabilität."},
    "Fu Wei": {"auspicious": True, "rank": 4, "label_de": "Klarheit & innere Ruhe", "tip": "Gut für Lernen, Meditation, Fokus und persönliche Weiterentwicklung."},
    "Huo Hai": {"auspicious": False, "rank": 5, "label_de": "Kleine Hindernisse", "tip": "Eher neutral bis unruhig — gut für Nebenräume oder Abstellflächen."},
    "Wu Gui": {"auspicious": False, "rank": 6, "label_de": "Fünf Geister (Unruhe)", "tip": "Kann Hektik oder Missverständnisse fördern — ruhig und aufgeräumt halten."},
    "Liu Sha": {"auspicious": False, "rank": 7, "label_de": "Sechs Konflikte", "tip": "Spannungsanfällig bei Beziehungen — besser für Bad, Flur oder Stauraum."},
    "Jue Ming": {"auspicious": False, "rank": 8, "label_de": "Totaler Energieverlust", "tip": "Ungünstigste Ausrichtung für Bett oder Schreibtisch; ruhig und unaufgeregt nutzen."},
}

# Exakte Zuordnung: Kua -> {Kompassrichtung: Ba-Zhai-Stern}
KUA_DIRECTIONS: dict[int, dict[str, str]] = {
    1: {"SO": "Sheng Qi", "O": "Tian Yi", "S": "Yan Nian", "N": "Fu Wei", "W": "Huo Hai", "NO": "Wu Gui", "NW": "Liu Sha", "SW": "Jue Ming"},
    2: {"NO": "Sheng Qi", "W": "Tian Yi", "NW": "Yan Nian", "SW": "Fu Wei", "O": "Huo Hai", "SO": "Wu Gui", "S": "Liu Sha", "N": "Jue Ming"},
    3: {"S": "Sheng Qi", "N": "Tian Yi", "SO": "Yan Nian", "O": "Fu Wei", "SW": "Huo Hai", "NW": "Wu Gui", "NO": "Liu Sha", "W": "Jue Ming"},
    4: {"N": "Sheng Qi", "S": "Tian Yi", "O": "Yan Nian", "SO": "Fu Wei", "NW": "Huo Hai", "SW": "Wu Gui", "W": "Liu Sha", "NO": "Jue Ming"},
    6: {"W": "Sheng Qi", "NO": "Tian Yi", "SW": "Yan Nian", "NW": "Fu Wei", "SO": "Huo Hai", "O": "Wu Gui", "N": "Liu Sha", "S": "Jue Ming"},
    7: {"NW": "Sheng Qi", "SW": "Tian Yi", "NO": "Yan Nian", "W": "Fu Wei", "N": "Huo Hai", "S": "Wu Gui", "SO": "Liu Sha", "O": "Jue Ming"},
    8: {"SW": "Sheng Qi", "NW": "Tian Yi", "W": "Yan Nian", "NO": "Fu Wei", "S": "Huo Hai", "N": "Wu Gui", "O": "Liu Sha", "SO": "Jue Ming"},
    9: {"O": "Sheng Qi", "SO": "Tian Yi", "N": "Yan Nian", "S": "Fu Wei", "NO": "Huo Hai", "W": "Wu Gui", "SW": "Liu Sha", "NW": "Jue Ming"},
}

DIRECTION_NAMES_DE: dict[str, str] = {
    "N": "Norden", "NO": "Nordosten", "O": "Osten", "SO": "Südosten",
    "S": "Süden", "SW": "Südwesten", "W": "Westen", "NW": "Nordwesten",
}


def calculate_kua_number(solar_year: int, gender: str) -> int:
    """Berechnet die klassische Kua-Zahl (Ming Gua) über jedes Jahrhundert (1800–2399)."""
    r = ((solar_year - 1) % 9) + 1  # Quersumme 1..9
    is_male = gender.lower() in ("m", "male", "männlich")
    if is_male:
        kua = ((11 - r - 1) % 9) + 1
        return 2 if kua == 5 else kua
    kua = ((r + 4 - 1) % 9) + 1
    return 8 if kua == 5 else kua


def calculate_ba_zhai(
    solar_year: int,
    gender: str,
) -> dict[str, Any]:
    """Berechnet Kua-Zahl, Ost-/Westgruppe und alle 8 Himmelsrichtungen (Ba Zhai)."""
    kua = calculate_kua_number(solar_year, gender)
    info = KUA_INFO[kua]
    dir_map = KUA_DIRECTIONS[kua]

    directions = []
    for code in ("N", "NO", "O", "SO", "S", "SW", "W", "NW"):
        star_name = dir_map[code]
        meta = BA_ZHAI_STARS[star_name]
        directions.append(
            {
                "code": code,
                "name_de": DIRECTION_NAMES_DE[code],
                "star": star_name,
                "label_de": meta["label_de"],
                "auspicious": meta["auspicious"],
                "rank": meta["rank"],
                "tip": meta["tip"],
            }
        )

    directions_sorted = sorted(directions, key=lambda d: d["rank"])

    return {
        "solar_year": solar_year,
        "gender": "männlich" if gender.lower() in ("m", "male", "männlich") else "weiblich",
        "kua": kua,
        "trigram": info["trigram"],
        "element": info["element"],
        "group": info["group"],
        "summary": info["summary"],
        "auspicious_directions": [d for d in directions_sorted if d["auspicious"]],
        "inauspicious_directions": [d for d in directions_sorted if not d["auspicious"]],
        "directions": directions,
    }


# ---------------------------------------------------------------------------
# 2. Xuan Kong Fei Xing (Fliegende Sterne / 9 Paläste)
# ---------------------------------------------------------------------------

# 24 Berge (24 Mountains, je 15°): (Startgrad, Name, Palast-Nr., Yuan-Long 1=Erde/2=Himmel/3=Mensch)
# Palast-Nummern im Lo Shu: 1=N, 2=SW, 3=O, 4=SO, 5=Mitte, 6=NW, 7=W, 8=NO, 9=S
TWENTY_FOUR_MOUNTAINS: tuple[tuple[str, str, int, int], ...] = (
    ("子 Zi", "N2 (Mitte Nord)", 1, 2),       # 352.5° - 7.5°
    ("癸 Gui", "N3 (Nord-Ost)", 1, 3),        # 7.5° - 22.5°
    ("丑 Chou", "NO1 (Nordost-1)", 8, 1),     # 22.5° - 37.5°
    ("艮 Gen", "NO2 (Mitte Nordost)", 8, 2),  # 37.5° - 52.5°
    ("寅 Yin", "NO3 (Nordost-3)", 8, 3),      # 52.5° - 67.5°
    ("甲 Jia", "O1 (Ost-1)", 3, 1),           # 67.5° - 82.5°
    ("卯 Mao", "O2 (Mitte Ost)", 3, 2),       # 82.5° - 97.5°
    ("乙 Yi", "O3 (Ost-3)", 3, 3),            # 97.5° - 112.5°
    ("辰 Chen", "SO1 (Südost-1)", 4, 1),      # 112.5° - 127.5°
    ("巽 Xun", "SO2 (Mitte Südost)", 4, 2),   # 127.5° - 142.5°
    ("巳 Si", "SO3 (Südost-3)", 4, 3),        # 142.5° - 157.5°
    ("丙 Bing", "S1 (Süd-1)", 9, 1),          # 157.5° - 172.5°
    ("午 Wu", "S2 (Mitte Süd)", 9, 2),        # 172.5° - 187.5°
    ("丁 Ding", "S3 (Süd-3)", 9, 3),          # 187.5° - 202.5°
    ("未 Wei", "SW1 (Südwest-1)", 2, 1),      # 202.5° - 217.5°
    ("坤 Kun", "SW2 (Mitte Südwest)", 2, 2),  # 217.5° - 232.5°
    ("申 Shen", "SW3 (Südwest-3)", 2, 3),     # 232.5° - 247.5°
    ("庚 Geng", "W1 (West-1)", 7, 1),         # 247.5° - 262.5°
    ("酉 You", "W2 (Mitte West)", 7, 2),      # 262.5° - 277.5°
    ("辛 Xin", "W3 (West-3)", 7, 3),          # 277.5° - 292.5°
    ("戌 Xu", "NW1 (Nordwest-1)", 6, 1),      # 292.5° - 307.5°
    ("乾 Qian", "NW2 (Mitte Nordwest)", 6, 2),# 307.5° - 322.5°
    ("亥 Hai", "NW3 (Nordwest-3)", 6, 3),     # 322.5° - 337.5°
    ("壬 Ren", "N1 (Nord-1)", 1, 1),          # 337.5° - 352.5°
)

# Polarität (True=Yang/Vorwärts, False=Yin/Rückwärts) je (Basiszahl 1..9, Yuan-Long 1=Erde, 2=Himmel, 3=Mensch)
# Klassische San-Yuan-Xuan-Kong-Polaritätstabelle:
YUAN_LONG_YANG: dict[int, tuple[bool, bool, bool]] = {
    1: (True, False, False),   # Kan (N): Ren=Yang, Zi=Yin, Gui=Yin
    2: (False, True, True),    # Kun (SW): Wei=Yin, Kun=Yang, Shen=Yang
    3: (True, False, False),   # Zhen (O): Jia=Yang, Mao=Yin, Yi=Yin
    4: (False, True, True),    # Xun (SO): Chen=Yin, Xun=Yang, Si=Yang
    6: (False, True, True),    # Qian (NW): Xu=Yin, Qian=Yang, Hai=Yang
    7: (True, False, False),   # Dui (W): Geng=Yang, You=Yin, Xin=Yin
    8: (False, True, True),    # Gen (NO): Chou=Yin, Gen=Yang, Yin=Yang
    9: (True, False, False),   # Li (S): Bing=Yang, Wu=Yin, Ding=Yin
}

# Lo-Shu-Flugreihenfolge der Paläste (immer: 5 -> 6 -> 7 -> 8 -> 9 -> 1 -> 2 -> 3 -> 4)
LO_SHU_PATH: tuple[int, ...] = (5, 6, 7, 8, 9, 1, 2, 3, 4)

PALACE_META: dict[int, tuple[str, str]] = {
    4: ("SO", "Südosten"),
    9: ("S", "Süden"),
    2: ("SW", "Südwesten"),
    3: ("O", "Osten"),
    5: ("Mitte", "Zentrum"),
    7: ("W", "Westen"),
    8: ("NO", "Nordosten"),
    1: ("N", "Norden"),
    6: ("NW", "Nordwesten"),
}

FLYING_STAR_MEANINGS: dict[int, dict[str, str]] = {
    1: {"name": "1 · Weißer Wasserstern", "element": "Wasser", "quality": "Günstig", "meaning": "Weisheit, Karriere, Reputation und zukünftiger Wohlstand (in Periode 9 sehr stark)."},
    2: {"name": "2 · Schwarzer Erdstern", "element": "Erde", "quality": "Vorsicht / Wandel", "meaning": "Traditionell Gesundheitsthemen; in Periode 9 zunehmend auch Immobilien & Substanz — ruhig halten."},
    3: {"name": "3 · Jade-Holzstern", "element": "Holz", "quality": "Konflikt", "meaning": "Diskussionen, Hektik und Rechtsstreitigkeiten — mit Feuer-Akzenten (Rot/Licht) harmonisieren."},
    4: {"name": "4 · Grüner Holzstern", "element": "Holz", "quality": "Günstig", "meaning": "Kreativität, Lernen, Romantik und akademischer Erfolg (Wenchang)."},
    5: {"name": "5 · Gelbe Fünf", "element": "Erde", "quality": "Vorsicht", "meaning": "Starker Wandlungs- und Unruhestern — keine lauten Renovierungen, Metall-Element beruhigt."},
    6: {"name": "6 · Weißer Metallstern", "element": "Metall", "quality": "Günstig", "meaning": "Autorität, Struktur, Disziplin, Mentoren und geschäftlicher Erfolg."},
    7: {"name": "7 · Roter Metallstern", "element": "Metall", "quality": "Vorsicht", "meaning": "Scharfe Kommunikation, Missverständnisse oder Verlust — mit ruhigem Wasser ausgleichen."},
    8: {"name": "8 · Weißer Erdstern", "element": "Erde", "quality": "Abklingend günstig", "meaning": "Ehemaliger Haupt-Wohlstandsstern (Periode 8), heute solide Basis & Fleiß."},
    9: {"name": "9 · Purpur-Feuerstern", "element": "Feuer", "quality": "Sehr günstig (Periode 9)", "meaning": "Aktueller Haupt-Wohlstandsstern (2024–2043): Sichtbarkeit, Freude, Erfolg & Wachstum!"},
}


def get_san_yuan_period(year: int) -> dict[str, Any]:
    """Berechnet die 20-Jahres-San-Yuan-Periode (1..9), z. B. 2004–2023 = 8, 2024–2043 = 9."""
    # Referenz: 1864 begann Periode 1 (jeder Zyklus 180 Jahre = 9 × 20 Jahre)
    offset = (year - 1864) % 180
    period_num = (offset // 20) + 1
    start_year = year - ((year - 1864) % 20)
    end_year = start_year + 19
    return {
        "period": period_num,
        "start_year": start_year,
        "end_year": end_year,
        "label": f"Periode {period_num} ({start_year}–{end_year})",
    }


def degree_to_mountain(degree: float) -> dict[str, Any]:
    """Ordnet einen Kompassgrad (0°–359.9°) einem der 24 Berge zu."""
    deg = float(degree) % 360.0
    shifted = (deg + 7.5) % 360.0
    idx = int(shifted // 15.0) % 24
    name, label_de, palace, yuan_long = TWENTY_FOUR_MOUNTAINS[idx]
    return {
        "degree": round(deg, 1),
        "mountain": name,
        "label_de": label_de,
        "palace": palace,
        "yuan_long": yuan_long,
    }


def fly_lo_shu(center_star: int, forward: bool = True) -> dict[int, int]:
    """Lässt einen Stern (1..9) vorwärts oder rückwärts durch alle 9 Paläste fliegen."""
    result: dict[int, int] = {}
    step = 1 if forward else -1
    for idx, palace in enumerate(LO_SHU_PATH):
        star = ((center_star - 1 + idx * step) % 9) + 1
        result[palace] = star
    return result


def _is_star_yang(star: int, yuan_long: int, period: int) -> bool:
    """Bestimmt die Yin/Yang-Flugrichtung eines Sterns; bei Stern 5 zählt die Polarität des Perioden-Palasts."""
    effective = period if star == 5 else star
    if effective == 5:
        return yuan_long == 2  # Fallback (nicht regulär erreichbar außer P5)
    return YUAN_LONG_YANG[effective][yuan_long - 1]


def calculate_flying_stars(
    building_year: int,
    facing_degree: float,
    target_year: int = 2026,
) -> dict[str, Any]:
    """Berechnet die komplette Xuan-Kong-Fliegende-Sterne-9-Paläste-Matrix inkl. Jahresstern."""
    period_info = get_san_yuan_period(building_year)
    period = period_info["period"]

    facing = degree_to_mountain(facing_degree)
    sitting = degree_to_mountain((facing_degree + 180.0) % 360.0)

    # 1. Perioden-Basiskarte (immer vorwärts)
    base_chart = fly_lo_shu(period, forward=True)

    # 2. Bergstern (Mountain Star) & Wasserstern (Facing Star) bestimmen
    mountain_center = base_chart[sitting["palace"]]
    facing_center = base_chart[facing["palace"]]

    mountain_forward = _is_star_yang(mountain_center, sitting["yuan_long"], period)
    facing_forward = _is_star_yang(facing_center, facing["yuan_long"], period)

    mountain_chart = fly_lo_shu(mountain_center, forward=mountain_forward)
    facing_chart = fly_lo_shu(facing_center, forward=facing_forward)

    # 3. Jahres-Fliegender Stern (fliegt immer vorwärts; 2024=3, 2025=2, 2026=1, 2027=9)
    r_year = ((target_year - 1) % 9) + 1
    annual_center = ((11 - r_year - 1) % 9) + 1
    annual_chart = fly_lo_shu(annual_center, forward=True)

    # Klassische 3x3 Anordnung (Süden oben, Norden unten: [SO, S, SW], [O, Mitte, W], [NO, N, NW])
    grid_order = (4, 9, 2, 3, 5, 7, 8, 1, 6)
    palaces = []
    for p_num in grid_order:
        code, name_de = PALACE_META[p_num]
        b_star = base_chart[p_num]
        m_star = mountain_chart[p_num]
        f_star = facing_chart[p_num]
        a_star = annual_chart[p_num]
        palaces.append(
            {
                "palace": p_num,
                "direction": code,
                "name_de": name_de,
                "is_facing": p_num == facing["palace"],
                "is_sitting": p_num == sitting["palace"],
                "base_star": b_star,
                "mountain_star": m_star,
                "facing_star": f_star,
                "annual_star": a_star,
                "facing_meaning": FLYING_STAR_MEANINGS[f_star],
                "mountain_meaning": FLYING_STAR_MEANINGS[m_star],
                "annual_meaning": FLYING_STAR_MEANINGS[a_star],
            }
        )

    return {
        "source": "Xuan Kong Fei Xing (Lo Shu · 24 Berge · San-Yuan-Perioden)",
        "period": period_info,
        "building_year": building_year,
        "target_year": target_year,
        "facing": facing,
        "sitting": sitting,
        "mountain_flight": "Vorwärts (Yang)" if mountain_forward else "Rückwärts (Yin)",
        "facing_flight": "Vorwärts (Yang)" if facing_forward else "Rückwärts (Yin)",
        "annual_center_star": annual_center,
        "palaces": palaces,
    }


def calculate_feng_shui(
    utc_iso: str,
    jd_ut: float,
    gender: str = "female",
    building_year: int = 2024,
    facing_degree: float = 180.0,
    target_year: int = 2026,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Kombiniert Ba Zhai (persönliche Kua-Richtungen) und Xuan Kong Fliegende Sterne."""
    solar_year = get_bazi_solar_year(utc_iso, jd_ut, ephe_path=ephe_path)
    ba_zhai = calculate_ba_zhai(solar_year=solar_year, gender=gender)
    flying_stars = calculate_flying_stars(
        building_year=building_year,
        facing_degree=facing_degree,
        target_year=target_year,
    )
    return {
        "ba_zhai": ba_zhai,
        "flying_stars": flying_stars,
    }
