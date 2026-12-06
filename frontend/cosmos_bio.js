/* ============================================================================
 * SÄULE 5: WELTRAUMWETTER · BIODYNAMISCHER MOND · BIORHYTHMUS & CHRONO · KOMPASS
 * ============================================================================ */

window.PortalCosmosBio = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  let chronoMetaCache = null;
  let lastCompassData = null;
  let lastMoonData = null;
  let moonMonthFilter = "all";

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

  function todayIso() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function showToast(btn, labelAfter) {
    if (!btn) return;
    const orig = btn.dataset.origLabel || btn.textContent;
    btn.dataset.origLabel = orig;
    btn.textContent = labelAfter;
    setTimeout(() => {
      btn.textContent = orig;
    }, 1800);
  }

  async function copyToClipboard(text, btn, feedback = "Kopiert ✓") {
    try {
      await navigator.clipboard.writeText(text);
      showToast(btn, feedback);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
        showToast(btn, feedback);
      } finally {
        ta.remove();
      }
    }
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

  async function ensureChronoMeta() {
    if (chronoMetaCache) return chronoMetaCache;
    try {
      const res = await fetch("/api/chronotypes-meta");
      if (res.ok) chronoMetaCache = await res.json();
    } catch {}
    return chronoMetaCache;
  }

  function renderQuizQuestions(containerId, radioPrefix) {
    const wrap = document.getElementById(containerId);
    if (!wrap || !chronoMetaCache?.assessment_questions) return;
    wrap.innerHTML = chronoMetaCache.assessment_questions
      .map(
        (q, qi) => `
      <div class="ayu-q-card">
        <div class="ayu-q-title">${qi + 1}. ${esc(q.question)}</div>
        <div class="ayu-q-opts">
          ${q.options
            .map(
              (opt, oi) => `
            <label class="ayu-opt-label">
              <input type="radio" name="${radioPrefix}-q-${qi}" value="${oi}" ${oi === 1 ? "checked" : ""} />
              <span>${esc(opt.label)}</span>
            </label>`
            )
            .join("")}
        </div>
      </div>`
      )
      .join("");
  }

  function readQuizAnswers(radioPrefix, count = 10) {
    const answers = [];
    for (let i = 0; i < count; i++) {
      const checked = document.querySelector(`input[name="${radioPrefix}-q-${i}"]:checked`);
      answers.push(checked ? Number(checked.value) : 1);
    }
    return answers;
  }

  function initCosmosBioControls({ onSubmitModule, onJumpModule } = {}) {
    const tIso = todayIso();
    ["bm-target-date", "bc-target-date", "cc-target-date"].forEach((id) => {
      const el = document.getElementById(id);
      if (el && !el.value) el.value = tIso;
    });

    // Praxis-Header aus localStorage vorbefüllen
    const ps = loadPracticeSettings();
    const pNameEl = document.getElementById("cc-practice-name");
    const pContactEl = document.getElementById("cc-practice-contact");
    if (pNameEl && ps.practiceName) pNameEl.value = ps.practiceName;
    if (pContactEl && ps.practiceContact) pContactEl.value = ps.practiceContact;
    pNameEl?.addEventListener("input", () => savePracticeSettings({ practiceName: pNameEl.value }));
    pContactEl?.addEventListener("input", () => savePracticeSettings({ practiceContact: pContactEl.value }));

    // Partner-Toggle
    const partnerChk = document.getElementById("bc-use-partner");
    const partnerWrap = document.getElementById("bc-partner-wrap");
    partnerChk?.addEventListener("change", () => {
      partnerWrap?.classList.toggle("hidden", !partnerChk.checked);
    });

    // Chronotyp-Quiz-Toggle
    const quizChk = document.getElementById("bc-use-quiz");
    const quizDetails = document.getElementById("bc-quiz-details");
    quizChk?.addEventListener("change", async () => {
      quizDetails?.classList.toggle("hidden", !quizChk.checked);
      if (quizChk.checked) {
        await ensureChronoMeta();
        renderQuizQuestions("bc-quiz-wrap", "bcq");
      }
    });

    // Schnelles Live-Refresh im Weltraumwetter
    document.getElementById("sw-refresh-btn")?.addEventListener("click", () => {
      const chk = document.getElementById("sw-force-refresh");
      if (chk) chk.checked = true;
      onSubmitModule?.("space_weather");
    });

    // Monatsfilter-Chips in Biodynamischer Mond
    document.querySelectorAll("#bm-month-filters .filter-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        moonMonthFilter = chip.dataset.filter || "all";
        document.querySelectorAll("#bm-month-filters .filter-chip").forEach((c) => {
          c.classList.toggle("active", c === chip);
        });
        if (lastMoonData) renderMoonMonthGrid(lastMoonData);
      });
    });

    // Export-Buttons im Berater-Kompass
    document.getElementById("cc-copy-handout-btn")?.addEventListener("click", (e) => {
      if (!lastCompassData) return;
      const psNow = loadPracticeSettings();
      const header = psNow.practiceName
        ? `**${psNow.practiceName}**${psNow.practiceContact ? ` · ${psNow.practiceContact}` : ""}\n\n`
        : "";
      copyToClipboard(header + lastCompassData.cosmic_compass.handout_markdown, e.currentTarget, "Handout kopiert ✓");
    });

    document.getElementById("cc-copy-content-btn")?.addEventListener("click", (e) => {
      if (!lastCompassData) return;
      copyToClipboard(lastCompassData.cosmic_compass.content_briefing_markdown, e.currentTarget, "Content-Briefing kopiert ✓");
    });

    document.getElementById("cc-print-handout-btn")?.addEventListener("click", () => {
      window.print();
    });

    // 1-Klick-Kontextsprünge zur Profi-Werkstatt
    document.querySelectorAll("#cc-context-jumps [data-jump-module]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mod = btn.dataset.jumpModule;
        if (mod) onJumpModule?.(mod);
      });
    });

    // Chronotyp-Meta im Hintergrund vorladen
    ensureChronoMeta();
  }

  // --------------------------------------------------------------------------
  // Payload Builders
  // --------------------------------------------------------------------------
  function getSpaceWeatherPayload(base, houseSystem) {
    const useRadix = Boolean(document.getElementById("sw-use-radix")?.checked);
    const forceRefresh = Boolean(document.getElementById("sw-force-refresh")?.checked);
    const chk = document.getElementById("sw-force-refresh");
    if (chk) chk.checked = false;
    return {
      force_refresh: forceRefresh,
      use_radix: useRadix,
      house_system: houseSystem || "P",
      ...(useRadix && base?.year ? base : {}),
    };
  }

  function getBiodynamicMoonPayload(base, houseSystem) {
    const useHouse = Boolean(document.getElementById("bm-use-radix-house")?.checked);
    const sys = document.querySelector('input[name="bm_system"]:checked')?.value || "thun_constellations";
    return {
      target_date: document.getElementById("bm-target-date")?.value || todayIso(),
      timezone: base?.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/Berlin",
      system: sys,
      include_month: true,
      use_radix_house: useHouse,
      house_system: houseSystem || "P",
      ...(useHouse && base?.year ? base : {}),
    };
  }

  function getBiorhythmChronoPayload(base) {
    const useQuiz = Boolean(document.getElementById("bc-use-quiz")?.checked);
    const usePartner = Boolean(document.getElementById("bc-use-partner")?.checked);
    const pDateStr = document.getElementById("bc-partner-date")?.value || "";
    let pYear = null, pMonth = null, pDay = null;
    if (usePartner && pDateStr.includes("-")) {
      const parts = pDateStr.split("-").map(Number);
      pYear = parts[0]; pMonth = parts[1]; pDay = parts[2];
    }
    return {
      day: Number(base.day),
      month: Number(base.month),
      year: Number(base.year),
      hour: base.hour,
      minute: base.minute,
      latitude: base.latitude,
      longitude: base.longitude,
      timezone: base.timezone || "Europe/Berlin",
      target_date: document.getElementById("bc-target-date")?.value || todayIso(),
      include_secondary: Boolean(document.getElementById("bc-include-secondary")?.checked),
      partner_day: pDay,
      partner_month: pMonth,
      partner_year: pYear,
      chronotype_preset: document.querySelector('input[name="bc_chronotype"]:checked')?.value || "bear",
      chronotype_answers: useQuiz ? readQuizAnswers("bcq") : null,
    };
  }

  function getCosmicCompassPayload(base, houseSystem) {
    const useBirth = Boolean(document.getElementById("cc-use-birth")?.checked);
    const sys = document.querySelector('input[name="cc_moon_system"]:checked')?.value || "thun_constellations";
    const preset = document.querySelector('input[name="cc_chronotype"]:checked')?.value || "bear";
    return {
      target_date: document.getElementById("cc-target-date")?.value || todayIso(),
      timezone: base?.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/Berlin",
      moon_system: sys,
      chronotype_preset: preset,
      client_name: base?.name || "",
      client_question: document.getElementById("cc-client-question")?.value.trim() || "",
      exclude_biorhythm_in_handout: Boolean(document.getElementById("cc-exclude-bio")?.checked),
      house_system: houseSystem || "P",
      ...(useBirth && base?.year
        ? {
            day: base.day,
            month: base.month,
            year: base.year,
            hour: base.hour,
            minute: base.minute,
            latitude: base.latitude,
            longitude: base.longitude,
          }
        : {}),
    };
  }

  // --------------------------------------------------------------------------
  // 1. RENDER: WELTRAUMWETTER & GEOMAGNETIK
  // --------------------------------------------------------------------------
  function drawKpChartSvg(sw) {
    const svg = document.getElementById("sw-kp-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const hist = (sw.kp_history_48h || []).slice(-12).map((d) => ({ ...d, isFc: false }));
    const fc = (sw.kp_forecast_72h || []).slice(0, 12).map((d) => ({ ...d, isFc: true }));
    const items = [...hist, ...fc];
    if (!items.length) {
      const t = svgEl("text", { x: 260, y: 110, fill: "#8e8374", "text-anchor": "middle", "font-size": 12 });
      t.textContent = "Keine Kp-Verlaufsdaten (Offline-Modus)";
      svg.appendChild(t);
      return;
    }

    const W = 520, H = 220, padL = 34, padR = 14, padT = 20, padB = 34;
    const plotW = W - padL - padR, plotH = H - padT - padB;

    // Hintergrund-Zonen & G1/G2-Schwellen
    for (let k = 0; k <= 9; k += 3) {
      const y = padT + plotH - (k / 9) * plotH;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "rgba(244, 239, 230,0.08)", "stroke-dasharray": "2 3" }));
      const lbl = svgEl("text", { x: padL - 6, y: y + 3, fill: "#8e8374", "text-anchor": "end", "font-size": 9.5 });
      lbl.textContent = `Kp${k}`;
      svg.appendChild(lbl);
    }
    const yG1 = padT + plotH - (5 / 9) * plotH;
    svg.appendChild(svgEl("line", { x1: padL, y1: yG1, x2: W - padR, y2: yG1, stroke: "rgba(199,104,82,0.55)", "stroke-dasharray": "4 3" }));
    const g1Lbl = svgEl("text", { x: W - padR - 2, y: yG1 - 4, fill: "#d97a62", "text-anchor": "end", "font-size": 9 });
    g1Lbl.textContent = "G1 Sturm (Kp 5)";
    svg.appendChild(g1Lbl);

    // Trennlinie Ist vs. Prognose
    if (hist.length && fc.length) {
      const splitX = padL + (hist.length / items.length) * plotW;
      svg.appendChild(svgEl("line", { x1: splitX, y1: padT - 4, x2: splitX, y2: padT + plotH, stroke: "#d4b272", "stroke-width": 1, "stroke-dasharray": "3 3" }));
      const tHist = svgEl("text", { x: splitX - 6, y: padT + 8, fill: "#b5aa9a", "text-anchor": "end", "font-size": 9 });
      tHist.textContent = "← Gemessen";
      const tFc = svgEl("text", { x: splitX + 6, y: padT + 8, fill: "#d4b272", "text-anchor": "start", "font-size": 9 });
      tFc.textContent = "Prognose →";
      svg.appendChild(tHist);
      svg.appendChild(tFc);
    }

    const barSlot = plotW / items.length;
    const barW = Math.max(4, barSlot - 3);
    items.forEach((it, idx) => {
      const kp = Math.min(9, Math.max(0, Number(it.kp || 0)));
      const bh = Math.max(2, (kp / 9) * plotH);
      const x = padL + idx * barSlot + (barSlot - barW) / 2;
      const y = padT + plotH - bh;
      const color = kp >= 6 ? "#e07868" : kp >= 5 ? "#d97a62" : kp >= 4 ? "#d4b272" : "#79a885";
      const rect = svgEl("rect", {
        x: x.toFixed(1),
        y: y.toFixed(1),
        width: barW.toFixed(1),
        height: bh.toFixed(1),
        rx: 2,
        fill: color,
        opacity: it.isFc ? "0.52" : "0.9",
      });
      const title = svgEl("title");
      title.textContent = `${it.time_tag} · Kp ${kp} (${it.isFc ? "Prognose" : "Gemessen"})`;
      rect.appendChild(title);
      svg.appendChild(rect);

      if (idx % 4 === 0 || idx === items.length - 1) {
        const xl = svgEl("text", { x: x + barW / 2, y: H - 10, fill: "#8e8374", "text-anchor": "middle", "font-size": 8.5 });
        xl.textContent = String(it.time_tag || "").slice(5, 16).replace("T", " ");
        svg.appendChild(xl);
      }
    });
  }

  function drawXrayChartSvg(sw) {
    const svg = document.getElementById("sw-xray-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const series = sw.xrays?.series || [];
    if (!series.length) {
      const t = svgEl("text", { x: 260, y: 110, fill: "#8e8374", "text-anchor": "middle", "font-size": 12 });
      t.textContent = "Keine GOES Röntgen-Telemetrie (Offline-Modus)";
      svg.appendChild(t);
      return;
    }

    const W = 520, H = 220, padL = 36, padR = 14, padT = 18, padB = 30;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const minLog = -8, maxLog = -3; // 10^-8 (A) bis 10^-3 (X10)

    const bands = [
      { log: -8, label: "A", color: "#6e9bbf" },
      { log: -7, label: "B", color: "#79a885" },
      { log: -6, label: "C", color: "#d4b272" },
      { log: -5, label: "M", color: "#d97a62" },
      { log: -4, label: "X", color: "#e07868" },
    ];
    bands.forEach((b) => {
      const y = padT + plotH - ((b.log - minLog) / (maxLog - minLog)) * plotH;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "rgba(244, 239, 230,0.09)", "stroke-dasharray": "2 3" }));
      const lbl = svgEl("text", { x: padL - 6, y: y + 3, fill: b.color, "text-anchor": "end", "font-size": 10, "font-weight": 700 });
      lbl.textContent = b.label;
      svg.appendChild(lbl);
    });

    const pts = series.map((p, idx) => {
      const x = padL + (idx / Math.max(1, series.length - 1)) * plotW;
      const lv = Math.max(minLog, Math.min(maxLog, Number(p.log_flux || -7)));
      const y = padT + plotH - ((lv - minLog) / (maxLog - minLog)) * plotH;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });

    const areaPts = `${padL},${padT + plotH} ${pts.join(" ")} ${padL + plotW},${padT + plotH}`;
    svg.appendChild(svgEl("polygon", { points: areaPts, fill: "rgba(212, 178, 114,0.12)" }));
    svg.appendChild(svgEl("polyline", { points: pts.join(" "), fill: "none", stroke: "#e8cc92", "stroke-width": 1.8 }));

    const firstLbl = svgEl("text", { x: padL, y: H - 8, fill: "#8e8374", "font-size": 8.5 });
    firstLbl.textContent = String(series[0].time_tag || "").slice(11, 16) + " UTC";
    const lastLbl = svgEl("text", { x: W - padR, y: H - 8, fill: "#8e8374", "text-anchor": "end", "font-size": 8.5 });
    lastLbl.textContent = String(series[series.length - 1].time_tag || "").slice(11, 16) + " UTC";
    svg.appendChild(firstLbl);
    svg.appendChild(lastLbl);
  }

  function renderSpaceWeather(payload) {
    const sw = payload.space_weather || payload;
    const statusBadge =
      sw.source_status === "live"
        ? `NOAA SWPC Live (${sw.feeds_ok}/${sw.feeds_total} Feeds)`
        : sw.source_status === "partial"
        ? `NOAA Teil-Live (${sw.feeds_ok}/${sw.feeds_total} Feeds)`
        : "Offline-Referenzwerte";
    document.getElementById("sw-subheading").textContent = `${statusBadge} · Stand ${sw.fetched_at_utc} · ${sw.solar_wind?.source || "DSCOVR/ACE"}`;

    document.getElementById("sw-pills").innerHTML = `
      <span class="axis-pill">${esc(sw.g_scale)} · Kp ${esc(sw.kp_current)}</span>
      <span class="axis-pill">24h Flare-Peak: ${esc(sw.xrays?.peak_24h?.label)}</span>
      <span class="axis-pill">Sensibilität: ${esc(sw.report?.level)} (${esc(sw.report?.sensitivity_score)}/100)</span>
    `;

    const sc = sw.scales || {};
    const wind = sw.solar_wind || {};
    document.getElementById("sw-hero-grid").innerHTML = `
      <div class="big-card">
        <div class="big-kicker">Geomagnetik (NOAA G-Skala)</div>
        <div class="big-value">${esc(sw.g_scale)} · Kp ${esc(sw.kp_current)}</div>
        <div class="big-meta">${esc(sw.g_label)}</div>
      </div>
      <div class="big-card">
        <div class="big-kicker">Solar Flares (GOES R-Skala)</div>
        <div class="big-value">${esc(sw.xrays?.current?.label || "—")} · ${esc(sc.R?.scale || sw.xrays?.current?.r_scale || "R0")}</div>
        <div class="big-meta">24h-Maximum: ${esc(sw.xrays?.peak_24h?.label || "—")}</div>
      </div>
      <div class="big-card">
        <div class="big-kicker">Sonnenwind &amp; IMF Bz (${esc(sc.S?.scale || "S0")})</div>
        <div class="big-value">${wind.speed_kms ?? "—"} km/s · Bz ${wind.bz_gsm_nt ?? "—"} nT</div>
        <div class="big-meta">${esc(wind.bz_coupling || "")} · Dichte ${wind.density_pcm3 ?? "—"} p/cm³</div>
      </div>
    `;

    drawKpChartSvg(sw);
    drawXrayChartSvg(sw);

    const rep = sw.report || {};
    const aurora = sw.aurora || {};
    const astro = sw.astro_resonance || {};
    const solarAspectsHtml = (astro.solar_aspects || []).length
      ? astro.solar_aspects.map((a) => `<span class="axis-pill">☉ ${esc(a.aspect)} ${esc(a.planet)} (${a.orb}°)</span>`).join(" ")
      : '<span class="muted">Keine engen solaren Hauptaspekte (Orb ≤ 3,5°).</span>';

    const radixHitsHtml = (astro.radix_hits || []).length
      ? `<ul class="compact-bullets">${astro.radix_hits.map((h) => `<li><strong>${esc(h.transit)}</strong> ${esc(h.aspect)} <strong>${esc(h.natal)}</strong> (Orb ${h.orb}°)</li>`).join("")}</ul>`
      : '<p class="muted">Aktiviere optional „Mit Klienten-Radix abgleichen“ (inkl. Geburtsdaten), um persönliche Sonnen-/Mond-Treffer zu sehen.</p>';

    document.getElementById("sw-report-box").innerHTML = `
      <div class="cosmos-report-grid">
        <div class="cosmos-card">
          <h4>Kosmischer Wetterbericht · <span style="color:${esc(rep.color || "#d4b272")}">${esc(rep.level)} (${esc(rep.sensitivity_score)}/100)</span></h4>
          <p>${esc(rep.summary)}</p>
          <p><strong>Selbstfürsorge &amp; Erdung:</strong> ${esc(rep.self_care)}</p>
          <p><strong>Berater-Hinweis:</strong> ${esc(rep.counselor_note)}</p>
        </div>
        <div class="cosmos-card">
          <h4>Polarlicht-Reichweite &amp; Astro-Resonanz</h4>
          <p><strong>Aurora-Breite:</strong> ab ca. ${esc(aurora.min_latitude_deg)}° N · ${esc(aurora.dach_visibility)}</p>
          <p><strong>Aktueller Himmel:</strong> Sonne ${esc(astro.sun_position)} · Mond ${esc(astro.moon_position)}</p>
          <div style="margin:0.45rem 0;">${solarAspectsHtml}</div>
          <div style="margin-top:0.55rem;"><strong>Klienten-Radix-Resonanz:</strong>${radixHitsHtml}</div>
        </div>
      </div>
      <p class="muted" style="margin-top:0.65rem;font-size:0.82rem;">${esc(sw.disclaimer)}</p>
    `;
  }

  // --------------------------------------------------------------------------
  // 2. RENDER: BIODYNAMISCHER MOND (MARIA THUN)
  // --------------------------------------------------------------------------
  function drawBiodynamicWheelSvg(bm) {
    const svg = document.getElementById("bm-wheel-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const td = bm.today;
    const cx = 220, cy = 220, rOut = 185, rIn = 112;

    const defs = [
      { key: "fruit", label: "Wärme · Frucht", color: "#d97a62" },
      { key: "root", label: "Erde · Wurzel", color: "#8f7149" },
      { key: "flower", label: "Licht · Blüte", color: "#d4b272" },
      { key: "leaf", label: "Wasser · Blatt", color: "#79a885" },
    ];
    const signs = ["Wid", "Sti", "Zwi", "Kre", "Löw", "Jun", "Waa", "Sko", "Sch", "Ste", "Was", "Fis"];

    for (let i = 0; i < 12; i++) {
      const a0 = ((i * 30 - 90) * Math.PI) / 180;
      const a1 = (((i + 1) * 30 - 90) * Math.PI) / 180;
      const dDef = defs[i % 4];
      const x1 = cx + rOut * Math.cos(a0), y1 = cy + rOut * Math.sin(a0);
      const x2 = cx + rOut * Math.cos(a1), y2 = cy + rOut * Math.sin(a1);
      const x3 = cx + rIn * Math.cos(a1), y3 = cy + rIn * Math.sin(a1);
      const x4 = cx + rIn * Math.cos(a0), y4 = cy + rIn * Math.sin(a0);
      const isCur = td.constellation_key && signs[i].slice(0, 2).toLowerCase() === (td.constellation || "").slice(0, 2).toLowerCase();

      svg.appendChild(svgEl("path", {
        d: `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${rOut} ${rOut} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)} L ${x3.toFixed(1)} ${y3.toFixed(1)} A ${rIn} ${rIn} 0 0 0 ${x4.toFixed(1)} ${y4.toFixed(1)} Z`,
        fill: dDef.color,
        "fill-opacity": isCur ? "0.42" : "0.14",
        stroke: isCur ? "#e8cc92" : "rgba(212, 178, 114,0.3)",
        "stroke-width": isCur ? "1.8" : "0.8",
      }));

      const am = (a0 + a1) / 2;
      const rt = (rOut + rIn) / 2;
      const txt = svgEl("text", {
        x: (cx + rt * Math.cos(am)).toFixed(1),
        y: (cy + rt * Math.sin(am) + 4).toFixed(1),
        fill: isCur ? "#f4efe6" : "#b5aa9a",
        "text-anchor": "middle",
        "font-size": 11,
        "font-weight": isCur ? 700 : 500,
      });
      txt.textContent = signs[i];
      svg.appendChild(txt);
    }

    // Siderische Mondposition als Messing-Nadel
    const mRad = ((Number(td.sidereal_longitude || 0) - 90) * Math.PI) / 180;
    const mx = cx + (rOut - 8) * Math.cos(mRad);
    const my = cy + (rOut - 8) * Math.sin(mRad);
    svg.appendChild(svgEl("line", { x1: cx, y1: cy, x2: mx.toFixed(1), y2: my.toFixed(1), stroke: "#e8cc92", "stroke-width": 2 }));
    svg.appendChild(svgEl("circle", { cx: mx.toFixed(1), cy: my.toFixed(1), r: 5.5, fill: "#e8cc92", stroke: "#0e0c0a", "stroke-width": 1.5 }));

    // Zentrales Mondphasen-Medaillon
    svg.appendChild(svgEl("circle", { cx, cy, r: rIn - 14, fill: "#0e0e12", stroke: "rgba(212, 178, 114,0.35)" }));
    const t1 = svgEl("text", { x: cx, y: cy - 18, fill: td.color || "#e8cc92", "text-anchor": "middle", "font-size": 16, "font-weight": 700 });
    t1.textContent = td.impulse_label;
    const t2 = svgEl("text", { x: cx, y: cy + 4, fill: "#f4efe6", "text-anchor": "middle", "font-size": 12.5 });
    t2.textContent = `${td.constellation} (${td.deg_in_constellation}°)`;
    const t3 = svgEl("text", { x: cx, y: cy + 24, fill: "#b5aa9a", "text-anchor": "middle", "font-size": 10.5 });
    t3.textContent = `${td.phase.illumination_pct}% · ${td.hazards.vertical_cycle.is_ascending ? "↑ Steigmond" : "↓ Sinkmond"}`;
    svg.appendChild(t1);
    svg.appendChild(t2);
    svg.appendChild(t3);
  }

  function renderMoonMonthGrid(bm) {
    const grid = document.getElementById("bm-month-grid");
    if (!grid) return;
    const days = bm.month_days || [];
    const targetIso = bm.target_date;
    grid.innerHTML = days
      .map((d) => {
        const matchFilter =
          moonMonthFilter === "all"
            ? true
            : moonMonthFilter === "planting"
            ? !d.is_ascending && !d.is_disturbed
            : d.impulse_key === moonMonthFilter && !d.is_disturbed;
        const dimmed = moonMonthFilter !== "all" && !matchFilter ? "bm-day-dimmed" : "";
        const selected = d.date === targetIso ? "bm-day-selected" : "";
        const flags = [
          d.is_ascending ? "↑" : "↓",
          d.has_transition ? "⇄" : "",
          d.is_disturbed ? "⚠" : "",
        ].filter(Boolean).join(" ");
        return `
        <button type="button" class="bm-day-cell ${dimmed} ${selected}" data-date="${esc(d.date)}" style="border-top: 3px solid ${esc(d.color)};">
          <div class="bm-day-top"><span>${d.day}. ${esc(d.weekday_short)}</span><span class="bm-day-flags">${flags}</span></div>
          <div class="bm-day-imp" style="color:${esc(d.color)}">${esc(d.impulse_label.replace("tag", ""))}</div>
          <div class="bm-day-const">${esc(d.constellation)} · ${d.illumination_pct}%</div>
        </button>`;
      })
      .join("");

    grid.querySelectorAll(".bm-day-cell[data-date]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const inp = document.getElementById("bm-target-date");
        if (inp) inp.value = btn.dataset.date;
        document.getElementById("chart-form")?.requestSubmit();
      });
    });
  }

  function renderBiodynamicMoon(payload) {
    const bm = payload.biodynamic_moon || payload;
    lastMoonData = bm;
    const td = bm.today;
    const haz = td.hazards;
    const phase = td.phase;

    document.getElementById("bm-subheading").textContent = `${bm.target_date} · ${bm.system_label} · Zeitzone ${td.timezone}`;
    document.getElementById("bm-pills").innerHTML = `
      <span class="axis-pill" style="border-color:${esc(td.color)}">${esc(td.impulse_label)} · ${esc(td.constellation)}</span>
      <span class="axis-pill">${esc(phase.phase_name)} (${phase.illumination_pct}%)</span>
      <span class="axis-pill">${esc(haz.vertical_cycle.label)}</span>
    `;

    const warnHtml = haz.warnings.length
      ? haz.warnings.map((w) => `<div class="bm-warn-item ${w.severity === "warning" ? "warn-strong" : "warn-info"}"><strong>${esc(w.title)}:</strong> ${esc(w.detail)}</div>`).join("")
      : '<div class="bm-warn-item warn-ok"><strong>Freies Biodynamik-Fenster:</strong> Keine Knoten-, Perigäum- oder Finsternis-Sperrzeiten aktiv.</div>';

    document.getElementById("bm-hero-grid").innerHTML = `
      <div class="big-card">
        <div class="big-kicker">Tagesimpuls &amp; Wechselzeit</div>
        <div class="big-value" style="color:${esc(td.color)}">${esc(td.impulse_label)} (${esc(td.element)})</div>
        <div class="big-meta">${esc(td.day_rhythm_text)}</div>
      </div>
      <div class="big-card">
        <div class="big-kicker">Bahnverlauf &amp; Lichtphase</div>
        <div class="big-value">${haz.vertical_cycle.is_ascending ? "↑ Steigmond (Erntezeit)" : "↓ Sinkmond (Pflanzzeit)"}</div>
        <div class="big-meta">${esc(phase.cycle_direction)} · Mondalter ${phase.moon_age_days} Tage · Distanz ${haz.distance_km.toLocaleString("de-DE")} km</div>
      </div>
      <div class="big-card">
        <div class="big-kicker">Nächste Schwellen (Knoten / Erdnähe)</div>
        <div class="big-value">${haz.perigee_event ? `Perigäum in ${haz.perigee_event.days_diff} T.` : "Normalbahn"}</div>
        <div class="big-meta">${haz.node_event ? `${haz.node_event.kind} (${haz.node_event.local_time})` : "Kein Knoten-Durchgang ±24h"} · VoC: ${haz.void_of_course.is_void_of_course ? "Aktiv" : "Nein"}</div>
      </div>
    `;

    drawBiodynamicWheelSvg(bm);

    const nh = bm.client_natal_house;
    const nhCard = nh
      ? `<div class="cosmos-card"><h4>Persönliches Mond-Transithaus</h4><p><strong>${nh.natal_house}. Haus (${esc(nh.house_system)}):</strong> ${esc(nh.house_topic)}</p></div>`
      : "";

    document.getElementById("bm-practice-box").innerHTML = `
      <div class="bm-warnings-stack">${warnHtml}</div>
      <div class="cosmos-report-grid" style="margin-top:0.8rem;">
        <div class="cosmos-card"><h4>Garten &amp; Biodynamik (${esc(td.plant_parts)})</h4><p>${esc(td.practice.garden)}</p><p class="muted" style="margin-top:0.35rem;">${esc(haz.vertical_cycle.biodynamic_note)}</p></div>
        <div class="cosmos-card"><h4>Haushalt &amp; Ordnung</h4><p>${esc(td.practice.household)}</p></div>
        <div class="cosmos-card"><h4>Körper, Pflege &amp; Wellness</h4><p>${esc(td.practice.wellness)}</p></div>
        <div class="cosmos-card"><h4>Beratung &amp; Alltag</h4><p>${esc(td.practice.consulting)}</p></div>
        ${nhCard}
      </div>
    `;

    renderMoonMonthGrid(bm);
  }

  // --------------------------------------------------------------------------
  // 3. RENDER: BIORHYTHMUS & CHRONOBIOLOGIE
  // --------------------------------------------------------------------------
  function drawBiorhythmSvg(bc) {
    const svg = document.getElementById("bc-waves-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const series = bc.series_31d || [];
    const cycles = bc.today_cycles || [];
    if (!series.length) return;

    const W = 640, H = 250, padL = 38, padR = 14, padT = 18, padB = 30;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const zeroY = padT + plotH / 2;

    // Nulllinie & ±100% Linien
    [100, 50, 0, -50, -100].forEach((v) => {
      const y = zeroY - (v / 100) * (plotH / 2);
      svg.appendChild(svgEl("line", {
        x1: padL, y1: y, x2: W - padR, y2: y,
        stroke: v === 0 ? "rgba(212, 178, 114,0.55)" : "rgba(244, 239, 230,0.08)",
        "stroke-dasharray": v === 0 ? "none" : "2 3",
      }));
      const lbl = svgEl("text", { x: padL - 6, y: y + 3, fill: "#8e8374", "text-anchor": "end", "font-size": 9 });
      lbl.textContent = `${v}%`;
      svg.appendChild(lbl);
    });

    // Zieldatum-Marker (offset === 0)
    const todayIdx = series.findIndex((s) => s.offset === 0);
    if (todayIdx >= 0) {
      const tx = padL + (todayIdx / (series.length - 1)) * plotW;
      svg.appendChild(svgEl("line", { x1: tx, y1: padT, x2: tx, y2: padT + plotH, stroke: "#e8cc92", "stroke-width": 1.4, "stroke-dasharray": "4 3" }));
      const tl = svgEl("text", { x: tx, y: padT - 4, fill: "#e8cc92", "text-anchor": "middle", "font-size": 9.5, "font-weight": 700 });
      tl.textContent = "Zieltag";
      svg.appendChild(tl);
    }

    cycles.forEach((cyc) => {
      const pts = series.map((row, idx) => {
        const x = padL + (idx / (series.length - 1)) * plotW;
        const val = Number(row.values?.[cyc.key] ?? 0);
        const y = zeroY - (val / 100) * (plotH / 2);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      });
      svg.appendChild(svgEl("polyline", {
        points: pts.join(" "),
        fill: "none",
        stroke: cyc.color,
        "stroke-width": ["physical", "emotional", "intellectual", "intuitive"].includes(cyc.key) ? 2.1 : 1.3,
        "stroke-dasharray": ["physical", "emotional", "intellectual", "intuitive"].includes(cyc.key) ? "none" : "4 3",
        opacity: "0.92",
      }));

      // Kritische Nulldurchgänge markieren
      series.forEach((row, idx) => {
        if ((row.critical_keys || []).includes(cyc.key)) {
          const x = padL + (idx / (series.length - 1)) * plotW;
          const val = Number(row.values?.[cyc.key] ?? 0);
          const y = zeroY - (val / 100) * (plotH / 2);
          const d = svgEl("circle", { cx: x.toFixed(1), cy: y.toFixed(1), r: 3.6, fill: "#0e0c0a", stroke: cyc.color, "stroke-width": 2 });
          const title = svgEl("title");
          title.textContent = `Kritischer Übergang ${cyc.name} am ${row.date}`;
          d.appendChild(title);
          svg.appendChild(d);
        }
      });
    });

    // Datums-Achse
    series.forEach((row, idx) => {
      if (idx % 5 === 0 || idx === series.length - 1) {
        const x = padL + (idx / (series.length - 1)) * plotW;
        const lbl = svgEl("text", { x: x.toFixed(1), y: H - 8, fill: "#8e8374", "text-anchor": "middle", "font-size": 8.5 });
        lbl.textContent = row.day_label;
        svg.appendChild(lbl);
      }
    });
  }

  function drawChronoClockSvg(chrono) {
    const svg = document.getElementById("bc-chrono-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const prof = chrono?.profile;
    if (!prof || !Array.isArray(prof.energy_curve_24h)) return;

    const cx = 180, cy = 180, rMax = 135, rBase = 48;
    [25, 50, 75, 100].forEach((pct) => {
      const r = rBase + ((rMax - rBase) * pct) / 100;
      svg.appendChild(svgEl("circle", { cx, cy, r: r.toFixed(1), fill: "none", stroke: "rgba(244, 239, 230,0.08)", "stroke-dasharray": "2 3" }));
    });

    const pts = prof.energy_curve_24h.map((val, hr) => {
      const ang = ((hr / 24) * 360 - 90) * (Math.PI / 180);
      const r = rBase + ((rMax - rBase) * Number(val)) / 100;
      return `${(cx + r * Math.cos(ang)).toFixed(1)},${(cy + r * Math.sin(ang)).toFixed(1)}`;
    });
    svg.appendChild(svgEl("polygon", {
      points: pts.join(" "),
      fill: prof.color || "#d4b272",
      "fill-opacity": "0.24",
      stroke: prof.color || "#e8cc92",
      "stroke-width": 2,
    }));

    for (let hr = 0; hr < 24; hr += 3) {
      const ang = ((hr / 24) * 360 - 90) * (Math.PI / 180);
      const lx = cx + (rMax + 18) * Math.cos(ang);
      const ly = cy + (rMax + 18) * Math.sin(ang) + 4;
      const lbl = svgEl("text", { x: lx.toFixed(1), y: ly.toFixed(1), fill: "#b5aa9a", "text-anchor": "middle", "font-size": 10 });
      lbl.textContent = `${String(hr).padStart(2, "0")}h`;
      svg.appendChild(lbl);
    }

    const t1 = svgEl("text", { x: cx, y: cy - 4, fill: "#f4efe6", "text-anchor": "middle", "font-size": 15, "font-weight": 700 });
    t1.textContent = prof.name;
    const t2 = svgEl("text", { x: cx, y: cy + 14, fill: "#b5aa9a", "text-anchor": "middle", "font-size": 9.5 });
    t2.textContent = "24h-Kurve";
    svg.appendChild(t1);
    svg.appendChild(t2);
  }

  function renderBiorhythmChrono(payload) {
    const bc = payload.biorhythm_chrono || payload;
    const prof = bc.chronobiology?.profile || {};
    document.getElementById("bc-subheading").textContent =
      `Geburtsdatum ${bc.birth_date} · Zieldatum ${bc.target_date} · Lebenstag ${bc.days_lived.toLocaleString("de-DE")} · Chronotyp ${prof.name || "Bär"}`;

    document.getElementById("bc-pills").innerHTML = `
      <span class="axis-pill">Gesamt-Biorhythmus: ${bc.overall_primary_pct >= 0 ? "+" : ""}${bc.overall_primary_pct}%</span>
      <span class="axis-pill">Kritische Übergänge heute: ${bc.critical_count}</span>
      <span class="axis-pill">Chronotyp: ${esc(prof.name)} (${esc(bc.chronobiology?.mode === "assessment" ? "Test" : "Preset")})</span>
    `;

    document.getElementById("bc-hero-grid").innerHTML = bc.today_cycles
      .slice(0, 4)
      .map(
        (c) => `
      <div class="big-card" style="border-top: 3px solid ${esc(c.color)};">
        <div class="big-kicker">${esc(c.name)} (${c.period} T.)</div>
        <div class="big-value" style="color:${esc(c.color)}">${c.value_pct >= 0 ? "+" : ""}${c.value_pct}%</div>
        <div class="big-meta">${esc(c.phase_label)} · Nächster Wechsel in ${c.days_to_next_zero} T.</div>
      </div>`
      )
      .join("");

    document.getElementById("bc-legend").innerHTML = bc.today_cycles
      .map(
        (c) => `<span class="bio-legend-pill" style="border-color:${esc(c.color)};color:${esc(c.color)}">● ${esc(c.name)} (${c.period}T): ${c.value_pct >= 0 ? "+" : ""}${c.value_pct}%</span>`
      )
      .join("");

    drawBiorhythmSvg(bc);
    drawChronoClockSvg(bc.chronobiology);

    const partner = bc.partner_compatibility;
    const partnerHtml = partner
      ? `<div class="cosmos-card">
           <h4>Partner-Resonanz (${esc(partner.partner_birth_date)}) · ${partner.overall_harmony_pct}%</h4>
           <p>${esc(partner.rating)}</p>
           <div class="partner-bars">${partner.cycles
             .map(
               (s) => `<div class="pbar-row"><span>${esc(s.name)}</span><div class="pbar-track"><div class="pbar-fill" style="width:${s.harmony_pct}%;background:${esc(s.color)}"></div></div><span>${s.harmony_pct}%</span></div>`
             )
             .join("")}</div>
         </div>`
      : "";

    const sect = bc.astro_sect;
    const sectHtml = sect
      ? `<div class="cosmos-card"><h4>Astro-Sekten-Brücke</h4><p><strong>${esc(sect.sect)}</strong> (${sect.sun_house}. Haus · Dom. Element ${esc(sect.dominant_element)})</p><p class="muted">${esc(sect.reflection)}</p></div>`
      : "";

    document.getElementById("bc-details-box").innerHTML = `
      <div class="cosmos-report-grid">
        <div class="cosmos-card">
          <h4>Chronotyp ${esc(prof.name)} · ${esc(prof.subtitle)}</h4>
          <p><strong>Beratungsfenster:</strong> ${esc(prof.peak_consulting)} · <strong>Deep Work:</strong> ${esc(prof.peak_focus)}</p>
          <p><strong>Wach / Schlaf:</strong> ${esc(prof.wake_window)} / ${esc(prof.sleep_window)} · <strong>Koffein-Cutoff:</strong> ${esc(prof.caffeine_cutoff)}</p>
          <p><strong>Berater-Tipp:</strong> ${esc(prof.consulting_tips)}</p>
        </div>
        <div class="cosmos-card">
          <h4>Nächste Power- &amp; Kritische Tage</h4>
          <p><strong>Power-Tage (≥3 Zyklen hoch):</strong> ${(bc.power_days || []).slice(0, 3).map((d) => `${d.date} (${d.score > 0 ? "+" : ""}${d.score}%)`).join(", ") || "Keine im 23T-Fenster"}</p>
          <p><strong>Kritische Übergänge:</strong> ${(bc.upcoming_critical || []).slice(0, 4).map((d) => `${d.date} (${d.cycles.join("/")})`).join(", ") || "Keine"}</p>
        </div>
        ${partnerHtml}
        ${sectHtml}
      </div>
      <p class="muted" style="margin-top:0.6rem;font-size:0.82rem;">${esc(bc.scientific_note)}</p>
    `;
  }

  // --------------------------------------------------------------------------
  // 4. RENDER: KOSMISCH-BIOLOGISCHER BERATER-KOMPASS
  // --------------------------------------------------------------------------
  function drawCompassTriadSvg(cc) {
    const svg = document.getElementById("cc-triad-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 190, cy = 180, r = 128;
    const l = cc.layers || {};
    const items = [
      { label: "Kosmos", score: Number(l.cosmos?.score || 70), angle: -90, color: "#6e9bbf" },
      { label: "Mond", score: Number(l.moon?.score || 75), angle: 30, color: "#79a885" },
      { label: "Bio/Chrono", score: Number(l.bio?.score || 72), angle: 150, color: "#d4b272" },
    ];

    [33, 66, 100].forEach((pct) => {
      const rr = (r * pct) / 100;
      svg.appendChild(svgEl("circle", { cx, cy, r: rr.toFixed(1), fill: "none", stroke: "rgba(244, 239, 230,0.09)", "stroke-dasharray": "2 3" }));
    });

    const polyPts = items.map((it) => {
      const rad = (it.angle * Math.PI) / 180;
      const rr = (r * it.score) / 100;
      return `${(cx + rr * Math.cos(rad)).toFixed(1)},${(cy + rr * Math.sin(rad)).toFixed(1)}`;
    });

    items.forEach((it) => {
      const rad = (it.angle * Math.PI) / 180;
      const ax = cx + r * Math.cos(rad);
      const ay = cy + r * Math.sin(rad);
      svg.appendChild(svgEl("line", { x1: cx, y1: cy, x2: ax.toFixed(1), y2: ay.toFixed(1), stroke: "rgba(212, 178, 114,0.3)" }));
      const lx = cx + (r + 22) * Math.cos(rad);
      const ly = cy + (r + 22) * Math.sin(rad) + 4;
      const lbl = svgEl("text", { x: lx.toFixed(1), y: ly.toFixed(1), fill: it.color, "text-anchor": "middle", "font-size": 11, "font-weight": 700 });
      lbl.textContent = `${it.label} (${it.score.toFixed(0)})`;
      svg.appendChild(lbl);
    });

    svg.appendChild(svgEl("polygon", { points: polyPts.join(" "), fill: "rgba(212, 178, 114,0.22)", stroke: "#e8cc92", "stroke-width": 2 }));
    const centerBg = svgEl("circle", { cx, cy, r: 34, fill: "#0e0e12", stroke: "rgba(212, 178, 114,0.5)" });
    const centerVal = svgEl("text", { x: cx, y: cy + 5, fill: "#e8cc92", "text-anchor": "middle", "font-size": 19, "font-weight": 700 });
    centerVal.textContent = `${Math.round(cc.overall_score)}`;
    svg.appendChild(centerBg);
    svg.appendChild(centerVal);
  }

  function renderCosmicCompass(payload) {
    const cc = payload.cosmic_compass || payload;
    lastCompassData = payload;

    const ps = loadPracticeSettings();
    const printHead = document.getElementById("cc-print-header");
    if (printHead) {
      printHead.innerHTML = `
        <div class="print-brand">${esc(ps.practiceName || "Himmelsarchiv · Astrologische & Ganzheitliche Beratung")}</div>
        <div class="print-meta">${esc(cc.client_name || "Klienten-Briefing")} · ${esc(cc.target_date)}${ps.practiceContact ? ` · ${esc(ps.practiceContact)}` : ""}</div>
      `;
    }

    document.getElementById("cc-subheading").textContent =
      `Synthese für ${cc.target_date}${cc.client_name ? ` · Klient:in ${cc.client_name}` : ""} · ${cc.regime}`;

    document.getElementById("cc-pills").innerHTML = `
      <span class="axis-pill">Resonanz: ${cc.overall_score}/100 (${esc(cc.regime)})</span>
      <span class="axis-pill">Beratungsfenster: ${esc(cc.optimal_consulting_window?.time_window)}</span>
      <span class="axis-pill">${cc.exclude_biorhythm_in_handout ? "Evidenz-/Astronomie-Fokus" : "Inkl. Biorhythmus-Reflexion"}</span>
    `;

    const l = cc.layers || {};
    document.getElementById("cc-hero-grid").innerHTML = `
      <div class="big-card">
        <div class="big-kicker">1. Kosmos &amp; Geomagnetik</div>
        <div class="big-value">${l.cosmos?.score}/100 · Kp ${l.cosmos?.kp_current}</div>
        <div class="big-meta">${esc(l.cosmos?.level)} · Flare-Peak ${esc(l.cosmos?.flare_peak)}</div>
      </div>
      <div class="big-card">
        <div class="big-kicker">2. Mond &amp; Biodynamik</div>
        <div class="big-value">${l.moon?.score}/100 · ${esc(l.moon?.impulse)}</div>
        <div class="big-meta">${esc(l.moon?.phase)} · ${esc(l.moon?.vertical)}</div>
      </div>
      <div class="big-card">
        <div class="big-kicker">3. Bio &amp; Chronotyp (${esc(l.bio?.chronotype)})</div>
        <div class="big-value">${l.bio?.score}/100 · ${esc(cc.optimal_consulting_window?.time_window)}</div>
        <div class="big-meta">${l.bio?.overall_pct !== null ? `Biorhythmus Ø ${l.bio.overall_pct >= 0 ? "+" : ""}${l.bio.overall_pct}%` : "Chronobiologie-Basis (ohne Geburtsdatum)"}</div>
      </div>
    `;

    drawCompassTriadSvg(cc);

    const win = cc.optimal_consulting_window || {};
    document.getElementById("cc-briefing-box").innerHTML = `
      <div class="cosmos-card">
        <h4>Sitzungs-Leitfaden${cc.client_question ? ` · Fokus: „${esc(cc.client_question)}“` : ""}</h4>
        <p><strong>Bestes Zeitfenster heute:</strong> ${esc(win.time_window)} (Chronotyp ${esc(win.chronotype_name)})</p>
        <p><strong>Gesprächstempo:</strong> ${esc(win.session_pace)}</p>
        <p><strong>Mond-Beratungsimpuls:</strong> ${esc(win.moon_guidance)}</p>
        <h4 style="margin-top:0.75rem;">3 Reflexionsfragen für die Sitzung</h4>
        <ol class="compact-bullets">${(cc.reflection_questions || []).map((q) => `<li>${esc(q)}</li>`).join("")}</ol>
      </div>
    `;

    document.querySelector("#cc-matrix-table tbody").innerHTML = (cc.matrix_7d || [])
      .map(
        (d) => `
      <tr>
        <td><strong>${esc(d.weekday_short)}</strong> ${esc(d.date)}</td>
        <td>${esc(d.moon_impulse)}${d.first_transition ? ` <small class="muted">(ab ${esc(d.first_transition)})</small>` : ""}${d.is_disturbed ? ' <span class="badge-warn">⚠ Störfenster</span>' : ""}</td>
        <td>${d.kp_forecast_max !== null ? `Kp ≤ ${d.kp_forecast_max}` : "—"}</td>
        <td>${d.bio_avg_pct !== null ? `${d.bio_avg_pct >= 0 ? "+" : ""}${d.bio_avg_pct}%${d.bio_critical_count ? ` (⚠ ${d.bio_critical_count})` : ""}` : "—"}</td>
        <td><strong>${d.timing_score}/100</strong> · ${esc(d.recommendation)}</td>
      </tr>`
      )
      .join("");
  }

  return {
    initCosmosBioControls,
    getSpaceWeatherPayload,
    getBiodynamicMoonPayload,
    getBiorhythmChronoPayload,
    getCosmicCompassPayload,
    renderSpaceWeather,
    renderBiodynamicMoon,
    renderBiorhythmChrono,
    renderCosmicCompass,
  };
})();
