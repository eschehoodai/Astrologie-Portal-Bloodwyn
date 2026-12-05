"""Säule 4 Engine: Vastu Shastra · Vastu Purusha Mandala (9 Zonen, Kompass & Konflikt-Audit)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

VASTU_PATH = Path(__file__).resolve().parent.parent / "data" / "vastu_data.json"
_VASTU_CACHE: dict[str, Any] | None = None

_SECTOR_ANGLES: tuple[tuple[str, float, float], ...] = (
    ("N", 337.5, 22.5),
    ("NO", 22.5, 67.5),
    ("O", 67.5, 112.5),
    ("SO", 112.5, 157.5),
    ("S", 157.5, 202.5),
    ("SW", 202.5, 247.5),
    ("W", 247.5, 292.5),
    ("NW", 292.5, 337.5),
)


def load_vastu_data() -> dict[str, Any]:
    global _VASTU_CACHE
    if _VASTU_CACHE is None:
        _VASTU_CACHE = json.loads(VASTU_PATH.read_text(encoding="utf-8"))
    return _VASTU_CACHE


def compass_degree_to_zone(deg: float) -> str:
    d = float(deg) % 360.0
    if d >= 337.5 or d < 22.5:
        return "N"
    for z, lo, hi in _SECTOR_ANGLES[1:]:
        if lo <= d < hi:
            return z
    return "N"


def calculate_vastu(
    entrance_deg: float = 45.0,
    rooms_by_zone: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Bewertet einen realen Grundriss auf dem 3×3 Vastu Purusha Mandala inkl. Remedies."""
    data = load_vastu_data()
    room_types = data["room_types"]
    remedies = data["remedies"]
    raw_rooms = rooms_by_zone or {}

    ent_deg = round(float(entrance_deg) % 360.0, 1)
    entrance_zone = compass_degree_to_zone(ent_deg)

    zone_audit: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    strengths: list[str] = []
    elem_counts: Counter[str] = Counter()
    score = 78

    for z_meta in data["directions_3x3"]:
        z_code = z_meta["zone"]
        r_key = str(raw_rooms.get(z_code, "leer")).strip().lower()
        if r_key not in room_types:
            r_key = "leer"
        r_meta = room_types[r_key]
        elem_counts[z_meta["element"].split("/")[0].strip()] += 1

        status = "neutral"
        note = "Ausgeglichene Zonen-Nutzung."

        if r_key in z_meta["ideal_rooms"]:
            status = "optimal"
            score += 4
            note = f"Sehr günstig: {r_meta['label']} stärkt {z_meta['label']}."
            if r_key != "leer":
                strengths.append(f"{r_meta['label']} im {z_meta['label']} (ideal)")
        elif r_key in z_meta["avoid_rooms"]:
            status = "konflikt"
            score -= 12
            rem_key = f"{r_key}_{z_code}"
            if z_code == "C" and r_key != "bad":
                rem_key = "heavy_C"
            rem_text = remedies.get(rem_key, "Zone hell, ordentlich und frei von unnötiger Schwere halten.")
            note = f"Spannungsfeld: {r_meta['label']} passt energetisch nicht optimal nach {z_code}."
            conflicts.append(
                {
                    "zone": z_code,
                    "zone_label": z_meta["label"],
                    "room": r_meta["label"],
                    "severity": "Hoch" if z_code in ("NO", "C", "SW") else "Mittel",
                    "issue": note,
                    "remedy": rem_text,
                }
            )

        zone_audit.append(
            {
                "zone": z_code,
                "label": z_meta["label"],
                "element": z_meta["element"],
                "planet": z_meta["planet"],
                "deity": z_meta["deity"],
                "color": z_meta["color"],
                "quality": z_meta["quality"],
                "room_key": r_key,
                "room_label": r_meta["label"],
                "status": status,
                "note": note,
                "is_compass_entrance": z_code == entrance_zone,
            }
        )

    # Eingangs-Kompass extra bewerten
    if entrance_zone in ("NO", "N", "O"):
        score += 8
        strengths.insert(0, f"Haupteingang im {entrance_zone} ({ent_deg}°): optimaler Prana-/Lichteinfall")
    elif entrance_zone in ("S", "SW"):
        score -= 10
        conflicts.append(
            {
                "zone": entrance_zone,
                "zone_label": f"Kompass-Eingang {entrance_zone} ({ent_deg}°)",
                "room": "Haupteingang",
                "severity": "Mittel",
                "issue": "Süd- oder Südwest-Eingang bündelt starke Erd-/Feuer-Schwere an der Schwelle.",
                "remedy": remedies["eingang_S_SW"],
            }
        )

    final_score = max(15, min(99, int(round(score))))
    rating = (
        "Hochharmonisch" if final_score >= 82
        else "Gut balanciert" if final_score >= 65
        else "Ausgleich empfohlen"
    )

    return {
        "system": "vastu",
        "system_name": "Vastu Shastra · Vastu Purusha Mandala",
        "disclaimer": data["meta"]["disclaimer"],
        "entrance_deg": ent_deg,
        "entrance_zone": entrance_zone,
        "harmony_score": final_score,
        "rating": rating,
        "zone_audit": zone_audit,
        "conflicts": conflicts,
        "strengths": strengths[:6],
        "panchabhuta_elements": dict(elem_counts),
    }
