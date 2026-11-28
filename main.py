"""Beispielausführung der Astrologie- und Astronomie-Berechnungs-Engine."""

from __future__ import annotations

from src.calculator import calculate_chart
from src.ephemeris_setup import DEFAULT_EPHE_DIR, ensure_ephemeris_files
from src.geocoding import resolve_location_and_time


def main() -> None:
    ensure_ephemeris_files(DEFAULT_EPHE_DIR)

    # Referenzbeispiel: 15.05.1990, 14:30 Lokalzeit, Zürich (Schweiz)
    loc_time = resolve_location_and_time(
        year=1990,
        month=5,
        day=15,
        hour=14,
        minute=30,
        city="Zürich",
        country="Schweiz",
    )

    chart = calculate_chart(
        jd_ut=loc_time["jd_ut"],
        latitude=loc_time["latitude"],
        longitude=loc_time["longitude"],
        house_system=b"P",
        ephe_path=DEFAULT_EPHE_DIR,
    )

    print("=" * 78)
    print("ASTRONOMISCHE & ASTROLOGISCHE BERECHNUNG (PRIMÄRQUELLEN)")
    print("=" * 78)
    print(f"Ort           : {loc_time['display_name']}")
    print(f"Koordinaten   : {loc_time['latitude']:.6f}° N, {loc_time['longitude']:.6f}° O")
    print(f"Zeitzone      : {loc_time['timezone']} ({loc_time['utc_offset']}, {loc_time['dst_status']})")
    print(f"Lokalzeit     : {loc_time['local_iso']}")
    print(f"Weltzeit (UT) : {loc_time['utc_display']}")
    print(f"Julian. Datum : JD_UT = {loc_time['jd_ut']:.8f} | Delta-T = {loc_time['delta_t_seconds']:.2f} s")
    print(f"Ephemeriden   : {chart['ephemeris_source']} | Flags: {', '.join(chart['swisseph_flags'])}")
    print(f"Haussystem    : {chart['house_system_name']}")
    print()

    print("GESTIRNE:")
    print(f"{'Gestirn':<28} {'Position':<22} {'Geschw. (°/d)':>14}  {'R'}  {'Haus / 1/6-Regel'}")
    print("-" * 78)
    for p in chart["planets"]:
        retro = "R" if p["is_retrograde"] else " "
        house_text = f"Haus {p['geometric_house']:2d}"
        if p["in_last_sixth"]:
            house_text += f" -> Deutungshaus {p['interpretation_house']} (1/6-Regel: {p['house_fraction']*100:.1f}%)"
        print(
            f"{p['symbol']} {p['name']:<26} {p['formatted']:<22} {p['speed']:>+14.6f}  {retro}  {house_text}"
        )

    print()
    print("HÄUSERSPITZEN & HAUPTACHSEN:")
    print("-" * 78)
    for h in chart["houses"]:
        axis_tag = f" [{h['axis']}]" if h["axis"] else ""
        print(f"Haus {h['house']:2d}{axis_tag:<6} : {h['formatted']} ({h['longitude']:.4f}°)")
    print(
        f"AC={chart['angles']['AC']['formatted']} | MC={chart['angles']['MC']['formatted']} | "
        f"DC={chart['angles']['DC']['formatted']} | IC={chart['angles']['IC']['formatted']}"
    )


if __name__ == "__main__":
    main()
