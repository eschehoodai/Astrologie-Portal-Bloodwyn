# Design System Specification: Himmelsarchiv — Architectural Gallery & Warm Atelier

## 1. Visual Philosophy & Atmosphere
**Himmelsarchiv** is a refined professional astrology and cultural-astronomy practitioner dashboard (70 astronomical & metaphysical modules across 6 pillars). Its visual identity combines **clean Swiss-editorial white-gray clarity** with **tactile warm sand/beige functional zones**, **brushed champagne-gold precision accents**, and **deep charcoal/obsidian contrast anchors**.

- **Aesthetic Balance:** Calm, authoritative, luminous, and uncluttered — never kitschy, mystical-neon, or overly dark-gothic. Think of an architectural gallery housing precision brass astronomical instruments on warm limestone and matte alabaster.
- **Proportion Rule (60 / 20 / 10 / 10):**
  - **60% Crisp White-Gray (Primary Canvas & Cards):** Pure white elevated cards (`#FFFFFF`) floating over cool-neutral gallery light-gray (`#F4F4F5`) with hairline silver-gray borders (`#E4E4E7`).
  - **20% Warm Sand & Beige (Tactile Warmth):** Soft alabaster-beige (`#F5EFE6`) and champagne-sand (`#EBE3D5`) reserved for secondary functional zones — quick-input panel, preset rows, warm sidebar or active nav surfaces, table headers, subtle callouts, and soft badges.
  - **10% Deep Charcoal / Obsidian Anchors (Focus & Depth):** Deep warm charcoal (`#181716` / `#22201E`) for primary typography, primary CTA buttons, dark astronomical chart/radix stages (so brass lines glow cleanly), and optional high-contrast anchor panels (such as a dark sidebar or dark active-client focal card).
  - **10% Brushed Champagne-Gold (Precision Accents):** Burnished antique gold (`#8F6B24` / `#785719`) for WCAG-AA compliant text/icons on light surfaces, and luminous champagne gold (`#C9A45C` / `#DEC080`) for hairlines, active state indicators, badges, focus rings, and accents on dark surfaces.

---

## 2. Color Palette & Semantic Roles

### Light Mode (Default: "Gallery White-Gray, Warm Sand & Brushed Gold")
| Role | Token | Hex | Contrast / Usage |
| :--- | :--- | :--- | :--- |
| App Canvas | `--surface-canvas` | `#F4F4F5` | Primary page background (cool gallery white-gray) |
| Elevated Card | `--surface-card` | `#FFFFFF` | Main content cards, KPI cards, dialogs |
| Warm Sand Panel | `--surface-warm` | `#F5EFE6` | Quick-input zone, secondary panels, warm sidebar option, table headers |
| Warm Sand Hover / Pill | `--surface-warm-subtle` | `#EBE3D5` | Hover states inside warm zones, preset pills, secondary chips |
| Hairline Border (Neutral) | `--border-subtle` | `#E4E4E7` | Standard 1px card & container borders |
| Hairline Border (Warm) | `--border-warm` | `#DFD5C5` | Borders separating warm sand/beige sections |
| Dark Contrast Anchor | `--surface-anchor` | `#181716` | Primary CTA buttons, radix chart stage, dark accent card/sidebar option |
| Dark Anchor Elevated | `--surface-anchor-elevated` | `#23211E` | Secondary controls inside dark anchor surfaces |
| Primary Text | `--text-primary` | `#181716` | Headings & key metrics (`17.6:1` on `#FFFFFF`) |
| Secondary Text | `--text-secondary` | `#44423E` | Body copy & descriptions (`9.8:1` on `#FFFFFF`) |
| Muted Text | `--text-muted` | `#66625B` | Metadata, labels, timestamps (`6.0:1` on `#FFFFFF`, AA compliant) |
| Text on Dark Anchor | `--text-on-dark` | `#F6F4EF` | Crisp warm ivory text on `#181716` (`16.2:1`) |
| Gold Text / Icon (AA) | `--accent-text` | `#8F6B24` | Active links, icon strokes, badges on light (`4.8:1` on `#FFFFFF`) |
| Gold Hover (AA) | `--accent-hover` | `#745418` | Hover state for gold interactive text/buttons (`6.9:1` on `#FFFFFF`) |
| Champagne Gold (Accent) | `--accent-gold` | `#C9A45C` | Active indicator bars, hairlines, icons/highlights on dark `#181716` (`7.8:1`) |
| Soft Gold Tint | `--accent-soft` | `#F7EFE0` | Active nav pill highlight & soft gold tag fill |
| Status Healthy (Sage) | `--status-ok` | `#2E6B47` | Ephemeris healthy indicator (`#E7F3EC` soft fill) |
| Status Warning (Ochre) | `--status-warn` | `#945B13` | Attention notices (`#FAF0DB` soft fill) |
| Status Error (Crimson) | `--status-err` | `#A93A32` | Validation errors (`#FAEAE8` soft fill) |

### Dark Mode (`html[data-theme="dark"]`: "Warm Obsidian & Champagne Gold")
- **Canvas:** `#11100F` · **Sidebar:** `#161412` · **Card:** `#1C1A17` · **Subtle Warm Surface:** `#25221D`
- **Borders:** `#2E2A24` (subtle) · `#3E382F` (hover/emphasis)
- **Typography:** Primary `#F4F0E8` · Secondary `#CFC8BC` · Muted `#A69E90`
- **Gold Accent:** Primary `#D4B272` · Hover `#E8CC92` · Soft Tint `rgba(212, 178, 114, 0.14)`

---

## 3. Typography & Hierarchy
All fonts are locally hosted WOFF2 assets (zero external network requests):

- **Editorial Display / Section Titles:** `Cormorant Garamond`, Georgia, serif (weights 500–600; tight `-0.015em` tracking for page H1s and KPI values where refined editorial poise fits).
- **Brand Crest / Engraved Micro-Headers:** `Cinzel`, serif (used sparingly for the *Himmelsarchiv* logotype and astronomical engravings, letter-spacing `0.08em`).
- **Primary UI Sans:** `Plus Jakarta Sans`, system-ui, sans-serif (weights 400, 500, 600, 700) — all navigation links, forms, tables, card headings, buttons, and body copy.
- **Technical Monospace:** `JetBrains Mono`, monospace (tabular numerals `font-variant-numeric: tabular-nums`) — coordinates, degrees, aspect orbs, timestamps, Rodden ratings, and pill counters.

### Type Scale
- **Page Title (H1):** `28px` / `1.2` line-height, `Cormorant Garamond` 600 or crisp `Plus Jakarta Sans` 600.
- **Card / Section Title (H2):** `16px` / `1.35`, `Plus Jakarta Sans` 600.
- **KPI Metric Value:** `22–26px` / `1.2`, `Plus Jakarta Sans` 600 (`tabular-nums`).
- **Body / Table Cells:** `14px` / `1.5`, `Plus Jakarta Sans` 400–500.
- **Micro Labels / Section Eyebrows:** `11px` / `1.2`, uppercase, tracking `0.08em`, `Plus Jakarta Sans` 600, muted stone `#66625B`.

---

## 4. Layout Grid, Spacing & Elevation
- **App Shell Geometry:**
  - Persistent left sidebar: `256px` expanded (`68px` collapsed), off-canvas drawer below `1024px`.
  - Sticky topbar: `56px` height, translucent alabaster backdrop (`rgba(255, 255, 255, 0.88)` + `backdrop-filter: blur(12px)`), `1px solid #E4E4E7` bottom hairline.
  - Main content container: max-width `1320px`, generous outer padding (`28px 32px` desktop, `16px` mobile), strictly **zero horizontal overflow** at `1440×900` and `375×812`.
- **Spacing Scale:** `4px` base unit (`8px`, `12px`, `16px`, `20px`, `24px`, `32px`).
- **Border Radius:**
  - Cards & Panels: `14px`
  - Inputs, Buttons, Nav Items: `10px`
  - Pills, Badges, Status Chips: `9999px`
- **Elevation & Depth:**
  - Prefer crisp `1px` borders over heavy drop shadows.
  - Subtle warm-neutral elevation only on interactive cards & floating menus: `0 1px 2px rgba(24, 23, 22, 0.04), 0 4px 12px rgba(24, 23, 22, 0.03)`.

---

## 5. Component Design Rules
1. **Sidebar (`#dash-sidebar`):** Clean vertical hierarchy with a minimal brass sun-seal emblem + *Himmelsarchiv* wordmark, uppercase group labels (`Praxis`, `6 Fach-Säulen`), refined 1.25px brass line icons, compact count badges in monospace, and a crisp gold active indicator (left accent bar or warm soft-gold pill).
2. **Topbar (`#dash-topbar`):** Left breadcrumb trail, right utility cluster (ephemeris status pill with sage dot, subtle theme switcher, practitioner menu).
3. **KPI Strip (`.dash-kpi-grid`):** 3 balanced cards with generous whitespace, uppercase micro-label, bold value, and crisp muted subtitle. Optional single dark charcoal anchor card (`#181716` with `#C9A45C` gold label) for immediate focal weight.
4. **Warm Beige Input & Preset Surfaces:** Birth-data quick form and preset buttons sit inside a warm sand (`#F5EFE6`) inset container with pure white (`#FFFFFF`) inputs, subtle `#DFD5C5` borders, gold focus rings (`0 0 0 3px rgba(201, 164, 92, 0.22)`), and a deep charcoal (`#181716`) primary submit CTA.
5. **6-Pillar Grid & Module Catalog:** Clean 2–3 column card grid on `#FFFFFF` with `#E4E4E7` hairlines, warm-beige icon medallions (`#F5EFE6` + `#8F6B24` SVG stroke), monospace module count pills, and refined gold border highlight on hover.
6. **Astrological Workbenches (70 Modules):** Strictly preserves the 3-zone structure — **Zone 1:** Dark obsidian chart stage (`#161412`) with luminous gold/mineral SVG geometry + concise Big-Three summary; **Zone 2:** Tabbed detail inspector on white/warm-gray; **Zone 3 (bottom):** Editorial Practitioner Briefing card (`.ai-panel`) styled as a warm-sand/alabaster reading sheet.

---

## 6. Hard Guardrails & Do's / Don'ts
- **DO** preserve every existing DOM ID, `data-*` attribute, 3-zone view ordering (`.ai-panel` last in all 70 views), and counselor terminology (never display "KI" or "AI" labels in the UI — always use *Berater-Briefing* / *System-Synthese*).
- **DO** maintain WCAG 2.1 AA contrast (`≥ 4.5:1` for body text, `≥ 3:1` for UI controls) in both Light and Dark themes.
- **DON'T** introduce external CSS frameworks, external webfont CDNs, neon gradients, heavy glassmorphism blur stacks, or OS emojis.
