/* ============================================================================
 * BAUSTEIN 1: DSGVO-LOKALE KLIENTEN-AKTE (IndexedDB + JSON-BACKUP)
 * ============================================================================ */

window.PortalClientDesk = (() => {
  const DB_NAME = "himmelsarchiv_clients_v1";
  const STORE_NAME = "clients";
  const DB_VERSION = 1;

  let dbPromise = null;
  let cachedClients = [];
  let activeClientId = null;
  let hooks = {};

  function esc(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function openDb() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise((resolve, reject) => {
      if (!window.indexedDB) {
        reject(new Error("IndexedDB wird von diesem Browser nicht unterstützt."));
        return;
      }
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: "id" });
          store.createIndex("updatedAt", "updatedAt", { unique: false });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error("IndexedDB-Fehler"));
    });
    return dbPromise;
  }

  async function listClients() {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => {
        const rows = (req.result || []).sort((a, b) => String(b.updatedAt || "").localeCompare(String(a.updatedAt || "")));
        cachedClients = rows;
        resolve(rows);
      };
      req.onerror = () => reject(req.error);
    });
  }

  async function putClient(client) {
    const db = await openDb();
    const record = {
      ...client,
      id: client.id || `cl_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
      updatedAt: new Date().toISOString(),
    };
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(record);
      tx.oncomplete = () => resolve(record);
      tx.onerror = () => reject(tx.error);
    });
  }

  async function deleteClient(id) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  function getActiveClient() {
    return cachedClients.find((c) => c.id === activeClientId) || null;
  }

  function readCurrentFormIntoRecord(existing = null) {
    const day = Number(document.getElementById("day-input")?.value || 0);
    const month = Number(document.getElementById("month-input")?.value || 0);
    const year = Number(document.getElementById("year-input")?.value || 0);
    const unknownTime = Boolean(document.getElementById("birth-time-unknown")?.checked);
    const hourVal = document.getElementById("hour-input")?.value;
    const minVal = document.getElementById("minute-input")?.value;
    const name = document.getElementById("name-input")?.value.trim() || existing?.displayName || "Unbenannte:r Klient:in";

    const rodden = document.getElementById("cd-rodden")?.value || existing?.birth?.roddenRating || (unknownTime ? "X" : "A");
    const tagsRaw = document.getElementById("cd-tags")?.value || "";
    const tags = tagsRaw
      ? tagsRaw.split(",").map((s) => s.trim()).filter(Boolean)
      : existing?.tags || ["Erstberatung"];

    const question =
      document.getElementById("cd-intake")?.value.trim() ||
      document.getElementById("cc-client-question")?.value.trim() ||
      existing?.intakeQuestion ||
      "";

    const pName = document.getElementById("syn-b-name")?.value.trim() || "";
    const pDate = document.getElementById("bc-partner-date")?.value || "";
    const synDay = document.getElementById("syn-b-day")?.value;
    const synMonth = document.getElementById("syn-b-month")?.value;
    const synYear = document.getElementById("syn-b-year")?.value;

    let relations = existing?.relations ? [...existing.relations] : [];
    if (synDay && synMonth && synYear) {
      relations[0] = {
        name: pName || "Bezugsperson",
        role: "Partner / Bezugsperson",
        day: Number(synDay),
        month: Number(synMonth),
        year: Number(synYear),
        hour: Number(document.getElementById("syn-b-hour")?.value || 12),
        minute: Number(document.getElementById("syn-b-minute")?.value || 0),
        location: document.getElementById("syn-b-location")?.value.trim() || "",
        lat: document.getElementById("syn-b-lat")?.value || "",
        lon: document.getElementById("syn-b-lon")?.value || "",
        tz: document.getElementById("syn-b-tz")?.value || "Europe/Berlin",
      };
    } else if (pDate && pDate.includes("-")) {
      const [py, pm, pd] = pDate.split("-").map(Number);
      relations[0] = { name: pName || "Bezugsperson", role: "Partner", day: pd, month: pm, year: py, hour: 12, minute: 0 };
    }

    return {
      ...(existing || {}),
      displayName: name,
      birth: {
        day: day || existing?.birth?.day || 1,
        month: month || existing?.birth?.month || 1,
        year: year || existing?.birth?.year || 1990,
        hour: unknownTime ? 12 : (hourVal !== "" ? Number(hourVal) : existing?.birth?.hour ?? 12),
        minute: unknownTime ? 0 : (minVal !== "" ? Number(minVal) : existing?.birth?.minute ?? 0),
        birthTimeUnknown: unknownTime,
        roddenRating: unknownTime ? "X" : rodden,
        location: document.getElementById("location-search")?.value.trim() || existing?.birth?.location || "",
        lat: document.getElementById("lat-input")?.value || existing?.birth?.lat || "",
        lon: document.getElementById("lon-input")?.value || existing?.birth?.lon || "",
        tz: document.getElementById("tz-input")?.value.trim() || existing?.birth?.tz || "Europe/Berlin",
      },
      chronotype: document.querySelector('input[name="cc_chronotype"]:checked')?.value || existing?.chronotype || "bear",
      houseSystemOverride: document.getElementById("practitioner-house-select")?.value || existing?.houseSystemOverride || "P",
      intakeQuestion: question,
      tags,
      relations,
      sessions: existing?.sessions || [],
    };
  }

  function applyClientToForm(client, triggerCalc = false) {
    if (!client) return;
    activeClientId = client.id;
    const b = client.birth || {};
    const setVal = (id, v) => {
      const el = document.getElementById(id);
      if (el && v !== undefined && v !== null) el.value = String(v);
    };
    setVal("name-input", client.displayName || "");
    setVal("day-input", b.day || "");
    setVal("month-input", b.month || "");
    setVal("year-input", b.year || "");
    setVal("hour-input", b.hour ?? 12);
    setVal("minute-input", b.minute ?? 0);
    setVal("location-search", b.location || "");
    setVal("lat-input", b.lat || "");
    setVal("lon-input", b.lon || "");
    setVal("tz-input", b.tz || "Europe/Berlin");

    const unknownChk = document.getElementById("birth-time-unknown");
    if (unknownChk) {
      unknownChk.checked = Boolean(b.birthTimeUnknown);
      unknownChk.dispatchEvent(new Event("change"));
    }

    if (client.intakeQuestion) {
      setVal("cc-client-question", client.intakeQuestion);
      setVal("horary-question", client.intakeQuestion);
    }

    if (client.chronotype) {
      ["bc_chronotype", "cc_chronotype"].forEach((nm) => {
        const r = document.querySelector(`input[name="${nm}"][value="${client.chronotype}"]`);
        if (r) r.checked = true;
      });
    }

    if (client.houseSystemOverride && typeof hooks.setHouseSystem === "function") {
      hooks.setHouseSystem(client.houseSystemOverride);
    }

    // Bezugsperson (falls vorhanden) in Synastrie & Partner-Biorhythmus übernehmen
    const rel = client.relations?.[0];
    if (rel) {
      setVal("syn-b-name", rel.name || "Partner");
      setVal("syn-b-day", rel.day || "");
      setVal("syn-b-month", rel.month || "");
      setVal("syn-b-year", rel.year || "");
      setVal("syn-b-hour", rel.hour ?? 12);
      setVal("syn-b-minute", rel.minute ?? 0);
      setVal("syn-b-location", rel.location || "");
      setVal("syn-b-lat", rel.lat || "");
      setVal("syn-b-lon", rel.lon || "");
      setVal("syn-b-tz", rel.tz || "Europe/Berlin");
      const pad = (n) => String(n).padStart(2, "0");
      if (rel.year && rel.month && rel.day) {
        setVal("bc-partner-date", `${rel.year}-${pad(rel.month)}-${pad(rel.day)}`);
      }
    }

    updateActiveClientPill();
    renderClientDetail();
    renderClientsList();
    if (triggerCalc && typeof hooks.onLoadClient === "function") {
      hooks.onLoadClient(client);
    }
  }

  function updateActiveClientPill() {
    const pill = document.getElementById("cd-active-pill");
    if (!pill) return;
    const c = getActiveClient();
    if (c) {
      pill.textContent = `Akte: ${c.displayName} (${c.birth?.roddenRating || "A"})`;
      pill.classList.add("has-client");
    } else {
      pill.textContent = "Klienten-Akte";
      pill.classList.remove("has-client");
    }
  }

  function renderClientsList() {
    const listEl = document.getElementById("cd-list");
    if (!listEl) return;
    const query = (document.getElementById("cd-search")?.value || "").trim().toLowerCase();
    const filtered = cachedClients.filter((c) => {
      if (!query) return true;
      const hay = `${c.displayName} ${(c.tags || []).join(" ")} ${c.birth?.location || ""} ${c.intakeQuestion || ""}`.toLowerCase();
      return hay.includes(query);
    });

    if (!filtered.length) {
      listEl.innerHTML = `<div class="muted" style="padding:0.75rem;font-size:0.85rem;">Noch keine passenden Profile. Gib im Hauptformular Geburtsdaten ein und klicke auf „Aktuelles Formular speichern“.</div>`;
      return;
    }

    listEl.innerHTML = filtered
      .map((c) => {
        const b = c.birth || {};
        const dStr = `${String(b.day || 1).padStart(2, "0")}.${String(b.month || 1).padStart(2, "0")}.${b.year || ""}`;
        const tStr = b.birthTimeUnknown ? "Zeit unbek." : `${String(b.hour ?? 12).padStart(2, "0")}:${String(b.minute ?? 0).padStart(2, "0")}`;
        const isAct = c.id === activeClientId;
        return `
        <div class="cd-item ${isAct ? "active" : ""}" data-client-id="${esc(c.id)}">
          <div class="cd-item-top">
            <strong>${esc(c.displayName)}</strong>
            <span class="axis-pill">Rodden ${esc(b.roddenRating || "A")}</span>
          </div>
          <div class="cd-item-meta">${dStr} · ${tStr} · ${esc(b.location || "Ohne Ort")}</div>
          <div class="cd-item-tags">${(c.tags || []).map((t) => `<span class="cd-tag">${esc(t)}</span>`).join("")}</div>
          <div class="cd-item-actions">
            <button type="button" class="btn-primary btn-xs" data-cd-load="${esc(c.id)}">Laden &amp; Berechnen</button>
            <button type="button" class="btn-secondary btn-xs" data-cd-select="${esc(c.id)}">Notizen</button>
          </div>
        </div>`;
      })
      .join("");

    listEl.querySelectorAll("[data-cd-load]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cl = cachedClients.find((x) => x.id === btn.dataset.cdLoad);
        if (cl) {
          applyClientToForm(cl, true);
          toggleDrawer(false);
        }
      });
    });
    listEl.querySelectorAll("[data-cd-select]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeClientId = btn.dataset.cdSelect;
        updateActiveClientPill();
        renderClientDetail();
        renderClientsList();
      });
    });
  }

  function renderClientDetail() {
    const box = document.getElementById("cd-detail");
    if (!box) return;
    const c = getActiveClient();
    if (!c) {
      box.innerHTML = `<p class="muted" style="font-size:0.84rem;">Wähle links ein Klientenprofil aus oder speichere das aktuelle Formular als neue Akte.</p>`;
      return;
    }
    const b = c.birth || {};
    const sessions = (c.sessions || []).slice().reverse();
    const showStandesamt = b.birthTimeUnknown || b.roddenRating === "X" || b.roddenRating === "DD";

    box.innerHTML = `
      <div class="cd-detail-head">
        <div>
          <h4>${esc(c.displayName)}</h4>
          <div class="muted" style="font-size:0.8rem;">${String(b.day).padStart(2, "0")}.${String(b.month).padStart(2, "0")}.${b.year} · ${b.birthTimeUnknown ? "Geburtszeit unbekannt" : `${String(b.hour).padStart(2, "0")}:${String(b.minute).padStart(2, "0")} Uhr`} · ${esc(b.location || "—")}</div>
        </div>
        <button type="button" class="btn-secondary btn-xs" id="cd-delete-btn" style="color:var(--danger);">Löschen</button>
      </div>

      <div class="cd-field-grid">
        <label>Rodden-Rating
          <select id="cd-rodden" class="compact-input">
            <option value="AA" ${b.roddenRating === "AA" ? "selected" : ""}>AA · Geburtsurkunde / Standesamt</option>
            <option value="A" ${b.roddenRating === "A" ? "selected" : ""}>A · Verlässliche Angabe</option>
            <option value="B" ${b.roddenRating === "B" ? "selected" : ""}>B · Ca.-Zeit / Erinnerung</option>
            <option value="X" ${b.roddenRating === "X" ? "selected" : ""}>X · Geburtszeit unbekannt</option>
          </select>
        </label>
        <label>Tags (kommagetrennt)
          <input id="cd-tags" type="text" class="compact-input" value="${esc((c.tags || []).join(", "))}" />
        </label>
      </div>
      <label style="display:block;margin-top:0.45rem;font-size:0.8rem;">Kernanliegen / Fokusfrage
        <input id="cd-intake" type="text" class="compact-input" style="width:100%;margin-top:0.2rem;" value="${esc(c.intakeQuestion || "")}" placeholder="z. B. Berufswechsel, Jahresvorschau..." />
      </label>
      <div style="display:flex;gap:0.45rem;flex-wrap:wrap;margin-top:0.5rem;">
        <button type="button" class="btn-secondary btn-xs" id="cd-update-meta-btn">Änderungen speichern</button>
        ${showStandesamt ? `<button type="button" class="btn-secondary btn-xs" id="cd-standesamt-btn">Standesamt-Vorlage kopieren</button>` : ""}
      </div>

      <div class="cd-sessions-box">
        <h5>Sitzungsnotizen (${sessions.length})</h5>
        <div class="cd-note-add">
          <input id="cd-note-title" type="text" class="compact-input" placeholder="Titel (z. B. Erstberatung / Folgegespräch)" />
          <textarea id="cd-note-body" rows="2" class="compact-input" placeholder="Zentrale Erkenntnisse, Themen, Vereinbarungen..."></textarea>
          <button type="button" class="btn-primary btn-xs" id="cd-add-note-btn">Notiz mit Datumsstempel speichern</button>
        </div>
        <div class="cd-notes-list">
          ${
            sessions.length
              ? sessions
                  .map(
                    (s) => `
              <div class="cd-note-card">
                <div class="cd-note-head"><strong>${esc(s.title)}</strong><span>${esc(s.dateIso)}</span></div>
                <p>${esc(s.notes)}</p>
              </div>`
                  )
                  .join("")
              : '<div class="muted" style="font-size:0.8rem;">Noch keine Sitzungsnotizen erfasst.</div>'
          }
        </div>
      </div>
    `;

    document.getElementById("cd-update-meta-btn")?.addEventListener("click", async () => {
      const updated = readCurrentFormIntoRecord(c);
      await putClient(updated);
      await listClients();
      renderClientsList();
      renderClientDetail();
      updateActiveClientPill();
    });

    document.getElementById("cd-delete-btn")?.addEventListener("click", async () => {
      await deleteClient(c.id);
      if (activeClientId === c.id) activeClientId = null;
      await listClients();
      renderClientsList();
      renderClientDetail();
      updateActiveClientPill();
    });

    document.getElementById("cd-standesamt-btn")?.addEventListener("click", async (e) => {
      const birthStr = `${String(b.day).padStart(2, "0")}.${String(b.month).padStart(2, "0")}.${b.year}`;
      const tpl =
        `Betreff: Antrag auf Auskunft aus dem Geburtenregister (Geburtsuhrzeit)\n\n` +
        `Sehr geehrte Damen und Herren,\n\n` +
        `ich bitte um eine schriftliche Auskunft über die im Geburtenregister eingetragene exakte Geburtsuhrzeit für:\n` +
        `Name: ${c.displayName}\nGeburtsdatum: ${birthStr}\nGeburtsort: ${b.location || "[Geburtsort]"}\n\n` +
        `Eine Ausweiskopie liegt bei. Vielen Dank für Ihre Mühe!\n\nMit freundlichen Grüßen`;
      try {
        await navigator.clipboard.writeText(tpl);
        e.currentTarget.textContent = "Vorlage kopiert ✓";
        setTimeout(() => { e.currentTarget.textContent = "Standesamt-Vorlage kopieren"; }, 1800);
      } catch {}
    });

    document.getElementById("cd-add-note-btn")?.addEventListener("click", async () => {
      const titleEl = document.getElementById("cd-note-title");
      const bodyEl = document.getElementById("cd-note-body");
      const noteText = bodyEl?.value.trim();
      if (!noteText) return;
      const nextSessions = [
        ...(c.sessions || []),
        {
          id: `ses_${Date.now()}`,
          dateIso: new Date().toISOString().slice(0, 10),
          title: titleEl?.value.trim() || "Beratungssitzung",
          notes: noteText,
        },
      ];
      await putClient({ ...c, sessions: nextSessions });
      await listClients();
      renderClientDetail();
    });
  }

  function toggleDrawer(forceState) {
    const modal = document.getElementById("client-desk-modal");
    if (!modal) return;
    const shouldOpen = forceState !== undefined ? forceState : modal.classList.contains("hidden");
    modal.classList.toggle("hidden", !shouldOpen);
    if (shouldOpen) {
      listClients().then(() => {
        renderClientsList();
        renderClientDetail();
      });
    }
  }

  function initClientDesk(userHooks = {}) {
    hooks = userHooks;
    document.getElementById("cd-active-pill")?.addEventListener("click", () => toggleDrawer());
    document.getElementById("cd-close-btn")?.addEventListener("click", () => toggleDrawer(false));
    document.getElementById("cd-search")?.addEventListener("input", renderClientsList);

    document.getElementById("cd-save-current-btn")?.addEventListener("click", async () => {
      const existing = getActiveClient();
      const rec = readCurrentFormIntoRecord(null);
      const saved = await putClient(rec);
      activeClientId = saved.id;
      await listClients();
      updateActiveClientPill();
      renderClientsList();
      renderClientDetail();
    });

    document.getElementById("cd-update-current-btn")?.addEventListener("click", async () => {
      const existing = getActiveClient();
      const rec = readCurrentFormIntoRecord(existing);
      const saved = await putClient(rec);
      activeClientId = saved.id;
      await listClients();
      updateActiveClientPill();
      renderClientsList();
      renderClientDetail();
    });

    document.getElementById("cd-export-json-btn")?.addEventListener("click", async () => {
      const all = await listClients();
      const blob = new Blob([JSON.stringify({ exportedAt: new Date().toISOString(), clients: all }, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `himmelsarchiv-klienten-backup-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    });

    const importInput = document.getElementById("cd-import-file");
    document.getElementById("cd-import-btn")?.addEventListener("click", () => importInput?.click());
    importInput?.addEventListener("change", async () => {
      const file = importInput.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        const items = Array.isArray(parsed.clients) ? parsed.clients : Array.isArray(parsed) ? parsed : [];
        for (const item of items) {
          if (item && item.displayName) await putClient(item);
        }
        await listClients();
        renderClientsList();
        renderClientDetail();
      } catch {}
      importInput.value = "";
    });

    listClients().then(() => {
      updateActiveClientPill();
      window.dispatchEvent(new CustomEvent("ha:statechange"));
    }).catch(() => {});
  }

  return {
    initClientDesk,
    listClients,
    getActiveClient,
    toggleDrawer,
    applyClientToForm,
  };
})();
