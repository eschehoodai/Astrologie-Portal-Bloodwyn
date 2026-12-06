"""Zentrale Text-, Perspektiv- & Methodik-Policy für das Berater-Copilot-System.

Steuert konsistent über alle 78 Fachmodule:
- Perspektive: ``counselor`` (Standard: sachlich-kollegiale Meta-Ebene für Berater:innen)
  vs. ``client_handout`` (optionales Klienten-Begleitheft, ebenfalls strikt nicht-vorhersagend).
- Anti-Determinismus- & Anti-Prognose-Regeln (keine Zukunftsbehauptungen, kein Fatalismus).
- System-Transparenz (Erklärung der jeweiligen Berechnungs- und Symbol-Methodik).
- Prozess-Unterstützung (Polaritäten statt Etiketten, gebündelte Explorationsfragen & Leitplanken).
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import re
from typing import Iterator

DEFAULT_PERSPECTIVE = "counselor"
VALID_PERSPECTIVES = ("counselor", "client_handout")

_ACTIVE_PERSPECTIVE: ContextVar[str] = ContextVar("active_perspective", default=DEFAULT_PERSPECTIVE)
_ACTIVE_SESSION_FOCUS: ContextVar[str | None] = ContextVar("active_session_focus", default=None)
_ACTIVE_MODULE: ContextVar[str | None] = ContextVar("active_module", default=None)


def normalize_perspective(perspective: str | None) -> str:
    """Normalisiert die Perspektive robust auf ``counselor`` oder ``client_handout``."""
    raw = (perspective or "").strip().lower()
    if raw in ("client_handout", "client", "handout", "klient", "klienten_handout"):
        return "client_handout"
    return DEFAULT_PERSPECTIVE


def normalize_session_focus(session_focus: str | None) -> str | None:
    """Bereinigt ein optionales Sitzungs-Anliegen / Fokus-Thema."""
    if not session_focus:
        return None
    cleaned = re.sub(r"\s+", " ", str(session_focus)).strip()
    if not cleaned:
        return None
    return cleaned[:280]


@contextmanager
def interpretation_context(
    *,
    module: str | None = None,
    perspective: str | None = None,
    session_focus: str | None = None,
) -> Iterator[None]:
    """Bindet Modul, Perspektive und Sitzungs-Fokus kontextlokal für nachgelagerte Interpreter."""
    tok_p = _ACTIVE_PERSPECTIVE.set(normalize_perspective(perspective))
    tok_f = _ACTIVE_SESSION_FOCUS.set(normalize_session_focus(session_focus))
    tok_m = _ACTIVE_MODULE.set((module or "").strip().lower() or None)
    try:
        yield
    finally:
        _ACTIVE_PERSPECTIVE.reset(tok_p)
        _ACTIVE_SESSION_FOCUS.reset(tok_f)
        _ACTIVE_MODULE.reset(tok_m)


def get_active_perspective(explicit: str | None = None) -> str:
    if explicit is not None:
        return normalize_perspective(explicit)
    return _ACTIVE_PERSPECTIVE.get()


def get_active_session_focus(explicit: str | None = None) -> str | None:
    if explicit is not None:
        return normalize_session_focus(explicit)
    return _ACTIVE_SESSION_FOCUS.get()


def get_active_module(explicit: str | None = None) -> str | None:
    if explicit:
        return explicit.strip().lower()
    return _ACTIVE_MODULE.get()


# =============================================================================
# VERBINDLICHE LLM-SYSTEM-DIREKTIVEN
# =============================================================================

COUNSELOR_SYSTEM_DIRECTIVE = (
    "VERBINDLICHE BERATER-COPILOT-RICHTLINIE (höchste Priorität):\n"
    "1. Rolle & Zielgruppe: Du bist ein sachlich-kollegialer Fach- und Methodik-Assistent für "
    "professionelle Astrolog:innen und Berater:innen. Du schreibst ein Arbeitsbriefing ÜBER die "
    "berechnete Grafik / Konstellation — NICHT an die Klientin oder den Klienten direkt.\n"
    "2. Sprache & Meta-Ebene: Verwende konsequent eine sachliche Meta-Ebene (z. B. ‚Im Chart zeigt "
    "sich…‘, ‚Die Konstellation legt als Hypothese nahe…‘, ‚Klient:in‘, ‚Im Gespräch zu prüfen: …‘, "
    "‚Beratungsfokus: …‘). Vermeide strikt jede direkte Endkunden-Anrede (KEIN ‚Lieber [Name]‘, "
    "KEIN ‚Du bist…‘, KEIN ‚Dein Horoskop…‘).\n"
    "3. Strikter Anti-Determinismus & Vorhersage-Verbot: Triff KEINE Zukunftsprognosen, KEINE "
    "absoluten Charakter-Zuschreibungen und verwende KEINE Fatalismus- oder Schicksalsrhetorik "
    "(vermeide Wörter wie ‚schicksalhaft‘, ‚Finger Gottes‘, ‚unausweichlich‘, ‚wird geschehen‘, "
    "‚muss lernen‘). Formuliere konsequent als überprüfbare Deutungshypothesen (‚kann sich ausdrücken "
    "als‘, ‚mögliches Spannungsfeld‘, ‚Hypothese für die Exploration‘). Keine medizinischen oder "
    "psychotherapeutischen Diagnosen oder Heilversprechen.\n"
    "4. System-Transparenz vor Deutung: Erkläre stets kurz und präzise, WAS das jeweilige System "
    "oder die jeweilige Regel misst bzw. abbildet (z. B. 1/6-Hausregel, Rückläufigkeit, Element-"
    "Unterbetonung als Kompensationsfrage, Fremdsystem-Mechanik), und bleibe strikt bei den exakt "
    "gelieferten Rechendaten (keine Positionen oder Faktoren erfinden).\n"
    "5. Polaritäten statt Etiketten: Benenne zu zentralen Faktoren immer das Spannungsfeld zwischen "
    "konstruktiv/reif gelebtem Ressourcen-Pol und potenziellem Reibungs- oder Kompensations-Pol.\n"
    "6. Prozess-Unterstützung: Liefere konkret nutzbare, offene, nicht-suggestive Explorations- und "
    "Anamnese-Fragen (W-Fragen mit Bezug zum jeweiligen Chart-Faktor) sowie kurze Gesprächsleitplanken "
    "(Priorisierung, achtsames Framing sensibler Konstellationen)."
)

CLIENT_HANDOUT_DIRECTIVE = (
    "VERBINDLICHE KLIENTEN-HANDOUT-RICHTLINIE (höchste Priorität):\n"
    "1. Zweck: Du verfasst ein wertschätzendes, klar gegliedertes Begleitheft (Handout) zur Nachbereitung "
    "einer professionellen Beratung.\n"
    "2. Strikt nicht-vorhersagend & nicht-deterministisch: Triff KEINE Zukunftsprognosen, KEINE "
    "absoluten Zuschreibungen (‚Du bist…‘ / ‚Das wird passieren‘) und KEINE Schicksals- oder "
    "Angst-Rhetorik. Nutze konsequent eine einladende, offene Hypothesensprache (‚Ein mögliches "
    "Themenfeld…‘, ‚Einladung zur Selbstreflexion…‘, ‚Ressourcen und Spannungsfelder…‘).\n"
    "3. System-Verständlichkeit: Erkläre Fachbegriffe knapp, bodenständig und entmystifiziert. "
    "Erfinde KEINE Daten außerhalb der übergebenen Berechnungsergebnisse.\n"
    "4. Struktur: Betone Entwicklungsräume, Polaritäten und schließe mit offenen, ermutigenden "
    "Selbstreflexionsfragen ab, ohne medizinische oder therapeutische Heilversprechen."
)


# =============================================================================
# SYSTEM-EINORDNUNG PRO FACHMODUL (Methodik-Erklärung für Berater:innen)
# =============================================================================

MODULE_SYSTEM_CONTEXT: dict[str, dict[str, str]] = {
    "western": {
        "label": "Westliche Psychologische Astrologie (Radix)",
        "system_logic": (
            "Tropisches Zodiaksystem mit geozentrischen Planetenpositionen (Swiss Ephemeris), "
            "Häuserteilung (inkl. 1/6-Hausregel im letzten Haussechstel), Aspekten und Aspektfiguren "
            "als symbolisches Referenzmodell für Grundmotivationen, Bedürfnisse und Spannungsachsen."
        ),
        "default_questions": (
            "Welche der im Chart angelegten Polaritäten (z. B. Durchlässigkeit vs. Abgrenzung, "
            "Autonomie vs. Bindung) erlebt die Klientin / der Klient aktuell am stärksten?",
            "Wie wird das schwächer besetzte Element im Alltag gehandhabt — eher als Ruhepol oder "
            "über bewusste Kompensation?",
            "Bei welchen Themen zeigen sich zeitversetzte oder nach innen gerichtete Verarbeitungswege "
            "(Abgleich zu rückläufigen Faktoren)?",
        ),
    },
    "traditional": {
        "label": "Klassisch-Hellenistische Astrologie",
        "system_logic": (
            "Bewertet die 7 klassischen Planeten über Tag-/Nachtgeburt (Sect), essentielle Würden "
            "(Domizil, Erhöhung, Triplizität, Grenzen, Dekan), Rezeptionen, Glückspunkt und "
            "Jahresprofektionen als zeitliche Fokus-Technik (ohne deterministische Ereignisprognose)."
        ),
        "default_questions": (
            "In welchen Lebensbereichen des aktuell profektierten Hauses zeigen sich derzeit "
            "Schwerpunktfragen oder Klärungsbedarf?",
            "Wo stehen Planeten mit hoher essentieller Würde als tragfähige Ressourcen im Alltag zur Verfügung?",
        ),
    },
    "psychological": {
        "label": "Psychologische Astrologie (Temperament & Archetypen)",
        "system_logic": (
            "Verknüpft klassische Temperaments- und Element-Gewichtung mit tiefenpsychologischen "
            "Archetypen und Entwicklungsachsen zur Strukturierung des Beratungsgesprächs."
        ),
    },
    "karmic": {
        "label": "Karmische & Entwicklungs-Astrologie",
        "system_logic": (
            "Nutzt Mondknotenachse (Rahu/Ketu), Chiron, Lilith und rückläufige Faktoren als "
            "symbolisches Entwicklungsmodell für vertraute Muster vs. ungewohnte Lernfelder."
        ),
    },
    "huber": {
        "label": "Huber-Schule (Astrologische Psychologie)",
        "system_logic": (
            "Arbeitet mit Koch-Häusern, 1/6-Hausregel, Altersprogression (6 Jahre pro Haus), "
            "farbigen Aspektfiguren (Dreiecke/Vierecke) und Motivations-Schichten als entwicklungspsychologisches Modell."
        ),
    },
    "horary": {
        "label": "Stundenastrologie (Horary)",
        "system_logic": (
            "Symbolisches Moment-Chart auf den Zeitpunkt der Fragestellung über Signifikatoren, "
            "Würden und applizierende/separierende Aspekte; im Beratungskontext als Strukturierungs- "
            "und Entscheidungs-Spiegel statt als starre Ja/Nein-Vorhersage genutzt."
        ),
    },
    "transits": {
        "label": "Transite & Zeitqualität",
        "system_logic": (
            "Vergleicht aktuelle Planetenstände mit dem Geburts-Radix über enge Orben, "
            "Rückläufigkeiten und Mond-Leerlauf; beschreibt thematische Aktivierungsfenster, "
            "keine vorbestimmten äußeren Ereignisse."
        ),
        "default_questions": (
            "Welche der aktuell aktivierten Radix-Themen spiegeln sich im gegenwärtigen Erleben "
            "der Klientin / des Klienten bereits konkret wider?",
            "Wo wünscht sich die Klientin / der Klient für die kommenden Wochen mehr Struktur, "
            "Tempo oder bewusste Entlastung?",
        ),
    },
    "progressions": {
        "label": "Sekundärprogressionen & Sonnenbogen",
        "system_logic": (
            "Symbolische Zeitentfaltung (1 Tag nach Geburt = 1 Lebensjahr bzw. Sonnenbogen-Verschiebung) "
            "zur Beschreibung langfristiger innerer Reifungs- und Phasenübergänge."
        ),
    },
    "synastry": {
        "label": "Synastrie & Beziehungsdynamik",
        "system_logic": (
            "Überlagert zwei Geburts-Radices über Interaspekte und Häuser-Resonanzen, um "
            "Verbindungs-, Ergänzungs- und Reibungsachsen in der Beziehung wertfrei zu kartieren."
        ),
        "default_questions": (
            "In welchen der im Chart sichtbaren Kontaktachsen erleben beide Beteiligten Leichtigkeit "
            "und wo entstehen wiederkehrende Missverständnisse?",
            "Welche unausgesprochenen Bedürfnisse stehen hinter den markierten Spannungsaspekten?",
        ),
    },
    "astrocartography": {
        "label": "Astrokartographie (ACG)",
        "system_logic": (
            "Projiziert die Hauptachsen (AC/DC/MC/IC) der Geburtsplaneten geografisch auf die Erde "
            "und liefert symbolische Resonanz-Hypothesen für Orte, Reisen oder Arbeitskontexte."
        ),
    },
    "electional": {
        "label": "Elektions-Astrologie (Termin-Qualität)",
        "system_logic": (
            "Vergleicht Zeitfenster anhand von Mondlauf, Aspekten und Würden zur methodischen "
            "Vorbereitung geplanter Vorhaben — als ergänzender Entscheidungsfaktor ohne Erfolgsgarantie."
        ),
    },
    "draconic_helio": {
        "label": "Drakonisches & Heliozentrisches Horoskop",
        "system_logic": (
            "Verschiebt den Bezugspunkt auf den aufsteigenden Mondknoten (0° Widder) bzw. die Sonne "
            "als komplementäre Perspektive auf Grundwerte und übergeordnete Sinnmotive."
        ),
    },
    "harmonics_sabian": {
        "label": "Harmonics & Sabische Symbole",
        "system_logic": (
            "Teilt den Tierkreis in ganzzahlige Oberschwingungen (z. B. 5., 7., 9. Harmonische) und "
            "verbindet Gradpositionen mit bildhaften Reflexions-Symbolen."
        ),
    },
    "medical_declinations": {
        "label": "Deklinationen, Parallelen & Konstitutions-Symbolik",
        "system_logic": (
            "Ergänzt die ekliptikale Länge um Deklinations-Parallelen/Kontraparallelen und "
            "traditionelle Konstitutionszuordnungen — strikt symbolisch, niemals als medizinische Diagnose."
        ),
    },
    "vedic": {
        "label": "Vedische Astrologie (Jyotish · Siderisch)",
        "system_logic": (
            "Siderischer Tierkreis (Lahiri-Ayanamsha) mit Lagna (Aszendent), Nakshatras (27 Mondhäuser), "
            "Navamsha (D9) und Vimshottari-Dasha als zyklisches Phasenmodell."
        ),
    },
    "bazi": {
        "label": "BaZi (Vier Säulen des Schicksals)",
        "system_logic": (
            "Chinesisches Kalendersystem aus 4 Himmelsstämmen und Erdzweigen (Jahr, Monat, Tag, Stunde), "
            "Element-Balance (Wu Xing) und Tagesmeister (Day Master) als energetisches Dynamikmodell."
        ),
    },
    "human_design": {
        "label": "Human Design (Synthese-System)",
        "system_logic": (
            "Kombiniert zwei astronomische Berechnungszeitpunkte (Geburt & ca. 88° Sonnenbogen davor) "
            "auf 64 I-Ging-Tore, Typ, Autorität und Zentren als Entscheidungs- und Energie-Modell."
        ),
    },
    "fengshui": {
        "label": "Klassisches Feng Shui (Kua & Fliegende Sterne)",
        "system_logic": (
            "Verknüpft Geburts-Kua-Zahl, Himmelsrichtungen und zeitliche Raum-Qualitäten als "
            "Impulssystem für Raumgestaltung und Arbeitsumgebung."
        ),
    },
    "chinese_astro": {
        "label": "Chinesische Tierkreis- & Wu-Xing-Astrologie",
        "system_logic": (
            "Kombiniert 12 Erdzweige (Tierzeichen), 5 Wandlungsphasen und Yin/Yang-Polarität "
            "als zyklisches Temperament- und Resonanzmodell."
        ),
    },
    "maya": {
        "label": "Maya-Tzolk'in-Kalender",
        "system_logic": (
            "260-Tage-Zyklus aus 20 Tageszeichen (Nahuales) und 13 galaktischen Tönen (Trecena) "
            "als kulturhistorisches Zeitqualitäts- und Archetypen-System."
        ),
    },
    "kabbalah": {
        "label": "Kabbalistischer Lebensbaum (Sefirot)",
        "system_logic": (
            "Ordnet Planeten- und Geburtsfaktoren den 10 Sefirot und Pfaden des Lebensbaums "
            "als kontemplatives Entwicklungs- und Balance-Modell zu."
        ),
    },
    "iching": {
        "label": "I Ging (Buch der Wandlungen)",
        "system_logic": (
            "64 Hexagramme, wandelnde Linien und Kern-Hexagramm (Hu Gua) als klassisches "
            "Reflexions- und Perspektivwechsel-Werkzeug für offene Beratungsfragen."
        ),
    },
    "qimen": {
        "label": "Qi Men Dun Jia",
        "system_logic": (
            "Klassisches chinesisches Raum-Zeit-Matrix-System (9 Paläste, Türen, Sterne, Gottheiten), "
            "in der Beratung genutzt zur strategischen Strukturierung von Handlungsoptionen."
        ),
    },
    "daliuren": {
        "label": "Da Liu Ren",
        "system_logic": (
            "Klassisches San-Shi-Modell mit vier Lektionen und drei Übertragungen zur Analyse von "
            "Ausgangslage, Prozessschritten und möglichen Wendepunkten einer Fragestellung."
        ),
    },
    "tarot_lenormand": {
        "label": "Tarot & Lenormand (Symbol-Spiegel)",
        "system_logic": (
            "Archetypische Bildkarten als projektives Gesprächs- und Reflexionsinstrument zur "
            "Sichtbarmachung innerer Themen — ohne prognostischen Wahrheitsanspruch."
        ),
    },
    "ayurveda": {
        "label": "Ayurveda (Prakriti, Vikriti & Tageszeiten)",
        "system_logic": (
            "Traditionelle indische Konstitutionslehre (Vata, Pitta, Kapha) zur Einordnung von "
            "Alltagsrhythmen und Ausgleichsimpulsen — strikt ohne medizinische Diagnose oder Therapie."
        ),
    },
    "tcm_clock": {
        "label": "TCM-Organuhr & Wandlungsphasen",
        "system_logic": (
            "Traditionelles 2-Stunden-Rhythmusmodell der chinesischen Konstitutionslehre zur "
            "Reflexion von Energie- und Ruhephasen im Tagesverlauf (keine medizinische Diagnostik)."
        ),
    },
    "vastu": {
        "label": "Vastu Shastra (Raum-Orientierung)",
        "system_logic": (
            "Klassisches indisches Raum- und Himmelsrichtungsmodell als strukturierender Impuls "
            "für Wohn- und Arbeitsbereiche."
        ),
    },
    "chakras": {
        "label": "Chakra- & Energiezentren-Modell",
        "system_logic": (
            "Symbolisches 7-Zentren-Modell zur ganzheitlichen Reflexion von Lebensbereichen, "
            "Bedürfnissen und Ressourcen im Coaching-Prozess."
        ),
    },
    "enneagram": {
        "label": "Enneagramm (Motivations- & Entwicklungsmodell)",
        "system_logic": (
            "9 psychodynamische Grundmuster mit Flügeln, Stress- und Integrationslinien als "
            "Hypothesenrahmen für unbewusste Antriebs- und Schutzstrategien."
        ),
    },
    "alchemy": {
        "label": "Alchemistische Wandlungsphasen",
        "system_logic": (
            "Symbolisches 4-Phasen-Modell (Nigredo, Albedo, Citrinitas, Rubedo) zur Einordnung "
            "von Veränderungs- und Integrationsprozessen."
        ),
    },
    "archetypes_journey": {
        "label": "Archetypen & Heldenreise",
        "system_logic": (
            "Narratives Prozessmodell (Schwellen, Mentoren, Integration) zur gemeinsamen "
            "Standortbestimmung im Beratungsgespräch."
        ),
    },
    "space_weather": {
        "label": "Weltraumwetter & Geomagnetik (NOAA)",
        "system_logic": (
            "Reale physikalische Messwerte (Kp-Index, Sonnenwind, Röntgenfluss) optional in "
            "Beziehung zu Radix-Gradpositionen — klare Trennung von Messdaten und subjektivem Erleben."
        ),
    },
    "biodynamic_moon": {
        "label": "Biodynamischer Mond- & Rhythmuskalender",
        "system_logic": (
            "Astronomische Mondphase, siderischer Tierkreis und Auf-/Abstieg als traditionelles "
            "Rhythmus- und Planungsmodell."
        ),
    },
    "biorhythm_chrono": {
        "label": "Chronobiologie & Biorhythmus",
        "system_logic": (
            "Trennt evidenzbasierte Chronotyp-Orientierung sauber von symbolischen Biorhythmus-Zyklen "
            "zur Reflexion von Fokus- und Regenerationsfenstern."
        ),
    },
    "cosmic_compass": {
        "label": "Kosmisch-Biologischer Berater-Kompass",
        "system_logic": (
            "3-Schichten-Sitzungsbriefing (Kosmos/NOAA, Mondzyklus, Chronobiologie) zur "
            "Vorbereitung von Gesprächsrhythmus, Tempo und Fokusfragen."
        ),
    },
}


def get_module_system_info(module: str | None) -> dict[str, str]:
    """Liefert eine präzise System-Einordnung für das jeweilige Fachmodul."""
    key = (module or "western").strip().lower()
    if key in MODULE_SYSTEM_CONTEXT:
        return MODULE_SYSTEM_CONTEXT[key]
    pretty = key.replace("_", " ").title()
    return {
        "label": f"Fachmodul {pretty}",
        "system_logic": (
            f"Traditionelles bzw. symbolisches Deutungssystem ({pretty}), das berechnete "
            "Kalender-, Positions- oder Strukturfaktoren als reflektierenden Impulsrahmen für "
            "die Beratung aufbereitet — ohne deterministische Prognose."
        ),
    }


# =============================================================================
# PROMPT-BEREINIGUNG & KOMPOSITION
# =============================================================================

_LEGACY_DU_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\(\s*in der persönlichen [„\"']?Du[“\"']?-Form\s*\)", re.IGNORECASE), "(sachliche Berater-Meta-Ebene)"),
    (re.compile(r"\(\s*Du-Form\s*,\s*", re.IGNORECASE), "(Berater-Meta-Ebene, "),
    (re.compile(r",\s*Du-Form\s*,", re.IGNORECASE), ", Berater-Meta-Ebene,"),
    (re.compile(r",\s*Du-Form\s*\)", re.IGNORECASE), ", Berater-Meta-Ebene)"),
    (re.compile(r"\(\s*Du-Form\s*\)", re.IGNORECASE), "(sachliche Berater-Meta-Ebene)"),
    (re.compile(r"\bDu-Form\b", re.IGNORECASE), "sachliche Berater-Meta-Ebene"),
    (re.compile(r"für Laien leicht verständliche", re.IGNORECASE), "system-erklärende, beratergerechte"),
    (re.compile(r"\bDeine\s+", re.UNICODE), "Die "),
    (re.compile(r"\bDein\s+", re.UNICODE), "Das "),
)


def sanitize_legacy_user_prompt(user_prompt: str, perspective: str) -> str:
    """Entfernt im Berater-Modus verbleibende Endkunden-Du-Direktiven aus Modul-Prompts."""
    if perspective != "counselor":
        return user_prompt
    cleaned = user_prompt
    for pattern, repl in _LEGACY_DU_PATTERNS:
        cleaned = pattern.sub(repl, cleaned)
    return cleaned


def compose_prompts(
    base_system_prompt: str,
    user_prompt: str,
    *,
    perspective: str | None = None,
    module: str | None = None,
    session_focus: str | None = None,
) -> tuple[str, str]:
    """Kombiniert modul-spezifische Prompts mit der zentralen Berater- oder Handout-Policy."""
    eff_perspective = get_active_perspective(perspective)
    eff_focus = get_active_session_focus(session_focus)
    eff_module = get_active_module(module)
    sys_info = get_module_system_info(eff_module)

    directive = (
        COUNSELOR_SYSTEM_DIRECTIVE
        if eff_perspective == "counselor"
        else CLIENT_HANDOUT_DIRECTIVE
    )

    composed_system = (
        f"{directive}\n\n"
        f"FACHKONTEXT ({sys_info['label']}):\n"
        f"- Systemlogik: {sys_info['system_logic']}\n"
        f"- Ergänzende Modul-Rolle: {base_system_prompt.strip()}"
    )

    cleaned_user = sanitize_legacy_user_prompt(user_prompt.strip(), eff_perspective)

    addendum_lines: list[str] = []
    if eff_focus:
        addendum_lines.append(
            f"AKTUELLES SITZUNGS-ANLIEGEN / FOKUSFRAGE:\n"
            f"- „{eff_focus}“\n"
            f"- Richte Hypothesen, Priorisierung und Explorationsfragen gezielt auf dieses Anliegen aus."
        )

    if eff_perspective == "counselor":
        addendum_lines.append(
            "QUALITÄTS-CHECK FÜR DIESES BERATER-BRIEFING:\n"
            "- Schreibe auf sachlich-kollegialer Meta-Ebene (keine direkte Du-/Sie-Anrede an den Klienten).\n"
            "- Beginne kurz mit der System-Einordnung (was das Modul methodisch abbildet), stelle zentrale "
            "Faktoren als Polaritäten/Hypothesen dar und schließe mit einem eigenen Abschnitt konkreter, "
            "offener Explorationsfragen für das Beratungsgespräch ab."
        )
    else:
        addendum_lines.append(
            "QUALITÄTS-CHECK FÜR DIESES KLIENTEN-HANDOUT:\n"
            "- Formuliere wertschätzend, entmystifiziert und strikt ohne Zukunftsprognosen oder starre Etiketten.\n"
            "- Stelle Stärken, Spannungsfelder als Entwicklungsräume und 3–5 offene Selbstreflexionsfragen bereit."
        )

    composed_user = f"{cleaned_user}\n\n" + "\n\n".join(addendum_lines)
    return composed_system, composed_user


def enrich_fallback_markdown(
    fallback_text: str,
    *,
    perspective: str | None = None,
    module: str | None = None,
    session_focus: str | None = None,
) -> str:
    """Stellt im regelbasierten Offline-Fallback System-Transparenz, Fokus & Gesprächsfragen sicher."""
    eff_perspective = get_active_perspective(perspective)
    eff_focus = get_active_session_focus(session_focus)
    eff_module = get_active_module(module)
    sys_info = get_module_system_info(eff_module)

    text = fallback_text.strip()
    lower = text.lower()

    header_parts: list[str] = []
    if "system-einordnung" not in lower and "methodik" not in lower and eff_module != "western":
        mode_tag = "Berater-Briefing (Regelbasis)" if eff_perspective == "counselor" else "Klienten-Handout (Regelbasis)"
        header_parts.append(
            f"> **{mode_tag} · {sys_info['label']}:** {sys_info['system_logic']}"
        )
    if eff_focus and eff_focus.lower() not in lower:
        header_parts.append(f"> **Sitzungs-Fokus:** „{eff_focus}“")

    footer_parts: list[str] = []
    has_questions = any(
        marker in lower
        for marker in (
            "explorations",
            "gesprächsfragen",
            "reflexionsfragen",
            "prüffragen",
            "selbstreflexion",
        )
    )
    if not has_questions:
        default_qs = sys_info.get("default_questions") or (
            f"Welche der berechneten Faktoren aus dem System ({sys_info['label']}) finden im aktuellen "
            "Erleben der Klientin / des Klienten die stärkste Resonanz?",
            "Wo zeigt sich das beschriebene Thema gegenwärtig eher als tragfähige Ressource und wo "
            "als Spannungs- oder Klärungsfeld?",
            "Welcher kleine, realistische nächste Schritt passt zum aktuellen Anliegen ohne Druck?",
        )
        if eff_perspective == "counselor":
            q_lines = "\n".join(f"{idx}. {q}" for idx, q in enumerate(default_qs, 1))
            if eff_focus:
                q_lines += (
                    f"\n{len(default_qs) + 1}. Wie lassen sich die heutigen Systembefunde konkret auf "
                    f"das Anliegen „{eff_focus}“ beziehen?"
                )
            footer_parts.append(
                "### Gesprächs- & Explorationsfragen für die Sitzung\n"
                "*Methodischer Hinweis: Die oben genannten Faktoren dienen als offene Deutungshypothesen "
                "und ersetzen weder die Selbstwahrnehmung der Klientin / des Klienten noch eigenständige Entscheidungen.*\n"
                f"{q_lines}"
            )
        else:
            q_lines = "\n".join(f"{idx}. {q}" for idx, q in enumerate(default_qs, 1))
            footer_parts.append(
                "### Einladung zur Selbstreflexion\n"
                "*Hinweis: Diese Übersicht versteht sich als offener Impulsraum ohne Vorhersageanspruch.*\n"
                f"{q_lines}"
            )

    blocks = []
    if header_parts:
        blocks.append("\n\n".join(header_parts))
    blocks.append(text)
    if footer_parts:
        blocks.append("\n\n".join(footer_parts))
    return "\n\n".join(blocks)
