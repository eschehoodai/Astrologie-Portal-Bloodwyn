# Astrologie- & Metaphysik-Portal (Swiss Ephemeris, NASA JPL, Human Design, BaZi, Feng Shui & NEAR AI)

Vollständiges Full-Stack-Portal auf Basis echter astronomischer & mathematischer Primärquellen (**Swiss Ephemeris / NASA JPL DE431 & DE441**, **IANA-Zeitzonen** via `zoneinfo`/`tzdata`, **OpenStreetMap Nominatim**, **`lunar-python`**) mit persönlicher KI-Auswertung über **NEAR AI Cloud** (`openai/gpt-4.1-mini`).

## Enthaltene Module
1. **☉ Westliches Horoskop**: 14 Gestirne (`FLG_SWIEPH | FLG_SPEED`), Placidus/Koch, 1/6-Hausregel nach Roscher/Hamann, interaktives SVG-Radix & automatischer NASA-JPL-Horizons-Abgleich (`Δ <= 0.000035°`).
2. **🧬 Human Design**: Persönlichkeit (`JD_UT`) + Design (exakter **88°-Sonnenbogen** per Bisektion), 64-Tore-Rave-Mandala ab `302.0°` (`Tor 41.1`), 36 Kanäle, 9 Zentren, Typ, Strategie, Autorität, Profil, Inkarnationskreuz & interaktives **SVG-BodyGraph**.
3. **📜 BaZi (Vier Säulen des Schicksals)**: Wahre Sonnenzeit (`swe.time_equ` + Längengrad), globale Jie-Sonnenterme (`Li Chun` `315°`), 4 Säulen, Tagesmeister, 5-Elemente-Verteilung & 10-Jahres-Glückszyklen (*Da Yun*).
4. **🏮 Feng Shui (Ba Zhai & Fliegende Sterne)**: Persönliche Kua-Zahl (*Ming Gua*) & 8 Kompassrichtungen (*Ba Zhai*) kombiniert mit der **3×3 Xuan-Kong-Lo-Shu-Matrix** (San-Yuan-Perioden, 24 Berge, Berg-, Wasser- & Jahresstern).

---

## Deployment auf Vercel

1. Repository auf [Vercel](https://vercel.com/new) importieren (`eschehoodai/Astrologie-Portal-Bloodwyn`).
2. In den **Project Settings → Environment Variables** anlegen:
   - `NEAR_AI_API_KEY`: Dein NEAR-AI-API-Key
   - `NEAR_AI_BASE_URL`: `https://cloud-api.near.ai/v1`
   - `NEAR_AI_MODEL`: `openai/gpt-4.1-mini`
3. Deployen (Vercel nutzt Python `3.12` via `.python-version`, `requirements.txt`, `vercel.json` und `api/index.py`).

---

## Lokale Entwicklung & Tests

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
.\.venv\Scripts\python.exe src\ephemeris_setup.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```
