"""Maya-Astrologie Engine (Tzolkin, Haab, Lange Zählung mit GMT-Korrelation 584283 & Sonnenaufgangs-Check)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import swisseph as swe

from src.astro_math import find_sunrise_jd, jd_to_utc_iso
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files
from src.geocoding import convert_local_to_utc_and_jd

GMT_CORRELATION = 584283

TZOLKIN_SIGNS: tuple[tuple[str, str, str, str, str, str], ...] = (
    ("Imix", "Imox", "Krokodil / Urwasser", "Osten", "Rot", "Urvertrauen, Schöpfung, Nahrung & Neubeginn"),
    ("Ik", "Iq'", "Wind / Atem", "Norden", "Weiß", "Geist, Kommunikation, Inspiration & Wahrheit"),
    ("Akbal", "Aq'ab'al", "Nacht / Dämmerung", "Westen", "Blau", "Traumwelt, Tiefe, Mysterium & innere Fülle"),
    ("Kan", "K'at", "Samen / Eidechse", "Süden", "Gelb", "Reifung, Wachstumspotenzial & Geistesblitz"),
    ("Chicchan", "Kan", "Schlange", "Osten", "Rot", "Lebenskraft, Instinkt, Kundalini & Leidenschaft"),
    ("Cimi", "Kame", "Weltenüberbrücker", "Norden", "Weiß", "Wandlung, Loslassen & Brücke zwischen Welten"),
    ("Manik", "Kej", "Hand / Hirsch", "Westen", "Blau", "Heilkraft, Verwirklichung & Geschick"),
    ("Lamat", "Q'anil", "Stern / Kaninchen", "Süden", "Gelb", "Schönheit, Harmonie, Kunst & Ausstrahlung"),
    ("Muluc", "Toj", "Mond / Wasser", "Osten", "Rot", "Emotionale Reinigung, Opfergabe & Fluss"),
    ("Oc", "Tz'i'", "Hund", "Norden", "Weiß", "Treue, Herzensführung, Liebe & Gerechtigkeit"),
    ("Chuen", "B'atz'", "Affe", "Westen", "Blau", "Spiel, Humor, Kreativität & Weber des Lebens"),
    ("Eb", "E", "Mensch / Weg", "Süden", "Gelb", "Freier Wille, Lebensweg & Weisheit des Herzens"),
    ("Ben", "Aj", "Himmelswanderer / Schilf", "Osten", "Rot", "Forschungsgeist, Raum & Verbindung Himmel–Erde"),
    ("Ix", "I'x", "Magier / Jaguar", "Norden", "Weiß", "Zeitlosigkeit, Herzensmagie & Hüter der Erde"),
    ("Men", "Tz'ikin", "Adler", "Westen", "Blau", "Weitblick, Vision, Freiheit & Überblick"),
    ("Cib", "Ajmaq", "Krieger / Eule", "Süden", "Gelb", "Innere Stimme, Vergebung & kosmische Intelligenz"),
    ("Caban", "No'j", "Erde", "Osten", "Rot", "Synchronizität, Evolution, Weisheit & Erdung"),
    ("Etznab", "Tijax", "Spiegel / Feuerstein", "Norden", "Weiß", "Klarheit, Wahrheitsschnitt & Reflexion"),
    ("Cauac", "Kawoq", "Sturm", "Westen", "Blau", "Selbst-Erneuerung, Transformation & Katalysator"),
    ("Ahau", "Ajpu", "Sonne / Herr des Lichts", "Süden", "Gelb", "Erleuchtung, Meisterschaft, bedingungslose Liebe"),
)

GALACTIC_TONES: tuple[tuple[int, str, str], ...] = (
    (1, "Magnetisch", "Anziehung, Einheit & Bestimmung"),
    (2, "Lunar", "Polarität, Herausforderung & Balance"),
    (3, "Elektrisch", "Aktivierung, Dienst & Rhythmus"),
    (4, "Selbstbestehend", "Form, Struktur & Maß"),
    (5, "Oberton", "Ausstrahlung, Ermächtigung & Zentrum"),
    (6, "Rhythmisch", "Gleichgewicht, Alltag & Organisation"),
    (7, "Resonant", "Einstimmung, Mystik & Kanal"),
    (8, "Galaktisch", "Integrität, Harmonie & Vorbild"),
    (9, "Solar", "Absicht, Vollendung & Pulsschlag"),
    (10, "Planetar", "Manifestation & sichtbares Ergebnis"),
    (11, "Spektral", "Befreiung, Auflösung & Loslassen"),
    (12, "Kristall", "Zusammenarbeit, Vernetzung & Klarheit"),
    (13, "Kosmisch", "Präsenz, Transzendenz & Aufstieg"),
)

HAAB_MONTHS: tuple[str, ...] = (
    "Pop", "Uo", "Zip", "Zotz", "Tzec", "Xul", "Yaxkin", "Mol", "Chen",
    "Yax", "Zac", "Ceh", "Mac", "Kankin", "Muan", "Pax", "Kayab", "Cumku", "Wayeb",
)


def calculate_maya(
    day: int,
    month: int,
    year: int,
    hour: int | None = None,
    minute: int | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    timezone_name: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Maya-Tzolkin, Haab, Kalenderrunde und Lange Zählung über GMT 584283."""
    datetime(year, month, day)  # Validiert Kalenderdatum
    ensure_ephemeris_files(Path(ephe_path).resolve())

    jdn = int(round(swe.julday(int(year), int(month), int(day), 12.0)))
    days = jdn - GMT_CORRELATION

    # 1. Lange Zählung (Long Count)
    baktun = days // 144000
    rem = days % 144000
    katun = rem // 7200
    rem %= 7200
    tun = rem // 360
    rem %= 360
    uinal = rem // 20
    kin_lc = rem % 20
    long_count = f"{baktun}.{katun}.{tun}.{uinal}.{kin_lc}"

    # 2. Tzolkin (0.0.0.0.0 = 4 Ahau)
    tone_num = ((days + 3) % 13) + 1
    sign_idx = (days + 19) % 20
    kin_num = ((days + 159) % 260) + 1
    trecena_idx = (sign_idx - (tone_num - 1)) % 20

    tone_info = GALACTIC_TONES[tone_num - 1]
    sign_yuc, sign_kiche, sign_de, direction, color, meaning = TZOLKIN_SIGNS[sign_idx]
    trecena_yuc, trecena_kiche, trecena_de, _, _, _ = TZOLKIN_SIGNS[trecena_idx]

    # 3. Haab (0.0.0.0.0 = 8 Cumku -> Tag 348)
    haab_doy = (days + 348) % 365
    haab_month_idx = haab_doy // 20
    haab_day = haab_doy % 20
    haab_month_name = HAAB_MONTHS[haab_month_idx]

    # 4. Optionaler Sonnenaufgangs-Check
    sunrise_info: dict[str, Any] | None = None
    if hour is not None and minute is not None and latitude is not None and longitude is not None and timezone_name:
        time_info = convert_local_to_utc_and_jd(year, month, day, hour, minute, timezone_name)
        birth_jd = float(time_info["jd_ut"])
        day_start_jd = float(swe.julday(year, month, day, 0.0)) - float(longitude) / 360.0
        sr_jd = find_sunrise_jd(day_start_jd, latitude, longitude)
        if sr_jd is not None:
            before_sr = birth_jd < sr_jd
            sunrise_info = {
                "checked": True,
                "sunrise_utc": jd_to_utc_iso(sr_jd),
                "before_sunrise": before_sr,
                "note": (
                    "Geburt vor lokalem Sonnenaufgang: Nach traditioneller K'iche'-Tageszählung kann auch der vorherige Tag gelten."
                    if before_sr
                    else "Geburt nach lokalem Sonnenaufgang: Tageszeichen gilt eindeutig für diesen Tag."
                ),
            }

    return {
        "source": f"Reine Maya-Kalender-Mathematik (GMT-Korrelation {GMT_CORRELATION})",
        "correlation": GMT_CORRELATION,
        "jdn": jdn,
        "date_iso": f"{year:04d}-{month:02d}-{day:02d}",
        "long_count": long_count,
        "long_count_parts": {
            "baktun": baktun,
            "katun": katun,
            "tun": tun,
            "uinal": uinal,
            "kin": kin_lc,
        },
        "tzolkin": {
            "kin": kin_num,
            "tone": tone_num,
            "tone_name": tone_info[1],
            "tone_theme": tone_info[2],
            "sign_index": sign_idx,
            "sign_yucatec": sign_yuc,
            "sign_kiche": sign_kiche,
            "sign_de": sign_de,
            "direction": direction,
            "color": color,
            "meaning": meaning,
            "label": f"{tone_num} {sign_yuc} ({sign_de})",
        },
        "trecena": {
            "wave_number": ((kin_num - 1) // 13) + 1,
            "sign_yucatec": trecena_yuc,
            "sign_kiche": trecena_kiche,
            "sign_de": trecena_de,
            "label": f"1 {trecena_yuc} ({trecena_de})",
        },
        "haab": {
            "day": haab_day,
            "month": haab_month_name,
            "is_wayeb": haab_month_name == "Wayeb",
            "label": f"{haab_day} {haab_month_name}",
        },
        "calendar_round": f"{tone_num} {sign_yuc} · {haab_day} {haab_month_name}",
        "sunrise_check": sunrise_info,
    }
