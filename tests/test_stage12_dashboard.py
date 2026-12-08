"""Tests für die Himmelsarchiv Dashboard App Shell (Light/Dark-Theme, Übersicht, Klienten, Katalog, Diagnose & Wording)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from backend.app import app


def test_dashboard_shell_assets_and_markers():
    client = TestClient(app)

    idx = client.get("/")
    assert idx.status_code == 200
    assert idx.headers.get("cache-control") == "no-cache"
    html = idx.text

    assert 'data-theme="light"' in html
    for marker in (
        'id="dash-sidebar"',
        'id="dash-topbar"',
        'id="dash-breadcrumb"',
        'id="dash-status-pill"',
        'id="dash-theme-toggle"',
        'id="dash-banner"',
        'id="dash-view-overview"',
        'id="dash-view-clients"',
        'id="dash-view-catalog"',
        'id="dash-view-diagnostics"',
        'id="dash-view-dossier"',
        'id="dash-view-workspace"',
        "/static/dashboard.css",
        "/static/dashboard_shell.js",
    ):
        assert marker in html, f"Erwarteter Marker fehlt: {marker}"

    # Bereinigte Sidebar & isolierte 6-Fach-Säulen-Navigation verifizieren
    for removed in (
        'class="dash-session-card"',
        'class="dash-info-cards"',
        'id="workspace-switcher"',
        'id="favorites-bar"',
    ):
        assert removed not in html, f"Entfernter Block noch vorhanden: {removed}"

    for added in (
        'id="active-pillar-header"',
        'id="form-collapsed-bar"',
        'id="western-inspector"',
        'data-inspector-tab="aspects"',
        'data-inspector-tab="planets"',
        'data-inspector-tab="houses"',
        'data-inspector-tab="guide"',
    ):
        assert added in html, f"Erwarteter Workbench-Marker fehlt: {added}"

    # Keine Regression: alle 70 Modul-Views bleiben erhalten
    views = re.findall(r'id="view-[a-z0-9_]+"', html)
    assert len(views) == 70, f"Erwartet 70 Modul-Views, gefunden: {len(views)}"

    css = client.get("/static/dashboard.css")
    assert css.status_code == 200
    assert 'html[data-theme="light"]' in css.text
    assert 'html[data-theme="dark"]' in css.text

    js = client.get("/static/dashboard_shell.js")
    assert js.status_code == 200
    assert "HimmelsarchivShell" in js.text


def test_no_ki_mentions_in_dashboard_ui():
    client = TestClient(app)
    html = client.get("/").text
    js = client.get("/static/dashboard_shell.js").text

    # Entferne Nine Star Ki (japanischer Fachbegriff) vor der Prüfung
    cleaned_html = re.sub(r"Nine Star Ki", "", html, flags=re.IGNORECASE)
    assert not re.search(r"KI-Deutung|KI-Briefing|KI-Text|KI-Analyse", cleaned_html)
    assert not re.search(r"\bKI\b|KI-|AI-|\bAI\b", js)


def test_all_70_views_follow_3_zone_workbench_order():
    from html.parser import HTMLParser

    client = TestClient(app)
    html = client.get("/").text

    class TopChildParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.depth = 0
            self.cur_view = None
            self.views = {}

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "section" and a.get("id", "").startswith("view-"):
                self.cur_view = a["id"]
                self.depth = 1
                self.views[self.cur_view] = []
                return
            if self.cur_view:
                self.depth += 1
                if self.depth == 2:
                    self.views[self.cur_view].append((tag, a.get("class", "")))

        def handle_endtag(self, tag):
            if not self.cur_view:
                return
            self.depth -= 1
            if self.depth == 0:
                self.cur_view = None

    parser = TopChildParser()
    parser.feed(html)
    assert len(parser.views) == 70

    for view_id, children in parser.views.items():
        ai_indices = [idx for idx, (_, cls) in enumerate(children) if "ai-panel" in cls.split()]
        if ai_indices:
            assert ai_indices[-1] == len(children) - 1, (
                f"{view_id}: ai-panel steht nicht in Zone 3 ganz unten ({ai_indices} von {len(children)})"
            )

    wb_tabs = re.findall(r'data-wb-tab="([^"]+)"', html)
    wb_panes = re.findall(r'data-wb-pane="([^"]+)"', html)
    assert len(wb_tabs) >= 18
    assert wb_tabs == wb_panes
