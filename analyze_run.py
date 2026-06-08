"""Анализ результатов мониторинга из CSV."""
import csv
import sys
from datetime import datetime
from statistics import mean

sys.stdout.reconfigure(encoding="utf-8")

from config import CSV_PATH

THRESHOLDS = {
    "Steam_Price": 500,
    "Roblox1000_Price": 200,
    "Roblox100_Price": 50,
}


def analyze() -> int:
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("FAIL: CSV пуст")
        return 1

    errors = []
    steam_vals, rbx1k_vals, rbx100_vals = [], [], []
    gaps = []

    prev_ts = None
    for i, row in enumerate(rows):
        for col, lo in THRESHOLDS.items():
            raw = row.get(col, "")
            try:
                v = float(raw)
                if v < lo:
                    errors.append(f"строка {i+2}: {col}={v} < {lo}")
            except ValueError:
                errors.append(f"строка {i+2}: пустое {col}")

        try:
            steam_vals.append(float(row["Steam_Price"]))
            rbx1k_vals.append(float(row["Roblox1000_Price"]))
            rbx100_vals.append(float(row["Roblox100_Price"]))
        except ValueError:
            pass

        try:
            ts = datetime.fromisoformat(row["Timestamp"])
            if prev_ts:
                gaps.append((ts - prev_ts).total_seconds())
            prev_ts = ts
        except ValueError:
            errors.append(f"строка {i+2}: неверный Timestamp")

    print("=" * 50)
    print(f"Записей: {len(rows)}")
    print(f"Период: {rows[0]['Timestamp']} -> {rows[-1]['Timestamp']}")
    if gaps:
        print(f"Интервал между тиками: {mean(gaps):.1f} сек (мин {min(gaps):.0f}, макс {max(gaps):.0f})")

    for name, vals in [("Steam", steam_vals), ("RBX1k", rbx1k_vals), ("RBX100", rbx100_vals)]:
        if not vals:
            print(f"{name}: нет данных")
            continue
        uniq = sorted(set(vals))
        print(f"{name}: мин {min(vals):.2f} | макс {max(vals):.2f} | уникальных {len(uniq)}")
        if len(uniq) > 1:
            print(f"  изменения: {[round(u, 2) for u in uniq[:8]]}")

    if errors:
        print(f"\nОшибки ({len(errors)}):")
        for e in errors[:10]:
            print(f"  - {e}")
        return 1

    ok_rows = len(rows) >= 5
    ok_prices = (
        len(steam_vals) == len(rows)
        and len(rbx1k_vals) == len(rows)
        and len(rbx100_vals) == len(rows)
    )
    ok_interval = gaps and 4 <= mean(gaps) <= 25

    print("\nВЕРДИКТ:")
    if ok_rows and ok_prices and ok_interval:
        if all(len(set(v)) == 1 for v in [steam_vals, rbx1k_vals, rbx100_vals]):
            print("  OK - сбор работает. Цены стабильны (рынок не двигался за период теста).")
        else:
            print("  OK - сбор работает. Зафиксированы изменения цен!")
        return 0
    print("  FAIL - есть проблемы со сбором")
    return 1


if __name__ == "__main__":
    sys.exit(analyze())
