"""KI- und Regel-Interpreter für Säule 4 (Körper, Raum, Konstitution & Psyche)."""

from __future__ import annotations

from typing import Any

from src.interpreter import _call_near_ai


def generate_vastu_interpretation(v_data: dict[str, Any]) -> dict[str, Any]:
    va = v_data.get("vastu", v_data)
    confs = va.get("conflicts", [])
    conf_lines = "\n".join(
        f"- **{c['zone_label']} ({c['room']}):** {c['issue']} *Ausgleich:* {c['remedy']}"
        for c in confs[:4]
    ) or "- Keine gravierenden Element-Konflikte im Grundriss erkannt."
    str_lines = ", ".join(va.get("strengths", [])[:4]) or "Ruhige Grundstruktur."

    fallback = (
        f"### 1. Gesamt-Harmonie: {va['harmony_score']}/100 ({va['rating']})\n"
        f"**Eingangs-Sektor:** {va['entrance_zone']} ({va['entrance_deg']}°) · **Stärken:** {str_lines}\n\n"
        f"### 2. Zonen-Audit & Ausgleichs-Impulse\n{conf_lines}\n\n"
        f"### 3. Nächster praktischer Schritt\n"
        f"Beginne im **Nordosten** (Klarheit & Licht) und **Brahmasthan** (Zentrum frei halten), da kleine Veränderungen dort den größten Effekt im gesamten Raum entfalten."
    )
    prompt = (
        f"Erstelle ein system-erklärendes Berater-Briefing zu dieser Vastu-Shastra-Raumanalyse auf Deutsch (sachliche Meta-Ebene, konkret, praxistauglich).\n\n"
        f"Harmonie-Score: {va['harmony_score']}/100 ({va['rating']}) | Eingang: {va['entrance_zone']} ({va['entrance_deg']}°)\n"
        f"Stärken: {str_lines}\n"
        f"Konflikte & Remedies:\n{conf_lines}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Energiefluss des Grundrisses, 2. Wichtigste Harmonisierungs-Hebel ohne Umbau, 3. Priorität für die nächsten Tage."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Vastu-Shastra-Berater und gibst praktische, wohnfreundliche Empfehlungen ohne Esoterik-Dogmatismus auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_ayurveda_interpretation(ay_data: dict[str, Any]) -> dict[str, Any]:
    ay = ay_data.get("ayurveda", ay_data)
    pr = ay["prakriti"]
    vk = ay["vikriti"]
    focus = ay["focus_dosha"]
    meta = ay["doshas_meta"][focus]
    clock = ay["current_dosha_clock"]
    season = ay["season"]

    fallback = (
        f"> *{ay['disclaimer']}*\n\n"
        f"### 1. Grundkonstitution (Prakriti): {pr['type']}\n"
        f"Verteilung: **Vata {pr['percentages']['Vata']}% · Pitta {pr['percentages']['Pitta']}% · Kapha {pr['percentages']['Kapha']}%** — {meta['strengths']}\n\n"
        f"### 2. Momentzustand (Vikriti) & Ausgleichs-Fokus: {focus}\n"
        f"Aktuelles Vikriti: {vk['type']} (Delta zu Prakriti: Vata {vk['delta']['Vata']:+.1f}%, Pitta {vk['delta']['Pitta']:+.1f}%, Kapha {vk['delta']['Kapha']:+.1f}%).\n"
        f"**Ausgleichstipp:** {meta['balance_tips']}\n\n"
        f"### 3. Tages- & Jahreszeit ({clock['label']} · {season['season']})\n"
        f"{clock['tip']} {season['note']}"
    )
    prompt = (
        f"Erstelle ein system-erklärendes Berater-Briefing zu diesem Ayurveda-Profil (Prakriti & Vikriti) auf Deutsch (sachliche Meta-Ebene, strikt als traditionelle Konstitutionslehre ohne medizinische Heilversprechen).\n\n"
        f"Prakriti: {pr['type']} (Vata {pr['percentages']['Vata']}%, Pitta {pr['percentages']['Pitta']}%, Kapha {pr['percentages']['Kapha']}%)\n"
        f"Vikriti: {vk['type']} | Ausgleichs-Fokus: {focus} ({meta['balance_tips']})\n"
        f"Aktuelle Dosha-Uhr: {clock['label']} — {clock['tip']}\n"
        f"Jahreszeit: {season['season']} ({season['note']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. System-Einordnung & Grundkonstitution (Prakriti), 2. Momentzustand & Ausgleichs-Hypothesen (Vikriti), 3. Gesprächsfragen & Alltags-Impulse (Dinacharya)."
    )
    return _call_near_ai(
        system_prompt="Du deutest Ayurveda (Prakriti, Vikriti & Tageszeitenlehre) fundiert, lebensnah und ohne medizinische Diagnosen auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_tcm_clock_interpretation(tcm_data: dict[str, Any]) -> dict[str, Any]:
    tcm = tcm_data.get("tcm_clock", tcm_data)
    act = tcm["active_meridian"]
    opp = tcm["opposite_meridian"]
    bz = tcm.get("bazi_bridge")
    bz_str = (
        f"Persönlicher BaZi-Tagesmeister **{bz['day_master']} ({bz['day_master_element']})** — stärkstes Element *{bz['strongest_element']}*, bedürftigstes Element *{bz['weakest_element']}*."
        if bz
        else "Optional Geburtsdaten ergänzen für den direkten Abgleich mit der BaZi-5-Elemente-Konstitution."
    )

    fallback = (
        f"> *{tcm['disclaimer']}*\n\n"
        f"### 1. Aktives Meridian-Fenster ({tcm['time_formatted']}): {act['organ']} ({act['window']})\n"
        f"**Wandlungsphase:** {act['element']} ({act['yin_yang']}, Partner: {act['partner']}) · {act['focus']}\n\n"
        f"### 2. Minimalphase & Elemente-Dynamik\n"
        f"**12h-Gegenpol (Tiefphase):** {opp['organ']} ({opp['window']}). **Praxistipp:** {act['tip']}\n\n"
        f"### 3. 5-Elemente-Brücke\n{bz_str}"
    )
    prompt = (
        f"Erstelle ein system-erklärendes Berater-Briefing zu dieser TCM-Organuhr-Analyse für {tcm['time_formatted']} auf Deutsch (sachliche Meta-Ebene, traditionell-kulturkundig ohne medizinische Diagnosen).\n\n"
        f"Aktiver Meridian: {act['organ']} ({act['window']}, Element {act['element']}, {act['yin_yang']}) — {act['focus']}\n"
        f"12h-Minimalphase: {opp['organ']} ({opp['element']})\n"
        f"Emotion & Sinn: {act['emotion']} | {act['sense']}\n"
        f"BaZi-Brücke: {bz_str}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Bedeutung der aktuellen Meridian-Stunde, 2. Umgang mit Energie & Ruhepol, 3. Konkrete Empfehlung im 5-Elemente-Kreislauf."
    )
    return _call_near_ai(
        system_prompt="Du deutest die Traditionelle Chinesische Organuhr und 5 Wandlungsphasen klar, warmherzig und ohne Heilversprechen auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_chakras_interpretation(chk_data: dict[str, Any]) -> dict[str, Any]:
    chk = chk_data.get("chakras", chk_data)
    foc = chk["focus_chakra"]
    rows = "\n".join(
        f"- **{c['name']} ({c['score']:.0f}/100 · {c['status']}):** {c['status_description']}"
        for c in chk["chakras"]
    )
    fallback = (
        f"> *{chk['disclaimer']}*\n\n"
        f"### 1. Chakra-Profil ({chk['mode']} · {chk['balanced_count']}/7 balanciert)\n{rows}\n\n"
        f"### 2. Wichtigster Impuls: {foc['name']} ({foc['status']})\n"
        f"{foc['status_description']}\n\n"
        f"### 3. Praktische Übung ({foc['mantra']} · {foc['element']})\n{foc['practice']}"
    )
    prompt = (
        f"Deute diese 7-Chakren-Energiematrix ({chk['mode']}) einfühlsam und geerdet auf Deutsch (ohne Heilversprechen).\n\n"
        f"{rows}\n\n"
        f"Stärkster Fokus: {foc['name']} ({foc['status']}, {foc['score']:.0f}/100) — {foc['practice']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. System-Überblick der 7 Zentren, 2. Schwerpunkt-Chakra & Polaritäten, 3. Gesprächsfragen & geerdete Alltags-Impulse."
    )
    return _call_near_ai(
        system_prompt="Du deutest die 7-Chakren-Lehre respektvoll, bodenständig und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_enneagram_interpretation(enn_data: dict[str, Any]) -> dict[str, Any]:
    enn = enn_data.get("enneagram", enn_data)
    mt = enn["main_type"]
    wt = enn["wing_type"]
    it = enn["integration_type"]
    st = enn["stress_type"]
    inst = enn["instinct"]
    fallback = (
        f"### 1. Kerntyp {wt['code']}: {mt['name']}\n"
        f"- **Triade:** {mt['triad']} (*{mt['triad_theme']}*) · **Instinkt:** {inst['name']}\n"
        f"- **Kernwunsch:** {mt['core_desire']}\n"
        f"- **Kernangst:** {mt['core_fear']}\n\n"
        f"### 2. Dynamik: Leidenschaft, Tugend & Stress/Wachstum\n"
        f"- **Leidenschaft / Fallstrick:** {mt['passion']} → **Tugend:** {mt['virtue']}\n"
        f"- **Wachstumsrichtung (Typ {it['number']} {it['short']}):** {it['note']}\n"
        f"- **Stressrichtung (Typ {st['number']} {st['short']}):** {st['note']}\n\n"
        f"### 3. Instinkt-Fokus ({inst['code']})\n{inst['focus']}"
    )
    prompt = (
        f"Deute dieses Enneagramm-Profil wertschätzend, psychologisch fundiert und ohne Schubladendenken auf Deutsch:\n"
        f"Haupttyp {mt['number']} ({mt['name']}), Flügel {wt['code']}, Triade {mt['triad']}, Instinkt {inst['name']}.\n"
        f"Integration → Typ {it['number']} ({it['note']}); Stress → Typ {st['number']} ({st['note']}).\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kernmotiv & Flügel-Färbung, 2. Wachstums- & Stresspfeil im Alltag, 3. Konkreter Entwicklungsimpuls."
    )
    return _call_near_ai(
        system_prompt="Du bist ein erfahrener Enneagramm-Begleiter, der Muster klar, mitfühlend und praxisnah auf Deutsch erklärt.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_alchemy_interpretation(alc_data: dict[str, Any]) -> dict[str, Any]:
    alc = alc_data.get("alchemy", alc_data)
    tp = alc["tria_prima"]["percentages"]
    opus = alc["opus_phase"]
    dom = alc["dominant_metal"]
    weak = alc["weakest_metal"]
    fallback = (
        f"### 1. Aktuelle Phase im Opus Magnum: {opus['name']}\n"
        f"*{opus['motto']}* — {opus['theme']}\n\n"
        f"### 2. Tria Prima & Planetenmetalle\n"
        f"- **Sulfur (Seele):** {tp['Sulfur']} % · **Merkur (Geist):** {tp['Merkur']} % · **Sal (Körper):** {tp['Sal']} %\n"
        f"- **Stärkstes Metall:** {dom['metal']} ({dom['planet_name']}, {dom['score']}/100) — *{dom['process']}*\n"
        f"- **Leisestes Metall:** {weak['metal']} ({weak['planet_name']}, {weak['score']}/100) → {weak['practice']}\n\n"
        f"### 3. Alchemistischer Impuls\n{opus['impulse']}"
    )
    prompt = (
        f"Deute dieses hermetisch-alchemistische Horoskop auf Deutsch:\n"
        f"Opus-Magnum-Phase: {opus['name']} ({opus['motto']}). "
        f"Tria Prima: Sulfur {tp['Sulfur']}%, Merkur {tp['Merkur']}%, Sal {tp['Sal']}%. "
        f"Stärkstes Metall: {dom['metal']} ({dom['score']}/100); leisestes Metall: {weak['metal']} ({weak['score']}/100).\n"
        f"Gliedere in 3 ### Abschnitte: 1. Opus Magnum & innerer Tiegel, 2. Tria Prima Balance, 3. Alltagspraxis zur Veredelung."
    )
    return _call_near_ai(
        system_prompt="Du deutest klassische hermetische Alchemie & Planetenmetalle bildhaft, geerdet und psychologisch präzise auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_archetypes_journey_interpretation(arc_data: dict[str, Any]) -> dict[str, Any]:
    arc = arc_data.get("archetypes_journey", arc_data)
    tops = arc["top_archetypes"]
    st = arc["current_station"]
    top_lines = "\n".join(
        f"- **{a['name']} ({a['score']}/100):** Gabe *{a['gift']}* · Schatten *{a['shadow']}*"
        for a in tops
    )
    fallback = (
        f"### 1. Top-3 Jung-Archetypen ({arc['mode']})\n{top_lines}\n\n"
        f"### 2. Aktuelle Heldenreise-Station: {st['step']}. {st['name']} ({st['phase']})\n"
        f"{st['question']}\n\n"
        f"### 3. Nächster Bewusstseinsschritt\n{st['impulse']}"
    )
    prompt = (
        f"Deute dieses Archetypen- & Heldenreise-Profil nach C. G. Jung und Joseph Campbell auf Deutsch:\n"
        f"Modus: {arc['mode']}. Top-3 Archetypen: {', '.join(a['name'] for a in tops)}. "
        f"Aktuelle Station: {st['step']}. {st['name']} ({st['phase']}) — {st['impulse']}.\n"
        f"Gliedere in 3 ### Abschnitte: 1. Zusammenspiel der führenden Archetypen (Licht & Schatten), 2. Bedeutung der aktuellen Station, 3. Konkreter nächster Schritt."
    )
    return _call_near_ai(
        system_prompt="Du begleitest tiefenpsychologische Archetypenarbeit (C. G. Jung) und die Heldenreise (Joseph Campbell) klar und ermutigend auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


HOLISTIC_INTERPRET_DISPATCH = {
    "vastu": generate_vastu_interpretation,
    "ayurveda": generate_ayurveda_interpretation,
    "tcm_clock": generate_tcm_clock_interpretation,
    "chakras": generate_chakras_interpretation,
    "enneagram": generate_enneagram_interpretation,
    "alchemy": generate_alchemy_interpretation,
    "archetypes_journey": generate_archetypes_journey_interpretation,
}
