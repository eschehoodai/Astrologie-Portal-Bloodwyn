/* ============================================================================
 * BAUSTEIN 3: MULTI-MODUL-DOSSIER-STUDIO (PERGAMENT-PDF-MANUFAKTUR)
 * ============================================================================ */

window.PortalDossierStudio = (() => {
  let ctxHooks = {};
  let activePdfTheme = "parchment";
  let previewTimer = null;

  const CORE_SECTION_DEFS = [
    { id: "western", label: "Westliches Horoskop (Radix, Planeten & Aspekte)" },
    { id: "transits", label: "Transite & 12-Monats-Langsamläufer-Vorschau" },
    { id: "progressions", label: "Progressionen, Sonnenbogen & Solar Return" },
    { id: "synastry", label: "Synastrie & Beziehungs-Resonanz" },
    { id: "cosmic_compass", label: "Kosmisch-Biologischer Berater-Kompass" },
  ];

  const PDF_THEME_LABELS = {
    parchment: "Pergament",
    modern: "Modernes Weiß",
    editorial: "Editorial",
  };

  function esc(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function loadPracticeSettings() {
    try {
      return JSON.parse(localStorage.getItem("ha_practitioner_settings") || "{}") || {};
    } catch {
      return {};
    }
  }

  function savePracticeSettings(patch) {
    try {
      const cur = loadPracticeSettings();
      localStorage.setItem("ha_practitioner_settings", JSON.stringify({ ...cur, ...patch }));
    } catch {}
  }

  function setNotice(message, isWarn = false) {
    const el = document.getElementById("ds-inline-notice");
    if (!el) return;
    el.textContent = message;
    el.classList.toggle("is-warn", Boolean(isWarn));
  }

  function getAllSectionDefs() {
    const cache = ctxHooks.getCache?.() || {};
    const allModules = window.HimmelsarchivApp?.getModules?.() || [];
    const modLabelMap = Object.fromEntries(allModules.map((m) => [m.id, m.label]));
    const coreIds = new Set(CORE_SECTION_DEFS.map((s) => s.id));
    const defs = [...CORE_SECTION_DEFS];

    Object.keys(cache).forEach((modId) => {
      if (cache[modId] && !coreIds.has(modId)) {
        defs.push({
          id: modId,
          label: modLabelMap[modId] || modId,
          isDynamic: true,
        });
      }
    });
    return defs;
  }

  function applyPdfTheme(theme) {
    const next = PDF_THEME_LABELS[theme] ? theme : "parchment";
    activePdfTheme = next;
    savePracticeSettings({ dossierTheme: next });

    document.querySelectorAll("#ds-theme-switcher .ds-theme-pill").forEach((btn) => {
      const isAct = btn.dataset.dsTheme === next;
      btn.classList.toggle("active", isAct);
      btn.setAttribute("aria-pressed", String(isAct));
    });
    const previewBox = document.getElementById("ds-preview-box");
    const printMount = document.getElementById("dossier-print-mount");
    if (previewBox) previewBox.dataset.dsTheme = next;
    if (printMount) printMount.dataset.dsTheme = next;

    const lbl = document.getElementById("ds-preview-theme-label");
    if (lbl) lbl.textContent = `Stil: ${PDF_THEME_LABELS[next]}`;
  }

  function renderSectionChecklist(preserveChecked = false) {
    const wrap = document.getElementById("ds-sections-list");
    if (!wrap) return;
    const prevChecked = preserveChecked
      ? new Set(Array.from(wrap.querySelectorAll(".ds-sec-chk:checked")).map((el) => el.value))
      : null;
    const cache = ctxHooks.getCache?.() || {};
    const defs = getAllSectionDefs();

    wrap.innerHTML = defs
      .map((s) => {
        const hasData = Boolean(cache[s.id]);
        const checked = prevChecked ? (prevChecked.has(s.id) && hasData) : hasData;
        return `
      <label class="ds-sec-item ${hasData ? "ready" : ""}">
        <input type="checkbox" class="ds-sec-chk" value="${esc(s.id)}" ${checked ? "checked" : ""} ${!hasData ? "disabled" : ""} />
        <span class="ds-sec-label">${esc(s.label)}</span>
        <span class="ds-sec-status">${hasData ? "Berechnet ✓" : "Noch offen"}</span>
      </label>`;
      })
      .join("");

    wrap.querySelectorAll(".ds-sec-chk").forEach((chk) => {
      chk.addEventListener("change", () => schedulePreviewRefresh());
    });
  }

  function buildGenericModuleChapter(modId, label) {
    const section = document.getElementById(`view-${modId}`);
    if (!section) return "";
    const heading = section.querySelector(".summary-hero-panel h2")?.textContent?.trim() || label;
    const subheading = section.querySelector(".summary-hero-panel .muted")?.textContent?.trim() || "";
    const heroCards = Array.from(section.querySelectorAll(".summary-hero-panel .pillar-card"))
      .slice(0, 6)
      .map((card) => {
        const t = card.querySelector("h3")?.textContent?.trim() || "";
        const pos = card.querySelector(".pillar-pos")?.textContent?.trim() || "";
        const desc = card.querySelector("p")?.textContent?.trim() || "";
        return `<div class="ds-print-mini-card"><strong>${esc(t)}</strong>${pos ? `<div class="ds-mini-pos">${esc(pos)}</div>` : ""}${desc ? `<p>${esc(desc)}</p>` : ""}</div>`;
      })
      .join("");
    const svgNode = section.querySelector("svg");
    const svgMarkup = svgNode ? svgNode.outerHTML : "";
    const aiContent = section.querySelector(".ai-content")?.innerHTML?.trim() || "";

    return `
      <div class="ds-print-chapter">
        <div class="ds-chapter-head">
          <h2>${esc(heading)}</h2>
          ${subheading ? `<p class="ds-chapter-sub">${esc(subheading)}</p>` : ""}
        </div>
        ${heroCards ? `<div class="ds-print-mini-grid">${heroCards}</div>` : ""}
        ${svgMarkup ? `<div class="ds-print-radix-wrap">${svgMarkup}</div>` : ""}
        ${aiContent ? `<div class="ds-print-ai">${aiContent}</div>` : ""}
      </div>`;
  }

  function buildPrintableHtml() {
    const cache = ctxHooks.getCache?.() || {};
    const defs = getAllSectionDefs();
    const defMap = Object.fromEntries(defs.map((d) => [d.id, d.label]));
    const selected = Array.from(document.querySelectorAll(".ds-sec-chk:checked"))
      .map((el) => el.value)
      .filter((id) => Boolean(cache[id]));

    const title = document.getElementById("ds-title-input")?.value.trim() || "Persönliches Astrologie-Dossier";
    const edition = document.getElementById("ds-edition-select")?.value || "Erstberatung";
    const dsPerspective = document.getElementById("ds-perspective-select")?.value || "client_handout";
    const perspectiveLabel =
      dsPerspective === "counselor"
        ? "Internes Berater-Briefing · System-Synthese & Gesprächsleitfaden"
        : "Klienten-Handout · Nicht-vorhersagende Impulse & Reflexionsfragen";
    const practiceName = document.getElementById("ds-practice-name")?.value.trim() || "Himmelsarchiv · Astrologische Beratung";
    const practiceContact = document.getElementById("ds-practice-contact")?.value.trim() || "";
    const solidarBadge = Boolean(document.getElementById("ds-solidar-badge")?.checked);
    const introNote = document.getElementById("ds-intro-note")?.value.trim() || "";
    const clientName = document.getElementById("name-input")?.value.trim() || "Klient:in";
    const day = document.getElementById("day-input")?.value || "";
    const month = document.getElementById("month-input")?.value || "";
    const year = document.getElementById("year-input")?.value || "";
    const unknownTime = Boolean(document.getElementById("birth-time-unknown")?.checked);
    const hour = document.getElementById("hour-input")?.value || "12";
    const min = document.getElementById("minute-input")?.value || "00";
    const loc = document.getElementById("location-search")?.value.trim() || "";

    const birthLine =
      day && month && year
        ? `${String(day).padStart(2, "0")}.${String(month).padStart(2, "0")}.${year} · ${
            unknownTime ? "Geburtszeit unbekannt (12:00-Referenz)" : `${String(hour).padStart(2, "0")}:${String(min).padStart(2, "0")} Uhr`
          }${loc ? ` · ${loc}` : ""}`
        : "Aktuelles Beratungs-Datum";

    const badgeEl = document.getElementById("ds-chapter-badge");
    if (badgeEl) {
      badgeEl.textContent = selected.length
        ? `Deckblatt + ${selected.length} ${selected.length === 1 ? "Kapitel" : "Kapitel"}`
        : "Nur Deckblatt";
    }

    const tocHtml = selected.length
      ? `<div class="ds-print-toc">
          <div class="ds-print-toc-title">Enthaltene Kapitel</div>
          <ol>${selected.map((id) => `<li>${esc(defMap[id] || id)}</li>`).join("")}</ol>
        </div>`
      : "";

    let html = `
      <div class="ds-print-cover">
        <div class="ds-print-brand">${esc(practiceName)}</div>
        <div class="ds-print-kicker">${esc(edition)} · ${esc(perspectiveLabel)}</div>
        <h1>${esc(title)}</h1>
        <p class="ds-print-client">Erstellt für <strong>${esc(clientName)}</strong></p>
        <p class="ds-print-birth">${esc(birthLine)}</p>
        ${solidarBadge ? `<div class="ds-solidar-pill">Zugang für alle · Solidar-Auswertung (kostenfrei bereitgestellt)</div>` : ""}
        ${introNote ? `<div class="ds-print-intro"><h3>Persönliche Einleitung der Beratung</h3><p>${esc(introNote).replace(/\n/g, "<br/>")}</p></div>` : ""}
        ${tocHtml}
        <div class="ds-print-footer-note">Erstellt am ${new Date().toLocaleDateString("de-DE")} · Präzisionsephemeriden Swiss Ephemeris / NASA JPL${practiceContact ? ` · ${esc(practiceContact)}` : ""}</div>
      </div>
    `;

    selected.forEach((modId) => {
      const payload = cache[modId];
      if (!payload) return;
      if (modId === "western") {
        const svgNode = document.getElementById("radix-svg");
        const svgMarkup = svgNode ? svgNode.outerHTML : "";
        const aiText = document.getElementById("ai-content")?.innerHTML || "";
        const planetsRows = (payload.planets || [])
          .slice(0, 14)
          .map((p) => `<tr><td>${esc(p.symbol)} ${esc(p.name)}</td><td>${esc(p.formatted)}</td><td>${payload.birth_time_unknown ? "—" : `Haus ${p.interpretation_house}`}</td></tr>`)
          .join("");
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
          .map(([label, val]) => `<tr><td><strong>${esc(label)}</strong></td><td>${esc(val)}</td></tr>`)
          .join("");
        html += `
          <div class="ds-print-chapter">
            <div class="ds-chapter-head"><h2>Geburtshoroskop (Radix) · ${esc(payload.house_system_name)}</h2></div>
            ${payload.moon_day_span ? `<p class="ds-warn-box">${esc(payload.moon_day_span.span_text)}</p>` : ""}
            <div class="ds-print-radix-wrap">${svgMarkup}</div>
            <table><thead><tr><th>Gestirn</th><th>Ekliptik-Position</th><th>Haus</th></tr></thead><tbody>${planetsRows}</tbody></table>
            ${rulerRows ? `<h3>Struktur-Signatur &amp; Häuserherrscher</h3><table><thead><tr><th>Faktor</th><th>Berechnung / Brücke</th></tr></thead><tbody>${rulerRows}</tbody></table>` : ""}
            ${aiText ? `<div class="ds-print-ai">${aiText}</div>` : ""}
          </div>`;
      } else if (modId === "transits") {
        const tr = payload.transits || {};
        const slow = tr.slow_year || {};
        const actRows = (slow.active_now || [])
          .slice(0, 10)
          .map((a) => `<tr><td>${esc(a.outer_symbol)} ${esc(a.outer_name)}</td><td>${esc(a.symbol)} ${esc(a.name)}</td><td>${esc(a.inner_symbol)} ${esc(a.inner_name)}</td><td>${a.orb}°</td></tr>`)
          .join("");
        const upRows = (slow.upcoming_12m || [])
          .slice(0, 16)
          .map((u) => `<tr><td>${esc(u.utc_iso.slice(0, 10))}</td><td>${esc(u.transit_symbol)} ${esc(u.transit_name)} ${esc(u.aspect_symbol)} ${esc(u.natal_symbol)} ${esc(u.natal_name)}</td><td>${esc(u.pass_label || "")}</td></tr>`)
          .join("");
        const aiText = document.getElementById("tr-ai-content")?.innerHTML || "";
        html += `
          <div class="ds-print-chapter">
            <div class="ds-chapter-head"><h2>12-Monats-Zeitqualität &amp; Langsamläufer-Transite</h2></div>
            <h3>Aktuell wirksame Langsamläufer (Jupiter–Pluto)</h3>
            <table><thead><tr><th>Transit</th><th>Aspekt</th><th>Natal</th><th>Orbis</th></tr></thead><tbody>${actRows || '<tr><td colspan="4">Keine engen Langsamläufer-Aspekte im 2,5°-Orbis.</td></tr>'}</tbody></table>
            <h3>Ausblick nächste 12 Monate</h3>
            <table><thead><tr><th>Datum</th><th>Exakter Transit</th><th>Zyklus</th></tr></thead><tbody>${upRows || '<tr><td colspan="3">Keine exakten Langsamläufer-Übergänge.</td></tr>'}</tbody></table>
            ${aiText ? `<div class="ds-print-ai">${aiText}</div>` : ""}
          </div>`;
      } else if (modId === "progressions") {
        const pr = payload.progressions || {};
        const sr = pr.solar_return || {};
        const aiText = document.getElementById("pr-ai-content")?.innerHTML || "";
        html += `
          <div class="ds-print-chapter">
            <div class="ds-chapter-head"><h2>Progressionen &amp; Solar Return ${esc(sr.year || "")}</h2></div>
            <p><strong>Solar-Return-Zeitpunkt:</strong> ${esc(sr.exact_utc_iso ? sr.exact_utc_iso.slice(0, 16).replace("T", " ") + " UTC" : "—")} · <strong>Solar-Aszendent:</strong> ${esc(sr.angles?.AC?.formatted || "—")} · <strong>SR-AC im Natal-Haus:</strong> ${esc(sr.sr_ac_in_natal_house || "—")}</p>
            ${aiText ? `<div class="ds-print-ai">${aiText}</div>` : ""}
          </div>`;
      } else if (modId === "synastry") {
        const syn = payload.synastry || {};
        const aiText = document.getElementById("syn-ai-content")?.innerHTML || "";
        html += `
          <div class="ds-print-chapter">
            <div class="ds-chapter-head"><h2>Synastrie &amp; Beziehungs-Resonanz</h2></div>
            <p><strong>Kompatibilitäts-Score:</strong> ${esc(syn.compatibility_score ?? "—")}/100 · <strong>Person B:</strong> ${esc(payload.input?.partner_name || "Bezugsperson")}</p>
            ${aiText ? `<div class="ds-print-ai">${aiText}</div>` : ""}
          </div>`;
      } else if (modId === "cosmic_compass") {
        const cc = payload.cosmic_compass || {};
        html += `
          <div class="ds-print-chapter">
            <div class="ds-chapter-head"><h2>Kosmisch-Biologischer Berater-Kompass</h2></div>
            <p><strong>Tagesresonanz:</strong> ${cc.overall_score}/100 (${esc(cc.regime)}) · <strong>Beratungsfenster:</strong> ${esc(cc.optimal_consulting_window?.time_window)}</p>
            <p><strong>Mond:</strong> ${esc(cc.layers?.moon?.impulse)} · ${esc(cc.layers?.moon?.phase)}</p>
            <p><strong>Weltraumwetter:</strong> Kp ${esc(cc.layers?.cosmos?.kp_current)} (${esc(cc.layers?.cosmos?.level)})</p>
          </div>`;
      } else {
        html += buildGenericModuleChapter(modId, defMap[modId] || modId);
      }
    });

    return html;
  }

  function refreshPreviewNow() {
    const preview = document.getElementById("ds-preview-box");
    if (preview) preview.innerHTML = buildPrintableHtml();
  }

  function schedulePreviewRefresh() {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(refreshPreviewNow, 90);
  }

  async function autoCalculateMissing() {
    const btn = document.getElementById("ds-autocalc-btn");
    const day = document.getElementById("day-input")?.value.trim();
    const month = document.getElementById("month-input")?.value.trim();
    const year = document.getElementById("year-input")?.value.trim();
    if (!day || !month || !year) {
      setNotice("Bitte gib im Hauptformular zuerst Geburtsdaten ein, um Basis-Module zu berechnen.", true);
      return;
    }
    if (btn) {
      btn.disabled = true;
      btn.textContent = "Berechne Basis-Module…";
    }
    setNotice("Berechne Radix, Transite & Solar Return im Hintergrund…");
    try {
      await ctxHooks.calculateModulesForDossier?.(["western", "transits", "progressions"]);
      renderSectionChecklist(false);
      refreshPreviewNow();
      setNotice("Basis-Module berechnet und in die Vorschau übernommen.");
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = "Basis-Module (Radix, Transite, Solar) nachberechnen";
      }
    }
  }

  function toggleStudio(forceState) {
    const modal = document.getElementById("dossier-studio-modal");
    if (!modal) return;
    const shouldOpen = forceState !== undefined ? forceState : modal.classList.contains("hidden");
    modal.classList.toggle("hidden", !shouldOpen);
    if (shouldOpen) {
      const ps = loadPracticeSettings();
      const pName = document.getElementById("ds-practice-name");
      const pContact = document.getElementById("ds-practice-contact");
      if (pName && ps.practiceName) pName.value = ps.practiceName;
      if (pContact && ps.practiceContact) pContact.value = ps.practiceContact;
      applyPdfTheme(ps.dossierTheme || activePdfTheme);
      renderSectionChecklist(false);
      refreshPreviewNow();
      setNotice("Änderungen erscheinen automatisch in der Vorschau.");
    }
  }

  function printDossier() {
    const mount = document.getElementById("dossier-print-mount");
    if (!mount) return;
    mount.dataset.dsTheme = activePdfTheme;
    mount.innerHTML = buildPrintableHtml();
    document.body.classList.add("printing-dossier");
    window.print();
  }

  function initDossierStudio(hooks = {}) {
    ctxHooks = hooks;
    const modal = document.getElementById("dossier-studio-modal");

    document.getElementById("dossier-open-btn")?.addEventListener("click", () => toggleStudio());
    document.getElementById("ds-close-btn")?.addEventListener("click", () => toggleStudio(false));
    document.getElementById("ds-autocalc-btn")?.addEventListener("click", autoCalculateMissing);
    document.getElementById("ds-refresh-preview-btn")?.addEventListener("click", () => {
      refreshPreviewNow();
      setNotice("Vorschau aktualisiert.");
    });
    document.getElementById("ds-print-btn")?.addEventListener("click", printDossier);

    // Schließen per Klick auf Backdrop oder Escape
    modal?.addEventListener("click", (e) => {
      if (e.target === modal) toggleStudio(false);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && modal && !modal.classList.contains("hidden")) {
        toggleStudio(false);
      }
    });

    // PDF-Design-Stil umschalten
    document.querySelectorAll("#ds-theme-switcher .ds-theme-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        applyPdfTheme(btn.dataset.dsTheme);
        refreshPreviewNow();
      });
    });

    // Echte Live-Vorschau für alle Eingabefelder & Optionen
    ["ds-title-input", "ds-practice-name", "ds-practice-contact", "ds-intro-note"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", (e) => {
        if (id === "ds-practice-name") savePracticeSettings({ practiceName: e.target.value });
        if (id === "ds-practice-contact") savePracticeSettings({ practiceContact: e.target.value });
        schedulePreviewRefresh();
      });
    });
    ["ds-edition-select", "ds-perspective-select", "ds-solidar-badge"].forEach((id) => {
      document.getElementById(id)?.addEventListener("change", () => schedulePreviewRefresh());
    });

    document.getElementById("ds-refresh-perspective-btn")?.addEventListener("click", async () => {
      const btn = document.getElementById("ds-refresh-perspective-btn");
      const dsPerspective = document.getElementById("ds-perspective-select")?.value || "client_handout";
      const selected = Array.from(document.querySelectorAll(".ds-sec-chk:checked")).map((el) => el.value);
      if (!selected.length) {
        setNotice("Bitte mindestens ein berechnetes Kapitel auswählen.", true);
        return;
      }
      if (!ctxHooks.reinterpretModulesWithPerspective) return;
      if (btn) btn.disabled = true;
      setNotice("Aktualisiere Kapitel-Texte in gewählter Perspektive…");
      try {
        await ctxHooks.reinterpretModulesWithPerspective(selected, dsPerspective);
        refreshPreviewNow();
        setNotice(
          dsPerspective === "counselor"
            ? "Kapitel-Texte als internes Berater-Briefing aktualisiert."
            : "Kapitel-Texte als Klienten-Handout aktualisiert."
        );
      } catch (err) {
        setNotice(err.message || "Aktualisierung fehlgeschlagen.", true);
      } finally {
        if (btn) btn.disabled = false;
      }
    });

    document.getElementById("ds-copy-ai-btn")?.addEventListener("click", () => {
      const visibleAi = Array.from(document.querySelectorAll("section[id^='view-']:not(.hidden) .ai-content"))
        .map((el) => el.innerText?.trim())
        .find(Boolean);
      const aiText = visibleAi || document.getElementById("ai-content")?.innerText?.trim();
      const noteEl = document.getElementById("ds-intro-note");
      if (aiText && noteEl) {
        noteEl.value = aiText.slice(0, 1400);
        refreshPreviewNow();
        setNotice("Auswertungstext in die Berater-Einleitung übernommen.");
      } else {
        setNotice("Aktuell ist noch keine berechnete Text-Auswertung vorhanden.", true);
      }
    });

    window.addEventListener("afterprint", () => {
      document.body.classList.remove("printing-dossier");
    });
  }

  return {
    initDossierStudio,
    toggleStudio,
  };
})();
