"""Zentrale Aspekt- & Aspektfiguren-Engine mit konfigurierbaren Orben-Profilen."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Any

from src.astro_math import angular_distance


@dataclass(frozen=True)
class AspectSpec:
    key: str
    name_de: str
    symbol: str
    angle: float
    is_major: bool
    huber_color: str  # rot | blau | gruen | gelb
    nature: str


ASPECT_SPECS: tuple[AspectSpec, ...] = (
    AspectSpec("conjunction", "Konjunktion", "☌", 0.0, True, "gelb", "Verschmelzung / Fokus"),
    AspectSpec("sextile", "Sextil", "⚹", 60.0, True, "blau", "Gelegenheit / Fluss"),
    AspectSpec("square", "Quadrat", "□", 90.0, True, "rot", "Spannung / Antrieb"),
    AspectSpec("trine", "Trigon", "△", 120.0, True, "blau", "Harmonie / Talent"),
    AspectSpec("opposition", "Opposition", "☍", 180.0, True, "rot", "Polarität / Gegenüber"),
    AspectSpec("semisextile", "Halbsextil", "⚺", 30.0, False, "gruen", "Lernimpuls / Nachbarschaft"),
    AspectSpec("semisquare", "Halbquadrat", "∠", 45.0, False, "rot", "Reibung / Feinschliff"),
    AspectSpec("sesquiquadrate", "Anderthalbquadrat", "⚼", 135.0, False, "rot", "Innere Unruhe / Druck"),
    AspectSpec("quincunx", "Quinkunx", "⚻", 150.0, False, "gruen", "Anpassung / Bewusstseins-Sehnsucht"),
)

ASPECT_BY_KEY: dict[str, AspectSpec] = {spec.key: spec for spec in ASPECT_SPECS}

LUMINARIES = {"sun", "moon"}
ANGLES = {"ac", "mc", "dc", "ic"}
PERSONAL_PLANETS = {"mercury", "venus", "mars"}
SOCIAL_PLANETS = {"jupiter", "saturn"}
TRANSPERSONAL_PLANETS = {"uranus", "neptune", "pluto"}
AUXILIARY_POINTS = {"true_node", "south_node", "chiron", "lilith", "pholus"}
CORE_PATTERN_KEYS = LUMINARIES | PERSONAL_PLANETS | SOCIAL_PLANETS | TRANSPERSONAL_PLANETS

ANGLE_ORBS: dict[str, float] = {
    "conjunction": 5.0,
    "opposition": 5.0,
    "square": 4.5,
    "trine": 4.5,
    "sextile": 3.5,
}

ASPECT_PRIORITY_BASE: dict[str, float] = {
    "conjunction": 54.0,
    "opposition": 50.0,
    "square": 48.0,
    "trine": 42.0,
    "sextile": 38.0,
    "quincunx": 18.0,
    "semisquare": 14.0,
    "sesquiquadrate": 14.0,
    "semisextile": 10.0,
}

# Basis-Orben je Profil und Aspekt
ORB_PROFILES: dict[str, dict[str, float]] = {
    "western": {
        "conjunction": 8.0,
        "opposition": 8.0,
        "trine": 7.0,
        "square": 7.0,
        "sextile": 5.5,
        "quincunx": 2.5,
        "semisextile": 2.0,
        "semisquare": 2.0,
        "sesquiquadrate": 2.0,
    },
    "traditional": {
        "conjunction": 8.0,
        "opposition": 8.0,
        "trine": 7.0,
        "square": 7.0,
        "sextile": 6.0,
    },
    "psychological": {
        "conjunction": 8.5,
        "opposition": 8.0,
        "trine": 7.5,
        "square": 7.5,
        "sextile": 5.5,
        "quincunx": 3.0,
        "semisextile": 2.0,
        "semisquare": 2.0,
        "sesquiquadrate": 2.0,
    },
    "huber": {
        "conjunction": 7.5,
        "opposition": 7.0,
        "trine": 6.5,
        "square": 6.0,
        "sextile": 5.0,
        "quincunx": 3.0,
        "semisextile": 2.5,
    },
    "uranian": {
        "conjunction": 1.5,
        "opposition": 1.5,
        "trine": 1.5,
        "square": 1.5,
        "sextile": 1.0,
        "quincunx": 1.0,
        "semisextile": 1.0,
        "semisquare": 1.5,
        "sesquiquadrate": 1.5,
    },
    "transit": {
        "conjunction": 2.5,
        "opposition": 2.5,
        "trine": 2.5,
        "square": 2.5,
        "sextile": 2.0,
        "quincunx": 1.5,
        "semisextile": 1.0,
        "semisquare": 1.0,
        "sesquiquadrate": 1.0,
    },
    "progression": {
        "conjunction": 1.5,
        "opposition": 1.5,
        "trine": 1.5,
        "square": 1.5,
        "sextile": 1.2,
        "quincunx": 1.0,
    },
    "synastry": {
        "conjunction": 6.0,
        "opposition": 6.0,
        "trine": 5.5,
        "square": 5.5,
        "sextile": 4.0,
        "quincunx": 2.0,
        "semisextile": 1.5,
        "semisquare": 1.5,
        "sesquiquadrate": 1.5,
    },
}


def _effective_orb(profile: str, aspect_key: str, key_a: str, key_b: str) -> float | None:
    if key_a in ANGLES and key_b in ANGLES:
        return None
    if key_a in ANGLES or key_b in ANGLES:
        base_angle = ANGLE_ORBS.get(aspect_key)
        if base_angle is None:
            return None
        lum_bonus = 1.0 if (key_a in LUMINARIES or key_b in LUMINARIES) and aspect_key in ("conjunction", "opposition") else 0.0
        return base_angle + lum_bonus

    table = ORB_PROFILES.get(profile, ORB_PROFILES["western"])
    base = table.get(aspect_key)
    if base is None:
        return None
    if profile == "uranian":
        return base
    if key_a in AUXILIARY_POINTS or key_b in AUXILIARY_POINTS:
        if aspect_key not in ("conjunction", "opposition", "square", "trine", "sextile", "quincunx"):
            return None
        strict_aux = key_a in ("pholus", "lilith") or key_b in ("pholus", "lilith")
        aux_cap = 2.0 if strict_aux else 3.5
        return min(base, aux_cap)

    bonus = 0.0
    if key_a in LUMINARIES or key_b in LUMINARIES:
        bonus = 1.0 if aspect_key in ("conjunction", "opposition", "trine", "square") else 0.5
    elif key_a not in PERSONAL_PLANETS and key_b not in PERSONAL_PLANETS and profile == "huber":
        bonus = -1.0
    return max(0.5, base + bonus)


def _body_weight(key: str) -> float:
    if key in LUMINARIES:
        return 16.0
    if key in ANGLES:
        return 14.0
    if key in PERSONAL_PLANETS:
        return 11.0
    if key in SOCIAL_PLANETS:
        return 7.5
    if key in TRANSPERSONAL_PLANETS:
        return 4.0
    return 1.5


def _aspect_priority_score(
    spec: AspectSpec,
    orb: float,
    max_orb: float,
    key_a: str,
    key_b: str,
    is_applying: bool,
) -> float:
    base = ASPECT_PRIORITY_BASE.get(spec.key, 12.0)
    body_score = _body_weight(key_a) + _body_weight(key_b)
    tightness = max(0.0, 1.0 - (orb / max(max_orb, 0.1))) * 18.0
    applying_bonus = 2.0 if is_applying else 0.0

    penalty = 0.0
    if key_a in TRANSPERSONAL_PLANETS and key_b in TRANSPERSONAL_PLANETS:
        penalty += 16.0
    if key_a in AUXILIARY_POINTS and key_b in AUXILIARY_POINTS:
        penalty += 22.0
    elif key_a in ("pholus", "lilith") or key_b in ("pholus", "lilith"):
        penalty += 15.0
    elif key_a in AUXILIARY_POINTS or key_b in AUXILIARY_POINTS:
        penalty += 9.0
    if (key_a in AUXILIARY_POINTS or key_b in AUXILIARY_POINTS) and not spec.is_major:
        penalty += 6.0

    return round(base + body_score + tightness + applying_bonus - penalty, 2)


def _motion_state(lon_a: float, speed_a: float, lon_b: float, speed_b: float, target_angle: float) -> str:
    orb_now = abs(angular_distance(lon_a, lon_b) - target_angle)
    if orb_now < 0.1:
        return "exact"
    dt = 0.01  # ~14 Minuten Vorschau
    orb_next = abs(angular_distance(lon_a + speed_a * dt, lon_b + speed_b * dt) - target_angle)
    return "applying" if orb_next < orb_now else "separating"


def detect_aspect_patterns(
    aspects: list[dict[str, Any]],
    points_by_key: dict[str, dict[str, Any]],
    *,
    core_only: bool = True,
) -> list[dict[str, Any]]:
    """Erkennt astrologische Aspektfiguren über Graphensuche (dedupliziert).

    Bei ``core_only=True`` (Standard) werden Figuren nur aus den 10 Hauptplaneten
    (Sonne bis Pluto) gebildet, um Figuren-Inflation durch Chiron/Lilith/Pholus
    zu vermeiden.
    """
    present_core = [k for k in points_by_key if k in CORE_PATTERN_KEYS]
    if core_only and len(present_core) >= 3:
        allowed_keys = set(present_core)
        scope = "core"
    else:
        allowed_keys = {k for k in points_by_key if k not in ANGLES}
        scope = "extended"

    adj: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for asp in aspects:
        a = asp["planet_a_key"]
        b = asp["planet_b_key"]
        if a not in allowed_keys or b not in allowed_keys:
            continue
        t = asp["type"]
        adj[t][a].add(b)
        adj[t][b].add(a)

    patterns: list[dict[str, Any]] = []
    seen_signatures: set[tuple[str, tuple[str, ...]]] = set()

    def _add(ptype: str, color: str, nodes: tuple[str, ...], apex: str | None, desc: str) -> None:
        sig = (ptype, tuple(sorted(nodes)))
        if sig in seen_signatures:
            return
        seen_signatures.add(sig)
        names = [points_by_key[k]["name"] for k in nodes if k in points_by_key]
        patterns.append(
            {
                "type": ptype,
                "huber_color": color,
                "scope": scope,
                "planets": list(nodes),
                "planet_keys": list(nodes),
                "planet_names": names,
                "apex": apex,
                "apex_name": points_by_key[apex]["name"] if apex and apex in points_by_key else None,
                "description": desc,
            }
        )

    all_keys = sorted(allowed_keys)

    # 1. Großes Trigon (3x Trigon) & Drache (Kite)
    grand_trines: list[tuple[str, str, str]] = []
    for a, b, c in combinations(all_keys, 3):
        if b in adj["trine"][a] and c in adj["trine"][a] and c in adj["trine"][b]:
            grand_trines.append((a, b, c))
            _add("Großes Trigon", "blau", (a, b, c), None, "Geschlossenes harmonisches Talent-Dreieck.")

    for a, b, c in grand_trines:
        tri_set = {a, b, c}
        for d in all_keys:
            if d in tri_set:
                continue
            for opp_target, s1, s2 in ((a, b, c), (b, a, c), (c, a, b)):
                if opp_target in adj["opposition"][d] and s1 in adj["sextile"][d] and s2 in adj["sextile"][d]:
                    _add("Drache (Kite)", "blau", (a, b, c, d), d, "Großes Trigon mit gerichteter Antriebsachse.")

    # 2. T-Quadrat (1x Opposition + 2x Quadrat zu Apex)
    for a, b in combinations(all_keys, 2):
        if b not in adj["opposition"][a]:
            continue
        for apex in all_keys:
            if apex in (a, b):
                continue
            if apex in adj["square"][a] and apex in adj["square"][b]:
                _add("T-Quadrat", "rot", (a, b, apex), apex, "Dynamisches Spannungsdreieck mit Fokus auf dem Apex.")

    # 3. Großes Kreuz (2x Opposition + 4x Quadrat)
    for a, b, c, d in combinations(all_keys, 4):
        pairs = ((a, b, c, d), (a, c, b, d), (a, d, b, c))
        for p1, p2, q1, q2 in pairs:
            if (
                p2 in adj["opposition"][p1]
                and q2 in adj["opposition"][q1]
                and q1 in adj["square"][p1]
                and q2 in adj["square"][p1]
                and q1 in adj["square"][p2]
                and q2 in adj["square"][p2]
            ):
                _add("Großes Kreuz", "rot", (a, b, c, d), None, "Vierfache Spannungs- und Belastungsfigur mit hoher Durchsetzungskraft.")
                break

    # 4. Yod / Finger Gottes (1x Sextil + 2x Quinkunx zu Apex)
    for a, b in combinations(all_keys, 2):
        if b not in adj["sextile"][a]:
            continue
        for apex in all_keys:
            if apex in (a, b):
                continue
            if apex in adj["quincunx"][a] and apex in adj["quincunx"][b]:
                _add("Yod (Finger Gottes)", "gruen", (a, b, apex), apex, "Anpassungs- und Nachjustierungsfigur (1 Sextil + 2 Quinkunxe zum Fokuspunkt).")

    # 5. Lern-Dreieck (Huber: Rot [90/180] + Blau [60/120] + Grün [30/150])
    red_edges = {k: adj["square"][k] | adj["opposition"][k] for k in all_keys}
    blue_edges = {k: adj["trine"][k] | adj["sextile"][k] for k in all_keys}
    green_edges = {k: adj["quincunx"][k] | adj["semisextile"][k] for k in all_keys}
    for a, b, c in combinations(all_keys, 3):
        perms = ((a, b, c), (a, c, b), (b, a, c), (b, c, a), (c, a, b), (c, b, a))
        for x, y, z in perms:
            if y in red_edges[x] and z in blue_edges[y] and z in green_edges[x]:
                _add("Lern-Dreieck", "dreifarbig", (a, b, c), None, "Huber-Entwicklungsdreieck aus Spannung (Rot), Lösung (Blau) und Erkenntnis (Grün).")
                break

    return patterns


def calculate_aspects(
    points: list[dict[str, Any]],
    profile: str = "western",
    include_minor: bool = True,
    core_patterns_only: bool = True,
) -> dict[str, Any]:
    """Berechnet Aspekte, Applikation/Separation, Prioritäts-Score, Huber-Farben und Aspektfiguren."""
    profile_key = profile if profile in ORB_PROFILES else "western"
    points_by_key = {p["key"]: p for p in points if "key" in p and "longitude" in p}

    found: list[dict[str, Any]] = []
    for pa, pb in combinations(points, 2):
        key_a = pa.get("key")
        key_b = pb.get("key")
        if not key_a or not key_b or key_a == key_b:
            continue

        lon_a = float(pa["longitude"])
        lon_b = float(pb["longitude"])
        speed_a = float(pa.get("speed", 0.0))
        speed_b = float(pb.get("speed", 0.0))
        dist = angular_distance(lon_a, lon_b)

        best_match: tuple[float, AspectSpec, float] | None = None
        for spec in ASPECT_SPECS:
            if not include_minor and not spec.is_major:
                continue
            max_orb = _effective_orb(profile_key, spec.key, key_a, key_b)
            if max_orb is None:
                continue
            orb = abs(dist - spec.angle)
            if orb <= max_orb:
                if best_match is None or orb < best_match[0]:
                    best_match = (orb, spec, max_orb)

        if best_match is None:
            continue

        orb, spec, max_orb = best_match
        involves_angle = key_a in ANGLES or key_b in ANGLES
        if involves_angle:
            motion = "static"
        else:
            motion = _motion_state(lon_a, speed_a, lon_b, speed_b, spec.angle)
        is_applying = motion in ("applying", "exact")
        priority_score = _aspect_priority_score(spec, orb, max_orb, key_a, key_b, is_applying)
        is_generational = key_a in TRANSPERSONAL_PLANETS and key_b in TRANSPERSONAL_PLANETS
        is_core_pair = (key_a in (CORE_PATTERN_KEYS | ANGLES)) and (key_b in (CORE_PATTERN_KEYS | ANGLES))

        found.append(
            {
                "planet_a_key": key_a,
                "planet_a": pa.get("name", key_a),
                "planet_a_symbol": pa.get("symbol", ""),
                "planet_b_key": key_b,
                "planet_b": pb.get("name", key_b),
                "planet_b_symbol": pb.get("symbol", ""),
                "type": spec.key,
                "name": spec.name_de,
                "symbol": spec.symbol,
                "angle": spec.angle,
                "exact_distance": round(dist, 4),
                "orb": round(orb, 3),
                "max_orb": round(max_orb, 2),
                "is_major": spec.is_major,
                "involves_angle": involves_angle,
                "is_generational": is_generational,
                "is_core_pair": is_core_pair,
                "priority_score": priority_score,
                "huber_color": spec.huber_color,
                "motion": motion,
                "is_applying": is_applying,
                "nature": spec.nature,
            }
        )

    found.sort(key=lambda item: (-item["priority_score"], item["orb"]))
    patterns = detect_aspect_patterns(found, points_by_key, core_only=core_patterns_only)

    counts_by_type: dict[str, int] = defaultdict(int)
    counts_by_color: dict[str, int] = {"rot": 0, "blau": 0, "gruen": 0, "gelb": 0}
    for asp in found:
        counts_by_type[asp["name"]] += 1
        counts_by_color[asp["huber_color"]] = counts_by_color.get(asp["huber_color"], 0) + 1

    return {
        "profile": profile_key,
        "total_aspects": len(found),
        "aspects": found,
        "patterns": patterns,
        "counts_by_type": dict(counts_by_type),
        "counts_by_color": counts_by_color,
    }


def calculate_cross_aspects(
    outer_points: list[dict[str, Any]],
    inner_points: list[dict[str, Any]],
    profile: str = "synastry",
    include_minor: bool = False,
    max_orb_override: float | None = None,
) -> dict[str, Any]:
    """Berechnet Kreuzaspekte zwischen zwei Horoskopen (z. B. Transit->Natal oder A<->B)."""
    profile_key = profile if profile in ORB_PROFILES else "synastry"
    found: list[dict[str, Any]] = []

    for po in outer_points:
        key_o = po.get("key")
        if not key_o or "longitude" not in po:
            continue
        lon_o = float(po["longitude"])
        spd_o = float(po.get("speed", 0.0))

        for pi in inner_points:
            key_i = pi.get("key")
            if not key_i or "longitude" not in pi:
                continue
            lon_i = float(pi["longitude"])
            spd_i = float(pi.get("speed", 0.0))
            dist = angular_distance(lon_o, lon_i)

            best_match: tuple[float, AspectSpec, float] | None = None
            for spec in ASPECT_SPECS:
                if not include_minor and not spec.is_major:
                    continue
                if max_orb_override is not None:
                    max_orb = float(max_orb_override)
                else:
                    max_orb = _effective_orb(profile_key, spec.key, key_o, key_i)
                    if max_orb is None:
                        continue
                    if profile_key in ("transit", "progression"):
                        # Für Transite/Progressionen kein großer Luminaries-Bonus, max +0.5°
                        base = ORB_PROFILES[profile_key].get(spec.key, max_orb)
                        max_orb = base + (0.5 if (key_o in LUMINARIES or key_i in LUMINARIES) else 0.0)
                orb = abs(dist - spec.angle)
                if orb <= max_orb:
                    if best_match is None or orb < best_match[0]:
                        best_match = (orb, spec, max_orb)

            if best_match is None:
                continue

            orb, spec, max_orb = best_match
            motion = _motion_state(lon_o, spd_o, lon_i, spd_i, spec.angle) if (spd_o != 0.0 or spd_i != 0.0) else "static"
            strength = round(max(0.0, 1.0 - (orb / max(max_orb, 0.1))) * 100.0, 1)
            found.append(
                {
                    "outer_key": key_o,
                    "outer_name": po.get("name", key_o),
                    "outer_symbol": po.get("symbol", ""),
                    "outer_longitude": round(lon_o, 4),
                    "inner_key": key_i,
                    "inner_name": pi.get("name", key_i),
                    "inner_symbol": pi.get("symbol", ""),
                    "inner_longitude": round(lon_i, 4),
                    "type": spec.key,
                    "name": spec.name_de,
                    "symbol": spec.symbol,
                    "angle": spec.angle,
                    "exact_distance": round(dist, 4),
                    "orb": round(orb, 3),
                    "max_orb": round(max_orb, 2),
                    "strength": strength,
                    "is_major": spec.is_major,
                    "huber_color": spec.huber_color,
                    "motion": motion,
                    "is_applying": motion in ("applying", "exact"),
                    "nature": spec.nature,
                }
            )

    found.sort(key=lambda item: (item["orb"], -item["strength"]))

    counts_by_type: dict[str, int] = defaultdict(int)
    counts_by_nature: dict[str, int] = defaultdict(int)
    for asp in found:
        counts_by_type[asp["name"]] += 1
        counts_by_nature[asp["nature"]] += 1

    return {
        "profile": profile_key,
        "total_aspects": len(found),
        "aspects": found,
        "counts_by_type": dict(counts_by_type),
        "counts_by_nature": dict(counts_by_nature),
    }
