"use strict";

/**
 * Modul-Renderer für Klassisch, Psychologisch, Karmisch, Huber, Horary, Human Design, BaZi & Feng Shui.
 */
window.PortalModules = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";

  const BAZI_COLORS = {
    Holz: "#79a885",
    Feuer: "#d97a62",
    Erde: "#d4b272",
    Metall: "#ddd5c7",
    Wasser: "#6e9bbf",
  };

  const CENTER_POS = {
    head: { x: 210, y: 52, shape: "tri-up", color: "#f0c96b", label: "Kopf" },
    ajna: { x: 210, y: 128, shape: "tri-down", color: "#79a885", label: "Ajna" },
    throat: { x: 210, y: 212, shape: "rect", color: "#c98a5b", label: "Kehle" },
    g: { x: 210, y: 304, shape: "diamond", color: "#ecc26c", label: "G" },
    heart: { x: 305, y: 334, shape: "tri-small", color: "#e86f7c", label: "Herz" },
    spleen: { x: 86, y: 404, shape: "tri-right", color: "#b5895a", label: "Milz" },
    sacral: { x: 210, y: 408, shape: "rect", color: "#e0635c", label: "Sakral" },
    solar_plexus: { x: 334, y: 404, shape: "tri-left", color: "#d99252", label: "Emotion" },
    root: { x: 210, y: 504, shape: "rect", color: "#9a7357", label: "Wurzel" },
  };

  const CENTER_LINKS = [
    ["head", "ajna"], ["ajna", "throat"], ["throat", "g"], ["throat", "spleen"],
    ["throat", "sacral"], ["throat", "heart"], ["throat", "solar_plexus"],
    ["g", "spleen"], ["g", "sacral"], ["g", "heart"],
    ["heart", "spleen"], ["heart", "solar_plexus"],
    ["spleen", "sacral"], ["spleen", "root"],
    ["sacral", "solar_plexus"], ["sacral", "root"], ["solar_plexus", "root"],
  ];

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

  function formatDateHeader(inp, meta) {
    const loc = inp.location_label ? `${inp.location_label} · ` : "";
    const d = `${String(inp.day).padStart(2, "0")}.${String(inp.month).padStart(2, "0")}.${inp.year}`;
    const t = `${String(inp.hour).padStart(2, "0")}:${String(inp.minute).padStart(2, "0")}`;
    return `${loc}${d} · ${t} Uhr (${meta.dst_status}, UTC${meta.utc_offset})`;
  }

  function renderAxesBadges(elId, angles, keys = ["AC", "MC", "DC", "IC"]) {
    const el = document.getElementById(elId);
    if (!el) return;
    el.innerHTML = keys
      .filter((k) => angles[k])
      .map((k) => `<span class="axis-pill">${esc(k)}: ${esc(angles[k].dms)} ${esc(angles[k].sign_symbol)}</span>`)
      .join("");
  }

  function renderAspectTableRows(tbodySelector, aspects, includeNature = false, options = {}) {
    const tbody = document.querySelector(tbodySelector);
    if (!tbody) return;
    if (!aspects || !aspects.length) {
      tbody.innerHTML = `<tr><td colspan="${includeNature ? 4 : 3}" class="muted">Keine Aspekte im gewählten Filter / Orbis.</td></tr>`;
      return;
    }
    const clickable = typeof options.onRowClick === "function";
    tbody.innerHTML = aspects
      .map((a, idx) => {
        const motionLabel =
          a.motion === "exact" ? "Exakt" : a.motion === "applying" ? "Zulaufend (App.)" : "Ablaufend (Sep.)";
        const colorCls = `aspect-${esc(a.huber_color || "gelb")}`;
        return `
          <tr${clickable ? ` class="planet-row-interactive" data-asp-idx="${idx}"` : ""}>
            <td>
              <strong>${esc(a.planet_a_symbol)} ${esc(a.planet_a)}</strong>
              <span class="aspect-badge ${colorCls}">${esc(a.symbol)} ${esc(a.name)}</span>
              <strong>${esc(a.planet_b_symbol)} ${esc(a.planet_b)}</strong>
            </td>
            <td class="mono">${a.angle}° (Orbis ${Number(a.orb).toFixed(2)}°)</td>
            <td>${esc(motionLabel)}</td>
            ${includeNature ? `<td class="muted">${esc(a.nature || "")}</td>` : ""}
          </tr>
        `;
      })
      .join("");
    if (clickable) {
      tbody.querySelectorAll("tr[data-asp-idx]").forEach((tr) => {
        tr.addEventListener("click", () => {
          const item = aspects[Number(tr.dataset.aspIdx)];
          if (item) options.onRowClick(item, Number(tr.dataset.aspIdx));
        });
      });
    }
  }

  function renderPatternCards(containerId, patterns, options = {}) {
    const box = document.getElementById(containerId);
    if (!box) return;
    if (!patterns || !patterns.length) {
      box.innerHTML = `<div class="guide-card"><strong>Keine geschlossenen Aspektfiguren</strong><p>Die Planeten wirken über einzelne Haupt- und Nebenaspekte statt über mehrteilige Figuren.</p></div>`;
      return;
    }
    const interactive = typeof options.onSelect === "function";
    const activeKeysJson = options.activeKeys ? JSON.stringify(options.activeKeys) : "";
    box.innerHTML = patterns
      .map((pt, idx) => {
        const isAct = interactive && activeKeysJson && JSON.stringify(pt.planet_keys || []) === activeKeysJson;
        if (interactive) {
          return `
            <button type="button" class="guide-card pattern-card-interactive${isAct ? " is-active" : ""}" data-pat-idx="${idx}">
              <strong>${/yod/i.test(pt.type) ? "✦ " : "◈ "}${esc(pt.type)} (${esc(pt.huber_color)})</strong>
              <p>${esc((pt.planet_names || []).join(" · "))}${pt.apex_name ? ` — Apex: <code>${esc(pt.apex_name)}</code>` : ""}</p>
              <p style="margin-top:3px;">${esc(pt.description)}</p>
            </button>
          `;
        }
        return `
          <div class="guide-card">
            <strong>${esc(pt.type)} (${esc(pt.huber_color)})</strong>
            <p>${esc((pt.planet_names || []).join(" · "))}${pt.apex_name ? ` — Apex: <code>${esc(pt.apex_name)}</code>` : ""}</p>
            <p style="margin-top:3px;">${esc(pt.description)}</p>
          </div>
        `;
      })
      .join("");
    if (interactive) {
      box.querySelectorAll(".pattern-card-interactive[data-pat-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const idx = Number(btn.dataset.patIdx);
          options.onSelect(patterns[idx], idx);
        });
      });
    }
  }

  function renderTraditional(payload) {
    const tr = payload.traditional;
    const inp = payload.input;
    const meta = payload.metadata;
    const prof = tr.annual_profection;
    const lot = tr.lot_of_fortune;

    document.getElementById("trad-heading").textContent = inp.name
      ? `Klassische Astrologie · ${inp.name}`
      : "Klassische / Traditionelle Astrologie";
    document.getElementById("trad-subheading").textContent =
      `${formatDateHeader(inp, meta)} · ${tr.house_system_name}`;

    document.getElementById("trad-pills").innerHTML = `
      <span class="axis-pill">${esc(tr.sect)}</span>
      <span class="axis-pill">Sect-Licht: ${esc(tr.sect_light)}</span>
      <span class="axis-pill">Profektion ${prof.target_year}: Haus ${prof.profected_house}</span>
    `;

    document.getElementById("trad-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Sect &amp; Tageslicht</h3><span class="pillar-badge">${esc(tr.sect_light)}</span></div>
        <div class="pillar-pos">${esc(tr.sect)}</div>
        <p>Bei einer ${tr.is_day_chart ? "Taggeburt" : "Nachtgeburt"} führen ${tr.is_day_chart ? "Sonne, Jupiter & Saturn" : "Mond, Venus & Mars"} das Temperament und die Triplizitäten an.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Glückspunkt (⊗)</h3><span class="pillar-badge">Haus ${lot.geometric_house}</span></div>
        <div class="pillar-pos">${esc(lot.formatted)} · ${esc(lot.formula)}</div>
        <p>Dispositor ist <strong>${esc(lot.dispositor_name)}</strong>. Zeigt materiellen und körperlichen Lebensfluss.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Jahresprofektion (${prof.target_year})</h3><span class="pillar-badge">${esc(prof.time_lord_symbol)} ${esc(prof.time_lord_name)}</span></div>
        <div class="pillar-pos">Alter ${prof.age} · Haus ${prof.profected_house} (${esc(prof.profected_sign)})</div>
        <p>Jahresherrscher <strong>${esc(prof.time_lord_name)}</strong> steht in ${esc(prof.time_lord_position)} (Haus ${prof.time_lord_house}, Würde ${prof.time_lord_score >= 0 ? "+" : ""}${prof.time_lord_score}).</p>
      </div>
    `;

    renderAxesBadges("trad-axes-badges", tr.angles);
    window.renderPortalRadix(
      { ...tr, metadata: meta },
      {
        svgId: "trad-radix-svg",
        tooltipId: "trad-radix-tooltip",
        showAspects: true,
        colorMode: "standard",
        showMinor: false,
        extraMarkers: [{ key: "fortune", name: "Glückspunkt", symbol: "⊗", longitude: lot.longitude, formatted: lot.formatted, color: "#79a885" }],
      }
    );

    document.querySelector("#trad-dignities-table tbody").innerHTML = tr.planets
      .map((p) => {
        const d = p.dignity;
        const badges = [...d.dignities, ...d.debilities].join(", ");
        const cls = d.score > 0 ? "aspect-gruen" : d.score < 0 ? "aspect-rot" : "aspect-gelb";
        return `
          <tr>
            <td><strong>${esc(p.symbol)} ${esc(p.name)}</strong>${p.is_retrograde ? ' <span class="retro-badge">R</span>' : ""}</td>
            <td><div>${esc(p.formatted)}</div><div class="muted">Haus ${p.geometric_house}</div></td>
            <td style="font-size:0.8rem;">${esc(badges)}</td>
            <td><span class="aspect-badge ${cls}">${d.score >= 0 ? "+" : ""}${d.score}</span></td>
            <td>${esc(d.dispositor_name)}</td>
          </tr>
        `;
      })
      .join("");

    const recBox = document.getElementById("trad-receptions-box");
    recBox.innerHTML = tr.mutual_receptions.length
      ? tr.mutual_receptions
          .map((r) => `<div class="guide-card"><strong>${esc(r.planet_a)} ↔ ${esc(r.planet_b)}</strong><p>${esc(r.type)}</p></div>`)
          .join("")
      : `<div class="guide-card"><strong>Keine gegenseitige Rezeption</strong><p>Kein klassisches Planetenpaar tauscht gleichzeitig Domizil oder Erhöhung.</p></div>`;

    renderAspectTableRows("#trad-aspects-table tbody", tr.aspects, false);
  }

  function renderPsychological(payload) {
    const ps = payload.psychological;
    const inp = payload.input;
    const meta = payload.metadata;
    const el = ps.element_balance;
    const mod = ps.modality_balance;
    const hemi = ps.hemispheres;

    document.getElementById("psych-heading").textContent = inp.name
      ? `Psychologische Astrologie · ${inp.name}`
      : "Psychologische Astrologie (C. G. Jung)";
    document.getElementById("psych-subheading").textContent =
      `${formatDateHeader(inp, meta)} · Fokus: ${ps.focus_topic_label}`;

    document.getElementById("psych-pills").innerHTML = `
      <span class="axis-pill">Dominant: ${esc(el.dominant.join(", "))}</span>
      <span class="axis-pill">Wachstum (Inferior): ${esc(el.inferior.join(", "))}</span>
      <span class="axis-pill">Modalität: ${esc(mod.dominant.join(", "))}</span>
    `;

    document.getElementById("psych-balance-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Elemente nach C. G. Jung</h3><span class="pillar-badge">${esc(el.dominant.join(" / "))}</span></div>
        <div class="pillar-pos">Feuer ${el.counts.Feuer} · Erde ${el.counts.Erde} · Luft ${el.counts.Luft} · Wasser ${el.counts.Wasser}</div>
        <p>Deine schwächste Funktion (<strong>${esc(el.inferior.join(", "))}</strong>) markiert das unbewusste Entwicklungspotenzial zur Ganzheit.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Modalitäten (Dynamik)</h3><span class="pillar-badge">${esc(mod.dominant.join(" / "))}</span></div>
        <div class="pillar-pos">Kardinal ${mod.counts.Kardinal} · Fix ${mod.counts.Fix} · Veränderlich ${mod.counts.Veränderlich}</div>
        <p>Zeigt deinen bevorzugten Handlungsmodus zwischen Initiative (Kardinal), Ausdauer (Fix) und Anpassung (Veränderlich).</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Hemisphären-Balance</h3><span class="pillar-badge">Ost ${hemi.ost} / West ${hemi.west}</span></div>
        <div class="pillar-pos">Süd ${hemi.sued} (oben) · Nord ${hemi.nord} (unten)</div>
        <p>${esc(hemi.east_west_summary)}. ${esc(hemi.south_north_summary)}.</p>
      </div>
    `;

    renderAxesBadges("psych-axes-badges", ps.angles);
    window.renderPortalRadix(
      { ...ps, metadata: meta },
      { svgId: "psych-radix-svg", tooltipId: "psych-radix-tooltip", showAspects: true, colorMode: "standard", showMinor: true }
    );

    document.getElementById("psych-archetypes-list").innerHTML = ps.archetypes
      .map((a) => `<div class="guide-card"><strong>${esc(a.archetype)}</strong><p><code>${esc(a.placement)}</code></p><p style="margin-top:3px;">${esc(a.meaning)}</p></div>`)
      .join("");
    renderPatternCards("psych-patterns-list", ps.aspect_patterns);
  }

  function renderKarmic(payload) {
    const km = payload.karmic;
    const inp = payload.input;
    const meta = payload.metadata;
    const na = km.nodal_axis;
    const pe = km.pluto_evolution;
    const vx = km.karmic_keys.vertex;
    const retro = km.retrograde_analysis;

    document.getElementById("karmic-heading").textContent = inp.name
      ? `Karmische Astrologie · ${inp.name}`
      : "Karmische & Evolutionäre Astrologie";
    document.getElementById("karmic-subheading").textContent =
      `${formatDateHeader(inp, meta)} · ${km.node_type_label}`;

    document.getElementById("karmic-pills").innerHTML = `
      <span class="axis-pill">☊ ${esc(na.north_node.sign)} (H${na.north_node.interpretation_house})</span>
      <span class="axis-pill">☋ ${esc(na.south_node.sign)} (H${na.south_node.interpretation_house})</span>
      <span class="axis-pill">Rückläufig: ${retro.count} / ${retro.total_planets}</span>
    `;

    document.getElementById("karmic-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Mondknotenachse</h3><span class="pillar-badge">${esc(km.node_type_label)}</span></div>
        <div class="pillar-pos">☊ Nord: ${esc(na.north_node.formatted)} (H${na.north_node.interpretation_house})<br/>☋ Süd: ${esc(na.south_node.formatted)} (H${na.south_node.interpretation_house})</div>
        <p>Herrscher: <strong>${esc(na.north_ruler.name)}</strong> (${esc(na.north_ruler.position)}) · Herkunft-Herrscher: <strong>${esc(na.south_ruler.name)}</strong>.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Pluto &amp; Polaritätspunkt</h3><span class="pillar-badge">Evolution</span></div>
        <div class="pillar-pos">♇ Pluto: ${esc(pe.pluto.formatted)} (H${pe.pluto.interpretation_house})<br/>♇* Ziel: ${esc(pe.polarity_point.formatted)} (H${pe.polarity_point.interpretation_house})</div>
        <p>Der Polaritätspunkt (180° gegenüber Pluto) zeigt das evolutionäre Gegengewicht zur Seelenprägung.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Vertex &amp; Schlüsselpunkte</h3><span class="pillar-badge">Vx H${vx.interpretation_house}</span></div>
        <div class="pillar-pos">Vertex: ${esc(vx.formatted)} · Chiron: ${esc(km.karmic_keys.chiron.formatted)}</div>
        <p>Saturn in ${esc(km.karmic_keys.saturn.sign)} (H${km.karmic_keys.saturn.interpretation_house}) und Lilith in ${esc(km.karmic_keys.lilith.sign)} (H${km.karmic_keys.lilith.interpretation_house}).</p>
      </div>
    `;

    renderAxesBadges("karmic-axes-badges", km.angles, ["AC", "MC", "DC", "IC", "Vertex"]);
    window.renderPortalRadix(
      { ...km, metadata: meta },
      {
        svgId: "karmic-radix-svg",
        tooltipId: "karmic-radix-tooltip",
        showAspects: true,
        colorMode: "standard",
        showMinor: true,
        extraMarkers: [
          { key: "south_node", name: "Südknoten", symbol: "☋", longitude: na.south_node.longitude, formatted: na.south_node.formatted, color: "#a68ec2" },
          { key: "vertex", name: "Vertex", symbol: "Vx", longitude: vx.longitude, formatted: vx.formatted, color: "#79a885" },
        ],
      }
    );

    const retroBox = document.getElementById("karmic-retro-list");
    retroBox.innerHTML = retro.planets.length
      ? retro.planets
          .map((r) => `<div class="guide-card"><strong>${esc(r.symbol)} ${esc(r.name)} (R) · ${esc(r.sign)}, Haus ${r.house}</strong><p>Verinnerlichte Seelenkraft (${r.speed}°/Tag): Reifung durch eigene Reflexion statt äußerem Tempo.</p></div>`)
          .join("")
      : `<div class="guide-card"><strong>Alle Planeten direktläufig</strong><p>Keiner der klassischen/äußeren Planeten steht rückläufig — direkte Ausrichtung nach vorn.</p></div>`;

    renderAspectTableRows("#karmic-aspects-table tbody", km.aspects, false);
  }

  function renderHuber(payload) {
    const hb = payload.huber;
    const inp = payload.input;
    const meta = payload.metadata;
    const ap = hb.age_point;
    const asum = hb.aspect_summary;
    const cols = asum.counts_by_color || {};

    document.getElementById("huber-heading").textContent = inp.name
      ? `Huber-Schule (API) · ${inp.name}`
      : "Huber-Schule (API) · Alterspunkt & Aspektbild";
    document.getElementById("huber-subheading").textContent =
      `${formatDateHeader(inp, meta)} · Koch-Häuser · Ziel ${ap.target_date}`;

    document.getElementById("huber-pills").innerHTML = `
      <span class="axis-pill">Alterspunkt: Haus ${ap.house} (${ap.age_years} J.)</span>
      <span class="axis-pill">Rot ${cols.rot || 0} · Blau ${cols.blau || 0} · Grün ${cols.gruen || 0}</span>
      <span class="axis-pill">${esc(asum.coherence_label)}</span>
    `;

    document.getElementById("huber-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Alterspunkt (AP)</h3><span class="pillar-badge">Haus ${ap.house} · Zyklus ${ap.cycle_number}</span></div>
        <div class="pillar-pos">${esc(ap.formatted)} · Alter ${ap.age_years} Jahre</div>
        <p>${esc(ap.zone)} · noch <strong>${ap.years_until_next_house} Jahre</strong> bis zur nächsten Koch-Hausspitze.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Rot / Blau / Grün-Bilanz</h3><span class="pillar-badge">${asum.total} Aspekte</span></div>
        <div class="pillar-pos">Rot: ${cols.rot || 0} · Blau: ${cols.blau || 0} · Grün: ${cols.gruen || 0} · Gelb: ${cols.gelb || 0}</div>
        <p>${esc(asum.coherence_label)}${asum.isolated_names?.length ? ` (Isoliert: ${esc(asum.isolated_names.join(", "))})` : ""}.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Häuser- &amp; Mondknotenhoroskop</h3><span class="pillar-badge">3-Horoskop-Vergleich</span></div>
        <div class="pillar-pos">HH-Aspekte: ${hb.house_chart.aspect_summary.total} · Koch-Häuser aktiv</div>
        <p>Das Häuserhoroskop zeigt die Umweltprägung, das Mondknotenhoroskop die tiefste unbewusste Grundstruktur.</p>
      </div>
    `;

    renderAxesBadges("huber-axes-badges", hb.angles);
    window.renderPortalRadix(
      { ...hb, metadata: meta },
      {
        svgId: "huber-radix-svg",
        tooltipId: "huber-radix-tooltip",
        showAspects: true,
        colorMode: "huber",
        showMinor: true,
        extraMarkers: [{ key: "age_point", name: "Alterspunkt (AP)", symbol: "AP", longitude: ap.longitude, formatted: `${ap.formatted} (Haus ${ap.house})`, color: "#d4b272" }],
      }
    );

    const apBox = document.getElementById("huber-ap-aspects");
    apBox.innerHTML = ap.active_aspects.length
      ? ap.active_aspects
          .map((a) => `<div class="guide-card"><strong>AP ${esc(a.symbol)} ${esc(a.aspect)} ${esc(a.planet_symbol)} ${esc(a.planet_name)}</strong><p>Orbis ${a.orb}° · <span class="aspect-badge aspect-${esc(a.huber_color)}">${esc(a.huber_color)}</span></p></div>`)
          .join("")
      : `<div class="guide-card"><strong>Kein enger AP-Aspekt (&le; 2°)</strong><p>Der Alterspunkt bewegt sich aktuell frei durch das ${ap.house}. Haus (${esc(ap.zone)}).</p></div>`;

    document.querySelector("#huber-zones-table tbody").innerHTML = hb.planets
      .map((p) => `<tr><td><strong>${esc(p.symbol)} ${esc(p.name)}</strong></td><td>Haus ${p.geometric_house}</td><td class="mono">${esc(p.formatted)}</td><td>${esc(p.huber_zone)}</td></tr>`)
      .join("");

    document.getElementById("huber-hh-badge").textContent = `${hb.house_chart.aspect_summary.total} HH-Aspekte`;
    document.querySelector("#huber-hh-table tbody").innerHTML = hb.house_chart.planets
      .map((p) => `<tr><td><strong>${esc(p.symbol)} ${esc(p.name)}</strong></td><td>Haus ${p.geometric_house}</td><td class="mono">${esc(p.formatted)}</td></tr>`)
      .join("");
    document.querySelector("#huber-mkh-table tbody").innerHTML = hb.nodal_chart.planets
      .map((p) => `<tr><td><strong>${esc(p.symbol)} ${esc(p.name)}</strong></td><td>MKH-Haus ${p.mkh_house}</td><td class="mono">${esc(p.formatted)}</td></tr>`)
      .join("");
  }

  function renderHorary(payload) {
    const hr = payload.horary;
    const inp = payload.input;
    const meta = payload.metadata;
    const sig = hr.significators;
    const mm = hr.moon_motion;

    document.getElementById("horary-heading").textContent = `Stundenastrologie · „${hr.question}“`;
    document.getElementById("horary-subheading").textContent =
      `${formatDateHeader(inp, meta)} · ${hr.question_topic} · Regiomontanus`;

    document.getElementById("horary-pills").innerHTML = `
      <span class="axis-pill">${hr.is_radical ? "Chart radikal" : `${hr.considerations.length} Warnhinweis(e)`}</span>
      <span class="axis-pill">${mm.is_void_of_course ? "Mond im Leerlauf (VoC)" : `${mm.upcoming_aspects_before_ingress.length} Mondaspekt(e)`}</span>
      <span class="axis-pill">Regiomontanus (7 Planeten)</span>
    `;

    const consBox = document.getElementById("horary-considerations-box");
    if (hr.considerations.length) {
      consBox.innerHTML = hr.considerations
        .map((c) => `<div class="warn-banner"><strong>⚠ ${esc(c.title)}:</strong> ${esc(c.detail)}</div>`)
        .join("");
      consBox.classList.remove("hidden");
    } else {
      consBox.innerHTML = "";
      consBox.classList.add("hidden");
    }

    const q1 = sig.querent;
    const q2 = sig.quesited;
    const dir = sig.direct_aspect;
    document.getElementById("horary-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Fragender (Haus 1)</h3><span class="pillar-badge">${esc(q1.ruler_symbol)} ${esc(q1.ruler_name)}</span></div>
        <div class="pillar-pos">${esc(q1.planet.formatted)} · Haus ${q1.planet.geometric_house} · Würde ${q1.planet.dignity.score >= 0 ? "+" : ""}${q1.planet.dignity.score}</div>
        <p>${esc(q1.planet.solar_state)}${q1.planet.is_retrograde ? " · Rückläufig (R)" : ""}.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Gefragtes (Haus ${q2.house})</h3><span class="pillar-badge">${esc(q2.ruler_symbol)} ${esc(q2.ruler_name)}</span></div>
        <div class="pillar-pos">${esc(q2.planet.formatted)} · Haus ${q2.planet.geometric_house} · Würde ${q2.planet.dignity.score >= 0 ? "+" : ""}${q2.planet.dignity.score}</div>
        <p>${dir ? `Direkter Aspekt: <strong>${esc(dir.symbol)} ${esc(dir.name)}</strong> (${dir.orb}°, ${dir.motion})` : sig.same_ruler ? "Gleicher Herrscher für Haus 1 & Fragehaus." : "Kein direkter ptolemäischer Aspekt zwischen beiden Herrschern."}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Mond &amp; Leerlauf (VoC)</h3><span class="pillar-badge">${mm.is_void_of_course ? "Void of Course" : "Aktiv"}</span></div>
        <div class="pillar-pos">${esc(sig.moon_cosignificator.formatted)} · Wechsel in ${esc(mm.next_sign)} in ${mm.hours_until_ingress} Std.</div>
        <p>${mm.is_void_of_course ? "Der Mond bildet vor Zeichenwechsel keinen Aspekt mehr." : `Nächster Mondaspekt: <strong>${esc(mm.upcoming_aspects_before_ingress[0].aspect)} ${esc(mm.upcoming_aspects_before_ingress[0].target_name)}</strong> in ${mm.upcoming_aspects_before_ingress[0].hours_until_exact} Std.`}</p>
      </div>
    `;

    renderAxesBadges("horary-axes-badges", hr.angles);
    window.renderPortalRadix(
      { ...hr, metadata: meta },
      { svgId: "horary-radix-svg", tooltipId: "horary-radix-tooltip", showAspects: true, colorMode: "standard", showMinor: false }
    );

    const vocList = document.getElementById("horary-voc-list");
    vocList.innerHTML = mm.upcoming_aspects_before_ingress.length
      ? mm.upcoming_aspects_before_ingress
          .map((a) => `<div class="guide-card"><strong>☽ ${esc(a.symbol)} ${esc(a.aspect)} ${esc(a.target_symbol)} ${esc(a.target_name)}</strong><p>Exakt in <code>${a.hours_until_exact} Std.</code> (${esc(a.exact_utc_iso)})</p></div>`)
          .join("")
      : `<div class="guide-card"><strong>Mond im Leerlauf (Void of Course)</strong><p>Keine exakten ptolemäischen Mondaspekte mehr bis zum Eintritt in ${esc(mm.next_sign)} (${esc(mm.next_ingress_utc)}).</p></div>`;

    renderAspectTableRows("#horary-aspects-table tbody", hr.aspects, false);
  }

  function renderBodyGraph(hd) {
    const svg = document.getElementById("bodygraph-svg");
    svg.innerHTML = "";

    for (const [a, b] of CENTER_LINKS) {
      const pa = CENTER_POS[a];
      const pb = CENTER_POS[b];
      svg.appendChild(
        svgEl("line", {
          x1: pa.x, y1: pa.y, x2: pb.x, y2: pb.y,
          stroke: "rgba(212, 178, 114,0.28)", "stroke-width": 4, "stroke-linecap": "round",
        })
      );
    }

    const activePairs = new Map();
    for (const ch of hd.active_channels || []) {
      const key = [ch.center_a, ch.center_b].sort().join("|");
      const sources = new Set([ch.gate_a_source, ch.gate_b_source]);
      let stroke = "#79a885";
      if (sources.size === 1 && sources.has("personality")) stroke = "#d4b272";
      else if (sources.size === 1 && sources.has("design")) stroke = "#d97a62";
      activePairs.set(key, { a: ch.center_a, b: ch.center_b, stroke, label: `${ch.id} ${ch.name}` });
    }

    for (const item of activePairs.values()) {
      const pa = CENTER_POS[item.a];
      const pb = CENTER_POS[item.b];
      const line = svgEl("line", {
        x1: pa.x, y1: pa.y, x2: pb.x, y2: pb.y,
        stroke: item.stroke, "stroke-width": 6, "stroke-linecap": "round",
      });
      const title = svgEl("title");
      title.textContent = item.label;
      line.appendChild(title);
      svg.appendChild(line);
    }

    const definedSet = new Set(hd.defined_centers || []);
    for (const [key, cfg] of Object.entries(CENTER_POS)) {
      const isDef = definedSet.has(key);
      const fill = isDef ? cfg.color : "#14110e";
      const stroke = isDef ? "#f4efe6" : "rgba(212, 178, 114,0.45)";
      const strokeW = isDef ? 2 : 1.6;
      const g = svgEl("g");
      const { x, y, shape } = cfg;

      let node;
      if (shape === "tri-up") {
        node = svgEl("polygon", { points: `${x},${y - 30} ${x - 36},${y + 24} ${x + 36},${y + 24}` });
      } else if (shape === "tri-down") {
        node = svgEl("polygon", { points: `${x - 36},${y - 24} ${x + 36},${y - 24} ${x},${y + 30}` });
      } else if (shape === "tri-right") {
        node = svgEl("polygon", { points: `${x - 28},${y - 34} ${x - 28},${y + 34} ${x + 32},${y}` });
      } else if (shape === "tri-left") {
        node = svgEl("polygon", { points: `${x + 28},${y - 34} ${x + 28},${y + 34} ${x - 32},${y}` });
      } else if (shape === "tri-small") {
        node = svgEl("polygon", { points: `${x},${y - 22} ${x - 26},${y + 18} ${x + 26},${y + 18}` });
      } else if (shape === "diamond") {
        node = svgEl("polygon", { points: `${x},${y - 36} ${x + 36},${y} ${x},${y + 36} ${x - 36},${y}` });
      } else {
        node = svgEl("rect", { x: x - 30, y: y - 28, width: 60, height: 56, rx: 6 });
      }
      node.setAttribute("fill", fill);
      node.setAttribute("fill-opacity", isDef ? "0.9" : "1");
      node.setAttribute("stroke", stroke);
      node.setAttribute("stroke-width", String(strokeW));
      g.appendChild(node);

      const label = svgEl("text", {
        x, y: y + (shape === "tri-up" ? 8 : shape === "tri-down" ? -6 : 2),
        fill: isDef ? "#0c0b0f" : "#8e8374",
        "font-size": 11,
        "font-weight": 700,
        "text-anchor": "middle",
        "dominant-baseline": "central",
      });
      label.textContent = cfg.label;
      g.appendChild(label);

      const centerMeta = (hd.centers || []).find((c) => c.key === key);
      if (centerMeta) {
        const t = svgEl("title");
        t.textContent = `${centerMeta.name} (${isDef ? "Definiert" : "Offen"}): ${centerMeta.theme}`;
        g.appendChild(t);
      }
      svg.appendChild(g);
    }
  }

  function renderHumanDesign(payload) {
    const hd = payload.human_design;
    const inp = payload.input;
    const meta = payload.metadata;

    document.getElementById("hd-heading").textContent = inp.name
      ? `Human Design · ${inp.name}`
      : "Dein Human Design Chart";
    document.getElementById("hd-subheading").textContent =
      `${inp.location_label ? inp.location_label + " · " : ""}${String(inp.day).padStart(2, "0")}.${String(inp.month).padStart(2, "0")}.${inp.year} · ${String(inp.hour).padStart(2, "0")}:${String(inp.minute).padStart(2, "0")} Uhr (${meta.dst_status})`;

    document.getElementById("hd-pills").innerHTML = `
      <span class="axis-pill">${esc(hd.type)}</span>
      <span class="axis-pill">Profil ${esc(hd.profile)}</span>
      <span class="axis-pill">${esc(hd.definition)}</span>
    `;

    document.getElementById("hd-summary-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Typ &amp; Strategie</h3><span class="pillar-badge">${esc(hd.type)}</span></div>
        <div class="pillar-pos">Strategie: ${esc(hd.strategy)}</div>
        <p>${esc(hd.type_summary)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Innere Autorität</h3><span class="pillar-badge">${esc(hd.signature)}</span></div>
        <div class="pillar-pos">${esc(hd.authority)}</div>
        <p>Deine innere Entscheidungsinstanz führt dich zu <strong>${esc(hd.signature)}</strong> und schützt vor dem Nicht-Selbst-Thema <em>${esc(hd.not_self)}</em>.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Profil ${esc(hd.profile)} &amp; Kreuz</h3><span class="pillar-badge">${esc(hd.profile_name)}</span></div>
        <div class="pillar-pos">${esc(hd.incarnation_cross)}</div>
        <p>${esc(hd.profile_description)}</p>
      </div>
    `;

    renderBodyGraph(hd);

    const chList = document.getElementById("hd-channels-list");
    chList.innerHTML = hd.active_channels.length
      ? hd.active_channels
          .map(
            (c) => `
          <div class="guide-card">
            <strong>Kanal ${esc(c.id)} · ${esc(c.name)}</strong>
            <p>Verbindet ${esc(CENTER_POS[c.center_a]?.label || c.center_a)} &amp; ${esc(CENTER_POS[c.center_b]?.label || c.center_b)}</p>
          </div>
        `
          )
          .join("")
      : `<div class="guide-card"><strong>Keine definierten Kanäle (Reflektor)</strong><p>Alle 9 Zentren sind offen und nehmen Energien der Umgebung sehr feinfühlig wahr.</p></div>`;

    document.getElementById("hd-centers-list").innerHTML = hd.centers
      .map(
        (c) => `<span class="center-chip ${c.defined ? "defined" : ""}" title="${esc(c.theme)}">${esc(c.name)} · ${c.defined ? "Definiert" : "Offen"}</span>`
      )
      .join("");

    document.getElementById("hd-design-utc").textContent = hd.design_utc_display;

    const fillTable = (selector, rows) => {
      document.querySelector(selector).innerHTML = rows
        .map(
          (r) => `
        <tr>
          <td><strong>${esc(r.symbol)} ${esc(r.name)}</strong></td>
          <td class="mono">${esc(r.label)}</td>
          <td class="mono">F${r.color} / T${r.tone}</td>
          <td class="mono">${r.longitude.toFixed(2)}°</td>
        </tr>
      `
        )
        .join("");
    };
    fillTable("#hd-design-table tbody", hd.design);
    fillTable("#hd-personality-table tbody", hd.personality);
  }

  function renderBaZi(payload) {
    const bz = payload.bazi;
    const inp = payload.input;

    document.getElementById("bazi-heading").textContent = inp.name
      ? `Vier Säulen des Schicksals (BaZi) · ${inp.name}`
      : "Deine Vier Säulen des Schicksals (BaZi)";
    document.getElementById("bazi-subheading").textContent =
      `Tagesmeister: ${bz.day_master.char} ${bz.day_master.name_de} · Sonnenjahr ${bz.bazi_solar_year} · ${bz.gender}`;

    document.getElementById("bazi-pills").innerHTML = `
      <span class="axis-pill">Tagesmeister: ${esc(bz.day_master.name_de)}</span>
      <span class="axis-pill">Stark: ${esc(bz.dominant_element.element)} (${bz.dominant_element.percent}%)</span>
    `;

    document.getElementById("bazi-pillars-grid").innerHTML = bz.pillars
      .map(
        (p, idx) => `
      <div class="bazi-card ${idx === 2 ? "day-master" : ""}">
        <div class="pillar-top" style="justify-content:center;">
          <h3>${esc(p.label)}</h3>
        </div>
        <div class="bazi-chars">${esc(p.chinese)}</div>
        <div class="bazi-meta"><strong>${esc(p.stem.name_de)}</strong></div>
        <div class="bazi-meta">${esc(p.branch.animal)} (${esc(p.branch.polarity)}-${esc(p.branch.element)})</div>
        <div class="bazi-sub">${esc(p.ten_god)} · ${esc(p.domain)}</div>
      </div>
    `
      )
      .join("");

    document.getElementById("bazi-elements-bars").innerHTML = bz.elements
      .map(
        (e) => `
      <div class="el-item" title="${esc(e.description)}">
        <div class="el-label-row">
          <strong>${esc(e.element)}</strong>
          <span class="mono">${e.percent}%</span>
        </div>
        <div class="el-track">
          <div class="el-fill" style="width:${e.percent}%;background:${BAZI_COLORS[e.element] || "#d4b272"}"></div>
        </div>
      </div>
    `
      )
      .join("");

    document.getElementById("bazi-tst-badge").textContent =
      `Wahre Sonnenzeit: ${bz.true_solar_time.display}`;

    document.getElementById("bazi-luck-grid").innerHTML = bz.luck_pillars
      .map(
        (lp) => `
      <div class="luck-card">
        <div class="luck-years">${lp.start_year}–${lp.end_year} (ab ${lp.start_age} J.)</div>
        <div class="luck-gz">${esc(lp.chinese)}</div>
        <div class="luck-desc">${esc(lp.stem_de)}<br/>${esc(lp.animal)} (${esc(lp.branch_element)})</div>
      </div>
    `
      )
      .join("");
  }

  function renderFengShui(payload) {
    const fs = payload.feng_shui;
    const bz = fs.ba_zhai;
    const fl = fs.flying_stars;
    const inp = payload.input;

    document.getElementById("fs-heading").textContent = inp.name
      ? `Feng Shui (Ba Zhai & Fliegende Sterne) · ${inp.name}`
      : "Dein Persönliches Feng Shui (Ba Zhai & Fliegende Sterne)";
    document.getElementById("fs-subheading").textContent =
      `Kua-Zahl ${bz.kua} (${bz.group}, Sonnenjahr ${bz.solar_year}) · ${fl.period.label} · Blickrichtung ${fl.facing.degree}° (${fl.facing.mountain})`;

    document.getElementById("fs-pills").innerHTML = `
      <span class="axis-pill">Kua ${bz.kua} · ${esc(bz.group)}</span>
      <span class="axis-pill">${esc(fl.period.label)}</span>
      <span class="axis-pill">Jahresstern ${fl.target_year}: Mitte ${fl.annual_center_star}</span>
    `;

    const bestDir = bz.auspicious_directions[0];
    const healthDir = bz.auspicious_directions[1];
    document.getElementById("fs-kua-hero").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top">
          <h3>Persönliche Kua-Zahl ${bz.kua}</h3>
          <span class="pillar-badge">${esc(bz.trigram)} · ${esc(bz.element)}</span>
        </div>
        <div class="pillar-pos">${esc(bz.group)} (Sonnenjahr ${bz.solar_year})</div>
        <p>${esc(bz.summary)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top">
          <h3>Top-Richtungen (Ba Zhai)</h3>
          <span class="pillar-badge">${esc(bestDir.name_de)} &amp; ${esc(healthDir.name_de)}</span>
        </div>
        <div class="pillar-pos">Erfolg: ${esc(bestDir.name_de)} · Gesundheit: ${esc(healthDir.name_de)}</div>
        <p>${esc(bestDir.tip)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top">
          <h3>Haus-Energie (Xuan Kong)</h3>
          <span class="pillar-badge">${esc(fl.period.label)}</span>
        </div>
        <div class="pillar-pos">Blick: ${fl.facing.degree}° (${esc(fl.facing.mountain)}) · Sitz: ${fl.sitting.degree}° (${esc(fl.sitting.mountain)})</div>
        <p>Bergstern-Flug: ${esc(fl.mountain_flight)} · Wasserstern-Flug: ${esc(fl.facing_flight)}.</p>
      </div>
    `;

    document.getElementById("fs-period-badge").textContent = `${fl.period.label} · Jahr ${fl.target_year}`;
    document.getElementById("loshu-grid").innerHTML = fl.palaces
      .map(
        (p) => `
      <div class="palace-cell ${p.is_facing ? "facing" : ""} ${p.is_sitting ? "sitting" : ""}">
        <div class="palace-head">
          <strong>${esc(p.name_de)} (${esc(p.direction)})</strong>
          <span>${p.is_facing ? "Blick" : p.is_sitting ? "Sitz" : ""}</span>
        </div>
        <div class="palace-stars">
          <span class="star-m" title="Bergstern: ${esc(p.mountain_meaning.meaning)}">山 ${p.mountain_star}</span>
          <span class="star-base" title="Perioden-Basisstern">${p.base_star}</span>
          <span class="star-f" title="Wasserstern: ${esc(p.facing_meaning.meaning)}">向 ${p.facing_star}</span>
        </div>
        <div class="palace-foot">
          <div><strong>Jahr ${fl.target_year}: Stern ${p.annual_star}</strong> (${esc(p.annual_meaning.quality)})</div>
          <div class="muted" style="font-size:0.71rem;">Wasserstern ${p.facing_star}: ${esc(p.facing_meaning.quality)}</div>
        </div>
      </div>
    `
      )
      .join("");

    const allDirs = [...bz.auspicious_directions, ...bz.inauspicious_directions];
    document.getElementById("bazhai-dirs-grid").innerHTML = allDirs
      .map(
        (d) => `
      <div class="dir-card ${d.auspicious ? "good" : "bad"}">
        <strong>${esc(d.name_de)} (${esc(d.code)}) · ${esc(d.star)}</strong>
        <div>${esc(d.label_de)}</div>
        <div class="muted" style="font-size:0.74rem;margin-top:3px;">${esc(d.tip)}</div>
      </div>
    `
      )
      .join("");
  }

  function renderUranianDial(ur, selectedKey = null) {
    const svg = document.getElementById("uranian-dial-svg");
    const tooltip = document.getElementById("uranian-dial-tooltip");
    if (!svg || !tooltip) return;
    svg.innerHTML = "";

    const cx = 360;
    const cy = 360;
    const rOuter = 325;
    const rInner = 110;
    const modulus = Number(ur.dial_modulus || 90);
    const factors = ur.factors || [];
    const activeKey = selectedKey || "mc";
    const activeFactor = factors.find((f) => f.key === activeKey) || factors[0];

    const dialToDeg = (val) => (val / modulus) * 360 - 90;
    const pt = (r, deg) => {
      const rad = (deg * Math.PI) / 180;
      return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
    };

    svg.appendChild(svgEl("circle", { cx, cy, r: rOuter + 6, fill: "#0a090d", stroke: "rgba(212, 178, 114,0.42)", "stroke-width": 1.5 }));
    svg.appendChild(svgEl("circle", { cx, cy, r: rOuter - 38, fill: "none", stroke: "rgba(212, 178, 114,0.34)", "stroke-width": 1 }));
    svg.appendChild(svgEl("circle", { cx, cy, r: rInner, fill: "#0e0d12", stroke: "rgba(212, 178, 114,0.34)", "stroke-width": 1.2 }));

    // Grad-Skala
    const tickCount = modulus === 22.5 ? 45 : 90;
    for (let i = 0; i < tickCount; i++) {
      const val = (i / tickCount) * modulus;
      const deg = dialToDeg(val);
      const isMajor = modulus === 90 ? i % 10 === 0 : i % 5 === 0;
      const p1 = pt(rOuter - 38, deg);
      const p2 = pt(rOuter - 38 + (isMajor ? 14 : 7), deg);
      svg.appendChild(svgEl("line", { x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y, stroke: isMajor ? "#d4b272" : "rgba(212, 178, 114,0.38)", "stroke-width": isMajor ? 1.6 : 0.8 }));
      if (isMajor) {
        const lp = pt(rOuter - 16, deg);
        const t = svgEl("text", { x: lp.x, y: lp.y, fill: "#ddd5c7", "font-size": 10.5, "font-family": "var(--mono)", "text-anchor": "middle", "dominant-baseline": "central" });
        t.textContent = `${val.toFixed(modulus === 22.5 ? 1 : 0)}°`;
        svg.appendChild(t);
      }
    }

    // Achsen-Zeiger (ausgewählter Faktor + Gegenüber auf Scheibe)
    if (activeFactor) {
      const d = dialToDeg(activeFactor.dial_deg);
      const a1 = pt(rOuter - 42, d);
      const a2 = pt(rOuter - 42, d + 180);
      svg.appendChild(svgEl("line", { x1: a1.x, y1: a1.y, x2: a2.x, y2: a2.y, stroke: "#d97a62", "stroke-width": 2, "stroke-dasharray": "6 4", "stroke-opacity": 0.85 }));
      const b1 = pt(rInner, d + 90);
      const b2 = pt(rInner, d - 90);
      svg.appendChild(svgEl("line", { x1: b1.x, y1: b1.y, x2: b2.x, y2: b2.y, stroke: "rgba(121, 168, 133, 0.35)", "stroke-width": 1.2, "stroke-dasharray": "3 3" }));
    }

    // Faktoren radial staffeln, um Überlappungen auf der Scheibe zu vermeiden
    const sorted = [...factors].sort((a, b) => a.dial_deg - b.dial_deg);
    const placed = [];
    for (const f of sorted) {
      let lane = 0;
      for (const prev of placed) {
        const d = Math.abs(f.dial_deg - prev.dial_deg);
        const cyc = Math.min(d, modulus - d);
        if (cyc < modulus * 0.055 && prev.lane === lane) {
          lane = (lane + 1) % 4;
        }
      }
      placed.push({ f, lane });
    }

    for (const { f, lane } of placed) {
      const rMarker = 248 - lane * 32;
      const deg = dialToDeg(f.dial_deg);
      const pTick = pt(rOuter - 40, deg);
      const pNode = pt(rMarker, deg);
      const isTnp = f.group === "Transneptuner (TNP)";
      const isAxis = f.group === "Achse";
      const isSelected = activeFactor && f.key === activeFactor.key;
      const strokeCol = isSelected ? "#d97a62" : isTnp ? "#a68ec2" : isAxis ? "#d4b272" : "#79a885";

      svg.appendChild(svgEl("line", { x1: pTick.x, y1: pTick.y, x2: pNode.x, y2: pNode.y, stroke: "rgba(212, 178, 114,0.3)", "stroke-width": 1 }));
      const g = svgEl("g", { style: "cursor: pointer;" });
      g.appendChild(svgEl("circle", { cx: pNode.x, cy: pNode.y, r: 13.5, fill: isSelected ? "#34192b" : "#1a1713", stroke: strokeCol, "stroke-width": isSelected ? 2.2 : 1.4 }));
      const txt = svgEl("text", { x: pNode.x, y: pNode.y, fill: "#f4efe6", "font-size": f.symbol.length > 1 ? 10 : 13.5, "font-weight": 700, "text-anchor": "middle", "dominant-baseline": "central" });
      txt.textContent = f.symbol;
      g.appendChild(txt);

      const showTip = (evt) => {
        const rect = svg.parentElement.getBoundingClientRect();
        tooltip.innerHTML = `
          <div><strong>${esc(f.symbol)} ${esc(f.name)}</strong> (${esc(f.group)})</div>
          <div class="mono" style="margin-top:3px;">${esc(f.formatted)} · Scheibe ${f.dial_deg.toFixed(2)}°</div>
          ${f.theme ? `<div style="margin-top:3px;color:var(--text-muted);font-size:0.76rem;">${esc(f.theme)}</div>` : ""}
        `;
        tooltip.style.left = `${Math.min(evt.clientX - rect.left + 12, rect.width - 270)}px`;
        tooltip.style.top = `${Math.max(evt.clientY - rect.top - 10, 8)}px`;
        tooltip.classList.remove("hidden");
      };
      g.addEventListener("mouseenter", showTip);
      g.addEventListener("mousemove", showTip);
      g.addEventListener("mouseleave", () => tooltip.classList.add("hidden"));
      g.addEventListener("click", () => renderUranianDial(ur, f.key));
      svg.appendChild(g);
    }

    const cTitle = svgEl("text", { x: cx, y: cy - 8, fill: "#f4efe6", "font-size": 13, "font-weight": 700, "text-anchor": "middle" });
    cTitle.textContent = `${modulus}°-Scheibe`;
    svg.appendChild(cTitle);
    const cSub = svgEl("text", { x: cx, y: cy + 12, fill: "#d4b272", "font-size": 10.5, "font-family": "var(--mono)", "text-anchor": "middle" });
    cSub.textContent = activeFactor ? `Achse: ${activeFactor.symbol} (${activeFactor.dial_deg.toFixed(1)}°)` : "";
    svg.appendChild(cSub);
  }

  function renderUranian(payload) {
    const ur = payload.uranian;
    const inp = payload.input;
    const meta = payload.metadata;

    document.getElementById("uranian-heading").textContent = inp.name
      ? `Hamburger Schule · ${inp.name}`
      : "Hamburger Schule (Uranische Astrologie)";
    document.getElementById("uranian-subheading").textContent =
      `${formatDateHeader(inp, meta)} · ${ur.dial_modulus}°-Scheibe (Orbis ${ur.orb}°)`;
    document.getElementById("uranian-dial-title").textContent = `${ur.dial_modulus}°`;

    document.getElementById("uranian-pills").innerHTML = `
      <span class="axis-pill">${ur.dial_modulus}°-Teiler</span>
      <span class="axis-pill">Orbis ±${ur.orb}°</span>
      <span class="axis-pill">${ur.midpoint_hits.length} Halbsummen-Treffer</span>
    `;

    const topHit = ur.midpoint_hits[0];
    const topPic = ur.planetary_pictures[0];
    document.getElementById("uranian-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Kernachsen</h3><span class="pillar-badge">MC / AC / ♈0</span></div>
        <div class="pillar-pos">MC: ${esc(ur.angles.MC.formatted)} · AC: ${esc(ur.angles.AC.formatted)}</div>
        <p>Der Widderpunkt (0° Widder) verbindet persönliches Erleben mit der allgemeinen Zeitströmung.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Engste Halbsumme</h3><span class="pillar-badge">${topHit ? esc(topHit.formula) : "—"}</span></div>
        <div class="pillar-pos">${topHit ? `Orbis ${topHit.orb}° (${esc(topHit.midpoint_formatted)})` : "Kein Treffer"}</div>
        <p>${topHit ? `${esc(topHit.axis_name)} steht exakt in der Halbsumme von ${esc(topHit.a_name)} &amp; ${esc(topHit.b_name)}.` : "Erhöhe den Orbis, um weitere Halbsummen zu sehen."}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Top-Planetenbild</h3><span class="pillar-badge">${topPic ? esc(topPic.equation) : "—"}</span></div>
        <div class="pillar-pos">${topPic ? `Orbis ${topPic.orb}°` : "Kein Bild im Orbis"}</div>
        <p>${topPic ? `${esc(topPic.left_names)} = ${esc(topPic.right_names)}` : "Symmetrische Gleichung A + B = C + D auf Kernachsen."}</p>
      </div>
    `;

    renderAxesBadges("uranian-axes-badges", ur.angles, ["MC", "AC", "Widderpunkt"]);
    renderUranianDial(ur, "mc");

    document.querySelector("#uranian-midpoints-table tbody").innerHTML = ur.midpoint_hits.length
      ? ur.midpoint_hits
          .slice(0, 20)
          .map((h) => `<tr><td class="mono"><strong>${esc(h.formula)}</strong></td><td>${esc(h.axis_name)} = ${esc(h.a_name)} / ${esc(h.b_name)}</td><td class="mono">${h.orb}°</td></tr>`)
          .join("")
      : `<tr><td colspan="3" class="muted">Keine Halbsummen-Treffer im Orbis.</td></tr>`;

    document.getElementById("uranian-pictures-list").innerHTML = ur.planetary_pictures.length
      ? ur.planetary_pictures
          .slice(0, 8)
          .map((p) => `<div class="guide-card"><strong>${esc(p.equation)} (Orbis ${p.orb}°)</strong><p>${esc(p.left_names)} = ${esc(p.right_names)}</p></div>`)
          .join("")
      : `<div class="guide-card"><strong>Keine symmetrischen Planetenbilder</strong><p>Im Orbis ±${ur.orb}° liegen keine 4-Faktor-Gleichungen vor.</p></div>`;

    document.querySelector("#uranian-tnp-table tbody").innerHTML = ur.transneptunians
      .map((t) => `<tr><td><strong>${esc(t.symbol)} ${esc(t.name)}</strong>${t.is_retrograde ? ' <span class="retro-badge">R</span>' : ""}</td><td class="mono">${esc(t.formatted)}</td><td class="mono">${t.dial_deg.toFixed(2)}°</td><td class="muted">${esc(t.theme)}</td></tr>`)
      .join("");

    document.getElementById("uranian-houses-grid").innerHTML = ur.six_house_systems
      .map((sys) => {
        const occupied = sys.houses.filter((h) => h.factors.length).slice(0, 4).map((h) => `H${h.house}: ${h.factors.slice(0, 3).join(", ")}`).join(" · ");
        return `<div class="guide-card"><strong>${esc(sys.name)} (Start: ${esc(sys.start_position)})</strong><p>${esc(sys.description)}</p><p style="margin-top:3px;"><code>${esc(occupied || "—")}</code></p></div>`;
      })
      .join("");
  }

  function renderMundane(payload) {
    const md = payload.mundane;
    const meta = md.metadata || payload.metadata || {};

    document.getElementById("mundane-heading").textContent = md.mode_label;
    document.getElementById("mundane-subheading").textContent =
      md.mode === "state"
        ? `${md.state.source} · Zieljahr ${md.target_year}`
        : `Widder-Ingress ${md.aries_ingress.utc_iso} · ${md.location_label}`;

    document.getElementById("mundane-pills").innerHTML = `
      <span class="axis-pill">${md.mode === "state" ? "Staatshoroskop" : "Widder-Ingress"}</span>
      <span class="axis-pill">${md.eclipses.length} Finsternisse (${md.target_year})</span>
      <span class="axis-pill">${md.major_cycles.length} Großzyklen</span>
    `;

    const firstEc = md.eclipses[0];
    const firstCyc = md.major_cycles[0];
    document.getElementById("mundane-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Achsen &amp; Grundton</h3><span class="pillar-badge">${esc(md.angles.AC.sign)} / ${esc(md.angles.MC.sign)}</span></div>
        <div class="pillar-pos">AC: ${esc(md.angles.AC.formatted)} · MC: ${esc(md.angles.MC.formatted)}</div>
        <p>${md.mode === "state" ? esc(md.state.location_label) : `Ingress: ${esc(md.aries_ingress.utc_iso)}`}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Nächste Finsternis</h3><span class="pillar-badge">${firstEc ? esc(firstEc.type_de) : "—"}</span></div>
        <div class="pillar-pos">${firstEc ? esc(firstEc.utc_iso) : ""}</div>
        <p>${firstEc ? `Ekliptikale Position: ${esc(firstEc.zodiac)}` : "Keine Finsternis im Zeitraum."}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Gesellschaftszyklus</h3><span class="pillar-badge">${esc(firstCyc.pair)}</span></div>
        <div class="pillar-pos">${firstCyc.separation_deg}° · ${esc(firstCyc.phase)}</div>
        <p>${esc(firstCyc.theme)}</p>
      </div>
    `;

    renderAxesBadges("mundane-axes-badges", md.angles);
    window.renderPortalRadix(
      { ...md, metadata: meta },
      { svgId: "mundane-radix-svg", tooltipId: "mundane-radix-tooltip", showAspects: true, colorMode: "standard", showMinor: false }
    );

    document.getElementById("mundane-eclipses-list").innerHTML = md.eclipses
      .map((e) => `<div class="guide-card"><strong>${e.kind === "solar" ? "🌑" : "🌕"} ${esc(e.type_de)}</strong><p><code>${esc(e.utc_iso)}</code> · ${esc(e.zodiac)}</p></div>`)
      .join("");

    document.getElementById("mundane-cycles-list").innerHTML = md.major_cycles
      .map((c) => `<div class="guide-card"><strong>${esc(c.pair)} (${c.separation_deg}° · ${esc(c.phase)})</strong><p>${esc(c.pos_a)} vs. ${esc(c.pos_b)} — ${esc(c.theme)}</p></div>`)
      .join("");

    const trWrap = document.getElementById("mundane-transits-wrap");
    if (md.mode === "state" && md.transits && md.transits.length) {
      trWrap.classList.remove("hidden");
      document.querySelector("#mundane-transits-table tbody").innerHTML = md.transits
        .map((t) => `<tr><td>${esc(t.transit_planet)} <span class="muted">(${esc(t.transit_pos)})</span></td><td>${esc(t.aspect)}</td><td>${esc(t.natal_planet)}</td><td class="mono">${t.orb}°</td></tr>`)
        .join("");
    } else {
      trWrap.classList.add("hidden");
    }
  }

  function renderChineseAstro(payload) {
    const cn = payload.chinese_astro;
    const inp = payload.input;
    const ys = cn.year_sign;
    const ld = cn.lunar_date;
    const out = cn.year_outlook;
    const comp = cn.compatibility;

    document.getElementById("cn-heading").textContent = inp.name
      ? `Chinesische Astrologie · ${inp.name}`
      : "Chinesische Astrologie (Mondkalender)";
    document.getElementById("cn-subheading").textContent =
      `${ys.symbol} ${ys.full_title} (${ys.gan_zhi}) · ${ld.display} · Neujahr: ${ld.chinese_new_year_date}`;

    document.getElementById("cn-pills").innerHTML = `
      <span class="axis-pill">${esc(ys.symbol)} ${esc(ys.full_title)}</span>
      <span class="axis-pill">Mond-Neujahr: ${esc(ld.chinese_new_year_date)}</span>
      ${ld.born_before_cny ? '<span class="axis-pill">Vor Mond-Neujahr geboren (Vorjahrestier)</span>' : ""}
    `;

    document.getElementById("cn-animals-grid").innerHTML = cn.four_animals
      .map(
        (a, idx) => `
      <div class="bazi-card ${idx === 0 ? "day-master" : ""}">
        <div class="pillar-top" style="justify-content:center;"><h3>${esc(a.domain)}</h3></div>
        <div class="bazi-chars">${esc(a.symbol)}</div>
        <div class="bazi-meta"><strong>${esc(a.animal)}</strong> (${esc(a.polarity)}-${esc(a.element)})</div>
        <div class="bazi-sub">${esc(a.traits)}</div>
      </div>
    `
      )
      .join("");

    document.getElementById("cn-compat-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>San He · Große Harmonie</h3><span class="pillar-badge">Trine-Allianz</span></div>
        <div class="pillar-pos">${esc(comp.san_he.join(" · "))}</div>
        <p>Zeichen mit natürlichem Verständnis, ähnlichem Rhythmus und starker gegenseitiger Unterstützung.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Liu He &amp; Chong</h3><span class="pillar-badge">Freund vs. Gegenpol</span></div>
        <div class="pillar-pos">Geheimer Freund: ${esc(comp.liu_he)} · Gegenpol: ${esc(comp.chong)}</div>
        <p>${esc(comp.liu_he)} stärkt dich verlässlich im Stillen; ${esc(comp.chong)} bringt Bewegung und Spiegelung.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Ausblick ${out.target_year}</h3><span class="pillar-badge">${esc(out.symbol)} ${esc(out.full_title)}</span></div>
        <div class="pillar-pos">${esc(out.relationship)} (Neujahr ${esc(out.chinese_new_year_date)})</div>
        <p>${esc(out.description)}</p>
      </div>
    `;
  }

  function renderMaya(payload) {
    const my = payload.maya;
    const inp = payload.input;
    const tz = my.tzolkin;
    const tr = my.trecena;

    document.getElementById("maya-heading").textContent = inp.name
      ? `Maya-Tzolkin · ${inp.name}`
      : "Maya-Astrologie (Tzolkin & Haab)";
    document.getElementById("maya-subheading").textContent =
      `Datum ${my.date_iso} · Kin ${tz.kin} · GMT-Korrelation ${my.correlation}`;

    document.getElementById("maya-pills").innerHTML = `
      <span class="axis-pill">Kin ${tz.kin} / 260</span>
      <span class="axis-pill">${esc(my.calendar_round)}</span>
      <span class="axis-pill">Lange Zählung: ${esc(my.long_count)}</span>
    `;

    document.getElementById("maya-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Tageszeichen (Nahual)</h3><span class="pillar-badge">${esc(tz.color)} · ${esc(tz.direction)}</span></div>
        <div class="pillar-pos">${esc(tz.sign_yucatec)} / ${esc(tz.sign_kiche)} (${esc(tz.sign_de)})</div>
        <p>${esc(tz.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Galaktischer Ton ${tz.tone}</h3><span class="pillar-badge">${esc(tz.tone_name)}</span></div>
        <div class="pillar-pos">Kin ${tz.kin} · Welle ${tr.wave_number}</div>
        <p>${esc(tz.tone_theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Trecena &amp; Haab</h3><span class="pillar-badge">${esc(my.haab.label)}</span></div>
        <div class="pillar-pos">Welle: ${esc(tr.label)} · Haab: ${esc(my.haab.label)}</div>
        <p>Lange Zählung: <code>${esc(my.long_count)}</code> · Kalenderrunde: ${esc(my.calendar_round)}.</p>
      </div>
    `;

    const sr = my.sunrise_check;
    document.getElementById("maya-details-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Lange Zählung (Long Count)</h3><span class="pillar-badge">${esc(my.long_count)}</span></div>
        <div class="pillar-pos">${my.long_count_parts.baktun} Baktun · ${my.long_count_parts.katun} Katun · ${my.long_count_parts.tun} Tun · ${my.long_count_parts.uinal} Uinal · ${my.long_count_parts.kin} Kin</div>
        <p>Historische Tageszählung ab dem Schöpfungsnullpunkt (GMT ${my.correlation}, JDN ${my.jdn}).</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Sonnenaufgangs-Prüfung</h3><span class="pillar-badge">${sr ? (sr.before_sunrise ? "Vor Sonnenaufgang" : "Nach Sonnenaufgang") : "Nur Datum"}</span></div>
        <div class="pillar-pos">${sr ? `Sonnenaufgang UTC: ${esc(sr.sunrise_utc)}` : "Ohne Uhrzeit/Ort berechnet"}</div>
        <p>${sr ? esc(sr.note) : "Gib optional Uhrzeit und Ort an, um die traditionelle Tagesgrenze bei Sonnenaufgang zu prüfen."}</p>
      </div>
    `;
  }

  function renderCeltic(payload) {
    const ct = payload.celtic;
    const inp = payload.input;
    const tr = ct.tree;

    document.getElementById("celtic-heading").textContent = inp.name
      ? `Keltische Baumastrologie · ${inp.name}`
      : `Keltisches Baumzeichen: ${tr.symbol} ${tr.name}`;
    document.getElementById("celtic-subheading").textContent =
      `Geburtsdatum ${ct.date_display} · ${tr.type} (${tr.date_ranges_display})`;

    document.getElementById("celtic-pills").innerHTML = `
      <span class="axis-pill">${esc(tr.symbol)} ${esc(tr.name)}</span>
      <span class="axis-pill">${esc(tr.date_ranges_display)}</span>
    `;
    document.getElementById("celtic-history-note").textContent = ct.historical_note;

    const traitsChips = tr.traits.map((t) => `<span class="center-chip defined">${esc(t)}</span>`).join("");
    document.getElementById("celtic-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(tr.symbol)} ${esc(tr.name)}</h3><span class="pillar-badge">${esc(tr.type)}</span></div>
        <div class="pillar-pos">${esc(tr.element_quality)}</div>
        <p>${esc(tr.summary)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Stärken &amp; Qualitäten</h3><span class="pillar-badge">Charakter</span></div>
        <div class="traits-chips">${traitsChips}</div>
        <p style="margin-top:0.6rem;">${esc(tr.strengths)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Wachstumsfeld</h3><span class="pillar-badge">Balance</span></div>
        <div class="pillar-pos">Zeitraum: ${esc(tr.date_ranges_display)}</div>
        <p>${esc(tr.challenges)}</p>
      </div>
    `;
  }

  function renderEgyptian(payload) {
    const eg = payload.egyptian;
    const inp = payload.input;
    const dt = eg.deity;
    const sd = eg.solar_decan;
    const sir = eg.sirius;

    document.getElementById("egyptian-heading").textContent = inp.name
      ? `Ägyptische Astrologie · ${inp.name}`
      : `Ägyptische Gottheit: ${dt.symbol} ${dt.name}`;
    document.getElementById("egyptian-subheading").textContent =
      `Datum ${eg.date_display} · ${dt.archetype} · Dekan #${sd.index} (${sd.egyptian_name})`;

    document.getElementById("egyptian-pills").innerHTML = `
      <span class="axis-pill">${esc(dt.symbol)} ${esc(dt.name)}</span>
      <span class="axis-pill">Dekan #${sd.index} (${esc(sd.sign)})</span>
      <span class="axis-pill">Sirius: ${esc(sir.position)}</span>
    `;

    const acDecanText = eg.ascendant_decan
      ? `Aszendenten-Dekan #${eg.ascendant_decan.index} (${eg.ascendant_decan.egyptian_name} · ${eg.ascendant_decan.position}): ${eg.ascendant_decan.theme}`
      : "Mit optionaler Uhrzeit & Ort wird zusätzlich der exakte Aszendenten-Dekan berechnet.";

    document.getElementById("egyptian-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(dt.symbol)} ${esc(dt.name)}</h3><span class="pillar-badge">Element ${esc(dt.element)}</span></div>
        <div class="pillar-pos">${esc(dt.archetype)} · Harmonie: ${esc(dt.compatible.join(", "))}</div>
        <p>${esc(dt.summary)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Sonnen-Dekan #${sd.index}</h3><span class="pillar-badge">${esc(sd.sign)} ${esc(sd.degree_range)}</span></div>
        <div class="pillar-pos">${esc(sd.egyptian_name)} · ${esc(sd.deity)} (${esc(sd.sun_position)})</div>
        <p>Thema: <strong>${esc(sd.theme)}</strong>. ${esc(acDecanText)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Leitstern Sirius (Sopdet)</h3><span class="pillar-badge">${esc(sir.star_name)}</span></div>
        <div class="pillar-pos">${esc(sir.position)} (Abstand zur Sonne: ${sir.sun_distance_deg}°)</div>
        <p>${esc(sir.note)}</p>
      </div>
    `;
  }

  // -------------------------------------------------------------------------
  // AUSBAUSTUFE 3: VEDISCH (JYOTISH) & TIBETISCH
  // -------------------------------------------------------------------------
  const RASHI_SANSKRIT = [
    "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
    "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena",
  ];
  const RASHI_DE_SHORT = [
    "Wid", "Sti", "Zwi", "Kre", "Löw", "Jun",
    "Waa", "Sko", "Sch", "Ste", "Was", "Fis",
  ];
  const SOUTH_CELL_POS = {
    11: [0, 0], 0: [1, 0], 1: [2, 0], 2: [3, 0],
    3: [3, 1], 4: [3, 2],
    5: [3, 3], 6: [2, 3], 7: [1, 3], 8: [0, 3],
    9: [0, 2], 10: [0, 1],
  };
  const NORTH_HOUSE_CENTERS = [
    [210, 108], [110, 52], [52, 110], [108, 210],
    [52, 310], [110, 368], [210, 312], [310, 368],
    [368, 310], [312, 210], [368, 110], [310, 52],
  ];
  const NORTH_SIGN_LABEL_POS = [
    [210, 165], [110, 82], [82, 110], [165, 210],
    [82, 310], [110, 338], [210, 255], [310, 338],
    [338, 310], [255, 210], [338, 110], [310, 82],
  ];

  let vedicViewState = { vedic: null, varga: "d1", style: "south", controlsBound: false };

  function renderVedicChart(vedic, vargaKey = "d1", style = "south") {
    const container = document.getElementById("vedic-chart-container");
    if (!container || !vedic?.charts?.[vargaKey]) return;
    container.innerHTML = "";
    const chartObj = vedic.charts[vargaKey];
    const svg = svgEl("svg", { viewBox: "0 0 420 420", role: "img", "aria-label": `${chartObj.title} (${style === "south" ? "Südindisch" : "Nordindisch"})` });

    if (style === "south") {
      // Äußeres 4x4-Raster (10..410, jede Zelle 100x100), Mitte 2x2 leer für Metadaten
      for (let signIdx = 0; signIdx < 12; signIdx += 1) {
        const [col, row] = SOUTH_CELL_POS[signIdx];
        const x = 10 + col * 100;
        const y = 10 + row * 100;
        const isLagna = signIdx === chartObj.lagna_sign;
        svg.appendChild(svgEl("rect", {
          x, y, width: 100, height: 100,
          fill: isLagna ? "rgba(212, 178, 114, 0.12)" : "#1a1713",
          stroke: isLagna ? "#d4b272" : "rgba(212, 178, 114,0.28)",
          "stroke-width": isLagna ? "1.8" : "1.2",
        }));

        if (isLagna) {
          svg.appendChild(svgEl("line", { x1: x, y1: y + 24, x2: x + 24, y2: y, stroke: "#d4b272", "stroke-width": "1.6" }));
          const lg = svgEl("text", { x: x + 6, y: y + 14, fill: "#d4b272", "font-size": "10", "font-weight": "700" });
          lg.textContent = "Lg";
          svg.appendChild(lg);
        }

        const rashiName = RASHI_SANSKRIT[signIdx];
        const signTitle = svgEl("text", { x: x + 94, y: y + 15, "text-anchor": "end", fill: "#8e8374", "font-size": "9.5" });
        signTitle.textContent = `${signIdx + 1} · ${RASHI_DE_SHORT[signIdx]}`;
        svg.appendChild(signTitle);

        const occ = chartObj.signs[rashiName] || [];
        if (occ.length) {
          const line1 = occ.slice(0, 3).join(" ");
          const line2 = occ.slice(3, 6).join(" ");
          const line3 = occ.slice(6).join(" ");
          const lines = [line1, line2, line3].filter(Boolean);
          const startY = y + (lines.length === 1 ? 58 : lines.length === 2 ? 48 : 42);
          lines.forEach((ln, idx) => {
            const t = svgEl("text", {
              x: x + 50,
              y: startY + idx * 17,
              "text-anchor": "middle",
              fill: "#79a885",
              "font-size": "13",
              "font-weight": "700",
            });
            t.textContent = ln;
            svg.appendChild(t);
          });
        }
      }
      // Innenbox (110..310)
      svg.appendChild(svgEl("rect", { x: 110, y: 110, width: 200, height: 200, fill: "#111015", stroke: "rgba(212, 178, 114,0.28)", "stroke-width": "1.2" }));
      const centerTitle = svgEl("text", { x: 210, y: 185, "text-anchor": "middle", fill: "#d4b272", "font-size": "15", "font-weight": "700" });
      centerTitle.textContent = chartObj.title;
      svg.appendChild(centerTitle);
      const centerSub = svgEl("text", { x: 210, y: 208, "text-anchor": "middle", fill: "#f4efe6", "font-size": "11.5" });
      centerSub.textContent = `Lagna: ${RASHI_SANSKRIT[chartObj.lagna_sign]}`;
      svg.appendChild(centerSub);
      const centerAy = svgEl("text", { x: 210, y: 229, "text-anchor": "middle", fill: "#8e8374", "font-size": "10.5" });
      centerAy.textContent = `${vedic.ayanamsa.label} (${vedic.ayanamsa.display})`;
      svg.appendChild(centerAy);
    } else {
      // Nordindisches Diamant-Chart
      svg.appendChild(svgEl("rect", { x: 10, y: 10, width: 400, height: 400, fill: "#1a1713", stroke: "#d4b272", "stroke-width": "1.8" }));
      svg.appendChild(svgEl("line", { x1: 10, y1: 10, x2: 410, y2: 410, stroke: "rgba(212, 178, 114,0.28)", "stroke-width": "1.3" }));
      svg.appendChild(svgEl("line", { x1: 410, y1: 10, x2: 10, y2: 410, stroke: "rgba(212, 178, 114,0.28)", "stroke-width": "1.3" }));
      svg.appendChild(svgEl("polygon", {
        points: "210,10 10,210 210,410 410,210",
        fill: "none",
        stroke: "#79a885",
        "stroke-width": "1.5",
      }));

      for (let h = 0; h < 12; h += 1) {
        const signIdx = (chartObj.lagna_sign + h) % 12;
        const rashiName = RASHI_SANSKRIT[signIdx];
        const [sx, sy] = NORTH_SIGN_LABEL_POS[h];
        const signNum = svgEl("text", {
          x: sx, y: sy + 4, "text-anchor": "middle",
          fill: h === 0 ? "#d4b272" : "#8e8374",
          "font-size": h === 0 ? "11.5" : "10",
          "font-weight": h === 0 ? "700" : "600",
        });
        signNum.textContent = h === 0 ? `${signIdx + 1} (Lg)` : String(signIdx + 1);
        svg.appendChild(signNum);

        const occ = chartObj.signs[rashiName] || [];
        if (occ.length) {
          const [cx, cy] = NORTH_HOUSE_CENTERS[h];
          const l1 = occ.slice(0, 3).join(" ");
          const l2 = occ.slice(3).join(" ");
          const lines = [l1, l2].filter(Boolean);
          lines.forEach((ln, idx) => {
            const t = svgEl("text", {
              x: cx,
              y: cy + (lines.length === 1 ? 4 : -4 + idx * 14),
              "text-anchor": "middle",
              fill: "#79a885",
              "font-size": "12",
              "font-weight": "700",
            });
            t.textContent = ln;
            svg.appendChild(t);
          });
        }
      }
      const nTitle = svgEl("text", { x: 210, y: 207, "text-anchor": "middle", fill: "#d4b272", "font-size": "11", "font-weight": "700" });
      nTitle.textContent = chartObj.title;
      svg.appendChild(nTitle);
    }

    container.appendChild(svg);
  }

  function renderVedic(payload) {
    const vd = payload.vedic;
    const inp = payload.input;
    const meta = payload.metadata;
    vedicViewState.vedic = vd;

    document.getElementById("vedic-heading").textContent = inp.name
      ? `Jyotish-Horoskop für ${inp.name}`
      : "Vedische Astrologie (Jyotish)";
    document.getElementById("vedic-subheading").textContent = formatDateHeader(inp, meta);

    const pills = [
      `Ayanamsa: ${vd.ayanamsa.label} (${vd.ayanamsa.display})`,
      `Lagna: ${vd.lagna.sign.sanskrit}`,
      `Janma Nakshatra: ${vd.janma_nakshatra.name} (Pada ${vd.janma_nakshatra.pada})`,
    ];
    document.getElementById("vedic-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    const curMd = vd.dasha.current_mahadasha;
    const curAd = vd.dasha.current_antardasha;
    document.getElementById("vedic-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Lagna (Aszendent)</h3><span class="pillar-badge">${esc(vd.lagna.sign.sanskrit)} · ${esc(vd.lagna.sign.name)}</span></div>
        <div class="pillar-pos">${esc(vd.lagna.position)} · Herrscher: ${esc(vd.lagna.sign.lord_name)}</div>
        <p>Nakshatra: <strong>${esc(vd.lagna.nakshatra.name)}</strong> (Pada ${vd.lagna.nakshatra.pada}, Gottheit ${esc(vd.lagna.nakshatra.deity)}) · D9: ${esc(vd.lagna.navamsa_sign.sanskrit)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Mond &amp; Janma Nakshatra</h3><span class="pillar-badge">${esc(vd.janma_nakshatra.name)}</span></div>
        <div class="pillar-pos">Janma Rashi: ${esc(vd.janma_rashi.sanskrit)} (${esc(vd.janma_rashi.name)}) · Pada ${vd.janma_nakshatra.pada}</div>
        <p>Nakshatra-Herrscher: <strong>${esc(vd.janma_nakshatra.lord_name)}</strong> · Symbol: ${esc(vd.janma_nakshatra.symbol)} · Gottheit: ${esc(vd.janma_nakshatra.deity)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Vimshottari Dasha</h3><span class="pillar-badge">${esc(curMd ? curMd.lord_name : vd.dasha.start_lord_name)}</span></div>
        <div class="pillar-pos">Geburtsrest: ${esc(vd.dasha.balance_at_birth_display)} (${esc(vd.dasha.start_lord_name)})</div>
        <p>Aktiv (${esc(vd.dasha.target_date)}): <strong>${esc(curMd ? curMd.lord_name : "–")}</strong> / ${esc(curAd ? curAd.lord_name : "–")} (${esc(curAd ? `${curAd.start} bis ${curAd.end}` : "–")})</p>
      </div>
    `;

    if (!vedicViewState.controlsBound) {
      vedicViewState.controlsBound = true;
      document.querySelectorAll("[data-vedic-varga]").forEach((btn) => {
        btn.addEventListener("click", () => {
          vedicViewState.varga = btn.dataset.vedicVarga;
          document.querySelectorAll("[data-vedic-varga]").forEach((b) => b.classList.toggle("active", b === btn));
          renderVedicChart(vedicViewState.vedic, vedicViewState.varga, vedicViewState.style);
        });
      });
      document.querySelectorAll("[data-vedic-style]").forEach((btn) => {
        btn.addEventListener("click", () => {
          vedicViewState.style = btn.dataset.vedicStyle;
          document.querySelectorAll("[data-vedic-style]").forEach((b) => b.classList.toggle("active", b === btn));
          renderVedicChart(vedicViewState.vedic, vedicViewState.varga, vedicViewState.style);
        });
      });
    }
    renderVedicChart(vd, vedicViewState.varga, vedicViewState.style);

    document.querySelector("#vedic-graha-table tbody").innerHTML = vd.grahas.map((g) => {
      const dignityTags = [];
      if (g.dignity !== "Neutral") dignityTags.push(g.dignity);
      if (g.vargottama) dignityTags.push("Vargottama");
      return `
        <tr>
          <td><strong>${esc(g.symbol)} ${esc(g.sanskrit)}</strong> <span class="muted">(${esc(g.name)})</span>${g.retrograde && g.key !== "rahu" && g.key !== "ketu" ? ' <span class="retro-tag">℞</span>' : ""}</td>
          <td class="mono-cell">${esc(g.position)}</td>
          <td>${g.house}. Bhava</td>
          <td>${esc(g.nakshatra.name)} (${g.nakshatra.pada}) <span class="muted">· ${esc(g.nakshatra.lord_name)}</span></td>
          <td>${esc(g.navamsa_sign.sanskrit)} <span class="muted">(${esc(g.navamsa_sign.name)})</span></td>
          <td>${dignityTags.length ? esc(dignityTags.join(" · ")) : '<span class="muted">Neutral</span>'}</td>
        </tr>
      `;
    }).join("");

    // Interaktive Vimshottari-Dasha-Zeitachse
    const timelineEl = document.getElementById("vedic-dasha-timeline");
    const antardashaEl = document.getElementById("vedic-antardasha-panel");
    const mds = vd.dasha.mahadashas || [];
    let selectedIdx = mds.findIndex((m) => m.is_current);
    if (selectedIdx < 0) selectedIdx = 0;

    function renderAntardashas(idx) {
      const md = mds[idx];
      if (!md) return;
      timelineEl.querySelectorAll(".dasha-seg").forEach((el, i) => el.classList.toggle("is-selected", i === idx));
      antardashaEl.innerHTML = `
        <div class="antardasha-head">
          <strong>Mahadasha ${esc(md.lord_name)} (${md.years} Jahre · ${esc(md.start)} bis ${esc(md.end)})</strong>
          <span>${md.is_current ? "Aktive Hauptphase" : md.is_birth_dasha ? "Geburts-Mahadasha" : "Antardasha-Übersicht"}</span>
        </div>
        <div class="antardasha-grid">
          ${md.antardashas.map((ad) => `
            <div class="antardasha-card ${ad.is_current ? "is-current" : ""}">
              <div class="ad-title">
                <span>${esc(md.lord_name)} / ${esc(ad.lord_name)}</span>
                <span class="muted">${ad.years.toFixed(2)} J.</span>
              </div>
              <div class="ad-dates">${esc(ad.start)} → ${esc(ad.end)}</div>
            </div>
          `).join("")}
        </div>
      `;
    }

    timelineEl.innerHTML = mds.map((md, idx) => `
      <button type="button"
              class="dasha-seg ${md.is_current ? "is-current" : ""} ${idx === selectedIdx ? "is-selected" : ""}"
              style="flex: ${md.years} 1 0;"
              data-md-idx="${idx}"
              title="${esc(md.lord_name)}: ${esc(md.start)} bis ${esc(md.end)} (${md.years} Jahre)">
        <span class="ds-lord">${esc(md.lord_name)}</span>
        <span class="ds-years">${esc(md.start.slice(0, 4))}–${esc(md.end.slice(0, 4))}</span>
      </button>
    `).join("");

    timelineEl.querySelectorAll(".dasha-seg").forEach((btn) => {
      btn.addEventListener("click", () => renderAntardashas(Number(btn.dataset.mdIdx)));
    });
    renderAntardashas(selectedIdx);
  }

  function renderTibetan(payload) {
    const tb = payload.tibetan;
    const ng = tb.nagtsi;
    const by = ng.birth_year;
    const outlook = tb.year_outlook;
    const inp = payload.input;
    const meta = payload.metadata;

    document.getElementById("tibetan-heading").textContent = inp.name
      ? `Tibetisches Horoskop für ${inp.name}`
      : "Tibetische Astrologie (Nagtsi & Kartsi)";
    document.getElementById("tibetan-subheading").textContent = `${formatDateHeader(inp, meta)} · ${tb.gender}`;

    const pills = [
      `${by.animal.symbol} ${by.title}`,
      `Mewa ${ng.mewa.number} ${ng.mewa.color}`,
      `Geburts-Parkha: ${ng.parkha.birth.trigram} ${ng.parkha.birth.name}`,
      `Phugpa: ${tb.kartsi.birth_day.display}`,
    ];
    document.getElementById("tibetan-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("tibetan-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(by.animal.symbol)} ${esc(by.title)}</h3><span class="pillar-badge">Tibetisches Jahr ${by.tibetan_year}</span></div>
        <div class="pillar-pos">${esc(by.polarity)} · Rabjung ${by.rabjung}, Jahr ${by.year_in_rabjung}</div>
        <p>${ng.born_before_losar ? `Geboren vor Losar (${esc(ng.birth_losar)}): zählt zum tibetischen Vorjahr.` : `Geboren nach Losar (${esc(ng.birth_losar)}).`} Tibetisch: <em>${esc(by.animal.tibetan)}</em>.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Geburts-Mewa ${ng.mewa.number}</h3><span class="pillar-badge">${esc(ng.mewa.color)} · ${esc(ng.mewa.element)}</span></div>
        <div class="pillar-pos">Stichtag-Jahr (${outlook.current_year.western_year}): Mewa ${outlook.current_mewa.number} ${esc(outlook.current_mewa.color)}</div>
        <p>Das magische Quadrat ordnet deinem Geburtsjahr die zentrale Lebenszahl <strong>${ng.mewa.number}</strong> mit Element <strong>${esc(ng.mewa.element)}</strong> zu.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Parkha (8 Trigramme)</h3><span class="pillar-badge">${esc(ng.parkha.birth.trigram)} ${esc(ng.parkha.birth.name)}</span></div>
        <div class="pillar-pos">Lebensjahr (${outlook.tibetan_age}. Jahr): ${esc(ng.parkha.current_year.trigram)} ${esc(ng.parkha.current_year.name)} (${esc(ng.parkha.current_year.direction)})</div>
        <p>${esc(ng.parkha.current_year.meaning)}. <span class="muted">${esc(ng.parkha.current_method)}</span></p>
      </div>
    `;

    // Mewa 3x3 Quadrat
    document.getElementById("tibetan-mewa-grid").innerHTML = ng.mewa.square.flat().map((cell, idx) => `
      <div class="mewa-cell ${idx === 4 ? "is-center" : ""}">
        <div class="mewa-num">${cell.number}</div>
        <div class="mewa-dir">${esc(cell.direction)}</div>
        <div class="mewa-el"><span class="mewa-dot" style="background:${esc(cell.hex)}"></span>${esc(cell.color)} · ${esc(cell.element)}</div>
      </div>
    `).join("");

    // 5 Kräfte Balken
    document.getElementById("tibetan-forces-meta").textContent =
      `Vergleich deiner Geburtskräfte mit dem Jahr ${outlook.current_year.title} (Losar ${outlook.losar})`;
    document.getElementById("tibetan-forces-list").innerHTML = ng.forces.map((f) => {
      const cls = f.strength >= 75 ? "high" : f.strength >= 50 ? "mid" : "low";
      return `
        <div class="force-row">
          <div class="force-top">
            <strong>${esc(f.element_symbol)} ${esc(f.name)} <span class="muted">(${esc(f.label)} · ${esc(f.tibetan)})</span></strong>
            <span><strong>${f.strength}/100</strong></span>
          </div>
          <div class="force-meta">Geburt: <strong>${esc(f.element)}</strong> vs. Jahr: <strong>${esc(f.year_element)}</strong> → ${esc(f.relationship)}</div>
          <div class="force-bar-track"><div class="force-bar-fill ${cls}" style="width:${f.strength}%"></div></div>
        </div>
      `;
    }).join("");

    // Kartsi Phugpa Karten
    const renderKartsiCard = (title, kd) => {
      const flags = [];
      if (kd.is_leap_month) flags.push("Schaltmonat");
      if (kd.is_doubled_day) flags.push(kd.is_leap_day ? "Doppelter Tag (1.)" : "Doppelter Tag (2.)");
      if (kd.previous_day_skipped) flags.push("Vortag ausgelassen");
      flags.push(kd.waxing ? "Zunehmender Mond" : "Abnehmender Mond");
      const pers = kd.personal_day ? `<p>Persönliche Qualität: <strong>${esc(kd.personal_day.type)}</strong> (${esc(kd.personal_day.quality)})</p>` : "";
      const specs = kd.special_days?.length ? `<p>Besonderheit: <strong>${esc(kd.special_days.join(", "))}</strong></p>` : "";
      return `
        <div class="pillar-card">
          <div class="pillar-top"><h3>${esc(title)} (${esc(kd.western_date)})</h3><span class="pillar-badge">${esc(kd.weekday.name)} · ${esc(kd.weekday.planet)}</span></div>
          <div class="pillar-pos">${esc(kd.display)}</div>
          <p>Tithi-Gruppe: <strong>${esc(kd.tithi_group.name)}</strong> — ${esc(kd.tithi_group.description)}.</p>
          ${pers}
          ${specs}
          <p class="muted">${esc(flags.join(" · "))} · ${esc(kd.weekday.tibetan)}</p>
        </div>
      `;
    };
    document.getElementById("tibetan-kartsi-grid").innerHTML =
      renderKartsiCard("Geburtstag im Phugpa-Kalender", tb.kartsi.birth_day) +
      renderKartsiCard(`Stichtag (${tb.year_outlook.target_date})`, tb.kartsi.target_day);
  }

  function renderZiWei(payload) {
    const zw = payload.ziwei;
    const inp = payload.input;
    const meta = payload.metadata;
    document.getElementById("ziwei-heading").textContent = inp.name
      ? `Zi Wei Dou Shu für ${inp.name}`
      : "Zi Wei Dou Shu (Purpurstern-Astrologie)";
    document.getElementById("ziwei-subheading").textContent = `${formatDateHeader(inp, meta)} · Wahre Sonnenzeit ${zw.true_solar_time} · ${zw.gender}`;

    const pills = [
      zw.five_elements_class,
      `Mondkalender: ${zw.lunar_date}`,
      `Tierkreis: ${zw.zodiac}`,
      `Lebensherrscher: ${zw.soul_star}`,
      `Körperherrscher: ${zw.body_star}`,
    ];
    document.getElementById("ziwei-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    const board = document.getElementById("ziwei-board");
    const gridCells = [];
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 4; c++) {
        if (r >= 1 && r <= 2 && c >= 1 && c <= 2) {
          if (r === 1 && c === 1) {
            gridCells.push(`
              <div class="ziwei-center">
                <h3>✦ ${esc(zw.five_elements_class)}</h3>
                <p><strong>Lebenspalast:</strong> ${esc(zw.soul_palace_name)}</p>
                <p><strong>Körperpalast:</strong> ${esc(zw.body_palace_name)}</p>
                <p><strong>Lebensherrscher:</strong> ${esc(zw.soul_star)}</p>
                <p><strong>Körperherrscher:</strong> ${esc(zw.body_star)}</p>
                <p><strong>Vier Säulen:</strong> ${esc(zw.chinese_date)}</p>
                <p class="muted">Klicke auf einen Palast, um seine 4-Palast-Achse (San Fang Si Zheng) zu markieren.</p>
              </div>
            `);
          }
          continue;
        }
        const p = zw.palaces.find((item) => item.grid_row === r && item.grid_col === c);
        if (!p) continue;
        const majHtml = p.major_stars.length
          ? p.major_stars
              .map(
                (s) =>
                  `<div class="ziwei-star major"><span>${esc(s.name)}</span><small>${esc(s.brightness)}${s.mutagen ? " · " + esc(s.mutagen) : ""}</small></div>`
              )
              .join("")
          : '<div class="ziwei-star empty">Leerer Palast</div>';
        const minHtml = p.minor_stars.slice(0, 4).map((s) => `<span class="ziwei-minor">${esc(s.name)}</span>`).join("");
        const badges = [
          p.is_soul_palace ? '<span class="zw-tag soul">Ming</span>' : "",
          p.is_body_palace ? '<span class="zw-tag body">Shen</span>' : "",
          p.is_yearly_palace ? `<span class="zw-tag year">${zw.target_year}</span>` : "",
        ]
          .filter(Boolean)
          .join("");
        gridCells.push(`
          <div class="ziwei-palace ${p.is_soul_palace ? "is-soul" : ""} ${p.is_yearly_palace ? "is-yearly" : ""}" data-palace="${esc(p.key)}" data-surrounded="${esc(JSON.stringify(p.surrounded_keys))}">
            <div class="zw-palace-top">
              <strong>${esc(p.name)}</strong>
              <span>${badges}</span>
            </div>
            <div class="zw-stars">${majHtml}</div>
            <div class="zw-minors">${minHtml}</div>
            <div class="zw-palace-foot">
              <span>${esc(p.heavenly_stem)} · ${esc(p.earthly_branch)}</span>
              <span>${p.decadal_range.length === 2 ? `${p.decadal_range[0]}–${p.decadal_range[1]} J.` : ""}</span>
            </div>
          </div>
        `);
      }
    }
    board.innerHTML = gridCells.join("");

    board.querySelectorAll(".ziwei-palace").forEach((el) => {
      el.addEventListener("click", () => {
        const keys = JSON.parse(el.dataset.surrounded || "[]");
        board.querySelectorAll(".ziwei-palace").forEach((cell) => {
          cell.classList.toggle("is-surrounded", keys.includes(cell.dataset.palace));
        });
      });
    });

    const sihuaBadges = (zw.yearly_mutagens || []).map(
      (m) => `<span class="axis-badge">${zw.target_year} ${esc(m.transformation)}: ${esc(m.star)}</span>`
    );
    document.getElementById("ziwei-sihua").innerHTML = sihuaBadges.join("");
  }

  function renderNineStarKi(payload) {
    const nsk = payload.nine_star_ki;
    const inp = payload.input;
    const meta = payload.metadata;
    document.getElementById("nsk-heading").textContent = inp.name
      ? `Nine Star Ki für ${inp.name} (${nsk.profile_code})`
      : `Nine Star Ki (${nsk.profile_code})`;
    document.getElementById("nsk-subheading").textContent = `${formatDateHeader(inp, meta)} · Solarjahr ${nsk.solar_year}`;

    const pills = [
      `Profil ${nsk.profile_code}`,
      nsk.born_before_lichun ? "Vor Li Chun geboren (Vorjahr)" : "Nach Li Chun geboren",
      `Weltjahr ${nsk.target_cycle.target_solar_year}: ${nsk.target_cycle.world_year_info.name}`,
    ];
    document.getElementById("nsk-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    const cards = [
      { title: "Hauptzahl (Honmei-sei)", data: nsk.principal, extra: "Erwachsenen-Natur & Lebensweg" },
      { title: "Charakterzahl (Getsumei-sei)", data: nsk.character, extra: nsk.dynamics.principal_vs_character },
      { title: "Energiezahl (Ausdruck)", data: nsk.energetic, extra: nsk.dynamics.principal_vs_energetic },
    ];
    document.getElementById("nsk-hero-grid").innerHTML = cards
      .map(
        (c) => `
        <div class="pillar-card">
          <div class="pillar-top"><h3>${esc(c.data.symbol)} ${esc(c.data.name)}</h3><span class="pillar-badge">${esc(c.title)}</span></div>
          <div class="pillar-pos">${esc(c.data.element)} · ${esc(c.data.direction)} · ${esc(c.data.trigram)}</div>
          <p>${esc(c.data.traits)}</p>
          <p class="muted">${esc(c.extra)}</p>
        </div>
      `
      )
      .join("");

    document.getElementById("nsk-loshu-grid").innerHTML = nsk.loshu_matrix
      .flat()
      .map(
        (cell) => `
        <div class="mewa-cell ${cell.is_personal ? "is-center" : ""}">
          <div class="mewa-num">${cell.star}</div>
          <div class="mewa-dir">Palast ${cell.palace} · ${esc(cell.star_info.direction)}</div>
          <div class="mewa-el">${esc(cell.star_info.symbol)} ${esc(cell.star_info.element)}</div>
        </div>
      `
      )
      .join("");

    const tc = nsk.target_cycle;
    document.getElementById("nsk-cycle-desc").textContent = `${tc.target_date}: Haus ${tc.personal_house} (${tc.season})`;

    const svg = document.getElementById("nsk-cycle-svg");
    svg.innerHTML = "";
    const cx = 160, cy = 160, r = 112;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(255,255,255,0.14)", "stroke-width": 1.5 }));
    for (let h = 1; h <= 9; h++) {
      const ang = ((h - 1) * 40 - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const active = h === tc.personal_house;
      svg.appendChild(
        svgEl("circle", {
          cx: x, cy: y, r: active ? 22 : 16,
          fill: active ? "#d4b272" : "rgba(255,255,255,0.08)",
          stroke: active ? "#fff" : "rgba(255,255,255,0.22)",
          "stroke-width": active ? 2 : 1,
        })
      );
      const txt = svgEl("text", {
        x, y: y + 4, "text-anchor": "middle", "font-size": active ? "13" : "11",
        "font-weight": active ? "700" : "500", fill: active ? "#111" : "#f4efe6",
      });
      txt.textContent = String(h);
      svg.appendChild(txt);
    }
    const centerTxt = svgEl("text", { x: cx, y: cy - 4, "text-anchor": "middle", "font-size": "12", fill: "#d4b272", "font-weight": "700" });
    centerTxt.textContent = `Haus ${tc.personal_house}`;
    svg.appendChild(centerTxt);
    const subTxt = svgEl("text", { x: cx, y: cy + 14, "text-anchor": "middle", "font-size": "10", fill: "#a9b6d0" });
    subTxt.textContent = tc.season.split("(")[0].trim();
    svg.appendChild(subTxt);
  }

  function renderAztec(payload) {
    const az = payload.aztec;
    const inp = payload.input;
    const tp = az.tonalpohualli;
    const s = tp.sign;
    document.getElementById("aztec-heading").textContent = inp.name
      ? `Aztekisches Profil für ${inp.name}: ${tp.label}`
      : `Tonalpohualli: ${tp.label}`;
    document.getElementById("aztec-subheading").textContent = `${az.date_iso} · Tag ${tp.day_in_cycle}/260 · Korrelation ${az.correlation}`;

    const pills = [
      `Trecena ${az.trecena.number}: ${az.trecena.label}`,
      `Xiuhpohualli: ${az.xiuhpohualli.label}`,
      `Jahresträger: ${az.xiuhpohualli.year_bearer.label}`,
    ];
    if (az.sunrise_check) {
      pills.push(az.sunrise_check.before_sunrise ? "Vor Sonnenaufgang" : "Nach Sonnenaufgang");
    }
    document.getElementById("aztec-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("aztec-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(s.symbol)} ${esc(tp.label)}</h3><span class="pillar-badge">${esc(s.direction)} · ${esc(s.color)}</span></div>
        <div class="pillar-pos">Gottheit: ${esc(s.deity)}</div>
        <p>${esc(s.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Zahl ${tp.number}: ${esc(tp.nahuatl_number)}</h3><span class="pillar-badge">Trecena ${az.trecena.number}/20</span></div>
        <div class="pillar-pos">${esc(az.trecena.label)}</div>
        <p>${esc(tp.number_theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>☀ ${esc(az.xiuhpohualli.label)}</h3><span class="pillar-badge">365-Tage-Jahr</span></div>
        <div class="pillar-pos">Jahresträger: ${esc(az.xiuhpohualli.year_bearer.label)}</div>
        <p>${az.xiuhpohualli.is_nemontemi ? "Nemontemi (5 heilige Schalttage der Einkehr)." : "Regulärer 20-Tage-Sonnenmonat (Veintena)."}</p>
      </div>
    `;

    // Aztekischer Richtungs-Kompass (SVG)
    const svg = document.getElementById("aztec-svg");
    svg.innerHTML = "";
    const cx = 160, cy = 160;
    svg.appendChild(svgEl("circle", { cx, cy, r: 120, fill: "rgba(255,255,255,0.03)", stroke: "rgba(212, 178, 114,0.35)", "stroke-width": 2 }));
    svg.appendChild(svgEl("circle", { cx, cy, r: 72, fill: "rgba(212, 178, 114,0.09)", stroke: "rgba(255,255,255,0.18)", "stroke-width": 1.2 }));
    const dirs = [
      { name: "Norden", x: 160, y: 26, color: "#dfe6f5" },
      { name: "Osten", x: 290, y: 164, color: "#d97a62" },
      { name: "Süden", x: 160, y: 302, color: "#d4b272" },
      { name: "Westen", x: 30, y: 164, color: "#6e9bbf" },
    ];
    dirs.forEach((d) => {
      const active = d.name === s.direction;
      const t = svgEl("text", { x: d.x, y: d.y, "text-anchor": "middle", "font-size": active ? "13" : "11", "font-weight": active ? "700" : "500", fill: active ? d.color : "#8c9bb8" });
      t.textContent = active ? `★ ${d.name}` : d.name;
      svg.appendChild(t);
    });
    const symTxt = svgEl("text", { x: cx, y: cy - 4, "text-anchor": "middle", "font-size": "32" });
    symTxt.textContent = s.symbol;
    svg.appendChild(symTxt);
    const lblTxt = svgEl("text", { x: cx, y: cy + 26, "text-anchor": "middle", "font-size": "13", fill: "#f4efe6", "font-weight": "700" });
    lblTxt.textContent = `${tp.number} ${s.nahuatl}`;
    svg.appendChild(lblTxt);

    document.getElementById("aztec-trecena-strip").innerHTML = az.trecena.days
      .map(
        (d) => `
        <div class="trecena-day ${d.is_birth ? "is-active" : ""}">
          <strong>${d.number}</strong>
          <span>${esc(d.symbol)}</span>
          <small>${esc(d.nahuatl)}</small>
        </div>
      `
      )
      .join("");

    const comp = az.companions;
    document.getElementById("aztec-companions-grid").innerHTML = `
      <div class="pillar-card"><div class="pillar-top"><h3>🌙 Herr der Nacht</h3></div><div class="pillar-pos">${esc(comp.night_lord.name)}</div><p>${esc(comp.night_lord.role)} — ${esc(comp.night_lord.theme)}</p></div>
      <div class="pillar-card"><div class="pillar-top"><h3>☀ Herr des Tages</h3></div><div class="pillar-pos">${esc(comp.day_lord)}</div><p>Regiert die Zahl ${tp.number} im Tonalpohualli.</p></div>
      <div class="pillar-card"><div class="pillar-top"><h3>🪶 Heiliger Vogel</h3></div><div class="pillar-pos">${esc(comp.sacred_bird)}</div><p>Fliegender Begleiter des Tageszeichens.</p></div>
    `;
  }

  function renderMahabote(payload) {
    const mb = payload.mahabote;
    const inp = payload.input;
    const an = mb.animal;
    const bh = mb.birth_house;
    const ty = mb.thet_yauk;

    document.getElementById("mahabote-heading").textContent = inp.name
      ? `Mahabote für ${inp.name}: ${an.symbol} ${an.animal}`
      : `Mahabote: ${an.symbol} ${an.animal}`;
    document.getElementById("mahabote-subheading").textContent = `${mb.date_iso} · Myanmar-Era ${mb.myanmar_year} · ${an.label}`;

    const pills = [
      `Geburtshaus: ${bh.key} (${bh.quality})`,
      `Planet: ${an.planet}`,
      `Richtung: ${an.direction}`,
      `Thet-Yauk (${ty.running_year}. Jahr): ${ty.current.animal}`,
    ];
    if (mb.time_assumed) pills.push("Mittwoch: Vormittag angenommen (keine Uhrzeit)");
    document.getElementById("mahabote-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("mahabote-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(an.symbol)} ${esc(an.animal)}</h3><span class="pillar-badge">${esc(an.label)}</span></div>
        <div class="pillar-pos">${esc(an.planet)} · ${esc(an.direction)} · ${esc(an.element)}</div>
        <p>${esc(an.traits)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🏛 Haus ${esc(bh.key)}</h3><span class="pillar-badge">${esc(bh.quality)}</span></div>
        <div class="pillar-pos">${esc(bh.de)}</div>
        <p>${esc(bh.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🔄 Thet-Yauk: ${esc(ty.current.symbol)} ${esc(ty.current.animal)}</h3><span class="pillar-badge">${ty.running_year}. Lebensjahr</span></div>
        <div class="pillar-pos">${esc(ty.current.planet)} · ${esc(ty.current.direction)}</div>
        <p>${esc(ty.current.traits)}</p>
      </div>
    `;

    // Mahabote 7-Häuser-Kreuz SVG
    const slotCoords = {
      "top-center": [170, 50],
      "middle-left": [70, 140],
      "middle-center": [170, 140],
      "middle-right": [270, 140],
      "bottom-left": [70, 235],
      "bottom-center": [170, 235],
      "bottom-right": [270, 235],
    };
    const svg = document.getElementById("mahabote-svg");
    svg.innerHTML = "";
    const links = [
      ["top-center", "middle-center"],
      ["middle-left", "middle-center"],
      ["middle-center", "middle-right"],
      ["middle-center", "bottom-center"],
      ["bottom-left", "bottom-center"],
      ["bottom-center", "bottom-right"],
    ];
    links.forEach(([a, b]) => {
      const [x1, y1] = slotCoords[a];
      const [x2, y2] = slotCoords[b];
      svg.appendChild(svgEl("line", { x1, y1, x2, y2, stroke: "rgba(255,255,255,0.2)", "stroke-width": 2 }));
    });
    mb.houses.forEach((h) => {
      const [x, y] = slotCoords[h.slot] || [170, 140];
      const active = h.is_birth_house;
      svg.appendChild(
        svgEl("rect", {
          x: x - 44, y: y - 30, width: 88, height: 60, rx: 10,
          fill: active ? "rgba(212, 178, 114,0.22)" : "rgba(14,13,18,0.92)",
          stroke: active ? "#d4b272" : h.quality === "günstig" ? "rgba(121, 168, 133,0.5)" : "rgba(199,104,82,0.45)",
          "stroke-width": active ? 2.4 : 1.3,
        })
      );
      const t1 = svgEl("text", { x, y: y - 8, "text-anchor": "middle", "font-size": "11", "font-weight": "700", fill: active ? "#d4b272" : "#eef2fb" });
      t1.textContent = h.key;
      svg.appendChild(t1);
      const t2 = svgEl("text", { x, y: y + 12, "text-anchor": "middle", "font-size": "11", fill: "#b7c4dc" });
      t2.textContent = `${h.planet_symbol} ${h.planet_name}`;
      svg.appendChild(t2);
    });

    document.getElementById("mahabote-animals-grid").innerHTML = Object.entries(mb.all_animals)
      .map(
        ([k, info]) => `
        <div class="wewaran-card ${k === mb.animal_key ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(info.label)} · ${esc(info.direction)}</div>
          <div class="wewaran-val">${esc(info.symbol)} ${esc(info.animal)}</div>
          <small class="muted">${esc(info.planet)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderPawukon(payload) {
    const pw = payload.pawukon;
    const inp = payload.input;
    const b = pw.birth;
    const t = pw.target;

    document.getElementById("pawukon-heading").textContent = inp.name
      ? `Balinesischer Pawukon für ${inp.name}: Wuku ${b.wuku.name}`
      : `Pawukon: Wuku ${b.wuku.name} (${b.saptawara.name} ${b.pancawara.name})`;
    document.getElementById("pawukon-subheading").textContent = `${b.date_iso} · Tag ${b.day_number} von 210 · Urip ${b.urip_sum}`;

    const pills = [
      `Wuku ${b.wuku.name} (${b.wuku.index + 1}/30)`,
      `Urip-Summe: ${b.urip_sum}`,
      `Nächstes Otonan in ${pw.otonan_cycle.days_until_next_otonan} Tagen`,
    ];
    if (b.is_galungan) pills.push("🎉 Galungan-Geburtstag!");
    document.getElementById("pawukon-pills").innerHTML = pills.map((p) => `<span class="axis-badge">${esc(p)}</span>`).join("");

    document.getElementById("pawukon-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌺 Wuku ${esc(b.wuku.name)}</h3><span class="pillar-badge">Woche ${b.wuku.index + 1}/30</span></div>
        <div class="pillar-pos">Gottheit: ${esc(b.wuku.deity)}</div>
        <p>${esc(b.wuku.meaning)}</p>
        <p class="muted">Baum: ${esc(b.wuku.tree)} · Vogel: ${esc(b.wuku.bird)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>⚖ Urip / Neptu ${b.urip_sum}</h3><span class="pillar-badge">${esc(b.saptawara.name)} + ${esc(b.pancawara.name)}</span></div>
        <div class="pillar-pos">${esc(b.saptawara.weekday)} (${b.saptawara.urip}) + ${esc(b.pancawara.name)} (${b.pancawara.urip})</div>
        <p>Richtung ${esc(b.pancawara.direction)} · Farbe ${esc(b.pancawara.color)}.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>✨ Geburts-Konjunktionen</h3><span class="pillar-badge">Tag ${b.day_number}/210</span></div>
        <div class="pillar-pos">${esc(b.triwara)} · ${esc(b.sadwara)}</div>
        <p>${b.conjunctions.length ? esc(b.conjunctions.join(" · ")) : "Regulärer Pawukon-Tag ohne Sonderkonjunktion."}</p>
      </div>
    `;

    const pct = Math.round((b.day_number / 210) * 100);
    document.getElementById("pawukon-progress").innerHTML = `
      <div class="force-top"><strong>Position im 210-Tage-Pawukon-Rad (Geburt)</strong><span>Tag ${b.day_number} / 210 (${pct}%)</span></div>
      <div class="force-bar-track"><div class="force-bar-fill mid" style="width:${pct}%"></div></div>
    `;

    document.getElementById("pawukon-wewaran-grid").innerHTML = b.wewaran
      .map(
        (w) => `
        <div class="wewaran-card">
          <div class="wewaran-cycle">${esc(w.cycle)}</div>
          <div class="wewaran-val">${esc(w.value)}</div>
        </div>
      `
      )
      .join("");

    document.getElementById("pawukon-target-card").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>📅 Stichtag ${esc(t.date_iso)}</h3><span class="pillar-badge">Wuku ${esc(t.wuku.name)}</span></div>
        <div class="pillar-pos">${esc(t.saptawara.name)} ${esc(t.pancawara.name)} · Urip ${t.urip_sum}</div>
        <p>Nächstes <strong>Galungan</strong> in <strong>${t.days_until_next_galungan} Tagen</strong> · Dein nächstes persönliches <strong>Otonan</strong> (210-Tage-Wiederkehr) in <strong>${pw.otonan_cycle.days_until_next_otonan} Tagen</strong>.</p>
        <p class="muted">${t.conjunctions.length ? esc(t.conjunctions.join(" · ")) : "Keine rituelle Hauptkonjunktion am Stichtag."}</p>
      </div>
    `;
  }

  function renderKabbalah(payload) {
    const kb = payload.kabbalah;
    const inp = payload.input;
    const meta = payload.metadata;
    const hd = kb.hebrew_date;
    const mz = kb.mazal;

    document.getElementById("kabbalah-heading").textContent = inp.name
      ? `Kabbalistisches Profil für ${inp.name}`
      : "Kabbalistische Astrologie (Mazal & Etz Chaim)";
    document.getElementById("kabbalah-subheading").textContent = `${formatDateHeader(inp, meta)} · Hebräisch: ${hd.display}`;

    const pills = [
      `Hebräisch: ${hd.display}`,
      `Parasha: ${hd.parasha}`,
      `Mazal: ${mz.symbol} ${mz.mazal}`,
      kb.sunset_check.after_sunset ? "Nach Sonnenuntergang (+1 Tag)" : "Vor Sonnenuntergang",
    ];
    document.getElementById("kabbalah-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("kabbalah-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>✡ ${esc(hd.display)}</h3><span class="pillar-badge">${hd.is_leap_year ? "Schaltjahr" : "Reguläres Jahr"}</span></div>
        <div class="pillar-pos">Parasha ${esc(hd.parasha)}</div>
        <p>${esc(kb.sunset_check.note)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(mz.symbol)} Monat ${esc(hd.month_name)}</h3><span class="pillar-badge">${esc(mz.mazal)}</span></div>
        <div class="pillar-pos">Stamm ${esc(mz.tribe)} · Buchstabe ${esc(mz.letter)}</div>
        <p>Sinn: ${esc(mz.sense)} — ${esc(mz.quality)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>☊ Tikkun (${esc(kb.tikkun.north_node_sign)})</h3><span class="pillar-badge">Seelenweg</span></div>
        <div class="pillar-pos">Nordknoten ${esc(kb.tikkun.north_node_formatted)}</div>
        <p>${esc(kb.tikkun.lesson)}</p>
      </div>
    `;

    // Lebensbaum SVG
    const svg = document.getElementById("kabbalah-tree-svg");
    svg.innerHTML = "";
    const sephMap = Object.fromEntries(kb.sephiroth.map((s) => [s.id, s]));
    kb.paths.forEach(([aId, bId]) => {
      const a = sephMap[aId], b = sephMap[bId];
      if (!a || !b) return;
      svg.appendChild(svgEl("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, stroke: "rgba(212, 178, 114,0.28)", "stroke-width": 1.6 }));
    });
    kb.sephiroth.forEach((s) => {
      const hasPlanets = s.assigned_planets.length > 0;
      svg.appendChild(
        svgEl("circle", {
          cx: s.x, cy: s.y, r: 22,
          fill: hasPlanets ? "rgba(212, 178, 114,0.22)" : "rgba(14,13,18,0.94)",
          stroke: hasPlanets ? "#d4b272" : "rgba(255,255,255,0.28)",
          "stroke-width": hasPlanets ? 2.2 : 1.3,
        })
      );
      const t1 = svgEl("text", { x: s.x, y: s.y - 3, "text-anchor": "middle", "font-size": "9.5", "font-weight": "700", fill: "#f4efe6" });
      t1.textContent = s.name;
      svg.appendChild(t1);
      const t2 = svgEl("text", { x: s.x, y: s.y + 10, "text-anchor": "middle", "font-size": "9", fill: "#d4b272" });
      t2.textContent = s.assigned_planets.map((p) => p.symbol).join(" ") || s.de;
      svg.appendChild(t2);
    });

    const maxPillar = Math.max(1, ...kb.pillars.map((p) => p.count));
    document.getElementById("kabbalah-pillars-list").innerHTML = kb.pillars
      .map((p) => {
        const w = Math.round((p.count / maxPillar) * 100);
        return `
          <div class="force-row">
            <div class="force-top"><strong>${esc(p.label)}</strong><span>${p.count} Planeten/Achsen</span></div>
            <div class="force-bar-track"><div class="force-bar-fill mid" style="width:${w}%"></div></div>
          </div>
        `;
      })
      .join("");

    document.getElementById("kabbalah-worlds-list").innerHTML = kb.worlds
      .map((w) => `<span class="axis-badge">${esc(w.name)}: ${w.count}</span>`)
      .join("");

    document.getElementById("kabbalah-tikkun-box").innerHTML = `
      <div class="pillar-top"><h3>Tikkun-Korrektur</h3><span class="pillar-badge">${esc(kb.tikkun.south_node_sign)} → ${esc(kb.tikkun.north_node_sign)}</span></div>
      <p>${esc(kb.tikkun.lesson)}</p>
    `;
  }

  function renderPersianArabic(payload) {
    const pa = payload.persian_arabic;
    const inp = payload.input;
    const meta = payload.metadata;
    const alm = pa.almuten_figuris.winner;
    const ph = pa.planetary_hour;
    const fd = pa.firdaria;

    document.getElementById("pa-heading").textContent = inp.name
      ? `Arabisch-Persische Analyse für ${inp.name}`
      : "Arabisch-Persische Astrologie (Firdaria & Almuten Figuris)";
    document.getElementById("pa-subheading").textContent = `${formatDateHeader(inp, meta)} · ${pa.sect}`;

    const pills = [
      `Almuten Figuris: ${alm.symbol} ${alm.name} (${alm.total} Pkt.)`,
      `Tagesherrscher: ${ph.day_ruler_name}`,
      `${ph.hour_number}. ${ph.period_label}: ${ph.hour_ruler_name}`,
      `Syzygie: ${pa.prenatal_syzygy.type} (${pa.prenatal_syzygy.formatted})`,
    ];
    document.getElementById("pa-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    const am = fd.active_major;
    const asub = fd.active_sub;
    document.getElementById("pa-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>👑 ${esc(alm.symbol)} ${esc(alm.name)}</h3><span class="pillar-badge">Almuten Figuris · ${alm.total} Pkt.</span></div>
        <div class="pillar-pos">Vitalpunkte: ${alm.vital_total} · Tag/Stunde: +${alm.day_bonus + alm.hour_bonus}</div>
        <p>Der stärkste klassische Herrscher über deine 5 Lebenspunkte (Sonne, Mond, AC, Fortuna, Syzygie).</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>⏳ Firdaria: ${esc(am.symbol)} ${esc(am.name)}</h3><span class="pillar-badge">Alter ${fd.age_years} J.</span></div>
        <div class="pillar-pos">${esc(am.start_date)} – ${esc(am.end_date)}</div>
        <p>${asub ? `Aktive Unterperiode: <strong>${esc(asub.symbol)} ${esc(asub.name)}</strong> (${esc(asub.start_date)} – ${esc(asub.end_date)})` : "Knoten-Periode ohne Planeten-Unterteilung."}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🕰 Planetenstunde: ${esc(ph.hour_ruler_name)}</h3><span class="pillar-badge">${ph.hour_number}. ${esc(ph.period_label)}</span></div>
        <div class="pillar-pos">Tagesherrscher: ${esc(ph.day_ruler_name)}</div>
        <p>Chaldäische Stundenfolge ab lokalem Sonnenaufgang bzw. Sonnenuntergang.</p>
      </div>
    `;

    // Firdaria-Zeitachse
    document.getElementById("pa-firdaria-timeline").innerHTML = fd.periods
      .map((p) => {
        const widthPct = ((p.duration_years / 75) * 100).toFixed(2);
        return `
          <div class="firdaria-block ${p.is_active ? "is-active" : ""}" style="flex-basis:${widthPct}%;">
            <div class="firdaria-title">${esc(p.symbol)} ${esc(p.name.split(" ")[0])}</div>
            <div class="firdaria-years">${p.duration_years} J. (${Math.round(p.start_age)}–${Math.round(p.end_age)})</div>
          </div>
        `;
      })
      .join("");

    // Almuten-Matrix-Tabelle
    const rowsHtml = pa.almuten_figuris.matrix
      .map(
        (r, i) => `
        <tr class="${i === 0 ? "is-winner" : ""}">
          <td>${esc(r.symbol)} ${esc(r.name)}</td>
          <td>${r.sun}</td>
          <td>${r.moon}</td>
          <td>${r.ascendant}</td>
          <td>${r.fortuna}</td>
          <td>${r.syzygy}</td>
          <td>${r.day_bonus + r.hour_bonus}</td>
          <td><strong>${r.total}</strong></td>
        </tr>
      `
      )
      .join("");
    document.getElementById("pa-almuten-table").innerHTML = `
      <table class="data-table">
        <thead>
          <tr><th>Planet</th><th>☉</th><th>☽</th><th>AC</th><th>⊗</th><th>Syzyg.</th><th>Tag/Std</th><th>Summe</th></tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    `;

    document.getElementById("pa-lots-grid").innerHTML = pa.hermetic_lots
      .map(
        (l) => `
        <div class="wewaran-card">
          <div class="wewaran-cycle">${esc(l.symbol)} ${esc(l.name)}</div>
          <div class="wewaran-val">${esc(l.formatted)}</div>
          <small class="muted">${esc(l.formula)} · Disp.: ${esc(l.dispositor_name)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderEthiopian(payload) {
    const et = payload.ethiopian;
    const inp = payload.input;
    const ed = et.ethiopian_date;
    const ev = et.evangelist;
    const aw = et.awde_sign;
    const wd = et.weekday;

    document.getElementById("eth-heading").textContent = inp.name
      ? `Äthiopisches Profil für ${inp.name}: ${ed.display}`
      : `Äthiopisch: ${ed.display}`;
    document.getElementById("eth-subheading").textContent = `${et.date_iso} · ${ed.season} · ${wd.de} (${wd.amharic})`;

    const pills = [
      `Evangelist: ${ev.symbol} ${ev.name}`,
      `Awde Negest: ${aw.name} (${aw.de})`,
      ed.is_leap_year ? "Schaltjahr (6 Pagume-Tage)" : "Reguläres Jahr",
    ];
    if (et.name_resonance?.sign) {
      pills.push(`Namens-Resonanz: ${et.name_resonance.sign.name}`);
    }
    document.getElementById("eth-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("eth-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>🇪🇹 ${esc(ed.display)}</h3><span class="pillar-badge">${esc(ed.season)}</span></div>
        <div class="pillar-pos">${esc(ed.month_name)} (${ed.days} Tage)</div>
        <p>${esc(ed.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(ev.symbol)} ${esc(ev.name)}</h3><span class="pillar-badge">${esc(ev.element)}</span></div>
        <div class="pillar-pos">4-Jahres-Evangelisten-Zyklus</div>
        <p>${esc(ev.theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>✨ Awde Negest: ${esc(aw.name)}</h3><span class="pillar-badge">${esc(aw.de)} · ${esc(aw.planet)}</span></div>
        <div class="pillar-pos">Glückstag: ${esc(aw.lucky_day)} · ${esc(aw.element)}</div>
        <p>${esc(aw.traits)}</p>
      </div>
    `;

    const svg = document.getElementById("eth-svg");
    svg.innerHTML = "";
    const cx = 160, cy = 160, r = 114;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(255,255,255,0.16)", "stroke-width": 1.5 }));
    et.all_months.forEach((m, idx) => {
      const ang = ((idx * 360) / 13 - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const active = m.index === ed.month;
      svg.appendChild(
        svgEl("circle", {
          cx: x, cy: y, r: active ? 18 : 12,
          fill: active ? "#d4b272" : "rgba(255,255,255,0.08)",
          stroke: active ? "#fff" : "rgba(255,255,255,0.22)",
        })
      );
      const t = svgEl("text", {
        x, y: y + 4, "text-anchor": "middle", "font-size": active ? "11" : "9.5",
        "font-weight": active ? "700" : "500", fill: active ? "#111" : "#f4efe6",
      });
      t.textContent = String(m.index);
      svg.appendChild(t);
    });
    const ct = svgEl("text", { x: cx, y: cy + 4, "text-anchor": "middle", "font-size": "13", fill: "#d4b272", "font-weight": "700" });
    ct.textContent = ed.month_name;
    svg.appendChild(ct);

    document.getElementById("eth-months-grid").innerHTML = et.all_months
      .map(
        (m) => `
        <div class="wewaran-card ${m.index === ed.month ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${m.index}. Monat (${m.days} T.)</div>
          <div class="wewaran-val">${esc(m.name)}</div>
          <small class="muted">${esc(m.season)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderMalagasy(payload) {
    const mg = payload.malagasy;
    const inp = payload.input;
    const meta = payload.metadata;
    const lv = mg.lunar_vintana;
    const sv = mg.solar_vintana;

    document.getElementById("mg-heading").textContent = inp.name
      ? `Vintana & Sikidy für ${inp.name}: ${lv.name}`
      : `Madagassisch: ${lv.name}`;
    document.getElementById("mg-subheading").textContent = `${formatDateHeader(inp, meta)} · Mond-Vintana ${lv.name} (${lv.direction})`;

    const pills = [
      `Mond-Vintana: ${lv.name} (${lv.type})`,
      `Sonnen-Vintana: ${sv.name}`,
      `Stärke: ${lv.strength}`,
    ];
    document.getElementById("mg-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("mg-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌙 ${esc(lv.name)}</h3><span class="pillar-badge">${esc(lv.type)}</span></div>
        <div class="pillar-pos">${esc(lv.direction)} · ${esc(lv.strength)}</div>
        <p>${esc(lv.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>☀ Sonnen-Vintana: ${esc(sv.name)}</h3><span class="pillar-badge">${esc(sv.direction)}</span></div>
        <div class="pillar-pos">${esc(sv.type)}</div>
        <p>${esc(sv.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🛡 Achtsamkeit (Fady)</h3><span class="pillar-badge">Ausgleich</span></div>
        <div class="pillar-pos">${esc(lv.direction)}</div>
        <p>${esc(lv.fady)}</p>
      </div>
    `;

    const svg = document.getElementById("mg-svg");
    svg.innerHTML = "";
    svg.appendChild(svgEl("rect", { x: 45, y: 45, width: 230, height: 230, rx: 12, fill: "rgba(255,255,255,0.03)", stroke: "rgba(212, 178, 114,0.35)", "stroke-width": 2 }));
    mg.all_vintana.forEach((v) => {
      const isMoon = v.name === lv.name;
      const isSun = v.name === sv.name;
      svg.appendChild(
        svgEl("circle", {
          cx: v.x, cy: v.y, r: isMoon ? 16 : isSun ? 13 : 9,
          fill: isMoon ? "#d4b272" : isSun ? "#79a885" : "rgba(255,255,255,0.1)",
          stroke: v.type === "Renivintana" ? "#e8cc92" : "rgba(255,255,255,0.3)",
          "stroke-width": isMoon ? 2.2 : 1.2,
        })
      );
      const t = svgEl("text", { x: v.x, y: v.y - 16, "text-anchor": "middle", "font-size": "8.5", fill: isMoon ? "#d4b272" : "#ddd5c7" });
      t.textContent = v.name;
      svg.appendChild(t);
    });

    document.getElementById("mg-sikidy-grid").innerHTML = mg.sikidy_tableau
      .map(
        (col) => `
        <div class="sikidy-col">
          <div><strong>${col.position}. ${esc(col.name)}</strong></div>
          <div class="sikidy-dots">${col.bits.map((b) => (b ? "•" : "••")).join(" ")}</div>
          <small class="muted">${esc(col.role.split(" ")[0])}</small>
        </div>
      `
      )
      .join("");
  }

  function renderWestAfrican(payload) {
    const wa = payload.west_african;
    const inp = payload.input;
    const ak = wa.akan;
    const ifa = wa.ifa;

    document.getElementById("wa-heading").textContent = inp.name
      ? `Akan & Ifá für ${inp.name}: ${ak.soul_name}`
      : `Akan ${ak.soul_name} · Ifá ${ifa.odu_name}`;
    document.getElementById("wa-subheading").textContent = `${wa.date_iso} · ${ak.weekday} (${ak.akan_day}) · ${wa.gender}`;

    const pills = [
      `Seelenname: ${ak.soul_name}`,
      `Ifá-Odu #${ifa.odu_number}: ${ifa.odu_name}`,
      `Element: ${ak.element}`,
    ];
    document.getElementById("wa-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("wa-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>🥁 ${esc(ak.soul_name)}</h3><span class="pillar-badge">${esc(ak.weekday)} · ${esc(ak.akan_day)}</span></div>
        <div class="pillar-pos">Gottheit: ${esc(ak.deity)} · ${esc(ak.element)}</div>
        <p>${esc(ak.traits)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🔮 Odu #${ifa.odu_number}: ${esc(ifa.odu_name)}</h3><span class="pillar-badge">${ifa.is_principal_double ? "Meji (Doppel-Odu)" : "Kombiniertes Odu"}</span></div>
        <div class="pillar-pos">Rechts: ${esc(ifa.right_leg.name)} · Links: ${esc(ifa.left_leg.name)}</div>
        <p>${esc(ifa.right_leg.theme)} · ${esc(ifa.left_leg.theme)}</p>
      </div>
    `;

    const svg = document.getElementById("wa-svg");
    svg.innerHTML = "";
    svg.appendChild(svgEl("rect", { x: 40, y: 20, width: 240, height: 220, rx: 14, fill: "rgba(255,255,255,0.03)", stroke: "rgba(212, 178, 114,0.35)" }));
    const title = svgEl("text", { x: 160, y: 48, "text-anchor": "middle", "font-size": "13", "font-weight": "700", fill: "#d4b272" });
    title.textContent = ifa.odu_name;
    svg.appendChild(title);

    for (let row = 0; row < 4; row++) {
      const y = 88 + row * 36;
      const rBit = ifa.right_leg.bits[row];
      const lBit = ifa.left_leg.bits[row];
      const tR = svgEl("text", { x: 205, y, "text-anchor": "middle", "font-size": "20", "font-weight": "700", fill: "#f4efe6" });
      tR.textContent = rBit ? "|" : "| |";
      svg.appendChild(tR);
      const tL = svgEl("text", { x: 115, y, "text-anchor": "middle", "font-size": "20", "font-weight": "700", fill: "#f4efe6" });
      tL.textContent = lBit ? "|" : "| |";
      svg.appendChild(tL);
    }

    document.getElementById("wa-akan-grid").innerHTML = Object.entries(wa.all_akan_days)
      .map(
        ([k, info]) => `
        <div class="wewaran-card ${k === ak.weekday_key ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(info.weekday)} (${esc(info.akan_day)})</div>
          <div class="wewaran-val">${esc(info.male)} / ${esc(info.female)}</div>
          <small class="muted">${esc(info.deity)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderMaori(payload) {
    const mr = payload.maori;
    const inp = payload.input;
    const meta = payload.metadata;
    const bn = mr.birth_night;
    const tn = mr.target_night;

    document.getElementById("maori-heading").textContent = inp.name
      ? `Maramataka für ${inp.name}: ${bn.name}`
      : `Māori Maramataka: ${bn.name}`;
    document.getElementById("maori-subheading").textContent = `${formatDateHeader(inp, meta)} · Geburtsnacht ${bn.night_number}/30`;

    const pills = [
      `Geburtsnacht: ${bn.name} (${bn.energy})`,
      `Stichtag (${mr.target_date}): ${tn.name}`,
      `Matariki in ${mr.matariki.days_until} Tagen`,
    ];
    document.getElementById("maori-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("maori-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌙 Geburt: ${esc(bn.name)}</h3><span class="pillar-badge">Nacht ${bn.night_number}/30 · ${esc(bn.energy)}</span></div>
        <div class="pillar-pos">Fokus: ${esc(bn.focus)} (${bn.elongation_deg}°)</div>
        <p>${esc(bn.description)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌊 Stichtag: ${esc(tn.name)}</h3><span class="pillar-badge">Nacht ${tn.night_number}/30 · ${esc(tn.energy)}</span></div>
        <div class="pillar-pos">Fokus: ${esc(tn.focus)} (${mr.target_date})</div>
        <p>${esc(tn.description)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>✨ ${esc(mr.season.name)}</h3><span class="pillar-badge">Matariki in ${mr.matariki.days_until} T.</span></div>
        <div class="pillar-pos">Nächstes Matariki-Fenster: ${esc(mr.matariki.next_approx_date)}</div>
        <p>${esc(mr.season.theme)}</p>
      </div>
    `;

    const svg = document.getElementById("maori-svg");
    svg.innerHTML = "";
    const cx = 170, cy = 170, r = 128;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(255,255,255,0.14)" }));
    mr.all_nights.forEach((n, idx) => {
      const ang = ((idx * 360) / 30 - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const isBirth = idx + 1 === bn.night_number;
      const isTarget = idx + 1 === tn.night_number;
      svg.appendChild(
        svgEl("circle", {
          cx: x, cy: y, r: isBirth || isTarget ? 11 : 7,
          fill: isBirth ? "#d4b272" : isTarget ? "#79a885" : n.energy === "Hoch" ? "rgba(212, 178, 114,0.35)" : "rgba(255,255,255,0.1)",
          stroke: isBirth || isTarget ? "#fff" : "none",
        })
      );
      if (isBirth || isTarget || idx % 5 === 0) {
        const t = svgEl("text", { x, y: y + 3, "text-anchor": "middle", "font-size": "8", fill: isBirth || isTarget ? "#111" : "#ddd5c7", "font-weight": "700" });
        t.textContent = String(idx + 1);
        svg.appendChild(t);
      }
    });
    const ct = svgEl("text", { x: cx, y: cy + 4, "text-anchor": "middle", "font-size": "13", fill: "#d4b272", "font-weight": "700" });
    ct.textContent = bn.name;
    svg.appendChild(ct);

    document.getElementById("maori-nights-grid").innerHTML = mr.all_nights
      .map(
        (n, idx) => `
        <div class="wewaran-card ${idx + 1 === bn.night_number ? "is-highlight" : ""}">
          <div class="wewaran-cycle">Nacht ${idx + 1} · ${esc(n.energy)}</div>
          <div class="wewaran-val">${esc(n.name)}</div>
          <small class="muted">${esc(n.focus)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderKoreanTojeong(payload) {
    const kr = payload.korean_tojeong;
    const inp = payload.input;
    const sg = kr.sang_gwae;
    const jg = kr.jung_gwae;
    const hg = kr.ha_gwae;

    document.getElementById("kr-heading").textContent = inp.name
      ? `Tojeong Bigyeol für ${inp.name} (${kr.target_year}): Code ${kr.code}`
      : `Tojeong Bigyeol ${kr.target_year}: Code ${kr.code}`;
    document.getElementById("kr-subheading").textContent = `Mondgeburt ${kr.birth_lunar.day}.${kr.birth_lunar.month}.${kr.birth_lunar.year} (${kr.birth_lunar.day_ganzhi}) · Koreanisches Alter ${kr.korean_age}`;

    const pills = [
      `Code ${kr.code}`,
      `Zieljahr ${kr.target_year} (${kr.constants.target_year_ganzhi})`,
      `Tae-se-su ${kr.constants.tae_se_su} · Wol-geon-su ${kr.constants.wol_geon_su} · Il-jin-su ${kr.constants.il_jin_su}`,
    ];
    document.getElementById("kr-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("kr-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(sg.trigram)}</h3><span class="pillar-badge">Sang-gwae ${sg.digit}</span></div>
        <div class="pillar-pos">Oberes Trigramm (Jahresthema)</div>
        <p>${esc(sg.theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌿 ${esc(jg.title)}</h3><span class="pillar-badge">Jung-gwae ${jg.digit}</span></div>
        <div class="pillar-pos">Mittleres Gwae (Dynamik &amp; Umfeld)</div>
        <p>${esc(jg.theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🪨 ${esc(hg.title)}</h3><span class="pillar-badge">Ha-gwae ${hg.digit}</span></div>
        <div class="pillar-pos">Unteres Gwae (Fundament &amp; Umsetzung)</div>
        <p>${esc(hg.theme)}</p>
      </div>
    `;

    document.getElementById("kr-months-grid").innerHTML = kr.monthly_outlook
      .map(
        (m) => `
        <div class="wewaran-card">
          <div class="wewaran-cycle">${m.lunar_month}. Mondmonat · ${esc(m.focus)}</div>
          <div class="wewaran-val">${esc(m.summary.split(":")[1] || m.summary)}</div>
        </div>
      `
      )
      .join("");
  }

  function renderThaiThaksa(payload) {
    const th = payload.thai_thaksa;
    const inp = payload.input;
    const bp = th.birth_planet;
    const tj = th.thaksa_jorn;

    document.getElementById("thai-heading").textContent = inp.name
      ? `Maha Thaksa für ${inp.name}: ${bp.symbol} ${bp.name}`
      : `Maha Thaksa: ${bp.symbol} ${bp.name}`;
    document.getElementById("thai-subheading").textContent = `${th.date_iso} · ${bp.thai} · Glücksfarbe Si: ${th.lucky_si.color}`;

    const pills = [
      `Bariwan: ${bp.name}`,
      `Glück (Si): ${th.lucky_si.name} (${th.lucky_si.color})`,
      `Achtsamkeit (Kalakini): ${th.caution_kalakini.name} (${th.caution_kalakini.color})`,
      `Thaksa Jorn (${tj.age_years} J.): ${tj.ruling_bariwan.planet_name}`,
    ];
    document.getElementById("thai-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("thai-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(bp.symbol)} Bariwan: ${esc(bp.name)}</h3><span class="pillar-badge">${esc(bp.direction)}</span></div>
        <div class="pillar-pos">${esc(bp.thai)} · Element ${esc(bp.element)}</div>
        <p>${esc(bp.house_meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🍀 Si (Glück): ${esc(th.lucky_si.name)}</h3><span class="pillar-badge">${esc(th.lucky_si.color)}</span></div>
        <div class="pillar-pos">Glücksrichtung ${esc(th.lucky_si.direction)}</div>
        <p>${esc(th.lucky_si.house_meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>⚠ Kalakini: ${esc(th.caution_kalakini.name)}</h3><span class="pillar-badge">${esc(th.caution_kalakini.color)}</span></div>
        <div class="pillar-pos">Richtung ${esc(th.caution_kalakini.direction)}</div>
        <p>${esc(th.caution_kalakini.house_meaning)}</p>
      </div>
    `;

    // 3x3 Raster bauen (Mitte = Ketu)
    const cells = [];
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 3; c++) {
        if (r === 1 && c === 1) {
          cells.push('<div class="thaksa-cell"><strong>☋ Ketu</strong><small class="muted">Zentrum</small></div>');
          continue;
        }
        const p = th.natal_wheel.find((item) => item.grid_pos[0] === r && item.grid_pos[1] === c);
        if (!p) continue;
        const cls = p.house_key === "Si" ? "is-si" : p.house_key === "Kalakini" ? "is-kalakini" : p.house_key === "Bariwan" ? "is-bariwan" : "";
        cells.push(`
          <div class="thaksa-cell ${cls}">
            <strong>${esc(p.symbol)} ${esc(p.name)}</strong>
            <span>${esc(p.house_key)} (${esc(p.direction)})</span>
            <small class="muted">${esc(p.color)}</small>
          </div>
        `);
      }
    }
    document.getElementById("thai-grid").innerHTML = cells.join("");

    document.getElementById("thai-houses-list").innerHTML = th.natal_wheel
      .map(
        (h) => `
        <div class="wewaran-card ${h.house_key === "Si" || h.house_key === "Bariwan" ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(h.house_key)} · ${esc(h.house_de)}</div>
          <div class="wewaran-val">${esc(h.symbol)} ${esc(h.name)} (${esc(h.color)})</div>
          <small class="muted">${esc(h.house_meaning)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderJavaneseWeton(payload) {
    const jw = payload.javanese_weton;
    const inp = payload.input;
    const b = jw.birth;
    const t = jw.target;

    document.getElementById("jw-heading").textContent = inp.name
      ? `Javanisches Weton für ${inp.name}: ${b.label}`
      : `Weton: ${b.label} (Neptu ${b.neptu})`;
    document.getElementById("jw-subheading").textContent = `${b.date_iso} · Neptu ${b.neptu} · Pancasuda ${b.pancasuda.name}`;

    const pills = [
      `Weton: ${b.label}`,
      `Neptu ${b.neptu} (${b.saptawara.neptu} + ${b.pasaran.neptu})`,
      `Nächstes Selapan in ${jw.selapan.days_until_next_selapan} Tagen`,
    ];
    document.getElementById("jw-pills").innerHTML = pills.map((p) => `<span class="axis-badge">${esc(p)}</span>`).join("");

    document.getElementById("jw-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>🏝 ${esc(b.label)}</h3><span class="pillar-badge">Neptu ${b.neptu}</span></div>
        <div class="pillar-pos">${esc(b.saptawara.de)} (${b.saptawara.neptu}) + ${esc(b.pasaran.name)} (${b.pasaran.neptu})</div>
        <p>Richtung ${esc(b.pasaran.direction)} · Element ${esc(b.pasaran.element)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>📜 Pancasuda: ${esc(b.pancasuda.name)}</h3><span class="pillar-badge">Primbon</span></div>
        <div class="pillar-pos">Rakam: ${esc(b.rakam.name)}</div>
        <p>${esc(b.pancasuda.meaning)} · ${esc(b.rakam.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>📅 Stichtag: ${esc(t.label)}</h3><span class="pillar-badge">Neptu ${t.neptu}</span></div>
        <div class="pillar-pos">${esc(t.date_iso)} · Nächstes Selapan in ${jw.selapan.days_until_next_selapan} T.</div>
        <p>${esc(t.pancasuda.name)} — ${esc(t.pancasuda.meaning)}</p>
      </div>
    `;

    const headers = jw.pasaran_list.map((p) => `<th>${esc(p.name)} (${p.neptu})</th>`).join("");
    const rows = jw.saptawara_list
      .map((s) => {
        const tds = jw.pasaran_list
          .map((p) => {
            const sum = s.neptu + p.neptu;
            const isBirth = s.name === b.saptawara.name && p.name === b.pasaran.name;
            const isTarget = s.name === t.saptawara.name && p.name === t.pasaran.name;
            return `<td class="${isBirth ? "is-birth" : ""} ${isTarget ? "is-target" : ""}">${esc(s.name)} ${esc(p.name)}<br><small>Neptu ${sum}</small></td>`;
          })
          .join("");
        return `<tr><th>${esc(s.name)} (${s.neptu})</th>${tds}</tr>`;
      })
      .join("");
    document.getElementById("jw-selapan-grid").innerHTML = `
      <table class="data-table selapan-table">
        <thead><tr><th>Tag \\ Pasaran</th>${headers}</tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  function renderIncaAnden(payload) {
    const inc = payload.inca_anden;
    const inp = payload.input;
    const fest = inc.festival;
    const dc = inc.dark_constellation;
    const am = inc.anden_month;

    document.getElementById("inca-heading").textContent = inp.name
      ? `Anden-Kosmologie für ${inp.name}: ${dc.symbol} ${dc.name}`
      : `Inka / Anden: ${fest.name} · ${dc.symbol} ${dc.name}`;
    document.getElementById("inca-subheading").textContent = `${inc.date_iso} · Sonnenlänge ${inc.sun_longitude}° · ${am.name}`;

    const pills = [
      `Sonnenfest: ${fest.name}`,
      `Anden-Monat: ${am.name}`,
      `Dunkelwolke: ${dc.symbol} ${dc.name}`,
      `Welt: ${dc.world}`,
    ];
    document.getElementById("inca-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("inca-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>☀ ${esc(fest.name)}</h3><span class="pillar-badge">${esc(fest.world)}</span></div>
        <div class="pillar-pos">${esc(fest.season)}</div>
        <p>${esc(fest.theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(dc.symbol)} ${esc(dc.name)}</h3><span class="pillar-badge">${esc(dc.world)}</span></div>
        <div class="pillar-pos">Milchstraßen-Dunkelwolke</div>
        <p>${esc(dc.traits)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🗓 ${esc(am.name)}</h3><span class="pillar-badge">Anden-Monat</span></div>
        <div class="pillar-pos">Sonnenlänge ${inc.sun_longitude}°</div>
        <p>${esc(am.meaning)}</p>
      </div>
    `;

    // Chakana (gestuftes Andenkreuz) SVG
    const svg = document.getElementById("inca-svg");
    svg.innerHTML = "";
    const pts = "120,40 200,40 200,80 240,80 240,120 280,120 280,200 240,200 240,240 200,240 200,280 120,280 120,240 80,240 80,200 40,200 40,120 80,120 80,80 120,80";
    svg.appendChild(svgEl("polygon", { points: pts, fill: "rgba(212, 178, 114,0.12)", stroke: "#d4b272", "stroke-width": 2 }));
    svg.appendChild(svgEl("circle", { cx: 160, cy: 160, r: 28, fill: "rgba(14,13,18,0.95)", stroke: "#d4b272", "stroke-width": 1.6 }));
    const fLabels = [
      { key: "inti_raymi", label: "Inti Raymi", x: 160, y: 24 },
      { key: "paucar_waray", label: "Paucar Waray", x: 268, y: 164 },
      { key: "capac_raymi", label: "Capac Raymi", x: 160, y: 306 },
      { key: "coya_raymi", label: "Coya Raymi", x: 52, y: 164 },
    ];
    fLabels.forEach((f) => {
      const act = f.key === fest.key;
      const t = svgEl("text", { x: f.x, y: f.y, "text-anchor": "middle", "font-size": act ? "11.5" : "10", "font-weight": act ? "700" : "500", fill: act ? "#d4b272" : "#a9b6d0" });
      t.textContent = act ? `★ ${f.label}` : f.label;
      svg.appendChild(t);
    });
    const ct = svgEl("text", { x: 160, y: 166, "text-anchor": "middle", "font-size": "24" });
    ct.textContent = dc.symbol;
    svg.appendChild(ct);

    document.getElementById("inca-constellations-grid").innerHTML = inc.all_constellations
      .map(
        (c) => `
        <div class="wewaran-card ${c.name === dc.name ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(c.world)}</div>
          <div class="wewaran-val">${esc(c.symbol)} ${esc(c.name)}</div>
          <small class="muted">${esc(c.traits)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderAustralianEmu(payload) {
    const au = payload.australian_emu;
    const inp = payload.input;
    const ph = au.current_phase;

    document.getElementById("au-heading").textContent = inp.name
      ? `Emu in the Sky für ${inp.name}: ${ph.emu_phase}`
      : `Australien: ${ph.emu_phase}`;
    document.getElementById("au-subheading").textContent = `${au.date_iso} · Sonnenlänge ${au.sun_longitude}° · ${ph.noongar_season}`;

    const pills = [ph.emu_phase, ph.noongar_season, ph.element];
    document.getElementById("au-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("au-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(ph.symbol)} ${esc(ph.emu_phase)}</h3><span class="pillar-badge">${esc(ph.element)}</span></div>
        <div class="pillar-pos">${esc(ph.noongar_season)}</div>
        <p>${esc(ph.nature_sign)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌿 Jahreszeiten-Impuls</h3><span class="pillar-badge">First Nations</span></div>
        <div class="pillar-pos">${esc(au.cultural_note)}</div>
        <p>${esc(ph.theme)}</p>
      </div>
    `;

    const svg = document.getElementById("au-svg");
    svg.innerHTML = "";
    const cx = 160, cy = 160, r = 110;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(212, 178, 114,0.28)" }));
    au.all_phases.forEach((p, idx) => {
      const ang = ((idx * 60) - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const act = p.index === ph.index;
      svg.appendChild(svgEl("circle", { cx: x, cy: y, r: act ? 20 : 13, fill: act ? "#d4b272" : "rgba(255,255,255,0.08)", stroke: act ? "#f4efe6" : "rgba(212, 178, 114,0.35)" }));
      const t = svgEl("text", { x, y: y + 4, "text-anchor": "middle", "font-size": act ? "11" : "9", "font-weight": "700", fill: act ? "#111" : "#f4efe6" });
      t.textContent = p.noongar_season.split(" ")[0];
      svg.appendChild(t);
    });
    const ct = svgEl("text", { x: cx, y: cy + 5, "text-anchor": "middle", "font-size": "12", fill: "#d4b272", "font-weight": "700" });
    ct.textContent = ph.noongar_season.split(" ")[0];
    svg.appendChild(ct);

    document.getElementById("au-phases-grid").innerHTML = au.all_phases
      .map(
        (p) => `
        <div class="wewaran-card ${p.index === ph.index ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(p.noongar_season)}</div>
          <div class="wewaran-val">${esc(p.symbol)} ${esc(p.emu_phase)}</div>
          <small class="muted">${esc(p.theme)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderNativeWheel(payload) {
    const nw = payload.native_wheel;
    const inp = payload.input;
    const mt = nw.moon_totem;
    const op = nw.opposite_totem;
    const dr = nw.direction_info;

    document.getElementById("nw-heading").textContent = inp.name
      ? `Medizinrad für ${inp.name}: ${mt.symbol} ${mt.totem}`
      : `Medizinrad: ${mt.symbol} ${mt.totem}`;
    document.getElementById("nw-subheading").textContent = `${nw.date_iso} · ${mt.moon_name} · ${dr.name}`;

    const pills = [
      `Totem: ${mt.totem}`,
      `Klan: ${mt.clan}`,
      `Element: ${mt.element}`,
      `Gegenpol: ${op.totem}`,
    ];
    document.getElementById("nw-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("nw-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(mt.symbol)} ${esc(mt.totem)}</h3><span class="pillar-badge">${esc(mt.color)} · ${esc(mt.element)}</span></div>
        <div class="pillar-pos">${esc(mt.moon_name)} · Klan ${esc(mt.clan)}</div>
        <p>${esc(mt.traits)}</p>
        <p class="muted">Mineral: ${esc(mt.mineral)} · Pflanze: ${esc(mt.plant)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🧭 ${esc(dr.name)}</h3><span class="pillar-badge">${esc(dr.clan)}</span></div>
        <div class="pillar-pos">Gabe der Himmelsrichtung</div>
        <p>${esc(dr.gift)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>⚖ Gegenpol: ${esc(op.symbol)} ${esc(op.totem)}</h3><span class="pillar-badge">${esc(op.element)}</span></div>
        <div class="pillar-pos">${esc(op.moon_name)}</div>
        <p>${esc(op.traits)}</p>
      </div>
    `;

    const svg = document.getElementById("nw-svg");
    svg.innerHTML = "";
    const cx = 160, cy = 160, r = 116;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(212, 178, 114,0.38)", "stroke-width": 1.6 }));
    svg.appendChild(svgEl("line", { x1: cx, y1: cy - r, x2: cx, y2: cy + r, stroke: "rgba(212, 178, 114,0.22)" }));
    svg.appendChild(svgEl("line", { x1: cx - r, y1: cy, x2: cx + r, y2: cy, stroke: "rgba(212, 178, 114,0.22)" }));
    nw.all_moons.forEach((m, idx) => {
      const ang = ((idx * 30) - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const isBirth = m.index === mt.index;
      const isOpp = m.index === op.index;
      svg.appendChild(svgEl("circle", { cx: x, cy: y, r: isBirth ? 15 : isOpp ? 12 : 8, fill: isBirth ? "#d4b272" : isOpp ? "#79a885" : "rgba(255,255,255,0.08)", stroke: isBirth || isOpp ? "#f4efe6" : "rgba(212, 178, 114,0.3)" }));
      const t = svgEl("text", { x, y: y + 4, "text-anchor": "middle", "font-size": isBirth ? "11" : "9", fill: isBirth || isOpp ? "#111" : "#f4efe6" });
      t.textContent = m.symbol;
      svg.appendChild(t);
    });
    const ct = svgEl("text", { x: cx, y: cy + 4, "text-anchor": "middle", "font-size": "12", fill: "#d4b272", "font-weight": "700" });
    ct.textContent = mt.totem;
    svg.appendChild(ct);

    document.getElementById("nw-moons-grid").innerHTML = nw.all_moons
      .map(
        (m) => `
        <div class="wewaran-card ${m.index === mt.index ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(m.moon_name)}</div>
          <div class="wewaran-val">${esc(m.symbol)} ${esc(m.totem)}</div>
          <small class="muted">${esc(m.direction)} · ${esc(m.element)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderBabylonian(payload) {
    const bb = payload.babylonian;
    const inp = payload.input;
    const meta = payload.metadata;
    const sc = bb.sun_constellation;
    const mc = bb.moon_constellation;
    const om = bb.lunar_omen;
    const dd = bb.day_deity;

    document.getElementById("bb-heading").textContent = inp.name
      ? `Babylonisches Horoskop für ${inp.name}`
      : "Mesopotamische / Babylonische Astrologie (MUL.APIN)";
    document.getElementById("bb-subheading").textContent = `${formatDateHeader(inp, meta)} · Kugler-Ayanamsa ${bb.ayanamsa_deg}°`;

    const pills = [
      `Sonne: ${sc.name}`,
      `Mond: ${mc.name}`,
      `Tagesgott: ${dd.babylonian}`,
      `Omen: ${om.phase}`,
    ];
    document.getElementById("bb-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("bb-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>☉ Sonne in ${esc(sc.name)}</h3><span class="pillar-badge">${esc(sc.sumerian)}</span></div>
        <div class="pillar-pos">Gottheit ${esc(sc.deity)} (${esc(sc.modern)})</div>
        <p>${esc(sc.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>☽ Mond in ${esc(mc.name)}</h3><span class="pillar-badge">${esc(mc.sumerian)}</span></div>
        <div class="pillar-pos">Gottheit ${esc(mc.deity)} (${esc(mc.modern)})</div>
        <p>${esc(mc.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🏺 Mond-Omen: ${esc(om.phase)}</h3><span class="pillar-badge">${bb.elongation_deg}°</span></div>
        <div class="pillar-pos">Tagesgottheit: ${esc(dd.symbol)} ${esc(dd.babylonian)}</div>
        <p>${esc(om.omen)}</p>
      </div>
    `;

    document.getElementById("bb-planets-grid").innerHTML = bb.planets
      .map(
        (p) => `
        <div class="wewaran-card ${p.key === dd.key ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(p.symbol)} ${esc(p.babylonian)} · ${esc(p.formatted)}</div>
          <div class="wewaran-val">${esc(p.mulapin_constellation.name)} (${esc(p.mulapin_constellation.sumerian)})</div>
          <small class="muted">${esc(p.role)}</small>
        </div>
      `
      )
      .join("");

    document.getElementById("bb-constellations-grid").innerHTML = bb.all_constellations
      .map(
        (c) => `
        <div class="sikidy-col ${c.index === sc.index || c.index === mc.index ? "is-highlight" : ""}">
          <div><strong>${c.index + 1}. ${esc(c.name)}</strong></div>
          <small class="muted">${esc(c.sumerian)} · ${esc(c.deity)}</small>
        </div>
      `
      )
      .join("");
  }

  function renderZoroastrian(payload) {
    const zr = payload.zoroastrian;
    const inp = payload.input;
    const rs = zr.royal_star;

    document.getElementById("zr-heading").textContent = inp.name
      ? `Zoroastrischer Kalender für ${inp.name}`
      : `Zoroastrisch: ${zr.display}`;
    document.getElementById("zr-subheading").textContent = `${zr.date_iso} · Nowruz ${zr.nowruz_date} · Iranisches Solarjahr ${zr.iran_solar_year}`;

    const pills = [
      zr.display,
      `Wächterstern: ${rs.name}`,
      zr.is_jashan ? "Namenstag / Jashan!" : "Regulärer Roz-Tag",
    ];
    document.getElementById("zr-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    if (zr.is_gatha) {
      document.getElementById("zr-hero-grid").innerHTML = `
        <div class="pillar-card">
          <div class="pillar-top"><h3>🔥 ${esc(zr.gatha.name)}</h3><span class="pillar-badge">Heilige Gatha-Tage</span></div>
          <div class="pillar-pos">Jahr ${zr.yazdegerdi_year} Y.E.</div>
          <p>${esc(zr.gatha.meaning)}</p>
        </div>
        <div class="pillar-card">
          <div class="pillar-top"><h3>⭐ ${esc(rs.name)}</h3><span class="pillar-badge">${esc(rs.direction)}</span></div>
          <div class="pillar-pos">Haftorang-Wächterstern (${esc(rs.season)})</div>
          <p>Hütet die kosmische Ordnung (Asha) in deinem Quartal.</p>
        </div>
      `;
    } else {
      document.getElementById("zr-hero-grid").innerHTML = `
        <div class="pillar-card">
          <div class="pillar-top"><h3>🔥 Roz ${zr.roz.day}: ${esc(zr.roz.name)}</h3><span class="pillar-badge">Tages-Yazata</span></div>
          <div class="pillar-pos">${esc(zr.roz.yazata)}</div>
          <p>${esc(zr.roz.meaning)}</p>
        </div>
        <div class="pillar-card">
          <div class="pillar-top"><h3>🌙 Mah: ${esc(zr.mah.name)}</h3><span class="pillar-badge">${zr.is_jashan ? esc(zr.mah.jashan_name) : "Monats-Yazata"}</span></div>
          <div class="pillar-pos">${esc(zr.mah.yazata)}</div>
          <p>${esc(zr.mah.meaning)}</p>
        </div>
        <div class="pillar-card">
          <div class="pillar-top"><h3>⭐ ${esc(rs.name)}</h3><span class="pillar-badge">${esc(rs.direction)}</span></div>
          <div class="pillar-pos">Haftorang-Wächterstern (${esc(rs.season)})</div>
          <p>Hütet die kosmische Ordnung (Asha) in deinem Quartal.</p>
        </div>
      `;
    }

    document.getElementById("zr-roz-grid").innerHTML = zr.all_roz
      .map(
        (r) => `
        <div class="sikidy-col ${!zr.is_gatha && zr.roz && r.day === zr.roz.day ? "is-highlight" : ""}">
          <div><strong>${r.day}. ${esc(r.name)}</strong></div>
          <small class="muted">${esc(r.yazata.split("(")[0].trim())}</small>
        </div>
      `
      )
      .join("");
  }

  function renderNordicRunes(payload) {
    const nr = payload.nordic_runes;
    const inp = payload.input;
    const br = nr.birth_rune;
    const hr = nr.hour_rune;
    const nf = nr.nearest_festival;

    document.getElementById("nr-heading").textContent = inp.name
      ? `Geburtsrune für ${inp.name}: ${br.glyph} ${br.name}`
      : `Nordisches Runenrad: ${br.glyph} ${br.name}`;
    document.getElementById("nr-subheading").textContent = `${nr.date_iso} · Sonnenlänge ${nr.sun_longitude}° · ${br.aett}`;

    const pills = [
      `Geburtsrune: ${br.glyph} ${br.name}`,
      br.aett,
      `Gottheit: ${br.deity}`,
      hr ? `Stundenrune: ${hr.glyph} ${hr.name}` : `Fest: ${nf.name}`,
    ];
    document.getElementById("nr-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("nr-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(br.glyph)} ${esc(br.name)} (${esc(br.phoneme)})</h3><span class="pillar-badge">${esc(br.aett)}</span></div>
        <div class="pillar-pos">${esc(br.deity)} · Element ${esc(br.element)}</div>
        <p>${esc(br.meaning)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🔥 Nahes Fest: ${esc(nf.name)}</h3><span class="pillar-badge">Blót-Kreis</span></div>
        <div class="pillar-pos">${esc(nr.cultural_note)}</div>
        <p>${esc(nf.meaning)}</p>
      </div>
      ${hr ? `<div class="pillar-card"><div class="pillar-top"><h3>⏳ Stundenrune: ${esc(hr.glyph)} ${esc(hr.name)}</h3><span class="pillar-badge">${esc(hr.aett)}</span></div><div class="pillar-pos">${esc(hr.deity)}</div><p>${esc(hr.meaning)}</p></div>` : ""}
    `;

    const svg = document.getElementById("nr-svg");
    svg.innerHTML = "";
    const cx = 170, cy = 170, r = 132;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(212, 178, 114,0.28)" }));
    nr.all_runes.forEach((ru, idx) => {
      const ang = ((idx * 15) - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const act = ru.index === br.index;
      svg.appendChild(svgEl("circle", { cx: x, cy: y, r: act ? 13 : 9, fill: act ? "#d4b272" : "rgba(255,255,255,0.06)", stroke: act ? "#f4efe6" : "rgba(212, 178, 114,0.25)" }));
      const t = svgEl("text", { x, y: y + 4, "text-anchor": "middle", "font-size": act ? "13" : "10", fill: act ? "#111" : "#f4efe6" });
      t.textContent = ru.glyph;
      svg.appendChild(t);
    });
    const ct = svgEl("text", { x: cx, y: cy + 8, "text-anchor": "middle", "font-size": "32", fill: "#d4b272" });
    ct.textContent = br.glyph;
    svg.appendChild(ct);

    document.getElementById("nr-runes-grid").innerHTML = nr.all_runes
      .map(
        (ru) => `
        <div class="sikidy-col ${ru.index === br.index ? "is-highlight" : ""}">
          <div><strong>${esc(ru.glyph)} ${esc(ru.name)}</strong></div>
          <small class="muted">${esc(ru.aett.split("'")[0])}</small>
        </div>
      `
      )
      .join("");
  }

  function renderSlavicWheel(payload) {
    const sl = payload.slavic_wheel;
    const inp = payload.input;
    const sm = sl.slavic_month;
    const fe = sl.festival;

    document.getElementById("sl-heading").textContent = inp.name
      ? `Altslawisches Jahresrad für ${inp.name}: ${sm.deity}`
      : `Altslawisch: ${sm.slavic_name} (${sm.deity})`;
    document.getElementById("sl-subheading").textContent = `${sl.date_iso} · Sonnenlänge ${sl.sun_longitude}° · ${fe.name}`;

    const pills = [sm.slavic_name, `Gottheit: ${sm.deity}`, fe.name];
    document.getElementById("sl-pills").innerHTML = pills.map((t) => `<span class="axis-badge">${esc(t)}</span>`).join("");

    document.getElementById("sl-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(sm.symbol)} ${esc(sm.slavic_name)}</h3><span class="pillar-badge">${esc(sm.deity)}</span></div>
        <div class="pillar-pos">${esc(sm.de)} · ${esc(sm.element)}</div>
        <p>${esc(sm.traits)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>🌻 Sonnenfest: ${esc(fe.name)}</h3><span class="pillar-badge">Jahresrad</span></div>
        <div class="pillar-pos">Sonnenlänge ${sl.sun_longitude}°</div>
        <p>${esc(fe.theme)}</p>
      </div>
    `;

    const svg = document.getElementById("sl-svg");
    svg.innerHTML = "";
    const cx = 160, cy = 160, r = 112;
    svg.appendChild(svgEl("circle", { cx, cy, r, fill: "none", stroke: "rgba(212, 178, 114,0.35)", "stroke-width": 1.6 }));
    for (let i = 0; i < 8; i++) {
      const a = (i * 45) * (Math.PI / 180);
      svg.appendChild(svgEl("line", { x1: cx, y1: cy, x2: cx + r * Math.cos(a), y2: cy + r * Math.sin(a), stroke: "rgba(212, 178, 114,0.18)" }));
    }
    sl.all_months.forEach((m, idx) => {
      const ang = ((idx * 30) - 90) * (Math.PI / 180);
      const x = cx + r * Math.cos(ang);
      const y = cy + r * Math.sin(ang);
      const act = m.index === sm.index;
      svg.appendChild(svgEl("circle", { cx: x, cy: y, r: act ? 15 : 10, fill: act ? "#d4b272" : "rgba(255,255,255,0.08)", stroke: act ? "#f4efe6" : "rgba(212, 178, 114,0.3)" }));
      const t = svgEl("text", { x, y: y + 4, "text-anchor": "middle", "font-size": act ? "11" : "9", fill: act ? "#111" : "#f4efe6" });
      t.textContent = m.symbol;
      svg.appendChild(t);
    });
    const ct = svgEl("text", { x: cx, y: cy + 5, "text-anchor": "middle", "font-size": "14", fill: "#d4b272", "font-weight": "700" });
    ct.textContent = sm.deity;
    svg.appendChild(ct);

    document.getElementById("sl-months-grid").innerHTML = sl.all_months
      .map(
        (m) => `
        <div class="wewaran-card ${m.index === sm.index ? "is-highlight" : ""}">
          <div class="wewaran-cycle">${esc(m.slavic_name)}</div>
          <div class="wewaran-val">${esc(m.symbol)} ${esc(m.deity)}</div>
          <small class="muted">${esc(m.de)}</small>
        </div>
      `
      )
      .join("");
  }

  /* ============================================================================
   * PROFI-WERKSTATT 1: TRANSITE & LIVE-HIMMEL
   * ============================================================================ */
  function renderTransits(payload) {
    const tr = payload.transits;
    const inp = payload.input || {};
    const voc = tr.void_of_course_moon || {};
    const strong = tr.aspect_summary?.strongest_aspect;
    const retros = tr.retrogrades || [];

    document.getElementById("tr-heading").textContent = inp.name
      ? `Transite & Live-Himmel für ${inp.name}`
      : "Transite & Live-Himmel";
    document.getElementById("tr-subheading").textContent =
      `Transit-Zeitpunkt: ${tr.transit_utc_iso.replace("T", " ").slice(0, 16)} UTC · ${tr.house_system_name}`;

    const pills = [
      `${tr.cross_aspects.length} aktive Transite`,
      `${retros.length} rückläufig/stationär`,
      voc.is_void_of_course ? "Mond im Leerlauf (VoC)" : "Mond aktiv",
    ];
    document.getElementById("tr-pills").innerHTML = pills.map((p) => `<span class="axis-badge">${esc(p)}</span>`).join("");

    const strongTitle = strong
      ? `${strong.outer_symbol} ${strong.outer_name} ${strong.symbol} ${strong.inner_symbol} ${strong.inner_name}`
      : "Ruhige Transitlage";
    const strongSub = strong
      ? `${strong.name} · Orbis ${strong.orb}° (${strong.motion === "applying" ? "applikativ" : strong.motion === "exact" ? "exakt" : "separativ"})`
      : "Aktuell keine engen Hauptaspekte im Transit-Orbis.";

    const retroHtml = retros.length
      ? retros.map((r) => `${esc(r.symbol)} ${esc(r.name)} <small>(${esc(r.status)}, Haus ${r.natal_house})</small>`).join(" · ")
      : "Alle Hauptplaneten laufen direktläufig.";

    const vocText = voc.is_void_of_course
      ? `Leerlauf im ${voc.moon_sign} bis ${voc.next_sign} (noch ${voc.hours_to_ingress} h) — ideal für Abschluss & Reflexion.`
      : voc.next_aspect
      ? `Aktiv im ${voc.moon_sign}: nächster Aspekt ${voc.next_aspect.aspect_name} zu ${voc.next_aspect.planet_name} in ${voc.next_aspect.hours_until} h.`
      : `Aktiv im ${voc.moon_sign} (Zeichenwechsel in ${voc.hours_to_ingress} h).`;

    document.getElementById("tr-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Stärkster Auslöser</h3><span class="pillar-badge">Transit</span></div>
        <div class="pillar-pos">${esc(strongTitle)}</div>
        <p>${esc(strongSub)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Void-of-Course-Mond</h3><span class="pillar-badge">${voc.is_void_of_course ? "VoC" : "Aktiv"}</span></div>
        <div class="pillar-pos">${esc(voc.moon_sign || "")} → ${esc(voc.next_sign || "")}</div>
        <p>${esc(vocText)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Rückläufigkeiten</h3><span class="pillar-badge">${retros.length}</span></div>
        <div class="pillar-pos">Planeten-Laufstatus</div>
        <p>${retroHtml}</p>
      </div>
    `;

    if (typeof window.renderBiWheelRadix === "function") {
      window.renderBiWheelRadix(
        document.getElementById("tr-biwheel-svg"),
        tr.natal_chart,
        tr.transit_chart,
        tr.cross_aspects,
        { innerLabel: "Natal", outerLabel: "Transit" }
      );
    }

    const tbody = document.getElementById("tr-aspects-body");
    tbody.innerHTML = tr.cross_aspects.length
      ? tr.cross_aspects
          .slice(0, 28)
          .map(
            (a) => `
            <tr>
              <td><strong>${esc(a.outer_symbol)} ${esc(a.outer_name)}</strong></td>
              <td><span class="profi-chip ${esc(a.nature)}">${esc(a.symbol)} ${esc(a.name)}</span></td>
              <td>${esc(a.inner_symbol)} ${esc(a.inner_name)}</td>
              <td>${a.orb.toFixed(2)}°</td>
              <td>${a.motion === "exact" ? "Exakt" : a.motion === "applying" ? "Applikativ" : "Separativ"}</td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted">Keine engen Transit-Hauptaspekte zu diesem Zeitpunkt.</td></tr>`;

    document.getElementById("tr-houses-list").innerHTML = tr.transit_planets_in_natal_houses
      .map(
        (p) => `
        <div class="profi-row-card">
          <div>
            <strong>${esc(p.symbol)} ${esc(p.name)}</strong> ${p.is_retrograde ? '<span class="profi-chip voc">R</span>' : ""}
            <span class="muted"> · ${esc(p.formatted)}</span>
            <div class="profi-row-sub">${esc(p.natal_house_theme)}</div>
          </div>
          <span class="profi-chip">Natal-Haus ${p.natal_house}</span>
        </div>`
      )
      .join("");

    document.getElementById("tr-timeline-heading").textContent = `Exakte Auslöser (${tr.timeline_days}-Tage-Vorschau)`;
    document.getElementById("tr-timeline-list").innerHTML = tr.timeline.length
      ? tr.timeline
          .map(
            (e) => `
            <div class="profi-row-card">
              <div>
                <strong>${esc(e.transit_symbol)} ${esc(e.transit_name)} ${esc(e.aspect_symbol)} ${esc(e.natal_symbol)} ${esc(e.natal_name)}</strong>
                <div class="profi-row-sub">${esc(e.utc_iso.replace("T", " ").slice(0, 16))} UTC · ${esc(e.position)}</div>
              </div>
              <span class="profi-chip ${esc(e.nature)}">+${e.days_from_now.toFixed(1)} d</span>
            </div>`
          )
          .join("")
      : `<div class="muted">Keine exakten Hauptaspekte im gewählten Fenster.</div>`;

    // 12-Monats-Langsamläufer-Vorschau (Jupiter bis Pluto)
    const slow = tr.slow_year;
    const activeEl = document.getElementById("tr-slow-active-list");
    const upEl = document.getElementById("tr-slow-upcoming-list");
    const badgeEl = document.getElementById("tr-slow-year-badge");
    if (slow && activeEl && upEl) {
      if (badgeEl) {
        badgeEl.innerHTML = `<span class="axis-badge">${(slow.active_now || []).length} aktiv</span><span class="axis-badge">${(slow.upcoming_12m || []).length} exakte Übergänge (365 T.)</span>`;
      }
      activeEl.innerHTML = (slow.active_now || []).length
        ? slow.active_now
            .map(
              (a) => `
              <div class="profi-row-card">
                <div>
                  <strong>${esc(a.outer_symbol)} ${esc(a.outer_name)} ${esc(a.symbol)} ${esc(a.inner_symbol)} ${esc(a.inner_name)}</strong>
                  <div class="profi-row-sub">${esc(a.name)} · Orbis ${a.orb.toFixed(2)}° (${a.motion === "applying" ? "applikativ" : a.motion === "exact" ? "exakt" : "separativ"})</div>
                </div>
                <span class="profi-chip ${esc(a.nature)}">Aktiv</span>
              </div>`
            )
            .join("")
        : `<div class="muted">Aktuell keine langsamen Transite im 2,5°-Orbis.</div>`;

      upEl.innerHTML = (slow.upcoming_12m || []).length
        ? slow.upcoming_12m
            .map(
              (e) => `
              <div class="profi-row-card">
                <div>
                  <strong>${esc(e.transit_symbol)} ${esc(e.transit_name)} ${esc(e.aspect_symbol)} ${esc(e.natal_symbol)} ${esc(e.natal_name)}</strong>
                  <div class="profi-row-sub">${esc(e.utc_iso.slice(0, 10))} · ${esc(e.position)}${e.pass_label ? ` · ${esc(e.pass_label)}` : ""}</div>
                </div>
                <span class="profi-chip ${esc(e.nature)}">+${Math.round(e.days_from_now)} T.</span>
              </div>`
            )
            .join("")
        : `<div class="muted">Keine exakten Langsamläufer-Übergänge in den nächsten 12 Monaten.</div>`;
    }
  }

  /* ============================================================================
   * PROFI-WERKSTATT 2: PROGRESSIONEN, SONNENBOGEN & RETURNS
   * ============================================================================ */
  function renderProgressions(payload) {
    const pr = payload.progressions;
    const inp = payload.input || {};
    const sec = pr.secondary_progressions;
    const sa = pr.solar_arc;
    const sr = pr.solar_return;
    const lr = pr.lunar_return;
    const mp = sec.moon_phase;

    document.getElementById("pr-heading").textContent = inp.name
      ? `Progressionen & Returns für ${inp.name}`
      : "Progressionen, Sonnenbogen & Returns";
    document.getElementById("pr-subheading").textContent =
      `Stichtag: ${pr.target_utc_iso.slice(0, 10)} · Lebensalter ${pr.age_years.toFixed(2)} Jahre · Sonnenbogen ${sa.arc_degrees.toFixed(2)}°`;

    const pills = [
      `Alter ${pr.age_years.toFixed(1)} J.`,
      `Sonnenbogen ${sa.arc_degrees.toFixed(2)}°`,
      `SR ${sr.year}: ${sr.location_label}`,
    ];
    document.getElementById("pr-pills").innerHTML = pills.map((p) => `<span class="axis-badge">${esc(p)}</span>`).join("");

    document.getElementById("pr-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Progressive Mondphase</h3><span class="pillar-badge">${mp.elongation_deg}°</span></div>
        <div class="pillar-pos">${esc(mp.phase_name)}</div>
        <p>${esc(mp.theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Sonnenbogen (Solar Arc)</h3><span class="pillar-badge">${sa.cross_aspects.length} Aspekte</span></div>
        <div class="pillar-pos">+${sa.arc_degrees.toFixed(2)}° auf alle Faktoren</div>
        <p>Sekundär-Ephemeridendatum: ${esc(sec.progressed_ephemeris_utc.slice(0, 10))}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Solar Return ${sr.year}</h3><span class="pillar-badge">${esc(sr.location_label)}</span></div>
        <div class="pillar-pos">AC ${esc(sr.angles.AC.formatted)} · Sonne H${sr.sr_sun_house}</div>
        <p>Exakt: ${esc(sr.exact_utc_iso.replace("T", " ").slice(0, 16))} UTC · SR-AC im Natal-Haus ${sr.sr_ac_in_natal_house}</p>
      </div>
    `;

    if (typeof window.renderBiWheelRadix === "function") {
      window.renderBiWheelRadix(
        document.getElementById("pr-biwheel-svg"),
        pr.natal_chart,
        sec.chart,
        sec.cross_aspects,
        { innerLabel: "Natal", outerLabel: "Sekundärprogressiv" }
      );
    }

    // Tab 1: Sekundärprogressionen
    const secRows = sec.planets
      .map(
        (p) => `
        <div class="profi-row-card">
          <div>
            <strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}
            ${p.sign_changed ? '<span class="profi-chip voc">Zeichenwechsel</span>' : ""}
            ${p.motion_changed ? '<span class="profi-chip spannend">Richtungswechsel</span>' : ""}
            <div class="profi-row-sub">Natal: ${esc(p.natal_formatted)} → Prog. in Natal-Haus ${p.natal_house}</div>
          </div>
          <span class="profi-chip">Haus ${p.natal_house}</span>
        </div>`
      )
      .join("");
    const secAspRows = sec.cross_aspects.length
      ? sec.cross_aspects
          .slice(0, 12)
          .map(
            (a) => `
            <div class="profi-row-card">
              <div><strong>Prog. ${esc(a.outer_symbol)} ${esc(a.outer_name)} ${esc(a.symbol)} Natal ${esc(a.inner_symbol)} ${esc(a.inner_name)}</strong></div>
              <span class="profi-chip ${esc(a.nature)}">${esc(a.name)} · ${a.orb.toFixed(2)}°</span>
            </div>`
          )
          .join("")
      : `<div class="muted">Aktuell keine engen sekundärprogressiven Hauptaspekte.</div>`;
    document.getElementById("pr-tab-secondary").innerHTML = `
      <h3 style="margin:0 0 0.5rem;font-size:0.95rem;">Aktive Progressiv-zu-Natal-Aspekte</h3>
      <div class="profi-compact-list" style="max-height:210px;margin-bottom:0.85rem;">${secAspRows}</div>
      <h3 style="margin:0 0 0.5rem;font-size:0.95rem;">Sekundärprogressive Planetenstände</h3>
      <div class="profi-compact-list" style="max-height:250px;">${secRows}</div>
    `;

    // Tab 2: Sonnenbogen
    const saAspHtml = sa.cross_aspects.length
      ? sa.cross_aspects
          .map(
            (a) => `
            <div class="profi-row-card">
              <div><strong>SA ${esc(a.outer_symbol)} ${esc(a.outer_name)} ${esc(a.symbol)} Natal ${esc(a.inner_symbol)} ${esc(a.inner_name)}</strong></div>
              <span class="profi-chip ${esc(a.nature)}">${esc(a.name)} · ${a.orb.toFixed(2)}°</span>
            </div>`
          )
          .join("")
      : `<div class="muted">Keine exakten Sonnenbogen-Aspekte innerhalb von 1,2° Orbis.</div>`;
    const saPtsHtml = sa.points
      .map(
        (p) => `
        <div class="profi-row-card">
          <div><strong>SA ${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}<div class="profi-row-sub">Natal: ${esc(p.natal_formatted)}</div></div>
          <span class="profi-chip">Natal-Haus ${p.natal_house}</span>
        </div>`
      )
      .join("");
    document.getElementById("pr-tab-solar_arc").innerHTML = `
      <h3 style="margin:0 0 0.5rem;font-size:0.95rem;">Aktive Sonnenbogen-Auslöser (Orbis ≤ 1,2°)</h3>
      <div class="profi-compact-list" style="max-height:210px;margin-bottom:0.85rem;">${saAspHtml}</div>
      <h3 style="margin:0 0 0.5rem;font-size:0.95rem;">Alle dirigierten Positionen (+${sa.arc_degrees.toFixed(2)}°)</h3>
      <div class="profi-compact-list" style="max-height:250px;">${saPtsHtml}</div>
    `;

    // Tab 3: Solar Return & Lunar Return
    const srPlHtml = sr.planets
      .map(
        (p) => `
        <div class="profi-row-card">
          <div><strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}</div>
          <span class="profi-chip">SR-Haus ${p.interpretation_house}</span>
        </div>`
      )
      .join("");
    document.getElementById("pr-tab-returns").innerHTML = `
      <div class="profi-row-card" style="margin-bottom:0.65rem;">
        <div>
          <strong>Solar Return ${sr.year} (${esc(sr.location_label)})</strong>
          <div class="profi-row-sub">Exakt: ${esc(sr.exact_utc_iso.replace("T", " ").slice(0, 16))} UTC · AC ${esc(sr.angles.AC.formatted)} · MC ${esc(sr.angles.MC.formatted)}</div>
        </div>
        <span class="profi-chip">Sonne Haus ${sr.sr_sun_house}</span>
      </div>
      <div class="profi-row-card" style="margin-bottom:0.85rem;">
        <div>
          <strong>Aktiver Lunar Return (Mondmonat)</strong>
          <div class="profi-row-sub">Start: ${esc(lr.exact_utc_iso.replace("T", " ").slice(0, 16))} UTC · Nächster: ${esc(lr.next_lunar_return_utc.slice(0, 10))} · AC ${esc(lr.angles.AC.formatted)}</div>
        </div>
        <span class="profi-chip">Mond Haus ${lr.lr_moon_house}</span>
      </div>
      <h3 style="margin:0 0 0.5rem;font-size:0.95rem;">Solar-Return-Planeten</h3>
      <div class="profi-compact-list" style="max-height:300px;">${srPlHtml}</div>
    `;
  }

  /* ============================================================================
   * PROFI-WERKSTATT 3: PARTNERSCHAFT (SYNASTRIE, KOMPOSIT & DAVISON)
   * ============================================================================ */
  function renderSynastry(payload) {
    const sy = payload.synastry;
    const pa = sy.person_a;
    const pb = sy.person_b;
    const syn = sy.synastry;
    const comp = sy.composite;
    const dav = sy.davison;

    document.getElementById("syn-heading").textContent = `Partnerschaft: ${pa.name} & ${pb.name}`;
    document.getElementById("syn-subheading").textContent =
      `${syn.total_aspects} Synastrie-Kreuzaspekte · Komposit-AC ${comp.angles.AC.sign} · Davison-Mitte ${dav.utc_iso.slice(0, 10)}`;

    document.getElementById("syn-pills").innerHTML = [
      `${syn.total_aspects} Kreuzaspekte`,
      `Komposit-AC: ${comp.angles.AC.sign}`,
      `Davison-AC: ${dav.angles.AC.sign}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("syn-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(pa.name)}</h3><span class="pillar-badge">Innenring A</span></div>
        <div class="pillar-pos">☉ ${esc(pa.sun_sign)} · ☽ ${esc(pa.moon_sign)} · AC ${esc(pa.ac_sign)}</div>
        <p>${esc(pa.location || pa.utc_iso.slice(0, 10))}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(pb.name)}</h3><span class="pillar-badge">Außenring B</span></div>
        <div class="pillar-pos">☉ ${esc(pb.sun_sign)} · ☽ ${esc(pb.moon_sign)} · AC ${esc(pb.ac_sign)}</div>
        <p>${esc(pb.location || pb.utc_iso.slice(0, 10))}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Gemeinsames „Wir“</h3><span class="pillar-badge">Komposit &amp; Davison</span></div>
        <div class="pillar-pos">Komposit AC ${esc(comp.angles.AC.formatted)}</div>
        <p>Davison (${esc(dav.utc_iso.slice(0, 10))}): AC ${esc(dav.angles.AC.formatted)} · MC ${esc(dav.angles.MC.formatted)}</p>
      </div>
    `;

    document.getElementById("syn-dimensions-grid").innerHTML = (syn.dimensions || [])
      .map(
        (d) => `
        <div class="resonance-card">
          <div class="resonance-top">
            <span>${esc(d.label)}</span>
            <strong class="resonance-score">${d.score}</strong>
          </div>
          <div class="resonance-track"><div class="resonance-fill ${d.key === "dynamics" ? "dynamics" : ""}" style="width:${d.score}%"></div></div>
          <div class="profi-row-sub">${esc(d.description)}</div>
        </div>`
      )
      .join("");

    document.getElementById("syn-wheel-sub").textContent = `Innenring: ${pa.name} · Außenring: ${pb.name}`;
    document.getElementById("syn-leg-a").textContent = pa.name;
    document.getElementById("syn-leg-b").textContent = pb.name;

    if (typeof window.renderBiWheelRadix === "function") {
      window.renderBiWheelRadix(
        document.getElementById("syn-biwheel-svg"),
        sy.chart_a,
        sy.chart_b,
        syn.cross_aspects,
        { innerLabel: pa.name, outerLabel: pb.name }
      );
    }

    // Tab 1: Synastrie-Kreuzaspekte
    document.getElementById("syn-tab-synastry").innerHTML = `
      <div class="profi-compact-list">
        ${syn.cross_aspects
          .slice(0, 30)
          .map(
            (a) => `
            <div class="profi-row-card">
              <div>
                <strong>${esc(pb.name)} ${esc(a.outer_symbol)} ${esc(a.outer_name)} ${esc(a.symbol)} ${esc(pa.name)} ${esc(a.inner_symbol)} ${esc(a.inner_name)}</strong>
                <div class="profi-row-sub">${esc(a.name)} · Stärke ${a.strength}%</div>
              </div>
              <span class="profi-chip ${esc(a.nature)}">${a.orb.toFixed(2)}°</span>
            </div>`
          )
          .join("")}
      </div>`;

    // Tab 2: Komposit
    document.getElementById("syn-tab-composite").innerHTML = `
      <p class="muted" style="margin:0 0 0.65rem;font-size:0.8rem;">${esc(comp.method)} · AC ${esc(comp.angles.AC.formatted)} · MC ${esc(comp.angles.MC.formatted)}</p>
      <div class="profi-compact-list">
        ${comp.planets
          .map(
            (p) => `
            <div class="profi-row-card">
              <div><strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}</div>
              <span class="profi-chip">Komposit-Haus ${p.interpretation_house}</span>
            </div>`
          )
          .join("")}
      </div>`;

    // Tab 3: Davison
    document.getElementById("syn-tab-davison").innerHTML = `
      <p class="muted" style="margin:0 0 0.65rem;font-size:0.8rem;">Raum-Zeit-Mitte: ${esc(dav.utc_iso.replace("T", " ").slice(0, 16))} UTC · (${dav.latitude.toFixed(2)}°, ${dav.longitude.toFixed(2)}°) · AC ${esc(dav.angles.AC.formatted)}</p>
      <div class="profi-compact-list">
        ${dav.planets
          .map(
            (p) => `
            <div class="profi-row-card">
              <div><strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}</div>
              <span class="profi-chip">Davison-Haus ${p.interpretation_house}</span>
            </div>`
          )
          .join("")}
      </div>`;

    // Haus-Overlays
    const renderOv = (title, list) => `
      <div>
        <h3 style="margin:0 0 0.55rem;font-size:0.95rem;">${esc(title)}</h3>
        <div class="profi-compact-list" style="max-height:300px;">
          ${list
            .map(
              (o) => `
              <div class="profi-row-card">
                <div><strong>${esc(o.symbol)} ${esc(o.name)}</strong> <span class="muted">(${esc(o.formatted)})</span><div class="profi-row-sub">${esc(o.theme)}</div></div>
                <span class="profi-chip">Haus ${o.target_house}</span>
              </div>`
            )
            .join("")}
        </div>
      </div>`;
    document.getElementById("syn-overlays-grid").innerHTML =
      renderOv(`${pb.name}s Planeten in ${pa.name}s Häusern`, syn.overlays_b_in_a) +
      renderOv(`${pa.name}s Planeten in ${pb.name}s Häusern`, syn.overlays_a_in_b);
  }

  /* ============================================================================
   * PROFI-WERKSTATT 4: ASTROKARTOGRAPHIE & PARANS (INTERAKTIVE SVG-WELTKARTE)
   * ============================================================================ */
  let acgHiddenPlanets = new Set();

  function drawAstrocartographyMap(acg) {
    const svg = document.getElementById("acg-world-svg");
    if (!svg) return;
    svg.innerHTML = "";

    const W = 960;
    const H = 480;
    const projX = (lon) => ((lon + 180) / 360) * W;
    const projY = (lat) => ((90 - lat) / 180) * H;

    // Gradnetz (Meridiane alle 30°, Breitenkreise alle 30° inkl. Äquator & Wendekreise)
    for (let lon = -150; lon <= 150; lon += 30) {
      const x = projX(lon);
      svg.appendChild(svgEl("line", { x1: x, y1: 0, x2: x, y2: H, stroke: "rgba(212, 178, 114,0.11)", "stroke-width": lon === 0 ? 1.1 : 0.7 }));
    }
    for (let lat = -60; lat <= 60; lat += 30) {
      const y = projY(lat);
      svg.appendChild(svgEl("line", { x1: 0, y1: y, x2: W, y2: y, stroke: lat === 0 ? "rgba(212, 178, 114,0.28)" : "rgba(212, 178, 114,0.11)", "stroke-width": lat === 0 ? 1.2 : 0.7 }));
    }

    // Kontinente aus world_map_simplified.json
    (acg.world_map || []).forEach((poly) => {
      const pts = (poly.points || []).map(([lon, lat]) => `${projX(lon).toFixed(1)},${projY(lat).toFixed(1)}`).join(" ");
      svg.appendChild(
        svgEl("polygon", {
          points: pts,
          fill: "rgba(212, 178, 114,0.13)",
          stroke: "rgba(212, 178, 114,0.36)",
          "stroke-width": 0.9,
        })
      );
    });

    // Planetenlinien (MC/IC vertikal, AC/DC sphärische Kurven)
    (acg.planetary_lines || []).forEach((pl) => {
      if (acgHiddenPlanets.has(pl.key)) return;
      const g = svgEl("g", { opacity: "0.9" });

      // MC (durchgezogen)
      const xMc = projX(pl.mc_lon);
      const mcLine = svgEl("line", { x1: xMc, y1: 12, x2: xMc, y2: H - 12, stroke: pl.color, "stroke-width": 1.6 });
      const mcTitle = svgEl("title");
      mcTitle.textContent = `${pl.name} · MC (${pl.mc_lon.toFixed(1)}°)`;
      mcLine.appendChild(mcTitle);
      g.appendChild(mcLine);
      const mcLbl = svgEl("text", { x: xMc, y: 12, "text-anchor": "middle", "font-size": "10", fill: pl.color, "font-weight": "700" });
      mcLbl.textContent = `${pl.symbol}MC`;
      g.appendChild(mcLbl);

      // IC (gestrichelt)
      const xIc = projX(pl.ic_lon);
      const icLine = svgEl("line", { x1: xIc, y1: 12, x2: xIc, y2: H - 12, stroke: pl.color, "stroke-width": 1.1, "stroke-dasharray": "5 4", opacity: "0.75" });
      const icTitle = svgEl("title");
      icTitle.textContent = `${pl.name} · IC (${pl.ic_lon.toFixed(1)}°)`;
      icLine.appendChild(icTitle);
      g.appendChild(icLine);
      const icLbl = svgEl("text", { x: xIc, y: H - 3, "text-anchor": "middle", "font-size": "9", fill: pl.color, opacity: "0.8" });
      icLbl.textContent = `${pl.symbol}IC`;
      g.appendChild(icLbl);

      // AC-Kurven (durchgezogen)
      (pl.ac_segments || []).forEach((seg) => {
        const d = seg.map(([lon, lat], i) => `${i === 0 ? "M" : "L"}${projX(lon).toFixed(1)},${projY(lat).toFixed(1)}`).join(" ");
        const path = svgEl("path", { d, fill: "none", stroke: pl.color, "stroke-width": 1.5 });
        const t = svgEl("title");
        t.textContent = `${pl.name} · AC (Aufgangslinie)`;
        path.appendChild(t);
        g.appendChild(path);
        if (seg.length >= 6) {
          const mid = seg[Math.floor(seg.length / 2)];
          const lbl = svgEl("text", { x: projX(mid[0]) + 4, y: projY(mid[1]) - 3, "font-size": "9", fill: pl.color, "font-weight": "700" });
          lbl.textContent = `${pl.symbol}AC`;
          g.appendChild(lbl);
        }
      });

      // DC-Kurven (gestrichelt)
      (pl.dc_segments || []).forEach((seg) => {
        const d = seg.map(([lon, lat], i) => `${i === 0 ? "M" : "L"}${projX(lon).toFixed(1)},${projY(lat).toFixed(1)}`).join(" ");
        const path = svgEl("path", { d, fill: "none", stroke: pl.color, "stroke-width": 1.15, "stroke-dasharray": "4 4", opacity: "0.78" });
        const t = svgEl("title");
        t.textContent = `${pl.name} · DC (Untergangslinie)`;
        path.appendChild(t);
        g.appendChild(path);
      });

      svg.appendChild(g);
    });

    // Fokus-Breitengradband (Paran-Linie)
    const focusY = projY(acg.focus_location.latitude);
    svg.appendChild(svgEl("line", { x1: 0, y1: focusY, x2: W, y2: focusY, stroke: "rgba(111,211,196,0.38)", "stroke-width": 1, "stroke-dasharray": "3 3" }));

    // Geburtsort-Pin (Gold)
    const nx = projX(acg.natal_location.longitude);
    const ny = projY(acg.natal_location.latitude);
    svg.appendChild(svgEl("circle", { cx: nx, cy: ny, r: 5.5, fill: "#e6c67c", stroke: "#14110e", "stroke-width": 1.8 }));

    // Fokus-/Relokations-Pin (Türkis-Raute), falls abweichend
    if (acg.focus_location.is_relocated) {
      const fx = projX(acg.focus_location.longitude);
      const fy = projY(acg.focus_location.latitude);
      const diamond = `${fx},${fy - 7} ${fx + 7},${fy} ${fx},${fy + 7} ${fx - 7},${fy}`;
      svg.appendChild(svgEl("polygon", { points: diamond, fill: "#6fd3c4", stroke: "#14110e", "stroke-width": 1.6 }));
    }
  }

  function renderAstrocartography(payload) {
    const acg = payload.astrocartography;
    const inp = payload.input || {};
    const focus = acg.focus_location;
    const reloc = acg.relocation_comparison;

    document.getElementById("acg-heading").textContent = inp.name
      ? `Astrokartographie für ${inp.name}`
      : "Astrokartographie & Parans";
    document.getElementById("acg-subheading").textContent =
      `Fokusort: ${focus.name} (${focus.latitude.toFixed(2)}°, ${focus.longitude.toFixed(2)}°) · GMST ${acg.gmst_hours.toFixed(2)} h`;

    document.getElementById("acg-pills").innerHTML = [
      `${acg.planetary_lines.length} Planeten · 44 Linien`,
      `${acg.nearby_lines.length} Kraftlinien im Nahbereich`,
      `${acg.parans.filter((p) => p.near_focus).length} Fokus-Parans`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    const topLine = acg.nearby_lines[0];
    document.getElementById("acg-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Stärkste Orts-Linie</h3><span class="pillar-badge">${esc(focus.name)}</span></div>
        <div class="pillar-pos">${topLine ? `${esc(topLine.planet_symbol)} ${esc(topLine.line_label)} (${topLine.distance_km} km)` : "Ruhige Zone (> 800 km)"}</div>
        <p>${esc(topLine ? topLine.meaning : "Keine Hauptlinie im unmittelbaren 8°-Umkreis — dieser Ort wirkt neutral und ausgeglichen.")}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Relokations-AC</h3><span class="pillar-badge">Auftreten</span></div>
        <div class="pillar-pos">${esc(reloc.focus_ac)}</div>
        <p>Natal-AC: ${esc(reloc.natal_ac)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Relokations-MC</h3><span class="pillar-badge">Berufung</span></div>
        <div class="pillar-pos">${esc(reloc.focus_mc)}</div>
        <p>Natal-MC: ${esc(reloc.natal_mc)}</p>
      </div>
    `;

    // Interaktive Planeten-Filter-Chips
    const filterWrap = document.getElementById("acg-planet-filters");
    filterWrap.innerHTML = acg.planetary_lines
      .map(
        (pl) => `
        <button type="button" class="acg-chip ${acgHiddenPlanets.has(pl.key) ? "off" : ""}" data-acg-key="${esc(pl.key)}">
          <span class="acg-chip-dot" style="background:${esc(pl.color)}"></span>
          <span>${esc(pl.symbol)} ${esc(pl.name)}</span>
        </button>`
      )
      .join("");
    filterWrap.querySelectorAll(".acg-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const k = btn.dataset.acgKey;
        if (acgHiddenPlanets.has(k)) acgHiddenPlanets.delete(k);
        else acgHiddenPlanets.add(k);
        btn.classList.toggle("off", acgHiddenPlanets.has(k));
        drawAstrocartographyMap(acg);
      });
    });

    drawAstrocartographyMap(acg);

    document.getElementById("acg-nearby-heading").textContent = `Kraftlinien bei ${focus.name}`;
    document.getElementById("acg-nearby-list").innerHTML = acg.nearby_lines.length
      ? acg.nearby_lines
          .map(
            (n) => `
            <div class="profi-row-card">
              <div>
                <strong>${esc(n.planet_symbol)} ${esc(n.line_label)}</strong>
                <div class="profi-row-sub">${esc(n.meaning)}</div>
              </div>
              <span class="profi-chip">${n.distance_km} km · ${esc(n.intensity)}</span>
            </div>`
          )
          .join("")
      : `<div class="muted">Keine Planetenlinie innerhalb von 8° am Fokusort. Wähle eine andere Zielstadt zum Vergleichen.</div>`;

    document.getElementById("acg-parans-list").innerHTML = acg.parans.length
      ? acg.parans
          .map(
            (p) => `
            <div class="profi-row-card">
              <div>
                <strong>${esc(p.planet_a_symbol)} ${esc(p.planet_a_name)} (${esc(p.angle_a)}) × ${esc(p.planet_b_symbol)} ${esc(p.planet_b_name)} (${esc(p.angle_b)})</strong>
                <div class="profi-row-sub">Breitengrad ${Math.abs(p.latitude).toFixed(1)}° ${esc(p.hemisphere)} · Abstand zur Fokusbreite: ${p.distance_to_focus_lat.toFixed(1)}°</div>
              </div>
              <span class="profi-chip ${p.near_focus ? "harmonisch" : ""}">${p.near_focus ? "Aktiv am Ort" : `${p.latitude.toFixed(1)}°`}</span>
            </div>`
          )
          .join("")
      : `<div class="muted">Keine Parans im Bereich erkannt.</div>`;
  }

  /* ============================================================================
   * PROFI-WERKSTATT 5: ELEKTIONELLE ASTROLOGIE (TERMINWAHL)
   * ============================================================================ */
  function renderElectional(payload) {
    const el = payload.electional;
    const inp = payload.input || {};

    document.getElementById("el-heading").textContent = `Elektionelle Terminwahl · ${el.topic_label}`;
    document.getElementById("el-subheading").textContent =
      `${inp.location_label || "Gewählter Ort"} · ${el.window_days} Tage ab ${el.start_date_iso} (${el.evaluated_slots} Zeitfenster im 4h-Takt geprüft)`;

    document.getElementById("el-pills").innerHTML = [
      el.topic_label,
      `${el.window_days} Tage Scan`,
      el.natal_alignment_used ? "Inkl. Natal-Abgleich" : "Allgemeine Elektion",
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("el-top-grid").innerHTML = (el.top_dates || [])
      .map(
        (c, idx) => `
        <div class="el-card ${idx === 0 ? "rank-1" : ""}">
          <div class="el-card-top">
            <div>
              <strong>#${idx + 1} · ${esc(c.weekday_de)}, ${esc(c.local_date)}</strong>
              <div class="profi-row-sub">${esc(c.local_time)} Uhr · AC ${esc(c.ac_formatted)}</div>
            </div>
            <span class="el-score-pill">${c.score}/100</span>
          </div>
          <div class="profi-row-sub">☽ ${esc(c.moon_formatted)} · ${esc(c.moon_phase)}</div>
          <div class="el-tags">
            ${c.is_void_of_course ? '<span class="profi-chip voc">Mond im Leerlauf</span>' : '<span class="profi-chip harmonisch">Mond aktiv</span>'}
            ${(c.pros || []).slice(0, 3).map((p) => `<span class="profi-chip harmonisch">+ ${esc(p)}</span>`).join("")}
            ${(c.cons || []).slice(0, 2).map((n) => `<span class="profi-chip spannend">– ${esc(n)}</span>`).join("")}
          </div>
        </div>`
      )
      .join("");

    document.getElementById("el-curve-grid").innerHTML = (el.daily_curve || [])
      .map(
        (d) => `
        <div class="profi-row-card">
          <div style="flex:1">
            <strong>${esc(d.weekday)}, ${esc(d.date)} · Optimum ${esc(d.best_time)} Uhr</strong>
            <div class="profi-row-sub">Mond im ${esc(d.moon_sign)} ${d.is_void_of_course ? "· Leerlauf-Phase beachten" : ""}</div>
            <div class="resonance-track" style="margin-top:0.3rem;"><div class="resonance-fill" style="width:${d.score}%"></div></div>
          </div>
          <span class="profi-chip ${d.score >= 75 ? "harmonisch" : d.score < 55 ? "spannend" : ""}">${d.score}/100</span>
        </div>`
      )
      .join("");
  }

  /* ============================================================================
   * PROFI-WERKSTATT 6: DRAKONISCH & HELIOZENTRISCH
   * ============================================================================ */
  function renderDraconicHelio(payload) {
    const dh = payload.draconic_helio;
    const inp = payload.input || {};
    const dr = dh.draconic;
    const he = dh.heliocentric;

    const drSun = dr.planets.find((p) => p.key === "sun") || {};
    const drMoon = dr.planets.find((p) => p.key === "moon") || {};
    const earth = he.planets.find((p) => p.key === "earth") || {};

    document.getElementById("dh-heading").textContent = inp.name
      ? `Drakonisch & Heliozentrisch für ${inp.name}`
      : "Drakonische & Heliozentrische Astrologie";
    document.getElementById("dh-subheading").textContent =
      `Wahrer Nordknoten (Bezugspunkt 0° Widder): ${dh.true_node_formatted} · ${dh.house_system_name}`;

    document.getElementById("dh-pills").innerHTML = [
      `Drakonischer AC: ${dr.angles.AC.sign}`,
      `Drakonische Sonne: ${drSun.sign || ""}`,
      `Helio Erde: ${earth.sign || ""}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("dh-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Drakonische Sonne &amp; Mond</h3><span class="pillar-badge">Seelen-Kern</span></div>
        <div class="pillar-pos">☉ ${esc(drSun.formatted || "")} · ☽ ${esc(drMoon.formatted || "")}</div>
        <p>Drakonischer AC: ${esc(dr.angles.AC.formatted)} · MC: ${esc(dr.angles.MC.formatted)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Heliozentrische Erde (⊕)</h3><span class="pillar-badge">Sonnen-Zentrum</span></div>
        <div class="pillar-pos">⊕ ${esc(earth.formatted || "")}</div>
        <p>${esc(earth.geo_comparison || "")} · Dein konkreter Standort aus Sicht der Sonne.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Drakonische Elemente</h3><span class="pillar-badge">Seelen-Klima</span></div>
        <div class="pillar-pos">🔥 ${dr.elements.Feuer} · 🌱 ${dr.elements.Erde} · 🌬 ${dr.elements.Luft} · 🌊 ${dr.elements.Wasser}</div>
        <p>Tropisch zum Vergleich: 🔥 ${dr.tropical_elements.Feuer} · 🌱 ${dr.tropical_elements.Erde} · 🌬 ${dr.tropical_elements.Luft} · 🌊 ${dr.tropical_elements.Wasser}</p>
      </div>
    `;

    if (typeof window.renderBiWheelRadix === "function") {
      const draconicChartObj = {
        angles: dr.angles,
        houses: dr.houses,
        planets: dr.planets,
      };
      window.renderBiWheelRadix(
        document.getElementById("dh-biwheel-svg"),
        dh.tropical_chart,
        draconicChartObj,
        dr.draconic_to_tropical_aspects,
        { innerLabel: "Tropisch", outerLabel: "Drakonisch" }
      );
    }

    const drPlanetsHtml = dr.planets
      .map(
        (p) => `
        <div class="profi-row-card">
          <div>
            <strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}
            <div class="profi-row-sub">Tropisch: ${esc(p.tropical_formatted)}</div>
          </div>
          <span class="profi-chip">Dr. Haus ${p.interpretation_house}</span>
        </div>`
      )
      .join("");
    const drCrossHtml = (dr.draconic_to_tropical_aspects || [])
      .slice(0, 12)
      .map(
        (a) => `
        <div class="profi-row-card">
          <div><strong>Dr. ${esc(a.outer_symbol)} ${esc(a.outer_name)} ${esc(a.symbol)} Trop. ${esc(a.inner_symbol)} ${esc(a.inner_name)}</strong></div>
          <span class="profi-chip ${esc(a.nature)}">${esc(a.name)} · ${a.orb.toFixed(2)}°</span>
        </div>`
      )
      .join("");
    document.getElementById("dh-tab-draconic").innerHTML = `
      <h3 style="margin:0 0 0.45rem;font-size:0.95rem;">Drakonisch ↔ Tropisch Brücken</h3>
      <div class="profi-compact-list" style="max-height:200px;margin-bottom:0.85rem;">${drCrossHtml || '<div class="muted">Keine engen Brückenaspekte.</div>'}</div>
      <h3 style="margin:0 0 0.45rem;font-size:0.95rem;">Drakonische Planetenstände (☊ = 0° Widder)</h3>
      <div class="profi-compact-list" style="max-height:260px;">${drPlanetsHtml}</div>
    `;

    const helioPlanetsHtml = he.planets
      .map(
        (p) => `
        <div class="profi-row-card">
          <div>
            <strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}
            <div class="profi-row-sub">Geozentrisch: ${esc(p.geo_comparison)} · Abstand ${p.distance_au.toFixed(3)} AE</div>
          </div>
          <span class="profi-chip">${p.key === "earth" ? "Standpunkt Erde" : `Δ ${p.geo_helio_diff_deg}°`}</span>
        </div>`
      )
      .join("");
    const helioAspHtml = (he.aspects || [])
      .slice(0, 14)
      .map(
        (a) => `
        <div class="profi-row-card">
          <div><strong>${esc(a.planet_a_symbol)} ${esc(a.planet_a)} ${esc(a.symbol)} ${esc(a.planet_b_symbol)} ${esc(a.planet_b)}</strong></div>
          <span class="profi-chip ${esc(a.nature)}">${esc(a.name)} · ${a.orb.toFixed(2)}°</span>
        </div>`
      )
      .join("");
    document.getElementById("dh-tab-helio").innerHTML = `
      <h3 style="margin:0 0 0.45rem;font-size:0.95rem;">Heliozentrische Positionen (Sonnen-Perspektive)</h3>
      <div class="profi-compact-list" style="max-height:260px;margin-bottom:0.85rem;">${helioPlanetsHtml}</div>
      <h3 style="margin:0 0 0.45rem;font-size:0.95rem;">Heliozentrische Aspekte</h3>
      <div class="profi-compact-list" style="max-height:200px;">${helioAspHtml || '<div class="muted">Keine engen heliozentrischen Aspekte.</div>'}</div>
    `;
  }

  /* ============================================================================
   * PROFI-WERKSTATT 7: HARMONISCHE (H2–H12) & SABISCHE SYMBOLE
   * ============================================================================ */
  function renderHarmonicsSabian(payload) {
    const hs = payload.harmonics_sabian;
    const inp = payload.input || {};
    const dom = hs.dominant_harmonics || [];
    const sabs = hs.sabian_symbols || [];
    const sunSab = sabs.find((s) => s.factor_key === "sun")?.sabian || {};
    const acSab = sabs.find((s) => s.factor_key === "ac")?.sabian || {};

    document.getElementById("hs-heading").textContent = inp.name
      ? `Harmonische & Sabische Symbole für ${inp.name}`
      : "Harmonische Astrologie & Sabische Symbole";
    document.getElementById("hs-subheading").textContent =
      `Gewählt: ${hs.selected_title} · Stärkste Resonanz: ${dom.map((d) => d.code).join(", ")}`;

    document.getElementById("hs-pills").innerHTML = [
      `Fokus: ${hs.selected_code}`,
      `Top-Harmonik: ${dom[0]?.code || "—"}`,
      `${hs.harmonic_conjunctions.length} Konjunktionen in ${hs.selected_code}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("hs-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Stärkste Harmonik</h3><span class="pillar-badge">${esc(dom[0]?.code || "")}</span></div>
        <div class="pillar-pos">${esc(dom[0]?.title || "")}</div>
        <p>${esc(dom[0]?.description || "")}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Sabische Sonne</h3><span class="pillar-badge">${esc(sunSab.label || "")}</span></div>
        <div class="pillar-pos">${esc(sunSab.title || "")}</div>
        <p>${esc(sunSab.theme || "")}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Sabischer Aszendent</h3><span class="pillar-badge">${esc(acSab.label || "")}</span></div>
        <div class="pillar-pos">${esc(acSab.title || "")}</div>
        <p>${esc(acSab.theme || "")}</p>
      </div>
    `;

    document.getElementById("hs-spectrum-list").innerHTML = (hs.harmonic_ranking || [])
      .map(
        (r) => `
        <div class="profi-row-card" style="${r.harmonic === hs.selected_harmonic ? "border-color:rgba(215,182,118,0.65);background:rgba(212, 178, 114,0.08);" : ""}">
          <div style="flex:1">
            <strong>${esc(r.title)}</strong>
            <div class="profi-row-sub">${esc(r.description)}</div>
            <div class="resonance-track" style="margin-top:0.3rem;"><div class="resonance-fill" style="width:${r.percent}%"></div></div>
          </div>
          <span class="profi-chip ${r.percent >= 80 ? "harmonisch" : ""}">${r.score.toFixed(1)} · ${r.tight_conjunctions} Konj.</span>
        </div>`
      )
      .join("");

    document.getElementById("hs-detail-heading").textContent = `${hs.selected_title}`;
    const conjRows = (hs.harmonic_conjunctions || [])
      .map(
        (a) => `
        <div class="profi-row-card">
          <div><strong>${esc(a.planet_a_symbol)} ${esc(a.planet_a)} ☌ ${esc(a.planet_b_symbol)} ${esc(a.planet_b)}</strong></div>
          <span class="profi-chip harmonisch">Konjunktion · ${a.orb.toFixed(2)}°</span>
        </div>`
      )
      .join("");
    const hPlanetRows = (hs.harmonic_planets || [])
      .map(
        (p) => `
        <div class="profi-row-card">
          <div><strong>${esc(p.symbol)} ${esc(p.name)}</strong> · ${esc(p.formatted)}<div class="profi-row-sub">Natal: ${esc(p.natal_formatted)}</div></div>
          <span class="profi-chip">${esc(hs.selected_code)}</span>
        </div>`
      )
      .join("");
    document.getElementById("hs-harmonic-list").innerHTML =
      (conjRows ? `<div style="margin-bottom:0.5rem;">${conjRows}</div>` : "") + hPlanetRows;

    document.getElementById("hs-sabian-grid").innerHTML = sabs
      .map(
        (s) => `
        <div class="sabian-card">
          <div class="sabian-head">
            <strong>${esc(s.symbol)} ${esc(s.factor_name)}</strong>
            <span class="profi-chip">${esc(s.sabian.label)}</span>
          </div>
          <div class="sabian-title">„${esc(s.sabian.title)}“</div>
          <div class="profi-row-sub">${esc(s.sabian.theme)}</div>
        </div>`
      )
      .join("");
  }

  /* ============================================================================
   * PROFI-WERKSTATT 8: DEKLINATIONEN (OOB), 4 TEMPERAMENTE, ASTEROIDEN & FIXSTERNE
   * ============================================================================ */
  function renderMedicalDeclinations(payload) {
    const md = payload.medical_declinations;
    const inp = payload.input || {};
    const oob = md.oob_planets || [];
    const temp = md.temperaments || {};
    const stars = md.behenian_conjunctions || [];

    document.getElementById("md-heading").textContent = inp.name
      ? `Deklinationen, Temperamente & Fixsterne für ${inp.name}`
      : "Deklinationen (OOB), 4 Temperamente, Asteroiden & Fixsterne";
    document.getElementById("md-subheading").textContent =
      `Ekliptikschiefe: ±${md.true_obliquity_deg.toFixed(2)}° · ${oob.length} Out-of-Bounds · ${stars.length} Behenische Fixstern-Treffer`;

    document.getElementById("md-pills").innerHTML = [
      `${oob.length} Out-of-Bounds`,
      `${(md.parallels || []).length} Parallelen`,
      `Temperament: ${temp.dominant}`,
      `${stars.length} Fixstern-Treffer`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("md-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Out-of-Bounds (OOB)</h3><span class="pillar-badge">±${md.true_obliquity_deg.toFixed(2)}°</span></div>
        <div class="pillar-pos">${oob.length ? oob.map((o) => `${esc(o.symbol)} ${esc(o.name)} (${o.decl_deg}°)`).join(" · ") : "Alle Planeten innerhalb der Grenze"}</div>
        <p>${oob.length ? "Planeten jenseits der Sonnenbahn wirken unkonventionell, intensiv und eigenständig." : "Kein Planet überschreitet die aktuelle Sonnenwende-Grenze."}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Dominantes Temperament</h3><span class="pillar-badge">${esc(temp.dominant)}</span></div>
        <div class="pillar-pos">${esc(temp.dominant)} / ${esc(temp.secondary)}</div>
        <p>${esc((temp.breakdown?.[0]?.qualities || "") + " · " + (temp.breakdown?.[0]?.traits || ""))}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Behenische Fixsterne</h3><span class="pillar-badge">${stars.length} Treffer ≤ 1,5°</span></div>
        <div class="pillar-pos">${stars[0] ? `${esc(stars[0].star_name)} bei ${esc(stars[0].natal_name)}` : "Keine engen Konjunktionen"}</div>
        <p>${stars[0] ? esc(stars[0].archetype) : "Unten findest du alle 15 Behenischen Fixsterne zum Geburtszeitpunkt."}</p>
      </div>
    `;

    // Deklinations-Skala (-30° .. +30°)
    const maxDeg = 30.0;
    const obLeft = ((maxDeg - md.true_obliquity_deg) / (2 * maxDeg)) * 100;
    const obWidth = ((2 * md.true_obliquity_deg) / (2 * maxDeg)) * 100;
    document.getElementById("md-oob-sub").textContent =
      `Grenze der Ekliptikschiefe: ±${md.true_obliquity_deg.toFixed(2)}° (gestrichelt) · Rot = Out-of-Bounds`;

    document.getElementById("md-decl-list").innerHTML = (md.declinations || [])
      .map((d) => {
        const clamped = Math.max(-maxDeg, Math.min(maxDeg, d.decl_deg));
        const pct = ((clamped + maxDeg) / (2 * maxDeg)) * 100;
        return `
          <div class="profi-row-card" style="flex-direction:column;align-items:stretch;gap:0.2rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>${esc(d.symbol)} ${esc(d.name)} · ${d.decl_deg >= 0 ? "+" : ""}${d.decl_deg.toFixed(2)}°</strong>
              ${d.is_oob ? `<span class="profi-chip spannend">OOB +${d.oob_excess_deg.toFixed(2)}°</span>` : `<span class="profi-chip">${esc(d.hemisphere)}</span>`}
            </div>
            <div class="decl-track">
              <div class="decl-oob-band" style="left:${obLeft.toFixed(1)}%;width:${obWidth.toFixed(1)}%"></div>
              <div class="decl-center"></div>
              <div class="decl-dot ${d.is_oob ? "oob" : ""}" style="left:${pct.toFixed(1)}%"></div>
            </div>
          </div>`;
      })
      .join("");

    document.getElementById("md-parallels-list").innerHTML = (md.parallels || []).length
      ? md.parallels
          .map(
            (p) => `
            <div class="profi-row-card">
              <div><strong>${esc(p.symbol_a)} ${esc(p.planet_a)} × ${esc(p.symbol_b)} ${esc(p.planet_b)}</strong><div class="profi-row-sub">${esc(p.meaning)}</div></div>
              <span class="profi-chip ${p.type === "Parallel" ? "harmonisch" : "spannend"}">${esc(p.type)} ${p.orb.toFixed(2)}°</span>
            </div>`
          )
          .join("")
      : `<div class="muted">Keine Parallelen oder Kontraparallelen innerhalb von 1,2°.</div>`;

    // 4 Temperamente & Melothesia + Pflicht-Disclaimer
    document.getElementById("md-disclaimer").textContent = temp.disclaimer || "";
    document.getElementById("md-temp-bars").innerHTML = (temp.breakdown || [])
      .map(
        (t) => `
        <div class="profi-row-card" style="flex-direction:column;align-items:stretch;gap:0.25rem;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>${esc(t.name)} (${esc(t.element)} · ${esc(t.qualities)})</strong>
            <span class="profi-chip">${t.percent}% (${t.score} Pkt.)</span>
          </div>
          <div class="resonance-track"><div class="resonance-fill" style="width:${t.percent}%"></div></div>
          <div class="profi-row-sub">${esc(t.balance_tip)}</div>
        </div>`
      )
      .join("");

    document.getElementById("md-melothesia-list").innerHTML = (temp.melothesia_highlights || [])
      .map(
        (m) => `
        <div class="profi-row-card">
          <div><strong>${esc(m.source)}: ${esc(m.sign)}</strong><div class="profi-row-sub">${esc(m.body_area)}</div></div>
          <span class="profi-chip">${esc(m.planet)}</span>
        </div>`
      )
      .join("");

    // Asteroiden
    const astCards = (md.asteroids || [])
      .map(
        (a) => `
        <div class="profi-row-card">
          <div>
            <strong>${esc(a.symbol)} ${esc(a.name)}</strong> · ${esc(a.formatted)} ${a.is_retrograde ? '<span class="profi-chip voc">R</span>' : ""}
            <div class="profi-row-sub">${esc(a.theme)}</div>
          </div>
          <span class="profi-chip">Haus ${a.interpretation_house}</span>
        </div>`
      )
      .join("");
    const astAsp = (md.asteroid_aspects || [])
      .slice(0, 8)
      .map(
        (a) => `
        <div class="profi-row-card">
          <div><strong>${esc(a.outer_symbol)} ${esc(a.outer_name)} ${esc(a.symbol)} ${esc(a.inner_symbol)} ${esc(a.inner_name)}</strong></div>
          <span class="profi-chip ${esc(a.nature)}">${esc(a.name)} ${a.orb.toFixed(2)}°</span>
        </div>`
      )
      .join("");
    document.getElementById("md-asteroids-list").innerHTML =
      astCards + (astAsp ? `<h3 style="margin:0.65rem 0 0.35rem;font-size:0.9rem;">Asteroiden-Aspekte (Orbis ≤ 3°)</h3>${astAsp}` : "");

    // 15 Behenische Fixsterne
    const starHitsHtml = stars
      .map(
        (s) => `
        <div class="profi-row-card" style="border-color:rgba(215,182,118,0.55);background:rgba(212, 178, 114,0.07);">
          <div>
            <strong>★ ${esc(s.star_name)} ☌ ${esc(s.natal_symbol)} ${esc(s.natal_name)}</strong>
            <div class="profi-row-sub">${esc(s.archetype)} · Stein: ${esc(s.stone)} · Pflanze: ${esc(s.plant)}</div>
          </div>
          <span class="profi-chip harmonisch">${s.orb.toFixed(2)}°</span>
        </div>`
      )
      .join("");
    const allStarsHtml = (md.behenian_stars || [])
      .map(
        (s) => `
        <div class="profi-row-card">
          <div>
            <strong>${esc(s.name)}</strong> <span class="muted">· ${esc(s.formatted)}</span>
            <div class="profi-row-sub">${esc(s.constellation)} · Natur: ${esc(s.planet_nature)} · Stein: ${esc(s.stone)}</div>
          </div>
          <span class="profi-chip">${esc(s.sign)}</span>
        </div>`
      )
      .join("");
    document.getElementById("md-stars-list").innerHTML = starHitsHtml + allStarsHtml;
  }

  /* ============================================================================
   * SÄULE 2 · 1: GENE KEYS (HOLOGENETISCHES PROFIL + SVG)
   * ============================================================================ */
  function drawGeneKeysSvg(gk) {
    const svg = document.getElementById("gk-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const s = gk.spheres_by_id;

    // Koordinaten für alle 11 Sphären (Hologenetisches Profil)
    const nodes = [
      { id: "life_work", x: 300, y: 58, col: "#79a885", lbl: "Lebenswerk" },
      { id: "evolution", x: 470, y: 155, col: "#79a885", lbl: "Evolution" },
      { id: "radiance", x: 130, y: 155, col: "#79a885", lbl: "Ausstrahlung" },
      { id: "purpose", x: 300, y: 472, col: "#79a885", lbl: "Bestimmung" },
      { id: "attraction", x: 300, y: 378, col: "#c96876", lbl: "Anziehung" },
      { id: "iq", x: 418, y: 298, col: "#c96876", lbl: "IQ" },
      { id: "eq", x: 182, y: 298, col: "#c96876", lbl: "EQ" },
      { id: "sq", x: 300, y: 268, col: "#c96876", lbl: "SQ" },
      { id: "core", x: 192, y: 215, col: "#c96876", lbl: "Kern / Berufung" },
      { id: "culture", x: 408, y: 215, col: "#6b96c9", lbl: "Kultur" },
      { id: "pearl", x: 300, y: 155, col: "#d4b272", lbl: "Perle" },
    ];
    const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
    const edges = [
      ["life_work", "evolution", "#79a885"],
      ["evolution", "radiance", "#79a885"],
      ["radiance", "purpose", "#79a885"],
      ["purpose", "attraction", "#c96876"],
      ["attraction", "iq", "#c96876"],
      ["iq", "eq", "#c96876"],
      ["eq", "sq", "#c96876"],
      ["sq", "core", "#c96876"],
      ["core", "culture", "#6b96c9"],
      ["culture", "life_work", "#6b96c9"],
      ["core", "pearl", "#d4b272"],
      ["culture", "pearl", "#d4b272"],
      ["life_work", "pearl", "#d4b272"],
    ];

    edges.forEach(([a, b, col]) => {
      const na = byId[a], nb = byId[b];
      svg.appendChild(svgEl("line", { x1: na.x, y1: na.y, x2: nb.x, y2: nb.y, stroke: col, "stroke-width": 2, "stroke-opacity": 0.55 }));
    });

    nodes.forEach((n) => {
      const sp = s[n.id];
      if (!sp) return;
      const g = svgEl("g");
      const title = svgEl("title");
      title.textContent = `${sp.title} (${sp.label}): ${sp.shadow} → ${sp.gift} → ${sp.siddhi}`;
      g.appendChild(title);

      g.appendChild(svgEl("circle", { cx: n.x, cy: n.y, r: 30, fill: "#1a1713", stroke: n.col, "stroke-width": 2.4 }));
      const tNum = svgEl("text", { x: n.x, y: n.y - 2, "text-anchor": "middle", "font-size": "13.5", "font-weight": "700", fill: "#f4efe6" });
      tNum.textContent = sp.label;
      g.appendChild(tNum);

      const tGift = svgEl("text", { x: n.x, y: n.y + 13, "text-anchor": "middle", "font-size": "9", fill: n.col });
      tGift.textContent = sp.gift.slice(0, 14);
      g.appendChild(tGift);

      const tLbl = svgEl("text", { x: n.x, y: n.y + 44, "text-anchor": "middle", "font-size": "10", fill: "#cfc7b8" });
      tLbl.textContent = n.lbl;
      g.appendChild(tLbl);
      svg.appendChild(g);
    });
  }

  function renderGeneKeys(payload) {
    const gk = payload.gene_keys;
    const inp = payload.input || {};
    const pg = gk.prime_gifts || [];

    document.getElementById("gk-heading").textContent = inp.name
      ? `Gene Keys · Hologenetisches Profil für ${inp.name}`
      : "Gene Keys · Hologenetisches Profil";
    document.getElementById("gk-subheading").textContent =
      `Aktivierungs-, Venus- & Perlensequenz · ${gk.codon_rings.length} aktive Codon-Ringe`;

    document.getElementById("gk-pills").innerHTML = [
      `Lebenswerk ${pg[0]?.label || ""}`,
      `Evolution ${pg[1]?.label || ""}`,
      `Perle ${gk.spheres_by_id.pearl?.label || ""}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("gk-hero-grid").innerHTML = pg
      .slice(0, 3)
      .map(
        (s) => `
        <div class="pillar-card">
          <div class="pillar-top"><h3>${esc(s.title)}</h3><span class="pillar-badge">${esc(s.label)}</span></div>
          <div class="pillar-pos">${esc(s.gift)} <small style="color:var(--text-faint)">(${esc(s.siddhi)})</small></div>
          <div class="gk-spectrum"><span class="gk-pill-shadow">${esc(s.shadow)}</span> → <span class="gk-pill-gift">${esc(s.gift)}</span> → <span class="gk-pill-siddhi">${esc(s.siddhi)}</span></div>
          <p>${esc(s.summary)}</p>
        </div>`
      )
      .join("");

    drawGeneKeysSvg(gk);

    const seqOrder = ["activation", "venus", "pearl"];
    document.getElementById("gk-sequences-wrap").innerHTML = seqOrder
      .map((k) => {
        const seq = gk.sequences[k];
        const rows = seq.spheres
          .map(
            (sp) => `
            <div class="profi-row-card" style="border-left:3px solid ${esc(seq.color)};">
              <div>
                <strong>${esc(sp.title)} · Schlüssel ${esc(sp.label)}</strong> <span class="muted">(${esc(sp.source)})</span>
                <div class="gk-spectrum"><span class="gk-pill-shadow">${esc(sp.shadow)}</span> → <span class="gk-pill-gift">${esc(sp.gift)}</span> → <span class="gk-pill-siddhi">${esc(sp.siddhi)}</span></div>
                <div class="profi-row-sub">Linie ${sp.line} (${esc(sp.line_theme)}): ${esc(sp.line_focus)} · ${esc(sp.codon_ring)}</div>
              </div>
              <span class="profi-chip">${esc(sp.label)}</span>
            </div>`
          )
          .join("");
        return `<h3 style="margin:0.6rem 0 0.35rem;font-size:0.95rem;color:${esc(seq.color)};">${esc(seq.title)}</h3>${rows}`;
      })
      .join("");
  }

  /* ============================================================================
   * SÄULE 2 · 2: DESTINY MATRIX (OKTAGRAMM SVG + ECHTE RIDER-WAITE-KARTEN)
   * ============================================================================ */
  function drawDestinyMatrixSvg(dm) {
    const svg = document.getElementById("dm-octagram-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const n = dm.nodes;
    const cx = 280, cy = 280, R = 205;
    const d = R * Math.SQRT1_2;

    // Persönliches Quadrat (Spitzen A, B, C, D)
    svg.appendChild(svgEl("polygon", {
      points: `${cx - R},${cy} ${cx},${cy - R} ${cx + R},${cy} ${cx},${cy + R}`,
      fill: "rgba(212, 178, 114,0.05)", stroke: "#d4b272", "stroke-width": 1.8,
    }));
    // Ahnen-Quadrat (Ecken F, G, H, I)
    svg.appendChild(svgEl("polygon", {
      points: `${cx - d},${cy - d} ${cx + d},${cy - d} ${cx + d},${cy + d} ${cx - d},${cy + d}`,
      fill: "rgba(111,168,220,0.04)", stroke: "rgba(111,168,220,0.55)", "stroke-width": 1.4,
    }));
    // Achsen + Geld/Liebes-Linie
    svg.appendChild(svgEl("line", { x1: cx - R, y1: cy, x2: cx + R, y2: cy, stroke: "rgba(212, 178, 114,0.35)", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("line", { x1: cx, y1: cy - R, x2: cx, y2: cy + R, stroke: "rgba(212, 178, 114,0.35)", "stroke-width": 1.1 }));
    svg.appendChild(svgEl("line", { x1: cx - d, y1: cy - d, x2: cx + d, y2: cy + d, stroke: "rgba(111,168,220,0.28)", "stroke-width": 1, "stroke-dasharray": "4 3" }));
    svg.appendChild(svgEl("line", { x1: cx + d, y1: cy - d, x2: cx - d, y2: cy + d, stroke: "rgba(111,168,220,0.28)", "stroke-width": 1, "stroke-dasharray": "4 3" }));
    svg.appendChild(svgEl("line", { x1: cx + 100, y1: cy, x2: cx, y2: cy + 100, stroke: "#82d4a5", "stroke-width": 1.5, "stroke-dasharray": "3 3" }));

    const drawNode = (x, y, val, r, stroke, fill = "#1a1713", sub = "") => {
      svg.appendChild(svgEl("circle", { cx: x, cy: y, r, fill, stroke, "stroke-width": 2 }));
      const t = svgEl("text", { x, y: y + 4.5, "text-anchor": "middle", "font-size": r >= 22 ? "14" : "11.5", "font-weight": "700", fill: "#f4efe6" });
      t.textContent = String(val);
      svg.appendChild(t);
      if (sub) {
        const tl = svgEl("text", { x, y: y + r + 13, "text-anchor": "middle", "font-size": "9.5", fill: "#cfc7b8" });
        tl.textContent = sub;
        svg.appendChild(tl);
      }
    };

    // Hauptknoten
    drawNode(cx - R, cy, n.A, 23, "#c98b2e", "#1c1710", "A · Porträt");
    drawNode(cx, cy - R, n.B, 23, "#7a5ec7", "#161321", "B · Talent");
    drawNode(cx + R, cy, n.C, 23, "#c4473b", "#1e1212", "C · Materie");
    drawNode(cx, cy + R, n.D, 23, "#c4473b", "#1e1212", "D · Karma");
    drawNode(cx, cy, n.E, 26, "#e8cc92", "#221d12", "E · Seele");

    // Ahnen-Ecken
    drawNode(cx - d, cy - d, n.F, 18, "#6fa8dc");
    drawNode(cx + d, cy - d, n.G, 18, "#6fa8dc");
    drawNode(cx + d, cy + d, n.H, 18, "#6fa8dc");
    drawNode(cx - d, cy + d, n.I, 18, "#6fa8dc");

    // Innere Punkte + Geld-/Liebeskanal
    drawNode(cx - 102, cy, n.a1, 14, "#79a885");
    drawNode(cx, cy - 102, n.b1, 14, "#79a885");
    drawNode(cx + 102, cy, n.c1, 15, "#82d4a5");
    drawNode(cx, cy + 102, n.d1, 15, "#e29188");
    drawNode(cx, cy + 154, n.d2, 13, "#e29188");
    drawNode(cx + 51, cy + 51, n.m, 14, "#e8cc92");
    drawNode(cx + 77, cy + 26, n.money_mid, 13, "#82d4a5", "#121d17", "$");
    drawNode(cx + 26, cy + 77, n.love_mid, 13, "#e29188", "#211216", "♥");
  }

  function renderDestinyMatrix(payload) {
    const dm = payload.destiny_matrix;
    const inp = payload.input || {};
    const tail = dm.karmic_tail;
    const purp = dm.purposes;

    document.getElementById("dm-heading").textContent = inp.name
      ? `Destiny Matrix für ${inp.name}`
      : "Destiny Matrix (22 Große Arkana)";
    document.getElementById("dm-subheading").textContent =
      `Geburtsdatum ${dm.date_iso} · Seelenkern (E): Arkana ${dm.nodes.E} · Karmaschwanz: ${tail.code}`;

    document.getElementById("dm-pills").innerHTML = [
      `Seele (E): ${dm.nodes.E}`,
      `Karmaschwanz: ${tail.code}`,
      `Geld: ${dm.money_channel.sequence.join("-")}`,
      `Liebe: ${dm.love_channel.sequence.join("-")}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    // Echte Rider-Waite-Smith Arkana-Kartenleiste
    document.getElementById("dm-cards-strip").innerHTML = (dm.key_cards || [])
      .map(
        (c, idx) => `
        <div class="real-card-tile ${idx === 2 ? "featured" : ""}">
          <span class="real-card-role">${esc(c.role)}</span>
          <img class="arcana-card-img" src="${esc(c.image_url)}" alt="${esc(c.name)}" loading="lazy" />
          <strong>${c.number} · ${esc(c.name)}</strong>
          <div class="profi-row-sub">${esc(c.plus)}</div>
        </div>`
      )
      .join("");

    drawDestinyMatrixSvg(dm);

    const miniArcanaRow = (title, seq, desc, cards) => `
      <div class="profi-row-card" style="flex-direction:column;align-items:stretch;gap:0.45rem;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong>${esc(title)}</strong>
          <span class="profi-chip">${esc(seq)}</span>
        </div>
        <div class="profi-row-sub">${esc(desc)}</div>
        <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.2rem;">
          ${cards
            .map(
              (c) => `
              <div style="display:flex;align-items:center;gap:0.42rem;padding:0.25rem 0.5rem;border:1px solid var(--border-soft);border-radius:6px;">
                <img class="arcana-card-mini" src="${esc(c.image_url)}" alt="${esc(c.name)}" loading="lazy" />
                <div><strong style="font-size:0.8rem;">${c.number} · ${esc(c.name)}</strong></div>
              </div>`
            )
            .join("")}
        </div>
      </div>`;

    document.getElementById("dm-channels-wrap").innerHTML =
      miniArcanaRow(`Karmaschwanz: ${tail.name}`, tail.code, tail.theme, tail.cards) +
      miniArcanaRow("Geld- & Berufungslinie ($)", dm.money_channel.sequence.join(" – "), dm.money_channel.cards[1].money, dm.money_channel.cards) +
      miniArcanaRow("Liebes- & Beziehungslinie (♥)", dm.love_channel.sequence.join(" – "), dm.love_channel.cards[1].love, dm.love_channel.cards) +
      `
      <div class="profi-row-card">
        <div><strong>Persönliche Bestimmung (${esc(purp.personal.age_span)})</strong><div class="profi-row-sub">Himmel ${purp.personal.sky} + Erde ${purp.personal.earth} → ${esc(purp.personal.arcana.name)}</div></div>
        <span class="profi-chip">${purp.personal.result}</span>
      </div>
      <div class="profi-row-card">
        <div><strong>Soziale Bestimmung (${esc(purp.social.age_span)})</strong><div class="profi-row-sub">Männlich ${purp.social.male} + Weiblich ${purp.social.female} → ${esc(purp.social.arcana.name)}</div></div>
        <span class="profi-chip">${purp.social.result}</span>
      </div>
      <div class="profi-row-card">
        <div><strong>Spirituelle Gesamtbestimmung (${esc(purp.spiritual.age_span)})</strong><div class="profi-row-sub">${esc(purp.spiritual.arcana.name)} — ${esc(purp.spiritual.arcana.plus)}</div></div>
        <span class="profi-chip harmonisch">${purp.spiritual.result}</span>
      </div>`;

    document.getElementById("dm-chakras-body").innerHTML = (dm.chakras || [])
      .map(
        (ch) => `
        <tr>
          <td><strong>${esc(ch.name)}</strong></td>
          <td class="muted">${esc(ch.theme)}</td>
          <td>${ch.physics}</td>
          <td>${ch.energy}</td>
          <td><span class="profi-chip">${ch.emotion} · ${esc(ch.emotion_arcana)}</span></td>
        </tr>`
      )
      .join("");
  }

  /* ============================================================================
   * SÄULE 2 · 3: NUMEROLOGIE (PYTHAGORÄISCH, CHALDÄISCH & GEMATRIA)
   * ============================================================================ */
  function renderNumerology(payload) {
    const nu = payload.numerology;
    const lp = nu.life_path;
    const bd = nu.birthday_number;
    const py = nu.personal_year;
    const na = nu.name_analysis;

    document.getElementById("nu-heading").textContent = na
      ? `Numerologie für ${na.raw_name}`
      : "Numerologie (Pythagoräisch, Chaldäisch & Gematria)";
    document.getElementById("nu-subheading").textContent =
      `Geburtsdatum ${nu.date_iso} · Lebenszahl ${lp.value} · Persönliches Jahr ${py.year}: ${py.number}`;

    document.getElementById("nu-pills").innerHTML = [
      `Lebenszahl ${lp.value}${lp.is_master ? " (Meisterzahl)" : ""}`,
      `Persönliches Jahr ${py.year}: ${py.number}`,
      na ? `Ausdruck ${na.expression.value}` : "Name optional",
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("nu-hero-grid").innerHTML = `
      <div class="pillar-card">
        <div class="pillar-top"><h3>Lebenszahl</h3><span class="pillar-badge">${lp.value}</span></div>
        <div class="pillar-pos">${esc(lp.title)}</div>
        <p>${esc(lp.description)} <br/><small class="muted">${esc(lp.components)} (${esc(lp.chain)})</small></p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Geburtstagszahl</h3><span class="pillar-badge">${bd.value}</span></div>
        <div class="pillar-pos">${esc(bd.title)}</div>
        <p>${esc(bd.keywords)} — besondere natürliche Gabe deines Geburtstags.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Persönliches Jahr ${py.year}</h3><span class="pillar-badge">${py.number}</span></div>
        <div class="pillar-pos">Jahreszyklus ${py.number}</div>
        <p>${esc(py.theme)}</p>
      </div>
    `;

    if (na) {
      const cardRow = (lbl, obj) => obj ? `
        <div class="profi-row-card">
          <div>
            <strong>${esc(lbl)}: ${obj.value} · ${esc(obj.title)}</strong>
            <div class="profi-row-sub">${esc(obj.description)} (${esc(obj.chain)})</div>
            ${obj.karmic_debt_info ? `<div class="profi-row-sub" style="color:var(--accent-bright);">⚠ ${esc(obj.karmic_debt_info.name)}: ${esc(obj.karmic_debt_info.theme)}</div>` : ""}
          </div>
          <span class="profi-chip ${obj.is_master ? "harmonisch" : ""}">${obj.value}</span>
        </div>` : "";
      document.getElementById("nu-name-wrap").innerHTML =
        `<div class="profi-row-sub" style="margin-bottom:0.3rem;">Normalisiert (${na.umlaut_mode === "expand" ? "Standard AE/OE/UE/SS" : "Einfach A/O/U/S"}): <strong>${esc(na.normalized_name)}</strong></div>` +
        cardRow("Ausdrucks- / Schicksalszahl (Pythagoräisch)", na.expression) +
        cardRow("Herzenswunsch / Seelenzahl (Vokale)", na.soul_urge) +
        cardRow("Persönlichkeitszahl (Konsonanten)", na.personality) +
        cardRow("Reifezahl (Lebenszahl + Ausdruck)", na.maturity) +
        `
        <div class="profi-row-card">
          <div>
            <strong>Chaldäische Namenszahl: ${na.chaldean.compound} → ${na.chaldean.reduced}</strong>
            <div class="profi-row-sub">${esc(na.chaldean.compound_meaning)} (${esc(na.chaldean.chain)})</div>
          </div>
          <span class="profi-chip">${na.chaldean.compound}/${na.chaldean.reduced}</span>
        </div>
        <div class="profi-row-card">
          <div>
            <strong>Gematria-Brücke (${na.gematria.letter_count} Buchstaben)</strong>
            <div class="profi-row-sub">Ordinal-Summe: ${na.gematria.ordinal_sum} · Mispar-Gadol-Summe: ${na.gematria.mispar_gadol_sum} (Reduktion ${na.gematria.mispar_reduced})</div>
          </div>
          <span class="profi-chip">${na.gematria.mispar_gadol_sum}</span>
        </div>`;
    } else {
      document.getElementById("nu-name-wrap").innerHTML =
        `<div class="profi-row-card"><div><strong>Noch kein Name eingetragen</strong><div class="profi-row-sub">Trage oben im Feld „Name“ deinen vollständigen Geburtsnamen ein und klicke auf „Berechnen“, um Ausdruckszahl, Seelenzahl, Persönlichkeit, Chaldäische Verbundzahl &amp; Gematria freizuschalten.</div></div></div>`;
    }

    document.getElementById("nu-matrix-grid").innerHTML = (nu.birth_matrix || [])
      .map(
        (cell) => `
        <div class="num-matrix-cell ${cell.count > 0 ? "filled" : ""}">
          <div class="num-matrix-val">${esc(cell.display)}</div>
          <div class="num-matrix-lbl">Ziffer ${cell.digit} (${cell.count}×)</div>
        </div>`
      )
      .join("");

    document.getElementById("nu-pinnacles-list").innerHTML = (nu.pinnacles || [])
      .map(
        (p) => `
        <div class="profi-row-card">
          <div>
            <strong>Gipfel ${p.index} (${esc(p.age_span)}): ${p.pinnacle_number} · ${esc(p.pinnacle_title)}</strong>
            <div class="profi-row-sub">${esc(p.pinnacle_keywords)} · Herausforderung: ${p.challenge_number}</div>
          </div>
          <span class="profi-chip">${p.pinnacle_number} / H${p.challenge_number}</span>
        </div>`
      )
      .join("");
  }

  /* ============================================================================
   * SÄULE 2 · 4: CARDS OF DESTINY (ECHTE VEKTOR-SPIELKARTEN + 52-TAGE-ZYKLUS)
   * ============================================================================ */
  function renderCardsOfDestiny(payload) {
    const cd = payload.cards_of_destiny;
    const inp = payload.input || {};
    const bc = cd.birth_card;

    document.getElementById("cd-heading").textContent = inp.name
      ? `Cards of Destiny für ${inp.name}: ${bc.name} (${bc.code})`
      : `Cards of Destiny · ${bc.name} (${bc.code})`;
    document.getElementById("cd-subheading").textContent =
      `Geburtsdatum ${cd.date_iso} · ${cd.zodiac_sign} (Herrscher ${cd.zodiac_ruler}) · ${cd.card_status}`;

    document.getElementById("cd-pills").innerHTML = [
      `Geburtskarte: ${bc.code}`,
      `PRC: ${cd.planetary_ruling_card.code}`,
      cd.card_status,
      `Zieljahr ${cd.target_year}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    const heroCards = [
      { role: "Geburtskarte", card: bc, featured: true },
      { role: `Planeten-Herrscher (${cd.zodiac_ruler})`, card: cd.planetary_ruling_card },
      { role: "1. Karma-Karte", card: cd.first_karma_card },
      { role: "2. Karma-Karte", card: cd.second_karma_card },
      { role: `Langfrist-Karte ${cd.target_year}`, card: cd.long_range_card },
    ];
    document.getElementById("cd-key-cards").innerHTML = heroCards
      .map(
        (h) => `
        <div class="real-card-tile ${h.featured ? "featured" : ""}">
          <span class="real-card-role">${esc(h.role)}</span>
          <img class="playing-card-img" src="${esc(h.card.image_url)}" alt="${esc(h.card.name)}" loading="lazy" />
          <strong>${esc(h.card.code)} · ${esc(h.card.name)}</strong>
          <div class="profi-row-sub">${esc(h.card.title)}</div>
        </div>`
      )
      .join("");

    document.getElementById("cd-yearly-heading").textContent =
      `Jahres-Spread ${cd.target_year} (Alter ${cd.age_in_target_year} · 7 × 52-Tage-Perioden)`;

    document.getElementById("cd-periods-list").innerHTML = (cd.yearly_periods || [])
      .map(
        (p) => `
        <div class="card-row-rich ${p.is_active_today ? "active-today" : ""}">
          <img class="playing-card-mini" src="${esc(p.card.image_url)}" alt="${esc(p.card.name)}" loading="lazy" />
          <div style="flex:1">
            <strong>${esc(p.symbol)} ${esc(p.name)} · ${esc(p.card.code)} ${esc(p.card.name)}</strong>
            ${p.is_active_today ? ' <span class="profi-chip harmonisch">Heute aktiv</span>' : ""}
            <div class="profi-row-sub">${esc(p.start_date)} – ${esc(p.end_date)} · ${esc(p.card.title)}</div>
            <div class="profi-row-sub">${esc(p.theme)}</div>
          </div>
        </div>`
      )
      .join("");

    document.getElementById("cd-lifepath-list").innerHTML = (cd.life_path || [])
      .map(
        (lp) => `
        <div class="card-row-rich">
          <img class="playing-card-mini" src="${esc(lp.card.image_url)}" alt="${esc(lp.card.name)}" loading="lazy" />
          <div style="flex:1">
            <strong>${esc(lp.symbol)} ${esc(lp.name.replace("-Periode", ""))}: ${esc(lp.card.code)} · ${esc(lp.card.name)}</strong>
            <div class="profi-row-sub">${esc(lp.card.title)} — ${esc(lp.card.traits)}</div>
          </div>
        </div>`
      )
      .join("");
  }

  /* ============================================================================
   * SÄULE 2 · 5: SHEM HAMEPHORASH – DIE 72 ENGEL DER KABBALA (+ 72-RAD SVG)
   * ============================================================================ */
  function drawShemWheelSvg(sh) {
    const svg = document.getElementById("sh-wheel-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const cx = 280, cy = 280;
    const rOuter = 232, rMid = 178, rInner = 112;

    const gNum = sh.guardian_angel.number;
    const hNum = sh.heart_angel.number;
    const iNum = sh.intellect_angel ? sh.intellect_angel.number : -1;

    svg.appendChild(svgEl("circle", { cx, cy, r: rOuter + 12, fill: "#14110e", stroke: "#5c4d32", "stroke-width": 1.4 }));

    // 72 Segmente à 5°
    for (let k = 1; k <= 72; k++) {
      const a1 = ((k - 1) * 5 - 90) * (Math.PI / 180);
      const a2 = (k * 5 - 90) * (Math.PI / 180);
      const x1 = cx + rMid * Math.cos(a1), y1 = cy + rMid * Math.sin(a1);
      const x2 = cx + rOuter * Math.cos(a1), y2 = cy + rOuter * Math.sin(a1);
      const x3 = cx + rOuter * Math.cos(a2), y3 = cy + rOuter * Math.sin(a2);
      const x4 = cx + rMid * Math.cos(a2), y4 = cy + rMid * Math.sin(a2);

      let fill = k % 2 === 0 ? "rgba(212, 178, 114,0.06)" : "rgba(255,255,255,0.02)";
      let stroke = "rgba(212, 178, 114,0.22)";
      if (k === gNum) { fill = "rgba(232, 204, 146,0.55)"; stroke = "#e8cc92"; }
      else if (k === hNum) { fill = "rgba(111,211,196,0.48)"; stroke = "#6fd3c4"; }
      else if (k === iNum) { fill = "rgba(167,139,250,0.48)"; stroke = "#a78bfa"; }

      const path = svgEl("path", {
        d: `M${x1.toFixed(1)},${y1.toFixed(1)} L${x2.toFixed(1)},${y2.toFixed(1)} A${rOuter},${rOuter} 0 0,1 ${x3.toFixed(1)},${y3.toFixed(1)} L${x4.toFixed(1)},${y4.toFixed(1)} A${rMid},${rMid} 0 0,0 ${x1.toFixed(1)},${y1.toFixed(1)} Z`,
        fill, stroke, "stroke-width": 0.8,
      });
      const t = svgEl("title");
      t.textContent = `Engel #${k} (${(k - 1) * 5}°–${k * 5}°)`;
      path.appendChild(t);
      svg.appendChild(path);
    }

    // 9 Engelchöre (je 40°)
    (sh.choirs || []).forEach((ch, idx) => {
      const aMid = (idx * 40 + 20 - 90) * (Math.PI / 180);
      const aLine = (idx * 40 - 90) * (Math.PI / 180);
      svg.appendChild(svgEl("line", {
        x1: cx + rInner * Math.cos(aLine), y1: cy + rInner * Math.sin(aLine),
        x2: cx + rOuter * Math.cos(aLine), y2: cy + rOuter * Math.sin(aLine),
        stroke: "rgba(212, 178, 114,0.5)", "stroke-width": 1.1,
      }));
      const lx = cx + ((rInner + rMid) / 2) * Math.cos(aMid);
      const ly = cy + ((rInner + rMid) / 2) * Math.sin(aMid);
      const lbl = svgEl("text", { x: lx, y: ly + 3, "text-anchor": "middle", "font-size": "9.5", fill: "#cfc7b8" });
      lbl.textContent = ch.name.split(" ")[0];
      svg.appendChild(lbl);
    });

    // Zentrum mit Triagramm des Schutzengels
    svg.appendChild(svgEl("circle", { cx, cy, r: rInner, fill: "#14131a", stroke: "#d4b272", "stroke-width": 1.4 }));
    const tHeb = svgEl("text", { x: cx, y: cy - 8, "text-anchor": "middle", "font-size": "30", fill: "#e8cc92", "font-weight": "700" });
    tHeb.textContent = sh.guardian_angel.hebrew;
    svg.appendChild(tHeb);
    const tNam = svgEl("text", { x: cx, y: cy + 18, "text-anchor": "middle", "font-size": "13.5", fill: "#f4efe6", "font-weight": "600" });
    tNam.textContent = `#${gNum} ${sh.guardian_angel.name}`;
    svg.appendChild(tNam);
    const tSub = svgEl("text", { x: cx, y: cy + 36, "text-anchor": "middle", "font-size": "10", fill: "#a89f91" });
    tSub.textContent = sh.guardian_angel.choir_name;
    svg.appendChild(tSub);
  }

  function renderShemAngels(payload) {
    const sh = payload.shem_angels;
    const inp = payload.input || {};
    const g = sh.guardian_angel;
    const h = sh.heart_angel;
    const i = sh.intellect_angel;

    document.getElementById("sh-heading").textContent = inp.name
      ? `72 Engel der Kabbala für ${inp.name}`
      : "Shem HaMephorash · Die 72 Engel der Kabbala";
    document.getElementById("sh-subheading").textContent =
      `Sonnenlänge ${sh.sun_formatted} (${sh.sun_longitude}°) · Schutzengel #${g.number} ${g.name}`;

    document.getElementById("sh-pills").innerHTML = [
      `Schutz: #${g.number} ${g.name}`,
      `Herz: #${h.number} ${h.name}`,
      i ? `Geist: #${i.number} ${i.name}` : "Geist: Uhrzeit optional",
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    const angelCard = (role, badge, a, extra) => a ? `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(role)}</h3><span class="pillar-badge">${esc(badge)}</span></div>
        <div class="pillar-pos">#${a.number} ${esc(a.name)} · <span class="hebrew-trigram">${esc(a.hebrew)}</span></div>
        <p><strong>${esc(a.choir_name)}</strong> (${esc(a.sephira)} · ${esc(a.archangel)})<br/>${esc(a.quality)}<br/><small class="muted">${esc(extra)}</small></p>
      </div>` : `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${esc(role)}</h3><span class="pillar-badge">Optional</span></div>
        <div class="pillar-pos">Uhrzeit erforderlich</div>
        <p>Gib oben deine Geburtsuhrzeit ein, um auch deinen Geistesengel im exakten 20-Minuten-Zeitfenster zu berechnen.</p>
      </div>`;

    document.getElementById("sh-hero-grid").innerHTML =
      angelCard("Schutzengel (Körper)", g.degree_range, g, `${g.psalm} · Ausgleich: ${g.balance}`) +
      angelCard("Herzensengel (Emotion)", h.is_regent_day ? "Regententag" : "72-Tage-Zyklus", h, `${h.psalm} · Ausgleich: ${h.balance}`) +
      angelCard("Geistesengel (Intellekt)", i ? i.time_window : "20-Min-Fenster", i, i ? `${i.psalm} · Ausgleich: ${i.balance}` : "");

    drawShemWheelSvg(sh);

    document.getElementById("sh-details-list").innerHTML = (sh.choirs || [])
      .map(
        (ch) => `
        <div class="profi-row-card" style="${ch.name === g.choir_name ? "border-color:rgba(215,182,118,0.65);background:rgba(212, 178, 114,0.08);" : ""}">
          <div>
            <strong>Chor ${ch.index}: ${esc(ch.name)}</strong> <span class="muted">(${esc(ch.sephira)} · Erzengel ${esc(ch.archangel)})</span>
            <div class="profi-row-sub">${esc(ch.theme)}</div>
          </div>
          <span class="profi-chip">Engel ${(ch.index - 1) * 8 + 1}–${ch.index * 8}</span>
        </div>`
      )
      .join("");
  }

  /* ============================================================================
   * SÄULE 2 · 6: DREAMSPELL / 13-MONDE-SYNCHRONOMETER (+ 5ER-ORAKEL SVG)
   * ============================================================================ */
  function drawDreamspellOracleSvg(dr) {
    const svg = document.getElementById("dr-oracle-svg");
    if (!svg) return;
    svg.innerHTML = "";
    const o = dr.oracle;
    const cx = 270, cy = 230;

    // Verbindungslinien des 5er-Kreuzes
    svg.appendChild(svgEl("line", { x1: cx, y1: 68, x2: cx, y2: 392, stroke: "rgba(212, 178, 114,0.45)", "stroke-width": 2 }));
    svg.appendChild(svgEl("line", { x1: 95, y1: cy, x2: 445, y2: cy, stroke: "rgba(212, 178, 114,0.45)", "stroke-width": 2 }));

    const boxes = [
      { role: "Führung (Oben)", k: o.guide, x: cx, y: 74 },
      { role: "Antipode (Links)", k: o.antipode, x: 102, y: cy },
      { role: "Ziel-Kin (Mitte)", k: o.destiny, x: cx, y: cy, center: true },
      { role: "Analog (Rechts)", k: o.analog, x: 438, y: cy },
      { role: "Okkult (Unten)", k: o.occult, x: cx, y: 386 },
    ];

    boxes.forEach((b) => {
      const w = b.center ? 148 : 134;
      const h = b.center ? 104 : 92;
      svg.appendChild(svgEl("rect", {
        x: b.x - w / 2, y: b.y - h / 2, width: w, height: h, rx: 12,
        fill: "#13131a", stroke: b.k.color_hex, "stroke-width": b.center ? 3 : 2,
      }));
      const tRole = svgEl("text", { x: b.x, y: b.y - 24, "text-anchor": "middle", "font-size": "9.5", fill: "#b5aca0" });
      tRole.textContent = b.role;
      svg.appendChild(tRole);

      const tKin = svgEl("text", { x: b.x, y: b.y - 4, "text-anchor": "middle", "font-size": "13", "font-weight": "700", fill: b.k.color_hex });
      tKin.textContent = `Kin ${b.k.kin} · Ton ${b.k.tone_number}`;
      svg.appendChild(tKin);

      const tSeal = svgEl("text", { x: b.x, y: b.y + 15, "text-anchor": "middle", "font-size": "11.5", "font-weight": "600", fill: "#f4efe6" });
      tSeal.textContent = b.k.seal_name;
      svg.appendChild(tSeal);

      const tPow = svgEl("text", { x: b.x, y: b.y + 32, "text-anchor": "middle", "font-size": "9.5", fill: "#cfc7b8" });
      tPow.textContent = `${b.k.seal_power} · ${b.k.tone_name}`;
      svg.appendChild(tPow);
    });
  }

  function renderDreamspell(payload) {
    const dr = payload.dreamspell;
    const inp = payload.input || {};
    const sig = dr.signature;
    const ora = dr.oracle;

    document.getElementById("dr-heading").textContent = inp.name
      ? `Dreamspell für ${inp.name}: ${sig.full_title}`
      : `Dreamspell · ${sig.full_title}`;
    document.getElementById("dr-subheading").textContent =
      `${dr.date_iso} · ${dr.moon_date.label} · Plasma: ${dr.moon_date.plasma}`;

    document.getElementById("dr-pills").innerHTML = [
      `Kin ${sig.kin}`,
      `Welle #${dr.wavespell.number}: ${dr.wavespell.leader_seal}`,
      dr.is_gap_portal ? "★ GAP-Portaltag" : "Standard-Kin",
      dr.is_hunab_ku ? "0.0 Hunab Ku" : dr.is_day_out_of_time ? "Tag außerhalb der Zeit" : sig.family,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("dr-hero-grid").innerHTML = `
      <div class="pillar-card" style="border-top:3px solid ${esc(sig.color_hex)};">
        <div class="pillar-top"><h3>Galaktische Signatur</h3><span class="pillar-badge">Kin ${sig.kin}</span></div>
        <div class="pillar-pos">${esc(sig.seal_name)} · Ton ${sig.tone_number} (${esc(sig.tone_name)})</div>
        <p>Kraft: <strong>${esc(sig.seal_power)}</strong> · Aktion: ${esc(sig.seal_action)} · Essenz: ${esc(sig.seal_essence)} (${esc(sig.maya_name)})</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>Welle &amp; Schloss</h3><span class="pillar-badge">Welle #${dr.wavespell.number}</span></div>
        <div class="pillar-pos">${esc(dr.wavespell.leader_seal)} (${esc(dr.wavespell.leader_power)})</div>
        <p>${esc(dr.castle.name)} — ${esc(dr.castle.theme)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top"><h3>13-Monde-Synchronometer</h3><span class="pillar-badge">${esc(dr.moon_date.plasma.split(" ")[0])}</span></div>
        <div class="pillar-pos">${esc(dr.moon_date.label)}</div>
        <p>Jahresträger: <strong>${esc(dr.year_bearer.full_title)}</strong> · ${esc(sig.family)} (${esc(sig.direction)})</p>
      </div>
    `;

    drawDreamspellOracleSvg(dr);

    const oracleRows = [
      ["Führung (Oben)", "Weist die Richtung & das höchste Potenzial", ora.guide],
      ["Analog (Rechts)", "Natürliche Unterstützung & harmonischer Gefährte", ora.analog],
      ["Antipode (Links)", "Herausforderung, Stärkung & Spiegelkraft", ora.antipode],
      ["Okkult (Unten)", "Verborgene Gabe & unerwarteter Durchbruch", ora.occult],
    ];
    document.getElementById("dr-details-list").innerHTML = oracleRows
      .map(
        ([role, desc, k]) => `
        <div class="profi-row-card" style="border-left:3px solid ${esc(k.color_hex)};">
          <div>
            <strong>${esc(role)}: ${esc(k.full_title)}</strong>
            <div class="profi-row-sub">${esc(desc)} · Kraft: ${esc(k.seal_power)} (${esc(k.seal_essence)})</div>
          </div>
          <span class="profi-chip">Kin ${k.kin}</span>
        </div>`
      )
      .join("");
  }

  return {
    renderAspectTableRows,
    renderPatternCards,
    renderTraditional,
    renderPsychological,
    renderKarmic,
    renderHuber,
    renderHorary,
    renderUranian,
    renderMundane,
    renderChineseAstro,
    renderMaya,
    renderCeltic,
    renderEgyptian,
    renderVedic,
    renderTibetan,
    renderZiWei,
    renderNineStarKi,
    renderAztec,
    renderMahabote,
    renderPawukon,
    renderKabbalah,
    renderPersianArabic,
    renderEthiopian,
    renderMalagasy,
    renderWestAfrican,
    renderMaori,
    renderKoreanTojeong,
    renderThaiThaksa,
    renderJavaneseWeton,
    renderIncaAnden,
    renderAustralianEmu,
    renderNativeWheel,
    renderBabylonian,
    renderZoroastrian,
    renderNordicRunes,
    renderSlavicWheel,
    renderHumanDesign,
    renderBaZi,
    renderFengShui,
    renderTransits,
    renderProgressions,
    renderSynastry,
    renderAstrocartography,
    renderElectional,
    renderDraconicHelio,
    renderHarmonicsSabian,
    renderMedicalDeclinations,
    renderGeneKeys,
    renderDestinyMatrix,
    renderNumerology,
    renderCardsOfDestiny,
    renderShemAngels,
    renderDreamspell,
  };
})();
