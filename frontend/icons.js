/* ============================================================================
 * HIMMELSARCHIV · Alchemie- & Sternwarten-Atelier
 * Einheitliches 1.25px-Messing-Vektor-Icon-System (6 Kulturkreise · 32 Module)
 * + Zentrales SVG-Theme für alle Uranometria- & Weltkulturen-Diagramme
 * ============================================================================ */

(function () {
  "use strict";

  const ATELIER_SVG_THEME = {
    bgDeep: "#0e0c0a",
    bgInset: "#14110e",
    bgSurface: "#1a1713",
    bgNode: "#221e18",
    bgNodeAccent: "#2b2419",
    brass: "#d4b272",
    brassBright: "#e8cc92",
    brassMuted: "#8c703d",
    brassHairline: "rgba(212, 178, 114, 0.28)",
    brassFaint: "rgba(212, 178, 114, 0.14)",
    brassTick: "rgba(212, 178, 114, 0.45)",
    ivory: "#f4efe6",
    muted: "#b5aa9a",
    faint: "#8e8374",
    fire: "#d97a62",
    earth: "#79a885",
    air: "#d4b272",
    water: "#6e9bbf",
    amethyst: "#a68ec2",
    crimson: "#e07868",
    fontDisplay: '"Cinzel", "Cormorant Garamond", Georgia, serif',
    fontSerif: '"Cormorant Garamond", Georgia, serif',
    fontMono: '"JetBrains Mono", "Cascadia Code", monospace',
    fontSymbol: '"Cormorant Garamond", "Segoe UI Symbol", "Apple Symbols", serif',
  };

  function getAtelierUiTheme() {
    const isDark = document.documentElement.dataset.theme === "dark";
    const cs = typeof getComputedStyle === "function" ? getComputedStyle(document.documentElement) : null;
    const read = (name, fallback) => {
      if (!cs) return fallback;
      const v = cs.getPropertyValue(name);
      return v && v.trim() ? v.trim() : fallback;
    };
    return {
      mode: isDark ? "dark" : "light",
      canvas: read("--surface-canvas", isDark ? "#0e0c0a" : "#f7f3ec"),
      surface: read("--surface-card", isDark ? "#1a1713" : "#fcfbf8"),
      subtle: read("--surface-subtle", isDark ? "#221e18" : "#eae2d4"),
      text: read("--text-primary", isDark ? "#f4efe6" : "#1e1a15"),
      muted: read("--text-muted", isDark ? "#b5aa9a" : "#6b6054"),
      faint: read("--text-faint", isDark ? "#8e8374" : "#786c5f"),
      accent: read("--accent-primary", isDark ? "#d4b272" : "#855f1f"),
      accentHover: read("--accent-hover", isDark ? "#e8cc92" : "#6d4d16"),
      accentSoft: read("--accent-soft", isDark ? "rgba(212, 178, 114, 0.14)" : "#f5ecd9"),
      border: read("--border-default", isDark ? "rgba(212, 178, 114, 0.19)" : "#dfd5c5"),
      fire: read("--el-fire", isDark ? "#d97a62" : "#a64d38"),
      earth: read("--el-earth", isDark ? "#79a885" : "#2f6b48"),
      air: read("--el-air", isDark ? "#d4b272" : "#855f1f"),
      water: read("--el-water", isDark ? "#6e9bbf" : "#2e5f7e"),
      aether: read("--el-aether", isDark ? "#a68ec2" : "#6b4e8a"),
      success: read("--status-success", isDark ? "#79a885" : "#2f6b48"),
      warning: read("--status-warning", isDark ? "#e2b96f" : "#945b13"),
      danger: read("--status-danger", isDark ? "#e07868" : "#a93a32"),
      info: read("--status-info", isDark ? "#6e9bbf" : "#2e5f7e"),
    };
  }

  function getAtelierSvgTheme() {
    return Object.assign({}, ATELIER_SVG_THEME, { ui: getAtelierUiTheme() });
  }

  // Alle 24x24 Icons im konsistenten Kupferstich-/Messing-Linienstil (stroke-width 1.25)
  const ICON_PATHS = {
    // Header-Sonnensiegel (48x48 separat unten)
    brand_solar: `
      <circle cx="12" cy="12" r="3.4"/>
      <circle cx="12" cy="12" r="1.1" fill="currentColor" stroke="none"/>
      <path d="M12 2.2v3.6M12 18.2v3.6M2.2 12h3.6M18.2 12h3.6"/>
      <path d="M5.1 5.1l2.5 2.5M16.4 16.4l2.5 2.5M18.9 5.1l-2.5 2.5M7.6 16.4l-2.5 2.5"/>
      <circle cx="12" cy="12" r="7.2" stroke-dasharray="1.2 2.2" opacity="0.65"/>
    `,

    // ── 6 KULTURKREISE (Kategorien) ─────────────────────────────────────────
    western_psych: `
      <circle cx="12" cy="12" r="9"/>
      <circle cx="12" cy="12" r="4.8"/>
      <circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none"/>
      <ellipse cx="12" cy="12" rx="9" ry="3.4" transform="rotate(-28 12 12)"/>
    `,
    classical_orient: `
      <circle cx="12" cy="12" r="8.8"/>
      <path d="M14.5 6.8a5.6 5.6 0 1 0 0 10.4 4.4 4.4 0 1 1 0-10.4Z"/>
      <path d="M12 2.2v1.6M12 20.2v1.6M2.2 12h1.6M20.2 12h1.6"/>
    `,
    east_himalaya: `
      <circle cx="12" cy="12" r="8.8"/>
      <path d="M12 3.2a4.4 4.4 0 0 1 0 8.8 4.4 4.4 0 0 0 0 8.8"/>
      <circle cx="12" cy="7.6" r="1.1" fill="currentColor" stroke="none"/>
      <circle cx="12" cy="16.4" r="1.1"/>
    `,
    south_se_asia: `
      <path d="M12 4.2c1.8 2.8 2.6 5.4 2.6 7.8 0 2.4-1.1 4.2-2.6 5.2-1.5-1-2.6-2.8-2.6-5.2 0-2.4.8-5 2.6-7.8Z"/>
      <path d="M12 17.2c-3.2-.6-5.8-2.6-7.4-5.8 2.8-.2 5.2.8 7 2.8"/>
      <path d="M12 17.2c3.2-.6 5.8-2.6 7.4-5.8-2.8-.2-5.2.8-7 2.8"/>
      <path d="M5.5 19.2h13"/>
    `,
    africa_oceania: `
      <path d="M12 2.5 14.3 9.7 21.5 12 14.3 14.3 12 21.5 9.7 14.3 2.5 12 9.7 9.7Z"/>
      <circle cx="12" cy="12" r="2.1"/>
      <path d="M6.2 6.2l1.6 1.6M16.2 16.2l1.6 1.6M17.8 6.2l-1.6 1.6M7.8 16.2l-1.6 1.6"/>
    `,
    america_modern: `
      <path d="M9 3h6v3h3v3h3v6h-3v3h-3v3H9v-3H6v-3H3V9h3V6h3Z"/>
      <circle cx="12" cy="12" r="2.2"/>
    `,

    // ── 32 FACHMODULE ───────────────────────────────────────────────────────
    western: `
      <circle cx="12" cy="12" r="8.6"/>
      <circle cx="12" cy="12" r="4.6"/>
      <path d="M12 3.4v17.2M3.4 12h17.2"/>
      <circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none"/>
    `,
    psychological: `
      <circle cx="12" cy="11.5" r="7.5"/>
      <path d="M12 4v15M7.2 7.5c2.2 1.6 7.4 1.6 9.6 0M7.2 15.5c2.2-1.6 7.4-1.6 9.6 0"/>
      <circle cx="12" cy="11.5" r="1.6"/>
    `,
    karmic: `
      <path d="M6.5 17.5a2.3 2.3 0 1 1 0-4.6 2.3 2.3 0 0 1 0 4.6Zm11 0a2.3 2.3 0 1 1 0-4.6 2.3 2.3 0 0 1 0 4.6Z"/>
      <path d="M7.6 13.2a5.2 5.2 0 1 1 8.8 0"/>
      <path d="M12 3.5v2.2"/>
    `,
    huber: `
      <polygon points="12,3.6 20,18.2 4,18.2"/>
      <polygon points="12,18.2 16,10.9 8,10.9" opacity="0.7"/>
      <circle cx="12" cy="13.4" r="1.1" fill="currentColor" stroke="none"/>
    `,
    uranian: `
      <circle cx="12" cy="12" r="8.8"/>
      <circle cx="12" cy="12" r="5.2" stroke-dasharray="2 2"/>
      <path d="M12 2.5v3.2M12 18.3v3.2M2.5 12h3.2M18.3 12h3.2M5.4 5.4l2.2 2.2M16.4 16.4l2.2 2.2M18.6 5.4l-2.2 2.2M7.6 16.4l-2.2 2.2"/>
    `,
    traditional: `
      <path d="M12 3v18M8.5 6.5h7M9.5 19.5h5"/>
      <path d="M7 9.5c0 2.5 5 2.5 5 5s5 2.5 5 0"/>
      <path d="M17 9.5c0 2.5-5 2.5-5 5s-5 2.5-5 0"/>
    `,
    horary: `
      <path d="M7 3.5h10M7 20.5h10"/>
      <path d="M8 3.5c0 4.5 4 5.5 4 8.5s-4 4-4 8.5"/>
      <path d="M16 3.5c0 4.5-4 5.5-4 8.5s4 4 4 8.5"/>
      <path d="M10.2 18h3.6"/>
    `,
    mundane: `
      <circle cx="12" cy="12" r="8.6"/>
      <ellipse cx="12" cy="12" rx="4.1" ry="8.6"/>
      <path d="M3.6 12h16.8M5 8h14M5 16h14"/>
    `,
    persian_arabic: `
      <path d="M15.8 5.4a7.4 7.4 0 1 0 0 13.2 5.8 5.8 0 1 1 0-13.2Z"/>
      <path d="M16.5 9.2l.8 1.9 2 .2-1.5 1.3.5 2-1.8-1-1.8 1 .5-2-1.5-1.3 2-.2Z"/>
    `,
    kabbalah: `
      <circle cx="12" cy="4.2" r="1.5"/>
      <circle cx="7" cy="8.2" r="1.5"/>
      <circle cx="17" cy="8.2" r="1.5"/>
      <circle cx="12" cy="12" r="1.5"/>
      <circle cx="7" cy="15.8" r="1.5"/>
      <circle cx="17" cy="15.8" r="1.5"/>
      <circle cx="12" cy="19.8" r="1.5"/>
      <path d="M12 5.7v4.8M12 13.5v4.8M8.3 9l2.4 2.1M15.7 9l-2.4 2.1M7 9.7v4.6M17 9.7v4.6M8.3 15l2.4-2.1M15.7 15l-2.4-2.1M8.4 16.7l2.3 2.2M15.6 16.7l-2.3 2.2" opacity="0.8"/>
    `,
    bazi: `
      <rect x="4" y="4" width="3.2" height="16" rx="0.6"/>
      <rect x="8.8" y="4" width="3.2" height="16" rx="0.6"/>
      <rect x="13.6" y="4" width="3.2" height="16" rx="0.6"/>
      <rect x="18.4" y="4" width="2.2" height="16" rx="0.6" opacity="0.7"/>
      <path d="M4 11.5h16.6"/>
    `,
    chinese_astro: `
      <circle cx="12" cy="12" r="8.6"/>
      <path d="M7.5 15.5c1.5-3 3.5-4.5 6-4.5 1.8 0 3 1.1 3 2.6 0 1.8-1.6 2.9-3.6 2.9-2.5 0-4.4-1.8-4.4-4.4 0-3 2.3-5.2 5.5-5.2 1.2 0 2.2.3 3 .8"/>
      <circle cx="15.5" cy="9.2" r="0.9" fill="currentColor" stroke="none"/>
    `,
    fengshui: `
      <polygon points="8.5,3.5 15.5,3.5 20.5,8.5 20.5,15.5 15.5,20.5 8.5,20.5 3.5,15.5 3.5,8.5"/>
      <circle cx="12" cy="12" r="4"/>
      <path d="M12 8v8M8 12h8"/>
    `,
    tibetan: `
      <circle cx="12" cy="12" r="8.2"/>
      <circle cx="12" cy="12" r="2.8"/>
      <path d="M12 2.4v6.8M12 14.8v6.8M2.4 12h6.8M14.8 12h6.8M5.2 5.2l4.8 4.8M14 14l4.8 4.8M18.8 5.2L14 10M10 14l-4.8 4.8"/>
    `,
    ziwei: `
      <rect x="4" y="4" width="16" height="16" rx="1"/>
      <path d="M4 9.3h16M4 14.7h16M9.3 4v16M14.7 4v16"/>
      <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none"/>
    `,
    nine_star_ki: `
      <rect x="4.5" y="4.5" width="15" height="15"/>
      <path d="M9.5 4.5v15M14.5 4.5v15M4.5 9.5h15M4.5 14.5h15"/>
      <circle cx="12" cy="12" r="1" fill="currentColor" stroke="none"/>
      <circle cx="7" cy="7" r="0.8" fill="currentColor" stroke="none"/>
      <circle cx="17" cy="17" r="0.8" fill="currentColor" stroke="none"/>
    `,
    korean_tojeong: `
      <path d="M5 6.5h14M5 10.2h5.6M13.4 10.2H19M5 13.8h14M5 17.5h5.6M13.4 17.5H19"/>
    `,
    vedic: `
      <rect x="4" y="4" width="16" height="16"/>
      <path d="M4 4l16 16M20 4L4 20"/>
      <polygon points="12,4 20,12 12,20 4,12"/>
    `,
    mahabote: `
      <path d="M12 3.5v17M4.5 9.5h15M4.5 15h15"/>
      <circle cx="12" cy="6.5" r="1.3"/>
      <circle cx="7.5" cy="12.2" r="1.3"/>
      <circle cx="16.5" cy="12.2" r="1.3"/>
      <circle cx="12" cy="18" r="1.3"/>
    `,
    pawukon: `
      <circle cx="12" cy="12" r="8.5"/>
      <circle cx="12" cy="12" r="5"/>
      <path d="M12 3.5v3.5M12 17v3.5M3.5 12h3.5M17 12h3.5M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5 6 18"/>
    `,
    thai_thaksa: `
      <polygon points="12,3.2 18.2,5.8 20.8,12 18.2,18.2 12,20.8 5.8,18.2 3.2,12 5.8,5.8"/>
      <circle cx="12" cy="12" r="3.4"/>
      <path d="M12 3.2v5.4M12 15.4v5.4M3.2 12h5.4M15.4 12h5.4"/>
    `,
    javanese_weton: `
      <circle cx="12" cy="12" r="3.2"/>
      <circle cx="12" cy="4.8" r="1.7"/>
      <circle cx="19.2" cy="12" r="1.7"/>
      <circle cx="12" cy="19.2" r="1.7"/>
      <circle cx="4.8" cy="12" r="1.7"/>
      <path d="M12 6.5v2.3M12 15.2v2.3M6.5 12h2.3M15.2 12h2.3"/>
    `,
    egyptian: `
      <ellipse cx="12" cy="7.5" rx="3.2" ry="4"/>
      <path d="M12 11.5v9M7.5 14.5h9"/>
    `,
    ethiopian: `
      <path d="M12 3v18M3 12h18"/>
      <path d="M9.5 3h5M9.5 21h5M3 9.5v5M21 9.5v5"/>
      <rect x="8.5" y="8.5" width="7" height="7" transform="rotate(45 12 12)"/>
    `,
    malagasy: `
      <circle cx="8" cy="6" r="1.3" fill="currentColor" stroke="none"/>
      <circle cx="16" cy="6" r="1.3" fill="currentColor" stroke="none"/>
      <circle cx="8" cy="10" r="1.3"/>
      <circle cx="16" cy="10" r="1.3" fill="currentColor" stroke="none"/>
      <circle cx="8" cy="14" r="1.3" fill="currentColor" stroke="none"/>
      <circle cx="16" cy="14" r="1.3"/>
      <circle cx="8" cy="18" r="1.3"/>
      <circle cx="16" cy="18" r="1.3"/>
      <path d="M12 4.5v15" stroke-dasharray="1.5 2.5" opacity="0.6"/>
    `,
    west_african: `
      <rect x="5" y="4.5" width="14" height="15" rx="7"/>
      <path d="M12 4.5v15M8.8 9.2h1.4M13.8 9.2h1.4M8.8 12h1.4M13.8 12h1.4M8.8 14.8h1.4M13.8 14.8h1.4"/>
    `,
    maori: `
      <path d="M12 19.5c-4.5 0-7.5-3-7.5-7.2 0-3.8 2.8-6.8 6.4-6.8 3.2 0 5.4 2.2 5.4 5 0 2.4-1.8 4.2-4 4.2-1.8 0-3.1-1.2-3.1-2.8 0-1.3 1-2.2 2.2-2.2"/>
      <path d="M16.2 6.8c1.9 1.2 3.3 3.2 3.3 5.7 0 4.2-3 7-7.5 7"/>
    `,
    human_design: `
      <polygon points="12,3.4 15.2,8 8.8,8"/>
      <rect x="9.3" y="9.8" width="5.4" height="4.4" transform="rotate(45 12 12)"/>
      <polygon points="12,20.6 15.6,16.2 8.4,16.2"/>
      <path d="M12 8v1.2M12 15v1.2"/>
    `,
    maya: `
      <circle cx="12" cy="12" r="8.6"/>
      <rect x="8.2" y="8.2" width="7.6" height="7.6" rx="1"/>
      <path d="M12 3.4v4.8M12 15.8v4.8M3.4 12h4.8M15.8 12h4.8"/>
      <circle cx="12" cy="12" r="1.4"/>
    `,
    celtic: `
      <path d="M12 20.5V7.5"/>
      <path d="M12 13.5c-3 0-5.2-2-5.2-4.8 0-2.6 2.2-4.7 5.2-4.7s5.2 2.1 5.2 4.7c0 2.8-2.2 4.8-5.2 4.8Z"/>
      <path d="M8.5 18.5c1.2-.8 2.3-1.2 3.5-1.2s2.3.4 3.5 1.2"/>
      <path d="M12 10.5 9.6 8.3M12 10.5l2.4-2.2"/>
    `,
    aztec: `
      <circle cx="12" cy="12" r="8.6"/>
      <circle cx="12" cy="12" r="4.6"/>
      <path d="M12 2.2l1.4 3.2h-2.8ZM12 21.8l1.4-3.2h-2.8ZM2.2 12l3.2 1.4v-2.8ZM21.8 12l-3.2 1.4v-2.8Z"/>
      <circle cx="12" cy="12" r="1.4"/>
    `,
    inca_anden: `
      <path d="M9.5 3.5h5v2.8h2.8v2.8h3.2v5.8h-3.2v2.8h-2.8v2.8h-5v-2.8H6.7v-2.8H3.5V9.1h3.2V6.3h2.8Z"/>
      <circle cx="12" cy="12" r="2"/>
    `,
    australian_emu: `
      <circle cx="12" cy="12" r="8.8" stroke-dasharray="1.6 1.8"/>
      <path d="M7.5 14.5c1.6-3.8 4.4-5.8 7.5-5.8 1.4 0 2.5.8 2.5 2s-1.2 2-2.6 2c-1.8 0-3.2 1.4-4 4"/>
      <circle cx="14.5" cy="10.7" r="0.9" fill="currentColor" stroke="none"/>
    `,
    native_wheel: `
      <circle cx="12" cy="12" r="8.6"/>
      <path d="M12 3.4v17.2M3.4 12h17.2"/>
      <circle cx="12" cy="12" r="2.2"/>
    `,
    babylonian: `
      <path d="M12 3.2l2.1 5.3 5.7.4-4.4 3.7 1.4 5.6-4.8-3.1-4.8 3.1 1.4-5.6-4.4-3.7 5.7-.4Z"/>
      <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none"/>
    `,
    zoroastrian: `
      <path d="M12 3.5c2.2 2.6 3.5 5 3.5 7.4a3.5 3.5 0 1 1-7 0c0-2.4 1.3-4.8 3.5-7.4Z"/>
      <path d="M6.5 18.5h11M8.5 20.5h7"/>
    `,
    nordic_runes: `
      <path d="M8.5 4v16M8.5 5.5l6.5 4.2M8.5 11l5.5 3.5M15 4v16"/>
    `,
    slavic_wheel: `
      <circle cx="12" cy="12" r="8.4"/>
      <path d="M12 3.6v16.8M3.6 12h16.8M6.1 6.1l11.8 11.8M17.9 6.1L6.1 17.9"/>
      <circle cx="12" cy="12" r="2.1"/>
    `,
    /* Arbeitsbereiche (Workspace Switcher) */
    ws_cultures: `
      <circle cx="12" cy="12" r="8.6"/>
      <ellipse cx="12" cy="12" rx="4" ry="8.6"/>
      <path d="M3.7 9.5h16.6M3.7 14.5h16.6"/>
    `,
    ws_profi: `
      <circle cx="12" cy="12" r="8.6"/>
      <circle cx="12" cy="12" r="4.6" stroke-dasharray="1.8 1.8"/>
      <path d="M12 2.4v3M12 18.6v3M2.4 12h3M18.6 12h3"/>
      <circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none"/>
    `,
    /* Profi-Werkstatt Kategorien */
    profi_time: `
      <circle cx="12" cy="12" r="8.5"/>
      <path d="M12 7v5l3.5 2.2M12 3.5v1.4M20.5 12h-1.4"/>
    `,
    profi_space: `
      <circle cx="9.2" cy="12" r="5.6"/>
      <circle cx="14.8" cy="12" r="5.6"/>
    `,
    profi_special: `
      <path d="M12 3l2.6 6.2L21 12l-6.4 2.8L12 21l-2.6-6.2L3 12l6.4-2.8z"/>
      <circle cx="12" cy="12" r="2"/>
    `,
    /* Profi-Werkstatt Module */
    transits: `
      <circle cx="12" cy="12" r="8.8"/>
      <circle cx="12" cy="12" r="5.2"/>
      <circle cx="18.2" cy="5.8" r="1.5" fill="currentColor" stroke="none"/>
      <circle cx="8.4" cy="15.6" r="1.3" fill="currentColor" stroke="none"/>
      <path d="M9.4 14.6l7.6-7.6" stroke-dasharray="1.5 1.5"/>
    `,
    progressions: `
      <path d="M4.5 16.5a8.5 8.5 0 1 1 15 0"/>
      <path d="M12 12l5.2-4.2"/>
      <circle cx="12" cy="12" r="1.6"/>
      <path d="M6.5 19.2h11"/>
    `,
    electional: `
      <rect x="4" y="5.5" width="16" height="14.5" rx="2"/>
      <path d="M8 3.5v4M16 3.5v4M4 10h16"/>
      <path d="M9.5 14.8l1.8 1.8 3.6-3.8"/>
    `,
    synastry: `
      <circle cx="9" cy="12" r="5.8"/>
      <circle cx="15" cy="12" r="5.8"/>
      <path d="M12 8.2v7.6" stroke-dasharray="1.3 1.4"/>
    `,
    astrocartography: `
      <circle cx="12" cy="12" r="8.8"/>
      <path d="M3.5 12h17"/>
      <path d="M12 3.2v17.6"/>
      <path d="M4.8 16.2c3-5.2 11.4-5.2 14.4-8.4"/>
      <circle cx="15.2" cy="9.6" r="1.4" fill="currentColor" stroke="none"/>
    `,
    draconic_helio: `
      <circle cx="12" cy="12" r="3.2"/>
      <ellipse cx="12" cy="12" rx="9" ry="4.5" transform="rotate(-24 12 12)"/>
      <circle cx="19.2" cy="8.8" r="1.3" fill="currentColor" stroke="none"/>
    `,
    harmonics_sabian: `
      <circle cx="12" cy="12" r="8.6"/>
      <polygon points="12,3.8 19.1,16.2 4.9,16.2"/>
      <polygon points="12,20.2 4.9,7.8 19.1,7.8"/>
    `,
    medical_declinations: `
      <path d="M3.5 12h17" stroke-dasharray="1.8 1.8"/>
      <path d="M4 15.5c2.4-7 5.6-7 8 0s5.6 7 8 0"/>
      <circle cx="8" cy="10.2" r="1.3" fill="currentColor" stroke="none"/>
    `,
    /* Säule 2: Zahlen & Symbole */
    ws_symbols: `
      <polygon points="12,3 20,12 12,21 4,12"/>
      <circle cx="12" cy="12" r="3.2"/>
    `,
    symbol_codes: `
      <rect x="4.5" y="4.5" width="15" height="15" rx="1.5"/>
      <polygon points="12,2.5 21.5,12 12,21.5 2.5,12" opacity="0.65"/>
      <circle cx="12" cy="12" r="2"/>
    `,
    symbol_mystic: `
      <path d="M12 3l2.4 5.5L20 11l-5.6 2.5L12 19l-2.4-5.5L4 11l5.6-2.5z"/>
      <circle cx="12" cy="11" r="1.6" fill="currentColor" stroke="none"/>
    `,
    gene_keys: `
      <path d="M7 4c0 5 10 5 10 10s-10 5-10 6"/>
      <path d="M17 4c0 5-10 5-10 10s10 5 10 6"/>
      <path d="M8.5 8h7M8.5 16h7"/>
    `,
    destiny_matrix: `
      <rect x="5" y="5" width="14" height="14"/>
      <rect x="5" y="5" width="14" height="14" transform="rotate(45 12 12)"/>
      <circle cx="12" cy="12" r="2.2"/>
    `,
    numerology: `
      <rect x="4" y="4" width="16" height="16" rx="1.5"/>
      <path d="M9.3 4v16M14.7 4v16M4 9.3h16M4 14.7h16"/>
    `,
    cards_of_destiny: `
      <rect x="5" y="3.5" width="11" height="15" rx="1.5"/>
      <path d="M16 6.5h2.2a1.3 1.3 0 0 1 1.3 1.3v11.4a1.3 1.3 0 0 1-1.3 1.3H9.8a1.3 1.3 0 0 1-1.3-1.3V18.5"/>
      <polygon points="10.5,8.5 12.6,11 10.5,13.5 8.4,11" fill="currentColor" stroke="none"/>
    `,
    shem_angels: `
      <circle cx="12" cy="12" r="8.6"/>
      <circle cx="12" cy="12" r="4.8" stroke-dasharray="1.5 1.8"/>
      <path d="M12 3.4v3.8M12 16.8v3.8M3.4 12h3.8M16.8 12h3.8"/>
    `,
    dreamspell: `
      <rect x="9" y="3.5" width="6" height="5"/>
      <rect x="9" y="15.5" width="6" height="5"/>
      <rect x="3.5" y="9.5" width="5" height="5"/>
      <rect x="15.5" y="9.5" width="5" height="5"/>
      <circle cx="12" cy="12" r="2.2"/>
    `,
    /* Säule 3: Orakel & San Shi */
    ws_oracles: `
      <circle cx="12" cy="12" r="8.5"/>
      <polygon points="12,5 14.2,9.8 19,12 14.2,14.2 12,19 9.8,14.2 5,12 9.8,9.8"/>
      <circle cx="12" cy="12" r="1.5"/>
    `,
    san_shi: `
      <rect x="4" y="4" width="16" height="16" rx="1.5"/>
      <line x1="9.3" y1="4" x2="9.3" y2="20"/>
      <line x1="14.7" y1="4" x2="14.7" y2="20"/>
      <line x1="4" y1="9.3" x2="20" y2="9.3"/>
      <line x1="4" y1="14.7" x2="20" y2="14.7"/>
    `,
    qimen: `
      <rect x="4" y="4" width="16" height="16" rx="1.5"/>
      <path d="M9.3 4v16M14.7 4v16M4 9.3h16M4 14.7h16"/>
      <circle cx="12" cy="12" r="1.6"/>
    `,
    daliuren: `
      <circle cx="12" cy="12" r="8.5"/>
      <rect x="7.5" y="7.5" width="9" height="9"/>
      <path d="M12 3.5v4M12 16.5v4M3.5 12h4M16.5 12h4"/>
    `,
    iching: `
      <path d="M5 6.5h14M5 10.2h5.5M13.5 10.2h5.5M5 13.8h14M5 17.5h5.5M13.5 17.5h5.5"/>
    `,
    interactive_oracles: `
      <rect x="4" y="5" width="9" height="14" rx="1.5" transform="rotate(-8 8.5 12)"/>
      <rect x="11" y="5" width="9" height="14" rx="1.5" transform="rotate(8 15.5 12)"/>
      <circle cx="15.5" cy="12" r="1.5"/>
    `,
    tarot_lenormand: `
      <rect x="6" y="3.5" width="12" height="17" rx="1.8"/>
      <path d="M12 7.5l1.4 3 3.1.5-2.2 2.1.5 3.1L12 14.7l-2.8 1.5.5-3.1-2.2-2.1 3.1-.5z"/>
    `,
    geomancy: `
      <circle cx="9" cy="6" r="1.2"/><circle cx="15" cy="6" r="1.2"/>
      <circle cx="12" cy="10" r="1.2"/>
      <circle cx="9" cy="14" r="1.2"/><circle cx="15" cy="14" r="1.2"/>
      <circle cx="12" cy="18" r="1.2"/>
    `,
    ogham_runes: `
      <line x1="12" y1="3.5" x2="12" y2="20.5"/>
      <line x1="12" y1="7" x2="17" y2="9.5"/>
      <line x1="12" y1="11.5" x2="17" y2="14"/>
      <line x1="7" y1="15.5" x2="12" y2="15.5"/>
    `,
    ilm_al_huruf: `
      <rect x="5.5" y="5.5" width="13" height="13" rx="1"/>
      <rect x="5.5" y="5.5" width="13" height="13" rx="1" transform="rotate(45 12 12)"/>
      <circle cx="12" cy="12" r="2"/>
    `,
    /* Säule 4: Körper, Raum & Psyche */
    ws_holistic: `
      <circle cx="12" cy="12" r="8.5"/>
      <path d="M12 4.5c2.8 3 2.8 12 0 15-2.8-3-2.8-12 0-15z"/>
      <path d="M4.5 12c3-2.8 12-2.8 15 0-3 2.8-12 2.8-15 0z"/>
    `,
    holistic_body: `
      <path d="M12 3.5l8 7.2v9.3H4v-9.3z"/>
      <circle cx="12" cy="13.5" r="2.6"/>
    `,
    holistic_psyche: `
      <circle cx="12" cy="12" r="8.4"/>
      <polygon points="12,5 18.2,16.5 5.8,16.5"/>
      <circle cx="12" cy="12.5" r="1.7"/>
    `,
    vastu: `
      <rect x="4" y="4" width="16" height="16" rx="1"/>
      <path d="M9.3 4v16M14.7 4v16M4 9.3h16M4 14.7h16"/>
      <circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/>
    `,
    ayurveda: `
      <polygon points="12,4 20,18.5 4,18.5"/>
      <circle cx="12" cy="13.5" r="2.2"/>
    `,
    tcm_clock: `
      <circle cx="12" cy="12" r="8.6"/>
      <path d="M12 12V6.5M12 12l4.5 2.5"/>
      <circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/>
    `,
    chakras: `
      <path d="M12 3v18"/>
      <circle cx="12" cy="5.5" r="1.6"/>
      <circle cx="12" cy="10" r="1.8"/>
      <circle cx="12" cy="14.5" r="1.8"/>
      <circle cx="12" cy="19" r="1.6"/>
    `,
    enneagram: `
      <circle cx="12" cy="12" r="8.5"/>
      <polygon points="12,3.5 19.3,16.3 4.7,16.3"/>
      <path d="M6.2 6.2l11.6 11.6"/>
    `,
    alchemy: `
      <circle cx="12" cy="12" r="8.2"/>
      <rect x="7.5" y="7.5" width="9" height="9"/>
      <polygon points="12,4.8 18.2,15.8 5.8,15.8"/>
    `,
    archetypes_journey: `
      <circle cx="12" cy="12" r="8.5" stroke-dasharray="2 2"/>
      <path d="M7 15.5c1.5-5 8.5-5 10-9"/>
      <circle cx="17" cy="6.5" r="1.5" fill="currentColor" stroke="none"/>
    `,
    ws_cosmos_bio: `
      <circle cx="12" cy="8.5" r="3.2"/>
      <path d="M12 2.5v1.6M6.8 5l1.2 1.2M17.2 5l-1.2 1.2"/>
      <path d="M3 16.5c2.2-3 4.4-3 6.6 0s4.4 3 6.6 0 3.2-2.2 4.8-.6"/>
    `,
    cosmos_nature: `
      <circle cx="9.5" cy="9.5" r="4.2"/>
      <path d="M9.5 2.8v1.4M9.5 14.8v1.4M2.8 9.5h1.4M14.8 9.5h1.4"/>
      <path d="M18.2 11.5a4.8 4.8 0 0 1-5.6 6.8 5 5 0 0 0 5.6-6.8Z"/>
    `,
    bio_consulting: `
      <path d="M3 12h3l2.2-5 3.6 10 2.4-6 1.8 1H21"/>
      <circle cx="12" cy="12" r="9.2" opacity="0.45"/>
    `,
    space_weather: `
      <circle cx="12" cy="12" r="4"/>
      <ellipse cx="12" cy="12" rx="9.5" ry="4.5" transform="rotate(-24 12 12)"/>
      <path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2"/>
    `,
    biodynamic_moon: `
      <path d="M15.8 4.8a7.4 7.4 0 1 0 3.4 13.9 6 6 0 0 1-3.4-13.9Z"/>
      <path d="M14.5 18c.2-3.2 2-5.5 5-6.2-.4 3.2-2.1 5.4-5 6.2Z"/>
    `,
    biorhythm_chrono: `
      <path d="M2.5 13c2.4-5 4.8-5 7.2 0s4.8 5 7.2 0 3.1-3.2 4.6-1.4"/>
      <path d="M2.5 12c2.8 4.2 5.4 4.2 8.2 0s5.4-4.2 8.2 0" opacity="0.55"/>
      <line x1="2.5" y1="12" x2="21.5" y2="12" stroke-dasharray="1.5 2"/>
    `,
    cosmic_compass: `
      <circle cx="12" cy="12" r="9"/>
      <circle cx="12" cy="12" r="4.5" stroke-dasharray="2 2"/>
      <polygon points="12,4.5 14.2,12 12,19.5 9.8,12"/>
    `,
  };

  function getAtelierIcon(key, extraClass) {
    const inner = ICON_PATHS[key] || ICON_PATHS.western;
    const cls = extraClass ? `atelier-icon ${extraClass}` : "atelier-icon";
    return `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inner}</svg>`;
  }

  function renderBrandSolarSvg() {
    let rays = "";
    for (let i = 0; i < 16; i++) {
      const a = (i * 22.5 * Math.PI) / 180;
      const r1 = 13.5;
      const r2 = i % 2 === 0 ? 22.5 : 18.2;
      const x1 = (24 + r1 * Math.cos(a)).toFixed(2);
      const y1 = (24 + r1 * Math.sin(a)).toFixed(2);
      const x2 = (24 + r2 * Math.cos(a)).toFixed(2);
      const y2 = (24 + r2 * Math.sin(a)).toFixed(2);
      rays += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke-width="${i % 2 === 0 ? "1.15" : "0.75"}" opacity="${i % 2 === 0 ? "0.95" : "0.55"}"/>`;
    }
    return `
      <svg class="brand-solar-svg" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-linecap="round" aria-hidden="true">
        ${rays}
        <circle cx="24" cy="24" r="11.5" stroke-width="1.15"/>
        <circle cx="24" cy="24" r="8.2" stroke-width="0.7" opacity="0.55" stroke-dasharray="1.5 2.5"/>
        <circle cx="24" cy="24" r="3.4" stroke-width="1.1"/>
        <circle cx="24" cy="24" r="1.2" fill="currentColor" stroke="none"/>
      </svg>
    `;
  }

  function renderAltarAstrolabeSvg() {
    let ticks = "";
    for (let i = 0; i < 72; i++) {
      const deg = i * 5;
      const rad = (deg * Math.PI) / 180;
      const major = deg % 30 === 0;
      const med = deg % 15 === 0 && !major;
      const rOut = 176;
      const rIn = major ? 161 : med ? 167 : 171;
      const x1 = (200 + rOut * Math.cos(rad)).toFixed(2);
      const y1 = (200 + rOut * Math.sin(rad)).toFixed(2);
      const x2 = (200 + rIn * Math.cos(rad)).toFixed(2);
      const y2 = (200 + rIn * Math.sin(rad)).toFixed(2);
      ticks += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#d4b272" stroke-width="${major ? "1.1" : "0.65"}" opacity="${major ? "0.7" : "0.35"}"/>`;
    }
    const romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"];
    let labels = "";
    for (let i = 0; i < 12; i++) {
      const rad = ((i * 30 - 90) * Math.PI) / 180;
      const x = (200 + 148 * Math.cos(rad)).toFixed(2);
      const y = (200 + 148 * Math.sin(rad)).toFixed(2);
      labels += `<text x="${x}" y="${y}" fill="#d4b272" opacity="0.58" font-size="8.5" font-family='"Cinzel", serif' text-anchor="middle" dominant-baseline="central">${romans[i]}</text>`;
    }
    return `
      <svg class="altar-astrolabe-svg" viewBox="0 0 400 400" fill="none" aria-hidden="true">
        <defs>
          <radialGradient id="altarGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#d4b272" stop-opacity="0.14"/>
            <stop offset="65%" stop-color="#d4b272" stop-opacity="0.03"/>
            <stop offset="100%" stop-color="#0e0c0a" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <circle cx="200" cy="200" r="190" fill="url(#altarGlow)"/>
        <g class="astrolabe-ring-outer">
          <circle cx="200" cy="200" r="182" stroke="#d4b272" stroke-width="0.7" opacity="0.32"/>
          <circle cx="200" cy="200" r="176" stroke="#d4b272" stroke-width="1" opacity="0.55"/>
          <circle cx="200" cy="200" r="161" stroke="#d4b272" stroke-width="0.65" opacity="0.32"/>
          ${ticks}
          ${labels}
        </g>
        <g class="astrolabe-ring-inner">
          <circle cx="200" cy="200" r="132" stroke="#d4b272" stroke-width="0.85" opacity="0.45"/>
          <circle cx="200" cy="200" r="126" stroke="#d4b272" stroke-width="0.6" stroke-dasharray="2 4" opacity="0.4"/>
          <ellipse cx="200" cy="200" rx="132" ry="52" stroke="#e8cc92" stroke-width="0.8" opacity="0.34" transform="rotate(-23.4 200 200)"/>
          <ellipse cx="200" cy="200" rx="132" ry="52" stroke="#d4b272" stroke-width="0.65" opacity="0.24" transform="rotate(23.4 200 200)"/>
          <polygon points="200,88 210,190 312,200 210,210 200,312 190,210 88,200 190,190" stroke="#d4b272" stroke-width="0.75" opacity="0.38"/>
        </g>
        <line x1="200" y1="16" x2="200" y2="384" stroke="#d4b272" stroke-width="0.55" opacity="0.22"/>
        <line x1="16" y1="200" x2="384" y2="200" stroke="#d4b272" stroke-width="0.55" opacity="0.22"/>
        <circle cx="200" cy="200" r="36" stroke="#d4b272" stroke-width="0.9" opacity="0.55" fill="#0e0c0a" fill-opacity="0.72"/>
        <circle cx="200" cy="200" r="28" stroke="#d4b272" stroke-width="0.55" stroke-dasharray="1.5 2.5" opacity="0.45"/>
        <circle cx="200" cy="200" r="5" stroke="#e8cc92" stroke-width="1.1" opacity="0.9"/>
        <circle cx="200" cy="200" r="1.8" fill="#e8cc92"/>
      </svg>
    `;
  }

  window.ATELIER_SVG_THEME = ATELIER_SVG_THEME;
  window.getAtelierUiTheme = getAtelierUiTheme;
  window.getAtelierSvgTheme = getAtelierSvgTheme;
  window.ATELIER_ICONS = ICON_PATHS;
  window.getAtelierIcon = getAtelierIcon;
  window.renderBrandSolarSvg = renderBrandSolarSvg;
  window.renderAltarAstrolabeSvg = renderAltarAstrolabeSvg;
})();
