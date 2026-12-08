/* ============================================================================
 * HIMMELSARCHIV — Dossier-Studio 2.0 (Vollbild-Redaktions-Workbench)
 * 3-Spalten-Editor · Inline-WYSIWYG auf A4 · Baustein-Bibliothek · IndexedDB · 1-Klick-PDF
 * ============================================================================ */

window.PortalDossierStudio = (() => {
  const B = () => window.DossierBlocks;

  let ctxHooks = {};
  let doc = null;
  let history = null;
  let draftsList = [];
  let selectedChapterId = null;
  let selectedBlockId = null;
  let leftTab = "outline"; // "outline" | "snippets"
  let viewMode = "edit"; // "edit" | "focus" | "preview"
  let zoomLevel = 1;
  let expandedTableBlockIds = new Set();
  let directPdfSupported = null;
  let autosaveTimer = null;
  let historyDebounceTimer = null;
  let historyPendingSnapshot = null;
  let dragChapterId = null;
  let isMounted = false;
  let pickerSearch = "";
  let snippetSearch = "";
  let showNewSnippetForm = false;

  /* --------------------------------------------------------------------------
   * Helpers
   * -------------------------------------------------------------------------- */
  function esc(text) {
    return B().esc(text);
  }

  function getActiveClient() {
    return window.PortalClientDesk?.getActiveClient?.() || null;
  }

  function getBirthContext() {
    const activeClient = getActiveClient();
    const formCtx = ctxHooks.getActiveBirthContext?.() || {};
    const clientName = activeClient?.displayName || formCtx.clientName || "Klient:in";
    const birthLine = formCtx.birthLine || "Aktuelles Beratungs-Datum";
    return {
      clientId: activeClient?.id || null,
      clientName,
      birthLine,
      intakeQuestion: activeClient?.intakeQuestion || "",
      perspective: formCtx.perspective || "client_handout",
      hasDate: Boolean(formCtx.hasDate),
    };
  }

  function getAllModuleDefs() {
    const allModules = ctxHooks.getAllModules?.() || window.HimmelsarchivApp?.getModules?.() || [];
    const map = new Map();
    B().CORE_MODULE_DEFS.forEach((m) => map.set(m.id, { id: m.id, label: m.label, core: true }));
    allModules.forEach((m) => {
      if (!map.has(m.id)) {
        map.set(m.id, { id: m.id, label: m.label || m.id, core: false });
      }
    });
    return Array.from(map.values());
  }

  function setStatus(text, state = "idle") {
    const el = document.getElementById("ds-autosave-pill");
    if (!el) return;
    el.textContent = text;
    el.classList.toggle("is-saving", state === "saving");
    el.classList.toggle("is-error", state === "error");
  }

  function setNotice(text, isError = false) {
    const el = document.getElementById("ds-canvas-notice-text");
    const box = document.getElementById("ds-canvas-notice");
    if (el) el.textContent = text;
    if (box) box.classList.toggle("is-error", Boolean(isError));
  }

  function pushUndoSnapshot() {
    if (!doc || !history) return;
    history.push(doc);
    updateUndoRedoButtons();
  }

  function scheduleTextHistorySnapshot() {
    if (!doc || !history) return;
    if (!historyPendingSnapshot) {
      historyPendingSnapshot = B().deepClone(doc);
    }
    clearTimeout(historyDebounceTimer);
    historyDebounceTimer = setTimeout(() => {
      if (historyPendingSnapshot) {
        history.push(historyPendingSnapshot);
        historyPendingSnapshot = null;
        updateUndoRedoButtons();
      }
    }, 850);
  }

  function flushPendingHistory() {
    if (historyPendingSnapshot && history) {
      clearTimeout(historyDebounceTimer);
      history.push(historyPendingSnapshot);
      historyPendingSnapshot = null;
      updateUndoRedoButtons();
    }
  }

  function updateUndoRedoButtons() {
    const undoBtn = document.getElementById("ds-undo-btn");
    const redoBtn = document.getElementById("ds-redo-btn");
    if (undoBtn) undoBtn.disabled = !history?.canUndo();
    if (redoBtn) redoBtn.disabled = !history?.canRedo();
  }

  function scheduleAutosave() {
    if (!doc) return;
    doc.updatedAt = new Date().toISOString();
    setStatus("Speichert…", "saving");
    clearTimeout(autosaveTimer);
    autosaveTimer = setTimeout(() => {
      persistCurrentDraft(false);
    }, 550);
  }

  async function persistCurrentDraft(showFeedback = false) {
    if (!doc) return;
    doc.updatedAt = new Date().toISOString();
    B().setLastDraftId(doc.id);
    try {
      if (window.PortalClientDesk?.saveDossierDraft) {
        await window.PortalClientDesk.saveDossierDraft(doc);
        draftsList = await window.PortalClientDesk.listDossierDrafts();
        renderDraftSelector();
      }
      const timeStr = new Date().toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
      setStatus(`Gespeichert · ${timeStr}`);
      if (showFeedback) setNotice("Dossier-Entwurf lokal in der Klienten-Datenbank gespeichert.");
    } catch (err) {
      setStatus("Speicherfehler", "error");
      if (showFeedback) setNotice(err?.message || "Entwurf konnte nicht gespeichert werden.", true);
    }
  }

  function findChapter(chId) {
    return (doc?.chapters || []).find((c) => c.id === chId) || null;
  }

  function findBlock(chId, blkId) {
    const ch = findChapter(chId);
    if (!ch) return { chapter: null, block: null, index: -1 };
    const index = ch.blocks.findIndex((b) => b.id === blkId);
    return { chapter: ch, block: index >= 0 ? ch.blocks[index] : null, index };
  }

  function getMissingCalculatedModules() {
    const cache = ctxHooks.getCache?.() || {};
    const existingMods = new Set((doc?.chapters || []).map((c) => c.sourceModule).filter(Boolean));
    return getAllModuleDefs().filter((m) => Boolean(cache[m.id]) && !existingMods.has(m.id));
  }

  function importCalculatedModulesIntoDoc(targetDoc, modIds = null) {
    const cache = ctxHooks.getCache?.() || {};
    const interpCache = ctxHooks.getInterpretationCache?.() || {};
    const defs = getAllModuleDefs();
    const defMap = Object.fromEntries(defs.map((d) => [d.id, d.label]));
    const existingMods = new Set((targetDoc.chapters || []).map((c) => c.sourceModule).filter(Boolean));
    const candidates = modIds
      ? modIds.filter((id) => Boolean(cache[id]))
      : defs.filter((d) => Boolean(cache[d.id])).map((d) => d.id);

    let added = 0;
    candidates.forEach((modId) => {
      if (existingMods.has(modId)) return;
      const ch = B().buildChapterFromModule(modId, defMap[modId] || modId, cache, interpCache);
      if (ch) {
        targetDoc.chapters.push(ch);
        existingMods.add(modId);
        added += 1;
      }
    });
    return added;
  }

  /* --------------------------------------------------------------------------
   * Dokument-Lebenszyklus (Laden, Neu anlegen, Duplizieren, Löschen)
   * -------------------------------------------------------------------------- */
  async function loadOrInitializeDocument() {
    const ctx = getBirthContext();
    try {
      if (window.PortalClientDesk?.listDossierDrafts) {
        draftsList = await window.PortalClientDesk.listDossierDrafts();
      }
    } catch {
      draftsList = [];
    }

    if (!doc) {
      let loaded = null;
      if (ctx.clientId) {
        loaded = draftsList.find((d) => d.clientId === ctx.clientId) || null;
      }
      if (!loaded) {
        const lastId = B().getLastDraftId();
        if (lastId) loaded = draftsList.find((d) => d.id === lastId) || null;
      }

      if (loaded) {
        doc = B().deepClone(loaded);
      } else {
        doc = B().createEmptyDocument(ctx);
        importCalculatedModulesIntoDoc(doc);
        // Standardmäßig am Ende einen dezenten Signatur-Abschluss anbieten, falls Kapitel da sind
        if (doc.chapters.length) {
          doc.chapters[doc.chapters.length - 1].blocks.push(
            B().createBlock("signature", { custom: true })
          );
        }
      }
      history = B().createHistory(50);
      selectedChapterId = doc.chapters[0]?.id || null;
      selectedBlockId = doc.chapters[0]?.blocks?.[0]?.id || null;
    } else if (ctx.clientId && doc.clientId !== ctx.clientId) {
      // Aktiver Klient hat gewechselt: passenden Entwurf suchen oder neuen anlegen
      const matching = draftsList.find((d) => d.clientId === ctx.clientId);
      if (matching) {
        doc = B().deepClone(matching);
        history?.clear();
        selectedChapterId = doc.chapters[0]?.id || null;
        selectedBlockId = doc.chapters[0]?.blocks?.[0]?.id || null;
      }
    }
  }

  function createNewDocumentForActiveContext() {
    flushPendingHistory();
    const ctx = getBirthContext();
    doc = B().createEmptyDocument(ctx);
    const added = importCalculatedModulesIntoDoc(doc);
    if (doc.chapters.length) {
      doc.chapters[doc.chapters.length - 1].blocks.push(
        B().createBlock("signature", { custom: true })
      );
    }
    history = B().createHistory(50);
    selectedChapterId = doc.chapters[0]?.id || null;
    selectedBlockId = doc.chapters[0]?.blocks?.[0]?.id || null;
    renderAll();
    scheduleAutosave();
    setNotice(
      added
        ? `Neues Dossier erstellt (${added} berechnete Kapitel automatisch übernommen).`
        : "Neues Dossier erstellt. Über „+ Modul-Kapitel“ oder eigene Freitext-Kapitel kannst du Inhalte hinzufügen."
    );
  }

  async function switchDraft(draftId) {
    if (!draftId || draftId === doc?.id) return;
    flushPendingHistory();
    try {
      const found =
        (await window.PortalClientDesk?.getDossierDraft?.(draftId)) ||
        draftsList.find((d) => d.id === draftId);
      if (!found) return;
      doc = B().deepClone(found);
      B().setLastDraftId(doc.id);
      history = B().createHistory(50);
      selectedChapterId = doc.chapters[0]?.id || null;
      selectedBlockId = doc.chapters[0]?.blocks?.[0]?.id || null;
      renderAll();
      setNotice(`Entwurf „${doc.name || doc.cover?.title}“ geladen.`);
    } catch (err) {
      setNotice(err?.message || "Entwurf konnte nicht geladen werden.", true);
    }
  }

  async function duplicateCurrentDraft() {
    if (!doc) return;
    const copy = B().deepClone(doc);
    copy.id = B().uid("dos");
    copy.name = `${doc.name || doc.cover?.title || "Dossier"} (Kopie)`;
    copy.createdAt = new Date().toISOString();
    copy.updatedAt = new Date().toISOString();
    doc = copy;
    history = B().createHistory(50);
    await persistCurrentDraft(false);
    renderAll();
    setNotice("Kopie des Dossiers angelegt.");
  }

  async function deleteCurrentDraft() {
    if (!doc) return;
    const oldId = doc.id;
    try {
      await window.PortalClientDesk?.deleteDossierDraft?.(oldId);
      draftsList = (await window.PortalClientDesk?.listDossierDrafts?.()) || [];
    } catch {}
    if (draftsList.length) {
      doc = B().deepClone(draftsList[0]);
      history = B().createHistory(50);
      renderAll();
      setNotice("Entwurf gelöscht. Vorheriger Entwurf geladen.");
    } else {
      createNewDocumentForActiveContext();
      setNotice("Entwurf gelöscht und neues leeres Dossier geöffnet.");
    }
  }

  /* --------------------------------------------------------------------------
   * Undo / Redo
   * -------------------------------------------------------------------------- */
  function performUndo() {
    flushPendingHistory();
    const prev = history?.undo(doc);
    if (!prev) return;
    doc = prev;
    renderAll();
    scheduleAutosave();
    setNotice("Letzte Änderung rückgängig gemacht.");
  }

  function performRedo() {
    const next = history?.redo(doc);
    if (!next) return;
    doc = next;
    renderAll();
    scheduleAutosave();
    setNotice("Änderung wiederhergestellt.");
  }

  /* --------------------------------------------------------------------------
   * PDF-Capabilities & 1-Klick-PDF-Export (+ Print-Fallback)
   * -------------------------------------------------------------------------- */
  async function checkPdfCapabilities() {
    try {
      const res = await fetch("/api/dossier/pdf-capabilities");
      if (!res.ok) throw new Error("not ok");
      const data = await res.json();
      directPdfSupported = Boolean(data?.direct_pdf);
    } catch {
      directPdfSupported = false;
    }
    updateExportButtonLabel();
  }

  function updateExportButtonLabel() {
    const btn = document.getElementById("ds-export-pdf-btn");
    if (!btn) return;
    btn.title = directPdfSupported
      ? "Erzeugt direkt eine fertige A4-PDF-Datei (100 % lokal)"
      : "Öffnet den lokalen A4-Druck- & PDF-Speicherdialog";
  }

  function buildSuggestedFilename() {
    const rawName = doc?.cover?.recipientName || doc?.cover?.title || "Klienten_Dossier";
    const safe = rawName
      .normalize("NFKD")
      .replace(/[^\w\s-]/g, "")
      .trim()
      .replace(/\s+/g, "_")
      .slice(0, 48);
    const datePart = new Date().toISOString().slice(0, 10);
    return `Dossier_${safe || "Astrologie"}_${datePart}.pdf`;
  }

  function printDossier() {
    if (!doc) return;
    const mount = document.getElementById("dossier-print-mount");
    if (!mount) return;
    const prevTitle = document.title;
    document.title = buildSuggestedFilename().replace(/\.pdf$/i, "");
    mount.dataset.dsTheme = doc.settings?.theme || "parchment";
    mount.innerHTML = B().renderDocumentToPrintHtml(doc);
    document.body.classList.add("printing-dossier");
    window.print();
    setTimeout(() => {
      document.title = prevTitle;
    }, 1000);
  }

  async function exportPdf() {
    if (!doc) return;
    flushPendingHistory();
    await persistCurrentDraft(false);

    const btn = document.getElementById("ds-export-pdf-btn");
    const origText = btn ? btn.textContent : "";

    if (directPdfSupported === false) {
      printDossier();
      return;
    }

    if (btn) {
      btn.disabled = true;
      btn.textContent = "PDF wird erstellt…";
    }
    setNotice("Erzeuge A4-PDF (100 % lokal)…");

    try {
      const html = B().renderDocumentToPrintHtml(doc);
      const filename = buildSuggestedFilename();
      const res = await fetch("/api/dossier/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          html,
          theme: doc.settings?.theme || "parchment",
          font_scale: doc.settings?.fontScale || "normal",
          page_margins: doc.settings?.pageMargins || "normal",
          title: doc.cover?.title || "Persönliches Astrologie-Dossier",
          practice_name: doc.branding?.practiceName || "Himmelsarchiv",
          practice_contact: doc.branding?.practiceContact || "",
          filename,
          show_page_numbers: Boolean(doc.settings?.showPageNumbers),
          show_running_header: Boolean(doc.settings?.showRunningHeader),
        }),
      });

      if (res.status === 503) {
        directPdfSupported = false;
        setNotice("Lokaler Direktexport nicht aktiv — öffne A4-Druckdialog als Fallback.");
        printDossier();
        return;
      }

      if (!res.ok) {
        let msg = "PDF-Export fehlgeschlagen.";
        try {
          const err = await res.json();
          if (err?.detail) msg = err.detail;
        } catch {}
        throw new Error(msg);
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
      setNotice(`PDF gespeichert: ${filename}`);
    } catch (err) {
      setNotice(`${err?.message || "Direkt-PDF fehlgeschlagen."} Nutze Druckdialog-Fallback.`, true);
      printDossier();
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.textContent = origText || "Als PDF speichern";
      }
    }
  }

  /* --------------------------------------------------------------------------
   * Shell HTML (einmalig in #dash-view-dossier montiert)
   * -------------------------------------------------------------------------- */
  function ensureMounted() {
    const root = document.getElementById("dash-view-dossier");
    if (!root) return false;
    if (isMounted && root.querySelector(".ds-topbar")) return true;

    root.innerHTML = `
      <div class="ds-topbar">
        <div class="ds-topbar-left">
          <div class="ds-client-chip" id="ds-client-chip" title="Aktiver Klienten-Kontext">
            <span class="ds-client-dot" aria-hidden="true"></span>
            <span id="ds-client-chip-name">Klient:in</span>
          </div>
          <select id="ds-draft-select" class="ds-draft-select" aria-label="Dossier-Entwurf wählen"></select>
          <button type="button" id="ds-new-draft-btn" class="ds-icon-btn" title="Neues Dossier aus aktuellen Berechnungen erstellen">+ Neu</button>
          <button type="button" id="ds-dup-draft-btn" class="ds-icon-btn" title="Aktuellen Entwurf duplizieren">Kopie</button>
          <button type="button" id="ds-del-draft-btn" class="ds-icon-btn" title="Aktuellen Entwurf löschen">Löschen</button>
          <span id="ds-autosave-pill" class="ds-autosave-pill">Bereit</span>
        </div>

        <div class="ds-topbar-center">
          <button type="button" id="ds-undo-btn" class="ds-icon-btn" title="Rückgängig (Strg+Z)" disabled>&#8630;</button>
          <button type="button" id="ds-redo-btn" class="ds-icon-btn" title="Wiederholen (Strg+Y)" disabled>&#8631;</button>
          <div class="ds-segmented" role="group" aria-label="Ansichtsmodus">
            <button type="button" class="ds-seg-btn active" data-ds-mode="edit">Redaktion</button>
            <button type="button" class="ds-seg-btn" data-ds-mode="focus">Fokus</button>
            <button type="button" class="ds-seg-btn" data-ds-mode="preview">Druckvorschau</button>
          </div>
          <div class="ds-segmented" role="group" aria-label="Zoom">
            <button type="button" class="ds-seg-btn" data-ds-zoom="0.78">78 %</button>
            <button type="button" class="ds-seg-btn" data-ds-zoom="0.9">90 %</button>
            <button type="button" class="ds-seg-btn active" data-ds-zoom="1">100 %</button>
          </div>
        </div>

        <div class="ds-topbar-right">
          <button type="button" id="ds-print-fallback-btn" class="ds-icon-btn" title="Im Browser drucken">Drucken</button>
          <button type="button" id="ds-export-pdf-btn" class="ds-btn-primary">Als PDF speichern</button>
        </div>
      </div>

      <div id="ds-workbench" class="ds-workbench mode-edit">
        <aside class="ds-pane-left" aria-label="Gliederung und Textbausteine">
          <div class="ds-pane-tabs" role="tablist">
            <button type="button" class="ds-pane-tab active" data-left-tab="outline" role="tab">Gliederung</button>
            <button type="button" class="ds-pane-tab" data-left-tab="snippets" role="tab">Bausteine</button>
          </div>
          <div id="ds-left-content" class="ds-pane-scroll"></div>
        </aside>

        <main class="ds-canvas-pane" aria-label="A4-Dossier-Editor">
          <div id="ds-canvas-notice" class="ds-canvas-notice" aria-live="polite">
            <span id="ds-canvas-notice-text">Klicke direkt in jeden Text, jede Überschrift oder das Deckblatt zum Bearbeiten.</span>
            <span id="ds-missing-modules-cta"></span>
          </div>

          <div id="ds-format-bar" class="ds-format-bar" role="toolbar" aria-label="Textformatierung">
            <button type="button" class="ds-fmt-btn" data-fmt="bold" title="Fett (Strg+B)"><strong>B</strong></button>
            <button type="button" class="ds-fmt-btn" data-fmt="italic" title="Kursiv (Strg+I)"><em>I</em></button>
            <button type="button" class="ds-fmt-btn" data-fmt="underline" title="Unterstrichen"><u>U</u></button>
            <span class="ds-fmt-sep"></span>
            <button type="button" class="ds-fmt-btn" data-fmt="h3" title="Unterüberschrift">H3</button>
            <button type="button" class="ds-fmt-btn" data-fmt="p" title="Normaler Absatz">Absatz</button>
            <button type="button" class="ds-fmt-btn" data-fmt="ul" title="Aufzählung">• Liste</button>
            <button type="button" class="ds-fmt-btn" data-fmt="ol" title="Nummerierte Liste">1. Liste</button>
            <button type="button" class="ds-fmt-btn" data-fmt="quote" title="Zitat">„Zitat“</button>
            <span class="ds-fmt-sep"></span>
            <button type="button" class="ds-fmt-btn" data-fmt="clear" title="Formatierung entfernen">Bereinigen</button>
          </div>

          <div id="ds-canvas-zoom-wrap" class="ds-canvas-zoom-wrap"></div>
        </main>

        <aside class="ds-pane-right" aria-label="Design und Praxis-Branding">
          <div id="ds-right-content" class="ds-pane-scroll"></div>
        </aside>
      </div>

      <div id="ds-mod-picker" class="ds-picker-backdrop hidden" role="dialog" aria-modal="true" aria-label="Modul-Kapitel hinzufügen">
        <div class="ds-picker-card">
          <div class="ds-picker-head">
            <h3>Modul-Kapitel ins Dossier übernehmen</h3>
            <button type="button" id="ds-picker-close-btn" class="ds-icon-btn">Schließen</button>
          </div>
          <div class="ds-picker-body">
            <input type="search" id="ds-picker-search" class="ds-input" placeholder="Modul suchen (z. B. Radix, Transite, Human Design, BaZi, Tarot…)" />
            <div id="ds-picker-grid" class="ds-mod-picker-grid"></div>
          </div>
        </div>
      </div>
    `;

    bindStaticShellEvents();
    isMounted = true;
    return true;
  }

  function bindStaticShellEvents() {
    document.getElementById("ds-export-pdf-btn")?.addEventListener("click", exportPdf);
    document.getElementById("ds-print-fallback-btn")?.addEventListener("click", printDossier);
    document.getElementById("ds-undo-btn")?.addEventListener("click", performUndo);
    document.getElementById("ds-redo-btn")?.addEventListener("click", performRedo);
    document.getElementById("ds-new-draft-btn")?.addEventListener("click", createNewDocumentForActiveContext);
    document.getElementById("ds-dup-draft-btn")?.addEventListener("click", duplicateCurrentDraft);
    document.getElementById("ds-del-draft-btn")?.addEventListener("click", () => {
      if (window.confirm("Aktuellen Dossier-Entwurf wirklich aus der lokalen Datenbank löschen?")) {
        deleteCurrentDraft();
      }
    });
    document.getElementById("ds-draft-select")?.addEventListener("change", (e) => {
      switchDraft(e.target.value);
    });

    document.querySelectorAll("[data-ds-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        viewMode = btn.dataset.dsMode || "edit";
        document.querySelectorAll("[data-ds-mode]").forEach((b) =>
          b.classList.toggle("active", b.dataset.dsMode === viewMode)
        );
        const wb = document.getElementById("ds-workbench");
        if (wb) {
          wb.classList.remove("mode-edit", "mode-focus", "mode-preview");
          wb.classList.add(`mode-${viewMode}`);
        }
      });
    });

    document.querySelectorAll("[data-ds-zoom]").forEach((btn) => {
      btn.addEventListener("click", () => {
        zoomLevel = Number(btn.dataset.dsZoom || 1);
        document.querySelectorAll("[data-ds-zoom]").forEach((b) =>
          b.classList.toggle("active", Number(b.dataset.dsZoom) === zoomLevel)
        );
        applyZoom();
      });
    });

    document.querySelectorAll("[data-left-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        leftTab = btn.dataset.leftTab || "outline";
        document.querySelectorAll("[data-left-tab]").forEach((b) =>
          b.classList.toggle("active", b.dataset.leftTab === leftTab)
        );
        renderLeftPane();
      });
    });

    // Formatierungs-Toolbar (mousedown preventDefault hält die Textauswahl!)
    document.querySelectorAll("#ds-format-bar [data-fmt]").forEach((btn) => {
      btn.addEventListener("mousedown", (e) => {
        e.preventDefault();
        applyFormatCommand(btn.dataset.fmt);
      });
    });

    // Modul-Picker Modal
    const picker = document.getElementById("ds-mod-picker");
    document.getElementById("ds-picker-close-btn")?.addEventListener("click", () => {
      picker?.classList.add("hidden");
    });
    picker?.addEventListener("click", (e) => {
      if (e.target === picker) picker.classList.add("hidden");
    });
    document.getElementById("ds-picker-search")?.addEventListener("input", (e) => {
      pickerSearch = e.target.value || "";
      renderModulePickerGrid();
    });
  }

  function applyZoom() {
    const wrap = document.getElementById("ds-canvas-zoom-wrap");
    if (!wrap) return;
    wrap.style.transform = zoomLevel === 1 ? "" : `scale(${zoomLevel})`;
  }

  function applyFormatCommand(cmd) {
    const active = document.activeElement;
    if (!active || !active.isContentEditable) {
      setNotice("Bitte zuerst in einen Textbereich im A4-Blatt klicken.");
      return;
    }
    if (cmd === "bold") document.execCommand("bold");
    else if (cmd === "italic") document.execCommand("italic");
    else if (cmd === "underline") document.execCommand("underline");
    else if (cmd === "ul") document.execCommand("insertUnorderedList");
    else if (cmd === "ol") document.execCommand("insertOrderedList");
    else if (cmd === "h3") document.execCommand("formatBlock", false, "H3");
    else if (cmd === "p") document.execCommand("formatBlock", false, "P");
    else if (cmd === "quote") document.execCommand("formatBlock", false, "BLOCKQUOTE");
    else if (cmd === "clear") document.execCommand("removeFormat");

    // Input-Event manuell triggern, damit Modell & Autosave synchron bleiben
    active.dispatchEvent(new Event("input", { bubbles: true }));
  }

  /* --------------------------------------------------------------------------
   * Render: Topbar Draft-Selector & Missing-Modules-Banner
   * -------------------------------------------------------------------------- */
  function renderDraftSelector() {
    const chip = document.getElementById("ds-client-chip-name");
    if (chip && doc) {
      chip.textContent = doc.cover?.recipientName || doc.clientSnapshot?.displayName || "Klient:in";
    }
    const sel = document.getElementById("ds-draft-select");
    if (!sel || !doc) return;
    const items = draftsList.some((d) => d.id === doc.id) ? draftsList : [doc, ...draftsList];
    sel.innerHTML = items
      .map((d) => {
        const label = d.name || d.cover?.title || "Dossier-Entwurf";
        return `<option value="${esc(d.id)}" ${d.id === doc.id ? "selected" : ""}>${esc(label)}</option>`;
      })
      .join("");
  }

  function renderMissingModulesBanner() {
    const slot = document.getElementById("ds-missing-modules-cta");
    if (!slot || !doc) return;
    const missing = getMissingCalculatedModules();
    if (!missing.length) {
      slot.innerHTML = "";
      return;
    }
    slot.innerHTML = `<button type="button" id="ds-import-missing-btn" class="ds-blk-btn active">+ ${missing.length} neu berechnete ${
      missing.length === 1 ? "Modul" : "Module"
    } übernehmen</button>`;
    document.getElementById("ds-import-missing-btn")?.addEventListener("click", () => {
      pushUndoSnapshot();
      const count = importCalculatedModulesIntoDoc(doc, missing.map((m) => m.id));
      renderAll();
      scheduleAutosave();
      setNotice(`${count} weitere berechnete ${count === 1 ? "Kapitel" : "Kapitel"} ins Dossier übernommen.`);
    });
  }

  /* --------------------------------------------------------------------------
   * Render: Linke Spalte (Gliederung + Bausteine)
   * -------------------------------------------------------------------------- */
  function getBlockShortLabel(blk) {
    if (blk.type === "richtext") return blk.heading || B().stripHtmlToText(blk.html).slice(0, 32) || "Textabschnitt";
    if (blk.type === "callout") return blk.heading || "Impuls-Box";
    if (blk.type === "heading") return blk.text || "Überschrift";
    if (blk.type === "chart_svg") return blk.caption || "Grafik (SVG)";
    if (blk.type === "data_table") return blk.title || "Datentabelle";
    if (blk.type === "signature") return "Berater-Signatur";
    if (blk.type === "page_break") return "Seitenumbruch";
    if (blk.type === "divider") return "Trennlinie";
    return "Baustein";
  }

  function renderLeftPane() {
    const wrap = document.getElementById("ds-left-content");
    if (!wrap || !doc) return;

    if (leftTab === "outline") {
      const chaptersHtml = (doc.chapters || [])
        .map((ch, idx) => {
          const isActiveCh = ch.id === selectedChapterId;
          const blocksList = (ch.blocks || [])
            .map((blk) => {
              const isActiveBlk = blk.id === selectedBlockId;
              return `
                <button type="button" class="ds-outline-block-btn ${isActiveBlk ? "active" : ""}" data-jump-ch="${esc(ch.id)}" data-jump-blk="${esc(blk.id)}">
                  <span class="ds-outline-block-label">${esc(getBlockShortLabel(blk))}</span>
                  ${blk.edited ? `<span class="ds-edited-dot" title="Manuell bearbeitet"></span>` : ""}
                </button>`;
            })
            .join("");

          return `
            <div class="ds-outline-item ${isActiveCh ? "active" : ""} ${!ch.visible ? "is-hidden" : ""}" draggable="true" data-outline-ch="${esc(ch.id)}">
              <div class="ds-outline-head">
                <span class="ds-drag-handle" title="Kapitel per Drag & Drop verschieben">&#8942;&#8942;</span>
                <button type="button" class="ds-outline-title-btn" data-select-ch="${esc(ch.id)}" title="${esc(ch.title)}">
                  ${idx + 1}. ${esc(ch.title)}
                </button>
                <div class="ds-outline-mini-actions">
                  <button type="button" class="ds-mini-icon" data-ch-up="${esc(ch.id)}" title="Nach oben">&#8593;</button>
                  <button type="button" class="ds-mini-icon" data-ch-down="${esc(ch.id)}" title="Nach unten">&#8595;</button>
                  <button type="button" class="ds-mini-icon" data-ch-vis="${esc(ch.id)}" title="${ch.visible ? "Ausblenden" : "Einblenden"}">${ch.visible ? "&#9673;" : "&#9675;"}</button>
                  <button type="button" class="ds-mini-icon danger" data-ch-del="${esc(ch.id)}" title="Kapitel entfernen">&times;</button>
                </div>
              </div>
              ${blocksList ? `<div class="ds-outline-blocks">${blocksList}</div>` : ""}
            </div>`;
        })
        .join("");

      wrap.innerHTML = `
        <div class="ds-outline-item ${!selectedChapterId ? "active" : ""}">
          <div class="ds-outline-head">
            <button type="button" class="ds-outline-title-btn" id="ds-jump-cover-btn">Deckblatt &amp; Einleitung</button>
          </div>
        </div>
        ${chaptersHtml || `<div style="font-size:0.78rem;color:var(--dash-muted);padding:0.4rem 0.2rem;">Noch keine Kapitel im Dossier. Füge berechnete Module oder eigene Freitext-Kapitel hinzu.</div>`}
        <div style="display:flex;flex-direction:column;gap:0.45rem;margin-top:0.35rem;">
          <button type="button" id="ds-open-mod-picker-btn" class="ds-btn-soft">+ Modul-Kapitel hinzufügen (70)</button>
          <button type="button" id="ds-add-custom-chapter-btn" class="ds-btn-soft">+ Eigenes Freitext-Kapitel</button>
          <button type="button" id="ds-autocalc-basis-btn" class="ds-btn-soft">Basis-Module (Radix, Transite, Solar) laden</button>
        </div>
      `;

      bindOutlineEvents(wrap);
      return;
    }

    // Tab 2: Baustein-Bibliothek + Sitzungsnotizen aus Klienten-Akte
    const q = snippetSearch.trim().toLowerCase();
    const snippets = B()
      .getAllSnippets()
      .filter((s) => {
        if (!q) return true;
        return `${s.title} ${s.category} ${s.heading} ${B().stripHtmlToText(s.html)}`.toLowerCase().includes(q);
      });

    const activeClient = getActiveClient();
    const sessions = activeClient?.sessions || [];
    const clientNotesHtml =
      activeClient && (activeClient.intakeQuestion || sessions.length)
        ? `
          <div class="ds-inspector-card">
            <h4>Aus Klienten-Akte (${esc(activeClient.displayName)})</h4>
            ${
              activeClient.intakeQuestion
                ? `<div class="ds-snippet-card">
                    <div class="ds-snippet-cat">Anliegen / Fokus</div>
                    <div class="ds-snippet-preview">${esc(activeClient.intakeQuestion)}</div>
                    <button type="button" class="ds-blk-btn" data-insert-intake="1">+ Als Impuls-Box einfügen</button>
                  </div>`
                : ""
            }
            ${sessions
              .slice(0, 5)
              .map(
                (s, i) => `
                  <div class="ds-snippet-card">
                    <div class="ds-snippet-cat">Sitzung · ${esc((s.date || "").slice(0, 10))}</div>
                    <div class="ds-snippet-preview">${esc(s.note || s.text || "")}</div>
                    <button type="button" class="ds-blk-btn" data-insert-session="${i}">+ Als Notiz-Block einfügen</button>
                  </div>`
              )
              .join("")}
          </div>`
        : "";

    const newSnippetFormHtml = showNewSnippetForm
      ? `
        <form id="ds-new-snippet-form" class="ds-inline-form">
          <strong style="font-size:0.8rem;">Neuen Textbaustein anlegen</strong>
          <input type="text" id="ds-ns-title" class="ds-input" placeholder="Titel (z. B. Abschluss-Hinweis)" required />
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.35rem;">
            <input type="text" id="ds-ns-cat" class="ds-input" placeholder="Kategorie" value="Eigene" />
            <select id="ds-ns-type" class="ds-input">
              <option value="richtext">Textabschnitt</option>
              <option value="callout">Impuls-Box</option>
            </select>
          </div>
          <textarea id="ds-ns-body" rows="3" class="ds-input" placeholder="Textinhalt des Bausteins…" required></textarea>
          <div style="display:flex;gap:0.35rem;">
            <button type="submit" class="ds-blk-btn active">Speichern</button>
            <button type="button" id="ds-ns-cancel" class="ds-blk-btn">Abbrechen</button>
          </div>
        </form>`
      : `<button type="button" id="ds-show-ns-btn" class="ds-btn-soft">+ Eigenen Baustein erstellen</button>`;

    wrap.innerHTML = `
      <input type="search" id="ds-snippet-search" class="ds-input" placeholder="Bausteine durchsuchen…" value="${esc(snippetSearch)}" />
      ${newSnippetFormHtml}
      ${clientNotesHtml}
      ${snippets
        .map(
          (s) => `
          <div class="ds-snippet-card">
            <div class="ds-snippet-top">
              <span class="ds-snippet-cat">${esc(s.category || "Baustein")}</span>
              ${!s.builtin ? `<button type="button" class="ds-mini-icon danger" data-del-snippet="${esc(s.id)}" title="Eigenen Baustein löschen">&times;</button>` : ""}
            </div>
            <div class="ds-snippet-title">${esc(s.title)}</div>
            <div class="ds-snippet-preview">${esc(s.blockType === "signature" ? s.greeting : B().stripHtmlToText(s.html))}</div>
            <div class="ds-snippet-actions">
              <button type="button" class="ds-blk-btn active" data-insert-snippet="${esc(s.id)}">+ Ins Dossier einfügen</button>
            </div>
          </div>`
        )
        .join("")}
    `;

    bindSnippetsEvents(wrap, activeClient);
  }

  function bindOutlineEvents(wrap) {
    wrap.querySelector("#ds-jump-cover-btn")?.addEventListener("click", () => {
      selectedChapterId = null;
      selectedBlockId = null;
      document.getElementById("ds-sheet-cover")?.scrollIntoView({ behavior: "smooth", block: "start" });
      renderLeftPane();
    });

    wrap.querySelectorAll("[data-select-ch]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedChapterId = btn.dataset.selectCh;
        selectedBlockId = null;
        document.getElementById(`ds-sheet-${selectedChapterId}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
        renderLeftPane();
      });
    });

    wrap.querySelectorAll("[data-jump-blk]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedChapterId = btn.dataset.jumpCh;
        selectedBlockId = btn.dataset.jumpBlk;
        renderLeftPane();
        renderCanvasSelectionState();
        document.getElementById(`ds-blk-${selectedBlockId}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
      });
    });

    wrap.querySelectorAll("[data-ch-up]").forEach((btn) => {
      btn.addEventListener("click", () => moveChapter(btn.dataset.chUp, -1));
    });
    wrap.querySelectorAll("[data-ch-down]").forEach((btn) => {
      btn.addEventListener("click", () => moveChapter(btn.dataset.chDown, 1));
    });
    wrap.querySelectorAll("[data-ch-vis]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ch = findChapter(btn.dataset.chVis);
        if (!ch) return;
        pushUndoSnapshot();
        ch.visible = !ch.visible;
        renderAll();
        scheduleAutosave();
      });
    });
    wrap.querySelectorAll("[data-ch-del]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ch = findChapter(btn.dataset.chDel);
        if (!ch) return;
        pushUndoSnapshot();
        doc.chapters = doc.chapters.filter((c) => c.id !== ch.id);
        if (selectedChapterId === ch.id) selectedChapterId = doc.chapters[0]?.id || null;
        renderAll();
        scheduleAutosave();
        setNotice(`Kapitel „${ch.title}“ entfernt.`);
      });
    });

    // HTML5 Drag & Drop für Kapitel-Reihenfolge
    wrap.querySelectorAll("[data-outline-ch]").forEach((item) => {
      item.addEventListener("dragstart", (e) => {
        dragChapterId = item.dataset.outlineCh;
        e.dataTransfer.effectAllowed = "move";
      });
      item.addEventListener("dragover", (e) => {
        e.preventDefault();
        item.classList.add("drag-over");
      });
      item.addEventListener("dragleave", () => item.classList.remove("drag-over"));
      item.addEventListener("drop", (e) => {
        e.preventDefault();
        item.classList.remove("drag-over");
        const targetId = item.dataset.outlineCh;
        if (!dragChapterId || dragChapterId === targetId) return;
        const fromIdx = doc.chapters.findIndex((c) => c.id === dragChapterId);
        const toIdx = doc.chapters.findIndex((c) => c.id === targetId);
        if (fromIdx < 0 || toIdx < 0) return;
        pushUndoSnapshot();
        const [moved] = doc.chapters.splice(fromIdx, 1);
        doc.chapters.splice(toIdx, 0, moved);
        dragChapterId = null;
        renderAll();
        scheduleAutosave();
        setNotice("Kapitel-Reihenfolge aktualisiert.");
      });
    });

    wrap.querySelector("#ds-open-mod-picker-btn")?.addEventListener("click", () => {
      document.getElementById("ds-mod-picker")?.classList.remove("hidden");
      renderModulePickerGrid();
      document.getElementById("ds-picker-search")?.focus();
    });

    wrap.querySelector("#ds-add-custom-chapter-btn")?.addEventListener("click", () => {
      pushUndoSnapshot();
      const ch = B().createChapter("Persönliche Zusammenfassung & Empfehlungen", null, [
        B().createBlock("richtext", {
          heading: "Wesentliche Erkenntnisse unseres Gesprächs",
          html: "<p>Fassen Sie hier Ihre wichtigsten Beobachtungen und persönlichen Empfehlungen zusammen…</p>",
          custom: true,
          edited: true,
        }),
      ]);
      doc.chapters.push(ch);
      selectedChapterId = ch.id;
      selectedBlockId = ch.blocks[0].id;
      renderAll();
      scheduleAutosave();
      document.getElementById(`ds-sheet-${ch.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
      setNotice("Eigenes Freitext-Kapitel hinzugefügt.");
    });

    wrap.querySelector("#ds-autocalc-basis-btn")?.addEventListener("click", async (e) => {
      const btn = e.currentTarget;
      if (!ctxHooks.calculateModulesForDossier) return;
      btn.disabled = true;
      setNotice("Berechne Basis-Module (Radix, Transite, Progressionen)…");
      try {
        await ctxHooks.calculateModulesForDossier(["western", "transits", "progressions"]);
        pushUndoSnapshot();
        const count = importCalculatedModulesIntoDoc(doc, ["western", "transits", "progressions"]);
        renderAll();
        scheduleAutosave();
        setNotice(
          count
            ? `${count} Basis-Kapitel berechnet & ins Dossier übernommen.`
            : "Alle Basis-Module sind bereits im Dossier enthalten."
        );
      } catch (err) {
        setNotice(err?.message || "Basis-Berechnung fehlgeschlagen.", true);
      } finally {
        btn.disabled = false;
      }
    });
  }

  function bindSnippetsEvents(wrap, activeClient) {
    wrap.querySelector("#ds-snippet-search")?.addEventListener("input", (e) => {
      snippetSearch = e.target.value || "";
      renderLeftPane();
    });

    wrap.querySelector("#ds-show-ns-btn")?.addEventListener("click", () => {
      showNewSnippetForm = true;
      renderLeftPane();
    });
    wrap.querySelector("#ds-ns-cancel")?.addEventListener("click", () => {
      showNewSnippetForm = false;
      renderLeftPane();
    });
    wrap.querySelector("#ds-new-snippet-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const title = document.getElementById("ds-ns-title")?.value.trim();
      const category = document.getElementById("ds-ns-cat")?.value.trim() || "Eigene";
      const blockType = document.getElementById("ds-ns-type")?.value || "richtext";
      const bodyText = document.getElementById("ds-ns-body")?.value.trim() || "";
      if (!title || !bodyText) return;
      const html = bodyText
        .split(/\n+/)
        .map((line) => `<p>${esc(line.trim())}</p>`)
        .join("");
      B().saveCustomSnippet({ title, category, blockType, heading: title, html });
      showNewSnippetForm = false;
      renderLeftPane();
      setNotice(`Eigener Baustein „${title}“ in der Bibliothek gespeichert.`);
    });

    wrap.querySelectorAll("[data-del-snippet]").forEach((btn) => {
      btn.addEventListener("click", () => {
        B().deleteCustomSnippet(btn.dataset.delSnippet);
        renderLeftPane();
        setNotice("Baustein entfernt.");
      });
    });

    wrap.querySelectorAll("[data-insert-snippet]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const snip = B()
          .getAllSnippets()
          .find((s) => s.id === btn.dataset.insertSnippet);
        if (!snip) return;
        insertBlockAtCursor(B().createBlockFromSnippet(snip));
        setNotice(`Baustein „${snip.title}“ eingefügt.`);
      });
    });

    wrap.querySelector("[data-insert-intake]")?.addEventListener("click", () => {
      if (!activeClient?.intakeQuestion) return;
      insertBlockAtCursor(
        B().createBlock("callout", {
          tone: "brass",
          heading: "Anliegen & Beratungsfokus",
          html: `<p>${esc(activeClient.intakeQuestion)}</p>`,
          custom: true,
          edited: true,
        })
      );
      setNotice("Klienten-Anliegen als Impuls-Box eingefügt.");
    });

    wrap.querySelectorAll("[data-insert-session]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.insertSession);
        const s = activeClient?.sessions?.[idx];
        if (!s) return;
        insertBlockAtCursor(
          B().createBlock("richtext", {
            heading: `Gesprächsnotiz (${(s.date || "").slice(0, 10)})`,
            html: `<p>${esc(s.note || s.text || "")}</p>`,
            custom: true,
            edited: true,
          })
        );
        setNotice("Sitzungsnotiz ins Dossier übernommen.");
      });
    });
  }

  function insertBlockAtCursor(newBlock, targetChId = null, insertIndex = null) {
    pushUndoSnapshot();
    let ch = targetChId ? findChapter(targetChId) : findChapter(selectedChapterId);
    if (!ch) {
      ch = doc.chapters[doc.chapters.length - 1];
    }
    if (!ch) {
      ch = B().createChapter("Persönliche Beratungshinweise", null, []);
      doc.chapters.push(ch);
    }

    if (insertIndex !== null && insertIndex >= 0 && insertIndex <= ch.blocks.length) {
      ch.blocks.splice(insertIndex, 0, newBlock);
    } else if (selectedBlockId && ch.id === selectedChapterId) {
      const idx = ch.blocks.findIndex((b) => b.id === selectedBlockId);
      if (idx >= 0) ch.blocks.splice(idx + 1, 0, newBlock);
      else ch.blocks.push(newBlock);
    } else {
      ch.blocks.push(newBlock);
    }

    selectedChapterId = ch.id;
    selectedBlockId = newBlock.id;
    renderAll();
    scheduleAutosave();
    setTimeout(() => {
      document.getElementById(`ds-blk-${newBlock.id}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 30);
  }

  function moveChapter(chId, delta) {
    const idx = doc.chapters.findIndex((c) => c.id === chId);
    const nextIdx = idx + delta;
    if (idx < 0 || nextIdx < 0 || nextIdx >= doc.chapters.length) return;
    pushUndoSnapshot();
    const [item] = doc.chapters.splice(idx, 1);
    doc.chapters.splice(nextIdx, 0, item);
    renderAll();
    scheduleAutosave();
  }

  /* --------------------------------------------------------------------------
   * Render: Modul-Picker (alle 70 Module)
   * -------------------------------------------------------------------------- */
  function renderModulePickerGrid() {
    const grid = document.getElementById("ds-picker-grid");
    if (!grid || !doc) return;
    const cache = ctxHooks.getCache?.() || {};
    const existingMods = new Set(doc.chapters.map((c) => c.sourceModule).filter(Boolean));
    const q = pickerSearch.trim().toLowerCase();
    const defs = getAllModuleDefs().filter((m) => !q || `${m.label} ${m.id}`.toLowerCase().includes(q));

    grid.innerHTML = defs
      .map((m) => {
        const hasData = Boolean(cache[m.id]);
        const alreadyIn = existingMods.has(m.id);
        return `
          <div class="ds-mod-pick-item">
            <div class="ds-mod-pick-meta">
              <div class="ds-mod-pick-title">${esc(m.label)}</div>
              <div class="ds-mod-pick-status ${hasData ? "is-ready" : ""}">
                ${alreadyIn ? "Bereits im Dossier" : hasData ? "Berechnet · sofort verfügbar" : "Noch nicht berechnet"}
              </div>
            </div>
            <button type="button" class="ds-blk-btn ${hasData && !alreadyIn ? "active" : ""}" data-pick-mod="${esc(m.id)}">
              ${alreadyIn ? "Neu importieren" : hasData ? "Übernehmen" : "Berechnen & einfügen"}
            </button>
          </div>`;
      })
      .join("");

    grid.querySelectorAll("[data-pick-mod]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const modId = btn.dataset.pickMod;
        const label = defs.find((d) => d.id === modId)?.label || modId;
        btn.disabled = true;
        btn.textContent = "Lädt…";
        try {
          const cacheNow = ctxHooks.getCache?.() || {};
          if (!cacheNow[modId] && ctxHooks.calculateModulesForDossier) {
            await ctxHooks.calculateModulesForDossier([modId]);
          }
          const updatedCache = ctxHooks.getCache?.() || {};
          const interpCache = ctxHooks.getInterpretationCache?.() || {};
          const fresh = B().buildChapterFromModule(modId, label, updatedCache, interpCache);
          if (!fresh) throw new Error("Für dieses Modul konnten keine Daten geladen werden.");

          pushUndoSnapshot();
          const existIdx = doc.chapters.findIndex((c) => c.sourceModule === modId);
          if (existIdx >= 0) {
            doc.chapters[existIdx] = B().mergeRefreshedChapter(doc.chapters[existIdx], fresh, false);
            selectedChapterId = doc.chapters[existIdx].id;
          } else {
            doc.chapters.push(fresh);
            selectedChapterId = fresh.id;
          }
          selectedBlockId = fresh.blocks[0]?.id || null;
          document.getElementById("ds-mod-picker")?.classList.add("hidden");
          renderAll();
          scheduleAutosave();
          setNotice(`Kapitel „${fresh.title}“ ins Dossier übernommen.`);
        } catch (err) {
          setNotice(err?.message || "Modul konnte nicht übernommen werden.", true);
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  /* --------------------------------------------------------------------------
   * Render: Mittlere Spalte — Direct-Manipulation A4-Canvas
   * -------------------------------------------------------------------------- */
  function renderInsertStrip(chId, insertIndex, alwaysShow = false) {
    return `
      <div class="ds-insert-strip ${alwaysShow ? "always-show" : ""}" data-ins-ch="${esc(chId)}" data-ins-idx="${insertIndex}">
        <button type="button" class="ds-insert-pill" data-ins-type="richtext">+ Text</button>
        <button type="button" class="ds-insert-pill" data-ins-type="callout">+ Impuls-Box</button>
        <button type="button" class="ds-insert-pill" data-ins-type="heading">+ Überschrift</button>
        <button type="button" class="ds-insert-pill" data-ins-type="signature">+ Signatur</button>
        <button type="button" class="ds-insert-pill" data-ins-type="divider">+ Trennlinie</button>
        <button type="button" class="ds-insert-pill" data-ins-type="page_break">+ Seitenumbruch</button>
      </div>`;
  }

  function renderBlockEditableHtml(chId, blk, idx, total) {
    const isSel = blk.id === selectedBlockId;
    const typeLabels = {
      richtext: "Textbaustein",
      callout: "Impuls-Box",
      heading: "Zwischenüberschrift",
      chart_svg: "Grafik (SVG)",
      data_table: "Datentabelle",
      signature: "Abschluss & Signatur",
      page_break: "Seitenumbruch",
      divider: "Trennlinie",
    };

    const canReset =
      (blk.type === "richtext" || blk.type === "callout") &&
      blk.edited &&
      !blk.custom &&
      blk.sourceOriginalHtml;

    let bodyHtml = "";

    if (blk.type === "richtext") {
      bodyHtml = `
        <div class="ds-print-richtext">
          <h3 class="ds-editable" contenteditable="true" data-placeholder="Abschnitts-Überschrift (optional)…" data-bind-blk-field="heading">${esc(blk.heading || "")}</h3>
          <div class="ds-print-rich ds-editable" contenteditable="true" data-placeholder="Text hier direkt bearbeiten…" data-bind-blk-html="1">${B().sanitizeRichHtml(blk.html)}</div>
        </div>`;
    } else if (blk.type === "callout") {
      bodyHtml = `
        <aside class="ds-print-callout ds-tone-${esc(blk.tone || "brass")}">
          <h4 class="ds-editable" contenteditable="true" data-placeholder="Box-Titel…" data-bind-blk-field="heading">${esc(blk.heading || "")}</h4>
          <div class="ds-print-rich ds-editable" contenteditable="true" data-placeholder="Reflexionsfragen oder Impuls eingeben…" data-bind-blk-html="1">${B().sanitizeRichHtml(blk.html)}</div>
        </aside>`;
    } else if (blk.type === "heading") {
      bodyHtml = `
        <div class="ds-print-subheading">
          <h3 class="ds-editable" contenteditable="true" data-placeholder="Zwischenüberschrift…" data-bind-blk-field="text">${esc(blk.text || "")}</h3>
          <p class="ds-editable" contenteditable="true" data-placeholder="Optionaler Untertitel…" data-bind-blk-field="subtitle">${esc(blk.subtitle || "")}</p>
        </div>`;
    } else if (blk.type === "chart_svg") {
      bodyHtml = `
        <figure class="ds-print-figure ds-svg-${esc(blk.size || "medium")}">
          <div class="ds-print-radix-wrap">${blk.svgMarkup || "<p>Keine Grafik vorhanden.</p>"}</div>
          <figcaption class="ds-editable" contenteditable="true" data-placeholder="Bildunterschrift ergänzen…" data-bind-blk-field="caption">${esc(blk.caption || "")}</figcaption>
        </figure>`;
    } else if (blk.type === "data_table") {
      const visibleRows = (blk.rows || []).filter((r) => r.visible);
      const head = (blk.columns || []).map((c) => `<th>${esc(c)}</th>`).join("");
      const body = visibleRows
        .map((r) => `<tr>${(r.cells || []).map((cell) => `<td>${esc(cell)}</td>`).join("")}</tr>`)
        .join("");
      const isExpanded = expandedTableBlockIds.has(blk.id);
      const pickerHtml = isExpanded
        ? `<div class="ds-table-row-picker">
            <strong style="font-size:0.74rem;color:#5a492a;">Zeilen im PDF ein-/ausblenden (${visibleRows.length}/${(blk.rows || []).length} aktiv):</strong>
            ${(blk.rows || [])
              .map(
                (r) => `
                <label class="ds-table-row-chk">
                  <input type="checkbox" data-tbl-row-toggle="${esc(r.id)}" ${r.visible ? "checked" : ""} />
                  <span>${esc((r.cells || []).join(" · "))}</span>
                </label>`
              )
              .join("")}
          </div>`
        : "";
      bodyHtml = `
        <div class="ds-print-table-block">
          <h3 class="ds-editable" contenteditable="true" data-placeholder="Tabellen-Titel…" data-bind-blk-field="title">${esc(blk.title || "")}</h3>
          <table><thead><tr>${head}</tr></thead><tbody>${body || `<tr><td colspan="${(blk.columns || []).length || 1}">Alle Zeilen ausgeblendet.</td></tr>`}</tbody></table>
          <p class="ds-print-table-note ds-editable" contenteditable="true" data-placeholder="Optionale Anmerkung oder Erläuterung unter der Tabelle…" data-bind-blk-field="note">${esc(blk.note || "")}</p>
          ${pickerHtml}
        </div>`;
    } else if (blk.type === "signature") {
      bodyHtml = `
        <div class="ds-print-signature">
          <p class="ds-sig-greeting ds-editable" contenteditable="true" data-placeholder="Grußformel…" data-bind-blk-field="greeting">${esc(blk.greeting || "")}</p>
          <div class="ds-sig-line"></div>
          <div class="ds-sig-meta">
            <strong class="ds-editable" contenteditable="true" data-placeholder="Name / Praxis…" data-bind-blk-field="signerName">${esc(blk.signerName || "")}</strong>
            <span class="ds-editable" contenteditable="true" data-placeholder="Rolle / Zusatz…" data-bind-blk-field="signerRole">${esc(blk.signerRole || "")}</span>
            <span class="ds-sig-date ds-editable" contenteditable="true" data-placeholder="Datum…" data-bind-blk-field="dateLine">${esc(blk.dateLine || "")}</span>
          </div>
        </div>`;
    } else if (blk.type === "page_break") {
      bodyHtml = `<div class="ds-page-break-visual"><span>Manueller Seitenumbruch im PDF</span></div>`;
    } else if (blk.type === "divider") {
      bodyHtml = `<div class="ds-print-divider"><span>&#10022;</span></div>`;
    }

    // Typ-spezifische Schnell-Buttons in der Block-Aktionsleiste
    let extraControls = "";
    if (blk.type === "richtext" || blk.type === "callout") {
      extraControls += `<button type="button" class="ds-blk-btn" data-blk-act="toggle-callout" title="Zwischen Text und Impuls-Box wechseln">${
        blk.type === "callout" ? "Als Text" : "Als Box"
      }</button>`;
    }
    if (blk.type === "callout") {
      extraControls += ["brass", "sage", "slate"]
        .map(
          (t) =>
            `<button type="button" class="ds-blk-btn ${blk.tone === t ? "active" : ""}" data-blk-tone="${t}">${
              t === "brass" ? "Messing" : t === "sage" ? "Salbei" : "Schiefer"
            }</button>`
        )
        .join("");
    }
    if (blk.type === "chart_svg") {
      extraControls += ["compact", "medium", "large"]
        .map(
          (sz) =>
            `<button type="button" class="ds-blk-btn ${blk.size === sz ? "active" : ""}" data-blk-size="${sz}">${
              sz === "compact" ? "Klein" : sz === "medium" ? "Mittel" : "Groß"
            }</button>`
        )
        .join("");
    }
    if (blk.type === "data_table") {
      const isExp = expandedTableBlockIds.has(blk.id);
      extraControls += `<button type="button" class="ds-blk-btn ${isExp ? "active" : ""}" data-blk-act="toggle-rows">Zeilen filtern</button>`;
    }

    return `
      <div id="ds-blk-${esc(blk.id)}" class="ds-block-shell ${isSel ? "is-selected" : ""} ${!blk.visible ? "is-muted" : ""}" data-ch-id="${esc(chId)}" data-blk-id="${esc(blk.id)}">
        <div class="ds-block-chrome">
          <div class="ds-block-meta">
            <span>${esc(typeLabels[blk.type] || "Baustein")}</span>
            ${blk.edited ? `<span class="ds-badge-edited">Bearbeitet</span>` : ""}
            ${blk.pageBreakBefore ? `<span class="ds-badge-edited">Neue Seite</span>` : ""}
          </div>
          <div class="ds-block-actions">
            ${extraControls}
            ${idx > 0 ? `<button type="button" class="ds-blk-btn" data-blk-act="up" title="Nach oben">&#8593;</button>` : ""}
            ${idx < total - 1 ? `<button type="button" class="ds-blk-btn" data-blk-act="down" title="Nach unten">&#8595;</button>` : ""}
            <button type="button" class="ds-blk-btn ${blk.pageBreakBefore ? "active" : ""}" data-blk-act="break" title="Seitenumbruch vor diesem Block">Umbruch</button>
            <button type="button" class="ds-blk-btn" data-blk-act="dup" title="Block duplizieren">Kopie</button>
            ${
              blk.type === "richtext" || blk.type === "callout" || blk.type === "signature"
                ? `<button type="button" class="ds-blk-btn" data-blk-act="save-snippet" title="In Baustein-Bibliothek speichern">Als Baustein</button>`
                : ""
            }
            ${canReset ? `<button type="button" class="ds-blk-btn" data-blk-act="reset" title="Auf generiertes Original zurücksetzen">Original</button>` : ""}
            <button type="button" class="ds-blk-btn" data-blk-act="vis" title="Im PDF ein-/ausblenden">${blk.visible ? "Sichtbar" : "Versteckt"}</button>
            <button type="button" class="ds-blk-btn danger" data-blk-act="del" title="Block löschen">&times;</button>
          </div>
        </div>
        ${bodyHtml}
      </div>`;
  }

  function renderCanvas() {
    const zoomWrap = document.getElementById("ds-canvas-zoom-wrap");
    if (!zoomWrap || !doc) return;

    const settings = doc.settings || {};
    const branding = doc.branding || {};
    const cover = doc.cover || {};
    const visibleChapters = (doc.chapters || []).filter((c) => c.visible);

    const logoHtml = branding.logoDataUrl
      ? `<div class="ds-print-logo-wrap"><img src="${esc(branding.logoDataUrl)}" alt="Praxis-Logo" class="ds-print-logo" /></div>`
      : "";

    const tocHtml =
      settings.showToc && visibleChapters.length
        ? `<div class="ds-print-toc">
            <div class="ds-print-toc-title">Inhaltsverzeichnis</div>
            <ol>${visibleChapters.map((ch) => `<li>${esc(ch.title)}</li>`).join("")}</ol>
          </div>`
        : "";

    const coverSheetHtml = `
      <div id="ds-sheet-cover" class="ds-a4-sheet">
        <section class="ds-print-cover">
          ${logoHtml}
          <div class="ds-print-brand ds-editable" contenteditable="true" data-placeholder="Praxisname…" data-bind-branding="practiceName">${esc(branding.practiceName || "")}</div>
          <div class="ds-print-brand-sub ds-editable" contenteditable="true" data-placeholder="Optionaler Praxis-Untertitel oder Slogan…" data-bind-branding="practiceSubtitle">${esc(branding.practiceSubtitle || "")}</div>
          <div class="ds-print-kicker ds-editable" contenteditable="true" data-placeholder="Ausgabe-Typ & Perspektive…" data-bind-cover="kickerOverride">${esc(
            cover.kickerOverride || [cover.edition, cover.subtitle].filter(Boolean).join(" · ")
          )}</div>
          <h1 class="ds-editable" contenteditable="true" data-placeholder="Dossier-Titel…" data-bind-cover="title">${esc(cover.title || "")}</h1>
          <p class="ds-print-client">
            <span class="ds-editable" contenteditable="true" data-bind-cover="recipientLabel">${esc(cover.recipientLabel || "Erstellt für")}</span>
            <strong class="ds-editable" contenteditable="true" data-placeholder="Name der Klient:in…" data-bind-cover="recipientName">${esc(cover.recipientName || "")}</strong>
          </p>
          <p class="ds-print-birth ds-editable" contenteditable="true" data-placeholder="Geburtsdaten / Beratungs-Datum…" data-bind-cover="birthLine">${esc(cover.birthLine || "")}</p>
          ${
            settings.solidarBadge
              ? `<div class="ds-solidar-pill">Zugang für alle · Solidar-Auswertung (kostenfrei bereitgestellt)</div>`
              : ""
          }
          <div class="ds-print-intro">
            <h3 class="ds-editable" contenteditable="true" data-placeholder="Überschrift Einleitung…" data-bind-cover="introHeading">${esc(cover.introHeading || "")}</h3>
            <div class="ds-print-rich ds-editable" contenteditable="true" data-placeholder="Persönliche Einleitung, Schwerpunktthemen oder Widmung direkt hier hineinschreiben…" data-bind-cover-html="introHtml">${B().sanitizeRichHtml(cover.introHtml || "<p></p>")}</div>
          </div>
          ${tocHtml}
          <div class="ds-print-footer-note">
            <span class="ds-editable" contenteditable="true" data-bind-cover="dateLine">${esc(cover.dateLine || "")}</span>
            ·
            <span class="ds-editable" contenteditable="true" data-bind-branding="footerNote">${esc(branding.footerNote || "")}</span>
            ${
              branding.practiceContact
                ? ` · <span class="ds-editable" contenteditable="true" data-bind-branding="practiceContact">${esc(branding.practiceContact)}</span>`
                : ""
            }
          </div>
        </section>
      </div>`;

    const chaptersHtml = (doc.chapters || [])
      .map((ch, idx) => {
        const blocksHtml = (ch.blocks || [])
          .map(
            (blk, bIdx) =>
              renderBlockEditableHtml(ch.id, blk, bIdx, ch.blocks.length) +
              renderInsertStrip(ch.id, bIdx + 1, false)
          )
          .join("");

        return `
          <div id="ds-sheet-${esc(ch.id)}" class="ds-a4-sheet ${!ch.visible ? "is-muted" : ""}" data-sheet-ch="${esc(ch.id)}">
            <div class="ds-chapter-bar">
              <span><strong>Kapitel ${idx + 1}</strong> ${ch.sourceModule ? `· Quelle: ${esc(ch.sourceModule)}` : "· Eigenes Freitext-Kapitel"}</span>
              <div style="display:flex;gap:0.3rem;align-items:center;">
                <button type="button" class="ds-blk-btn ${ch.pageBreakBefore ? "active" : ""}" data-ch-break="${esc(ch.id)}">Neue Seite</button>
                ${
                  ch.sourceModule
                    ? `<button type="button" class="ds-blk-btn" data-ch-refresh="${esc(ch.id)}" title="Unbearbeitete Blöcke aus Modul aktualisieren">Aus Modul abgleichen</button>`
                    : ""
                }
                <button type="button" class="ds-blk-btn" data-ch-hide="${esc(ch.id)}">${ch.visible ? "Aktiv" : "Versteckt"}</button>
              </div>
            </div>

            <div class="ds-chapter-head">
              <div class="ds-chapter-num">Kapitel ${idx + 1}</div>
              <h2 class="ds-editable" contenteditable="true" data-placeholder="Kapitel-Titel…" data-bind-ch-title="${esc(ch.id)}">${esc(ch.title)}</h2>
              <p class="ds-chapter-sub ds-editable" contenteditable="true" data-placeholder="Optionaler Kapitel-Untertitel…" data-bind-ch-sub="${esc(ch.id)}">${esc(ch.subtitle || "")}</p>
            </div>

            ${renderInsertStrip(ch.id, 0, ch.blocks.length === 0)}
            ${blocksHtml}
          </div>`;
      })
      .join("");

    zoomWrap.innerHTML = `
      <div class="ds-doc-root ds-scale-${esc(settings.fontScale || "normal")} ds-margins-${esc(settings.pageMargins || "normal")}" data-ds-theme="${esc(settings.theme || "parchment")}">
        ${coverSheetHtml}
        ${chaptersHtml}
      </div>`;

    applyZoom();
    bindCanvasEvents(zoomWrap);
  }

  function renderCanvasSelectionState() {
    document.querySelectorAll(".ds-block-shell").forEach((el) => {
      el.classList.toggle("is-selected", el.dataset.blkId === selectedBlockId);
    });
  }

  function bindCanvasEvents(root) {
    // Sauberes Paste-Handling für alle ContentEditable-Felder (keine Word-Fremdstyles!)
    root.querySelectorAll("[contenteditable='true']").forEach((el) => {
      el.addEventListener("paste", (e) => {
        e.preventDefault();
        const isRich = el.hasAttribute("data-bind-blk-html") || el.hasAttribute("data-bind-cover-html");
        if (isRich) {
          const htmlData = e.clipboardData?.getData("text/html");
          const plainData = e.clipboardData?.getData("text/plain") || "";
          const clean = htmlData
            ? B().sanitizeRichHtml(htmlData)
            : esc(plainData).replace(/\n/g, "<br/>");
          document.execCommand("insertHTML", false, clean);
        } else {
          const plain = (e.clipboardData?.getData("text/plain") || "").replace(/\r?\n/g, " ");
          document.execCommand("insertText", false, plain);
        }
      });
    });

    // Deckblatt-Bindings (kein Re-Render beim Tippen -> Cursor bleibt stabil!)
    root.querySelectorAll("[data-bind-cover]").forEach((el) => {
      el.addEventListener("input", () => {
        scheduleTextHistorySnapshot();
        const key = el.dataset.bindCover;
        doc.cover[key] = el.textContent || "";
        if (key === "recipientName") {
          const chip = document.getElementById("ds-client-chip-name");
          if (chip) chip.textContent = doc.cover.recipientName || "Klient:in";
        }
        scheduleAutosave();
        updateStatsOnly();
      });
    });

    root.querySelectorAll("[data-bind-cover-html]").forEach((el) => {
      el.addEventListener("input", () => {
        scheduleTextHistorySnapshot();
        doc.cover[el.dataset.bindCoverHtml] = B().sanitizeRichHtml(el.innerHTML);
        scheduleAutosave();
        updateStatsOnly();
      });
    });

    root.querySelectorAll("[data-bind-branding]").forEach((el) => {
      el.addEventListener("input", () => {
        scheduleTextHistorySnapshot();
        const key = el.dataset.bindBranding;
        doc.branding[key] = el.textContent || "";
        B().savePracticeBranding({ [key]: doc.branding[key] });
        const inspInput = document.getElementById(`ds-insp-${key}`);
        if (inspInput && document.activeElement !== inspInput) {
          inspInput.value = doc.branding[key];
        }
        scheduleAutosave();
      });
    });

    // Kapitel-Header Bindings
    root.querySelectorAll("[data-bind-ch-title]").forEach((el) => {
      el.addEventListener("input", () => {
        const ch = findChapter(el.dataset.bindChTitle);
        if (!ch) return;
        scheduleTextHistorySnapshot();
        ch.title = el.textContent || "";
        scheduleAutosave();
        renderLeftPane();
      });
    });
    root.querySelectorAll("[data-bind-ch-sub]").forEach((el) => {
      el.addEventListener("input", () => {
        const ch = findChapter(el.dataset.bindChSub);
        if (!ch) return;
        scheduleTextHistorySnapshot();
        ch.subtitle = el.textContent || "";
        scheduleAutosave();
      });
    });

    // Kapitel-Leisten-Aktionen
    root.querySelectorAll("[data-ch-break]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ch = findChapter(btn.dataset.chBreak);
        if (!ch) return;
        pushUndoSnapshot();
        ch.pageBreakBefore = !ch.pageBreakBefore;
        renderAll();
        scheduleAutosave();
      });
    });
    root.querySelectorAll("[data-ch-hide]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ch = findChapter(btn.dataset.chHide);
        if (!ch) return;
        pushUndoSnapshot();
        ch.visible = !ch.visible;
        renderAll();
        scheduleAutosave();
      });
    });
    root.querySelectorAll("[data-ch-refresh]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ch = findChapter(btn.dataset.chRefresh);
        if (!ch || !ch.sourceModule) return;
        const fresh = B().buildChapterFromModule(
          ch.sourceModule,
          ch.title,
          ctxHooks.getCache?.() || {},
          ctxHooks.getInterpretationCache?.() || {}
        );
        if (!fresh) {
          setNotice("Modul ist aktuell nicht im Arbeitsspeicher berechnet.", true);
          return;
        }
        pushUndoSnapshot();
        const idx = doc.chapters.findIndex((c) => c.id === ch.id);
        doc.chapters[idx] = B().mergeRefreshedChapter(ch, fresh, false);
        renderAll();
        scheduleAutosave();
        setNotice(`Kapitel „${ch.title}“ abgeglichen (manuell bearbeitete Blöcke geschützt).`);
      });
    });

    // Block-Shell Selektion & Inline-Edit-Bindings
    root.querySelectorAll(".ds-block-shell").forEach((shell) => {
      const chId = shell.dataset.chId;
      const blkId = shell.dataset.blkId;

      shell.addEventListener("mousedown", () => {
        if (selectedBlockId !== blkId || selectedChapterId !== chId) {
          selectedChapterId = chId;
          selectedBlockId = blkId;
          renderCanvasSelectionState();
        }
      });

      shell.querySelectorAll("[data-bind-blk-field]").forEach((el) => {
        el.addEventListener("input", () => {
          const { block } = findBlock(chId, blkId);
          if (!block) return;
          scheduleTextHistorySnapshot();
          block[el.dataset.bindBlkField] = el.textContent || "";
          block.edited = true;
          scheduleAutosave();
          updateStatsOnly();
        });
      });

      shell.querySelectorAll("[data-bind-blk-html]").forEach((el) => {
        el.addEventListener("input", () => {
          const { block } = findBlock(chId, blkId);
          if (!block) return;
          scheduleTextHistorySnapshot();
          block.html = B().sanitizeRichHtml(el.innerHTML);
          block.edited = true;
          scheduleAutosave();
          updateStatsOnly();
        });
      });

      shell.querySelectorAll("[data-blk-tone]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const { block } = findBlock(chId, blkId);
          if (!block) return;
          pushUndoSnapshot();
          block.tone = btn.dataset.blkTone;
          renderCanvas();
          scheduleAutosave();
        });
      });

      shell.querySelectorAll("[data-blk-size]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const { block } = findBlock(chId, blkId);
          if (!block) return;
          pushUndoSnapshot();
          block.size = btn.dataset.blkSize;
          renderCanvas();
          scheduleAutosave();
        });
      });

      shell.querySelectorAll("[data-tbl-row-toggle]").forEach((chk) => {
        chk.addEventListener("change", () => {
          const { block } = findBlock(chId, blkId);
          const row = block?.rows?.find((r) => r.id === chk.dataset.tblRowToggle);
          if (!row) return;
          pushUndoSnapshot();
          row.visible = chk.checked;
          block.edited = true;
          renderCanvas();
          scheduleAutosave();
          updateStatsOnly();
        });
      });

      shell.querySelectorAll("[data-blk-act]").forEach((btn) => {
        btn.addEventListener("click", () => {
          handleBlockAction(chId, blkId, btn.dataset.blkAct);
        });
      });
    });

    // Zwischenblock-Einfügeleisten
    root.querySelectorAll(".ds-insert-strip").forEach((strip) => {
      const chId = strip.dataset.insCh;
      const idx = Number(strip.dataset.insIdx);
      strip.querySelectorAll("[data-ins-type]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const type = btn.dataset.insType;
          const blk = B().createBlock(type, { custom: true, edited: type !== "divider" && type !== "page_break" });
          insertBlockAtCursor(blk, chId, idx);
        });
      });
    });
  }

  function handleBlockAction(chId, blkId, act) {
    const { chapter, block, index } = findBlock(chId, blkId);
    if (!chapter || !block) return;

    if (act === "up" && index > 0) {
      pushUndoSnapshot();
      const [m] = chapter.blocks.splice(index, 1);
      chapter.blocks.splice(index - 1, 0, m);
      renderAll();
      scheduleAutosave();
    } else if (act === "down" && index < chapter.blocks.length - 1) {
      pushUndoSnapshot();
      const [m] = chapter.blocks.splice(index, 1);
      chapter.blocks.splice(index + 1, 0, m);
      renderAll();
      scheduleAutosave();
    } else if (act === "break") {
      pushUndoSnapshot();
      block.pageBreakBefore = !block.pageBreakBefore;
      renderAll();
      scheduleAutosave();
    } else if (act === "dup") {
      pushUndoSnapshot();
      const copy = B().deepClone(block);
      copy.id = B().uid("blk");
      copy.custom = true;
      chapter.blocks.splice(index + 1, 0, copy);
      selectedBlockId = copy.id;
      renderAll();
      scheduleAutosave();
    } else if (act === "vis") {
      pushUndoSnapshot();
      block.visible = !block.visible;
      renderAll();
      scheduleAutosave();
    } else if (act === "del") {
      pushUndoSnapshot();
      chapter.blocks.splice(index, 1);
      if (selectedBlockId === blkId) selectedBlockId = chapter.blocks[Math.max(0, index - 1)]?.id || null;
      renderAll();
      scheduleAutosave();
    } else if (act === "toggle-callout") {
      pushUndoSnapshot();
      if (block.type === "callout") {
        block.type = "richtext";
      } else {
        block.type = "callout";
        block.tone = block.tone || "brass";
      }
      block.edited = true;
      renderAll();
      scheduleAutosave();
    } else if (act === "reset" && block.sourceOriginalHtml) {
      pushUndoSnapshot();
      block.html = block.sourceOriginalHtml;
      block.edited = false;
      renderAll();
      scheduleAutosave();
      setNotice("Textbaustein auf das generierte Original zurückgesetzt.");
    } else if (act === "toggle-rows") {
      if (expandedTableBlockIds.has(blkId)) expandedTableBlockIds.delete(blkId);
      else expandedTableBlockIds.add(blkId);
      renderCanvas();
    } else if (act === "save-snippet") {
      const title = window.prompt(
        "Unter welchem Namen soll dieser Baustein in deiner Bibliothek gespeichert werden?",
        block.heading || block.signerName || "Eigener Textbaustein"
      );
      if (!title) return;
      B().saveCustomSnippet({
        title: title.trim(),
        category: "Eigene",
        blockType: block.type,
        tone: block.tone || "brass",
        heading: block.heading || title.trim(),
        html: block.html || "",
        greeting: block.greeting || "",
        signerName: block.signerName || "",
        signerRole: block.signerRole || "",
      });
      leftTab = "snippets";
      document.querySelectorAll("[data-left-tab]").forEach((b) =>
        b.classList.toggle("active", b.dataset.leftTab === "snippets")
      );
      renderLeftPane();
      setNotice(`Baustein „${title.trim()}“ in der Bibliothek gespeichert.`);
    }
  }

  /* --------------------------------------------------------------------------
   * Render: Rechte Spalte (Design, Branding, Logo, Perspektive & Statistik)
   * -------------------------------------------------------------------------- */
  function renderRightPane() {
    const wrap = document.getElementById("ds-right-content");
    if (!wrap || !doc) return;
    const s = doc.settings || {};
    const br = doc.branding || {};
    const stats = B().computeDocStats(doc);

    wrap.innerHTML = `
      <div class="ds-inspector-card">
        <h4>Design &amp; Seitenlayout</h4>
        <div class="ds-field">
          <span>PDF-Design-Stil</span>
          <div class="ds-pill-group">
            ${[
              ["parchment", "Pergament"],
              ["modern", "Modern"],
              ["editorial", "Editorial"],
            ]
              .map(
                ([k, lbl]) =>
                  `<button type="button" class="ds-pill-btn ${s.theme === k ? "active" : ""}" data-set-theme="${k}">${lbl}</button>`
              )
              .join("")}
          </div>
        </div>

        <div class="ds-field">
          <span>Schriftgröße</span>
          <div class="ds-pill-group">
            ${[
              ["compact", "Kompakt"],
              ["normal", "Standard"],
              ["generous", "Groß"],
            ]
              .map(
                ([k, lbl]) =>
                  `<button type="button" class="ds-pill-btn ${s.fontScale === k ? "active" : ""}" data-set-scale="${k}">${lbl}</button>`
              )
              .join("")}
          </div>
        </div>

        <div class="ds-field">
          <span>Seitenränder</span>
          <div class="ds-pill-group">
            ${[
              ["narrow", "Schmal"],
              ["normal", "Standard"],
              ["wide", "Breit"],
            ]
              .map(
                ([k, lbl]) =>
                  `<button type="button" class="ds-pill-btn ${s.pageMargins === k ? "active" : ""}" data-set-margins="${k}">${lbl}</button>`
              )
              .join("")}
          </div>
        </div>

        <label class="ds-toggle-row">
          <span>Inhaltsverzeichnis auf Deckblatt</span>
          <input type="checkbox" id="ds-tog-toc" ${s.showToc ? "checked" : ""} />
        </label>
        <label class="ds-toggle-row">
          <span>Seitenzahlen (Seite X von Y)</span>
          <input type="checkbox" id="ds-tog-pagenums" ${s.showPageNumbers ? "checked" : ""} />
        </label>
        <label class="ds-toggle-row">
          <span>Laufende Kopfzeile im PDF</span>
          <input type="checkbox" id="ds-tog-header" ${s.showRunningHeader ? "checked" : ""} />
        </label>
        <label class="ds-toggle-row">
          <span>Solidar-Praxis-Badge</span>
          <input type="checkbox" id="ds-tog-solidar" ${s.solidarBadge ? "checked" : ""} />
        </label>
      </div>

      <div class="ds-inspector-card">
        <h4>Praxis-Branding &amp; Logo</h4>
        <div class="ds-logo-preview-row">
          ${
            br.logoDataUrl
              ? `<img src="${esc(br.logoDataUrl)}" alt="Praxis-Logo" class="ds-logo-thumb" />`
              : `<div class="ds-logo-thumb" style="display:flex;align-items:center;justify-content:center;font-size:0.65rem;color:#8c816f;">Logo</div>`
          }
          <div style="flex:1;display:flex;flex-direction:column;gap:0.25rem;">
            <label class="ds-blk-btn" style="text-align:center;cursor:pointer;">
              Logo wählen (PNG/SVG)
              <input type="file" id="ds-logo-upload" accept="image/png,image/jpeg,image/webp,image/svg+xml" style="display:none;" />
            </label>
            ${
              br.logoDataUrl
                ? `<button type="button" id="ds-logo-remove" class="ds-blk-btn danger">Logo entfernen</button>`
                : ""
            }
          </div>
        </div>

        <label class="ds-field">
          <span>Entwurfs-Name</span>
          <input type="text" id="ds-insp-docName" class="ds-input" value="${esc(doc.name || "")}" />
        </label>
        <label class="ds-field">
          <span>Ausgabe-Typ</span>
          <select id="ds-insp-edition" class="ds-input">
            ${["Erstberatung", "Jahresvorschau (12 Monate)", "Partner-Dossier", "Vertiefungs-Begleitheft", "Geschenk-Ausgabe"]
              .map((opt) => `<option value="${esc(opt)}" ${doc.cover?.edition === opt ? "selected" : ""}>${esc(opt)}</option>`)
              .join("")}
          </select>
        </label>
        <label class="ds-field">
          <span>Praxisname</span>
          <input type="text" id="ds-insp-practiceName" class="ds-input" value="${esc(br.practiceName || "")}" placeholder="z. B. Praxis Sternblick" />
        </label>
        <label class="ds-field">
          <span>Kontakt / Website</span>
          <input type="text" id="ds-insp-practiceContact" class="ds-input" value="${esc(br.practiceContact || "")}" placeholder="z. B. beratung@praxis.de" />
        </label>
        <label class="ds-field">
          <span>Standard-Fußzeile</span>
          <input type="text" id="ds-insp-footerNote" class="ds-input" value="${esc(br.footerNote || "")}" />
        </label>
      </div>

      <div class="ds-inspector-card">
        <h4>Text-Perspektive &amp; Abgleich</h4>
        <label class="ds-field">
          <span>Perspektive der Kapiteltexte</span>
          <select id="ds-perspective-select" class="ds-input">
            <option value="client_handout" ${s.perspective === "client_handout" ? "selected" : ""}>Klienten-Handout (ohne Vorhersagen)</option>
            <option value="counselor" ${s.perspective === "counselor" ? "selected" : ""}>Internes Berater-Briefing</option>
          </select>
        </label>
        <label class="ds-toggle-row">
          <span>Manuelle Bearbeitungen schützen</span>
          <input type="checkbox" id="ds-protect-edits" checked />
        </label>
        <button type="button" id="ds-refresh-perspective-btn" class="ds-btn-soft">Kapitel-Texte in Perspektive laden</button>
      </div>

      <div class="ds-inspector-card">
        <h4>Dokument-Übersicht</h4>
        <div class="ds-stats-grid" id="ds-stats-grid">
          <div class="ds-stat-box"><div class="ds-stat-val" id="ds-stat-pages">~${stats.estimatedPages}</div><div class="ds-stat-lbl">A4-Seiten</div></div>
          <div class="ds-stat-box"><div class="ds-stat-val" id="ds-stat-chapters">${stats.chapters}</div><div class="ds-stat-lbl">Kapitel</div></div>
          <div class="ds-stat-box"><div class="ds-stat-val" id="ds-stat-blocks">${stats.blocks}</div><div class="ds-stat-lbl">Bausteine</div></div>
          <div class="ds-stat-box"><div class="ds-stat-val" id="ds-stat-words">${stats.words}</div><div class="ds-stat-lbl">Wörter</div></div>
        </div>
      </div>
    `;

    bindRightPaneEvents(wrap);
  }

  function updateStatsOnly() {
    if (!doc) return;
    const st = B().computeDocStats(doc);
    const set = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.textContent = v;
    };
    set("ds-stat-pages", `~${st.estimatedPages}`);
    set("ds-stat-chapters", String(st.chapters));
    set("ds-stat-blocks", String(st.blocks));
    set("ds-stat-words", String(st.words));
  }

  function bindRightPaneEvents(wrap) {
    wrap.querySelectorAll("[data-set-theme]").forEach((btn) => {
      btn.addEventListener("click", () => {
        pushUndoSnapshot();
        doc.settings.theme = btn.dataset.setTheme;
        B().savePracticeBranding({ dossierTheme: doc.settings.theme });
        renderRightPane();
        renderCanvas();
        scheduleAutosave();
      });
    });

    wrap.querySelectorAll("[data-set-scale]").forEach((btn) => {
      btn.addEventListener("click", () => {
        pushUndoSnapshot();
        doc.settings.fontScale = btn.dataset.setScale;
        B().savePracticeBranding({ fontScale: doc.settings.fontScale });
        renderRightPane();
        renderCanvas();
        scheduleAutosave();
      });
    });

    wrap.querySelectorAll("[data-set-margins]").forEach((btn) => {
      btn.addEventListener("click", () => {
        pushUndoSnapshot();
        doc.settings.pageMargins = btn.dataset.setMargins;
        B().savePracticeBranding({ pageMargins: doc.settings.pageMargins });
        renderRightPane();
        renderCanvas();
        scheduleAutosave();
      });
    });

    const bindToggle = (id, key) => {
      wrap.querySelector(id)?.addEventListener("change", (e) => {
        pushUndoSnapshot();
        doc.settings[key] = e.target.checked;
        renderCanvas();
        scheduleAutosave();
      });
    };
    bindToggle("#ds-tog-toc", "showToc");
    bindToggle("#ds-tog-pagenums", "showPageNumbers");
    bindToggle("#ds-tog-header", "showRunningHeader");
    bindToggle("#ds-tog-solidar", "solidarBadge");

    wrap.querySelector("#ds-insp-docName")?.addEventListener("input", (e) => {
      doc.name = e.target.value;
      renderDraftSelector();
      scheduleAutosave();
    });

    wrap.querySelector("#ds-insp-edition")?.addEventListener("change", (e) => {
      pushUndoSnapshot();
      doc.cover.edition = e.target.value;
      doc.cover.kickerOverride = "";
      renderCanvas();
      scheduleAutosave();
    });

    ["practiceName", "practiceContact", "footerNote"].forEach((key) => {
      wrap.querySelector(`#ds-insp-${key}`)?.addEventListener("input", (e) => {
        doc.branding[key] = e.target.value;
        B().savePracticeBranding({ [key]: e.target.value });
        renderCanvas();
        scheduleAutosave();
      });
    });

    // Lokaler Praxis-Logo-Upload (PNG/JPG/WebP auf max 420px skaliert, SVG direkt)
    wrap.querySelector("#ds-logo-upload")?.addEventListener("change", async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      try {
        const dataUrl = await readLogoFileAsDataUrl(file);
        pushUndoSnapshot();
        doc.branding.logoDataUrl = dataUrl;
        B().savePracticeBranding({ logoDataUrl: dataUrl });
        renderRightPane();
        renderCanvas();
        scheduleAutosave();
        setNotice("Praxis-Logo lokal gespeichert und auf dem Deckblatt eingebunden.");
      } catch (err) {
        setNotice(err?.message || "Logo konnte nicht geladen werden.", true);
      }
    });

    wrap.querySelector("#ds-logo-remove")?.addEventListener("click", () => {
      pushUndoSnapshot();
      doc.branding.logoDataUrl = "";
      B().savePracticeBranding({ logoDataUrl: "" });
      renderRightPane();
      renderCanvas();
      scheduleAutosave();
      setNotice("Praxis-Logo entfernt.");
    });

    wrap.querySelector("#ds-perspective-select")?.addEventListener("change", (e) => {
      pushUndoSnapshot();
      doc.settings.perspective = e.target.value;
      doc.cover.subtitle = B().getPerspectiveLabel(doc.settings.perspective);
      doc.cover.kickerOverride = "";
      renderCanvas();
      scheduleAutosave();
    });

    wrap.querySelector("#ds-refresh-perspective-btn")?.addEventListener("click", async (e) => {
      const btn = e.currentTarget;
      const perspective = doc.settings.perspective || "client_handout";
      const protectEdits = Boolean(document.getElementById("ds-protect-edits")?.checked);
      const modIds = doc.chapters.map((c) => c.sourceModule).filter(Boolean);
      if (!modIds.length) {
        setNotice("Keine Modul-Kapitel im Dossier zum Aktualisieren vorhanden.", true);
        return;
      }
      if (!ctxHooks.reinterpretModulesWithPerspective) return;
      btn.disabled = true;
      setNotice("Lade Kapitel-Texte in der gewählten Perspektive…");
      try {
        await ctxHooks.reinterpretModulesWithPerspective(modIds, perspective);
        const cache = ctxHooks.getCache?.() || {};
        const interpCache = ctxHooks.getInterpretationCache?.() || {};
        pushUndoSnapshot();
        doc.chapters = doc.chapters.map((ch) => {
          if (!ch.sourceModule) return ch;
          const fresh = B().buildChapterFromModule(ch.sourceModule, ch.title, cache, interpCache);
          return fresh ? B().mergeRefreshedChapter(ch, fresh, !protectEdits) : ch;
        });
        renderAll();
        scheduleAutosave();
        setNotice(
          protectEdits
            ? "Kapitel-Texte aktualisiert (manuell bearbeitete Bausteine blieben geschützt)."
            : "Alle generierten Kapitel-Texte wurden vollständig aktualisiert."
        );
      } catch (err) {
        setNotice(err?.message || "Aktualisierung fehlgeschlagen.", true);
      } finally {
        btn.disabled = false;
      }
    });
  }

  function readLogoFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      if (file.size > 2 * 1024 * 1024) {
        reject(new Error("Bitte ein Logo unter 2 MB wählen."));
        return;
      }
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("Datei konnte nicht gelesen werden."));
      reader.onload = () => {
        const result = String(reader.result || "");
        if (file.type === "image/svg+xml" || result.length < 120_000) {
          resolve(result);
          return;
        }
        const img = new Image();
        img.onload = () => {
          const maxW = 420;
          const scale = Math.min(1, maxW / (img.width || maxW));
          const canvas = document.createElement("canvas");
          canvas.width = Math.max(1, Math.round(img.width * scale));
          canvas.height = Math.max(1, Math.round(img.height * scale));
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve(canvas.toDataURL("image/png", 0.92));
        };
        img.onerror = () => resolve(result);
        img.src = result;
      };
      reader.readAsDataURL(file);
    });
  }

  /* --------------------------------------------------------------------------
   * Render All & Routing-Einstieg
   * -------------------------------------------------------------------------- */
  function renderAll() {
    if (!doc) return;
    renderDraftSelector();
    renderMissingModulesBanner();
    renderLeftPane();
    renderCanvas();
    renderRightPane();
    updateUndoRedoButtons();
  }

  async function onRouteEnter() {
    if (!ensureMounted()) return;
    await loadOrInitializeDocument();
    renderAll();
    if (directPdfSupported === null) {
      checkPdfCapabilities();
    }
  }

  function openStudio() {
    if (window.PortalDashboard?.navigate) {
      window.PortalDashboard.navigate("dossier");
    } else {
      onRouteEnter();
    }
  }

  function toggleStudio(forceOpen = true) {
    if (forceOpen) openStudio();
    else if (window.PortalDashboard?.navigate) window.PortalDashboard.navigate("workspace");
  }

  function initDossierStudio(hooks = {}) {
    ctxHooks = hooks;

    document.getElementById("dossier-open-btn")?.addEventListener("click", () => openStudio());

    document.addEventListener("keydown", (e) => {
      const view = document.getElementById("dash-view-dossier");
      if (!view || view.classList.contains("hidden")) return;
      const isMod = e.ctrlKey || e.metaKey;
      if (isMod && e.key.toLowerCase() === "s") {
        e.preventDefault();
        flushPendingHistory();
        persistCurrentDraft(true);
      } else if (isMod && e.key.toLowerCase() === "z" && !e.shiftKey) {
        if (!document.activeElement?.isContentEditable) {
          e.preventDefault();
          performUndo();
        }
      } else if (isMod && (e.key.toLowerCase() === "y" || (e.key.toLowerCase() === "z" && e.shiftKey))) {
        if (!document.activeElement?.isContentEditable) {
          e.preventDefault();
          performRedo();
        }
      } else if (e.key === "Escape") {
        document.getElementById("ds-mod-picker")?.classList.add("hidden");
      }
    });

    window.addEventListener("afterprint", () => {
      document.body.classList.remove("printing-dossier");
    });

    window.addEventListener("ha:clientschange", () => {
      const view = document.getElementById("dash-view-dossier");
      if (view && !view.classList.contains("hidden")) {
        if (leftTab === "snippets") renderLeftPane();
      }
    });
  }

  return {
    initDossierStudio,
    onRouteEnter,
    openStudio,
    toggleStudio,
    printDossier,
    exportPdf,
    getDocument: () => doc,
  };
})();
