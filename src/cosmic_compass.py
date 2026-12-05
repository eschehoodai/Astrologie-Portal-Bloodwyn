"""Säule 5 Engine 4: Kosmisch-Biologischer Berater-Kompass (3-Schichten-Synthese, 7-Tage-Timing & Handout)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from src.biodynamic_moon import calculate_biodynamic_moon
from src.biorhythm_chrono import calculate_biorhythm_chrono
from src.calculator import DEFAULT_EPHE_DIR
from src.space_weather import calculate_space_weather


def _score_cosmic_layer(sw: dict[str, Any]) -> dict[str, Any]:
    """Wandelt die gemessene Weltraumwetter-Ruhe in einen Beratungs-Tragfähigkeits-Score (0-100)."""
    sens = float(sw["report"]["sensitivity_score"])
    # Ruhigeres Feld = höhere ungestörte Klarheit; hohe Aktivität bleibt produktiv, braucht aber Erdung
    clarity = round(max(35.0, min(100.0, 96.0 - sens * 0.55)), 1)
    return {
        "label": "Kosmos & Magnetosphäre",
        "score": clarity,
        "kp_current": sw["kp_current"],
        "g_scale": sw["g_scale"],
        "flare_peak": sw["xrays"]["peak_24h"]["label"],
        "level": sw["report"]["level"],
    }


def _score_moon_layer(bm: dict[str, Any]) -> dict[str, Any]:
    td = bm["today"]
    score = 82.0
    if td["hazards"]["is_disturbed"]:
        score -= 22.0
    if td["hazards"]["void_of_course"]["is_void_of_course"]:
        score -= 10.0
    if td["hazards"]["moon_saturn_opposition"]:
        score += 6.0
    if td["phase"]["is_waxing"]:
        score += 4.0
    score = round(max(30.0, min(100.0, score)), 1)
    return {
        "label": "Mond & Biodynamik",
        "score": score,
        "impulse": f"{td['impulse_label']} ({td['constellation']})",
        "vertical": td["hazards"]["vertical_cycle"]["label"],
        "phase": td["phase"]["phase_name"],
        "is_disturbed": td["hazards"]["is_disturbed"],
    }


def _score_bio_layer(bc: dict[str, Any] | None) -> dict[str, Any]:
    if bc is None:
        return {
            "label": "Bio- & Chronorhythmus",
            "score": 72.0,
            "overall_pct": None,
            "critical_count": 0,
            "chronotype": "Standard (Bär)",
            "note": "Ohne Geburtsdatum auf Chronobiologie-Basis bewertet.",
        }
    avg = float(bc["overall_primary_pct"])  # -100 .. +100
    crit = int(bc["critical_count"])
    score = 65.0 + avg * 0.28 - crit * 12.0
    score = round(max(25.0, min(100.0, score)), 1)
    return {
        "label": "Bio- & Chronorhythmus",
        "score": score,
        "overall_pct": avg,
        "critical_count": crit,
        "chronotype": bc["chronobiology"]["profile"]["name"],
        "peak_consulting": bc["chronobiology"]["profile"]["peak_consulting"],
    }


def _build_7day_timing_matrix(
    start_date: date,
    timezone_name: str,
    moon_system: str,
    sw: dict[str, Any],
    bc: dict[str, Any] | None,
    ephe_path: str | Path,
) -> list[dict[str, Any]]:
    # Kp-Forecast nach Datum mappen (Maximal-Kp pro Tag)
    kp_by_date: dict[str, float] = {}
    for row in sw.get("kp_forecast_72h", []):
        d_str = str(row.get("time_tag") or "")[:10]
        if d_str:
            kp_by_date[d_str] = max(kp_by_date.get(d_str, 0.0), float(row["kp"]))

    # Biorhythmus-Serie nach Datum mappen
    bio_by_date: dict[str, dict[str, Any]] = {}
    if bc is not None:
        for row in bc.get("series_31d", []):
            vals = row["values"]
            prim_avg = round((vals["physical"] + vals["emotional"] + vals["intellectual"] + vals["intuitive"]) / 4.0, 1)
            bio_by_date[row["date"]] = {
                "avg": prim_avg,
                "critical_keys": row["critical_keys"],
            }

    # Monatliche Monddaten für Startmonat (+ ggf. Folgemonat bei Monatswechsel)
    bm_cache: dict[str, dict[str, Any]] = {}
    def _get_month_map(y: int, m: int) -> dict[str, dict[str, Any]]:
        key = f"{y}-{m:02d}"
        if key not in bm_cache:
            res = calculate_biodynamic_moon(
                target_date=f"{y:04d}-{m:02d}-01",
                timezone_name=timezone_name,
                system=moon_system,
                include_month=True,
                ephe_path=ephe_path,
            )
            bm_cache[key] = {d["date"]: d for d in res["month_days"]}
        return bm_cache[key]

    matrix: list[dict[str, Any]] = []
    for offset in range(7):
        d_cur = start_date + timedelta(days=offset)
        d_iso = d_cur.isoformat()
        m_map = _get_month_map(d_cur.year, d_cur.month)
        m_day = m_map.get(d_iso, {})

        kp_max = kp_by_date.get(d_iso)
        bio_day = bio_by_date.get(d_iso)
        disturbed = bool(m_day.get("is_disturbed"))
        crit_cnt = len(bio_day["critical_keys"]) if bio_day else 0

        score = 80.0
        if disturbed:
            score -= 20.0
        if kp_max is not None and kp_max >= 5.0:
            score -= 12.0
        if bio_day is not None:
            score += bio_day["avg"] * 0.12 - crit_cnt * 10.0
        score = round(max(25.0, min(100.0, score)))

        if score >= 82 and not disturbed:
            recommendation = "Top-Tag · Entscheidungen & Neustarts"
        elif disturbed or crit_cnt >= 2:
            recommendation = "Schwellentag · Achtsamkeit & Integration"
        else:
            recommendation = "Stabil · Alltag & kontinuierliche Arbeit"

        matrix.append({
            "date": d_iso,
            "weekday_short": m_day.get("weekday_short", ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"][d_cur.weekday()]),
            "moon_impulse": f"{m_day.get('impulse_label', '—')} ({m_day.get('constellation', '—')})",
            "moon_impulse_key": m_day.get("impulse_key", "root"),
            "moon_phase": m_day.get("phase_name", "—"),
            "first_transition": m_day.get("first_transition"),
            "is_disturbed": disturbed,
            "warnings": m_day.get("warnings_short", []),
            "kp_forecast_max": round(kp_max, 1) if kp_max is not None else None,
            "bio_avg_pct": bio_day["avg"] if bio_day else None,
            "bio_critical_count": crit_cnt,
            "timing_score": score,
            "recommendation": recommendation,
        })
    return matrix


def _build_handout_and_content(
    t_date: date,
    client_name: str,
    client_question: str,
    overall_score: float,
    regime: str,
    sw: dict[str, Any],
    bm: dict[str, Any],
    bc: dict[str, Any] | None,
    matrix_7d: list[dict[str, Any]],
    exclude_biorhythm_in_handout: bool,
) -> tuple[str, str, list[str]]:
    td = bm["today"]
    chrono_prof = bc["chronobiology"]["profile"] if bc else None
    who = client_name.strip() or "Klient:in"

    focus_line = f"**Anliegen / Fokusfrage:** {client_question.strip()}\n" if client_question.strip() else ""
    warn_text = (
        "; ".join(w["title"] for w in td["hazards"]["warnings"])
        if td["hazards"]["warnings"]
        else "Keine besonderen Mond-Störfenster aktiv."
    )

    bio_block = ""
    if bc is not None and not exclude_biorhythm_in_handout:
        cycle_lines = ", ".join(f"{c['name']}: {c['value_pct']:+.0f}%" for c in bc["today_cycles"][:4])
        crit_note = (
            f" · Achtung Nulldurchgang: {', '.join(c['name'] for c in bc['critical_today'])}"
            if bc["critical_today"]
            else ""
        )
        bio_block = f"\n### 3. Biorhythmus (Reflexionsmodell)\n- Aktuelle Kurven: {cycle_lines}{crit_note}\n"

    chrono_block = ""
    if chrono_prof:
        chrono_block = (
            f"\n### Chronobiologie & Leistungsfenster ({chrono_prof['name']})\n"
            f"- **Ideales Gesprächs-/Beratungsfenster:** {chrono_prof['peak_consulting']}\n"
            f"- **Tiefe Konzentration:** {chrono_prof['peak_focus']} · **Koffein-Cutoff:** {chrono_prof['caffeine_cutoff']}\n"
            f"- **Berater-Hinweis:** {chrono_prof['consulting_tips']}\n"
        )

    natal_house_line = ""
    if bm.get("client_natal_house"):
        nh = bm["client_natal_house"]
        natal_house_line = f"- **Persönliches Mond-Transithaus:** {nh['natal_house']}. Haus ({nh['house_topic']})\n"

    handout_md = (
        f"# Kosmisch-Biologisches Klienten-Briefing · {t_date.strftime('%d.%m.%Y')}\n"
        f"**Für:** {who} · **Tagesresonanz:** {overall_score:.0f}/100 ({regime})\n"
        f"{focus_line}\n"
        f"### 1. Kosmischer Wetterbericht (NOAA SWPC Live)\n"
        f"- **Geomagnetik:** Kp {sw['kp_current']} ({sw['g_scale']}) · **Sonnenwind:** {sw['solar_wind'].get('speed_kms') or '—'} km/s · **Röntgen-Peak (24h):** {sw['xrays']['peak_24h']['label']}\n"
        f"- **Einordnung ({sw['report']['level']}):** {sw['report']['summary']}\n"
        f"- **Selbstfürsorge:** {sw['report']['self_care']}\n\n"
        f"### 2. Mond- & Alltagsimpuls ({bm['system_label']})\n"
        f"- **Tagesqualität:** {td['day_rhythm_text']} · {td['phase']['phase_name']} ({td['phase']['illumination_pct']}%)\n"
        f"- **Bahnverlauf:** {td['hazards']['vertical_cycle']['label']} (Erddistanz {td['hazards']['distance_km']:,} km)\n"
        f"{natal_house_line}"
        f"- **Besondere Hinweise:** {warn_text}\n"
        f"- **Alltags- & Beratungsfokus:** {td['practice']['consulting']}\n"
        f"{chrono_block}{bio_block}"
    ).replace(",", ".")

    # Fix decimal dots back only where needed? No, clean formatting without replacing commas in prose:
    handout_md = (
        f"# Kosmisch-Biologisches Klienten-Briefing · {t_date.strftime('%d.%m.%Y')}\n"
        f"**Für:** {who} · **Tagesresonanz:** {overall_score:.0f}/100 ({regime})\n"
        f"{focus_line}\n"
        f"### 1. Kosmischer Wetterbericht (NOAA SWPC Live)\n"
        f"- **Geomagnetik:** Kp {sw['kp_current']} ({sw['g_scale']}) · **Sonnenwind:** {sw['solar_wind'].get('speed_kms') or '—'} km/s · **Röntgen-Peak (24h):** {sw['xrays']['peak_24h']['label']}\n"
        f"- **Einordnung ({sw['report']['level']}):** {sw['report']['summary']}\n"
        f"- **Selbstfürsorge:** {sw['report']['self_care']}\n\n"
        f"### 2. Mond- & Alltagsimpuls ({bm['system_label']})\n"
        f"- **Tagesqualität:** {td['day_rhythm_text']} · {td['phase']['phase_name']} ({td['phase']['illumination_pct']}%)\n"
        f"- **Bahnverlauf:** {td['hazards']['vertical_cycle']['label']} (Erddistanz {td['hazards']['distance_km']} km)\n"
        f"{natal_house_line}"
        f"- **Besondere Hinweise:** {warn_text}\n"
        f"- **Alltags- & Beratungsfokus:** {td['practice']['consulting']}\n"
        f"{chrono_block}{bio_block}"
    )

    # 7-Tage-Zeitqualität / Content-Briefing für Newsletter, Blog & Video
    week_lines = "\n".join(
        f"- **{d['weekday_short']} {d['date']}:** {d['moon_impulse']} · {d['moon_phase']}"
        + (f" (Wechsel {d['first_transition']} Uhr)" if d.get("first_transition") else "")
        + (f" · Kp-Prognose max. {d['kp_forecast_max']}" if d.get("kp_forecast_max") is not None else "")
        + f" → *{d['recommendation']}*"
        for d in matrix_7d
    )
    content_briefing_md = (
        f"# Wochen-Zeitqualität & Content-Briefing ({matrix_7d[0]['date']} bis {matrix_7d[-1]['date']})\n"
        f"**Aktueller kosmischer Hintergrund:** Kp {sw['kp_current']} ({sw['g_scale']}) · {sw['report']['level']} · {sw['report']['summary']}\n\n"
        f"### 7-Tage-Übersicht für Newsletter / Podcast / Social Media\n"
        f"{week_lines}\n\n"
        f"### Redaktioneller Leitfaden (ruhig & geerdet)\n"
        f"- **Kernaussage der Woche:** {td['practice']['consulting']}\n"
        f"- **Top-Terminfenster:** "
        + (", ".join(f"{d['weekday_short']} {d['date']}" for d in matrix_7d if d["timing_score"] >= 82 and not d["is_disturbed"]) or "Flexibel nach individueller Ruhe")
    )

    questions = [
        (
            f"In Bezug auf dein Anliegen („{client_question.strip()}“): Welcher Bereich fühlt sich heute nach "
            f"{td['impulse_label'].lower()}-Qualität ({td['element']}) am stimmigsten für den nächsten kleinen Schritt an?"
            if client_question.strip()
            else f"Wo wünschst du dir heute passend zum {td['impulse_label']} ({td['constellation']}) mehr Erdung oder Klarheit?"
        ),
        f"Wie reagiert dein Körper aktuell auf das kosmische Klima ({sw['report']['level']}) — brauchst du heute eher Aktivierung oder Entlastung?",
        (
            f"Nutzt du dein natürliches Leistungsfenster ({chrono_prof['peak_consulting']}) bereits für die wichtigsten Gespräche und Entscheidungen?"
            if chrono_prof
            else "Zu welcher Tageszeit spürst du typischerweise deine klarste Konzentration und Ruhe?"
        ),
    ]
    return handout_md, content_briefing_md, questions


def calculate_cosmic_compass(
    target_date: str | None = None,
    timezone_name: str = "Europe/Berlin",
    moon_system: str = "thun_constellations",
    chronotype_preset: str = "bear",
    chronotype_answers: list[int] | None = None,
    birth_day: int | None = None,
    birth_month: int | None = None,
    birth_year: int | None = None,
    birth_hour: int | None = None,
    birth_minute: int | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    client_name: str = "",
    client_question: str = "",
    exclude_biorhythm_in_handout: bool = False,
    house_system: str = "P",
    force_refresh_weather: bool = False,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Synthetisiert Weltraumwetter, Biodynamischen Mond & Chronobiologie zum Berater-Kompass."""
    t_date = date.fromisoformat(target_date) if target_date else date.today()
    has_birth = bool(birth_day and birth_month and birth_year)
    birth_data = None
    if has_birth:
        birth_data = {
            "day": birth_day,
            "month": birth_month,
            "year": birth_year,
            "hour": birth_hour,
            "minute": birth_minute,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone_name,
            "house_system": house_system,
        }

    sw = calculate_space_weather(force_refresh=force_refresh_weather, birth_data=birth_data, ephe_path=ephe_path)
    bm = calculate_biodynamic_moon(
        target_date=t_date.isoformat(),
        timezone_name=timezone_name,
        system=moon_system,
        include_month=True,
        birth_data=birth_data,
        ephe_path=ephe_path,
    )
    bc = (
        calculate_biorhythm_chrono(
            birth_day=int(birth_day),
            birth_month=int(birth_month),
            birth_year=int(birth_year),
            target_date=t_date.isoformat(),
            chronotype_preset=chronotype_preset,
            chronotype_answers=chronotype_answers,
            birth_hour=birth_hour,
            birth_minute=birth_minute,
            latitude=latitude,
            longitude=longitude,
            timezone_name=timezone_name,
            ephe_path=ephe_path,
        )
        if has_birth
        else None
    )

    l_cosmos = _score_cosmic_layer(sw)
    l_moon = _score_moon_layer(bm)
    l_bio = _score_bio_layer(bc)

    # Wenn kein Geburtsdatum vorhanden, nutzen wir trotzdem Chronotyp-Profil aus chronotype_preset
    if bc is None:
        from src.biorhythm_chrono import _score_chronotype
        fallback_chrono = _score_chronotype(chronotype_preset, chronotype_answers)
        l_bio["chronotype"] = fallback_chrono["profile"]["name"]
        l_bio["peak_consulting"] = fallback_chrono["profile"]["peak_consulting"]
        chrono_profile = fallback_chrono["profile"]
    else:
        chrono_profile = bc["chronobiology"]["profile"]

    overall_score = round((l_cosmos["score"] * 0.30 + l_moon["score"] * 0.35 + l_bio["score"] * 0.35), 1)
    if overall_score >= 82.0:
        regime = "Kraftvoll & klar"
    elif overall_score >= 66.0:
        regime = "Ausgewogen & tragfähig"
    elif overall_score >= 50.0:
        regime = "Sensibel & achtsam"
    else:
        regime = "Schwellen- & Ruhetag"

    matrix_7d = _build_7day_timing_matrix(t_date, timezone_name, moon_system, sw, bc, ephe_path)
    handout_md, content_md, questions = _build_handout_and_content(
        t_date,
        client_name,
        client_question,
        overall_score,
        regime,
        sw,
        bm,
        bc,
        matrix_7d,
        exclude_biorhythm_in_handout,
    )

    return {
        "target_date": t_date.isoformat(),
        "client_name": client_name.strip(),
        "client_question": client_question.strip(),
        "has_birth_data": has_birth,
        "exclude_biorhythm_in_handout": bool(exclude_biorhythm_in_handout),
        "overall_score": overall_score,
        "regime": regime,
        "layers": {
            "cosmos": l_cosmos,
            "moon": l_moon,
            "bio": l_bio,
        },
        "optimal_consulting_window": {
            "time_window": chrono_profile["peak_consulting"],
            "chronotype_name": chrono_profile["name"],
            "session_pace": sw["report"]["counselor_note"],
            "moon_guidance": bm["today"]["practice"]["consulting"],
            "voc_active": bm["today"]["hazards"]["void_of_course"]["is_void_of_course"],
        },
        "matrix_7d": matrix_7d,
        "reflection_questions": questions,
        "handout_markdown": handout_md,
        "content_briefing_markdown": content_md,
        "space_weather": {
            "kp_current": sw["kp_current"],
            "g_scale": sw["g_scale"],
            "flare_peak": sw["xrays"]["peak_24h"]["label"],
            "speed_kms": sw["solar_wind"].get("speed_kms"),
            "bz_gsm_nt": sw["solar_wind"].get("bz_gsm_nt"),
            "report": sw["report"],
            "source_status": sw["source_status"],
            "radix_hits": sw["astro_resonance"]["radix_hits"],
        },
        "biodynamic_moon": {
            "today": bm["today"],
            "system_label": bm["system_label"],
            "client_natal_house": bm.get("client_natal_house"),
        },
        "biorhythm_chrono": bc,
    }
