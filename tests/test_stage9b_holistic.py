from fastapi.testclient import TestClient

from backend.app import app
from src.alchemy import calculate_alchemy
from src.archetypes_journey import calculate_archetypes_journey
from src.enneagram import calculate_enneagram
from src.geocoding import convert_local_to_utc_and_jd


def test_enneagram_questionnaire_direct_and_lines():
    # Fragebogen für Typ 4 mit starkem Flügel 5 -> 4w5
    answers = {f"q{i}": 2 for i in range(1, 19)}
    answers["q7"] = 5
    answers["q8"] = 5
    answers["q9"] = 4
    answers["q10"] = 4

    res_q = calculate_enneagram(answers=answers, instinct="SX")
    assert res_q["mode"] == "questionnaire"
    assert res_q["main_type"]["number"] == 4
    assert res_q["wing_type"]["code"] == "4w5"
    assert res_q["instinct"]["code"] == "SX"
    assert res_q["integration_type"]["number"] == 1
    assert res_q["stress_type"]["number"] == 2
    assert len(res_q["all_scores"]) == 9

    # Direktwahl für alle 9 Typen inkl. Integrations-/Stresslinien-Check
    expected_lines = {
        1: (7, 4),
        2: (4, 8),
        3: (6, 9),
        4: (1, 2),
        5: (8, 7),
        6: (9, 3),
        7: (5, 1),
        8: (2, 5),
        9: (3, 6),
    }
    for t_num, (exp_int, exp_str) in expected_lines.items():
        r = calculate_enneagram(direct_type=t_num, instinct="SO")
        assert r["mode"] == "direct"
        assert r["main_type"]["number"] == t_num
        assert r["integration_type"]["number"] == exp_int
        assert r["stress_type"]["number"] == exp_str
        w_num = r["wing_type"]["number"]
        valid_neighbors = {(9 if t_num == 1 else t_num - 1), (1 if t_num == 9 else t_num + 1)}
        assert w_num in valid_neighbors


def test_alchemy_seven_metals_tria_prima_and_opus():
    t_info = convert_local_to_utc_and_jd(1990, 6, 15, 14, 30, "Europe/Berlin")
    res = calculate_alchemy(jd_ut=float(t_info["jd_ut"]), latitude=52.52, longitude=13.405)

    assert len(res["metals"]) == 7
    assert all(20 <= m["score"] <= 98 for m in res["metals"])
    pct = res["tria_prima"]["percentages"]
    assert round(pct["Sulfur"] + pct["Merkur"] + pct["Sal"], 1) == 100.0
    assert res["opus_phase"]["key"] in {"nigredo", "albedo", "citrinitas", "rubedo"}
    assert len(res["opus_stages"]) == 4


def test_archetypes_journey_radix_checkin_and_dual():
    t_info = convert_local_to_utc_and_jd(1988, 9, 21, 9, 15, "Europe/Berlin")
    t_target = convert_local_to_utc_and_jd(2026, 5, 1, 12, 0, "Europe/Berlin")

    # 1. Radix & Transit-Zyklus
    res_rad = calculate_archetypes_journey(
        jd_ut=float(t_info["jd_ut"]),
        latitude=52.52,
        longitude=13.405,
        target_jd_ut=float(t_target["jd_ut"]),
    )
    assert len(res_rad["archetypes"]) == 12
    assert len(res_rad["top_archetypes"]) == 3
    assert len(res_rad["stations"]) == 12
    assert 1 <= res_rad["current_station"]["step"] <= 12
    assert res_rad["cycle_context"] is not None

    # 2. Reiner Selbstcheck -> Station 8 am stärksten
    scores = {f"s{i}": 2 for i in range(1, 13)}
    scores["s8"] = 5
    res_chk = calculate_archetypes_journey(self_scores=scores)
    assert res_chk["mode"] == "Selbstcheck (12 Stationen)"
    assert res_chk["current_station"]["step"] == 8
    assert res_chk["cycle_context"] is None

    # 3. Dual kombiniert
    res_dual = calculate_archetypes_journey(
        jd_ut=float(t_info["jd_ut"]),
        latitude=52.52,
        longitude=13.405,
        target_jd_ut=float(t_target["jd_ut"]),
        self_scores=scores,
    )
    assert res_dual["has_radix"] is True
    assert res_dual["has_checkin"] is True
    assert len(res_dual["top_archetypes"]) == 3


def test_api_stage9b_holistic_endpoints_and_interpret(monkeypatch):
    monkeypatch.setenv("NEAR_AI_API_KEY", "")
    client = TestClient(app)

    idx = client.get("/")
    assert idx.status_code == 200
    for view_id in ("view-enneagram", "view-alchemy", "view-archetypes_journey"):
        assert f'id="{view_id}"' in idx.text

    # 1. Enneagramm
    r_enn = client.post(
        "/api/enneagram",
        json={"direct_type": 5, "direct_wing": 4, "instinct": "SP"},
    )
    assert r_enn.status_code == 200
    enn_payload = r_enn.json()
    assert enn_payload["enneagram"]["wing_type"]["code"] == "5w4"

    # 2. Hermetische Alchemie
    r_alc = client.post(
        "/api/alchemy",
        json={
            "day": 15,
            "month": 6,
            "year": 1990,
            "hour": 14,
            "minute": 30,
            "latitude": 52.52,
            "longitude": 13.405,
            "timezone": "Europe/Berlin",
        },
    )
    assert r_alc.status_code == 200
    alc_payload = r_alc.json()
    assert len(alc_payload["alchemy"]["metals"]) == 7

    # 3. Jung-Archetypen & Heldenreise + 422 Guard
    r_arc_err = client.post("/api/archetypes-journey", json={"use_radix": False})
    assert r_arc_err.status_code == 422

    r_arc = client.post(
        "/api/archetypes-journey",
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
            "target_date": "2026-06-01",
            "self_scores": {"s1": 2, "s5": 5},
        },
    )
    assert r_arc.status_code == 200
    arc_payload = r_arc.json()
    assert len(arc_payload["archetypes_journey"]["top_archetypes"]) == 3

    # 4. Offline-Interpretations-Fallbacks
    for mod, payload in (
        ("enneagram", enn_payload),
        ("alchemy", alc_payload),
        ("archetypes_journey", arc_payload),
    ):
        ri = client.post("/api/interpret", json={"module": mod, "chart_data": payload})
        assert ri.status_code == 200, f"/api/interpret failed for {mod}: {ri.text}"
        ai = ri.json()["ai_interpretation"]
        assert ai["used_ai"] is False
        assert "###" in ai["summary_markdown"]
