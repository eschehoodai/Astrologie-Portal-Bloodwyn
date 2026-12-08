/* ============================================================================
 * HIMMELSARCHIV — Dossier-Dokumenten-Engine, Block-Modell & Baustein-Bibliothek
 * 100 % lokal, zero-dependency, XSS-bereinigt
 * ============================================================================ */

window.DossierBlocks = (() => {
  const PRACTICE_STORAGE_KEY = "himmelsarchiv_practice_v1";
  const SNIPPETS_STORAGE_KEY = "himmelsarchiv_dossier_snippets_v1";
  const LAST_DRAFT_STORAGE_KEY = "himmelsarchiv_dossier_last_draft_v1";

  const CORE_MODULE_DEFS = [
    { id: "western", label: "Westliches Horoskop (Radix, Planeten & Aspekte)" },
    { id: "transits", label: "Transite & 12-Monats-Langsamläufer-Vorschau" },
    { id: "progressions", label: "Progressionen, Sonnenbogen & Solar Return" },
    { id: "synastry", label: "Synastrie & Beziehungs-Resonanz" },
    { id: "cosmic_compass", label: "Kosmisch-Biologischer Berater-Kompass" },
  ];

  const DEFAULT_SNIPPETS = [
    {
      id: "snip_welcome",
      category: "Einstieg",
      title: "Begrüßung Erstberatung",
      blockType: "richtext",
      heading: "Willkommen zu Ihrem persönlichen Dossier",
      html: "<p>Dieses Dossier fasst die zentralen Themen, symbolischen Muster und Impulse unseres gemeinsamen Gesprächs zusammen. Betrachten Sie die Texte als Einladung zur eigenen Reflexion — sie beschreiben Entwicklungsräume und Stärken, keine festgelegten Schicksale.</p>",
      builtin: true,
    },
    {
      id: "snip_methodology",
      category: "Methodik",
      title: "Hinweis: Keine Zukunftsprognose",
      blockType: "callout",
      tone: "sage",
      heading: "Methodischer Hinweis zur astrologischen Beratung",
      html: "<p>Astrologische Symbolik beschreibt Zeitqualitäten, innere Dynamiken und Lernfelder — sie macht <strong>keine deterministischen Vorhersagen</strong> und ersetzt weder eigene Entscheidungen noch medizinische, rechtliche oder therapeutische Beratung.</p>",
      builtin: true,
    },
    {
      id: "snip_reflection",
      category: "Reflexion",
      title: "Reflexionsfragen-Box",
      blockType: "callout",
      tone: "brass",
      heading: "Impulse & Reflexionsfragen für die kommenden Wochen",
      html: "<ul><li>Welches Thema aus diesem Dossier hat spontan am stärksten in Ihnen nachgeklungen?</li><li>Wo spüren Sie aktuell den Wunsch nach mehr Raum, Klarheit oder Veränderung?</li><li>Welcher kleine, konkrete Schritt fühlt sich in den nächsten 14 Tagen stimmig an?</li></ul>",
      builtin: true,
    },
    {
      id: "snip_key_insight",
      category: "Impuls",
      title: "Hervorgehobene Kern-Erkenntnis",
      blockType: "callout",
      tone: "slate",
      heading: "Zentraler Fokus unserer Sitzung",
      html: "<p>Notieren Sie hier den wichtigsten roten Faden oder ein prägnantes Zitat aus dem Gespräch mit der Klientin oder dem Klienten.</p>",
      builtin: true,
    },
    {
      id: "snip_followup",
      category: "Abschluss",
      title: "Einladung zum Folgetermin",
      blockType: "richtext",
      heading: "Ausblick & weitere Begleitung",
      html: "<p>Lassen Sie die Impulse dieses Dossiers in Ruhe auf sich wirken. Wenn sich in den nächsten Wochen neue Fragen ergeben oder Sie einzelne Zeitqualitäten vertiefen möchten, begleite ich Sie sehr gern in einem Folgetermin.</p>",
      builtin: true,
    },
    {
      id: "snip_solidar",
      category: "Praxis",
      title: "Solidar-Praxis-Hinweis",
      blockType: "callout",
      tone: "sage",
      heading: "Solidarische Praxis · Zugang für alle",
      html: "<p>Diese Auswertung wurde im Rahmen unseres solidarischen Praxis-Modells kostenfrei oder beitragsreduziert bereitgestellt, weil fundierte Orientierung kein Privileg sein sollte.</p>",
      builtin: true,
    },
    {
      id: "snip_freetext",
      category: "Struktur",
      title: "Freier Textbaustein",
      blockType: "richtext",
      heading: "Eigener Abschnitt",
      html: "<p>Hier können Sie eigene Beobachtungen, Empfehlungen oder Gesprächsergebnisse ergänzen.</p>",
      builtin: true,
    },
    {
      id: "snip_signature",
      category: "Abschluss",
      title: "Berater-Signatur & Abschluss",
      blockType: "signature",
      greeting: "Mit herzlichen Grüßen & den besten Wünschen für Ihren Weg",
      signerName: "",
      signerRole: "Astrologische Beratung",
      dateLine: "",
      builtin: true,
    },
  ];

  function uid(prefix = "id") {
    const rand = Math.random().toString(36).slice(2, 8);
    return `${prefix}_${Date.now().toString(36)}_${rand}`;
  }

  function esc(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  /* --------------------------------------------------------------------------
   * Praxis-Branding & Einstellungen (localStorage, rückwärtskompatibel)
   * -------------------------------------------------------------------------- */
  function loadPracticeBranding() {
    try {
      const raw = JSON.parse(localStorage.getItem(PRACTICE_STORAGE_KEY) || "{}") || {};
      return {
        practiceName: String(raw.practiceName || ""),
        practiceSubtitle: String(raw.practiceSubtitle || ""),
        practiceContact: String(raw.practiceContact || ""),
        logoDataUrl: String(raw.logoDataUrl || ""),
        footerNote: String(raw.footerNote || "Präzisionsephemeriden Swiss Ephemeris / NASA JPL"),
        signatureGreeting: String(raw.signatureGreeting || "Mit herzlichen Grüßen & den besten Wünschen"),
        signatureName: String(raw.signatureName || ""),
        signatureRole: String(raw.signatureRole || "Astrologische Beratung"),
        dossierTheme: ["parchment", "modern", "editorial"].includes(raw.dossierTheme)
          ? raw.dossierTheme
          : "parchment",
        fontScale: ["compact", "normal", "generous"].includes(raw.fontScale) ? raw.fontScale : "normal",
        pageMargins: ["narrow", "normal", "wide"].includes(raw.pageMargins) ? raw.pageMargins : "normal",
      };
    } catch {
      return {
        practiceName: "",
        practiceSubtitle: "",
        practiceContact: "",
        logoDataUrl: "",
        footerNote: "Präzisionsephemeriden Swiss Ephemeris / NASA JPL",
        signatureGreeting: "Mit herzlichen Grüßen & den besten Wünschen",
        signatureName: "",
        signatureRole: "Astrologische Beratung",
        dossierTheme: "parchment",
        fontScale: "normal",
        pageMargins: "normal",
      };
    }
  }

  function savePracticeBranding(patch) {
    try {
      const prev = JSON.parse(localStorage.getItem(PRACTICE_STORAGE_KEY) || "{}") || {};
      localStorage.setItem(PRACTICE_STORAGE_KEY, JSON.stringify({ ...prev, ...patch }));
    } catch {}
  }

  function getLastDraftId() {
    try {
      return localStorage.getItem(LAST_DRAFT_STORAGE_KEY) || "";
    } catch {
      return "";
    }
  }

  function setLastDraftId(id) {
    try {
      if (id) localStorage.setItem(LAST_DRAFT_STORAGE_KEY, id);
      else localStorage.removeItem(LAST_DRAFT_STORAGE_KEY);
    } catch {}
  }

  /* --------------------------------------------------------------------------
   * Baustein-Bibliothek (Standard + Eigene Bausteine)
   * -------------------------------------------------------------------------- */
  function loadCustomSnippets() {
    try {
      const parsed = JSON.parse(localStorage.getItem(SNIPPETS_STORAGE_KEY) || "[]");
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveCustomSnippet(snippet) {
    const list = loadCustomSnippets();
    const item = {
      id: snippet.id || uid("snip"),
      category: String(snippet.category || "Eigene").trim() || "Eigene",
      title: String(snippet.title || "Eigener Baustein").trim() || "Eigener Baustein",
      blockType: snippet.blockType || "richtext",
      tone: snippet.tone || "brass",
      heading: String(snippet.heading || ""),
      html: sanitizeRichHtml(snippet.html || "<p></p>"),
      greeting: snippet.greeting || "",
      signerName: snippet.signerName || "",
      signerRole: snippet.signerRole || "",
      builtin: false,
      updatedAt: new Date().toISOString(),
    };
    const idx = list.findIndex((s) => s.id === item.id);
    if (idx >= 0) list[idx] = item;
    else list.unshift(item);
    try {
      localStorage.setItem(SNIPPETS_STORAGE_KEY, JSON.stringify(list));
    } catch {}
    return item;
  }

  function deleteCustomSnippet(id) {
    const next = loadCustomSnippets().filter((s) => s.id !== id);
    try {
      localStorage.setItem(SNIPPETS_STORAGE_KEY, JSON.stringify(next));
    } catch {}
    return next;
  }

  function getAllSnippets() {
    return [...loadCustomSnippets(), ...DEFAULT_SNIPPETS];
  }

  /* --------------------------------------------------------------------------
   * HTML-Sanitizer für ContentEditable & Paste (Whitelist-basiert)
   * -------------------------------------------------------------------------- */
  const ALLOWED_TAGS = new Set([
    "P",
    "BR",
    "STRONG",
    "B",
    "EM",
    "I",
    "U",
    "UL",
    "OL",
    "LI",
    "H3",
    "H4",
    "BLOCKQUOTE",
    "HR",
    "SPAN",
  ]);

  function sanitizeRichHtml(rawHtml) {
    const str = String(rawHtml ?? "").trim();
    if (!str) return "<p></p>";
    try {
      const parser = new DOMParser();
      const doc = parser.parseFromString(`<div>${str}</div>`, "text/html");
      const root = doc.body.firstElementChild;
      if (!root) return `<p>${esc(str)}</p>`;

      function walk(node) {
        if (node.nodeType === Node.TEXT_NODE) {
          return esc(node.nodeValue || "");
        }
        if (node.nodeType !== Node.ELEMENT_NODE) return "";
        const tag = node.tagName.toUpperCase();
        if (["SCRIPT", "STYLE", "IFRAME", "OBJECT", "EMBED", "FORM", "INPUT"].includes(tag)) {
          return "";
        }
        const children = Array.from(node.childNodes).map(walk).join("");
        if (tag === "DIV") {
          return children.trim() ? `<p>${children}</p>` : "";
        }
        if (tag === "H1" || tag === "H2") {
          return children.trim() ? `<h3>${children}</h3>` : "";
        }
        if (tag === "BR") return "<br/>";
        if (tag === "HR") return "<hr/>";
        if (!ALLOWED_TAGS.has(tag)) {
          return children;
        }
        const lower = tag === "B" ? "strong" : tag === "I" ? "em" : tag.toLowerCase();
        return `<${lower}>${children}</${lower}>`;
      }

      const cleaned = Array.from(root.childNodes).map(walk).join("").trim();
      if (!cleaned) return "<p></p>";
      if (!/^<(p|ul|ol|h3|h4|blockquote|hr)/i.test(cleaned)) {
        return `<p>${cleaned}</p>`;
      }
      return cleaned;
    } catch {
      return `<p>${esc(str)}</p>`;
    }
  }

  function stripHtmlToText(html) {
    try {
      const div = document.createElement("div");
      div.innerHTML = String(html || "");
      return (div.textContent || "").replace(/\s+/g, " ").trim();
    } catch {
      return String(html || "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
    }
  }

  /* --------------------------------------------------------------------------
   * Block- & Dokument-Factories
   * -------------------------------------------------------------------------- */
  function createBlock(type, overrides = {}) {
    const base = {
      id: overrides.id || uid("blk"),
      type,
      visible: overrides.visible !== undefined ? Boolean(overrides.visible) : true,
      pageBreakBefore: Boolean(overrides.pageBreakBefore),
      edited: Boolean(overrides.edited),
      custom: Boolean(overrides.custom),
    };

    if (type === "richtext") {
      const html = sanitizeRichHtml(overrides.html || "<p>Neuer Textabschnitt…</p>");
      return {
        ...base,
        heading: String(overrides.heading ?? ""),
        html,
        sourceOriginalHtml: overrides.sourceOriginalHtml !== undefined ? overrides.sourceOriginalHtml : html,
      };
    }
    if (type === "callout") {
      const html = sanitizeRichHtml(overrides.html || "<p>Impuls oder Reflexionsfrage…</p>");
      return {
        ...base,
        tone: ["brass", "sage", "slate"].includes(overrides.tone) ? overrides.tone : "brass",
        heading: String(overrides.heading ?? "Reflexions-Impuls"),
        html,
        sourceOriginalHtml: overrides.sourceOriginalHtml !== undefined ? overrides.sourceOriginalHtml : html,
      };
    }
    if (type === "heading") {
      return {
        ...base,
        text: String(overrides.text || "Zwischenüberschrift"),
        subtitle: String(overrides.subtitle || ""),
      };
    }
    if (type === "chart_svg") {
      return {
        ...base,
        caption: String(overrides.caption || "Astronomische Grafik"),
        size: ["compact", "medium", "large"].includes(overrides.size) ? overrides.size : "medium",
        svgMarkup: String(overrides.svgMarkup || ""),
      };
    }
    if (type === "data_table") {
      return {
        ...base,
        title: String(overrides.title || "Datenübersicht"),
        columns: Array.isArray(overrides.columns) ? overrides.columns.map(String) : ["Faktor", "Wert"],
        rows: Array.isArray(overrides.rows)
          ? overrides.rows.map((r) => ({
              id: r.id || uid("row"),
              visible: r.visible !== undefined ? Boolean(r.visible) : true,
              cells: Array.isArray(r.cells) ? r.cells.map((c) => String(c ?? "")) : [],
            }))
          : [],
        note: String(overrides.note || ""),
      };
    }
    if (type === "signature") {
      const branding = loadPracticeBranding();
      return {
        ...base,
        greeting: String(overrides.greeting ?? branding.signatureGreeting),
        signerName: String(overrides.signerName ?? (branding.signatureName || branding.practiceName || "Ihre Beratung")),
        signerRole: String(overrides.signerRole ?? branding.signatureRole),
        dateLine: String(overrides.dateLine ?? new Date().toLocaleDateString("de-DE")),
      };
    }
    if (type === "page_break") {
      return {
        ...base,
        label: String(overrides.label || "Manueller Seitenumbruch"),
      };
    }
    if (type === "divider") {
      return {
        ...base,
        style: overrides.style || "ornament",
      };
    }
    return {
      ...base,
      type: "richtext",
      heading: String(overrides.heading || ""),
      html: sanitizeRichHtml(overrides.html || "<p></p>"),
      sourceOriginalHtml: sanitizeRichHtml(overrides.html || "<p></p>"),
    };
  }

  function createChapter(title, sourceModule = null, blocks = [], overrides = {}) {
    return {
      id: overrides.id || uid("ch"),
      sourceModule: sourceModule || null,
      title: String(title || "Neues Kapitel"),
      subtitle: String(overrides.subtitle || ""),
      visible: overrides.visible !== undefined ? Boolean(overrides.visible) : true,
      pageBreakBefore: overrides.pageBreakBefore !== undefined ? Boolean(overrides.pageBreakBefore) : true,
      blocks: Array.isArray(blocks) ? blocks : [],
    };
  }

  function createBlockFromSnippet(snippet) {
    if (!snippet) return createBlock("richtext", { custom: true });
    if (snippet.blockType === "signature") {
      return createBlock("signature", {
        greeting: snippet.greeting,
        signerName: snippet.signerName || undefined,
        signerRole: snippet.signerRole,
        custom: true,
        edited: true,
      });
    }
    if (snippet.blockType === "callout") {
      return createBlock("callout", {
        tone: snippet.tone || "brass",
        heading: snippet.heading || snippet.title,
        html: snippet.html,
        custom: true,
        edited: true,
      });
    }
    return createBlock("richtext", {
      heading: snippet.heading || snippet.title,
      html: snippet.html,
      custom: true,
      edited: true,
    });
  }

  function getPerspectiveLabel(perspective) {
    return perspective === "counselor"
      ? "Internes Berater-Briefing · System-Synthese & Gesprächsleitfaden"
      : "Klienten-Handout · Nicht-vorhersagende Impulse & Reflexionsfragen";
  }

  function createEmptyDocument(context = {}) {
    const branding = loadPracticeBranding();
    const perspective = context.perspective === "counselor" ? "counselor" : "client_handout";
    const clientName = context.clientName || "Klient:in";
    const birthLine = context.birthLine || "Aktuelles Beratungs-Datum";

    return {
      schemaVersion: 1,
      id: uid("dos"),
      name: `${clientName} · ${new Date().toLocaleDateString("de-DE")}`,
      clientId: context.clientId || null,
      clientSnapshot: {
        displayName: clientName,
        birthLine,
        intakeQuestion: context.intakeQuestion || "",
      },
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      settings: {
        theme: branding.dossierTheme || "parchment",
        fontScale: branding.fontScale || "normal",
        pageMargins: branding.pageMargins || "normal",
        perspective,
        showToc: true,
        showPageNumbers: true,
        showRunningHeader: true,
        solidarBadge: false,
      },
      branding: {
        practiceName: branding.practiceName || "Himmelsarchiv · Astrologische Beratung",
        practiceSubtitle: branding.practiceSubtitle || "",
        practiceContact: branding.practiceContact || "",
        logoDataUrl: branding.logoDataUrl || "",
        footerNote: branding.footerNote || "Präzisionsephemeriden Swiss Ephemeris / NASA JPL",
      },
      cover: {
        edition: context.edition || "Erstberatung",
        kickerOverride: "",
        title: context.title || "Persönliches Astrologie-Dossier",
        subtitle: getPerspectiveLabel(perspective),
        recipientLabel: "Erstellt für",
        recipientName: clientName,
        birthLine,
        dateLine: `Erstellt am ${new Date().toLocaleDateString("de-DE")}`,
        introHeading: "Persönliche Einleitung der Beratung",
        introHtml: context.intakeQuestion
          ? `<p><strong>Anliegen &amp; Fokus:</strong> ${esc(context.intakeQuestion)}</p>`
          : "<p></p>",
      },
      chapters: [],
    };
  }

  /* --------------------------------------------------------------------------
   * Markdown & HTML -> Einzelne bearbeitbare Blöcke zerlegen
   * -------------------------------------------------------------------------- */
  const CALLOUT_HEADING_RE = /reflexion|leitfrage|gespräch|impuls|hinweis|frage|einladung|praxis|tipp|fokus|achtung/i;

  function formatInlineMarkdown(line) {
    return esc(line)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*])\*([^*]+?)\*(?!\*)/g, "$1<em>$2</em>");
  }

  function linesToRichHtml(lines) {
    const out = [];
    let inUl = false;
    let inOl = false;

    const closeLists = () => {
      if (inUl) {
        out.push("</ul>");
        inUl = false;
      }
      if (inOl) {
        out.push("</ol>");
        inOl = false;
      }
    };

    for (const raw of lines) {
      const line = String(raw || "").trim();
      if (!line || /^[-*_]{3,}$/.test(line)) {
        closeLists();
        continue;
      }
      if (line.startsWith("#### ")) {
        closeLists();
        out.push(`<h4>${formatInlineMarkdown(line.slice(5).trim())}</h4>`);
      } else if (line.startsWith("### ")) {
        closeLists();
        out.push(`<h3>${formatInlineMarkdown(line.slice(4).trim())}</h3>`);
      } else if (line.startsWith("> ")) {
        closeLists();
        out.push(`<blockquote>${formatInlineMarkdown(line.slice(2).trim())}</blockquote>`);
      } else if (/^[-*•]\s+/.test(line)) {
        if (inOl) {
          out.push("</ol>");
          inOl = false;
        }
        if (!inUl) {
          out.push("<ul>");
          inUl = true;
        }
        out.push(`<li>${formatInlineMarkdown(line.replace(/^[-*•]\s+/, ""))}</li>`);
      } else if (/^\d+\.\s+/.test(line)) {
        if (inUl) {
          out.push("</ul>");
          inUl = false;
        }
        if (!inOl) {
          out.push("<ol>");
          inOl = true;
        }
        out.push(`<li>${formatInlineMarkdown(line.replace(/^\d+\.\s+/, ""))}</li>`);
      } else {
        closeLists();
        out.push(`<p>${formatInlineMarkdown(line)}</p>`);
      }
    }
    closeLists();
    return sanitizeRichHtml(out.join(""));
  }

  function markdownToBlocks(mdText) {
    const text = String(mdText || "").trim();
    if (!text) return [];
    const rawLines = text.split(/\r?\n/);
    const sections = [];
    let cur = { heading: "", lines: [] };

    for (const line of rawLines) {
      const trimmed = line.trim();
      if (/^#{1,2}\s+/.test(trimmed)) {
        if (cur.heading || cur.lines.some((l) => l.trim())) {
          sections.push(cur);
        }
        cur = {
          heading: trimmed.replace(/^#{1,2}\s+/, "").replace(/\*\*/g, "").trim(),
          lines: [],
        };
      } else {
        cur.lines.push(line);
      }
    }
    if (cur.heading || cur.lines.some((l) => l.trim())) {
      sections.push(cur);
    }

    return sections
      .map((sec) => {
        const html = linesToRichHtml(sec.lines);
        if (!stripHtmlToText(html) && !sec.heading) return null;
        const isCallout = CALLOUT_HEADING_RE.test(sec.heading);
        return createBlock(isCallout ? "callout" : "richtext", {
          heading: sec.heading,
          tone: /hinweis|methodik|praxis/i.test(sec.heading) ? "sage" : "brass",
          html,
          sourceOriginalHtml: html,
          edited: false,
          custom: false,
        });
      })
      .filter(Boolean);
  }

  function htmlToBlocks(rawHtml) {
    const str = String(rawHtml || "").trim();
    if (!str) return [];
    try {
      const parser = new DOMParser();
      const doc = parser.parseFromString(`<div>${str}</div>`, "text/html");
      const root = doc.body.firstElementChild;
      if (!root) return [];

      const cards = Array.from(root.querySelectorAll(":scope > .ai-section-card"));
      if (cards.length) {
        return cards
          .map((card) => {
            const h = card.querySelector("h2, h3, h4");
            const heading = h ? h.textContent.trim() : "";
            const clone = card.cloneNode(true);
            const firstH = clone.querySelector("h2, h3, h4");
            if (firstH) firstH.remove();
            const html = sanitizeRichHtml(clone.innerHTML);
            if (!stripHtmlToText(html) && !heading) return null;
            const isCallout = CALLOUT_HEADING_RE.test(heading);
            return createBlock(isCallout ? "callout" : "richtext", {
              heading,
              tone: /hinweis|methodik|praxis/i.test(heading) ? "sage" : "brass",
              html,
              sourceOriginalHtml: html,
              edited: false,
              custom: false,
            });
          })
          .filter(Boolean);
      }

      const blocks = [];
      let curHeading = "";
      let curParts = [];
      const flush = () => {
        const joined = curParts.join("").trim();
        if (!joined && !curHeading) return;
        const html = sanitizeRichHtml(joined || "<p></p>");
        const isCallout = CALLOUT_HEADING_RE.test(curHeading);
        blocks.push(
          createBlock(isCallout ? "callout" : "richtext", {
            heading: curHeading,
            tone: "brass",
            html,
            sourceOriginalHtml: html,
            edited: false,
            custom: false,
          })
        );
        curHeading = "";
        curParts = [];
      };

      Array.from(root.childNodes).forEach((node) => {
        if (node.nodeType === Node.ELEMENT_NODE && (node.tagName === "H2" || node.tagName === "H3")) {
          flush();
          curHeading = node.textContent.trim();
        } else if (node.nodeType === Node.ELEMENT_NODE) {
          curParts.push(node.outerHTML);
        } else if (node.nodeType === Node.TEXT_NODE && node.nodeValue.trim()) {
          curParts.push(`<p>${esc(node.nodeValue.trim())}</p>`);
        }
      });
      flush();
      return blocks;
    } catch {
      const html = sanitizeRichHtml(str);
      return [createBlock("richtext", { heading: "Auswertung", html, sourceOriginalHtml: html })];
    }
  }

  function extractInterpretationBlocks(modId, interpCache, fallbackDomId) {
    const cached = interpCache?.[modId];
    if (cached?.markdown) {
      const parsed = markdownToBlocks(cached.markdown);
      if (parsed.length) return parsed;
    }
    const domEl = fallbackDomId
      ? document.getElementById(fallbackDomId)
      : document.querySelector(`#view-${modId} .ai-content`);
    const rawHtml = domEl?.innerHTML?.trim() || cached?.html || "";
    if (rawHtml) {
      return htmlToBlocks(rawHtml);
    }
    return [];
  }

  /* --------------------------------------------------------------------------
   * Modul-Kapitel-Importer (alle 70 Module -> strukturierte Blöcke)
   * -------------------------------------------------------------------------- */
  function buildChapterFromModule(modId, label, cache, interpCache = {}) {
    const payload = cache?.[modId];
    if (!payload) return null;

    if (modId === "western") {
      const blocks = [];
      if (payload.moon_day_span?.span_text) {
        blocks.push(
          createBlock("callout", {
            tone: "sage",
            heading: "Geburtszeit-Hinweis (Mond-Tagesbogen)",
            html: `<p>${esc(payload.moon_day_span.span_text)}</p>`,
          })
        );
      }

      const svgNode = document.getElementById("radix-svg");
      if (svgNode) {
        blocks.push(
          createBlock("chart_svg", {
            caption: `Geburtshoroskop (Radix) · ${payload.house_system_name || "Placidus"}`,
            size: "medium",
            svgMarkup: svgNode.outerHTML,
          })
        );
      }

      const planetRows = (payload.planets || []).slice(0, 14).map((p) => ({
        id: uid("row"),
        visible: true,
        cells: [
          `${p.symbol || ""} ${p.name || ""}`.trim(),
          p.formatted || "—",
          payload.birth_time_unknown ? "—" : `Haus ${p.interpretation_house}`,
        ],
      }));
      if (planetRows.length) {
        blocks.push(
          createBlock("data_table", {
            title: "Planetenstellungen",
            columns: ["Gestirn", "Ekliptik-Position", "Haus"],
            rows: planetRows,
          })
        );
      }

      const rulerships = payload.rulerships || {};
      const metrics = payload.structure_metrics || {};
      const sensitivity = payload.time_sensitivity || {};
      const rulerRows = [
        ["Horoskopherrscher (AC / H1)", rulerships.chart_ruler?.summary],
        ["Berufungsherrscher (MC / H10)", rulerships.mc_ruler?.summary],
        ["Begegnungsherrscher (DC / H7)", rulerships.dc_ruler?.summary],
        ["Herkunftsherrscher (IC / H4)", rulerships.ic_ruler?.summary],
        ["Sonnen-Dispositor", rulerships.sun_dispositor?.summary],
        ["Mond-Dispositor", rulerships.moon_dispositor?.summary],
        [
          "Kreuze / Modalitäten",
          metrics.modalities?.length
            ? metrics.modalities.map((m) => `${m.modality} ${m.percent} %`).join(" · ")
            : null,
        ],
        ["Lunationsphase", metrics.lunation_phase?.summary],
        ["Mondknoten-Achse", metrics.lunar_nodes_axis?.summary],
        ["Geburtszeit-Sensitivität", sensitivity.summary],
      ]
        .filter(([, val]) => Boolean(val))
        .map(([k, v]) => ({ id: uid("row"), visible: true, cells: [k, String(v)] }));

      if (rulerRows.length) {
        blocks.push(
          createBlock("data_table", {
            title: "Struktur-Signatur & Häuserherrscher",
            columns: ["Faktor", "Berechnung / Brücke"],
            rows: rulerRows,
          })
        );
      }

      const textBlocks = extractInterpretationBlocks("western", interpCache, "ai-content");
      blocks.push(...textBlocks);
      return createChapter(
        `Geburtshoroskop (Radix) · ${payload.house_system_name || "Placidus"}`,
        "western",
        blocks,
        { subtitle: "Planeten, Häuserherrscher & System-Synthese" }
      );
    }

    if (modId === "transits") {
      const tr = payload.transits || {};
      const slow = tr.slow_year || {};
      const blocks = [];

      const activeRows = (slow.active_now || []).slice(0, 10).map((a) => ({
        id: uid("row"),
        visible: true,
        cells: [
          `${a.outer_symbol || ""} ${a.outer_name || ""}`.trim(),
          `${a.symbol || ""} ${a.name || ""}`.trim(),
          `${a.inner_symbol || ""} ${a.inner_name || ""}`.trim(),
          `${a.orb}°`,
        ],
      }));
      blocks.push(
        createBlock("data_table", {
          title: "Aktuell wirksame Langsamläufer (Jupiter–Pluto)",
          columns: ["Transit", "Aspekt", "Natal", "Orbis"],
          rows: activeRows.length
            ? activeRows
            : [{ id: uid("row"), visible: true, cells: ["—", "Keine engen Langsamläufer im 2,5°-Orbis", "—", "—"] }],
        })
      );

      const upRows = (slow.upcoming_12m || []).slice(0, 16).map((u) => ({
        id: uid("row"),
        visible: true,
        cells: [
          String(u.utc_iso || "").slice(0, 10),
          `${u.transit_symbol || ""} ${u.transit_name || ""} ${u.aspect_symbol || ""} ${u.natal_symbol || ""} ${u.natal_name || ""}`.trim(),
          u.pass_label || "—",
        ],
      }));
      blocks.push(
        createBlock("data_table", {
          title: "Ausblick nächste 12 Monate",
          columns: ["Datum", "Exakter Transit", "Zyklus"],
          rows: upRows.length
            ? upRows
            : [{ id: uid("row"), visible: true, cells: ["—", "Keine exakten Langsamläufer-Übergänge", "—"] }],
        })
      );

      blocks.push(...extractInterpretationBlocks("transits", interpCache, "tr-ai-content"));
      return createChapter("12-Monats-Zeitqualität & Langsamläufer-Transite", "transits", blocks, {
        subtitle: "Aktive Zeitfenster & Entwicklungszyklen",
      });
    }

    if (modId === "progressions") {
      const pr = payload.progressions || {};
      const sr = pr.solar_return || {};
      const blocks = [
        createBlock("data_table", {
          title: `Solar Return ${sr.year || ""} — Eckdaten`,
          columns: ["Parameter", "Wert"],
          rows: [
            {
              id: uid("row"),
              visible: true,
              cells: [
                "Solar-Return-Zeitpunkt",
                sr.exact_utc_iso ? `${sr.exact_utc_iso.slice(0, 16).replace("T", " ")} UTC` : "—",
              ],
            },
            { id: uid("row"), visible: true, cells: ["Solar-Aszendent", sr.angles?.AC?.formatted || "—"] },
            { id: uid("row"), visible: true, cells: ["SR-AC im Natal-Haus", String(sr.sr_ac_in_natal_house || "—")] },
          ],
        }),
        ...extractInterpretationBlocks("progressions", interpCache, "pr-ai-content"),
      ];
      return createChapter(`Progressionen & Solar Return ${sr.year || ""}`, "progressions", blocks, {
        subtitle: "Jahresfokus & innere Reifungsprozesse",
      });
    }

    if (modId === "synastry") {
      const syn = payload.synastry || {};
      const blocks = [
        createBlock("data_table", {
          title: "Beziehungs-Eckdaten",
          columns: ["Faktor", "Wert"],
          rows: [
            { id: uid("row"), visible: true, cells: ["Resonanz-Index", `${syn.compatibility_score ?? "—"}/100`] },
            { id: uid("row"), visible: true, cells: ["Bezugsperson", payload.input?.partner_name || "Person B"] },
          ],
        }),
        ...extractInterpretationBlocks("synastry", interpCache, "syn-ai-content"),
      ];
      return createChapter("Synastrie & Beziehungs-Resonanz", "synastry", blocks, {
        subtitle: "Dynamiken, Ergänzungen & Gesprächsfelder",
      });
    }

    if (modId === "cosmic_compass") {
      const cc = payload.cosmic_compass || {};
      const blocks = [
        createBlock("data_table", {
          title: "Kosmisch-Biologischer Tageskompass",
          columns: ["Ebene", "Status & Impuls"],
          rows: [
            {
              id: uid("row"),
              visible: true,
              cells: ["Tagesresonanz", `${cc.overall_score ?? "—"}/100 (${cc.regime || "—"})`],
            },
            {
              id: uid("row"),
              visible: true,
              cells: ["Beratungsfenster", cc.optimal_consulting_window?.time_window || "—"],
            },
            {
              id: uid("row"),
              visible: true,
              cells: ["Mond", `${cc.layers?.moon?.impulse || "—"} · ${cc.layers?.moon?.phase || ""}`],
            },
            {
              id: uid("row"),
              visible: true,
              cells: [
                "Weltraumwetter",
                `Kp ${cc.layers?.cosmos?.kp_current ?? "—"} (${cc.layers?.cosmos?.level || "—"})`,
              ],
            },
          ],
        }),
        ...extractInterpretationBlocks("cosmic_compass", interpCache, null),
      ];
      return createChapter("Kosmisch-Biologischer Berater-Kompass", "cosmic_compass", blocks);
    }

    const section = document.getElementById(`view-${modId}`);
    const heading = section?.querySelector(".summary-hero-panel h2")?.textContent?.trim() || label || modId;
    const subheading = section?.querySelector(".summary-hero-panel .muted")?.textContent?.trim() || "";
    const blocks = [];

    if (section) {
      const heroRows = Array.from(section.querySelectorAll(".summary-hero-panel .pillar-card"))
        .slice(0, 8)
        .map((card) => {
          const t = card.querySelector("h3")?.textContent?.trim() || "";
          const pos = card.querySelector(".pillar-pos")?.textContent?.trim() || "";
          const desc = card.querySelector("p")?.textContent?.trim() || "";
          if (!t && !pos && !desc) return null;
          return {
            id: uid("row"),
            visible: true,
            cells: [t || "Faktor", [pos, desc].filter(Boolean).join(" — ") || "—"],
          };
        })
        .filter(Boolean);

      if (heroRows.length) {
        blocks.push(
          createBlock("data_table", {
            title: "Kern-Signatur",
            columns: ["Aspekt", "Ausprägung"],
            rows: heroRows,
          })
        );
      }

      const svgNode = section.querySelector("svg");
      if (svgNode) {
        blocks.push(
          createBlock("chart_svg", {
            caption: `${heading} — Darstellung`,
            size: "medium",
            svgMarkup: svgNode.outerHTML,
          })
        );
      }
    }

    blocks.push(...extractInterpretationBlocks(modId, interpCache, null));

    if (!blocks.length) {
      blocks.push(
        createBlock("richtext", {
          heading: "System-Notiz",
          html: "<p>Für dieses Modul liegt noch kein generierter Text vor. Erstellen Sie im Modul-Arbeitsbereich eine Auswertung oder fügen Sie eigene Hinweise hinzu.</p>",
        })
      );
    }

    return createChapter(heading, modId, blocks, { subtitle: subheading });
  }

  /* --------------------------------------------------------------------------
   * Edit-Schutz beim Aktualisieren / Perspektivwechsel eines Kapitels
   * -------------------------------------------------------------------------- */
  function mergeRefreshedChapter(existingChapter, freshChapter, overwriteEdited = false) {
    if (!existingChapter) return freshChapter;
    if (!freshChapter) return existingChapter;

    const preservedCustom = existingChapter.blocks.filter((b) => b.custom);
    const preservedEdited = overwriteEdited
      ? []
      : existingChapter.blocks.filter((b) => !b.custom && b.edited);

    const nextBlocks = [];
    const usedEditedIds = new Set();

    freshChapter.blocks.forEach((freshBlk) => {
      if (!overwriteEdited) {
        const match = preservedEdited.find(
          (eb) =>
            !usedEditedIds.has(eb.id) &&
            eb.type === freshBlk.type &&
            ((eb.heading && freshBlk.heading && eb.heading.toLowerCase() === freshBlk.heading.toLowerCase()) ||
              (eb.title && freshBlk.title && eb.title.toLowerCase() === freshBlk.title.toLowerCase()))
        );
        if (match) {
          usedEditedIds.add(match.id);
          nextBlocks.push({ ...match, sourceOriginalHtml: freshBlk.html || match.sourceOriginalHtml });
          return;
        }
      }
      nextBlocks.push(freshBlk);
    });

    preservedEdited.forEach((eb) => {
      if (!usedEditedIds.has(eb.id)) nextBlocks.push(eb);
    });
    preservedCustom.forEach((cb) => nextBlocks.push(cb));

    return {
      ...existingChapter,
      blocks: nextBlocks,
    };
  }

  /* --------------------------------------------------------------------------
   * Undo / Redo History-Stack
   * -------------------------------------------------------------------------- */
  function createHistory(limit = 50) {
    let past = [];
    let future = [];

    return {
      push(snapshot) {
        if (!snapshot) return;
        past.push(deepClone(snapshot));
        if (past.length > limit) past.shift();
        future = [];
      },
      undo(current) {
        if (!past.length) return null;
        if (current) future.push(deepClone(current));
        return past.pop();
      },
      redo(current) {
        if (!future.length) return null;
        if (current) past.push(deepClone(current));
        return future.pop();
      },
      canUndo: () => past.length > 0,
      canRedo: () => future.length > 0,
      clear() {
        past = [];
        future = [];
      },
    };
  }

  /* --------------------------------------------------------------------------
   * Dokument-Statistik (Seiten-Schätzung, Wörter, Kapitel, Blöcke)
   * -------------------------------------------------------------------------- */
  function computeDocStats(doc) {
    if (!doc) return { chapters: 0, blocks: 0, words: 0, estimatedPages: 1 };
    const visibleChapters = (doc.chapters || []).filter((c) => c.visible);
    let blockCount = 0;
    let words = stripHtmlToText(doc.cover?.introHtml || "").split(/\s+/).filter(Boolean).length;
    let pageBreaks = 0;

    visibleChapters.forEach((ch) => {
      if (ch.pageBreakBefore) pageBreaks += 1;
      (ch.blocks || []).forEach((b) => {
        if (!b.visible) return;
        blockCount += 1;
        if (b.pageBreakBefore || b.type === "page_break") pageBreaks += 1;
        if (b.html) words += stripHtmlToText(b.html).split(/\s+/).filter(Boolean).length;
        if (b.heading) words += b.heading.split(/\s+/).filter(Boolean).length;
        if (b.type === "data_table") {
          words += (b.rows || []).filter((r) => r.visible).length * 6;
        }
      });
    });

    const pagesByWords = Math.max(1, Math.ceil(words / 360));
    const estimatedPages = Math.max(1 + pageBreaks, pagesByWords);
    return {
      chapters: visibleChapters.length,
      blocks: blockCount,
      words,
      estimatedPages,
    };
  }

  /* --------------------------------------------------------------------------
   * Unified Print- & PDF-HTML-Renderer (100 % konsistent für PDF & Print)
   * -------------------------------------------------------------------------- */
  function renderBlockToPrintHtml(block) {
    if (!block || !block.visible) return "";
    const breakClass = block.pageBreakBefore ? " ds-page-break-before" : "";

    if (block.type === "page_break") {
      return `<div class="ds-print-page-break" aria-hidden="true"></div>`;
    }
    if (block.type === "divider") {
      return `<div class="ds-print-divider${breakClass}" aria-hidden="true"><span>&#10022;</span></div>`;
    }
    if (block.type === "heading") {
      return `
        <div class="ds-print-subheading${breakClass}">
          <h3>${esc(block.text)}</h3>
          ${block.subtitle ? `<p>${esc(block.subtitle)}</p>` : ""}
        </div>`;
    }
    if (block.type === "chart_svg") {
      if (!block.svgMarkup) return "";
      return `
        <figure class="ds-print-figure ds-svg-${esc(block.size || "medium")}${breakClass}">
          <div class="ds-print-radix-wrap">${block.svgMarkup}</div>
          ${block.caption ? `<figcaption>${esc(block.caption)}</figcaption>` : ""}
        </figure>`;
    }
    if (block.type === "data_table") {
      const visibleRows = (block.rows || []).filter((r) => r.visible);
      if (!visibleRows.length) return "";
      const head = (block.columns || []).map((c) => `<th>${esc(c)}</th>`).join("");
      const body = visibleRows
        .map((r) => `<tr>${(r.cells || []).map((cell) => `<td>${esc(cell)}</td>`).join("")}</tr>`)
        .join("");
      return `
        <div class="ds-print-table-block${breakClass}">
          ${block.title ? `<h3>${esc(block.title)}</h3>` : ""}
          <table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>
          ${block.note ? `<p class="ds-print-table-note">${esc(block.note)}</p>` : ""}
        </div>`;
    }
    if (block.type === "callout") {
      return `
        <aside class="ds-print-callout ds-tone-${esc(block.tone || "brass")}${breakClass}">
          ${block.heading ? `<h4>${esc(block.heading)}</h4>` : ""}
          <div class="ds-print-rich">${sanitizeRichHtml(block.html)}</div>
        </aside>`;
    }
    if (block.type === "signature") {
      return `
        <div class="ds-print-signature${breakClass}">
          ${block.greeting ? `<p class="ds-sig-greeting">${esc(block.greeting)}</p>` : ""}
          <div class="ds-sig-line"></div>
          <div class="ds-sig-meta">
            <strong>${esc(block.signerName || "")}</strong>
            ${block.signerRole ? `<span>${esc(block.signerRole)}</span>` : ""}
            ${block.dateLine ? `<span class="ds-sig-date">${esc(block.dateLine)}</span>` : ""}
          </div>
        </div>`;
    }

    return `
      <div class="ds-print-richtext${breakClass}">
        ${block.heading ? `<h3>${esc(block.heading)}</h3>` : ""}
        <div class="ds-print-rich">${sanitizeRichHtml(block.html)}</div>
      </div>`;
  }

  function renderDocumentToPrintHtml(doc) {
    if (!doc) return "";
    const settings = doc.settings || {};
    const branding = doc.branding || {};
    const cover = doc.cover || {};
    const visibleChapters = (doc.chapters || []).filter((c) => c.visible);

    const introText = stripHtmlToText(cover.introHtml || "");
    const tocHtml =
      settings.showToc && visibleChapters.length
        ? `<div class="ds-print-toc">
            <div class="ds-print-toc-title">Inhaltsverzeichnis</div>
            <ol>${visibleChapters.map((ch) => `<li>${esc(ch.title)}</li>`).join("")}</ol>
          </div>`
        : "";

    const logoHtml = branding.logoDataUrl
      ? `<div class="ds-print-logo-wrap"><img src="${esc(branding.logoDataUrl)}" alt="Praxis-Logo" class="ds-print-logo" /></div>`
      : "";

    const kickerText =
      cover.kickerOverride || [cover.edition, cover.subtitle].filter(Boolean).join(" · ");

    const footerParts = [cover.dateLine, branding.footerNote, branding.practiceContact].filter(Boolean);

    const coverHtml = `
      <section class="ds-print-cover">
        ${logoHtml}
        <div class="ds-print-brand">${esc(branding.practiceName || "Himmelsarchiv")}</div>
        ${branding.practiceSubtitle ? `<div class="ds-print-brand-sub">${esc(branding.practiceSubtitle)}</div>` : ""}
        <div class="ds-print-kicker">${esc(kickerText)}</div>
        <h1>${esc(cover.title || "Persönliches Astrologie-Dossier")}</h1>
        <p class="ds-print-client">${esc(cover.recipientLabel || "Erstellt für")} <strong>${esc(cover.recipientName || "Klient:in")}</strong></p>
        <p class="ds-print-birth">${esc(cover.birthLine || "")}</p>
        ${
          settings.solidarBadge
            ? `<div class="ds-solidar-pill">Zugang für alle · Solidar-Auswertung (kostenfrei bereitgestellt)</div>`
            : ""
        }
        ${
          introText
            ? `<div class="ds-print-intro">
                ${cover.introHeading ? `<h3>${esc(cover.introHeading)}</h3>` : ""}
                <div class="ds-print-rich">${sanitizeRichHtml(cover.introHtml)}</div>
              </div>`
            : ""
        }
        ${tocHtml}
        <div class="ds-print-footer-note">${esc(footerParts.join(" · "))}</div>
      </section>`;

    const chaptersHtml = visibleChapters
      .map((ch, idx) => {
        const blocksHtml = (ch.blocks || []).map(renderBlockToPrintHtml).join("\n");
        const breakCls = ch.pageBreakBefore ? " ds-print-chapter-break" : "";
        return `
          <section class="ds-print-chapter${breakCls}">
            <div class="ds-chapter-head">
              <div class="ds-chapter-num">Kapitel ${idx + 1}</div>
              <h2>${esc(ch.title)}</h2>
              ${ch.subtitle ? `<p class="ds-chapter-sub">${esc(ch.subtitle)}</p>` : ""}
            </div>
            ${blocksHtml}
          </section>`;
      })
      .join("\n");

    return `
      <div class="ds-doc-root ds-scale-${esc(settings.fontScale || "normal")} ds-margins-${esc(settings.pageMargins || "normal")}" data-ds-theme="${esc(settings.theme || "parchment")}">
        ${coverHtml}
        ${chaptersHtml}
      </div>`;
  }

  return {
    CORE_MODULE_DEFS,
    uid,
    esc,
    deepClone,
    loadPracticeBranding,
    savePracticeBranding,
    getLastDraftId,
    setLastDraftId,
    loadCustomSnippets,
    saveCustomSnippet,
    deleteCustomSnippet,
    getAllSnippets,
    sanitizeRichHtml,
    stripHtmlToText,
    createBlock,
    createChapter,
    createBlockFromSnippet,
    createEmptyDocument,
    getPerspectiveLabel,
    markdownToBlocks,
    htmlToBlocks,
    buildChapterFromModule,
    mergeRefreshedChapter,
    createHistory,
    computeDocStats,
    renderBlockToPrintHtml,
    renderDocumentToPrintHtml,
  };
})();
