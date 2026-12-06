"""Verifikation der Berater-Copilot-Textlogik, Dual-Perspektive & Anti-Vorhersage-Policy."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from backend.app import app
from src.counselor_policy import (
    compose_prompts,
    enrich_fallback_markdown,
    normalize_perspective,
    sanitize_legacy_user_prompt,
)
from src.interpreter import HOUSE_THEMES, SIGN_THEMES, build_structured_summary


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

        # Standard-Berater-Briefing inkl. optionalem Sitzungs-Fokus
        res_c = client.post(
            "/api/interpret",
            json={
                "module": "western",
                "chart_data": chart,
                "session_focus": "Erstgespräch: Abgrenzung & Berufung",
            },
        )
        assert res_c.status_code == 200
        body_c = res_c.json()
        assert body_c["perspective"] == "counselor"
        assert body_c["session_focus"] == "Erstgespräch: Abgrenzung & Berufung"
        md_c = body_c["ai_interpretation"]["summary_markdown"]
        assert "### 1. System-Überblick & Struktur-Signatur" in md_c
        assert "### 4. Explorations- & Gesprächsfragen für die Sitzung" in md_c
        assert "### 5. Beratungsfokus & Prozess-Leitplanken" in md_c
        assert "Erstgespräch: Abgrenzung & Berufung" in md_c
        assert "Lieber David" not in md_c
        assert "Deine drei Hauptsäulen" not in md_c

        # Optionaler Klienten-Handout-Modus
        res_h = client.post(
            "/api/interpret",
            json={
                "module": "western",
                "chart_data": chart,
                "perspective": "client_handout",
            },
        )
        assert res_h.status_code == 200
        body_h = res_h.json()
        assert body_h["perspective"] == "client_handout"
        assert body_h["structured_summary"]["perspective"] == "client_handout"
        md_h = body_h["ai_interpretation"]["summary_markdown"]
        assert "### 4. Einladung zur Selbstreflexion" in md_h
        assert "ohne Vorhersage" in md_h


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
        for marker in (
            'id="practitioner-perspective-select"',
            'id="practitioner-session-focus"',
            'id="western-perspective-select"',
            'id="western-session-focus"',
            'id="ds-perspective-select"',
            'id="ds-refresh-perspective-btn"',
            "Berater-Briefing &amp; System-Synthese",
            "Radix-Übersicht &amp; Systemfaktoren",
            "Radix-Grafik (Horoskop-Rad)",
        ):
            assert marker in html, f"Erwarteter Berater-Marker fehlt in index.html: {marker}"

        for removed in (
            "Deine Horoskop-Zusammenfassung",
            "Dein Horoskop-Rad (Radix)",
            "Ausführliche Psychologische Auswertung",
        ):
            assert removed not in html, f"Alter Endkunden-Titel noch in index.html: {removed}"
