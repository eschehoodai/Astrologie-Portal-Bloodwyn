from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from lunar_python import LunarYear, Solar

TOJEONG_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "korean_tojeong.json"


@lru_cache(maxsize=1)
def _load_tojeong_data() -> dict[str, Any]:
    with TOJEONG_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _ganzhi_value(gz: str, data: dict[str, Any]) -> int:
    if len(gz) < 2:
        return 10
    return int(data["stem_values"].get(gz[0], 5)) + int(data["branch_values"].get(gz[1], 5))


def calculate_korean_tojeong(
    day: int,
    month: int,
    year: int,
    target_year: int | None = None,
) -> dict[str, Any]:
    """Berechnet das koreanische Tojeong-Bigyeol-Jahreshoroskop (144 Hexagramm-Codes 111–863)."""
    data = _load_tojeong_data()
    t_year = int(target_year) if target_year is not None else datetime.now(timezone.utc).year

    birth_lunar = Solar.fromYmd(int(year), int(month), int(day)).getLunar()
    lunar_year = int(birth_lunar.getYear())
    lunar_month = abs(int(birth_lunar.getMonth()))
    lunar_day = int(birth_lunar.getDay())
    day_gz = str(birth_lunar.getDayInGanZhi())

    korean_age = max(1, t_year - lunar_year + 1)

    # Zieljahres-Ganzhi & Mondmonat des Zieljahres bestimmen
    target_year_gz = str(Solar.fromYmd(t_year, 6, 15).getLunar().getYearInGanZhi())
    ly = LunarYear.fromYear(t_year)
    seen_m1 = False
    target_month_obj = None
    for m in ly.getMonths():
        if m.getMonth() == 1:
            seen_m1 = True
        if seen_m1 and abs(int(m.getMonth())) == lunar_month and int(m.getMonth()) > 0:
            target_month_obj = m
            break
    if target_month_obj is None:
        target_month_obj = next((m for m in ly.getMonths() if abs(int(m.getMonth())) == lunar_month), ly.getMonths()[0])

    month_days = int(target_month_obj.getDayCount())
    month_gz = str(target_month_obj.getGanZhi())

    tae_se_su = _ganzhi_value(target_year_gz, data)
    wol_geon_su = _ganzhi_value(month_gz, data)
    il_jin_su = _ganzhi_value(day_gz, data)

    sang = ((korean_age + tae_se_su - 1) % 8) + 1
    jung = ((month_days + wol_geon_su - 1) % 6) + 1
    ha = ((lunar_day + il_jin_su - 1) % 3) + 1
    code = f"{sang}{jung}{ha}"

    sang_info = data["sang_gwae"][str(sang)]
    jung_info = data["jung_gwae"][str(jung)]
    ha_info = data["ha_gwae"][str(ha)]

    # 12 Monatsimpulse leicht personalisiert nach Code
    shift = (sang + jung + ha) % 12
    months_outlook = [
        {
            "lunar_month": idx + 1,
            "summary": data["month_cycles"][idx],
            "focus": ("Aufbau & Chance" if (idx + shift) % 3 == 0 else "Balance & Pflege" if (idx + shift) % 3 == 1 else "Geduld & Klärung"),
        }
        for idx in range(12)
    ]

    return {
        "source": "Koreanisches Tojeong Bigyeol (토정비결 · 144 Jahres-Konfigurationen)",
        "target_year": t_year,
        "korean_age": korean_age,
        "birth_lunar": {
            "year": lunar_year,
            "month": lunar_month,
            "day": lunar_day,
            "day_ganzhi": day_gz,
        },
        "constants": {
            "target_year_ganzhi": target_year_gz,
            "target_month_ganzhi": month_gz,
            "target_month_days": month_days,
            "tae_se_su": tae_se_su,
            "wol_geon_su": wol_geon_su,
            "il_jin_su": il_jin_su,
        },
        "code": code,
        "sang_gwae": {"digit": sang, **sang_info},
        "jung_gwae": {"digit": jung, **jung_info},
        "ha_gwae": {"digit": ha, **ha_info},
        "monthly_outlook": months_outlook,
    }
