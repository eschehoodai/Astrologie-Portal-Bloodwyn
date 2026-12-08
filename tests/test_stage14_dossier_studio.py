"""Tests für Stufe 14: Vollbild-Dossier-Studio 2.0 (Block-Editor & 1-Klick-PDF)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from backend.app import app
from backend.dossier_pdf import build_standalone_pdf_document, sanitize_pdf_filename


def test_dossier_studio_v2_assets_and_markers():
    client = TestClient(app)
    html = client.get("/").text

    assert 'id="dash-view-dossier"' in html
    assert 'id="dossier-studio-modal"' not in html
    assert 'id="dossier-print-mount"' in html
    assert "/static/dossier_blocks.js" in html
    assert "/static/dossier_studio.js" in html
    assert "/static/dossier_studio.css" in html

    for path in (
        "/static/dossier_blocks.js",
        "/static/dossier_studio.js",
        "/static/dossier_studio.css",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Asset nicht erreichbar: {path}"
        assert resp.headers.get("cache-control") == "no-cache"

    blocks_js = client.get("/static/dossier_blocks.js").text
    studio_js = client.get("/static/dossier_studio.js").text

    # Kern-Funktionen der Block-Engine & Vollbild-Workbench vorhanden
    for marker in (
        "markdownToBlocks",
        "buildChapterFromModule",
        "mergeRefreshedChapter",
        "sanitizeRichHtml",
        "renderDocumentToPrintHtml",
        "saveCustomSnippet",
    ):
        assert marker in blocks_js

    for marker in (
        "exportPdf",
        "ds-export-pdf-btn",
        "ds-format-bar",
        "ds-logo-upload",
        "ds-perspective-select",
        "ds-refresh-perspective-btn",
        "ds-mod-picker",
    ):
        assert marker in studio_js

    # Keine unerwünschten KI-/AI-Bezeichnungen in der Studio-UI
    assert not re.search(r"KI-Deutung|KI-Briefing|KI-Text|KI-Analyse", studio_js)
    assert not re.search(r"KI-Deutung|KI-Briefing|KI-Text|KI-Analyse", blocks_js)


def test_sanitize_pdf_filename_and_html_sanitization():
    assert sanitize_pdf_filename("Dossier Jürgen Müller 2026!.pdf") == "Dossier_Juergen_Mueller_2026.pdf"
    assert sanitize_pdf_filename("../../evil.pdf") == "evil.pdf"
    assert sanitize_pdf_filename("") == "Dossier.pdf"

    doc = build_standalone_pdf_document(
        body_html='<div class="ds-doc-root" onclick="alert(1)"><h1>Titel</h1><script>alert(2)</script></div>',
        title="Test <Dossier>",
        theme="parchment",
    )
    assert "<script>" not in doc.lower()
    assert "onclick=" not in doc.lower()
    assert "Test &lt;Dossier&gt;" in doc


def test_dossier_pdf_capabilities_and_export():
    client = TestClient(app)

    caps_res = client.get("/api/dossier/pdf-capabilities")
    assert caps_res.status_code == 200
    caps = caps_res.json()
    assert "direct_pdf" in caps
    assert caps["engine"] in ("playwright-chromium", "local-chromium-cli", "print-fallback")

    # Leeres HTML -> 422
    bad_res = client.post("/api/dossier/pdf", json={"html": "   "})
    assert bad_res.status_code == 422

    # Gültiger A4-PDF-Export
    sample_html = """
    <div class="ds-doc-root" data-ds-theme="parchment">
      <section class="ds-print-cover">
        <div class="ds-print-brand">Praxis Sternblick</div>
        <h1>Persönliches Astrologie-Dossier</h1>
        <p class="ds-print-client">Erstellt für <strong>Marie Curie</strong></p>
      </section>
      <section class="ds-print-chapter ds-print-chapter-break">
        <div class="ds-chapter-head"><h2>Geburtshoroskop</h2></div>
        <div class="ds-print-richtext"><h3>Leitmotiv</h3><div class="ds-print-rich"><p>Individuell bearbeiteter Baustein.</p></div></div>
      </section>
    </div>
    """
    pdf_res = client.post(
        "/api/dossier/pdf",
        json={
            "html": sample_html,
            "theme": "parchment",
            "title": "Persönliches Astrologie-Dossier",
            "practice_name": "Praxis Sternblick",
            "filename": "Dossier_Marie_Curie_2026.pdf",
            "show_page_numbers": True,
            "show_running_header": True,
        },
    )

    if caps["direct_pdf"]:
        assert pdf_res.status_code == 200, pdf_res.text
        assert pdf_res.headers.get("content-type") == "application/pdf"
        assert 'filename="Dossier_Marie_Curie_2026.pdf"' in (pdf_res.headers.get("content-disposition") or "")
        assert pdf_res.content.startswith(b"%PDF-")
        assert len(pdf_res.content) > 5000
    else:
        assert pdf_res.status_code == 503
