/* ============================================================================
 * Säule 3 (Stufe 9): Orakel & San Shi — Interaktive Renderer & Atelier-SVGs
 * ============================================================================ */

window.PortalOracles = (() => {
  "use strict";

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function ratingColor(rating) {
    if (rating === "Hervorragend" || rating === "sehr günstig") return "#79a885";
    if (rating === "Günstig" || rating === "günstig") return "#d4b272";
    if (rating === "Vorsicht" || rating === "ungünstig" || rating === "herausfordernd") return "#d97a62";
    return "#8e8374";
  }

  function doorColor(ausp) {
    if (ausp === "sehr günstig" || ausp === "günstig") return "#79a885";
    if (ausp === "ungünstig" || ausp === "herausfordernd") return "#d97a62";
    return "#d4b272";
  }

  /* --------------------------------------------------------------------------
   * 1. Qi Men Dun Jia (奇門遁甲)
   * -------------------------------------------------------------------------- */
  function renderQiMen(payload) {
    const qm = payload.qimen;
    if (!qm) return;
    const mom = payload.moment || {};

    document.getElementById("qm-heading").textContent =
      `Qi Men Dun Jia · ${qm.dun_type} · Ju ${qm.ju_number}`;
    document.getElementById("qm-subheading").textContent =
      `${mom.local_display || ""} (${mom.place_name || ""}) · Wahre Sonnenzeit ${qm.true_solar_time}` +
      (qm.question ? ` · Frage: „${qm.question}“` : "");

    const pills = [
      `${qm.solar_term.chinese} ${qm.solar_term.name_de}`,
      qm.yuan,
      `Säulen: ${qm.pillars.year} · ${qm.pillars.month} · ${qm.pillars.day} · ${qm.pillars.hour}`,
      `Xun Kong: ${(qm.xun_kong.branches || []).join("") || "—"}`,
      `Reisepferd: ${qm.yi_ma.direction_de} (${qm.yi_ma.branch})`,
    ];
    document.getElementById("qm-pills").innerHTML = pills
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    const top = qm.best_directions[0];
    const pDay = qm.palaces[String(qm.day_stem_palace)];
    const pHour = qm.palaces[String(qm.hour_stem_palace)];

    document.getElementById("qm-hero-grid").innerHTML = `
      <div class="big-three-card">
        <span class="big-label">Stärkste Ausrichtung (${esc(qm.topic_label)})</span>
        <strong class="big-value" style="color:var(--status-success);">${esc(top.direction_de)} (${esc(top.direction)})</strong>
        <span class="big-sub">Palast ${top.palace} · ${esc(top.door)} · ${esc(top.deity)}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Zhi Fu (Diensthabender Stern)</span>
        <strong class="big-value">${esc(qm.zhi_fu.star.chinese)} · ${esc(qm.zhi_fu.star.name_de)}</strong>
        <span class="big-sub">Wirkt im ${esc(qm.zhi_fu.direction_de)} (Palast ${qm.zhi_fu.palace})</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Zhi Shi (Diensthabende Tür)</span>
        <strong class="big-value">${esc(qm.zhi_shi.door.chinese)} · ${esc(qm.zhi_shi.door.name_de)}</strong>
        <span class="big-sub">Öffnet im ${esc(qm.zhi_shi.direction_de)} (Palast ${qm.zhi_shi.palace})</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Fragesteller vs. Angelegenheit</span>
        <strong class="big-value">${esc(pDay.direction)} ↔ ${esc(pHour.direction)}</strong>
        <span class="big-sub">Tag: Palast ${pDay.number} (${esc(pDay.door ? pDay.door.name_de : "Zentrum")}) · Stunde: Palast ${pHour.number}</span>
      </div>
    `;

    // 3x3 Lo-Shu-Palast-SVG (Süden oben, Norden unten) — großzügiges 660×590 Layout ohne Überlappung
    const svg = document.getElementById("qm-palace-svg");
    if (svg) {
      const grid = qm.lo_shu_grid || [[4, 9, 2], [3, 5, 7], [8, 1, 6]];
      const topPalace = top.palace;
      const cellW = 208;
      const cellH = 172;
      const padX = 18;
      const padY = 36;

      let out = `
        <rect x="0" y="0" width="660" height="590" rx="14" fill="#14110e"/>
        <text x="330" y="22" text-anchor="middle" fill="#d4b272" font-size="11.5" letter-spacing="2.2" font-family="Cinzel, serif">SÜDEN (OBEN) · LO SHU 9 PALÄSTE</text>
        <text x="330" y="576" text-anchor="middle" fill="#8e8374" font-size="10.5" letter-spacing="1.8" font-family="Cinzel, serif">NORDEN (UNTEN) · OSTEN LINKS · WESTEN RECHTS</text>
      `;

      for (let r = 0; r < 3; r++) {
        for (let c = 0; c < 3; c++) {
          const pNum = grid[r][c];
          const p = qm.palaces[String(pNum)];
          const x = padX + c * cellW;
          const y = padY + r * cellH;
          const isCenter = pNum === 5;
          const isTop = pNum === topPalace;
          const borderCol = isTop ? "#79a885" : p.is_zhi_fu_palace ? "#e8cc92" : "rgba(212, 178, 114,0.34)";
          const bgFill = isCenter
            ? "#221e18"
            : isTop
            ? "rgba(121, 168, 133,0.12)"
            : "#1a1713";

          out += `<rect x="${x + 4}" y="${y + 4}" width="${cellW - 8}" height="${cellH - 8}" rx="9" fill="${bgFill}" stroke="${borderCol}" stroke-width="${isTop ? 2 : 1.1}"/>`;

          if (isCenter) {
            out += `
              <text x="${x + cellW / 2}" y="${y + 38}" text-anchor="middle" fill="#d4b272" font-size="11" font-family="Cinzel, serif">ZENTRUM · PALAST 5</text>
              <text x="${x + cellW / 2}" y="${y + 74}" text-anchor="middle" fill="#f4efe6" font-size="24" font-family="Cormorant Garamond, serif">中 · ${esc(p.di_pan.chinese)}</text>
              <text x="${x + cellW / 2}" y="${y + 100}" text-anchor="middle" fill="#b4ada2" font-size="11.5">${esc(qm.dun_type)}</text>
              <text x="${x + cellW / 2}" y="${y + 122}" text-anchor="middle" fill="#e8cc92" font-size="13" font-weight="600">Ju ${qm.ju_number} · ${esc(qm.solar_term.chinese)}</text>
              <text x="${x + cellW / 2}" y="${y + 148}" text-anchor="middle" fill="#8b847a" font-size="9.5">Tian Qin fliegt mit Palast 2</text>
            `;
            continue;
          }

          const tags = [];
          if (isTop) tags.push("★");
          if (p.is_zhi_fu_palace) tags.push("符");
          if (p.is_zhi_shi_palace) tags.push("使");
          if (p.is_xun_kong) tags.push("空");
          if (p.is_yi_ma) tags.push("馬");
          if (p.is_day_stem_palace) tags.push("日");
          if (p.is_hour_stem_palace) tags.push("時");

          const dCol = p.door ? doorColor(p.door.auspiciousness) : "#d4b272";
          const stemTian = p.tian_pan.chinese + (p.tian_qin_stem ? `/${p.tian_qin_stem.chinese}` : "");

          out += `
            <text x="${x + 12}" y="${y + 23}" fill="#e8cc92" font-size="10.5" font-weight="600">${esc(p.deity ? p.deity.chinese : "")} ${esc(p.deity ? p.deity.name_de : "")}</text>
            <text x="${x + cellW - 12}" y="${y + 23}" text-anchor="end" fill="#8e8374" font-size="10" font-family="JetBrains Mono, monospace">${esc(p.direction)}·${pNum}</text>

            <text x="${x + 12}" y="${y + 42}" fill="#8f887d" font-size="9.5">${esc(p.trigram)} (${esc(p.element)})</text>
            ${tags.length ? `<text x="${x + cellW - 12}" y="${y + 42}" text-anchor="end" fill="#e8cc92" font-size="10.5" font-weight="700">${esc(tags.join(" "))}</text>` : ""}

            <line x1="${x + 12}" y1="${y + 50}" x2="${x + cellW - 12}" y2="${y + 50}" stroke="rgba(212, 178, 114,0.16)"/>

            <text x="${x + 12}" y="${y + 72}" fill="#ddd5c7" font-size="11.5" font-weight="600">${esc(p.star.chinese)}</text>
            <text x="${x + 12}" y="${y + 89}" fill="#b4ada2" font-size="10">${esc(p.star.name_de)}</text>

            <text x="${x + cellW - 12}" y="${y + 74}" text-anchor="end" fill="#e8cc92" font-size="16" font-weight="700">${esc(stemTian)}</text>
            <text x="${x + cellW - 12}" y="${y + 96}" text-anchor="end" fill="#b5aa9a" font-size="13.5">${esc(p.di_pan.chinese)}</text>

            <rect x="${x + 12}" y="${y + 110}" width="${cellW - 24}" height="46" rx="7" fill="rgba(255,255,255,0.03)" stroke="${dCol}" stroke-opacity="0.55" stroke-width="1"/>
            <text x="${x + cellW / 2}" y="${y + 130}" text-anchor="middle" fill="${dCol}" font-size="11.5" font-weight="700">${esc(p.door ? p.door.chinese : "")} · ${esc(p.door ? p.door.name_de : "")}</text>
            <text x="${x + cellW / 2}" y="${y + 148}" text-anchor="middle" fill="${ratingColor(p.rating)}" font-size="9.5" font-weight="600">${esc(p.rating)}</text>
          `;
        }
      }
      svg.innerHTML = out;
    }

    // Rechte Detailspalte
    const detailHtml = [];
    detailHtml.push(`
      <div class="compact-item">
        <strong>Strategie-Kurzfazit</strong>
        <p style="margin:6px 0 0;color:var(--text-secondary);font-size:0.9rem;">${esc(qm.strategy_summary)}</p>
      </div>
    `);
    detailHtml.push(`<div class="compact-item"><strong>Top-3 Richtungen (${esc(qm.topic_label)})</strong>`);
    qm.best_directions.forEach((d, idx) => {
      detailHtml.push(`
        <div style="margin-top:8px;padding-top:6px;border-top:1px solid rgba(212, 178, 114,0.14);">
          <span style="color:${ratingColor(d.rating)};font-weight:700;">#${idx + 1} ${esc(d.direction_de)} (${esc(d.direction)} · Palast ${d.palace})</span>
          <span class="muted" style="float:right;">Score ${d.score}</span>
          <div class="muted" style="font-size:0.84rem;margin-top:2px;">${esc(d.reason)}</div>
        </div>
      `);
    });
    detailHtml.push(`</div>`);

    detailHtml.push(`
      <div class="compact-item">
        <strong>Eher meiden</strong>
        ${qm.avoid_directions
          .map((d) => `<div style="margin-top:5px;font-size:0.86rem;"><span style="color:var(--el-fire);font-weight:600;">${esc(d.direction_de)} (${esc(d.direction)})</span> · ${esc(d.door)} (${esc(d.rating)})</div>`)
          .join("")}
      </div>
    `);

    if (qm.global_patterns && qm.global_patterns.length) {
      detailHtml.push(`
        <div class="compact-item">
          <strong>Globale Muster</strong>
          ${qm.global_patterns.map((g) => `<div style="margin-top:5px;font-size:0.86rem;"><b>${esc(g.name)}:</b> ${esc(g.meaning)}</div>`).join("")}
        </div>
      `);
    }

    detailHtml.push(`
      <div class="compact-item">
        <strong>Legende der Palast-Marker</strong>
        <div class="muted" style="font-size:0.82rem;margin-top:4px;line-height:1.55;">
          <b>★</b> Top-Richtung · <b>符</b> Zhi Fu (Stern) · <b>使</b> Zhi Shi (Tür) · <b>空</b> Xun Kong (Leer) · <b>馬</b> Yi Ma (Reisepferd) · <b>日</b> Tagesstamm (Du) · <b>時</b> Stundenstamm (Sache)
        </div>
      </div>
    `);
    document.getElementById("qm-details-list").innerHTML = detailHtml.join("");
  }

  /* --------------------------------------------------------------------------
   * 2. Da Liu Ren (大六壬)
   * -------------------------------------------------------------------------- */
  function renderDaLiuRen(payload) {
    const dlr = payload.daliuren;
    if (!dlr) return;
    const mom = payload.moment || {};
    const tr = dlr.transmissions;

    document.getElementById("dlr-heading").textContent =
      `Da Liu Ren · ${dlr.zong_men.name_de}`;
    document.getElementById("dlr-subheading").textContent =
      `${mom.local_display || ""} (${mom.place_name || ""}) · Wahre Sonnenzeit ${dlr.true_solar_time}` +
      (dlr.question ? ` · Frage: „${dlr.question}“` : "");

    const pills = [
      `Monatsgeneral: ${dlr.yue_jiang.chinese} ${dlr.yue_jiang.name_de} (${dlr.yue_jiang.branch})`,
      dlr.gui_ren_mode,
      `Säulen: ${dlr.pillars.day} / ${dlr.pillars.hour}`,
      `Xun Kong: ${(dlr.xun_kong || []).join("") || "—"}`,
      dlr.generals_direction,
    ];
    document.getElementById("dlr-pills").innerHTML = pills
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("dlr-hero-grid").innerHTML = `
      <div class="big-three-card">
        <span class="big-label">Muster (9 Zong Men)</span>
        <strong class="big-value">${esc(dlr.zong_men.chinese)} · ${esc(dlr.zong_men.name_de.split(" (")[0])}</strong>
        <span class="big-sub">${esc(dlr.zong_men.summary)}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">1. Anfang (初傳 · Auslöser)</span>
        <strong class="big-value" style="color:${ratingColor(tr[0].general.nature)};">${esc(tr[0].branch)} ${esc(tr[0].animal)} · ${esc(tr[0].general.name_de)}</strong>
        <span class="big-sub">${esc(tr[0].liu_qin)} (${esc(tr[0].element)})${tr[0].is_xun_kong ? " · Leer (空)" : ""}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">2. Mitte (中傳 · Verlauf)</span>
        <strong class="big-value" style="color:${ratingColor(tr[1].general.nature)};">${esc(tr[1].branch)} ${esc(tr[1].animal)} · ${esc(tr[1].general.name_de)}</strong>
        <span class="big-sub">${esc(tr[1].liu_qin)} (${esc(tr[1].element)})${tr[1].is_xun_kong ? " · Leer (空)" : ""}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">3. Ende (末傳 · Ergebnis)</span>
        <strong class="big-value" style="color:${ratingColor(tr[2].general.nature)};">${esc(tr[2].branch)} ${esc(tr[2].animal)} · ${esc(tr[2].general.name_de)}</strong>
        <span class="big-sub">${esc(tr[2].liu_qin)} (${esc(tr[2].element)})${tr[2].is_xun_kong ? " · Leer (空)" : ""}</span>
      </div>
    `;

    // Klassisches 4x4 Rahmen-SVG (660×600, großzügiger Abstand ohne Überlappung)
    const svg = document.getElementById("dlr-plate-svg");
    if (svg) {
      const byEarth = Object.fromEntries(dlr.plate.map((p) => [p.earth, p]));
      const coords = {
        "巳": [0, 0], "午": [1, 0], "未": [2, 0], "申": [3, 0],
        "辰": [0, 1],                             "酉": [3, 1],
        "卯": [0, 2],                             "戌": [3, 2],
        "寅": [0, 3], "丑": [1, 3], "子": [2, 3], "亥": [3, 3],
      };
      const cw = 156;
      const ch = 136;
      const ox = 18;
      const oy = 32;

      let out = `
        <rect x="0" y="0" width="660" height="600" rx="14" fill="#14110e"/>
        <text x="330" y="21" text-anchor="middle" fill="#d4b272" font-size="11" letter-spacing="2" font-family="Cinzel, serif">DA LIU REN · HIMMEL- &amp; ERDSCHEIBE (SÜDEN OBEN)</text>
      `;

      for (const [br, [col, row]] of Object.entries(coords)) {
        const cell = byEarth[br];
        const x = ox + col * cw;
        const y = oy + row * ch;
        const gCol = ratingColor(cell.general.nature);
        const hi = cell.is_hour_palace ? "#e8cc92" : "rgba(212, 178, 114,0.32)";
        const flags = (cell.is_xun_kong ? "空" : "") + (cell.is_hour_palace ? " 時" : "");

        out += `
          <rect x="${x + 4}" y="${y + 4}" width="${cw - 8}" height="${ch - 8}" rx="8" fill="#1a1713" stroke="${hi}" stroke-width="${cell.is_hour_palace ? 1.8 : 1}"/>
          <text x="${x + 11}" y="${y + 21}" fill="${gCol}" font-size="10.5" font-weight="700">${esc(cell.general.chinese)}</text>
          <text x="${x + cw - 11}" y="${y + 21}" text-anchor="end" fill="#e8cc92" font-size="10" font-weight="600">${esc(flags.trim())}</text>
          <text x="${x + cw / 2}" y="${y + 36}" text-anchor="middle" fill="${gCol}" font-size="9.5">${esc(cell.general.name_de)}</text>
          <text x="${x + cw / 2}" y="${y + 72}" text-anchor="middle" fill="#f4efe6" font-size="24" font-weight="700">${esc(cell.heaven)}</text>
          <text x="${x + cw / 2}" y="${y + 90}" text-anchor="middle" fill="#d4b272" font-size="10">${esc(cell.heaven_animal)} (${esc(cell.heaven_element)})</text>
          <line x1="${x + 20}" y1="${y + 100}" x2="${x + cw - 20}" y2="${y + 100}" stroke="rgba(212, 178, 114,0.2)"/>
          <text x="${x + cw / 2}" y="${y + 118}" text-anchor="middle" fill="#8d867b" font-size="10">Erde: ${esc(cell.earth)} · ${esc(cell.earth_animal)}</text>
        `;
      }

      // Inneres Zentrum: 4 Klassen (oben) + 3 Übertragungen (unten)
      const cx = ox + cw + 6;
      const cy = oy + ch + 6;
      const iw = cw * 2 - 12;
      const ih = ch * 2 - 12;
      out += `
        <rect x="${cx}" y="${cy}" width="${iw}" height="${ih}" rx="10" fill="#17151d" stroke="rgba(212, 178, 114,0.45)" stroke-width="1.2"/>
        <text x="${cx + iw / 2}" y="${cy + 22}" text-anchor="middle" fill="#d4b272" font-size="10.5" letter-spacing="1.4" font-family="Cinzel, serif">VIER KLASSEN (SI KE · K4 → K1)</text>
      `;

      const revLessons = [...dlr.lessons].reverse();
      revLessons.forEach((l, idx) => {
        const lx = cx + 14 + idx * 70;
        out += `
          <rect x="${lx}" y="${cy + 30}" width="62" height="76" rx="6" fill="#14110e" stroke="rgba(212, 178, 114,0.28)"/>
          <text x="${lx + 31}" y="${cy + 45}" text-anchor="middle" fill="#8e8374" font-size="9">K${l.index}</text>
          <text x="${lx + 31}" y="${cy + 65}" text-anchor="middle" fill="#e8cc92" font-size="16" font-weight="700">${esc(l.top)}</text>
          <text x="${lx + 31}" y="${cy + 85}" text-anchor="middle" fill="#ddd5c7" font-size="13.5">${esc(l.bottom)}</text>
          <text x="${lx + 31}" y="${cy + 100}" text-anchor="middle" fill="${ratingColor(l.general.nature)}" font-size="9">${esc(l.general.chinese)}</text>
        `;
      });

      out += `
        <line x1="${cx + 16}" y1="${cy + 118}" x2="${cx + iw - 16}" y2="${cy + 118}" stroke="rgba(212, 178, 114,0.25)"/>
        <text x="${cx + iw / 2}" y="${cy + 136}" text-anchor="middle" fill="#d4b272" font-size="10.5" letter-spacing="1.4" font-family="Cinzel, serif">DREI ÜBERTRAGUNGEN (SAN CHUAN)</text>
      `;

      tr.forEach((t, idx) => {
        const ty = cy + 146 + idx * 34;
        const lqShort = t.liu_qin.split(" (")[0];
        out += `
          <rect x="${cx + 12}" y="${ty}" width="${iw - 24}" height="28" rx="5" fill="#14110e" stroke="${ratingColor(t.general.nature)}" stroke-opacity="0.45"/>
          <text x="${cx + 20}" y="${ty + 18}" fill="#d4b272" font-size="10" font-weight="600">${idx + 1}. ${esc(t.branch)} ${esc(t.animal)}</text>
          <text x="${cx + iw / 2 + 4}" y="${ty + 18}" text-anchor="middle" fill="${ratingColor(t.general.nature)}" font-size="9.5">${esc(t.general.name_de)}</text>
          <text x="${cx + iw - 20}" y="${ty + 18}" text-anchor="end" fill="#ddd5c7" font-size="9">${esc(lqShort)}${t.is_xun_kong ? "·空" : ""}</text>
        `;
      });

      svg.innerHTML = out;
    }

    const detailParts = [
      `<div class="compact-item"><strong>Orakel-Fazit</strong><p style="margin:6px 0 0;color:var(--text-secondary);font-size:0.9rem;">${esc(dlr.verdict)}</p></div>`,
      `<div class="compact-item"><strong>Die 3 Übertragungen im Detail</strong>` +
        tr
          .map(
            (t) => `
          <div style="margin-top:8px;padding-top:6px;border-top:1px solid rgba(212, 178, 114,0.14);">
            <span style="color:${ratingColor(t.general.nature)};font-weight:700;">${esc(t.phase)}: ${esc(t.branch)} (${esc(t.animal)} · ${esc(t.element)})</span>
            <div style="font-size:0.85rem;margin-top:2px;"><b>${esc(t.general.name_de)}</b> (${esc(t.general.chinese)}) · <i>${esc(t.liu_qin)}</i></div>
            <div class="muted" style="font-size:0.82rem;">${esc(t.general.meaning)} — ${esc(t.liu_qin_meaning)}</div>
          </div>`
          )
          .join("") +
        `</div>`,
      `<div class="compact-item"><strong>Die 4 Klassen (Si Ke)</strong>` +
        dlr.lessons
          .map(
            (l) => `
          <div style="margin-top:6px;font-size:0.85rem;">
            <b>K${l.index} (${esc(l.top)} über ${esc(l.bottom)}):</b> ${esc(l.relation)} · General <b>${esc(l.general.name_de)}</b>
          </div>`
          )
          .join("") +
        `</div>`,
    ];
    document.getElementById("dlr-details-list").innerHTML = detailParts.join("");
  }

  /* --------------------------------------------------------------------------
   * 3. I Ging (Buch der Wandlungen · 易經) + Hybrid-Ritual-Konsole
   * -------------------------------------------------------------------------- */
  const icState = {
    thrownLines: [], // Werte 6|7|8|9 von Linie 1 (unten) bis 6 (oben)
    lastCoins: null,
  };

  function cryptoRandomInt(maxExclusive) {
    const arr = new Uint32Array(1);
    window.crypto.getRandomValues(arr);
    return arr[0] % maxExclusive;
  }

  function tossCoinsOnce() {
    const coins = [0, 1, 2].map(() => (cryptoRandomInt(2) === 0 ? 2 : 3));
    return { val: coins[0] + coins[1] + coins[2], coins };
  }

  function tossYarrowOnce() {
    const pool = [6, 7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8, 9, 9, 9];
    return { val: pool[cryptoRandomInt(16)], coins: null };
  }

  function renderIChingTray() {
    const tray = document.getElementById("ic-ritual-slots");
    const status = document.getElementById("ic-ritual-status");
    const throwBtn = document.getElementById("btn-ic-throw-one");
    if (!tray) return;

    const method = document.querySelector('input[name="ic_method"]:checked')?.value || "coins";
    const isManual = method === "manual";
    const manualWrap = document.getElementById("ic-manual-grid");
    const coinWrap = document.getElementById("ic-interactive-bar");
    if (manualWrap) manualWrap.classList.toggle("hidden", !isManual);
    if (coinWrap) coinWrap.classList.toggle("hidden", isManual);

    if (isManual) return;

    const labels = {
      6: "6 · Altes Yin ×",
      7: "7 · Junges Yang",
      8: "8 · Junges Yin",
      9: "9 · Altes Yang ○",
    };

    // Oben = Linie 6, unten = Linie 1
    let html = "";
    for (let pos = 6; pos >= 1; pos--) {
      const val = icState.thrownLines[pos - 1];
      const cls = val ? (val === 6 || val === 9 ? "ic-slot filled changing" : "ic-slot filled") : "ic-slot";
      const bar = !val
        ? `<span class="ic-bar-empty">Linie ${pos} ausstehend</span>`
        : val === 7 || val === 9
        ? `<span class="ic-bar-yang">${val === 9 ? "○" : ""}</span>`
        : `<span class="ic-bar-yin"><span></span>${val === 6 ? "×" : ""}<span></span></span>`;
      html += `
        <div class="${cls}">
          <span class="ic-slot-num">L${pos}</span>
          ${bar}
          <span class="ic-slot-lbl">${val ? labels[val] : "—"}</span>
        </div>`;
    }
    tray.innerHTML = html;

    const count = icState.thrownLines.length;
    if (throwBtn) {
      throwBtn.disabled = count >= 6;
      throwBtn.textContent =
        count >= 6
          ? "✓ Alle 6 Linien geworfen"
          : method === "yarrow"
          ? `🌿 Schafgarbe teilen (Linie ${count + 1}/6)`
          : `🪙 3 Münzen werfen (Linie ${count + 1}/6)`;
    }
    if (status) {
      if (count === 0) {
        status.textContent = "Wirf 6× von unten nach oben — oder nutze „Alle 6 sofort werfen“.";
      } else if (count < 6) {
        const coinTxt = icState.lastCoins
          ? ` · Münzen: ${icState.lastCoins.map((c) => (c === 3 ? "Kopf(3)" : "Zahl(2)")).join(" + ")}`
          : "";
        status.textContent = `Linie ${count} geworfen (Wert ${icState.thrownLines[count - 1]})${coinTxt} — noch ${6 - count} Würfe.`;
      } else {
        status.textContent = "Alle 6 Linien vollständig! Klicke auf „Orakel auswerten“ oder wirf neu.";
      }
    }
  }

  function initIChingControls(triggerCalculate) {
    document.querySelectorAll('input[name="ic_method"]').forEach((el) => {
      el.addEventListener("change", () => {
        icState.thrownLines = [];
        icState.lastCoins = null;
        renderIChingTray();
      });
    });

    document.getElementById("btn-ic-throw-one")?.addEventListener("click", () => {
      if (icState.thrownLines.length >= 6) return;
      const method = document.querySelector('input[name="ic_method"]:checked')?.value || "coins";
      const res = method === "yarrow" ? tossYarrowOnce() : tossCoinsOnce();
      icState.thrownLines.push(res.val);
      icState.lastCoins = res.coins;
      renderIChingTray();
      if (icState.thrownLines.length === 6 && typeof triggerCalculate === "function") {
        triggerCalculate();
      }
    });

    document.getElementById("btn-ic-throw-all")?.addEventListener("click", () => {
      const method = document.querySelector('input[name="ic_method"]:checked')?.value || "coins";
      icState.thrownLines = [];
      for (let i = 0; i < 6; i++) {
        const res = method === "yarrow" ? tossYarrowOnce() : tossCoinsOnce();
        icState.thrownLines.push(res.val);
        icState.lastCoins = res.coins;
      }
      renderIChingTray();
      if (typeof triggerCalculate === "function") triggerCalculate();
    });

    document.getElementById("btn-ic-reset")?.addEventListener("click", () => {
      icState.thrownLines = [];
      icState.lastCoins = null;
      renderIChingTray();
    });

    renderIChingTray();
  }

  function getIChingRequestPayload() {
    const method = document.querySelector('input[name="ic_method"]:checked')?.value || "coins";
    const question = (document.getElementById("ic-question")?.value || "").trim();
    if (method === "manual") {
      const lines = [1, 2, 3, 4, 5, 6].map((i) => Number(document.getElementById(`ic-manual-l${i}`)?.value || 7));
      return { method: "manual", lines, question };
    }
    if (icState.thrownLines.length === 6) {
      return { method, lines: [...icState.thrownLines], question };
    }
    // 1-Klick-Sofortwurf, wenn der Nutzer direkt „Berechnen“ klickt
    icState.thrownLines = [];
    for (let i = 0; i < 6; i++) {
      const res = method === "yarrow" ? tossYarrowOnce() : tossCoinsOnce();
      icState.thrownLines.push(res.val);
      icState.lastCoins = res.coins;
    }
    renderIChingTray();
    return { method, lines: [...icState.thrownLines], question };
  }

  function drawHexagramSvgBlock(cx, topY, binary, linesMeta, title, subtitle) {
    const w = 152;
    const h = 18;
    const gap = 14;
    let out = `<text x="${cx}" y="${topY - 26}" text-anchor="middle" fill="#e8cc92" font-size="14" font-weight="700" font-family="Cinzel, serif">${esc(title)}</text>`;
    out += `<text x="${cx}" y="${topY - 9}" text-anchor="middle" fill="#b5aa9a" font-size="10.5">${esc(subtitle)}</text>`;

    for (let i = 0; i < 6; i++) {
      // i=0 oben (Linie 6), i=5 unten (Linie 1)
      const lineIdx = 5 - i;
      const bit = binary[lineIdx];
      const lm = linesMeta ? linesMeta[lineIdx] : null;
      const changing = lm && lm.changing;
      const y = topY + 12 + i * (h + gap);
      const fill = changing ? (lm.value === 9 ? "#e8cc92" : "#d97a62") : "#d4b272";
      const x0 = cx - w / 2;

      if (bit === "1") {
        out += `<rect x="${x0}" y="${y}" width="${w}" height="${h}" rx="3" fill="${fill}" opacity="${changing ? 1 : 0.88}"/>`;
      } else {
        const seg = (w - 24) / 2;
        out += `<rect x="${x0}" y="${y}" width="${seg}" height="${h}" rx="3" fill="${fill}" opacity="${changing ? 1 : 0.88}"/>`;
        out += `<rect x="${x0 + seg + 24}" y="${y}" width="${seg}" height="${h}" rx="3" fill="${fill}" opacity="${changing ? 1 : 0.88}"/>`;
      }
      if (changing) {
        const mark = lm.value === 9 ? "○" : "×";
        out += `<text x="${x0 + w + 14}" y="${y + 14}" fill="${fill}" font-size="15" font-weight="700">${mark}</text>`;
      }
      out += `<text x="${x0 - 12}" y="${y + 13}" text-anchor="end" fill="#777168" font-size="9.5" font-family="JetBrains Mono, monospace">${lineIdx + 1}</text>`;
    }
    return out;
  }

  function renderIChing(payload) {
    const ic = payload.iching;
    if (!ic) return;
    const prim = ic.primary_hexagram;
    const rel = ic.relating_hexagram;
    const nuc = ic.nuclear_hexagram;

    document.getElementById("ic-heading").textContent =
      `I Ging · #${prim.number} ${prim.name_de} (${prim.chinese} · ${prim.pinyin})`;
    document.getElementById("ic-subheading").textContent =
      `${ic.method_label}` + (ic.question ? ` · Frage: „${ic.question}“` : "");

    const pills = [
      `Oben: ${prim.upper_trigram.symbol} ${prim.upper_trigram.name_de} (${prim.upper_trigram.element})`,
      `Unten: ${prim.lower_trigram.symbol} ${prim.lower_trigram.name_de} (${prim.lower_trigram.element})`,
      ic.has_changes
        ? `${ic.changing_lines.length} wandelnde Linie(n) → #${rel.number} ${rel.name_de}`
        : "Stabiles Hexagramm (keine Wandlung)",
      `Kern (Hu Gua): #${nuc.number} ${nuc.name_de}`,
    ];
    document.getElementById("ic-pills").innerHTML = pills
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("ic-hero-grid").innerHTML = `
      <div class="big-three-card">
        <span class="big-label">Haupt-Hexagramm (Ben Gua)</span>
        <strong class="big-value">${esc(prim.unicode)} #${prim.number} ${esc(prim.name_de)}</strong>
        <span class="big-sub">${esc(prim.chinese)} (${esc(prim.pinyin)}) · ${esc(prim.keywords.join(" · "))}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Ziel-Hexagramm (Zhi Gua)</span>
        <strong class="big-value" style="color:${rel ? "#79a885" : "#d4b272"};">${rel ? `${esc(rel.unicode)} #${rel.number} ${esc(rel.name_de)}` : "Ruhend in sich"}</strong>
        <span class="big-sub">${rel ? `${esc(rel.chinese)} (${esc(rel.pinyin)}) · ${esc(rel.keywords.join(" · "))}` : "Keine wandelnden Linien geworfen"}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Kern-Hexagramm (Hu Gua)</span>
        <strong class="big-value">${esc(nuc.unicode)} #${nuc.number} ${esc(nuc.name_de)}</strong>
        <span class="big-sub">Verborgene Dynamik: ${esc(nuc.keywords.join(" · "))}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Element-Dynamik (Ti / Yong)</span>
        <strong class="big-value">${esc(ic.ti_yong.relation)}</strong>
        <span class="big-sub">${esc(ic.ti_yong.summary)}</span>
      </div>
    `;

    // Hexagramm-Transformations-SVG
    const svg = document.getElementById("ic-hex-svg");
    if (svg) {
      let out = `<rect x="0" y="0" width="600" height="390" rx="14" fill="#14110e"/>`;
      if (rel) {
        out += drawHexagramSvgBlock(
          150,
          78,
          prim.binary,
          ic.lines,
          `#${prim.number} ${prim.name_de}`,
          `${prim.upper_trigram.symbol} ${prim.upper_trigram.name_de} über ${prim.lower_trigram.symbol} ${prim.lower_trigram.name_de}`
        );
        out += `
          <line x1="258" y1="184" x2="334" y2="184" stroke="#e8cc92" stroke-width="2" stroke-dasharray="4 4"/>
          <polygon points="342,184 330,177 330,191" fill="#e8cc92"/>
          <text x="300" y="168" text-anchor="middle" fill="#d4b272" font-size="10.5" font-family="Cinzel, serif">WANDLUNG</text>
          <text x="300" y="206" text-anchor="middle" fill="#b5aa9a" font-size="10">Linien: ${ic.changing_lines.map((c) => c.position).join(", ")}</text>
        `;
        out += drawHexagramSvgBlock(
          450,
          78,
          rel.binary,
          null,
          `#${rel.number} ${rel.name_de}`,
          `${rel.upper_trigram.symbol} ${rel.upper_trigram.name_de} über ${rel.lower_trigram.symbol} ${rel.lower_trigram.name_de}`
        );
      } else {
        out += drawHexagramSvgBlock(
          190,
          78,
          prim.binary,
          ic.lines,
          `#${prim.number} ${prim.name_de}`,
          `Stabil · ${prim.upper_trigram.symbol} über ${prim.lower_trigram.symbol}`
        );
        out += drawHexagramSvgBlock(
          425,
          78,
          nuc.binary,
          null,
          `Kern: #${nuc.number} ${nuc.name_de}`,
          `Hu Gua (Linien 2–5)`
        );
      }
      out += `<text x="300" y="362" text-anchor="middle" fill="#8d867b" font-size="10">○ = Altes Yang (9 → Yin) · × = Altes Yin (6 → Yang) · Linien von unten (1) nach oben (6)</text>`;
      svg.innerHTML = out;
    }

    const parts = [
      `
      <div class="compact-item">
        <strong>Urteil (Gua Ci) &amp; Bild (Xiang)</strong>
        <p style="margin:6px 0 4px;font-size:0.9rem;"><b>Urteil:</b> ${esc(prim.judgment)}</p>
        <p style="margin:0 0 4px;font-size:0.88rem;color:var(--text-secondary);"><b>Bild:</b> ${esc(prim.image)}</p>
        <p style="margin:0;font-size:0.88rem;color:var(--accent-bright);"><b>Rat:</b> ${esc(prim.advice)}</p>
      </div>`,
    ];

    if (ic.has_changes) {
      parts.push(
        `<div class="compact-item"><strong>Wandelnde Linien (${ic.changing_lines.length})</strong>` +
          ic.changing_lines
            .map(
              (c) => `
            <div style="margin-top:8px;padding-top:6px;border-top:1px solid rgba(212, 178, 114,0.16);">
              <span style="color:${c.value === 9 ? "#e8cc92" : "#d97a62"};font-weight:700;">Linie ${c.position} · ${esc(c.name)}</span>
              <div style="font-size:0.87rem;margin-top:2px;">${esc(c.text)}</div>
            </div>`
            )
            .join("") +
          `</div>`
      );
      parts.push(`
        <div class="compact-item">
          <strong>Ziel-Hexagramm: #${rel.number} ${esc(rel.name_de)} (${esc(rel.chinese)})</strong>
          <p style="margin:6px 0 4px;font-size:0.88rem;">${esc(rel.judgment)}</p>
          <p style="margin:0;font-size:0.86rem;color:var(--status-success);"><b>Perspektive:</b> ${esc(rel.advice)}</p>
        </div>
      `);
    } else {
      parts.push(`
        <div class="compact-item">
          <strong>Stabile Konstellation</strong>
          <p style="margin:6px 0 0;font-size:0.88rem;color:var(--text-secondary);">Keine Linie wandelt sich — die Kraft von #${prim.number} ${esc(prim.name_de)} wirkt unverändert und unmittelbar.</p>
        </div>
      `);
    }

    parts.push(`
      <div class="compact-item">
        <strong>Kern-Hexagramm (Hu Gua): #${nuc.number} ${esc(nuc.name_de)}</strong>
        <p style="margin:6px 0 0;font-size:0.86rem;color:var(--text-secondary);">${esc(nuc.advice)}</p>
      </div>
    `);
    document.getElementById("ic-details-list").innerHTML = parts.join("");
  }

  /* --------------------------------------------------------------------------
   * 4. Tarot (78 · RWS 1909) & Petit Lenormand (36 · Atelier-SVGs)
   * -------------------------------------------------------------------------- */
  const tlState = {
    deck: "tarot",
    spread: "three",
    pool: [],
    selected: [],
  };

  const TAROT_SPREAD_COUNTS = { daily: 1, three: 3, celtic_cross: 10 };
  const LENORMAND_SPREAD_COUNTS = { daily: 1, three: 3, five_cross: 5, nine_box: 9 };

  function shuffleArray(arr) {
    const a = [...arr];
    for (let i = a.length - 1; i > 0; i--) {
      const j = cryptoRandomInt(i + 1);
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function lenormandMotifSvg(motif) {
    const icons = {
      rider: `<path d="M18 46h28M22 46l4-10 8-3 7 6 3 7M31 24l4-5 5 2-2 6z"/><circle cx="24" cy="48" r="3"/><circle cx="42" cy="48" r="3"/>`,
      clover: `<circle cx="32" cy="24" r="6"/><circle cx="25" cy="31" r="6"/><circle cx="39" cy="31" r="6"/><circle cx="32" cy="38" r="6"/><path d="M32 39v13"/>`,
      ship: `<path d="M16 42h32l-4 7H20zM32 16v24M32 18l13 18H32zM30 22l-10 14h10z"/>`,
      house: `<polygon points="16,32 32,17 48,32"/><rect x="20" y="32" width="24" height="18"/><rect x="29" y="39" width="6" height="11"/>`,
      tree: `<circle cx="32" cy="25" r="10"/><circle cx="24" cy="31" r="7"/><circle cx="40" cy="31" r="7"/><path d="M32 34v18M28 52h8"/>`,
      clouds: `<path d="M20 42h25a7 7 0 0 0 1-14 10 10 0 0 0-19-2 8 8 0 0 0-7 16z"/>`,
      snake: `<path d="M22 48c0-6 18-6 18-13s-16-6-16-13 12-7 16-3"/><circle cx="39" cy="19" r="1.5" fill="#e8cc92"/>`,
      coffin: `<polygon points="26,16 38,16 43,27 37,51 27,51 21,27"/><line x1="32" y1="22" x2="32" y2="38"/><line x1="27" y1="27" x2="37" y2="27"/>`,
      bouquet: `<circle cx="32" cy="23" r="5"/><circle cx="23" cy="28" r="5"/><circle cx="41" cy="28" r="5"/><path d="M26 34l6 17 6-17M24 41h16"/>`,
      scythe: `<path d="M20 49l18-30c8 2 12 7 12 13-6-4-12-5-17-4"/>`,
      whip: `<path d="M20 48L44 18M24 18l20 30"/>`,
      birds: `<path d="M18 30c4-6 10-6 14 0 4-6 10-6 14 0"/><path d="M22 42c3-5 8-5 11 0 3-5 8-5 11 0"/>`,
      child: `<circle cx="32" cy="22" r="5"/><path d="M22 48c0-9 4-15 10-15s10 6 10 15M26 27l-5 8M38 27l5 8"/>`,
      fox: `<polygon points="20,21 27,29 37,29 44,21 41,38 32,48 23,38"/><circle cx="28" cy="34" r="1.2" fill="#e8cc92"/><circle cx="36" cy="34" r="1.2" fill="#e8cc92"/>`,
      bear: `<circle cx="22" cy="22" r="4"/><circle cx="42" cy="22" r="4"/><circle cx="32" cy="34" r="12"/><circle cx="28" cy="32" r="1.3" fill="#e8cc92"/><circle cx="36" cy="32" r="1.3" fill="#e8cc92"/><ellipse cx="32" cy="38" rx="4" ry="3"/>`,
      stars: `<polygon points="32,14 35,25 46,25 37,31 40,42 32,35 24,42 27,31 18,25 29,25"/><circle cx="19" cy="18" r="1.3" fill="#e8cc92"/><circle cx="46" cy="45" r="1.3" fill="#e8cc92"/>`,
      stork: `<path d="M18 46h28M30 46V32l12-10-4-4-10 8-8-3 8 9"/>`,
      dog: `<path d="M20 46V32l5-10 7 4 7-4 5 10v14M27 36h10"/>`,
      tower: `<rect x="24" y="20" width="16" height="30"/><path d="M22 20h20M24 16h4v4M30 16h4v4M36 16h4v4M30 42h4v8"/>`,
      garden: `<circle cx="32" cy="33" r="13"/><path d="M32 20v26M19 33h26M23 24l18 18M41 24L23 42"/>`,
      mountain: `<polygon points="14,49 28,22 36,35 42,26 50,49"/>`,
      roads: `<path d="M28 50V35l-11-15M36 50V35l11-15"/>`,
      mice: `<ellipse cx="30" cy="37" rx="11" ry="7"/><circle cx="40" cy="31" r="3.5"/><path d="M19 38c-4 1-6 5-3 9"/>`,
      heart: `<path d="M32 48s-14-9-14-19a8 8 0 0 1 14-5 8 8 0 0 1 14 5c0 10-14 19-14 19z"/>`,
      ring: `<circle cx="32" cy="36" r="11"/><polygon points="32,17 37,23 32,26 27,23"/>`,
      book: `<path d="M18 22h14v26H18zM32 22h14v26H32zM22 28h6M36 28h6M22 34h6M36 34h6"/>`,
      letter: `<rect x="16" y="22" width="32" height="22" rx="2"/><path d="M16 24l16 12 16-12"/>`,
      man: `<circle cx="32" cy="23" r="6"/><path d="M20 49c0-9 5-15 12-15s12 6 12 15"/>`,
      woman: `<circle cx="32" cy="23" r="6"/><polygon points="20,49 32,31 44,49"/>`,
      lilies: `<path d="M32 17c5 8 5 16 0 22-5-6-5-14 0-22zM32 39c-8-4-13-10-13-16 6 2 10 7 13 16zM32 39c8-4 13-10 13-16-6 2-10 7-13 16zM32 39v12"/>`,
      sun: `<circle cx="32" cy="33" r="8"/><path d="M32 16v5M32 45v5M15 33h5M44 33h5M20 21l3.5 3.5M40.5 41.5L44 45M44 21l-3.5 3.5M23.5 41.5L20 45"/>`,
      moon: `<path d="M38 19a14 14 0 1 0 0 28 11 11 0 0 1 0-28z"/>`,
      key: `<circle cx="25" cy="27" r="7"/><path d="M31 31l14 14M38 40l4-4M42 44l4-4"/>`,
      fish: `<path d="M17 33c7-9 18-9 25 0-7 9-18 9-25 0zM42 33l7-6v12z"/><circle cx="23" cy="32" r="1.3" fill="#e8cc92"/>`,
      anchor: `<circle cx="32" cy="20" r="3.5"/><path d="M32 23.5V48M24 29h16M18 39c2 6 7 9 14 9s12-3 14-9"/>`,
      cross: `<path d="M32 16v34M21 26h22"/>`,
    };
    const path = icons[motif] || icons.stars;
    return `
      <svg viewBox="0 0 64 64" class="leno-motif-svg" aria-hidden="true">
        <rect x="4" y="4" width="56" height="56" rx="8" fill="#14110e" stroke="rgba(212, 178, 114,0.42)" stroke-width="1.2"/>
        <g fill="none" stroke="#e8cc92" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${path}</g>
      </svg>`;
  }

  function getTarotLenormandMaxNeeded() {
    const map = tlState.deck === "tarot" ? TAROT_SPREAD_COUNTS : LENORMAND_SPREAD_COUNTS;
    return map[tlState.spread] || 3;
  }

  function resetTarotLenormandDeck() {
    const size = tlState.deck === "tarot" ? 78 : 36;
    tlState.pool = shuffleArray(Array.from({ length: size }, (_, i) => i));
    tlState.selected = [];
    renderTarotFan();
  }

  function syncSpreadOptionsForDeck() {
    const spreadSel = document.getElementById("tl-spread");
    const revWrap = document.getElementById("tl-reversed-wrap");
    if (!spreadSel) return;
    const isTarot = tlState.deck === "tarot";
    if (revWrap) revWrap.classList.toggle("hidden", !isTarot);

    const options = isTarot
      ? [
          ["daily", "Tageskarte (1)"],
          ["three", "3er-Legung (Vergangenheit · Gegenwart · Zukunft)"],
          ["celtic_cross", "Keltisches Kreuz (10 Karten)"],
        ]
      : [
          ["daily", "Tageskarte (1)"],
          ["three", "3er-Legung (Impuls · Kern · Ausgang)"],
          ["five_cross", "5er-Kreuz (Thema · Einflüsse · Basis)"],
          ["nine_box", "3×3-Tafel (9 Karten + Quintessenz)"],
        ];
    const currentVal = spreadSel.value;
    spreadSel.innerHTML = options.map(([v, lbl]) => `<option value="${v}">${lbl}</option>`).join("");
    if (options.some(([v]) => v === currentVal)) {
      spreadSel.value = currentVal;
    } else {
      spreadSel.value = "three";
    }
    tlState.spread = spreadSel.value;
  }

  function renderTarotFan() {
    const fanEl = document.getElementById("tl-card-fan");
    const statusEl = document.getElementById("tl-fan-status");
    if (!fanEl) return;
    const needed = getTarotLenormandMaxNeeded();
    const chosenCount = tlState.selected.length;

    // Zeige kompakten Fächer aus 24 gemischten verdeckten Karten (aus dem vollständigen 78er/36er-Stapel)
    const displaySlots = Math.min(24, tlState.pool.length);
    let html = "";
    for (let i = 0; i < displaySlots; i++) {
      const cardId = tlState.pool[i];
      const isPicked = tlState.selected.includes(cardId);
      const pickOrder = tlState.selected.indexOf(cardId) + 1;
      html += `
        <button type="button" class="fan-card-back${isPicked ? " picked" : ""}" data-card-id="${cardId}" ${isPicked || chosenCount >= needed ? "disabled" : ""} title="Verdeckte Karte ziehen">
          <span class="fan-card-sigil">${isPicked ? `#${pickOrder}` : "✦"}</span>
        </button>`;
    }
    fanEl.innerHTML = html;

    fanEl.querySelectorAll(".fan-card-back").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cid = Number(btn.dataset.cardId);
        if (tlState.selected.includes(cid) || tlState.selected.length >= needed) return;
        tlState.selected.push(cid);
        renderTarotFan();
        if (tlState.selected.length === needed && typeof tlState.onReady === "function") {
          tlState.onReady();
        }
      });
    });

    if (statusEl) {
      if (chosenCount === 0) {
        statusEl.textContent = `Ziehe verdeckt ${needed} Karte(n) aus dem gemischten ${tlState.deck === "tarot" ? "78er" : "36er"}-Stapel — oder klicke „⚡ Sofort ziehen“.`;
      } else if (chosenCount < needed) {
        statusEl.textContent = `${chosenCount} von ${needed} Karten gewählt — wähle noch ${needed - chosenCount}.`;
      } else {
        statusEl.textContent = `Alle ${needed} Karten gewählt! Auslage wird ausgewertet.`;
      }
    }
  }

  function initTarotLenormandControls(triggerCalculate) {
    tlState.onReady = triggerCalculate;
    document.querySelectorAll('input[name="tl_deck"]').forEach((el) => {
      el.addEventListener("change", () => {
        tlState.deck = el.value;
        syncSpreadOptionsForDeck();
        resetTarotLenormandDeck();
      });
    });
    document.getElementById("tl-spread")?.addEventListener("change", (e) => {
      tlState.spread = e.target.value;
      tlState.selected = [];
      renderTarotFan();
    });
    document.getElementById("btn-tl-shuffle")?.addEventListener("click", () => resetTarotLenormandDeck());
    document.getElementById("btn-tl-instant")?.addEventListener("click", () => {
      const needed = getTarotLenormandMaxNeeded();
      tlState.pool = shuffleArray(Array.from({ length: tlState.deck === "tarot" ? 78 : 36 }, (_, i) => i));
      tlState.selected = tlState.pool.slice(0, needed);
      renderTarotFan();
      if (typeof triggerCalculate === "function") triggerCalculate();
    });

    const tyInput = document.getElementById("tl-target-year");
    if (tyInput && !tyInput.value) tyInput.value = new Date().getFullYear();

    syncSpreadOptionsForDeck();
    resetTarotLenormandDeck();
  }

  function getTarotLenormandPayload() {
    const deck = document.querySelector('input[name="tl_deck"]:checked')?.value || "tarot";
    const spread = document.getElementById("tl-spread")?.value || "three";
    const question = (document.getElementById("tl-question")?.value || "").trim();
    const allowReversed = Boolean(document.getElementById("tl-allow-reversed")?.checked);
    const needed = (deck === "tarot" ? TAROT_SPREAD_COUNTS : LENORMAND_SPREAD_COUNTS)[spread] || 3;

    if (tlState.selected.length !== needed) {
      tlState.pool = shuffleArray(Array.from({ length: deck === "tarot" ? 78 : 36 }, (_, i) => i));
      tlState.selected = tlState.pool.slice(0, needed);
      renderTarotFan();
    }

    const drawnReversed =
      deck === "tarot" && allowReversed
        ? tlState.selected.map(() => cryptoRandomInt(100) < 25)
        : tlState.selected.map(() => false);

    // Optional Geburtsdaten (zuerst aus Tarot-Panel, sonst Fallback auf Hauptformular falls gefüllt)
    const bDay = document.getElementById("tl-birth-day")?.value.trim() || document.getElementById("day-input")?.value.trim();
    const bMonth = document.getElementById("tl-birth-month")?.value.trim() || document.getElementById("month-input")?.value.trim();
    const bYear = document.getElementById("tl-birth-year")?.value.trim() || document.getElementById("year-input")?.value.trim();
    const hasBirth = Boolean(bDay && bMonth && bYear);

    return {
      deck,
      spread,
      question,
      allow_reversed: allowReversed,
      drawn_indices: [...tlState.selected],
      drawn_reversed: drawnReversed,
      birth_day: hasBirth ? Number(bDay) : null,
      birth_month: hasBirth ? Number(bMonth) : null,
      birth_year: hasBirth ? Number(bYear) : null,
      target_year: Number(document.getElementById("tl-target-year")?.value) || null,
    };
  }

  function renderSingleCardTile(c, deck, extraCls = "") {
    const revCls = c.reversed ? " is-reversed" : "";
    if (deck === "tarot") {
      return `
        <article class="oracle-card-tile tarot-tile ${extraCls}">
          <div class="oracle-card-pos">${esc(c.role)}</div>
          <div class="oracle-card-img-wrap${revCls}">
            <img src="${esc(c.image)}" alt="${esc(c.name)}" loading="lazy"/>
          </div>
          <div class="oracle-card-meta">
            <strong>${esc(c.name)}${c.reversed ? " (U)" : ""}</strong>
            <span class="muted">${esc(c.element)} · ${esc(c.astro)}</span>
          </div>
        </article>`;
    }
    const polCol = c.polarity === "positiv" ? "#79a885" : c.polarity === "kritisch" ? "#d97a62" : "#d4b272";
    return `
      <article class="oracle-card-tile leno-tile ${extraCls}">
        <div class="oracle-card-pos">${esc(c.role)}</div>
        <div class="leno-card-frame">
          <div class="leno-card-top">
            <span class="leno-num">${c.number}</span>
            <span class="leno-skat">${esc(c.skat)}</span>
          </div>
          ${lenormandMotifSvg(c.motif)}
          <div class="leno-card-title" style="color:${polCol};">${esc(c.name)}</div>
        </div>
        <div class="oracle-card-meta">
          <span class="muted">${esc((c.keywords || []).join(" · "))}</span>
        </div>
      </article>`;
  }

  function renderTarotLenormand(payload) {
    const tl = payload.tarot_lenormand;
    if (!tl) return;
    const isTarot = tl.deck === "tarot";
    const deckTitle = isTarot ? "Tarot (78 Karten · RWS)" : "Petit Lenormand (36 Karten)";

    document.getElementById("tl-heading").textContent = `${deckTitle} · ${tl.spread === "celtic_cross" ? "Keltisches Kreuz" : tl.spread === "nine_box" ? "3×3-Tafel" : tl.spread === "five_cross" ? "5er-Kreuz" : tl.spread === "daily" ? "Tageskarte" : "3er-Legung"}`;
    document.getElementById("tl-subheading").textContent =
      (tl.question ? `Frage: „${tl.question}“` : "Moment-Befragung ohne spezifische Frage") +
      ` · ${tl.cards.length} gezogene Karte(n)`;

    const pills = isTarot
      ? [
          `Große Arkana: ${tl.summary.major_arcana_count}`,
          `Dominant: ${tl.summary.dominant_element}`,
          ...Object.entries(tl.summary.element_balance).map(([k, v]) => `${k}: ${v}`),
        ]
      : [
          `Quintessenz: #${tl.summary.quintessence_card.number} ${tl.summary.quintessence_card.name}`,
          `Positiv: ${tl.summary.polarity_counts.positiv}`,
          `Neutral: ${tl.summary.polarity_counts.neutral}`,
          `Kritisch: ${tl.summary.polarity_counts.kritisch}`,
        ];
    document.getElementById("tl-pills").innerHTML = pills.map((p) => `<span class="axis-badge">${esc(p)}</span>`).join("");

    // Auslage rendern
    const board = document.getElementById("tl-spread-board");
    if (board) {
      if (isTarot && tl.spread === "celtic_cross" && tl.cards.length === 10) {
        const c = tl.cards;
        board.className = "tl-spread-board celtic-cross-board";
        board.innerHTML = `
          <div class="cc-cross-area">
            <div class="cc-slot cc-top">${renderSingleCardTile(c[4], "tarot", "cc-mini")}</div>
            <div class="cc-slot cc-left">${renderSingleCardTile(c[3], "tarot", "cc-mini")}</div>
            <div class="cc-slot cc-center">
              ${renderSingleCardTile(c[0], "tarot", "cc-mini cc-base")}
              ${renderSingleCardTile(c[1], "tarot", "cc-mini cc-crossing")}
            </div>
            <div class="cc-slot cc-right">${renderSingleCardTile(c[5], "tarot", "cc-mini")}</div>
            <div class="cc-slot cc-bottom">${renderSingleCardTile(c[2], "tarot", "cc-mini")}</div>
          </div>
          <div class="cc-staff-area">
            ${[c[9], c[8], c[7], c[6]].map((card) => renderSingleCardTile(card, "tarot", "cc-mini")).join("")}
          </div>`;
      } else if (!isTarot && tl.spread === "nine_box" && tl.cards.length === 9) {
        board.className = "tl-spread-board leno-nine-board";
        board.innerHTML = tl.cards.map((c) => renderSingleCardTile(c, "lenormand")).join("");
      } else if (!isTarot && tl.spread === "five_cross" && tl.cards.length === 5) {
        const c = tl.cards;
        board.className = "tl-spread-board leno-five-board";
        board.innerHTML = `
          <div class="l5-top">${renderSingleCardTile(c[3], "lenormand")}</div>
          <div class="l5-left">${renderSingleCardTile(c[1], "lenormand")}</div>
          <div class="l5-center">${renderSingleCardTile(c[0], "lenormand")}</div>
          <div class="l5-right">${renderSingleCardTile(c[2], "lenormand")}</div>
          <div class="l5-bottom">${renderSingleCardTile(c[4], "lenormand")}</div>`;
      } else {
        board.className = `tl-spread-board ${tl.cards.length === 1 ? "single-board" : "row-board"}`;
        board.innerHTML = tl.cards.map((c) => renderSingleCardTile(c, tl.deck)).join("");
      }
    }

    // Details & Positionen
    const detailHtml = tl.cards.map(
      (c) => `
      <div class="compact-item">
        <strong>${esc(c.role)} — ${esc(c.name)}${c.reversed ? " (Umgekehrt)" : ""}</strong>
        <div class="muted" style="font-size:0.8rem;margin-top:2px;">${esc(c.hint)}</div>
        <p style="margin:5px 0 0;font-size:0.87rem;">${esc(c.active_meaning)}</p>
      </div>`
    );
    if (!isTarot && tl.summary.quintessence_card) {
      const q = tl.summary.quintessence_card;
      detailHtml.push(`
        <div class="compact-item">
          <strong>Quintessenz-Karte: #${q.number} ${esc(q.name)} (${esc(q.skat)})</strong>
          <p style="margin:5px 0 0;font-size:0.86rem;color:var(--accent-primary);">${esc(q.meaning)}</p>
        </div>`);
    }
    document.getElementById("tl-details-list").innerHTML = detailHtml.join("");

    // Persönliche Tarot-Geburts- & Jahreskarte
    const pPanel = document.getElementById("tl-personal-panel");
    const pGrid = document.getElementById("tl-personal-grid");
    if (pPanel && pGrid) {
      if (tl.personal_tarot) {
        const pt = tl.personal_tarot;
        pPanel.classList.remove("hidden");
        pGrid.innerHTML = [
          ["Persönlichkeitskarte (Geburts-Essenz)", pt.personality_card],
          ["Seelenkarte (Innerer Kern)", pt.soul_card],
          [`Jahreskarte ${pt.target_year} (Aktueller Zyklus)`, pt.year_card],
        ]
          .map(
            ([label, card]) => `
            <div class="personal-arcana-card">
              <img src="${esc(card.image)}" alt="${esc(card.name)}"/>
              <div>
                <span class="big-label">${esc(label)}</span>
                <strong style="display:block;margin:2px 0;">${esc(card.roman)} · ${esc(card.name)}</strong>
                <span class="muted" style="font-size:0.8rem;">${esc(card.element)} · ${esc(card.astro)}</span>
                <p style="margin:4px 0 0;font-size:0.83rem;">${esc(card.meaning)}</p>
              </div>
            </div>`
          )
          .join("");
      } else {
        pPanel.classList.add("hidden");
      }
    }
  }

  /* --------------------------------------------------------------------------
   * 5. Westlich-Arabische Geomantie (Ilm al-Raml)
   * -------------------------------------------------------------------------- */
  const gmState = {
    rows: Array(16).fill(0),
  };

  function renderGeomancyPad() {
    const pad = document.getElementById("gm-sand-pad");
    const status = document.getElementById("gm-pad-status");
    if (!pad) return;

    const groups = ["Mutter I", "Mutter II", "Mutter III", "Mutter IV"];
    let html = "";
    for (let m = 0; m < 4; m++) {
      html += `<div class="gm-mother-group"><span class="gm-mother-title">${groups[m]}</span>`;
      for (let l = 0; l < 4; l++) {
        const idx = m * 4 + l;
        const cnt = gmState.rows[idx];
        const parity = cnt === 0 ? "—" : cnt % 2 === 1 ? "• (1)" : "•• (2)";
        html += `
          <button type="button" class="gm-sand-row${cnt > 0 ? " active" : ""}" data-row="${idx}">
            <span class="gm-row-idx">R${idx + 1}</span>
            <span class="gm-row-dots">${cnt > 0 ? "•".repeat(Math.min(cnt, 16)) : "Tippen zum Punktieren"}</span>
            <span class="gm-row-parity">${parity}</span>
          </button>`;
      }
      html += `</div>`;
    }
    pad.innerHTML = html;

    pad.querySelectorAll(".gm-sand-row").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.row);
        gmState.rows[idx] = gmState.rows[idx] === 0 ? 5 + cryptoRandomInt(7) : gmState.rows[idx] + 1;
        renderGeomancyPad();
      });
    });

    const filled = gmState.rows.filter((v) => v > 0).length;
    if (status) {
      status.textContent =
        filled === 16
          ? "Alle 16 Reihen punktiert! Klicke auf „Orakel auswerten“."
          : `${filled}/16 Sand-Reihen punktiert — tippe jede Reihe an oder nutze „⚡ Sofort punktieren“.`;
    }
  }

  function initGeomancyControls(triggerCalculate) {
    document.getElementById("btn-gm-instant")?.addEventListener("click", () => {
      gmState.rows = Array.from({ length: 16 }, () => 5 + cryptoRandomInt(12));
      renderGeomancyPad();
      if (typeof triggerCalculate === "function") triggerCalculate();
    });
    document.getElementById("btn-gm-reset")?.addEventListener("click", () => {
      gmState.rows = Array(16).fill(0);
      renderGeomancyPad();
    });
    renderGeomancyPad();
  }

  function getGeomancyPayload() {
    const question = (document.getElementById("gm-question")?.value || "").trim();
    const questionHouse = Number(document.getElementById("gm-house")?.value || 7);
    if (gmState.rows.some((v) => v < 1)) {
      gmState.rows = Array.from({ length: 16 }, () => 5 + cryptoRandomInt(12));
      renderGeomancyPad();
    }
    return { rows: [...gmState.rows], question, question_house: questionHouse };
  }

  function drawGeomancyFigureDots(cx, topY, lines, color = "#e8cc92", spacingY = 10) {
    let out = "";
    lines.forEach((val, idx) => {
      const y = topY + idx * spacingY;
      if (val === 1) {
        out += `<circle cx="${cx}" cy="${y}" r="2.6" fill="${color}"/>`;
      } else {
        out += `<circle cx="${cx - 6}" cy="${y}" r="2.6" fill="${color}"/><circle cx="${cx + 6}" cy="${y}" r="2.6" fill="${color}"/>`;
      }
    });
    return out;
  }

  function renderGeomancy(payload) {
    const gm = payload.geomancy;
    if (!gm) return;
    const judge = gm.judge;
    const rw = gm.right_witness;
    const lw = gm.left_witness;

    document.getElementById("gm-heading").textContent = `Ilm al-Raml · Richter: ${judge.name_de} (${judge.latin})`;
    document.getElementById("gm-subheading").textContent =
      (gm.question ? `Frage: „${gm.question}“ · ` : "") +
      `Fragehaus ${gm.question_house} (${gm.question_house_meta.name}) · Perfektion: ${gm.perfection.type}`;

    document.getElementById("gm-pills").innerHTML = [
      `Richter: ${judge.name_de} (${judge.quality})`,
      `Element: ${judge.element}`,
      `Via Puncti: ${gm.via_puncti.join(" → ")}`,
      `Versöhner: ${gm.reconciler.name_de}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("gm-hero-grid").innerHTML = `
      <div class="big-three-card">
        <span class="big-label">Rechter Zeuge (Pos. 13)</span>
        <strong class="big-value">${esc(rw.name_de)}</strong>
        <span class="big-sub">${esc(rw.latin)} (${esc(rw.arabic)}) · ${esc(rw.element)}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Linker Zeuge (Pos. 14)</span>
        <strong class="big-value">${esc(lw.name_de)}</strong>
        <span class="big-sub">${esc(lw.latin)} (${esc(lw.arabic)}) · ${esc(lw.element)}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Richter / Judex (Pos. 15)</span>
        <strong class="big-value" style="color:${ratingColor(judge.quality)};">${esc(judge.name_de)}</strong>
        <span class="big-sub">${esc(judge.latin)} · ${esc(judge.quality)}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">12-Häuser-Perfektion (H1 ↔ H${gm.question_house})</span>
        <strong class="big-value" style="color:${gm.perfection.favorable ? "#79a885" : "#d97a62"};">${esc(gm.perfection.type.split(" (")[0])}</strong>
        <span class="big-sub">${esc(gm.perfection.summary)}</span>
      </div>
    `;

    // Schildchart SVG (klassisch von rechts nach links für Mütter/Töchter: 4..1, 8..5)
    const svg = document.getElementById("gm-shield-svg");
    if (svg) {
      const viaSet = new Set(gm.via_puncti || []);
      let out = `
        <rect x="0" y="0" width="660" height="470" rx="14" fill="#14110e"/>
        <text x="330" y="22" text-anchor="middle" fill="#d4b272" font-size="11" letter-spacing="2" font-family="Cinzel, serif">GEOMANTISCHES SCHILDCHART (VON RECHTS NACH LINKS)</text>
      `;

      // Reihe 1: Pos 8..1 (T4..T1 | M4..M1)
      const topOrder = [7, 6, 5, 4, 3, 2, 1, 0];
      topOrder.forEach((sIdx, col) => {
        const fig = gm.shield[sIdx];
        const x = 18 + col * 78;
        const y = 38;
        const inVia = viaSet.has(fig.position);
        out += `
          <rect x="${x}" y="${y}" width="72" height="96" rx="7" fill="${inVia ? "rgba(212, 178, 114,0.12)" : "#1a1713"}" stroke="${inVia ? "#e8cc92" : "rgba(212, 178, 114,0.3)"}"/>
          <text x="${x + 36}" y="${y + 15}" text-anchor="middle" fill="#8e8374" font-size="9">${fig.position <= 4 ? `M${fig.position}` : `T${fig.position - 4}`}</text>
          ${drawGeomancyFigureDots(x + 36, y + 31, fig.lines, inVia ? "#e8cc92" : "#d4b272", 11)}
          <text x="${x + 36}" y="${y + 84}" text-anchor="middle" fill="#ddd5c7" font-size="8.5">${esc(fig.latin.slice(0, 11))}</text>
        `;
      });

      // Reihe 2: Pos 12..9 (N4..N1)
      [11, 10, 9, 8].forEach((sIdx, col) => {
        const fig = gm.shield[sIdx];
        const x = 18 + col * 156;
        const y = 148;
        const inVia = viaSet.has(fig.position);
        out += `
          <rect x="${x}" y="${y}" width="150" height="86" rx="7" fill="${inVia ? "rgba(212, 178, 114,0.12)" : "#1a1713"}" stroke="${inVia ? "#e8cc92" : "rgba(212, 178, 114,0.3)"}"/>
          <text x="${x + 12}" y="${y + 18}" fill="#8e8374" font-size="9.5">Nichte ${fig.position - 8}</text>
          <text x="${x + 75}" y="${y + 74}" text-anchor="middle" fill="#f4efe6" font-size="10">${esc(fig.name_de)}</text>
          ${drawGeomancyFigureDots(x + 75, y + 23, fig.lines, inVia ? "#e8cc92" : "#d4b272", 10)}
        `;
      });

      // Reihe 3: Zeugen (Pos 14 Links, Pos 13 Rechts)
      [13, 12].forEach((sIdx, col) => {
        const fig = gm.shield[sIdx];
        const x = 18 + col * 312;
        const y = 248;
        const inVia = viaSet.has(fig.position);
        out += `
          <rect x="${x}" y="${y}" width="306" height="88" rx="8" fill="${inVia ? "rgba(212, 178, 114,0.12)" : "#1a1713"}" stroke="${inVia ? "#e8cc92" : "rgba(212, 178, 114,0.35)"}"/>
          <text x="${x + 14}" y="${y + 20}" fill="#d4b272" font-size="10">${esc(fig.role)}</text>
          <text x="${x + 153}" y="${y + 76}" text-anchor="middle" fill="#f4efe6" font-size="11">${esc(fig.name_de)} (${esc(fig.latin)})</text>
          ${drawGeomancyFigureDots(x + 153, y + 24, fig.lines, "#e8cc92", 10)}
        `;
      });

      // Reihe 4: Richter (Pos 15) & Versöhner (Pos 16)
      [
        { fig: gm.judge, x: 140, w: 260, col: ratingColor(gm.judge.quality) },
        { fig: gm.reconciler, x: 416, w: 226, col: "#d4b272" },
      ].forEach(({ fig, x, w, col }) => {
        const y = 352;
        out += `
          <rect x="${x}" y="${y}" width="${w}" height="100" rx="9" fill="#17151d" stroke="${col}" stroke-width="1.5"/>
          <text x="${x + w / 2}" y="${y + 18}" text-anchor="middle" fill="${col}" font-size="10.5" font-weight="700">${esc(fig.role)}</text>
          ${drawGeomancyFigureDots(x + w / 2, y + 32, fig.lines, col, 11)}
          <text x="${x + w / 2}" y="${y + 88}" text-anchor="middle" fill="#f4efe6" font-size="11.5" font-weight="700">${esc(fig.name_de)} · ${esc(fig.latin)}</text>
        `;
      });
      svg.innerHTML = out;
    }

    document.getElementById("gm-houses-list").innerHTML = gm.houses
      .map(
        (h) => `
        <div class="compact-item" style="${h.is_question_house ? "border-color:#e8cc92;background:rgba(212, 178, 114,0.08);" : ""}">
          <strong>Haus ${h.house} · ${esc(h.house_name)}${h.is_question_house ? " ★ (Fragehaus)" : ""}</strong>
          <div style="margin-top:4px;font-size:0.86rem;"><b>${esc(h.figure.name_de)}</b> (${esc(h.figure.latin)}, ${esc(h.figure.element)})</div>
          <div class="muted" style="font-size:0.81rem;">${esc(h.figure.meaning)}</div>
        </div>`
      )
      .join("");
  }

  /* --------------------------------------------------------------------------
   * 6. Keltisches Ogham- & Nordisches Runen-Orakel
   * -------------------------------------------------------------------------- */
  const ogState = {
    tradition: "runes",
    count: 3,
    includeForfeda: false,
    pool: [],
    selected: [],
  };

  function getOghamPoolSize() {
    if (ogState.tradition === "runes") return 24;
    return ogState.includeForfeda ? 25 : 20;
  }

  function resetOghamPool() {
    ogState.pool = shuffleArray(Array.from({ length: getOghamPoolSize() }, (_, i) => i));
    ogState.selected = [];
    renderOghamTray();
  }

  function renderOghamTray() {
    const tray = document.getElementById("og-stones-tray");
    const status = document.getElementById("og-tray-status");
    const forfedaWrap = document.getElementById("og-forfeda-wrap");
    const revWrap = document.getElementById("og-reversed-wrap");
    if (forfedaWrap) forfedaWrap.classList.toggle("hidden", ogState.tradition !== "ogham");
    if (revWrap) revWrap.classList.toggle("hidden", ogState.tradition !== "runes");
    if (!tray) return;

    const needed = ogState.count;
    let html = "";
    ogState.pool.forEach((idx) => {
      const picked = ogState.selected.includes(idx);
      const order = ogState.selected.indexOf(idx) + 1;
      html += `
        <button type="button" class="rune-bag-stone${picked ? " picked" : ""}" data-idx="${idx}" ${picked || ogState.selected.length >= needed ? "disabled" : ""}>
          <span>${picked ? `#${order}` : ogState.tradition === "runes" ? "ᛟ" : "᚛"}</span>
        </button>`;
    });
    tray.innerHTML = html;

    tray.querySelectorAll(".rune-bag-stone").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.idx);
        if (ogState.selected.includes(idx) || ogState.selected.length >= needed) return;
        ogState.selected.push(idx);
        renderOghamTray();
        if (ogState.selected.length === needed && typeof ogState.onReady === "function") {
          ogState.onReady();
        }
      });
    });

    if (status) {
      status.textContent =
        ogState.selected.length >= needed
          ? `Alle ${needed} Zeichen gewählt! Orakel wird ausgewertet.`
          : `Wähle verdeckt ${needed} ${ogState.tradition === "runes" ? "Runensteine" : "Ogham-Hölzer"} (${ogState.selected.length}/${needed}) — oder klicke „⚡ Sofort ziehen“.`;
    }
  }

  function initOghamRunesControls(triggerCalculate) {
    ogState.onReady = triggerCalculate;
    document.querySelectorAll('input[name="og_tradition"]').forEach((el) => {
      el.addEventListener("change", () => {
        ogState.tradition = el.value;
        resetOghamPool();
      });
    });
    document.querySelectorAll('input[name="og_count"]').forEach((el) => {
      el.addEventListener("change", () => {
        ogState.count = Number(el.value) || 3;
        ogState.selected = [];
        renderOghamTray();
      });
    });
    document.getElementById("og-include-forfeda")?.addEventListener("change", (e) => {
      ogState.includeForfeda = e.target.checked;
      resetOghamPool();
    });
    document.getElementById("btn-og-shuffle")?.addEventListener("click", () => resetOghamPool());
    document.getElementById("btn-og-instant")?.addEventListener("click", () => {
      ogState.pool = shuffleArray(Array.from({ length: getOghamPoolSize() }, (_, i) => i));
      ogState.selected = ogState.pool.slice(0, ogState.count);
      renderOghamTray();
      if (typeof triggerCalculate === "function") triggerCalculate();
    });
    resetOghamPool();
  }

  function getOghamRunesPayload() {
    const tradition = document.querySelector('input[name="og_tradition"]:checked')?.value || "runes";
    const count = Number(document.querySelector('input[name="og_count"]:checked')?.value || 3);
    const includeForfeda = Boolean(document.getElementById("og-include-forfeda")?.checked);
    const allowReversed = Boolean(document.getElementById("og-allow-reversed")?.checked);
    const question = (document.getElementById("og-question")?.value || "").trim();

    if (ogState.selected.length !== count) {
      ogState.pool = shuffleArray(Array.from({ length: getOghamPoolSize() }, (_, i) => i));
      ogState.selected = ogState.pool.slice(0, count);
      renderOghamTray();
    }
    const drawnReversed =
      tradition === "runes" && allowReversed
        ? ogState.selected.map(() => cryptoRandomInt(100) < 25)
        : ogState.selected.map(() => false);

    const bDay = document.getElementById("og-birth-day")?.value.trim() || document.getElementById("day-input")?.value.trim();
    const bMonth = document.getElementById("og-birth-month")?.value.trim() || document.getElementById("month-input")?.value.trim();
    const bYear = document.getElementById("og-birth-year")?.value.trim() || document.getElementById("year-input")?.value.trim();
    const hasBirth = Boolean(bDay && bMonth && bYear);

    return {
      tradition,
      count,
      include_forfeda: includeForfeda,
      allow_reversed: allowReversed,
      drawn_indices: [...ogState.selected],
      drawn_reversed: drawnReversed,
      question,
      birth_day: hasBirth ? Number(bDay) : null,
      birth_month: hasBirth ? Number(bMonth) : null,
      birth_year: hasBirth ? Number(bYear) : null,
    };
  }

  function oghamStaveSvg(item) {
    // Vertikale Druim-Stammlinie + exakte Kerben je nach Aicme-Seite
    let marks = `<line x1="40" y1="12" x2="40" y2="108" stroke="#d4b272" stroke-width="2.6" stroke-linecap="round"/>`;
    const n = item.strokes || 1;
    const step = 15;
    const startY = 60 - ((n - 1) * step) / 2;
    for (let i = 0; i < n; i++) {
      const y = startY + i * step;
      if (item.side === "right") {
        marks += `<line x1="40" y1="${y}" x2="64" y2="${y}" stroke="#e8cc92" stroke-width="2.2" stroke-linecap="round"/>`;
      } else if (item.side === "left") {
        marks += `<line x1="16" y1="${y}" x2="40" y2="${y}" stroke="#e8cc92" stroke-width="2.2" stroke-linecap="round"/>`;
      } else if (item.side === "across") {
        marks += `<line x1="18" y1="${y + 5}" x2="62" y2="${y - 5}" stroke="#e8cc92" stroke-width="2.2" stroke-linecap="round"/>`;
      } else if (item.side === "notch") {
        marks += `<line x1="33" y1="${y}" x2="47" y2="${y}" stroke="#e8cc92" stroke-width="2.6" stroke-linecap="round"/>`;
      } else {
        marks += `<circle cx="40" cy="${y}" r="4" fill="none" stroke="#e8cc92" stroke-width="2"/>`;
      }
    }
    return `<svg viewBox="0 0 80 120" class="ogham-stave-svg" aria-hidden="true">${marks}</svg>`;
  }

  function renderOghamRunes(payload) {
    const og = payload.ogham_runes;
    if (!og) return;
    const isOgham = og.tradition === "ogham";

    document.getElementById("og-heading").textContent = `${og.tradition_label} · ${og.count === 1 ? "Einzelzeichen" : "3er-Ziehung"}`;
    document.getElementById("og-subheading").textContent =
      (og.question ? `Frage: „${og.question}“` : "Moment-Befragung") +
      (og.birth_resonance ? ` · Geburts-Resonanz: ${og.birth_resonance.name}` : "");

    document.getElementById("og-pills").innerHTML = og.drawn
      .map((d) => `<span class="axis-badge">${esc(d.glyph)} ${esc(d.name)}${d.reversed ? " (U)" : ""}</span>`)
      .join("");

    document.getElementById("og-drawn-stage").innerHTML = og.drawn
      .map((d) => {
        if (isOgham) {
          return `
            <article class="drawn-sign-card">
              <span class="big-label">${esc(d.role)}</span>
              ${oghamStaveSvg(d)}
              <strong style="font-size:1.1rem;color:var(--accent-primary);">${esc(d.glyph)} ${esc(d.name)} · ${esc(d.tree)}</strong>
              <span class="muted" style="font-size:0.8rem;">${esc(d.aicme)} · ${esc(d.element)}</span>
              <p style="margin:6px 0 0;font-size:0.86rem;">${esc(d.active_meaning)}</p>
            </article>`;
        }
        return `
          <article class="drawn-sign-card">
            <span class="big-label">${esc(d.role)}</span>
            <div class="rune-stone-glyph${d.reversed ? " reversed" : ""}">${esc(d.glyph)}</div>
            <strong style="font-size:1.1rem;color:var(--accent-primary);">${esc(d.name)}${d.reversed ? " (Umgekehrt)" : ""}</strong>
            <span class="muted" style="font-size:0.8rem;">${esc(d.aett)} · ${esc(d.element)} · ${esc(d.deity)}</span>
            <p style="margin:6px 0 0;font-size:0.86rem;">${esc(d.active_meaning)}</p>
          </article>`;
      })
      .join("");

    const resBox = document.getElementById("og-birth-box");
    if (resBox) {
      if (og.birth_resonance) {
        const br = og.birth_resonance;
        resBox.classList.remove("hidden");
        resBox.innerHTML = `
          <strong>${esc(br.type)}: ${esc(br.glyph)} ${esc(br.name)}</strong>
          <span class="muted" style="margin-left:8px;">(${esc(br.element)})</span>
          ${br.is_drawn ? `<span class="axis-badge" style="margin-left:8px;border-color:var(--status-success);color:var(--status-success);">Direkt in der Ziehung erschienen!</span>` : ""}
          <p style="margin:6px 0 0;font-size:0.86rem;">${esc(br.meaning)}</p>`;
      } else {
        resBox.classList.add("hidden");
      }
    }
  }

  /* --------------------------------------------------------------------------
   * 7. Sufi Ilm al-Huruf (علم الحروف · Wissenschaft der Buchstaben)
   * -------------------------------------------------------------------------- */
  function initIlmAlHurufControls() {
    document.querySelectorAll(".ih-preset-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const t = document.getElementById("ih-text");
        const c = document.getElementById("ih-compare-text");
        if (t) t.value = btn.dataset.text || "";
        if (c) c.value = btn.dataset.compare || "";
      });
    });
  }

  function getIlmAlHurufPayload() {
    const text = (document.getElementById("ih-text")?.value || "").trim();
    if (!text) {
      throw new Error("Bitte gib mindestens einen Namen oder Begriff für die Abjad-Analyse ein.");
    }
    return {
      text,
      compare_text: (document.getElementById("ih-compare-text")?.value || "").trim(),
      system: document.querySelector('input[name="ih_system"]:checked')?.value || "mashriqi",
    };
  }

  function renderIlmAlHuruf(payload) {
    const ih = payload.ilm_al_huruf;
    if (!ih) return;
    const p = ih.primary;

    document.getElementById("ih-heading").textContent = `Ilm al-Huruf · „${p.input}“ (${p.arabic_script})`;
    document.getElementById("ih-subheading").textContent =
      `${ih.source} · ${p.transliteration_used ? "Phonetische Transliteration ins Arabische" : "Direkte arabische Schrift"} · ${p.letter_count} Buchstaben`;

    document.getElementById("ih-pills").innerHTML = [
      `Abjad Kabir: ${p.abjad_kabir}`,
      `Saghir: ${p.abjad_saghir}`,
      `Element: ${p.dominant_element}`,
      `Temperament: ${p.temperament}`,
      `Licht/Dunkel: ${p.luminous_count}/${p.dark_count}`,
    ]
      .map((t) => `<span class="axis-badge">${esc(t)}</span>`)
      .join("");

    document.getElementById("ih-hero-grid").innerHTML = `
      <div class="big-three-card">
        <span class="big-label">Abjad Kabir &amp; Saghir</span>
        <strong class="big-value">${p.abjad_kabir} → ${p.abjad_saghir}</strong>
        <span class="big-sub">${p.spiritual_resonance ? esc(p.spiritual_resonance) : `${p.letter_count} Buchstaben im Zyklus`}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Element &amp; Temperament</span>
        <strong class="big-value">${esc(p.dominant_element)}</strong>
        <span class="big-sub">${esc(p.temperament)} (Schwächstes: ${esc(p.weakest_element)})</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Mondstation (Manzil al-Qamar)</span>
        <strong class="big-value">${esc(p.lunar_mansion.split(" · ")[1] || p.lunar_mansion)}</strong>
        <span class="big-sub">${esc(p.lunar_mansion.split(" · ")[0])}</span>
      </div>
      <div class="big-three-card">
        <span class="big-label">Kosmische Resonanz</span>
        <strong class="big-value">${esc(p.planet_resonance.split(" · ")[0])}</strong>
        <span class="big-sub">${esc(p.zodiac_resonance)}</span>
      </div>
    `;

    // 8-Zack Rub el Hizb Element-Stern SVG
    const svg = document.getElementById("ih-star-svg");
    if (svg) {
      const elMap = Object.fromEntries(p.elements.map((e) => [e.element, e]));
      const elMeta = [
        { k: "Feuer",  x: 260, y: 65,  col: "#d97a62", ar: "نار (Nar)" },
        { k: "Luft",   x: 455, y: 230, col: "#e8cc92", ar: "هواء (Hawa)" },
        { k: "Wasser", x: 260, y: 395, col: "#6e9bbf", ar: "ماء (Ma)" },
        { k: "Erde",   x: 65,  y: 230, col: "#79a885", ar: "تراب (Turab)" },
      ];
      let out = `
        <rect x="0" y="0" width="520" height="460" rx="14" fill="#14110e"/>
        <text x="260" y="24" text-anchor="middle" fill="#d4b272" font-size="11" letter-spacing="2" font-family="Cinzel, serif">RUB EL HIZB · VIER ELEMENTE &amp; ABJAD</text>
        <rect x="150" y="120" width="220" height="220" fill="none" stroke="rgba(212, 178, 114,0.45)" stroke-width="1.4"/>
        <rect x="150" y="120" width="220" height="220" fill="none" stroke="rgba(212, 178, 114,0.45)" stroke-width="1.4" transform="rotate(45 260 230)"/>
        <circle cx="260" cy="230" r="64" fill="#1a1713" stroke="#e8cc92" stroke-width="1.2"/>
        <text x="260" y="220" text-anchor="middle" fill="#f4efe6" font-size="24" dir="rtl">${esc(p.arabic_script)}</text>
        <text x="260" y="248" text-anchor="middle" fill="#e8cc92" font-size="16" font-weight="700" font-family="JetBrains Mono, monospace">Σ ${p.abjad_kabir} (${p.abjad_saghir})</text>
      `;
      elMeta.forEach((em) => {
        const st = elMap[em.k] || { count: 0, percent: 0, abjad_weight: 0 };
        out += `
          <rect x="${em.x - 56}" y="${em.y - 28}" width="112" height="56" rx="8" fill="#1a1713" stroke="${em.col}" stroke-width="1.2"/>
          <text x="${em.x}" y="${em.y - 8}" text-anchor="middle" fill="${em.col}" font-size="11.5" font-weight="700">${esc(em.k)} · ${st.percent}%</text>
          <text x="${em.x}" y="${em.y + 8}" text-anchor="middle" fill="#b5aa9a" font-size="9.5">${esc(em.ar)}</text>
          <text x="${em.x}" y="${em.y + 22}" text-anchor="middle" fill="#ddd5c7" font-size="9">${st.count} Bst. · Wert ${st.abjad_weight}</text>
        `;
      });
      svg.innerHTML = out;
    }

    // Buchstaben-Mosaik + optionaler Vergleich
    const elColor = { Feuer: "#d97a62", Luft: "#e8cc92", Wasser: "#6e9bbf", Erde: "#79a885" };
    let lettersHtml = `<div class="ih-mosaic" dir="rtl">` +
      p.letters
        .map(
          (l) => `
          <div class="ih-letter-tile" style="border-color:${elColor[l.element] || "#d4b272"};">
            <span class="ih-ar-char">${esc(l.char)}</span>
            <span class="ih-ar-val">${l.value}</span>
            <span class="ih-ar-name" dir="ltr">${esc(l.name)} (${esc(l.source)})</span>
            <span class="ih-ar-el" dir="ltr" style="color:${elColor[l.element]};">${esc(l.element)} · ${l.luminous ? "Licht" : "Dunkel"}</span>
          </div>`
        )
        .join("") +
      `</div>`;

    if (ih.comparison) {
      const cmp = ih.comparison;
      const s = cmp.secondary;
      lettersHtml += `
        <div class="compact-item" style="margin-top:10px;border-color:var(--border-accent);">
          <strong>Resonanz-Abgleich mit „${esc(s.input)}“ (<span dir="rtl">${esc(s.arabic_script)}</span>)</strong>
          <div style="margin-top:6px;font-size:0.87rem;">
            Kabir: <b>${s.abjad_kabir}</b> (Saghir ${s.abjad_saghir}, Element <b>${esc(s.dominant_element)}</b>)
          </div>
          <div style="margin-top:4px;font-size:0.87rem;color:var(--accent-primary);">
            Gemeinsame Summe: <b>${cmp.combined_kabir}</b> (Saghir ${cmp.combined_saghir}) · ${esc(cmp.element_harmony)}
          </div>
          <div class="muted" style="font-size:0.82rem;margin-top:3px;">
            Gemeinsame Achse: ${esc(cmp.combined_zodiac)} · ${esc(cmp.combined_planet)}
          </div>
        </div>`;
    }
    document.getElementById("ih-details-list").innerHTML = lettersHtml;
  }

  return {
    renderQiMen,
    renderDaLiuRen,
    renderIChing,
    initIChingControls,
    getIChingRequestPayload,
    renderIChingTray,
    renderTarotLenormand,
    initTarotLenormandControls,
    getTarotLenormandPayload,
    renderGeomancy,
    initGeomancyControls,
    getGeomancyPayload,
    renderOghamRunes,
    initOghamRunesControls,
    getOghamRunesPayload,
    renderIlmAlHuruf,
    initIlmAlHurufControls,
    getIlmAlHurufPayload,
  };
})();
