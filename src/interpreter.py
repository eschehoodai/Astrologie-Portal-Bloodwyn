"""Psychologische Auswertung & KI-Synthese (Westlich, Klassisch, Psychologisch, Karmisch, Huber, Horary, HD, BaZi, Feng Shui) über NEAR AI Cloud."""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
import logging
import os
from typing import Any

import requests

from src.counselor_policy import (
    compose_prompts,
    enrich_fallback_markdown,
    get_active_counselor_depth,
    get_active_module,
    get_active_perspective,
    get_active_session_focus,
    get_module_system_info,
)

logger = logging.getLogger(__name__)

DEFAULT_NEAR_AI_BASE_URL = "https://cloud-api.near.ai/v1"
DEFAULT_NEAR_AI_MODEL = "openai/gpt-4.1-mini"
DEFAULT_NEAR_AI_MAX_TOKENS = 16384
DEFAULT_NEAR_AI_TIMEOUT = 90
MIN_PARTIAL_CONTENT_CHARS = 200

SIGN_THEMES: dict[str, dict[str, str]] = {
    "Widder": {
        "archetype": "Pioniergeist & Tatkraft",
        "modality_element": "kardinales Feuer",
        "traits": "direkt, mutig, initiativ und entschlussfreudig",
        "growth": "Geduld und bewusste Rücksicht auf das eigene Tempo",
        "polarity": "klare Initiative & Mut ↔ Ungeduld oder vorschnelle Zuspitzung",
        "inquiry": "Wo gelingt mutiges Voranschreiten mühelos, und wann entsteht innerer Druck durch Tempo?",
    },
    "Stier": {
        "archetype": "Beständigkeit & Sinnlichkeit",
        "modality_element": "fixe Erde",
        "traits": "geerdet, verlässlich, genussfähig und werteorientiert",
        "growth": "Offenheit für Veränderung jenseits der Komfortzone",
        "polarity": "Verlässlichkeit & Werte-Fundament ↔ Festhalten an Gewohntem trotz Wandel",
        "inquiry": "Welche Werte geben aktuell tragfähigen Halt, und wo wächst der Wunsch nach behutsamer Veränderung?",
    },
    "Zwillinge": {
        "archetype": "Neugier & Austausch",
        "modality_element": "bewegliche Luft",
        "traits": "wach, kommunikativ, vielseitig und lernfreudig",
        "growth": "Tiefe und Fokus statt Verzettelung",
        "polarity": "geistige Beweglichkeit & Vermittlung ↔ Zerstreuung oder reines Verkopfen",
        "inquiry": "Wie wird gedankliche Vielseitigkeit fokussiert, wenn ein Thema echte Vertiefung verlangt?",
    },
    "Krebs": {
        "archetype": "Fürsorge & Gefühlstiefe",
        "modality_element": "kardinales Wasser",
        "traits": "einfühlsam, schützend, intuitiv und bindungsstark",
        "growth": "gesunde Abgrenzung ohne emotionalen Rückzug",
        "polarity": "emotionale Resonanz & Schutzraum ↔ Rückzugsreflex oder Überverantwortung",
        "inquiry": "Welche Bedingungen braucht emotionale Sicherheit im Alltag, ohne sich selbst zurückzustellen?",
    },
    "Löwe": {
        "archetype": "Herzenswärme & Ausdruckskraft",
        "modality_element": "fixes Feuer",
        "traits": "kreativ, großzügig, präsent und selbstbewusst",
        "growth": "innere Wertschätzung unabhängig von äußerem Beifall",
        "polarity": "schöpferische Präsenz & Großzügigkeit ↔ Abhängigkeit von äußerer Bestätigung",
        "inquiry": "In welchen Bereichen darf eigener Ausdruck sichtbar werden — auch unabhängig von fremdem Urteil?",
    },
    "Jungfrau": {
        "archetype": "Klarheit & Präzision",
        "modality_element": "bewegliche Erde",
        "traits": "analytisch, hilfsbereit, strukturiert und qualitätsbewusst",
        "growth": "Gelassenheit gegenüber Unvollkommenheit",
        "polarity": "strukturierte Sorgfalt & Differenzierung ↔ Selbstkritik oder Überanpassung",
        "inquiry": "Wo unterstützt Strukturiertheit das eigene Wohlbefinden, und wo kippt sie in Perfektionsdruck?",
    },
    "Waage": {
        "archetype": "Harmonie & Begegnung",
        "modality_element": "kardinale Luft",
        "traits": "diplomatisch, ästhetisch, fair und beziehungsorientiert",
        "growth": "klare eigene Positionen auch bei Konflikten",
        "polarity": "Ausgleich & Perspektivwechsel ↔ Konfliktvermeidung oder Entscheidungsschwanken",
        "inquiry": "Wie gelingt die Balance zwischen diplomatischem Ausgleich und klarer eigener Positionierung?",
    },
    "Skorpion": {
        "archetype": "Tiefe & Wandlung",
        "modality_element": "fixes Wasser",
        "traits": "intensiv, psychologisch scharfsinnig, loyal und wandlungsfähig",
        "growth": "Vertrauen und Loslassen von Kontrollimpulsen",
        "polarity": "Tiefenschärfe & Wandlungskraft ↔ Kontrollbedürfnis oder Alles-oder-Nichts-Haltung",
        "inquiry": "Wo trägt emotionale Intensität zu echter Klärung bei, und wo hilft bewusstes Loslassen von Kontrolle?",
    },
    "Schütze": {
        "archetype": "Sinnsuche & Weitblick",
        "modality_element": "bewegliches Feuer",
        "traits": "optimistisch, freiheitsliebend, philosophisch und begeisterungsfähig",
        "growth": "Bodenhaftung und Verbindlichkeit im Alltag",
        "polarity": "Weitblick & Sinnorientierung ↔ Überdehnung oder Ungeduld mit Alltagsdetails",
        "inquiry": "Welche übergeordnete Sinnfrage trägt aktuell, und welcher konkrete Schritt erdet diese Vision?",
    },
    "Steinbock": {
        "archetype": "Verantwortung & Meisterschaft",
        "modality_element": "kardinale Erde",
        "traits": "ausdauernd, strategisch, reif und zielstrebig",
        "growth": "Leichtigkeit, Wärme und Raum für Gefühle",
        "polarity": "Tragfähigkeit & strategische Reife ↔ Überlastung durch Pflicht- oder Leistungsstrenge",
        "inquiry": "Welche Verantwortung wird bewusst gewählt, und wo darf mehr Leichtigkeit oder Entlastung entstehen?",
    },
    "Wassermann": {
        "archetype": "Originalität & Zukunftsgeist",
        "modality_element": "fixe Luft",
        "traits": "unabhängig, erfinderisch, humanitär und unkonventionell",
        "growth": "Verbindung von Vision mit emotionaler Nähe",
        "polarity": "eigenständige Perspektive & Innovationsgeist ↔ Distanzierungs- oder Unabhängigkeitsreflex",
        "inquiry": "Wie lassen sich innere Freiheit und verbindliche Nähe im Alltag miteinander vereinbaren?",
    },
    "Fische": {
        "archetype": "Empathie & Intuition",
        "modality_element": "bewegliches Wasser",
        "traits": "feinfühlig, fantasievoll, mitfühlend und durchlässig",
        "growth": "klare Erdung und praktische Grenzen",
        "polarity": "feinfühlige, intuitive Durchlässigkeit ↔ Abgrenzungs- und Erdungsbedarf",
        "inquiry": "Wie wird die eigene Offenheit für Stimmungen im Alltag geschützt und klar von Fremdthemen getrennt?",
    },
}

HOUSE_THEMES: dict[int, tuple[str, str]] = {
    1: ("Ich & Auftreten", "Selbstausdruck, erster Weltzugang, Initiative und spontane Außenwirkung"),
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
    "sun": "Identität & Vitalprinzip",
    "moon": "Bedürfnis- & Resonanzmuster",
    "mercury": "Denken, Sprache & Wahrnehmung",
    "venus": "Werte, Beziehung & Ästhetik",
    "mars": "Antrieb, Abgrenzung & Durchsetzung",
    "jupiter": "Wachstum, Sinn & Perspektive",
    "saturn": "Struktur, Reife & Begrenzung",
    "uranus": "Eigenständigkeit & Erneuerung",
    "neptune": "Intuition, Durchlässigkeit & Vision",
    "pluto": "Wandlung, Tiefe & Machtdynamik",
    "true_node": "Entwicklungsachse & Lernfeld",
    "lilith": "Unangepasste Eigenständigkeit",
    "chiron": "Sensible Stelle & Integrationspotenzial",
    "pholus": "Katalysator & Schwellenimpuls",
}

ELEMENT_DESCRIPTIONS: dict[str, str] = {
    "Feuer": "Spontaneität, Impulskraft, Begeisterung und Gestaltungswille",
    "Erde": "Bodenhaftung, Verlässlichkeit, Pragmatismus und Struktur",
    "Luft": "Geistige Beweglichkeit, Kommunikation, Objektivität und Austausch",
    "Wasser": "Gefühlstiefe, Empathie, Intuition und seelische Resonanz",
}


def _describe_planet_short(planet: dict[str, Any]) -> str:
    role = PLANET_ROLES.get(planet["key"], planet["name"])
    sign_info = SIGN_THEMES.get(planet["sign"], {})
    archetype = sign_info.get("archetype", planet["sign"])
    mod_el = sign_info.get("modality_element", "")
    house_num = planet["interpretation_house"]
    house_title, _ = HOUSE_THEMES.get(house_num, (f"Haus {house_num}", ""))
    sign_part = f"{planet['sign']} ({mod_el} · {archetype})" if mod_el else f"{planet['sign']} ({archetype})"
    tags: list[str] = []
    if planet["is_retrograde"]:
        tags.append("rückläufig (R · verinnerlichter/zeitversetzter Modus)")
    if planet["in_last_sixth"]:
        tags.append(f"1/6-Regel → Deutungshaus H{house_num}")
    suffix = f" · {' · '.join(tags)}" if tags else ""
    return f"{role} · {sign_part} · H{house_num} („{house_title}“){suffix}."


def build_structured_summary(
    chart_data: dict[str, Any],
    perspective: str = "counselor",
) -> dict[str, Any]:
    """Erstellt eine strukturierte, system-erklärende Grundübersicht (Westlich).

    Im Standardmodus ``counselor`` bleiben die Big-Three-Karten ultrakompakt
    (Systemfaktor + Polarität auf sachlicher Meta-Ebene); Gesprächsfragen werden
    gebündelt im Beratungs-Briefing aufbereitet.
    """
    eff_perspective = get_active_perspective(perspective)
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

    element_note = (
        f"Schwerpunkt im Element {dominant['element']} ({dominant['percent']} %); "
        f"geringste Besetzung in {weakest['element']} ({weakest['percent']} %)."
    )
    if weakest["percent"] <= 15:
        element_note += (
            f" Methodischer Hinweis: Eine niedrige Besetzung in {weakest['element']} "
            "ist kein Defizit, sondern ein Prüfpunkt zwischen leisem Ruhepol und bewusster Kompensation."
        )

    sun = planets_by_key.get("sun")
    moon = planets_by_key.get("moon")
    ac = angles["AC"]
    mc = angles["MC"]

    big_three = []
    if sun:
        s_theme = SIGN_THEMES.get(sun["sign"], {})
        h_title, h_desc = HOUSE_THEMES[sun["interpretation_house"]]
        s_factor = (
            f"Sonne in {sun['sign']} ({s_theme.get('modality_element', '')} · "
            f"{s_theme.get('archetype', '')}) im {sun['interpretation_house']}. Haus („{h_title}“: {h_desc})."
        )
        s_polarity = s_theme.get("polarity", "")
        if eff_perspective == "client_handout":
            s_title = "Sonne · Kraftquelle & Ausdruck"
            s_text = (
                f"Sonne in {sun['sign']} ({s_theme.get('archetype', '')}) im {sun['interpretation_house']}. Haus "
                f"(„{h_title}“) verbindet {h_desc} mit dem Spannungsfeld: {s_polarity}."
            )
        else:
            s_title = "Sonne · Identitäts- & Vitalsignatur"
            s_text = f"Systemfaktor: {s_factor} Polarität: {s_polarity}."
        big_three.append(
            {
                "title": s_title,
                "badge": f"{sun['sign_symbol']} {sun['sign']} · Haus {sun['interpretation_house']}",
                "position": sun["formatted"],
                "system_factor": s_factor,
                "polarity": s_polarity,
                "text": s_text,
            }
        )
    if moon:
        m_theme = SIGN_THEMES.get(moon["sign"], {})
        h_title, h_desc = HOUSE_THEMES[moon["interpretation_house"]]
        m_factor = (
            f"Mond in {moon['sign']} ({m_theme.get('modality_element', '')} · "
            f"{m_theme.get('archetype', '')}) im {moon['interpretation_house']}. Haus („{h_title}“: {h_desc})."
        )
        m_polarity = m_theme.get("polarity", "")
        if eff_perspective == "client_handout":
            m_title = "Mond · Resonanz & Geborgenheit"
            m_text = (
                f"Mond in {moon['sign']} im {moon['interpretation_house']}. Haus („{h_title}“) "
                f"spiegelt das Bedürfnisfeld rund um {h_desc}. Mögliche Polarität: {m_polarity}."
            )
        else:
            m_title = "Mond · Bedürfnis- & Resonanzmuster"
            m_text = f"Systemfaktor: {m_factor} Polarität: {m_polarity}."
        big_three.append(
            {
                "title": m_title,
                "badge": f"{moon['sign_symbol']} {moon['sign']} · Haus {moon['interpretation_house']}",
                "position": moon["formatted"],
                "system_factor": m_factor,
                "polarity": m_polarity,
                "text": m_text,
            }
        )

    ac_theme = SIGN_THEMES.get(ac["sign"], {})
    ac_factor = (
        f"Aszendent (AC) in {ac['sign']} ({ac_theme.get('modality_element', '')} · "
        f"{ac_theme.get('archetype', '')}) an der Spitze des 1. Hauses."
    )
    ac_polarity = ac_theme.get("polarity", "")
    if eff_perspective == "client_handout":
        ac_title = "Aszendent (AC) · Weltzugang & Auftreten"
        ac_text = (
            f"Der Aszendent in {ac['sign']} ({ac_theme.get('archetype', '')}) markiert den ersten Weltzugang. "
            f"Entwicklungsfeld: {ac_theme.get('growth', '')}."
        )
    else:
        ac_title = "Aszendent (AC) · Weltzugang & Auftreten"
        ac_text = f"Systemfaktor: {ac_factor} Polarität: {ac_polarity}."
    big_three.append(
        {
            "title": ac_title,
            "badge": f"{ac['sign_symbol']} {ac['sign']} · 1. Haus",
            "position": ac["formatted"],
            "system_factor": ac_factor,
            "polarity": ac_polarity,
            "text": ac_text,
        }
    )

    mc_theme = SIGN_THEMES.get(mc["sign"], {})
    mc_summary = (
        f"Medium Coeli (MC) in {mc['sign']} ({mc_theme.get('modality_element', '')} · "
        f"{mc_theme.get('archetype', '')}): Hypothese für öffentliche Wirksamkeit und Ausrichtung "
        f"im Spannungsfeld „{mc_theme.get('polarity', '')}“."
    )

    personal_retro_keys = {"mercury", "venus", "mars", "jupiter", "saturn"}
    retrogrades = [
        {
            "key": p["key"],
            "name": p["name"],
            "symbol": p["symbol"],
            "sign": p["sign"],
            "house": p["interpretation_house"],
            "tier": "personal" if p["key"] in personal_retro_keys else "outer",
            "explanation": (
                f"{p['name']} (R) in {p['sign']} (H{p['interpretation_house']} · "
                f"{PLANET_ROLES.get(p['key'], p['name'])}): Rückläufigkeit verweist systemisch häufig "
                "auf verinnerlichte, zeitversetzte oder eigenwillige Verarbeitungswege — im Gespräch abgleichen."
            ),
        }
        for p in planets
        if p["is_retrograde"] and p["key"] != "true_node"
    ]
    personal_retrogrades = [r for r in retrogrades if r["tier"] == "personal"]
    outer_retrogrades = [r for r in retrogrades if r["tier"] == "outer"]

    sixth_highlights = [
        {
            "name": p["name"],
            "symbol": p["symbol"],
            "geometric_house": p["geometric_house"],
            "interpretation_house": p["interpretation_house"],
            "fraction_pct": round(p["house_fraction"] * 100, 1),
            "explanation": (
                f"{p['name']} steht bei {p['house_fraction']*100:.1f} % in Haus {p['geometric_house']} "
                f"(letztes Sechstel). Nach der 1/6-Hausregel wird dieser Faktor deutungsseitig bereits "
                f"Haus {p['interpretation_house']} („{HOUSE_THEMES[p['interpretation_house']][0]}“) "
                f"zugeordnet — Übergangsdynamik H{p['geometric_house']} → H{p['interpretation_house']} im Gespräch prüfen."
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
        "perspective": eff_perspective,
        "big_three": big_three,
        "mc_summary": mc_summary,
        "elements": elements,
        "element_note": element_note,
        "dominant_element": dominant,
        "weakest_element": weakest,
        "retrogrades": retrogrades,
        "personal_retrogrades": personal_retrogrades,
        "outer_retrogrades": outer_retrogrades,
        "sixth_rule_highlights": sixth_highlights,
        "rulerships": chart_data.get("rulerships"),
        "structure_metrics": chart_data.get("structure_metrics"),
        "time_sensitivity": chart_data.get("time_sensitivity"),
        "intercepted_signs": chart_data.get("intercepted_signs", []),
        "planet_descriptions": planet_descriptions,
        "house_descriptions": house_descriptions,
    }


def _env_positive_int(
    name: str,
    default: int,
    *,
    minimum: int = 1,
    maximum: int = 128000,
) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, min(maximum, value))


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


def _extract_text_value(raw: Any) -> str:
    """Extrahiert sichtbaren Text aus String- oder Multi-Part-Content-Strukturen (ohne Thinking-Blöcke)."""
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        parts: list[str] = []
        for item in raw:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                block_type = item.get("type")
                if block_type in (None, "text", "output_text"):
                    text_val = item.get("text")
                    if isinstance(text_val, str):
                        parts.append(text_val)
        return "".join(parts)
    return ""


def _parse_json_chat_response(
    payload: dict[str, Any],
    fallback_model: str,
) -> tuple[str, str | None, str, dict[str, Any] | None]:
    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("Antwort ohne choices von NEAR AI Cloud.")
    choice = choices[0]
    message = choice.get("message") or {}
    content = _extract_text_value(message.get("content")).strip()
    finish_reason = choice.get("finish_reason")
    resolved_model = payload.get("model") or fallback_model
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else None
    return content, finish_reason, resolved_model, usage


def _parse_sse_chat_response(
    resp: requests.Response,
    fallback_model: str,
) -> tuple[str, str | None, str, dict[str, Any] | None]:
    content_parts: list[str] = []
    finish_reason: str | None = None
    resolved_model = fallback_model
    usage: dict[str, Any] | None = None

    for raw_line in resp.iter_lines(decode_unicode=False):
        if not raw_line:
            continue
        if isinstance(raw_line, bytes):
            line = raw_line.decode("utf-8", errors="replace").strip()
        else:
            line = str(raw_line).strip()
        if not line.startswith("data:"):
            continue
        data_str = line[5:].strip()
        if data_str == "[DONE]":
            break
        try:
            event = json.loads(data_str)
        except json.JSONDecodeError:
            continue
        if isinstance(event.get("model"), str) and event["model"]:
            resolved_model = event["model"]
        if isinstance(event.get("usage"), dict):
            usage = event["usage"]
        choices = event.get("choices") or []
        if not choices:
            continue
        choice = choices[0]
        if choice.get("finish_reason"):
            finish_reason = choice["finish_reason"]
        delta = choice.get("delta") or {}
        delta_text = _extract_text_value(delta.get("content"))
        if delta_text:
            content_parts.append(delta_text)

    return "".join(content_parts).strip(), finish_reason, resolved_model, usage


def _post_near_ai_completion(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout_seconds: int,
    use_stream: bool,
) -> tuple[str, str | None, str, dict[str, Any] | None]:
    timeout_arg: tuple[int, int] | int = (
        (min(15, timeout_seconds), timeout_seconds) if use_stream else timeout_seconds
    )
    with requests.post(
        url,
        headers=headers,
        json=body,
        timeout=timeout_arg,
        stream=use_stream,
    ) as resp:
        resp.raise_for_status()
        content_type = (
            resp.headers.get("content-type")
            or resp.headers.get("Content-Type")
            or ""
        ).lower()
        if "text/event-stream" in content_type:
            return _parse_sse_chat_response(resp, body["model"])
        return _parse_json_chat_response(resp.json(), body["model"])


def _execute_near_ai_request(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout_seconds: int,
    use_stream: bool,
) -> tuple[str, str | None, str, dict[str, Any] | None]:
    attempt_body = dict(body)
    try:
        return _post_near_ai_completion(url, headers, attempt_body, timeout_seconds, use_stream)
    except requests.HTTPError as exc:
        resp = exc.response
        if resp is None or resp.status_code != 400:
            raise
        err_text = (resp.text or "").lower()
        stripped: list[str] = []
        if "reasoning_effort" in attempt_body and ("reasoning_effort" in err_text or "extra inputs" in err_text):
            attempt_body.pop("reasoning_effort", None)
            stripped.append("reasoning_effort")
        if "temperature" in attempt_body and ("temperature" in err_text or "unsupported" in err_text):
            attempt_body.pop("temperature", None)
            stripped.append("temperature")
        if not stripped:
            raise
        logger.warning(
            "NEAR AI Cloud HTTP 400 für optionale Parameter (%s) – Wiederholung ohne diese Parameter.",
            ", ".join(stripped),
        )
        return _post_near_ai_completion(url, headers, attempt_body, timeout_seconds, use_stream)


def _classify_fallback_reason(exc: Exception) -> str:
    if isinstance(exc, requests.Timeout):
        return "timeout"
    if isinstance(exc, requests.HTTPError):
        code = exc.response.status_code if exc.response is not None else None
        return f"http_{code}" if code else "http_error"
    if isinstance(exc, requests.RequestException):
        return "network_error"
    msg = str(exc).lower()
    if "leer" in msg:
        return "empty_content"
    if "token-limit" in msg or "abgeschnitten" in msg:
        return "truncated_short"
    return type(exc).__name__.lower()


def _call_near_ai(
    system_prompt: str,
    user_prompt: str,
    fallback_text: str,
    timeout: int | None = None,
    *,
    perspective: str | None = None,
    module: str | None = None,
    session_focus: str | None = None,
    counselor_depth: str | None = None,
) -> dict[str, Any]:
    eff_perspective = get_active_perspective(perspective)
    eff_depth = get_active_counselor_depth(counselor_depth)
    eff_focus = get_active_session_focus(session_focus)
    eff_module = get_active_module(module)

    composed_system, composed_user = compose_prompts(
        system_prompt,
        user_prompt,
        perspective=eff_perspective,
        module=eff_module,
        session_focus=eff_focus,
        counselor_depth=eff_depth,
    )
    enriched_fallback = enrich_fallback_markdown(
        fallback_text,
        perspective=eff_perspective,
        module=eff_module,
        session_focus=eff_focus,
    )

    api_key = os.getenv("NEAR_AI_API_KEY", "").strip()
    base_url = os.getenv("NEAR_AI_BASE_URL", DEFAULT_NEAR_AI_BASE_URL).rstrip("/")
    model = os.getenv("NEAR_AI_MODEL", DEFAULT_NEAR_AI_MODEL).strip() or DEFAULT_NEAR_AI_MODEL
    max_tokens = _env_positive_int(
        "NEAR_AI_MAX_TOKENS",
        DEFAULT_NEAR_AI_MAX_TOKENS,
        minimum=512,
        maximum=64000,
    )
    eff_timeout = (
        timeout
        if timeout is not None
        else _env_positive_int("NEAR_AI_TIMEOUT", DEFAULT_NEAR_AI_TIMEOUT, minimum=10, maximum=300)
    )
    use_stream = _env_bool("NEAR_AI_STREAM", True)
    reasoning_effort = os.getenv("NEAR_AI_REASONING_EFFORT", "").strip()

    fallback_notice = (
        "Regelbasierte Berater-Grundauswertung aktiv (ohne externe KI-Synthese)."
        if eff_perspective == "counselor"
        else "Regelbasierte Handout-Grundauswertung aktiv (ohne externe KI-Synthese)."
    )

    if not api_key or api_key == "dein_near_ai_api_key_hier":
        return {
            "used_ai": False,
            "provider": "Regelbasierte Engine",
            "model": None,
            "perspective": eff_perspective,
            "counselor_depth": eff_depth,
            "session_focus": eff_focus,
            "summary_markdown": enriched_fallback,
            "notice": fallback_notice,
            "fallback_reason": "missing_api_key",
        }

    url = f"{base_url}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    request_body: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": composed_system},
            {"role": "user", "content": composed_user},
        ],
        "temperature": 0.45 if eff_perspective == "counselor" else 0.55,
        "max_tokens": max_tokens,
    }
    if use_stream:
        request_body["stream"] = True
    if reasoning_effort:
        request_body["reasoning_effort"] = reasoning_effort

    try:
        content, finish_reason, resolved_model, usage = _execute_near_ai_request(
            url, headers, request_body, eff_timeout, use_stream
        )

        # Falls ein Reasoning-Modell das gesamte Ausgabebudget vor dem sichtbaren Text aufbraucht:
        # ein gezielter Retry mit erweitertem max_tokens-Budget.
        if not content and finish_reason == "length" and max_tokens < 32768:
            retry_max_tokens = min(max_tokens * 2, 32768)
            logger.warning(
                "NEAR AI Cloud lieferte leeren Inhalt bei finish_reason='length' (model=%s, max_tokens=%d) – "
                "einmaliger Retry mit max_tokens=%d.",
                model,
                max_tokens,
                retry_max_tokens,
            )
            retry_body = {**request_body, "max_tokens": retry_max_tokens}
            content, finish_reason, resolved_model, usage = _execute_near_ai_request(
                url, headers, retry_body, eff_timeout, use_stream
            )

        if not content:
            raise ValueError("Leere Antwort von NEAR AI Cloud.")

        notice: str | None = None
        truncated = finish_reason == "length"
        if truncated:
            if len(content) < MIN_PARTIAL_CONTENT_CHARS:
                raise ValueError("Antwort wegen Token-Limit zu früh abgeschnitten.")
            logger.warning(
                "NEAR AI Cloud Antwort erreichte Ausgabelimit (model=%s, module=%s, chars=%d) – "
                "sichtbarer Inhalt wird beibehalten.",
                resolved_model,
                eff_module,
                len(content),
            )
            notice = (
                "Hinweis: Die Synthese erreichte das Ausgabelimit und wurde am Ende gekürzt – "
                "bei Bedarf erneut auswerten."
            )

        result: dict[str, Any] = {
            "used_ai": True,
            "provider": "NEAR AI Cloud",
            "model": resolved_model,
            "perspective": eff_perspective,
            "counselor_depth": eff_depth,
            "session_focus": eff_focus,
            "summary_markdown": content,
            "notice": notice,
            "finish_reason": finish_reason,
            "truncated": truncated,
        }
        if usage is not None:
            result["usage"] = usage
        return result
    except Exception as exc:
        reason = _classify_fallback_reason(exc)
        logger.warning(
            "NEAR AI Cloud Fallback aktiv (reason=%s, model=%s, module=%s, perspective=%s): %s",
            reason,
            model,
            eff_module,
            eff_perspective,
            exc,
        )
        return {
            "used_ai": False,
            "provider": "Regelbasierte Engine (Fallback)",
            "model": model,
            "perspective": eff_perspective,
            "counselor_depth": eff_depth,
            "session_focus": eff_focus,
            "summary_markdown": enriched_fallback,
            "notice": fallback_notice,
            "fallback_reason": reason,
        }


LIFE_CYCLE_MILESTONES: tuple[tuple[str, float, float, str], ...] = (
    ("Saturn-Quadrat (1. Reifeprüfung)", 7.3, 1.0, "Erste Abgrenzung & äußere Strukturierung"),
    ("Mondknoten-Opposition (1. Kursprüfung)", 9.3, 0.8, "Neuausrichtung zwischen Herkunft & eigenem Weg"),
    ("Jupiter-Wiederkehr (1. Sinnzyklus)", 11.9, 0.8, "Horizont-Erweiterung & neue Lernfelder"),
    ("Saturn-Opposition (1. Halbschwelle)", 14.7, 1.0, "Gegenüber-Prüfung, Autorität & Eigenverantwortung"),
    ("Mondknoten-Wiederkehr (1. Zyklus)", 18.6, 1.0, "Wichtige Weichenstellung in der eigenen Richtung"),
    ("Uranus-Quadrat (1. Aufbruch)", 21.0, 1.2, "Ablösung, Eigenständigkeit & Ausbruch aus engen Mustern"),
    ("Saturn-Quadrat (Aufbau-Prüfung)", 22.1, 1.0, "Realitätsprüfung von Zielen & ersten Strukturen"),
    ("Jupiter-Wiederkehr (2. Sinnzyklus)", 23.7, 0.8, "Ausweitung beruflicher & persönlicher Perspektiven"),
    ("Mondknoten-Opposition (2. Kursprüfung)", 27.9, 0.8, "Prüfung eingeschlagener Lebenswege"),
    ("1. Saturn-Wiederkehr (Saturn-Return)", 29.5, 1.5, "Zentrale Erwachsenenschwelle: Verantwortung, Echtheit & tragfähige Struktur"),
    ("Jupiter-Wiederkehr (3. Sinnzyklus)", 35.6, 0.9, "Neuer Wachstums- und Sinnzyklus"),
    ("Saturn-Quadrat (Konsolidierung)", 36.8, 1.0, "Nachjustierung beruflicher & familiärer Tragfähigkeit"),
    ("Mondknoten-Wiederkehr (2. Zyklus)", 37.2, 1.0, "Neujustierung der persönlichen Entwicklungsachse"),
    ("Uranus-Opposition (Lebensmitte-Schwelle)", 41.8, 1.8, "Authentizitäts-Check, Befreiung von überholten Rollen"),
    ("Saturn-Opposition (2. Halbschwelle)", 44.2, 1.1, "Bilanzierung der in den 30ern aufgebauten Strukturen"),
    ("Jupiter-Wiederkehr (4. Sinnzyklus)", 47.4, 0.9, "Sinn-Erweiterung & neue Gestaltungsspielräume"),
    ("Chiron-Wiederkehr (~50 Jahre)", 50.2, 1.5, "Integration von Verletzlichkeit, Lebenserfahrung & Mentoring-Reife"),
    ("Saturn-Quadrat (Reife-Bilanz)", 51.6, 1.0, "Fokussierung auf Wesentliches & Ressourcen-Haushalt"),
    ("Mondknoten-Wiederkehr (3. Zyklus)", 55.8, 1.0, "Reife Neuausrichtung auf wesentliche Lebenswerte"),
    ("2. Saturn-Wiederkehr (2. Saturn-Return)", 59.0, 1.6, "Übergang in eine neue Lebensphase: Essenz, Würde & bewusste Übergabe"),
    ("Uranus-Quadrat (Später Aufbruch)", 63.0, 1.4, "Befreiung von äußeren Pflichten & neue Lebendigkeit"),
    ("Jupiter-Wiederkehr (6. Sinnzyklus)", 71.2, 1.0, "Weisheits- und Sinn-Erweiterung"),
)


def _parse_session_date(session_date: str | None) -> date:
    if session_date:
        raw = str(session_date).strip()[:10]
        try:
            return date.fromisoformat(raw)
        except ValueError:
            pass
    return date.today()


def compute_life_cycle_context(
    birth_year: int,
    birth_month: int,
    birth_day: int,
    session_date: str | None = None,
) -> dict[str, Any] | None:
    """Ermittelt Alter und aktive/nahestehende biografische Schwellenzyklen zum Sitzungsdatum."""
    try:
        birth_d = date(int(birth_year), int(birth_month), int(birth_day))
    except (TypeError, ValueError):
        return None
    ref_d = _parse_session_date(session_date)
    age_days = (ref_d - birth_d).days
    if age_days < 0:
        return None
    age_years = round(age_days / 365.2425, 1)

    active: list[dict[str, Any]] = []
    upcoming: list[dict[str, Any]] = []
    for label, target_age, half_win, theme in LIFE_CYCLE_MILESTONES:
        diff = round(age_years - target_age, 1)
        if abs(diff) <= half_win:
            active.append(
                {
                    "label": label,
                    "target_age": target_age,
                    "delta_years": diff,
                    "theme": theme,
                }
            )
        elif -3.0 <= diff < -half_win:
            upcoming.append(
                {
                    "label": label,
                    "target_age": target_age,
                    "delta_years": diff,
                    "theme": theme,
                }
            )

    if active:
        summary = f"Alter {age_years:.1f} J. ({ref_d.isoformat()}) · Aktive Schwelle(n): " + "; ".join(
            f"{c['label']} ({c['theme']})" for c in active[:2]
        )
    elif upcoming:
        nxt = upcoming[0]
        summary = (
            f"Alter {age_years:.1f} J. ({ref_d.isoformat()}) · Nächste Schwelle im Vorlauf: "
            f"{nxt['label']} (ca. Alter {nxt['target_age']} J.)"
        )
    else:
        summary = f"Alter {age_years:.1f} J. ({ref_d.isoformat()}) · Keine klassische Großzyklus-Schwelle im unmittelbaren ±1,5-J.-Fenster."

    return {
        "reference_date": ref_d.isoformat(),
        "age_years": age_years,
        "active_cycles": active,
        "upcoming_cycles": upcoming[:2],
        "summary": summary,
    }


def compute_briefing_time_quality(
    chart_data: dict[str, Any],
    session_date: str | None = None,
) -> dict[str, Any] | None:
    """Berechnet kompakten Zeitqualitäts-Kontext (Lebensschwellen + Top-Langsamläufer-Transite) fürs Briefing."""
    inp = chart_data.get("input", {})
    meta = chart_data.get("metadata", {})
    ref_d = _parse_session_date(session_date)

    life_cycle: dict[str, Any] | None = None
    if all(inp.get(k) is not None for k in ("year", "month", "day")):
        life_cycle = compute_life_cycle_context(
            int(inp["year"]),
            int(inp["month"]),
            int(inp["day"]),
            session_date=ref_d.isoformat(),
        )

    natal_jd = meta.get("jd_ut")
    lat = meta.get("latitude", inp.get("latitude"))
    lon = meta.get("longitude", inp.get("longitude"))
    hsys = chart_data.get("house_system", "P")

    slow_transits: list[dict[str, Any]] = []
    slow_houses: list[dict[str, Any]] = []
    if natal_jd is not None and lat is not None and lon is not None:
        try:
            import swisseph as swe
            from src.transits import calculate_transits

            transit_jd = swe.julday(ref_d.year, ref_d.month, ref_d.day, 12.0)
            if transit_jd >= float(natal_jd):
                tr = calculate_transits(
                    natal_jd_ut=float(natal_jd),
                    natal_lat=float(lat),
                    natal_lon=float(lon),
                    transit_jd_ut=transit_jd,
                    house_system=hsys,
                    timeline_days=7,
                    include_yearly_slow=False,
                )
                slow_keys = {"jupiter", "saturn", "uranus", "neptune", "pluto"}
                core_inner = {"sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "ac", "mc"}
                for a in tr.get("cross_aspects", []):
                    if a["outer_key"] in slow_keys and a["inner_key"] in core_inner and float(a["orb"]) <= 3.0:
                        slow_transits.append(
                            {
                                "outer_name": a["outer_name"],
                                "outer_symbol": a["outer_symbol"],
                                "aspect_name": a["name"],
                                "aspect_symbol": a["symbol"],
                                "inner_name": a["inner_name"],
                                "inner_symbol": a["inner_symbol"],
                                "orb": a["orb"],
                                "motion": a["motion"],
                                "summary": (
                                    f"Transit-{a['outer_name']} {a['symbol']} Radix-{a['inner_name']} "
                                    f"({a['name']}, Orbis {a['orb']}°, {a['motion']})"
                                ),
                            }
                        )
                slow_transits = slow_transits[:6]
                for th in tr.get("transit_planets_in_natal_houses", []):
                    if th["key"] in slow_keys:
                        slow_houses.append(
                            {
                                "key": th["key"],
                                "name": th["name"],
                                "symbol": th["symbol"],
                                "sign": th["sign"],
                                "natal_house": th["natal_house"],
                                "theme": th.get("natal_house_theme", ""),
                            }
                        )
        except Exception as exc:
            logger.debug("Kompakter Transit-Kontext im Western-Briefing übersprungen: %s", exc)

    if not life_cycle and not slow_transits and not slow_houses:
        return None

    return {
        "session_date": ref_d.isoformat(),
        "life_cycle": life_cycle,
        "slow_transits": slow_transits,
        "slow_houses": slow_houses,
    }


def _build_fallback_narrative(
    chart_data: dict[str, Any],
    structured: dict[str, Any],
    perspective: str = "counselor",
    session_focus: str | None = None,
    counselor_depth: str = "practitioner",
    time_quality: dict[str, Any] | None = None,
) -> str:
    eff_perspective = get_active_perspective(perspective)
    eff_depth = get_active_counselor_depth(counselor_depth)
    eff_focus = get_active_session_focus(session_focus)
    sys_info = get_module_system_info("western")
    planets_by_key = {p["key"]: p for p in chart_data.get("planets", [])}
    dom = structured["dominant_element"]
    weak = structured["weakest_element"]
    rulerships = chart_data.get("rulerships") or structured.get("rulerships") or {}
    metrics = chart_data.get("structure_metrics") or structured.get("structure_metrics") or {}
    sensitivity = chart_data.get("time_sensitivity") or structured.get("time_sensitivity") or {}
    all_aspects = chart_data.get("aspects", [])
    major_aspects = [a for a in all_aspects if a.get("is_major", True) and not a.get("is_generational")][:8]
    if not major_aspects:
        major_aspects = all_aspects[:6]
    patterns = chart_data.get("aspect_patterns", [])

    # Gebündelte Explorationsfragen aus konkreten Chart- & Transit-Faktoren ableiten
    questions: list[str] = []
    if eff_focus:
        questions.append(
            f"**Anliegen-Abgleich („{eff_focus}“):** Welche der zentralen Chart-Achsen resonieren "
            "aus Sicht der Klientin / des Klienten unmittelbar mit diesem aktuellen Thema?"
        )
    ac_ruler = rulerships.get("chart_ruler")
    if ac_ruler:
        questions.append(
            f"**Horoskopherrscher ({ac_ruler['summary']}):** In welchen Lebenssituationen zeigt sich "
            "die Brücke zwischen eigenem Auftreten (Haus 1) und dem Zielhaus des AC-Herrschers besonders deutlich?"
        )
    for key, label in (("sun", "Sonne"), ("moon", "Mond")):
        p = planets_by_key.get(key)
        if p:
            inq = SIGN_THEMES.get(p["sign"], {}).get("inquiry")
            if inq:
                questions.append(f"**{label} in {p['sign']} (H{p['interpretation_house']}):** {inq}")
    if weak["percent"] <= 15:
        questions.append(
            f"**Element-Unterbetonung ({weak['element']} {weak['percent']} %):** Wie wird das Themenfeld "
            f"{weak['element']} ({weak['description']}) im Alltag erlebt — eher als ruhiger Gegenpol "
            "oder über bewusste Kompensation?"
        )
    if time_quality and time_quality.get("life_cycle", {}).get("active_cycles"):
        cyc = time_quality["life_cycle"]["active_cycles"][0]
        questions.append(
            f"**Aktuelle Lebensschwelle ({cyc['label']}):** Welche Themen rund um {cyc['theme']} "
            "drängen sich aktuell besonders in den Vordergrund?"
        )
    elif time_quality and time_quality.get("slow_transits"):
        tr0 = time_quality["slow_transits"][0]
        questions.append(
            f"**Aktuelle Zeitqualität ({tr0['summary']}):** Wo zeigt sich derzeit ein Impuls zu "
            "Veränderung, Klärung oder Neuordnung?"
        )
    if structured.get("personal_retrogrades"):
        r_names = ", ".join(r["name"] for r in structured["personal_retrogrades"][:3])
        questions.append(
            f"**Rückläufige persönliche Planeten ({r_names}):** Bei welchen Themen zeigt sich eher ein "
            "verinnerlichter oder zeitversetzter Verarbeitungsrhythmus?"
        )

    if eff_perspective == "client_handout":
        lines = [
            f"> **Hinweis zur Einordnung:** Dieses Begleitheft fasst symbolische Impulse aus dem Geburtshoroskop zusammen — "
            "als Einladung zur Selbstreflexion und strikt ohne Vorhersage- oder Bewertungsanspruch.",
            "",
            "### 1. Ihr roter Faden & Grundstruktur im Überblick",
            f"- **Elemente-Gewichtung:** Schwerpunkt in **{dom['element']}** ({dom['percent']} % · {dom['description']}); "
            f"ruhiger besetzt ist **{weak['element']}** ({weak['percent']} %).",
        ]
        if metrics.get("dominant_modality"):
            dm = metrics["dominant_modality"]
            lines.append(f"- **Qualität / Grundrhythmus:** Schwerpunkt im **{dm['modality']}-Kreuz** ({dm['percent']} %).")
        if metrics.get("lunation_phase"):
            lines.append(f"- **Geburts-Mondphase:** {metrics['lunation_phase']['summary']}.")
        lines.append(f"- **Ausrichtung & Berufung (MC):** {structured['mc_summary']}")

        lines.append("\n### 2. Zentrale Lebensthemen, Achsen & innere Polaritäten")
        for pillar in structured["big_three"]:
            lines.append(f"- **{pillar['title']} ({pillar['badge']}):** {pillar['text']}")
        if ac_ruler:
            lines.append(f"- **Lebensbereichs-Brücke (AC-Herrscher):** {ac_ruler['summary']}.")
        mc_ruler = rulerships.get("mc_ruler")
        if mc_ruler:
            lines.append(f"- **Berufungs-Brücke (MC-Herrscher):** {mc_ruler['summary']}.")
        for asp in major_aspects[:4]:
            lines.append(
                f"- **{asp['planet_a']} {asp['symbol']} {asp['planet_b']} ({asp['name']}):** "
                "ein zentrales inneres Wechselspiel aus Potenzial und Lernfeld."
            )

        lines.append("\n### 3. Aktuelle Zeitqualität & Entwicklungsräume")
        if time_quality and time_quality.get("life_cycle"):
            lines.append(f"- **Aktuelle Lebensphase ({time_quality['session_date']}):** {time_quality['life_cycle']['summary']}")
        if time_quality and time_quality.get("slow_transits"):
            for tr_item in time_quality["slow_transits"][:3]:
                lines.append(f"- **Zeitimpuls:** {tr_item['summary']} — als offener Entwicklungsraum ohne Ereignisprognose.")
        if metrics.get("lunar_nodes_axis"):
            lines.append(f"- **Entwicklungsachse (Mondknoten):** {metrics['lunar_nodes_axis']['summary']}.")
        lines.append(
            f"- **Ressourcen-Anker:** Die gut verankerte **{dom['element']}-Qualität** ({dom['percent']} %) "
            "bietet im Alltag einen verlässlichen Rückhalt."
        )

        lines.append("\n### 4. Offene Reflexionsfragen für den Alltag")
        lines.append("*Diese Fragen dienen als offener Impulsraum ohne Vorhersage- oder Bewertungsanspruch.*")
        for idx, q in enumerate(questions[:5], 1):
            lines.append(f"{idx}. {q}")
        return "\n".join(lines)

    # Standard: Berater-Briefing (neue, praxisorientierte 5-Abschnitte-Struktur)
    lines: list[str] = []
    if eff_depth == "guided":
        lines.append(f"> **System-Einordnung ({sys_info['label']}):** {sys_info['system_logic']}")
    if eff_focus:
        lines.append(f"> **Sitzungs-Fokus:** „{eff_focus}“")

    sun_p = planets_by_key.get("sun")
    moon_p = planets_by_key.get("moon")
    ac_info = chart_data.get("angles", {}).get("AC", {})
    lead_parts = []
    if sun_p and moon_p:
        lead_parts.append(
            f"Das Chart verbindet Sonne in {sun_p['sign']} (H{sun_p['interpretation_house']}) "
            f"mit Mond in {moon_p['sign']} (H{moon_p['interpretation_house']}) und AC {ac_info.get('sign', '')}."
        )
    if ac_ruler:
        lead_parts.append(f"Horoskopherrscher-Achse: {ac_ruler['summary']}.")
    if major_aspects:
        top_a = major_aspects[0]
        lead_parts.append(
            f"Stärkster Hauptaspekt: {top_a['planet_a']} {top_a['symbol']} {top_a['planet_b']} "
            f"({top_a['name']}, Orbis {top_a['orb']}°)."
        )

    lines.extend(
        [
            "\n### 1. Roter Faden & Struktur-Signatur (Auf einen Blick)",
            "- **Kernsynthese (Hypothese):** " + " ".join(lead_parts),
            f"- **Elemente-Bilanz:** {structured.get('element_note', '')}",
        ]
    )
    if metrics.get("modalities"):
        mod_str = ", ".join(f"{m['modality']} {m['percent']} %" for m in metrics["modalities"])
        lines.append(f"- **Kreuze / Modalitäten:** {mod_str}.")
    if metrics.get("hemispheres"):
        hm = metrics["hemispheres"]
        dq = metrics.get("dominant_quadrant", {})
        lines.append(
            f"- **Hemisphären & Quadranten:** {hm['east_west_summary']} · {hm['south_north_summary']} · "
            f"Schwerpunkt {dq.get('label', '—')} ({dq.get('count', 0)} Planeten)."
        )
    if metrics.get("lunation_phase"):
        lines.append(f"- **Lunationsphase:** {metrics['lunation_phase']['summary']}.")
    if sensitivity.get("summary"):
        lines.append(f"- **Geburtszeit-Sensitivität (±{sensitivity.get('delta_minutes', 10)} Min.):** {sensitivity['summary']}")
    if structured["sixth_rule_highlights"]:
        for item in structured["sixth_rule_highlights"]:
            lines.append(f"- **1/6-Hausregel ({item['symbol']} {item['name']}):** {item['explanation']}")
    if structured.get("personal_retrogrades"):
        for item in structured["personal_retrogrades"]:
            lines.append(f"- **Rückläufigkeit ({item['symbol']} {item['name']}):** {item['explanation']}")

    lines.append("\n### 2. Achsen, Häuserherrscher & Lebensbereichs-Verknüpfungen")
    for key_label, rkey in (
        ("Horoskopherrscher (AC / H1)", "chart_ruler"),
        ("Berufungsherrscher (MC / H10)", "mc_ruler"),
        ("Begegnungsherrscher (DC / H7)", "dc_ruler"),
        ("Herkunftsherrscher (IC / H4)", "ic_ruler"),
    ):
        r_obj = rulerships.get(rkey)
        if r_obj:
            lines.append(f"- **{key_label}:** {r_obj['summary']}")
    for d_label, dkey in (("Sonnen-Dispositor", "sun_dispositor"), ("Mond-Dispositor", "moon_dispositor")):
        d_obj = rulerships.get(dkey)
        if d_obj:
            lines.append(f"- **{d_label}:** {d_obj['summary']}")
    if rulerships.get("intercepted_signs"):
        inc_txt = "; ".join(i["summary"] for i in rulerships["intercepted_signs"])
        lines.append(f"- **Abgefangene Zeichen:** {inc_txt}.")
    if rulerships.get("mutual_receptions"):
        rec_txt = "; ".join(r["label"] for r in rulerships["mutual_receptions"])
        lines.append(f"- **Gegenseitige Rezeptionen:** {rec_txt}.")
    if not rulerships:
        lines.append(f"- **MC-Achse:** {structured['mc_summary']}")

    lines.append("\n### 3. Kerndynamiken, Hauptaspekte & Aspektmuster")
    for pillar in structured["big_three"]:
        lines.append(f"- **{pillar['title']} ({pillar['badge']}):** {pillar['text']}")
    for asp in major_aspects[:6]:
        lines.append(
            f"- **{asp['planet_a']} {asp['symbol']} {asp['planet_b']}** "
            f"({asp['name']}, Orbis {asp['orb']}°, {asp['motion']}) — als zentrale Polarität im Gespräch prüfen."
        )
    if patterns:
        for pt in patterns[:4]:
            ptype = pt["type"].replace("Yod (Finger Gottes)", "Yod-Figur (1 Sextil + 2 Quinkunxe)")
            lines.append(
                f"- **Kern-Aspektfigur {ptype} ({', '.join(pt['planet_names'])}):** {pt['description']}"
            )
    if metrics.get("lunar_nodes_axis"):
        lines.append(f"- **Mondknoten-Achse:** {metrics['lunar_nodes_axis']['summary']}.")

    lines.append("\n### 4. Aktuelle Zeitqualität & Lebensschwelle („Warum gerade jetzt?“)")
    if time_quality:
        lc = time_quality.get("life_cycle")
        if lc:
            lines.append(f"- **Biografische Schwelle ({time_quality['session_date']}):** {lc['summary']}")
        if time_quality.get("slow_transits"):
            for tr_item in time_quality["slow_transits"][:5]:
                lines.append(f"- **{tr_item['summary']}** — als aktuelle Zeitqualitäts-Hypothese im Gespräch abgleichen.")
        else:
            lines.append("- Aktuell keine engen Langsamläufer-Hauptaspekte (≤ 3°) zu persönlichen Planeten/Achsen.")
    else:
        lines.append("- Zeitqualität optional deaktiviert oder kein Referenzdatum übergeben.")

    lines.append("\n### 5. Sitzungs-Leitfaden & Explorationsfragen")
    for idx, q in enumerate(questions[:6], 1):
        lines.append(f"{idx}. {q}")
    lines.append(
        f"- **Ressourcen-Anker:** Betontes Element **{dom['element']}** ({dom['percent']} %) sowie harmonische "
        "Hauptaspekte gezielt als bereits verfügbare Kompetenzen im Gespräch stärken."
    )
    return "\n".join(lines)


def _format_aspects_block(aspects: list[dict[str, Any]], patterns: list[dict[str, Any]], limit: int = 12) -> str:
    """Formatiert priorisierte Hauptaspekte (Kernplaneten & AC/MC), bereinigte Kern-Figuren & Zusatzfaktoren."""
    major_core = [
        a for a in aspects
        if a.get("is_major", True) and not a.get("is_generational") and a.get("is_core_pair", True)
    ]
    aux_aspects = [
        a for a in aspects
        if a.get("is_major", True) and not a.get("is_core_pair", True) and not a.get("is_generational")
    ]
    generational = [a for a in aspects if a.get("is_generational")]
    minor_core = [
        a for a in aspects
        if not a.get("is_major", True) and not a.get("is_generational") and a.get("is_core_pair", True)
    ]

    lines: list[str] = ["Priorisierte Hauptaspekte (Kernplaneten & AC/MC, nach Relevanz & Exaktheit sortiert):"]
    if major_core:
        for a in major_core[:limit]:
            tag = " [Achsen-Aspekt]" if a.get("involves_angle") else ""
            lines.append(
                f"- {a['planet_a']} {a['symbol']} {a['planet_b']} ({a['name']}, Orbis {a['orb']}°, {a['motion']}){tag}"
            )
    else:
        lines.append("- Keine Hauptaspekte im Orbis")

    if aux_aspects:
        lines.append("\nEnge Hauptaspekte zu sensiblen Zusatzfaktoren (Chiron, Lilith, Pholus, Mondknoten):")
        for a in aux_aspects[:5]:
            lines.append(
                f"- {a['planet_a']} {a['symbol']} {a['planet_b']} ({a['name']}, Orbis {a['orb']}°, {a['motion']})"
            )

    if minor_core:
        lines.append("\nErgänzende enge Nebenaspekte (nachrangig, nur zur Feindifferenzierung):")
        for a in minor_core[:4]:
            lines.append(
                f"- {a['planet_a']} {a['symbol']} {a['planet_b']} ({a['name']}, Orbis {a['orb']}°, {a['motion']})"
            )

    if generational:
        gen_str = ", ".join(f"{a['planet_a']} {a['symbol']} {a['planet_b']} ({a['orb']}°)" for a in generational[:4])
        lines.append(f"\nGenerationsaspekte (überpersönlicher Hintergrund, geringere Einzelgewichtung): {gen_str}")

    pat_lines = []
    for pt in patterns[:6]:
        ptype = pt["type"].replace("Yod (Finger Gottes)", "Yod-Figur (1 Sextil + 2 Quinkunxe)")
        apex_note = f", Apex: {pt['apex_name']}" if pt.get("apex_name") else ""
        pat_lines.append(f"- {ptype}: {', '.join(pt['planet_names'])}{apex_note} ({pt['description']})")
    if pat_lines:
        lines.append("\nBereinigte Kern-Aspektfiguren (10 Hauptplaneten):\n" + "\n".join(pat_lines))
    else:
        lines.append("\nBereinigte Kern-Aspektfiguren (10 Hauptplaneten): keine geschlossenen Kernfiguren.")

    return "\n".join(lines)


def _format_chart_prompt(
    chart_data: dict[str, Any],
    structured: dict[str, Any],
    perspective: str = "counselor",
    counselor_depth: str = "practitioner",
    time_quality: dict[str, Any] | None = None,
) -> str:
    eff_perspective = get_active_perspective(perspective)
    eff_depth = get_active_counselor_depth(counselor_depth)
    inp = chart_data.get("input", {})
    meta = chart_data.get("metadata", {})
    angles = chart_data["angles"]
    rulerships = chart_data.get("rulerships") or {}
    metrics = chart_data.get("structure_metrics") or {}
    sensitivity = chart_data.get("time_sensitivity") or {}

    planet_lines = []
    sixth_hits = []
    personal_retro = []
    outer_retro = []
    personal_keys = {"mercury", "venus", "mars", "jupiter", "saturn"}
    for p in chart_data["planets"]:
        # Wahrer Mondknoten ist astronomisch fast immer rückläufig -> nicht als Auffälligkeit markieren!
        is_retro = bool(p["is_retrograde"]) and p["key"] != "true_node"
        retro = " [rückläufig]" if is_retro else ""
        if is_retro:
            if p["key"] in personal_keys:
                personal_retro.append(f"{p['name']} ({p['sign']}, H{p['interpretation_house']})")
            else:
                outer_retro.append(f"{p['name']} ({p['sign']}, H{p['interpretation_house']})")
        if p["in_last_sixth"]:
            pct = p["house_fraction"] * 100
            sixth_note = (
                f" [1/6-Regel: geometrisch H{p['geometric_house']} ({pct:.1f}%) -> Deutungshaus H{p['interpretation_house']}]"
            )
            sixth_hits.append(f"{p['name']} (H{p['geometric_house']} {pct:.1f}% → H{p['interpretation_house']})")
        else:
            sixth_note = f" [Haus {p['interpretation_house']}]"
        planet_lines.append(f"- {p['name']}: {p['formatted']}{retro}{sixth_note}")

    house_lines = [
        f"- Haus {h['house']}" + (f" ({h['axis']})" if h.get("axis") else "") + f": {h['formatted']}"
        for h in chart_data["houses"]
    ]

    el_str = ", ".join(f"{e['element']} {e['percent']}%" for e in structured["elements"])
    mod_str = (
        ", ".join(f"{m['modality']} {m['percent']}%" for m in metrics.get("modalities", []))
        if metrics.get("modalities")
        else "nicht berechnet"
    )
    hemi = metrics.get("hemispheres") or {}
    quads = metrics.get("quadrants") or {}
    quad_str = ", ".join(f"{k}: {v['count']}" for k, v in quads.items()) if quads else "nicht berechnet"
    lunation_str = (metrics.get("lunation_phase") or {}).get("summary", "nicht berechnet")
    nodes_str = (metrics.get("lunar_nodes_axis") or {}).get("summary", "nicht berechnet")
    sens_str = sensitivity.get("summary", "nicht geprüft")

    sixth_status = (
        "Treffer: " + "; ".join(sixth_hits)
        if sixth_hits
        else "KEINE Planeten im letzten Haussechstel – alle Hauszuordnungen sind rechnerisch exakt und stabil (keine eigene Überschlagsprüfung anstellen!)."
    )
    retro_status = (
        f"Persönliche/soziale Planeten rückläufig: {', '.join(personal_retro) if personal_retro else 'keine'}; "
        f"Transpersonale/Zentauren rückläufig (geringere Einzelgewichtung): {', '.join(outer_retro) if outer_retro else 'keine'} "
        "(Hinweis: Mondknoten ist astronomisch regulär rückläufig und kein Sondermerkmal)."
    )

    hsys_name = chart_data.get("house_system_name", "Placidus")
    hsys_code = chart_data.get("house_system", "P")
    hsys_note = (
        f"{hsys_name} (Methodischer Hinweis: {hsys_name} ist primär klassisch/stundenastrologisch; in der deutschen psychologischen Praxis sind Placidus oder Koch üblich — kurz und sachlich einordnen, ohne die Daten in Frage zu stellen.)"
        if hsys_code in ("R", "B")
        else hsys_name
    )

    # Häuserherrscher-Block
    ruler_lines: list[str] = []
    if rulerships:
        for label, rk in (
            ("Horoskopherrscher (AC / H1)", "chart_ruler"),
            ("Berufungsherrscher (MC / H10)", "mc_ruler"),
            ("Begegnungsherrscher (DC / H7)", "dc_ruler"),
            ("Herkunftsherrscher (IC / H4)", "ic_ruler"),
        ):
            ro = rulerships.get(rk)
            if ro:
                ruler_lines.append(f"- {label}: {ro['summary']}")
        if rulerships.get("sun_dispositor"):
            ruler_lines.append(f"- Sonnen-Dispositor: {rulerships['sun_dispositor']['summary']}")
        if rulerships.get("moon_dispositor"):
            ruler_lines.append(f"- Mond-Dispositor: {rulerships['moon_dispositor']['summary']}")
        other_houses = [hr["summary"] for hr in rulerships.get("houses", []) if hr["house"] not in (1, 4, 7, 10)]
        if other_houses:
            ruler_lines.append("- Weitere Häuserherrscher: " + " | ".join(other_houses))
        if rulerships.get("intercepted_signs"):
            ruler_lines.append(
                "- Abgefangene Zeichen: " + "; ".join(i["summary"] for i in rulerships["intercepted_signs"])
            )
        else:
            ruler_lines.append("- Abgefangene Zeichen: keine")
        if rulerships.get("mutual_receptions"):
            ruler_lines.append(
                "- Gegenseitige Rezeptionen: " + "; ".join(r["label"] for r in rulerships["mutual_receptions"])
            )
    rulers_block = "\n".join(ruler_lines) if ruler_lines else "- Keine Herrscherdaten übergeben."

    # Zeitqualitäts-Block
    tq_lines: list[str] = []
    if time_quality:
        tq_lines.append(f"- Sitzungs-/Referenzdatum: {time_quality['session_date']}")
        if time_quality.get("life_cycle"):
            lc = time_quality["life_cycle"]
            tq_lines.append(f"- Biografische Schwelle: {lc['summary']}")
        if time_quality.get("slow_transits"):
            tq_lines.append("- Aktive Langsamläufer-Transite (Orbis ≤ 3° auf persönliche Planeten/Achsen):")
            for t in time_quality["slow_transits"]:
                tq_lines.append(f"  * {t['summary']}")
        else:
            tq_lines.append("- Aktive Langsamläufer-Transite (≤ 3°): aktuell keine exakten Hauptaspekte zu persönlichen Faktoren.")
        if time_quality.get("slow_houses"):
            sh = ", ".join(f"{s['name']} in Radix-H{s['natal_house']} ({s['sign']})" for s in time_quality["slow_houses"])
            tq_lines.append(f"- Langsamläufer-Hausdurchgänge: {sh}")
    else:
        tq_lines.append("- Keine aktuelle Zeitqualität angefordert (nur statisches Radix auswerten).")
    tq_block = "\n".join(tq_lines)

    coord_text = f"{meta.get('latitude')}, {meta.get('longitude')}"
    loc_display = inp.get("location_label") or coord_text
    chart_title = inp.get("name") or "Klienten-Radix"
    planets_block = "\n".join(planet_lines)
    houses_block = "\n".join(house_lines)
    aspects_block = _format_aspects_block(chart_data.get("aspects", []), chart_data.get("aspect_patterns", []))

    data_block = (
        f"Rahmendaten & Struktur-Signatur (exakt berechnet via Swiss Ephemeris):\n"
        f"- Akte / Bezeichnung: {chart_title}\n"
        f"- Geburts-/Ereigniszeit lokal: {meta.get('local_iso', '')} ({meta.get('dst_status', '')})\n"
        f"- Ort: {loc_display}\n"
        f"- Haussystem: {hsys_note}\n"
        f"- Hauptachsen: AC {angles['AC']['formatted']}, MC {angles['MC']['formatted']}, "
        f"DC {angles['DC']['formatted']}, IC {angles['IC']['formatted']}\n"
        f"- Elemente-Verteilung: {el_str} ({structured.get('element_note', '')})\n"
        f"- Kreuze / Modalitäten: {mod_str}\n"
        f"- Hemisphären: {hemi.get('east_west_summary', '—')} | {hemi.get('south_north_summary', '—')}\n"
        f"- Quadranten: {quad_str}\n"
        f"- Lunationsphase (Sonne–Mond): {lunation_str}\n"
        f"- Mondknoten-Achse: {nodes_str}\n"
        f"- Geburtszeit-Sensitivität (±10 Min.): {sens_str}\n"
        f"- 1/6-Hausregel (exakt berechnet): {sixth_status}\n"
        f"- Rückläufigkeiten (differenziert): {retro_status}\n\n"
        f"Achsen-, Häuserherrscher & Dispositoren:\n{rulers_block}\n\n"
        f"Planetenpositionen (exakt berechnet):\n{planets_block}\n\n"
        f"Häuserspitzen:\n{houses_block}\n\n"
        f"{aspects_block}\n\n"
        f"Aktuelle Zeitqualität & Lebensschwelle:\n{tq_block}\n\n"
    )

    if eff_perspective == "client_handout":
        return (
            "Erstelle ein wertschätzendes, klar strukturiertes, gut verständliches Klienten-Handout "
            "(Begleitheft zur Nachbereitung) auf Deutsch — strikt ohne Ereignis-Vorhersagen, ohne "
            "Schicksalsrhetorik und ohne trockenen Fachjargon.\n\n"
            f"{data_block}"
            "Gliedere das Handout klar in genau diese 4 Markdown-Abschnitte (mit ### Überschriften):\n"
            "### 1. Ihr roter Faden & Grundstruktur im Überblick\n"
            "   (Prägnantes Kernmotiv in 2–3 Sätzen, Elemente & Qualitäten, Geburts-Mondphase.)\n"
            "### 2. Zentrale Lebensthemen, Achsen & innere Polaritäten\n"
            "   (Sonne, Mond, AC, wichtigste Lebensbereichs-Brücken über die Achsenherrscher und engste "
            "Hauptaspekte jeweils als Stärke ↔ Lernfeld.)\n"
            "### 3. Aktuelle Zeitqualität & Entwicklungsräume\n"
            "   (Aktuelle Lebensphase / laufende Langsamläufer-Impulse als offene Einladung ohne Vorhersage, "
            "Mondknoten-Entwicklungsrichtung sowie 3 konkrete Ressourcen-Anker.)\n"
            "### 4. Offene Reflexionsfragen für den Alltag\n"
            "   (4–5 einladende, offene Selbstreflexionsfragen.)\n\n"
            "Wichtige Regeln: Erfinde KEINE anderen Positionen oder Aspekte als oben angegeben. "
            "Erwähne die 1/6-Hausregel nur, wenn es tatsächlich einen Treffer gibt."
        )

    depth_instruction = (
        "Schreibe als prägnanten, hochdichten **Profi-Spickzettel** für erfahrene deutsche Astrolog:innen: "
        "lebendige, psychologisch präzise Fachsprache, KEINE Grundkurs-Definitionen (nicht erklären, was "
        "Elemente, Häuser, T-Quadrate oder Rückläufigkeit grundsätzlich sind), KEINE wiederholten "
        "Standard-Disclaimer zu Therapie/Schicksal/Gesprächseinstieg."
        if eff_depth == "practitioner"
        else "Schreibe als methodisch transparentes Berater-Briefing (auch für Coaches/Ausbildung gut nutzbar): "
        "klare Synthese mit je 1 knapper methodischer Einordnung bei zentralen Fachkonzepten, ohne redundante "
        "Standard-Belehrungen."
    )

    return (
        "Erstelle ein praxisreifes deutsches Berater-Briefing (fachlich-kollegiale Meta-Ebene, "
        "KEINE direkte Endkunden-Ansprache, KEINE Ereignis-Prognosen).\n"
        f"{depth_instruction}\n\n"
        f"{data_block}"
        "Gliedere das Berater-Briefing klar in genau diese 5 Markdown-Abschnitte (mit ### Überschriften):\n"
        "### 1. Roter Faden & Struktur-Signatur (Auf einen Blick)\n"
        "   (Beginne mit einer scharfen 3–4-Satz-Kernsynthese des gesamten Charts — die zentrale psychologische "
        "Grundspannung auf einen Blick! Danach kompakt: Elemente + Kreuze, Hemisphären/Quadranten, Lunationsphase, "
        "Geburtszeit-Sensitivität; 1/6-Regel und persönliche Rückläufigkeiten nur erwähnen, falls tatsächlich relevant.)\n"
        "### 2. Achsen, Häuserherrscher & Lebensbereichs-Verknüpfungen\n"
        "   (Horoskopherrscher AC, MC-, DC-, IC-Herrscher inkl. modern/klassisch, Sonnen-/Mond-Dispositor, "
        "die 3–4 aussagekräftigsten ‚Herrscher von Haus X in Haus Y‘-Dynamiken sowie ggf. abgefangene Zeichen/Rezeptionen.)\n"
        "### 3. Kerndynamiken, Hauptaspekte & Aspektmuster\n"
        "   (Sonne, Mond, AC und die priorisierten Hauptaspekte inkl. AC/MC als konkrete psychologische Polaritäten "
        "[Ressourcen-Pol ↔ Reibungs-/Kompensations-Pol]; bereinigte Kern-Aspektfiguren, Mondknoten-Achse Süd → Nord "
        "sowie sensible Zusatzfaktoren Chiron/Lilith/Pholus nur kurz und entdramatisiert.)\n"
        "### 4. Aktuelle Zeitqualität & Lebensschwelle („Warum gerade jetzt?“)\n"
        "   (Biografische Schwelle zum Sitzungsdatum — z. B. Saturn-Return, Uranus-Opposition — und die Top-Langsamläufer-Transite "
        "als streng nicht-deterministische Zeitqualitäts-Hypothesen im Zusammenspiel mit dem Radix.)\n"
        "### 5. Sitzungs-Leitfaden & Explorationsfragen\n"
        "   (5–6 scharfe, offene, nicht-suggestive W-Fragen jeweils mit konkretem Chart-/Transit-Bezug, plus "
        "Top-3-Einstiegsanker für 60–90 Min. und 3 konkrete Ressourcen-Anker.)\n\n"
        "Wichtige Regeln: Erfinde KEINE anderen Positionen, Herrscher oder Aspekte als oben angegeben. "
        "Stelle keine eigene Überschlagsprüfung gegen exakt berechnete Daten an. Keine Briefanrede, keine Prognosen."
    )


def generate_ai_interpretation(
    chart_data: dict[str, Any],
    structured: dict[str, Any] | None = None,
    timeout: int | None = None,
    *,
    perspective: str | None = None,
    session_focus: str | None = None,
    counselor_depth: str | None = None,
    include_current_transits: bool = True,
    session_date: str | None = None,
    time_quality: dict[str, Any] | None = None,
) -> dict[str, Any]:
    eff_perspective = get_active_perspective(perspective)
    eff_depth = get_active_counselor_depth(counselor_depth)
    eff_focus = get_active_session_focus(session_focus)
    if structured is None or structured.get("perspective") != eff_perspective:
        structured = build_structured_summary(chart_data, perspective=eff_perspective)

    eff_time_quality = time_quality
    if eff_time_quality is None and include_current_transits:
        eff_time_quality = compute_briefing_time_quality(chart_data, session_date=session_date)

    res = _call_near_ai(
        system_prompt=(
            "Du übersetzt astronomisch exakt berechnete westliche Radix- und Zeitqualitätsdaten (Swiss Ephemeris) "
            "in ein praxisnahes, hypothesenbasiertes Beratungs-Briefing nach deutschem DAV-Standard."
        ),
        user_prompt=_format_chart_prompt(
            chart_data,
            structured,
            perspective=eff_perspective,
            counselor_depth=eff_depth,
            time_quality=eff_time_quality,
        ),
        fallback_text=_build_fallback_narrative(
            chart_data,
            structured,
            perspective=eff_perspective,
            session_focus=eff_focus,
            counselor_depth=eff_depth,
            time_quality=eff_time_quality,
        ),
        timeout=timeout,
        perspective=eff_perspective,
        module="western",
        session_focus=eff_focus,
        counselor_depth=eff_depth,
    )
    if eff_time_quality is not None:
        res["time_quality"] = eff_time_quality
    return res


def generate_traditional_interpretation(trad_data: dict[str, Any]) -> dict[str, Any]:
    tr = trad_data.get("traditional", trad_data)
    prof = tr["annual_profection"]
    lot = tr["lot_of_fortune"]
    planet_lines = "\n".join(
        f"- {p['symbol']} {p['name']}: {p['formatted']} (H{p['geometric_house']}) · "
        f"Würde-Score {p['dignity']['score']:+d} ({', '.join(p['dignity']['dignities'] or p['dignity']['debilities'])})"
        for p in tr["planets"]
    )
    receptions = ", ".join(f"{r['planet_a']} ↔ {r['planet_b']} ({r['type']})" for r in tr.get("mutual_receptions", [])) or "Keine"

    fallback = (
        f"### 1. Grundcharakter & Sect ({tr['sect']})\n"
        f"Es liegt eine **{tr['sect']}** vor (maßgebliches Sect-Licht: **{tr['sect_light']}**) im Haussystem **{tr['house_system_name']}**.\n\n"
        f"### 2. Essentielle Würden der 7 klassischen Planeten\n{planet_lines}\n\n"
        f"### 3. Glückspunkt & Gegenseitige Rezeptionen\n"
        f"- **Glückspunkt (⊗)**: {lot['formatted']} in Haus {lot['geometric_house']} (Dispositor: {lot['dispositor_name']})\n"
        f"- **Rezeptionen**: {receptions}\n\n"
        f"### 4. Jahresprofektion ({prof['target_year']} · Alter {prof['age']})\n"
        f"Aktiv ist das **{prof['profected_house']}. Haus ({prof['profected_sign']})** mit Jahresherrscher "
        f"**{prof['time_lord_symbol']} {prof['time_lord_name']}** ({prof['time_lord_position']}, Haus {prof['time_lord_house']}, Würde {prof['time_lord_score']:+d})."
    )

    prompt = (
        f"Erstelle eine klassisch-traditionelle Horoskopdeutung (Hellenistische / Mittelalterliche Astrologie) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Exakte Daten:\n"
        f"- Sect: {tr['sect']} (Sect-Licht: {tr['sect_light']})\n"
        f"- Haussystem: {tr['house_system_name']}\n"
        f"- Aszendent: {tr['angles']['AC']['formatted']}, MC: {tr['angles']['MC']['formatted']}\n"
        f"- Glückspunkt: {lot['formatted']} (Haus {lot['geometric_house']}, Dispositor {lot['dispositor_name']})\n"
        f"- Gegenseitige Rezeptionen: {receptions}\n"
        f"- Jahresprofektion {prof['target_year']}: Haus {prof['profected_house']} ({prof['profected_sign']}), "
        f"Jahresherrscher {prof['time_lord_name']} in {prof['time_lord_position']} (Haus {prof['time_lord_house']}, Score {prof['time_lord_score']:+d})\n"
        f"- Planeten & Würden:\n{planet_lines}\n\n"
        f"Gliedere in 4 Abschnitte mit ### Überschriften: 1. Sect & Temperament, 2. Stärkste & geforderte Planeten (Würden), "
        f"3. Glückspunkt & Lebensfluss, 4. Aktuelles Profektionsjahr ({prof['target_year']})."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener klassisch-hellenistischer Astrologe und erklärst Würden, Sect und Profektionen präzise und alltagstauglich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_psychological_interpretation(psych_data: dict[str, Any]) -> dict[str, Any]:
    ps = psych_data.get("psychological", psych_data)
    el = ps["element_balance"]
    mod = ps["modality_balance"]
    hemi = ps["hemispheres"]
    arch_lines = "\n".join(f"- **{a['archetype']}**: {a['placement']} — {a['meaning']}" for a in ps["archetypes"])
    asp_block = _format_aspects_block(ps.get("aspects", []), ps.get("aspect_patterns", []), limit=10)

    fallback = (
        f"### 1. Fokus: {ps['focus_topic_label']}\n"
        f"Dominantes Element: **{', '.join(el['dominant'])}** · Unterentwickelte Funktion (Jung): **{', '.join(el['inferior'])}** · "
        f"Dominante Modalität: **{', '.join(mod['dominant'])}**.\n\n"
        f"### 2. Hemisphären- & Lebensausrichtung\n"
        f"- {hemi['east_west_summary']} (Ost {hemi['ost']} vs. West {hemi['west']})\n"
        f"- {hemi['south_north_summary']} (Süd {hemi['sued']} vs. Nord {hemi['nord']})\n\n"
        f"### 3. Archetypen-Landschaft nach C. G. Jung\n{arch_lines}\n\n"
        f"### 4. Wichtige Psychodynamiken & Aspektfiguren\n{asp_block}"
    )

    prompt = (
        f"Erstelle eine tiefenpsychologische Horoskopanalyse im Geiste C. G. Jungs auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Fokus-Thema: {ps['focus_topic_label']}\n"
        f"Elemente: {el['counts']} (Dominant: {el['dominant']}, Inferior/Wachstumsfunktion: {el['inferior']})\n"
        f"Modalitäten: {mod['counts']} (Dominant: {mod['dominant']})\n"
        f"Hemisphären: {hemi['east_west_summary']}, {hemi['south_north_summary']}\n"
        f"Archetypen:\n{arch_lines}\n\n"
        f"Aspekte & Figuren:\n{asp_block}\n\n"
        f"Gliedere in 5 ### Abschnitte: 1. Ich-Kern & Persona, 2. Anima/Animus & Beziehungsdynamik, "
        f"3. Schatten & Integrationsaufgabe (inkl. unterentwickeltem Element), 4. Spezifische Auswertung zum Fokus „{ps['focus_topic_label']}“, "
        f"5. Drei konkrete Entwicklungsfragen zur Selbstreflexion."
    )
    return _call_near_ai(
        system_prompt="Du bist ein tiefenpsychologisch arbeitender Astrologe (C. G. Jung / Liz Greene) und begleitest einfühlsam zur Individuation.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_karmic_interpretation(karmic_data: dict[str, Any]) -> dict[str, Any]:
    km = karmic_data.get("karmic", karmic_data)
    na = km["nodal_axis"]
    pe = km["pluto_evolution"]
    kk = km["karmic_keys"]
    retro = km["retrograde_analysis"]
    retro_str = ", ".join(f"{r['name']} ({r['sign']}, H{r['house']})" for r in retro["planets"]) or "Keine rückläufigen Planeten"

    fallback = (
        f"### 1. Mondknotenachse ({km['node_type_label']})\n"
        f"- **Südknoten (☋ Herkunft)**: {na['south_node']['formatted']} in Haus {na['south_node']['interpretation_house']} "
        f"(Herrscher: {na['south_ruler']['name']} in {na['south_ruler']['position']})\n"
        f"- **Nordknoten (☊ Entwicklungsziel)**: {na['north_node']['formatted']} in Haus {na['north_node']['interpretation_house']} "
        f"(Herrscher: {na['north_ruler']['name']} in {na['north_ruler']['position']})\n\n"
        f"### 2. Evolutionäre Transformation (Pluto & Polaritätspunkt)\n"
        f"- **Pluto**: {pe['pluto']['formatted']} (Haus {pe['pluto']['interpretation_house']})\n"
        f"- **Pluto-Polaritätspunkt**: {pe['polarity_point']['formatted']} (Haus {pe['polarity_point']['interpretation_house']})\n\n"
        f"### 3. Schicksalssignaturen (Saturn, Chiron, Lilith & Vertex)\n"
        f"- **Saturn**: {kk['saturn']['formatted']} (H{kk['saturn']['interpretation_house']})\n"
        f"- **Chiron**: {kk['chiron']['formatted']} (H{kk['chiron']['interpretation_house']})\n"
        f"- **Lilith**: {kk['lilith']['formatted']} (H{kk['lilith']['interpretation_house']})\n"
        f"- **Vertex (Schicksalsachse)**: {kk['vertex']['formatted']} (H{kk['vertex']['interpretation_house']})\n\n"
        f"### 4. Rückläufigkeits-Analyse ({retro['count']} von {retro['total_planets']} Planeten)\n{retro_str}"
    )

    prompt = (
        f"Erstelle eine tiefgründige, ermutigende karmisch-evolutionäre Horoskopdeutung auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Fatalismus).\n\n"
        f"Daten:\n"
        f"- Südknoten: {na['south_node']['formatted']} (H{na['south_node']['interpretation_house']}), Herrscher {na['south_ruler']['name']} ({na['south_ruler']['position']})\n"
        f"- Nordknoten: {na['north_node']['formatted']} (H{na['north_node']['interpretation_house']}), Herrscher {na['north_ruler']['name']} ({na['north_ruler']['position']})\n"
        f"- Pluto: {pe['pluto']['formatted']} (H{pe['pluto']['interpretation_house']}) -> Polaritätspunkt: {pe['polarity_point']['formatted']} (H{pe['polarity_point']['interpretation_house']})\n"
        f"- Saturn: {kk['saturn']['formatted']} (H{kk['saturn']['interpretation_house']}), Chiron: {kk['chiron']['formatted']} (H{kk['chiron']['interpretation_house']}), Vertex: {kk['vertex']['formatted']} (H{kk['vertex']['interpretation_house']})\n"
        f"- Rückläufige Planeten ({retro['count']}): {retro_str}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Herkunft & Seelenkompass (Süd-/Nordknoten + Herrscher), "
        f"2. Tiefenwandlung (Pluto & Polaritätspunkt), 3. Reifung, Heilung & Begegnung (Saturn, Chiron, Vertex), "
        f"4. Verinnerlichte Gaben (Rückläufigkeiten) & konkrete Schritte."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener evolutionärer Astrologe und übersetzt Mondknoten, Pluto und Chiron verantwortungsvoll, psychologisch fundiert und ermutigend auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_huber_interpretation(huber_data: dict[str, Any]) -> dict[str, Any]:
    hb = huber_data.get("huber", huber_data)
    ap = hb["age_point"]
    asum = hb["aspect_summary"]
    colors = asum["counts_by_color"]
    ap_asps = ", ".join(f"{a['aspect']} {a['planet_name']} (Orbis {a['orb']}°)" for a in ap.get("active_aspects", [])) or "Aktuell kein enger AP-Aspekt (< 2°)"
    tal_planets = [f"{p['name']} ({p['huber_zone']})" for p in hb["planets"] if "Talpunkt" in p["huber_zone"] or "Invertpunkt" in p["huber_zone"]]

    fallback = (
        f"### 1. Alterspunkt-Analyse (Koch-Häuser · Stand {ap['target_date']})\n"
        f"Im Alter von **{ap['age_years']} Jahren** (Zyklus {ap['cycle_number']}) steht dein Alterspunkt im **{ap['house']}. Haus** "
        f"auf **{ap['formatted']}** ({ap['zone']}). Aktive AP-Aspekte: {ap_asps}.\n\n"
        f"### 2. Aspektbild & Farbbilanz (Rot/Blau/Grün)\n"
        f"{asum['coherence_label']} — Rot (Antrieb/Spannung): **{colors.get('rot', 0)}**, "
        f"Blau (Substanz/Harmonie): **{colors.get('blau', 0)}**, Grün (Bewusstsein/Lernen): **{colors.get('gruen', 0)}**, "
        f"Gelb (Konjunktion): **{colors.get('gelb', 0)}**.\n\n"
        f"### 3. Intensitätskurve (Tal- & Invertpunkte)\n"
        + (", ".join(tal_planets) if tal_planets else "Die Planeten stehen überwiegend aktiv in Spitzen- oder Expansionszonen.")
        + "\n\n### 4. Vergleich: Häuserhoroskop & Mondknotenhoroskop\n"
        f"Im Häuserhoroskop zeigen sich {hb['house_chart']['aspect_summary']['total']} Aspekte (Umweltprägung); "
        f"das Mondknotenhoroskop spiegelt die unbewusste Grundstruktur ab dem Wahren Mondknoten."
    )

    prompt = (
        f"Erstelle eine Auswertung nach der astrologisch-psychologischen Methode der Huber-Schule (API) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Daten:\n"
        f"- Alterspunkt ({ap['target_date']}): Alter {ap['age_years']} Jahre, Haus {ap['house']} auf {ap['formatted']} ({ap['zone']})\n"
        f"- Aktive AP-Aspekte: {ap_asps}\n"
        f"- Aspektbild-Struktur: {asum['coherence_label']}, Farben: Rot={colors.get('rot',0)}, Blau={colors.get('blau',0)}, Grün={colors.get('gruen',0)}, Gelb={colors.get('gelb',0)}\n"
        f"- Planeten an Tal-/Invertpunkten: {', '.join(tal_planets) or 'Keine'}\n"
        f"- Häuserhoroskop Aspekte gesamt: {hb['house_chart']['aspect_summary']['total']}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Aspektbild & Motivation (Rot/Blau/Grün & Kohärenz), "
        f"2. Aktuelle Lebensphase am Alterspunkt (Haus {ap['house']} & AP-Aspekte), "
        f"3. Energieverteilung in den Koch-Häusern (Spitzen vs. Talpunkte), "
        f"4. Häuserhoroskop & Mondknotenhoroskop im Abgleich."
    )
    return _call_near_ai(
        system_prompt="Du bist ein ausgebildeter Astrologe der Huber-Schule (API) und erklärst Alterspunkt, Koch-Häuser, Talpunkte und Rot/Blau/Grün-Aspektbilder klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_horary_interpretation(horary_data: dict[str, Any]) -> dict[str, Any]:
    hr = horary_data.get("horary", horary_data)
    sig = hr["significators"]
    q1 = sig["querent"]
    q2 = sig["quesited"]
    mm = hr["moon_motion"]
    cons = hr.get("considerations", [])
    cons_str = "\n".join(f"- **{c['title']}**: {c['detail']}" for c in cons) or "- Keine klassischen Einschränkungen (Chart ist radikal)."
    upcoming_str = ", ".join(
        f"{a['aspect']} {a['target_name']} (in {a['hours_until_exact']} Std.)"
        for a in mm["upcoming_aspects_before_ingress"]
    ) or "Keine (Mond im Leerlauf / Void of Course)"
    direct = sig.get("direct_aspect")
    direct_str = (
        f"{direct['planet_a']} {direct['symbol']} {direct['planet_b']} ({direct['name']}, Orbis {direct['orb']}°, {direct['motion']})"
        if direct
        else "Kein direkter ptolemäischer Aspekt zwischen Hauptsignifikatoren"
    )

    fallback = (
        f"### 1. Fragestellung & Signifikatoren\n"
        f"**Frage:** „{hr['question']}“ ({hr['question_topic']})\n"
        f"- **Fragender (Haus 1 · {q1['sign']})**: {q1['ruler_symbol']} {q1['ruler_name']} in {q1['planet']['formatted']} "
        f"(H{q1['planet']['geometric_house']}, Würde {q1['planet']['dignity']['score']:+d})\n"
        f"- **Gefragtes (Haus {q2['house']} · {q2['sign']})**: {q2['ruler_symbol']} {q2['ruler_name']} in {q2['planet']['formatted']} "
        f"(H{q2['planet']['geometric_house']}, Würde {q2['planet']['dignity']['score']:+d})\n"
        f"- **Direkte Verbindung**: {direct_str}\n\n"
        f"### 2. Verlauf des Mondes & Void of Course\n"
        f"- **Mond aktuell**: {sig['moon_cosignificator']['formatted']} (H{sig['moon_cosignificator']['geometric_house']})\n"
        f"- **Zeichenwechsel in {mm['next_sign']}**: {mm['next_ingress_utc']} (in {mm['hours_until_ingress']} Std.)\n"
        f"- **Kommende Mondaspekte vor Zeichenwechsel**: {upcoming_str}\n\n"
        f"### 3. Klassische Vorbedingungen (Considerations)\n{cons_str}"
    )

    prompt = (
        f"Beantworte diese Stundenastrologie-Frage (Horary nach Lilly/Frawley mit Regiomontanus-Häusern) fundiert, nüchtern und praxisnah auf Deutsch.\n\n"
        f"Frage: „{hr['question']}“\n"
        f"Fragehaus: {hr['question_topic']}\n"
        f"Querent-Signifikator (H1 {q1['sign']}): {q1['ruler_name']} auf {q1['planet']['formatted']} (H{q1['planet']['geometric_house']}, Würde {q1['planet']['dignity']['score']:+d}, {q1['planet']['solar_state']})\n"
        f"Quesited-Signifikator (H{q2['house']} {q2['sign']}): {q2['ruler_name']} auf {q2['planet']['formatted']} (H{q2['planet']['geometric_house']}, Würde {q2['planet']['dignity']['score']:+d}, {q2['planet']['solar_state']})\n"
        f"Direkter Aspekt zwischen Signifikatoren: {direct_str}\n"
        f"Mond: {sig['moon_cosignificator']['formatted']}, Void of Course = {mm['is_void_of_course']}, kommende Aspekte: {upcoming_str}\n"
        f"Vorbedingungen:\n{cons_str}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Radikalität & Ausgangslage, 2. Kräfteverhältnis & Motivation der Signifikatoren, "
        f"3. Mondverlauf & kommende Entwicklung (inkl. Void of Course), 4. Klare Synthese & Handlungsempfehlung."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener klassischer Stundenastrologe (Horary) und bewertest Signifikatoren, Rezeptionen, Applikationen und Mond-Leerlauf präzise auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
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
        f"### 4. Aktive Kanäle & definierte Zentren\n"
        f"- **Definierte Zentren**: {defined_str}\n"
        f"- **Offene Zentren**: {open_str}\n"
        f"- **Kanäle**: {channels_str}"
    )

    prompt = (
        f"Erstelle eine einfühlsame, leicht verständliche Human-Design-Auswertung auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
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
        f"### 1. Energietyp & Aura-Mechanik\n"
        f"### 2. Richtige Entscheidungen (Strategie & Autorität)\n"
        f"### 3. Dein Lebensprofil & Inkarnationskreuz\n"
        f"### 4. Definierte Ressourcen & offene Resonanzfelder\n"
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
        f"Der Tagesmeister (Day Master) bildet die strukturelle Referenzachse im BaZi ({dm['polarity']}-{dm['element']}).\n\n"
        f"### 2. Die Vier Säulen (Jahr · Monat · Tag · Stunde)\n{pillars_str}\n\n"
        f"### 3. 5-Elemente-Balance (Wu Xing)\n{el_str}\n"
        f"Besonders stark ist **{bz['dominant_element']['element']}** ({bz['dominant_element']['percent']}%), "
        f"am schwächsten **{bz['weakest_element']['element']}** ({bz['weakest_element']['percent']}%)."
    )

    prompt = (
        f"Erstelle eine tiefgehende, verständliche BaZi-Auswertung (Vier Säulen des Schicksals) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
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
        f"### 3. 5-Elemente-Balance (Wu Xing) & fehlende Energien\n"
        f"### 4. 10-Jahres-Zyklen (Da Yun) & Phasenwechsel\n"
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
        f"### 1. Kua-Zahl {bz['kua']} ({bz['group']})\n"
        f"{bz['trigram']} · Element **{bz['element']}**: {bz['summary']}\n\n"
        f"### 2. Günstige Ba-Zhai-Richtungen\n{good_dirs}\n\n"
        f"### 3. Fliegende Sterne ({fl['period']['label']}, Blickrichtung {fl['facing']['degree']}° {fl['facing']['mountain']})\n"
        f"{palaces_str}"
    )

    prompt = (
        f"Erstelle eine praxisnahe, moderne Feng-Shui-Auswertung aus Ba Zhai (Kua-Zahl) und Xuan Kong Fliegenden Sternen auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Exakte berechnete Daten:\n"
        f"- Persönliche Kua-Zahl: {bz['kua']} ({bz['trigram']}, Element {bz['element']}, {bz['group']})\n"
        f"- 4 günstige Richtungen: {good_dirs}\n"
        f"- 4 ungünstige Richtungen: {bad_dirs}\n"
        f"- Gebäude-Periode: {fl['period']['label']} (Baujahr {fl['building_year']})\n"
        f"- Haus-Blickrichtung (Facing): {fl['facing']['degree']}° ({fl['facing']['mountain']} · {fl['facing']['label_de']})\n"
        f"- Haus-Sitzrichtung (Sitting): {fl['sitting']['degree']}° ({fl['sitting']['mountain']} · {fl['sitting']['label_de']})\n"
        f"- 9-Paläste-Matrix (inkl. Jahresstern {fl['target_year']}):\n{palaces_str}\n\n"
        f"Gliedere in genau diese 5 Abschnitte mit ### Überschriften:\n"
        f"### 1. Kua-Systematik & Raumwirkung\n"
        f"### 2. Beste Ausrichtungen für Schreibtisch, Bett & Eingang (Ba Zhai)\n"
        f"### 3. Fokus- & Harmoniesektoren (Fliegende Sterne)\n"
        f"### 4. Sektoren zum Beruhigen & Ausgleichen im Jahr {fl['target_year']}\n"
        f"### 5. Drei sofort umsetzbare Feng-Shui-Maßnahmen für dein Zuhause\n"
        f"Erfinde keine anderen Sternzahlen oder Richtungen als oben angegeben."
    )
    return _call_near_ai(
        system_prompt="Du bist ein moderner Feng-Shui-Berater (Ba Zhai & Xuan Kong) und gibst klare, realistische, bodenständige Raumtipps auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )



def generate_uranian_interpretation(uranian_data: dict[str, Any]) -> dict[str, Any]:
    ur = uranian_data.get("uranian", uranian_data)
    tnp_lines = "\n".join(
        f"- {t['symbol']} {t['name']}: {t['formatted']} (Scheibe {t['dial_deg']}°) — {t['theme']}"
        for t in ur.get("transneptunians", [])
    )
    hits_lines = "\n".join(
        f"- **{h['formula']}** ({h['axis_name']} = {h['a_name']}/{h['b_name']}, Orbis {h['orb']}°)"
        for h in ur.get("midpoint_hits", [])[:8]
    ) or "- Keine engen Halbsummen-Treffer im gewählten Orbis"
    pics_lines = "\n".join(
        f"- **{p['equation']}** ({p['left_names']} = {p['right_names']}, Orbis {p['orb']}°)"
        for p in ur.get("planetary_pictures", [])[:6]
    ) or "- Keine engen symmetrischen Planetenbilder"

    fallback = (
        f"### 1. Hamburger Schule · {ur['dial_modulus']}°-Scheibe (Orbis {ur['orb']}°)\n"
        f"Berechnet wurden alle klassischen Planeten, Achsen (MC, AC, Widderpunkt) sowie die 8 Transneptuner.\n\n"
        f"### 2. Die 8 Transneptuner (TNP)\n{tnp_lines}\n\n"
        f"### 3. Wichtigste Halbsummen-Achsen\n{hits_lines}\n\n"
        f"### 4. Symmetrische Planetenbilder\n{pics_lines}"
    )

    prompt = (
        f"Erstelle eine präzise, gut verständliche Auswertung nach der Hamburger Schule (Uranische Astrologie) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Daten ({ur['dial_modulus']}°-Scheibe, Orbis {ur['orb']}°):\n"
        f"- MC: {ur['angles']['MC']['formatted']}, AC: {ur['angles']['AC']['formatted']}\n"
        f"- Transneptuner:\n{tnp_lines}\n"
        f"- Engste Halbsummen-Treffer:\n{hits_lines}\n"
        f"- Symmetrische Planetenbilder:\n{pics_lines}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Kernachsen (MC/AC/Widderpunkt), 2. Prägende Planetenbilder & Halbsummen, "
        f"3. Einfluss der Transneptuner (Cupido bis Poseidon), 4. Konkrete Lebens- und Berufsimpulse."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Astrologe der Hamburger Schule (Witte/Lefeldt) und erklärst Halbsummen, Planetenbilder und Transneptuner klar und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_mundane_interpretation(mundane_data: dict[str, Any]) -> dict[str, Any]:
    md = mundane_data.get("mundane", mundane_data)
    eclipses = "\n".join(f"- {e['type_de']} am {e['utc_iso']} ({e['zodiac']})" for e in md.get("eclipses", []))
    cycles = "\n".join(f"- **{c['pair']}** ({c['separation_deg']}° · {c['phase']}): {c['theme']}" for c in md.get("major_cycles", []))
    transits = "\n".join(
        f"- {t['transit_planet']} {t['aspect']} {t['natal_planet']} (Orbis {t['orb']}°)"
        for t in md.get("transits", [])[:8]
    )

    fallback = (
        f"### 1. Mundan-Kontext: {md['mode_label']}\n"
        f"- AC: {md['angles']['AC']['formatted']} · MC: {md['angles']['MC']['formatted']}\n\n"
        + (f"### 2. Aktuelle Staatstransite ({md['target_year']})\n{transits}\n\n" if transits else "")
        + f"### 3. Sonnen- & Mondfinsternisse ({md['target_year']})\n{eclipses}\n\n"
        f"### 4. Große Planetenzyklen\n{cycles}"
    )

    prompt = (
        f"Erstelle eine sachliche, tiefgehende mundanastrologische Zeitqualitäts-Analyse auf Deutsch (ohne Panikmache oder Extremismus).\n\n"
        f"Kontext: {md['mode_label']}\n"
        f"Achsen: AC {md['angles']['AC']['formatted']}, MC {md['angles']['MC']['formatted']}\n"
        + (f"Transite im Zieljahr {md['target_year']}:\n{transits}\n" if transits else "")
        + f"Finsternisse {md['target_year']}:\n{eclipses}\n"
        f"Große Planetenzyklen:\n{cycles}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Grundsignatur & Achsen, 2. Gesellschaftliche Großzyklen, "
        f"3. Brennpunkte durch Finsternisse/Transite, 4. Konstruktive Chancen der Zeitqualität."
    )
    return _call_near_ai(
        system_prompt="Du bist ein besonnener Mundanastrologe und analysierst kollektive Zyklen, Finsternisse und Staatshoroskope historisch fundiert und sachlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_chinese_astro_interpretation(cn_data: dict[str, Any]) -> dict[str, Any]:
    cn = cn_data.get("chinese_astro", cn_data)
    ys = cn["year_sign"]
    out = cn["year_outlook"]
    comp = cn["compatibility"]
    animals_str = "\n".join(f"- **{a['domain']}**: {a['symbol']} {a['animal']} ({a['polarity']}-{a['element']})" for a in cn["four_animals"])

    fallback = (
        f"### 1. Dein chinesisches Tierzeichen: {ys['symbol']} {ys['full_title']}\n"
        f"Mondkalender: {cn['lunar_date']['display']} (Mond-Neujahr war am {cn['lunar_date']['chinese_new_year_date']}). {ys['traits']}.\n\n"
        f"### 2. Die 4 Tierzeichen (Jahr · Monat · Tag · Stunde)\n{animals_str}\n\n"
        f"### 3. Harmonie & Beziehungen\n"
        f"- **San He (Große Harmonie)**: {', '.join(comp['san_he'])}\n"
        f"- **Liu He (Geheimer Freund)**: {comp['liu_he']}\n"
        f"- **Chong (Gegenpol / Dynamik)**: {comp['chong']}\n\n"
        f"### 4. Jahresausblick {out['target_year']} ({out['symbol']} {out['full_title']})\n"
        f"**{out['relationship']}**: {out['description']}"
    )

    prompt = (
        f"Erstelle eine moderne, verständliche Deutung der Chinesischen Mondkalender-Astrologie auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Daten:\n"
        f"- Jahrestier: {ys['full_title']} ({ys['gan_zhi']})\n"
        f"- Monddatum: {cn['lunar_date']['display']} (Mond-Neujahr: {cn['lunar_date']['chinese_new_year_date']})\n"
        f"- 4 Säulen-Tiere:\n{animals_str}\n"
        f"- Harmonie: San He={comp['san_he']}, Liu He={comp['liu_he']}, Chong={comp['chong']}\n"
        f"- Ausblick {out['target_year']} ({out['full_title']}): {out['relationship']} — {out['description']}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Wesenskern des Jahrestiers, 2. Zusammenspiel der 4 Tiere, "
        f"3. Zwischenmenschliche Harmonie, 4. Chancen & Tipps für {out['target_year']}."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Kenner der Chinesischen Astrologie und erklärst Mondkalender, 12 Tiere und Elemente warmherzig auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_maya_interpretation(maya_data: dict[str, Any]) -> dict[str, Any]:
    my = maya_data.get("maya", maya_data)
    tz = my["tzolkin"]
    tr = my["trecena"]

    fallback = (
        f"### 1. Dein Maya-Tzolkin: Kin {tz['kin']} · {tz['label']}\n"
        f"- **Tageszeichen (Nahual)**: {tz['sign_yucatec']} / {tz['sign_kiche']} ({tz['sign_de']} · {tz['direction']}, {tz['color']}) — {tz['meaning']}\n"
        f"- **Galaktischer Ton {tz['tone']} ({tz['tone_name']})**: {tz['tone_theme']}\n\n"
        f"### 2. Trecena-Welle & Haab-Kalender\n"
        f"- **13-Tage-Welle (Trecena)**: {tr['label']} (Welle {tr['wave_number']})\n"
        f"- **Haab-Sonnenkalender**: {my['haab']['label']}\n"
        f"- **Kalenderrunde**: {my['calendar_round']}\n"
        f"- **Lange Zählung (GMT {my['correlation']})**: `{my['long_count']}`"
    )

    prompt = (
        f"Erstelle eine respektvolle, klare Auswertung nach dem Maya-Kalender (Tzolkin & Haab, GMT 584283) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Daten:\n"
        f"- Kin {tz['kin']}: {tz['label']} ({tz['sign_kiche']})\n"
        f"- Galaktischer Ton {tz['tone']} ({tz['tone_name']}): {tz['tone_theme']}\n"
        f"- Richtung/Farbe: {tz['direction']} / {tz['color']} — {tz['meaning']}\n"
        f"- Trecena-Welle: {tr['label']}\n"
        f"- Haab: {my['haab']['label']} | Lange Zählung: {my['long_count']}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Dein Tageszeichen (Nahual), 2. Kraft des Galaktischen Tons {tz['tone']}, "
        f"3. 13-Tage-Welle (Trecena), 4. Explorationsfragen für die Beratung."
    )
    return _call_near_ai(
        system_prompt="Du bist ein kundiger Experte für den klassischen Maya-Kalender (Tzolkin/Haab) und deutest Tageszeichen und Töne bodenständig und inspirierend auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_celtic_interpretation(celtic_data: dict[str, Any]) -> dict[str, Any]:
    ct = celtic_data.get("celtic", celtic_data)
    tr = ct["tree"]
    fallback = (
        f"### 1. Dein keltisches Baumzeichen: {tr['symbol']} {tr['name']}\n"
        f"**{tr['type']}** ({tr['date_ranges_display']}) · Qualität: {tr['element_quality']}\n\n"
        f"{tr['summary']}\n\n"
        f"### 2. Stärken & Wachstumsfelder\n"
        f"- **Eigenschaften**: {', '.join(tr['traits'])}\n"
        f"- **Stärken**: {tr['strengths']}\n"
        f"- **Lernfeld**: {tr['challenges']}\n\n"
        f"### 3. Einordnung\n{ct['historical_note']}"
    )
    prompt = (
        f"Erstelle eine poetische, bodenständige Deutung für das keltische Baumzeichen auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen) und erwähne transparent die moderne Zuordnung nach Graves/Delsol.\n\n"
        f"Baumzeichen: {tr['name']} ({tr['type']}, {tr['date_ranges_display']})\n"
        f"Qualität: {tr['element_quality']}\n"
        f"Eigenschaften: {', '.join(tr['traits'])}\n"
        f"Stärken: {tr['strengths']} | Lernfeld: {tr['challenges']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. System-Einordnung des Baumzeichens, 2. Ressourcen- & Balance-Polaritäten, 3. Reflexionsfragen für die Sitzung."
    )
    return _call_near_ai(
        system_prompt="Du deutest das keltische Baumhoroskop warmherzig, naturverbunden und historisch transparent auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_egyptian_interpretation(egyptian_data: dict[str, Any]) -> dict[str, Any]:
    eg = egyptian_data.get("egyptian", egyptian_data)
    dt = eg["deity"]
    sd = eg["solar_decan"]
    sir = eg["sirius"]

    fallback = (
        f"### 1. Ägyptischer Archetyp: {dt['symbol']} {dt['name']}\n"
        f"**{dt['archetype']}** (Element {dt['element']}): {dt['summary']}\n"
        f"- **Eigenschaften**: {', '.join(dt['traits'])}\n"
        f"- **Harmoniert mit**: {', '.join(dt['compatible'])}\n\n"
        f"### 2. Dein historischer Sonnen-Dekan\n"
        f"- **Dekan #{sd['index']} ({sd['sign']} {sd['degree_range']})**: *{sd['egyptian_name']}* ({sd['deity']}) — Thema: {sd['theme']}\n"
        + (
            f"- **Aszendenten-Dekan**: #{eg['ascendant_decan']['index']} *{eg['ascendant_decan']['egyptian_name']}* ({eg['ascendant_decan']['theme']})\n"
            if eg.get("ascendant_decan")
            else ""
        )
        + f"\n### 3. Leitstern Sirius (Sopdet)\n"
        f"- **Position**: {sir['position']} — {sir['note']}"
    )

    prompt = (
        f"Erstelle eine bildreiche, fundierte Deutung der Ägyptischen Astrologie auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Daten:\n"
        f"- Gottheit: {dt['name']} ({dt['archetype']}, Element {dt['element']}) — {dt['summary']}\n"
        f"- Sonnen-Dekan #{sd['index']}: {sd['egyptian_name']} ({sd['sign']} {sd['degree_range']}, {sd['deity']}, Thema: {sd['theme']})\n"
        + (f"- AC-Dekan #{eg['ascendant_decan']['index']}: {eg['ascendant_decan']['egyptian_name']} ({eg['ascendant_decan']['theme']})\n" if eg.get("ascendant_decan") else "")
        + f"- Sirius (Sopdet): {sir['position']} ({sir['note']})\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. System-Archetyp der Gottheit, 2. Historischer Dekan (Einordnung), "
        f"3. Sirius-Bezug, 4. Explorationsfragen für das Gespräch."
    )
    return _call_near_ai(
        system_prompt="Du bist ein Kenner der altägyptischen Dekan- und Sternenmythologie und übersetzt sie modern und verständlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_vedic_interpretation(vedic_data: dict[str, Any]) -> dict[str, Any]:
    vd = vedic_data.get("vedic", vedic_data)
    lagna = vd["lagna"]
    jn = vd["janma_nakshatra"]
    jr = vd["janma_rashi"]
    dasha = vd["dasha"]
    cur_md = dasha.get("current_mahadasha") or {}
    cur_ad = dasha.get("current_antardasha") or {}
    graha_lines = "\n".join(
        f"- **{g['sanskrit']}** ({g['name']}): {g['position']} · Haus {g['house']} · {g['nakshatra']['name']} Pada {g['nakshatra']['pada']}"
        f" · D9 {g['navamsa_sign']['sanskrit']}{' · Vargottama' if g['vargottama'] else ''}"
        f"{'' if g['dignity'] == 'Neutral' else ' · ' + g['dignity']}"
        for g in vd["grahas"]
    )
    strong = [g["sanskrit"] for g in vd["grahas"] if g["dignity"] != "Neutral" or g["vargottama"]]
    fallback = (
        f"### 1. Lagna & Janma Nakshatra\n"
        f"Dein siderischer Aszendent (Lagna) liegt in **{lagna['sign']['sanskrit']}** ({lagna['sign']['name']}, {lagna['position']}), "
        f"regiert von {lagna['sign']['lord_name']}. Dein Mond steht in **{jr['sanskrit']}** im Nakshatra **{jn['name']}** "
        f"(Pada {jn['pada']}, Gottheit {jn['deity']}, Herrscher {jn['lord_name']}).\n\n"
        f"### 2. Die 9 Grahas (D1 Rashi & D9 Navamsha)\n{graha_lines}\n\n"
        f"**Besonders würdige Grahas:** {', '.join(strong) if strong else 'keine ausgeprägten Würden'}.\n\n"
        f"### 3. Vimshottari Dasha\n"
        f"Geburts-Dasha: **{dasha['start_lord_name']}** (Rest bei Geburt {dasha['balance_at_birth_display']}). "
        f"Aktuell ({dasha['target_date']}): Mahadasha **{cur_md.get('lord_name', '–')}** ({cur_md.get('start', '?')} bis {cur_md.get('end', '?')}), "
        f"Antardasha **{cur_ad.get('lord_name', '–')}** ({cur_ad.get('start', '?')} bis {cur_ad.get('end', '?')}).\n\n"
        f"*Ayanamsa: {vd['ayanamsa']['label']} ({vd['ayanamsa']['display']}).*"
    )
    prompt = (
        f"Erstelle eine fundierte Jyotish-Deutung (vedische Astrologie) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen). Nutze Sanskrit-Begriffe mit kurzer deutscher Erklärung.\n\n"
        f"Ayanamsa: {vd['ayanamsa']['label']} ({vd['ayanamsa']['display']})\n"
        f"Lagna: {lagna['sign']['sanskrit']} ({lagna['position']}), Lagna-Nakshatra {lagna['nakshatra']['name']}\n"
        f"Janma Rashi: {jr['sanskrit']} | Janma Nakshatra: {jn['name']} Pada {jn['pada']} (Herrscher {jn['lord_name']}, Gottheit {jn['deity']})\n"
        f"Grahas:\n{graha_lines}\n\n"
        f"Vimshottari: aktuelle Mahadasha {cur_md.get('lord_name', '–')} ({cur_md.get('start', '?')}–{cur_md.get('end', '?')}), "
        f"Antardasha {cur_ad.get('lord_name', '–')} ({cur_ad.get('start', '?')}–{cur_ad.get('end', '?')})\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Lagna & Lebensausrichtung, 2. Mond & Janma Nakshatra (Geist & Gefühl), "
        f"3. Schlüssel-Grahas inkl. Navamsha-Stärke, 4. Aktuelle Dasha-Phase & praktische Impulse."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Jyotishi und deutest siderische Horoskope präzise, respektvoll und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_tibetan_interpretation(tibetan_data: dict[str, Any]) -> dict[str, Any]:
    tb = tibetan_data.get("tibetan", tibetan_data)
    ng = tb["nagtsi"]
    by = ng["birth_year"]
    mewa = ng["mewa"]
    parkha = ng["parkha"]
    outlook = tb["year_outlook"]
    kd = tb["kartsi"]["birth_day"]
    td = tb["kartsi"]["target_day"]
    force_lines = "\n".join(
        f"- **{f['name']}** ({f['label']}): {f['element']} · Jahr {outlook['current_year']['western_year']}: {f['year_element']} → {f['relationship']} ({f['strength']}/100)"
        for f in ng["forces"]
    )
    weakest = min(ng["forces"], key=lambda f: f["strength"])
    strongest = max(ng["forces"], key=lambda f: f["strength"])
    fallback = (
        f"### 1. Dein tibetisches Geburtsjahr\n"
        f"Du bist im Jahr **{by['animal']['symbol']} {by['title']}** geboren (Rabjung {by['rabjung']}, Jahr {by['year_in_rabjung']}). "
        f"Geburts-Mewa **{mewa['number']} {mewa['color']}** ({mewa['element']}), Geburts-Parkha **{parkha['birth']['trigram']} {parkha['birth']['name']}** – {parkha['birth']['meaning']}.\n\n"
        f"### 2. Die 5 persönlichen Kräfte\n{force_lines}\n\n"
        f"Stärkste Kraft im aktuellen Jahr: **{strongest['name']}**; achtsam pflegen solltest du **{weakest['name']}** ({weakest['label']}).\n\n"
        f"### 3. Kartsi – Phugpa-Kalender\n"
        f"Geburtstag: {kd['display']} ({kd['weekday']['name']}, {kd['tithi_group']['name']}). "
        f"Heute bzw. Zieldatum: {td['display']} – {td['tithi_group']['description']}"
        f"{'; ' + ', '.join(td['special_days']) if td['special_days'] else ''}.\n"
        f"Aktuelles Lebensjahres-Parkha: **{parkha['current_year']['name']}** ({parkha['current_year']['meaning']})."
    )
    prompt = (
        f"Erstelle eine warmherzige, kulturell respektvolle Deutung der tibetischen Astrologie (Nagtsi & Kartsi) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Geburtsjahr: {by['title']}, Polarität {by['polarity']}, Geschlecht {tb['gender']}\n"
        f"Mewa: {mewa['number']} {mewa['color']} ({mewa['element']}) | Geburts-Parkha: {parkha['birth']['name']} ({parkha['birth']['meaning']})\n"
        f"Lebensjahres-Parkha: {parkha['current_year']['name']} (Tibetisches Alter {outlook['tibetan_age']})\n"
        f"5 Kräfte:\n{force_lines}\n"
        f"Aktuelles Jahr: {outlook['current_year']['title']} (Losar {outlook['losar']})\n"
        f"Phugpa-Geburtsdatum: {kd['display']}; Zieldatum: {td['display']} ({td['weekday']['name']})\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Geburtsjahr, Mewa & Parkha, 2. Die 5 Kräfte im aktuellen Jahr, "
        f"3. Kartsi-Tagesqualität, 4. Praktische Empfehlungen (z. B. Gebetsfahnen/Lungta stärken, Achtsamkeit)."
    )
    return _call_near_ai(
        system_prompt="Du deutest tibetische Elementar- und Kalender-Astrologie (Nagtsi/Kartsi) kundig, respektvoll und alltagsnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_ziwei_interpretation(ziwei_data: dict[str, Any]) -> dict[str, Any]:
    zw = ziwei_data.get("ziwei", ziwei_data)
    soul_p = next((p for p in zw["palaces"] if p["is_soul_palace"]), zw["palaces"][0])
    career_p = next((p for p in zw["palaces"] if p["key"] == "careerPalace"), zw["palaces"][0])
    wealth_p = next((p for p in zw["palaces"] if p["key"] == "wealthPalace"), zw["palaces"][0])
    spouse_p = next((p for p in zw["palaces"] if p["key"] == "spousePalace"), zw["palaces"][0])

    def _fmt_stars(palace: dict[str, Any]) -> str:
        maj = [f"{s['name']} ({s['brightness']})" for s in palace["major_stars"]]
        return ", ".join(maj) if maj else "Leerer Palast (entlehnt Gegenüber-Palast)"

    mut_lines = ", ".join(f"{m['star']} → {m['transformation']}" for m in zw.get("yearly_mutagens", []))
    fallback = (
        f"### 1. Purpurstern-Grundstruktur & Lebenspalast\n"
        f"Dein Zi-Wei-Chart steht im **{zw['five_elements_class']}** (Chinesisches Tierkreiszeichen: **{zw['zodiac']}**). "
        f"Dein **Lebenspalast (Ming)** liegt in **{soul_p['earthly_branch']}** mit den Hauptsternen: **{_fmt_stars(soul_p)}**. "
        f"Lebensherrscher ist **{zw['soul_star']}**, Körperherrscher ist **{zw['body_star']}** (im Palast **{zw['body_palace_name']}**).\n\n"
        f"### 2. Das Dreieck von Beruf, Reichtum & Partnerschaft\n"
        f"- **Karriere (Guan Lu):** {_fmt_stars(career_p)}\n"
        f"- **Reichtum (Cai Bo):** {_fmt_stars(wealth_p)}\n"
        f"- **Partnerschaft (Fu Qi):** {_fmt_stars(spouse_p)}\n\n"
        f"### 3. Jahresausblick {zw['target_year']}\n"
        f"Dein Jahrespalast liegt auf **{zw['yearly_palace_name']}**. Die Vier Jahres-Transformationen (Si Hua): {mut_lines or '—'}."
    )
    prompt = (
        f"Erstelle eine tiefgehende, praxisnahe Zi-Wei-Dou-Shu-Deutung auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Büro: {zw['five_elements_class']} | Geschlecht: {zw['gender']} | Monddatum: {zw['lunar_date']}\n"
        f"Lebensherrscher: {zw['soul_star']} | Körperherrscher: {zw['body_star']} ({zw['body_palace_name']})\n"
        f"Lebenspalast ({soul_p['earthly_branch']}): {_fmt_stars(soul_p)}\n"
        f"Karrierepalast: {_fmt_stars(career_p)} | Reichtumspalast: {_fmt_stars(wealth_p)} | Partnerschaft: {_fmt_stars(spouse_p)}\n"
        f"Zieljahr {zw['target_year']} Jahrespalast: {zw['yearly_palace_name']} | Si Hua: {mut_lines}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Lebenspalast & Seelenkern, 2. Berufung & Finanzen, 3. Beziehungen & Umfeld, 4. Jahresimpuls {zw['target_year']}."
    )
    return _call_near_ai(
        system_prompt="Du deutest chinesische Zi-Wei-Dou-Shu-Horoskope (Purpurstern-Astrologie) fundiert, verständlich und ermutigend auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_nine_star_ki_interpretation(nsk_data: dict[str, Any]) -> dict[str, Any]:
    nsk = nsk_data.get("nine_star_ki", nsk_data)
    p = nsk["principal"]
    c = nsk["character"]
    e = nsk["energetic"]
    tc = nsk["target_cycle"]
    fallback = (
        f"### 1. Dein Nine-Star-Ki-Profil {nsk['profile_code']}\n"
        f"- **Hauptzahl (Erwachsenen-Natur):** {p['symbol']} **{p['name']}** ({p['element']}, {p['direction']}) – {p['traits']}\n"
        f"- **Charakterzahl (Inneres Kind / Emotion):** {c['symbol']} **{c['name']}** ({c['element']})\n"
        f"- **Energiezahl (Ausdruck & Handlung):** {e['symbol']} **{e['name']}** ({e['element']})\n\n"
        f"### 2. Elemente-Dynamik\n"
        f"Haupt- vs. Charakterzahl: **{nsk['dynamics']['principal_vs_character']}**.\n"
        f"Haupt- vs. Energiezahl: **{nsk['dynamics']['principal_vs_energetic']}**.\n\n"
        f"### 3. Dein 9-Jahres-Zyklus ({tc['target_solar_year']})\n"
        f"Du stehst aktuell im **Haus {tc['personal_house']} ({tc['personal_house_info']['name']})** – **{tc['season']}**: {tc['theme']}"
    )
    prompt = (
        f"Deute dieses japanische Nine-Star-Ki-Profil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Code: {nsk['profile_code']} | Solarjahr: {nsk['solar_year']} (vor Li Chun: {nsk['born_before_lichun']})\n"
        f"Hauptzahl: {p['name']} ({p['element']}) | Charakterzahl: {c['name']} ({c['element']}) | Energiezahl: {e['name']} ({e['element']})\n"
        f"Elemente-Dynamik: {nsk['dynamics']['principal_vs_character']} / {nsk['dynamics']['principal_vs_energetic']}\n"
        f"Aktuelles Jahr {tc['target_solar_year']}: Haus {tc['personal_house']} ({tc['season']}) – {tc['theme']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kernnatur & innere Emotion (Haupt- & Charakterzahl), 2. Handlungsimpuls & Elemente-Fluss, 3. Deine aktuelle Jahresphase im 9-Jahres-Rad."
    )
    return _call_near_ai(
        system_prompt="Du bist Experte für japanische Nine-Star-Ki-Astrologie (Kyūsei Kigaku) und deutest alltagsnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_aztec_interpretation(aztec_data: dict[str, Any]) -> dict[str, Any]:
    az = aztec_data.get("aztec", aztec_data)
    tp = az["tonalpohualli"]
    sign = tp["sign"]
    tr = az["trecena"]
    comp = az["companions"]
    xh = az["xiuhpohualli"]
    fallback = (
        f"### 1. Dein Tonalpohualli-Tageszeichen: {sign['symbol']} {tp['label']}\n"
        f"Die Nahuatl-Zahl **{tp['number']} ({tp['nahuatl_number']})** steht für *{tp['number_theme']}*. "
        f"Verbunden mit **{sign['nahuatl']} ({sign['de']})** ({sign['direction']} · {sign['color']}, Schutzgottheit **{sign['deity']}**) verkörperst du: {sign['meaning']}.\n\n"
        f"### 2. Trecena & Kosmische Begleiter\n"
        f"- **Trecena (13-Tage-Welle):** {tr['label']} (Schutzherr: {tr['ruler']['deity']})\n"
        f"- **Herr der Nacht:** {comp['night_lord']['name']} ({comp['night_lord']['role']}) – {comp['night_lord']['theme']}\n"
        f"- **Herr des Tages & Heiliger Vogel:** {comp['day_lord']} · {comp['sacred_bird']}\n\n"
        f"### 3. Sonnenkalender (Xiuhpohualli)\n"
        f"Sonnendatum: **{xh['label']}** · Jahresträger: **{xh['year_bearer']['label']}** ({xh['year_bearer']['direction']})."
    )
    prompt = (
        f"Erstelle eine lebendige, kulturell fundierte Deutung des aztekischen Kalenders auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Tonalpohualli: {tp['label']} (Zahl {tp['nahuatl_number']}: {tp['number_theme']})\n"
        f"Zeichen-Bedeutung: {sign['meaning']} | Gottheit: {sign['deity']} | Richtung: {sign['direction']}\n"
        f"Trecena: {tr['label']} | Herr der Nacht: {comp['night_lord']['name']} | Tagesherr: {comp['day_lord']} | Vogel: {comp['sacred_bird']}\n"
        f"Xiuhpohualli: {xh['label']} | Jahresträger: {xh['year_bearer']['label']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Lebensenergie (Tageszeichen & Zahl), 2. Trecena & spirituelle Begleiter, 3. Sonnenjahr & Alltagsimpuls."
    )
    return _call_near_ai(
        system_prompt="Du deutest den aztekischen Tonalpohualli und Xiuhpohualli respektvoll, bildhaft und verständlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_mahabote_interpretation(mahabote_data: dict[str, Any]) -> dict[str, Any]:
    mb = mahabote_data.get("mahabote", mahabote_data)
    an = mb["animal"]
    bh = mb["birth_house"]
    ty = mb["thet_yauk"]
    fallback = (
        f"### 1. Dein burmesisches Tierzeichen: {an['symbol']} {an['animal']}\n"
        f"Geboren am **{an['label']}** (Planet **{an['planet']}**, Himmelsrichtung **{an['direction']}**, Element **{an['element']}**). "
        f"Zugeordnete Grundqualität im System: {an['traits']}.\n\n"
        f"### 2. Dein Mahabote-Geburtshaus: {bh['key']} ({bh['de']})\n"
        f"Im Myanmar-Era-Jahr **{mb['myanmar_year']}** steht dein Geburtsplanet im Haus **{bh['key']}** (*{bh['quality']}*). {bh['meaning']}\n\n"
        f"### 3. Aktueller 8-Jahres-Zyklus (Thet-Yauk)\n"
        f"Im laufenden Lebensjahr **{ty['running_year']}** (Stichtag {ty['target_date']}) durchläufst du die Phase **{ty['current']['symbol']} {ty['current']['animal']}** ({ty['current']['planet']} · {ty['current']['direction']}): {ty['current']['traits']}"
    )
    prompt = (
        f"Deute dieses burmesische Mahabote-Horoskop auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Myanmar-Era-Jahr: {mb['myanmar_year']} | Wochentag: {an['label']} | Tier: {an['animal']} ({an['planet']}, {an['direction']})\n"
        f"Geburtshaus: {bh['key']} ({bh['de']}, {bh['quality']}) – {bh['meaning']}\n"
        f"Thet-Yauk (Lebensjahr {ty['running_year']}): {ty['current']['animal']} ({ty['current']['planet']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Wochentags-Tier & Temperament, 2. Dein Haus im Mahabote-Kreuz, 3. Aktuelle Lebensphase (Thet-Yauk)."
    )
    return _call_near_ai(
        system_prompt="Du bist Kenner der burmesischen Mahabote-Astrologie ('Der kleine Schlüssel') und deutest warmherzig auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_pawukon_interpretation(pawukon_data: dict[str, Any]) -> dict[str, Any]:
    pw = pawukon_data.get("pawukon", pawukon_data)
    b = pw["birth"]
    t = pw["target"]
    w = b["wuku"]
    fallback = (
        f"### 1. Dein Geburts-Wuku: {w['name']} (Tag {b['day_number']}/210)\n"
        f"Unter der Schutzgottheit **{w['deity']}** (Heiliger Baum *{w['tree']}*, Vogel *{w['bird']}*): {w['meaning']}.\n\n"
        f"### 2. Lebenszahl (Urip {b['urip_sum']}) & Wewaran-Konstellation\n"
        f"Dein **Saptawara** ({b['saptawara']['name']}, Urip {b['saptawara']['urip']}) und **Pancawara** ({b['pancawara']['name']}, Urip {b['pancawara']['urip']}) ergeben zusammen **Urip {b['urip_sum']}**. "
        f"Dazu schwingen Triwara **{b['triwara']}** und Sadwara **{b['sadwara']}**.\n\n"
        f"### 3. Otonan & Tagesqualität ({t['date_iso']})\n"
        f"Zum Zieldatum herrscht Wuku **{t['wuku']['name']}** ({t['saptawara']['name']} {t['pancawara']['name']}). "
        f"Nächstes Galungan in **{t['days_until_next_galungan']} Tagen**; dein nächstes persönliches Otonan (210-Tage-Jubiläum) in **{pw['otonan_cycle']['days_until_next_otonan']} Tagen**."
    )
    prompt = (
        f"Erstelle eine einfühlsame Deutung des balinesischen Pawukon-Kalenders auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Geburts-Wuku: {w['name']} (Gottheit: {w['deity']}, Baum: {w['tree']}, Vogel: {w['bird']}) – {w['meaning']}\n"
        f"Saptawara: {b['saptawara']['name']} | Pancawara: {b['pancawara']['name']} | Urip-Summe: {b['urip_sum']}\n"
        f"Konjunktionen Geburt: {', '.join(b['conjunctions']) or 'Regulärer Tag'}\n"
        f"Zieldatum {t['date_iso']}: Wuku {t['wuku']['name']}, {t['saptawara']['name']} {t['pancawara']['name']}, nächstes Otonan in {pw['otonan_cycle']['days_until_next_otonan']} Tagen.\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Wuku & Schutzenergie, 2. Urip & die ineinandergreifenden Zyklen, 3. Aktuelle Zeitqualität & Otonan."
    )
    return _call_near_ai(
        system_prompt="Du deutest den balinesischen 210-Tage-Pawukon-Kalender respektvoll, präzise und lebensnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_kabbalah_interpretation(kabbalah_data: dict[str, Any]) -> dict[str, Any]:
    kb = kabbalah_data.get("kabbalah", kabbalah_data)
    hd = kb["hebrew_date"]
    mz = kb["mazal"]
    tk = kb["tikkun"]
    pil = "\n".join(f"- **{p['label']}**: {p['count']} Zuordnungen" for p in kb["pillars"])
    fallback = (
        f"### 1. Hebräisches Datum & Mazal des Geburtsmonats\n"
        f"Dein hebräisches Geburtsdatum ist der **{hd['display']}** (Wochenabschnitt *Parasha {hd['parasha']}*). "
        f"{kb['sunset_check']['note']} Monat **{hd['month_name']}** trägt das Mazal **{mz['symbol']} {mz['mazal']}** "
        f"(Stamm **{mz['tribe']}**, hebräischer Buchstabe **{mz['letter']}**, Sinn *{mz['sense']}*): {mz['quality']}.\n\n"
        f"### 2. Balance im Lebensbaum (Etz Chaim)\n{pil}\n\n"
        f"### 3. Dein Tikkun (Seelenaufgabe)\n"
        f"Nordknoten in **{tk['north_node_sign']}** (Südknoten {tk['south_node_sign']}): {tk['lesson']}"
    )
    prompt = (
        f"Erstelle eine tiefgründige, klare kabbalistische Astrologie-Deutung auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Hebräisches Datum: {hd['display']} | Parasha: {hd['parasha']} | Nach Sonnenuntergang: {kb['sunset_check']['after_sunset']}\n"
        f"Mazal: {mz['mazal']} | Stamm: {mz['tribe']} | Buchstabe: {mz['letter']} | Qualität: {mz['quality']}\n"
        f"Säulen-Balance:\n{pil}\n"
        f"Tikkun (Nordknoten {tk['north_node_sign']}): {tk['lesson']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Mazal & hebräischer Geburtsmonat, 2. Säulen & Welten am Lebensbaum, 3. Dein Tikkun – der Weg deiner Seele."
    )
    return _call_near_ai(
        system_prompt="Du deutest kabbalistische Astrologie (Sefer Yetzirah, Lebensbaum, Tikkun) würdevoll und verständlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_persian_arabic_interpretation(pa_data: dict[str, Any]) -> dict[str, Any]:
    pa = pa_data.get("persian_arabic", pa_data)
    alm = pa["almuten_figuris"]["winner"]
    ph = pa["planetary_hour"]
    fd = pa["firdaria"]
    am = fd["active_major"]
    asub = fd["active_sub"]
    lots_lines = "\n".join(f"- **{l['name']}**: {l['formatted']} (Dispositor: {l['dispositor_name']}) – {l['theme']}" for l in pa["hermetic_lots"][:4])
    sub_clause = (
        f" mit der Unterperiode **{asub['symbol']} {asub['name']}** ({asub['start_date']} bis {asub['end_date']})"
        if asub
        else ""
    )
    fallback = (
        f"### 1. Almuten Figuris & Geburtsherrscher\n"
        f"In dieser **{pa['sect']}** erreicht **{alm['symbol']} {alm['name']}** mit **{alm['total']} Punkten** den höchsten Wert als **Almuten Figuris** "
        f"(Tagesherrscher: **{ph['day_ruler_name']}**, Geburts-Planetenstunde: **{ph['hour_ruler_name']}**, {ph['hour_number']}. {ph['period_label']}).\n\n"
        f"### 2. Firdaria-Lebenszeitachse ({fd['sequence_type']})\n"
        f"Am Stichtag **{fd['target_date']}** (Alter {fd['age_years']} Jahre) regiert die Hauptperiode **{am['symbol']} {am['name']}** ({am['start_date']} bis {am['end_date']}){sub_clause}.\n\n"
        f"### 3. Hermetische Lose (Auswahl)\n{lots_lines}"
    )
    prompt = (
        f"Erstelle eine meisterhafte Deutung der arabisch-persischen Astrologie auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Sect: {pa['sect']} | Almuten Figuris: {alm['name']} ({alm['total']} Punkte)\n"
        f"Tagesherrscher: {ph['day_ruler_name']} | Planetenstunde: {ph['hour_ruler_name']} ({ph['hour_number']}. {ph['period_label']})\n"
        f"Pränatale Syzygie: {pa['prenatal_syzygy']['type']} auf {pa['prenatal_syzygy']['formatted']}\n"
        f"Firdaria ({fd['sequence_type']}): Aktiv {am['name']}"
        f"{' / Unterperiode ' + asub['name'] if asub else ''}\n"
        f"Hermetische Lose:\n{lots_lines}\n\n"
        f"Gliedere in 4 ### Abschnitte: 1. Almuten Figuris (Leitstern des Horoskops), 2. Tages- & Planetenstunde, 3. Aktuelle Firdaria-Zeitqualität, 4. Schlüssel-Lose (Fortuna, Spirit & Co.)."
    )
    return _call_near_ai(
        system_prompt="Du deutest mittelalterliche arabisch-persische Astrologie (Ibn Ezra, Abu Ma'shar, Hermetische Lose) präzise und zugänglich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_ethiopian_interpretation(eth_data: dict[str, Any]) -> dict[str, Any]:
    et = eth_data.get("ethiopian", eth_data)
    ed = et["ethiopian_date"]
    ev = et["evangelist"]
    aw = et["awde_sign"]
    wd = et["weekday"]
    res_sign = et["name_resonance"]["sign"]
    res_text = f"Über die Namenszuordnung ergibt sich zusätzlich **{res_sign['name']} ({res_sign['de']})**." if res_sign else ""
    fallback = (
        f"### 1. Dein äthiopisches Geburtsdatum: {ed['display']}\n"
        f"Geboren im Monat **{ed['month_name']}** ({ed['season']}): {ed['meaning']}. "
        f"Dein Geburtsjahr steht unter dem Evangelisten **{ev['symbol']} {ev['name']}** ({ev['element']} – {ev['theme']}).\n\n"
        f"### 2. Awde Negest & Wochentag ({wd['amharic']})\n"
        f"Dein Awde-Negest-Zeichen ist **{aw['name']} ({aw['de']})** ({aw['element']}, Planet **{aw['planet']}**, Glückstag **{aw['lucky_day']}**): {aw['traits']} "
        f"Am **{wd['de']} ({wd['amharic']})** gilt: {wd['quality']}. {res_text}"
    )
    prompt = (
        f"Deute dieses äthiopische Geburtsprofil (13-Monate-Kalender & Awde Negest) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Datum: {ed['display']} ({ed['season']}) | Evangelist: {ev['name']} ({ev['theme']})\n"
        f"Awde Negest: {aw['name']} ({aw['de']}, {aw['element']}, {aw['planet']}) – {aw['traits']}\n"
        f"Wochentag: {wd['de']} ({wd['amharic']}) – {wd['quality']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Äthiopisches Jahr & Evangelist, 2. Awde-Negest-Charakter & Element, 3. Wochentag & Alltagsimpuls."
    )
    return _call_near_ai(
        system_prompt="Du deutest äthiopische Kalender- & Awde-Negest-Astrologie respektvoll, klar und alltagsnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_malagasy_interpretation(mg_data: dict[str, Any]) -> dict[str, Any]:
    mg = mg_data.get("malagasy", mg_data)
    lv = mg["lunar_vintana"]
    sv = mg["solar_vintana"]
    tale = mg["sikidy_tableau"][0]
    haja = mg["sikidy_tableau"][10]
    fallback = (
        f"### 1. Dein Vintana-Schicksal: {lv['name']} ({lv['direction']})\n"
        f"Dein Mond-Vintana ist **{lv['name']}** (*{lv['type']}*, {lv['strength']}), ergänzt durch das Sonnen-Vintana **{sv['name']}** ({sv['direction']}). "
        f"{lv['meaning']} **Achtsamkeits-Hinweis (Fady):** {lv['fady']}.\n\n"
        f"### 2. Dein Sikidy-Geomantie-Tableau\n"
        f"- **Tale (Fragesteller):** **{tale['name']}** – {tale['meaning']}\n"
        f"- **Haja (Ergebnis):** **{haja['name']}** – {haja['meaning']}"
    )
    prompt = (
        f"Deute dieses madagassische Vintana- & Sikidy-Profil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Mond-Vintana: {lv['name']} ({lv['type']}, {lv['direction']}, {lv['strength']}) – {lv['meaning']} | Fady: {lv['fady']}\n"
        f"Sonnen-Vintana: {sv['name']} ({sv['direction']})\n"
        f"Sikidy Tale: {tale['name']} ({tale['meaning']}) | Haja: {haja['name']} ({haja['meaning']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Vintana & Himmelsrichtung im Haus, 2. Stärken & Fady-Ausgleich, 3. Sikidy-Botschaft."
    )
    return _call_near_ai(
        system_prompt="Du deutest madagassische Vintana-Kosmologie und Sikidy-Geomantie kundig und einfühlsam auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_west_african_interpretation(wa_data: dict[str, Any]) -> dict[str, Any]:
    wa = wa_data.get("west_african", wa_data)
    ak = wa["akan"]
    ifa = wa["ifa"]
    fallback = (
        f"### 1. Dein Akan-Seelenname (Kradin): {ak['soul_name']}\n"
        f"Geboren am **{ak['weekday']} ({ak['akan_day']})** unter der Gottheit **{ak['deity']}** ({ak['element']}): {ak['traits']}\n\n"
        f"### 2. Yoruba Ifá-Odu #{ifa['odu_number']}: {ifa['odu_name']}\n"
        f"- **Rechter Pfad ({ifa['right_leg']['name']}):** {ifa['right_leg']['theme']}\n"
        f"- **Linker Pfad ({ifa['left_leg']['name']}):** {ifa['left_leg']['theme']}\n\n"
        f"### 3. Beratungs-Impuls zur Ori-Symbolik\n"
        f"Die {ak['element']}-Qualität von **{ak['soul_name']}** und die Motivik von **{ifa['odu_name']}** bilden einen symbolischen Reflexionsrahmen für das Gespräch."
    )
    prompt = (
        f"Erstelle eine respektvolle, tiefgründige Deutung dieses westafrikanischen Profils (Akan Kradin & Yoruba Ifá-Odu) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Akan-Tag: {ak['weekday']} ({ak['akan_day']}) | Seelenname: {ak['soul_name']} | Gottheit: {ak['deity']} | Element: {ak['element']} – {ak['traits']}\n"
        f"Ifá-Odu #{ifa['odu_number']}: {ifa['odu_name']} ({ifa['right_leg']['name']}: {ifa['right_leg']['theme']} / {ifa['left_leg']['name']}: {ifa['left_leg']['theme']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Akan-Seelenname & Charakter, 2. Die Botschaft deines Ifá-Odu, 3. Alltagsimpuls."
    )
    return _call_near_ai(
        system_prompt="Du deutest Akan-Kradin-Seelennamen und Yoruba-Ifá-Odu kulturell respektvoll und lebensnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_maori_interpretation(maori_data: dict[str, Any]) -> dict[str, Any]:
    mr = maori_data.get("maori", maori_data)
    bn = mr["birth_night"]
    tn = mr["target_night"]
    sn = mr["season"]
    fallback = (
        f"### 1. Geburts-Mondnacht (Maramataka): {bn['name']} (Nacht {bn['night_number']}/30)\n"
        f"Energie-Level: **{bn['energy']}** · Fokus: **{bn['focus']}**. {bn['description']}\n\n"
        f"### 2. Aktuelle Mondnacht ({mr['target_date']}): {tn['name']}\n"
        f"Heute trägt der Mond die Qualität **{tn['energy']}** ({tn['focus']}): {tn['description']}\n\n"
        f"### 3. Matariki & Jahreszeit\n"
        f"Aktuelle Phase auf der Südhalbkugel: **{sn['name']}** – {sn['theme']} Nächstes **Matariki** in **{mr['matariki']['days_until']} Tagen**."
    )
    prompt = (
        f"Deute dieses Māori-Maramataka-Profil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Geburtsnacht: {bn['name']} (Nacht {bn['night_number']}, Energie {bn['energy']}, Fokus {bn['focus']}) – {bn['description']}\n"
        f"Heutige Nacht ({mr['target_date']}): {tn['name']} (Energie {tn['energy']}) – {tn['description']}\n"
        f"Jahreszeit: {sn['name']} | Nächstes Matariki in {mr['matariki']['days_until']} Tagen\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Deine Geburts-Mondnacht, 2. Heutiger Rhythmus (Maramataka), 3. Einklang mit Matariki & Natur."
    )
    return _call_near_ai(
        system_prompt="Du deutest den Māori-Mondkalender (Maramataka) naturverbunden, achtsam und präzise auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_korean_tojeong_interpretation(kr_data: dict[str, Any]) -> dict[str, Any]:
    kr = kr_data.get("korean_tojeong", kr_data)
    sg = kr["sang_gwae"]
    jg = kr["jung_gwae"]
    hg = kr["ha_gwae"]
    fallback = (
        f"### 1. Dein Tojeong-Bigyeol-Code {kr['code']} (Zieljahr {kr['target_year']})\n"
        f"Mit dem traditionellen koreanischen Alter **{kr['korean_age']}** bildet dein Chart den Code **{kr['code']}**:\n"
        f"- **Oberes Trigramm (Sang-gwae {sg['digit']}):** {sg['trigram']} – {sg['theme']}\n"
        f"- **Mitte (Jung-gwae {jg['digit']}):** {jg['title']} – {jg['theme']}\n"
        f"- **Basis (Ha-gwae {hg['digit']}):** {hg['title']} – {hg['theme']}\n\n"
        f"### 2. Jahresstrategie {kr['target_year']}\n"
        f"Das Fundament **{hg['title']}** und das Jahresmotto **{jg['title']}** bieten zwei strukturierende Bezugspunkte für die Standortbestimmung."
    )
    prompt = (
        f"Deute diese koreanische Tojeong-Bigyeol-Jahresprognose auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Zieljahr: {kr['target_year']} | Koreanisches Alter: {kr['korean_age']} | Code: {kr['code']}\n"
        f"Sang-gwae: {sg['trigram']} ({sg['theme']})\n"
        f"Jung-gwae: {jg['title']} ({jg['theme']})\n"
        f"Ha-gwae: {hg['title']} ({hg['theme']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Gesamtbild des Codes {kr['code']}, 2. Beruf, Beziehungen & Finanzen, 3. Beste Taktik durch die Jahreszeiten."
    )
    return _call_near_ai(
        system_prompt="Du deutest koreanisches Tojeong Bigyeol (토정비결) weise, strukturiert und lebensnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_thai_thaksa_interpretation(th_data: dict[str, Any]) -> dict[str, Any]:
    th = th_data.get("thai_thaksa", th_data)
    bp = th["birth_planet"]
    si = th["lucky_si"]
    kl = th["caution_kalakini"]
    tj = th["thaksa_jorn"]
    fallback = (
        f"### 1. Dein thailändischer Geburtsplanet: {bp['symbol']} {bp['name']} ({bp['thai']})\n"
        f"Dein **Bariwan** (Kern & Umfeld) liegt auf **{bp['name']}** ({bp['direction']}, Element **{bp['element']}**).\n\n"
        f"### 2. Glücks- und Achtsamkeitsfarben (Si & Kalakini)\n"
        f"- **Si (Glück & Segen):** **{si['name']}** → Glücksfarbe **{si['color']}** ({si['direction']})\n"
        f"- **Kalakini (Achtsamkeit):** **{kl['name']}** → Farbe **{kl['color']}** bei wichtigen Terminen sparsam einsetzen\n\n"
        f"### 3. Jahresumlauf (Thaksa Jorn · Alter {tj['age_years']})\n"
        f"Zum Stichtag **{tj['target_date']}** steht **Bariwan** auf **{tj['ruling_bariwan']['planet_name']}**, während **{tj['lucky_si']['planet_name']}** ({tj['lucky_si']['color']}) dein Jahresglück stärkt."
    )
    prompt = (
        f"Deute dieses thailändische Maha-Thaksa-Horoskop auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Geburtsplanet (Bariwan): {bp['name']} ({bp['direction']}, {bp['element']})\n"
        f"Si (Glück): {si['name']} ({si['color']}) | Kalakini: {kl['name']} ({kl['color']})\n"
        f"Thaksa Jorn (Alter {tj['age_years']}): Jahres-Bariwan {tj['ruling_bariwan']['planet_name']}, Jahres-Si {tj['lucky_si']['planet_name']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Geburtsplanet & Ausstrahlung, 2. Farben, Richtungen & Alltagstipps, 3. Aktueller Jahresumlauf (Thaksa Jorn)."
    )
    return _call_near_ai(
        system_prompt="Du deutest thailändische Maha-Thaksa-Astrologie praxisnah, herzlich und klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_javanese_weton_interpretation(jw_data: dict[str, Any]) -> dict[str, Any]:
    jw = jw_data.get("javanese_weton", jw_data)
    b = jw["birth"]
    t = jw["target"]
    fallback = (
        f"### 1. Dein Geburts-Weton: {b['label']} (Neptu {b['neptu']})\n"
        f"Die Kombination aus **{b['saptawara']['name']}** ({b['saptawara']['de']}, Neptu {b['saptawara']['neptu']}) "
        f"und dem Markttag **{b['pasaran']['name']}** ({b['pasaran']['direction']}, Neptu {b['pasaran']['neptu']}) ergibt **Neptu {b['neptu']}**.\n\n"
        f"### 2. Primbon-Jawa-Klassen\n"
        f"- **Pancasuda ({b['pancasuda']['name']}):** {b['pancasuda']['meaning']}\n"
        f"- **Rakam ({b['rakam']['name']}):** {b['rakam']['meaning']}\n\n"
        f"### 3. Selapan-Rhythmus ({t['date_iso']})\n"
        f"Der Stichtag ist **{t['label']}** (Neptu {t['neptu']}). Dein nächstes 35-Tage-*Selapan*-Jubiläum ist in **{jw['selapan']['days_until_next_selapan']} Tagen**."
    )
    prompt = (
        f"Deute dieses javanische Weton- & Primbon-Jawa-Profil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Weton: {b['label']} (Neptu {b['neptu']}) | Pasaran-Richtung: {b['pasaran']['direction']} ({b['pasaran']['element']})\n"
        f"Pancasuda: {b['pancasuda']['name']} – {b['pancasuda']['meaning']}\n"
        f"Rakam: {b['rakam']['name']} – {b['rakam']['meaning']}\n"
        f"Stichtag {t['date_iso']}: {t['label']} | Nächstes Selapan in {jw['selapan']['days_until_next_selapan']} Tagen\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Weton & Neptu-Energie, 2. Charakter nach Primbon Jawa, 3. Selapan-Rhythmus & günstige Tage."
    )
    return _call_near_ai(
        system_prompt="Du deutest javanisches Weton und Primbon Jawa respektvoll, warmherzig und alltagstauglich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_inca_anden_interpretation(inc_data: dict[str, Any]) -> dict[str, Any]:
    inc = inc_data.get("inca_anden", inc_data)
    fest = inc["festival"]
    dc = inc["dark_constellation"]
    am = inc["anden_month"]
    fallback = (
        f"### 1. Dein Sonnenfest im Andenkreis: {fest['name']}\n"
        f"Geboren im Anden-Monat **{am['name']}** ({am['meaning']}), im Wirkungsfeld von **{fest['name']}** ({fest['season']} · **{fest['world']}**): {fest['theme']}\n\n"
        f"### 2. Dein Dunkelwolken-Sternbild: {dc['symbol']} {dc['name']}\n"
        f"Verbunden mit der Andenwelt **{dc['world']}**: {dc['traits']}\n\n"
        f"### 3. Impuls des Chakana-Kreuzes\n"
        f"Das Prinzip *Ayni* (Geben und Nehmen) kann im Gespräch als Reflexionsachse zwischen Herkunft und Ausrichtung genutzt werden."
    )
    prompt = (
        f"Deute diese Inka-/Anden-Kosmologie auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Sonnenfest: {fest['name']} ({fest['season']}, {fest['world']}) – {fest['theme']}\n"
        f"Anden-Monat: {am['name']} ({am['meaning']})\n"
        f"Dunkelwolken-Sternbild: {dc['name']} ({dc['world']}) – {dc['traits']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Raymi-Sonnenkreis & Anden-Monat, 2. Botschaft deines Dunkelwolken-Tieres, 3. Chakana & Ayni im Alltag."
    )
    return _call_near_ai(
        system_prompt="Du deutest Inka- und Anden-Kosmologie (Chakana, Raymi, Dunkelwolken) respektvoll, naturverbunden und klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_australian_emu_interpretation(au_data: dict[str, Any]) -> dict[str, Any]:
    au = au_data.get("australian_emu", au_data)
    ph = au["current_phase"]
    fallback = (
        f"### 1. Phase am Himmels-Emu: {ph['symbol']} {ph['emu_phase']}\n"
        f"Verbunden mit der Noongar-Jahreszeit **{ph['noongar_season']}** ({ph['element']}): "
        f"{ph['nature_sign']}.\n\n"
        f"### 2. Lebensimpuls & Naturverbindung\n"
        f"{ph['theme']} *({au['cultural_note']})*"
    )
    prompt = (
        f"Deute dieses australische First-Nations-Profil (Emu in the Sky & Noongar-Jahreszeiten) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Phase: {ph['emu_phase']} | Noongar-Jahreszeit: {ph['noongar_season']} ({ph['element']})\n"
        f"Naturzeichen: {ph['nature_sign']} | Thema: {ph['theme']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Der Himmels-Emu & die Jahreszeit, 2. Innere Qualität & Naturbindung, 3. Impuls für den Alltag."
    )
    return _call_near_ai(
        system_prompt="Du deutest indigene australische Sternen- und Jahreszeitenkunde (Emu in the Sky, Noongar) respektvoll und bodenständig auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_native_wheel_interpretation(nw_data: dict[str, Any]) -> dict[str, Any]:
    nw = nw_data.get("native_wheel", nw_data)
    mt = nw["moon_totem"]
    op = nw["opposite_totem"]
    dr = nw["direction_info"]
    fallback = (
        f"### 1. Dein Mond-Totem im Medizinrad: {mt['symbol']} {mt['totem']}\n"
        f"Geboren im **{mt['moon_name']}** ({mt['direction']}, Klan **{mt['clan']}**, Element **{mt['element']}**, Mineral *{mt['mineral']}*, Pflanze *{mt['plant']}*): {mt['traits']}\n\n"
        f"### 2. Himmelsrichtung & Polaritäts-Totem\n"
        f"Die Richtung **{dr['name']}** schenkt *{dr['gift']}*. Dein ausgleichender Gegenpol im Jahreskreis ist **{op['symbol']} {op['totem']}**."
    )
    prompt = (
        f"Deute dieses nordamerikanische Medizinrad-Profil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Totem: {mt['totem']} ({mt['moon_name']}) | Richtung: {mt['direction']} | Klan: {mt['clan']} | Element: {mt['element']}\n"
        f"Eigenschaften: {mt['traits']} | Gabe der Richtung: {dr['gift']} | Gegenpol: {op['totem']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Dein Totemtier & Mond, 2. Klan, Element & Himmelsrichtung, 3. Balance mit dem Gegenpol {op['totem']}."
    )
    return _call_near_ai(
        system_prompt="Du deutest das nordamerikanische Medizinrad respektvoll, naturverbunden und lebensnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_babylonian_interpretation(bb_data: dict[str, Any]) -> dict[str, Any]:
    bb = bb_data.get("babylonian", bb_data)
    sc = bb["sun_constellation"]
    mc = bb["moon_constellation"]
    dd = bb["day_deity"]
    om = bb["lunar_omen"]
    fallback = (
        f"### 1. MUL.APIN – Pfad von Sonne & Mond (Babylonisch siderisch)\n"
        f"- **Sonne (Shamash):** im Sternbild **{sc['name']}** (*{sc['sumerian']}*, {sc['modern']}, Gottheit **{sc['deity']}**) – {sc['meaning']}\n"
        f"- **Mond (Sin):** im Sternbild **{mc['name']}** (*{mc['sumerian']}*, {mc['modern']}, Gottheit **{mc['deity']}**) – {mc['meaning']}\n\n"
        f"### 2. Mond-Omen & Tagesgottheit\n"
        f"Mondphase **{om['phase']}**: {om['omen']} Zugeordnete Wochentags-Gottheit im System: **{dd['symbol']} {dd['babylonian']}** ({dd['role']})."
    )
    prompt = (
        f"Deute dieses mesopotamisch-babylonische Horoskop (MUL.APIN & Enuma Anu Enlil) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Sonnen-Sternbild: {sc['name']} ({sc['sumerian']}, {sc['deity']}) – {sc['meaning']}\n"
        f"Mond-Sternbild: {mc['name']} ({mc['sumerian']}, {mc['deity']}) – {mc['meaning']}\n"
        f"Mond-Omen: {om['phase']} – {om['omen']}\n"
        f"Tagesgottheit: {dd['babylonian']} ({dd['role']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Sonne & Mond auf dem Pfad des Mondes, 2. Das Mond-Omen deiner Geburt, 3. Rat der Tagesgottheit {dd['babylonian']}."
    )
    return _call_near_ai(
        system_prompt="Du deutest historische mesopotamisch-babylonische MUL.APIN-Astrologie fundiert und verständlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_zoroastrian_interpretation(zr_data: dict[str, Any]) -> dict[str, Any]:
    zr = zr_data.get("zoroastrian", zr_data)
    rs = zr["royal_star"]
    if zr["is_gatha"]:
        g = zr["gatha"]
        core = (
            f"### 1. Geboren in den Heiligen Gatha-Tagen: {g['name']}\n"
            f"Dein zoroastrisches Datum ist **{zr['display']}** (Nowruz {zr['nowruz_date']}). {g['meaning']}.\n\n"
        )
    else:
        roz = zr["roz"]
        mah = zr["mah"]
        jashan_txt = f" — **Besonderer Namenstag (Jashan: {mah['jashan_name']})!**" if zr["is_jashan"] else ""
        core = (
            f"### 1. Dein zoroastrischer Kalender: {zr['display']}\n"
            f"- **Tages-Yazata (Roz {roz['day']} · {roz['name']}):** **{roz['yazata']}** — {roz['meaning']}{jashan_txt}\n"
            f"- **Monats-Yazata ({mah['name']}):** **{mah['yazata']}** — {mah['meaning']}\n\n"
        )
    fallback = core + f"### 2. Altpersischer Wächterstern (Haftorang)\nDein Quartal steht unter dem Stern **{rs['name']}** ({rs['direction']} · {rs['season']})."
    prompt = (
        f"Deute dieses altpersisch-zoroastrische Kalenderprofil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Datum: {zr['display']} | Nowruz: {zr['nowruz_date']} | Jashan/Festtag: {zr['is_jashan']}\n"
        f"Details: {zr['gatha']['meaning'] if zr['is_gatha'] else zr['roz']['yazata'] + ' / ' + zr['mah']['yazata']}\n"
        f"Wächterstern: {rs['name']} ({rs['direction']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Tages- & Monats-Yazata (bzw. Gatha-Tag), 2. Licht & Asha im Alltag, 3. Impuls deines Wächtersterns."
    )
    return _call_near_ai(
        system_prompt="Du deutest altpersisch-zoroastrische Kalenderkunde (Yazatas, Gathas, Haftorang) respektvoll und klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_nordic_runes_interpretation(nr_data: dict[str, Any]) -> dict[str, Any]:
    nr = nr_data.get("nordic_runes", nr_data)
    br = nr["birth_rune"]
    hr = nr.get("hour_rune")
    nf = nr["nearest_festival"]
    hr_txt = f"\n- **Stundenrune:** {hr['glyph']} **{hr['name']}** ({hr['aett']}) — {hr['meaning']}" if hr else ""
    fallback = (
        f"### 1. Geburtsrune: {br['glyph']} {br['name']} ({br['aett']})\n"
        f"Element **{br['element']}**, Gottheit **{br['deity']}**: {br['meaning']}{hr_txt}\n\n"
        f"### 2. Jahresfest im nordischen Kreis\n"
        f"Dein Geburtspunkt liegt nahe **{nf['name']}**: {nf['meaning']}."
    )
    prompt = (
        f"Deute dieses nordisch-germanische Runenprofil (24 Älteres Futhark) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Geburtsrune: {br['glyph']} {br['name']} ({br['aett']}, {br['element']}, {br['deity']}) – {br['meaning']}\n"
        f"Stundenrune: {hr['name'] if hr else 'keine Uhrzeit'} | Nahes Jahresfest: {nf['name']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kraft deiner Geburtsrune, 2. Aett & Gottheit, 3. Alltagsimpuls."
    )
    return _call_near_ai(
        system_prompt="Du deutest nordisch-germanische Runen (Älteres Futhark) bodenständig, respektvoll und klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_slavic_wheel_interpretation(sl_data: dict[str, Any]) -> dict[str, Any]:
    sl = sl_data.get("slavic_wheel", sl_data)
    sm = sl["slavic_month"]
    fe = sl["festival"]
    fallback = (
        f"### 1. Altslawischer Naturmonat: {sm['symbol']} {sm['slavic_name']}\n"
        f"*{sm['de']}* unter der Schutzgottheit **{sm['deity']}** ({sm['element']}): {sm['traits']}\n\n"
        f"### 2. Sonnenfest im Jahresrad: {fe['name']}\n"
        f"{fe['theme']}"
    )
    prompt = (
        f"Deute dieses altslawische Jahresrad-Profil auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Monat: {sm['slavic_name']} ({sm['de']}) | Gottheit: {sm['deity']} ({sm['element']}) – {sm['traits']}\n"
        f"Sonnenfest: {fe['name']} – {fe['theme']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Schutzgottheit & Naturmonat, 2. Energie des Sonnenfestes, 3. Verwurzelt im Alltag."
    )
    return _call_near_ai(
        system_prompt="Du deutest das altslawische Jahresrad kulturkundig, warmherzig und naturverbunden auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_transits_interpretation(tr_data: dict[str, Any]) -> dict[str, Any]:
    tr = tr_data.get("transits", tr_data)
    aspects = tr.get("cross_aspects", [])[:6]
    retros = tr.get("retrogrades", [])
    voc = tr.get("void_of_course_moon", {})
    timeline = tr.get("timeline", [])[:5]

    top_lines = "\n".join(
        f"- Transit {a['outer_symbol']} {a['outer_name']} {a['symbol']} {a['name']} Natal {a['inner_symbol']} {a['inner_name']} (Orbis {a['orb']}°, {a['motion']})"
        for a in aspects
    ) or "- Aktuell ruhige Transitlage ohne enge Hauptaspekte."
    retro_str = ", ".join(f"{r['name']} ({r['status']})" for r in retros) or "Keine Hauptplaneten rückläufig."
    voc_str = (
        f"Ja (Mond im Leerlauf im {voc.get('moon_sign')}, Wechsel in {voc.get('next_sign')} in {voc.get('hours_to_ingress')} h)"
        if voc.get("is_void_of_course")
        else f"Nein (nächster Mondaspekt aktiv, Zeichenwechsel in {voc.get('hours_to_ingress')} h)"
    )
    tl_lines = "\n".join(
        f"- {e['utc_iso'][:16]} UTC: {e['transit_name']} {e['aspect_symbol']} {e['natal_name']} ({e['aspect_name']})"
        for e in timeline
    ) or "- Keine weiteren exakten Hauptaspekte im Fenster."

    fallback = (
        f"### 1. Aktuelle Zeitqualität ({tr.get('transit_utc_iso', '')[:16]} UTC)\n"
        f"{top_lines}\n\n"
        f"### 2. Rückläufigkeiten & Mond-Leerlauf\n"
        f"**Rückläufig/Stationär:** {retro_str}\n\n**Void-of-Course-Mond:** {voc_str}\n\n"
        f"### 3. Nächste exakte Auslöser\n{tl_lines}"
    )
    prompt = (
        f"Deute diese professionelle Transit-Auswertung auf Deutsch (sachliche Berater-Meta-Ebene, system-erklärend & ohne Ereignisprognosen).\n\n"
        f"Stärkste aktuelle Transite:\n{top_lines}\n\n"
        f"Rückläufigkeiten: {retro_str}\nVoid-of-Course-Mond: {voc_str}\n"
        f"Nächste exakte Auslöser (30-Tage-Vorschau):\n{tl_lines}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Hauptthema der aktuellen Zeitqualität, "
        f"2. Chancen & Spannungsfelder (inkl. Rückläufigkeiten/VoC), 3. Konkreter Fokus für die nächsten Wochen."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener professioneller Astrologe und deutest Transite psychologisch fundiert, klar und handlungsorientiert auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_progressions_interpretation(pr_data: dict[str, Any]) -> dict[str, Any]:
    pr = pr_data.get("progressions", pr_data)
    sec = pr["secondary_progressions"]
    sa = pr["solar_arc"]
    sr = pr["solar_return"]
    lr = pr["lunar_return"]
    mp = sec["moon_phase"]

    prog_asps = "\n".join(
        f"- Prog. {a['outer_name']} {a['symbol']} Natal {a['inner_name']} (Orbis {a['orb']}°)"
        for a in sec.get("cross_aspects", [])[:5]
    ) or "- Keine engen sekundärprogressiven Hauptaspekte."
    sa_asps = "\n".join(
        f"- SA {a['outer_name']} {a['symbol']} Natal {a['inner_name']} (Orbis {a['orb']}°)"
        for a in sa.get("cross_aspects", [])[:5]
    ) or "- Keine engen Sonnenbogen-Direktionen aktiv."

    fallback = (
        f"### 1. Innerer Entwicklungszyklus (Alter {pr['age_years']:.1f} J.)\n"
        f"Progressive Mondphase: **{mp['phase_name']}** ({mp['elongation_deg']}°) — {mp['theme']}\n\n"
        f"### 2. Sekundärprogressionen & Sonnenbogen ({sa['arc_degrees']:.2f}°)\n"
        f"{prog_asps}\n\n{sa_asps}\n\n"
        f"### 3. Solar Return {sr['year']} & Lunar Return\n"
        f"**Solar Return ({sr['exact_utc_iso'][:16]} UTC, {sr['location_label']}):** AC {sr['angles']['AC']['formatted']} (im Natal-Haus {sr['sr_ac_in_natal_house']}), Sonne in SR-Haus {sr['sr_sun_house']}.\n"
        f"**Aktueller Lunar Return:** {lr['exact_utc_iso'][:16]} UTC, Mond in Haus {lr['lr_moon_house']}."
    )
    prompt = (
        f"Deute diese professionelle Prognose-Synthese aus Sekundärprogressionen, Sonnenbogen, Solar Return und Lunar Return auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Lebensalter: {pr['age_years']:.1f} Jahre | Progressive Mondphase: {mp['phase_name']} ({mp['theme']})\n"
        f"Sekundärprogressionen:\n{prog_asps}\n\n"
        f"Sonnenbogen ({sa['arc_degrees']:.2f}°):\n{sa_asps}\n\n"
        f"Solar Return {sr['year']} ({sr['location_label']}): AC {sr['angles']['AC']['formatted']} (Natal-Haus {sr['sr_ac_in_natal_house']}), MC {sr['angles']['MC']['formatted']}, Sonne in SR-Haus {sr['sr_sun_house']}.\n"
        f"Lunar Return: {lr['exact_utc_iso'][:16]} UTC (Mond in Haus {lr['lr_moon_house']}).\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Innere Reifungsphase (Progressionen & Mondphase), 2. Äußere Wendepunkte (Sonnenbogen), 3. Jahresthema (Solar & Lunar Return)."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Profi-Astrologe für Progressionen, Sonnenbogen-Direktionen und Solar-Return-Synthesen auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_synastry_interpretation(sy_data: dict[str, Any]) -> dict[str, Any]:
    sy = sy_data.get("synastry", sy_data)
    pa = sy["person_a"]
    pb = sy["person_b"]
    syn = sy["synastry"]
    comp = sy["composite"]
    dav = sy["davison"]

    top_asps = "\n".join(
        f"- {pb['name']} {a['outer_symbol']} {a['outer_name']} {a['symbol']} {a['name']} {pa['name']} {a['inner_symbol']} {a['inner_name']} (Orbis {a['orb']}°)"
        for a in syn.get("cross_aspects", [])[:8]
    ) or "- Keine engen Kreuzaspekte."
    dims_str = ", ".join(f"{d['label']}: {d['score']}/100" for d in syn.get("dimensions", []))

    fallback = (
        f"### 1. Synastrie: {pa['name']} & {pb['name']}\n"
        f"**Resonanz-Profil:** {dims_str}\n\n{top_asps}\n\n"
        f"### 2. Komposit-Horoskop (Das gemeinsame „Wir“)\n"
        f"Komposit-AC: **{comp['angles']['AC']['formatted']}**, Komposit-MC: **{comp['angles']['MC']['formatted']}**.\n\n"
        f"### 3. Davison-Beziehungschart ({dav['utc_iso'][:16]} UTC)\n"
        f"Davison-AC: **{dav['angles']['AC']['formatted']}**, Davison-MC: **{dav['angles']['MC']['formatted']}**."
    )
    prompt = (
        f"Deute diese Partnerschafts-Analyse (Synastrie, Komposit & Davison) für {pa['name']} ({pa['sun_sign']}-Sonne, {pa['moon_sign']}-Mond, {pa['ac_sign']}-AC) "
        f"und {pb['name']} ({pb['sun_sign']}-Sonne, {pb['moon_sign']}-Mond, {pb['ac_sign']}-AC) auf Deutsch.\n\n"
        f"Resonanz-Dimensionen: {dims_str}\n"
        f"Wichtigste Synastrie-Aspekte:\n{top_asps}\n\n"
        f"Komposit: AC {comp['angles']['AC']['formatted']}, MC {comp['angles']['MC']['formatted']}.\n"
        f"Davison ({dav['utc_iso'][:16]} UTC): AC {dav['angles']['AC']['formatted']}, MC {dav['angles']['MC']['formatted']}.\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Anziehung & Dynamik (Synastrie), 2. Gemeinsame Identität (Komposit & Davison), 3. Bewusste Wachstumschancen der Verbindung."
    )
    return _call_near_ai(
        system_prompt="Du deutest Beziehungsastrologie (Synastrie, Komposit, Davison) einfühlsam, differenziert und ohne Klischees auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_astrocartography_interpretation(acg_data: dict[str, Any]) -> dict[str, Any]:
    acg = acg_data.get("astrocartography", acg_data)
    focus = acg["focus_location"]
    nearby = acg.get("nearby_lines", [])[:6]
    parans = acg.get("parans", [])[:5]
    reloc = acg["relocation_comparison"]

    near_lines = "\n".join(
        f"- **{n['line_label']}** ({n['distance_km']} km / {n['distance_deg']}°, {n['intensity']}): {n['meaning']}"
        for n in nearby
    ) or "- Keine Hauptlinie im unmittelbaren 8°-Umkreis — dieser Ort wirkt ruhiger und ausgeglichener."
    paran_lines = "\n".join(
        f"- {p['label']} auf {abs(p['latitude']):.1f}° {p['hemisphere']}"
        for p in parans
    ) or "- Keine direkten Breitengrad-Parans im Nahbereich."

    fallback = (
        f"### 1. Orts-Signatur: {focus['name']} ({focus['latitude']}°, {focus['longitude']}°)\n"
        f"{near_lines}\n\n"
        f"### 2. Relokations-Achsen\n"
        f"Natal-AC/MC: {reloc['natal_ac']} / {reloc['natal_mc']} → Fokus-AC/MC: **{reloc['focus_ac']}** / **{reloc['focus_mc']}**.\n\n"
        f"### 3. Dominante Breitengrad-Parans\n{paran_lines}"
    )
    prompt = (
        f"Deute diese Astrokartographie- & Relokations-Auswertung für den Fokusort '{focus['name']}' "
        f"({focus['latitude']}°, {focus['longitude']}°) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Nächste Planetenlinien am Fokusort:\n{near_lines}\n\n"
        f"Achsen-Verschiebung: Natal AC {reloc['natal_ac']} / MC {reloc['natal_mc']} -> Fokus AC {reloc['focus_ac']} / MC {reloc['focus_mc']}.\n"
        f"Wichtigste Breitengrad-Parans:\n{paran_lines}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kraftlinien am Fokusort, 2. Wirkung der Relokation & Parans, 3. Praktische Empfehlung für Leben, Beruf & Reisen."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Astrokartographie- und Relokations-Experte und deutest Planetenlinien und Parans klar und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_electional_interpretation(el_data: dict[str, Any]) -> dict[str, Any]:
    el = el_data.get("electional", el_data)
    top = el.get("top_dates", [])[:3]
    top_lines = "\n".join(
        f"- **{c['local_date']} um {c['local_time']} Uhr** (Score {c['score']}/100): {c['moon_phase']}, Mond in {c['moon_sign']} — Plus: {', '.join(c['pros'][:3])}"
        for c in top
    ) or "- Keine Termine im Fenster."
    fallback = (
        f"### 1. Beste Termine für „{el['topic_label']}“\n"
        f"{top_lines}\n\n"
        f"### 2. Elektioneller Fokus\n"
        f"{el['topic_description']}\n\n"
        f"### 3. Praktische Empfehlung\n"
        f"Wähle nach Möglichkeit das Zeitfenster mit dem höchsten Score und vermeide Void-of-Course-Phasen für verbindliche Unterschriften oder Starts."
    )
    prompt = (
        f"Deute diese elektionelle Terminsuche für das Thema „{el['topic_label']}“ ({el['window_days']} Tage ab {el['start_date_iso']}) auf Deutsch.\n\n"
        f"Top-Kandidaten:\n{top_lines}\n\n"
        f"Kriterien: {el['topic_description']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Bewertung des Top-Termins, 2. Stärken & Stolpersteine im Zeitfenster, 3. Konkreter Praxishinweis."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener elektioneller Astrologe und berätst praxisnah, klar und nüchtern bei der Terminwahl auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_draconic_helio_interpretation(dh_data: dict[str, Any]) -> dict[str, Any]:
    dh = dh_data.get("draconic_helio", dh_data)
    dr = dh["draconic"]
    he = dh["heliocentric"]
    dr_sun = next((p for p in dr["planets"] if p["key"] == "sun"), {})
    dr_moon = next((p for p in dr["planets"] if p["key"] == "moon"), {})
    earth = next((p for p in he["planets"] if p["key"] == "earth"), {})
    cross = "\n".join(
        f"- Drakonisch {a['outer_name']} {a['symbol']} Tropisch {a['inner_name']} (Orbis {a['orb']}°)"
        for a in dr.get("draconic_to_tropical_aspects", [])[:5]
    ) or "- Eigenständiges inneres Profil ohne enge drakonisch-tropische Überlagerung."

    fallback = (
        f"### 1. Drakonisches Seelen-Horoskop (Nordknoten = 0° Widder)\n"
        f"Drakonische Sonne: **{dr_sun.get('formatted', '')}**, Drakonischer Mond: **{dr_moon.get('formatted', '')}**, Drakonischer AC: **{dr['angles']['AC']['formatted']}**.\n\n"
        f"### 2. Seelen-Kern trifft Alltags-Ich\n{cross}\n\n"
        f"### 3. Heliozentrische Perspektive\n"
        f"In der heliozentrischen Perspektive steht die **Erde** auf **{earth.get('formatted', '')}** als Gegenpol zur geozentrischen Sonnenposition."
    )
    prompt = (
        f"Deute diese Kombination aus Drakonischer Astrologie und Heliozentrischem Horoskop auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Drakonisch: Sonne {dr_sun.get('formatted', '')}, Mond {dr_moon.get('formatted', '')}, AC {dr['angles']['AC']['formatted']}, Elemente {dr['elements']}.\n"
        f"Drakonisch-zu-Tropisch-Brücken:\n{cross}\n\n"
        f"Heliozentrisch: Erde auf {earth.get('formatted', '')}, Elemente {he['elements']}.\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Drakonischer Seelenauftrag, 2. Spannung/Brücke zwischen Drakonisch & Tropisch, 3. Heliozentrische Aufgabe der Erde."
    )
    return _call_near_ai(
        system_prompt="Du deutest drakonische und heliozentrische Horoskope tiefgründig, geerdet und verständlich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_harmonics_sabian_interpretation(hs_data: dict[str, Any]) -> dict[str, Any]:
    hs = hs_data.get("harmonics_sabian", hs_data)
    dom = hs.get("dominant_harmonics", [])[:3]
    dom_str = ", ".join(f"{d['code']} ({d['title']}, Score {d['score']})" for d in dom)
    sabs = {s["factor_key"]: s for s in hs.get("sabian_symbols", [])}
    sun_s = sabs.get("sun", {}).get("sabian", {})
    moon_s = sabs.get("moon", {}).get("sabian", {})
    ac_s = sabs.get("ac", {}).get("sabian", {})

    fallback = (
        f"### 1. Dominante Harmonische (John Addey): {dom_str}\n"
        f"Gewählte Schwingung **{hs['selected_code']}**: {hs['selected_description']}\n\n"
        f"### 2. Sabische Schlüsselbilder\n"
        f"- **Sonne ({sun_s.get('label', '')}):** *{sun_s.get('title', '')}* — {sun_s.get('theme', '')}\n"
        f"- **Mond ({moon_s.get('label', '')}):** *{moon_s.get('title', '')}* — {moon_s.get('theme', '')}\n"
        f"- **AC ({ac_s.get('label', '')}):** *{ac_s.get('title', '')}* — {ac_s.get('theme', '')}"
    )
    prompt = (
        f"Deute diese Kombination aus Harmonischer Astrologie (Addey) und Sabischen Symbolen auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Stärkste Harmonische: {dom_str}\n"
        f"Fokus-Harmonik {hs['selected_code']}: {hs['selected_description']} | Konjunktionen in {hs['selected_code']}: {len(hs.get('harmonic_conjunctions', []))}\n"
        f"Sabisches Sonnenbild ({sun_s.get('label', '')}): {sun_s.get('title', '')} — {sun_s.get('theme', '')}\n"
        f"Sabisches Mondbild ({moon_s.get('label', '')}): {moon_s.get('title', '')} — {moon_s.get('theme', '')}\n"
        f"Sabisches AC-Bild ({ac_s.get('label', '')}): {ac_s.get('title', '')} — {ac_s.get('theme', '')}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Dominante harmonische Begabungen, 2. Aussage der gewählten {hs['selected_code']}, 3. Poetische Synthese der Sabischen Bilder."
    )
    return _call_near_ai(
        system_prompt="Du bist Experte für Harmonische Astrologie nach John Addey und Sabische Symbole nach Dane Rudhyar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_medical_declinations_interpretation(md_data: dict[str, Any]) -> dict[str, Any]:
    md = md_data.get("medical_declinations", md_data)
    oob = md.get("oob_planets", [])
    temp = md["temperaments"]
    stars = md.get("behenian_conjunctions", [])[:4]
    asts = md.get("asteroids", [])

    oob_str = ", ".join(f"{o['name']} ({o['decl_deg']}°)" for o in oob) or "Keine Planeten Out-of-Bounds."
    star_str = "\n".join(
        f"- **{s['star_name']}** ({s['planet_nature']}) bei {s['natal_name']} (Orbis {s['orb']}°): {s['archetype']}"
        for s in stars
    ) or "- Keine engen Behenischen Fixstern-Konjunktionen (≤ 1,5°)."
    ast_str = ", ".join(f"{a['name']} in {a['sign']} (H{a['interpretation_house']})" for a in asts[:4])

    fallback = (
        f"### 1. Deklinationen & Out-of-Bounds (Schiefe {md['true_obliquity_deg']}°)\n"
        f"**Out-of-Bounds:** {oob_str}\n\n"
        f"### 2. Historische Temperamentenlehre: {temp['dominant']} / {temp['secondary']}\n"
        f"*{temp['disclaimer']}*\n\n"
        f"### 3. Haupt-Asteroiden & Behenische Fixsterne\n"
        f"**Asteroiden:** {ast_str}\n\n{star_str}"
    )
    prompt = (
        f"Deute diese Auswertung aus Deklinationen (OOB), historischer Temperamentenlehre (ohne Heilversprechen!), "
        f"Asteroiden (Ceres/Pallas/Juno/Vesta/Chiron) und Behenischen Fixsternen auf Deutsch.\n\n"
        f"Out-of-Bounds-Planeten: {oob_str} | Parallelen/Kontraparallelen: {len(md.get('parallels', []))}\n"
        f"Dominantes Temperament: {temp['dominant']} (Sekundär: {temp['secondary']})\n"
        f"Asteroiden: {ast_str}\n"
        f"Behenische Fixstern-Treffer:\n{star_str}\n\n"
        f"Wichtig: Bei der Temperamentenlehre strikt kulturhistorisch formulieren und keine medizinischen Diagnosen stellen.\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kraft der Deklinationen & OOB, 2. Konstitution & Ausgleich der 4 Temperamente, 3. Asteroiden- & Fixstern-Signatur."
    )
    return _call_near_ai(
        system_prompt="Du deutest Deklinationen, Asteroiden, Behenische Fixsterne und kulturhistorische Humoral-Astrologie präzise, verantwortungsbewusst und ohne medizinische Ratschläge auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_gene_keys_interpretation(gk_data: dict[str, Any]) -> dict[str, Any]:
    gk = gk_data.get("gene_keys", gk_data)
    pg = gk["prime_gifts"]
    s_by = gk["spheres_by_id"]
    lines = "\n".join(
        f"- **{s['title']} ({s['label']}):** Schatten *{s['shadow']}* → Gabe **{s['gift']}** → Siddhi *{s['siddhi']}*"
        for s in pg
    )
    fallback = (
        f"### 1. Die 4 Ur-Gaben (Aktivierungssequenz)\n{lines}\n\n"
        f"### 2. Venus- & Herzenssequenz\n"
        f"Anziehung **{s_by['attraction']['label']}** ({s_by['attraction']['gift']}), Kern/Berufung **{s_by['core']['label']}** ({s_by['core']['gift']}).\n\n"
        f"### 3. Perlensequenz & Wohlstand\n"
        f"Kultur **{s_by['culture']['label']}** ({s_by['culture']['gift']}) → Perle **{s_by['pearl']['label']}** ({s_by['pearl']['gift']})."
    )
    prompt = (
        f"Deute dieses Hologenetische Profil (Gene Keys) einfühlsam, klar und praxisnah auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Aktivierungssequenz:\n{lines}\n"
        f"Venus: Anziehung {s_by['attraction']['label']} ({s_by['attraction']['shadow']}→{s_by['attraction']['gift']}), IQ {s_by['iq']['label']}, EQ {s_by['eq']['label']}, SQ {s_by['sq']['label']}, Kern {s_by['core']['label']} ({s_by['core']['gift']}).\n"
        f"Perle: Kultur {s_by['culture']['label']} ({s_by['culture']['gift']}), Perle {s_by['pearl']['label']} ({s_by['pearl']['shadow']}→{s_by['pearl']['gift']}→{s_by['pearl']['siddhi']}).\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Lebenswerk & Evolution, 2. Herzensöffnung (Venussequenz), 3. Berufung & Wohlstand (Perlensequenz)."
    )
    return _call_near_ai(
        system_prompt="Du deutest Gene Keys (Schatten → Gabe → Siddhi) warmherzig, tiefgründig und alltagstauglich auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_destiny_matrix_interpretation(dm_data: dict[str, Any]) -> dict[str, Any]:
    dm = dm_data.get("destiny_matrix", dm_data)
    cards = {c["slot"]: c for c in dm["key_cards"]}
    tail = dm["karmic_tail"]
    purp = dm["purposes"]

    fallback = (
        f"### 1. Kern-Arkana der Matrix ({dm['date_iso']})\n"
        f"- **Visitenkarte (A):** {cards['A']['number']} · {cards['A']['name']} — {cards['A']['plus']}\n"
        f"- **Komfortzone / Seele (E):** {cards['E']['number']} · {cards['E']['name']} — {cards['E']['plus']}\n\n"
        f"### 2. Karmaschwanz ({tail['code']} · {tail['name']})\n"
        f"{tail['theme']}\n\n"
        f"### 3. Geld- & Liebeslinie\n"
        f"**Geld-Schlüssel ({cards['money_mid']['number']} {cards['money_mid']['name']}):** {cards['money_mid']['money']}\n"
        f"**Liebes-Schlüssel ({cards['love_mid']['number']} {cards['love_mid']['name']}):** {cards['love_mid']['love']}"
    )
    prompt = (
        f"Deute diese Destiny Matrix (22 Große Arkana nach Natalia Ladini) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Porträt A: {cards['A']['number']} {cards['A']['name']} | Spiritualität B: {cards['B']['number']} {cards['B']['name']} | "
        f"Komfortzone E: {cards['E']['number']} {cards['E']['name']} | Materie C: {cards['C']['number']} {cards['C']['name']}\n"
        f"Karmaschwanz: {tail['code']} ({tail['name']}): {tail['theme']}\n"
        f"Geldlinie: {dm['money_channel']['sequence']} ({cards['money_mid']['name']}) | Liebeslinie: {dm['love_channel']['sequence']} ({cards['love_mid']['name']})\n"
        f"Lebensbestimmungen: Persönlich {purp['personal']['result']}, Sozial {purp['social']['result']}, Spirituell {purp['spiritual']['result']}.\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Seelenkern & Talente (Plus/Minus-Balance), 2. Karmaschwanz transformieren, 3. Geld-, Liebeslinie & Lebensbestimmung."
    )
    return _call_near_ai(
        system_prompt="Du deutest die Destiny Matrix (22 Große Arkana) klar, ermutigend und alltagsnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_numerology_interpretation(nu_data: dict[str, Any]) -> dict[str, Any]:
    nu = nu_data.get("numerology", nu_data)
    lp = nu["life_path"]
    py = nu["personal_year"]
    na = nu.get("name_analysis")
    name_txt = (
        f"**Ausdruck/Schicksal:** {na['expression']['value']} ({na['expression']['title']}) · "
        f"**Chaldäisch:** {na['chaldean']['compound']} → {na['chaldean']['reduced']} ({na['chaldean']['compound_meaning']})"
        if na
        else "Kein Name angegeben — optional den vollständigen Geburtsnamen ergänzen, um Ausdrucks-, Seelen-, Chaldäische & Gematria-Zahlen zu berechnen."
    )
    fallback = (
        f"### 1. Lebenszahl {lp['value']}: {lp['title']}\n"
        f"{lp['description']} ({lp['components']})\n\n"
        f"### 2. Namensschwingung & Chaldäische Analyse\n{name_txt}\n\n"
        f"### 3. Persönliches Jahr {py['year']} (Zahl {py['number']})\n{py['theme']}"
    )
    pinnacles_str = ", ".join(
        f"Gipfel {p['index']} ({p['age_span']}): {p['pinnacle_number']}"
        for p in nu["pinnacles"]
    )
    prompt = (
        f"Deute dieses Numerologie-Profil (Pythagoräisch, Chaldäisch & Gematria) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Lebenszahl: {lp['value']} ({lp['title']}, {lp['keywords']}, Kette: {lp['chain']})\n"
        f"Persönliches Jahr {py['year']}: {py['number']} ({py['theme']})\n"
        f"Namensanalyse: {name_txt}\n"
        f"Pinnacles: {pinnacles_str}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kernkraft deiner Lebenszahl, 2. Namensschwingung & Lebensgipfel, 3. Konkreter Fokus für dein Persönliches Jahr {py['year']}."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Numerologe (Pythagoräisch, Chaldäisch & Gematria) und deutest klar, strukturiert und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_cards_of_destiny_interpretation(cd_data: dict[str, Any]) -> dict[str, Any]:
    cd = cd_data.get("cards_of_destiny", cd_data)
    bc = cd["birth_card"]
    prc = cd["planetary_ruling_card"]
    k1 = cd["first_karma_card"]
    k2 = cd["second_karma_card"]
    active_p = next((p for p in cd["yearly_periods"] if p["is_active_today"]), cd["yearly_periods"][0])

    fallback = (
        f"### 1. Geburtskarte: {bc['code']} ({bc['name']}) — {bc['title']}\n"
        f"{bc['traits']} *(Status: {cd['card_status']})*\n\n"
        f"### 2. Planeten-Herrscherkarte & Karma-Brücken\n"
        f"**PRC ({cd['zodiac_sign']} / {cd['zodiac_ruler']}):** {prc['code']} {prc['name']} — {prc['title']}\n"
        f"**Karma-Karten:** 1. Karma {k1['code']} ({k1['name']}) · 2. Karma {k2['code']} ({k2['name']})\n\n"
        f"### 3. Jahreszyklus {cd['target_year']} (52-Tage-Perioden)\n"
        f"Fokus-Periode **{active_p['name']}** ({active_p['start_date']}–{active_p['end_date']}): **{active_p['card']['code']} {active_p['card']['name']}** — {active_p['card']['title']}."
    )
    prompt = (
        f"Deute dieses Cards-of-Destiny-Profil (52 Schicksalskarten · Magi-System) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Geburtskarte: {bc['code']} {bc['name']} ({bc['title']}) | Status: {cd['card_status']}\n"
        f"Planetary Ruling Card ({cd['zodiac_sign']}): {prc['code']} {prc['name']} ({prc['title']})\n"
        f"Karma-Karten: {k1['code']} ({k1['name']}) & {k2['code']} ({k2['name']})\n"
        f"Langfrist-Karte {cd['target_year']}: {cd['long_range_card']['code']} {cd['long_range_card']['name']}\n"
        f"Aktive 52-Tage-Periode: {active_p['name']} ({active_p['start_date']}–{active_p['end_date']}): {active_p['card']['code']} {active_p['card']['name']}.\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Wesen deiner Geburts- & Herrscherkarte, 2. Karma-Dynamik & Lebenspfad, 3. Fokus der aktuellen 52-Tage-Periode."
    )
    return _call_near_ai(
        system_prompt="Du deutest Cards of Destiny (Magi-System / Cardology) präzise, charmant und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_shem_angels_interpretation(sh_data: dict[str, Any]) -> dict[str, Any]:
    sh = sh_data.get("shem_angels", sh_data)
    g = sh["guardian_angel"]
    h = sh["heart_angel"]
    i = sh.get("intellect_angel")
    i_txt = (
        f"**Geistesengel (#{i['number']} {i['name']} · {i['hebrew']}):** {i['quality']} ({i['time_window']})"
        if i
        else "Optional Geburtsuhrzeit ergänzen, um zusätzlich das 20-Minuten-Fenster (Geistesengel) im System zu bestimmen."
    )
    fallback = (
        f"### 1. Schutzengel (Körper / 5°-Sonnengrad): #{g['number']} {g['name']} ({g['hebrew']})\n"
        f"Chor der **{g['choir_name']}** ({g['sephira']} · Erzengel {g['archangel']}): {g['quality']}. *Ausgleich:* {g['balance']}\n\n"
        f"### 2. Herzensengel (72-Tage-Zyklus): #{h['number']} {h['name']} ({h['hebrew']})\n"
        f"{h['quality']} ({h['psalm']})\n\n"
        f"### 3. Geistesengel (20-Minuten-Fenster)\n{i_txt}"
    )
    prompt = (
        f"Deute diese kabbalistische Trias der 72 Engel (Shem HaMephorash) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Schutzengel (Sonne {sh['sun_formatted']}): #{g['number']} {g['name']} ({g['hebrew']}, Chor {g['choir_name']}, Erzengel {g['archangel']}) — {g['quality']}\n"
        f"Herzensengel: #{h['number']} {h['name']} ({h['hebrew']}, Chor {h['choir_name']}) — {h['quality']}\n"
        f"Geistesengel: {i_txt}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Schutzengel & Engelchor, 2. Herzens- & Geistesengel im Zusammenspiel, 3. Praktische Impulse für den Alltag."
    )
    return _call_near_ai(
        system_prompt="Du deutest die 72 Engel der Kabbala (Shem HaMephorash) kulturkundig, respektvoll, klar und inspirierend auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_dreamspell_interpretation(dr_data: dict[str, Any]) -> dict[str, Any]:
    dr = dr_data.get("dreamspell", dr_data)
    sig = dr["signature"]
    ora = dr["oracle"]
    ws = dr["wavespell"]
    cs = dr["castle"]

    fallback = (
        f"### 1. Galaktische Signatur: {sig['full_title']}\n"
        f"**Kraft:** {sig['seal_power']} · **Aktion:** {sig['seal_action']} · **Essenz:** {sig['seal_essence']} "
        f"| **Ton {sig['tone_number']} ({sig['tone_name']}):** {sig['tone_power']} / {sig['tone_essence']}.\n\n"
        f"### 2. 5er-Orakel & Welle\n"
        f"Führung: **{ora['guide']['seal_name']}** · Analog: **{ora['analog']['seal_name']}** · Antipode: **{ora['antipode']['seal_name']}** · Okkult: **{ora['occult']['seal_name']}**.\n"
        f"Welle #{ws['number']} (**{ws['leader_seal']}**) im **{cs['name']}**.\n\n"
        f"### 3. 13-Monde-Synchronometer\n"
        f"{dr['moon_date']['label']} · Plasma: **{dr['moon_date']['plasma']}**."
    )
    prompt = (
        f"Deute diese Dreamspell / 13-Monde-Signatur (José Argüelles) auf Deutsch (sachliche Berater-Meta-Ebene, hypothesenbasiert & ohne Vorhersagen).\n\n"
        f"Signatur: {sig['full_title']} (Farbe {sig['color']}, Kraft {sig['seal_power']}, Essenz {sig['seal_essence']}, GAP-Portal: {dr['is_gap_portal']})\n"
        f"5er-Orakel: Führung {ora['guide']['seal_name']}, Analog {ora['analog']['seal_name']}, Antipode {ora['antipode']['seal_name']}, Okkult {ora['occult']['seal_name']}\n"
        f"Welle #{ws['number']}: {ws['leader_seal']} | Schloss: {cs['name']} ({cs['theme']}) | 13-Monde: {dr['moon_date']['label']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kern deiner Galaktischen Signatur, 2. Das 5er-Orakel (Stärken & Herausforderung), 3. Welle, Schloss & gelebte Synchronizität."
    )
    return _call_near_ai(
        system_prompt="Du deutest das Dreamspell 13-Monde-Synchronometer poetisch, klar und alltagsnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )
