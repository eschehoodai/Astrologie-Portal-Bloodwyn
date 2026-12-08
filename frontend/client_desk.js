/* ============================================================================
 * BAUSTEIN 1: DSGVO-LOKALE KLIENTEN-AKTE (IndexedDB + LOKALER PRAXIS-TRESOR)
 * - Primärspeicher: IndexedDB (schneller Offline-Cache)
 * - Browserverlauf-sicherer Auto-Sync: File System Access API (lokale JSON-Datei)
 * - Fallback für Firefox/Safari: Persistenter Speicher + 1-Klick JSON-Backup/Import
 * ============================================================================ */

window.PortalClientDesk = (() => {
  const DB_NAME = "himmelsarchiv_clients_v1";
  const STORE_NAME = "clients";
  const META_STORE = "vault_meta";
  const DOSSIER_STORE = "dossier_drafts";
  const DB_VERSION = 3;
  const FILE_HANDLE_KEY = "vault_file_handle";
  const SYNC_META_KEY = "vault_sync_meta";

  let dbPromise = null;
  let cachedClients = [];
  let activeClientId = null;
  let hooks = {};

  let vaultFileHandle = null;
  let vaultPermissionState = "none"; // "none" | "granted" | "prompt" | "denied"
  let vaultLastError = null;
  let syncMeta = {
    fileName: null,
    lastSyncedAt: null,
    lastModifiedAt: null,
    unsavedCount: 0,
    persistentStorage: false,
  };

  function esc(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function supportsFileSync() {
    return (
      typeof window !== "undefined" &&
      typeof window.showSaveFilePicker === "function" &&
      typeof window.showOpenFilePicker === "function"
    );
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
        if (!db.objectStoreNames.contains(META_STORE)) {
          db.createObjectStore(META_STORE, { keyPath: "key" });
        }
        if (!db.objectStoreNames.contains(DOSSIER_STORE)) {
          const dStore = db.createObjectStore(DOSSIER_STORE, { keyPath: "id" });
          dStore.createIndex("clientId", "clientId", { unique: false });
          dStore.createIndex("updatedAt", "updatedAt", { unique: false });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error("IndexedDB-Fehler"));
    });
    return dbPromise;
  }

  async function getMeta(key) {
    try {
      const db = await openDb();
      return await new Promise((resolve) => {
        const tx = db.transaction(META_STORE, "readonly");
        const req = tx.objectStore(META_STORE).get(key);
        req.onsuccess = () => resolve(req.result ? req.result.value : null);
        req.onerror = () => resolve(null);
      });
    } catch {
      return null;
    }
  }

  async function setMeta(key, value) {
    try {
      const db = await openDb();
      await new Promise((resolve, reject) => {
        const tx = db.transaction(META_STORE, "readwrite");
        tx.objectStore(META_STORE).put({ key, value });
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
    } catch {
      // Ignorieren, falls Handle in strengem Privatmodus nicht serialisierbar ist
    }
  }

  async function deleteMeta(key) {
    try {
      const db = await openDb();
      await new Promise((resolve) => {
        const tx = db.transaction(META_STORE, "readwrite");
        tx.objectStore(META_STORE).delete(key);
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      });
    } catch {}
  }

  async function persistSyncMeta() {
    await setMeta(SYNC_META_KEY, { ...syncMeta });
  }

  function getVaultStatus() {
    const supported = supportsFileSync();
    let state = "browser-only";
    if (!supported) {
      state = "unsupported";
    } else if (vaultLastError && vaultFileHandle) {
      state = "sync-error";
    } else if (vaultFileHandle && vaultPermissionState === "granted") {
      state = "connected";
    } else if (vaultFileHandle) {
      state = "needs-permission";
    } else {
      state = "browser-only";
    }

    return {
      supported,
      state,
      fileName: vaultFileHandle?.name || syncMeta.fileName || null,
      lastSyncedAt: syncMeta.lastSyncedAt || null,
      lastModifiedAt: syncMeta.lastModifiedAt || null,
      unsavedCount: Number(syncMeta.unsavedCount || 0),
      persistentStorage: Boolean(syncMeta.persistentStorage),
      lastError: vaultLastError,
    };
  }

  function notifyClientsChanged() {
    updateActiveClientPill();
    const detail = {
      activeClientId,
      count: cachedClients.length,
      vaultStatus: getVaultStatus(),
    };
    window.dispatchEvent(new CustomEvent("ha:clientschange", { detail }));
    window.dispatchEvent(new CustomEvent("ha:statechange"));
  }

  async function listClients() {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => {
        const rows = (req.result || []).sort((a, b) =>
          String(b.updatedAt || "").localeCompare(String(a.updatedAt || ""))
        );
        cachedClients = rows;
        if (activeClientId && !cachedClients.some((c) => c.id === activeClientId)) {
          activeClientId = null;
        }
        resolve(rows);
      };
      req.onerror = () => reject(req.error);
    });
  }

  function getCachedClients() {
    return cachedClients.slice();
  }

  async function putClientRaw(client) {
    const db = await openDb();
    const nowIso = new Date().toISOString();
    const record = {
      ...client,
      id: client.id || `cl_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
      createdAt: client.createdAt || nowIso,
      updatedAt: client.updatedAt || nowIso,
    };
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(record);
      tx.oncomplete = () => resolve(record);
      tx.onerror = () => reject(tx.error);
    });
  }

  async function deleteClientRaw(id) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  async function geocodeBirthLocation(birth) {
    const loc = String(birth?.location || "").trim();
    const hasCoords =
      birth?.lat !== "" &&
      birth?.lat !== null &&
      birth?.lat !== undefined &&
      birth?.lon !== "" &&
      birth?.lon !== null &&
      birth?.lon !== undefined;
    if (!loc || hasCoords) return birth;
    try {
      const res = await fetch(`/api/geocode?q=${encodeURIComponent(loc)}`);
      if (!res.ok) return birth;
      const data = await res.json();
      const first = data?.results?.[0];
      if (!first) return birth;
      return {
        ...birth,
        location: first.label || loc,
        lat: String(first.latitude ?? ""),
        lon: String(first.longitude ?? ""),
        tz: first.timezone || birth.tz || "Europe/Berlin",
      };
    } catch {
      return birth;
    }
  }

  function normalizeClientRecord(input, existing = null) {
    const prev = existing || {};
    const prevBirth = prev.birth || {};
    const inBirth = input?.birth || {};

    const unknownTime = Boolean(
      inBirth.birthTimeUnknown ?? inBirth.unknownTime ?? prevBirth.birthTimeUnknown ?? false
    );
    const day = Number(inBirth.day ?? prevBirth.day ?? 0);
    const month = Number(inBirth.month ?? prevBirth.month ?? 0);
    const year = Number(inBirth.year ?? prevBirth.year ?? 0);
    const rawHour = inBirth.hour !== "" && inBirth.hour !== undefined ? Number(inBirth.hour) : (prevBirth.hour ?? 12);
    const rawMin = inBirth.minute !== "" && inBirth.minute !== undefined ? Number(inBirth.minute) : (prevBirth.minute ?? 0);
    const rodden = unknownTime
      ? "X"
      : String(inBirth.roddenRating || prevBirth.roddenRating || "A").toUpperCase();

    const tags = Array.isArray(input?.tags)
      ? input.tags.map((t) => String(t).trim()).filter(Boolean)
      : typeof input?.tags === "string"
        ? input.tags.split(",").map((t) => t.trim()).filter(Boolean)
        : prev.tags || ["Erstberatung"];

    const relations = Array.isArray(input?.relations)
      ? input.relations.filter((r) => r && (r.name || (r.day && r.month && r.year)))
      : prev.relations || [];

    const sessions = Array.isArray(input?.sessions) ? input.sessions : prev.sessions || [];

    return {
      ...prev,
      ...input,
      id: input?.id || prev.id || undefined,
      displayName: String(input?.displayName || prev.displayName || "").trim() || "Unbenannte:r Klient:in",
      birth: {
        day: day || 1,
        month: month || 1,
        year: year || 1990,
        hour: unknownTime ? 12 : Number.isFinite(rawHour) ? rawHour : 12,
        minute: unknownTime ? 0 : Number.isFinite(rawMin) ? rawMin : 0,
        birthTimeUnknown: unknownTime,
        roddenRating: rodden,
        location: String(inBirth.location ?? prevBirth.location ?? "").trim(),
        lat: inBirth.lat !== undefined ? String(inBirth.lat ?? "") : String(prevBirth.lat ?? ""),
        lon: inBirth.lon !== undefined ? String(inBirth.lon ?? "") : String(prevBirth.lon ?? ""),
        tz: String(inBirth.tz || prevBirth.tz || "Europe/Berlin").trim() || "Europe/Berlin",
      },
      chronotype: input?.chronotype || prev.chronotype || "bear",
      houseSystemOverride: input?.houseSystemOverride || prev.houseSystemOverride || "P",
      intakeQuestion: String(input?.intakeQuestion ?? prev.intakeQuestion ?? "").trim(),
      tags: tags.length ? tags : ["Erstberatung"],
      relations,
      sessions,
      updatedAt: new Date().toISOString(),
    };
  }

  function buildExportPayload(clients) {
    return {
      schemaVersion: 2,
      app: "Himmelsarchiv",
      exportedAt: new Date().toISOString(),
      clientCount: clients.length,
      clients,
    };
  }

  async function writeVaultFile(handle, clients) {
    const writable = await handle.createWritable();
    const json = JSON.stringify(buildExportPayload(clients), null, 2);
    await writable.write(json);
    await writable.close();
  }

  async function autoSyncToVaultIfReady() {
    syncMeta.lastModifiedAt = new Date().toISOString();
    if (!vaultFileHandle || !supportsFileSync()) {
      syncMeta.unsavedCount = Number(syncMeta.unsavedCount || 0) + 1;
      await persistSyncMeta();
      return { synced: false };
    }

    try {
      const perm = await vaultFileHandle.queryPermission({ mode: "readwrite" });
      vaultPermissionState = perm;
      if (perm !== "granted") {
        syncMeta.unsavedCount = Number(syncMeta.unsavedCount || 0) + 1;
        await persistSyncMeta();
        return { synced: false, needsPermission: true };
      }

      await writeVaultFile(vaultFileHandle, cachedClients);
      vaultLastError = null;
      syncMeta.fileName = vaultFileHandle.name;
      syncMeta.lastSyncedAt = new Date().toISOString();
      syncMeta.unsavedCount = 0;
      await persistSyncMeta();
      return { synced: true };
    } catch (err) {
      vaultLastError = err?.message || "Schreiben in die Archivdatei fehlgeschlagen.";
      syncMeta.unsavedCount = Number(syncMeta.unsavedCount || 0) + 1;
      await persistSyncMeta();
      return { synced: false, error: vaultLastError };
    }
  }

  async function mergeImportedRecords(items) {
    const existingMap = new Map(cachedClients.map((c) => [c.id, c]));
    let imported = 0;
    let updated = 0;

    for (const raw of items) {
      if (!raw || typeof raw !== "object" || !raw.displayName) continue;
      const incomingId = raw.id || null;
      const existing = incomingId ? existingMap.get(incomingId) : null;

      if (!existing) {
        const normalized = normalizeClientRecord(raw, null);
        if (raw.updatedAt) normalized.updatedAt = raw.updatedAt;
        if (raw.createdAt) normalized.createdAt = raw.createdAt;
        await putClientRaw(normalized);
        imported += 1;
      } else {
        const inTime = String(raw.updatedAt || "");
        const exTime = String(existing.updatedAt || "");
        if (inTime > exTime) {
          const normalized = normalizeClientRecord(raw, existing);
          normalized.updatedAt = raw.updatedAt;
          await putClientRaw(normalized);
          updated += 1;
        }
      }
    }

    await listClients();
    return { imported, updated, total: cachedClients.length };
  }

  function parseVaultJsonText(text) {
    const parsed = JSON.parse(text);
    if (Array.isArray(parsed)) return parsed;
    if (parsed && Array.isArray(parsed.clients)) return parsed.clients;
    throw new Error("Ungültiges Archivformat (erwartet JSON mit clients-Liste).");
  }

  async function createVaultFile() {
    if (!supportsFileSync()) {
      throw new Error("Dieser Browser unterstützt keinen direkten Datei-Sync. Bitte nutze JSON-Backup.");
    }
    const handle = await window.showSaveFilePicker({
      suggestedName: "himmelsarchiv-klienten-archiv.json",
      types: [
        {
          description: "Himmelsarchiv Klienten-Archiv (JSON)",
          accept: { "application/json": [".json"] },
        },
      ],
    });
    await listClients();
    await writeVaultFile(handle, cachedClients);
    vaultFileHandle = handle;
    vaultPermissionState = "granted";
    vaultLastError = null;
    syncMeta.fileName = handle.name;
    syncMeta.lastSyncedAt = new Date().toISOString();
    syncMeta.unsavedCount = 0;
    await setMeta(FILE_HANDLE_KEY, handle);
    await persistSyncMeta();
    notifyClientsChanged();
    return { fileName: handle.name, total: cachedClients.length };
  }

  async function openVaultFile() {
    if (!supportsFileSync()) {
      throw new Error("Dieser Browser unterstützt keinen direkten Datei-Sync. Bitte nutze JSON-Import.");
    }
    const [handle] = await window.showOpenFilePicker({
      multiple: false,
      types: [
        {
          description: "Himmelsarchiv Klienten-Archiv (JSON)",
          accept: { "application/json": [".json"] },
        },
      ],
    });
    const perm = await handle.requestPermission({ mode: "readwrite" });
    vaultPermissionState = perm;
    const file = await handle.getFile();
    const text = await file.text();
    const items = text.trim() ? parseVaultJsonText(text) : [];
    const mergeStats = await mergeImportedRecords(items);

    vaultFileHandle = handle;
    vaultLastError = null;
    syncMeta.fileName = handle.name;

    if (perm === "granted") {
      await writeVaultFile(handle, cachedClients);
      syncMeta.lastSyncedAt = new Date().toISOString();
      syncMeta.unsavedCount = 0;
    }

    await setMeta(FILE_HANDLE_KEY, handle);
    await persistSyncMeta();
    notifyClientsChanged();
    return { fileName: handle.name, ...mergeStats };
  }

  async function reconnectVaultFile() {
    if (!vaultFileHandle) {
      return openVaultFile();
    }
    const perm = await vaultFileHandle.requestPermission({ mode: "readwrite" });
    vaultPermissionState = perm;
    if (perm !== "granted") {
      notifyClientsChanged();
      throw new Error("Schreibberechtigung für die Archivdatei wurde nicht erteilt.");
    }

    // Datei einlesen und mit lokalen Änderungen mergen, dann aktuellen Stand zurückschreiben
    try {
      const file = await vaultFileHandle.getFile();
      const text = await file.text();
      if (text.trim()) {
        const items = parseVaultJsonText(text);
        await mergeImportedRecords(items);
      }
    } catch {
      // Falls Datei neu/leer ist, direkt aktuellen Bestand schreiben
    }

    await writeVaultFile(vaultFileHandle, cachedClients);
    vaultLastError = null;
    syncMeta.fileName = vaultFileHandle.name;
    syncMeta.lastSyncedAt = new Date().toISOString();
    syncMeta.unsavedCount = 0;
    await persistSyncMeta();
    notifyClientsChanged();
    return { fileName: vaultFileHandle.name, total: cachedClients.length };
  }

  async function disconnectVaultFile() {
    vaultFileHandle = null;
    vaultPermissionState = "none";
    vaultLastError = null;
    syncMeta.fileName = null;
    await deleteMeta(FILE_HANDLE_KEY);
    await persistSyncMeta();
    notifyClientsChanged();
  }

  async function saveClient(record, { setAsActive = true } = {}) {
    const existing = record?.id ? cachedClients.find((c) => c.id === record.id) : null;
    let normalized = normalizeClientRecord(record, existing);
    normalized.birth = await geocodeBirthLocation(normalized.birth);
    const saved = await putClientRaw(normalized);
    if (setAsActive) activeClientId = saved.id;
    await listClients();
    await autoSyncToVaultIfReady();
    renderClientsList();
    renderClientDetail();
    notifyClientsChanged();
    return saved;
  }

  async function deleteClient(id) {
    await deleteClientRaw(id);
    if (activeClientId === id) activeClientId = null;
    await listClients();
    await autoSyncToVaultIfReady();
    renderClientsList();
    renderClientDetail();
    notifyClientsChanged();
  }

  async function addSessionNote(clientId, { title, notes }) {
    const noteText = String(notes || "").trim();
    if (!noteText) return null;
    const existing = cachedClients.find((c) => c.id === clientId);
    if (!existing) return null;
    const entry = {
      id: `ses_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
      dateIso: new Date().toISOString().slice(0, 10),
      title: String(title || "").trim() || "Beratungssitzung",
      notes: noteText,
    };
    const updated = await saveClient(
      { ...existing, sessions: [...(existing.sessions || []), entry] },
      { setAsActive: activeClientId === clientId }
    );
    return updated;
  }

  async function deleteSessionNote(clientId, noteId) {
    const existing = cachedClients.find((c) => c.id === clientId);
    if (!existing) return null;
    const nextSessions = (existing.sessions || []).filter((s) => s.id !== noteId);
    return saveClient(
      { ...existing, sessions: nextSessions },
      { setAsActive: activeClientId === clientId }
    );
  }

  function findMatchingClient(draft) {
    if (!draft?.birth?.day || !draft?.birth?.month || !draft?.birth?.year) return null;
    const normName = String(draft.displayName || "").trim().toLowerCase();
    return (
      cachedClients.find((c) => {
        const b = c.birth || {};
        const sameDate =
          Number(b.day) === Number(draft.birth.day) &&
          Number(b.month) === Number(draft.birth.month) &&
          Number(b.year) === Number(draft.birth.year);
        if (!sameDate) return false;
        const cName = String(c.displayName || "").trim().toLowerCase();
        if (normName && cName === normName) return true;
        return false;
      }) || null
    );
  }

  function readCurrentFormIntoRecord(existing = null) {
    const day = Number(document.getElementById("day-input")?.value || 0);
    const month = Number(document.getElementById("month-input")?.value || 0);
    const year = Number(document.getElementById("year-input")?.value || 0);
    const unknownTime = Boolean(document.getElementById("birth-time-unknown")?.checked);
    const hourVal = document.getElementById("hour-input")?.value ?? "";
    const minVal = document.getElementById("minute-input")?.value ?? "";
    const rawName = document.getElementById("name-input")?.value.trim() || "";
    const name = rawName || existing?.displayName || "Unbenannte:r Klient:in";

    const rodden =
      document.getElementById("cd-rodden")?.value ||
      existing?.birth?.roddenRating ||
      (unknownTime ? "X" : "A");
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
      relations[0] = {
        name: pName || "Bezugsperson",
        role: "Partner",
        day: pd,
        month: pm,
        year: py,
        hour: 12,
        minute: 0,
      };
    }

    return {
      ...(existing || {}),
      displayName: name,
      birth: {
        day: day || existing?.birth?.day || 0,
        month: month || existing?.birth?.month || 0,
        year: year || existing?.birth?.year || 0,
        hour: unknownTime ? 12 : hourVal !== "" ? Number(hourVal) : (existing?.birth?.hour ?? 12),
        minute: unknownTime ? 0 : minVal !== "" ? Number(minVal) : (existing?.birth?.minute ?? 0),
        birthTimeUnknown: unknownTime,
        roddenRating: unknownTime ? "X" : rodden,
        location: document.getElementById("location-search")?.value.trim() || existing?.birth?.location || "",
        lat: document.getElementById("lat-input")?.value || existing?.birth?.lat || "",
        lon: document.getElementById("lon-input")?.value || existing?.birth?.lon || "",
        tz: document.getElementById("tz-input")?.value.trim() || existing?.birth?.tz || "Europe/Berlin",
      },
      chronotype: document.querySelector('input[name="cc_chronotype"]:checked')?.value || existing?.chronotype || "bear",
      houseSystemOverride:
        document.getElementById("practitioner-house-select")?.value || existing?.houseSystemOverride || "P",
      intakeQuestion: question,
      tags,
      relations,
      sessions: existing?.sessions || [],
    };
  }

  function readCurrentFormDraft() {
    const rawName = document.getElementById("name-input")?.value.trim() || "";
    const day = Number(document.getElementById("day-input")?.value || 0);
    const month = Number(document.getElementById("month-input")?.value || 0);
    const year = Number(document.getElementById("year-input")?.value || 0);
    const hasDate = Boolean(day && month && year);
    const record = readCurrentFormIntoRecord(null);
    const matched = hasDate ? findMatchingClient({ ...record, displayName: rawName || record.displayName }) : null;
    const isPresetPlaceholder =
      (rawName === "Marie Curie" && year === 1867) ||
      (rawName === "Albert Einstein" && year === 1879);

    return {
      record,
      rawName,
      hasDate,
      isMeaningful: hasDate && Boolean(rawName || record.birth.location),
      isPresetPlaceholder,
      matchedClient: matched,
    };
  }

  async function saveCurrentFormAsClient({ updateExisting = true } = {}) {
    const draft = readCurrentFormDraft();
    if (!draft.hasDate) {
      throw new Error("Bitte gib zuerst mindestens ein gültiges Geburtsdatum ein.");
    }
    const existing = updateExisting ? draft.matchedClient || getActiveClient() : null;
    const rec = readCurrentFormIntoRecord(existing);
    return saveClient(rec, { setAsActive: true });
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

    renderClientDetail();
    renderClientsList();
    notifyClientsChanged();

    if (triggerCalc && typeof hooks.onLoadClient === "function") {
      hooks.onLoadClient(client);
    }
  }

  function getActiveClient() {
    return cachedClients.find((c) => c.id === activeClientId) || null;
  }

  function setActiveClient(id) {
    activeClientId = id || null;
    notifyClientsChanged();
  }

  function updateActiveClientPill() {
    const pill = document.getElementById("cd-active-pill");
    if (!pill) return;
    const c = getActiveClient();
    if (c) {
      pill.textContent = `Akte: ${c.displayName}`;
      pill.classList.add("has-client");
    } else {
      pill.textContent = "Klienten-Akte";
      pill.classList.remove("has-client");
    }
  }

  async function exportJsonBackup() {
    const all = await listClients();
    const payload = buildExportPayload(all);
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `himmelsarchiv-klienten-backup-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);

    syncMeta.lastSyncedAt = new Date().toISOString();
    syncMeta.unsavedCount = 0;
    await persistSyncMeta();
    notifyClientsChanged();
    return { count: all.length };
  }

  async function importJsonFile(file) {
    if (!file) return { imported: 0, updated: 0, total: cachedClients.length };
    const text = await file.text();
    const items = parseVaultJsonText(text);
    const stats = await mergeImportedRecords(items);
    await autoSyncToVaultIfReady();
    renderClientsList();
    renderClientDetail();
    notifyClientsChanged();
    return stats;
  }

  /* --------------------------------------------------------------------------
   * Legacy-Modal-Renderer (bleibt als Fallback & für Test-Kompatibilität)
   * -------------------------------------------------------------------------- */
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
      listEl.innerHTML = `<div class="muted" style="padding:0.75rem;font-size:0.85rem;">Noch keine passenden Profile gespeichert.</div>`;
      return;
    }

    listEl.innerHTML = filtered
      .map((c) => {
        const b = c.birth || {};
        const dStr = `${String(b.day || 1).padStart(2, "0")}.${String(b.month || 1).padStart(2, "0")}.${b.year || ""}`;
        const tStr = b.birthTimeUnknown
          ? "Zeit unbek."
          : `${String(b.hour ?? 12).padStart(2, "0")}:${String(b.minute ?? 0).padStart(2, "0")}`;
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
      box.innerHTML = `<p class="muted" style="font-size:0.84rem;">Wähle links ein Klientenprofil aus oder lege eine neue Akte an.</p>`;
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
      await saveClient(updated);
    });

    document.getElementById("cd-delete-btn")?.addEventListener("click", async () => {
      await deleteClient(c.id);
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
        setTimeout(() => {
          e.currentTarget.textContent = "Standesamt-Vorlage kopieren";
        }, 1800);
      } catch {}
    });

    document.getElementById("cd-add-note-btn")?.addEventListener("click", async () => {
      const titleEl = document.getElementById("cd-note-title");
      const bodyEl = document.getElementById("cd-note-body");
      await addSessionNote(c.id, { title: titleEl?.value, notes: bodyEl?.value });
    });
  }

  function toggleDrawer(forceState) {
    if (forceState !== false && typeof hooks.onOpenClientsView === "function") {
      hooks.onOpenClientsView();
      return;
    }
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

  function setHooks(partialHooks = {}) {
    hooks = { ...hooks, ...partialHooks };
  }

  async function restoreVaultState() {
    // Persistenten Browser-Speicher anfordern (schützt gegen automatische Speicherbereinigung)
    try {
      if (navigator.storage?.persist) {
        const already = navigator.storage.persisted ? await navigator.storage.persisted() : false;
        syncMeta.persistentStorage = already || Boolean(await navigator.storage.persist());
      }
    } catch {}

    const savedMeta = await getMeta(SYNC_META_KEY);
    if (savedMeta && typeof savedMeta === "object") {
      syncMeta = { ...syncMeta, ...savedMeta, persistentStorage: syncMeta.persistentStorage };
    }

    if (supportsFileSync()) {
      const savedHandle = await getMeta(FILE_HANDLE_KEY);
      if (savedHandle && typeof savedHandle.queryPermission === "function") {
        vaultFileHandle = savedHandle;
        syncMeta.fileName = savedHandle.name || syncMeta.fileName;
        try {
          vaultPermissionState = await savedHandle.queryPermission({ mode: "readwrite" });
        } catch {
          vaultPermissionState = "prompt";
        }
      }
    }
  }

  function initClientDesk(userHooks = {}) {
    hooks = { ...hooks, ...userHooks };
    document.getElementById("cd-active-pill")?.addEventListener("click", () => {
      if (typeof hooks.onOpenClientsView === "function") {
        hooks.onOpenClientsView();
      } else {
        toggleDrawer();
      }
    });
    document.getElementById("cd-close-btn")?.addEventListener("click", () => toggleDrawer(false));
    document.getElementById("cd-search")?.addEventListener("input", renderClientsList);

    document.getElementById("cd-save-current-btn")?.addEventListener("click", async () => {
      try {
        await saveCurrentFormAsClient({ updateExisting: false });
      } catch {}
    });

    document.getElementById("cd-update-current-btn")?.addEventListener("click", async () => {
      try {
        await saveCurrentFormAsClient({ updateExisting: true });
      } catch {}
    });

    document.getElementById("cd-export-json-btn")?.addEventListener("click", async () => {
      await exportJsonBackup();
    });

    const importInput = document.getElementById("cd-import-file");
    document.getElementById("cd-import-btn")?.addEventListener("click", () => importInput?.click());
    importInput?.addEventListener("change", async () => {
      const file = importInput.files?.[0];
      if (!file) return;
      try {
        await importJsonFile(file);
      } catch {}
      importInput.value = "";
    });

    Promise.all([listClients(), restoreVaultState()])
      .then(() => {
        notifyClientsChanged();
      })
      .catch(() => {});
  }

  async function listDossierDrafts(clientId = null) {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(DOSSIER_STORE, "readonly");
      const store = tx.objectStore(DOSSIER_STORE);
      const req = clientId ? store.index("clientId").getAll(clientId) : store.getAll();
      req.onsuccess = () => {
        const rows = (req.result || []).sort((a, b) =>
          String(b.updatedAt || "").localeCompare(String(a.updatedAt || ""))
        );
        resolve(rows);
      };
      req.onerror = () => reject(req.error);
    });
  }

  async function getDossierDraft(id) {
    if (!id) return null;
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(DOSSIER_STORE, "readonly");
      const req = tx.objectStore(DOSSIER_STORE).get(id);
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => reject(req.error);
    });
  }

  async function saveDossierDraft(doc) {
    if (!doc || !doc.id) throw new Error("Ungültiger Dossier-Entwurf.");
    const db = await openDb();
    const record = {
      ...doc,
      clientId: doc.clientId || null,
      updatedAt: new Date().toISOString(),
    };
    return new Promise((resolve, reject) => {
      const tx = db.transaction(DOSSIER_STORE, "readwrite");
      tx.objectStore(DOSSIER_STORE).put(record);
      tx.oncomplete = () => resolve(record);
      tx.onerror = () => reject(tx.error);
    });
  }

  async function deleteDossierDraft(id) {
    if (!id) return;
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(DOSSIER_STORE, "readwrite");
      tx.objectStore(DOSSIER_STORE).delete(id);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
  }

  return {
    initClientDesk,
    setHooks,
    listClients,
    getCachedClients,
    getActiveClient,
    setActiveClient,
    saveClient,
    deleteClient,
    addSessionNote,
    deleteSessionNote,
    saveCurrentFormAsClient,
    readCurrentFormDraft,
    applyClientToForm,
    exportJsonBackup,
    importJsonFile,
    getVaultStatus,
    supportsFileSync,
    createVaultFile,
    openVaultFile,
    reconnectVaultFile,
    disconnectVaultFile,
    toggleDrawer,
    listDossierDrafts,
    getDossierDraft,
    saveDossierDraft,
    deleteDossierDraft,
  };
})();
