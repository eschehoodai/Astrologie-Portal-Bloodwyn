"""Human-Design-Berechnungs-Engine auf Basis von Swiss Ephemeris (88°-Sonnenbogen & Rave Mandala)."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

import swisseph as swe

from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files

# Kanonische 64-Tore-Sequenz des Rave Mandala ab 302.0° (2°00'00" Wassermann = Tor 41.1)
RAVE_MANDALA_GATES: tuple[int, ...] = (
    41, 19, 13, 49, 30, 55, 37, 63, 22, 36, 25, 17, 21, 51, 42, 3,
    27, 24, 2, 23, 8, 20, 16, 35, 45, 12, 15, 52, 39, 53, 62, 56,
    31, 33, 7, 4, 29, 59, 40, 64, 47, 6, 46, 18, 48, 57, 32, 50,
    28, 44, 1, 43, 14, 34, 9, 5, 26, 11, 10, 58, 38, 54, 61, 60,
)
MANDALA_START_DEG = 302.0  # 2°00'00" Wassermann (Rave New Year)
GATE_SPAN_DEG = 360.0 / 64.0  # 5.625°
LINE_SPAN_DEG = GATE_SPAN_DEG / 6.0  # 0.9375°

CENTERS: dict[str, dict[str, str]] = {
    "head": {"name": "Kopf (Krone)", "theme": "Inspiration, Mentale Fragen & Druck zum Verstehen"},
    "ajna": {"name": "Ajna (Verstand)", "theme": "Konzeptualisierung, Analyse & geistige Sicherheit"},
    "throat": {"name": "Kehle", "theme": "Ausdruck, Kommunikation & Manifestation in die Welt"},
    "g": {"name": "G-Zentrum (Selbst)", "theme": "Identität, Lebensrichtung & Liebe"},
    "heart": {"name": "Herz / Ego", "theme": "Willenskraft, Selbstwert & materielle Zusagen"},
    "spleen": {"name": "Milz", "theme": "Intuition, Instinkt, Gesundheit & Sicherheit im Jetzt"},
    "sacral": {"name": "Sakral", "theme": "Lebenskraft, Ausdauer, Bauchgefühl & Schöpferenergie"},
    "solar_plexus": {"name": "Solarplexus (Emotionen)", "theme": "Emotionale Welle, Tiefe & Leidenschaft"},
    "root": {"name": "Wurzel", "theme": "Antrieb, Adrenalin, Erdung & Zeitdruck"},
}

MOTOR_CENTERS = {"sacral", "heart", "solar_plexus", "root"}

# Alle 36 kanonischen Kanäle: (Tor A, Tor B, Zentrum A, Zentrum B, Deutscher Name)
CHANNELS: tuple[tuple[int, int, str, str, str], ...] = (
    (64, 47, "head", "ajna", "Abstraktion (Mentale Aktivität)"),
    (61, 24, "head", "ajna", "Bewusstheit (Denker)"),
    (63, 4, "head", "ajna", "Logik (Mentale Leichtigkeit)"),
    (17, 62, "ajna", "throat", "Akzeptanz (Organisation)"),
    (43, 23, "ajna", "throat", "Strukturierung (Individualität)"),
    (11, 56, "ajna", "throat", "Neugier (Suchender)"),
    (16, 48, "throat", "spleen", "Wellenlänge (Talent)"),
    (20, 57, "throat", "spleen", "Gehirnwelle (Durchdringende Bewusstheit)"),
    (20, 34, "throat", "sacral", "Charisma (Gedanken werden Tat)"),
    (20, 10, "throat", "g", "Erwachen (Verpflichtung höheren Prinzipien)"),
    (31, 7, "throat", "g", "Alpha (Führung zum Wohl aller)"),
    (8, 1, "throat", "g", "Inspiration (Kreatives Vorbild)"),
    (33, 13, "throat", "g", "Verlorener Sohn (Zeuge)"),
    (45, 21, "throat", "heart", "Geldlinie (Materialist)"),
    (12, 22, "throat", "solar_plexus", "Offenheit (Soziales Wesen)"),
    (35, 36, "throat", "solar_plexus", "Vergänglichkeit (Erfahrungsfülle)"),
    (10, 57, "g", "spleen", "Perfekte Form (Überleben)"),
    (10, 34, "g", "sacral", "Erforschung (Eigene Überzeugung)"),
    (2, 14, "g", "sacral", "Herzschlag (Hüter der Schlüssel)"),
    (46, 29, "g", "sacral", "Entdeckung (Erfolg durch Hingabe)"),
    (15, 5, "g", "sacral", "Rhythmus (Im Fluss sein)"),
    (25, 51, "g", "heart", "Initiation (Mut zum Ersten)"),
    (26, 44, "heart", "spleen", "Hingabe (Übermittler)"),
    (40, 37, "heart", "solar_plexus", "Gemeinschaft (Suche nach Zusammenhalt)"),
    (57, 34, "spleen", "sacral", "Kraft (Archetyp)"),
    (50, 27, "spleen", "sacral", "Bewahrung (Fürsorge)"),
    (32, 54, "spleen", "root", "Transformation (Antrieb)"),
    (28, 38, "spleen", "root", "Kampf (Sturheit & Sinn)"),
    (18, 58, "spleen", "root", "Urteil (Unersättliche Verbesserung)"),
    (59, 6, "sacral", "solar_plexus", "Intimität (Fokussierte Verbindung)"),
    (42, 53, "sacral", "root", "Reifung (Ausgewogene Entwicklung)"),
    (3, 60, "sacral", "root", "Mutation (Impuls für Neues)"),
    (9, 52, "sacral", "root", "Konzentration (Entschlossenheit)"),
    (49, 19, "solar_plexus", "root", "Synthese (Sensibilität)"),
    (55, 39, "solar_plexus", "root", "Emotionen (Stimmung)"),
    (30, 41, "solar_plexus", "root", "Erkennen (Fokussierte Energie)"),
)

PROFILES: dict[str, tuple[str, str]] = {
    "1/3": ("Forscher / Märtyrer", "Lernt durch tiefes Fundament und eigenes Ausprobieren im Leben."),
    "1/4": ("Forscher / Opportunist", "Verbindet fundiertes Wissen mit tragfähigen Netzwerken und Freundschaften."),
    "2/4": ("Eremit / Opportunist", "Braucht Rückzug für Naturtalente und blüht durch echte Beziehungen auf."),
    "2/5": ("Eremit / Ketzer", "Zieht sich gern zurück und wird gerufen, um praktische Lösungen zu liefern."),
    "3/5": ("Märtyrer / Ketzer", "Sammelt wertvolle Lebenserfahrung durch Experimente und hilft anderen pragmatisch."),
    "3/6": ("Märtyrer / Rollenvorbild", "Erlebt eine lebendige Lernphase, reift im Rückzug und wirkt später als Vorbild."),
    "4/6": ("Opportunist / Rollenvorbild", "Gestaltet über Beziehungen und wächst schrittweise in eine weise Vorbildrolle."),
    "4/1": ("Opportunist / Forscher", "Hat einen sehr eigenen, festen Lebensweg, getragen von Vertrauen und Basiswissen."),
    "5/1": ("Ketzer / Forscher", "Wird als Problemlöser gesehen und stützt sich auf gründliche Recherche."),
    "5/2": ("Ketzer / Eremit", "Bringt universelle Lösungen ein, braucht aber klare Rückzugsräume."),
    "6/2": ("Rollenvorbild / Eremit", "Durchläuft drei Lebensphasen und strahlt authentische Ruhe aus dem Rückzug aus."),
    "6/3": ("Rollenvorbild / Märtyrer", "Verbindet ständiges Entdecken mit tiefgreifender Lebensweisheit."),
}

TYPE_DETAILS: dict[str, dict[str, str]] = {
    "Generator": {
        "strategy": "Auf das Leben reagieren (Bauchgefühl abwarten)",
        "signature": "Zufriedenheit",
        "not_self": "Frustration",
        "summary": "Du besitzt ein starkes, nachhaltiges Sakralzentrum. Deine Energie fließt am besten, wenn du auf Impulse im Außen reagierst statt etwas zu erzwingen.",
    },
    "Manifestierender Generator": {
        "strategy": "Auf das Leben reagieren & dein Umfeld informieren",
        "signature": "Zufriedenheit & Frieden",
        "not_self": "Frustration & Zorn",
        "summary": "Du verbindest nachhaltige sakrale Lebensenergie mit schneller Umsetzungskraft. Du darfst vielseitig sein, Schritte überspringen und rasch ins Handeln kommen.",
    },
    "Manifestor": {
        "strategy": "Vor dem Handeln dein Umfeld informieren",
        "signature": "Frieden",
        "not_self": "Zorn",
        "summary": "Du hast eine kraftvolle, unabhängige Impulsenergie, um Neues anzustoßen. Wenn du andere rechtzeitig informierst, löst du Widerstände auf.",
    },
    "Projektor": {
        "strategy": "Auf Anerkennung und Einladung warten",
        "signature": "Erfolg",
        "not_self": "Verbitterung",
        "summary": "Du hast eine feine, durchdringende Wahrnehmung für Menschen und Systeme. Deine Stärke liegt im Begleiten, Lenken und Optimieren — nicht im Dauer-Arbeiten.",
    },
    "Reflektor": {
        "strategy": "Einen vollen Mondzyklus (ca. 28 Tage) abwarten",
        "signature": "Überraschung",
        "not_self": "Enttäuschung",
        "summary": "Alle deine Zentren sind offen — du bist ein sensibler Spiegel deiner Umgebung. Der richtige Ort und das richtige Umfeld sind für dein Wohlbefinden entscheidend.",
    },
}

HD_BODIES: tuple[tuple[str, int | None, str, str], ...] = (
    ("sun", swe.SUN, "Sonne", "☉"),
    ("earth", None, "Erde", "⊕"),
    ("north_node", swe.TRUE_NODE, "Nordknoten", "☊"),
    ("south_node", None, "Südknoten", "☋"),
    ("moon", swe.MOON, "Mond", "☽"),
    ("mercury", swe.MERCURY, "Merkur", "☿"),
    ("venus", swe.VENUS, "Venus", "♀"),
    ("mars", swe.MARS, "Mars", "♂"),
    ("jupiter", swe.JUPITER, "Jupiter", "♃"),
    ("saturn", swe.SATURN, "Saturn", "♄"),
    ("uranus", swe.URANUS, "Uranus", "♅"),
    ("neptune", swe.NEPTUNE, "Neptun", "♆"),
    ("pluto", swe.PLUTO, "Pluto", "♇"),
)


def _signed_angle_diff(lon_a: float, lon_b: float) -> float:
    """Vorzeichenbehaftete Winkeldifferenz (lon_a - lon_b) im Bereich [-180, +180)."""
    return ((lon_a - lon_b + 180.0) % 360.0) - 180.0


def find_design_jd(birth_jd: float, flags: int) -> float:
    """Berechnet per Bisektion exakt das Julianische Datum, an dem die Sonne 88° vor der Geburt stand."""
    sun_birth_lon = float(swe.calc_ut(birth_jd, swe.SUN, flags)[0][0]) % 360.0
    target_lon = (sun_birth_lon - 88.0) % 360.0

    # Grobe Schätzung: ~88 bis 89 Tage vorher (je nach Erdgeschwindigkeit 86–92 Tage)
    low = birth_jd - 94.0
    high = birth_jd - 82.0

    for _ in range(55):
        mid = 0.5 * (low + high)
        curr_lon = float(swe.calc_ut(mid, swe.SUN, flags)[0][0]) % 360.0
        diff = _signed_angle_diff(curr_lon, target_lon)
        if abs(diff) < 1e-8:
            return mid
        if diff < 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def longitude_to_gate_line(longitude: float) -> dict[str, Any]:
    """Ordnet eine tropische ekliptikale Länge exakt Tor (1–64), Linie (1–6), Farbe (1–6) & Ton (1–6) zu."""
    rel = (float(longitude) - MANDALA_START_DEG) % 360.0
    gate_idx = int(rel // GATE_SPAN_DEG) % 64
    gate = RAVE_MANDALA_GATES[gate_idx]

    in_gate = rel - gate_idx * GATE_SPAN_DEG
    line = min(6, int(in_gate // LINE_SPAN_DEG) + 1)

    in_line = in_gate - (line - 1) * LINE_SPAN_DEG
    color_span = LINE_SPAN_DEG / 6.0
    color = min(6, int(in_line // color_span) + 1)

    in_color = in_line - (color - 1) * color_span
    tone_span = color_span / 6.0
    tone = min(6, int(in_color // tone_span) + 1)

    return {
        "gate": gate,
        "line": line,
        "color": color,
        "tone": tone,
        "label": f"{gate}.{line}",
    }


def _calc_13_points(jd_ut: float, flags: int) -> list[dict[str, Any]]:
    raw_lons: dict[str, float] = {}
    for key, swe_id, _name, _sym in HD_BODIES:
        if swe_id is not None:
            vals, ret_flag = swe.calc_ut(jd_ut, swe_id, flags)
            if not (ret_flag & swe.FLG_SWIEPH):
                raise RuntimeError(f"FLG_SWIEPH nicht aktiv für Human Design ({key}).")
            raw_lons[key] = float(vals[0]) % 360.0

    raw_lons["earth"] = (raw_lons["sun"] + 180.0) % 360.0
    raw_lons["south_node"] = (raw_lons["north_node"] + 180.0) % 360.0

    points: list[dict[str, Any]] = []
    for key, _swe_id, name_de, symbol in HD_BODIES:
        lon = raw_lons[key]
        gl = longitude_to_gate_line(lon)
        points.append(
            {
                "key": key,
                "name": name_de,
                "symbol": symbol,
                "longitude": round(lon, 6),
                **gl,
            }
        )
    return points


def _connected_components(defined_centers: set[str], active_channels: list[dict[str, Any]]) -> list[set[str]]:
    adj: dict[str, set[str]] = {c: set() for c in defined_centers}
    for ch in active_channels:
        a, b = ch["center_a"], ch["center_b"]
        adj[a].add(b)
        adj[b].add(a)

    visited: set[str] = set()
    components: list[set[str]] = []
    for node in sorted(defined_centers):
        if node in visited:
            continue
        comp: set[str] = set()
        queue = deque([node])
        visited.add(node)
        while queue:
            cur = queue.popleft()
            comp.add(cur)
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        components.append(comp)
    return components


def _determine_type_and_authority(
    defined_centers: set[str],
    components: list[set[str]],
    active_channels: list[dict[str, Any]],
) -> tuple[str, str]:
    if not defined_centers:
        return "Reflektor", "Lunar (Mondzyklus)"

    throat_comp = next((c for c in components if "throat" in c), set())
    motor_connected_to_throat = bool(throat_comp & MOTOR_CENTERS)

    if "sacral" in defined_centers:
        hd_type = "Manifestierender Generator" if motor_connected_to_throat else "Generator"
    else:
        hd_type = "Manifestor" if motor_connected_to_throat else "Projektor"

    if "solar_plexus" in defined_centers:
        authority = "Emotional (Solarplexus)"
    elif "sacral" in defined_centers:
        authority = "Sakral (Bauchgefühl)"
    elif "spleen" in defined_centers:
        authority = "Milz (Intuition im Augenblick)"
    elif "heart" in defined_centers:
        has_45_21 = any({ch["gate_a"], ch["gate_b"]} == {45, 21} for ch in active_channels)
        authority = "Ego-Manifestiert (Herz)" if has_45_21 else "Ego-Projektiert (Herz)"
    elif "g" in defined_centers:
        authority = "Selbstprojiziert (G-Zentrum)"
    else:
        authority = "Mental / Umgebung (Keine innere Autorität)"

    return hd_type, authority


def calculate_human_design(
    jd_ut: float,
    ephe_path: str | Path = DEFAULT_EPHE_DIR,
) -> dict[str, Any]:
    """Berechnet das vollständige Human Design Chart (Persönlichkeit + Design, Kanäle, Zentren, Typ)."""
    resolved = ensure_ephemeris_files(Path(ephe_path).resolve())
    swe.set_ephe_path(str(next(iter(resolved.values())).parent))

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    design_jd = find_design_jd(jd_ut, flags)

    personality_points = _calc_13_points(jd_ut, flags)
    design_points = _calc_13_points(design_jd, flags)

    p_gates = {p["gate"] for p in personality_points}
    d_gates = {p["gate"] for p in design_points}
    all_gates = p_gates | d_gates

    active_channels: list[dict[str, Any]] = []
    defined_centers: set[str] = set()
    for g_a, g_b, c_a, c_b, title in CHANNELS:
        if g_a in all_gates and g_b in all_gates:
            defined_centers.add(c_a)
            defined_centers.add(c_b)
            a_src = "both" if (g_a in p_gates and g_a in d_gates) else ("personality" if g_a in p_gates else "design")
            b_src = "both" if (g_b in p_gates and g_b in d_gates) else ("personality" if g_b in p_gates else "design")
            active_channels.append(
                {
                    "id": f"{g_a}-{g_b}",
                    "gate_a": g_a,
                    "gate_b": g_b,
                    "center_a": c_a,
                    "center_b": c_b,
                    "name": title,
                    "gate_a_source": a_src,
                    "gate_b_source": b_src,
                }
            )

    components = _connected_components(defined_centers, active_channels)
    hd_type, authority = _determine_type_and_authority(defined_centers, components, active_channels)

    def_labels = {
        0: "Keine Definition (Reflektor)",
        1: "Einfache Definition (Single)",
        2: "Geteilte Definition (Split)",
        3: "Dreifach geteilt (Triple Split)",
        4: "Vierfach geteilt (Quadruple Split)",
    }
    definition = def_labels.get(len(components), f"{len(components)}-fach geteilt")

    p_sun = personality_points[0]
    p_earth = personality_points[1]
    d_sun = design_points[0]
    d_earth = design_points[1]

    profile_code = f"{p_sun['line']}/{d_sun['line']}"
    profile_name, profile_desc = PROFILES.get(profile_code, (f"Profil {profile_code}", ""))

    if profile_code == "4/1":
        cross_angle = "Juxtapositions-Kreuz"
    elif profile_code in ("5/1", "5/2", "6/2", "6/3"):
        cross_angle = "Linkswinkliges Kreuz"
    else:
        cross_angle = "Rechtswinkliges Kreuz"
    incarnation_cross = (
        f"{cross_angle} ({p_sun['gate']}/{p_earth['gate']} | {d_sun['gate']}/{d_earth['gate']})"
    )

    design_utc_tuple = swe.revjul(design_jd, swe.GREG_CAL)
    d_yr, d_mo, d_dy, d_hr_dec = design_utc_tuple
    d_hr = int(d_hr_dec)
    d_mn = int((d_hr_dec - d_hr) * 60.0)
    design_utc_str = f"{d_yr:04d}-{d_mo:02d}-{d_dy:02d} {d_hr:02d}:{d_mn:02d} UTC"

    centers_status = [
        {
            "key": key,
            "name": info["name"],
            "theme": info["theme"],
            "defined": key in defined_centers,
        }
        for key, info in CENTERS.items()
    ]

    type_info = TYPE_DETAILS[hd_type]

    return {
        "source": "Swiss Ephemeris (NASA JPL DE431/DE441) · Rave Mandala (Tor 41 ab 302.0°)",
        "birth_jd_ut": jd_ut,
        "design_jd_ut": round(design_jd, 8),
        "design_utc_display": design_utc_str,
        "type": hd_type,
        "strategy": type_info["strategy"],
        "signature": type_info["signature"],
        "not_self": type_info["not_self"],
        "type_summary": type_info["summary"],
        "authority": authority,
        "profile": profile_code,
        "profile_name": profile_name,
        "profile_description": profile_desc,
        "definition": definition,
        "incarnation_cross": incarnation_cross,
        "defined_centers": sorted(defined_centers),
        "open_centers": sorted(set(CENTERS.keys()) - defined_centers),
        "centers": centers_status,
        "active_channels": active_channels,
        "personality_gates": sorted(p_gates),
        "design_gates": sorted(d_gates),
        "personality": personality_points,
        "design": design_points,
    }
