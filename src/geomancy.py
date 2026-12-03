"""Westlich-Arabische Geomantie (Ilm al-Raml) — 16 Figuren, Schildchart, 12 Häuser & Via Puncti."""

from __future__ import annotations

import json
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Any

GEOMANCY_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "geomancy_figures.json"

SHIELD_ROLES = [
    "Mutter I", "Mutter II", "Mutter III", "Mutter IV",
    "Tochter I", "Tochter II", "Tochter III", "Tochter IV",
    "Nichte I (M1+M2)", "Nichte II (M3+M4)", "Nichte III (T1+T2)", "Nichte IV (T3+T4)",
    "Rechter Zeuge", "Linker Zeuge", "Richter (Judex)", "Versöhner (Reconciler)",
]

ASPECT_FAVORABLE = {"Sechstel (Sextil)", "Gedritt (Trigon)", "Konjunktion"}


@lru_cache(maxsize=1)
def _load_geomancy_data() -> dict[str, Any]:
    with GEOMANCY_DATA_PATH.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    data["_by_bits"] = {f["bits"]: f for f in data["figures"]}
    return data


def _add_figures(fig_a: list[int], fig_b: list[int]) -> list[int]:
    """Klassische geomantische Addition mod 2: gerade Summe -> 2 Punkte, ungerade -> 1 Punkt."""
    return [1 if (a + b) % 2 == 1 else 2 for a, b in zip(fig_a, fig_b)]


def _bits_str(lines: list[int]) -> str:
    return "".join(str(x) for x in lines)


def _trace_via_puncti(shield_lines: list[list[int]]) -> list[int]:
    """Verfolgt den Weg des Punktes (Via Puncti) vom Richter rückwärts über die Zeugen zu den Nichten/Müttern."""
    judge_head = shield_lines[14][0]
    path = [15]  # 1-basierter Index (15 = Richter)
    if judge_head == shield_lines[12][0]:
        path.append(13)  # Rechter Zeuge
        if judge_head == shield_lines[8][0]:
            path.append(9)
            if judge_head == shield_lines[0][0]:
                path.append(1)
            if judge_head == shield_lines[1][0]:
                path.append(2)
        if judge_head == shield_lines[9][0]:
            path.append(10)
            if judge_head == shield_lines[2][0]:
                path.append(3)
            if judge_head == shield_lines[3][0]:
                path.append(4)
    if judge_head == shield_lines[13][0]:
        path.append(14)  # Linker Zeuge
        if judge_head == shield_lines[10][0]:
            path.append(11)
            if judge_head == shield_lines[4][0]:
                path.append(5)
            if judge_head == shield_lines[5][0]:
                path.append(6)
        if judge_head == shield_lines[11][0]:
            path.append(12)
            if judge_head == shield_lines[6][0]:
                path.append(7)
            if judge_head == shield_lines[7][0]:
                path.append(8)
    return path


def _analyze_perfection(houses_figs: list[dict[str, Any]], quesited_house: int) -> dict[str, Any]:
    """Prüft die klassische 12-Häuser-Perfektion zwischen Haus 1 (Querent) und Fragehaus (Quesited)."""
    h1 = houses_figs[0]
    hq = houses_figs[quesited_house - 1]
    h1_bits = h1["bits"]
    hq_bits = hq["bits"]

    if h1_bits == hq_bits:
        return {
            "type": "Okkupation (Identische Figur)",
            "favorable": True,
            "summary": f"Haus 1 und Haus {quesited_house} tragen beide „{h1['name_de']}“ — unmittelbare Übereinstimmung.",
        }

    # Konjunktion / Bewegung: Figur aus Haus 1 erscheint im Nachbarhaus des Fragehauses oder umgekehrt
    left_nb = houses_figs[(quesited_house - 2) % 12]["bits"]
    right_nb = houses_figs[quesited_house % 12]["bits"]
    if h1_bits in (left_nb, right_nb):
        return {
            "type": "Konjunktion (Direkte Annäherung)",
            "favorable": True,
            "summary": f"Die Figur des Fragestellers ({h1['name_de']}) rückt unmittelbar neben Haus {quesited_house} vor.",
        }

    # Mutation / Translation: Beide Figuren erscheinen nebeneinander im Chart
    for idx in range(12):
        nxt = (idx + 1) % 12
        if {houses_figs[idx]["bits"], houses_figs[nxt]["bits"]} == {h1_bits, hq_bits}:
            return {
                "type": "Mutation (Verbindung im Chart)",
                "favorable": True,
                "summary": f"„{h1['name_de']}“ und „{hq['name_de']}“ begegnen sich direkt in Haus {idx + 1} & {nxt + 1}.",
            }

    # Haus-Aspekt zwischen Haus 1 und Fragehaus
    dist = (quesited_house - 1) % 12
    if dist in (2, 10):
        return {
            "type": "Sextil-Aspekt (Förderliche Öffnung)",
            "favorable": True,
            "summary": f"Haus {quesited_house} steht im harmonischen Sextil zu Haus 1 — sanfte, offene Entwicklung.",
        }
    if dist in (4, 8):
        return {
            "type": "Trigon-Aspekt (Starker Fluss)",
            "favorable": True,
            "summary": f"Haus {quesited_house} steht im Trigon zu Haus 1 — natürlicher Rückenwind.",
        }
    if dist in (3, 9):
        return {
            "type": "Quadrat-Aspekt (Reibung & Einsatz)",
            "favorable": False,
            "summary": f"Haus {quesited_house} steht im Quadrat zu Haus 1 — Erfüllung erfordert bewusste Arbeit an Hürden.",
        }
    if dist == 6:
        return {
            "type": "Opposition (Gegensatz / Klärung)",
            "favorable": False,
            "summary": f"Haus {quesited_house} liegt Haus 1 genau gegenüber — Spannung oder Entscheidung zwischen zwei Polen.",
        }
    return {
        "type": "Inkonjunkt (Indirekter Weg)",
        "favorable": False,
        "summary": f"Kein direkter Aspekt zwischen Haus 1 und Haus {quesited_house} — der Richter (Judex) weist die Richtung.",
    }


def calculate_geomancy(
    rows: list[int] | None = None,
    question: str = "",
    question_house: int = 7,
) -> dict[str, Any]:
    """Berechnet ein vollständiges geomantisches Schildchart (16 Positionen) + 12-Häuser-Rad."""
    data = _load_geomancy_data()
    by_bits = data["_by_bits"]

    q_house = int(question_house)
    if q_house < 1 or q_house > 12:
        raise ValueError("Fragehaus muss zwischen 1 und 12 liegen.")

    rng = secrets.SystemRandom()
    if rows is not None:
        if len(rows) != 16 or any(int(r) < 1 for r in rows):
            raise ValueError("Es müssen genau 16 punktierte Reihen (je >= 1 Punkt) übergeben werden.")
        clean_rows = [int(r) for r in rows]
        cast_mode = "Interaktive 16-Reihen-Punktierung"
    else:
        clean_rows = [rng.randint(5, 16) for _ in range(16)]
        cast_mode = "Sofort-Wurf im Sand (16 zufällige Reihen)"

    # 4 Mütter (je 4 Linien: ungerade = 1 Punkt, gerade = 2 Punkte)
    mothers: list[list[int]] = []
    for m_idx in range(4):
        chunk = clean_rows[m_idx * 4 : (m_idx + 1) * 4]
        mothers.append([1 if v % 2 == 1 else 2 for v in chunk])

    # 4 Töchter durch Zeilen-Transposition der 4 Mütter
    daughters: list[list[int]] = [
        [mothers[0][line_i], mothers[1][line_i], mothers[2][line_i], mothers[3][line_i]]
        for line_i in range(4)
    ]

    # 4 Nichten (9..12)
    niece_1 = _add_figures(mothers[0], mothers[1])
    niece_2 = _add_figures(mothers[2], mothers[3])
    niece_3 = _add_figures(daughters[0], daughters[1])
    niece_4 = _add_figures(daughters[2], daughters[3])
    nieces = [niece_1, niece_2, niece_3, niece_4]

    # 2 Zeugen (13..14)
    right_witness = _add_figures(niece_1, niece_2)
    left_witness = _add_figures(niece_3, niece_4)

    # Richter (15) & Versöhner (16 = Richter + Mutter I)
    judge = _add_figures(right_witness, left_witness)
    reconciler = _add_figures(judge, mothers[0])

    shield_lines = mothers + daughters + nieces + [right_witness, left_witness, judge, reconciler]

    shield: list[dict[str, Any]] = []
    for idx, lines in enumerate(shield_lines):
        bits = _bits_str(lines)
        fig = by_bits[bits]
        shield.append({
            "position": idx + 1,
            "role": SHIELD_ROLES[idx],
            "lines": lines,
            **fig,
        })

    # 12 Häuser entsprechen Position 1..12 im Schildchart (klassische Anordnung)
    houses: list[dict[str, Any]] = []
    for h_idx in range(12):
        h_meta = data["houses"][h_idx]
        fig = shield[h_idx]
        houses.append({
            "house": h_meta["house"],
            "house_name": h_meta["name"],
            "house_topic": h_meta["topic"],
            "is_question_house": h_meta["house"] == q_house,
            "figure": fig,
        })

    via_puncti = _trace_via_puncti(shield_lines)
    perfection = _analyze_perfection(shield[:12], q_house)

    return {
        "source": f"Ilm al-Raml · Westlich-Arabische Geomantie ({cast_mode})",
        "meta": data["meta"],
        "question": question.strip(),
        "question_house": q_house,
        "question_house_meta": data["houses"][q_house - 1],
        "rows": clean_rows,
        "shield": shield,
        "houses": houses,
        "right_witness": shield[12],
        "left_witness": shield[13],
        "judge": shield[14],
        "reconciler": shield[15],
        "via_puncti": via_puncti,
        "perfection": perfection,
    }
