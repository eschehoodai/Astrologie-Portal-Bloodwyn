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
      navigate("workspace");
      await getAppApi()?.recalculateActive?.();
    });
  }

  async function renderClientsView() {
    const mount = document.getElementById("dash-view-clients");
    if (!mount) return;
    const clients = await refreshClientsBadge();
    const q = clientsQuery.trim().toLowerCase();
    const filtered = q
      ? clients.filter((c) => {
          const hay = `${c.displayName || ""} ${c.birth?.location || ""} ${(c.tags || []).join(" ")}`.toLowerCase();
          return hay.includes(q);
        })
      : clients;
    const activeId = window.PortalClientDesk?.getActiveClient?.()?.id || null;

    const rowsHtml = filtered.length
      ? filtered
          .map((c) => {
            const b = c.birth || {};
            const dateStr = b.day && b.month && b.year ? `${String(b.day).padStart(2, "0")}.${String(b.month).padStart(2, "0")}.${b.year}` : "—";
            const timeStr = b.unknownTime ? "unbekannt" : `${String(b.hour ?? 12).padStart(2, "0")}:${String(b.minute ?? 0).padStart(2, "0")}`;
            const initials = (c.displayName || "KL")
              .split(/\s+/)
              .filter(Boolean)
              .slice(0, 2)
              .map((w) => w[0].toUpperCase())
              .join("");
            const updated = c.updatedAt ? new Date(c.updatedAt).toLocaleDateString("de-DE") : "Lokal";
            const isAct = c.id === activeId;
            return `<tr>
              <td>
                <div class="dash-row-identity">
                  <span class="dash-row-badge">${esc(initials)}</span>
                  <div>
                    <div class="dash-row-name">${esc(c.displayName)} ${isAct ? '<span class="dash-nav-badge">Aktiv</span>' : ""}</div>
                    <div class="dash-row-meta">${esc(dateStr)} · ${esc(timeStr)} · ${esc(b.location || "Ohne Ort")}</div>
                  </div>
                </div>
              </td>
              <td>
                <div style="font-family:var(--mono);font-size:0.8rem;font-weight:600;">${esc((c.tags || ["Beratung"]).slice(0, 2).join(", "))}</div>
                <div class="dash-row-meta">Rodden ${esc(b.roddenRating || "A")}</div>
              </td>
              <td style="color:var(--dash-amber);font-weight:600;">${esc(updated)}</td>
              <td>
                <div class="dash-row-actions">
                  <button type="button" class="dash-btn-ghost" data-load-client="${esc(c.id)}">Laden</button>
                  <button type="button" class="dash-btn-ghost" data-edit-client="${esc(c.id)}">Akte</button>
                  <button type="button" class="dash-btn-ghost" data-dossier-client="${esc(c.id)}">Dossier</button>
                </div>
              </td>
            </tr>`;
          })
          .join("")
      : `<tr><td colspan="4" style="text-align:center;padding:2rem;color:var(--dash-text-muted);">
          Noch keine passenden Klienten-Akten gespeichert. Klicke oben auf <strong>„+ Neue Klienten-Akte“</strong> oder nutze die Schnell-Eingabe in der Übersicht.
        </td></tr>`;

    mount.innerHTML = `
      <div class="dash-page-head">
        <h1>Klienten-Akten</h1>
        <p>Verwalte deine ${clients.length} DSGVO-lokale(n) Klienten-Akte(n) direkt in diesem Browser (IndexedDB)</p>
      </div>
      <div class="dash-card">
        <div class="dash-card-header">
          <div class="dash-card-title-group">
            <h2>Klienten-Akten</h2>
            <span>Sortiert nach letzter Bearbeitung</span>
          </div>
          <div class="dash-card-tools">
            <input id="dash-clients-search" type="search" class="dash-search-input" placeholder="Klienten suchen..." value="${esc(clientsQuery)}" />
            <button type="button" class="dash-btn-ghost" id="dash-clients-backup">JSON-Backup</button>
            <button type="button" class="dash-btn-primary" id="dash-clients-new">+ Neue Klienten-Akte</button>
          </div>
        </div>
        <div class="dash-table-wrap">
          <table class="dash-table">
            <thead>
              <tr>
                <th>Klient &amp; Geburtsdaten</th>
                <th>Schwerpunkt / Rodden</th>
                <th>Zuletzt aktualisiert</th>
                <th style="text-align:right;">Aktionen</th>
              </tr>
            </thead>
            <tbody>${rowsHtml}</tbody>
          </table>
        </div>
      </div>
    `;

    const searchEl = mount.querySelector("#dash-clients-search");
    searchEl?.addEventListener("input", (e) => {
      clientsQuery = e.target.value;
      renderClientsView();
    });
    mount.querySelector("#dash-clients-new")?.addEventListener("click", () => {
      window.PortalClientDesk?.toggleDrawer?.(true);
    });
    mount.querySelector("#dash-clients-backup")?.addEventListener("click", () => {
      document.getElementById("cd-export-json-btn")?.click();
    });
    mount.querySelectorAll("[data-load-client]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const list = await window.PortalClientDesk?.listClients?.();
        const found = list?.find((x) => x.id === btn.dataset.loadClient);
        if (found) {
          window.PortalClientDesk?.applyClientToForm?.(found);
          navigate("workspace");
        }
      });
    });
    mount.querySelectorAll("[data-edit-client]").forEach((btn) => {
      btn.addEventListener("click", () => window.PortalClientDesk?.toggleDrawer?.(true));
    });
    mount.querySelectorAll("[data-dossier-client]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const list = await window.PortalClientDesk?.listClients?.();
        const found = list?.find((x) => x.id === btn.dataset.dossierClient);
        if (found) window.PortalClientDesk?.applyClientToForm?.(found);
        window.PortalDossierStudio?.toggleStudio?.(true);
      });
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
    const views = ["overview", "clients", "catalog", "workspace", "diagnostics"];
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
          window.PortalDossierStudio?.toggleStudio?.(true);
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
      document.getElementById("cd-export-json-btn")?.click();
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
      window.PortalDossierStudio?.toggleStudio?.(true);
    });
    document.getElementById("dash-menu-theme")?.addEventListener("click", () => {
      profMenu?.classList.add("hidden");
      toggleTheme();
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
