"use strict";

const ZODIAC_RING = [
  { name: "Widder", symbol: "♈\uFE0E", color: "#f07b6b" },
  { name: "Stier", symbol: "♉\uFE0E", color: "#7cc47f" },
  { name: "Zwillinge", symbol: "♊\uFE0E", color: "#f0c96b" },
  { name: "Krebs", symbol: "♋\uFE0E", color: "#68b5e8" },
  { name: "Löwe", symbol: "♌\uFE0E", color: "#f07b6b" },
  { name: "Jungfrau", symbol: "♍\uFE0E", color: "#7cc47f" },
  { name: "Waage", symbol: "♎\uFE0E", color: "#f0c96b" },
  { name: "Skorpion", symbol: "♏\uFE0E", color: "#68b5e8" },
  { name: "Schütze", symbol: "♐\uFE0E", color: "#f07b6b" },
  { name: "Steinbock", symbol: "♑\uFE0E", color: "#7cc47f" },
  { name: "Wassermann", symbol: "♒\uFE0E", color: "#f0c96b" },
  { name: "Fische", symbol: "♓\uFE0E", color: "#68b5e8" },
];

const ELEMENT_COLORS = {
  Feuer: "#f07b6b",
  Erde: "#7cc47f",
  Luft: "#f0c96b",
  Wasser: "#68b5e8",
};

const SVG_NS = "http://www.w3.org/2000/svg";

const form = document.getElementById("chart-form");
const searchInput = document.getElementById("location-search");
const searchResults = document.getElementById("location-results");
const searchSpinner = document.getElementById("search-spinner");
const latInput = document.getElementById("lat-input");
const lonInput = document.getElementById("lon-input");
const tzInput = document.getElementById("tz-input");
const errorBox = document.getElementById("form-error");
const submitBtn = document.getElementById("submit-btn");
const reinterpretBtn = document.getElementById("reinterpret-btn");
const emptyState = document.getElementById("empty-state");
const resultsColumn = document.getElementById("results-column");

let searchTimer = null;
let lastCalculatedData = null;

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderMarkdownSafe(mdText) {
  const lines = String(mdText || "").split(/\r?\n/);
  const out = [];
  let inList = false;
  let inCard = false;

  const formatInline = (str) =>
    escapeHtml(str).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

  const closeList = () => {
    if (inList) {
      out.push("</ul>");
      inList = false;
    }
  };

  const closeCard = () => {
    closeList();
    if (inCard) {
      out.push("</div>");
      inCard = false;
    }
  };

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) {
      closeList();
      continue;
    }
    if (line.startsWith("### ") || line.startsWith("## ")) {
      closeCard();
      const heading = line.startsWith("### ") ? line.slice(4) : line.slice(3);
      out.push('<div class="ai-section-card">');
      inCard = true;
      out.push(`<h3>${formatInline(heading)}</h3>`);
    } else if (line.startsWith("- ") || line.startsWith("* ")) {
      if (!inCard) {
        out.push('<div class="ai-section-card">');
        inCard = true;
      }
      if (!inList) {
        out.push("<ul>");
        inList = true;
      }
      out.push(`<li>${formatInline(line.slice(2))}</li>`);
    } else {
      if (!inCard) {
        out.push('<div class="ai-section-card">');
        inCard = true;
      }
      closeList();
      out.push(`<p>${formatInline(line)}</p>`);
    }
  }
  closeCard();
  return out.join("\n");
}

function createSvgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function eclipticToSvgDeg(lonDeg, acLonDeg) {
  return 180 - (lonDeg - acLonDeg);
}

function polarToCartesian(cx, cy, r, svgDeg) {
  const rad = (svgDeg * Math.PI) / 180;
  return {
    x: cx + r * Math.cos(rad),
    y: cy + r * Math.sin(rad),
  };
}

function describeAnnularSector(cx, cy, rOuter, rInner, startSvgDeg, endSvgDeg) {
  const p1 = polarToCartesian(cx, cy, rOuter, startSvgDeg);
  const p2 = polarToCartesian(cx, cy, rOuter, endSvgDeg);
  const p3 = polarToCartesian(cx, cy, rInner, endSvgDeg);
  const p4 = polarToCartesian(cx, cy, rInner, startSvgDeg);
  return [
    `M ${p1.x.toFixed(2)} ${p1.y.toFixed(2)}`,
    `A ${rOuter} ${rOuter} 0 0 0 ${p2.x.toFixed(2)} ${p2.y.toFixed(2)}`,
    `L ${p3.x.toFixed(2)} ${p3.y.toFixed(2)}`,
    `A ${rInner} ${rInner} 0 0 1 ${p4.x.toFixed(2)} ${p4.y.toFixed(2)}`,
    "Z",
  ].join(" ");
}

function spreadPlanetAngles(planets, minGapDeg = 9.5) {
  if (!planets.length) return [];
  const items = planets
    .map((p, idx) => ({
      idx,
      planet: p,
      lon: ((p.longitude % 360) + 360) % 360,
      displayLon: ((p.longitude % 360) + 360) % 360,
    }))
    .sort((a, b) => a.lon - b.lon);

  for (let pass = 0; pass < 14; pass++) {
    let moved = false;
    for (let i = 0; i < items.length; i++) {
      const nextIdx = (i + 1) % items.length;
      const a = items[i];
      const b = items[nextIdx];
      const diff = (b.displayLon - a.displayLon + 360) % 360;
      if (items.length > 1 && diff < minGapDeg) {
        const push = (minGapDeg - diff) / 2 + 0.05;
        a.displayLon = (a.displayLon - push + 360) % 360;
        b.displayLon = (b.displayLon + push) % 360;
        moved = true;
      }
    }
    if (!moved) break;
  }
  return items;
}

function renderRadix(data) {
  const svg = document.getElementById("radix-svg");
  const tooltip = document.getElementById("radix-tooltip");
  svg.innerHTML = "";

  const cx = 360;
  const cy = 360;
  const rOuter = 330;
  const rZodiacInner = 276;
  const rHouseOuter = 276;
  const rPlanetRing = 216;
  const rPlanetLabel = 178;
  const rInner = 118;

  const acLon = data.angles.AC.longitude;
  const planetDescs = data.structured_summary?.planet_descriptions || {};

  svg.appendChild(
    createSvgEl("circle", {
      cx,
      cy,
      r: rOuter + 6,
      fill: "#0d1326",
      stroke: "#293860",
      "stroke-width": 1.5,
    })
  );

  for (let i = 0; i < 12; i++) {
    const sign = ZODIAC_RING[i];
    const startLon = i * 30;
    const endLon = (i + 1) * 30;
    const startSvg = eclipticToSvgDeg(startLon, acLon);
    const endSvg = eclipticToSvgDeg(endLon, acLon);

    svg.appendChild(
      createSvgEl("path", {
        d: describeAnnularSector(cx, cy, rOuter, rZodiacInner, startSvg, endSvg),
        fill: sign.color,
        "fill-opacity": 0.11,
        stroke: "#2d3c66",
        "stroke-width": 1.1,
      })
    );

    for (let d = 5; d < 30; d += 5) {
      const tickDeg = eclipticToSvgDeg(startLon + d, acLon);
      const len = d % 10 === 0 ? 9 : 5;
      const p1 = polarToCartesian(cx, cy, rZodiacInner, tickDeg);
      const p2 = polarToCartesian(cx, cy, rZodiacInner + len, tickDeg);
      svg.appendChild(
        createSvgEl("line", {
          x1: p1.x,
          y1: p1.y,
          x2: p2.x,
          y2: p2.y,
          stroke: "#526596",
          "stroke-width": d % 10 === 0 ? 1.3 : 0.8,
        })
      );
    }

    const midSvg = eclipticToSvgDeg(startLon + 15, acLon);
    const symPos = polarToCartesian(cx, cy, (rOuter + rZodiacInner) / 2 + 1, midSvg);
    const txt = createSvgEl("text", {
      x: symPos.x,
      y: symPos.y,
      fill: sign.color,
      "font-size": 21,
      "font-family": '"Segoe UI Symbol", "Apple Symbols", "Noto Sans Symbols", sans-serif',
      "text-anchor": "middle",
      "dominant-baseline": "central",
    });
    txt.textContent = sign.symbol;
    svg.appendChild(txt);
  }

  svg.appendChild(
    createSvgEl("circle", {
      cx,
      cy,
      r: rInner,
      fill: "#10172d",
      stroke: "#2d3c66",
      "stroke-width": 1.2,
    })
  );

  const houses = data.houses;
  for (let i = 0; i < 12; i++) {
    const h = houses[i];
    const nextH = houses[(i + 1) % 12];
    const cuspSvg = eclipticToSvgDeg(h.longitude, acLon);
    const isMainAxis = h.house === 1 || h.house === 4 || h.house === 7 || h.house === 10;

    const pOut = polarToCartesian(cx, cy, isMainAxis ? rOuter + 12 : rHouseOuter, cuspSvg);
    const pIn = polarToCartesian(cx, cy, rInner, cuspSvg);

    svg.appendChild(
      createSvgEl("line", {
        x1: pIn.x,
        y1: pIn.y,
        x2: pOut.x,
        y2: pOut.y,
        stroke: isMainAxis ? "#e6b85c" : "#3a4b7a",
        "stroke-width": isMainAxis ? 2.1 : 1,
        "stroke-dasharray": isMainAxis ? "none" : "4 3",
      })
    );

    if (h.axis) {
      const labelPos = polarToCartesian(cx, cy, rOuter + 22, cuspSvg);
      const axTxt = createSvgEl("text", {
        x: labelPos.x,
        y: labelPos.y,
        fill: "#e6b85c",
        "font-size": 12.5,
        "font-weight": 700,
        "font-family": "var(--mono)",
        "text-anchor": "middle",
        "dominant-baseline": "central",
      });
      axTxt.textContent = h.axis;
      svg.appendChild(axTxt);
    }

    const span = ((nextH.longitude - h.longitude) % 360 + 360) % 360;
    const midLon = (h.longitude + span / 2) % 360;
    const midSvg = eclipticToSvgDeg(midLon, acLon);
    const numPos = polarToCartesian(cx, cy, rInner - 18, midSvg);
    const numTxt = createSvgEl("text", {
      x: numPos.x,
      y: numPos.y,
      fill: "#8f9ec4",
      "font-size": 11.5,
      "font-family": "var(--mono)",
      "text-anchor": "middle",
      "dominant-baseline": "central",
    });
    numTxt.textContent = String(h.house);
    svg.appendChild(numTxt);
  }

  const centerTitle = createSvgEl("text", {
    x: cx,
    y: cy - 8,
    fill: "#f3f5fa",
    "font-size": 12.5,
    "font-weight": 600,
    "text-anchor": "middle",
  });
  centerTitle.textContent = data.house_system_name;
  svg.appendChild(centerTitle);

  const centerSub = createSvgEl("text", {
    x: cx,
    y: cy + 12,
    fill: "#9aa7c7",
    "font-size": 10.5,
    "font-family": "var(--mono)",
    "text-anchor": "middle",
  });
  centerSub.textContent = `JD ${data.metadata.jd_ut.toFixed(2)}`;
  svg.appendChild(centerSub);

  const placed = spreadPlanetAngles(data.planets, 10.0);
  for (const item of placed) {
    const p = item.planet;
    const trueSvg = eclipticToSvgDeg(item.lon, acLon);
    const dispSvg = eclipticToSvgDeg(item.displayLon, acLon);

    const pTickOuter = polarToCartesian(cx, cy, rHouseOuter, trueSvg);
    const pTickInner = polarToCartesian(cx, cy, rHouseOuter - 10, trueSvg);
    const pGlyph = polarToCartesian(cx, cy, rPlanetRing, dispSvg);
    const pDeg = polarToCartesian(cx, cy, rPlanetLabel, dispSvg);

    svg.appendChild(
      createSvgEl("line", {
        x1: pTickOuter.x,
        y1: pTickOuter.y,
        x2: pTickInner.x,
        y2: pTickInner.y,
        stroke: p.in_last_sixth ? "#e6b85c" : "#5fd4c3",
        "stroke-width": 2,
      })
    );

    svg.appendChild(
      createSvgEl("line", {
        x1: pTickInner.x,
        y1: pTickInner.y,
        x2: pGlyph.x,
        y2: pGlyph.y,
        stroke: "rgba(154, 167, 199, 0.35)",
        "stroke-width": 1,
      })
    );

    const group = createSvgEl("g", { style: "cursor: pointer;" });
    const bgCircle = createSvgEl("circle", {
      cx: pGlyph.x,
      cy: pGlyph.y,
      r: 14,
      fill: p.in_last_sixth ? "#2a2214" : "#151f3b",
      stroke: p.is_retrograde ? "#f07b96" : p.in_last_sixth ? "#e6b85c" : "#5fd4c3",
      "stroke-width": 1.4,
    });
    group.appendChild(bgCircle);

    const glyphTxt = createSvgEl("text", {
      x: pGlyph.x,
      y: pGlyph.y,
      fill: "#f3f5fa",
      "font-size": 15,
      "font-family": '"Segoe UI Symbol", "Apple Symbols", "Noto Sans Symbols", sans-serif',
      "text-anchor": "middle",
      "dominant-baseline": "central",
    });
    glyphTxt.textContent = p.symbol;
    group.appendChild(glyphTxt);

    const degLabel = createSvgEl("text", {
      x: pDeg.x,
      y: pDeg.y,
      fill: p.is_retrograde ? "#f07b96" : "#b9c5e2",
      "font-size": 9.8,
      "font-family": "var(--mono)",
      "text-anchor": "middle",
      "dominant-baseline": "central",
    });
    degLabel.textContent = `${String(p.degree).padStart(2, "0")}°${p.is_retrograde ? "R" : ""}`;
    group.appendChild(degLabel);

    const showTooltip = (evt) => {
      const stageRect = svg.parentElement.getBoundingClientRect();
      const relX = evt.clientX - stageRect.left + 12;
      const relY = evt.clientY - stageRect.top - 10;
      const shortDesc = planetDescs[p.key] || "";
      tooltip.innerHTML = `
        <div><strong>${escapeHtml(p.symbol)} ${escapeHtml(p.name)}</strong> ${p.is_retrograde ? '<span class="retro-badge">R</span>' : ""}</div>
        <div class="mono" style="margin-top:4px;">${escapeHtml(p.formatted)}</div>
        <div style="margin-top:3px;color:var(--text-muted);font-size:0.76rem;">${escapeHtml(shortDesc)}</div>
        <div style="margin-top:4px;font-size:0.78rem;">Haus ${p.geometric_house}${
          p.in_last_sixth ? ` → <strong style="color:var(--accent)">Deutungshaus ${p.interpretation_house} (1/6-Regel)</strong>` : ""
        }</div>
      `;
      tooltip.style.left = `${Math.min(relX, stageRect.width - 275)}px`;
      tooltip.style.top = `${Math.max(relY, 8)}px`;
      tooltip.classList.remove("hidden");
    };

    group.addEventListener("mouseenter", showTooltip);
    group.addEventListener("mousemove", showTooltip);
    group.addEventListener("mouseleave", () => tooltip.classList.add("hidden"));

    svg.appendChild(group);
  }
}

function renderSummaryCards(data) {
  const summary = data.structured_summary;
  if (!summary) return;

  const bigThreeGrid = document.getElementById("big-three-grid");
  bigThreeGrid.innerHTML = summary.big_three
    .map(
      (item) => `
      <div class="pillar-card">
        <div class="pillar-top">
          <h3>${escapeHtml(item.title)}</h3>
          <span class="pillar-badge">${escapeHtml(item.badge)}</span>
        </div>
        <div class="pillar-pos">${escapeHtml(item.position)}</div>
        <p>${escapeHtml(item.text)}</p>
      </div>
    `
    )
    .join("");

  const elementsBars = document.getElementById("elements-bars");
  elementsBars.innerHTML = summary.elements
    .map(
      (el) => `
      <div class="el-item" title="${escapeHtml(el.description)}">
        <div class="el-label-row">
          <strong>${escapeHtml(el.element)}</strong>
          <span class="mono">${el.percent}%</span>
        </div>
        <div class="el-track">
          <div class="el-fill" style="width:${el.percent}%;background:${ELEMENT_COLORS[el.element] || "#e6b85c"}"></div>
        </div>
      </div>
    `
    )
    .join("");

  const highlightsEl = document.getElementById("special-highlights");
  const pills = [];
  for (const s of summary.sixth_rule_highlights || []) {
    pills.push(`<div class="highlight-pill"><strong>Schwellen-Impuls (1/6-Regel):</strong> ${escapeHtml(s.explanation)}</div>`);
  }
  for (const r of summary.retrogrades || []) {
    pills.push(`<div class="highlight-pill retro"><strong>Rückläufigkeit (Innenschau):</strong> ${escapeHtml(r.explanation)}</div>`);
  }
  if (pills.length) {
    highlightsEl.innerHTML = pills.join("");
    highlightsEl.classList.remove("hidden");
  } else {
    highlightsEl.innerHTML = "";
    highlightsEl.classList.add("hidden");
  }
}

function renderResults(data) {
  emptyState.classList.add("hidden");
  resultsColumn.classList.remove("hidden");

  const titleEl = document.getElementById("chart-heading");
  const subEl = document.getElementById("chart-subheading");
  const inp = data.input;
  const meta = data.metadata;
  const summary = data.structured_summary || {};

  titleEl.textContent = inp.name ? `Horoskop-Zusammenfassung · ${inp.name}` : "Deine Horoskop-Zusammenfassung";
  const dateStr = `${String(inp.day).padStart(2, "0")}.${String(inp.month).padStart(2, "0")}.${inp.year} · ${String(inp.hour).padStart(2, "0")}:${String(inp.minute).padStart(2, "0")} Uhr`;
  const locText = inp.location_label ? `${inp.location_label} · ` : "";
  subEl.textContent = `${locText}${dateStr} (${meta.dst_status}, UTC${meta.utc_offset}) · Haussystem ${data.house_system_name}`;

  const statusPills = document.getElementById("status-pills");
  statusPills.innerHTML = `
    <span class="tag-dst ${meta.is_dst ? "sommer" : "normal"}">${escapeHtml(meta.dst_status)} (${escapeHtml(meta.utc_offset)})</span>
    <span class="axis-pill">${escapeHtml(data.house_system_name)}</span>
  `;

  const axesBadges = document.getElementById("axes-badges");
  axesBadges.innerHTML = ["AC", "MC", "DC", "IC"]
    .map((ax) => `<span class="axis-pill">${ax}: ${data.angles[ax].dms} ${data.angles[ax].sign_symbol}</span>`)
    .join("");

  const protocolList = document.getElementById("protocol-list");
  const rows = [
    ["Lokalzeit (ISO)", meta.local_iso],
    ["Weltzeit (UTC)", meta.utc_display],
    ["Zeitzone", `${meta.timezone} (${meta.dst_status}, ${meta.utc_offset})`],
    ["Julianisches Datum", `${meta.jd_ut.toFixed(8)} (JD_UT)`],
    ["Delta-T (TT − UT)", `${meta.delta_t_seconds.toFixed(2)} s`],
    ["Koordinaten", `${meta.latitude.toFixed(6)}°, ${meta.longitude.toFixed(6)}°`],
    ["Primärquelle", meta.ephemeris_source],
    ["Swiss Ephemeris", `v${meta.swisseph_version} · ${meta.swisseph_flags.join(" | ")}`],
  ];
  protocolList.innerHTML = rows
    .map(([k, v]) => `<div class="protocol-row"><dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd></div>`)
    .join("");

  document.getElementById("nasa-verify-btn").href = meta.horizons_url;
  document.getElementById("nasa-quick-links").innerHTML = `
    <span>Direktabruf UTC:</span>
    <a href="${meta.horizons_links.sun}" target="_blank" rel="noopener noreferrer">Sonne (10)</a>
    <a href="${meta.horizons_links.moon}" target="_blank" rel="noopener noreferrer">Mond (301)</a>
    <a href="${meta.horizons_links.mars}" target="_blank" rel="noopener noreferrer">Mars (499)</a>
  `;

  const planetDescs = summary.planet_descriptions || {};
  const houseDescs = summary.house_descriptions || {};

  const planetsBody = document.querySelector("#planets-table tbody");
  planetsBody.innerHTML = data.planets
    .map((p) => {
      const retroCell = p.is_retrograde
        ? `<span class="retro-badge" title="Rückläufig (${p.speed}°/d)">R</span>`
        : "—";
      const houseText = p.in_last_sixth
        ? `Haus ${p.geometric_house} <div class="sixth-badge">→ wirkt in Haus ${p.interpretation_house} (${(p.house_fraction * 100).toFixed(0)}%)</div>`
        : `Haus ${p.geometric_house}`;
      return `
        <tr>
          <td><strong>${escapeHtml(p.symbol)} ${escapeHtml(p.name)}</strong></td>
          <td>
            <div>${escapeHtml(p.sign_symbol)} ${escapeHtml(p.sign)}</div>
            <div class="mono muted" style="font-size:0.77rem;">${escapeHtml(p.dms)}</div>
          </td>
          <td>${retroCell}</td>
          <td>${houseText}</td>
          <td style="font-size:0.81rem;color:#d8e0f5;">${escapeHtml(planetDescs[p.key] || "")}</td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("house-sys-badge").textContent = data.house_system_name;
  const housesBody = document.querySelector("#houses-table tbody");
  housesBody.innerHTML = data.houses
    .map((h) => {
      const axisBadge = h.axis ? `<span class="axis-tag">${escapeHtml(h.axis)}</span>` : "";
      return `
        <tr>
          <td><strong>Haus ${h.house}</strong>${axisBadge}</td>
          <td>
            <div>${escapeHtml(h.sign_symbol)} ${escapeHtml(h.sign)}</div>
            <div class="mono muted" style="font-size:0.77rem;">${escapeHtml(h.dms)}</div>
          </td>
          <td style="font-size:0.8rem;color:#d8e0f5;">${escapeHtml(houseDescs[h.house] || "")}</td>
        </tr>
      `;
    })
    .join("");

  renderSummaryCards(data);
  renderRadix(data);
}

async function fetchInterpretation(chartData) {
  const loadingEl = document.getElementById("ai-loading");
  const contentEl = document.getElementById("ai-content");
  const noticeEl = document.getElementById("ai-notice");
  const metaEl = document.getElementById("ai-meta");

  contentEl.innerHTML = "";
  loadingEl.classList.remove("hidden");
  noticeEl.classList.add("hidden");
  reinterpretBtn.disabled = true;

  try {
    const res = await fetch("/api/interpret", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chart_data: chartData }),
    });
    const payload = await res.json();
    if (!res.ok) {
      throw new Error(payload.detail || "Auswertung fehlgeschlagen.");
    }
    const ai = payload.ai_interpretation;
    contentEl.innerHTML = renderMarkdownSafe(ai.summary_markdown);
    metaEl.textContent = ai.used_ai
      ? `Erstellt mit ${ai.provider} (${ai.model}) auf Basis deiner exakten Horoskopdaten`
      : `Erstellt mit ${ai.provider}`;

    if (ai.notice) {
      noticeEl.textContent = ai.notice;
      noticeEl.classList.remove("hidden");
    }
  } catch (err) {
    noticeEl.textContent = err.message;
    noticeEl.classList.remove("hidden");
  } finally {
    loadingEl.classList.add("hidden");
    reinterpretBtn.disabled = false;
  }
}

async function performGeocode(query) {
  if (query.trim().length < 2) {
    searchResults.classList.add("hidden");
    return;
  }
  searchSpinner.classList.remove("hidden");
  try {
    const res = await fetch(`/api/geocode?q=${encodeURIComponent(query.trim())}`);
    if (!res.ok) throw new Error("Ortssuche fehlgeschlagen.");
    const payload = await res.json();
    searchResults.innerHTML = "";

    if (!payload.results.length) {
      const li = document.createElement("li");
      li.textContent = "Keine Treffer gefunden.";
      searchResults.appendChild(li);
      searchResults.classList.remove("hidden");
      return;
    }

    for (const loc of payload.results) {
      const li = document.createElement("li");
      li.innerHTML = `
        <div class="loc-main">${escapeHtml(loc.city)}${loc.country ? `, ${escapeHtml(loc.country)}` : ""}</div>
        <div class="loc-meta">${loc.latitude.toFixed(4)}°, ${loc.longitude.toFixed(4)}° · ${escapeHtml(loc.timezone)}</div>
      `;
      li.addEventListener("click", () => {
        searchInput.value = `${loc.city}${loc.country ? `, ${loc.country}` : ""}`;
        latInput.value = loc.latitude;
        lonInput.value = loc.longitude;
        tzInput.value = loc.timezone;
        searchResults.classList.add("hidden");
      });
      searchResults.appendChild(li);
    }
    searchResults.classList.remove("hidden");
  } catch (err) {
    searchResults.classList.add("hidden");
  } finally {
    searchSpinner.classList.add("hidden");
  }
}

searchInput.addEventListener("input", () => {
  latInput.value = "";
  lonInput.value = "";
  tzInput.value = "";
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => performGeocode(searchInput.value), 380);
});

document.addEventListener("click", (evt) => {
  if (!evt.target.closest(".search-field")) {
    searchResults.classList.add("hidden");
  }
});

async function calculateAndRender(evt) {
  if (evt) evt.preventDefault();
  errorBox.classList.add("hidden");
  clearTimeout(searchTimer);
  searchResults.classList.add("hidden");

  const dayVal = document.getElementById("day-input").value.trim();
  const monthVal = document.getElementById("month-input").value.trim();
  const yearVal = document.getElementById("year-input").value.trim();
  const hourVal = document.getElementById("hour-input").value.trim();
  const minuteVal = document.getElementById("minute-input").value.trim();
  const queryCity = searchInput.value.trim();

  if (!dayVal || !monthVal || !yearVal || hourVal === "" || minuteVal === "") {
    errorBox.textContent = "Bitte gib Tag, Monat, Jahr, Stunde und Minute ein.";
    errorBox.classList.remove("hidden");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Berechne…";

  try {
    if (!latInput.value.trim() || !lonInput.value.trim() || !tzInput.value.trim()) {
      if (queryCity.length < 2) {
        throw new Error("Bitte gib einen Geburts- oder Ereignisort ein.");
      }
      const geoRes = await fetch(`/api/geocode?q=${encodeURIComponent(queryCity)}`);
      const geoPayload = await geoRes.json();
      if (!geoRes.ok || !geoPayload.results?.length) {
        throw new Error(`Ort „${queryCity}“ konnte nicht gefunden werden. Bitte wähle einen Vorschlag aus.`);
      }
      const first = geoPayload.results[0];
      searchInput.value = `${first.city}${first.country ? `, ${first.country}` : ""}`;
      latInput.value = first.latitude;
      lonInput.value = first.longitude;
      tzInput.value = first.timezone;
      searchResults.classList.add("hidden");
    }

    const selectedHouse = document.querySelector('input[name="house_system"]:checked')?.value || "P";
    const body = {
      name: document.getElementById("name-input").value,
      location_label: searchInput.value,
      day: Number(dayVal),
      month: Number(monthVal),
      year: Number(yearVal),
      hour: Number(hourVal),
      minute: Number(minuteVal),
      latitude: Number(latInput.value),
      longitude: Number(lonInput.value),
      timezone: tzInput.value.trim(),
      house_system: selectedHouse,
      include_chiron: document.getElementById("opt-chiron").checked,
      include_pholus: document.getElementById("opt-pholus").checked,
      include_lilith: document.getElementById("opt-lilith").checked,
    };

    const res = await fetch("/api/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const payload = await res.json();
    if (!res.ok) {
      throw new Error(payload.detail || "Berechnung fehlgeschlagen.");
    }
    lastCalculatedData = payload;
    renderResults(payload);
    fetchInterpretation(payload);
  } catch (err) {
    errorBox.textContent = err.message;
    errorBox.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Horoskop berechnen & auswerten";
  }
}

form.addEventListener("submit", calculateAndRender);
reinterpretBtn.addEventListener("click", () => {
  if (lastCalculatedData) {
    fetchInterpretation(lastCalculatedData);
  }
});
