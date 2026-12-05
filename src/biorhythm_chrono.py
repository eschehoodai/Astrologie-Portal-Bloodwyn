"""Säule 5 Engine 3: Biorhythmus (4+3 Zyklen, Partner-Resonanz) & Chronobiologie (Löwe/Bär/Wolf/Delfin)."""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR, calculate_chart
from src.geocoding import convert_local_to_utc_and_jd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "chronotypes_data.json"
_CHRONO_CACHE: dict[str, Any] | None = None

PRIMARY_CYCLES: list[dict[str, Any]] = [
    {"key": "physical", "name": "Physisch", "period": 23, "color": "#c76852", "domain": "Vitalität, Ausdauer, Immun- & Körperkraft"},
    {"key": "emotional", "name": "Emotional", "period": 28, "color": "#8e78a6", "domain": "Stimmung, Empathie, Kreativität & Nervenbalance"},
    {"key": "intellectual", "name": "Intellektuell", "period": 33, "color": "#5d84a6", "domain": "Analytik, Konzentration, Sprache & Entscheidungsklarheit"},
    {"key": "intuitive", "name": "Intuitiv", "period": 38, "color": "#c9a86a", "domain": "Gespür, Synchronizität, Weitblick & inneres Wissen"},
]

SECONDARY_CYCLES: list[dict[str, Any]] = [
    {"key": "aesthetic", "name": "Ästhetisch", "period": 43, "color": "#6e9678", "domain": "Harmonieempfinden, Kunst & Formgefühl"},
    {"key": "awareness", "name": "Bewusstsein", "period": 48, "color": "#b89056", "domain": "Selbstreflexion, Präsenz & innere Wachheit"},
    {"key": "spiritual", "name": "Spirituell", "period": 53, "color": "#a892c2", "domain": "Sinnfrage, Verbundenheit & Transzendenz"},
]


def load_chronotype_data() -> dict[str, Any]:
    global _CHRONO_CACHE
    if _CHRONO_CACHE is None:
        _CHRONO_CACHE = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return _CHRONO_CACHE


def _cycle_value_pct(delta_days: int, period: int) -> float:
    return math.sin(2.0 * math.pi * delta_days / float(period)) * 100.0


def _is_critical_day(delta_days: int, period: int) -> tuple[bool, str | None]:
    """Prüft eindeutig, ob ein Nulldurchgang [d-0.5, d+0.5) auf `delta_days` fällt."""
    half = period / 2.0
    k = round(delta_days / half)
    crossing = k * half
    if (delta_days - 0.5) <= crossing < (delta_days + 0.5):
        direction = "aufsteigend" if (k % 2 == 0) else "absteigend"
        return True, direction
    return False, None


def _cycle_phase_label(val_pct: float, slope: float, is_crit: bool, crit_dir: str | None) -> str:
    if is_crit:
        return f"Kritischer Übergang ({crit_dir})"
    if val_pct >= 65.0:
        return "Hochphase"
    if val_pct <= -65.0:
        return "Regenerations-Tief"
    return "Aufsteigend" if slope >= 0.0 else "Fallend"


def _evaluate_cycles_for_day(delta_days: int, cycles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for c in cycles:
        p = int(c["period"])
        val = _cycle_value_pct(delta_days, p)
        slope = math.cos(2.0 * math.pi * delta_days / float(p))
        is_crit, crit_dir = _is_critical_day(delta_days, p)

        # Nächster Gipfel (k + 0.25) & nächster Nulldurchgang (0.5 * k)
        half = p / 2.0
        next_zero_k = int(math.floor(delta_days / half)) + 1
        days_to_zero = round(next_zero_k * half - delta_days, 1)

        peak_cycle = math.floor((delta_days / float(p)) - 0.25) + 1
        days_to_peak = round((peak_cycle + 0.25) * p - delta_days, 1)

        items.append({
            "key": c["key"],
            "name": c["name"],
            "period": p,
            "color": c["color"],
            "domain": c["domain"],
            "value_pct": round(val, 1),
            "slope": "rising" if slope >= 0 else "falling",
            "is_critical": is_crit,
            "critical_direction": crit_dir,
            "phase_label": _cycle_phase_label(val, slope, is_crit, crit_dir),
            "days_to_next_zero": days_to_zero,
            "days_to_next_peak": days_to_peak,
        })
    return items


def _partner_compatibility(
    delta_a: int,
    birth_b: date,
    target_date: date,
) -> dict[str, Any]:
    delta_b = (target_date - birth_b).days
    diff = abs(delta_a - delta_b)
    scores: list[dict[str, Any]] = []
    for c in PRIMARY_CYCLES:
        p = int(c["period"])
        sim = abs(math.cos(math.pi * diff / float(p))) * 100.0
        scores.append({
            "key": c["key"],
            "name": c["name"],
            "period": p,
            "color": c["color"],
            "harmony_pct": round(sim, 1),
        })
    overall = round(sum(s["harmony_pct"] for s in scores) / len(scores), 1)
    if overall >= 80.0:
        rating = "Sehr hohe Phasengleichheit — starkes intuitives Grundverständnis"
    elif overall >= 60.0:
        rating = "Ausgewogene Resonanz — konstruktiver Austausch mit lebendigen Kontrasten"
    elif overall >= 40.0:
        rating = "Komplementäre Spannung — unterschiedliche Taktung ergänzt sich im Projekt/Alltag"
    else:
        rating = "Gegenläufige Takte — bewusste Absprache bei Timing & Belastung empfohlen"

    return {
        "partner_birth_date": birth_b.isoformat(),
        "partner_days_lived": delta_b,
        "overall_harmony_pct": overall,
        "rating": rating,
        "cycles": scores,
    }


def _score_chronotype(
    preset: str | None,
    answers: list[int] | None,
) -> dict[str, Any]:
    data = load_chronotype_data()
    types_meta = data["chronotypes"]
    questions = data["assessment_questions"]

    raw_scores = {"lion": 0.0, "bear": 0.0, "wolf": 0.0, "dolphin": 0.0}
    mode = "preset"

    if answers and len(answers) > 0:
        mode = "assessment"
        for idx, opt_idx in enumerate(answers[:len(questions)]):
            opts = questions[idx]["options"]
            if 0 <= int(opt_idx) < len(opts):
                for k, v in opts[int(opt_idx)]["scores"].items():
                    raw_scores[k] += float(v)
        total = sum(raw_scores.values())
        if total <= 0:
            raw_scores["bear"] = 1.0
            total = 1.0
        pcts = {k: round((v / total) * 100.0, 1) for k, v in raw_scores.items()}
        ordered = sorted(pcts.items(), key=lambda kv: kv[1], reverse=True)
        primary_id = ordered[0][0]
        secondary_id = ordered[1][0]
    else:
        chosen = preset if preset in types_meta else "bear"
        primary_id = chosen
        secondary_id = "lion" if chosen == "bear" else "bear"
        pcts = {k: (72.0 if k == primary_id else (14.0 if k == secondary_id else 7.0)) for k in raw_scores}

    profile = types_meta[primary_id]
    return {
        "mode": mode,
        "primary_id": primary_id,
        "secondary_id": secondary_id,
        "percentages": pcts,
        "profile": profile,
        "secondary_profile": types_meta[secondary_id],
        "questions_count": len(questions),
    }


def _compute_astro_sect_bridge(
    birth_date: date,
    birth_hour: int | None,
    birth_minute: int | None,
    latitude: float | None,
    longitude: float | None,
    timezone_name: str | None,
    ephe_path: str | Path,
) -> dict[str, Any] | None:
    if birth_hour is None or birth_minute is None or latitude is None or longitude is None or not timezone_name:
        return None
    try:
        t_info = convert_local_to_utc_and_jd(
            birth_date.year, birth_date.month, birth_date.day,
            int(birth_hour), int(birth_minute), timezone_name,
        )
        chart = calculate_chart(
            jd_ut=t_info["jd_ut"],
            latitude=float(latitude),
            longitude=float(longitude),
            house_system="P",
            ephe_path=ephe_path,
            include_chiron=False,
            include_pholus=False,
            include_lilith=False,
            include_aspects=False,
        )
        sun_house = int(chart["planets"][0]["geometric_house"])
        is_day_chart = 7 <= sun_house <= 12
        elem_counts = {"Feuer": 0, "Erde": 0, "Luft": 0, "Wasser": 0}
        sign_to_elem = {
            "Widder": "Feuer", "Löwe": "Feuer", "Schütze": "Feuer",
            "Stier": "Erde", "Jungfrau": "Erde", "Steinbock": "Erde",
            "Zwillinge": "Luft", "Waage": "Luft", "Wassermann": "Luft",
            "Krebs": "Wasser", "Skorpion": "Wasser", "Fische": "Wasser",
        }
        for p in chart["planets"][:7]:
            el = sign_to_elem.get(p["sign"])
            if el:
                elem_counts[el] += 1
        dom_elem = max(elem_counts, key=lambda k: elem_counts[k])
        return {
            "sect": "Taggeburt (Diurnal)" if is_day_chart else "Nachtgeburt (Nocturnal)",
            "sun_house": sun_house,
            "dominant_element": dom_elem,
            "reflection": (
                "Die Sonne über dem Horizont (Taggeburt) spiegelt klassisch eine nach außen gerichtete Tageslicht-Orientierung."
                if is_day_chart
                else "Die Sonne unter dem Horizont (Nachtgeburt) korrespondiert traditionell mit stärkerer Dämmerungs- und Innenraum-Sensibilität."
            ),
        }
    except Exception:
        return None


def calculate_biorhythm_chrono(
    birth_day: int,
    birth_month: int,
    birth_year: int,
    target_date: str | None = None,
    include_secondary: bool = False,
    partner_day: int | None = None,
    partner_month: int | None = None,
    partner_year: int | None = None,
    chronotype_preset: str | None = "bear",
    chronotype_answers: list[int] | None = None,
    birth_hour: int | None = None,
    birth_minute: int | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    timezone_name: str | None = None,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet Biorhythmus-Sinuswellen (-7 bis +23 Tage), kritische Tage, Partner-Resonanz & Chronotyp."""
    b_date = date(int(birth_year), int(birth_month), int(birth_day))
    t_date = date.fromisoformat(target_date) if target_date else date.today()
    delta_days = (t_date - b_date).days

    active_cycles = list(PRIMARY_CYCLES) + (list(SECONDARY_CYCLES) if include_secondary else [])
    today_cycles = _evaluate_cycles_for_day(delta_days, active_cycles)

    critical_today = [c for c in today_cycles if c["is_critical"]]
    avg_primary = round(sum(c["value_pct"] for c in today_cycles[:4]) / 4.0, 1)

    # 31-Tage-Serie: -7 .. +23 relativ zum Zieldatum
    series_31d: list[dict[str, Any]] = []
    power_days: list[dict[str, Any]] = []
    upcoming_critical: list[dict[str, Any]] = []

    for offset in range(-7, 24):
        d_val = delta_days + offset
        d_cal = date.fromordinal(t_date.toordinal() + offset)
        evals = _evaluate_cycles_for_day(d_val, active_cycles)
        row: dict[str, Any] = {
            "offset": offset,
            "date": d_cal.isoformat(),
            "day_label": f"{d_cal.day:02d}.{d_cal.month:02d}",
            "values": {e["key"]: e["value_pct"] for e in evals},
            "critical_keys": [e["key"] for e in evals if e["is_critical"]],
        }
        series_31d.append(row)

        if offset >= 0:
            prim_evals = evals[:4]
            highs = [e["name"] for e in prim_evals if e["value_pct"] >= 50.0]
            if len(highs) >= 3:
                power_days.append({
                    "date": d_cal.isoformat(),
                    "score": round(sum(e["value_pct"] for e in prim_evals) / 4.0, 1),
                    "high_cycles": highs,
                })
            crits = [e["name"] for e in prim_evals if e["is_critical"]]
            if crits:
                upcoming_critical.append({
                    "date": d_cal.isoformat(),
                    "cycles": crits,
                    "count": len(crits),
                })

    partner_res = None
    if partner_day and partner_month and partner_year:
        p_date = date(int(partner_year), int(partner_month), int(partner_day))
        partner_res = _partner_compatibility(delta_days, p_date, t_date)

    chrono = _score_chronotype(chronotype_preset, chronotype_answers)
    astro_sect = _compute_astro_sect_bridge(
        b_date, birth_hour, birth_minute, latitude, longitude, timezone_name, ephe_path,
    )

    return {
        "birth_date": b_date.isoformat(),
        "target_date": t_date.isoformat(),
        "days_lived": delta_days,
        "include_secondary": bool(include_secondary),
        "today_cycles": today_cycles,
        "overall_primary_pct": avg_primary,
        "critical_today": critical_today,
        "critical_count": len(critical_today),
        "series_31d": series_31d,
        "power_days": power_days[:6],
        "upcoming_critical": upcoming_critical[:8],
        "partner_compatibility": partner_res,
        "chronobiology": chrono,
        "astro_sect": astro_sect,
        "scientific_note": (
            "Chronobiologie (Chronotypen, DLMO & zirkadiane Leistungsfenster) basiert auf evidenzbasierter Schlafforschung. "
            "Der klassische Biorhythmus (23/28/33/38 Tage nach Fliess/Swoboda/Teltscher) dient als symbolisches Reflexions- und Gesprächsmodell."
        ),
    }
