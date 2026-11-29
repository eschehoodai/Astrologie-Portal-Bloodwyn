"""Keltische Baumastrologie (21 Baumzeichen nach Robert Graves / Paula Delsol)."""

from __future__ import annotations

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.ephemeris_setup import PROJECT_ROOT

CELTIC_PATH = PROJECT_ROOT / "data" / "celtic_trees.json"


@lru_cache(maxsize=1)
def load_celtic_trees() -> dict[str, Any]:
    """Lädt die 21 Baumzeichen aus data/celtic_trees.json."""
    return json.loads(CELTIC_PATH.read_text(encoding="utf-8"))


def _date_in_range(month: int, day: int, start: list[int], end: list[int]) -> bool:
    sm, sd = int(start[0]), int(start[1])
    em, ed = int(end[0]), int(end[1])
    cur = (month, day)
    if (sm, sd) <= (em, ed):
        return (sm, sd) <= cur <= (em, ed)
    return cur >= (sm, sd) or cur <= (em, ed)


def _format_ranges(ranges: list[dict[str, list[int]]]) -> str:
    return " & ".join(
        f"{r['start'][1]:02d}.{r['start'][0]:02d}.–{r['end'][1]:02d}.{r['end'][0]:02d}."
        if r["start"] != r["end"]
        else f"{r['start'][1]:02d}.{r['start'][0]:02d}."
        for r in ranges
    )


def calculate_celtic(day: int, month: int, year: int) -> dict[str, Any]:
    """Ordnet das Geburtsdatum einem der 21 keltischen Baumzeichen zu (inkl. Quellen-Transparenz)."""
    datetime(year, month, day)  # Kalenderprüfung inkl. Schaltjahr 29.02.
    data = load_celtic_trees()
    matched = None
    for tree in data["trees"]:
        if any(_date_in_range(month, day, r["start"], r["end"]) for r in tree["ranges"]):
            matched = tree
            break

    if matched is None:
        raise ValueError(f"Kein keltisches Baumzeichen für {day:02d}.{month:02d}. gefunden.")

    return {
        "source": "Keltischer Baumkreis nach Robert Graves / Paula Delsol (data/celtic_trees.json)",
        "historical_note": data["meta"]["historical_note"],
        "date_display": f"{day:02d}.{month:02d}.{year}",
        "tree": {
            "key": matched["key"],
            "name": matched["name"],
            "symbol": matched["symbol"],
            "type": matched["type"],
            "date_ranges_display": _format_ranges(matched["ranges"]),
            "element_quality": matched["element_quality"],
            "traits": matched["traits"],
            "strengths": matched["strengths"],
            "challenges": matched["challenges"],
            "summary": matched["summary"],
        },
    }
