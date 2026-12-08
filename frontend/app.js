"use strict";

const ZODIAC_RING = [
  { name: "Widder", symbol: "♈\uFE0E", color: "#d97a62" },
  { name: "Stier", symbol: "♉\uFE0E", color: "#79a885" },
  { name: "Zwillinge", symbol: "♊\uFE0E", color: "#d4b272" },
  { name: "Krebs", symbol: "♋\uFE0E", color: "#6e9bbf" },
  { name: "Löwe", symbol: "♌\uFE0E", color: "#d97a62" },
  { name: "Jungfrau", symbol: "♍\uFE0E", color: "#79a885" },
  { name: "Waage", symbol: "♎\uFE0E", color: "#d4b272" },
  { name: "Skorpion", symbol: "♏\uFE0E", color: "#6e9bbf" },
  { name: "Schütze", symbol: "♐\uFE0E", color: "#d97a62" },
  { name: "Steinbock", symbol: "♑\uFE0E", color: "#79a885" },
  { name: "Wassermann", symbol: "♒\uFE0E", color: "#d4b272" },
  { name: "Fische", symbol: "♓\uFE0E", color: "#6e9bbf" },
];

const ELEMENT_COLORS = {
  Feuer: "#d97a62",
  Erde: "#79a885",
  Luft: "#d4b272",
  Wasser: "#6e9bbf",
};

const ASPECT_COLORS = {
  standard: {
    conjunction: "#e8cc92",
    sextile: "#79a885",
    square: "#d97a62",
    trine: "#6e9bbf",
    opposition: "#e07868",
    semisextile: "#7ca287",
    semisquare: "#c27a61",
    sesquiquadrate: "#c27a61",
    quincunx: "#a68ec2",
  },
  huber: {
    rot: "#d97a62",
    blau: "#6e9bbf",
    gruen: "#79a885",
    gelb: "#d4b272",
  },
};

const CATEGORIES = [
  { id: "western_psych", workspace: "cultures", label: "Westlich & Psychologisch" },
  { id: "classical_orient", workspace: "cultures", label: "Klassisch & Orient" },
  { id: "east_himalaya", workspace: "cultures", label: "Ostasien & Himalaya" },
  { id: "south_se_asia", workspace: "cultures", label: "Süd- & Südostasien" },
  { id: "africa_oceania", workspace: "cultures", label: "Afrika & Ozeanien" },
  { id: "america_modern", workspace: "cultures", label: "Amerika, Nordeuropa & Moderne" },
  { id: "profi_time", workspace: "profi", label: "Zeit & Prognose" },
  { id: "profi_space", workspace: "profi", label: "Beziehungen & Raum" },
  { id: "profi_special", workspace: "profi", label: "Spezial-Charts & Tiefe" },
  { id: "symbol_codes", workspace: "symbols", label: "Matrix, Karten & Zahlen" },
  { id: "symbol_mystic", workspace: "symbols", label: "Archetypen, Engel & Synchronometer" },
  { id: "san_shi", workspace: "oracles", label: "Kaiserliche Künste & Wandlung" },
  { id: "interactive_oracles", workspace: "oracles", label: "Karten, Sand, Runen & Buchstaben" },
  { id: "holistic_body", workspace: "holistic", label: "Raum, Körper & Energie" },
  { id: "holistic_psyche", workspace: "holistic", label: "Psychologie & Alchemie" },
  { id: "cosmos_nature", workspace: "cosmos_bio", label: "Kosmos & Naturzyklen" },
  { id: "bio_consulting", workspace: "cosmos_bio", label: "Bio-Rhythmus & Berater-Praxis" },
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
  /* --- PROFI-WERKSTATT (SÄULE 1) --- */
  {
    id: "transits", category: "profi_time", label: "Transite & Live-Himmel",
    hint: "Bi-Wheel der laufenden Planeten gegen dein Natal-Horoskop, Rückläufigkeiten, Void-of-Course-Mond & 30-Tage-Vorschau.",
    emptyTitle: "Bereit für deine Live-Transit-Analyse",
    emptyDesc: "Gib oben deine Geburtsdaten ein und wähle optional ein Ziel-Datum für die Transit-Auswertung.",
  },
  {
    id: "progressions", category: "profi_time", label: "Progressionen & Returns",
    hint: "Sekundärprogressionen (1 Tag = 1 Jahr), Sonnenbogen-Direktionen (Solar Arc), Solar Return & Lunar Return.",
    emptyTitle: "Bereit für Progressionen, Sonnenbogen & Solar Return",
    emptyDesc: "Gib oben deine Geburtsdaten ein — Stichtag, Solar-Return-Jahr und optionaler Relokations-Ort lassen sich frei wählen.",
  },
  {
    id: "electional", category: "profi_time", label: "Elektionelle Terminwahl", inputMode: "electional",
    hint: "Scannt 7–30 Tage im 4h-Takt nach Thema (Hochzeit, Gründung, Reise, Finanzen, Kreativität), Mondlauf, Würden & Void-of-Course.",
    emptyTitle: "Bereit für deine elektionelle Terminsuche",
    emptyDesc: "Wähle Anlass, Startdatum, Zeitfenster und Ort (Geburtsdaten nur nötig, wenn du deinen Natal-Abgleich aktivierst).",
  },
  {
    id: "synastry", category: "profi_space", label: "Synastrie, Komposit & Davison",
    hint: "Partnerschafts-Analyse mit Bi-Wheel, 5 Resonanz-Dimensionen, Haus-Overlays, Midpoint-Komposit & Davison-Chart.",
    emptyTitle: "Bereit für deine Partnerschafts-Analyse",
    emptyDesc: "Gib oben Person A und im Partner-Bereich Person B ein (oder klicke auf „Demo-Person B füllen“).",
  },
  {
    id: "astrocartography", category: "profi_space", label: "Astrokartographie & Parans",
    hint: "Weltweite MC/IC/AC/DC-Planetenlinien auf interaktiver Weltkarte, Breitengrad-Parans & Relokations-Check für jede Zielstadt.",
    emptyTitle: "Bereit für deine Astrokartographie-Weltkarte",
    emptyDesc: "Gib deine Geburtsdaten ein und prüfe optional eine beliebige Zielstadt auf ihre planetaren Kraftlinien.",
  },
  {
    id: "draconic_helio", category: "profi_special", label: "Drakonisch & Heliozentrisch",
    hint: "Seelen-Horoskop (wahrer Nordknoten = 0° Widder), Drakonisch↔Tropisch Bi-Wheel & sonnenzentriertes Horoskop inkl. Erde.",
    emptyTitle: "Bereit für deine Drakonische & Heliozentrische Analyse",
    emptyDesc: "Gib oben deine Geburtsdaten ein, um Seelen-Horoskop und heliozentrischen Standpunkt der Erde zu berechnen.",
  },
  {
    id: "harmonics_sabian", category: "profi_special", label: "Harmonische & Sabische Symbole",
    hint: "Harmonische Charts (H2–H12 nach John Addey) inkl. Stärkespektrum sowie alle 360 Sabischen Gradbilder.",
    emptyTitle: "Bereit für Harmonische & Sabische Symbole",
    emptyDesc: "Gib deine Geburtsdaten ein und wähle optional die gewünschte Harmonik (H2–H12).",
  },
  {
    id: "medical_declinations", category: "profi_special", label: "Deklinationen, Asteroiden & Fixsterne",
    hint: "Äquatoriale Deklinationen (Out-of-Bounds & Parallelen), historische 4 Temperamente, Ceres/Pallas/Juno/Vesta & 15 Behenische Fixsterne.",
    emptyTitle: "Bereit für Deklinationen, Temperamente, Asteroiden & Fixsterne",
    emptyDesc: "Gib oben deine Geburtsdaten ein für die vollständige Tiefen-Analyse.",
  },
  /* --- SÄULE 2: ZAHLEN & SYMBOLE --- */
  {
    id: "destiny_matrix", category: "symbol_codes", label: "Destiny Matrix (22 Arkana)", inputMode: "calendar",
    hint: "Natalia-Ladini-Oktagramm der 22 Großen Arkana (mit echten Rider-Waite-Karten), Karmaschwanz, Geld- & Liebeslinie sowie 7 Chakren.",
    emptyTitle: "Bereit für deine Destiny Matrix",
    emptyDesc: "Gib oben dein Geburtsdatum (Tag, Monat, Jahr) ein — Uhrzeit & Ort sind nicht erforderlich.",
  },
  {
    id: "cards_of_destiny", category: "symbol_codes", label: "Cards of Destiny (52 Karten)", inputMode: "calendar",
    hint: "Geburtskarte, Planetary Ruling Card, Karma-Karten, Lebenspfad & 7×52-Tage-Jahresperioden nach Olney Richmond mit echten Spielkarten.",
    emptyTitle: "Bereit für deine Schicksalskarten",
    emptyDesc: "Tag, Monat und Jahr genügen — wähle optional ein Zieljahr für deine 52-Tage-Planetenperioden.",
  },
  {
    id: "numerology", category: "symbol_codes", label: "Numerologie & Gematria", inputMode: "calendar",
    hint: "Pythagoräische & Chaldäische Numerologie, Gematria, 3×3-Geburtsmatrix, Persönliches Jahr & 4 Lebensgipfel (Pinnacles).",
    emptyTitle: "Bereit für dein Numerologie-Profil",
    emptyDesc: "Gib dein Geburtsdatum und für die volle Namensanalyse oben deinen vollständigen Geburtsnamen ein.",
  },
  {
    id: "gene_keys", category: "symbol_mystic", label: "Gene Keys (64 Schlüssel)",
    hint: "Hologenetisches Profil (11 Sphären in Aktivierungs-, Venus- & Perlensequenz) mit Schatten → Gabe → Siddhi auf Basis exakter Ephemeriden.",
    emptyTitle: "Bereit für dein Hologenetisches Profil (Gene Keys)",
    emptyDesc: "Gib Geburtsdatum, Uhrzeit und Geburtsort ein, um alle 11 Sphären deiner 3 Sequenzen zu berechnen.",
  },
  {
    id: "shem_angels", category: "symbol_mystic", label: "72 Engel (Shem HaMephorash)", inputMode: "calendar",
    hint: "Kabbalistisches 72-Engel-Rad (72×5°): Schutzengel (Sonne), Herzensengel (72-Tage-Zyklus) & Geistesengel (20-Minuten-Zeitfenster).",
    emptyTitle: "Bereit für deine 3 Geburtsengel der Kabbala",
    emptyDesc: "Datum genügt für Schutz- & Herzensengel — gib optional deine Uhrzeit ein für deinen Geistesengel.",
  },
  {
    id: "dreamspell", category: "symbol_mystic", label: "Dreamspell (13-Monde)", inputMode: "calendar",
    hint: "13-Monde-Synchronometer nach José Argüelles: Galaktische Signatur (Kin 1–260), 5er-Orakel-Kreuz, Welle, Schloss & GAP-Portale.",
    emptyTitle: "Bereit für deine Galaktische Signatur",
    emptyDesc: "Tag, Monat und Jahr genügen — bewusst getrennt vom historischen Maya-Tzolkin-Modul.",
  },
  {
    id: "qimen", category: "san_shi", label: "Qi Men Dun Jia", inputMode: "oracle_moment",
    hint: "Klassisches chinesisches Zeit-Raum-Strategie-System (Chai Bu · 9 Paläste, 8 Türen, 9 Sterne, 8 Gottheiten, Yin/Yang Dun).",
    emptyTitle: "Bereit für deine Qi-Men-Strategietafel",
    emptyDesc: "Wähle oben Zeitpunkt (Standard: Jetzt), optional dein Anliegen & Thema und klicke auf „Berechnen & auswerten“.",
  },
  {
    id: "daliuren", category: "san_shi", label: "Da Liu Ren", inputMode: "oracle_moment",
    hint: "Das zweite große kaiserliche Orakel Chinas: Monatsgeneral, 4 Klassen (Si Ke), 3 Übertragungen (San Chuan) & 12 Generäle.",
    emptyTitle: "Bereit für dein Da-Liu-Ren-Orakel",
    emptyDesc: "Nutze die aktuelle Zeit (oder einen beliebigen Moment) und optional eine konkrete Frage für den Verlauf Anfang → Mitte → Ergebnis.",
  },
  {
    id: "iching", category: "san_shi", label: "I Ging (Wandlungen)", inputMode: "oracle_ritual",
    hint: "Buch der Wandlungen (64 Hexagramme): Wirf 6× interaktiv 3 Münzen, nutze Schafgarben-Wahrscheinlichkeiten oder trage eigene Linien (6–9) ein.",
    emptyTitle: "Bereit für deine I-Ging-Befragung",
    emptyDesc: "Formuliere oben deine Frage und wirf die 6 Linien einzeln oder alle sofort — keine Geburtsdaten erforderlich.",
  },
  {
    id: "tarot_lenormand", category: "interactive_oracles", label: "Tarot & Lenormand", inputMode: "oracle_ritual",
    hint: "Tarot (78 Rider-Waite-Smith Karten) & Petit Lenormand (36 Karten): Tageskarte, 3er-Legung, Keltisches Kreuz, 3×3-Tafel sowie persönliche Geburts- & Jahreskarte.",
    emptyTitle: "Bereit für deine Karten-Legung",
    emptyDesc: "Wähle Deck & Legesystem und ziehe verdeckt aus dem Fächer — oder nutze „⚡ Sofort ziehen“.",
  },
  {
    id: "geomancy", category: "interactive_oracles", label: "Geomantie (Ilm al-Raml)", inputMode: "oracle_ritual",
    hint: "Westlich-Arabisches Sand- & Punktier-Orakel: 16 Figuren im klassischen Schildchart (4 Mütter → Zeugen → Richter) & 12-Häuser-Perfektion.",
    emptyTitle: "Bereit für dein Sand-Orakel",
    emptyDesc: "Tippe die 16 Sand-Reihen nach Gefühl an oder klicke „⚡ Sofort punktieren“.",
  },
  {
    id: "ogham_runes", category: "interactive_oracles", label: "Ogham & Runen", inputMode: "oracle_ritual",
    hint: "Interaktives Ziehen von 1 oder 3 Zeichen aus dem Nordischen Älteren Futhark (24 Runen) oder dem Keltischen Ogham (20/25 Feda) inkl. Geburts-Resonanz.",
    emptyTitle: "Bereit für deinen Runen- oder Ogham-Zug",
    emptyDesc: "Wähle Tradition (Runen oder Ogham) und ziehe 1 oder 3 verdeckte Zeichen aus dem Beutel.",
  },
  {
    id: "ilm_al_huruf", category: "interactive_oracles", label: "Sufi Ilm al-Huruf", inputMode: "oracle_text",
    hint: "Islamisch-mystische Buchstabenwissenschaft: Abjad-Kabir/Saghir (Maschriqi & Maghribi), 4 Elemente, Licht-/Dunkelbuchstaben & 28 Mondstationen.",
    emptyTitle: "Bereit für deine Buchstaben-Analyse",
    emptyDesc: "Gib oben einen arabischen oder lateinischen Namen/Begriff ein (optional mit Vergleichsbegriff).",
  },
  {
    id: "vastu", category: "holistic_body", label: "Vastu Shastra", inputMode: "holistic_tool",
    hint: "Vedische Raum- & Himmelsrichtungslehre (Vastu Purusha Mandala): Eingang, 3×3-Raumzuordnung, Harmonie-Score & Ausgleichsmaßnahmen.",
    emptyTitle: "Bereit für deine Vastu-Raumanalyse",
    emptyDesc: "Wähle Eingangs-Azimut und weise Räume im 3×3-Grid zu — oder nutze einen 1-Klick-Beispiel-Grundriss.",
  },
  {
    id: "ayurveda", category: "holistic_body", label: "Ayurveda-Konstitution", inputMode: "holistic_tool",
    hint: "Dreidosha-Analyse (Vata · Pitta · Kapha): Geburtskonstitution (Prakriti) vs. Ist-Zustand (Vikriti), 24h-Dosha-Uhr & Jahreszeiten-Ausgleich.",
    emptyTitle: "Bereit für deinen Ayurveda-Check",
    emptyDesc: "Lade ein Beispiel-Profil oder beantworte die 15 Fragen zu Prakriti & Vikriti für deinen Dosha-Ausgleich.",
  },
  {
    id: "tcm_clock", category: "holistic_body", label: "TCM-Organuhr & 5 Elemente", inputMode: "holistic_time",
    hint: "Traditionelle Chinesische Medizin: 24h-Meridian-Maximal- & Minimalzeit plus optionale Brücke zu deinen BaZi-Wandlungsphasen (Wu Xing).",
    emptyTitle: "Bereit für die TCM-Organuhr",
    emptyDesc: "Wähle Uhrzeit & Monat (oder aktiviere die BaZi-Brücke mit deinen Geburtsdaten) für die aktuelle Meridianphase.",
  },
  {
    id: "chakras", category: "holistic_body", label: "Chakra-Energiematrix", inputMode: "holistic_dual",
    hint: "7 Hauptchakren (Muladhara bis Sahasrara): Duale Auswertung aus Planeten-Radix (klassische Würden & Aspekte) und/oder aktuellem Check-in.",
    emptyTitle: "Bereit für deine Chakra-Matrix",
    emptyDesc: "Aktiviere Radix-Analyse (Geburtsdaten) und/oder Check-in-Regler und starte die Energie-Auswertung.",
  },
  {
    id: "enneagram", category: "holistic_psyche", label: "Enneagramm", inputMode: "holistic_tool",
    hint: "Neun Charaktertypen, Flügel (z. B. 4w5), Bauch-/Herz-/Kopftriade, Instinktvariante & Integrations-/Stresslinien via 18-Fragen-Test oder Direktwahl.",
    emptyTitle: "Bereit für dein Enneagramm-Profil",
    emptyDesc: "Beantworte die 18 Aussagen, wähle deinen Typ direkt oder nutze das 1-Klick-Beispiel-Profil.",
  },
  {
    id: "alchemy", category: "holistic_psyche", label: "Hermetische Alchemie", inputMode: "birth",
    hint: "7 klassische Planetenmetalle (Gold bis Blei), Tria Prima (Sulfur · Merkur · Sal) & persönliche Phase im Opus Magnum anhand deines Geburtshoroskops.",
    emptyTitle: "Bereit für dein Alchemie-Siegel",
    emptyDesc: "Gib oben deine Geburtsdaten & deinen Geburtsort ein, um Metalle, Tria Prima und Opus-Magnum-Stufe zu berechnen.",
  },
  {
    id: "archetypes_journey", category: "holistic_psyche", label: "Jung-Archetypen & Heldenreise", inputMode: "holistic_dual",
    hint: "12 Jung-Archetypen (Gabe & Schatten) & Joseph Campbells 12 Stationen der Heldenreise — aus Geburtsradix (+ Saturn-/Jupiter-Zyklus) und/oder Selbstcheck.",
    emptyTitle: "Bereit für Archetypen & Heldenreise",
    emptyDesc: "Aktiviere Radix & Zyklus (Geburtsdaten) und/oder den 12-Stationen-Selbstcheck und starte die Auswertung.",
  },
  {
    id: "space_weather", category: "cosmos_nature", label: "Weltraumwetter & Geomagnetik", inputMode: "cosmos_live",
    hint: "Echte NOAA SWPC Live-Feeds (Kp 0–9, GOES Röntgenfluss, Sonnenwind & IMF Bz) + ruhiger Kosmischer Wetterbericht.",
    emptyTitle: "Bereit für das Live-Weltraumwetter",
    emptyDesc: "Klicke auf „Analyse auswerten“, um aktuelle NOAA-Messwerte, Kp-Prognose und optional die Klienten-Radix-Resonanz zu laden.",
  },
  {
    id: "biodynamic_moon", category: "cosmos_nature", label: "Biodynamischer Mond (Maria Thun)", inputMode: "cosmos_calendar",
    hint: "Siderischer Mondstand via Swiss Ephemeris: Wurzel-, Blatt-, Blüten- & Fruchttage, Steig-/Sinkmond, Knoten & Perigäum.",
    emptyTitle: "Bereit für den biodynamischen Mondkalender",
    emptyDesc: "Wähle dein Zieldatum (Standard: heute) und starte die Berechnung für Tagesimpuls, Monatsmatrix & Praxishinweise.",
  },
  {
    id: "biorhythm_chrono", category: "bio_consulting", label: "Biorhythmus & Chronobiologie", inputMode: "cosmos_bio_birth",
    hint: "Sinuskurven (23/28/33/38 T. + Sekundärzyklen), kritische Tage, Partner-Resonanz & Chronotypen (Löwe, Bär, Wolf, Delfin).",
    emptyTitle: "Bereit für Biorhythmus & Chronobiologie",
    emptyDesc: "Gib oben ein Geburtsdatum ein (Uhrzeit/Ort optional für Astro-Sekte) und wähle Chronotyp oder den 10-Fragen-Test.",
  },
  {
    id: "cosmic_compass", category: "bio_consulting", label: "Berater-Kompass (3-Schichten)", inputMode: "cosmos_compass",
    hint: "Synthetisiert NOAA-Weltraumwetter, Maria-Thun-Mond & Chronobiologie inkl. 7-Tage-Timing, Content-Export & Druck-Handout.",
    emptyTitle: "Bereit für den Kosmisch-Biologischen Berater-Kompass",
    emptyDesc: "Notiere optional ein Klienten-Anliegen und starte das ganzheitliche Tages- & Wochenbriefing.",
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

const CATEGORY_MAP = Object.fromEntries(CATEGORIES.map((c) => [c.id, c]));
let activeWorkspace = "cultures";
let activeCategory = "western_psych";
let activeModule = "western";
const lastModuleByWorkspace = {
  cultures: "western",
  profi: "transits",
  symbols: "destiny_matrix",
  oracles: "qimen",
  holistic: "vastu",
  cosmos_bio: "cosmic_compass",
};

const PRACTITIONER_STORAGE_KEY = "ha_practitioner_settings";
function getActivePerspective() {
  const sel = document.getElementById("practitioner-perspective-select")?.value;
  if (sel === "client_handout" || sel === "counselor") return sel;
  try {
    const saved = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
    if (saved.perspective === "client_handout" || saved.perspective === "counselor") {
      return saved.perspective;
    }
  } catch {}
  return "counselor";
}
function setActivePerspective(mode, persist = true) {
  const valid = mode === "client_handout" ? "client_handout" : "counselor";
  ["practitioner-perspective-select", "western-perspective-select"].forEach((id) => {
    const el = document.getElementById(id);
    if (el && el.value !== valid) el.value = valid;
  });
  const aiTitle = document.getElementById("ai-title");
  if (aiTitle) {
    aiTitle.textContent =
      valid === "client_handout"
        ? "Klienten-Handout & Reflexionsimpulse"
        : "Berater-Briefing & System-Synthese";
  }
  const depthSel = document.getElementById("western-depth-select");
  if (depthSel) {
    depthSel.classList.toggle("hidden", valid === "client_handout");
  }
  if (persist) {
    try {
      const saved = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
      saved.perspective = valid;
      localStorage.setItem(PRACTITIONER_STORAGE_KEY, JSON.stringify(saved));
    } catch {}
  }
}
function getActiveCounselorDepth() {
  const sel = document.getElementById("western-depth-select")?.value;
  if (sel === "practitioner" || sel === "guided") return sel;
  try {
    const saved = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
    if (saved.counselorDepth === "practitioner" || saved.counselorDepth === "guided") {
      return saved.counselorDepth;
    }
  } catch {}
  return "practitioner";
}
function setActiveCounselorDepth(depth, persist = true) {
  const valid = depth === "guided" ? "guided" : "practitioner";
  const el = document.getElementById("western-depth-select");
  if (el && el.value !== valid) el.value = valid;
  if (persist) {
    try {
      const saved = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
      saved.counselorDepth = valid;
      localStorage.setItem(PRACTITIONER_STORAGE_KEY, JSON.stringify(saved));
    } catch {}
  }
}
function getWesternIncludeTransits() {
  const cb = document.getElementById("western-include-transits");
  return cb ? Boolean(cb.checked) : true;
}
function getWesternSessionDate() {
  const inp = document.getElementById("western-session-date");
  const val = inp?.value?.trim();
  return val || null;
}
function getActiveSessionFocus() {
  const wVal = document.getElementById("western-session-focus")?.value?.trim();
  const pVal = document.getElementById("practitioner-session-focus")?.value?.trim();
  return wVal || pVal || "";
}
function setActiveSessionFocus(val) {
  const clean = String(val || "");
  ["practitioner-session-focus", "western-session-focus"].forEach((id) => {
    const el = document.getElementById(id);
    if (el && el.value !== clean) el.value = clean;
  });
}
function getActiveHouseSystem() {
  const sel = document.getElementById("practitioner-house-select")?.value;
  if (sel) return sel;
  try {
    const saved = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
    if (saved.houseSystem) return saved.houseSystem;
  } catch {}
  return "P";
}
function setActiveHouseSystem(code, persist = true) {
  const valid = ["P", "K", "W", "B", "R"].includes(code) ? code : "P";
  const sel = document.getElementById("practitioner-house-select");
  if (sel && sel.value !== valid) sel.value = valid;
  ["house_system", "tr_house_system"].forEach((name) => {
    const radio = document.querySelector(`input[name="${name}"][value="${valid}"]`);
    if (radio) radio.checked = true;
  });
  if (valid === "P" || valid === "K") {
    ["psych_house_system", "karmic_house_system"].forEach((name) => {
      const radio = document.querySelector(`input[name="${name}"][value="${valid}"]`);
      if (radio) radio.checked = true;
    });
  }
  if (persist) {
    try {
      const cur = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
      localStorage.setItem(PRACTITIONER_STORAGE_KEY, JSON.stringify({ ...cur, houseSystem: valid }));
    } catch {}
  }
}
let searchTimer = null;
const moduleDataCache = Object.fromEntries(ACTIVE_MODULE_IDS.map((id) => [id, null]));
const interpretationCache = {};
let isolatedPlanetKey = null;
let highlightedPatternKeys = null;
let activeWesternInspectorTab = "aspects";
let activeWesternAspectFilter = "all";
let isFormManualExpanded = false;

const WORKSPACE_HEADER_META = {
  cultures: { label: "Weltkulturen", desc: "38 Traditionen & astronomische Systeme weltweit", count: 38, icon: "ws_cultures" },
  profi: { label: "Profi-Werkstatt", desc: "8 Werkzeuge für Transite, Progressionen, Synastrie & Elektion", count: 8, icon: "ws_profi" },
  symbols: { label: "Zahlen & Symbole", desc: "6 Systeme für Destiny Matrix, Numerologie, Gene Keys & Engel", count: 6, icon: "ws_symbols" },
  oracles: { label: "Orakel & San Shi", desc: "7 klassische Orakel-, Karten- & San-Shi-Methoden", count: 7, icon: "ws_oracles" },
  holistic: { label: "Körper, Raum & Psyche", desc: "7 ganzheitliche Methoden für Vastu, Ayurveda, TCM & Archetypen", count: 7, icon: "ws_holistic" },
  cosmos_bio: { label: "Weltraum, Natur & Bio", desc: "4 Live-Systeme für Weltraumwetter, Mond, Biorhythmus & Kompass", count: 4, icon: "ws_cosmos_bio" },
};

function getPractitionerSettings() {
  try {
    return JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}") || {};
  } catch {
    return {};
  }
}
function savePractitionerSettings(patch) {
  try {
    localStorage.setItem(PRACTITIONER_STORAGE_KEY, JSON.stringify({ ...getPractitionerSettings(), ...patch }));
  } catch {}
}
function isFocusMode() {
  return document.body.classList.contains("focus-mode");
}
function setFocusMode(active) {
  document.body.classList.toggle("focus-mode", Boolean(active));
  document.getElementById("dash-top-focus")?.classList.toggle("is-focus-active", Boolean(active));
}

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
    if (!line || /^[-*_]{3,}$/.test(line)) {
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
    hideHouses = false,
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

  const acLon = hideHouses ? 0 : data.angles.AC.longitude;
  const planetDescs = data.structured_summary?.planet_descriptions || {};

  // Kupferstich-SVG-Definitionen (radialer Obsidian-Grund & subtiler Messing-Schimmer)
  const defs = createSvgEl("defs", {});
  const bgGradId = `${svgId}-obsidian-grad`;
  const radGrad = createSvgEl("radialGradient", { id: bgGradId, cx: "50%", cy: "50%", r: "50%" });
  radGrad.appendChild(createSvgEl("stop", { offset: "0%", "stop-color": "#16141b" }));
  radGrad.appendChild(createSvgEl("stop", { offset: "68%", "stop-color": "#14110e" }));
  radGrad.appendChild(createSvgEl("stop", { offset: "100%", "stop-color": "#0e0c0a" }));
  defs.appendChild(radGrad);
  svg.appendChild(defs);

  // Äußerer gravierter Messing-Doppelring
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rOuter + 12,
      fill: "none", stroke: "rgba(212, 178, 114, 0.2)", "stroke-width": 0.75,
    })
  );
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rOuter + 5,
      fill: `url(#${bgGradId})`, stroke: T.brass || "#d4b272", "stroke-width": 1.25, "stroke-opacity": 0.72,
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
        stroke: "rgba(212, 178, 114, 0.34)", "stroke-width": 0.9,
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
          stroke: isTen ? (T.brassBright || "#e8cc92") : (T.brass || "#d4b272"),
          "stroke-opacity": isTen ? 0.65 : isFive ? 0.45 : 0.22,
          "stroke-width": isTen ? 1.05 : isFive ? 0.8 : 0.55,
        })
      );
    }

    const midSvg = eclipticToSvgDeg(startLon + 15, acLon);
    const symPos = polarToCartesian(cx, cy, (rOuter + rZodiacInner) / 2 + 2, midSvg);
    const txt = createSvgEl("text", {
      x: symPos.x, y: symPos.y,
      fill: T.brassBright || "#e8cc92",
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
      fill: "none", stroke: "rgba(212, 178, 114, 0.2)", "stroke-width": 0.65,
    })
  );
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: rInner,
      fill: "#0a090d", stroke: "rgba(212, 178, 114, 0.48)", "stroke-width": 1.05,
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
          ? ASPECT_COLORS.huber[asp.huber_color] || "#d4b272"
          : ASPECT_COLORS.standard[asp.type] || "#8e8374";
      let opacity = Math.max(0.32, Math.min(0.92, 1.0 - ((asp.orb || 0) / Math.max(1, asp.max_orb || 8)) * 0.52));
      let strokeW = asp.orb < 1.2 ? 1.85 : 1.05;
      if (isolatedPlanetKey) {
        const touches = asp.planet_a_key === isolatedPlanetKey || asp.planet_b_key === isolatedPlanetKey;
        opacity = touches ? 0.96 : 0.08;
        strokeW = touches ? 2.25 : 0.7;
      } else if (Array.isArray(highlightedPatternKeys) && highlightedPatternKeys.length) {
        const inPat = highlightedPatternKeys.includes(asp.planet_a_key) && highlightedPatternKeys.includes(asp.planet_b_key);
        opacity = inPat ? 0.96 : 0.12;
        strokeW = inPat ? 2.3 : 0.75;
      }
      const line = createSvgEl("line", {
        x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y,
        stroke,
        "stroke-width": strokeW,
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

  // 12 Häuserlinien & Römische Hausnummern (I–XII) — bei unbekannter Geburtszeit ausblenden
  const houses = hideHouses ? [] : (data.houses || []);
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
        stroke: isMainAxis ? (T.brassBright || "#e8cc92") : "rgba(212, 178, 114, 0.28)",
        "stroke-width": isMainAxis ? 1.6 : 0.85,
        "stroke-dasharray": isMainAxis ? "none" : "3 3",
      })
    );

    if (h.axis) {
      const labelPos = polarToCartesian(cx, cy, rOuter + 24, cuspSvg);
      const axTxt = createSvgEl("text", {
        x: labelPos.x, y: labelPos.y, fill: T.brassBright || "#e8cc92",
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
      x: numPos.x, y: numPos.y, fill: "rgba(212, 178, 114, 0.72)",
      "font-size": 9.8, "font-family": T.fontDisplay || '"Cinzel", serif',
      "text-anchor": "middle", "dominant-baseline": "central",
    });
    numTxt.textContent = ROMAN_HOUSES[h.house - 1] || String(h.house);
    svg.appendChild(numTxt);
  }

  // Zentrale gravierte Plakette über Aspektlinien
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: 46, fill: "rgba(9, 9, 12, 0.92)", stroke: "rgba(212, 178, 114, 0.45)", "stroke-width": 0.95,
    })
  );
  svg.appendChild(
    createSvgEl("circle", {
      cx, cy, r: 41, fill: "none", stroke: "rgba(212, 178, 114, 0.22)", "stroke-width": 0.6, "stroke-dasharray": "1.5 2.5",
    })
  );
  const centerTitle = createSvgEl("text", {
    x: cx, y: cy - 6, fill: T.ivory || "#f4efe6",
    "font-size": 9.6, "font-weight": 500,
    "font-family": T.fontDisplay || '"Cinzel", serif',
    "letter-spacing": "0.08em",
    "text-anchor": "middle",
  });
  centerTitle.textContent = hideHouses ? "ZEIT UNBEK." : (data.house_system_name || "").split(" (")[0].toUpperCase();
  svg.appendChild(centerTitle);

  const centerSub = createSvgEl("text", {
    x: cx, y: cy + 10, fill: T.brass || "#d4b272",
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

    const strokeCol = p.color || (p.in_last_sixth ? (T.brassBright || "#e8cc92") : (T.brass || "#d4b272"));
    svg.appendChild(
      createSvgEl("line", {
        x1: pTickOuter.x, y1: pTickOuter.y, x2: pTickInner.x, y2: pTickInner.y,
        stroke: strokeCol, "stroke-width": 1.6,
      })
    );
    svg.appendChild(
      createSvgEl("line", {
        x1: pTickInner.x, y1: pTickInner.y, x2: pGlyph.x, y2: pGlyph.y,
        stroke: "rgba(212, 178, 114, 0.25)", "stroke-width": 0.8,
      })
    );

    const isDimmed =
      (isolatedPlanetKey && p.key !== isolatedPlanetKey) ||
      (Array.isArray(highlightedPatternKeys) && highlightedPatternKeys.length && !highlightedPatternKeys.includes(p.key));
    const isHighlighted = isolatedPlanetKey === p.key || (Array.isArray(highlightedPatternKeys) && highlightedPatternKeys.includes(p.key));
    const group = createSvgEl("g", { style: "cursor: pointer;", opacity: isDimmed ? "0.35" : "1" });
    group.appendChild(
      createSvgEl("circle", {
        cx: pGlyph.x, cy: pGlyph.y, r: p.isExtraMarker ? 12 : 14,
        fill: isHighlighted ? "#2b2314" : p.in_last_sixth ? "#1f1910" : "#111015",
        stroke: isHighlighted ? "#f4efe6" : p.is_retrograde ? (T.fire || "#d97a62") : strokeCol,
        "stroke-width": isHighlighted ? 2.1 : 1.15,
      })
    );

    const glyphTxt = createSvgEl("text", {
      x: pGlyph.x, y: pGlyph.y, fill: T.ivory || "#f4efe6",
      "font-size": p.isExtraMarker ? 11 : 14.5,
      "font-family": '"Segoe UI Symbol", "Apple Symbols", "Noto Sans Symbols", serif',
      "text-anchor": "middle", "dominant-baseline": "central",
    });
    glyphTxt.textContent = p.symbol;
    group.appendChild(glyphTxt);

    if (!p.isExtraMarker && p.degree !== undefined) {
      const degLabel = createSvgEl("text", {
        x: pDeg.x, y: pDeg.y,
        fill: p.is_retrograde ? (T.fire || "#d97a62") : (T.muted || "#8e8374"),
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
    if (svgId === "radix-svg" && p.key) {
      group.addEventListener("click", () => {
        highlightedPatternKeys = null;
        isolatedPlanetKey = isolatedPlanetKey === p.key ? null : p.key;
        renderWesternRadixFromControls();
      });
    }
    svg.appendChild(group);
  }
}


function renderBiWheelRadix(svgEl, innerChart, outerChart, crossAspects = [], options = {}) {
  if (!svgEl || !innerChart || !outerChart) return;
  svgEl.innerHTML = "";
  const cx = 320;
  const cy = 320;
  const rZodiacOuter = 292;
  const rZodiacInner = 250;
  const rOuterPlanets = 224;
  const rDivider = 198;
  const rInnerPlanets = 170;
  const rAspectRing = 140;

  const acLon = innerChart.angles.AC.longitude;

  const defs = createSvgEl("defs");
  const grad = createSvgEl("radialGradient", { id: `${svgEl.id}-bg`, cx: "50%", cy: "50%", r: "50%" });
  grad.appendChild(createSvgEl("stop", { offset: "0%", "stop-color": "#1a1922" }));
  grad.appendChild(createSvgEl("stop", { offset: "100%", "stop-color": "#0d0d12" }));
  defs.appendChild(grad);
  svgEl.appendChild(defs);

  svgEl.appendChild(createSvgEl("circle", { cx, cy, r: rZodiacOuter, fill: `url(#${svgEl.id}-bg)`, stroke: "#5c4d32", "stroke-width": 1.6 }));

  // Tierkreisring
  for (let i = 0; i < 12; i++) {
    const startLon = i * 30;
    const endLon = (i + 1) * 30;
    const a1 = eclipticToSvgDeg(startLon, acLon);
    const a2 = eclipticToSvgDeg(endLon, acLon);
    svgEl.appendChild(
      createSvgEl("path", {
        d: describeAnnularSector(cx, cy, rZodiacInner, rZodiacOuter, a1, a2),
        fill: ZODIAC_RING[i].color,
        "fill-opacity": 0.14,
        stroke: "rgba(212, 178, 114,0.32)",
        "stroke-width": 0.9,
      })
    );
    const midDeg = eclipticToSvgDeg(startLon + 15, acLon);
    const pMid = polarToCartesian(cx, cy, (rZodiacOuter + rZodiacInner) / 2, midDeg);
    const txt = createSvgEl("text", {
      x: pMid.x,
      y: pMid.y + 5,
      "text-anchor": "middle",
      "font-size": "16",
      fill: ZODIAC_RING[i].color,
      "font-weight": "600",
    });
    txt.textContent = ZODIAC_RING[i].symbol;
    svgEl.appendChild(txt);
  }

  // Konzentrische Ringe (Außenring / Trennring / Innenring / Aspektkreis)
  svgEl.appendChild(createSvgEl("circle", { cx, cy, r: rZodiacInner, fill: "none", stroke: "#d4b272", "stroke-width": 1.2, "stroke-opacity": 0.7 }));
  svgEl.appendChild(createSvgEl("circle", { cx, cy, r: rDivider, fill: "none", stroke: "rgba(111,168,220,0.45)", "stroke-width": 1, "stroke-dasharray": "3 3" }));
  svgEl.appendChild(createSvgEl("circle", { cx, cy, r: rAspectRing, fill: "rgba(10,10,15,0.7)", stroke: "rgba(212, 178, 114,0.4)", "stroke-width": 1 }));

  // Natal-Häuser (Innenring)
  (innerChart.houses || []).forEach((h) => {
    const deg = eclipticToSvgDeg(h.longitude, acLon);
    const isAxis = h.house === 1 || h.house === 4 || h.house === 7 || h.house === 10;
    const p1 = polarToCartesian(cx, cy, rAspectRing, deg);
    const p2 = polarToCartesian(cx, cy, isAxis ? rZodiacInner : rDivider, deg);
    svgEl.appendChild(
      createSvgEl("line", {
        x1: p1.x,
        y1: p1.y,
        x2: p2.x,
        y2: p2.y,
        stroke: isAxis ? "#e8cc92" : "rgba(212, 178, 114,0.22)",
        "stroke-width": isAxis ? 1.5 : 0.8,
      })
    );
    if (isAxis && h.axis) {
      const pLbl = polarToCartesian(cx, cy, rZodiacOuter + 14, deg);
      const axTxt = createSvgEl("text", {
        x: pLbl.x,
        y: pLbl.y + 4,
        "text-anchor": "middle",
        "font-size": "11",
        "font-weight": "700",
        fill: "#e8cc92",
      });
      axTxt.textContent = h.axis;
      svgEl.appendChild(axTxt);
    }
  });

  // Kreuzaspekte im Zentrum (top 22 engste)
  const aspectColorMap = {
    conjunction: "#e8cc92",
    trine: "#68b588",
    sextile: "#7eb4d9",
    square: "#e07868",
    opposition: "#e07868",
    quincunx: "#b68cd9",
  };
  (crossAspects || []).slice(0, 22).forEach((asp) => {
    const aOut = eclipticToSvgDeg(asp.outer_longitude, acLon);
    const aIn = eclipticToSvgDeg(asp.inner_longitude, acLon);
    const p1 = polarToCartesian(cx, cy, rAspectRing - 2, aOut);
    const p2 = polarToCartesian(cx, cy, rAspectRing - 2, aIn);
    const col = aspectColorMap[asp.type] || "#999";
    const opacity = Math.max(0.28, Math.min(0.92, (asp.strength || 60) / 100));
    const line = createSvgEl("line", {
      x1: p1.x,
      y1: p1.y,
      x2: p2.x,
      y2: p2.y,
      stroke: col,
      "stroke-width": asp.orb <= 1.2 ? 1.5 : 0.9,
      "stroke-opacity": opacity.toFixed(2),
      "stroke-dasharray": asp.type === "sextile" || asp.type === "quincunx" ? "4 3" : "none",
    });
    const title = createSvgEl("title");
    title.textContent = `${asp.outer_name} ${asp.symbol} ${asp.inner_name} (Orbis ${asp.orb}°)`;
    line.appendChild(title);
    svgEl.appendChild(line);
  });

  // Innenring-Planeten (Natal / Person A -> warmes Gold)
  const innerSpread = spreadPlanetAngles(innerChart.planets || [], 10.5);
  innerSpread.forEach((item) => {
    const p = item.planet;
    const trueDeg = eclipticToSvgDeg(item.lon, acLon);
    const dispDeg = eclipticToSvgDeg(item.displayLon, acLon);
    const tick1 = polarToCartesian(cx, cy, rAspectRing, trueDeg);
    const tick2 = polarToCartesian(cx, cy, rAspectRing + 7, trueDeg);
    svgEl.appendChild(createSvgEl("line", { x1: tick1.x, y1: tick1.y, x2: tick2.x, y2: tick2.y, stroke: "#d4b272", "stroke-width": 1.1 }));

    const pos = polarToCartesian(cx, cy, rInnerPlanets, dispDeg);
    const g = createSvgEl("g");
    const t = createSvgEl("title");
    t.textContent = `${options.innerLabel || "Natal"}: ${p.name} ${p.formatted}${p.is_retrograde ? " (R)" : ""}`;
    g.appendChild(t);
    const glyph = createSvgEl("text", {
      x: pos.x,
      y: pos.y + 5,
      "text-anchor": "middle",
      "font-size": "15",
      fill: "#f0d494",
      "font-weight": "600",
    });
    glyph.textContent = p.symbol;
    g.appendChild(glyph);
    svgEl.appendChild(g);
  });

  // Außenring-Planeten (Transit / Person B / Progressiv -> kühles Himmelsblau)
  const outerSpread = spreadPlanetAngles(outerChart.planets || [], 9.5);
  outerSpread.forEach((item) => {
    const p = item.planet;
    const trueDeg = eclipticToSvgDeg(item.lon, acLon);
    const dispDeg = eclipticToSvgDeg(item.displayLon, acLon);
    const tick1 = polarToCartesian(cx, cy, rZodiacInner - 7, trueDeg);
    const tick2 = polarToCartesian(cx, cy, rZodiacInner, trueDeg);
    svgEl.appendChild(createSvgEl("line", { x1: tick1.x, y1: tick1.y, x2: tick2.x, y2: tick2.y, stroke: "#7cb4e8", "stroke-width": 1.2 }));

    const pos = polarToCartesian(cx, cy, rOuterPlanets, dispDeg);
    const g = createSvgEl("g");
    const t = createSvgEl("title");
    t.textContent = `${options.outerLabel || "Außen"}: ${p.name} ${p.formatted}${p.is_retrograde ? " (R)" : ""}`;
    g.appendChild(t);
    const glyph = createSvgEl("text", {
      x: pos.x,
      y: pos.y + 5,
      "text-anchor": "middle",
      "font-size": "15",
      fill: "#8bc5f7",
      "font-weight": "600",
    });
    glyph.textContent = p.symbol + (p.is_retrograde ? "ᴿ" : "");
    g.appendChild(glyph);
    svgEl.appendChild(g);
  });
}
window.renderBiWheelRadix = renderBiWheelRadix;
window.renderPortalRadix = renderRadix;

function syncWesternInspectorHighlights() {
  document.querySelectorAll("#planets-table tbody tr[data-planet-key]").forEach((tr) => {
    tr.classList.toggle("is-active", Boolean(isolatedPlanetKey && tr.dataset.planetKey === isolatedPlanetKey));
  });
  const activePatJson =
    Array.isArray(highlightedPatternKeys) && highlightedPatternKeys.length ? JSON.stringify(highlightedPatternKeys) : "";
  const data = moduleDataCache.western;
  const pats = data?.aspect_patterns || [];
  document.querySelectorAll("#western-patterns-list .pattern-card-interactive[data-pat-idx]").forEach((btn) => {
    const pt = pats[Number(btn.dataset.patIdx)];
    btn.classList.toggle("is-active", Boolean(activePatJson && pt && JSON.stringify(pt.planet_keys || []) === activePatJson));
  });
}

function renderWesternRadixFromControls() {
  const data = moduleDataCache.western;
  if (!data) return;
  const showAspects = document.getElementById("toggle-aspects")?.checked ?? true;
  const huberColors = document.getElementById("toggle-huber-colors")?.checked ?? false;
  const showMinor = document.getElementById("toggle-minor-aspects")?.checked ?? false;
  const isoChip = document.getElementById("radix-isolation-chip");
  if (isoChip) {
    if (isolatedPlanetKey) {
      const pObj = (data.planets || []).find((x) => x.key === isolatedPlanetKey);
      const aspCount = (data.aspects || []).filter(
        (a) => (showMinor || a.is_major !== false) && (a.planet_a_key === isolatedPlanetKey || a.planet_b_key === isolatedPlanetKey)
      ).length;
      isoChip.innerHTML = `Fokus: ${escapeHtml(pObj?.symbol || "")} ${escapeHtml(pObj?.name || isolatedPlanetKey)} (${aspCount} Aspekte) <button type="button" id="radix-iso-clear" class="iso-clear-btn">×</button>`;
      isoChip.classList.remove("hidden");
      document.getElementById("radix-iso-clear")?.addEventListener("click", () => {
        isolatedPlanetKey = null;
        renderWesternRadixFromControls();
      });
    } else if (Array.isArray(highlightedPatternKeys) && highlightedPatternKeys.length) {
      isoChip.innerHTML = `Aspektfigur hervorgehoben <button type="button" id="radix-iso-clear" class="iso-clear-btn">×</button>`;
      isoChip.classList.remove("hidden");
      document.getElementById("radix-iso-clear")?.addEventListener("click", () => {
        highlightedPatternKeys = null;
        renderWesternRadixFromControls();
      });
    } else {
      isoChip.classList.add("hidden");
    }
  }
  renderRadix(data, {
    svgId: "radix-svg",
    tooltipId: "radix-tooltip",
    showAspects,
    colorMode: huberColors ? "huber" : "standard",
    showMinor,
    hideHouses: Boolean(data.birth_time_unknown),
  });
  syncWesternInspectorHighlights();
}

function switchWesternInspectorTab(tabId) {
  const next = ["aspects", "planets", "houses", "guide"].includes(tabId) ? tabId : "aspects";
  activeWesternInspectorTab = next;
  document.querySelectorAll("#western-inspector .inspector-tab[data-inspector-tab]").forEach((btn) => {
    const isAct = btn.dataset.inspectorTab === next;
    btn.classList.toggle("active", isAct);
    btn.setAttribute("aria-selected", String(isAct));
  });
  document.querySelectorAll("#western-inspector .inspector-pane[data-inspector-pane]").forEach((pane) => {
    pane.classList.toggle("hidden", pane.dataset.inspectorPane !== next);
    pane.classList.toggle("active", pane.dataset.inspectorPane === next);
  });
}

function renderWesternFilteredAspects() {
  const data = moduleDataCache.western;
  if (!data) return;
  const allAspects = data.aspects || [];
  const filtered = allAspects.filter((a) => {
    if (activeWesternAspectFilter === "major") return a.is_major !== false;
    if (activeWesternAspectFilter === "harmonic") return a.huber_color === "blau";
    if (activeWesternAspectFilter === "tense") return a.huber_color === "rot";
    if (activeWesternAspectFilter === "exact") return Number(a.orb) <= 1.0;
    return true;
  });
  document.querySelectorAll("#western-aspect-filters [data-asp-filter]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.aspFilter === activeWesternAspectFilter);
  });
  window.PortalModules.renderAspectTableRows("#western-aspects-table tbody", filtered, true, {
    onRowClick: (asp) => {
      if (!asp?.planet_a_key) return;
      highlightedPatternKeys = null;
      isolatedPlanetKey = isolatedPlanetKey === asp.planet_a_key ? null : asp.planet_a_key;
      renderWesternRadixFromControls();
    },
  });
}

function renderWestern(data) {
  isolatedPlanetKey = null;
  highlightedPatternKeys = null;
  const titleEl = document.getElementById("chart-heading");
  const subEl = document.getElementById("chart-subheading");
  const inp = data.input;
  const meta = data.metadata;
  const summary = data.structured_summary || {};

  titleEl.textContent = inp.name ? `Radix-Briefing · ${inp.name}` : "Radix-Übersicht & Systemfaktoren";
  const dateStr = `${String(inp.day).padStart(2, "0")}.${String(inp.month).padStart(2, "0")}.${inp.year} · ${String(inp.hour).padStart(2, "0")}:${String(inp.minute).padStart(2, "0")} Uhr`;
  const locText = inp.location_label ? `${inp.location_label} · ` : "";
  subEl.textContent = `${locText}${dateStr} (${meta.dst_status}, UTC${meta.utc_offset}) · Haussystem ${data.house_system_name}`;

  document.getElementById("status-pills").innerHTML = `
    <span class="tag-dst ${meta.is_dst ? "sommer" : "normal"}">${escapeHtml(meta.dst_status)} (${escapeHtml(meta.utc_offset)})</span>
    <span class="axis-pill">${escapeHtml(data.house_system_name)}</span>
  `;

  const isTimeUnknown = Boolean(data.birth_time_unknown);
  const unknownBanner = document.getElementById("western-unknown-banner");
  if (unknownBanner) {
    if (isTimeUnknown) {
      const spanTxt = data.moon_day_span?.span_text || "12:00-Referenzhoroskop ohne Häuserspitzen.";
      unknownBanner.innerHTML = `<strong>Geburtszeit unbekannt:</strong> AC, MC &amp; Häuser sind ausgeblendet. <span>${escapeHtml(spanTxt)}</span>`;
      unknownBanner.classList.remove("hidden");
    } else {
      unknownBanner.classList.add("hidden");
    }
  }

  document.getElementById("axes-badges").innerHTML = isTimeUnknown
    ? `<span class="axis-pill">AC / MC / Häuser: Zeit unbekannt</span>`
    : ["AC", "MC", "DC", "IC"]
        .map((ax) => `<span class="axis-pill">${ax}: ${data.angles[ax].dms} ${data.angles[ax].sign_symbol}</span>`)
        .join("");

  // Aspektfiguren werden nun redundanzfrei und interaktiv im Inspector-Tab "Aspekte & Figuren" dargestellt
  const yodBanner = document.getElementById("western-yod-banner");
  if (yodBanner) {
    yodBanner.innerHTML = "";
    yodBanner.classList.add("hidden");
  }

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

  const planetsCountEl = document.getElementById("western-planet-count");
  if (planetsCountEl) planetsCountEl.textContent = String((data.planets || []).length);

  const planetsTbody = document.querySelector("#planets-table tbody");
  planetsTbody.innerHTML = data.planets
    .map((p) => {
      const retroCell = p.is_retrograde ? `<span class="retro-badge" title="Rückläufig (${p.speed}°/d)">R</span>` : "—";
      const houseText = p.in_last_sixth
        ? `Haus ${p.geometric_house} <div class="sixth-badge">→ wirkt in Haus ${p.interpretation_house} (${(p.house_fraction * 100).toFixed(0)}%)</div>`
        : `Haus ${p.geometric_house}`;
      return `
        <tr class="planet-row-interactive" data-planet-key="${escapeHtml(p.key || "")}">
          <td><strong>${escapeHtml(p.symbol)} ${escapeHtml(p.name)}</strong></td>
          <td><div>${escapeHtml(p.sign_symbol)} ${escapeHtml(p.sign)}</div><div class="mono muted" style="font-size:0.77rem;">${escapeHtml(p.dms)}</div></td>
          <td>${retroCell}</td>
          <td>${houseText}</td>
          <td style="font-size:0.81rem;color:var(--text-body);">${escapeHtml(planetDescs[p.key] || "")}</td>
        </tr>
      `;
    })
    .join("");

  planetsTbody.querySelectorAll("tr[data-planet-key]").forEach((tr) => {
    tr.addEventListener("click", () => {
      const pKey = tr.dataset.planetKey;
      if (!pKey) return;
      highlightedPatternKeys = null;
      isolatedPlanetKey = isolatedPlanetKey === pKey ? null : pKey;
      renderWesternRadixFromControls();
    });
  });

  const houseRulersByNum = Object.fromEntries(
    ((data.rulerships && data.rulerships.houses) || []).map((hr) => [hr.house, hr])
  );
  document.getElementById("house-sys-badge").textContent = data.house_system_name;
  document.querySelector("#houses-table tbody").innerHTML = data.houses
    .map((h) => {
      const axisBadge = h.axis ? `<span class="axis-tag">${escapeHtml(h.axis)}</span>` : "";
      const hr = houseRulersByNum[h.house];
      let rulerCell = "—";
      if (hr) {
        const modStr = `${escapeHtml(hr.modern.symbol || "")} ${escapeHtml(hr.modern.name)} (H${hr.modern.house})`;
        rulerCell = hr.has_dual_ruler
          ? `${modStr}<div class="muted" style="font-size:0.74rem;">klass. ${escapeHtml(hr.traditional.symbol || "")} ${escapeHtml(hr.traditional.name)} (H${hr.traditional.house})</div>`
          : modStr;
      }
      return `
        <tr${h.axis ? ' class="house-axis-row"' : ""}>
          <td><strong>Haus ${h.house}</strong>${axisBadge}</td>
          <td><div>${escapeHtml(h.sign_symbol)} ${escapeHtml(h.sign)}</div><div class="mono muted" style="font-size:0.77rem;">${escapeHtml(h.dms)}</div></td>
          <td style="font-size:0.8rem;">${rulerCell}</td>
          <td style="font-size:0.8rem;color:var(--text-body);">${escapeHtml(houseDescs[h.house] || "")}</td>
        </tr>
      `;
    })
    .join("");

  renderBigThreeCards(summary);

  document.getElementById("elements-bars").innerHTML = (summary.elements || [])
    .map(
      (el) => `
      <div class="el-item" title="${escapeHtml(el.description)}">
        <div class="el-label-row"><strong>${escapeHtml(el.element)}</strong><span class="mono">${el.percent}%</span></div>
        <div class="el-track"><div class="el-fill" style="width:${el.percent}%;background:${ELEMENT_COLORS[el.element] || "#d4b272"}"></div></div>
      </div>
    `
    )
    .join("");

  const highlightsEl = document.getElementById("special-highlights");
  const pills = [];
  const rulerships = data.rulerships || summary.rulerships || {};
  const metrics = data.structure_metrics || summary.structure_metrics || {};
  const sensitivity = data.time_sensitivity || summary.time_sensitivity || {};

  if (rulerships.chart_ruler) {
    pills.push(`<div class="highlight-pill"><strong>Horoskopherrscher (AC):</strong> ${escapeHtml(rulerships.chart_ruler.summary)}</div>`);
  }
  if (rulerships.mc_ruler) {
    pills.push(`<div class="highlight-pill"><strong>Berufungsherrscher (MC):</strong> ${escapeHtml(rulerships.mc_ruler.summary)}</div>`);
  }
  if (metrics.modalities?.length) {
    const modTxt = metrics.modalities.map((m) => `${m.modality} ${m.percent}%`).join(" · ");
    pills.push(`<div class="highlight-pill"><strong>Kreuze / Modalitäten:</strong> ${escapeHtml(modTxt)}</div>`);
  }
  if (metrics.lunation_phase?.summary) {
    pills.push(`<div class="highlight-pill"><strong>Lunationsphase:</strong> ${escapeHtml(metrics.lunation_phase.summary)}</div>`);
  }
  if (metrics.lunar_nodes_axis?.summary) {
    pills.push(`<div class="highlight-pill"><strong>Mondknoten-Achse:</strong> ${escapeHtml(metrics.lunar_nodes_axis.summary)}</div>`);
  }
  if (sensitivity.summary) {
    pills.push(`<div class="highlight-pill${sensitivity.is_sensitive ? " retro" : ""}"><strong>Zeit-Sensitivität (±${sensitivity.delta_minutes || 10} Min.):</strong> ${escapeHtml(sensitivity.summary)}</div>`);
  }
  if (summary.weakest_element && summary.weakest_element.percent <= 15 && summary.element_note) {
    pills.push(`<div class="highlight-pill"><strong>Elemente-Balance:</strong> ${escapeHtml(summary.element_note)}</div>`);
  }
  for (const s of summary.sixth_rule_highlights || []) {
    pills.push(`<div class="highlight-pill"><strong>1/6-Hausregel:</strong> ${escapeHtml(s.explanation)}</div>`);
  }
  for (const r of summary.personal_retrogrades || []) {
    pills.push(`<div class="highlight-pill retro"><strong>Rückläufigkeit (R):</strong> ${escapeHtml(r.explanation)}</div>`);
  }
  highlightsEl.innerHTML = pills.join("");
  highlightsEl.classList.toggle("hidden", !pills.length);

  document.getElementById("western-aspect-count").textContent = String((data.aspects || []).length);
  window.PortalModules.renderPatternCards("western-patterns-list", data.aspect_patterns || [], {
    activeKeys: highlightedPatternKeys,
    onSelect: (pt) => {
      const keys = pt?.planet_keys || [];
      isolatedPlanetKey = null;
      highlightedPatternKeys = JSON.stringify(highlightedPatternKeys) === JSON.stringify(keys) ? null : keys;
      renderWesternRadixFromControls();
    },
  });
  renderWesternFilteredAspects();
  switchWesternInspectorTab(activeWesternInspectorTab);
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
  transits: { loading: "tr-ai-loading", content: "tr-ai-content", notice: "tr-ai-notice", meta: "tr-ai-meta", btn: "tr-reinterpret-btn" },
  progressions: { loading: "pr-ai-loading", content: "pr-ai-content", notice: "pr-ai-notice", meta: "pr-ai-meta", btn: "pr-reinterpret-btn" },
  synastry: { loading: "syn-ai-loading", content: "syn-ai-content", notice: "syn-ai-notice", meta: "syn-ai-meta", btn: "syn-reinterpret-btn" },
  astrocartography: { loading: "acg-ai-loading", content: "acg-ai-content", notice: "acg-ai-notice", meta: "acg-ai-meta", btn: "acg-reinterpret-btn" },
  electional: { loading: "el-ai-loading", content: "el-ai-content", notice: "el-ai-notice", meta: "el-ai-meta", btn: "el-reinterpret-btn" },
  draconic_helio: { loading: "dh-ai-loading", content: "dh-ai-content", notice: "dh-ai-notice", meta: "dh-ai-meta", btn: "dh-reinterpret-btn" },
  harmonics_sabian: { loading: "hs-ai-loading", content: "hs-ai-content", notice: "hs-ai-notice", meta: "hs-ai-meta", btn: "hs-reinterpret-btn" },
  medical_declinations: { loading: "md-ai-loading", content: "md-ai-content", notice: "md-ai-notice", meta: "md-ai-meta", btn: "md-reinterpret-btn" },
  gene_keys: { loading: "gk-ai-loading", content: "gk-ai-content", notice: "gk-ai-notice", meta: "gk-ai-meta", btn: "gk-reinterpret-btn" },
  destiny_matrix: { loading: "dm-ai-loading", content: "dm-ai-content", notice: "dm-ai-notice", meta: "dm-ai-meta", btn: "dm-reinterpret-btn" },
  numerology: { loading: "nu-ai-loading", content: "nu-ai-content", notice: "nu-ai-notice", meta: "nu-ai-meta", btn: "nu-reinterpret-btn" },
  cards_of_destiny: { loading: "cd-ai-loading", content: "cd-ai-content", notice: "cd-ai-notice", meta: "cd-ai-meta", btn: "cd-reinterpret-btn" },
  shem_angels: { loading: "sh-ai-loading", content: "sh-ai-content", notice: "sh-ai-notice", meta: "sh-ai-meta", btn: "sh-reinterpret-btn" },
  dreamspell: { loading: "dr-ai-loading", content: "dr-ai-content", notice: "dr-ai-notice", meta: "dr-ai-meta", btn: "dr-reinterpret-btn" },
  qimen: { loading: "qm-ai-loading", content: "qm-ai-content", notice: "qm-ai-notice", meta: "qm-ai-meta", btn: "qm-reinterpret-btn" },
  daliuren: { loading: "dlr-ai-loading", content: "dlr-ai-content", notice: "dlr-ai-notice", meta: "dlr-ai-meta", btn: "dlr-reinterpret-btn" },
  iching: { loading: "ic-ai-loading", content: "ic-ai-content", notice: "ic-ai-notice", meta: "ic-ai-meta", btn: "ic-reinterpret-btn" },
  tarot_lenormand: { loading: "tl-ai-loading", content: "tl-ai-content", notice: "tl-ai-notice", meta: "tl-ai-meta", btn: "tl-reinterpret-btn" },
  geomancy: { loading: "gm-ai-loading", content: "gm-ai-content", notice: "gm-ai-notice", meta: "gm-ai-meta", btn: "gm-reinterpret-btn" },
  ogham_runes: { loading: "og-ai-loading", content: "og-ai-content", notice: "og-ai-notice", meta: "og-ai-meta", btn: "og-reinterpret-btn" },
  ilm_al_huruf: { loading: "ih-ai-loading", content: "ih-ai-content", notice: "ih-ai-notice", meta: "ih-ai-meta", btn: "ih-reinterpret-btn" },
  vastu: { loading: "va-ai-loading", content: "va-ai-content", notice: "va-ai-notice", meta: "va-ai-meta", btn: "va-reinterpret-btn" },
  ayurveda: { loading: "ay-ai-loading", content: "ay-ai-content", notice: "ay-ai-notice", meta: "ay-ai-meta", btn: "ay-reinterpret-btn" },
  tcm_clock: { loading: "tcm-ai-loading", content: "tcm-ai-content", notice: "tcm-ai-notice", meta: "tcm-ai-meta", btn: "tcm-reinterpret-btn" },
  chakras: { loading: "chk-ai-loading", content: "chk-ai-content", notice: "chk-ai-notice", meta: "chk-ai-meta", btn: "chk-reinterpret-btn" },
  enneagram: { loading: "enn-ai-loading", content: "enn-ai-content", notice: "enn-ai-notice", meta: "enn-ai-meta", btn: "enn-reinterpret-btn" },
  alchemy: { loading: "alc-ai-loading", content: "alc-ai-content", notice: "alc-ai-notice", meta: "alc-ai-meta", btn: "alc-reinterpret-btn" },
  archetypes_journey: { loading: "arc-ai-loading", content: "arc-ai-content", notice: "arc-ai-notice", meta: "arc-ai-meta", btn: "arc-reinterpret-btn" },
  space_weather: { loading: "sw-ai-loading", content: "sw-ai-content", notice: "sw-ai-notice", meta: "sw-ai-meta", btn: "sw-reinterpret-btn" },
  biodynamic_moon: { loading: "bm-ai-loading", content: "bm-ai-content", notice: "bm-ai-notice", meta: "bm-ai-meta", btn: "bm-reinterpret-btn" },
  biorhythm_chrono: { loading: "bc-ai-loading", content: "bc-ai-content", notice: "bc-ai-notice", meta: "bc-ai-meta", btn: "bc-reinterpret-btn" },
  cosmic_compass: { loading: "cc-ai-loading", content: "cc-ai-content", notice: "cc-ai-notice", meta: "cc-ai-meta", btn: "cc-reinterpret-btn" },
};

function renderBigThreeCards(summary) {
  const grid = document.getElementById("big-three-grid");
  if (!grid) return;
  grid.innerHTML = (summary?.big_three || [])
    .map((item) => {
      const bodyHtml =
        item.system_factor && item.polarity
          ? `<p class="pillar-factor">${escapeHtml(item.system_factor)}</p><p class="pillar-polarity"><strong>Polarität:</strong> ${escapeHtml(item.polarity)}</p>`
          : `<p>${escapeHtml(item.text || "")}</p>`;
      return `
      <div class="pillar-card">
        <div class="pillar-top"><h3>${escapeHtml(item.title)}</h3><span class="pillar-badge">${escapeHtml(item.badge)}</span></div>
        <div class="pillar-pos">${escapeHtml(item.position)}</div>
        ${bodyHtml}
      </div>
    `;
    })
    .join("");
}

const interpretationAbortControllers = {};
const interpretationRequestSeq = {};
const interpretationReady = {};
const aiTriggerGates = {};
const defaultAiMetaText = {};

function buildAiTriggerSubtitle(moduleName) {
  const perspective = getActivePerspective();
  const depth = getActiveCounselorDepth();
  const focus = getActiveSessionFocus();
  const parts = [];
  if (perspective === "client_handout") {
    parts.push("Klienten-Handout");
  } else {
    parts.push(
      `Berater-Briefing (${depth === "guided" ? "Methodik-Transparent" : "Profi-Spickzettel"})`
    );
  }
  if (moduleName === "western" && getWesternIncludeTransits()) {
    const dt = getWesternSessionDate();
    parts.push(dt ? `Zeitqualität ${dt}` : "inkl. Zeitqualität");
  }
  if (focus) {
    parts.push(`Fokus: „${focus}“`);
  }
  return `${parts.join(" · ")} · Wird erst nach deinem Klick erstellt.`;
}

function updateAiTriggerGateContext(moduleName) {
  const gate = aiTriggerGates[moduleName];
  if (!gate) return;
  const subEl = gate.querySelector(".ai-trigger-sub");
  if (subEl) subEl.textContent = buildAiTriggerSubtitle(moduleName);
}

function syncAllAiTriggerGates() {
  for (const mod of Object.keys(aiTriggerGates)) {
    updateAiTriggerGateContext(mod);
  }
}

function ensureAiTriggerGate(moduleName) {
  if (aiTriggerGates[moduleName]) return aiTriggerGates[moduleName];
  const ids = AI_DOM[moduleName];
  if (!ids) return null;
  const contentEl = document.getElementById(ids.content);
  const metaEl = document.getElementById(ids.meta);
  const btnEl = document.getElementById(ids.btn);
  if (!contentEl || !contentEl.parentElement) return null;

  if (!(moduleName in defaultAiMetaText) && metaEl) {
    defaultAiMetaText[moduleName] = metaEl.textContent || "";
  }

  const gate = document.createElement("div");
  gate.className = "ai-trigger-gate";
  gate.dataset.aiGateFor = moduleName;
  gate.innerHTML = `
    <div class="ai-trigger-badge" aria-hidden="true">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 2.5L14.2 9.2L21 11.5L14.2 13.8L12 20.5L9.8 13.8L3 11.5L9.8 9.2L12 2.5Z"/>
        <path d="M19 3.5V6.5M17.5 5H20.5"/>
      </svg>
    </div>
    <div class="ai-trigger-copy">
      <p class="ai-trigger-title">KI-Auswertung bereit zur Freigabe</p>
      <p class="ai-trigger-sub"></p>
    </div>
    <button type="button" class="ai-trigger-btn">
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M12 3L14 9L20 11L14 13L12 19L10 13L4 11L10 9L12 3Z"/>
      </svg>
      <span class="ai-trigger-btn-label">KI-Auswertung jetzt starten</span>
    </button>
  `;

  const triggerBtn = gate.querySelector(".ai-trigger-btn");
  triggerBtn?.addEventListener("click", () => {
    if (moduleDataCache[moduleName]) {
      fetchInterpretation(moduleName, moduleDataCache[moduleName]);
    }
  });

  contentEl.parentElement.insertBefore(gate, contentEl);
  aiTriggerGates[moduleName] = gate;
  updateAiTriggerGateContext(moduleName);
  btnEl?.classList.add("hidden");
  return gate;
}

function resetAiPanelToPending(moduleName) {
  const ids = AI_DOM[moduleName];
  if (!ids) return;
  if (interpretationAbortControllers[moduleName]) {
    try {
      interpretationAbortControllers[moduleName].abort();
    } catch {}
    delete interpretationAbortControllers[moduleName];
  }
  interpretationRequestSeq[moduleName] = (interpretationRequestSeq[moduleName] || 0) + 1;
  interpretationReady[moduleName] = false;

  const loadingEl = document.getElementById(ids.loading);
  const contentEl = document.getElementById(ids.content);
  const noticeEl = document.getElementById(ids.notice);
  const metaEl = document.getElementById(ids.meta);
  const btnEl = document.getElementById(ids.btn);
  const gate = ensureAiTriggerGate(moduleName);

  if (contentEl) contentEl.innerHTML = "";
  if (loadingEl) loadingEl.classList.add("hidden");
  if (noticeEl) {
    noticeEl.textContent = "";
    noticeEl.classList.add("hidden");
  }
  if (metaEl && moduleName in defaultAiMetaText) {
    metaEl.textContent = defaultAiMetaText[moduleName];
  }
  if (btnEl) {
    btnEl.disabled = false;
    btnEl.classList.add("hidden");
  }
  if (gate) {
    const labelEl = gate.querySelector(".ai-trigger-btn-label");
    if (labelEl) labelEl.textContent = "KI-Auswertung jetzt starten";
    updateAiTriggerGateContext(moduleName);
    gate.classList.remove("hidden");
  }
}

function invalidateModuleData(modName) {
  if (modName) {
    moduleDataCache[modName] = null;
    delete interpretationCache[modName];
    resetAiPanelToPending(modName);
    return;
  }
  for (const k of Object.keys(moduleDataCache)) {
    moduleDataCache[k] = null;
    delete interpretationCache[k];
    resetAiPanelToPending(k);
  }
}

async function fetchInterpretation(moduleName, chartData, options = {}) {
  const ids = AI_DOM[moduleName];
  if (!ids) return;
  const loadingEl = document.getElementById(ids.loading);
  const contentEl = document.getElementById(ids.content);
  const noticeEl = document.getElementById(ids.notice);
  const metaEl = document.getElementById(ids.meta);
  const btnEl = document.getElementById(ids.btn);
  const gateEl = ensureAiTriggerGate(moduleName);

  const perspective = options.perspective || getActivePerspective();
  const counselorDepth = options.counselorDepth || getActiveCounselorDepth();
  const sessionFocus =
    options.sessionFocus !== undefined ? options.sessionFocus : getActiveSessionFocus();
  const includeCurrentTransits =
    options.includeCurrentTransits !== undefined
      ? options.includeCurrentTransits
      : getWesternIncludeTransits();
  const sessionDate =
    options.sessionDate !== undefined ? options.sessionDate : getWesternSessionDate();

  if (interpretationAbortControllers[moduleName]) {
    try {
      interpretationAbortControllers[moduleName].abort();
    } catch {}
  }
  const controller = new AbortController();
  interpretationAbortControllers[moduleName] = controller;
  const requestSeq = (interpretationRequestSeq[moduleName] || 0) + 1;
  interpretationRequestSeq[moduleName] = requestSeq;

  interpretationReady[moduleName] = false;
  if (gateEl) gateEl.classList.add("hidden");
  contentEl.innerHTML = "";
  loadingEl.classList.remove("hidden");
  noticeEl.classList.add("hidden");
  noticeEl.textContent = "";
  if (btnEl) {
    btnEl.classList.remove("hidden");
    btnEl.disabled = true;
  }

  try {
    const res = await fetch("/api/interpret", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        module: moduleName,
        chart_data: chartData,
        perspective,
        counselor_depth: counselorDepth,
        session_focus: sessionFocus || null,
        include_current_transits: includeCurrentTransits,
        session_date: sessionDate,
      }),
    });
    const payload = await res.json();
    if (interpretationRequestSeq[moduleName] !== requestSeq) return;
    if (!res.ok) throw new Error(payload.detail || "Auswertung fehlgeschlagen.");

    if (moduleName === "western" && payload.structured_summary) {
      if (moduleDataCache.western) {
        moduleDataCache.western.structured_summary = payload.structured_summary;
      }
      renderBigThreeCards(payload.structured_summary);
    }

    const ai = payload.ai_interpretation;
    contentEl.innerHTML = renderMarkdownSafe(ai.summary_markdown);
    interpretationCache[moduleName] = {
      markdown: ai.summary_markdown || "",
      html: contentEl.innerHTML,
      perspective,
      counselorDepth,
      sessionFocus: sessionFocus || "",
      updatedAt: new Date().toISOString(),
    };
    interpretationReady[moduleName] = true;
    if (gateEl) gateEl.classList.add("hidden");
    if (btnEl) btnEl.classList.remove("hidden");
    const focusSuffix = sessionFocus ? ` · Fokus: „${sessionFocus}“` : "";
    const depthLabel = counselorDepth === "guided" ? "Methodik-Transparent" : "Profi-Spickzettel";
    const dateSuffix =
      moduleName === "western" && includeCurrentTransits && payload.time_quality?.session_date
        ? ` · Stichtag ${payload.time_quality.session_date}`
        : "";
    metaEl.textContent =
      perspective === "client_handout"
        ? `Klienten-Handout · Nicht-vorhersagende Impulse & Reflexionsfragen${dateSuffix}${focusSuffix}`
        : `Berater-Briefing (${depthLabel}) · Roter Faden, Herrscher, Zeitqualität & Leitfragen${dateSuffix}${focusSuffix}`;

    if (ai.notice) {
      noticeEl.textContent = ai.notice;
      noticeEl.classList.remove("hidden");
    } else {
      noticeEl.textContent = "";
      noticeEl.classList.add("hidden");
    }
  } catch (err) {
    if (err?.name === "AbortError" || interpretationRequestSeq[moduleName] !== requestSeq) {
      return;
    }
    interpretationReady[moduleName] = false;
    noticeEl.textContent = err.message;
    noticeEl.classList.remove("hidden");
    if (gateEl) {
      const labelEl = gateEl.querySelector(".ai-trigger-btn-label");
      if (labelEl) labelEl.textContent = "KI-Auswertung erneut versuchen";
      updateAiTriggerGateContext(moduleName);
      gateEl.classList.remove("hidden");
    }
    if (btnEl) btnEl.classList.add("hidden");
  } finally {
    if (interpretationRequestSeq[moduleName] === requestSeq) {
      if (interpretationAbortControllers[moduleName] === controller) {
        delete interpretationAbortControllers[moduleName];
      }
      loadingEl.classList.add("hidden");
      if (btnEl) btnEl.disabled = false;
    }
  }
}

function updateFormCollapseState() {
  const formPanel = document.getElementById("form-panel");
  const collapsedBar = document.getElementById("form-collapsed-bar");
  const bodyWrap = document.getElementById("form-body-wrap");
  const summaryEl = document.getElementById("form-collapsed-summary");
  const collapseBtn = document.getElementById("form-collapse-btn");
  if (!formPanel || !collapsedBar || !bodyWrap) return;

  const hasResult = Boolean(moduleDataCache[activeModule]);
  const shouldCollapse = hasResult && !isFormManualExpanded;

  formPanel.classList.toggle("is-collapsed", shouldCollapse);
  collapsedBar.classList.toggle("hidden", !shouldCollapse);
  bodyWrap.classList.toggle("hidden", shouldCollapse);
  if (collapseBtn) collapseBtn.classList.toggle("hidden", !hasResult);

  if (shouldCollapse && summaryEl) {
    const nameVal = document.getElementById("name-input")?.value.trim();
    const d = document.getElementById("day-input")?.value.trim();
    const m = document.getElementById("month-input")?.value.trim();
    const y = document.getElementById("year-input")?.value.trim();
    const hh = document.getElementById("hour-input")?.value.trim();
    const mm = document.getElementById("minute-input")?.value.trim();
    const unk = Boolean(document.getElementById("birth-time-unknown")?.checked);
    const loc = document.getElementById("location-search")?.value.trim();
    const modLabel = MODULE_MAP[activeModule]?.label || "Auswertung";

    const parts = [];
    if (nameVal) parts.push(nameVal);
    if (d && m && y) {
      const dateStr = `${String(d).padStart(2, "0")}.${String(m).padStart(2, "0")}.${y}`;
      const timeStr = unk ? "Zeit unbekannt" : hh !== "" && mm !== "" ? `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")} Uhr` : "";
      parts.push(timeStr ? `${dateStr}, ${timeStr}` : dateStr);
    }
    if (loc) parts.push(loc);
    if (["western", "traditional", "psychological", "karmic"].includes(activeModule)) {
      const houseNames = { P: "Placidus (P)", K: "Koch (K)", W: "Ganzzeichen (W)", B: "Alcabitius (B)", R: "Regiomontanus (R)" };
      const hs = getActiveHouseSystem();
      parts.push(houseNames[hs] || hs);
    }
    summaryEl.textContent = parts.length ? parts.join(" · ") : `${modLabel} aktiv`;
  }
}

function syncAllVisibleCockpits() {
  const selector = ".western-cockpit, .workbench-cockpit, .tibetan-split-grid, .profi-biwheel-layout";
  document.querySelectorAll(selector).forEach((grid) => {
    const leftCard = grid.children[0];
    const rightCard = grid.children[1];
    if (!leftCard || !rightCard) return;
    const h = leftCard.offsetHeight;
    if (h >= 260) {
      grid.style.setProperty("--cockpit-card-h", `${h}px`);
      if (grid.classList.contains("western-cockpit")) {
        grid.style.setProperty("--radix-card-h", `${h}px`);
      }
      grid.dataset.cockpitSynced = "1";
    }
  });
}

function updateViewVisibility() {
  for (const mod of ACTIVE_MODULE_IDS) {
    const section = document.getElementById(`view-${mod}`);
    if (section) {
      section.classList.toggle("hidden", !(mod === activeModule && Boolean(moduleDataCache[mod])));
    }
  }
  emptyState.classList.toggle("hidden", Boolean(moduleDataCache[activeModule]));
  updateFormCollapseState();
  requestAnimationFrame(syncAllVisibleCockpits);
}

function switchWorkspace(wsId) {
  if (
    wsId !== "cultures" &&
    wsId !== "profi" &&
    wsId !== "symbols" &&
    wsId !== "oracles" &&
    wsId !== "holistic" &&
    wsId !== "cosmos_bio"
  ) {
    return;
  }
  activeWorkspace = wsId;
  const fallback =
    wsId === "profi"
      ? "transits"
      : wsId === "symbols"
      ? "destiny_matrix"
      : wsId === "oracles"
      ? "qimen"
      : wsId === "holistic"
      ? "vastu"
      : wsId === "cosmos_bio"
      ? "cosmic_compass"
      : "western";
  const targetMod = lastModuleByWorkspace[wsId] || fallback;
  switchModule(targetMod);
}

function renderNavigation() {
  const catNav = document.getElementById("category-nav");
  const subNav = document.getElementById("submodule-nav");
  const iconHtml = (key) =>
    typeof window.getAtelierIcon === "function"
      ? `<span class="nav-icon" aria-hidden="true">${window.getAtelierIcon(key)}</span>`
      : "";

  // Isolierten Einzel-Säulen-Header ausschließlich für die aktive Fach-Säule aktualisieren
  const wsMeta = WORKSPACE_HEADER_META[activeWorkspace] || WORKSPACE_HEADER_META.cultures;
  const pillarIconEl = document.getElementById("active-pillar-icon");
  const pillarNameEl = document.getElementById("active-pillar-name");
  const pillarDescEl = document.getElementById("active-pillar-desc");
  const pillarCountEl = document.getElementById("active-pillar-count");
  if (pillarIconEl && typeof window.getAtelierIcon === "function") {
    pillarIconEl.innerHTML = window.getAtelierIcon(wsMeta.icon);
  }
  if (pillarNameEl) pillarNameEl.textContent = wsMeta.label;
  if (pillarDescEl) pillarDescEl.textContent = wsMeta.desc;
  if (pillarCountEl) pillarCountEl.textContent = `${wsMeta.count} Module`;

  const wsCategories = CATEGORIES.filter((c) => (c.workspace || "cultures") === activeWorkspace);
  if (!wsCategories.some((c) => c.id === activeCategory) && wsCategories.length) {
    activeCategory = wsCategories[0].id;
  }

  catNav.innerHTML = wsCategories
    .map(
      (c) =>
        `<button type="button" class="cat-tab ${c.id === activeCategory ? "active" : ""}" data-cat="${c.id}" role="tab" aria-selected="${c.id === activeCategory}">${iconHtml(c.id)}<span>${escapeHtml(c.label)}</span></button>`
    )
    .join("");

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
        ${m.soon ? `<span class="soon-badge">${escapeHtml(m.soonLabel || "Bald")}</span>` : ""}
      </button>
    `
    )
    .join("");

  subNav.querySelectorAll(".mod-tab:not(:disabled)").forEach((btn) => {
    btn.addEventListener("click", () => {
      switchModule(btn.dataset.module);
    });
  });
}

function fillCurrentLocalTime(onlyIfEmpty = false) {
  const dayEl = document.getElementById("day-input");
  const monthEl = document.getElementById("month-input");
  const yearEl = document.getElementById("year-input");
  const hourEl = document.getElementById("hour-input");
  const minEl = document.getElementById("minute-input");
  if (onlyIfEmpty && dayEl.value.trim() && monthEl.value.trim() && yearEl.value.trim() && hourEl.value.trim() !== "") {
    return;
  }
  const now = new Date();
  dayEl.value = now.getDate();
  monthEl.value = now.getMonth() + 1;
  yearEl.value = now.getFullYear();
  hourEl.value = now.getHours();
  minEl.value = now.getMinutes();
  try {
    const localTz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (localTz && !tzInput.value.trim()) tzInput.value = localTz;
  } catch (_) {}
}

function updateFormModeUI() {
  const meta = MODULE_MAP[activeModule] || {};
  const mode = meta.inputMode || "birth";
  const isMundane = mode === "mundane";
  const isCalendar = mode === "calendar";
  const isElectional = mode === "electional";
  const isOracleMoment = mode === "oracle_moment";
  const isOracleRitual = mode === "oracle_ritual";
  const isOracleText = mode === "oracle_text";
  const useNatalEl = Boolean(document.getElementById("el-use-natal")?.checked);
  const isHolisticTool = mode === "holistic_tool";
  const isHolisticTime = mode === "holistic_time";
  const isHolisticDual = mode === "holistic_dual";
  const isHolistic = isHolisticTool || isHolisticTime || isHolisticDual;
  const isCosmosLive = mode === "cosmos_live";
  const isCosmosCalendar = mode === "cosmos_calendar";
  const isCosmosBioBirth = mode === "cosmos_bio_birth";
  const isCosmosCompass = mode === "cosmos_compass";
  const isCosmos = isCosmosLive || isCosmosCalendar || isCosmosBioBirth || isCosmosCompass;
  const needCosmosBirth =
    (isCosmosLive && Boolean(document.getElementById("sw-use-radix")?.checked)) ||
    (isCosmosCalendar && Boolean(document.getElementById("bm-use-radix-house")?.checked)) ||
    (isCosmosCompass && Boolean(document.getElementById("cc-use-birth")?.checked)) ||
    isCosmosBioBirth;
  const useDualRadix =
    activeModule === "archetypes_journey"
      ? Boolean(document.getElementById("arc-use-radix")?.checked)
      : Boolean(document.getElementById("chk-use-radix")?.checked);
  const needHolisticBirth =
    (isHolisticTime && Boolean(document.getElementById("tcm-use-bazi")?.checked)) ||
    (isHolisticDual && useDualRadix);
  const hideAllBirth =
    isMundane ||
    (isElectional && !useNatalEl) ||
    isOracleRitual ||
    isOracleText ||
    isHolisticTool ||
    ((isHolisticTime || isHolisticDual) && !needHolisticBirth) ||
    (isCosmos && !needCosmosBirth);
  const mundaneMode = document.querySelector('input[name="mundane_mode"]:checked')?.value || "state";

  document.getElementById("field-name")?.classList.toggle("hidden", (hideAllBirth && !isCosmosCompass) || isOracleMoment || isHolistic);
  for (const fid of ["field-day", "field-month", "field-year", "field-hour", "field-minute"]) {
    document.getElementById(fid)?.classList.toggle("hidden", hideAllBirth);
  }
  const timeUnknown = Boolean(document.getElementById("birth-time-unknown")?.checked);
  const showUnknownToggle = !hideAllBirth && !isOracleMoment && mode !== "calendar" && mode !== "horary";
  document.getElementById("field-unknown-time")?.classList.toggle("hidden", !showUnknownToggle);
  const hourInp = document.getElementById("hour-input");
  const minInp = document.getElementById("minute-input");
  if (hourInp) hourInp.disabled = showUnknownToggle && timeUnknown;
  if (minInp) minInp.disabled = showUnknownToggle && timeUnknown;
  const showLocation =
    (!isMundane || mundaneMode === "event") &&
    !isOracleRitual &&
    !isOracleText &&
    !(isHolisticTool || ((isHolisticTime || isHolisticDual) && !needHolisticBirth)) &&
    !(isCosmos && !needCosmosBirth);
  document.getElementById("field-location")?.classList.toggle("hidden", !showLocation);
  document.getElementById("coords-drawer")?.classList.toggle("hidden", !showLocation);
  document.getElementById("mundane-state-wrap")?.classList.toggle("hidden", mundaneMode !== "state");

  if (isOracleMoment) {
    fillCurrentLocalTime(true);
  }

  document.getElementById("hour-label").textContent = isCalendar || isCosmosBioBirth ? "Stunde (opt.)" : "Stunde";
  document.getElementById("minute-label").textContent = isCalendar || isCosmosBioBirth ? "Minute (opt.)" : "Minute";
  document.getElementById("form-title-text").textContent =
    mode === "horary" || isOracleMoment
      ? "Moment-Zeitpunkt & Standort für die Befragung"
      : isOracleRitual
      ? "Interaktives Orakel · Frage & Ritual"
      : isOracleText
      ? "Buchstaben- & Namensanalyse (Abjad)"
      : isCosmosLive
      ? needCosmosBirth
        ? "Live-Weltraumwetter · NOAA & Klienten-Radix-Resonanz"
        : "Live-Weltraumwetter · NOAA SWPC Telemetrie"
      : isCosmosCalendar
      ? needCosmosBirth
        ? "Biodynamischer Mond · Zieldatum & Persönliches Mondhaus"
        : "Biodynamischer Mondkalender · Zieldatum & System"
      : isCosmosBioBirth
      ? "Biorhythmus & Chronobiologie · Geburtsdatum (Uhrzeit/Ort opt.)"
      : isCosmosCompass
      ? needCosmosBirth
        ? "Berater-Kompass · Klientendaten & Tages-Synthese"
        : "Berater-Kompass · 3-Schichten-Tagesbriefing"
      : isHolisticTool
      ? "Ganzheitliches Werkzeug · Interaktive Eingabe"
      : isHolisticTime
      ? needHolisticBirth
        ? "TCM-Organuhr · Geburtsdaten für BaZi-Brücke & Zeitpunkt"
        : "TCM-Organuhr · Zeitpunkt & Optionen"
      : isHolisticDual
      ? needHolisticBirth
        ? "Duale Energie- & Psyche-Analyse · Geburtsdaten für Radix & Check-in"
        : "Duale Energie- & Psyche-Analyse · Moment-Check-in"
      : mode === "mundane"
      ? "Mundan-Kontext & Zieljahr wählen"
      : mode === "calendar"
      ? "Kalenderdatum eingeben (Uhrzeit & Ort optional)"
      : mode === "electional"
      ? "Standort & Anlass für die Terminsuche"
      : "Geburtsdaten eingeben";
  const hasOwnHouseRadios = ["western", "traditional", "psychological", "karmic"].includes(activeModule);
  document.getElementById("practitioner-bar")?.classList.toggle("hidden", hasOwnHouseRadios);

  document.getElementById("location-label-text").textContent =
    mode === "horary" || isOracleMoment
      ? "Standort (opt.)"
      : mode === "mundane"
      ? "Hauptstadt / Bezugsort"
      : mode === "electional"
      ? "Ort des Ereignisses"
      : mode === "calendar" || isCosmosBioBirth
      ? "Ort (optional)"
      : "Geburtsort";
  if (submitBtn && !submitBtn.disabled) {
    submitBtn.textContent = isOracleRitual
      ? "Orakel auswerten"
      : isOracleText
      ? "Begriff analysieren"
      : isHolistic || isCosmos
      ? "Analyse auswerten"
      : "Berechnen & auswerten";
  }
}

function switchModule(nextModule) {
  const meta = MODULE_MAP[nextModule];
  if (!meta || meta.soon) return;
  activeModule = nextModule;
  activeCategory = meta.category;
  const catMeta = CATEGORY_MAP[activeCategory];
  activeWorkspace = (catMeta && catMeta.workspace) || "cultures";
  lastModuleByWorkspace[activeWorkspace] = nextModule;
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
    "opts-transits": nextModule === "transits",
    "opts-progressions": nextModule === "progressions",
    "opts-synastry": nextModule === "synastry",
    "opts-astrocartography": nextModule === "astrocartography",
    "opts-electional": nextModule === "electional",
    "opts-harmonics-sabian": nextModule === "harmonics_sabian",
    "opts-numerology": nextModule === "numerology",
    "opts-cards-of-destiny": nextModule === "cards_of_destiny",
    "opts-qimen": nextModule === "qimen",
    "opts-daliuren": nextModule === "daliuren",
    "opts-iching": nextModule === "iching",
    "opts-tarot-lenormand": nextModule === "tarot_lenormand",
    "opts-geomancy": nextModule === "geomancy",
    "opts-ogham-runes": nextModule === "ogham_runes",
    "opts-ilm-al-huruf": nextModule === "ilm_al_huruf",
    "opts-vastu": nextModule === "vastu",
    "opts-ayurveda": nextModule === "ayurveda",
    "opts-tcm-clock": nextModule === "tcm_clock",
    "opts-chakras": nextModule === "chakras",
    "opts-enneagram": nextModule === "enneagram",
    "opts-archetypes-journey": nextModule === "archetypes_journey",
    "opts-space-weather": nextModule === "space_weather",
    "opts-biodynamic-moon": nextModule === "biodynamic_moon",
    "opts-biorhythm-chrono": nextModule === "biorhythm_chrono",
    "opts-cosmic-compass": nextModule === "cosmic_compass",
    "opts-calendar-note": meta.inputMode === "calendar" && nextModule !== "numerology" && nextModule !== "cards_of_destiny",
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
  const readySynastry =
    nextModule !== "synastry" ||
    Boolean(
      document.getElementById("syn-b-day")?.value.trim() &&
        document.getElementById("syn-b-month")?.value.trim() &&
        document.getElementById("syn-b-year")?.value.trim() &&
        document.getElementById("syn-b-hour")?.value.trim() !== "" &&
        document.getElementById("syn-b-minute")?.value.trim() !== "" &&
        document.getElementById("syn-b-lat")?.value.trim()
    );
  const readyCalendar = meta.inputMode === "calendar" && hasDate;
  const readyElectional = meta.inputMode === "electional" && searchInput.value.trim().length >= 2 && !document.getElementById("el-use-natal")?.checked;
  const isOracleMode = meta.inputMode === "oracle_moment" || meta.inputMode === "oracle_ritual" || meta.inputMode === "oracle_text";
  const isHolisticMode = meta.inputMode === "holistic_tool" || meta.inputMode === "holistic_time" || meta.inputMode === "holistic_dual";
  const isCosmosMode =
    meta.inputMode === "cosmos_live" ||
    meta.inputMode === "cosmos_calendar" ||
    meta.inputMode === "cosmos_bio_birth" ||
    meta.inputMode === "cosmos_compass";
  const readyCosmosNoBirth =
    (nextModule === "space_weather" && !document.getElementById("sw-use-radix")?.checked) ||
    (nextModule === "biodynamic_moon" && !document.getElementById("bm-use-radix-house")?.checked);
  const readyCosmosBioBirth = nextModule === "biorhythm_chrono" && hasDate;
  const readyBirth =
    !isOracleMode &&
    !isHolisticMode &&
    !isCosmosMode &&
    meta.inputMode !== "calendar" &&
    meta.inputMode !== "mundane" &&
    meta.inputMode !== "electional" &&
    hasFullBirth &&
    readyHorary &&
    readySynastry;
  if ((readyBirth || readyCalendar || readyElectional || readyCosmosNoBirth || readyCosmosBioBirth) && !moduleDataCache[nextModule]) {
    calculateAndRender();
  }
  window.dispatchEvent(new CustomEvent("ha:statechange"));
}

document.querySelectorAll('input[name="mundane_mode"]').forEach((el) => {
  el.addEventListener("change", updateFormModeUI);
});

["btn-horary-now", "btn-qm-now", "btn-dlr-now"].forEach((btnId) => {
  document.getElementById(btnId)?.addEventListener("click", () => fillCurrentLocalTime(false));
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

  const needBirthForElectional = inputMode === "electional" && Boolean(document.getElementById("el-use-natal")?.checked);
  const useDualRadixSubmit =
    activeModule === "archetypes_journey"
      ? Boolean(document.getElementById("arc-use-radix")?.checked)
      : Boolean(document.getElementById("chk-use-radix")?.checked);
  const needBirthForHolistic =
    (inputMode === "holistic_time" && Boolean(document.getElementById("tcm-use-bazi")?.checked)) ||
    (inputMode === "holistic_dual" && useDualRadixSubmit);
  const isHolisticNoBirth =
    inputMode === "holistic_tool" ||
    ((inputMode === "holistic_time" || inputMode === "holistic_dual") && !needBirthForHolistic);
  const isCosmosMode =
    inputMode === "cosmos_live" ||
    inputMode === "cosmos_calendar" ||
    inputMode === "cosmos_bio_birth" ||
    inputMode === "cosmos_compass";
  const needBirthForCosmos =
    (inputMode === "cosmos_live" && Boolean(document.getElementById("sw-use-radix")?.checked)) ||
    (inputMode === "cosmos_calendar" && Boolean(document.getElementById("bm-use-radix-house")?.checked)) ||
    (inputMode === "cosmos_compass" && Boolean(document.getElementById("cc-use-birth")?.checked)) ||
    inputMode === "cosmos_bio_birth";
  const isCosmosNoBirth = isCosmosMode && !needBirthForCosmos;
  const skipDateCheck =
    inputMode === "mundane" ||
    inputMode === "oracle_ritual" ||
    inputMode === "oracle_text" ||
    isHolisticNoBirth ||
    isCosmosNoBirth ||
    (inputMode === "electional" && !needBirthForElectional);

  if (inputMode === "oracle_moment") {
    fillCurrentLocalTime(true);
  }
  const effDayVal = document.getElementById("day-input").value.trim();
  const effMonthVal = document.getElementById("month-input").value.trim();
  const effYearVal = document.getElementById("year-input").value.trim();
  const effHourVal = document.getElementById("hour-input").value.trim();
  const effMinuteVal = document.getElementById("minute-input").value.trim();

  if (!skipDateCheck) {
    if (!effDayVal || !effMonthVal || !effYearVal) {
      errorBox.textContent = "Bitte gib mindestens Tag, Monat und Jahr ein.";
      errorBox.classList.remove("hidden");
      return;
    }
    const timeUnknownSubmit = Boolean(document.getElementById("birth-time-unknown")?.checked);
    if (inputMode !== "calendar" && inputMode !== "cosmos_bio_birth" && !timeUnknownSubmit && (effHourVal === "" || effMinuteVal === "")) {
      errorBox.textContent = "Bitte gib Tag, Monat, Jahr, Stunde und Minute ein (oder aktiviere „Zeit unbekannt“).";
      errorBox.classList.remove("hidden");
      return;
    }
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Berechne…";

  try {
    const mundaneMode = document.querySelector('input[name="mundane_mode"]:checked')?.value || "state";
    const needLoc =
      inputMode === "mundane"
        ? mundaneMode === "event"
        : inputMode !== "calendar" &&
          inputMode !== "oracle_ritual" &&
          inputMode !== "oracle_text" &&
          inputMode !== "oracle_moment" &&
          inputMode !== "cosmos_bio_birth" &&
          !isHolisticNoBirth &&
          !isCosmosNoBirth;
    const hasCoords =
      inputMode === "oracle_ritual" ||
      inputMode === "oracle_text" ||
      isHolisticNoBirth ||
      isCosmosNoBirth ||
      (inputMode === "cosmos_bio_birth" && searchInput.value.trim().length < 2)
        ? false
        : await ensureCoordinatesFromSearch(needLoc);

    const isTimeUnknown = Boolean(document.getElementById("birth-time-unknown")?.checked);
    const basePayload = {
      name: document.getElementById("name-input").value,
      location_label: searchInput.value,
      day: Number(dayVal),
      month: Number(monthVal),
      year: Number(yearVal),
      hour: isTimeUnknown || hourVal === "" ? 12 : Number(hourVal),
      minute: isTimeUnknown || minuteVal === "" ? 0 : Number(minuteVal),
      birth_time_unknown: isTimeUnknown,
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
    } else if (activeModule === "transits") {
      endpoint = "/api/transits";
      const dStr = document.getElementById("tr-target-date")?.value || "";
      const tStr = document.getElementById("tr-target-time")?.value || "";
      let ty = null, tm = null, td = null, th = null, tmin = null;
      if (dStr && dStr.includes("-")) {
        const parts = dStr.split("-").map(Number);
        ty = parts[0]; tm = parts[1]; td = parts[2];
      }
      if (tStr && tStr.includes(":")) {
        const tp = tStr.split(":").map(Number);
        th = tp[0]; tmin = tp[1];
      }
      reqBody = {
        ...basePayload,
        house_system: document.querySelector('input[name="tr_house_system"]:checked')?.value || "P",
        transit_year: ty,
        transit_month: tm,
        transit_day: td,
        transit_hour: th,
        transit_minute: tmin,
        timeline_days: Number(document.getElementById("tr-timeline-days")?.value) || 30,
      };
    } else if (activeModule === "progressions") {
      endpoint = "/api/progressions";
      const dStr = document.getElementById("pr-target-date")?.value || "";
      let ty = null, tm = null, td = null;
      if (dStr && dStr.includes("-")) {
        const parts = dStr.split("-").map(Number);
        ty = parts[0]; tm = parts[1]; td = parts[2];
      }
      const rLat = document.getElementById("pr-reloc-lat")?.value;
      const rLon = document.getElementById("pr-reloc-lon")?.value;
      const retYr = Number(document.getElementById("pr-return-year")?.value) || null;
      reqBody = {
        ...basePayload,
        house_system: getActiveHouseSystem(),
        target_year: ty,
        target_month: tm,
        target_day: td,
        return_year: retYr,
        relocation_latitude: rLat ? Number(rLat) : null,
        relocation_longitude: rLon ? Number(rLon) : null,
        relocation_label: document.getElementById("pr-reloc-search")?.value?.trim() || "",
      };
    } else if (activeModule === "synastry") {
      endpoint = "/api/synastry";
      const pDay = document.getElementById("syn-b-day")?.value.trim();
      const pMon = document.getElementById("syn-b-month")?.value.trim();
      const pYr = document.getElementById("syn-b-year")?.value.trim();
      const pHr = document.getElementById("syn-b-hour")?.value.trim();
      const pMin = document.getElementById("syn-b-minute")?.value.trim();
      const pLoc = document.getElementById("syn-b-location")?.value.trim();
      if (!pDay || !pMon || !pYr || pHr === "" || pMin === "" || !pLoc) {
        throw new Error("Bitte fülle alle Geburtsdaten für Person B aus (oder klicke auf „Demo-Person B füllen“).");
      }
      let pLat = document.getElementById("syn-b-lat")?.value;
      let pLon = document.getElementById("syn-b-lon")?.value;
      let pTz = document.getElementById("syn-b-tz")?.value;
      if (!pLat || !pLon || !pTz) {
        const geoRes = await fetch(`/api/geocode?q=${encodeURIComponent(pLoc)}`);
        const geoData = await geoRes.json();
        const first = geoData.results?.[0];
        if (!first) throw new Error(`Geburtsort B „${pLoc}“ konnte nicht gefunden werden.`);
        pLat = first.latitude; pLon = first.longitude; pTz = first.timezone;
        document.getElementById("syn-b-lat").value = pLat;
        document.getElementById("syn-b-lon").value = pLon;
        document.getElementById("syn-b-tz").value = pTz;
      }
      reqBody = {
        ...basePayload,
        house_system: getActiveHouseSystem(),
        partner_name: document.getElementById("syn-b-name")?.value.trim() || "Person B",
        partner_day: Number(pDay),
        partner_month: Number(pMon),
        partner_year: Number(pYr),
        partner_hour: Number(pHr),
        partner_minute: Number(pMin),
        partner_latitude: Number(pLat),
        partner_longitude: Number(pLon),
        partner_timezone: String(pTz),
        partner_location_label: pLoc,
      };
    } else if (activeModule === "astrocartography") {
      endpoint = "/api/astrocartography";
      let rLat = document.getElementById("acg-reloc-lat")?.value;
      let rLon = document.getElementById("acg-reloc-lon")?.value;
      const rSearch = document.getElementById("acg-reloc-search")?.value?.trim() || "";
      if (rSearch && (!rLat || !rLon)) {
        const geoRes = await fetch(`/api/geocode?q=${encodeURIComponent(rSearch)}`);
        const geoData = await geoRes.json();
        const first = geoData.results?.[0];
        if (first) {
          rLat = first.latitude; rLon = first.longitude;
          document.getElementById("acg-reloc-lat").value = rLat;
          document.getElementById("acg-reloc-lon").value = rLon;
        }
      }
      reqBody = {
        ...basePayload,
        house_system: getActiveHouseSystem(),
        relocation_latitude: rLat ? Number(rLat) : null,
        relocation_longitude: rLon ? Number(rLon) : null,
        relocation_label: rSearch,
      };
    } else if (activeModule === "electional") {
      endpoint = "/api/electional";
      const sDate = document.getElementById("el-start-date")?.value || new Date().toISOString().slice(0, 10);
      const parts = sDate.split("-").map(Number);
      const useNatal = Boolean(document.getElementById("el-use-natal")?.checked);
      reqBody = {
        topic: document.getElementById("el-topic")?.value || "hochzeit",
        start_year: parts[0],
        start_month: parts[1],
        start_day: parts[2],
        window_days: Number(document.getElementById("el-window-days")?.value) || 14,
        latitude: Number(latInput.value || 0),
        longitude: Number(lonInput.value || 0),
        timezone: tzInput.value.trim() || "Europe/Berlin",
        location_label: searchInput.value,
        house_system: getActiveHouseSystem(),
        use_natal: useNatal,
        day: useNatal && dayVal ? Number(dayVal) : null,
        month: useNatal && monthVal ? Number(monthVal) : null,
        year: useNatal && yearVal ? Number(yearVal) : null,
        hour: useNatal && hourVal !== "" ? Number(hourVal) : null,
        minute: useNatal && minuteVal !== "" ? Number(minuteVal) : null,
      };
    } else if (activeModule === "draconic_helio") {
      endpoint = "/api/draconic-helio";
      reqBody = { ...basePayload, house_system: getActiveHouseSystem() };
    } else if (activeModule === "harmonics_sabian") {
      endpoint = "/api/harmonics-sabian";
      reqBody = {
        ...basePayload,
        house_system: getActiveHouseSystem(),
        harmonic: Number(document.getElementById("hs-harmonic")?.value) || 5,
      };
    } else if (activeModule === "medical_declinations") {
      endpoint = "/api/medical-declinations";
      reqBody = { ...basePayload, house_system: getActiveHouseSystem() };
    } else if (activeModule === "gene_keys") {
      endpoint = "/api/gene-keys";
      reqBody = { ...basePayload };
    } else if (
      activeModule === "destiny_matrix" ||
      activeModule === "numerology" ||
      activeModule === "cards_of_destiny" ||
      activeModule === "shem_angels" ||
      activeModule === "dreamspell"
    ) {
      const s2Slug = {
        destiny_matrix: "destiny-matrix",
        numerology: "numerology",
        cards_of_destiny: "cards-of-destiny",
        shem_angels: "shem-angels",
        dreamspell: "dreamspell",
      };
      endpoint = `/api/${s2Slug[activeModule]}`;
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
      if (activeModule === "numerology") {
        reqBody.target_year = Number(document.getElementById("nu-target-year")?.value) || null;
        reqBody.umlaut_mode = document.querySelector('input[name="nu_umlaut_mode"]:checked')?.value || "expand";
      } else if (activeModule === "cards_of_destiny") {
        reqBody.target_year = Number(document.getElementById("cd-target-year")?.value) || null;
      }
    } else if (activeModule === "qimen") {
      endpoint = "/api/qimen";
      reqBody = {
        day: Number(effDayVal) || null,
        month: Number(effMonthVal) || null,
        year: Number(effYearVal) || null,
        hour: effHourVal === "" ? null : Number(effHourVal),
        minute: effMinuteVal === "" ? null : Number(effMinuteVal),
        latitude: hasCoords ? Number(latInput.value) : 52.52,
        longitude: hasCoords ? Number(lonInput.value) : 13.405,
        timezone: (hasCoords && tzInput.value.trim()) || tzInput.value.trim() || "Europe/Berlin",
        place_name: (hasCoords && searchInput.value.trim()) || searchInput.value.trim() || "Berlin, Deutschland",
        question: (document.getElementById("qm-question")?.value || "").trim(),
        topic: document.getElementById("qm-topic")?.value || "allgemein",
      };
    } else if (activeModule === "daliuren") {
      endpoint = "/api/daliuren";
      reqBody = {
        day: Number(effDayVal) || null,
        month: Number(effMonthVal) || null,
        year: Number(effYearVal) || null,
        hour: effHourVal === "" ? null : Number(effHourVal),
        minute: effMinuteVal === "" ? null : Number(effMinuteVal),
        latitude: hasCoords ? Number(latInput.value) : 52.52,
        longitude: hasCoords ? Number(lonInput.value) : 13.405,
        timezone: (hasCoords && tzInput.value.trim()) || tzInput.value.trim() || "Europe/Berlin",
        place_name: (hasCoords && searchInput.value.trim()) || searchInput.value.trim() || "Berlin, Deutschland",
        question: (document.getElementById("dlr-question")?.value || "").trim(),
      };
    } else if (activeModule === "iching") {
      endpoint = "/api/iching";
      reqBody = window.PortalOracles.getIChingRequestPayload();
    } else if (activeModule === "tarot_lenormand") {
      endpoint = "/api/tarot-lenormand";
      reqBody = window.PortalOracles.getTarotLenormandPayload();
    } else if (activeModule === "geomancy") {
      endpoint = "/api/geomancy";
      reqBody = window.PortalOracles.getGeomancyPayload();
    } else if (activeModule === "ogham_runes") {
      endpoint = "/api/ogham-runes";
      reqBody = window.PortalOracles.getOghamRunesPayload();
    } else if (activeModule === "ilm_al_huruf") {
      endpoint = "/api/ilm-al-huruf";
      reqBody = window.PortalOracles.getIlmAlHurufPayload();
    } else if (activeModule === "vastu") {
      endpoint = "/api/vastu";
      reqBody = window.PortalHolistic.getVastuPayload();
    } else if (activeModule === "ayurveda") {
      endpoint = "/api/ayurveda";
      reqBody = window.PortalHolistic.getAyurvedaPayload();
    } else if (activeModule === "tcm_clock") {
      endpoint = "/api/tcm-clock";
      reqBody = window.PortalHolistic.getTcmClockPayload({
        day: Number(dayVal || 1),
        month: Number(monthVal || 1),
        year: Number(yearVal || 2000),
        hour: hourVal === "" ? 12 : Number(hourVal),
        minute: minuteVal === "" ? 0 : Number(minuteVal),
        lon: Number(lonInput.value || 0),
        tz: tzInput.value.trim() || "Europe/Berlin",
      });
    } else if (activeModule === "chakras") {
      endpoint = "/api/chakras";
      reqBody = window.PortalHolistic.getChakrasPayload({
        day: Number(dayVal || 1),
        month: Number(monthVal || 1),
        year: Number(yearVal || 2000),
        hour: hourVal === "" ? 12 : Number(hourVal),
        minute: minuteVal === "" ? 0 : Number(minuteVal),
        lat: Number(latInput.value || 0),
        lon: Number(lonInput.value || 0),
        tz: tzInput.value.trim() || "Europe/Berlin",
      });
    } else if (activeModule === "enneagram") {
      endpoint = "/api/enneagram";
      reqBody = window.PortalHolistic.getEnneagramPayload();
    } else if (activeModule === "alchemy") {
      endpoint = "/api/alchemy";
      reqBody = window.PortalHolistic.getAlchemyPayload(basePayload);
    } else if (activeModule === "archetypes_journey") {
      endpoint = "/api/archetypes-journey";
      reqBody = window.PortalHolistic.getArchetypesJourneyPayload({
        day: Number(dayVal || 1),
        month: Number(monthVal || 1),
        year: Number(yearVal || 2000),
        hour: hourVal === "" ? 12 : Number(hourVal),
        minute: minuteVal === "" ? 0 : Number(minuteVal),
        lat: Number(latInput.value || 0),
        lon: Number(lonInput.value || 0),
        tz: tzInput.value.trim() || "Europe/Berlin",
      });
    } else if (activeModule === "space_weather") {
      endpoint = "/api/space-weather";
      reqBody = window.PortalCosmosBio.getSpaceWeatherPayload(
        dayVal && monthVal && yearVal ? basePayload : null,
        getActiveHouseSystem()
      );
    } else if (activeModule === "biodynamic_moon") {
      endpoint = "/api/biodynamic-moon";
      reqBody = window.PortalCosmosBio.getBiodynamicMoonPayload(
        {
          ...(dayVal && monthVal && yearVal ? basePayload : {}),
          timezone: tzInput.value.trim() || Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/Berlin",
        },
        getActiveHouseSystem()
      );
    } else if (activeModule === "biorhythm_chrono") {
      endpoint = "/api/biorhythm-chrono";
      reqBody = window.PortalCosmosBio.getBiorhythmChronoPayload({
        day: Number(dayVal),
        month: Number(monthVal),
        year: Number(yearVal),
        hour: hourVal === "" ? null : Number(hourVal),
        minute: minuteVal === "" ? null : Number(minuteVal),
        latitude: latInput.value ? Number(latInput.value) : null,
        longitude: lonInput.value ? Number(lonInput.value) : null,
        timezone: tzInput.value.trim() || "Europe/Berlin",
      });
    } else if (activeModule === "cosmic_compass") {
      endpoint = "/api/cosmic-compass";
      reqBody = window.PortalCosmosBio.getCosmicCompassPayload(
        {
          name: document.getElementById("name-input").value,
          day: dayVal ? Number(dayVal) : null,
          month: monthVal ? Number(monthVal) : null,
          year: yearVal ? Number(yearVal) : null,
          hour: hourVal === "" ? null : Number(hourVal),
          minute: minuteVal === "" ? null : Number(minuteVal),
          latitude: latInput.value ? Number(latInput.value) : null,
          longitude: lonInput.value ? Number(lonInput.value) : null,
          timezone: tzInput.value.trim() || Intl.DateTimeFormat().resolvedOptions().timeZone || "Europe/Berlin",
        },
        getActiveHouseSystem()
      );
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

    if (
      evt &&
      inputMode !== "oracle_ritual" &&
      inputMode !== "oracle_moment" &&
      inputMode !== "oracle_text" &&
      !isHolisticNoBirth &&
      !isCosmosNoBirth
    ) {
      for (const k of Object.keys(moduleDataCache)) {
        if (k !== activeModule) {
          moduleDataCache[k] = null;
          resetAiPanelToPending(k);
        }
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
      transits: window.PortalModules.renderTransits,
      progressions: window.PortalModules.renderProgressions,
      synastry: window.PortalModules.renderSynastry,
      astrocartography: window.PortalModules.renderAstrocartography,
      electional: window.PortalModules.renderElectional,
      draconic_helio: window.PortalModules.renderDraconicHelio,
      harmonics_sabian: window.PortalModules.renderHarmonicsSabian,
      medical_declinations: window.PortalModules.renderMedicalDeclinations,
      gene_keys: window.PortalModules.renderGeneKeys,
      destiny_matrix: window.PortalModules.renderDestinyMatrix,
      numerology: window.PortalModules.renderNumerology,
      cards_of_destiny: window.PortalModules.renderCardsOfDestiny,
      shem_angels: window.PortalModules.renderShemAngels,
      dreamspell: window.PortalModules.renderDreamspell,
      qimen: window.PortalOracles.renderQiMen,
      daliuren: window.PortalOracles.renderDaLiuRen,
      iching: window.PortalOracles.renderIChing,
      tarot_lenormand: window.PortalOracles.renderTarotLenormand,
      geomancy: window.PortalOracles.renderGeomancy,
      ogham_runes: window.PortalOracles.renderOghamRunes,
      ilm_al_huruf: window.PortalOracles.renderIlmAlHuruf,
      vastu: window.PortalHolistic.renderVastu,
      ayurveda: window.PortalHolistic.renderAyurveda,
      tcm_clock: window.PortalHolistic.renderTcmClock,
      chakras: window.PortalHolistic.renderChakras,
      enneagram: window.PortalHolistic.renderEnneagram,
      alchemy: window.PortalHolistic.renderAlchemy,
      archetypes_journey: window.PortalHolistic.renderArchetypesJourney,
      space_weather: window.PortalCosmosBio.renderSpaceWeather,
      biodynamic_moon: window.PortalCosmosBio.renderBiodynamicMoon,
      biorhythm_chrono: window.PortalCosmosBio.renderBiorhythmChrono,
      cosmic_compass: window.PortalCosmosBio.renderCosmicCompass,
    };
    renderDispatch[activeModule]?.(payload);

    isFormManualExpanded = false;
    resetAiPanelToPending(activeModule);
    updateViewVisibility();
    window.dispatchEvent(new CustomEvent("ha:statechange"));
  } catch (err) {
    errorBox.textContent = err.message;
    errorBox.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent =
      inputMode === "oracle_ritual"
        ? "Orakel auswerten"
        : inputMode === "oracle_text"
        ? "Begriff analysieren"
        : inputMode === "holistic_tool" || inputMode === "holistic_time" || inputMode === "holistic_dual" || isCosmosMode
        ? "Analyse auswerten"
        : "Berechnen & auswerten";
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
  ensureAiTriggerGate(mod);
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
    invalidateModuleData();
    calculateAndRender();
  });
});

loadMundaneStates();
if (window.PortalOracles) {
  window.PortalOracles.initIChingControls?.(() => calculateAndRender());
  window.PortalOracles.initTarotLenormandControls?.(() => calculateAndRender());
  window.PortalOracles.initGeomancyControls?.(() => calculateAndRender());
  window.PortalOracles.initOghamRunesControls?.(() => calculateAndRender());
  window.PortalOracles.initIlmAlHurufControls?.();
}
// Westliches Horoskop: Inspector-Reiter, Aspekt-Filter, Lesehilfe-Sprung & Einklapp-Formular verdrahten
(function initWesternCockpitControls() {
  document.querySelectorAll("#western-inspector .inspector-tab[data-inspector-tab]").forEach((btn) => {
    btn.addEventListener("click", () => switchWesternInspectorTab(btn.dataset.inspectorTab));
  });
  document.querySelectorAll("#western-aspect-filters [data-asp-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeWesternAspectFilter = btn.dataset.aspFilter || "all";
      renderWesternFilteredAspects();
    });
  });
  document.getElementById("western-guide-jump-btn")?.addEventListener("click", () => {
    switchWesternInspectorTab("guide");
    document.getElementById("western-inspector")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });
  document.getElementById("form-expand-btn")?.addEventListener("click", () => {
    isFormManualExpanded = true;
    updateFormCollapseState();
  });
  document.getElementById("form-collapse-btn")?.addEventListener("click", () => {
    isFormManualExpanded = false;
    updateFormCollapseState();
  });

  // Generische Reiter-Steuerung für alle .workbench-inspector-Container
  document.querySelectorAll(".workbench-inspector").forEach((inspector) => {
    const tabs = inspector.querySelectorAll(".inspector-tab[data-wb-tab]");
    const panes = inspector.querySelectorAll(".inspector-pane[data-wb-pane]");
    tabs.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.wbTab;
        tabs.forEach((t) => {
          const isAct = t.dataset.wbTab === target;
          t.classList.toggle("active", isAct);
          t.setAttribute("aria-selected", String(isAct));
        });
        panes.forEach((p) => {
          const isAct = p.dataset.wbPane === target;
          p.classList.toggle("hidden", !isAct);
          p.classList.toggle("active", isAct);
        });
      });
    });
  });

  // Generischer Höhenabgleich für alle 2-Spalten-Cockpits über alle 6 Fach-Säulen
  if (typeof ResizeObserver === "function") {
    const ro = new ResizeObserver(() => syncAllVisibleCockpits());
    document
      .querySelectorAll(".western-cockpit, .workbench-cockpit, .tibetan-split-grid, .profi-biwheel-layout")
      .forEach((grid) => {
        if (grid.children[0]) ro.observe(grid.children[0]);
      });
  }
  syncAllVisibleCockpits();
})();

// Profi-Standardwerte & Hilfs-Buttons (Transite "Jetzt", Progressionen Jahr, Demo-Person B)
(function initProfiControls() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const nowDate = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  const nowTime = `${pad(now.getHours())}:${pad(now.getMinutes())}`;

  const trDate = document.getElementById("tr-target-date");
  const trTime = document.getElementById("tr-target-time");
  if (trDate && !trDate.value) trDate.value = nowDate;
  if (trTime && !trTime.value) trTime.value = nowTime;
  document.getElementById("tr-now-btn")?.addEventListener("click", () => {
    const d = new Date();
    if (trDate) trDate.value = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    if (trTime) trTime.value = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
    invalidateModuleData("transits");
  });

  const prDate = document.getElementById("pr-target-date");
  const prYear = document.getElementById("pr-return-year");
  if (prDate && !prDate.value) prDate.value = nowDate;
  if (prYear && !prYear.value) prYear.value = String(now.getFullYear());
  const nuYear = document.getElementById("nu-target-year");
  const cdYear = document.getElementById("cd-target-year");
  if (nuYear && !nuYear.value) nuYear.value = String(now.getFullYear());
  if (cdYear && !cdYear.value) cdYear.value = String(now.getFullYear());

  const elStart = document.getElementById("el-start-date");
  if (elStart && !elStart.value) elStart.value = nowDate;
  document.getElementById("el-use-natal")?.addEventListener("change", () => {
    updateFormModeUI();
    invalidateModuleData("electional");
  });

  document.getElementById("syn-demo-btn")?.addEventListener("click", () => {
    document.getElementById("syn-b-name").value = "Clara";
    document.getElementById("syn-b-day").value = "14";
    document.getElementById("syn-b-month").value = "9";
    document.getElementById("syn-b-year").value = "1992";
    document.getElementById("syn-b-hour").value = "16";
    document.getElementById("syn-b-minute").value = "40";
    document.getElementById("syn-b-location").value = "Wien, Österreich";
    document.getElementById("syn-b-lat").value = "48.2082";
    document.getElementById("syn-b-lon").value = "16.3738";
    document.getElementById("syn-b-tz").value = "Europe/Vienna";
    invalidateModuleData("synastry");
  });

  function setupMiniGeocoder(inputId, resultsId, latId, lonId, tzId, clearId) {
    const inp = document.getElementById(inputId);
    const list = document.getElementById(resultsId);
    const latEl = document.getElementById(latId);
    const lonEl = document.getElementById(lonId);
    const tzEl = tzId ? document.getElementById(tzId) : null;
    const clearBtn = clearId ? document.getElementById(clearId) : null;
    if (!inp || !list) return;
    let timer = null;

    const updateClear = () => {
      if (clearBtn) clearBtn.classList.toggle("hidden", !inp.value.trim());
    };
    clearBtn?.addEventListener("click", () => {
      inp.value = "";
      if (latEl) latEl.value = "";
      if (lonEl) lonEl.value = "";
      if (tzEl) tzEl.value = "";
      list.classList.add("hidden");
      updateClear();
    });

    inp.addEventListener("input", () => {
      if (latEl) latEl.value = "";
      if (lonEl) lonEl.value = "";
      if (tzEl) tzEl.value = "";
      updateClear();
      clearTimeout(timer);
      const q = inp.value.trim();
      if (q.length < 2) {
        list.classList.add("hidden");
        return;
      }
      timer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/geocode?q=${encodeURIComponent(q)}`);
          if (!res.ok) return;
          const data = await res.json();
          const items = data.results || [];
          if (!items.length) {
            list.classList.add("hidden");
            return;
          }
          list.innerHTML = items
            .map(
              (r, i) =>
                `<li class="search-item" data-idx="${i}"><strong>${escapeHtml(r.label)}</strong><small>${Number(r.latitude).toFixed(2)}°, ${Number(r.longitude).toFixed(2)}°</small></li>`
            )
            .join("");
          list.classList.remove("hidden");
          list.querySelectorAll(".search-item").forEach((li) => {
            li.addEventListener("click", () => {
              const r = items[Number(li.dataset.idx)];
              inp.value = r.label;
              if (latEl) latEl.value = r.latitude;
              if (lonEl) lonEl.value = r.longitude;
              if (tzEl) tzEl.value = r.timezone || "UTC";
              list.classList.add("hidden");
              updateClear();
            });
          });
        } catch {
          list.classList.add("hidden");
        }
      }, 280);
    });

    document.addEventListener("click", (ev) => {
      if (!inp.contains(ev.target) && !list.contains(ev.target)) {
        list.classList.add("hidden");
      }
    });
  }

  setupMiniGeocoder("syn-b-location", "syn-b-results", "syn-b-lat", "syn-b-lon", "syn-b-tz", null);
  setupMiniGeocoder("acg-reloc-search", "acg-reloc-results", "acg-reloc-lat", "acg-reloc-lon", null, "acg-reloc-clear");
  setupMiniGeocoder("pr-reloc-search", "pr-reloc-results", "pr-reloc-lat", "pr-reloc-lon", null, "pr-reloc-clear");

  // Sub-Tabs für Progressionen & Synastrie
  document.querySelectorAll("#pr-subtabs .profi-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.prTab;
      document.querySelectorAll("#pr-subtabs .profi-tab").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".pr-tab-pane").forEach((p) => p.classList.toggle("hidden", p.id !== `pr-tab-${target}`));
    });
  });
  document.querySelectorAll("#syn-subtabs .profi-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.synTab;
      document.querySelectorAll("#syn-subtabs .profi-tab").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".syn-tab-pane").forEach((p) => p.classList.toggle("hidden", p.id !== `syn-tab-${target}`));
    });
  });
  document.querySelectorAll("#dh-subtabs .profi-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.dhTab;
      document.querySelectorAll("#dh-subtabs .profi-tab").forEach((b) => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".dh-tab-pane").forEach((p) => p.classList.toggle("hidden", p.id !== `dh-tab-${target}`));
    });
  });
})();

window.PortalHolistic?.initHolisticControls?.();
window.PortalCosmosBio?.initCosmosBioControls?.({
  onSubmitModule: (mod) => {
    if (activeModule === mod) calculateAndRender();
  },
  onJumpModule: (mod) => {
    switchModule(mod);
  },
});

["tcm-use-bazi", "chk-use-radix", "arc-use-radix", "sw-use-radix", "bm-use-radix-house", "cc-use-birth"].forEach((id) => {
  document.getElementById(id)?.addEventListener("change", updateFormModeUI);
});

// Stufe 0: Globales Berater-Haussystem & Zoom-Präsentationsmodus
(function initPractitionerControls() {
  try {
    const saved = JSON.parse(localStorage.getItem(PRACTITIONER_STORAGE_KEY) || "{}");
    if (saved.houseSystem) setActiveHouseSystem(saved.houseSystem, false);
    setActivePerspective(saved.perspective || "counselor", false);
    setActiveCounselorDepth(saved.counselorDepth || "practitioner", false);
  } catch {
    setActivePerspective("counselor", false);
    setActiveCounselorDepth("practitioner", false);
  }

  const sessionDateInput = document.getElementById("western-session-date");
  if (sessionDateInput && !sessionDateInput.value) {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    sessionDateInput.value = `${y}-${m}-${d}`;
  }

  syncAllAiTriggerGates();

  document.getElementById("western-depth-select")?.addEventListener("change", (e) => {
    setActiveCounselorDepth(e.target.value, true);
    syncAllAiTriggerGates();
    if (moduleDataCache.western && interpretationReady.western && getActivePerspective() === "counselor") {
      fetchInterpretation("western", moduleDataCache.western);
    }
  });
  document.getElementById("western-include-transits")?.addEventListener("change", () => {
    const dtInp = document.getElementById("western-session-date");
    if (dtInp) dtInp.disabled = !getWesternIncludeTransits();
    updateAiTriggerGateContext("western");
    if (moduleDataCache.western && interpretationReady.western) {
      fetchInterpretation("western", moduleDataCache.western);
    }
  });
  sessionDateInput?.addEventListener("change", () => {
    updateAiTriggerGateContext("western");
    if (moduleDataCache.western && interpretationReady.western && getWesternIncludeTransits()) {
      fetchInterpretation("western", moduleDataCache.western);
    }
  });

  const pracSel = document.getElementById("practitioner-house-select");
  pracSel?.addEventListener("change", () => {
    setActiveHouseSystem(pracSel.value, true);
    invalidateModuleData();
  });

  ["practitioner-perspective-select", "western-perspective-select"].forEach((id) => {
    const sel = document.getElementById(id);
    sel?.addEventListener("change", () => {
      setActivePerspective(sel.value, true);
      syncAllAiTriggerGates();
      const cached = moduleDataCache[activeModule];
      if (cached && interpretationReady[activeModule]) {
        fetchInterpretation(activeModule, cached);
      }
    });
  });

  ["practitioner-session-focus", "western-session-focus"].forEach((id) => {
    const inpEl = document.getElementById(id);
    inpEl?.addEventListener("input", () => {
      setActiveSessionFocus(inpEl.value);
      syncAllAiTriggerGates();
    });
    inpEl?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        const cached = moduleDataCache[activeModule];
        if (cached) fetchInterpretation(activeModule, cached);
      }
    });
  });
  document.querySelectorAll('input[name="house_system"], input[name="tr_house_system"]').forEach((r) => {
    r.addEventListener("change", () => {
      if (r.checked) setActiveHouseSystem(r.value, true);
    });
  });

  const toggleBtn = document.getElementById("presentation-toggle-btn");
  const exitBtn = document.getElementById("presentation-exit-btn");
  function setPresentationMode(active) {
    document.body.classList.toggle("presentation-mode", active);
    if (exitBtn) exitBtn.classList.toggle("hidden", !active);
    if (toggleBtn) toggleBtn.textContent = active ? "Zoom-Ansicht aktiv" : "Zoom-Ansicht";
  }
  toggleBtn?.addEventListener("click", () => setPresentationMode(!document.body.classList.contains("presentation-mode")));
  exitBtn?.addEventListener("click", () => setPresentationMode(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && document.body.classList.contains("presentation-mode")) {
      setPresentationMode(false);
    }
  });
})();

document.getElementById("birth-time-unknown")?.addEventListener("change", () => {
  updateFormModeUI();
  invalidateModuleData();
});

// Sicherstellen, dass kein veralteter Focus-Mode aus früherem localStorage stehen bleibt
savePractitionerSettings({ focusMode: false });

async function calculateModulesForDossier(modIds) {
  const savedActive = activeModule;
  for (const mod of modIds) {
    if (!moduleDataCache[mod]) {
      activeModule = mod;
      await calculateAndRender();
    }
  }
  activeModule = savedActive;
  updateViewVisibility();
}

window.PortalClientDesk?.initClientDesk?.({
  setHouseSystem: (code) => setActiveHouseSystem(code, true),
  onLoadClient: () => {
    invalidateModuleData();
    calculateAndRender();
  },
});

async function reinterpretModulesWithPerspective(modIds, perspective) {
  for (const mod of modIds) {
    if (moduleDataCache[mod]) {
      await fetchInterpretation(mod, moduleDataCache[mod], { perspective });
    }
  }
}

function getActiveBirthContextForDossier() {
  const day = document.getElementById("day-input")?.value || "";
  const month = document.getElementById("month-input")?.value || "";
  const year = document.getElementById("year-input")?.value || "";
  const unknownTime = Boolean(document.getElementById("birth-time-unknown")?.checked);
  const hour = document.getElementById("hour-input")?.value || "12";
  const min = document.getElementById("minute-input")?.value || "00";
  const loc = document.getElementById("location-search")?.value.trim() || "";
  const clientName = document.getElementById("name-input")?.value.trim() || "";
  const birthLine =
    day && month && year
      ? `${String(day).padStart(2, "0")}.${String(month).padStart(2, "0")}.${year} · ${
          unknownTime
            ? "Geburtszeit unbekannt (12:00-Referenz)"
            : `${String(hour).padStart(2, "0")}:${String(min).padStart(2, "0")} Uhr`
        }${loc ? ` · ${loc}` : ""}`
      : "Aktuelles Beratungs-Datum";
  return {
    clientName: clientName || "Klient:in",
    birthLine,
    hasDate: Boolean(day && month && year),
    sessionFocus: getActiveSessionFocus(),
    perspective: getActivePerspective(),
  };
}

window.PortalDossierStudio?.initDossierStudio?.({
  getCache: () => moduleDataCache,
  getInterpretationCache: () => interpretationCache,
  getAllModules: () => MODULES,
  getActiveBirthContext: getActiveBirthContextForDossier,
  renderMarkdownSafe,
  calculateModulesForDossier,
  reinterpretModulesWithPerspective,
});

window.HimmelsarchivApp = {
  getModules: () => MODULES,
  getCategories: () => CATEGORIES,
  getActiveWorkspace: () => activeWorkspace,
  getActiveModuleMeta: () => MODULE_MAP[activeModule] || null,
  getCache: () => moduleDataCache,
  getCalculatedCount: () => Object.values(moduleDataCache).filter(Boolean).length,
  getActiveHouseSystem: () => getActiveHouseSystem(),
  setFocusMode: (active) => setFocusMode(active),
  switchWorkspace: (wsId) => switchWorkspace(wsId),
  switchModule: (modId) => switchModule(modId),
  recalculateActive: () => calculateAndRender(),
  applyPreset: (presetKey) => {
    const raw = ARCHIVE_PRESETS[presetKey];
    const preset = typeof raw === "function" ? raw() : raw;
    if (!preset) return null;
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
    invalidateModuleData();
    return calculateAndRender();
  },
};

renderNavigation();
updateFormModeUI();
