"use strict";

/**
 * Renderer für Human Design (SVG BodyGraph), BaZi (4 Säulen & 5 Elemente) und Feng Shui (Ba Zhai & Lo Shu).
 */
window.PortalModules = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";

  const BAZI_COLORS = {
    Holz: "#65c47f",
    Feuer: "#f07b6b",
    Erde: "#e6b85c",
    Metall: "#c7d2e8",
    Wasser: "#68b5e8",
  };

  // Zentren-Geometrie für das Human Design BodyGraph (420 x 560)
  const CENTER_POS = {
    head: { x: 210, y: 52, shape: "tri-up", color: "#f0c96b", label: "Kopf" },
    ajna: { x: 210, y: 128, shape: "tri-down", color: "#65c47f", label: "Ajna" },
    throat: { x: 210, y: 212, shape: "rect", color: "#c98a5b", label: "Kehle" },
    g: { x: 210, y: 304, shape: "diamond", color: "#ecc26c", label: "G" },
    heart: { x: 305, y: 334, shape: "tri-small", color: "#e86f7c", label: "Herz" },
    spleen: { x: 86, y: 404, shape: "tri-right", color: "#b5895a", label: "Milz" },
    sacral: { x: 210, y: 408, shape: "rect", color: "#e0635c", label: "Sakral" },
    solar_plexus: { x: 334, y: 404, shape: "tri-left", color: "#d99252", label: "Emotion" },
    root: { x: 210, y: 504, shape: "rect", color: "#9a7357", label: "Wurzel" },
  };

  // Hintergrund-Verbindungen zwischen den 9 Zentren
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

  function renderBodyGraph(hd) {
    const svg = document.getElementById("bodygraph-svg");
    svg.innerHTML = "";

    // 1. Inaktive Grundlinien zwischen den Zentren
    for (const [a, b] of CENTER_LINKS) {
      const pa = CENTER_POS[a];
      const pb = CENTER_POS[b];
      svg.appendChild(
        svgEl("line", {
          x1: pa.x, y1: pa.y, x2: pb.x, y2: pb.y,
          stroke: "#233054", "stroke-width": 4, "stroke-linecap": "round",
        })
      );
    }

    // 2. Aktive Kanäle farbig hervorheben
    const activePairs = new Map();
    for (const ch of hd.active_channels || []) {
      const key = [ch.center_a, ch.center_b].sort().join("|");
      const sources = new Set([ch.gate_a_source, ch.gate_b_source]);
      let stroke = "#5fd4c3";
      if (sources.size === 1 && sources.has("personality")) stroke = "#e6b85c";
      else if (sources.size === 1 && sources.has("design")) stroke = "#f07b96";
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

    // 3. Alle 9 Zentren zeichnen
    const definedSet = new Set(hd.defined_centers || []);
    for (const [key, cfg] of Object.entries(CENTER_POS)) {
      const isDef = definedSet.has(key);
      const fill = isDef ? cfg.color : "#111930";
      const stroke = isDef ? "#fff2cf" : "#44588a";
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
        fill: isDef ? "#101422" : "#9aa7c7",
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
        <div class="pillar-top">
          <h3>Typ &amp; Strategie</h3>
          <span class="pillar-badge">${esc(hd.type)}</span>
        </div>
        <div class="pillar-pos">Strategie: ${esc(hd.strategy)}</div>
        <p>${esc(hd.type_summary)}</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top">
          <h3>Innere Autorität</h3>
          <span class="pillar-badge">${esc(hd.signature)}</span>
        </div>
        <div class="pillar-pos">${esc(hd.authority)}</div>
        <p>Deine innere Entscheidungsinstanz führt dich zu <strong>${esc(hd.signature)}</strong> und schützt vor dem Nicht-Selbst-Thema <em>${esc(hd.not_self)}</em>.</p>
      </div>
      <div class="pillar-card">
        <div class="pillar-top">
          <h3>Profil ${esc(hd.profile)} &amp; Kreuz</h3>
          <span class="pillar-badge">${esc(hd.profile_name)}</span>
        </div>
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
          <div class="el-fill" style="width:${e.percent}%;background:${BAZI_COLORS[e.element] || "#e6b85c"}"></div>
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

  return {
    renderHumanDesign,
    renderBaZi,
    renderFengShui,
  };
})();
