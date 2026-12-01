from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import find_body_longitude_jd, jd_to_utc_iso
from src.calculator import DEFAULT_EPHE_DIR
from src.geocoding import convert_local_to_utc_and_jd
from src.ephemeris_setup import ensure_ephemeris_files

STAR_INFO: dict[int, dict[str, str]] = {
    1: {
        "name": "1 Weißes Wasser",
        "element": "Wasser",
        "symbol": "💧",
        "trigram": "Kan ☵",
        "direction": "Norden",
        "color": "Weiß / Dunkelblau",
        "traits": "Tiefgründig, anpassungsfähig, diplomatisch, intuitiv und beharrlich.",
    },
    2: {
        "name": "2 Schwarze Erde",
        "element": "Erde",
        "symbol": "🪨",
        "trigram": "Kun ☷",
        "direction": "Südwesten",
        "color": "Schwarz / Erdgelb",
        "traits": "Nährend, verlässlich, geduldig, fürsorglich und praxisnah.",
    },
    3: {
        "name": "3 Türkiser Donner",
        "element": "Holz",
        "symbol": "⚡",
        "trigram": "Zhen ☳",
        "direction": "Osten",
        "color": "Hellgrün / Türkis",
        "traits": "Pioniergeist, impulsiv, ehrlich, voller Aufbruchs- und Tatkraft.",
    },
    4: {
        "name": "4 Grüner Wind",
        "element": "Holz",
        "symbol": "🍃",
        "trigram": "Xun ☴",
        "direction": "Südosten",
        "color": "Smaragdgrün",
        "traits": "Kommunikativ, feinfühlig, vermittelnd, kreativ und wissbegierig.",
    },
    5: {
        "name": "5 Gelbe Mitte",
        "element": "Erde",
        "symbol": "☀️",
        "trigram": "Zentrum ☯",
        "direction": "Zentrum",
        "color": "Goldgelb",
        "traits": "Zentrierend, magnetisch, kraftvoll, führungsstark und transformierend.",
    },
    6: {
        "name": "6 Weißer Himmel",
        "element": "Metall",
        "symbol": "⚔️",
        "trigram": "Qian ☰",
        "direction": "Nordwesten",
        "color": "Silber / Weiß",
        "traits": "Prinzipientreu, strukturiert, verantwortungsvoll, zielstrebig.",
    },
    7: {
        "name": "7 Roter See",
        "element": "Metall",
        "symbol": "💎",
        "trigram": "Dui ☱",
        "direction": "Westen",
        "color": "Rot / Gold",
        "traits": "Charmant, genussfreudig, wortgewandt, ästhetisch und gesellig.",
    },
    8: {
        "name": "8 Weißer Berg",
        "element": "Erde",
        "symbol": "⛰️",
        "trigram": "Gen ☶",
        "direction": "Nordosten",
        "color": "Weiß / Ocker",
        "traits": "Ruhig, tiefdenkend, beständig, nach innerer Wahrheit strebend.",
    },
    9: {
        "name": "9 Purpurnes Feuer",
        "element": "Feuer",
        "symbol": "🔥",
        "trigram": "Li ☲",
        "direction": "Süden",
        "color": "Purpur / Rot",
        "traits": "Strahlend, visionär, leidenschaftlich, scharfsinnig und inspirierend.",
    },
}

CYCLE_HOUSES: dict[int, dict[str, str]] = {
    1: {"season": "Tiefer Winter (Keimung)", "theme": "Rückzug, Planung, neue Samen legen, innere Klärung."},
    2: {"season": "Vorfrühling (Vorbereitung)", "theme": "Geduldige Bodenarbeit, Kooperation, Fundament festigen."},
    3: {"season": "Frühling (Aufbruch)", "theme": "Wachstum, Durchbruch, Sichtbarkeit, mutige erste Schritte."},
    4: {"season": "Spätfrühling (Ausbreitung)", "theme": "Vernetzung, Harmonie, Reisen, Verträge und Reifung."},
    5: {"season": "Zentrum (Wendepunkt)", "theme": "Standortbestimmung, starke Transformation, innere Mitte halten."},
    6: {"season": "Frühsommer (Ordnung)", "theme": "Verantwortung, Autorität, Fokus, Ergebnisse strukturieren."},
    7: {"season": "Spätsommer (Ernte & Freude)", "theme": "Genuss, Kommunikation, finanzielle/soziale Ernte."},
    8: {"season": "Herbst (Stillstand & Wandel)", "theme": "Richtungswechsel, Innehalten, Wesentliches vom Ballast trennen."},
    9: {"season": "Hochsommer (Gipfel & Licht)", "theme": "Höchste Sichtbarkeit, Erkenntnis, Abschluss eines 9-Jahres-Zyklus."},
}

GENERATING = {
    "Holz": "Feuer",
    "Feuer": "Erde",
    "Erde": "Metall",
    "Metall": "Wasser",
    "Wasser": "Holz",
}

CONTROLLING = {
    "Holz": "Erde",
    "Erde": "Wasser",
    "Wasser": "Feuer",
    "Feuer": "Metall",
    "Metall": "Holz",
}

MONTH_START_BY_GROUP = {
    1: 8, 4: 8, 7: 8,
    2: 2, 5: 2, 8: 2,
    3: 5, 6: 5, 9: 5,
}


def _year_star_from_solar_year(solar_year: int) -> int:
    digital_root = ((int(solar_year) - 1) % 9) + 1
    star = 11 - digital_root
    return star - 9 if star > 9 else star


def _element_relation(a: str, b: str) -> str:
    if a == b:
        return "Harmonie (gleiches Element)"
    if GENERATING.get(a) == b:
        return f"Nährend ({a} nährt {b})"
    if GENERATING.get(b) == a:
        return f"Unterstützt ({b} nährt {a})"
    if CONTROLLING.get(a) == b:
        return f"Führend ({a} kontrolliert {b})"
    return f"Spannungsfeld ({b} fordert {a})"


def _find_lichun_jd(year: int) -> float:
    low_jd = float(swe.julday(year, 1, 20, 0.0))
    high_jd = float(swe.julday(year, 2, 20, 0.0))
    return find_body_longitude_jd(swe.SUN, 315.0, low_jd, high_jd, swe.FLG_SWIEPH)


def calculate_nine_star_ki(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    target_date: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das japanische Nine-Star-Ki-Profil inkl. Li-Chun-Grenze, Lo-Shu-Matrix & 9-Jahres-Zyklus."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))

    time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
    birth_jd = float(time_info["jd_ut"])
    sun_lon = float(swe.calc_ut(birth_jd, swe.SUN, swe.FLG_SWIEPH)[0][0]) % 360.0

    lichun_jd = _find_lichun_jd(year)
    born_before_lichun = birth_jd < lichun_jd
    solar_year = year - 1 if born_before_lichun else year

    principal_star = _year_star_from_solar_year(solar_year)
    solar_month_idx = int(((sun_lon - 315.0) % 360.0) // 30.0)
    month_start = MONTH_START_BY_GROUP[principal_star]
    character_star = ((month_start - solar_month_idx - 1) % 9) + 1
    energetic_star = ((character_star - principal_star + 4) % 9) + 1

    p_info = STAR_INFO[principal_star]
    c_info = STAR_INFO[character_star]
    e_info = STAR_INFO[energetic_star]

    # Ziel-Datum für 9-Jahres-Zyklus & aktuelles Lo-Shu
    target_dt = date.fromisoformat(target_date) if target_date else datetime.now(timezone.utc).date()
    target_jd = float(swe.julday(target_dt.year, target_dt.month, target_dt.day, 12.0))
    target_lichun = _find_lichun_jd(target_dt.year)
    target_solar_year = target_dt.year - 1 if target_jd < target_lichun else target_dt.year
    target_year_star = _year_star_from_solar_year(target_solar_year)

    personal_house = ((principal_star - target_year_star + 4) % 9) + 1
    cycle_info = CYCLE_HOUSES[personal_house]

    # Lo Shu 3x3 (Standard-Paläste: [[4,9,2],[3,5,7],[8,1,6]])
    base_loshu = [[4, 9, 2], [3, 5, 7], [8, 1, 6]]
    year_loshu = [
        [
            {
                "palace": palace,
                "star": ((target_year_star + (palace - 5) - 1) % 9) + 1,
                "star_info": STAR_INFO[((target_year_star + (palace - 5) - 1) % 9) + 1],
                "is_personal": (((target_year_star + (palace - 5) - 1) % 9) + 1) == principal_star,
            }
            for palace in row
        ]
        for row in base_loshu
    ]

    return {
        "source": "Nine Star Ki (Kyūsei Kigaku · Exakte Li-Chun-Sonnenwende über Swiss Ephemeris)",
        "profile_code": f"{principal_star}.{character_star}.{energetic_star}",
        "solar_year": solar_year,
        "solar_month_index": solar_month_idx + 1,
        "sun_longitude": round(sun_lon, 4),
        "lichun_utc": jd_to_utc_iso(lichun_jd),
        "born_before_lichun": born_before_lichun,
        "principal": {"number": principal_star, **p_info},
        "character": {"number": character_star, **c_info},
        "energetic": {"number": energetic_star, **e_info},
        "dynamics": {
            "principal_vs_character": _element_relation(p_info["element"], c_info["element"]),
            "principal_vs_energetic": _element_relation(p_info["element"], e_info["element"]),
        },
        "target_cycle": {
            "target_date": target_dt.isoformat(),
            "target_solar_year": target_solar_year,
            "world_year_star": target_year_star,
            "world_year_info": STAR_INFO[target_year_star],
            "personal_house": personal_house,
            "personal_house_info": STAR_INFO[personal_house],
            "season": cycle_info["season"],
            "theme": cycle_info["theme"],
        },
        "loshu_matrix": year_loshu,
    }
