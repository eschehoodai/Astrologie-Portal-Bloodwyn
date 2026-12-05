from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ENNEAGRAM_PATH = Path(__file__).resolve().parent.parent / "data" / "enneagram_data.json"
_ENN_CACHE: dict[str, Any] | None = None


def load_enneagram_data() -> dict[str, Any]:
    global _ENN_CACHE
    if _ENN_CACHE is None:
        _ENN_CACHE = json.loads(ENNEAGRAM_PATH.read_text(encoding="utf-8"))
    return _ENN_CACHE


def _neighbors(t: int) -> tuple[int, int]:
    """Links- und Rechtsnachbar im 1..9 Enneagramm-Kreis."""
    return (9 if t == 1 else t - 1, 1 if t == 9 else t + 1)


def calculate_enneagram(
    answers: dict[str, int] | None = None,
    direct_type: int | None = None,
    direct_wing: int | None = None,
    instinct: str = "SP",
) -> dict[str, Any]:
    """Berechnet Enneagramm-Typ, Flügel, Triade, Instinktvariante & Integrations-/Stresslinien."""
    data = load_enneagram_data()
    types_by_num = {int(t["number"]): t for t in data["types"]}

    inst_code = str(instinct or "SP").strip().upper()
    if inst_code not in data["instincts"]:
        inst_code = "SP"
    inst_meta = data["instincts"][inst_code]

    scores: dict[int, float] = {n: 0.0 for n in range(1, 10)}
    raw_answers = answers or {}

    if direct_type is not None and 1 <= int(direct_type) <= 9:
        mode = "direct"
        main_num = int(direct_type)
        w1, w2 = _neighbors(main_num)
        if direct_wing is not None and int(direct_wing) in (w1, w2):
            wing_num = int(direct_wing)
        else:
            wing_num = w1
        main_meta = types_by_num[main_num]
        for n in range(1, 10):
            if n == main_num:
                scores[n] = 10.0
            elif n == wing_num:
                scores[n] = 7.5
            elif n in (main_meta["integration_to"], main_meta["stress_to"]):
                scores[n] = 5.5
            else:
                scores[n] = 3.5
    else:
        mode = "questionnaire"
        counts = {n: 0 for n in range(1, 10)}
        for q in data["questions"]:
            qid = q["id"]
            tnum = int(q["type"])
            val = raw_answers.get(qid, 3)
            try:
                v = max(1, min(5, int(val)))
            except (TypeError, ValueError):
                v = 3
            scores[tnum] += float(v)
            counts[tnum] += 1
        main_num = max(range(1, 10), key=lambda n: (scores[n], -n))
        w1, w2 = _neighbors(main_num)
        wing_num = max((w1, w2), key=lambda n: (scores[n], -n))

    max_possible = 10.0
    all_scores = []
    for n in range(1, 10):
        tmeta = types_by_num[n]
        sc = round(scores[n], 1)
        all_scores.append(
            {
                "number": n,
                "name": tmeta["name"],
                "short": tmeta["short"],
                "triad": tmeta["triad"],
                "color": tmeta["color"],
                "score": sc,
                "percent": round((sc / max_possible) * 100.0, 1),
            }
        )

    main_meta = types_by_num[main_num]
    wing_meta = types_by_num[wing_num]
    int_meta = types_by_num[int(main_meta["integration_to"])]
    str_meta = types_by_num[int(main_meta["stress_to"])]

    triad_totals = {"Bauch / Instinkt": 0.0, "Herz / Gefühl": 0.0, "Kopf / Denken": 0.0}
    for row in all_scores:
        triad_totals[row["triad"]] += row["score"]
    t_sum = sum(triad_totals.values()) or 1.0
    triad_pct = {k: round((v / t_sum) * 100.0, 1) for k, v in triad_totals.items()}

    return {
        "system": "enneagram",
        "system_name": "Enneagramm · 9 Typen, Flügel & Instinkte",
        "mode": mode,
        "code": f"{main_num}w{wing_num} · {inst_code}",
        "main_type": main_meta,
        "wing_type": {
            "number": wing_num,
            "code": f"{main_num}w{wing_num}",
            "name": wing_meta["name"],
            "short": wing_meta["short"],
        },
        "instinct": inst_meta,
        "integration_type": {
            "number": int_meta["number"],
            "name": int_meta["name"],
            "short": int_meta["short"],
            "note": main_meta["growth_note"],
        },
        "stress_type": {
            "number": str_meta["number"],
            "name": str_meta["name"],
            "short": str_meta["short"],
            "note": main_meta["stress_note"],
        },
        "triad_percentages": triad_pct,
        "all_scores": all_scores,
        "questions": data["questions"],
    }
