import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app
from src.ayurveda import calculate_ayurveda
from src.chakras import calculate_chakras
from src.geocoding import convert_local_to_utc_and_jd
from src.tcm_clock import calculate_tcm_clock
from src.vastu import calculate_vastu

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_vastu_optimal_and_conflicts():
    optimal_rooms = {
        "NW": "kinderzimmer",
        "N": "arbeiten",
        "NO": "altar",
        "W": "wohnen",
        "C": "leer",
        "O": "eingang",
        "SW": "schlafen",
        "S": "arbeiten",
        "SO": "kueche",
    }
    res_opt = calculate_vastu(entrance_deg=45.0, rooms_by_zone=optimal_rooms)
    assert res_opt["entrance_zone"] == "NO"
    assert res_opt["harmony_score"] >= 82
    assert res_opt["rating"] == "Hochharmonisch"
    assert res_opt["conflicts"] == []
    assert len(res_opt["zone_audit"]) == 9
    assert "Vastu" in res_opt["disclaimer"]

    conflict_rooms = {
        "NW": "altar",
        "N": "kueche",
        "NO": "kueche",
        "W": "wohnen",
        "C": "bad",
        "O": "bad",
        "SW": "eingang",
        "S": "eingang",
        "SO": "schlafen",
    }
    res_conf = calculate_vastu(entrance_deg=225.0, rooms_by_zone=conflict_rooms)
    assert res_conf["entrance_zone"] == "SW"
    assert len(res_conf["conflicts"]) >= 4
    assert all(c.get("remedy") for c in res_conf["conflicts"])
    assert res_conf["harmony_score"] < res_opt["harmony_score"]


def test_ayurveda_prakriti_vikriti_and_clock():
    p_vata = {f"p{i}": "Vata" for i in range(1, 11)}
    v_pitta = {f"v{i}": "Pitta" for i in range(1, 6)}

    res = calculate_ayurveda(
        prakriti_answers=p_vata,
        vikriti_answers=v_pitta,
        local_hour=12,
        month=7,
    )
    assert res["prakriti"]["type"] == "Vata"
    assert res["prakriti"]["percentages"]["Vata"] == 100.0
    assert res["vikriti"]["type"] == "Pitta"
    assert res["vikriti"]["percentages"]["Pitta"] == 100.0
    assert res["vikriti"]["delta"]["Pitta"] == 100.0
    assert res["focus_dosha"] == "Pitta"
    assert res["current_dosha_clock"]["dosha"] == "Pitta"
    assert "Diagnose" in res["disclaimer"] or "ärztliche" in res["disclaimer"]

    p_kapha = {f"p{i}": "Kapha" for i in range(1, 11)}
    res_default_v = calculate_ayurveda(prakriti_answers=p_kapha, local_hour=7, month=3)
    assert res_default_v["prakriti"]["type"] == "Kapha"
    assert res_default_v["vikriti"]["type"] == "Kapha"
    assert res_default_v["current_dosha_clock"]["dosha"] == "Kapha"


def test_tcm_organ_clock_all_24_hours_and_bazi_bridge():
    seen_meridians = set()
    for hour in range(24):
        res = calculate_tcm_clock(hour=hour, minute=15)
        seen_meridians.add(res["active_meridian"]["organ"])
        assert res["opposite_meridian"]["organ"] == res["meridians"][(res["active_index"] + 6) % 12]["organ"]
        assert "Diagnose" in res["disclaimer"] or "ärztliche" in res["disclaimer"]

    assert len(seen_meridians) == 12

    res_bz = calculate_tcm_clock(
        hour=9,
        minute=30,
        birth_day=15,
        birth_month=6,
        birth_year=1990,
        birth_hour=14,
        birth_minute=30,
        longitude=13.405,
        timezone_name="Europe/Berlin",
    )
    assert res_bz["active_meridian"]["organ"] == "Milz / Pankreas"
    bz = res_bz["bazi_bridge"]
    assert bz is not None
    assert bz["day_master_element"] in {"Holz", "Feuer", "Erde", "Metall", "Wasser"}
    assert sum(bz["counts"].values()) > 99.0
    assert bz["strongest_element"] and bz["weakest_element"]


def test_chakras_radix_checkin_and_combined():
    t_info = convert_local_to_utc_and_jd(1990, 6, 15, 14, 30, "Europe/Berlin")
    jd_ut = float(t_info["jd_ut"])

    res_radix = calculate_chakras(jd_ut=jd_ut, latitude=52.52, longitude=13.405)
    assert res_radix["mode"] == "Radix-Analyse"
    assert len(res_radix["chakras"]) == 7
    assert all(20 <= c["score"] <= 95 for c in res_radix["chakras"])
    assert "ärztliche" in res_radix["disclaimer"]

    checkin = {
        "muladhara": 1,
        "svadhisthana": 2,
        "manipura": 3,
        "anahata": 3,
        "vishuddha": 4,
        "ajna": 5,
        "sahasrara": 3,
    }
    res_chk = calculate_chakras(checkin_scores=checkin)
    assert res_chk["mode"] == "Moment-Check-in"
    by_key = {c["key"]: c for c in res_chk["chakras"]}
    assert by_key["muladhara"]["status"] == "Unteraktiv"
    assert by_key["manipura"]["status"] == "Balanciert"
    assert by_key["ajna"]["status"] == "Überaktiv"

    res_dual = calculate_chakras(
        jd_ut=jd_ut,
        latitude=52.52,
        longitude=13.405,
        checkin_scores=checkin,
    )
    assert res_dual["mode"] == "Kombiniert (Radix + Check-in)"
    for c in res_dual["chakras"]:
        assert c["score"] == round(0.5 * c["radix_score"] + 0.5 * c["checkin_score"], 1)


def test_api_stage9a_holistic_endpoints_and_interpret(monkeypatch):
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    client = TestClient(app)

    idx = client.get("/")
    assert idx.status_code == 200
    for view_id in ("view-vastu", "view-ayurveda", "view-tcm_clock", "view-chakras"):
        assert f'id="{view_id}"' in idx.text

    # 1. Vastu
    r_va = client.post(
        "/api/vastu",
        json={
            "entrance_deg": 45,
            "rooms_by_zone": {"NO": "altar", "SO": "kueche", "SW": "schlafen", "C": "leer"},
        },
    )
    assert r_va.status_code == 200
    va_payload = r_va.json()
    assert va_payload["vastu"]["entrance_zone"] == "NO"

    # 2. Ayurveda
    r_ay = client.post(
        "/api/ayurveda",
        json={
            "prakriti_answers": {f"p{i}": "Pitta" for i in range(1, 11)},
            "vikriti_answers": {f"v{i}": "Vata" for i in range(1, 6)},
            "local_hour": 15,
            "month": 11,
        },
    )
    assert r_ay.status_code == 200
    ay_payload = r_ay.json()
    assert ay_payload["ayurveda"]["focus_dosha"] == "Vata"

    # 3. TCM Clock mit BaZi
    r_tcm = client.post(
        "/api/tcm-clock",
        json={
            "hour": 7,
            "minute": 45,
            "day": 15,
            "month": 6,
            "year": 1990,
            "birth_hour": 14,
            "birth_minute": 30,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
        },
    )
    assert r_tcm.status_code == 200
    tcm_payload = r_tcm.json()
    assert tcm_payload["tcm_clock"]["active_meridian"]["organ"] == "Magen"
    assert tcm_payload["tcm_clock"]["bazi_bridge"] is not None

    # 4. Chakras + 422 Guard
    r_chk_err = client.post("/api/chakras", json={"use_radix": False})
    assert r_chk_err.status_code == 422

    r_chk = client.post(
        "/api/chakras",
        json={
            "use_radix": True,
            "day": 15,
            "month": 6,
            "year": 1990,
            "hour": 14,
            "minute": 30,
            "latitude": 52.52,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
            "checkin_scores": {"muladhara": 3, "anahata": 4},
        },
    )
    assert r_chk.status_code == 200
    chk_payload = r_chk.json()
    assert len(chk_payload["chakras"]["chakras"]) == 7

    # 5. Offline AI-Interpretation Fallbacks
    for mod, payload in (
        ("vastu", va_payload),
        ("ayurveda", ay_payload),
        ("tcm_clock", tcm_payload),
        ("chakras", chk_payload),
    ):
        ri = client.post("/api/interpret", json={"module": mod, "chart_data": payload})
        assert ri.status_code == 200, f"/api/interpret failed for {mod}: {ri.text}"
        ai = ri.json()["ai_interpretation"]
        assert ai["used_ai"] is False
        assert "###" in ai["summary_markdown"]
