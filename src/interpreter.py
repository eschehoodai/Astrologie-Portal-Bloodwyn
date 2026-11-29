"""Psychologische Auswertung & KI-Synthese (Westliche Astrologie, Human Design, BaZi & Feng Shui) über NEAR AI Cloud."""

from __future__ import annotations

import os
from typing import Any

import requests

DEFAULT_NEAR_AI_BASE_URL = "https://cloud-api.near.ai/v1"
DEFAULT_NEAR_AI_MODEL = "openai/gpt-4.1-mini"

SIGN_THEMES: dict[str, dict[str, str]] = {
    "Widder": {
        "archetype": "Pioniergeist & Tatkraft",
        "traits": "direkt, mutig, initiativ und entschlussfreudig",
        "growth": "Geduld und bewusste Rücksicht auf das eigene Tempo",
    },
    "Stier": {
        "archetype": "Beständigkeit & Sinnlichkeit",
        "traits": "geerdet, verlässlich, genussfähig und werteorientiert",
        "growth": "Offenheit für Veränderung jenseits der Komfortzone",
    },
    "Zwillinge": {
        "archetype": "Neugier & Austausch",
        "traits": "wach, kommunikativ, vielseitig und lernfreudig",
        "growth": "Tiefe und Fokus statt Verzettelung",
    },
    "Krebs": {
        "archetype": "Fürsorge & Gefühlstiefe",
        "traits": "einfühlsam, schützend, intuitiv und bindungsstark",
        "growth": "gesunde Abgrenzung ohne emotionalen Rückzug",
    },
    "Löwe": {
        "archetype": "Herzenswärme & Ausdruckskraft",
        "traits": "kreativ, großzügig, präsent und selbstbewusst",
        "growth": "innere Wertschätzung unabhängig von äußerem Beifall",
    },
    "Jungfrau": {
        "archetype": "Klarheit & Präzision",
        "traits": "analytisch, hilfsbereit, strukturiert und qualitätsbewusst",
        "growth": "Gelassenheit gegenüber Unvollkommenheit",
    },
    "Waage": {
        "archetype": "Harmonie & Begegnung",
        "traits": "diplomatisch, ästhetisch, fair und beziehungsorientiert",
        "growth": "klare eigene Positionen auch bei Konflikten",
    },
    "Skorpion": {
        "archetype": "Tiefe & Wandlung",
        "traits": "intensiv, psychologisch scharfsinnig, loyal und wandlungsfähig",
        "growth": "Vertrauen und Loslassen von Kontrollimpulsen",
    },
    "Schütze": {
        "archetype": "Sinnsuche & Weitblick",
        "traits": "optimistisch, freiheitsliebend, philosophisch und begeisterungsfähig",
        "growth": "Bodenhaftung und Verbindlichkeit im Alltag",
    },
    "Steinbock": {
        "archetype": "Verantwortung & Meisterschaft",
        "traits": "ausdauernd, strategisch, reif und zielstrebig",
        "growth": "Leichtigkeit, Wärme und Raum für Gefühle",
    },
    "Wassermann": {
        "archetype": "Originalität & Zukunftsgeist",
        "traits": "unabhängig, erfinderisch, humanitär und unkonventionell",
        "growth": "Verbindung von Vision mit emotionaler Nähe",
    },
    "Fische": {
        "archetype": "Empathie & Intuition",
        "traits": "feinfühlig, fantasievoll, mitfühlend und durchlässig",
        "growth": "klare Erdung und praktische Grenzen",
    },
}

HOUSE_THEMES: dict[int, tuple[str, str]] = {
    1: ("Ich & Auftreten", "wie du auf die Welt zugehst und spontan wahrgenommen wirst"),
    2: ("Werte & Ressourcen", "Sicherheit, Talente, Finanzen und Selbstwert"),
    3: ("Denken & Alltag", "Kommunikation, Lernen, Geschwister und näheres Umfeld"),
    4: ("Wurzeln & Zuhause", "Familie, innere Heimat, Herkunft und seelisches Fundament"),
    5: ("Kreativität & Freude", "Selbstausdruck, Liebe, Spiel, Kinder und Schöpferkraft"),
    6: ("Alltag & Gesundheit", "Arbeitsroutine, Dienst am anderen, Ordnung und Wohlbefinden"),
    7: ("Partnerschaft & Du", "Beziehungen auf Augenhöhe, Kooperation und Spiegelung"),
    8: ("Tiefe & Transformation", "gemeinsame Werte, Bindungstiefe, Krisenwandlung und Loslassen"),
    9: ("Horizont & Sinn", "Weltanschauung, Bildung, Reisen und innere Wahrheitssuche"),
    10: ("Berufung & Wirkung", "Lebensziel, Karriere, Verantwortung und öffentliche Rolle"),
    11: ("Gemeinschaft & Zukunft", "Freundschaften, Netzwerke, Ideale und gesellschaftliche Visionen"),
    12: ("Rückzug & Innenschau", "Unterbewusstsein, Spiritualität, Heilung und Stille"),
}

PLANET_ROLES: dict[str, str] = {
    "sun": "Wesenskern & Lebenskraft",
    "moon": "Gefühlswelt & Bedürfnisse",
    "mercury": "Denken & Sprache",
    "venus": "Liebe, Werte & Genuss",
    "mars": "Antrieb & Durchsetzung",
    "jupiter": "Wachstum, Sinn & Vertrauen",
    "saturn": "Struktur, Reife & Grenzen",
    "uranus": "Erneuerung & Freiheit",
    "neptune": "Intuition, Traum & Hingabe",
    "pluto": "Tiefe Wandlung & innere Macht",
    "true_node": "Entwicklungsrichtung & Lernaufgabe",
    "lilith": "Ungezähmte Eigenständigkeit",
    "chiron": "Wunde & Heilungspotenzial",
    "pholus": "Auslöser für Wendepunkte",
}

ELEMENT_DESCRIPTIONS: dict[str, str] = {
    "Feuer": "Spontaneität, Begeisterung, Tatendrang und Selbstvertrauen",
    "Erde": "Bodenhaftung, Verlässlichkeit, Sinnlichkeit und praktische Umsetzung",
    "Luft": "Geistige Beweglichkeit, Kommunikation, Objektivität und Austausch",
    "Wasser": "Gefühlstiefe, Empathie, Intuition und seelische Verbundenheit",
}


def _describe_planet_short(planet: dict[str, Any]) -> str:
    role = PLANET_ROLES.get(planet["key"], planet["name"])
    sign_info = SIGN_THEMES.get(planet["sign"], {})
    archetype = sign_info.get("archetype", planet["sign"])
    house_num = planet["interpretation_house"]
    house_title, _ = HOUSE_THEMES.get(house_num, (f"Haus {house_num}", ""))
    retro = " · nach innen gerichtet (rückläufig)" if planet["is_retrograde"] else ""
    sixth = (
        f" · wirkt bereits stark in Haus {house_num} (1/6-Regel)"
        if planet["in_last_sixth"]
        else ""
    )
    return f"{role}: {archetype} im Bereich „{house_title}“{retro}{sixth}."


def build_structured_summary(chart_data: dict[str, Any]) -> dict[str, Any]:
    """Erstellt eine strukturierte, kundenverständliche psychologische Grundauswertung (Westlich)."""
    planets = chart_data["planets"]
    angles = chart_data["angles"]
    planets_by_key = {p["key"]: p for p in planets}

    core_keys = ("sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto")
    counts = {"Feuer": 0, "Erde": 0, "Luft": 0, "Wasser": 0}
    total_core = 0
    for key in core_keys:
        p = planets_by_key.get(key)
        if p and p["element"] in counts:
            counts[p["element"]] += 1
            total_core += 1

    ac_el = angles["AC"].get("element")
    if ac_el in counts:
        counts[ac_el] += 1
        total_core += 1

    elements = []
    for el_name, count in counts.items():
        pct = round((count / total_core) * 100) if total_core else 0
        elements.append(
            {
                "element": el_name,
                "count": count,
                "percent": pct,
                "description": ELEMENT_DESCRIPTIONS[el_name],
            }
        )
    dominant = max(elements, key=lambda item: item["count"])
    weakest = min(elements, key=lambda item: item["count"])

    sun = planets_by_key.get("sun")
    moon = planets_by_key.get("moon")
    ac = angles["AC"]
    mc = angles["MC"]

    big_three = []
    if sun:
        s_theme = SIGN_THEMES.get(sun["sign"], {})
        h_title, h_desc = HOUSE_THEMES[sun["interpretation_house"]]
        big_three.append(
            {
                "title": "Sonne · Dein Wesenskern",
                "badge": f"{sun['sign_symbol']} {sun['sign']} · Haus {sun['interpretation_house']}",
                "position": sun["formatted"],
                "text": (
                    f"Deine Sonne im Zeichen {sun['sign']} ({s_theme.get('archetype', '')}) zeigt, "
                    f"wodurch du lebendig bist: {s_theme.get('traits', '')}. "
                    f"Im {sun['interpretation_house']}. Haus („{h_title}“) entfaltet sich diese Kraft vor allem dort, wo es um {h_desc} geht."
                ),
            }
        )
    if moon:
        m_theme = SIGN_THEMES.get(moon["sign"], {})
        h_title, h_desc = HOUSE_THEMES[moon["interpretation_house"]]
        big_three.append(
            {
                "title": "Mond · Deine Gefühlswelt",
                "badge": f"{moon['sign_symbol']} {moon['sign']} · Haus {moon['interpretation_house']}",
                "position": moon["formatted"],
                "text": (
                    f"Dein Mond im Zeichen {moon['sign']} beschreibt deine seelischen Bedürfnisse: "
                    f"{m_theme.get('traits', '')}. Über das {moon['interpretation_house']}. Haus („{h_title}“) suchst du emotionale Geborgenheit über {h_desc}."
                ),
            }
        )
    ac_theme = SIGN_THEMES.get(ac["sign"], {})
    big_three.append(
        {
            "title": "Aszendent (AC) · Dein Auftreten",
            "badge": f"{ac['sign_symbol']} {ac['sign']} · 1. Haus",
            "position": ac["formatted"],
            "text": (
                f"Mit dem Aszendenten in {ac['sign']} ({ac_theme.get('archetype', '')}) wirkst du auf andere spontan "
                f"{ac_theme.get('traits', '')}. Eine wichtige Lernaufgabe liegt in: {ac_theme.get('growth', '')}."
            ),
        }
    )

    mc_theme = SIGN_THEMES.get(mc["sign"], {})
    mc_summary = (
        f"Dein Medium Coeli (MC) in {mc['sign']} ({mc_theme.get('archetype', '')}) weist auf eine Berufung hin, "
        f"in der du {mc_theme.get('traits', '')} in die Welt einbringst."
    )

    retrogrades = [
        {
            "name": p["name"],
            "symbol": p["symbol"],
            "sign": p["sign"],
            "house": p["interpretation_house"],
            "explanation": (
                f"{p['name']} ist rückläufig (R) in {p['sign']} (Haus {p['interpretation_house']}): "
                f"Dieses Thema ({PLANET_ROLES.get(p['key'], p['name'])}) arbeitet stärker nach innen und reift durch Reflexion."
            ),
        }
        for p in planets
        if p["is_retrograde"] and p["key"] != "true_node"
    ]

    sixth_highlights = [
        {
            "name": p["name"],
            "symbol": p["symbol"],
            "geometric_house": p["geometric_house"],
            "interpretation_house": p["interpretation_house"],
            "fraction_pct": round(p["house_fraction"] * 100, 1),
            "explanation": (
                f"{p['name']} steht am Ende von Haus {p['geometric_house']} ({p['house_fraction']*100:.1f}%) "
                f"und strahlt nach der 1/6-Hausregel bereits stark ins {p['interpretation_house']}. Haus "
                f"(„{HOUSE_THEMES[p['interpretation_house']][0]}“)."
            ),
        }
        for p in planets
        if p["in_last_sixth"]
    ]

    planet_descriptions = {p["key"]: _describe_planet_short(p) for p in planets}
    house_descriptions = {
        h["house"]: f"{HOUSE_THEMES[h['house']][0]}: {HOUSE_THEMES[h['house']][1]}"
        for h in chart_data["houses"]
    }

    return {
        "big_three": big_three,
        "mc_summary": mc_summary,
        "elements": elements,
        "dominant_element": dominant,
        "weakest_element": weakest,
        "retrogrades": retrogrades,
        "sixth_rule_highlights": sixth_highlights,
        "planet_descriptions": planet_descriptions,
        "house_descriptions": house_descriptions,
    }


def _call_near_ai(
    system_prompt: str,
    user_prompt: str,
    fallback_text: str,
    timeout: int = 45,
) -> dict[str, Any]:
    api_key = os.getenv("NEAR_AI_API_KEY", "").strip()
    base_url = os.getenv("NEAR_AI_BASE_URL", DEFAULT_NEAR_AI_BASE_URL).rstrip("/")
    model = os.getenv("NEAR_AI_MODEL", DEFAULT_NEAR_AI_MODEL).strip() or DEFAULT_NEAR_AI_MODEL

    if not api_key or api_key == "dein_near_ai_api_key_hier":
        return {
            "used_ai": False,
            "provider": "Regelbasierte Engine",
            "model": None,
            "summary_markdown": fallback_text,
            "notice": "Kein NEAR_AI_API_KEY konfiguriert – es wird die lokale Grundauswertung angezeigt.",
        }

    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.65,
                "max_tokens": 3500,
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        choice = payload["choices"][0]
        content = (choice["message"].get("content") or "").strip()
        if not content:
            raise ValueError("Leere Antwort von NEAR AI Cloud.")
        if choice.get("finish_reason") == "length":
            raise ValueError("Antwort wegen Token-Limit abgeschnitten.")
        return {
            "used_ai": True,
            "provider": "NEAR AI Cloud",
            "model": payload.get("model", model),
            "summary_markdown": content,
            "notice": None,
        }
    except Exception as exc:
        return {
            "used_ai": False,
            "provider": "Regelbasierte Engine (Fallback)",
            "model": model,
            "summary_markdown": fallback_text,
            "notice": f"KI-Abruf fehlgeschlagen ({type(exc).__name__}), lokale Auswertung wird angezeigt.",
        }


def _build_fallback_narrative(chart_data: dict[str, Any], structured: dict[str, Any]) -> str:
    lines = ["### 1. Deine drei Hauptsäulen im Zusammenspiel"]
    for pillar in structured["big_three"]:
        lines.append(f"- **{pillar['title']} ({pillar['badge']})**: {pillar['text']}")

    dom = structured["dominant_element"]
    weak = structured["weakest_element"]
    lines.append("\n### 2. Dein inneres Gleichgewicht (Elemente-Mix)")
    lines.append(
        f"Dein Horoskop wird besonders vom Element **{dom['element']}** ({dom['percent']}%) geprägt – "
        f"das steht für {dom['description']}. Weniger stark vertreten ist **{weak['element']}** ({weak['percent']}%)."
    )

    lines.append("\n### 3. Berufung, Beziehungen & Alltag")
    lines.append(f"- **Berufung & Lebensziel**: {structured['mc_summary']}")
    for key in ("mercury", "venus", "mars", "jupiter", "saturn"):
        desc = structured["planet_descriptions"].get(key)
        p = next((item for item in chart_data["planets"] if item["key"] == key), None)
        if p and desc:
            lines.append(f"- **{p['symbol']} {p['name']} ({p['sign']}, Haus {p['interpretation_house']})**: {desc}")

    if structured["sixth_rule_highlights"] or structured["retrogrades"]:
        lines.append("\n### 4. Besondere psychologische Schwerpunkte")
        for item in structured["sixth_rule_highlights"]:
            lines.append(f"- **Schwellenimpuls ({item['symbol']} {item['name']})**: {item['explanation']}")
        for item in structured["retrogrades"]:
            lines.append(f"- **Innenschau ({item['symbol']} {item['name']})**: {item['explanation']}")

    return "\n".join(lines)


def _format_chart_prompt(chart_data: dict[str, Any], structured: dict[str, Any]) -> str:
    inp = chart_data.get("input", {})
    meta = chart_data.get("metadata", {})
    angles = chart_data["angles"]

    planet_lines = []
    for p in chart_data["planets"]:
        retro = " [rückläufig]" if p["is_retrograde"] else ""
        if p["in_last_sixth"]:
            pct = p["house_fraction"] * 100
            sixth = (
                f" [1/6-Regel: geometrisch Haus {p['geometric_house']} ({pct:.1f}%) "
                f"-> Deutungshaus {p['interpretation_house']}]"
            )
        else:
            sixth = f" [Haus {p['interpretation_house']}]"
        planet_lines.append(f"- {p['name']}: {p['formatted']}{retro}{sixth}")

    house_lines = [
        f"- Haus {h['house']}" + (f" ({h['axis']})" if h.get("axis") else "") + f": {h['formatted']}"
        for h in chart_data["houses"]
    ]

    el_str = ", ".join(f"{e['element']} {e['percent']}%" for e in structured["elements"])
    coord_text = f"{meta.get('latitude')}, {meta.get('longitude')}"
    loc_display = inp.get("location_label") or coord_text
    chart_title = inp.get("name") or "Persönliches Horoskop"
    planets_block = "\n".join(planet_lines)
    houses_block = "\n".join(house_lines)

    return (
        f"Erstelle eine einfühlsame, psychologisch tiefgehende und für Laien leicht verständliche "
        f"Horoskop-Auswertung auf Deutsch (in der persönlichen „Du“-Form).\n\n"
        f"Rahmendaten:\n"
        f"- Bezeichnung: {chart_title}\n"
        f"- Geburts-/Ereigniszeit lokal: {meta.get('local_iso', '')} ({meta.get('dst_status', '')})\n"
        f"- Ort: {loc_display}\n"
        f"- Haussystem: {chart_data.get('house_system_name', 'Placidus')}\n"
        f"- Hauptachsen: AC {angles['AC']['formatted']}, MC {angles['MC']['formatted']}, "
        f"DC {angles['DC']['formatted']}, IC {angles['IC']['formatted']}\n"
        f"- Elemente-Verteilung: {el_str}\n\n"
        f"Planetenpositionen (exakt berechnet):\n{planets_block}\n\n"
        f"Häuserspitzen:\n{houses_block}\n\n"
        f"Gliedere deine Auswertung klar in genau diese 5 Markdown-Abschnitte (mit ### Überschriften):\n"
        f"### 1. Persönlichkeitskern & Gesamtbild\n"
        f"### 2. Gefühlswelt, Kommunikation & Beziehungen\n"
        f"### 3. Berufung, Wachstum & Lebensweg\n"
        f"### 4. Tiefe Wandlungs- & Schwellenimpulse\n"
        f"### 5. Drei konkrete Stärken & Alltagsimpulse\n\n"
        f"Wichtige Regeln: Erfinde KEINE anderen Zeichen- oder Hauspositionen als oben angegeben. "
        f"Erkläre astrologische Begriffe kurz in Alltagssprache, schreibe warmherzig, psychologisch fundiert und ohne Fatalismus."
    )


def generate_ai_interpretation(
    chart_data: dict[str, Any],
    structured: dict[str, Any] | None = None,
    timeout: int = 45,
) -> dict[str, Any]:
    if structured is None:
        structured = build_structured_summary(chart_data)
    return _call_near_ai(
        system_prompt=(
            "Du bist ein erfahrener, einfühlsamer psychologischer Astrologe. "
            "Du übersetzt astronomisch exakt berechnete Horoskopdaten in klare, "
            "wertschätzende und tiefgehende Alltagssprache auf Deutsch."
        ),
        user_prompt=_format_chart_prompt(chart_data, structured),
        fallback_text=_build_fallback_narrative(chart_data, structured),
        timeout=timeout,
    )


def generate_human_design_interpretation(hd_data: dict[str, Any]) -> dict[str, Any]:
    hd = hd_data.get("human_design", hd_data)
    channels_str = ", ".join(f"{c['id']} ({c['name']})" for c in hd.get("active_channels", [])) or "Keine definierten Kanäle"
    defined_str = ", ".join(c["name"] for c in hd.get("centers", []) if c["defined"]) or "Keine (Reflektor)"
    open_str = ", ".join(c["name"] for c in hd.get("centers", []) if not c["defined"]) or "Keine"

    fallback = (
        f"### 1. Dein Energietyp: {hd['type']}\n"
        f"{hd['type_summary']}\n\n"
        f"### 2. Strategie & Innere Autorität\n"
        f"- **Strategie**: {hd['strategy']}\n"
        f"- **Autorität**: {hd['authority']}\n"
        f"- **Signatur / Nicht-Selbst**: {hd['signature']} vs. {hd['not_self']}\n\n"
        f"### 3. Profil {hd['profile']} & Definition\n"
        f"**{hd['profile_name']}**: {hd['profile_description']} ({hd['definition']})\n\n"
        f"### 4. Deine aktiven Kanäle & Zentren\n"
        f"- **Definierte Zentren**: {defined_str}\n"
        f"- **Offene Zentren**: {open_str}\n"
        f"- **Kanäle**: {channels_str}"
    )

    prompt = (
        f"Erstelle eine einfühlsame, leicht verständliche Human-Design-Auswertung auf Deutsch (Du-Form).\n\n"
        f"Exakte berechnete Daten:\n"
        f"- Typ: {hd['type']}\n"
        f"- Strategie: {hd['strategy']}\n"
        f"- Innere Autorität: {hd['authority']}\n"
        f"- Profil: {hd['profile']} ({hd['profile_name']})\n"
        f"- Definition: {hd['definition']}\n"
        f"- Inkarnationskreuz: {hd['incarnation_cross']}\n"
        f"- Definierte Zentren: {defined_str}\n"
        f"- Offene Zentren: {open_str}\n"
        f"- Aktive Kanäle: {channels_str}\n\n"
        f"Gliedere in genau diese 5 Abschnitte mit ### Überschriften:\n"
        f"### 1. Dein Energietyp & deine Aura\n"
        f"### 2. Richtige Entscheidungen (Strategie & Autorität)\n"
        f"### 3. Dein Lebensprofil & Inkarnationskreuz\n"
        f"### 4. Deine definierten Stärken & offenen Lernfelder\n"
        f"### 5. Drei konkrete Alltagstipps für dein Human Design\n"
        f"Erfinde keine anderen Daten als oben angegeben."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Human-Design-Coach und übersetzt BodyGraph-Daten klar, warmherzig und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_bazi_interpretation(bazi_data: dict[str, Any]) -> dict[str, Any]:
    bz = bazi_data.get("bazi", bazi_data)
    pillars_str = "\n".join(
        f"- {p['label']} ({p['domain']}): {p['chinese']} ({p['stem']['name_de']} / {p['branch']['animal']} · {p['branch']['element']}) · {p['ten_god']}"
        for p in bz.get("pillars", [])
    )
    el_str = ", ".join(f"{e['element']} {e['percent']}%" for e in bz.get("elements", []))
    luck_str = ", ".join(
        f"{lp['start_year']}–{lp['end_year']} (ab {lp['start_age']} J.): {lp['chinese']} ({lp['stem_de']} / {lp['animal']})"
        for lp in bz.get("luck_pillars", [])[:5]
    )

    dm = bz["day_master"]
    fallback = (
        f"### 1. Dein Tagesmeister: {dm['name_de']} ({dm['char']})\n"
        f"Dein Tagesmeister prägt deinen Wesenskern im BaZi ({dm['polarity']}-{dm['element']}).\n\n"
        f"### 2. Deine Vier Säulen\n{pillars_str}\n\n"
        f"### 3. Deine 5-Elemente-Balance\n{el_str}\n"
        f"Besonders stark ist **{bz['dominant_element']['element']}** ({bz['dominant_element']['percent']}%), "
        f"am schwächsten **{bz['weakest_element']['element']}** ({bz['weakest_element']['percent']}%)."
    )

    prompt = (
        f"Erstelle eine tiefgehende, verständliche BaZi-Auswertung (Vier Säulen des Schicksals) auf Deutsch (Du-Form).\n\n"
        f"Exakte berechnete Daten:\n"
        f"- Geschlecht: {bz['gender']}\n"
        f"- Wahre Sonnenzeit: {bz['true_solar_time']['display']}\n"
        f"- Tagesmeister (Day Master): {dm['char']} · {dm['name_de']}\n"
        f"- Vier Säulen:\n{pillars_str}\n"
        f"- 5-Elemente-Verteilung: {el_str}\n"
        f"- Nächste 10-Jahres-Glückszyklen (Da Yun): {luck_str}\n\n"
        f"Gliedere in genau diese 5 Abschnitte mit ### Überschriften:\n"
        f"### 1. Dein Tagesmeister & Kerncharakter\n"
        f"### 2. Zusammenspiel der Vier Säulen (Wurzeln, Beruf, Partnerschaft, Zukunft)\n"
        f"### 3. Deine 5-Elemente-Balance & fehlende Energien\n"
        f"### 4. Deine 10-Jahres-Glückszyklen (Da Yun)\n"
        f"### 5. Drei konkrete Empfehlungen zur Elemente-Harmonisierung im Alltag\n"
        f"Erfinde keine anderen Säulen oder Elemente als oben angegeben."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener BaZi-Meister und erklärst chinesische Vier-Säulen-Astrologie modern, psychologisch und verständlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_fengshui_interpretation(fs_data: dict[str, Any]) -> dict[str, Any]:
    fs = fs_data.get("feng_shui", fs_data)
    bz = fs["ba_zhai"]
    fl = fs["flying_stars"]

    good_dirs = ", ".join(f"{d['name_de']} ({d['star']} · {d['label_de']})" for d in bz["auspicious_directions"])
    bad_dirs = ", ".join(f"{d['name_de']} ({d['star']} · {d['label_de']})" for d in bz["inauspicious_directions"])
    palaces_str = "\n".join(
        f"- {p['name_de']} ({p['direction']}): Basis {p['base_star']} | Berg {p['mountain_star']} | Wasser {p['facing_star']} | Jahr {fl['target_year']}: {p['annual_star']}"
        for p in fl["palaces"]
    )

    fallback = (
        f"### 1. Deine persönliche Kua-Zahl {bz['kua']} ({bz['group']})\n"
        f"{bz['trigram']} · Element **{bz['element']}**: {bz['summary']}\n\n"
        f"### 2. Deine günstigen Ba-Zhai-Richtungen\n{good_dirs}\n\n"
        f"### 3. Fliegende Sterne ({fl['period']['label']}, Blickrichtung {fl['facing']['degree']}° {fl['facing']['mountain']})\n"
        f"{palaces_str}"
    )

    prompt = (
        f"Erstelle eine praxisnahe, moderne Feng-Shui-Auswertung aus Ba Zhai (Kua-Zahl) und Xuan Kong Fliegenden Sternen auf Deutsch (Du-Form).\n\n"
        f"Exakte berechnete Daten:\n"
        f"- Persönliche Kua-Zahl: {bz['kua']} ({bz['trigram']}, Element {bz['element']}, {bz['group']})\n"
        f"- 4 günstige Richtungen: {good_dirs}\n"
        f"- 4 ungünstige Richtungen: {bad_dirs}\n"
        f"- Gebäude-Periode: {fl['period']['label']} (Baujahr {fl['building_year']})\n"
        f"- Haus-Blickrichtung (Facing): {fl['facing']['degree']}° ({fl['facing']['mountain']} · {fl['facing']['label_de']})\n"
        f"- Haus-Sitzrichtung (Sitting): {fl['sitting']['degree']}° ({fl['sitting']['mountain']} · {fl['sitting']['label_de']})\n"
        f"- 9-Paläste-Matrix (inkl. Jahresstern {fl['target_year']}):\n{palaces_str}\n\n"
        f"Gliedere in genau diese 5 Abschnitte mit ### Überschriften:\n"
        f"### 1. Deine persönliche Kua-Energie & Raumwirkung\n"
        f"### 2. Beste Ausrichtungen für Schreibtisch, Bett & Eingang (Ba Zhai)\n"
        f"### 3. Die stärksten Wohlstands- & Harmoniesektoren deines Hauses (Fliegende Sterne)\n"
        f"### 4. Sektoren zum Beruhigen & Ausgleichen im Jahr {fl['target_year']}\n"
        f"### 5. Drei sofort umsetzbare Feng-Shui-Maßnahmen für dein Zuhause\n"
        f"Erfinde keine anderen Sternzahlen oder Richtungen als oben angegeben."
    )
    return _call_near_ai(
        system_prompt="Du bist ein moderner Feng-Shui-Berater (Ba Zhai & Xuan Kong) und gibst klare, realistische, bodenständige Raumtipps auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )
