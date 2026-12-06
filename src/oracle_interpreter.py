"""KI- & deterministische Fallback-Deutungen für Säule 3 (Orakel & San Shi)."""

from __future__ import annotations

from typing import Any

from src.interpreter import _call_near_ai


def generate_qimen_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    qm = data.get("qimen", data)
    q_txt = qm.get("question") or "Allgemeine strategische Ausrichtung des Moments"
    top = qm["best_directions"][0]
    avoid = qm["avoid_directions"][0]
    zf = qm["zhi_fu"]
    zs = qm["zhi_shi"]
    p_day = qm["palaces"][str(qm["day_stem_palace"])]
    p_hour = qm["palaces"][str(qm["hour_stem_palace"])]
    patterns_txt = (
        "; ".join(p["name"] for p in qm.get("global_patterns", [])) or "Keine globale Sonderformation (regulärer Fluss)"
    )

    fallback = (
        f"### 1. Zeitqualität: {qm['dun_type']} · Ju {qm['ju_number']}\n"
        f"**Anliegen:** {q_txt} *(Fokus: {qm['topic_label']})*\n\n"
        f"Im Sonnenterm **{qm['solar_term']['name_de']} ({qm['solar_term']['chinese']})** und im **{qm['yuan']}** "
        f"herrscht der Diensthabende Stern **{zf['star']['name_de']}** im **{zf['direction_de']}** (Palast {zf['palace']}), "
        f"während die Diensthabende Tür **{zs['door']['name_de']}** im **{zs['direction_de']}** (Palast {zs['palace']}) wirkt. "
        f"Globale Signatur: {patterns_txt}.\n\n"
        f"### 2. Fragesteller vs. Angelegenheit\n"
        f"- **Dein Standpunkt (Tagesstamm, Palast {p_day['number']} · {p_day['direction_de']}):** "
        f"{p_day['door']['name_de'] if p_day['door'] else 'Zentrum'}, {p_day['star']['name_de']}, "
        f"{p_day['deity']['name_de'] if p_day['deity'] else '—'}.\n"
        f"- **Die Sache (Stundenstamm, Palast {p_hour['number']} · {p_hour['direction_de']}):** "
        f"{p_hour['door']['name_de'] if p_hour['door'] else 'Zentrum'}, {p_hour['star']['name_de']}, "
        f"{p_hour['deity']['name_de'] if p_hour['deity'] else '—'}.\n\n"
        f"### 3. Strategische Empfehlung & Ausrichtung\n"
        f"**Stärkster Sektor:** **{top['direction_de']} ({top['direction']})** — {top['reason']}. "
        f"Richte wichtige Gespräche, Entscheidungen oder Bewegungen bevorzugt in diese Richtung bzw. nutze diese Qualität.\n"
        f"**Eher meiden:** **{avoid['direction_de']} ({avoid['direction']})** ({avoid['door']}, Bewertung: {avoid['rating']}). "
        f"Reisepferd (*Yi Ma*) im **{qm['yi_ma']['direction_de']}** bringt dort zusätzliche Beschleunigung."
    )

    prompt = (
        f"Deute diese klassische Qi-Men-Dun-Jia-Stundentafel (Chai Bu / Zhuan Pan) strategisch, klar und alltagsnah auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Frage / Anliegen: {q_txt}\n"
        f"Thema: {qm['topic_label']} | {qm['dun_type']} Ju {qm['ju_number']} | {qm['solar_term']['name_de']} ({qm['yuan']})\n"
        f"Säulen: Jahr {qm['pillars']['year']}, Monat {qm['pillars']['month']}, Tag {qm['pillars']['day']}, Stunde {qm['pillars']['hour']}\n"
        f"Zhi Fu (Stern): {zf['star']['name_de']} in {zf['direction_de']} | Zhi Shi (Tür): {zs['door']['name_de']} in {zs['direction_de']}\n"
        f"Fragesteller-Palast ({p_day['direction_de']}): {p_day['door']['name_de'] if p_day['door'] else '—'} / {p_day['star']['name_de']} / {p_day['deity']['name_de'] if p_day['deity'] else '—'}\n"
        f"Sache-Palast ({p_hour['direction_de']}): {p_hour['door']['name_de'] if p_hour['door'] else '—'} / {p_hour['star']['name_de']} / {p_hour['deity']['name_de'] if p_hour['deity'] else '—'}\n"
        f"Top-Richtung: {top['direction_de']} ({top['reason']}) | Meiden: {avoid['direction_de']} ({avoid['door']})\n"
        f"Xun Kong (Leerpaläste): {qm['xun_kong']['palaces']} | Yi Ma (Reisepferd): {qm['yi_ma']['direction_de']} | Globale Muster: {patterns_txt}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. System-Einordnung & Zeitlage, 2. Dynamik zwischen Fragesteller:in und Anliegen, 3. Strategische Optionen & Gesprächsfragen."
    )
    return _call_near_ai(
        system_prompt="Du bist Meister:in der chinesischen Zeit-Raum-Strategie Qi Men Dun Jia und übersetzt klassische Symbolik in klare, ethische Handlungsoptionen auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_daliuren_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    dlr = data.get("daliuren", data)
    q_txt = dlr.get("question") or "Allgemeine Moment-Befragung"
    zm = dlr["zong_men"]
    tr = dlr["transmissions"]
    yj = dlr["yue_jiang"]
    lessons_summary = " | ".join(
        f"K{l['index']}: {l['top']} über {l['bottom']} ({l['general']['name_de']})" for l in dlr["lessons"]
    )

    fallback = (
        f"### 1. Grundmuster: {zm['name_de']}\n"
        f"**Frage:** {q_txt}\n\n"
        f"Unter dem Monatsgeneral **{yj['name_de']} ({yj['chinese']} · {yj['branch']})** und dem **{dlr['gui_ren_mode']}** "
        f"zeigt sich das klassische Muster **{zm['name_de']}**: {zm['summary']}\n\n"
        f"### 2. Die Drei Übertragungen (Anfang → Mitte → Ergebnis)\n"
        f"- **{tr[0]['phase']}:** {tr[0]['branch']} ({tr[0]['animal']}, {tr[0]['element']}) mit **{tr[0]['general']['name_de']}** "
        f"als *{tr[0]['liu_qin']}* — {tr[0]['general']['meaning']}\n"
        f"- **{tr[1]['phase']}:** {tr[1]['branch']} ({tr[1]['animal']}, {tr[1]['element']}) mit **{tr[1]['general']['name_de']}** "
        f"als *{tr[1]['liu_qin']}* — {tr[1]['general']['meaning']}\n"
        f"- **{tr[2]['phase']}:** {tr[2]['branch']} ({tr[2]['animal']}, {tr[2]['element']}) mit **{tr[2]['general']['name_de']}** "
        f"als *{tr[2]['liu_qin']}* — {tr[2]['general']['meaning']}\n\n"
        f"### 3. Praktisches Fazit\n"
        f"{dlr['verdict']} *(Vier Klassen: {lessons_summary})*"
    )

    prompt = (
        f"Deute dieses klassische Da-Liu-Ren-Orakel (大六壬) präzise und alltagstauglich auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Frage: {q_txt}\n"
        f"Tages- & Stundensäule: {dlr['pillars']['day']} / {dlr['pillars']['hour']} | Monatsgeneral (Yue Jiang): {yj['name_de']} ({yj['branch']})\n"
        f"Zong-Men-Muster: {zm['name_de']} ({zm['summary']}) | Xun Kong: {dlr['xun_kong']}\n"
        f"4 Klassen: {lessons_summary}\n"
        f"3 Übertragungen:\n"
        f"1) Anfang: {tr[0]['branch']} ({tr[0]['element']}, {tr[0]['liu_qin']}, General {tr[0]['general']['name_de']}, Leer={tr[0]['is_xun_kong']})\n"
        f"2) Mitte: {tr[1]['branch']} ({tr[1]['element']}, {tr[1]['liu_qin']}, General {tr[1]['general']['name_de']}, Leer={tr[1]['is_xun_kong']})\n"
        f"3) Ende: {tr[2]['branch']} ({tr[2]['element']}, {tr[2]['liu_qin']}, General {tr[2]['general']['name_de']}, Leer={tr[2]['is_xun_kong']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kern der Lage (4 Klassen & Muster), 2. Zeitlicher Verlauf (Anfang → Mitte → Ausgang), 3. Konkreter Handlungsimpuls."
    )
    return _call_near_ai(
        system_prompt="Du bist Expert:in für das klassische chinesische Orakel Da Liu Ren und erklärst die Vier Klassen, Drei Übertragungen und 12 Generäle bodenständig und klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_iching_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    ic = data.get("iching", data)
    q_txt = ic.get("question") or "Offene Befragung des Wandels"
    prim = ic["primary_hexagram"]
    rel = ic.get("relating_hexagram")
    nuc = ic["nuclear_hexagram"]
    changes = ic.get("changing_lines", [])

    if changes:
        changes_md = "\n".join(f"- **Linie {c['position']} ({c['name']}):** {c['text']}" for c in changes)
        rel_md = (
            f"Die Wandlung führt zu **Hexagramm {rel['number']} · {rel['name_de']} ({rel['chinese']} / {rel['pinyin']})**: "
            f"{rel['judgment']} *{rel['advice']}*"
        )
    else:
        changes_md = "- Keine wandelnden Linien: Die Energie dieses Zeichens ruht in sich und wirkt unmittelbar."
        rel_md = "Da keine Linie sich wandelt, gilt das Urteil und Bild des Haupt-Hexagramms unverändert."

    fallback = (
        f"### 1. Haupt-Hexagramm: #{prim['number']} {prim['name_de']} ({prim['chinese']} · {prim['pinyin']})\n"
        f"**Frage:** {q_txt}\n\n"
        f"**Urteil:** {prim['judgment']}\n"
        f"**Bild:** {prim['image']}\n"
        f"**Element-Dynamik ({ic['ti_yong']['relation']}):** {ic['ti_yong']['summary']}\n\n"
        f"### 2. Wandelnde Linien & Verborgener Kern\n"
        f"{changes_md}\n\n"
        f"**Kern-Hexagramm (Hu Gua):** #{nuc['number']} **{nuc['name_de']}** ({nuc['chinese']}) — {nuc['advice']}\n\n"
        f"### 3. Entwicklung & Rat\n"
        f"{rel_md}\n\n"
        f"**Essenz:** {prim['advice']}"
    )

    rel_prompt = (
        f"#{rel['number']} {rel['name_de']} ({rel['advice']})"
        if rel
        else "Keines (stabile Konstellation)"
    )
    prompt = (
        f"Deute diese I-Ging-Befragung (Buch der Wandlungen) tiefgründig, poetisch und zugleich konkret auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Frage: {q_txt} | Methode: {ic['method_label']}\n"
        f"Haupt-Hexagramm: #{prim['number']} {prim['name_de']} ({prim['chinese']}) — {prim['upper_trigram']['name_de']} über {prim['lower_trigram']['name_de']}\n"
        f"Urteil: {prim['judgment']} | Bild: {prim['image']}\n"
        f"Wandelnde Linien:\n{changes_md}\n"
        f"Ziel-Hexagramm: {rel_prompt}\n"
        f"Kern-Hexagramm (Hu Gua): #{nuc['number']} {nuc['name_de']} ({nuc['keywords']})\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Antwort des Haupt-Hexagramms, 2. Botschaft der wandelnden Linien & des inneren Kerns, 3. Wegweiser ins Ziel-Hexagramm."
    )
    return _call_near_ai(
        system_prompt="Du deutest das I Ging (Buch der Wandlungen) mit Respekt vor der klassischen Weisheit und klarem Bezug zur konkreten Lebensfrage auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_tarot_lenormand_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    tl = data.get("tarot_lenormand", data)
    q_txt = tl.get("question") or "Offene Karten-Befragung"
    deck_label = "Tarot (78 Karten)" if tl["deck"] == "tarot" else "Petit Lenormand (36 Karten)"
    cards = tl["cards"]
    cards_md = "\n".join(
        f"- **{c['role']} — {c['name']}**{' *(umgekehrt)*' if c.get('reversed') else ''}: {c['active_meaning']}"
        for c in cards
    )

    if tl["deck"] == "tarot":
        el = tl["summary"]["dominant_element"]
        extra_md = (
            f"Es liegen **{tl['summary']['major_arcana_count']} Große Arkana** in der Auslage; "
            f"das dominante Element ist **{el}**."
        )
    else:
        q_card = tl["summary"]["quintessence_card"]
        extra_md = (
            f"Die **Quintessenz-Karte** aus der Summe aller gelegten Nummern ist **#{q_card['number']} {q_card['name']} ({q_card['skat']})**: "
            f"{q_card['meaning']}"
        )

    personal_md = ""
    if tl.get("personal_tarot"):
        pt = tl["personal_tarot"]
        personal_md = (
            f"\n\n**Persönliche Resonanz ({pt['date_display']}):** Geburtskarte **{pt['personality_card']['name']}** · "
            f"Jahreskarte {pt['target_year']}: **{pt['year_card']['name']}**."
        )

    fallback = (
        f"### 1. Auslage ({deck_label})\n"
        f"**Frage:** {q_txt}\n\n"
        f"{cards_md}\n\n"
        f"### 2. Gesamtbild & Dynamik\n"
        f"{extra_md}{personal_md}\n\n"
        f"### 3. Nächster konkreter Schritt\n"
        f"Der Impuls von **{cards[-1]['name']}** bietet einen Reflexionsanker für den nächsten bewussten Schritt."
    )

    prompt = (
        f"Deute diese {deck_label}-Legung ({tl['spread']}) einfühlsam, strukturiert und praxisnah auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Frage: {q_txt}\nGezogene Karten:\n{cards_md}\nZusatzinfo: {extra_md}{personal_md}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Kernbotschaft der Auslage, 2. Zusammenspiel der Positionen, 3. Konkreter Handlungsimpuls."
    )
    return _call_near_ai(
        system_prompt=f"Du deutest {deck_label} psychologisch klar, respektvoll und geerdet auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_geomancy_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    gm = data.get("geomancy", data)
    q_txt = gm.get("question") or "Geomantische Lageanalyse"
    rw = gm["right_witness"]
    lw = gm["left_witness"]
    judge = gm["judge"]
    rec = gm["reconciler"]
    perf = gm["perfection"]
    hq = gm["houses"][gm["question_house"] - 1]

    fallback = (
        f"### 1. Das Urteil des Schildcharts: {judge['name_de']} ({judge['latin']})\n"
        f"**Frage:** {q_txt} *(Haus {gm['question_house']} · {gm['question_house_meta']['name']})*\n\n"
        f"- **Rechter Zeuge (Vergangenheit / Dein Beitrag):** {rw['name_de']} ({rw['latin']}, {rw['element']})\n"
        f"- **Linker Zeuge (Gegenwart / Gegenüber):** {lw['name_de']} ({lw['latin']}, {lw['element']})\n"
        f"- **Richter (Judex — Gesamtergebnis):** **{judge['name_de']}** (*{judge['quality']}*): {judge['meaning']}\n"
        f"- **Versöhner (Reconciler):** {rec['name_de']} ({rec['latin']})\n\n"
        f"### 2. 12-Häuser-Perfektion ({perf['type']})\n"
        f"{perf['summary']} Im Fragehaus {gm['question_house']} steht **{hq['figure']['name_de']}** ({hq['figure']['meaning']}).\n\n"
        f"### 3. Weg des Punktes (Via Puncti)\n"
        f"Die Linie des Richters verbindet die Schild-Positionen **{' → '.join(str(p) for p in gm['via_puncti'])}**."
    )

    prompt = (
        f"Deute dieses klassische geomantische Schildchart (Ilm al-Raml) klar und präzise auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Frage: {q_txt} | Fragehaus: {gm['question_house']} ({gm['question_house_meta']['name']})\n"
        f"Rechter Zeuge: {rw['name_de']} ({rw['latin']}) | Linker Zeuge: {lw['name_de']} ({lw['latin']})\n"
        f"Richter (Judex): {judge['name_de']} ({judge['latin']}, {judge['quality']}, {judge['meaning']})\n"
        f"Versöhner: {rec['name_de']} | Fragehaus-Figur: {hq['figure']['name_de']}\n"
        f"Perfektion: {perf['type']} — {perf['summary']}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Zeugen & Richter (Kräftespiel), 2. 12-Häuser-Perfektion & Fragehaus, 3. Praktischer Rat."
    )
    return _call_near_ai(
        system_prompt="Du bist Kenner:in der klassisch-arabischen und mittelalterlichen Geomantie (Ilm al-Raml) und erklärst Schildchart und Häuser klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_ogham_runes_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    og = data.get("ogham_runes", data)
    q_txt = og.get("question") or "Offene Zeichen-Befragung"
    drawn_md = "\n".join(
        f"- **{d['role']} — {d['glyph']} {d['name']}**"
        + (f" ({d['tree']})" if og["tradition"] == "ogham" else "")
        + (" *(umgekehrt)*" if d.get("reversed") else "")
        + f": {d['active_meaning']}"
        for d in og["drawn"]
    )
    res = og.get("birth_resonance")
    res_md = (
        f"\n\n**Geburts-Resonanz ({res['type']}):** {res['glyph']} **{res['name']}** — {res['meaning']}"
        + (" *(direkt in der Ziehung erschienen)*" if res["is_drawn"] else "")
        if res
        else ""
    )

    fallback = (
        f"### 1. Gezogene Zeichen ({og['tradition_label']})\n"
        f"**Frage:** {q_txt}\n\n"
        f"{drawn_md}{res_md}\n\n"
        f"### 2. Synthese & Impuls\n"
        f"Verbinde die Qualität von **{og['drawn'][0]['name']}** als Wurzel mit **{og['drawn'][-1]['name']}** als Ausrichtung für dein nächstes Handeln."
    )

    prompt = (
        f"Deute diese {og['tradition_label']}-Ziehung ({og['count']} Zeichen) tiefgründig und alltagsnah auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Frage: {q_txt}\nGezogene Zeichen:\n{drawn_md}{res_md}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Botschaft der Zeichen, 2. Roter Faden & Element-Resonanz, 3. Konkreter Impuls für heute."
    )
    return _call_near_ai(
        system_prompt=f"Du deutest das {og['tradition_label']} kultursensibel, naturverbunden und klar auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


def generate_ilm_al_huruf_interpretation(data: dict[str, Any]) -> dict[str, Any]:
    ih = data.get("ilm_al_huruf", data)
    p = ih["primary"]
    cmp = ih.get("comparison")

    cmp_md = ""
    if cmp:
        s = cmp["secondary"]
        cmp_md = (
            f"\n\n### 3. Resonanz-Abgleich mit „{s['input']}“\n"
            f"- **{s['input']} ({s['arabic_script']}):** Kabir **{s['abjad_kabir']}** · Saghir **{s['abjad_saghir']}** · Element **{s['dominant_element']}**\n"
            f"- **Gemeinsame Summe:** **{cmp['combined_kabir']}** (Saghir {cmp['combined_saghir']}) · {cmp['element_harmony']}\n"
            f"- **Kosmische Achse:** {cmp['combined_zodiac']} · {cmp['combined_planet']}"
        )

    res_note = f" *(klassische Resonanz: {p['spiritual_resonance']})*" if p.get("spiritual_resonance") else ""
    fallback = (
        f"### 1. Buchstaben-Signatur: „{p['input']}“ ({p['arabic_script']})\n"
        f"Im System **{ih['source']}** trägt der Begriff den Gesamtwert **Abjad Kabir {p['abjad_kabir']}** "
        f"(Quersumme **Saghir {p['abjad_saghir']}**){res_note}.\n\n"
        f"### 2. Elemente, Licht & Kosmos\n"
        f"- **Dominantes Element:** **{p['dominant_element']}** · **Temperament:** {p['temperament']}\n"
        f"- **Licht- vs. Dunkelbuchstaben (Nuraniyya/Zulmaniyya):** {p['luminous_count']} Licht / {p['dark_count']} Dunkel\n"
        f"- **Mondstation:** {p['lunar_mansion']} · **Planet:** {p['planet_resonance']} · **Zeichen:** {p['zodiac_resonance']}"
        f"{cmp_md}"
    )

    prompt = (
        f"Deute diese Sufi Ilm al-Huruf (Abjad-Buchstabenwissenschaft) Analyse respektvoll, tiefgründig und verständlich auf Deutsch (sachliche Berater-Meta-Ebene, ohne Vorhersagen).\n\n"
        f"Begriff: {p['input']} -> Arabisch: {p['arabic_script']} | System: {ih['system']}\n"
        f"Abjad Kabir: {p['abjad_kabir']} | Saghir: {p['abjad_saghir']} | Resonanz: {p.get('spiritual_resonance')}\n"
        f"Dominantes Element: {p['dominant_element']} (Temperament: {p['temperament']})\n"
        f"Lichtbuchstaben: {p['luminous_count']}/{p['letter_count']} | Mondstation: {p['lunar_mansion']} | Planet: {p['planet_resonance']}\n"
        f"{('Vergleichsbegriff: ' + cmp['secondary']['input'] + ' (Kabir ' + str(cmp['secondary']['abjad_kabir']) + ', ' + cmp['element_harmony'] + ')') if cmp else ''}\n\n"
        f"Gliedere in 3 ### Abschnitte: 1. Zahlen- & Buchstaben-Essenz, 2. Element-Temperament & Mondstation, 3. Spiritueller & praktischer Impuls."
    )
    return _call_near_ai(
        system_prompt="Du deutest Sufi Ilm al-Huruf (Wissenschaft der Buchstaben nach Ibn Arabi & Al-Buni) kultursensibel, philosophisch klar und praxisnah auf Deutsch.",
        user_prompt=prompt,
        fallback_text=fallback,
    )


ORACLE_INTERPRET_DISPATCH = {
    "qimen": generate_qimen_interpretation,
    "daliuren": generate_daliuren_interpretation,
    "iching": generate_iching_interpretation,
    "tarot_lenormand": generate_tarot_lenormand_interpretation,
    "geomancy": generate_geomancy_interpretation,
    "ogham_runes": generate_ogham_runes_interpretation,
    "ilm_al_huruf": generate_ilm_al_huruf_interpretation,
}
