"""Säule 2 Engine: Gene Keys (Hologenetisches Profil · 64 Schlüssel · 3 Sequenzen)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import swisseph as swe

from src.calculator import DEFAULT_EPHE_DIR
from src.ephemeris_setup import ensure_ephemeris_files
from src.human_design import _calc_13_points, find_design_jd

GENE_KEYS_PATH = Path(__file__).resolve().parent.parent / "data" / "gene_keys.json"
_GK_CACHE: dict[str, Any] | None = None


def load_gene_keys_data() -> dict[str, Any]:
    global _GK_CACHE
    if _GK_CACHE is None:
        _GK_CACHE = json.loads(GENE_KEYS_PATH.read_text(encoding="utf-8"))
    return _GK_CACHE


def _build_sphere(
    sphere_id: str,
    title: str,
    sequence: str,
    source_label: str,
    point: dict[str, Any],
    keys_by_num: dict[int, dict[str, Any]],
    lines_meta: dict[str, dict[str, str]],
) -> dict[str, Any]:
    gate = int(point["gate"])
    line = int(point["line"])
    gk = keys_by_num[gate]
    line_info = lines_meta[str(line)]
    seq_key = "activation" if sequence == "Aktivierung" else ("venus" if sequence == "Venus" else "pearl")
    return {
        "id": sphere_id,
        "title": title,
        "sequence": sequence,
        "source": source_label,
        "key": gate,
        "line": line,
        "label": f"{gate}.{line}",
        "shadow": gk["shadow"],
        "gift": gk["gift"],
        "siddhi": gk["siddhi"],
        "codon_ring": gk["codon_ring"],
        "partner_key": gk["partner"],
        "summary": gk["summary"],
        "line_theme": line_info["theme"],
        "line_focus": line_info[seq_key],
    }


def calculate_gene_keys(
    jd_ut: float,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das vollständige Hologenetische Profil (11 Sphären in 3 Sequenzen)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    actual_dir = next(iter(resolved.values())).parent
    swe.set_ephe_path(str(actual_dir))
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED

    design_jd = find_design_jd(float(jd_ut), flags)
    pers_pts = {p["key"]: p for p in _calc_13_points(float(jd_ut), flags)}
    des_pts = {p["key"]: p for p in _calc_13_points(design_jd, flags)}

    data = load_gene_keys_data()
    keys_by_num = {int(k["key"]): k for k in data["keys"]}
    lines_meta = data["lines"]

    activation = [
        _build_sphere("life_work", "Lebenswerk", "Aktivierung", "Persönlichkeit · Sonne", pers_pts["sun"], keys_by_num, lines_meta),
        _build_sphere("evolution", "Evolution", "Aktivierung", "Persönlichkeit · Erde", pers_pts["earth"], keys_by_num, lines_meta),
        _build_sphere("radiance", "Ausstrahlung", "Aktivierung", "Design · Sonne", des_pts["sun"], keys_by_num, lines_meta),
        _build_sphere("purpose", "Bestimmung", "Aktivierung", "Design · Erde", des_pts["earth"], keys_by_num, lines_meta),
    ]
    venus = [
        _build_sphere("attraction", "Anziehung", "Venus", "Design · Mond", des_pts["moon"], keys_by_num, lines_meta),
        _build_sphere("iq", "IQ (Verstand)", "Venus", "Persönlichkeit · Venus", pers_pts["venus"], keys_by_num, lines_meta),
        _build_sphere("eq", "EQ (Gefühl)", "Venus", "Persönlichkeit · Mars", pers_pts["mars"], keys_by_num, lines_meta),
        _build_sphere("sq", "SQ (Spiritualität)", "Venus", "Design · Venus", des_pts["venus"], keys_by_num, lines_meta),
        _build_sphere("core", "Kern / Berufung", "Venus", "Design · Mars", des_pts["mars"], keys_by_num, lines_meta),
    ]
    pearl = [
        _build_sphere("vocation", "Berufung", "Perle", "Design · Mars", des_pts["mars"], keys_by_num, lines_meta),
        _build_sphere("culture", "Kultur", "Perle", "Design · Jupiter", des_pts["jupiter"], keys_by_num, lines_meta),
        _build_sphere("brand", "Marke (Brand)", "Perle", "Persönlichkeit · Sonne", pers_pts["sun"], keys_by_num, lines_meta),
        _build_sphere("pearl", "Perle (Wohlstand)", "Perle", "Persönlichkeit · Jupiter", pers_pts["jupiter"], keys_by_num, lines_meta),
    ]

    all_spheres = {s["id"]: s for s in (activation + venus + pearl)}
    unique_rings = sorted({s["codon_ring"] for s in all_spheres.values()})

    return {
        "system": "gene_keys",
        "system_name": "Gene Keys · Hologenetisches Profil",
        "birth_jd_ut": round(float(jd_ut), 6),
        "design_jd_ut": round(float(design_jd), 6),
        "prime_gifts": [activation[0], activation[1], activation[2], activation[3]],
        "sequences": {
            "activation": {
                "title": "Aktivierungssequenz (Die 4 Ur-Gaben)",
                "color": "#6ea884",
                "theme": "Physische Lebenskraft, Berufung im Kern und innere Stabilität.",
                "spheres": activation,
            },
            "venus": {
                "title": "Venussequenz (Herzensöffnung & Beziehungen)",
                "color": "#c96876",
                "theme": "Emotionale Heilung, Beziehungsdynamik und Öffnung des Herzens.",
                "spheres": venus,
            },
            "pearl": {
                "title": "Perlensequenz (Wohlstand & Dienst am Ganzen)",
                "color": "#6b96c9",
                "theme": "Authentische Sichtbarkeit, Kultur, Berufung und fließende Fülle.",
                "spheres": pearl,
            },
        },
        "spheres_by_id": all_spheres,
        "codon_rings": unique_rings,
    }
