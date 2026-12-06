/* ============================================================================
 * SÄULE 4 (ETAPPE 9A): KÖRPER, RAUM & ENERGIE (Vastu, Ayurveda, TCM, Chakren)
 * ============================================================================ */
window.PortalHolistic = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";

  function esc(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function svgEl(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, String(v));
    }
    return el;
  }

  const VASTU_ZONES = [
    ["NW", "NW · Luft (Mond)"],
    ["N",  "N · Wasser (Merkur)"],
    ["NO", "NO · Äther (Jupiter)"],
    ["W",  "W · Raum (Saturn)"],
    ["C",  "Zentrum (Brahmasthan)"],
    ["O",  "O · Licht (Sonne)"],
    ["SW", "SW · Erde (Schutz)"],
    ["S",  "S · Feuer/Erde (Mars)"],
    ["SO", "SO · Agni (Venus)"],
  ];

  const VASTU_ROOMS = [
    ["leer", "Frei / Flur / Offen"],
    ["eingang", "Haupteingang"],
    ["wohnen", "Wohnzimmer"],
    ["kueche", "Küche / Herd"],
    ["schlafen", "Haupt-Schlafzimmer"],
    ["bad", "Bad / WC"],
    ["arbeiten", "Arbeitszimmer / Praxis"],
    ["kinderzimmer", "Kinder- / Gästezimmer"],
    ["altar", "Meditation / Altar / Wasser"],
  ];

  const AYU_PRAKRITI = [
    { id: "p1", label: "Körperbau", opts: { Vata: "Schmal / leicht", Pitta: "Mittel / athletisch", Kapha: "Kräftig / stabil" } },
    { id: "p2", label: "Haut & Haare", opts: { Vata: "Trocken / fein", Pitta: "Warm / empfindlich", Kapha: "Geschmeidig / voll" } },
    { id: "p3", label: "Appetit", opts: { Vata: "Wechselhaft", Pitta: "Stark / pünktlich", Kapha: "Gemächlich / ruhig" } },
    { id: "p4", label: "Temperatur", opts: { Vata: "Friert leicht", Pitta: "Oft warm", Kapha: "Mag trockene Wärme" } },
    { id: "p5", label: "Schlaf", opts: { Vata: "Leicht / wach", Pitta: "Mittel / intensiv", Kapha: "Tief & lang" } },
    { id: "p6", label: "Lernen", opts: { Vata: "Blitzschnell / vergesslich", Pitta: "Scharf / präzise", Kapha: "Ruhig / dauerhaft" } },
    { id: "p7", label: "Sprache", opts: { Vata: "Lebhaft / schnell", Pitta: "Direkt / klar", Kapha: "Bedacht / ruhig" } },
    { id: "p8", label: "Arbeitsstil", opts: { Vata: "Viele Ideen", Pitta: "Fokussiert & ehrgeizig", Kapha: "Stetig & treu" } },
    { id: "p9", label: "Stress-Reaktion", opts: { Vata: "Nervös / besorgt", Pitta: "Ungeduldig / gereizt", Kapha: "Rückzug / still" } },
    { id: "p10", label: "Beziehung", opts: { Vata: "Spontan / frei", Pitta: "Leidenschaftlich", Kapha: "Beständig / fürsorglich" } },
  ];

  const AYU_VIKRITI = [
    { id: "v1", label: "Energie aktuell", opts: { Vata: "Schwankend / unter Strom", Pitta: "Getrieben / heiß", Kapha: "Schwer / träge" } },
    { id: "v2", label: "Geist aktuell", opts: { Vata: "Zerstreut / Sorgen", Pitta: "Kritisch / ungeduldig", Kapha: "Passiv / zäh" } },
    { id: "v3", label: "Körpergefühl", opts: { Vata: "Trocken / kühl", Pitta: "Hitze / Druck", Kapha: "Schwere / träge" } },
    { id: "v4", label: "Schlaf aktuell", opts: { Vata: "Unruhig / Grübeln", Pitta: "01–03 Uhr hellwach", Kapha: "Schweres Aufwachen" } },
    { id: "v5", label: "Emotion heute", opts: { Vata: "Unsicherheit", Pitta: "Ärger / Druck", Kapha: "Festhalten" } },
  ];

  const CHAKRA_SLIDERS = [
    { key: "muladhara", label: "1. Wurzel (Muladhara)" },
    { key: "svadhisthana", label: "2. Sakral (Svadhisthana)" },
    { key: "manipura", label: "3. Solarplexus (Manipura)" },
    { key: "anahata", label: "4. Herz (Anahata)" },
    { key: "vishuddha", label: "5. Hals (Vishuddha)" },
    { key: "ajna", label: "6. Stirn (Ajna)" },
    { key: "sahasrara", label: "7. Krone (Sahasrara)" },
  ];

  let controlsInitialized = false;

  function applyVastuPreset(rooms, deg) {
    const degEl = document.getElementById("va-entrance-deg");
    if (degEl) degEl.value = String(deg);
    VASTU_ZONES.forEach(([z]) => {
      const sel = document.getElementById(`va-zone-${z}`);
      if (sel) sel.value = rooms[z] || "leer";
    });
  }

  function applyAyurvedaPreset(pMap, vMap) {
    AYU_PRAKRITI.forEach((q) => {
      const val = pMap[q.id] || "Vata";
      const inp = document.querySelector(`input[name="ay_${q.id}"][value="${val}"]`);
      if (inp) inp.checked = true;
    });
    AYU_VIKRITI.forEach((q) => {
      const val = vMap[q.id] || "Pitta";
      const inp = document.querySelector(`input[name="ay_${q.id}"][value="${val}"]`);
      if (inp) inp.checked = true;
    });
  }

  function initHolisticControls() {
    if (controlsInitialized) return;
    controlsInitialized = true;

    // 1. Vastu 3x3 UI aufbauen
    const vaGrid = document.getElementById("va-input-grid");
    if (vaGrid) {
      const roomOpts = VASTU_ROOMS.map(([val, lbl]) => `<option value="${val}">${esc(lbl)}</option>`).join("");
      vaGrid.innerHTML = VASTU_ZONES.map(
        ([z, lbl]) => `
        <div class="va-cell-input">
          <label for="va-zone-${z}">${esc(lbl)}</label>
          <select id="va-zone-${z}" class="compact-input">${roomOpts}</select>
        </div>`
      ).join("");
      applyVastuPreset({ NW: "bad", N: "arbeiten", NO: "altar", W: "kinderzimmer", C: "leer", O: "wohnen", SW: "schlafen", S: "wohnen", SO: "kueche" }, 45);
    }

    document.getElementById("va-demo-harmony")?.addEventListener("click", () => {
      applyVastuPreset({ NW: "bad", N: "arbeiten", NO: "altar", W: "kinderzimmer", C: "leer", O: "wohnen", SW: "schlafen", S: "wohnen", SO: "kueche" }, 45);
    });
    document.getElementById("va-demo-conflict")?.addEventListener("click", () => {
      applyVastuPreset({ NW: "wohnen", N: "kueche", NO: "bad", W: "arbeiten", C: "bad", O: "kinderzimmer", SW: "eingang", S: "altar", SO: "schlafen" }, 225);
    });

    // 2. Ayurveda 15-Fragen UI aufbauen
    const buildQGroup = (mountId, qs, defMap) => {
      const el = document.getElementById(mountId);
      if (!el) return;
      el.innerHTML = qs
        .map(
          (q) => `
          <div class="ayu-q-row">
            <span class="ayu-q-lbl">${esc(q.label)}</span>
            <div class="radio-group">
              ${["Vata", "Pitta", "Kapha"]
                .map(
                  (d) => `
                  <label class="radio-chip" title="${esc(q.opts[d])}">
                    <input type="radio" name="ay_${q.id}" value="${d}" ${defMap[q.id] === d ? "checked" : ""} />
                    <span>${d}: ${esc(q.opts[d])}</span>
                  </label>`
                )
                .join("")}
            </div>
          </div>`
        )
        .join("");
    };
    const pStress = { p1: "Vata", p2: "Vata", p3: "Vata", p4: "Vata", p5: "Vata", p6: "Vata", p7: "Pitta", p8: "Pitta", p9: "Vata", p10: "Vata" };
    const vStress = { v1: "Pitta", v2: "Pitta", v3: "Pitta", v4: "Pitta", v5: "Vata" };
    buildQGroup("ay-prakriti-list", AYU_PRAKRITI, pStress);
    buildQGroup("ay-vikriti-list", AYU_VIKRITI, vStress);

    const now = new Date();
    const ayHr = document.getElementById("ay-hour");
    const ayMo = document.getElementById("ay-month");
    if (ayHr && !ayHr.value) ayHr.value = String(now.getHours());
    if (ayMo && !ayMo.value) ayMo.value = String(now.getMonth() + 1);

    document.getElementById("ay-demo-vp")?.addEventListener("click", () => applyAyurvedaPreset(pStress, vStress));
    document.getElementById("ay-demo-kapha")?.addEventListener("click", () =>
      applyAyurvedaPreset(
        { p1: "Kapha", p2: "Kapha", p3: "Kapha", p4: "Kapha", p5: "Kapha", p6: "Kapha", p7: "Kapha", p8: "Kapha", p9: "Kapha", p10: "Kapha" },
        { v1: "Kapha", v2: "Kapha", v3: "Kapha", v4: "Kapha", v5: "Vata" }
      )
    );

    // 3. TCM-Organuhr Uhrzeit & "Jetzt"-Button
    const pad = (n) => String(n).padStart(2, "0");
    const tcmTime = document.getElementById("tcm-target-time");
    if (tcmTime && !tcmTime.value) tcmTime.value = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
    document.getElementById("tcm-now-btn")?.addEventListener("click", () => {
      const d = new Date();
      if (tcmTime) tcmTime.value = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
    });

    // 4. Chakra 7 Check-in Regler
    const chkWrap = document.getElementById("chk-sliders-grid");
    if (chkWrap) {
      chkWrap.innerHTML = CHAKRA_SLIDERS.map(
        (c) => `
        <div class="chk-slider-item">
          <div style="display:flex;justify-content:space-between;font-size:0.78rem;">
            <label for="chk-rng-${c.key}">${esc(c.label)}</label>
            <strong id="chk-val-${c.key}">3</strong>
          </div>
          <input id="chk-rng-${c.key}" type="range" min="1" max="5" step="1" value="3" />
        </div>`
      ).join("");
      CHAKRA_SLIDERS.forEach((c) => {
        document.getElementById(`chk-rng-${c.key}`)?.addEventListener("input", (ev) => {
          const out = document.getElementById(`chk-val-${c.key}`);
          if (out) out.textContent = ev.target.value;
        });
      });
    }
    const chkToggle = document.getElementById("chk-use-checkin");
    chkToggle?.addEventListener("change", () => {
      chkWrap?.classList.toggle("hidden", !chkToggle.checked);
    });
    document.getElementById("chk-demo-btn")?.addEventListener("click", () => {
      if (chkToggle) {
        chkToggle.checked = true;
        chkWrap?.classList.remove("hidden");
      }
      const preset = { muladhara: 2, svadhisthana: 3, manipura: 4, anahata: 5, vishuddha: 3, ajna: 4, sahasrara: 2 };
      Object.entries(preset).forEach(([k, v]) => {
        const el = document.getElementById(`chk-rng-${k}`);
        const out = document.getElementById(`chk-val-${k}`);
        if (el) el.value = String(v);
        if (out) out.textContent = String(v);
      });
    });

    // 5. Enneagramm 18 Aussagen & Direktwahl/Demo
    const ennWrap = document.getElementById("enn-questions-wrap");
    if (ennWrap) {
      ennWrap.innerHTML = ENN_QUESTIONS.map(
        (q) => `
        <div class="ayu-q-row">
          <div class="ayu-q-label">${esc(q.text)}</div>
          <div class="ayu-q-opts">
            ${[1, 2, 3, 4, 5]
              .map(
                (v) =>
                  `<label class="check-chip"><input type="radio" name="enn_${q.id}" value="${v}" ${v === 3 ? "checked" : ""} /> ${v}</label>`
              )
              .join("")}
          </div>
        </div>`
      ).join("");
    }
    const updateEnnUi = () => {
      const m = document.querySelector('input[name="enn_mode"]:checked')?.value || "questionnaire";
      const det = document.getElementById("enn-questions-details");
      const dirSel = document.getElementById("enn-direct-type");
      if (det) det.open = m === "questionnaire";
      if (dirSel) dirSel.disabled = m !== "direct";
    };
    document.querySelectorAll('input[name="enn_mode"]').forEach((r) => r.addEventListener("change", updateEnnUi));
    updateEnnUi();
    document.getElementById("enn-demo-btn")?.addEventListener("click", () => {
      const qRadio = document.querySelector('input[name="enn_mode"][value="questionnaire"]');
      if (qRadio) qRadio.checked = true;
      updateEnnUi();
      // Typ 4w5 Demo (q7/q8=5, q9/q10=4, übrige=2)
      ENN_QUESTIONS.forEach((q) => {
        const val = q.t === 4 ? 5 : q.t === 5 ? 4 : q.t === 1 ? 3 : 2;
        const inp = document.querySelector(`input[name="enn_${q.id}"][value="${val}"]`);
        if (inp) inp.checked = true;
      });
      const inst = document.getElementById("enn-instinct");
      if (inst) inst.value = "SX";
    });

    // 6. Archetypen & Heldenreise 12-Stationen-Check-in & Zieldatum
    const arcDateEl = document.getElementById("arc-target-date");
    if (arcDateEl && !arcDateEl.value) arcDateEl.value = new Date().toISOString().slice(0, 10);
    const arcWrap = document.getElementById("arc-sliders-grid");
    if (arcWrap) {
      arcWrap.innerHTML = ARC_STATIONS.map(
        (s) => `
        <div class="chk-slider-item">
          <div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:0.2rem;">
            <strong>${s.step}. ${esc(s.name)}</strong>
            <span id="arc-val-${s.key}" class="muted">3</span>
          </div>
          <input id="arc-rng-${s.key}" type="range" min="1" max="5" step="1" value="3" />
        </div>`
      ).join("");
      ARC_STATIONS.forEach((s) => {
        document.getElementById(`arc-rng-${s.key}`)?.addEventListener("input", (e) => {
          const out = document.getElementById(`arc-val-${s.key}`);
          if (out) out.textContent = e.target.value;
        });
      });
    }
    const arcToggle = document.getElementById("arc-use-checkin");
    arcToggle?.addEventListener("change", () => {
      arcWrap?.classList.toggle("hidden", !arcToggle.checked);
    });
    document.getElementById("arc-demo-btn")?.addEventListener("click", () => {
      if (arcToggle) {
        arcToggle.checked = true;
        arcWrap?.classList.remove("hidden");
      }
      const preset = { s1: 2, s2: 3, s3: 2, s4: 3, s5: 5, s6: 4, s7: 3, s8: 2, s9: 2, s10: 2, s11: 2, s12: 2 };
      Object.entries(preset).forEach(([k, v]) => {
        const el = document.getElementById(`arc-rng-${k}`);
        const out = document.getElementById(`arc-val-${k}`);
        if (el) el.value = String(v);
        if (out) out.textContent = String(v);
      });
    });
  }

  const ENN_QUESTIONS = [
    { id: "q1", t: 1, text: "1 · Innerer Qualitätsanspruch & Blick dafür, was noch stimmiger geht." },
    { id: "q2", t: 1, text: "1 · Klare Prinzipien und Verlässlichkeit geben mir festen Halt." },
    { id: "q3", t: 2, text: "2 · Ich spüre schnell, was andere Menschen gerade brauchen." },
    { id: "q4", t: 2, text: "2 · Anderen zu helfen fällt mir leichter als selbst um Hilfe zu bitten." },
    { id: "q5", t: 3, text: "3 · Klare Ziele erreichen und sichtbar wirksam sein motiviert mich stark." },
    { id: "q6", t: 3, text: "3 · Ich spüre intuitiv, was in einer Situation Kompetenz & Erfolg zeigt." },
    { id: "q7", t: 4, text: "4 · Emotionale Tiefe, Ästhetik und Echtheit sind mir wichtiger als Smalltalk." },
    { id: "q8", t: 4, text: "4 · Ich fühle mich oft eigenwillig tiefgründig und suche echtes Verstandensein." },
    { id: "q9", t: 5, text: "5 · Ich durchdringe ein Thema erst gründlich im Stillen, bevor ich handle." },
    { id: "q10", t: 5, text: "5 · Nach sozialen Phasen brauche ich spürbar Rückzug zum Auftanken." },
    { id: "q11", t: 6, text: "6 · Ich denke vorausschauend mögliche Risiken mit, um vorbereitet zu sein." },
    { id: "q12", t: 6, text: "6 · Einmal geschenktes Vertrauen bedeutet mir tiefe Verlässlichkeit & Loyalität." },
    { id: "q13", t: 7, text: "7 · Neue Möglichkeiten und Pläne beflügeln mich; Einengung bremst mich." },
    { id: "q14", t: 7, text: "7 · Auch in schwierigen Lagen suche ich schnell den Ausweg und Lichtblick." },
    { id: "q15", t: 8, text: "8 · Ich spreche Dinge direkt aus und übernehme in Krisen klar das Steuer." },
    { id: "q16", t: 8, text: "8 · Bei Ungerechtigkeit springt sofort meine Schutz- und Kraftenergie an." },
    { id: "q17", t: 9, text: "9 · Ich sehe fast immer mehrere Perspektiven und spüre sofort Disharmonie." },
    { id: "q18", t: 9, text: "9 · Für den Frieden stelle ich eigene Prioritäten manchmal länger zurück." },
  ];

  const ARC_STATIONS = [
    { step: 1, key: "s1", name: "Gewohnte Welt" },
    { step: 2, key: "s2", name: "Ruf des Abenteuers" },
    { step: 3, key: "s3", name: "Weigerung vor dem Ruf" },
    { step: 4, key: "s4", name: "Begegnung mit dem Mentor" },
    { step: 5, key: "s5", name: "Erste Schwelle" },
    { step: 6, key: "s6", name: "Prüfungen & Verbündete" },
    { step: 7, key: "s7", name: "Tiefste Höhle" },
    { step: 8, key: "s8", name: "Entscheidende Prüfung" },
    { step: 9, key: "s9", name: "Belohnung / Schwert" },
    { step: 10, key: "s10", name: "Der Rückweg" },
    { step: 11, key: "s11", name: "Auferstehung" },
    { step: 12, key: "s12", name: "Rückkehr mit Elixier" },
  ];

  function getVastuPayload() {
    const rooms = {};
    VASTU_ZONES.forEach(([z]) => {
      rooms[z] = document.getElementById(`va-zone-${z}`)?.value || "leer";
    });
    return {
      entrance_deg: Number(document.getElementById("va-entrance-deg")?.value || 45),
      rooms_by_zone: rooms,
    };
  }

  function getAyurvedaPayload() {
    const p = {};
    const v = {};
    AYU_PRAKRITI.forEach((q) => {
      p[q.id] = document.querySelector(`input[name="ay_${q.id}"]:checked`)?.value || "Vata";
    });
    AYU_VIKRITI.forEach((q) => {
      v[q.id] = document.querySelector(`input[name="ay_${q.id}"]:checked`)?.value || "Pitta";
    });
    return {
      prakriti_answers: p,
      vikriti_answers: v,
      local_hour: Number(document.getElementById("ay-hour")?.value ?? new Date().getHours()),
      month: Number(document.getElementById("ay-month")?.value ?? (new Date().getMonth() + 1)),
    };
  }

  function getTcmClockPayload(birthData) {
    const tStr = document.getElementById("tcm-target-time")?.value || "";
    let h = null, m = null;
    if (tStr.includes(":")) {
      const pts = tStr.split(":").map(Number);
      h = pts[0]; m = pts[1];
    }
    const useBazi = Boolean(document.getElementById("tcm-use-bazi")?.checked);
    const body = { hour: h, minute: m };
    if (useBazi && birthData.day && birthData.month && birthData.year) {
      body.day = Number(birthData.day);
      body.month = Number(birthData.month);
      body.year = Number(birthData.year);
      body.birth_hour = birthData.hour === "" ? 12 : Number(birthData.hour);
      body.birth_minute = birthData.minute === "" ? 0 : Number(birthData.minute);
      body.longitude = Number(birthData.lon || 13.405);
      body.timezone = birthData.tz || "Europe/Berlin";
    }
    return body;
  }

  function getChakrasPayload(birthData) {
    const useRadix = Boolean(document.getElementById("chk-use-radix")?.checked);
    const useCheckin = Boolean(document.getElementById("chk-use-checkin")?.checked);
    let checkin = null;
    if (useCheckin) {
      checkin = {};
      CHAKRA_SLIDERS.forEach((c) => {
        checkin[c.key] = Number(document.getElementById(`chk-rng-${c.key}`)?.value || 3);
      });
    }
    return {
      use_radix: useRadix,
      checkin_scores: checkin,
      house_system: "P",
      day: birthData.day ? Number(birthData.day) : null,
      month: birthData.month ? Number(birthData.month) : null,
      year: birthData.year ? Number(birthData.year) : null,
      hour: birthData.hour !== "" ? Number(birthData.hour) : null,
      minute: birthData.minute !== "" ? Number(birthData.minute) : null,
      latitude: birthData.lat ? Number(birthData.lat) : null,
      longitude: birthData.lon ? Number(birthData.lon) : null,
      timezone: birthData.tz || "Europe/Berlin",
    };
  }

  /* ============================================================================
   * 1. RENDER: VASTU SHASTRA (+ 3×3 VASTU PURUSHA MANDALA SVG)
   * ============================================================================ */
  function drawVastuMandalaSvg(va) {
    const svg = document.getElementById("va-mandala-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const gridOrder = [
      ["NW", 0, 0], ["N", 1, 0], ["NO", 2, 0],
      ["W", 0, 1],  ["C", 1, 1], ["O", 2, 1],
      ["SW", 0, 2], ["S", 1, 2], ["SO", 2, 2],
    ];
    const byZone = Object.fromEntries((va.zone_audit || []).map((z) => [z.zone, z]));
    const pad = 40, size = 140;

    // Außenkompass-Beschriftung
    const lblN = svgEl("text", { x: 250, y: 24, "text-anchor": "middle", "font-size": "12", "font-weight": "700", fill: "#e8cc92" });
    lblN.textContent = "NORDEN (Kubera · Wasser)";
    svg.appendChild(lblN);
    const lblS = svgEl("text", { x: 250, y: 484, "text-anchor": "middle", "font-size": "11", fill: "#a89f91" });
    lblS.textContent = "SÜDEN (Yama · Erde/Feuer)";
    svg.appendChild(lblS);

    gridOrder.forEach(([zCode, col, row]) => {
      const z = byZone[zCode];
      if (!z) return;
      const x = pad + col * size;
      const y = pad + row * size;
      const stroke = z.status === "optimal" ? "#79a885" : z.status === "konflikt" ? "#e07868" : "#d4b272";
      const fill = z.status === "optimal" ? "rgba(110,168,132,0.14)" : z.status === "konflikt" ? "rgba(217,107,92,0.16)" : "rgba(212, 178, 114,0.08)";

      svg.appendChild(svgEl("rect", { x: x + 3, y: y + 3, width: size - 6, height: size - 6, rx: 10, fill, stroke, "stroke-width": z.is_compass_entrance ? 3 : 1.6 }));

      const tz = svgEl("text", { x: x + 14, y: y + 24, "font-size": "13", "font-weight": "700", fill: z.color });
      tz.textContent = zCode === "C" ? "Zentrum" : zCode;
      svg.appendChild(tz);

      if (z.is_compass_entrance) {
        const te = svgEl("text", { x: x + size - 14, y: y + 24, "text-anchor": "end", "font-size": "10", "font-weight": "700", fill: "#e8cc92" });
        te.textContent = "🚪 Eingang";
        svg.appendChild(te);
      }

      const tr = svgEl("text", { x: x + size / 2, y: y + 66, "text-anchor": "middle", "font-size": "12", "font-weight": "600", fill: "#f4efe6" });
      tr.textContent = z.room_label.slice(0, 18);
      svg.appendChild(tr);

      const tEl = svgEl("text", { x: x + size / 2, y: y + 88, "text-anchor": "middle", "font-size": "10", fill: "#cfc7b8" });
      tEl.textContent = `${z.element} · ${z.planet}`;
      svg.appendChild(tEl);

      const tSt = svgEl("text", { x: x + size / 2, y: y + 112, "text-anchor": "middle", "font-size": "10", "font-weight": "600", fill: stroke });
      tSt.textContent = z.status === "optimal" ? "✓ Optimal" : z.status === "konflikt" ? "⚠ Konflikt" : "• Neutral";
      svg.appendChild(tSt);
    });
  }

  function renderVastu(payload) {
    const va = payload.vastu;
    document.getElementById("va-heading").textContent = `Vastu Shastra · Harmonie ${va.harmony_score}/100`;
    document.getElementById("va-subheading").textContent = `Eingangs-Kompass: ${va.entrance_zone} (${va.entrance_deg}°) · Bewertung: ${va.rating}`;

    document.getElementById("va-pills").innerHTML = [
      `Score ${va.harmony_score}/100`,
      `Eingang: ${va.entrance_zone} (${va.entrance_deg}°)`,
      `${va.conflicts.length} Konflikte`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("va-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Harmonie-Score</h3><span class="pillar-badge">${va.harmony_score}/100</span></div>
        <div class="pillar-pos">${esc(va.rating)}</div>
        <p>${esc(va.disclaimer)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Raum-Stärken</h3><span class="pillar-badge">${va.strengths.length}</span></div>
        <div class="pillar-pos">Harmonische Zonen</div>
        <p>${esc(va.strengths.slice(0, 3).join(" · ") || "Ausgeglichene Basis.")}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Ausgleichs-Fokus</h3><span class="pillar-badge">${va.conflicts.length}</span></div>
        <div class="pillar-pos">${va.conflicts.length ? esc(va.conflicts[0].zone_label) : "Keine Blockaden"}</div>
        <p>${va.conflicts.length ? esc(va.conflicts[0].remedy) : "Alle Zonen stehen stimmig im Panchabhuta-Fluss."}</p>
      </div>
    `;

    drawVastuMandalaSvg(va);

    const confHtml = va.conflicts.length
      ? va.conflicts
          .map(
            (c) => `
            <div class="profi-row-card" style="border-left:3px solid var(--status-danger);">
              <div>
                <strong>⚠ ${esc(c.zone_label)} · ${esc(c.room)}</strong>
                <div class="profi-row-sub">${esc(c.issue)}</div>
                <div class="profi-row-sub" style="color:var(--teal);"><strong>Remedy:</strong> ${esc(c.remedy)}</div>
              </div>
              <span class="profi-chip spannend">${esc(c.severity)}</span>
            </div>`
          )
          .join("")
      : `<div class="profi-row-card" style="border-left:3px solid var(--status-success);"><div><strong>Keine Element-Konflikte erkannt</strong><div class="profi-row-sub">Dein Grundriss liegt im harmonischen Vastu-Fluss.</div></div></div>`;

    const zoneRows = va.zone_audit
      .map(
        (z) => `
        <div class="profi-row-card">
          <div><strong>${esc(z.label)}</strong> · ${esc(z.room_label)}<div class="profi-row-sub">${esc(z.quality)}</div></div>
          <span class="profi-chip ${z.status === "optimal" ? "harmonisch" : z.status === "konflikt" ? "spannend" : ""}">${esc(z.status)}</span>
        </div>`
      )
      .join("");

    document.getElementById("va-audit-list").innerHTML = confHtml + zoneRows;
  }

  /* ============================================================================
   * 2. RENDER: AYURVEDA (+ DOSHA-DREIECK SVG)
   * ============================================================================ */
  function drawDoshaTriangleSvg(ay) {
    const svg = document.getElementById("ay-triangle-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const V = { x: 230, y: 55 };
    const P = { x: 395, y: 335 };
    const K = { x: 65, y: 335 };

    svg.appendChild(svgEl("polygon", {
      points: `${V.x},${V.y} ${P.x},${P.y} ${K.x},${K.y}`,
      fill: "rgba(212, 178, 114,0.06)", stroke: "#d4b272", "stroke-width": 2,
    }));

    const lbls = [
      [V.x, V.y - 16, `Vata (${ay.prakriti.percentages.Vata}%)`, "#7eb4d9"],
      [P.x, P.y + 24, `Pitta (${ay.prakriti.percentages.Pitta}%)`, "#e07868"],
      [K.x, K.y + 24, `Kapha (${ay.prakriti.percentages.Kapha}%)`, "#79a885"],
    ];
    lbls.forEach(([x, y, txt, col]) => {
      const t = svgEl("text", { x, y, "text-anchor": "middle", "font-size": "13", "font-weight": "700", fill: col });
      t.textContent = txt;
      svg.appendChild(t);
    });

    const bary = (pcts) => {
      const v = (pcts.Vata || 33.3) / 100, p = (pcts.Pitta || 33.3) / 100, k = (pcts.Kapha || 33.3) / 100;
      const sum = v + p + k || 1;
      return {
        x: (v * V.x + p * P.x + k * K.x) / sum,
        y: (v * V.y + p * P.y + k * K.y) / sum,
      };
    };
    const pPt = bary(ay.prakriti.percentages);
    const vPt = bary(ay.vikriti.percentages);

    svg.appendChild(svgEl("line", { x1: pPt.x, y1: pPt.y, x2: vPt.x, y2: vPt.y, stroke: "#f4efe6", "stroke-width": 1.6, "stroke-dasharray": "4 3" }));
    svg.appendChild(svgEl("circle", { cx: pPt.x, cy: pPt.y, r: 9, fill: "#e8cc92", stroke: "#14110e", "stroke-width": 2 }));
    svg.appendChild(svgEl("circle", { cx: vPt.x, cy: vPt.y, r: 8, fill: "#e07868", stroke: "#f4efe6", "stroke-width": 2 }));

    const leg1 = svgEl("text", { x: 230, y: 382, "text-anchor": "middle", "font-size": "11", fill: "#cfc7b8" });
    leg1.textContent = "● Gold = Prakriti (Ur-Konstitution)   ● Rot = Vikriti (Momentzustand)";
    svg.appendChild(leg1);
  }

  function renderAyurveda(payload) {
    const ay = payload.ayurveda;
    const pr = ay.prakriti;
    const vk = ay.vikriti;
    const meta = ay.doshas_meta[ay.focus_dosha];

    document.getElementById("ay-heading").textContent = `Ayurveda · ${pr.type}`;
    document.getElementById("ay-subheading").textContent = `Vikriti: ${vk.type} · Fokus-Ausgleich: ${ay.focus_dosha} · Dosha-Uhr (${ay.clock_hour}:00 Uhr): ${ay.current_dosha_clock.label}`;
    document.getElementById("ay-disclaimer").textContent = ay.disclaimer;

    document.getElementById("ay-pills").innerHTML = [
      `Prakriti: ${pr.type}`,
      `Vikriti: ${vk.type}`,
      `Fokus: ${ay.focus_dosha}`,
      ay.current_dosha_clock.dosha,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("ay-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Prakriti (Ur-Natur)</h3><span class="pillar-badge">${esc(pr.type)}</span></div>
        <div class="pillar-pos">V ${pr.percentages.Vata}% · P ${pr.percentages.Pitta}% · K ${pr.percentages.Kapha}%</div>
        <p>${esc(ay.doshas_meta[pr.type.split("-")[0].split(" ")[0]]?.strengths || meta.strengths)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Vikriti &amp; Ausgleich</h3><span class="pillar-badge">${esc(ay.focus_dosha)}</span></div>
        <div class="pillar-pos">V ${vk.delta.Vata >= 0 ? "+" : ""}${vk.delta.Vata}% · P ${vk.delta.Pitta >= 0 ? "+" : ""}${vk.delta.Pitta}% · K ${vk.delta.Kapha >= 0 ? "+" : ""}${vk.delta.Kapha}%</div>
        <p>${esc(meta.balance_tips)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Dosha-Uhr &amp; Saison</h3><span class="pillar-badge">${esc(ay.current_dosha_clock.dosha)}</span></div>
        <div class="pillar-pos">${esc(ay.current_dosha_clock.label)}</div>
        <p>${esc(ay.current_dosha_clock.tip)} · ${esc(ay.season.season)}</p>
      </div>
    `;

    drawDoshaTriangleSvg(ay);

    document.getElementById("ay-details-list").innerHTML =
      ["Vata", "Pitta", "Kapha"]
        .map((d) => {
          const dm = ay.doshas_meta[d];
          return `
            <div class="profi-row-card" style="border-left:3px solid ${esc(dm.color)};flex-direction:column;align-items:stretch;">
              <div style="display:flex;justify-content:space-between;">
                <strong>${d} (${esc(dm.elements)})</strong>
                <span class="profi-chip">Prakriti ${pr.percentages[d]}% / Vikriti ${vk.percentages[d]}%</span>
              </div>
              <div class="resonance-track"><div class="resonance-fill" style="width:${vk.percentages[d]}%;background:${esc(dm.color)};"></div></div>
              <div class="profi-row-sub">${esc(dm.balance_tips)}</div>
            </div>`;
        })
        .join("") +
      ay.daily_clock
        .map(
          (sl) => `
          <div class="profi-row-card" style="${sl.label === ay.current_dosha_clock.label ? "border-color:rgba(215,182,118,0.65);background:rgba(212, 178, 114,0.08);" : ""}">
            <div><strong>${esc(sl.label)}</strong><div class="profi-row-sub">${esc(sl.tip)}</div></div>
            <span class="profi-chip">${esc(sl.dosha)}</span>
          </div>`
        )
        .join("");
  }

  /* ============================================================================
   * 3. RENDER: TCM-ORGANUHR (+ 24H-MERIDIAN-ZIFFERBLATT SVG)
   * ============================================================================ */
  function drawTcmClockSvg(tcm) {
    const svg = document.getElementById("tcm-clock-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 270, cy = 270, rOut = 230, rIn = 112;
    const actIdx = tcm.active_index;
    const oppIdx = (actIdx + 6) % 12;

    svg.appendChild(svgEl("circle", { cx, cy, r: rOut + 12, fill: "#14110e", stroke: "#5c4d32", "stroke-width": 1.4 }));

    (tcm.meridians || []).forEach((m, i) => {
      // 0 = Lunge (03-05 Uhr). 12 Uhr = oben (-90°), 15° pro Stunde -> Meridian i startet bei start_hour * 15 - 90
      const a1 = ((m.start_hour * 15 - 90) * Math.PI) / 180;
      const a2 = (((m.start_hour + 2) * 15 - 90) * Math.PI) / 180;
      const aMid = (((m.start_hour + 1) * 15 - 90) * Math.PI) / 180;

      const x1 = cx + rIn * Math.cos(a1), y1 = cy + rIn * Math.sin(a1);
      const x2 = cx + rOut * Math.cos(a1), y2 = cy + rOut * Math.sin(a1);
      const x3 = cx + rOut * Math.cos(a2), y3 = cy + rOut * Math.sin(a2);
      const x4 = cx + rIn * Math.cos(a2), y4 = cy + rIn * Math.sin(a2);

      const elColor = tcm.elements_meta[m.element]?.color || "#d4b272";
      const isAct = i === actIdx;
      const isOpp = i === oppIdx;
      const fill = isAct ? "rgba(232, 204, 146,0.38)" : isOpp ? "rgba(93,132,166,0.28)" : "rgba(255,255,255,0.025)";

      svg.appendChild(svgEl("path", {
        d: `M${x1.toFixed(1)},${y1.toFixed(1)} L${x2.toFixed(1)},${y2.toFixed(1)} A${rOut},${rOut} 0 0,1 ${x3.toFixed(1)},${y3.toFixed(1)} L${x4.toFixed(1)},${y4.toFixed(1)} A${rIn},${rIn} 0 0,0 ${x1.toFixed(1)},${y1.toFixed(1)} Z`,
        fill, stroke: isAct ? "#e8cc92" : elColor, "stroke-width": isAct ? 2.4 : 0.9,
      }));

      const lx = cx + ((rIn + rOut) / 2) * Math.cos(aMid);
      const ly = cy + ((rIn + rOut) / 2) * Math.sin(aMid);
      const tOrg = svgEl("text", { x: lx, y: ly + 2, "text-anchor": "middle", "font-size": isAct ? "11.5" : "10", "font-weight": isAct ? "700" : "500", fill: isAct ? "#f4efe6" : elColor });
      tOrg.textContent = m.organ.split(" ")[0];
      svg.appendChild(tOrg);

      const tHr = svgEl("text", { x: lx, y: ly + 15, "text-anchor": "middle", "font-size": "8.5", fill: "#a89f91" });
      tHr.textContent = `${String(m.start_hour).padStart(2, "0")}-${String(m.end_hour).padStart(2, "0")}`;
      svg.appendChild(tHr);
    });

    // Uhrzeiger für exakte Uhrzeit
    const hourFloat = tcm.hour + tcm.minute / 60;
    const handRad = ((hourFloat * 15 - 90) * Math.PI) / 180;
    svg.appendChild(svgEl("line", {
      x1: cx, y1: cy, x2: cx + (rOut - 18) * Math.cos(handRad), y2: cy + (rOut - 18) * Math.sin(handRad),
      stroke: "#e8cc92", "stroke-width": 2.2, "stroke-linecap": "round",
    }));

    svg.appendChild(svgEl("circle", { cx, cy, r: rIn - 6, fill: "#1a1713", stroke: "#d4b272", "stroke-width": 1.4 }));
    const tc1 = svgEl("text", { x: cx, y: cy - 10, "text-anchor": "middle", "font-size": "16", "font-weight": "700", fill: "#e8cc92" });
    tc1.textContent = tcm.active_meridian.organ;
    svg.appendChild(tc1);
    const tc2 = svgEl("text", { x: cx, y: cy + 12, "text-anchor": "middle", "font-size": "11.5", fill: "#f4efe6" });
    tc2.textContent = `${tcm.time_formatted} · ${tcm.active_meridian.element}`;
    svg.appendChild(tc2);
    const tc3 = svgEl("text", { x: cx, y: cy + 30, "text-anchor": "middle", "font-size": "9.5", fill: "#8aa8c7" });
    tc3.textContent = `Ruhepol: ${tcm.opposite_meridian.organ}`;
    svg.appendChild(tc3);
  }

  function renderTcmClock(payload) {
    const tcm = payload.tcm_clock;
    const act = tcm.active_meridian;
    const opp = tcm.opposite_meridian;
    const bz = tcm.bazi_bridge;

    document.getElementById("tcm-heading").textContent = `TCM-Organuhr (${tcm.time_formatted}): ${act.organ}`;
    document.getElementById("tcm-subheading").textContent = `Maximalzeit ${act.window} · Wandlungsphase ${act.element} (${act.yin_yang}) · Partner-Meridian: ${act.partner}`;
    document.getElementById("tcm-disclaimer").textContent = tcm.disclaimer;

    document.getElementById("tcm-pills").innerHTML = [
      `Hoch: ${act.organ} (${act.window})`,
      `Element: ${act.element}`,
      `Tief: ${opp.organ}`,
      bz ? `BaZi: ${bz.day_master_element}` : "BaZi optional",
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("tcm-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Aktiver Meridian</h3><span class="pillar-badge">${esc(act.window)}</span></div>
        <div class="pillar-pos">${esc(act.organ)} (${esc(act.element)} · ${esc(act.yin_yang)})</div>
        <p>${esc(act.focus)} <br/><small class="muted">${esc(act.tip)}</small></p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>12h-Minimalphase</h3><span class="pillar-badge">${esc(opp.window)}</span></div>
        <div class="pillar-pos">${esc(opp.organ)} (${esc(opp.element)})</div>
        <p>Schont Ruhe &amp; Regeneration dieses Organsystems · Emotion: ${esc(act.emotion)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>5-Elemente-Brücke (BaZi)</h3><span class="pillar-badge">${bz ? esc(bz.day_master_element) : "Optional"}</span></div>
        <div class="pillar-pos">${bz ? esc(bz.day_master) : "Tagesmeister optional"}</div>
        <p>${bz ? `Stärkstes Element: ${esc(bz.strongest_element)} · Zu nähren: ${esc(bz.weakest_element)}` : "Aktiviere „BaZi-Abgleich“ & gib deine Geburtsdaten ein für die 5-Elemente-Brücke."}</p>
      </div>
    `;

    drawTcmClockSvg(tcm);

    document.getElementById("tcm-meridians-list").innerHTML = (tcm.meridians || [])
      .map(
        (m, idx) => `
        <div class="profi-row-card" style="${idx === tcm.active_index ? "border-color:rgba(215,182,118,0.68);background:rgba(212, 178, 114,0.09);" : ""}">
          <div>
            <strong>${esc(m.window)} · ${esc(m.organ)}</strong> <span class="muted">(${esc(m.element)} · ${esc(m.yin_yang)})</span>
            <div class="profi-row-sub">${esc(m.focus)}</div>
          </div>
          <span class="profi-chip">${esc(m.element)}</span>
        </div>`
      )
      .join("");
  }

  /* ============================================================================
   * 4. RENDER: CHAKRA-ENERGIEMATRIX (+ 7-CHAKREN-KÖRPERSÄULE SVG)
   * ============================================================================ */
  function drawChakraPillarSvg(chk) {
    const svg = document.getElementById("chk-pillar-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 220;
    svg.appendChild(svgEl("line", { x1: cx, y1: 54, x2: cx, y2: 465, stroke: "rgba(212, 178, 114,0.42)", "stroke-width": 4 }));

    // Von Sahasrara (7, oben) nach Muladhara (1, unten)
    const ordered = [...(chk.chakras || [])].reverse();
    ordered.forEach((c, idx) => {
      const y = 62 + idx * 66;
      const r = 16 + (c.score / 100) * 14;
      svg.appendChild(svgEl("circle", { cx, cy: y, r: r + 5, fill: c.color, "fill-opacity": 0.14 }));
      svg.appendChild(svgEl("circle", { cx, cy: y, r, fill: "#1a1713", stroke: c.color, "stroke-width": 2.4 }));

      const tSc = svgEl("text", { x: cx, y: y + 4.5, "text-anchor": "middle", "font-size": "11.5", "font-weight": "700", fill: "#f4efe6" });
      tSc.textContent = String(Math.round(c.score));
      svg.appendChild(tSc);

      const tL = svgEl("text", { x: cx - 38, y: y + 4, "text-anchor": "end", "font-size": "11", "font-weight": "600", fill: c.color });
      tL.textContent = c.name.split(" (")[0];
      svg.appendChild(tL);

      const tR = svgEl("text", { x: cx + 38, y: y + 4, "text-anchor": "start", "font-size": "10.5", fill: "#cfc7b8" });
      tR.textContent = `${c.status} · ${c.mantra}`;
      svg.appendChild(tR);
    });
  }

  function renderChakras(payload) {
    const chk = payload.chakras;
    const foc = chk.focus_chakra;

    document.getElementById("chk-heading").textContent = `Chakra-Energiematrix · ${chk.balanced_count}/7 balanciert`;
    document.getElementById("chk-subheading").textContent = `Modus: ${chk.mode} · Fokus-Zentrum: ${foc.name} (${foc.status})`;
    document.getElementById("chk-disclaimer").textContent = chk.disclaimer;

    document.getElementById("chk-pills").innerHTML = [
      chk.mode,
      `${chk.balanced_count}/7 balanciert`,
      `Fokus: ${foc.name.split(" (")[0]}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("chk-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Balance-Gesamtbild</h3><span class="pillar-badge">${chk.balanced_count}/7</span></div>
        <div class="pillar-pos">${esc(chk.mode)}</div>
        <p>${chk.balanced_count >= 5 ? "Starke Grundharmonie über fast alle Hauptzentren." : "Einzelne Zentren laden gezielt zu Erdung oder Aktivierung ein."}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Stärkster Impuls</h3><span class="pillar-badge">${esc(foc.status)}</span></div>
        <div class="pillar-pos">${esc(foc.name)} (${Math.round(foc.score)}/100)</div>
        <p>${esc(foc.status_description)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Praxis &amp; Bija-Mantra</h3><span class="pillar-badge">${esc(foc.mantra)}</span></div>
        <div class="pillar-pos">${esc(foc.element)} · ${esc(foc.planet_name)}</div>
        <p>${esc(foc.practice)}</p>
      </div>
    `;

    drawChakraPillarSvg(chk);

    document.getElementById("chk-list").innerHTML = (chk.chakras || [])
      .map(
        (c) => `
        <div class="profi-row-card" style="border-left:3px solid ${esc(c.color)};flex-direction:column;align-items:stretch;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${c.index}. ${esc(c.name)} (${esc(c.sanskrit)}) · ${esc(c.mantra)}</strong>
            <span class="profi-chip ${c.status === "Balanciert" ? "harmonisch" : c.status === "Überaktiv" ? "spannend" : "voc"}">${Math.round(c.score)}/100 · ${esc(c.status)}</span>
          </div>
          <div class="resonance-track"><div class="resonance-fill" style="width:${c.score}%;background:${esc(c.color)};"></div></div>
          <div class="profi-row-sub">${esc(c.status_description)}</div>
          <div class="profi-row-sub"><strong>Praxis:</strong> ${esc(c.practice)} · <span class="muted">${esc(c.radix_note)}</span></div>
        </div>`
      )
      .join("");
  }

  function getEnneagramPayload() {
    const mode = document.querySelector('input[name="enn_mode"]:checked')?.value || "questionnaire";
    const instinct = document.getElementById("enn-instinct")?.value || "SP";
    if (mode === "direct") {
      return {
        direct_type: Number(document.getElementById("enn-direct-type")?.value || 4),
        instinct,
      };
    }
    const answers = {};
    ENN_QUESTIONS.forEach((q) => {
      answers[q.id] = Number(document.querySelector(`input[name="enn_${q.id}"]:checked`)?.value || 3);
    });
    return { answers, instinct };
  }

  function getAlchemyPayload(base) {
    const hsEl = document.getElementById("house-system");
    return {
      day: base.day,
      month: base.month,
      year: base.year,
      hour: base.hour,
      minute: base.minute,
      latitude: base.latitude,
      longitude: base.longitude,
      timezone: base.timezone,
      house_system: hsEl?.value || "P",
    };
  }

  function getArchetypesJourneyPayload(base) {
    const useRadix = Boolean(document.getElementById("arc-use-radix")?.checked);
    const useCheckin = Boolean(document.getElementById("arc-use-checkin")?.checked);
    const targetDate = document.getElementById("arc-target-date")?.value || null;
    const hsEl = document.getElementById("house-system");
    let selfScores = null;
    if (useCheckin) {
      selfScores = {};
      ARC_STATIONS.forEach((s) => {
        selfScores[s.key] = Number(document.getElementById(`arc-rng-${s.key}`)?.value || 3);
      });
    }
    return {
      use_radix: useRadix,
      self_scores: selfScores,
      target_date: targetDate,
      house_system: hsEl?.value || "P",
      day: useRadix ? base.day : null,
      month: useRadix ? base.month : null,
      year: useRadix ? base.year : null,
      hour: useRadix ? base.hour : null,
      minute: useRadix ? base.minute : null,
      latitude: useRadix ? base.lat : null,
      longitude: useRadix ? base.lon : null,
      timezone: base.tz || "Europe/Berlin",
    };
  }

  function renderEnneagramSvg(enn) {
    const svg = document.getElementById("enn-wheel-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 230;
    const cy = 230;
    const R = 165;
    const pts = {};
    for (let i = 1; i <= 9; i++) {
      const idxClockwise = i === 9 ? 0 : i;
      const rad = ((idxClockwise * 40 - 90) * Math.PI) / 180;
      pts[i] = { x: cx + R * Math.cos(rad), y: cy + R * Math.sin(rad) };
    }

    svg.appendChild(svgEl("circle", { cx, cy, r: R, fill: "rgba(18,22,30,0.65)", stroke: "rgba(215,182,118,0.45)", "stroke-width": 2 }));

    const drawSeq = (seq, stroke, width, dash = "") => {
      const d = seq.map((n, i) => `${i === 0 ? "M" : "L"}${pts[n].x.toFixed(1)},${pts[n].y.toFixed(1)}`).join(" ");
      const attrs = { d, fill: "none", stroke, "stroke-width": width };
      if (dash) attrs["stroke-dasharray"] = dash;
      svg.appendChild(svgEl("path", attrs));
    };

    drawSeq([9, 3, 6, 9], "rgba(166,178,200,0.28)", 1.5);
    drawSeq([1, 4, 2, 8, 5, 7, 1], "rgba(166,178,200,0.28)", 1.5);

    const m = enn.main_type.number;
    const it = enn.integration_type.number;
    const st = enn.stress_type.number;
    drawSeq([m, it], "#e8cc92", 3.2);
    drawSeq([m, st], "#e07868", 2.6, "6 4");

    const w = enn.wing_type.number;
    enn.all_scores.forEach((row) => {
      const p = pts[row.number];
      const isMain = row.number === m;
      const isWing = row.number === w;
      const r = isMain ? 25 : isWing ? 20 : 16;
      svg.appendChild(
        svgEl("circle", {
          cx: p.x,
          cy: p.y,
          r,
          fill: isMain ? "rgba(232, 204, 146,0.26)" : isWing ? "rgba(111,211,196,0.22)" : "rgba(28,33,44,0.95)",
          stroke: isMain ? "#e8cc92" : isWing ? "#6fd3c4" : "rgba(255,255,255,0.22)",
          "stroke-width": isMain ? 2.6 : 1.5,
        })
      );
      const t = svgEl("text", { x: p.x, y: p.y + 5, "text-anchor": "middle", fill: "#f4efe6", "font-size": isMain ? 16 : 13, "font-weight": isMain ? 700 : 600 });
      t.textContent = String(row.number);
      svg.appendChild(t);
    });

    const cT = svgEl("text", { x: cx, y: cy - 4, "text-anchor": "middle", fill: "#e8cc92", "font-size": 20, "font-weight": 700 });
    cT.textContent = enn.wing_type.code;
    svg.appendChild(cT);
    const cS = svgEl("text", { x: cx, y: cy + 16, "text-anchor": "middle", fill: "#c6cfde", "font-size": 12 });
    cS.textContent = `${enn.instinct.code} · ${enn.main_type.triad.split(" ")[0]}`;
    svg.appendChild(cS);
  }

  function renderEnneagram(payload) {
    const enn = payload.enneagram;
    const mt = enn.main_type;
    const wt = enn.wing_type;
    document.getElementById("enn-heading").textContent = `Enneagramm · Typ ${wt.code} (${mt.name})`;
    document.getElementById("enn-subheading").textContent = `${mt.triad} · Instinkt ${enn.instinct.name} · Methode: ${enn.mode === "direct" ? "Direktwahl" : "18-Fragen-Test"}`;

    document.getElementById("enn-pills").innerHTML = [
      `Typ ${wt.code}`,
      mt.triad,
      `Instinkt ${enn.instinct.code}`,
      `Wachstum → ${enn.integration_type.number}`,
      `Stress → ${enn.stress_type.number}`,
    ]
      .map((x) => `<span class="axis-badge">${esc(x)}</span>`)
      .join("");

    document.getElementById("enn-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Kerntyp &amp; Flügel</h3><span class="pillar-badge">${esc(wt.code)}</span></div>
        <div class="pillar-pos">${esc(mt.name)}</div>
        <p><strong>Kernwunsch:</strong> ${esc(mt.core_desire)}<br><strong>Kernangst:</strong> ${esc(mt.core_fear)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Leidenschaft &amp; Tugend</h3><span class="pillar-badge">${esc(mt.triad.split(" ")[0])}</span></div>
        <div class="pillar-pos">${esc(mt.virtue)}</div>
        <p><strong>Schattenmuster:</strong> ${esc(mt.passion)}<br><strong>Instinkt-Fokus (${esc(enn.instinct.code)}):</strong> ${esc(enn.instinct.focus)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Entwicklungslinien</h3><span class="pillar-badge">→ ${enn.integration_type.number} / ${enn.stress_type.number}</span></div>
        <div class="pillar-pos">Wachstum zu Typ ${enn.integration_type.number} (${esc(enn.integration_type.short)})</div>
        <p>${esc(enn.integration_type.note)}<br><strong>Stress (→ Typ ${enn.stress_type.number}):</strong> ${esc(enn.stress_type.note)}</p>
      </div>`;

    renderEnneagramSvg(enn);

    const triadBar = Object.entries(enn.triad_percentages)
      .map(([k, v]) => `<div class="profi-row-item"><div style="display:flex;justify-content:space-between;"><strong>Triade ${esc(k)}</strong><span>${v} %</span></div><div class="resonance-track"><div class="resonance-fill" style="width:${v}%;background:#d4b272;"></div></div></div>`)
      .join("");

    const typesList = enn.all_scores
      .slice()
      .sort((a, b) => b.score - a.score || a.number - b.number)
      .map(
        (r) => `
        <div class="profi-row-item">
          <div style="display:flex;justify-content:space-between;">
            <strong>Typ ${r.number} · ${esc(r.name)}</strong>
            <span class="profi-chip ${r.number === mt.number ? "harmonisch" : ""}">${r.score}/10 (${r.percent}%)</span>
          </div>
          <div class="resonance-track"><div class="resonance-fill" style="width:${r.percent}%;background:${esc(r.color)};"></div></div>
        </div>`
      )
      .join("");
    document.getElementById("enn-list").innerHTML = triadBar + typesList;
  }

  function renderAlchemySealSvg(alc) {
    const svg = document.getElementById("alc-seal-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 230;
    const cy = 230;
    const R = 175;
    svg.appendChild(svgEl("circle", { cx, cy, r: R, fill: "rgba(15,19,26,0.7)", stroke: "rgba(232, 204, 146,0.45)", "stroke-width": 2 }));
    svg.appendChild(svgEl("circle", { cx, cy, r: 96, fill: "none", stroke: "rgba(255,255,255,0.16)", "stroke-dasharray": "4 4" }));

    const tPts = [
      { key: "Sulfur", x: cx, y: cy - 102, col: "#e8cc92" },
      { key: "Merkur", x: cx - 88, y: cy + 52, col: "#6fd3c4" },
      { key: "Sal", x: cx + 88, y: cy + 52, col: "#8cb8a8" },
    ];
    svg.appendChild(
      svgEl("polygon", {
        points: tPts.map((p) => `${p.x},${p.y}`).join(" "),
        fill: "rgba(232, 204, 146,0.08)",
        stroke: "#e8cc92",
        "stroke-width": 2,
      })
    );
    const pct = alc.tria_prima.percentages;
    tPts.forEach((p) => {
      svg.appendChild(svgEl("circle", { cx: p.x, cy: p.y, r: 24, fill: "rgba(22,26,35,0.95)", stroke: p.col, "stroke-width": 2.2 }));
      const tl = svgEl("text", { x: p.x, y: p.y - 2, "text-anchor": "middle", fill: p.col, "font-size": 11, "font-weight": 700 });
      tl.textContent = p.key;
      svg.appendChild(tl);
      const tv = svgEl("text", { x: p.x, y: p.y + 12, "text-anchor": "middle", fill: "#f4efe6", "font-size": 11 });
      tv.textContent = `${pct[p.key]}%`;
      svg.appendChild(tv);
    });

    alc.metals.forEach((m, i) => {
      const ang = ((i * (360 / 7) - 90) * Math.PI) / 180;
      const mx = cx + R * Math.cos(ang);
      const my = cy + R * Math.sin(ang);
      const mr = 14 + Math.round((m.score / 100) * 8);
      svg.appendChild(svgEl("circle", { cx: mx, cy: my, r: mr, fill: "rgba(20,24,33,0.96)", stroke: m.color, "stroke-width": 2 }));
      const ms = svgEl("text", { x: mx, y: my + 5, "text-anchor": "middle", fill: "#f4efe6", "font-size": 14, "font-weight": 700 });
      ms.textContent = m.symbol;
      svg.appendChild(ms);
    });

    const op = alc.opus_phase;
    svg.appendChild(svgEl("circle", { cx, cy: cy + 8, r: 34, fill: "rgba(20,24,33,0.92)", stroke: op.color, "stroke-width": 2.2 }));
    const oT = svgEl("text", { x: cx, y: cy + 5, "text-anchor": "middle", fill: op.color, "font-size": 12, "font-weight": 700 });
    oT.textContent = op.key.toUpperCase();
    svg.appendChild(oT);
    const oS = svgEl("text", { x: cx, y: cy + 20, "text-anchor": "middle", fill: "#c6cfde", "font-size": 10 });
    oS.textContent = `Stufe ${op.order}/4`;
    svg.appendChild(oS);
  }

  function renderAlchemy(payload) {
    const alc = payload.alchemy;
    const op = alc.opus_phase;
    const tp = alc.tria_prima.percentages;
    const dom = alc.dominant_metal;
    const weak = alc.weakest_metal;

    document.getElementById("alc-heading").textContent = `Hermetische Alchemie · ${op.name}`;
    document.getElementById("alc-subheading").textContent = `${op.motto} · Leitmetall: ${dom.metal} (${dom.score}/100)`;

    document.getElementById("alc-pills").innerHTML = [
      `Opus: ${op.key}`,
      `Sulfur ${tp.Sulfur}%`,
      `Merkur ${tp.Merkur}%`,
      `Sal ${tp.Sal}%`,
      dom.metal,
    ]
      .map((x) => `<span class="axis-badge">${esc(x)}</span>`)
      .join("");

    document.getElementById("alc-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Opus Magnum (Stufe ${op.order}/4)</h3><span class="pillar-badge">${esc(op.symbol)}</span></div>
        <div class="pillar-pos">${esc(op.name)}</div>
        <p>${esc(op.theme)}<br><strong>Impuls:</strong> ${esc(op.impulse)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Tria Prima</h3><span class="pillar-badge">${esc(alc.tria_prima.dominant_principle)}</span></div>
        <div class="pillar-pos">Sulfur ${tp.Sulfur}% · Merkur ${tp.Merkur}% · Sal ${tp.Sal}%</div>
        <p>${esc(alc.tria_prima.meta[alc.tria_prima.dominant_principle].principle)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Stärkstes &amp; leisestes Metall</h3><span class="pillar-badge">${dom.symbol} / ${weak.symbol}</span></div>
        <div class="pillar-pos">${esc(dom.metal)} (${dom.score}) · ${esc(weak.metal)} (${weak.score})</div>
        <p><strong>Stärke:</strong> ${esc(dom.process)}<br><strong>Einladung (${esc(weak.planet_name)}):</strong> ${esc(weak.practice)}</p>
      </div>`;

    renderAlchemySealSvg(alc);

    document.getElementById("alc-metals-list").innerHTML = alc.metals
      .map(
        (m) => `
        <div class="profi-row-item">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${esc(m.symbol)} ${esc(m.metal)} · ${esc(m.planet_name)} (${esc(m.tria_prima)})</strong>
            <span class="profi-chip ${m.score >= 70 ? "harmonisch" : m.score <= 42 ? "voc" : ""}">${m.score}/100</span>
          </div>
          <div class="resonance-track"><div class="resonance-fill" style="width:${m.score}%;background:${esc(m.color)};"></div></div>
          <div class="profi-row-sub">${esc(m.placement)} · ${esc(m.dignity_label)} · <em>${esc(m.process)}</em></div>
        </div>`
      )
      .join("");
  }

  function renderHeroJourneyWheelSvg(arc) {
    const svg = document.getElementById("arc-wheel-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 240;
    const cy = 240;
    const R = 178;
    const phaseCols = { Aufbruch: "#6fd3c4", Prüfung: "#e07868", Wandlung: "#e8cc92", Rückkehr: "#8cb8a8" };
    svg.appendChild(svgEl("circle", { cx, cy, r: R + 24, fill: "rgba(16,20,27,0.7)", stroke: "rgba(215,182,118,0.35)", "stroke-width": 1.8 }));

    arc.stations.forEach((st, idx) => {
      const a0 = ((idx * 30 - 90) * Math.PI) / 180;
      const a1 = (((idx + 1) * 30 - 90) * Math.PI) / 180;
      const rIn = 82;
      const rOut = 148 + (st.is_current ? 18 : 0);
      const x1 = cx + rIn * Math.cos(a0);
      const y1 = cy + rIn * Math.sin(a0);
      const x2 = cx + rOut * Math.cos(a0);
      const y2 = cy + rOut * Math.sin(a0);
      const x3 = cx + rOut * Math.cos(a1);
      const y3 = cy + rOut * Math.sin(a1);
      const x4 = cx + rIn * Math.cos(a1);
      const y4 = cy + rIn * Math.sin(a1);
      const col = phaseCols[st.phase] || "#d4b272";
      svg.appendChild(
        svgEl("path", {
          d: `M${x1},${y1} L${x2},${y2} A${rOut},${rOut} 0 0 1 ${x3},${y3} L${x4},${y4} A${rIn},${rIn} 0 0 0 ${x1},${y1} Z`,
          fill: st.is_current ? col : "rgba(32,39,51,0.72)",
          "fill-opacity": st.is_current ? 0.34 : 0.72,
          stroke: st.is_current ? "#f4efe6" : "rgba(255,255,255,0.18)",
          "stroke-width": st.is_current ? 2.4 : 1,
        })
      );
      const amid = (a0 + a1) / 2;
      const tx = cx + 116 * Math.cos(amid);
      const ty = cy + 116 * Math.sin(amid) + 4;
      const lbl = svgEl("text", { x: tx, y: ty, "text-anchor": "middle", fill: st.is_current ? "#ffffff" : "#d7deea", "font-size": 12, "font-weight": st.is_current ? 700 : 600 });
      lbl.textContent = String(st.step);
      svg.appendChild(lbl);
    });

    const cur = arc.current_station;
    svg.appendChild(svgEl("circle", { cx, cy, r: 74, fill: "rgba(14,17,24,0.95)", stroke: "#e8cc92", "stroke-width": 2 }));
    const c1 = svgEl("text", { x: cx, y: cy - 8, "text-anchor": "middle", fill: "#e8cc92", "font-size": 13, "font-weight": 700 });
    c1.textContent = `Station ${cur.step}/12`;
    svg.appendChild(c1);
    const c2 = svgEl("text", { x: cx, y: cy + 12, "text-anchor": "middle", fill: "#f4efe6", "font-size": 11 });
    c2.textContent = cur.phase;
    svg.appendChild(c2);
  }

  function renderArchetypesJourney(payload) {
    const arc = payload.archetypes_journey;
    const st = arc.current_station;
    const tops = arc.top_archetypes;

    document.getElementById("arc-heading").textContent = `Jung-Archetypen & Heldenreise · Station ${st.step}: ${st.name}`;
    document.getElementById("arc-subheading").textContent = `Modus: ${arc.mode} · Phase ${st.phase} · Top-Archetyp: ${tops[0].name}`;

    const cyc = arc.cycle_context;
    const pills = [
      `Station ${st.step}/12 (${st.phase})`,
      `#1 ${tops[0].name.split(" /")[0]}`,
      `#2 ${tops[1].name.split(" /")[0]}`,
    ];
    if (cyc) pills.push(`♄ Haus ${cyc.saturn_transit_house} · ♃ Haus ${cyc.jupiter_transit_house}`);
    document.getElementById("arc-pills").innerHTML = pills.map((x) => `<span class="axis-badge">${esc(x)}</span>`).join("");

    document.getElementById("arc-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Aktuelle Heldenreise-Station</h3><span class="pillar-badge">${st.step}/12 · ${esc(st.phase)}</span></div>
        <div class="pillar-pos">${esc(st.name)}</div>
        <p>${esc(st.question)}<br><strong>Schritt:</strong> ${esc(st.impulse)}</p>
      </div>
      ${tops
        .slice(0, 2)
        .map(
          (a, i) => `
        <div class="pillar-card">
          <div class="pillar-top"><h3>Top-${i + 1} Archetyp</h3><span class="pillar-badge">${Math.round(a.score)}/100</span></div>
          <div class="pillar-pos">${esc(a.name)}</div>
          <p><strong>Gabe:</strong> ${esc(a.gift)}<br><strong>Schatten:</strong> ${esc(a.shadow)}</p>
        </div>`
        )
        .join("")}`;

    renderHeroJourneyWheelSvg(arc);

    document.getElementById("arc-list").innerHTML = arc.archetypes
      .slice()
      .sort((a, b) => b.score - a.score)
      .map(
        (a, idx) => `
        <div class="profi-row-item">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${idx < 3 ? `★ ` : ""}${esc(a.name)}</strong>
            <span class="profi-chip ${idx < 3 ? "harmonisch" : ""}">${Math.round(a.score)}/100</span>
          </div>
          <div class="resonance-track"><div class="resonance-fill" style="width:${a.score}%;background:${esc(a.color)};"></div></div>
          <div class="profi-row-sub"><em>„${esc(a.motto)}“</em> · Gabe: ${esc(a.gift)} · Schatten: ${esc(a.shadow)}</div>
        </div>`
      )
      .join("");
  }

  return {
    initHolisticControls,
    getVastuPayload,
    getAyurvedaPayload,
    getTcmClockPayload,
    getChakrasPayload,
    getEnneagramPayload,
    getAlchemyPayload,
    getArchetypesJourneyPayload,
    renderVastu,
    renderAyurveda,
    renderTcmClock,
    renderChakras,
    renderEnneagram,
    renderAlchemy,
    renderArchetypesJourney,
  };
})();
