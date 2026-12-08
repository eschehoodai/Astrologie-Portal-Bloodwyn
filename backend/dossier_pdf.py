"""Lokaler 1-Klick-PDF-Renderer für das Dossier-Studio (100 % offline/lokal).

Dual-Engine-Architektur:
1. Playwright (Chromium) — wenn im aktiven Python-Environment installiert.
2. Nativer lokaler Chrome/Edge-Headless-CLI-Renderer (Zero-Dependency!) — nutzt
   das bereits auf dem Rechner installierte Chrome/Edge mit `--headless=new
   --print-to-pdf` und CSS Paged Media (`@page` inkl. laufender Kopf-/Fußzeile
   & Seitenzahlen).
3. Sauberer 503-Fallback auf Browser-Print (`window.print()`), falls keines der
   beiden verfügbar ist.
"""

from __future__ import annotations

import asyncio
import html as html_lib
import importlib.util
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
FONTS_DIR = FRONTEND_DIR / "assets" / "fonts"
DOSSIER_CSS_PATH = FRONTEND_DIR / "dossier_studio.css"

_SCRIPT_TAG_RE = re.compile(r"<script\b[^>]*>.*?</script>", flags=re.IGNORECASE | re.DOTALL)
_EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", flags=re.IGNORECASE)

_pw_instance: Any = None
_browser_instance: Any = None
_browser_lock = asyncio.Lock()


class PdfEngineUnavailableError(RuntimeError):
    """Wird geworfen, wenn keine lokale Headless-PDF-Engine verfügbar ist."""


def _find_system_browser_executable() -> str | None:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    for binary in ("chrome", "google-chrome", "chromium", "msedge"):
        found = shutil.which(binary)
        if found:
            return found
    return None


def get_pdf_capabilities() -> dict[str, Any]:
    has_playwright = bool(importlib.util.find_spec("playwright"))
    sys_browser = _find_system_browser_executable()
    if has_playwright:
        return {
            "direct_pdf": True,
            "engine": "playwright-chromium",
            "system_browser_found": bool(sys_browser),
        }
    if sys_browser:
        return {
            "direct_pdf": True,
            "engine": "local-chromium-cli",
            "system_browser_found": True,
        }
    return {
        "direct_pdf": False,
        "engine": "print-fallback",
        "system_browser_found": False,
    }


def sanitize_pdf_filename(raw_name: str | None) -> str:
    base = (raw_name or "Dossier.pdf").strip()
    if base.lower().endswith(".pdf"):
        base = base[:-4]
    cleaned = re.sub(r"[^A-Za-z0-9ÄÖÜäöüß _-]+", "", base).strip()
    cleaned = re.sub(r"\s+", "_", cleaned) or "Klienten_Dossier"
    cleaned = cleaned[:80]
    ascii_safe = (
        cleaned.replace("Ä", "Ae")
        .replace("Ö", "Oe")
        .replace("Ü", "Ue")
        .replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )
    ascii_safe = re.sub(r"[^A-Za-z0-9_-]+", "_", ascii_safe).strip("_") or "Klienten_Dossier"
    return f"{ascii_safe}.pdf"


def _strip_dangerous_markup(fragment: str) -> str:
    cleaned = _SCRIPT_TAG_RE.sub("", fragment)
    cleaned = _EVENT_ATTR_RE.sub("", cleaned)
    return cleaned


def _css_escape_string(text: str) -> str:
    return (text or "").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", " ")


def _load_inline_fonts_css() -> str:
    fonts_css_path = FONTS_DIR / "fonts.css"
    if not fonts_css_path.is_file():
        return ""
    css = fonts_css_path.read_text(encoding="utf-8")
    fonts_uri_base = FONTS_DIR.resolve().as_uri().rstrip("/")

    def _rewrite_url(match: re.Match[str]) -> str:
        rel = match.group(1).strip().strip("'\"")
        if rel.startswith(("http://", "https://", "data:", "file://")):
            return f"url('{rel}')"
        rel_clean = rel.lstrip("./")
        return f"url('{fonts_uri_base}/{rel_clean}')"

    return re.sub(r"url\(([^)]+)\)", _rewrite_url, css)


def _load_dossier_css() -> str:
    if not DOSSIER_CSS_PATH.is_file():
        return ""
    return DOSSIER_CSS_PATH.read_text(encoding="utf-8")


def build_standalone_pdf_document(
    body_html: str,
    title: str,
    theme: str = "parchment",
    *,
    practice_name: str = "Himmelsarchiv",
    practice_contact: str = "",
    page_margins: str = "normal",
    show_page_numbers: bool = True,
    show_running_header: bool = True,
    include_css_page_boxes: bool = False,
) -> str:
    safe_body = _strip_dangerous_markup(body_html)
    fonts_css = _load_inline_fonts_css()
    dossier_css = _load_dossier_css()
    safe_title = html_lib.escape(title or "Persönliches Astrologie-Dossier")
    bg_color = "#fffdf8" if theme == "parchment" else "#fdfcf9" if theme == "editorial" else "#ffffff"
    margin_mm = {"narrow": "12mm", "normal": "16mm", "wide": "22mm"}.get(page_margins, "16mm")

    paged_media_css = ""
    if include_css_page_boxes:
        top_mm = "20mm" if show_running_header else margin_mm
        bottom_mm = "20mm" if show_page_numbers else margin_mm
        p_name_css = _css_escape_string((practice_name or "Himmelsarchiv").strip()[:80])
        title_css = _css_escape_string((title or "Astrologie-Dossier").strip()[:80])
        footer_left_css = _css_escape_string((practice_contact or practice_name or "Himmelsarchiv").strip()[:80])
        header_boxes = (
            f"""
            @top-left {{
              content: "{p_name_css}";
              font-family: "Plus Jakarta Sans", Georgia, serif;
              font-size: 7.5pt;
              color: #7a6d58;
            }}
            @top-right {{
              content: "{title_css}";
              font-family: "Plus Jakarta Sans", Georgia, serif;
              font-size: 7.5pt;
              color: #7a6d58;
            }}"""
            if show_running_header
            else ""
        )
        footer_boxes = (
            f"""
            @bottom-left {{
              content: "{footer_left_css}";
              font-family: "Plus Jakarta Sans", Georgia, serif;
              font-size: 7.5pt;
              color: #7a6d58;
            }}
            @bottom-right {{
              content: "Seite " counter(page) " von " counter(pages);
              font-family: "Plus Jakarta Sans", Georgia, serif;
              font-size: 7.5pt;
              color: #7a6d58;
            }}"""
            if show_page_numbers
            else ""
        )
        paged_media_css = f"""
        @page {{
          size: A4 portrait;
          margin: {top_mm} {margin_mm} {bottom_mm} {margin_mm};
          {header_boxes}
          {footer_boxes}
        }}
        @page :first {{
          margin: {margin_mm};
          @top-left {{ content: none; }}
          @top-right {{ content: none; }}
          @bottom-left {{ content: none; }}
          @bottom-right {{ content: none; }}
        }}
        """

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --sans: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --serif: "Cormorant Garamond", Georgia, serif;
      --display: "Cinzel", Georgia, serif;
      --mono: "JetBrains Mono", Consolas, monospace;
    }}
    {fonts_css}
    {dossier_css}
    {paged_media_css}
    html, body {{
      margin: 0;
      padding: 0;
      background: {bg_color};
      color: #1c1914;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .ds-doc-root {{
      width: 100%;
      box-sizing: border-box;
    }}
    .ds-print-cover {{
      box-shadow: none !important;
      margin-bottom: 0 !important;
    }}
  </style>
</head>
<body>
  {safe_body}
</body>
</html>"""


async def _get_or_launch_playwright_browser() -> Any:
    global _pw_instance, _browser_instance
    async with _browser_lock:
        if _browser_instance is not None:
            try:
                if _browser_instance.is_connected():
                    return _browser_instance
            except Exception:
                _browser_instance = None

        from playwright.async_api import async_playwright

        if _pw_instance is None:
            _pw_instance = await async_playwright().start()

        launch_args = ["--no-sandbox", "--disable-gpu", "--font-render-hinting=none"]
        try:
            _browser_instance = await _pw_instance.chromium.launch(headless=True, args=launch_args)
            return _browser_instance
        except Exception:
            sys_exe = _find_system_browser_executable()
            if not sys_exe:
                raise PdfEngineUnavailableError("Kein Chromium-Binary verfügbar.")
            _browser_instance = await _pw_instance.chromium.launch(
                headless=True,
                executable_path=sys_exe,
                args=launch_args,
            )
            return _browser_instance


async def close_pdf_engine() -> None:
    global _pw_instance, _browser_instance
    async with _browser_lock:
        if _browser_instance is not None:
            try:
                await _browser_instance.close()
            except Exception:
                pass
            _browser_instance = None
        if _pw_instance is not None:
            try:
                await _pw_instance.stop()
            except Exception:
                pass
            _pw_instance = None


def _render_via_local_chromium_cli_sync(full_html: str, browser_exe: str) -> bytes:
    with tempfile.TemporaryDirectory(prefix="himmelsarchiv_pdf_") as tmpdir:
        tmp = Path(tmpdir)
        html_path = tmp / "dossier.html"
        pdf_path = tmp / "dossier.pdf"
        user_data_dir = tmp / "profile"
        html_path.write_text(full_html, encoding="utf-8")

        cmd = [
            browser_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-extensions",
            "--disable-background-networking",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={user_data_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if not pdf_path.is_file() or pdf_path.stat().st_size < 100:
            detail = (result.stderr or result.stdout or "").strip()[-400:]
            raise RuntimeError(f"Lokaler Chromium-PDF-Renderer lieferte keine Datei (rc={result.returncode}): {detail}")
        return pdf_path.read_bytes()


async def render_dossier_html_to_pdf(
    *,
    body_html: str,
    title: str = "Persönliches Astrologie-Dossier",
    theme: str = "parchment",
    practice_name: str = "Himmelsarchiv",
    practice_contact: str = "",
    page_margins: str = "normal",
    show_page_numbers: bool = True,
    show_running_header: bool = True,
) -> bytes:
    if not body_html or not body_html.strip():
        raise ValueError("Dossier-HTML darf nicht leer sein.")

    has_playwright = bool(importlib.util.find_spec("playwright"))
    if has_playwright:
        margin_mm = {"narrow": "12mm", "normal": "16mm", "wide": "22mm"}.get(page_margins, "16mm")
        top_mm = "20mm" if show_running_header else margin_mm
        bottom_mm = "20mm" if show_page_numbers else margin_mm
        full_html = build_standalone_pdf_document(body_html=body_html, title=title, theme=theme)
        browser = await _get_or_launch_playwright_browser()
        context = await browser.new_context(viewport={"width": 1024, "height": 1448})
        try:
            page = await context.new_page()
            await page.set_content(full_html, wait_until="load")
            try:
                await page.evaluate("() => document.fonts && document.fonts.ready")
            except Exception:
                pass

            safe_practice = html_lib.escape((practice_name or "Himmelsarchiv").strip()[:80])
            safe_title = html_lib.escape((title or "Astrologie-Dossier").strip()[:80])
            safe_contact = html_lib.escape((practice_contact or "").strip()[:80])

            header_tpl = (
                f'<div style="width:100%;font-size:7.5pt;color:#7a6d58;padding:0 {margin_mm};'
                f'display:flex;justify-content:space-between;font-family:Georgia,serif;">'
                f'<span>{safe_practice}</span><span>{safe_title}</span></div>'
                if show_running_header
                else "<div></div>"
            )
            footer_left = safe_contact or safe_practice
            footer_tpl = (
                f'<div style="width:100%;font-size:7.5pt;color:#7a6d58;padding:0 {margin_mm};'
                f'display:flex;justify-content:space-between;font-family:Georgia,serif;">'
                f'<span>{footer_left}</span>'
                f'<span>Seite <span class="pageNumber"></span> von <span class="totalPages"></span></span></div>'
                if show_page_numbers
                else "<div></div>"
            )

            return await page.pdf(
                format="A4",
                print_background=True,
                display_header_footer=bool(show_running_header or show_page_numbers),
                header_template=header_tpl,
                footer_template=footer_tpl,
                margin={"top": top_mm, "bottom": bottom_mm, "left": margin_mm, "right": margin_mm},
            )
        finally:
            await context.close()

    sys_exe = _find_system_browser_executable()
    if sys_exe:
        full_html = build_standalone_pdf_document(
            body_html=body_html,
            title=title,
            theme=theme,
            practice_name=practice_name,
            practice_contact=practice_contact,
            page_margins=page_margins,
            show_page_numbers=show_page_numbers,
            show_running_header=show_running_header,
            include_css_page_boxes=True,
        )
        return await asyncio.to_thread(_render_via_local_chromium_cli_sync, full_html, sys_exe)

    raise PdfEngineUnavailableError(
        "Weder Playwright noch ein lokaler Chrome/Edge-Browser wurde gefunden."
    )
