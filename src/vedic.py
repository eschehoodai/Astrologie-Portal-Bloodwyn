"""Vedische Astrologie (Jyotish) Engine: Siderische Grahas, Lagna, 27 Nakshatras, D1/D9 & Vimshottari Dasha.

Reine Eigenimplementierung auf Basis von pyswisseph (FLG_SIDEREAL + set_sid_mode).
Referenz-Logik: PyJHora (nicht installiert, Render-512-MB-RAM-Limit).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import swisseph as swe

from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

AYANAMSAS: dict[str, tuple[int, str]] = {
    "lahiri": (swe.SIDM_LAHIRI, "Lahiri (Chitrapaksha)"),
    "raman": (swe.SIDM_RAMAN, "B. V. Raman"),
    "krishnamurti": (swe.SIDM_KRISHNAMURTI, "Krishnamurti (KP)"),
}

# (Sanskrit, Deutsch, Symbol, Herrscher-Key)
RASHIS: tuple[tuple[str, str, str, str], ...] = (
    ("Mesha", "Widder", "♈\uFE0E", "mars"),
    ("Vrishabha", "Stier", "♉\uFE0E", "venus"),
    ("Mithuna", "Zwillinge", "♊\uFE0E", "mercury"),
    ("Karka", "Krebs", "♋\uFE0E", "moon"),
    ("Simha", "Löwe", "♌\uFE0E", "sun"),
    ("Kanya", "Jungfrau", "♍\uFE0E", "mercury"),
    ("Tula", "Waage", "♎\uFE0E", "venus"),
    ("Vrishchika", "Skorpion", "♏\uFE0E", "mars"),
    ("Dhanu", "Schütze", "♐\uFE0E", "jupiter"),
    ("Makara", "Steinbock", "♑\uFE0E", "saturn"),
    ("Kumbha", "Wassermann", "♒\uFE0E", "saturn"),
    ("Meena", "Fische", "♓\uFE0E", "jupiter"),
)

# key, swe_id (None = abgeleitet), Sanskrit, Deutsch, Symbol
GRAHAS: tuple[tuple[str, int | None, str, str, str], ...] = (
    ("sun", swe.SUN, "Surya", "Sonne", "☉"),
    ("moon", swe.MOON, "Chandra", "Mond", "☽"),
    ("mars", swe.MARS, "Mangala", "Mars", "♂"),
    ("mercury", swe.MERCURY, "Budha", "Merkur", "☿"),
    ("jupiter", swe.JUPITER, "Guru", "Jupiter", "♃"),
    ("venus", swe.VENUS, "Shukra", "Venus", "♀"),
    ("saturn", swe.SATURN, "Shani", "Saturn", "♄"),
    ("rahu", swe.TRUE_NODE, "Rahu", "Nördl. Mondknoten", "☊"),
    ("ketu", None, "Ketu", "Südl. Mondknoten", "☋"),
)
GRAHA_NAMES = {g[0]: g[2] for g in GRAHAS}
GRAHA_SHORT = {"sun": "Su", "moon": "Mo", "mars": "Ma", "mercury": "Me", "jupiter": "Ju", "venus": "Ve", "saturn": "Sa", "rahu": "Ra", "ketu": "Ke"}

# Würden (Rashi-Index): Erhöhung, Fall, eigene Zeichen
EXALTATION = {"sun": 0, "moon": 1, "mars": 9, "mercury": 5, "jupiter": 3, "venus": 11, "saturn": 6, "rahu": 1, "ketu": 7}
DEBILITATION = {k: (v + 6) % 12 for k, v in EXALTATION.items()}
OWN_SIGNS = {"sun": (4,), "moon": (3,), "mars": (0, 7), "mercury": (2, 5), "jupiter": (8, 11), "venus": (1, 6), "saturn": (9, 10)}

# 27 Nakshatras: (Name, Deutsch/Symbol, Gottheit)
NAKSHATRAS: tuple[tuple[str, str, str], ...] = (
    ("Ashwini", "Pferdekopf", "Ashvins"),
    ("Bharani", "Yoni", "Yama"),
    ("Krittika", "Rasiermesser / Flamme", "Agni"),
    ("Rohini", "Ochsenkarren", "Brahma (Prajapati)"),
    ("Mrigashira", "Hirschkopf", "Soma"),
    ("Ardra", "Träne / Diamant", "Rudra"),
    ("Punarvasu", "Köcher mit Pfeilen", "Aditi"),
    ("Pushya", "Kuheuter / Lotus", "Brihaspati"),
    ("Ashlesha", "Zusammengerollte Schlange", "Nagas"),
    ("Magha", "Königsthron", "Pitris (Ahnen)"),
    ("Purva Phalguni", "Vorderbeine des Bettes", "Bhaga"),
    ("Uttara Phalguni", "Hinterbeine des Bettes", "Aryaman"),
    ("Hasta", "Hand", "Savitar"),
    ("Chitra", "Leuchtende Perle", "Tvashtar (Vishvakarma)"),
    ("Swati", "Junger Spross im Wind", "Vayu"),
    ("Vishakha", "Triumphbogen", "Indra-Agni"),
    ("Anuradha", "Lotusblüte", "Mitra"),
    ("Jyeshtha", "Ohrring / Schirm", "Indra"),
    ("Mula", "Gebündelte Wurzeln", "Nirriti"),
    ("Purva Ashadha", "Elefantenzahn / Fächer", "Apas"),
    ("Uttara Ashadha", "Elefantenzahn / Bett", "Vishvadevas"),
    ("Shravana", "Ohr / drei Fußspuren", "Vishnu"),
    ("Dhanishta", "Trommel", "Vasus"),
    ("Shatabhisha", "Leerer Kreis", "Varuna"),
    ("Purva Bhadrapada", "Schwert / Bettvorderseite", "Aja Ekapada"),
    ("Uttara Bhadrapada", "Zwillingsfisch / Bettrückseite", "Ahir Budhnya"),
    ("Revati", "Fisch / Trommel", "Pushan"),
)

# Vimshottari-Reihenfolge (120 Jahre)
DASHA_ORDER: tuple[str, ...] = ("ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn", "mercury")
DASHA_YEARS: dict[str, int] = {"ketu": 7, "venus": 20, "sun": 6, "moon": 10, "mars": 7, "rahu": 18, "jupiter": 16, "saturn": 19, "mercury": 17}
DASHA_YEAR_DAYS = 365.25

NAK_SPAN = 360.0 / 27.0  # 13°20'
PADA_SPAN = NAK_SPAN / 4.0  # 3°20'


def _format_dms(deg_in_sign: float) -> str:
    total = round(deg_in_sign * 3600)
    d, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{d:02d}°{m:02d}'{s:02d}\""


def nakshatra_info(longitude: float) -> dict[str, Any]:
    """Berechnet Nakshatra (13°20'), Pada (3°20'), Herrscher und Fortschritt für eine siderische Länge."""
    lon = float(longitude) % 360.0
    idx = int(lon // NAK_SPAN) % 27
    within = lon - idx * NAK_SPAN
    pada = int(within // PADA_SPAN) + 1
    lord = DASHA_ORDER[idx % 9]
    name, symbol, deity = NAKSHATRAS[idx]
    return {
        "index": idx + 1,
        "name": name,
        "symbol": symbol,
        "deity": deity,
        "pada": min(pada, 4),
        "lord": lord,
        "lord_name": GRAHA_NAMES[lord],
        "progress": round(within / NAK_SPAN, 6),
    }


def navamsa_sign(longitude: float) -> int:
    """D9-Navamsha: Jedes Zeichen in 9 Teile à 3°20'; fortlaufende Zählung ab Widder ergibt das Navamsha-Zeichen."""
    return int((float(longitude) % 360.0) * 9.0 // 30.0) % 12


def _dignity(key: str, sign_idx: int) -> str:
    if EXALTATION.get(key) == sign_idx:
        return "Erhöht (Uccha)"
    if DEBILITATION.get(key) == sign_idx:
        return "Im Fall (Neecha)"
    if sign_idx in OWN_SIGNS.get(key, ()):
        return "Eigenes Zeichen (Svakshetra)"
    return "Neutral"


def _sign_dict(sign_idx: int) -> dict[str, Any]:
    s = RASHIS[sign_idx]
    return {"index": sign_idx, "sanskrit": s[0], "name": s[1], "symbol": s[2], "lord": s[3], "lord_name": GRAHA_NAMES[s[3]]}


def _add_years(dt: datetime, years: float) -> datetime:
    return dt + timedelta(days=years * DASHA_YEAR_DAYS)


def calculate_vimshottari(moon_longitude: float, birth_utc: datetime, target_utc: datetime | None = None) -> dict[str, Any]:
    """Vollständiger 120-Jahres-Vimshottari-Zyklus (Mahadasha + Antardasha) aus der exakten Mondposition."""
    nak = nakshatra_info(moon_longitude)
    start_lord = nak["lord"]
    elapsed_frac = nak["progress"]
    start_years = DASHA_YEARS[start_lord]
    balance_years = (1.0 - elapsed_frac) * start_years
    # Theoretischer Beginn der ersten Mahadasha vor der Geburt
    cycle_start = _add_years(birth_utc, -elapsed_frac * start_years)
    target = target_utc or datetime.now(timezone.utc)

    order_start = DASHA_ORDER.index(start_lord)
    mahadashas: list[dict[str, Any]] = []
    current_md = None
    current_ad = None
    md_start = cycle_start
    for i in range(9):
        md_lord = DASHA_ORDER[(order_start + i) % 9]
        md_years = DASHA_YEARS[md_lord]
        md_end = _add_years(md_start, md_years)
        antardashas = []
        ad_start = md_start
        md_idx = DASHA_ORDER.index(md_lord)
        for j in range(9):
            ad_lord = DASHA_ORDER[(md_idx + j) % 9]
            ad_years = md_years * DASHA_YEARS[ad_lord] / 120.0
            ad_end = _add_years(ad_start, ad_years)
            is_current = ad_start <= target < ad_end
            ad = {
                "lord": ad_lord,
                "lord_name": GRAHA_NAMES[ad_lord],
                "start": ad_start.date().isoformat(),
                "end": ad_end.date().isoformat(),
                "years": round(ad_years, 4),
                "is_current": is_current,
            }
            antardashas.append(ad)
            if is_current:
                current_ad = ad
            ad_start = ad_end
        is_current_md = md_start <= target < md_end
        md = {
            "lord": md_lord,
            "lord_name": GRAHA_NAMES[md_lord],
            "years": md_years,
            "start": md_start.date().isoformat(),
            "end": md_end.date().isoformat(),
            "start_year_float": round(md_start.year + (md_start.timetuple().tm_yday - 1) / 365.25, 4),
            "end_year_float": round(md_end.year + (md_end.timetuple().tm_yday - 1) / 365.25, 4),
            "is_birth_dasha": i == 0,
            "is_current": is_current_md,
            "antardashas": antardashas,
        }
        if is_current_md:
            current_md = md
        mahadashas.append(md)
        md_start = md_end

    return {
        "system": "Vimshottari (120 Jahre)",
        "janma_nakshatra": nak["name"],
        "start_lord": start_lord,
        "start_lord_name": GRAHA_NAMES[start_lord],
        "elapsed_fraction": round(elapsed_frac, 6),
        "balance_at_birth_years": round(balance_years, 4),
        "balance_at_birth_display": _years_display(balance_years),
        "cycle_start": cycle_start.date().isoformat(),
        "target_date": target.date().isoformat(),
        "current_mahadasha": {k: v for k, v in current_md.items() if k != "antardashas"} if current_md else None,
        "current_antardasha": current_ad,
        "mahadashas": mahadashas,
    }


def _years_display(years: float) -> str:
    y = int(years)
    rem_months = (years - y) * 12.0
    m = int(rem_months)
    d = int(round((rem_months - m) * 30.4375))
    if d >= 30:
        d = 0
        m += 1
    if m >= 12:
        m = 0
        y += 1
    return f"{y} J. {m} M. {d} T."


def calculate_vedic(
    jd_ut: float,
    utc_iso: str,
    latitude: float,
    longitude: float,
    ayanamsa: str = "lahiri",
    target_date: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet ein siderisches Jyotish-Horoskop (D1 Rashi, D9 Navamsha, Nakshatras, Vimshottari Dasha)."""
    ayanamsa_key = str(ayanamsa or "lahiri").strip().lower()
    if ayanamsa_key not in AYANAMSAS:
        raise ValueError(f"Unbekanntes Ayanamsa '{ayanamsa}'. Erlaubt: {', '.join(AYANAMSAS)}")
    sid_mode, ayanamsa_label = AYANAMSAS[ayanamsa_key]

    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))
    swe.set_sid_mode(sid_mode, 0, 0)
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL

    ayanamsa_value = float(swe.get_ayanamsa_ut(jd_ut))

    # Lagna (siderischer Aszendent) über Ganzzeichen-Häuser
    _cusps, ascmc = swe.houses_ex(jd_ut, float(latitude), float(longitude), b"W", swe.FLG_SIDEREAL)
    lagna_lon = float(ascmc[0]) % 360.0
    lagna_sign = int(lagna_lon // 30) % 12
    lagna_d9 = navamsa_sign(lagna_lon)

    grahas: list[dict[str, Any]] = []
    rahu_lon = None
    rahu_speed = 0.0
    for key, swe_id, sanskrit, name_de, symbol in GRAHAS:
        if swe_id is None:
            lon = (rahu_lon + 180.0) % 360.0  # Ketu exakt gegenüber Rahu
            speed = rahu_speed
        else:
            res, _ = swe.calc_ut(jd_ut, swe_id, flags)
            lon = float(res[0]) % 360.0
            speed = float(res[3])
            if key == "rahu":
                rahu_lon, rahu_speed = lon, speed
        sign_idx = int(lon // 30) % 12
        d9 = navamsa_sign(lon)
        house = (sign_idx - lagna_sign) % 12 + 1
        grahas.append(
            {
                "key": key,
                "sanskrit": sanskrit,
                "name": name_de,
                "symbol": symbol,
                "short": GRAHA_SHORT[key],
                "longitude": round(lon, 6),
                "sign": _sign_dict(sign_idx),
                "degree_in_sign": round(lon % 30.0, 6),
                "position": f"{_format_dms(lon % 30.0)} {RASHIS[sign_idx][0]}",
                "house": house,
                "retrograde": speed < 0 if key not in ("rahu", "ketu") else True,
                "speed": round(speed, 6),
                "nakshatra": nakshatra_info(lon),
                "navamsa_sign": _sign_dict(d9),
                "vargottama": d9 == sign_idx,
                "dignity": _dignity(key, sign_idx),
            }
        )

    # Ganzzeichen-Bhavas
    occupants: dict[int, list[str]] = {i: [] for i in range(12)}
    d9_occupants: dict[int, list[str]] = {i: [] for i in range(12)}
    for g in grahas:
        occupants[g["sign"]["index"]].append(g["short"])
        d9_occupants[g["navamsa_sign"]["index"]].append(g["short"])

    bhavas = []
    for h in range(12):
        sign_idx = (lagna_sign + h) % 12
        bhavas.append(
            {
                "house": h + 1,
                "sign": _sign_dict(sign_idx),
                "occupants": occupants[sign_idx],
            }
        )

    d1_chart = {RASHIS[i][0]: occupants[i] for i in range(12)}
    d9_chart = {RASHIS[i][0]: d9_occupants[i] for i in range(12)}

    moon = next(g for g in grahas if g["key"] == "moon")
    birth_utc = datetime.fromisoformat(utc_iso.replace("Z", "+00:00"))
    if birth_utc.tzinfo is None:
        birth_utc = birth_utc.replace(tzinfo=timezone.utc)
    target_utc = None
    if target_date:
        target_utc = datetime.fromisoformat(str(target_date)).replace(tzinfo=timezone.utc)
    dasha = calculate_vimshottari(moon["longitude"], birth_utc, target_utc)

    return {
        "source": "pyswisseph · FLG_SIDEREAL · Ganzzeichen-Bhavas",
        "ayanamsa": {"key": ayanamsa_key, "label": ayanamsa_label, "value": round(ayanamsa_value, 6), "display": _format_dms(ayanamsa_value)},
        "lagna": {
            "longitude": round(lagna_lon, 6),
            "sign": _sign_dict(lagna_sign),
            "position": f"{_format_dms(lagna_lon % 30.0)} {RASHIS[lagna_sign][0]}",
            "nakshatra": nakshatra_info(lagna_lon),
            "navamsa_sign": _sign_dict(lagna_d9),
        },
        "grahas": grahas,
        "bhavas": bhavas,
        "janma_nakshatra": moon["nakshatra"],
        "janma_rashi": moon["sign"],
        "charts": {
            "d1": {"title": "D1 · Rashi", "lagna_sign": lagna_sign, "signs": d1_chart},
            "d9": {"title": "D9 · Navamsha", "lagna_sign": lagna_d9, "signs": d9_chart},
        },
        "dasha": dasha,
    }
