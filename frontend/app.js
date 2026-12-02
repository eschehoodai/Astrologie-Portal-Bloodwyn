"use strict";

const ZODIAC_RING = [
  { name: "Widder", symbol: "♈\uFE0E", color: "#c76852" },
  { name: "Stier", symbol: "♉\uFE0E", color: "#6e9678" },
  { name: "Zwillinge", symbol: "♊\uFE0E", color: "#cfa968" },
  { name: "Krebs", symbol: "♋\uFE0E", color: "#5d84a6" },
  { name: "Löwe", symbol: "♌\uFE0E", color: "#c76852" },
  { name: "Jungfrau", symbol: "♍\uFE0E", color: "#6e9678" },
  { name: "Waage", symbol: "♎\uFE0E", color: "#cfa968" },
  { name: "Skorpion", symbol: "♏\uFE0E", color: "#5d84a6" },
  { name: "Schütze", symbol: "♐\uFE0E", color: "#c76852" },
  { name: "Steinbock", symbol: "♑\uFE0E", color: "#6e9678" },
  { name: "Wassermann", symbol: "♒\uFE0E", color: "#cfa968" },
  { name: "Fische", symbol: "♓\uFE0E", color: "#5d84a6" },
];

const ELEMENT_COLORS = {
  Feuer: "#c76852",
  Erde: "#6e9678",
  Luft: "#cfa968",
  Wasser: "#5d84a6",
};

const ASPECT_COLORS = {
  standard: {
    conjunction: "#e4c98e",
    sextile: "#6e9678",
    square: "#c76852",
    trine: "#5d84a6",
    opposition: "#b85449",
    semisextile: "#7ca287",
    semisquare: "#c27a61",
    sesquiquadrate: "#c27a61",
    quincunx: "#8e78a6",
  },
  huber: {
    rot: "#c76852",
    blau: "#5d84a6",
    gruen: "#6e9678",
    gelb: "#c9a86a",
  },
};

const CATEGORIES = [
  { id: "western_psych", label: "Westlich & Psychologisch" },
  { id: "classical_orient", label: "Klassisch & Orient" },
  { id: "east_himalaya", label: "Ostasien & Himalaya" },
  { id: "south_se_asia", label: "Süd- & Südostasien" },
  { id: "africa_oceania", label: "Afrika & Ozeanien" },
  { id: "america_modern", label: "Amerika, Nordeuropa & Moderne" },
];

const MODULES = [
  {
    id: "western", category: "western_psych", label: "Westliches Horoskop",
    hint: "Trage Datum, Uhrzeit und Ort ein, um dein persönliches Horoskop inkl. Aspekte zu berechnen.",
    emptyTitle: "Bereit für dein persönliches Horoskop",
    emptyDesc: "Gib oben dein Geburtsdatum, deine Geburtsuhrzeit und deinen Geburtsort ein und klicke auf „Berechnen & auswerten“.",
  },
  {
    id: "psychological", category: "western_psych", label: "Psychologische Astrologie",
    hint: "Tiefenpsychologische Analyse (C. G. Jung), Elemente-/Modalitäten-Balance, Hemisphären & Aspektfiguren.",
    emptyTitle: "Bereit für deine Psychologische Analyse",
    emptyDesc: "Gib oben Geburtsdaten und optional ein Fokusthema ein, um Archetypen und innere Dynamiken zu beleuchten.",
  },
  {
    id: "karmic", category: "western_psych", label: "Karmische Astrologie",
    hint: "Untersucht Mondknotenachse (Wahr/Mittel), Pluto-Polaritätspunkt, Vertex, Chiron, Lilith & Rückläufigkeiten.",
    emptyTitle: "Bereit für deine Karmische & Evolutionäre Analyse",
    emptyDesc: "Gib oben Geburtsdaten und Ort ein, um Seelenkompass, Knotenachse und Rückläufigkeitsmuster zu berechnen.",
  },
  {
    id: "huber", category: "western_psych", label: "Huber-Schule (API)",
    hint: "Zwingend mit Koch-Häusern: Alterspunkt (6 Jahre/Haus), Talpunkt-Kurve, Häuser- & Mondknotenhoroskop.",
    emptyTitle: "Bereit für dein Huber-API-Horoskop",
    emptyDesc: "Gib oben Geburtsdaten und das Zieldatum für deinen Alterspunkt ein.",
  },
  {
    id: "uranian", category: "western_psych", label: "Hamburger Schule (Uranisch)", inputMode: "birth",
    hint: "8 Transneptuner (Cupido–Poseidon), 90°-Drehscheibe, Halbsummen-Matrix, Planetenbilder & 6 Häusersysteme.",
    emptyTitle: "Bereit für deine Uranische Analyse",
    emptyDesc: "Gib Geburtsdaten und Scheibenteiler (90°/360°/22,5°) ein, um Halbsummen & Transneptuner zu berechnen.",
  },

  {
    id: "traditional", category: "classical_orient", label: "Klassische Astrologie", inputMode: "birth",
    hint: "7 klassische Planeten, Tag-/Nacht-Sect, Essentielle Würden, Glückspunkt & Jahresprofektion.",
    emptyTitle: "Bereit für dein Klassisches Horoskop",
    emptyDesc: "Gib oben Geburtsdaten und klassisches Haussystem (Ganzzeichen, Alcabitius, Regiomontanus) ein.",
  },
  {
    id: "horary", category: "classical_orient", label: "Stundenastrologie (Horary)", inputMode: "horary",
    hint: "Beantwortet eine konkrete Frage zum Fragezeitpunkt (Regiomontanus-Häuser, Vorbedingungen & Void of Course).",
    emptyTitle: "Bereit für deine Stundenastrologie-Frage",
    emptyDesc: "Nutze „⏱ Jetzt-Zeit übernehmen“, formuliere deine Frage und wähle deinen aktuellen Standort.",
  },
  {
    id: "mundane", category: "classical_orient", label: "Mundanastrologie", inputMode: "mundane",
    hint: "Staatshoroskope inkl. Transite ODER Widder-Ingress, Finsternisse & Große Zyklen eines Zieljahres.",
    emptyTitle: "Bereit für deine Mundan-Analyse",
    emptyDesc: "Wähle oben einen Staat oder den Widder-Ingress-Modus sowie dein Zieljahr.",
  },
  {
    id: "persian_arabic", category: "classical_orient", label: "Arabisch-Persisch (Firdaria)", inputMode: "birth",
    hint: "75-Jahres-Firdaria-Zeitachse (Abu Ma'shar), Almuten Figuris (Ibn Ezra), Planetenstunde & 7 Hermetische Lose.",
    emptyTitle: "Bereit für deine Arabisch-Persische Analyse",
    emptyDesc: "Gib oben Geburtsdaten, Ort und einen optionalen Stichtag für deine Firdaria-Periode ein.",
  },

  {
    id: "bazi", category: "east_himalaya", label: "BaZi (4 Säulen)", inputMode: "birth",
    hint: "Berechnet deine Vier Säulen des Schicksals mit Wahrer Sonnenzeit, 5 Elementen & Da-Yun-Zyklen.",
    emptyTitle: "Bereit für deine Vier Säulen (BaZi)",
    emptyDesc: "Gib oben Geburtsdaten, Ort und Geschlecht ein.",
  },
  {
    id: "chinese_astro", category: "east_himalaya", label: "Chinesische Astrologie", inputMode: "birth",
    hint: "Chinesischer Mondkalender, exaktes Mond-Neujahr, 4 Tierzeichen, San He/Liu He/Chong & Jahresausblick.",
    emptyTitle: "Bereit für dein Chinesisches Mondhoroskop",
    emptyDesc: "Gib oben Geburtsdaten, Ort, Geschlecht und Zieljahr ein.",
  },
  {
    id: "fengshui", category: "east_himalaya", label: "Feng Shui (Kua & Sterne)", inputMode: "birth",
    hint: "Kombiniert deine persönliche Kua-Zahl (Ba Zhai) mit der 3×3 Xuan-Kong-Matrix deines Hauses.",
    emptyTitle: "Bereit für dein Persönliches Feng Shui",
    emptyDesc: "Gib Geburtsdaten, Geschlecht sowie Baujahr und Blickrichtung deines Hauses ein.",
  },
  {
    id: "vedic", category: "south_se_asia", label: "Vedische Astrologie (Jyotish)", inputMode: "birth",
    hint: "Siderisches Chart (Lahiri/Raman/KP), 27 Nakshatras, D1/D9 Navamsha & Vimshottari Dasha.",
    emptyTitle: "Bereit für dein Jyotish-Horoskop",
    emptyDesc: "Gib Geburtsdaten, Ort und gewünschtes Ayanamsa ein.",
  },
  {
    id: "tibetan", category: "east_himalaya", label: "Tibetische Astrologie", inputMode: "birth",
    hint: "Verbindet Elementar-Astrologie (Nagtsi: Mewa, Parkha, 5 Kräfte) mit dem Phugpa-Mondkalender (Kartsi).",
    emptyTitle: "Bereit für dein Tibetisches Horoskop",
    emptyDesc: "Gib Geburtsdaten, Ort, Geschlecht und einen optionalen Stichtag ein.",
  },
  {
    id: "ziwei", category: "east_himalaya", label: "Zi Wei Dou Shu", inputMode: "birth",
    hint: "Chinesische Purpurstern-Astrologie: 12 Paläste, 14 Hauptsterne, Si Hua & 10-Jahres-Dekaden.",
    emptyTitle: "Bereit für dein Zi-Wei-Dou-Shu-Horoskop",
    emptyDesc: "Gib Geburtsdaten, Ort, Geschlecht und das gewünschte Zieljahr ein.",
  },
  {
    id: "nine_star_ki", category: "east_himalaya", label: "Nine Star Ki", inputMode: "birth",
    hint: "Japanische Neun-Sterne-Astrologie (Li-Chun-Grenze, Haupt-/Charakter-/Energiezahl & 9-Jahres-Zyklus).",
    emptyTitle: "Bereit für dein Nine-Star-Ki-Profil",
    emptyDesc: "Gib Geburtsdaten, Ort und optional einen Stichtag für das aktuelle Lo-Shu-Jahr ein.",
  },

  {
    id: "human_design", category: "america_modern", label: "Human Design", inputMode: "birth",
    hint: "Berechnet dein Human Design (Typ, Strategie, Autorität, Profil & BodyGraph) über den 88°-Sonnenbogen.",
    emptyTitle: "Bereit für dein Human Design Chart",
    emptyDesc: "Gib oben Geburtsdaten und Geburtsort ein, um dein BodyGraph zu berechnen.",
  },
  {
    id: "maya", category: "america_modern", label: "Maya (Tzolkin)", inputMode: "calendar",
    hint: "Berechnet Kin, 20 Tageszeichen, 13 Töne, Trecena, Haab & Lange Zählung (GMT 584283). Uhrzeit/Ort optional.",
    emptyTitle: "Bereit für dein Maya-Tzolkin-Profil",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional für Sonnenaufgangs-Check).",
  },
  {
    id: "celtic", category: "america_modern", label: "Keltische Bäume", inputMode: "calendar",
    hint: "Bestimmt dein keltisches Baumzeichen nach dem 21-Baum-Kalender (Graves/Delsol). Nur Datum nötig.",
    emptyTitle: "Bereit für dein Keltisches Baumzeichen",
    emptyDesc: "Gib oben mindestens Tag, Monat und Jahr ein.",
  },
  {
    id: "egyptian", category: "africa_oceania", label: "Ägyptische Astrologie", inputMode: "calendar",
    hint: "Bestimmt Schutzgottheit, historischen 10°-Dekan & Leitstern Sirius (sefstars.txt). Uhrzeit/Ort optional.",
    emptyTitle: "Bereit für dein Ägyptisches Sternenprofil",
    emptyDesc: "Tag, Monat und Jahr genügen; mit Uhrzeit & Ort wird zusätzlich dein Aszendenten-Dekan berechnet.",
  },
  {
    id: "aztec", category: "america_modern", label: "Aztekisch (Tonalpohualli)", inputMode: "calendar",
    hint: "Berechnet Tonalpohualli (260 Tage), Trecena, 9 Herren der Nacht, Heilige Vögel & Xiuhpohualli (365 Tage).",
    emptyTitle: "Bereit für dein Aztekisches Zeichen",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional für Sonnenaufgangs-Prüfung).",
  },
  {
    id: "mahabote", category: "south_se_asia", label: "Burmesisch (Mahabote)", inputMode: "calendar",
    hint: "8 Wochentags-Tiere (inkl. Mittwoch Vor-/Nachmittag) & 7 Mahabote-Häuser nach Myanmar-Era.",
    emptyTitle: "Bereit für dein Mahabote-Horoskop",
    emptyDesc: "Datum genügt (bei Mittwoch wird Uhrzeit für Vormittag/Nachmittag empfohlen).",
  },
  {
    id: "pawukon", category: "south_se_asia", label: "Balinesisch (Pawukon)", inputMode: "calendar",
    hint: "Balinesischer 210-Tage-Zyklus: 30 Wukus, alle 10 parallelen Wewaran-Wochen, Urip & Otonan.",
    emptyTitle: "Bereit für dein Pawukon-Profil",
    emptyDesc: "Datum genügt; optionaler Stichtag zeigt Galungan-Abstand & aktuelles Wuku.",
  },
  {
    id: "kabbalah", category: "classical_orient", label: "Kabbalistisch (Mazal)", inputMode: "birth",
    hint: "Hebräisches Geburtsdatum (inkl. Sonnenuntergangs-Wechsel), Mazal, 10 Sephiroth am Lebensbaum & Tikkun.",
    emptyTitle: "Bereit für deinen Kabbalistischen Lebensbaum",
    emptyDesc: "Gib Geburtsdaten, Uhrzeit und Geburtsort ein (wichtig für den Sonnenuntergangs-Check).",
  },
  {
    id: "korean_tojeong", category: "east_himalaya", label: "Koreanisch (Tojeong Bigyeol)", inputMode: "calendar",
    hint: "Berechnet deinen 3-stelligen Tojeong-Bigyeol-Code (111–863) über den Mondkalender & 12 Monatsimpulse.",
    emptyTitle: "Bereit für dein Koreanisches Tojeong Bigyeol",
    emptyDesc: "Geburtsdatum und Zieljahr genügen (Monddatum wird automatisch ermittelt).",
  },
  {
    id: "thai_thaksa", category: "south_se_asia", label: "Thailändisch (Maha Thaksa)", inputMode: "calendar",
    hint: "8 Planeten im Uhrzeigersinn (inkl. Mittwoch-Nacht = Rahu), Glücksfarbe Si, Kalakini & Thaksa Jorn.",
    emptyTitle: "Bereit für dein Thailändisches Maha Thaksa",
    emptyDesc: "Datum genügt (Uhrzeit optional für 06:00-Uhr-Grenze & Mittwoch-Nacht).",
  },
  {
    id: "javanese_weton", category: "south_se_asia", label: "Javanisch (Weton & Primbon)", inputMode: "calendar",
    hint: "35-Tage-Selapan-Zyklus (Wochentag + Pasaran), Neptu-Summe, Pancasuda & Rakam nach Primbon Jawa.",
    emptyTitle: "Bereit für dein Javanisches Weton",
    emptyDesc: "Tag, Monat und Jahr genügen (plus optionaler Stichtag für das nächste Selapan).",
  },
  {
    id: "ethiopian", category: "africa_oceania", label: "Äthiopisch (Awde Negest)", inputMode: "calendar",
    hint: "13-Monate-Kalender (Meskerem–Pagume), 4 Evangelisten-Jahre, Awde-Negest-Zeichen & Namensresonanz.",
    emptyTitle: "Bereit für dein Äthiopisches Profil",
    emptyDesc: "Tag, Monat und Jahr genügen (Name optional für die Awde-Negest-Resonanz).",
  },
  {
    id: "malagasy", category: "africa_oceania", label: "Madagassisch (Vintana & Sikidy)", inputMode: "birth",
    hint: "12 Vintana-Schicksalsrichtungen im traditionellen Haus + 16-Spalten-Sikidy-Geomantie-Tableau.",
    emptyTitle: "Bereit für dein Madagassisches Vintana",
    emptyDesc: "Gib Geburtsdatum, Uhrzeit und Geburtsort ein.",
  },
  {
    id: "west_african", category: "africa_oceania", label: "Westafrika (Akan & Ifá)", inputMode: "calendar",
    hint: "Akan-Seelenname (Kradin) nach Geburtswochentag & Yoruba Ifá-Odu (256 binäre Muster).",
    emptyTitle: "Bereit für dein Westafrikanisches Profil",
    emptyDesc: "Geburtsdatum & Geschlecht genügen (Uhrzeit optional für die Odu-Feinbestimmung).",
  },
  {
    id: "maori", category: "africa_oceania", label: "Māori (Maramataka)", inputMode: "birth",
    hint: "30 traditionelle Mondnächte (Whiro bis Mutuwhenua) nach exakter Mondphase & Matariki-Zyklus.",
    emptyTitle: "Bereit für dein Māori Maramataka",
    emptyDesc: "Gib Geburtsdatum, Uhrzeit, Ort und optional einen Stichtag ein.",
  },
  {
    id: "inca_anden", category: "america_modern", label: "Inka / Anden (Chakana)", inputMode: "calendar",
    hint: "Andenkreuz (Chakana), 4 Raymi-Sonnenfeste, 12 Anden-Monate & 7 Milchstraßen-Dunkelwolken.",
    emptyTitle: "Bereit für deine Anden-Kosmologie",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional).",
  },
  {
    id: "australian_emu", category: "africa_oceania", label: "Australien (Emu in the Sky)", inputMode: "calendar",
    hint: "Emu-in-the-Sky-Sternenphase (Gugurmin) & die 6 Noongar-Jahreszeiten. Nur Datum nötig.",
    emptyTitle: "Bereit für den Himmels-Emu",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional).",
  },
  {
    id: "native_wheel", category: "america_modern", label: "Nordamerika (Medizinrad)", inputMode: "calendar",
    hint: "12 Mond-Totemtiere, 4 Himmelsrichtungen, Klans & Polaritäts-Totem ab Wintersonnenwende.",
    emptyTitle: "Bereit für dein Medizinrad",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional).",
  },
  {
    id: "babylonian", category: "classical_orient", label: "Babylon (MUL.APIN)", inputMode: "birth",
    hint: "Mesopotamische Astrologie (Kugler-Ayanamsa): 17 MUL.APIN-Mondpfad-Sternbilder, Planetengottheiten & Mond-Omina.",
    emptyTitle: "Bereit für dein Babylonisches Horoskop",
    emptyDesc: "Gib Geburtsdatum, Uhrzeit und Geburtsort ein.",
  },
  {
    id: "zoroastrian", category: "classical_orient", label: "Zoroastrisch (Yazata-Kalender)", inputMode: "calendar",
    hint: "Altpersischer Sonnenkalender ab exaktem Nowruz: 30 Tages-Yazatas (Roz), 12 Monate, Jashan & 5 Gatha-Tage.",
    emptyTitle: "Bereit für deinen Zoroastrischen Kalender",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional).",
  },
  {
    id: "nordic_runes", category: "america_modern", label: "Nordisch (24 Futhark-Runen)", inputMode: "calendar",
    hint: "24 Runen-Halbmonate des Älteren Futhark (je 15° Sonnenlänge), 3 Aettir, Blót-Feste & Stundenrune.",
    emptyTitle: "Bereit für deine Geburtsrune",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit optional für zusätzliche Stundenrune).",
  },
  {
    id: "slavic_wheel", category: "america_modern", label: "Altslawisch (Jahresrad)", inputMode: "calendar",
    hint: "12 altslawische Naturmonate, Schutzgottheiten (Swarog bis Rod) & 4 Sonnenfeste.",
    emptyTitle: "Bereit für dein Altslawisches Jahresrad",
    emptyDesc: "Tag, Monat und Jahr genügen (Uhrzeit & Ort optional).",
  },
];

const MODULE_MAP = Object.fromEntries(MODULES.map((m) => [m.id, m]));
const ACTIVE_MODULE_IDS = MODULES.filter((m) => !m.soon).map((m) => m.id);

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
const emptyState = document.getElementById("empty-state");

let activeCategory = "western_psych";
let activeModule = "western";
let searchTimer = null;
const moduleDataCache = Object.fromEntries(ACTIVE_MODULE_IDS.map((id) => [id, null]));

function escapeHtml(text) {
  return String(text ?? "")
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

  const formatInline = (str) => escapeHtml(str).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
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
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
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

function renderRadix(data, opts = {}) {
  const {
    svgId = "radix-svg",
    tooltipId = "radix-tooltip",
    showAspects = true,
    colorMode = "standard",
    showMinor = false,
    extraMarkers = [],
  } = opts;

  const svg = document.getElementById(svgId);
  const tooltip = document.getElementById(tooltipId);
  if (!svg || !tooltip) return;
  svg.innerHTML = "";

  const T = window.ATELIER_SVG_THEME || {};
  const ROMAN_HOUSES = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];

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

  // Kupferstich-SVG-Definitionen (radialer Obsidian-Grund & subtiler Messing-Schimmer)
  const defs = createSvgEl("defs", {});
  const bgGradId = `${svgId}-obsidian-grad`;
  const radGrad = createSvgEl("radialGradient", { id: bgGradId, cx: "50%", cy: "50%", r: "50%" });
  radGrad.appendChild(createSvgEl("stop", { offset: "0%", "stop-color": "#16141b" }));
  radGrad.appendChild(createSvgEl("stop", { offset: "68%", "stop-color": "#0d0c10" }));
  radGrad.appendChild(createSvgEl("stop", { offset: "100%", "stop-color": "#08080a" }));
  defs.appendChild(radGrad);
  svg.appendChild(defs);

  // Äußerer gravierter Messing-Doppelring
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rOuter + 12,
      fill: "none", stroke: "rgba(201, 168, 106, 0.2)", "stroke-width": 0.75,
    })
  );
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rOuter + 5,
      fill: `url(#${bgGradId})`, stroke: T.brass || "#c9a86a", "stroke-width": 1.25, "stroke-opacity": 0.72,
    })
  );

  // 12 Tierkreis-Sektoren mit 1°/5°/10°-Messing-Vernier-Skala
  for (let i = 0; i < 12; i++) {
    const sign = ZODIAC_RING[i];
    const startLon = i * 30;
    const endLon = (i + 1) * 30;
    const startSvg = eclipticToSvgDeg(startLon, acLon);
    const endSvg = eclipticToSvgDeg(endLon, acLon);

    svg.appendChild(
      createSvgEl("path", {
        d: describeAnnularSector(cx, cy, rOuter, rZodiacInner, startSvg, endSvg),
        fill: sign.color, "fill-opacity": 0.065,
        stroke: "rgba(201, 168, 106, 0.34)", "stroke-width": 0.9,
      })
    );

    // Feine 1°- und 5°-Gravur-Teilstriche (Uranometria-Messing-Skala)
    for (let d = 1; d < 30; d++) {
      const tickDeg = eclipticToSvgDeg(startLon + d, acLon);
      const isTen = d % 10 === 0;
      const isFive = d % 5 === 0;
      const len = isTen ? 10 : isFive ? 6.5 : 3.2;
      const p1 = polarToCartesian(cx, cy, rZodiacInner, tickDeg);
      const p2 = polarToCartesian(cx, cy, rZodiacInner + len, tickDeg);
      svg.appendChild(
        createSvgEl("line", {
          x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y,
          stroke: isTen ? (T.brassBright || "#e4c98e") : (T.brass || "#c9a86a"),
          "stroke-opacity": isTen ? 0.65 : isFive ? 0.45 : 0.22,
          "stroke-width": isTen ? 1.05 : isFive ? 0.8 : 0.55,
        })
      );
    }

    const midSvg = eclipticToSvgDeg(startLon + 15, acLon);
    const symPos = polarToCartesian(cx, cy, (rOuter + rZodiacInner) / 2 + 2, midSvg);
    const txt = createSvgEl("text", {
      x: symPos.x, y: symPos.y,
      fill: T.brassBright || "#e4c98e",
      "fill-opacity": 0.9,
      "font-size": 19.5,
      "font-family": '"Segoe UI Symbol", "Apple Symbols", "Noto Sans Symbols", serif',
      "text-anchor": "middle", "dominant-baseline": "central",
    });
    txt.textContent = sign.symbol;
    svg.appendChild(txt);
  }

  // Feiner innerer Gravur-Kreis + Aspekt-Arena
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rInner + 4,
      fill: "none", stroke: "rgba(201, 168, 106, 0.2)", "stroke-width": 0.65,
    })
  );
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rInner,
      fill: "#0a090d", stroke: "rgba(201, 168, 106, 0.48)", "stroke-width": 1.05,
    })
  );

  // Aspekt-Layer innerhalb des Innenkreises
  const allPointsByKey = {};
  for (const p of data.planets || []) allPointsByKey[p.key] = p;
  for (const m of extraMarkers || []) {
    if (m.key && m.longitude !== undefined) allPointsByKey[m.key] = m;
  }
  if (showAspects && Array.isArray(data.aspects) && data.aspects.length) {
    const rAsp = rInner - 3;
    for (const asp of data.aspects) {
      if (!showMinor && asp.is_major === false) continue;
      const pa = allPointsByKey[asp.planet_a_key];
      const pb = allPointsByKey[asp.planet_b_key];
      if (!pa || !pb) continue;

      const p1 = polarToCartesian(cx, cy, rAsp, eclipticToSvgDeg(pa.longitude, acLon));
      const p2 = polarToCartesian(cx, cy, rAsp, eclipticToSvgDeg(pb.longitude, acLon));
      const stroke =
        colorMode === "huber"
          ? ASPECT_COLORS.huber[asp.huber_color] || "#c9a86a"
          : ASPECT_COLORS.standard[asp.type] || "#9b9284";
      const opacity = Math.max(0.32, Math.min(0.92, 1.0 - ((asp.orb || 0) / Math.max(1, asp.max_orb || 8)) * 0.52));
      const line = createSvgEl("line", {
        x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y,
        stroke,
        "stroke-width": asp.orb < 1.2 ? 1.85 : 1.05,
        "stroke-opacity": opacity.toFixed(2),
        "stroke-dasharray": asp.is_major ? "none" : "3.5 3",
        style: "cursor: pointer;",
      });
      const showAspTip = (evt) => {
        const stageRect = svg.parentElement.getBoundingClientRect();
        const relX = evt.clientX - stageRect.left + 12;
        const relY = evt.clientY - stageRect.top - 10;
        tooltip.innerHTML = `
          <div><strong>${escapeHtml(asp.planet_a)} ${escapeHtml(asp.symbol)} ${escapeHtml(asp.planet_b)}</strong></div>
          <div class="mono" style="margin-top:3px;">${escapeHtml(asp.name)} (${asp.angle}°) · Orbis ${Number(asp.orb).toFixed(2)}°</div>
          <div style="margin-top:3px;color:var(--text-muted);font-size:0.76rem;">${escapeHtml(asp.motion === "applying" ? "Zulaufend (Applikation)" : asp.motion === "exact" ? "Exakt" : "Ablaufend (Separation)")}</div>
        `;
        tooltip.style.left = `${Math.min(relX, stageRect.width - 275)}px`;
        tooltip.style.top = `${Math.max(relY, 8)}px`;
        tooltip.classList.remove("hidden");
      };
      line.addEventListener("mouseenter", showAspTip);
      line.addEventListener("mousemove", showAspTip);
      line.addEventListener("mouseleave", () => tooltip.classList.add("hidden"));
      svg.appendChild(line);
    }
  }

  // 12 Häuserlinien & Römische Hausnummern (I–XII)
  const houses = data.houses || [];
  for (let i = 0; i < houses.length; i++) {
    const h = houses[i];
    const nextH = houses[(i + 1) % houses.length];
    const cuspSvg = eclipticToSvgDeg(h.longitude, acLon);
    const isMainAxis = h.house === 1 || h.house === 4 || h.house === 7 || h.house === 10;

    const pOut = polarToCartesian(cx, cy, isMainAxis ? rOuter + 14 : rHouseOuter, cuspSvg);
    const pIn = polarToCartesian(cx, cy, rInner, cuspSvg);

    svg.appendChild(
      createSvgEl("line", {
        x1: pIn.x, y1: pIn.y, x2: pOut.x, y2: pOut.y,
        stroke: isMainAxis ? (T.brassBright || "#e4c98e") : "rgba(201, 168, 106, 0.28)",
        "stroke-width": isMainAxis ? 1.6 : 0.85,
        "stroke-dasharray": isMainAxis ? "none" : "3 3",
      })
    );

    if (h.axis) {
      const labelPos = polarToCartesian(cx, cy, rOuter + 24, cuspSvg);
      const axTxt = createSvgEl("text", {
        x: labelPos.x, y: labelPos.y, fill: T.brassBright || "#e4c98e",
        "font-size": 11.5, "font-weight": 600,
        "font-family": T.fontDisplay || '"Cinzel", serif',
        "letter-spacing": "0.08em",
        "text-anchor": "middle", "dominant-baseline": "central",
      });
      axTxt.textContent = h.axis;
      svg.appendChild(axTxt);
    }

    const span = ((nextH.longitude - h.longitude) % 360 + 360) % 360;
    const midLon = (h.longitude + span / 2) % 360;
    const midSvg = eclipticToSvgDeg(midLon, acLon);
    const numPos = polarToCartesian(cx, cy, rInner + 14, midSvg);
    const numTxt = createSvgEl("text", {
      x: numPos.x, y: numPos.y, fill: "rgba(201, 168, 106, 0.72)",
      "font-size": 9.8, "font-family": T.fontDisplay || '"Cinzel", serif',
      "text-anchor": "middle", "dominant-baseline": "central",
    });
    numTxt.textContent = ROMAN_HOUSES[h.house - 1] || String(h.house);
    svg.appendChild(numTxt);
  }

  // Zentrale gravierte Plakette über Aspektlinien
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: 46, fill: "rgba(9, 9, 12, 0.92)", stroke: "rgba(201, 168, 106, 0.45)", "stroke-width": 0.95,
    })
  );
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: 41, fill: "none", stroke: "rgba(201, 168, 106, 0.22)", "stroke-width": 0.6, "stroke-dasharray": "1.5 2.5",
    })
  );
  const centerTitle = createSvgEl("text", {
    x: cx, y: cy - 6, fill: T.ivory || "#f2ece1",
    "font-size": 9.6, "font-weight": 500,
    "font-family": T.fontDisplay || '"Cinzel", serif',
    "letter-spacing": "0.08em",
    "text-anchor": "middle",
  });
  centerTitle.textContent = (data.house_system_name || "").split(" (")[0].toUpperCase();
  svg.appendChild(centerTitle);

  const centerSub = createSvgEl("text", {
    x: cx, y: cy + 10, fill: T.brass || "#c9a86a",
    "font-size": 8.8, "font-family": T.fontMono || "var(--mono)",
    "text-anchor": "middle",
  });
  centerSub.textContent = data.metadata?.jd_ut ? `JD ${data.metadata.jd_ut.toFixed(1)}` : "";
  svg.appendChild(centerSub);

  // Planeten-Medaillons
  const combinedMarkers = [
    ...(data.planets || []),
    ...(extraMarkers || []).map((m) => ({ ...m, isExtraMarker: true })),
  ];
  const placed = spreadPlanetAngles(combinedMarkers, 10.0);
  for (const item of placed) {
    const p = item.planet;
    const trueSvg = eclipticToSvgDeg(item.lon, acLon);
    const dispSvg = eclipticToSvgDeg(item.displayLon, acLon);

    const pTickOuter = polarToCartesian(cx, cy, rHouseOuter, trueSvg);
    const pTickInner = polarToCartesian(cx, cy, rHouseOuter - 9, trueSvg);
    const pGlyph = polarToCartesian(cx, cy, p.isExtraMarker ? rPlanetRing + 28 : rPlanetRing, dispSvg);
    const pDeg = polarToCartesian(cx, cy, p.isExtraMarker ? rPlanetLabel + 24 : rPlanetLabel, dispSvg);

    const strokeCol = p.color || (p.in_last_sixth ? (T.brassBright || "#e4c98e") : (T.brass || "#c9a86a"));
    svg.appendChild(
      createSvgEl("line", {
        x1: pTickOuter.x, y1: pTickOuter.y, x2: pTickInner.x, y2: pTickInner.y,
        stroke: strokeCol, "stroke-width": 1.6,
      })
    );
    svg.appendChild(
      createSvgEl("line", {
        x1: pTickInner.x, y1: pTickInner.y, x2: pGlyph.x, y2: pGlyph.y,
        stroke: "rgba(201, 168, 106, 0.25)", "stroke-width": 0.8,
      })
    );

    const group = createSvgEl("g", { style: "cursor: pointer;" });
    group.appendChild(
      createSvgEl("circle", {
        cx: pGlyph.x, cy: pGlyph.y, r: p.isExtraMarker ? 12 : 14,
        fill: p.in_last_sixth ? "#1f1910" : "#111015",
        stroke: p.is_retrograde ? (T.fire || "#c76852") : strokeCol,
        "stroke-width": 1.15,
      })
    );

    const glyphTxt = createSvgEl("text", {
      x: pGlyph.x, y: pGlyph.y, fill: T.ivory || "#f2ece1",
      "font-size": p.isExtraMarker ? 11 : 14.5,
      "font-family": '"Segoe UI Symbol", "Apple Symbols", "Noto Sans Symbols", serif',
      "text-anchor": "middle", "dominant-baseline": "central",
    });
    glyphTxt.textContent = p.symbol;
    group.appendChild(glyphTxt);

    if (!p.isExtraMarker && p.degree !== undefined) {
      const degLabel = createSvgEl("text", {
        x: pDeg.x, y: pDeg.y,
        fill: p.is_retrograde ? (T.fire || "#c76852") : (T.muted || "#9b9284"),
        "font-size": 9.4, "font-family": T.fontMono || "var(--mono)",
        "text-anchor": "middle", "dominant-baseline": "central",
      });
      degLabel.textContent = `${String(p.degree).padStart(2, "0")}°${p.is_retrograde ? "R" : ""}`;
      group.appendChild(degLabel);
    }

    const showTooltip = (evt) => {
      const stageRect = svg.parentElement.getBoundingClientRect();
      const relX = evt.clientX - stageRect.left + 12;
      const relY = evt.clientY - stageRect.top - 10;
      const shortDesc = planetDescs[p.key] || p.huber_zone || p.solar_state || "";
      const houseInfo = p.geometric_house
        ? `<div style="margin-top:4px;font-size:0.78rem;">Haus ${p.geometric_house}${
            p.in_last_sixth ? ` → <strong style="color:var(--accent)">Deutungshaus ${p.interpretation_house} (1/6-Regel)</strong>` : ""
          }</div>`
        : "";
      tooltip.innerHTML = `
        <div><strong>${escapeHtml(p.symbol)} ${escapeHtml(p.name)}</strong> ${p.is_retrograde ? '<span class="retro-badge">R</span>' : ""}</div>
        <div class="mono" style="margin-top:4px;">${escapeHtml(p.formatted || "")}</div>
        ${shortDesc ? `<div style="margin-top:3px;color:var(--text-muted);font-size:0.76rem;">${escapeHtml(shortDesc)}</div>` : ""}
        ${houseInfo}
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
window.renderPortalRadix = renderRadix;

function renderWesternRadixFromControls() {
  const data = moduleDataCache.western;
  if (!data) return;
  const showAspects = document.getElementById("toggle-aspects")?.checked ?? true;
  const huberColors = document.getElementById("toggle-huber-colors")?.checked ?? false;
  const showMinor = document.getElementById("toggle-minor-aspects")?.checked ?? false;
  renderRadix(data, {
    svgId: "radix-svg",
    tooltipId: "radix-tooltip",
    showAspects,
    colorMode: huberColors ? "huber" : "standard",
    showMinor,
  });
}

function renderWestern(data) {
  const titleEl = document.getElementById("chart-heading");
  const subEl = document.getElementById("chart-subheading");
  const inp = data.input;
  const meta = data.metadata;
  const summary = data.structured_summary || {};

  titleEl.textContent = inp.name ? `Horoskop-Zusammenfassung · ${inp.name}` : "Deine Horoskop-Zusammenfassung";
  const dateStr = `${String(inp.day).padStart(2, "0")}.${String(inp.month).padStart(2, "0")}.${inp.year} · ${String(inp.hour).padStart(2, "0")}:${String(inp.minute).padStart(2, "0")} Uhr`;
  const locText = inp.location_label ? `${inp.location_label} · ` : "";
  subEl.textContent = `${locText}${dateStr} (${meta.dst_status}, UTC${meta.utc_offset}) · Haussystem ${data.house_system_name}`;

  document.getElementById("status-pills").innerHTML = `
    <span class="tag-dst ${meta.is_dst ? "sommer" : "normal"}">${escapeHtml(meta.dst_status)} (${escapeHtml(meta.utc_offset)})</span>
    <span class="axis-pill">${escapeHtml(data.house_system_name)}</span>
  `;

  document.getElementById("axes-badges").innerHTML = ["AC", "MC", "DC", "IC"]
    .map((ax) => `<span class="axis-pill">${ax}: ${data.angles[ax].dms} ${data.angles[ax].sign_symbol}</span>`)
    .join("");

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
  document.getElementById("protocol-list").innerHTML = rows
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

  document.querySelector("#planets-table tbody").innerHTML = data.planets
    .map((p) => {
      const retroCell = p.is_retrograde ? `<span class="retro-badge" title="Rückläufig (${p.speed}°/d)">R</span>` : "—";
      const houseText = p.in_last_sixth
        ? `Haus ${p.geometric_house} <div class="sixth-badge">→ wirkt in Haus ${p.interpretation_house} (${(p.house_fraction * 100).toFixed(0)}%)</div>`
        : `Haus ${p.geometric_house}`;
      return `
        <tr>
          <td><strong>${escapeHtml(p.symbol)} ${escapeHtml(p.name)}</strong></td>
          <td><div>${escapeHtml(p.sign_symbol)} ${escapeHtml(p.sign)}</div><div class="mono muted" style="font-size:0.77rem;">${escapeHtml(p.dms)}</div></td>
          <td>${retroCell}</td>
          <td>${houseText}</td>
          <td style="font-size:0.81rem;color:#d8e0f5;">${escapeHtml(planetDescs[p.key] || "")}</td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("house-sys-badge").textContent = data.house_system_name;
  document.querySelector("#houses-table tbody").innerHTML = data.houses
    .map((h) => {
      const axisBadge = h.axis ? `<span class="axis-tag">${escapeHtml(h.axis)}</span>` : "";
      return `
        <tr>
          <td><strong>Haus ${h.house}</strong>${axisBadge}</td>
          <td><div>${escapeHtml(h.sign_symbol)} ${escapeHtml(h.sign)}</div><div class="mono muted" style="font-size:0.77rem;">${escapeHtml(h.dms)}</div></td>
          <td style="font-size:0.8rem;color:#d8e0f5;">${escapeHtml(houseDescs[h.house] || "")}</td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("big-three-grid").innerHTML = (summary.big_three || [])
    .map(
      (item) => `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${escapeHtml(item.title)}</h3><span class="pillar-badge">${escapeHtml(item.badge)}</span></div>
        <div class="pillar-pos">${escapeHtml(item.position)}</div>
        <p>${escapeHtml(item.text)}</p>
      </div>
    `
    )
    .join("");

  document.getElementById("elements-bars").innerHTML = (summary.elements || [])
    .map(
      (el) => `
      <div class="el-item" title="${escapeHtml(el.description)}">
        <div class="el-label-row"><strong>${escapeHtml(el.element)}</strong><span class="mono">${el.percent}%</span></div>
        <div class="el-track"><div class="el-fill" style="width:${el.percent}%;background:${ELEMENT_COLORS[el.element] || "#c9a86a"}"></div></div>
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
  highlightsEl.innerHTML = pills.join("");
  highlightsEl.classList.toggle("hidden", !pills.length);

  document.getElementById("western-aspect-count").textContent = `${(data.aspects || []).length} Aspekte`;
  window.PortalModules.renderPatternCards("western-patterns-list", data.aspect_patterns || []);
  window.PortalModules.renderAspectTableRows("#western-aspects-table tbody", data.aspects || [], true);

  renderWesternRadixFromControls();
}

for (const id of ["toggle-aspects", "toggle-huber-colors", "toggle-minor-aspects"]) {
  document.getElementById(id)?.addEventListener("change", renderWesternRadixFromControls);
}

const AI_DOM = {
  western: { loading: "ai-loading", content: "ai-content", notice: "ai-notice", meta: "ai-meta", btn: "reinterpret-btn" },
  traditional: { loading: "trad-ai-loading", content: "trad-ai-content", notice: "trad-ai-notice", meta: "trad-ai-meta", btn: "trad-reinterpret-btn" },
  psychological: { loading: "psych-ai-loading", content: "psych-ai-content", notice: "psych-ai-notice", meta: "psych-ai-meta", btn: "psych-reinterpret-btn" },
  karmic: { loading: "karmic-ai-loading", content: "karmic-ai-content", notice: "karmic-ai-notice", meta: "karmic-ai-meta", btn: "karmic-reinterpret-btn" },
  huber: { loading: "huber-ai-loading", content: "huber-ai-content", notice: "huber-ai-notice", meta: "huber-ai-meta", btn: "huber-reinterpret-btn" },
  horary: { loading: "horary-ai-loading", content: "horary-ai-content", notice: "horary-ai-notice", meta: "horary-ai-meta", btn: "horary-reinterpret-btn" },
  uranian: { loading: "uranian-ai-loading", content: "uranian-ai-content", notice: "uranian-ai-notice", meta: "uranian-ai-meta", btn: "uranian-reinterpret-btn" },
  mundane: { loading: "mundane-ai-loading", content: "mundane-ai-content", notice: "mundane-ai-notice", meta: "mundane-ai-meta", btn: "mundane-reinterpret-btn" },
  human_design: { loading: "hd-ai-loading", content: "hd-ai-content", notice: "hd-ai-notice", meta: "hd-ai-meta", btn: "hd-reinterpret-btn" },
  bazi: { loading: "bazi-ai-loading", content: "bazi-ai-content", notice: "bazi-ai-notice", meta: "bazi-ai-meta", btn: "bazi-reinterpret-btn" },
  chinese_astro: { loading: "cn-ai-loading", content: "cn-ai-content", notice: "cn-ai-notice", meta: "cn-ai-meta", btn: "cn-reinterpret-btn" },
  fengshui: { loading: "fs-ai-loading", content: "fs-ai-content", notice: "fs-ai-notice", meta: "fs-ai-meta", btn: "fs-reinterpret-btn" },
  maya: { loading: "maya-ai-loading", content: "maya-ai-content", notice: "maya-ai-notice", meta: "maya-ai-meta", btn: "maya-reinterpret-btn" },
  celtic: { loading: "celtic-ai-loading", content: "celtic-ai-content", notice: "celtic-ai-notice", meta: "celtic-ai-meta", btn: "celtic-reinterpret-btn" },
  egyptian: { loading: "egyptian-ai-loading", content: "egyptian-ai-content", notice: "egyptian-ai-notice", meta: "egyptian-ai-meta", btn: "egyptian-reinterpret-btn" },
  vedic: { loading: "vedic-ai-loading", content: "vedic-ai-content", notice: "vedic-ai-notice", meta: "vedic-ai-meta", btn: "vedic-reinterpret-btn" },
  tibetan: { loading: "tibetan-ai-loading", content: "tibetan-ai-content", notice: "tibetan-ai-notice", meta: "tibetan-ai-meta", btn: "tibetan-reinterpret-btn" },
  ziwei: { loading: "ziwei-ai-loading", content: "ziwei-ai-content", notice: "ziwei-ai-notice", meta: "ziwei-ai-meta", btn: "ziwei-reinterpret-btn" },
  nine_star_ki: { loading: "nsk-ai-loading", content: "nsk-ai-content", notice: "nsk-ai-notice", meta: "nsk-ai-meta", btn: "nsk-reinterpret-btn" },
  aztec: { loading: "aztec-ai-loading", content: "aztec-ai-content", notice: "aztec-ai-notice", meta: "aztec-ai-meta", btn: "aztec-reinterpret-btn" },
  mahabote: { loading: "mahabote-ai-loading", content: "mahabote-ai-content", notice: "mahabote-ai-notice", meta: "mahabote-ai-meta", btn: "mahabote-reinterpret-btn" },
  pawukon: { loading: "pawukon-ai-loading", content: "pawukon-ai-content", notice: "pawukon-ai-notice", meta: "pawukon-ai-meta", btn: "pawukon-reinterpret-btn" },
  kabbalah: { loading: "kabbalah-ai-loading", content: "kabbalah-ai-content", notice: "kabbalah-ai-notice", meta: "kabbalah-ai-meta", btn: "kabbalah-reinterpret-btn" },
  persian_arabic: { loading: "pa-ai-loading", content: "pa-ai-content", notice: "pa-ai-notice", meta: "pa-ai-meta", btn: "pa-reinterpret-btn" },
  ethiopian: { loading: "eth-ai-loading", content: "eth-ai-content", notice: "eth-ai-notice", meta: "eth-ai-meta", btn: "eth-reinterpret-btn" },
  malagasy: { loading: "mg-ai-loading", content: "mg-ai-content", notice: "mg-ai-notice", meta: "mg-ai-meta", btn: "mg-reinterpret-btn" },
  west_african: { loading: "wa-ai-loading", content: "wa-ai-content", notice: "wa-ai-notice", meta: "wa-ai-meta", btn: "wa-reinterpret-btn" },
  maori: { loading: "maori-ai-loading", content: "maori-ai-content", notice: "maori-ai-notice", meta: "maori-ai-meta", btn: "maori-reinterpret-btn" },
  korean_tojeong: { loading: "kr-ai-loading", content: "kr-ai-content", notice: "kr-ai-notice", meta: "kr-ai-meta", btn: "kr-reinterpret-btn" },
  thai_thaksa: { loading: "thai-ai-loading", content: "thai-ai-content", notice: "thai-ai-notice", meta: "thai-ai-meta", btn: "thai-reinterpret-btn" },
  javanese_weton: { loading: "jw-ai-loading", content: "jw-ai-content", notice: "jw-ai-notice", meta: "jw-ai-meta", btn: "jw-reinterpret-btn" },
  inca_anden: { loading: "inca-ai-loading", content: "inca-ai-content", notice: "inca-ai-notice", meta: "inca-ai-meta", btn: "inca-reinterpret-btn" },
  australian_emu: { loading: "au-ai-loading", content: "au-ai-content", notice: "au-ai-notice", meta: "au-ai-meta", btn: "au-reinterpret-btn" },
  native_wheel: { loading: "nw-ai-loading", content: "nw-ai-content", notice: "nw-ai-notice", meta: "nw-ai-meta", btn: "nw-reinterpret-btn" },
  babylonian: { loading: "bb-ai-loading", content: "bb-ai-content", notice: "bb-ai-notice", meta: "bb-ai-meta", btn: "bb-reinterpret-btn" },
  zoroastrian: { loading: "zr-ai-loading", content: "zr-ai-content", notice: "zr-ai-notice", meta: "zr-ai-meta", btn: "zr-reinterpret-btn" },
  nordic_runes: { loading: "nr-ai-loading", content: "nr-ai-content", notice: "nr-ai-notice", meta: "nr-ai-meta", btn: "nr-reinterpret-btn" },
  slavic_wheel: { loading: "sl-ai-loading", content: "sl-ai-content", notice: "sl-ai-notice", meta: "sl-ai-meta", btn: "sl-reinterpret-btn" },
};

async function fetchInterpretation(moduleName, chartData) {
  const ids = AI_DOM[moduleName];
  if (!ids) return;
  const loadingEl = document.getElementById(ids.loading);
  const contentEl = document.getElementById(ids.content);
  const noticeEl = document.getElementById(ids.notice);
  const metaEl = document.getElementById(ids.meta);
  const btnEl = document.getElementById(ids.btn);

  contentEl.innerHTML = "";
  loadingEl.classList.remove("hidden");
  noticeEl.classList.add("hidden");
  btnEl.disabled = true;

  try {
    const res = await fetch("/api/interpret", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ module: moduleName, chart_data: chartData }),
    });
    const payload = await res.json();
    if (!res.ok) throw new Error(payload.detail || "Auswertung fehlgeschlagen.");

    const ai = payload.ai_interpretation;
    contentEl.innerHTML = renderMarkdownSafe(ai.summary_markdown);
    metaEl.textContent = ai.used_ai
      ? `Erstellt mit ${ai.provider} (${ai.model}) auf Basis deiner exakten Berechnungsdaten`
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
    btnEl.disabled = false;
  }
}

function updateViewVisibility() {
  for (const mod of ACTIVE_MODULE_IDS) {
    const section = document.getElementById(`view-${mod}`);
    if (section) {
      section.classList.toggle("hidden", !(mod === activeModule && Boolean(moduleDataCache[mod])));
    }
  }
  emptyState.classList.toggle("hidden", Boolean(moduleDataCache[activeModule]));
}

function renderNavigation() {
  const catNav = document.getElementById("category-nav");
  const subNav = document.getElementById("submodule-nav");
  const iconHtml = (key) =>
    typeof window.getAtelierIcon === "function"
      ? `<span class="nav-icon" aria-hidden="true">${window.getAtelierIcon(key)}</span>`
      : "";

  catNav.innerHTML = CATEGORIES.map(
    (c) =>
      `<button type="button" class="cat-tab ${c.id === activeCategory ? "active" : ""}" data-cat="${c.id}" role="tab" aria-selected="${c.id === activeCategory}">${iconHtml(c.id)}<span>${escapeHtml(c.label)}</span></button>`
  ).join("");

  catNav.querySelectorAll(".cat-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.cat;
      const catModules = MODULES.filter((m) => m.category === activeCategory);
      if (!catModules.some((m) => m.id === activeModule)) {
        const firstActive = catModules.find((m) => !m.soon);
        if (firstActive) {
          switchModule(firstActive.id);
          return;
        }
      }
      renderNavigation();
    });
  });

  const subs = MODULES.filter((m) => m.category === activeCategory);
  subNav.innerHTML = subs
    .map(
      (m) => `
      <button type="button" class="mod-tab ${m.id === activeModule ? "active" : ""}" data-module="${m.id}" role="tab" aria-selected="${m.id === activeModule}" ${m.soon ? "disabled" : ""}>
        ${iconHtml(m.id)}
        <span>${escapeHtml(m.label)}</span>
        ${m.soon ? '<span class="soon-badge">Demnächst</span>' : ""}
      </button>
    `
    )
    .join("");

  subNav.querySelectorAll(".mod-tab:not(:disabled)").forEach((btn) => {
    btn.addEventListener("click", () => switchModule(btn.dataset.module));
  });
}

function updateFormModeUI() {
  const meta = MODULE_MAP[activeModule] || {};
  const mode = meta.inputMode || "birth";
  const isMundane = mode === "mundane";
  const isCalendar = mode === "calendar";
  const mundaneMode = document.querySelector('input[name="mundane_mode"]:checked')?.value || "state";

  for (const fid of ["field-name", "field-day", "field-month", "field-year", "field-hour", "field-minute"]) {
    document.getElementById(fid)?.classList.toggle("hidden", isMundane);
  }
  const showLocation = !isMundane || mundaneMode === "event";
  document.getElementById("field-location")?.classList.toggle("hidden", !showLocation);
  document.getElementById("coords-drawer")?.classList.toggle("hidden", !showLocation);
  document.getElementById("mundane-state-wrap")?.classList.toggle("hidden", mundaneMode !== "state");

  document.getElementById("hour-label").textContent = isCalendar ? "Stunde (opt.)" : "Stunde";
  document.getElementById("minute-label").textContent = isCalendar ? "Minute (opt.)" : "Minute";
  document.getElementById("form-title-text").textContent =
    mode === "horary"
      ? "Fragezeitpunkt & Standort eingeben"
      : mode === "mundane"
      ? "Mundan-Kontext & Zieljahr wählen"
      : mode === "calendar"
      ? "Kalenderdatum eingeben (Uhrzeit & Ort optional)"
      : "Geburtsdaten eingeben";
  document.getElementById("location-label-text").textContent =
    mode === "horary"
      ? "Aktueller Standort"
      : mode === "mundane"
      ? "Hauptstadt / Bezugsort"
      : mode === "calendar"
      ? "Ort (optional)"
      : "Geburtsort";
}

function switchModule(nextModule) {
  const meta = MODULE_MAP[nextModule];
  if (!meta || meta.soon) return;
  activeModule = nextModule;
  activeCategory = meta.category;
  renderNavigation();

  const optGroups = {
    "opts-western": nextModule === "western",
    "opts-traditional": nextModule === "traditional",
    "opts-psychological": nextModule === "psychological",
    "opts-karmic": nextModule === "karmic",
    "opts-huber": nextModule === "huber",
    "opts-horary": nextModule === "horary",
    "opts-uranian": nextModule === "uranian",
    "opts-mundane": nextModule === "mundane",
    "opts-chinese-astro": nextModule === "chinese_astro",
    "opts-vedic": nextModule === "vedic",
    "opts-tibetan": nextModule === "tibetan",
    "opts-ziwei": nextModule === "ziwei",
    "opts-nine-star-ki": nextModule === "nine_star_ki",
    "opts-mahabote": nextModule === "mahabote",
    "opts-pawukon": nextModule === "pawukon",
    "opts-persian-arabic": nextModule === "persian_arabic",
    "opts-maori": nextModule === "maori",
    "opts-korean-tojeong": nextModule === "korean_tojeong",
    "opts-thai-thaksa": nextModule === "thai_thaksa",
    "opts-javanese-weton": nextModule === "javanese_weton",
    "opts-calendar-note": meta.inputMode === "calendar",
    "opts-human-design": nextModule === "human_design",
    "opts-gender": nextModule === "bazi" || nextModule === "fengshui" || nextModule === "chinese_astro" || nextModule === "tibetan" || nextModule === "ziwei" || nextModule === "west_african",
    "opts-fengshui": nextModule === "fengshui",
  };
  for (const [elId, visible] of Object.entries(optGroups)) {
    document.getElementById(elId)?.classList.toggle("hidden", !visible);
  }

  updateFormModeUI();
  document.getElementById("form-module-hint").textContent = meta.hint;
  document.getElementById("empty-title").textContent = meta.emptyTitle;
  document.getElementById("empty-desc").textContent = meta.emptyDesc;

  errorBox.classList.add("hidden");
  updateViewVisibility();

  const hasDate =
    document.getElementById("day-input").value.trim() &&
    document.getElementById("month-input").value.trim() &&
    document.getElementById("year-input").value.trim();
  const hasFullBirth =
    hasDate &&
    document.getElementById("hour-input").value.trim() !== "" &&
    document.getElementById("minute-input").value.trim() !== "" &&
    searchInput.value.trim().length >= 2;

  const readyHorary = nextModule !== "horary" || document.getElementById("horary-question").value.trim().length >= 3;
  const readyCalendar = meta.inputMode === "calendar" && hasDate;
  const readyBirth = meta.inputMode !== "calendar" && meta.inputMode !== "mundane" && hasFullBirth && readyHorary;
  if ((readyBirth || readyCalendar) && !moduleDataCache[nextModule]) {
    calculateAndRender();
  }
}

document.querySelectorAll('input[name="mundane_mode"]').forEach((el) => {
  el.addEventListener("change", updateFormModeUI);
});

document.getElementById("btn-horary-now")?.addEventListener("click", () => {
  const now = new Date();
  document.getElementById("day-input").value = now.getDate();
  document.getElementById("month-input").value = now.getMonth() + 1;
  document.getElementById("year-input").value = now.getFullYear();
  document.getElementById("hour-input").value = now.getHours();
  document.getElementById("minute-input").value = now.getMinutes();
  try {
    const localTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (localTz && !tzInput.value.trim()) tzInput.value = localTz;
  } catch (_) {}
});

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

async function ensureCoordinatesFromSearch(required = true) {
  const queryCity = searchInput.value.trim();
  if (!latInput.value.trim() || !lonInput.value.trim() || !tzInput.value.trim()) {
    if (queryCity.length < 2) {
      if (required) throw new Error("Bitte gib einen Geburts- oder Ereignisort ein.");
      return false;
    }
    const geoRes = await fetch(`/api/geocode?q=${encodeURIComponent(queryCity)}`);
    const geoPayload = await geoRes.json();
    if (!geoRes.ok || !geoPayload.results?.length) {
      if (required) throw new Error(`Ort „${queryCity}“ konnte nicht gefunden werden. Bitte wähle einen Vorschlag aus.`);
      return false;
    }
    const first = geoPayload.results[0];
    searchInput.value = `${first.city}${first.country ? `, ${first.country}` : ""}`;
    latInput.value = first.latitude;
    lonInput.value = first.longitude;
    tzInput.value = first.timezone;
    searchResults.classList.add("hidden");
  }
  return true;
}

async function calculateAndRender(evt) {
  if (evt && typeof evt.preventDefault === "function") evt.preventDefault();
  errorBox.classList.add("hidden");
  clearTimeout(searchTimer);
  searchResults.classList.add("hidden");

  const meta = MODULE_MAP[activeModule] || {};
  const inputMode = meta.inputMode || "birth";
  const dayVal = document.getElementById("day-input").value.trim();
  const monthVal = document.getElementById("month-input").value.trim();
  const yearVal = document.getElementById("year-input").value.trim();
  const hourVal = document.getElementById("hour-input").value.trim();
  const minuteVal = document.getElementById("minute-input").value.trim();

  if (inputMode !== "mundane") {
    if (!dayVal || !monthVal || !yearVal) {
      errorBox.textContent = "Bitte gib mindestens Tag, Monat und Jahr ein.";
      errorBox.classList.remove("hidden");
      return;
    }
    if (inputMode !== "calendar" && (hourVal === "" || minuteVal === "")) {
      errorBox.textContent = "Bitte gib Tag, Monat, Jahr, Stunde und Minute ein.";
      errorBox.classList.remove("hidden");
      return;
    }
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Berechne…";

  try {
    const mundaneMode = document.querySelector('input[name="mundane_mode"]:checked')?.value || "state";
    const needLoc = inputMode === "mundane" ? mundaneMode === "event" : inputMode !== "calendar";
    const hasCoords = await ensureCoordinatesFromSearch(needLoc);

    const basePayload = {
      name: document.getElementById("name-input").value,
      location_label: searchInput.value,
      day: Number(dayVal),
      month: Number(monthVal),
      year: Number(yearVal),
      hour: hourVal === "" ? 12 : Number(hourVal),
      minute: minuteVal === "" ? 0 : Number(minuteVal),
      latitude: Number(latInput.value || 0),
      longitude: Number(lonInput.value || 0),
      timezone: tzInput.value.trim() || "Europe/Berlin",
    };

    const gender = document.querySelector('input[name="gender"]:checked')?.value || "female";
    let endpoint = "/api/calculate";
    let reqBody = basePayload;

    if (activeModule === "western") {
      endpoint = "/api/calculate";
      reqBody = {
        ...basePayload,
        house_system: document.querySelector('input[name="house_system"]:checked')?.value || "P",
        include_chiron: document.getElementById("opt-chiron").checked,
        include_pholus: document.getElementById("opt-pholus").checked,
        include_lilith: document.getElementById("opt-lilith").checked,
      };
    } else if (activeModule === "traditional") {
      endpoint = "/api/traditional";
      const ty = Number(document.getElementById("trad-target-year").value);
      reqBody = {
        ...basePayload,
        house_system: document.querySelector('input[name="trad_house_system"]:checked')?.value || "W",
        target_year: ty || null,
      };
    } else if (activeModule === "psychological") {
      endpoint = "/api/psychological";
      reqBody = {
        ...basePayload,
        house_system: document.querySelector('input[name="psych_house_system"]:checked')?.value || "P",
        focus_topic: document.getElementById("psych-focus-topic").value || "gesamt",
      };
    } else if (activeModule === "karmic") {
      endpoint = "/api/karmic";
      reqBody = {
        ...basePayload,
        house_system: document.querySelector('input[name="karmic_house_system"]:checked')?.value || "P",
        node_type: document.querySelector('input[name="karmic_node_type"]:checked')?.value || "true",
      };
    } else if (activeModule === "huber") {
      endpoint = "/api/huber";
      reqBody = {
        ...basePayload,
        target_date: document.getElementById("huber-target-date").value || null,
      };
    } else if (activeModule === "horary") {
      const qText = document.getElementById("horary-question").value.trim();
      if (qText.length < 3) {
        throw new Error("Bitte formuliere zuerst eine konkrete Frage (mindestens 3 Zeichen).");
      }
      endpoint = "/api/horary";
      reqBody = {
        ...basePayload,
        question: qText,
        question_house: Number(document.getElementById("horary-house").value) || 7,
      };
    } else if (activeModule === "uranian") {
      endpoint = "/api/uranian";
      reqBody = {
        ...basePayload,
        dial_modulus: Number(document.querySelector('input[name="uranian_modulus"]:checked')?.value || 90),
        orb: Number(document.getElementById("uranian-orb").value || 1.0),
      };
    } else if (activeModule === "mundane") {
      endpoint = "/api/mundane";
      reqBody = {
        mode: mundaneMode,
        state_id: document.getElementById("mundane-state-select").value || "germany_1990",
        target_year: Number(document.getElementById("mundane-target-year").value) || 2026,
        latitude: hasCoords ? Number(latInput.value) : 52.52,
        longitude: hasCoords ? Number(lonInput.value) : 13.405,
        timezone: (hasCoords && tzInput.value.trim()) || "Europe/Berlin",
        location_label: (hasCoords && searchInput.value.trim()) || "Berlin, Deutschland",
      };
    } else if (activeModule === "human_design") {
      endpoint = "/api/human-design";
    } else if (activeModule === "bazi") {
      endpoint = "/api/bazi";
      reqBody = { ...basePayload, gender };
    } else if (activeModule === "chinese_astro") {
      endpoint = "/api/chinese-astro";
      reqBody = {
        ...basePayload,
        gender,
        target_year: Number(document.getElementById("cn-target-year").value) || 2026,
      };
    } else if (activeModule === "vedic") {
      endpoint = "/api/vedic";
      reqBody = {
        ...basePayload,
        ayanamsa: document.querySelector('input[name="vedic_ayanamsa"]:checked')?.value || "lahiri",
        target_date: document.getElementById("vedic-target-date").value || null,
      };
    } else if (activeModule === "tibetan") {
      endpoint = "/api/tibetan";
      reqBody = {
        ...basePayload,
        gender,
        target_date: document.getElementById("tibetan-target-date").value || null,
      };
    } else if (activeModule === "fengshui") {
      endpoint = "/api/fengshui";
      reqBody = {
        ...basePayload,
        gender,
        building_year: Number(document.getElementById("fs-building-year").value) || 2024,
        facing_degree: Number(document.getElementById("fs-facing-deg").value) || 0,
        target_year: Number(document.getElementById("fs-target-year").value) || 2026,
      };
    } else if (activeModule === "ziwei") {
      endpoint = "/api/ziwei";
      reqBody = {
        ...basePayload,
        gender,
        target_year: Number(document.getElementById("ziwei-target-year").value) || 2026,
      };
    } else if (activeModule === "nine_star_ki") {
      endpoint = "/api/nine-star-ki";
      reqBody = {
        ...basePayload,
        target_date: document.getElementById("nine-star-ki-target-date").value || null,
      };
    } else if (activeModule === "kabbalah") {
      endpoint = "/api/kabbalah";
      reqBody = basePayload;
    } else if (activeModule === "persian_arabic") {
      endpoint = "/api/persian-arabic";
      reqBody = {
        ...basePayload,
        target_date: document.getElementById("persian-arabic-target-date").value || null,
      };
    } else if (activeModule === "malagasy") {
      endpoint = "/api/malagasy";
      reqBody = basePayload;
    } else if (activeModule === "maori") {
      endpoint = "/api/maori";
      reqBody = {
        ...basePayload,
        target_date: document.getElementById("maori-target-date").value || null,
      };
    } else if (activeModule === "babylonian") {
      endpoint = "/api/babylonian";
      reqBody = basePayload;
    } else if (
      activeModule === "maya" ||
      activeModule === "celtic" ||
      activeModule === "egyptian" ||
      activeModule === "aztec" ||
      activeModule === "mahabote" ||
      activeModule === "pawukon" ||
      activeModule === "ethiopian" ||
      activeModule === "west_african" ||
      activeModule === "korean_tojeong" ||
      activeModule === "thai_thaksa" ||
      activeModule === "javanese_weton" ||
      activeModule === "inca_anden" ||
      activeModule === "australian_emu" ||
      activeModule === "native_wheel" ||
      activeModule === "zoroastrian" ||
      activeModule === "nordic_runes" ||
      activeModule === "slavic_wheel"
    ) {
      const slugMap = {
        west_african: "west-african",
        korean_tojeong: "korean-tojeong",
        thai_thaksa: "thai-thaksa",
        javanese_weton: "javanese-weton",
        inca_anden: "inca-anden",
        australian_emu: "australian-emu",
        native_wheel: "native-wheel",
        nordic_runes: "nordic-runes",
        slavic_wheel: "slavic-wheel",
      };
      endpoint = `/api/${slugMap[activeModule] || activeModule}`;
      const hasTime = hourVal !== "" && minuteVal !== "";
      reqBody = {
        name: document.getElementById("name-input").value,
        day: Number(dayVal),
        month: Number(monthVal),
        year: Number(yearVal),
        hour: hasTime ? Number(hourVal) : null,
        minute: hasTime ? Number(minuteVal) : null,
        latitude: hasCoords ? Number(latInput.value) : null,
        longitude: hasCoords ? Number(lonInput.value) : null,
        timezone: hasCoords ? tzInput.value.trim() : null,
        location_label: searchInput.value,
      };
      if (activeModule === "mahabote") {
        reqBody.target_date = document.getElementById("mahabote-target-date").value || null;
      } else if (activeModule === "pawukon") {
        reqBody.target_date = document.getElementById("pawukon-target-date").value || null;
      } else if (activeModule === "west_african") {
        reqBody.gender = gender;
      } else if (activeModule === "korean_tojeong") {
        reqBody.target_year = Number(document.getElementById("korean-tojeong-target-year").value) || 2026;
      } else if (activeModule === "thai_thaksa") {
        reqBody.target_date = document.getElementById("thai-thaksa-target-date").value || null;
      } else if (activeModule === "javanese_weton") {
        reqBody.target_date = document.getElementById("javanese-weton-target-date").value || null;
      }
    }

    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqBody),
    });
    const payload = await res.json();
    if (!res.ok) {
      throw new Error(payload.detail || "Berechnung fehlgeschlagen.");
    }

    if (evt) {
      for (const k of Object.keys(moduleDataCache)) {
        if (k !== activeModule) moduleDataCache[k] = null;
      }
    }
    moduleDataCache[activeModule] = payload;

    const renderDispatch = {
      western: renderWestern,
      traditional: window.PortalModules.renderTraditional,
      psychological: window.PortalModules.renderPsychological,
      karmic: window.PortalModules.renderKarmic,
      huber: window.PortalModules.renderHuber,
      horary: window.PortalModules.renderHorary,
      uranian: window.PortalModules.renderUranian,
      mundane: window.PortalModules.renderMundane,
      human_design: window.PortalModules.renderHumanDesign,
      bazi: window.PortalModules.renderBaZi,
      chinese_astro: window.PortalModules.renderChineseAstro,
      fengshui: window.PortalModules.renderFengShui,
      maya: window.PortalModules.renderMaya,
      celtic: window.PortalModules.renderCeltic,
      egyptian: window.PortalModules.renderEgyptian,
      vedic: window.PortalModules.renderVedic,
      tibetan: window.PortalModules.renderTibetan,
      ziwei: window.PortalModules.renderZiWei,
      nine_star_ki: window.PortalModules.renderNineStarKi,
      aztec: window.PortalModules.renderAztec,
      mahabote: window.PortalModules.renderMahabote,
      pawukon: window.PortalModules.renderPawukon,
      kabbalah: window.PortalModules.renderKabbalah,
      persian_arabic: window.PortalModules.renderPersianArabic,
      ethiopian: window.PortalModules.renderEthiopian,
      malagasy: window.PortalModules.renderMalagasy,
      west_african: window.PortalModules.renderWestAfrican,
      maori: window.PortalModules.renderMaori,
      korean_tojeong: window.PortalModules.renderKoreanTojeong,
      thai_thaksa: window.PortalModules.renderThaiThaksa,
      javanese_weton: window.PortalModules.renderJavaneseWeton,
      inca_anden: window.PortalModules.renderIncaAnden,
      australian_emu: window.PortalModules.renderAustralianEmu,
      native_wheel: window.PortalModules.renderNativeWheel,
      babylonian: window.PortalModules.renderBabylonian,
      zoroastrian: window.PortalModules.renderZoroastrian,
      nordic_runes: window.PortalModules.renderNordicRunes,
      slavic_wheel: window.PortalModules.renderSlavicWheel,
    };
    renderDispatch[activeModule]?.(payload);

    updateViewVisibility();
    fetchInterpretation(activeModule, payload);
  } catch (err) {
    errorBox.textContent = err.message;
    errorBox.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Berechnen & auswerten";
  }
}

async function loadMundaneStates() {
  const selectEl = document.getElementById("mundane-state-select");
  if (!selectEl) return;
  try {
    const res = await fetch("/api/mundane/states");
    if (!res.ok) return;
    const data = await res.json();
    if (Array.isArray(data.states) && data.states.length) {
      selectEl.innerHTML = data.states
        .map((s) => `<option value="${escapeHtml(s.id)}">${escapeHtml(s.name)}</option>`)
        .join("");
    }
  } catch (_) {}
}

form.addEventListener("submit", calculateAndRender);

for (const [mod, ids] of Object.entries(AI_DOM)) {
  document.getElementById(ids.btn)?.addEventListener("click", () => {
    if (moduleDataCache[mod]) {
      fetchInterpretation(mod, moduleDataCache[mod]);
    }
  });
}

// Initialisierung: Zieldaten (Huber, Vedisch, Tibetisch) auf heute setzen, Staatenliste laden & Navigation rendern
const todayIso = new Date().toISOString().slice(0, 10);
[
  "huber-target-date",
  "vedic-target-date",
  "tibetan-target-date",
  "nine-star-ki-target-date",
  "mahabote-target-date",
  "pawukon-target-date",
  "persian-arabic-target-date",
  "maori-target-date",
  "thai-thaksa-target-date",
  "javanese-weton-target-date",
].forEach((id) => {
  const el = document.getElementById(id);
  if (el && !el.value) el.value = todayIso;
});
// Atelier-Start-Altar: Live-SVG-Astrolabium & Archiv-Schnellbeispiele
const altarMount = document.getElementById("altar-astrolabe-mount");
if (altarMount && typeof window.renderAltarAstrolabeSvg === "function") {
  altarMount.innerHTML = window.renderAltarAstrolabeSvg();
}

const ARCHIVE_PRESETS = {
  curie: {
    name: "Marie Curie",
    day: 7,
    month: 11,
    year: 1867,
    hour: 12,
    minute: 0,
    location: "Warschau, Polen",
    lat: 52.2297,
    lon: 21.0122,
    tz: "Europe/Warsaw",
  },
  einstein: {
    name: "Albert Einstein",
    day: 14,
    month: 3,
    year: 1879,
    hour: 11,
    minute: 30,
    location: "Ulm, Deutschland",
    lat: 48.4011,
    lon: 9.9876,
    tz: "Europe/Berlin",
  },
  now: () => {
    const d = new Date();
    return {
      name: "Aktueller Himmel",
      day: d.getDate(),
      month: d.getMonth() + 1,
      year: d.getFullYear(),
      hour: d.getHours(),
      minute: d.getMinutes(),
      location: "Berlin, Deutschland",
      lat: 52.52,
      lon: 13.405,
      tz: "Europe/Berlin",
    };
  },
};

document.querySelectorAll(".preset-chip[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const raw = ARCHIVE_PRESETS[btn.dataset.preset];
    const preset = typeof raw === "function" ? raw() : raw;
    if (!preset) return;
    document.getElementById("name-input").value = preset.name;
    document.getElementById("day-input").value = preset.day;
    document.getElementById("month-input").value = preset.month;
    document.getElementById("year-input").value = preset.year;
    document.getElementById("hour-input").value = preset.hour;
    document.getElementById("minute-input").value = preset.minute;
    searchInput.value = preset.location;
    latInput.value = preset.lat;
    lonInput.value = preset.lon;
    tzInput.value = preset.tz;
    calculateAndRender();
  });
});

loadMundaneStates();
renderNavigation();
updateFormModeUI();
