"""KI- und Regel-Interpreter für Säule 5 (Weltraumwetter, Biodynamischer Mond, Biorhythmus/Chrono, Berater-Kompass)."""

from __future__ import annotations

from typing import Any

from src.interpreter import _call_near_ai


def generate_space_weather_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    sw = data.get("space_weather", data)
    rep = sw.get("report", {})
    wind = sw.get("solar_wind", {})
    peak = sw.get("xrays", {}).get("peak_24h", {})
    astro = sw.get("astro_resonance", {})
    hits = astro.get("radix_hits", [])
    hits_text = ", ".join(f"{h['transit']} {h['aspect']} {h['natal']} ({h['orb']}°)" for h in hits[:4]) or "Keine engen Radix-Treffer (oder ohne Geburtsdaten)."

    fallback = (
        f"### 1. Kosmisches Klima: {rep.get('level', 'Ruhig')} ({rep.get('sensitivity_score', 20)}/100)\n"
        f"**Geomagnetik:** Kp {sw.get('kp_current', '—')} ({sw.get('g_scale', 'G0')}) · **24h Flare-Peak:** {peak.get('label', '—')} · "
        f"**Sonnenwind:** {wind.get('speed_kms', '—')} km/s (IMF Bz {wind.get('bz_gsm_nt', '—')} nT).\n"
        f"{rep.get('summary', '')}\n\n"
        f"### 2. Einordnung für sensible Menschen & Alltag\n"
        f"{rep.get('self_care', '')}\n"
        f"**Polarlicht-Reichweite:** ab ca. {sw.get('aurora', {}).get('min_latitude_deg', 62)}° Breite ({sw.get('aurora', {}).get('dach_visibility', '')}).\n\n"
        f"### 3. Berater-Praxis & Astro-Resonanz\n"
        f"- **Gesprächstempo:** {rep.get('counselor_note', '')}\n"
        f"- **Ekliptik heute:** Sonne {astro.get('sun_position', '—')} · Mond {astro.get('moon_position', '—')}\n"
        f"- **Radix-Resonanz:** {hits_text}"
    )

    prompt = (
        "Erstelle einen ruhigen, reflektierten 'Kosmischen Wetterbericht' auf Deutsch für einen Astrologieberater und seine Klienten "
        "(ohne Panikmache, physikalische Messwerte klar von symbolischer Deutung trennend).\n\n"
        f"Kp-Index: {sw.get('kp_current')} ({sw.get('g_scale')}) | Röntgen-Peak 24h: {peak.get('label')} | "
        f"Sonnenwind: {wind.get('speed_kms')} km/s, Bz: {wind.get('bz_gsm_nt')} nT\n"
        f"Sensibilitäts-Level: {rep.get('level')} ({rep.get('sensitivity_score')}/100)\n"
        f"Sonne: {astro.get('sun_position')} | Mond: {astro.get('moon_position')} | Radix-Treffer: {hits_text}\n\n"
        "Gliedere in 3 ### Abschnitte: 1. Aktuelle kosmische Wetterlage, 2. Körper- & Nerven-Achtsamkeit, 3. Impuls für die Beratungspraxis."
    )
    return _call_near_ai(
        system_prompt="Du bist ein wissenschaftlich geerdeter Astrologie- und Naturzyklus-Berater. Keine Angstsprache, keine Heilversprechen.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_biodynamic_moon_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    bm = data.get("biodynamic_moon", data)
    td = bm.get("today", {})
    haz = td.get("hazards", {})
    phase = td.get("phase", {})
    nh = bm.get("client_natal_house")
    warn_str = "; ".join(w["title"] for w in haz.get("warnings", [])) or "Keine Störfenster aktiv."
    nh_str = f"Persönliches Mond-Transithaus: {nh['natal_house']}. Haus ({nh['house_topic']})." if nh else "Kein persönliches Natal-Haus aktiviert."

    fallback = (
        f"### 1. Biodynamischer Tagesimpuls: {td.get('impulse_label', '—')} ({td.get('constellation', '—')})\n"
        f"**Tagesrhythmus:** {td.get('day_rhythm_text', '')}\n"
        f"**Licht- & Bahnzyklus:** {phase.get('phase_name', '—')} ({phase.get('illumination_pct', '—')}%) · "
        f"{haz.get('vertical_cycle', {}).get('label', '—')} · Distanz {haz.get('distance_km', '—')} km.\n\n"
        f"### 2. Praxis-Fokus (Garten, Haushalt & Alltag)\n"
        f"- **Garten:** {td.get('practice', {}).get('garden', '')}\n"
        f"- **Haushalt:** {td.get('practice', {}).get('household', '')}\n"
        f"- **Hinweise:** {warn_str}\n\n"
        f"### 3. Beratung & Persönliches Mondhaus\n"
        f"{td.get('practice', {}).get('consulting', '')}\n"
        f"{nh_str}"
    )

    prompt = (
        "Deute diesen biodynamischen Mondtag nach Maria Thun auf Deutsch (praxisnah für Garten, Haushalt, Achtsamkeit & Beratung).\n\n"
        f"System: {bm.get('system_label')} | Datum: {bm.get('target_date')}\n"
        f"Tagesrhythmus: {td.get('day_rhythm_text')}\n"
        f"Phase: {phase.get('phase_name')} ({phase.get('illumination_pct')}%) | Bahn: {haz.get('vertical_cycle', {}).get('label')}\n"
        f"Störfenster/Besonderheiten: {warn_str}\n{nh_str}\n\n"
        "Gliedere in 3 ### Abschnitte: 1. Qualität des Tagesimpulses, 2. Praktische Umsetzung in Garten & Alltag, 3. Thema für Reflexion & Beratung."
    )
    return _call_near_ai(
        system_prompt="Du deutest Maria Thuns biodynamischen Mondkalender fundiert, alltagstauglich und ohne medizinische Versprechen auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_biorhythm_chrono_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    bc = data.get("biorhythm_chrono", data)
    cycles = bc.get("today_cycles", [])[:4]
    c_str = ", ".join(f"{c['name']}: {c['value_pct']:+.0f}% ({c['phase_label']})" for c in cycles)
    chrono = bc.get("chronobiology", {})
    prof = chrono.get("profile", {})
    crit = bc.get("critical_today", [])
    crit_str = ", ".join(c["name"] for c in crit) if crit else "Keine"
    partner = bc.get("partner_compatibility")
    partner_str = (
        f"Partner-Resonanz: {partner['overall_harmony_pct']}% ({partner['rating']})."
        if partner
        else "Kein Partner-Abgleich gewählt."
    )

    fallback = (
        f"### 1. Chronobiologie-Profil: Typ {prof.get('name', 'Bär')} ({prof.get('subtitle', '')})\n"
        f"**Optimales Beratungs- & Gesprächsfenster:** {prof.get('peak_consulting', '')} · **Fokus-Peak:** {prof.get('peak_focus', '')} · "
        f"**Schlaf-Fenster:** {prof.get('sleep_window', '')}.\n"
        f"{prof.get('consulting_tips', '')}\n\n"
        f"### 2. Biorhythmus-Tagesbild ({bc.get('target_date')}, Lebenstag {bc.get('days_lived')})\n"
        f"- **Zyklen:** {c_str}\n"
        f"- **Kritische Übergänge heute:** {crit_str}\n\n"
        f"### 3. Partnerschaft & Empfehlung\n"
        f"{partner_str}\n"
        f"> *{bc.get('scientific_note', '')}*"
    )

    prompt = (
        "Deute dieses kombinierte Biorhythmus- und Chronobiologie-Profil auf Deutsch für eine Beratungspraxis.\n"
        "Trenne sauber zwischen evidenzbasierter Chronobiologie (Chronotyp, Leistungsfenster) und klassischem Biorhythmus als Reflexionsmodell.\n\n"
        f"Chronotyp: {prof.get('name')} ({prof.get('subtitle')}), Fokus: {prof.get('peak_focus')}, Beratung: {prof.get('peak_consulting')}\n"
        f"Biorhythmus heute: {c_str} | Kritische Tage heute: {crit_str} | {partner_str}\n\n"
        "Gliedere in 3 ### Abschnitte: 1. Chronobiologische Tagesarchitektur, 2. Aktuelle Biorhythmus-Impulse, 3. Konkrete Empfehlung für Alltag & Gespräch."
    )
    return _call_near_ai(
        system_prompt="Du bist Chronobiologie- und Rhythmus-Fachassistent für Berater:innen. Klare Unterscheidung von Evidenz und symbolischer Reflexion auf sachlicher Meta-Ebene, Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_cosmic_compass_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    cc = data.get("cosmic_compass", data)
    layers = cc.get("layers", {})
    win = cc.get("optimal_consulting_window", {})
    q = cc.get("client_question", "").strip()
    q_line = f"**Beratungsanliegen:** „{q}“\n\n" if q else ""

    bio_text = (
        f"Biorhythmus-Gesamtlage {layers.get('bio', {}).get('overall_pct')}%"
        if not cc.get("exclude_biorhythm_in_handout") and layers.get("bio", {}).get("overall_pct") is not None
        else f"Chronotyp {win.get('chronotype_name', 'Bär')} (Fokus auf Chronobiologie)"
    )

    fallback = (
        f"### 1. Berater-Synthese: {cc.get('overall_score', 75)}/100 ({cc.get('regime', '')})\n"
        f"{q_line}"
        f"- **Kosmos:** {layers.get('cosmos', {}).get('level', '—')} (Kp {layers.get('cosmos', {}).get('kp_current', '—')})\n"
        f"- **Mond:** {layers.get('moon', {}).get('impulse', '—')} · {layers.get('moon', {}).get('phase', '—')}\n"
        f"- **Bio & Takt:** {bio_text}\n\n"
        f"### 2. Gesprächsführung & Zeitfenster heute\n"
        f"- **Bestes Sitzungsfenster:** {win.get('time_window', '—')} ({win.get('chronotype_name', '')})\n"
        f"- **Sitzungstempo:** {win.get('session_pace', '')}\n"
        f"- **Themen-Impuls:** {win.get('moon_guidance', '')}\n\n"
        f"### 3. Drei Reflexionsfragen für die Sitzung\n"
        + "\n".join(f"{i+1}. {item}" for i, item in enumerate(cc.get("reflection_questions", [])))
    )

    prompt = (
        "Erstelle ein kompaktes, ruhiges Berater-Briefing auf Deutsch aus dem Kosmisch-Biologischen Berater-Kompass.\n\n"
        f"Gesamt-Resonanz: {cc.get('overall_score')}/100 ({cc.get('regime')})\n"
        f"Klienten-Frage/Anliegen: {q or 'Allgemeine Standortbestimmung'}\n"
        f"Kosmos: Kp {layers.get('cosmos', {}).get('kp_current')} ({layers.get('cosmos', {}).get('level')})\n"
        f"Mond: {layers.get('moon', {}).get('impulse')}, {layers.get('moon', {}).get('phase')}\n"
        f"Bio/Chrono: {bio_text}, Beratungsfenster: {win.get('time_window')}\n"
        f"Biorhythmus im Handout ausgeblendet: {cc.get('exclude_biorhythm_in_handout')}\n\n"
        "Gliedere in 3 ### Abschnitte: 1. Tagesqualität im Überblick, 2. Empfehlung für die Gesprächsführung, 3. Konkreter Impuls zur Fokusfrage."
    )
    return _call_near_ai(
        system_prompt="Du unterstützt erfahrene Astrologieberater mit einem seriösen, geerdeten Sitzungs-Briefing auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


COSMOS_BIO_INTERPRET_DISPATCH: dict[str, Any] = {
    "space_weather": generate_space_weather_interpretation,
    "biodynamic_moon": generate_biodynamic_moon_interpretation,
    "biorhythm_chrono": generate_biorhythm_chrono_interpretation,
    "cosmic_compass": generate_cosmic_compass_interpretation,
}
