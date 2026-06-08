"""Живой тест: 3 цикла сбора + запись в реальный CSV."""
import csv
import sys
import time
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

from config import CSV_COLUMNS, CSV_PATH, ITEM_KEYS
from funpay_monitor import _fetch_all, _format_price

print("Живой тест - 3 цикла по 5 сек...")
rows_before = 0
try:
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows_before = sum(1 for _ in csv.DictReader(f))
except FileNotFoundError:
    pass

with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    for i in range(3):
        results, errors = _fetch_all()
        ts = datetime.now().isoformat(timespec="seconds")
        row = [ts]
        for name in ITEM_KEYS:
            p, d = results.get(name, (None, None))
            row.extend([p if p else "", d or ""])
        writer.writerow(row)
        f.flush()

        steam = _format_price(results[ITEM_KEYS[0]][0])
        rbx1k = _format_price(results[ITEM_KEYS[1]][0])
        rbx100 = _format_price(results[ITEM_KEYS[2]][0])
        print(f"  {ts} - Steam: {steam} - RBX1k: {rbx1k} - RBX100: {rbx100}")
        if errors:
            for e in errors:
                print(f"  WARN - {e}")
        if i < 2:
            time.sleep(5)

with open(CSV_PATH, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

rows_after = len(rows)
new_rows = rows[-3:]
print(f"\nCSV: было {rows_before} строк, стало {rows_after} (+{rows_after - rows_before})")

ok = True
for r in new_rows:
    for col, lo in [("Steam_Price", 500), ("Roblox1000_Price", 200), ("Roblox100_Price", 50)]:
        try:
            v = float(r[col])
            if v < lo:
                print(f"  FAIL {col}={v} < {lo} в строке {r['Timestamp']}")
                ok = False
        except (ValueError, KeyError):
            print(f"  FAIL пустое {col} в строке {r.get('Timestamp')}")
            ok = False

if ok:
    print("Живой тест пройден.")
else:
    sys.exit(1)
