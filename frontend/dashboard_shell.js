/* ============================================================================
 * HIMMELSARCHIV · DASHBOARD APP SHELL
 * Steuert Sidebar, Topbar, Breadcrumbs, Theme-Toggle (Light/Dark), Banner,
 * Übersicht, Klienten-Tabelle, 70-Module-Katalog & System-Diagnose.
 * ============================================================================ */

window.HimmelsarchivShell = (() => {
  "use strict";

  const THEME_KEY = "ha_theme";
  const COLLAPSE_KEY = "ha_sidebar_collapsed";
  const BANNER_KEY = "ha_banner_dismissed_v1";

  const WORKSPACE_META = [
    { id: "cultures", label: "Weltkulturen", count: 38, desc: "Westlich, Klassisch, BaZi, Vedisch, Maya, Ägyptisch, Runen & mehr." },
    { id: "profi", label: "Profi-Werkstatt", count: 8, desc: "Transite, Progressionen, Synastrie, Astrokartographie & Elektion." },
    { id: "symbols", label: "Zahlen & Symbole", count: 6, desc: "Destiny Matrix, Cards of Destiny, Gene Keys, Numerologie & Engel." },
    { id: "oracles", label: "Orakel & San Shi", count: 7, desc: "Qi Men Dun Jia, Da Liu Ren, I Ging, Tarot, Geomantie & Runen." },
    { id: "holistic", label: "Körper, Raum & Psyche", count: 7, desc: "Vastu, Ayurveda, TCM-Organuhr, Chakras, Enneagramm & Alchemie." },
    { id: "cosmos_bio", label: "Weltraum, Natur & Bio", count: 4, desc: "Weltraumwetter, Biodynamischer Mond, Biorhythmus & Kompass." },
  ];

  let currentRoute = "overview";
  let healthData = null;
  let catalogFilterWs = "all";
  let catalogQuery = "";
  let clientsQuery = "";
  let clientsPanelMode = "auto"; // "auto" | "create" | "edit" | "empty"
  let selectedClientId = null;
  let deleteConfirmId = null;
  let clientFormGeoTimer = null;
  let dashToastTimer = null;

  function showDashToast(message, tone = "success") {
    let el = document.getElementById("dash-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "dash-toast";
      el.className = "dash-toast";
      el.setAttribute("role", "status");
      el.setAttribute("aria-live", "polite");
      document.body.appendChild(el);
    }
    el.textContent = message;
    el.className = `dash-toast is-${tone} is-visible`;
    clearTimeout(dashToastTimer);
    dashToastTimer = setTimeout(() => {
      el.classList.remove("is-visible");
    }, 3400);
  }

  function formatSyncTimestamp(isoStr) {
    if (!isoStr) return "";
    try {
      const d = new Date(isoStr);
      const now = new Date();
      const sameDay =
        d.getDate() === now.getDate() &&
        d.getMonth() === now.getMonth() &&
        d.getFullYear() === now.getFullYear();
      const time = d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
      return sameDay ? `heute, ${time} Uhr` : `${d.toLocaleDateString("de-DE")} · ${time}`;
    } catch {
      return "";
    }
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getAppApi() {
    return window.HimmelsarchivApp || null;
  }

  function getTheme() {
    const saved = localStorage.getItem(THEME_KEY);
    return saved === "dark" ? "dark" : "light";
  }

  function applyTheme(theme) {
    const next = theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    localStorage.setItem(THEME_KEY, next);
    const metaTheme = document.getElementById("meta-theme-color");
    if (metaTheme) metaTheme.setAttribute("content", next === "dark" ? "#0e0c0a" : "#f7f3ec");
    const btn = document.getElementById("dash-theme-toggle");
    if (btn) {
      btn.title = next === "light" ? "Auf Warm Obsidian & Gold (Dunkel) umschalten" : "Auf Pergament & Bronze-Gold (Hell) umschalten";
      btn.innerHTML =
        next === "light"
          ? `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`
          : `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>`;
    }
    try {
      window.dispatchEvent(new CustomEvent("ha:theme-change", { detail: { theme: next } }));
    } catch (_) {}
  }

  function toggleTheme() {
    applyTheme(getTheme() === "light" ? "dark" : "light");
  }

  function applySidebarCollapsed(collapsed) {
    const appEl = document.querySelector(".dash-app");
    if (!appEl) return;
    appEl.classList.toggle("sidebar-collapsed", Boolean(collapsed));
    localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0");
    const label = document.querySelector(".dash-collapse-label");
    const icon = document.querySelector(".dash-collapse-chevron");
    if (label) label.textContent = collapsed ? "Ausklappen" : "Einklappen";
    if (icon) icon.style.transform = collapsed ? "rotate(180deg)" : "";
  }

  function toggleSidebar() {
    const appEl = document.querySelector(".dash-app");
    if (!appEl) return;
    applySidebarCollapsed(!appEl.classList.contains("sidebar-collapsed"));
  }

  function setMobileSidebar(open) {
    document.querySelector(".dash-app")?.classList.toggle("mobile-sidebar-open", Boolean(open));
  }

  function updateBannerVisibility() {
    const banner = document.getElementById("dash-banner");
    if (!banner) return;
    const dismissed = localStorage.getItem(BANNER_KEY) === "1";
    banner.classList.toggle("hidden", dismissed);
  }

  function renderSidebarActiveState() {
    document.querySelectorAll(".dash-nav-item[data-route]").forEach((btn) => {
      const r = btn.dataset.route;
      const ws = btn.dataset.workspace;
      let isActive = false;
      if (r === "workspace" && ws) {
        const app = getAppApi();
        isActive = currentRoute === "workspace" && app?.getActiveWorkspace?.() === ws;
      } else {
        isActive = currentRoute === r;
      }
      btn.classList.toggle("active", isActive);
    });
  }

  function renderBreadcrumb() {
    const bc = document.getElementById("dash-breadcrumb");
    if (!bc) return;
    const app = getAppApi();
    let trail = [];
    if (currentRoute === "overview") {
      trail = ["Übersicht"];
    } else if (currentRoute === "clients") {
      trail = ["Klienten-Akten"];
    } else if (currentRoute === "catalog") {
      trail = ["Module & Systeme"];
    } else if (currentRoute === "diagnostics") {
      trail = ["System-Diagnose"];
    } else if (currentRoute === "dossier") {
      trail = ["Dossier-Studio (Klienten-PDF)"];
    } else if (currentRoute === "workspace") {
      const wsId = app?.getActiveWorkspace?.() || "cultures";
      const mod = app?.getActiveModuleMeta?.();
      const wsMeta = WORKSPACE_META.find((w) => w.id === wsId);
      trail = [wsMeta ? wsMeta.label : "Arbeitsbereich", mod ? mod.label : "Modul"];
    }

    bc.innerHTML =
      `<button type="button" class="dash-bc-root" data-nav="overview">Himmelsarchiv</button>` +
      trail
        .map((part, idx) => {
          const isLast = idx === trail.length - 1;
          return `<span class="dash-bc-sep">/</span><span class="${isLast ? "dash-bc-current" : "dash-bc-root"}">${esc(part)}</span>`;
        })
        .join("");

    bc.querySelector("[data-nav='overview']")?.addEventListener("click", () => navigate("overview"));
  }

  function getActiveBirthSummary() {
    const name = document.getElementById("name-input")?.value.trim() || "Gast-Sitzung";
    const d = document.getElementById("day-input")?.value.trim();
    const m = document.getElementById("month-input")?.value.trim();
    const y = document.getElementById("year-input")?.value.trim();
    const hh = document.getElementById("hour-input")?.value.trim();
    const mm = document.getElementById("minute-input")?.value.trim();
    const loc = document.getElementById("location-search")?.value.trim() || "Kein Ort gewählt";
    const unk = Boolean(document.getElementById("birth-time-unknown")?.checked);
    const hasDate = Boolean(d && m && y);
    const dateStr = hasDate
      ? `${String(d).padStart(2, "0")}.${String(m).padStart(2, "0")}.${y}`
      : "Noch kein Datum";
    const timeStr = hasDate
      ? unk
        ? "Zeit unbekannt"
        : hh !== "" && mm !== ""
          ? `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`
          : "--:--"
      : "";
    return { name, hasDate, dateStr, timeStr, loc };
  }

  function updateSidebarSessionWidget() {
    const app = getAppApi();
    const activeClient = window.PortalClientDesk?.getActiveClient?.();
    const birth = getActiveBirthSummary();

    const avatarEl = document.getElementById("dash-profile-avatar");
    const menuNameEl = document.getElementById("dash-menu-client-name");
    const menuSubEl = document.getElementById("dash-menu-client-sub");

    const displayName = activeClient?.displayName || birth.name;
    const initials = displayName
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0].toUpperCase())
      .join("") || "HA";
    if (avatarEl) avatarEl.textContent = initials;
    if (menuNameEl) menuNameEl.textContent = displayName;
    if (menuSubEl) menuSubEl.textContent = birth.hasDate ? `${birth.dateStr} · ${birth.loc}` : "Keine Geburtsdaten aktiv";
  }

  async function refreshHealthStatus() {
    const pill = document.getElementById("dash-status-pill");
    const textEl = document.getElementById("dash-status-text");
    try {
      const res = await fetch("/api/health");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      healthData = await res.json();
      const epheCount = Object.keys(healthData.ephemeris_files || {}).length;
      const fullText = Boolean(healthData.ai_configured);
      if (pill) pill.classList.toggle("is-ok", epheCount > 0 && fullText);
      if (textEl) {
        textEl.textContent =
          epheCount > 0 && fullText
            ? "Ephemeriden & Tiefendeutung aktiv"
            : epheCount > 0
              ? "Ephemeriden aktiv · Basis-Deutung"
              : "Prüfung erforderlich";
      }
      if (currentRoute === "diagnostics") renderDiagnosticsView();
    } catch {
      if (pill) pill.classList.remove("is-ok");
      if (textEl) textEl.textContent = "Server nicht erreichbar";
    }
  }

  async function refreshClientsBadge() {
    try {
      const clients = (await window.PortalClientDesk?.listClients?.()) || [];
      const badge = document.getElementById("dash-nav-clients-count");
      if (badge) badge.textContent = String(clients.length);
      return clients;
    } catch {
      return [];
    }
  }

  function syncOverviewQuickForm() {
    const qName = document.getElementById("ov-name");
    const qDate = document.getElementById("ov-date");
    const qTime = document.getElementById("ov-time");
    const qLoc = document.getElementById("ov-location");
    if (!qName || !qDate || !qTime || !qLoc) return;

    qName.value = document.getElementById("name-input")?.value || "";
    const d = document.getElementById("day-input")?.value.trim();
    const m = document.getElementById("month-input")?.value.trim();
    const y = document.getElementById("year-input")?.value.trim();
    if (d && m && y) {
      qDate.value = `${y.padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    } else {
      qDate.value = "";
    }
    const hh = document.getElementById("hour-input")?.value.trim();
    const mm = document.getElementById("minute-input")?.value.trim();
    if (hh !== "" && mm !== "") {
      qTime.value = `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
    } else {
      qTime.value = "";
    }
    qLoc.value = document.getElementById("location-search")?.value || "";
  }

  async function renderOverviewView() {
    const mount = document.getElementById("dash-view-overview");
    if (!mount) return;
    const app = getAppApi();
    const mods = app?.getModules?.() || [];
    const calcCount = app?.getCalculatedCount?.() ?? 0;
    const houseSys = app?.getActiveHouseSystem?.() || "P";
    const birth = getActiveBirthSummary();
    const clients = await refreshClientsBadge();
    const draft = window.PortalClientDesk?.readCurrentFormDraft?.();
    const isSavedClient = Boolean(draft?.matchedClient);
    const canSaveActive = Boolean(draft?.isMeaningful && !isSavedClient);

    const epheReady = healthData && Object.keys(healthData.ephemeris_files || {}).length > 0;
    const houseLabels = { P: "Placidus (P)", K: "Koch (K)", W: "Ganzzeichen (W)", B: "Alcabitius (B)", R: "Regiomontanus (R)" };

    const pillarsHtml = WORKSPACE_META.map((ws) => {
      const icon = typeof window.getAtelierIcon === "function" ? window.getAtelierIcon(`ws_${ws.id}`) : "";
      return `<button type="button" class="dash-pillar-card" data-open-ws="${esc(ws.id)}">
        <span class="dash-pillar-icon">${icon}</span>
        <div class="dash-pillar-body">
          <div class="dash-pillar-head">
            <strong>${esc(ws.label)}</strong>
            <span class="dash-pillar-count">${ws.count}</span>
          </div>
          <p>${esc(ws.desc)}</p>
        </div>
      </button>`;
    }).join("");

    const clientStatusHtml = canSaveActive
      ? `<div class="dash-kpi-action-row">
          <button type="button" class="dash-inline-action" id="ov-save-active-client">+ Als Klienten-Akte speichern</button>
        </div>`
      : isSavedClient
        ? `<div class="dash-kpi-action-row"><span class="dash-saved-chip">In Klienten-Akten gespeichert ✓</span></div>`
        : "";

    mount.innerHTML = `
      <div class="dash-page-head">
        <h1>Übersicht</h1>
        <p>Aktuelle Sitzung, Geburtsdaten &amp; Schnellzugriff auf ${mods.length || 70} astronomische und kulturelle Systeme</p>
      </div>

      <div class="dash-kpi-grid">
        <div class="dash-kpi-card">
          <div class="dash-kpi-head">
            <div class="dash-kpi-label">Aktiver Klient</div>
            <span class="dash-kpi-icon" aria-hidden="true">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            </span>
          </div>
          <div class="dash-kpi-value">${esc(birth.name)}</div>
          <div class="dash-kpi-sub">${esc(birth.dateStr)}${birth.timeStr ? " · " + esc(birth.timeStr) : ""} · ${esc(birth.loc)}</div>
          ${clientStatusHtml}
        </div>
        <div class="dash-kpi-card">
          <div class="dash-kpi-head">
            <div class="dash-kpi-label">Berechnete Module</div>
            <span class="dash-kpi-icon" aria-hidden="true">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 3v18M3 12h18"/></svg>
            </span>
          </div>
          <div class="dash-kpi-value">${calcCount} / ${mods.length || 70}</div>
          <div class="dash-kpi-sub">${clients.length} gespeicherte Klienten-Akte(n) lokal</div>
        </div>
        <div class="dash-kpi-card">
          <div class="dash-kpi-head">
            <div class="dash-kpi-label">Ephemeriden &amp; Praxis</div>
            <span class="dash-kpi-icon" aria-hidden="true">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
            </span>
          </div>
          <div class="dash-kpi-value">${epheReady ? "Swiss Ephemeris aktiv" : "Ephemeriden prüfen"}</div>
          <div class="dash-kpi-sub">Standard-Häuser: ${esc(houseLabels[houseSys] || houseSys)}</div>
        </div>
      </div>

      <div class="dash-card">
        <div class="dash-card-header">
          <div class="dash-card-title-group">
            <h2>Schnell-Eingabe Geburtsdaten</h2>
            <span>Synchronisiert mit allen ${mods.length || 70} Modulen</span>
          </div>
          <div class="dash-card-tools">
            <button type="button" class="dash-btn-ghost" id="ov-open-clients">Klienten-Akten (${clients.length})</button>
            <button type="button" class="dash-btn-ghost" id="ov-open-workspace">Vollständiges Formular</button>
          </div>
        </div>
        <form id="ov-quick-form" class="dash-quick-grid">
          <div class="dash-field">
            <label for="ov-name">Name</label>
            <input id="ov-name" type="text" placeholder="z. B. Marie Curie" />
          </div>
          <div class="dash-field">
            <label for="ov-date">Geburtsdatum</label>
            <input id="ov-date" type="date" />
          </div>
          <div class="dash-field">
            <label for="ov-time">Uhrzeit</label>
            <input id="ov-time" type="time" />
          </div>
          <div class="dash-field">
            <label for="ov-location">Geburtsort</label>
            <input id="ov-location" type="text" placeholder="z. B. Berlin, Deutschland" />
          </div>
          <button type="submit" class="dash-btn-accent">Berechnen &amp; öffnen</button>
        </form>
        <div class="dash-quick-save-row">
          <label class="dash-check-label" for="ov-save-as-client">
            <input id="ov-save-as-client" type="checkbox" />
            <span>Geburtsdaten beim Berechnen direkt als Klienten-Akte speichern</span>
          </label>
        </div>
        <div class="dash-presets-row">
          <span>Archiv-Beispiele:</span>
          <button type="button" class="dash-btn-ghost" data-ov-preset="curie">Marie Curie · Warschau 1867</button>
          <button type="button" class="dash-btn-ghost" data-ov-preset="einstein">Albert Einstein · Ulm 1879</button>
          <button type="button" class="dash-btn-ghost" data-ov-preset="now">Aktueller Himmel · Jetzt</button>
        </div>
      </div>

      <div class="dash-card">
        <div class="dash-card-header">
          <div class="dash-card-title-group">
            <h2>Die 6 Fach-Säulen</h2>
            <span>Wähle eine Fach-Säule, um ausschließlich deren Methoden zu öffnen</span>
          </div>
          <div class="dash-card-tools">
            <button type="button" class="dash-btn-primary" id="ov-open-catalog">Alle ${mods.length || 70} Module durchsuchen</button>
          </div>
        </div>
        <div class="dash-pillars-grid">${pillarsHtml}</div>
      </div>
    `;

    syncOverviewQuickForm();

    mount.querySelectorAll("[data-open-mod]").forEach((btn) => {
      btn.addEventListener("click", () => openModuleInWorkspace(btn.dataset.openMod));
    });
    mount.querySelectorAll("[data-open-ws]").forEach((btn) => {
      btn.addEventListener("click", () => openWorkspace(btn.dataset.openWs));
    });
    mount.querySelector("#ov-open-clients")?.addEventListener("click", () => navigate("clients"));
    mount.querySelector("#ov-open-catalog")?.addEventListener("click", () => navigate("catalog"));
    mount.querySelector("#ov-open-workspace")?.addEventListener("click", () => navigate("workspace"));

    mount.querySelector("#ov-save-active-client")?.addEventListener("click", async () => {
      try {
        const saved = await window.PortalClientDesk?.saveCurrentFormAsClient?.({ updateExisting: true });
        if (saved) {
          selectedClientId = saved.id;
          clientsPanelMode = "edit";
          showDashToast(`Klienten-Akte „${saved.displayName}“ gespeichert ✓`);
          renderOverviewView();
        }
      } catch (err) {
        showDashToast(err?.message || "Speichern fehlgeschlagen.", "warn");
      }
    });

    mount.querySelectorAll("[data-ov-preset]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        navigate("workspace");
        await getAppApi()?.applyPreset?.(btn.dataset.ovPreset);
      });
    });

    mount.querySelector("#ov-quick-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const nameVal = mount.querySelector("#ov-name")?.value.trim() || "";
      const dateVal = mount.querySelector("#ov-date")?.value || "";
      const timeVal = mount.querySelector("#ov-time")?.value || "";
      const locVal = mount.querySelector("#ov-location")?.value.trim() || "";
      const shouldSave = Boolean(mount.querySelector("#ov-save-as-client")?.checked);

      if (nameVal) document.getElementById("name-input").value = nameVal;
      if (dateVal && dateVal.includes("-")) {
        const [yy, mm, dd] = dateVal.split("-");
        document.getElementById("year-input").value = Number(yy);
        document.getElementById("month-input").value = Number(mm);
        document.getElementById("day-input").value = Number(dd);
      }
      if (timeVal && timeVal.includes(":")) {
        const [hh, min] = timeVal.split(":");
        document.getElementById("hour-input").value = Number(hh);
        document.getElementById("minute-input").value = Number(min);
        const unkEl = document.getElementById("birth-time-unknown");
        if (unkEl) unkEl.checked = false;
      }
      if (locVal && locVal !== document.getElementById("location-search").value.trim()) {
        document.getElementById("location-search").value = locVal;
        document.getElementById("lat-input").value = "";
        document.getElementById("lon-input").value = "";
      }

      if (shouldSave) {
        try {
          const saved = await window.PortalClientDesk?.saveCurrentFormAsClient?.({ updateExisting: true });
          if (saved) {
            selectedClientId = saved.id;
            clientsPanelMode = "edit";
            showDashToast(`Klienten-Akte „${saved.displayName}“ gespeichert ✓`);
          }
        } catch (err) {
          showDashToast(err?.message || "Akte konnte nicht gespeichert werden.", "warn");
        }
      }

      navigate("workspace");
      await getAppApi()?.recalculateActive?.();
    });
  }

  /* --------------------------------------------------------------------------
   * KLIENTEN-AKTEN 2.0: MASTER-DETAIL + LOKALER PRAXIS-TRESOR
   * -------------------------------------------------------------------------- */
  function buildVaultBarHtml(vault) {
    const unsavedBadge =
      vault.unsavedCount > 0
        ? `<span class="dash-vault-pill is-warn">${vault.unsavedCount} ungesicherte Änderung${vault.unsavedCount === 1 ? "" : "en"}</span>`
        : "";
    const syncedStr = vault.lastSyncedAt ? formatSyncTimestamp(vault.lastSyncedAt) : "";

    if (vault.state === "connected") {
      return `
        <div class="dash-vault-bar is-connected">
          <div class="dash-vault-info">
            <span class="dash-vault-dot is-connected" aria-hidden="true"></span>
            <div>
              <div class="dash-vault-title">
                <strong>Lokaler Praxis-Tresor aktiv:</strong>
                <code>${esc(vault.fileName || "himmelsarchiv-klienten-archiv.json")}</code>
                <span class="dash-vault-pill is-ok">Auto-Sync ✓</span>
              </div>
              <div class="dash-vault-sub">
                Jede Änderung wird automatisch auf deine Festplatte geschrieben — geschützt selbst bei gelöschtem Browser.
                ${syncedStr ? `Zuletzt gesichert: ${esc(syncedStr)}.` : ""}
              </div>
            </div>
          </div>
          <div class="dash-vault-actions">
            <button type="button" class="dash-btn-ghost" id="dash-vault-open">Datei wechseln</button>
            <button type="button" class="dash-btn-ghost" id="dash-vault-disconnect">Trennen</button>
            <button type="button" class="dash-btn-ghost" id="dash-clients-backup">JSON-Export</button>
            <button type="button" class="dash-btn-ghost" id="dash-clients-import-btn">Import</button>
          </div>
        </div>`;
    }

    if (vault.state === "needs-permission" || vault.state === "sync-error") {
      const isErr = vault.state === "sync-error";
      return `
        <div class="dash-vault-bar is-amber">
          <div class="dash-vault-info">
            <span class="dash-vault-dot is-amber" aria-hidden="true"></span>
            <div>
              <div class="dash-vault-title">
                <strong>${isErr ? "Archivdatei-Sync pausiert" : "Archivdatei wiederverbinden"}:</strong>
                <code>${esc(vault.fileName || "Archivdatei")}</code>
                ${unsavedBadge}
              </div>
              <div class="dash-vault-sub">
                ${
                  isErr
                    ? esc(vault.lastError || "Die Datei konnte nicht geschrieben werden. Bitte neu verbinden oder ein JSON-Backup sichern.")
                    : "Nach einem Browser-Neustart genügt 1 Klick, damit alle Änderungen wieder automatisch in deine lokale Datei geschrieben werden."
                }
              </div>
            </div>
          </div>
          <div class="dash-vault-actions">
            <button type="button" class="dash-btn-accent" id="dash-vault-reconnect">Auto-Sync aktivieren</button>
            <button type="button" class="dash-btn-ghost" id="dash-vault-open">Andere Datei</button>
            <button type="button" class="dash-btn-ghost" id="dash-clients-backup">JSON-Backup</button>
            <button type="button" class="dash-btn-ghost" id="dash-clients-import-btn">Import</button>
          </div>
        </div>`;
    }

    if (vault.state === "unsupported") {
      return `
        <div class="dash-vault-bar is-neutral">
          <div class="dash-vault-info">
            <span class="dash-vault-dot is-neutral" aria-hidden="true"></span>
            <div>
              <div class="dash-vault-title">
                <strong>Lokaler Browser-Speicher</strong>
                ${vault.persistentStorage ? '<span class="dash-vault-pill is-ok">Persistenz aktiv</span>' : ""}
                ${unsavedBadge}
              </div>
              <div class="dash-vault-sub">
                Dieser Browser unterstützt keinen automatischen Ordner-Sync (Chrome/Edge empfohlen). Sichere deine Akten regelmäßig per 1-Klick-JSON-Backup auf deiner Festplatte.${syncedStr ? ` Letztes Backup: ${esc(syncedStr)}.` : ""}
              </div>
            </div>
          </div>
          <div class="dash-vault-actions">
            <button type="button" class="dash-btn-accent" id="dash-clients-backup">JSON-Backup sichern</button>
            <button type="button" class="dash-btn-ghost" id="dash-clients-import-btn">JSON importieren</button>
          </div>
        </div>`;
    }

    // browser-only (Chrome/Edge, noch keine Archivdatei verbunden)
    return `
      <div class="dash-vault-bar is-neutral">
        <div class="dash-vault-info">
          <span class="dash-vault-dot is-amber" aria-hidden="true"></span>
          <div>
            <div class="dash-vault-title">
              <strong>Schutz gegen Browser-Löschen einrichten</strong>
              ${unsavedBadge}
            </div>
            <div class="dash-vault-sub">
              Aktuell liegen deine Akten nur im Browser (IndexedDB). Verbinde einmalig eine lokale Datei (z. B. in <em>Dokumente</em> oder OneDrive/iCloud) — dann wird jede Änderung automatisch dort mitgespeichert.
            </div>
          </div>
        </div>
        <div class="dash-vault-actions">
          <button type="button" class="dash-btn-accent" id="dash-vault-create">Archivdatei erstellen</button>
          <button type="button" class="dash-btn-ghost" id="dash-vault-open">Vorhandene Datei öffnen</button>
          <button type="button" class="dash-btn-ghost" id="dash-clients-backup">JSON-Backup</button>
          <button type="button" class="dash-btn-ghost" id="dash-clients-import-btn">Import</button>
        </div>
      </div>`;
  }

  function buildSessionBridgeHtml() {
    const draft = window.PortalClientDesk?.readCurrentFormDraft?.();
    if (!draft || !draft.isMeaningful || draft.matchedClient) return "";
    const b = draft.record?.birth || {};
    const dateStr = `${String(b.day).padStart(2, "0")}.${String(b.month).padStart(2, "0")}.${b.year}`;
    const timeStr = b.birthTimeUnknown
      ? "Zeit unbekannt"
      : `${String(b.hour ?? 12).padStart(2, "0")}:${String(b.minute ?? 0).padStart(2, "0")} Uhr`;
    return `
      <div class="dash-session-bridge" id="dash-session-bridge">
        <div class="dash-session-bridge-text">
          <span class="dash-bridge-tag">Aktive Sitzung</span>
          <div>
            <strong>${esc(draft.rawName || "Unbenannte Sitzung")}</strong>
            <span> · ${esc(dateStr)} · ${esc(timeStr)}${b.location ? ` · ${esc(b.location)}` : ""} — noch nicht als Klienten-Akte gespeichert.</span>
          </div>
        </div>
        <div class="dash-session-bridge-actions">
          <button type="button" class="dash-btn-ghost" id="dash-bridge-prefill">Im Formular prüfen</button>
          <button type="button" class="dash-btn-primary" id="dash-bridge-save-now">Als Klienten-Akte speichern</button>
        </div>
      </div>`;
  }

  function buildClientRowsHtml(clients) {
    const q = clientsQuery.trim().toLowerCase();
    const filtered = q
      ? clients.filter((c) => {
          const hay = `${c.displayName || ""} ${c.birth?.location || ""} ${(c.tags || []).join(" ")} ${c.intakeQuestion || ""}`.toLowerCase();
          return hay.includes(q);
        })
      : clients;
    const activeId = window.PortalClientDesk?.getActiveClient?.()?.id || null;

    if (!filtered.length) {
      return `<tr><td colspan="4" class="dash-empty-cell">
        ${
          clients.length
            ? "Keine Klienten-Akte entspricht deiner Suche."
            : "Noch keine Klienten-Akten gespeichert. Lege rechts direkt deine erste Akte an oder übernimm die aktive Sitzung."
        }
      </td></tr>`;
    }

    return filtered
      .map((c) => {
        const b = c.birth || {};
        const dateStr =
          b.day && b.month && b.year
            ? `${String(b.day).padStart(2, "0")}.${String(b.month).padStart(2, "0")}.${b.year}`
            : "—";
        const timeStr = b.birthTimeUnknown
          ? "Zeit unbek."
          : `${String(b.hour ?? 12).padStart(2, "0")}:${String(b.minute ?? 0).padStart(2, "0")}`;
        const initials = (c.displayName || "KL")
          .split(/\s+/)
          .filter(Boolean)
          .slice(0, 2)
          .map((w) => w[0].toUpperCase())
          .join("");
        const updated = c.updatedAt ? new Date(c.updatedAt).toLocaleDateString("de-DE") : "Lokal";
        const isAct = c.id === activeId;
        const isSelected = clientsPanelMode === "edit" && c.id === selectedClientId;
        const noteCount = (c.sessions || []).length;
        return `<tr class="${isSelected ? "is-selected" : ""}" data-select-row="${esc(c.id)}">
          <td>
            <div class="dash-row-identity">
              <span class="dash-row-badge">${esc(initials)}</span>
              <div>
                <div class="dash-row-name">
                  ${esc(c.displayName)}
                  ${isAct ? '<span class="dash-nav-badge">Aktiv</span>' : ""}
                </div>
                <div class="dash-row-meta">${esc(dateStr)} · ${esc(timeStr)} · ${esc(b.location || "Ohne Ort")}</div>
              </div>
            </div>
          </td>
          <td>
            <div style="font-family:var(--mono);font-size:0.78rem;font-weight:600;">${esc((c.tags || ["Erstberatung"]).slice(0, 2).join(", "))}</div>
            <div class="dash-row-meta">Rodden ${esc(b.roddenRating || "A")}${noteCount ? ` · ${noteCount} Notiz${noteCount === 1 ? "" : "en"}` : ""}</div>
          </td>
          <td style="color:var(--dash-amber);font-weight:600;white-space:nowrap;">${esc(updated)}</td>
          <td>
            <div class="dash-row-actions">
              <button type="button" class="dash-btn-ghost" data-load-client="${esc(c.id)}">Laden</button>
              <button type="button" class="dash-btn-ghost" data-edit-client="${esc(c.id)}">Akte</button>
              <button type="button" class="dash-btn-ghost" data-dossier-client="${esc(c.id)}">Dossier</button>
            </div>
          </td>
        </tr>`;
      })
      .join("");
  }

  function bindClientTableEvents(mount) {
    mount.querySelectorAll("tr[data-select-row]").forEach((row) => {
      row.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        selectedClientId = row.dataset.selectRow;
        clientsPanelMode = "edit";
        deleteConfirmId = null;
        renderClientEditorPanel(mount);
        mount.querySelectorAll("tr[data-select-row]").forEach((r) => {
          r.classList.toggle("is-selected", r.dataset.selectRow === selectedClientId);
        });
      });
    });

    mount.querySelectorAll("[data-load-client]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const list = (await window.PortalClientDesk?.listClients?.()) || [];
        const found = list.find((x) => x.id === btn.dataset.loadClient);
        if (found) {
          selectedClientId = found.id;
          clientsPanelMode = "edit";
          window.PortalClientDesk?.applyClientToForm?.(found, true);
          showDashToast(`Klient „${found.displayName}“ geladen & berechnet ✓`);
          navigate("workspace");
        }
      });
    });

    mount.querySelectorAll("[data-edit-client]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedClientId = btn.dataset.editClient;
        clientsPanelMode = "edit";
        deleteConfirmId = null;
        renderClientEditorPanel(mount);
        mount.querySelectorAll("tr[data-select-row]").forEach((r) => {
          r.classList.toggle("is-selected", r.dataset.selectRow === selectedClientId);
        });
      });
    });

    mount.querySelectorAll("[data-dossier-client]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const list = (await window.PortalClientDesk?.listClients?.()) || [];
        const found = list.find((x) => x.id === btn.dataset.dossierClient);
        if (found) {
          window.PortalClientDesk?.applyClientToForm?.(found, false);
          navigate("dossier");
        }
      });
    });
  }

  function renderClientEditorPanel(mount, prefillRecord = null) {
    const panel = mount?.querySelector("#dash-client-editor-panel");
    if (!panel) return;
    const clients = window.PortalClientDesk?.getCachedClients?.() || [];
    const current =
      clientsPanelMode === "edit" && selectedClientId
        ? clients.find((c) => c.id === selectedClientId) || null
        : null;

    if (clientsPanelMode === "edit" && !current) {
      clientsPanelMode = clients.length ? "empty" : "create";
    }

    if (clientsPanelMode === "empty") {
      const draft = window.PortalClientDesk?.readCurrentFormDraft?.();
      panel.innerHTML = `
        <div class="dash-client-empty-state">
          <h3>Klienten-Akte öffnen oder anlegen</h3>
          <p>Wähle links eine bestehende Akte aus, um Geburtsdaten, Rodden-Rating und Sitzungsnotizen zu bearbeiten — oder lege direkt eine neue Akte an.</p>
          <div class="dash-panel-actions">
            <button type="button" class="dash-btn-primary" id="ce-start-create">+ Neue Klienten-Akte</button>
            ${
              draft?.isMeaningful && !draft.matchedClient
                ? `<button type="button" class="dash-btn-ghost" id="ce-quick-from-session">Aktive Sitzung (${esc(draft.rawName || "Formular")}) übernehmen</button>`
                : ""
            }
          </div>
        </div>`;
      panel.querySelector("#ce-start-create")?.addEventListener("click", () => {
        clientsPanelMode = "create";
        renderClientEditorPanel(mount);
      });
      panel.querySelector("#ce-quick-from-session")?.addEventListener("click", () => {
        const d = window.PortalClientDesk?.readCurrentFormDraft?.();
        clientsPanelMode = "create";
        renderClientEditorPanel(mount, d?.record || null);
      });
      return;
    }

    const isCreate = clientsPanelMode === "create";
    const src = isCreate ? prefillRecord || {} : current;
    const b = src.birth || {};
    const pad = (n) => String(n).padStart(2, "0");
    const dateVal =
      b.year && b.month && b.day ? `${String(b.year).padStart(4, "0")}-${pad(b.month)}-${pad(b.day)}` : "";
    const timeVal =
      !b.birthTimeUnknown && b.hour !== undefined && b.minute !== undefined
        ? `${pad(b.hour)}:${pad(b.minute)}`
        : b.birthTimeUnknown
          ? ""
          : "12:00";
    const rel = src.relations?.[0] || {};
    const relDateVal =
      rel.year && rel.month && rel.day ? `${String(rel.year).padStart(4, "0")}-${pad(rel.month)}-${pad(rel.day)}` : "";
    const relTimeVal =
      rel.hour !== undefined && rel.minute !== undefined ? `${pad(rel.hour)}:${pad(rel.minute)}` : "12:00";
    const sessions = !isCreate ? (current.sessions || []).slice().reverse() : [];
    const showStandesamt =
      !isCreate && (b.birthTimeUnknown || b.roddenRating === "X" || b.roddenRating === "DD");
    const draft = window.PortalClientDesk?.readCurrentFormDraft?.();
    const isDeleteArmed = !isCreate && deleteConfirmId === current.id;

    panel.innerHTML = `
      <div class="dash-panel-head">
        <div>
          <h3>${isCreate ? "Neue Klienten-Akte" : esc(current.displayName)}</h3>
          <span>${isCreate ? "Direkt anlegen & lokal sichern" : "Geburtsdaten, Schwerpunkt & Sitzungsnotizen"}</span>
        </div>
        <div class="dash-panel-head-actions">
          ${
            isCreate && draft?.isMeaningful
              ? `<button type="button" class="dash-btn-ghost" id="ce-prefill-session">Aus Sitzung füllen</button>`
              : ""
          }
          ${
            !isCreate
              ? `<button type="button" class="dash-btn-ghost" id="ce-load-btn">Laden &amp; berechnen</button>
                 <button type="button" class="dash-btn-ghost" id="ce-dossier-btn">Dossier</button>
                 <button type="button" class="dash-btn-danger ${isDeleteArmed ? "is-armed" : ""}" id="ce-delete-btn">${isDeleteArmed ? "Wirklich löschen?" : "Löschen"}</button>`
              : ""
          }
        </div>
      </div>

      <form id="dash-client-form" class="dash-client-form" novalidate>
        <div class="dash-form-grid">
          <div class="dash-field dash-span-2">
            <label for="ce-name">Name des Klienten *</label>
            <input id="ce-name" type="text" required placeholder="z. B. Anna Schneider" value="${esc(src.displayName || "")}" />
          </div>
          <div class="dash-field">
            <label for="ce-date">Geburtsdatum *</label>
            <input id="ce-date" type="date" required value="${esc(dateVal)}" />
          </div>
          <div class="dash-field">
            <label for="ce-time">Geburtszeit</label>
            <input id="ce-time" type="time" value="${esc(timeVal)}" ${b.birthTimeUnknown ? "disabled" : ""} />
          </div>
          <div class="dash-field dash-span-2">
            <label class="dash-check-label" for="ce-time-unknown">
              <input id="ce-time-unknown" type="checkbox" ${b.birthTimeUnknown ? "checked" : ""} />
              <span>Geburtszeit unbekannt (setzt Rodden-Rating auf X · Sonnen-Chart)</span>
            </label>
          </div>
          <div class="dash-field dash-span-2 dash-geo-field">
            <label for="ce-location">Geburtsort (Ortssuche)</label>
            <input id="ce-location" type="text" autocomplete="off" placeholder="z. B. Berlin, Deutschland" value="${esc(b.location || "")}" />
            <input id="ce-lat" type="hidden" value="${esc(b.lat || "")}" />
            <input id="ce-lon" type="hidden" value="${esc(b.lon || "")}" />
            <input id="ce-tz" type="hidden" value="${esc(b.tz || "Europe/Berlin")}" />
            <ul id="ce-geo-results" class="dash-geo-dropdown hidden" role="listbox"></ul>
          </div>
          <div class="dash-field">
            <label for="ce-rodden">Rodden-Rating</label>
            <select id="ce-rodden">
              <option value="AA" ${b.roddenRating === "AA" ? "selected" : ""}>AA · Geburtsurkunde / Standesamt</option>
              <option value="A" ${!b.roddenRating || b.roddenRating === "A" ? "selected" : ""}>A · Verlässliche Angabe</option>
              <option value="B" ${b.roddenRating === "B" ? "selected" : ""}>B · Ca.-Zeit / Erinnerung</option>
              <option value="C" ${b.roddenRating === "C" ? "selected" : ""}>C · Schätzung ohne Quelle</option>
              <option value="DD" ${b.roddenRating === "DD" ? "selected" : ""}>DD · Widersprüchliche Angaben</option>
              <option value="X" ${b.roddenRating === "X" || b.birthTimeUnknown ? "selected" : ""}>X · Geburtszeit unbekannt</option>
            </select>
          </div>
          <div class="dash-field">
            <label for="ce-tags">Schwerpunkt / Tags</label>
            <input id="ce-tags" type="text" placeholder="Erstberatung, Beruf, Partnerschaft" value="${esc((src.tags || (isCreate ? ["Erstberatung"] : [])).join(", "))}" />
          </div>
          <div class="dash-field dash-span-2">
            <label for="ce-intake">Kernanliegen / Fokusfrage</label>
            <input id="ce-intake" type="text" placeholder="z. B. Berufliche Neuorientierung, Jahresvorschau..." value="${esc(src.intakeQuestion || "")}" />
          </div>
        </div>

        <details class="dash-rel-details" ${rel.name || relDateVal ? "open" : ""}>
          <summary>Bezugsperson / Partner (optional, für Synastrie &amp; Partner-Module)</summary>
          <div class="dash-form-grid" style="margin-top:0.65rem;">
            <div class="dash-field dash-span-2">
              <label for="ce-rel-name">Name Bezugsperson</label>
              <input id="ce-rel-name" type="text" placeholder="z. B. Partner:in" value="${esc(rel.name || "")}" />
            </div>
            <div class="dash-field">
              <label for="ce-rel-date">Geburtsdatum</label>
              <input id="ce-rel-date" type="date" value="${esc(relDateVal)}" />
            </div>
            <div class="dash-field">
              <label for="ce-rel-time">Uhrzeit</label>
              <input id="ce-rel-time" type="time" value="${esc(relTimeVal)}" />
            </div>
            <div class="dash-field dash-span-2">
              <label for="ce-rel-location">Geburtsort</label>
              <input id="ce-rel-location" type="text" placeholder="z. B. München, Deutschland" value="${esc(rel.location || "")}" />
            </div>
          </div>
        </details>

        <div id="ce-form-error" class="dash-form-error hidden"></div>

        <div class="dash-panel-actions">
          <button type="submit" class="dash-btn-primary" id="ce-save-btn">${isCreate ? "Klienten-Akte speichern" : "Änderungen speichern"}</button>
          <button type="button" class="dash-btn-accent" id="ce-save-and-calc-btn">Speichern &amp; berechnen</button>
          ${showStandesamt ? `<button type="button" class="dash-btn-ghost" id="ce-standesamt-btn">Standesamt-Vorlage kopieren</button>` : ""}
        </div>
      </form>

      ${
        !isCreate
          ? `<div class="dash-notes-section">
              <div class="dash-notes-head">
                <h4>Sitzungsnotizen (${sessions.length})</h4>
                <span>Chronologisch mit Datumsstempel</span>
              </div>
              <div class="dash-note-composer">
                <input id="ce-note-title" type="text" placeholder="Titel (z. B. Erstberatung / Folgegespräch)" />
                <textarea id="ce-note-body" rows="2" placeholder="Zentrale Erkenntnisse, Themen, Vereinbarungen..."></textarea>
                <div>
                  <button type="button" class="dash-btn-ghost" id="ce-add-note-btn">+ Notiz mit Datumsstempel speichern</button>
                </div>
              </div>
              <div class="dash-notes-list">
                ${
                  sessions.length
                    ? sessions
                        .map(
                          (s) => `
                      <div class="dash-note-card">
                        <div class="dash-note-card-head">
                          <strong>${esc(s.title)}</strong>
                          <div class="dash-note-card-meta">
                            <span>${esc(s.dateIso)}</span>
                            <button type="button" class="dash-note-del" data-del-note="${esc(s.id)}" title="Notiz entfernen">&times;</button>
                          </div>
                        </div>
                        <p>${esc(s.notes)}</p>
                      </div>`
                        )
                        .join("")
                    : `<div class="dash-notes-empty">Noch keine Sitzungsnotizen für diese Akte hinterlegt.</div>`
                }
              </div>
            </div>`
          : ""
      }
    `;

    // Geburtszeit unbekannt Toggle
    const unkEl = panel.querySelector("#ce-time-unknown");
    const timeEl = panel.querySelector("#ce-time");
    const roddenEl = panel.querySelector("#ce-rodden");
    unkEl?.addEventListener("change", () => {
      if (timeEl) timeEl.disabled = unkEl.checked;
      if (unkEl.checked && roddenEl) roddenEl.value = "X";
    });

    // Live-Ortssuche (/api/geocode)
    const locInput = panel.querySelector("#ce-location");
    const geoList = panel.querySelector("#ce-geo-results");
    const latEl = panel.querySelector("#ce-lat");
    const lonEl = panel.querySelector("#ce-lon");
    const tzEl = panel.querySelector("#ce-tz");

    locInput?.addEventListener("input", () => {
      if (latEl) latEl.value = "";
      if (lonEl) lonEl.value = "";
      clearTimeout(clientFormGeoTimer);
      const q = locInput.value.trim();
      if (q.length < 2) {
        geoList?.classList.add("hidden");
        return;
      }
      clientFormGeoTimer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/geocode?q=${encodeURIComponent(q)}`);
          if (!res.ok) return;
          const data = await res.json();
          const items = data?.results || [];
          if (!items.length || !geoList) {
            geoList?.classList.add("hidden");
            return;
          }
          geoList.innerHTML = items
            .slice(0, 6)
            .map(
              (item, idx) =>
                `<li role="option" data-geo-idx="${idx}">${esc(item.label || item.name || q)}</li>`
            )
            .join("");
          geoList.classList.remove("hidden");
          geoList.querySelectorAll("li").forEach((li) => {
            li.addEventListener("click", () => {
              const pick = items[Number(li.dataset.geoIdx)];
              if (!pick) return;
              locInput.value = pick.label || pick.name || q;
              if (latEl) latEl.value = String(pick.latitude ?? "");
              if (lonEl) lonEl.value = String(pick.longitude ?? "");
              if (tzEl) tzEl.value = pick.timezone || "Europe/Berlin";
              geoList.classList.add("hidden");
            });
          });
        } catch {}
      }, 280);
    });

    locInput?.addEventListener("blur", () => {
      setTimeout(() => geoList?.classList.add("hidden"), 180);
    });

    // Vorbefüllen aus aktiver Sitzung
    panel.querySelector("#ce-prefill-session")?.addEventListener("click", () => {
      const d = window.PortalClientDesk?.readCurrentFormDraft?.();
      renderClientEditorPanel(mount, d?.record || null);
    });

    // Formular auslesen & speichern
    async function persistEditorForm({ loadAndCalc = false } = {}) {
      const errBox = panel.querySelector("#ce-form-error");
      const name = panel.querySelector("#ce-name")?.value.trim() || "";
      const dateStr = panel.querySelector("#ce-date")?.value || "";
      const timeStr = panel.querySelector("#ce-time")?.value || "";
      const unknownTime = Boolean(panel.querySelector("#ce-time-unknown")?.checked);
      const location = panel.querySelector("#ce-location")?.value.trim() || "";
      const lat = panel.querySelector("#ce-lat")?.value || "";
      const lon = panel.querySelector("#ce-lon")?.value || "";
      const tz = panel.querySelector("#ce-tz")?.value || "Europe/Berlin";
      const rodden = panel.querySelector("#ce-rodden")?.value || "A";
      const tags = panel.querySelector("#ce-tags")?.value || "";
      const intakeQuestion = panel.querySelector("#ce-intake")?.value.trim() || "";

      if (!name) {
        if (errBox) {
          errBox.textContent = "Bitte gib einen Namen für die Klienten-Akte ein.";
          errBox.classList.remove("hidden");
        }
        panel.querySelector("#ce-name")?.focus();
        return;
      }
      if (!dateStr || !dateStr.includes("-")) {
        if (errBox) {
          errBox.textContent = "Bitte gib ein vollständiges Geburtsdatum ein.";
          errBox.classList.remove("hidden");
        }
        panel.querySelector("#ce-date")?.focus();
        return;
      }
      errBox?.classList.add("hidden");

      const [yy, mm, dd] = dateStr.split("-").map(Number);
      let hh = 12;
      let min = 0;
      if (!unknownTime && timeStr && timeStr.includes(":")) {
        [hh, min] = timeStr.split(":").map(Number);
      }

      const relName = panel.querySelector("#ce-rel-name")?.value.trim() || "";
      const relDate = panel.querySelector("#ce-rel-date")?.value || "";
      const relTime = panel.querySelector("#ce-rel-time")?.value || "12:00";
      const relLoc = panel.querySelector("#ce-rel-location")?.value.trim() || "";
      let relations = !isCreate && current?.relations ? [...current.relations] : [];
      if (relDate && relDate.includes("-")) {
        const [ry, rm, rd] = relDate.split("-").map(Number);
        const [rh, rmin] = (relTime.includes(":") ? relTime : "12:00").split(":").map(Number);
        relations[0] = {
          ...(relations[0] || {}),
          name: relName || "Bezugsperson",
          role: "Partner / Bezugsperson",
          day: rd,
          month: rm,
          year: ry,
          hour: rh,
          minute: rmin,
          location: relLoc,
        };
      } else if (!relName && !relLoc) {
        relations = [];
      }

      const saveBtn = panel.querySelector("#ce-save-btn");
      if (saveBtn) saveBtn.disabled = true;

      try {
        const saved = await window.PortalClientDesk?.saveClient?.({
          ...(isCreate ? {} : current),
          displayName: name,
          birth: {
            day: dd,
            month: mm,
            year: yy,
            hour: hh,
            minute: min,
            birthTimeUnknown: unknownTime,
            roddenRating: unknownTime ? "X" : rodden,
            location,
            lat,
            lon,
            tz,
          },
          tags,
          intakeQuestion,
          relations,
        });

        if (saved) {
          selectedClientId = saved.id;
          clientsPanelMode = "edit";
          deleteConfirmId = null;
          const vStatus = window.PortalClientDesk?.getVaultStatus?.();
          const syncHint = vStatus?.state === "connected" ? " & in Archivdatei gesichert" : "";
          showDashToast(`Klienten-Akte „${saved.displayName}“ gespeichert${syncHint} ✓`);

          if (loadAndCalc) {
            window.PortalClientDesk?.applyClientToForm?.(saved, true);
            navigate("workspace");
          } else {
            renderClientsView();
          }
        }
      } catch (err) {
        if (errBox) {
          errBox.textContent = err?.message || "Akte konnte nicht gespeichert werden.";
          errBox.classList.remove("hidden");
        }
      } finally {
        if (saveBtn) saveBtn.disabled = false;
      }
    }

    panel.querySelector("#dash-client-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      persistEditorForm({ loadAndCalc: false });
    });

    panel.querySelector("#ce-save-and-calc-btn")?.addEventListener("click", () => {
      persistEditorForm({ loadAndCalc: true });
    });

    // Aktionen für bestehende Akte
    if (!isCreate && current) {
      panel.querySelector("#ce-load-btn")?.addEventListener("click", () => {
        window.PortalClientDesk?.applyClientToForm?.(current, true);
        showDashToast(`Klient „${current.displayName}“ geladen & berechnet ✓`);
        navigate("workspace");
      });

      panel.querySelector("#ce-dossier-btn")?.addEventListener("click", () => {
        window.PortalClientDesk?.applyClientToForm?.(current, false);
        navigate("dossier");
      });

      panel.querySelector("#ce-delete-btn")?.addEventListener("click", async () => {
        if (deleteConfirmId !== current.id) {
          deleteConfirmId = current.id;
          renderClientEditorPanel(mount);
          return;
        }
        const delName = current.displayName;
        await window.PortalClientDesk?.deleteClient?.(current.id);
        deleteConfirmId = null;
        selectedClientId = null;
        clientsPanelMode = "auto";
        showDashToast(`Klienten-Akte „${delName}“ gelöscht.`);
        renderClientsView();
      });

      panel.querySelector("#ce-standesamt-btn")?.addEventListener("click", async (e) => {
        const birthStr = `${pad(b.day)}.${pad(b.month)}.${b.year}`;
        const tpl =
          `Betreff: Antrag auf Auskunft aus dem Geburtenregister (Geburtsuhrzeit)\n\n` +
          `Sehr geehrte Damen und Herren,\n\n` +
          `ich bitte um eine schriftliche Auskunft über die im Geburtenregister eingetragene exakte Geburtsuhrzeit für:\n` +
          `Name: ${current.displayName}\nGeburtsdatum: ${birthStr}\nGeburtsort: ${b.location || "[Geburtsort]"}\n\n` +
          `Eine Ausweiskopie liegt bei. Vielen Dank für Ihre Mühe!\n\nMit freundlichen Grüßen`;
        try {
          await navigator.clipboard.writeText(tpl);
          e.currentTarget.textContent = "Vorlage kopiert ✓";
          setTimeout(() => {
            e.currentTarget.textContent = "Standesamt-Vorlage kopieren";
          }, 1800);
        } catch {}
      });

      panel.querySelector("#ce-add-note-btn")?.addEventListener("click", async () => {
        const titleEl = panel.querySelector("#ce-note-title");
        const bodyEl = panel.querySelector("#ce-note-body");
        if (!bodyEl?.value.trim()) {
          bodyEl?.focus();
          return;
        }
        await window.PortalClientDesk?.addSessionNote?.(current.id, {
          title: titleEl?.value,
          notes: bodyEl?.value,
        });
        showDashToast("Sitzungsnotiz gespeichert ✓");
        renderClientsView();
      });

      panel.querySelectorAll("[data-del-note]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          await window.PortalClientDesk?.deleteSessionNote?.(current.id, btn.dataset.delNote);
          showDashToast("Notiz entfernt.");
          renderClientsView();
        });
      });
    }

    if (isCreate && !prefillRecord) {
      setTimeout(() => panel.querySelector("#ce-name")?.focus(), 20);
    }
  }

  async function renderClientsView() {
    const mount = document.getElementById("dash-view-clients");
    if (!mount) return;
    const clients = await refreshClientsBadge();
    const vault = window.PortalClientDesk?.getVaultStatus?.() || { state: "browser-only", unsavedCount: 0 };

    // Sinnvoller Startzustand für das rechte Panel
    if (clientsPanelMode === "auto") {
      if (!clients.length) {
        clientsPanelMode = "create";
        selectedClientId = null;
      } else {
        const activeId = window.PortalClientDesk?.getActiveClient?.()?.id;
        selectedClientId = activeId && clients.some((c) => c.id === activeId) ? activeId : clients[0].id;
        clientsPanelMode = "edit";
      }
    } else if (clientsPanelMode === "edit" && (!selectedClientId || !clients.some((c) => c.id === selectedClientId))) {
      if (clients.length) {
        selectedClientId = clients[0].id;
      } else {
        clientsPanelMode = "create";
        selectedClientId = null;
      }
    }

    const subtitle =
      vault.state === "connected"
        ? `${clients.length} Klienten-Akte(n) · Automatisch synchronisiert mit ${vault.fileName}`
        : `Verwalte deine ${clients.length} DSGVO-lokale(n) Klienten-Akte(n) direkt auf deinem Gerät`;

    mount.innerHTML = `
      <div class="dash-page-head">
        <h1>Klienten-Akten</h1>
        <p>${esc(subtitle)}</p>
      </div>

      ${buildVaultBarHtml(vault)}
      ${buildSessionBridgeHtml()}

      <div class="dash-clients-layout">
        <div class="dash-card dash-clients-list-card">
          <div class="dash-card-header">
            <div class="dash-card-title-group">
              <h2>Gespeicherte Akten (${clients.length})</h2>
              <span>Sortiert nach letzter Bearbeitung</span>
            </div>
            <div class="dash-card-tools">
              <input id="dash-clients-search" type="search" class="dash-search-input" placeholder="Klienten suchen..." value="${esc(clientsQuery)}" />
              <button type="button" class="dash-btn-primary" id="dash-clients-new">+ Neue Klienten-Akte</button>
            </div>
          </div>
          <div class="dash-table-wrap">
            <table class="dash-table">
              <thead>
                <tr>
                  <th>Klient &amp; Geburtsdaten</th>
                  <th>Schwerpunkt / Rodden</th>
                  <th>Aktualisiert</th>
                  <th style="text-align:right;">Aktionen</th>
                </tr>
              </thead>
              <tbody id="dash-clients-tbody">${buildClientRowsHtml(clients)}</tbody>
            </table>
          </div>
        </div>

        <div class="dash-card dash-client-panel" id="dash-client-editor-panel"></div>
      </div>

      <input id="dash-clients-import-file" type="file" accept=".json" class="hidden" />
    `;

    bindClientTableEvents(mount);
    renderClientEditorPanel(mount);

    // Live-Suche ohne Fokusverlust (nur <tbody> neu rendern!)
    const searchEl = mount.querySelector("#dash-clients-search");
    searchEl?.addEventListener("input", (e) => {
      clientsQuery = e.target.value;
      const tbody = mount.querySelector("#dash-clients-tbody");
      if (tbody) {
        const latest = window.PortalClientDesk?.getCachedClients?.() || [];
        tbody.innerHTML = buildClientRowsHtml(latest);
        bindClientTableEvents(mount);
      }
    });

    // + Neue Klienten-Akte öffnet direkt das Formular rechts
    mount.querySelector("#dash-clients-new")?.addEventListener("click", () => {
      clientsPanelMode = "create";
      deleteConfirmId = null;
      mount.querySelectorAll("tr[data-select-row]").forEach((r) => r.classList.remove("is-selected"));
      renderClientEditorPanel(mount);
      mount.querySelector("#dash-client-editor-panel")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });

    // Sitzungs-Brücke
    mount.querySelector("#dash-bridge-save-now")?.addEventListener("click", async () => {
      try {
        const saved = await window.PortalClientDesk?.saveCurrentFormAsClient?.({ updateExisting: true });
        if (saved) {
          selectedClientId = saved.id;
          clientsPanelMode = "edit";
          showDashToast(`Klienten-Akte „${saved.displayName}“ gespeichert ✓`);
          renderClientsView();
        }
      } catch (err) {
        showDashToast(err?.message || "Speichern fehlgeschlagen.", "warn");
      }
    });
    mount.querySelector("#dash-bridge-prefill")?.addEventListener("click", () => {
      const d = window.PortalClientDesk?.readCurrentFormDraft?.();
      clientsPanelMode = "create";
      renderClientEditorPanel(mount, d?.record || null);
      mount.querySelector("#dash-client-editor-panel")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });

    // Praxis-Tresor Aktionen
    mount.querySelector("#dash-vault-create")?.addEventListener("click", async () => {
      try {
        const res = await window.PortalClientDesk?.createVaultFile?.();
        if (res) {
          showDashToast(`Archivdatei „${res.fileName}“ erstellt & synchronisiert ✓`);
          renderClientsView();
        }
      } catch (err) {
        if (err?.name !== "AbortError") {
          showDashToast(err?.message || "Archivdatei konnte nicht erstellt werden.", "warn");
        }
      }
    });

    mount.querySelector("#dash-vault-open")?.addEventListener("click", async () => {
      try {
        const res = await window.PortalClientDesk?.openVaultFile?.();
        if (res) {
          showDashToast(
            `Verbunden mit „${res.fileName}“ · ${res.total} Akte(n) geladen (${res.imported} neu, ${res.updated} aktualisiert) ✓`
          );
          clientsPanelMode = "auto";
          renderClientsView();
        }
      } catch (err) {
        if (err?.name !== "AbortError") {
          showDashToast(err?.message || "Archivdatei konnte nicht geöffnet werden.", "warn");
        }
      }
    });

    mount.querySelector("#dash-vault-reconnect")?.addEventListener("click", async () => {
      try {
        const res = await window.PortalClientDesk?.reconnectVaultFile?.();
        if (res) {
          showDashToast(`Auto-Sync für „${res.fileName}“ wieder aktiv ✓`);
          renderClientsView();
        }
      } catch (err) {
        if (err?.name !== "AbortError") {
          showDashToast(err?.message || "Wiederverbinden fehlgeschlagen.", "warn");
        }
      }
    });

    mount.querySelector("#dash-vault-disconnect")?.addEventListener("click", async () => {
      await window.PortalClientDesk?.disconnectVaultFile?.();
      showDashToast("Dateiverknüpfung getrennt (deine Datei bleibt auf der Festplatte erhalten).");
      renderClientsView();
    });

    mount.querySelector("#dash-clients-backup")?.addEventListener("click", async () => {
      const res = await window.PortalClientDesk?.exportJsonBackup?.();
      showDashToast(`JSON-Backup mit ${res?.count ?? 0} Akte(n) heruntergeladen ✓`);
      renderClientsView();
    });

    const importInput = mount.querySelector("#dash-clients-import-file");
    mount.querySelector("#dash-clients-import-btn")?.addEventListener("click", () => importInput?.click());
    importInput?.addEventListener("change", async () => {
      const file = importInput.files?.[0];
      if (!file) return;
      try {
        const res = await window.PortalClientDesk?.importJsonFile?.(file);
        showDashToast(`Import abgeschlossen: ${res.imported} neu, ${res.updated} aktualisiert (${res.total} gesamt) ✓`);
        clientsPanelMode = "auto";
        renderClientsView();
      } catch (err) {
        showDashToast(err?.message || "JSON-Import fehlgeschlagen.", "warn");
      }
      importInput.value = "";
    });
  }

  function renderCatalogView() {
    const mount = document.getElementById("dash-view-catalog");
    if (!mount) return;
    const app = getAppApi();
    const mods = app?.getModules?.() || [];
    const cats = app?.getCategories?.() || [];
    const cache = app?.getCache?.() || {};
    const catMap = Object.fromEntries(cats.map((c) => [c.id, c]));

    const q = catalogQuery.trim().toLowerCase();
    const filtered = mods.filter((m) => {
      const cat = catMap[m.category];
      const ws = cat?.workspace || "cultures";
      if (catalogFilterWs !== "all" && ws !== catalogFilterWs) return false;
      if (!q) return true;
      return `${m.label} ${m.hint || ""} ${cat?.label || ""}`.toLowerCase().includes(q);
    });

    const filterBtns = [
      `<button type="button" class="dash-btn-ghost ${catalogFilterWs === "all" ? "is-focus-active" : ""}" data-cat-ws="all">Alle (${mods.length})</button>`,
      ...WORKSPACE_META.map(
        (w) =>
          `<button type="button" class="dash-btn-ghost ${catalogFilterWs === w.id ? "is-focus-active" : ""}" data-cat-ws="${esc(w.id)}">${esc(w.label)} (${w.count})</button>`
      ),
    ].join("");

    const cardsHtml = filtered
      .map((m) => {
        const cat = catMap[m.category];
        const icon = typeof window.getAtelierIcon === "function" ? window.getAtelierIcon(m.id) : "";
        const isCached = Boolean(cache[m.id]);
        return `<button type="button" class="dash-mod-card ${isCached ? "is-cached" : ""}" data-cat-mod="${esc(m.id)}">
          <span class="dash-row-badge" style="width:34px;height:34px;">${icon}</span>
          <div style="min-width:0;flex:1;">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:0.4rem;">
              <strong style="font-size:0.86rem;color:var(--dash-text);">${esc(m.label)}</strong>
              ${isCached ? '<span class="dash-nav-badge">Berechnet</span>' : ""}
            </div>
            <div style="font-size:0.72rem;color:var(--dash-text-muted);margin-top:0.15rem;">${esc(cat?.label || "")}</div>
          </div>
        </button>`;
      })
      .join("");

    mount.innerHTML = `
      <div class="dash-page-head">
        <h1>Module &amp; Systeme</h1>
        <p>Durchsuche alle ${mods.length} kulturellen, astrologischen, symbolischen und ganzheitlichen Methoden</p>
      </div>
      <div class="dash-card">
        <div class="dash-card-header">
          <div class="dash-card-title-group">
            <h2>Methoden-Katalog</h2>
            <span>${filtered.length} von ${mods.length} sichtbar</span>
          </div>
          <div class="dash-card-tools">
            <input id="dash-catalog-search" type="search" class="dash-search-input" placeholder="Modul suchen (z. B. BaZi, Tarot, Transite)..." value="${esc(catalogQuery)}" />
          </div>
        </div>
        <div class="dash-filter-pills">${filterBtns}</div>
        <div class="dash-catalog-grid">${cardsHtml}</div>
      </div>
    `;

    mount.querySelector("#dash-catalog-search")?.addEventListener("input", (e) => {
      catalogQuery = e.target.value;
      renderCatalogView();
    });
    mount.querySelectorAll("[data-cat-ws]").forEach((btn) => {
      btn.addEventListener("click", () => {
        catalogFilterWs = btn.dataset.catWs;
        renderCatalogView();
      });
    });
    mount.querySelectorAll("[data-cat-mod]").forEach((btn) => {
      btn.addEventListener("click", () => openModuleInWorkspace(btn.dataset.catMod));
    });
  }

  function renderDiagnosticsView() {
    const mount = document.getElementById("dash-view-diagnostics");
    if (!mount) return;
    const ephe = healthData?.ephemeris_files || {};
    const aux = healthData?.aux_ephemeris_files || {};
    const dataFiles = healthData?.data_files || {};
    const fullDeutung = Boolean(healthData?.ai_configured);

    const epheRows = Object.entries({ ...ephe, ...aux })
      .map(([name, size]) => `<div style="display:flex;justify-content:space-between;padding:0.35rem 0;border-bottom:1px solid var(--dash-border);font-size:0.82rem;"><span>${esc(name)}</span><span style="font-family:var(--mono);color:var(--dash-green);">${Math.round(Number(size) / 1024)} KB</span></div>`)
      .join("");

    const dataRows = Object.entries(dataFiles)
      .map(([name, size]) => `<div style="display:flex;justify-content:space-between;padding:0.35rem 0;border-bottom:1px solid var(--dash-border);font-size:0.82rem;"><span>${esc(name)}</span><span style="font-family:var(--mono);color:var(--dash-text-muted);">${Math.round(Number(size) / 1024)} KB</span></div>`)
      .join("");

    mount.innerHTML = `
      <div class="dash-page-head">
        <h1>System-Diagnose</h1>
        <p>Live-Status der astronomischen Ephemeriden, Datensätze und lokalen Browser-Speicher</p>
      </div>
      <div class="dash-diag-grid">
        <div class="dash-card">
          <div class="dash-card-header">
            <div class="dash-card-title-group">
              <h2>Astronomische Ephemeriden</h2>
              <span>Swiss Ephemeris &amp; Fixsterne</span>
            </div>
            <button type="button" class="dash-btn-ghost" id="diag-refresh-btn">Prüfen</button>
          </div>
          ${epheRows || '<p style="color:var(--dash-text-muted);font-size:0.84rem;">Status wird geladen...</p>'}
        </div>
        <div class="dash-card">
          <div class="dash-card-header">
            <div class="dash-card-title-group">
              <h2>Deutung, Praxis &amp; Lokaler Speicher</h2>
              <span>DSGVO-konform im Browser</span>
            </div>
          </div>
          <div style="display:flex;justify-content:space-between;padding:0.4rem 0;border-bottom:1px solid var(--dash-border);font-size:0.84rem;">
            <span>Textauswertungs-Stufe</span>
            <strong style="color:${fullDeutung ? "var(--dash-green)" : "var(--dash-amber)"};">${fullDeutung ? "Tiefendeutung aktiv" : "Standard-Deutung aktiv"}</strong>
          </div>
          <div style="display:flex;justify-content:space-between;padding:0.4rem 0;border-bottom:1px solid var(--dash-border);font-size:0.84rem;">
            <span>Aktives Theme</span>
            <strong style="font-family:var(--mono);">${getTheme() === "light" ? "Pergament & Bronze-Gold (Hell)" : "Warm Obsidian & Gold (Dunkel)"}</strong>
          </div>
          <div style="margin-top:0.75rem;">
            ${dataRows}
          </div>
        </div>
      </div>
    `;

    mount.querySelector("#diag-refresh-btn")?.addEventListener("click", refreshHealthStatus);
  }

  function navigate(route) {
    currentRoute = route;
    const views = ["overview", "clients", "catalog", "workspace", "diagnostics", "dossier"];
    for (const v of views) {
      const el = document.getElementById(`dash-view-${v}`);
      if (el) el.classList.toggle("hidden", v !== route);
    }
    setMobileSidebar(false);
    renderSidebarActiveState();
    renderBreadcrumb();
    updateSidebarSessionWidget();

    if (route === "overview") renderOverviewView();
    if (route === "clients") renderClientsView();
    if (route === "catalog") renderCatalogView();
    if (route === "diagnostics") renderDiagnosticsView();
    if (route === "dossier") window.PortalDossierStudio?.onRouteEnter?.();
  }

  function openWorkspace(wsId) {
    navigate("workspace");
    getAppApi()?.switchWorkspace?.(wsId);
  }

  function openModuleInWorkspace(modId) {
    navigate("workspace");
    getAppApi()?.switchModule?.(modId);
  }

  function bindUi() {
    document.querySelectorAll(".dash-nav-item[data-route]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const route = btn.dataset.route;
        const ws = btn.dataset.workspace;
        if (route === "dossier") {
          navigate("dossier");
          return;
        }
        if (route === "workspace" && ws) {
          openWorkspace(ws);
          return;
        }
        navigate(route);
      });
    });

    document.getElementById("dash-brand-home")?.addEventListener("click", () => navigate("overview"));
    document.getElementById("dash-collapse-btn")?.addEventListener("click", toggleSidebar);
    document.getElementById("dash-mobile-menu-btn")?.addEventListener("click", () => {
      const isOpen = document.querySelector(".dash-app")?.classList.contains("mobile-sidebar-open");
      setMobileSidebar(!isOpen);
    });
    document.getElementById("dash-theme-toggle")?.addEventListener("click", toggleTheme);
    document.getElementById("dash-status-pill")?.addEventListener("click", () => navigate("diagnostics"));

    document.getElementById("dash-banner-dismiss")?.addEventListener("click", () => {
      localStorage.setItem(BANNER_KEY, "1");
      updateBannerVisibility();
    });
    document.getElementById("dash-banner-backup")?.addEventListener("click", () => {
      navigate("clients");
    });

    window.PortalClientDesk?.setHooks?.({
      onOpenClientsView: () => navigate("clients"),
    });

    document.getElementById("save-to-client-desk-btn")?.addEventListener("click", async (e) => {
      const btn = e.currentTarget;
      try {
        const saved = await window.PortalClientDesk?.saveCurrentFormAsClient?.({ updateExisting: true });
        if (saved) {
          selectedClientId = saved.id;
          clientsPanelMode = "edit";
          showDashToast(`Klienten-Akte „${saved.displayName}“ gespeichert ✓`);
          const orig = btn.textContent;
          btn.textContent = "Akte gespeichert ✓";
          setTimeout(() => {
            btn.textContent = orig;
          }, 1800);
        }
      } catch (err) {
        showDashToast(err?.message || "Bitte zuerst Geburtsdaten eingeben.", "warn");
      }
    });

    document.getElementById("dash-top-focus")?.addEventListener("click", () => {
      const next = !document.body.classList.contains("focus-mode");
      getAppApi()?.setFocusMode?.(next);
      document.getElementById("dash-top-focus")?.classList.toggle("is-focus-active", next);
    });
    document.getElementById("dash-top-zoom")?.addEventListener("click", () => {
      document.getElementById("presentation-toggle-btn")?.click();
    });
    document.getElementById("dash-top-refresh")?.addEventListener("click", () => {
      if (currentRoute === "workspace") {
        getAppApi()?.recalculateActive?.();
      } else {
        refreshHealthStatus();
        navigate(currentRoute);
      }
    });

    // Profil-Dropdown
    const profBtn = document.getElementById("dash-profile-btn");
    const profMenu = document.getElementById("dash-profile-menu");
    profBtn?.addEventListener("click", (e) => {
      e.stopPropagation();
      profMenu?.classList.toggle("hidden");
    });
    document.addEventListener("click", (e) => {
      if (profMenu && !profMenu.contains(e.target) && !profBtn?.contains(e.target)) {
        profMenu.classList.add("hidden");
      }
    });
    document.getElementById("dash-menu-clients")?.addEventListener("click", () => {
      profMenu?.classList.add("hidden");
      navigate("clients");
    });
    document.getElementById("dash-menu-dossier")?.addEventListener("click", () => {
      profMenu?.classList.add("hidden");
      navigate("dossier");
    });
    document.getElementById("dash-menu-theme")?.addEventListener("click", () => {
      profMenu?.classList.add("hidden");
      toggleTheme();
    });

    window.addEventListener("ha:clientschange", () => {
      refreshClientsBadge();
      updateSidebarSessionWidget();
      if (currentRoute === "overview") renderOverviewView();
      if (currentRoute === "clients") {
        const view = document.getElementById("dash-view-clients");
        const activeEl = document.activeElement;
        if (!activeEl || !view?.contains(activeEl)) {
          renderClientsView();
        }
      }
    });

    window.addEventListener("ha:statechange", () => {
      renderSidebarActiveState();
      renderBreadcrumb();
      updateSidebarSessionWidget();
      if (currentRoute === "overview") renderOverviewView();
      if (currentRoute === "catalog") renderCatalogView();
    });
  }

  function init() {
    applyTheme(getTheme());
    applySidebarCollapsed(localStorage.getItem(COLLAPSE_KEY) === "1");
    updateBannerVisibility();
    bindUi();
    refreshHealthStatus();
    refreshClientsBadge();

    const focusBtn = document.getElementById("dash-top-focus");
    if (focusBtn && document.body.classList.contains("focus-mode")) {
      focusBtn.classList.add("is-focus-active");
    }

    navigate("overview");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  return {
    navigate,
    openWorkspace,
    openModuleInWorkspace,
    toggleTheme,
    toggleSidebar,
    refreshHealthStatus,
  };
})();
