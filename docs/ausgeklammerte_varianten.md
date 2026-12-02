# Ausgeklammerte Varianten (Referenz für spätere Entscheidungen)

Diese Liste dokumentiert bewusst **vorerst ausgeklammerte** Traditionen, die eng mit bereits vorhandenen Modulen im Portal verwandt sind. Der Fokus des Portals liegt auf **eigenständigen Kulturräumen und mathematisch neuen Systemen**. Falls später regionale Vertiefungen gewünscht sind, dient diese Übersicht als Nachschlagewerk.

| Tradition / Variante | Kulturraum | Überschneidung mit bestehendem Modul | Wesentlicher Unterschied (falls später gewünscht) |
| :--- | :--- | :--- | :--- |
| **Mongolisch (*Zurkhai* / Зурхай)** | Mongolei | **Tibetisch** (`src/tibetan.py`) & **Chinesisch** (`src/chinese_astro.py`) | Eigene mongolische Monats-/Tiernamen, *Menge* statt *Mewa* und schamanisch-tengristische Alltagsregeln (*Haarschnitt- & Reisetage*). |
| **Japanisch (*Sukuyōdō* / 宿曜道)** | Japan | **Vedisch / Jyotish** (`src/vedic.py` – 27 *Nakshatras*) | Nutzt die 27 Mondstationen (*Shuku*) speziell für ein 6-Klassen-Beziehungs-/Kompatibilitätsnetz (*Eishin, Ankai* usw.) statt *Dashas*. |
| **Hawaiianisch (*Kaulana Mahina*)** | Polynesien / Hawaii | **Māori *Maramataka*** (`src/maori.py` – 30 Mondnächte) | Eigene hawaiianische Mondnachtnamen in drei 10-Tage-Phasen (*ʻAnahulu*: *Hoʻonui, Poepoe, Emi*) und Fischerei-/Pflanzregeln. |
| **Vietnamesisch (*Tử Vi* & 12 Tiere)** | Vietnam | **Zi Wei Dou Shu** (`src/ziwei.py`) & **Chinesisch** (`src/chinese_astro.py`) | Katze statt Hase (*Mão*) und Wasserbüffel statt Ochse (*Sửu*), plus vietnamesische Begriffe und lokale Schul-Varianten. |
| **Zapotekisch (*Piye*)** | Mesoamerika / Oaxaca | **Maya (*Tzolk'in*)** (`src/maya.py`) & **Aztekisch (*Tonalpohualli*)** (`src/aztec.py`) | Ebenfalls 260-Tage-Ritualkalender (13 × 20), aber in 4 Abschnitte à 65 Tage (*Cocijo*) gegliedert. |
| **Zentralasiatisch / Alttürkisch (12 Tiere)** | Zentralasien | **Chinesisch** (`src/chinese_astro.py`) | 12-Jahres-Steppentierkreis (*On İki Hayvanlı Türk Takvimi*, z. B. Leopard/Bars statt Tiger, Fisch/Drache). |
| **Sri-Lankisch (*Porondam / Kendra*)** | Sri Lanka | **Vedisch / Jyotish** (`src/vedic.py`) | Siderisches Jyotish-Fundament, jedoch mit eigenem 20-Punkte-Partnerschaftsabgleich (*Porondam*). |
| **Koreanisch (*Saju*)** | Korea | **BaZi – 4 Säulen** (`src/bazi.py`) | Mathematisch identisch zu BaZi; Korea ist über das eigenständige *Tojeong Bigyeol* (`src/korean_tojeong.py`) bereits eigenständig vertreten. |

---

## Merkregel für zukünftige Ausbaustufen
- **Kultur-Varianten oben:** Nur dann nachziehen, wenn gezielt regionale Spezial-Features (z. B. *Sukuyōdō*-Beziehungsmatrix oder *Porondam*-Partnervergleich) gewünscht werden.
- **Echte neue Funktions-Kategorien (jenseits der Weltkulturen):**
  - *Profi-Prognose:* Transite, Synastrie/Komposit, Progressionen & Solar Return, Astrokartographie
  - *Moderne Systeme:* Gene Keys, Destiny Matrix (22 Arkana), Numerologie, Biorhythmus
  - *Orakel & Alltag:* I Ging, Tarot, Mondkalender
