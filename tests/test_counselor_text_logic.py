"""Verifikation der Berater-Copilot-Textlogik, Dual-Perspektive & Anti-Vorhersage-Policy."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from backend.app import app
from src.counselor_policy import (
    compose_prompts,
    enrich_fallback_markdown,
    normalize_counselor_depth,
    normalize_perspective,
    sanitize_legacy_user_prompt,
)
from src.interpreter import (
    HOUSE_THEMES,
    SIGN_THEMES,
    _format_chart_prompt,
    build_structured_summary,
    compute_life_cycle_context,
)


SAMPLE_BIRTH = {
    "name": "David Grabowski",
    "day": 6,
    "month": 3,
    "year": 1996,
    "hour": 5,
    "minute": 32,
    "latitude": 51.1436,
    "longitude": 14.0156,
    "timezone": "Europe/Berlin",
    "location_label": "Großröhrsdorf, Deutschland",
    "house_system": "P",
}


def test_sign_and_house_themes_have_no_legacy_du_address() -> None:
    for sign, info in SIGN_THEMES.items():
        assert info.get("modality_element"), f"{sign} fehlt modality_element"
        assert "↔" in info.get("polarity", ""), f"{sign} fehlt Polarität mit ↔"
        assert info.get("inquiry", "").endswith("?"), f"{sign} fehlt offene Prüffrage"
        for field in ("archetype", "traits", "polarity", "inquiry"):
            assert not re.search(r"\b(du|dein|deine|deinem|deinen|dir|dich)\b", info[field], re.IGNORECASE), (
                f"Endkunden-Du-Form in SIGN_THEMES[{sign}][{field}]: {info[field]}"
            )

    for house_num, (title, desc) in HOUSE_THEMES.items():
        assert not re.search(r"\b(du|dein|deine|dir|dich)\b", desc, re.IGNORECASE), (
            f"Endkunden-Du-Form in HOUSE_THEMES[{house_num}]: {desc}"
        )
        assert "wie du" not in desc.lower()


def test_counselor_policy_prompt_composition_and_sanitization() -> None:
    cleaned = sanitize_legacy_user_prompt("Deute auf Deutsch (Du-Form). Deine Sonne zeigt etwas.", "counselor")
    assert "Du-Form" not in cleaned
    assert "Deine Sonne" not in cleaned

    sys_c, usr_c = compose_prompts(
        "Modul-Basisrolle",
        "Erstelle eine Auswertung auf Deutsch (Du-Form).",
        perspective="counselor",
        module="western",
        session_focus="Berufliche Neuorientierung",
    )
    assert "BERATER-COPILOT-RICHTLINIE" in sys_c
    assert "KEINE Zukunftsprognosen" in sys_c
    assert "Meta-Ebene" in sys_c
    assert "Berufliche Neuorientierung" in usr_c
    assert "Du-Form" not in usr_c

    sys_h, usr_h = compose_prompts(
        "Modul-Basisrolle",
        "Erstelle ein Handout.",
        perspective="client_handout",
        module="western",
    )
    assert "KLIENTEN-HANDOUT-RICHTLINIE" in sys_h
    assert "nicht-vorhersagend" in sys_h.lower()
    assert "Selbstreflexionsfragen" in usr_h

    assert normalize_perspective(None) == "counselor"
    assert normalize_perspective("unknown") == "counselor"
    assert normalize_perspective("client_handout") == "client_handout"

    assert normalize_counselor_depth(None) == "practitioner"
    assert normalize_counselor_depth("guided") == "guided"
    assert normalize_counselor_depth("invalid") == "practitioner"

    sys_p, _ = compose_prompts("Rolle", "Prompt", perspective="counselor", counselor_depth="practitioner")
    sys_g, _ = compose_prompts("Rolle", "Prompt", perspective="counselor", counselor_depth="guided")
    assert "PROFI-SPICKZETTEL" in sys_p
    assert "METHODIK-TRANSPARENT" in sys_g


def test_enrich_fallback_adds_system_context_focus_and_questions() -> None:
    md = enrich_fallback_markdown(
        "### 1. Basisdaten\n- Faktor A: Wert X",
        perspective="counselor",
        module="bazi",
        session_focus="Entscheidung Standortwechsel",
    )
    assert "BaZi" in md
    assert "Entscheidung Standortwechsel" in md
    assert "Gesprächs- & Explorationsfragen" in md


def test_western_structured_summary_and_dual_interpret_api(monkeypatch) -> None:
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)
    with TestClient(app) as client:
        calc = client.post("/api/calculate", json=SAMPLE_BIRTH)
        assert calc.status_code == 200
        chart = calc.json()
        summary = chart["structured_summary"]

        assert summary["perspective"] == "counselor"
        assert len(summary["big_three"]) == 3
        for card in summary["big_three"]:
            assert card.get("system_factor")
            assert "↔" in card.get("polarity", "")
            # Big-Three-Karten bleiben ultrakompakt ohne Gesprächsfragen
            assert "?" not in card["text"]
            assert not re.search(r"\b(Deine|Dein|wodurch du|suchst du|wirkst du)\b", card["text"])

        # Element-Unterbetonung (Feuer ~9 %) methodisch als Kompensations-Prüfpunkt
        assert "Kompensation" in summary["element_note"]
        for r in summary["retrogrades"]:
            assert "im Gespräch abgleichen" in r["explanation"]
        for s in summary["sixth_rule_highlights"]:
            assert "1/6-Hausregel" in s["explanation"]

        # Standard-Berater-Briefing inkl. optionalem Sitzungs-Fokus & Sitzungsdatum
        res_c = client.post(
            "/api/interpret",
            json={
                "module": "western",
                "chart_data": chart,
                "session_focus": "Erstgespräch: Abgrenzung & Berufung",
                "session_date": "2026-06-15",
            },
        )
        assert res_c.status_code == 200
        body_c = res_c.json()
        assert body_c["perspective"] == "counselor"
        assert body_c["counselor_depth"] == "practitioner"
        assert body_c["session_focus"] == "Erstgespräch: Abgrenzung & Berufung"
        assert body_c["time_quality"]["session_date"] == "2026-06-15"
        md_c = body_c["ai_interpretation"]["summary_markdown"]
        assert "### 1. Roter Faden & Struktur-Signatur (Auf einen Blick)" in md_c
        assert "### 2. Achsen, Häuserherrscher & Lebensbereichs-Verknüpfungen" in md_c
        assert "### 3. Kerndynamiken, Hauptaspekte & Aspektmuster" in md_c
        assert "### 4. Aktuelle Zeitqualität & Lebensschwelle („Warum gerade jetzt?“)" in md_c
        assert "### 5. Sitzungs-Leitfaden & Explorationsfragen" in md_c
        assert "Saturn-Wiederkehr" in md_c
        assert "Erstgespräch: Abgrenzung & Berufung" in md_c
        assert "Lieber David" not in md_c
        assert "Deine drei Hauptsäulen" not in md_c

        # Optionaler Methodik-Transparent-Modus
        res_g = client.post(
            "/api/interpret",
            json={
                "module": "western",
                "chart_data": chart,
                "counselor_depth": "guided",
                "include_current_transits": False,
            },
        )
        assert res_g.status_code == 200
        body_g = res_g.json()
        assert body_g["counselor_depth"] == "guided"
        assert body_g["time_quality"] is None
        assert "System-Einordnung" in body_g["ai_interpretation"]["summary_markdown"]

        # Optionaler Klienten-Handout-Modus (harmonisierte 4 Überschriften)
        res_h = client.post(
            "/api/interpret",
            json={
                "module": "western",
                "chart_data": chart,
                "perspective": "client_handout",
                "session_date": "2026-06-15",
            },
        )
        assert res_h.status_code == 200
        body_h = res_h.json()
        assert body_h["perspective"] == "client_handout"
        assert body_h["structured_summary"]["perspective"] == "client_handout"
        md_h = body_h["ai_interpretation"]["summary_markdown"]
        assert "### 1. Ihr roter Faden & Grundstruktur im Überblick" in md_h
        assert "### 2. Zentrale Lebensthemen, Achsen & innere Polaritäten" in md_h
        assert "### 3. Aktuelle Zeitqualität & Entwicklungsräume" in md_h
        assert "### 4. Offene Reflexionsfragen für den Alltag" in md_h
        assert "ohne Vorhersage" in md_h


def test_german_practitioner_radix_rulerships_aspect_priority_and_lifecycle() -> None:
    """Prüft Häuserherrscher, Aspekt-Priorisierung, bereinigte Kernfiguren & Saturn-Return am Referenz-Chart."""
    with TestClient(app) as client:
        calc = client.post("/api/calculate", json=SAMPLE_BIRTH)
        assert calc.status_code == 200
        chart = calc.json()

        # 1. Häuser- & Achsenherrscher (AC Wassermann, MC Schütze, DC Löwe)
        rul = chart["rulerships"]
        assert rul["chart_ruler"]["sign"] == "Wassermann"
        assert rul["chart_ruler"]["modern"]["key"] == "uranus"
        assert rul["chart_ruler"]["traditional"]["key"] == "saturn"
        assert rul["chart_ruler"]["has_dual_ruler"] is True
        assert rul["mc_ruler"]["sign"] == "Schütze"
        assert rul["mc_ruler"]["modern"]["key"] == "jupiter"
        assert rul["dc_ruler"]["sign"] == "Löwe"
        assert rul["dc_ruler"]["modern"]["key"] == "sun"
        assert rul["sun_dispositor"]["modern"]["key"] == "neptune"
        assert rul["sun_dispositor"]["traditional"]["key"] == "jupiter"

        # 2. Strukturmetriken (Kreuze, Hemisphären, Quadranten, Lunationsphase, Knoten-Achse, Zeit-Sensitivität)
        sm = chart["structure_metrics"]
        assert len(sm["modalities"]) == 3
        assert sum(m["count"] for m in sm["modalities"]) == 11
        assert sm["lunation_phase"]["name"] == "Vollmond-Phase"
        assert "Südknoten" in sm["lunar_nodes_axis"]["summary"]
        assert "Nordknoten" in sm["lunar_nodes_axis"]["summary"]
        assert chart["time_sensitivity"]["delta_minutes"] == 10
        assert chart["time_sensitivity"]["summary"]

        # 3. Aspekt-Priorisierung: Hauptaspekte (z. B. Sonne ☌ Mars, Mond ☍ Saturn) VOR Halbquadraten & Generationsaspekten
        aspects = chart["aspects"]
        top5 = aspects[:5]
        assert all(a["is_major"] for a in top5), f"Nebenaspekt in Top 5: {top5}"
        assert all(not a["is_generational"] for a in top5), f"Generationsaspekt in Top 5: {top5}"
        # Mindestens ein AC/MC-Aspekt berechnet
        assert any(a["involves_angle"] for a in aspects)

        # 4. Bereinigte Kern-Aspektfiguren: Keine Pholus/Lilith/Chiron-Inflation
        forbidden_aux = {"pholus", "lilith", "chiron", "true_node"}
        for pt in chart["aspect_patterns"]:
            assert not (set(pt["planets"]) & forbidden_aux), f"Zusatzfaktor in Kern-Aspektfigur: {pt}"

        # 5. Prompt-Prüfung: Mondknoten NICHT als [rückläufig], exakter 1/6-Regel-Status & neue 5 Überschriften
        summary = chart["structured_summary"]
        prompt = _format_chart_prompt(chart, summary, perspective="counselor", counselor_depth="practitioner")
        assert "Wahrer Mondknoten" in prompt
        assert not re.search(r"Wahrer Mondknoten:[^\n]*\[rückläufig\]", prompt)
        assert "Horoskopherrscher (AC / H1)" in prompt
        assert "Kreuze / Modalitäten:" in prompt
        assert "Geburtszeit-Sensitivität" in prompt
        assert "### 1. Roter Faden & Struktur-Signatur (Auf einen Blick)" in prompt
        assert "### 2. Achsen, Häuserherrscher & Lebensbereichs-Verknüpfungen" in prompt
        assert "### 4. Aktuelle Zeitqualität & Lebensschwelle („Warum gerade jetzt?“)" in prompt

        # 6. Lebenszyklus-Check: Jahrgang 1996 im Jahr 2026 -> 1. Saturn-Return aktiv
        lc = compute_life_cycle_context(1996, 3, 6, session_date="2026-03-06")
        assert lc is not None
        assert any("Saturn-Wiederkehr" in c["label"] for c in lc["active_cycles"])


def test_cross_pillar_modules_respect_counselor_policy_and_focus(monkeypatch) -> None:
    monkeypatch.delenv("NEAR_AI_API_KEY", raising=False)
    checks = [
        ("traditional", "/api/traditional", {**SAMPLE_BIRTH, "target_year": 2026}),
        ("bazi", "/api/bazi", {**SAMPLE_BIRTH, "gender": "male"}),
        ("transits", "/api/transits", SAMPLE_BIRTH),
        ("ayurveda", "/api/ayurveda", {**SAMPLE_BIRTH, "answers": {"vata": 4, "pitta": 3, "kapha": 2}}),
        ("iching", "/api/iching", {"method": "coins", "question": "Klärung nächster Schritte"}),
    ]
    with TestClient(app) as client:
        for mod_name, endpoint, payload in checks:
            r_calc = client.post(endpoint, json=payload)
            assert r_calc.status_code == 200, f"{endpoint} failed: {r_calc.text}"
            r_int = client.post(
                "/api/interpret",
                json={
                    "module": mod_name,
                    "chart_data": r_calc.json(),
                    "perspective": "counselor",
                    "session_focus": "Standortbestimmung Q4",
                },
            )
            assert r_int.status_code == 200, f"/api/interpret {mod_name} failed: {r_int.text}"
            body = r_int.json()
            assert body["perspective"] == "counselor"
            md = body["ai_interpretation"]["summary_markdown"]
            assert "Standortbestimmung Q4" in md
            assert "Gesprächs- & Explorationsfragen" in md
            assert "Deine Ur-Konstitution" not in md


def test_frontend_exposes_counselor_controls_and_removes_end_customer_headers() -> None:
    with TestClient(app) as client:
        html = client.get("/").text
        dossier_js = client.get("/static/dossier_studio.js").text
        for marker in (
            'id="practitioner-perspective-select"',
            'id="practitioner-session-focus"',
            'id="western-perspective-select"',
            'id="western-depth-select"',
            'id="western-include-transits"',
            'id="western-session-date"',
            'id="western-session-focus"',
            'Herrscher (Zielhaus)',
            "Berater-Briefing &amp; System-Synthese",
            "Radix-Übersicht &amp; Systemfaktoren",
            "Radix-Grafik (Horoskop-Rad)",
        ):
            assert marker in html, f"Erwarteter Berater-Marker fehlt in index.html: {marker}"

        for ds_marker in (
            'id="ds-perspective-select"',
            'id="ds-refresh-perspective-btn"',
        ):
            assert ds_marker in dossier_js, f"Erwarteter Dossier-Marker fehlt in dossier_studio.js: {ds_marker}"

        for removed in (
            "Deine Horoskop-Zusammenfassung",
            "Dein Horoskop-Rad (Radix)",
            "Ausführliche Psychologische Auswertung",
        ):
            assert removed not in html, f"Alter Endkunden-Titel noch in index.html: {removed}"
