# Astrologie-Portal · Präzisions-Horoskop (Swiss Ephemeris, NASA JPL & NEAR AI)

Astronomisch exakte Horoskopberechnung auf Basis echter Primärquellen (**Swiss Ephemeris / NASA JPL DE431 & DE441**, **IANA-Zeitzonen** via `zoneinfo`/`tzdata`, **OpenStreetMap Nominatim** + `timezonefinder`) kombiniert mit einer verständlichen psychologischen Gesamtauswertung über **NEAR AI Cloud** (`openai/gpt-4.1-mini`) und interaktivem **SVG-Radix**.

## Funktionen
- **Exakte Ephemeriden**: 14 Himmelskörper & Punkte (Sonne bis Pluto, Wahrer Mondknoten, Wahre/oskulierende Lilith, Chiron, Pholus) mit `FLG_SWIEPH | FLG_SPEED`.
- **Häuser & Regeln**: Placidus & Koch, Hauptachsen (`AC`, `MC`, `DC`, `IC`) sowie automatische **Letztes-Sechstel-Regel (nach Roscher/Hamann)**.
- **NASA-JPL-Horizons-Prüfung**: Automatisierter Live-Abgleich in `tests/test_nasa_verification.py` (Abweichung `< 0.01°`, gemessen `<= 0.000035°`) plus direkter Prüf-Link im Expertenbereich der UI.
- **Psychologische Auswertung**: Echtzeit-Basisanalyse („Deine 3 Hauptsäulen“, Elemente-Balance) + ausführliche 5-teilige KI-Synthese über `POST /api/interpret` (mit lokalem Fallback ohne API-Key).

---

## Deployment auf Vercel

1. Repository auf [Vercel](https://vercel.com/new) importieren (`eschehoodai/Astrologie-Portal-Bloodwyn`).
2. In den **Project Settings → Environment Variables** folgende Variablen anlegen:
   - `NEAR_AI_API_KEY`: Dein NEAR-AI-API-Key
   - `NEAR_AI_BASE_URL`: `https://cloud-api.near.ai/v1`
   - `NEAR_AI_MODEL`: `openai/gpt-4.1-mini`
3. Auf **Deploy** klicken. Vercel nutzt Python `3.12` (`.python-version`), `requirements.txt`, `vercel.json` und `api/index.py`.

---

## Lokale Entwicklung & Tests

```powershell
# Virtuelle Umgebung (Python 3.11 unter Windows für vorkompiliertes pyswisseph-Wheel)
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt

# Ephemeriden herunterladen & prüfen
.\.venv\Scripts\python.exe src\ephemeris_setup.py

# Automatisierte Tests (inkl. NASA JPL Horizons Abgleich)
.\.venv\Scripts\python.exe -m pytest -v

# Web-App lokal starten
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```
