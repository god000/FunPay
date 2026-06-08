"""Полная проверка всех компонентов монитора."""
import csv
import os
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).parent
os.chdir(ROOT)

errors: list[str] = []
passed = 0


def ok(msg: str) -> None:
    global passed
    passed += 1
    print(f"  OK  {msg}")


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"  FAIL {msg}")


print("=== 1. Импорты ===")
try:
    from config import MONITOR_ITEMS, ITEM_FILTERS, ITEM_KEYS, CSV_COLUMNS
    from fetcher import fetch_page
    from parser import parse_min_offer, _parse_price_value
    from dashboard import _read_csv
    ok("все модули импортируются")
except Exception as exc:
    fail(f"импорт: {exc}")

print("\n=== 2. Fetcher + Parser (3 товара) ===")
results: dict[str, tuple] = {}
for name, url in MONITOR_ITEMS.items():
    try:
        html = fetch_page(url)
        if len(html) < 1000:
            fail(f"{name}: HTML слишком короткий ({len(html)} байт)")
            continue
        price, desc = parse_min_offer(html, ITEM_FILTERS.get(name))
        results[name] = (price, desc)
        if price is None or price <= 0:
            fail(f"{name}: цена не найдена")
        elif not desc:
            fail(f"{name}: описание пустое")
        else:
            ok(f"{name}: {price:.2f} RUB | {desc[:50]}")
    except Exception as exc:
        fail(f"{name}: {exc}")

print("\n=== 3. Пороги цен (реалистичность) ===")
thresholds = {
    "Steam Card 20$": (500, 5000),
    "Roblox 1000 Robux": (200, 3000),
    "Roblox 100 Robux": (50, 500),
}
for name, (lo, hi) in thresholds.items():
    price = results.get(name, (None,))[0]
    if price is None:
        continue
    if lo <= price <= hi:
        ok(f"{name}: {price:.2f} в диапазоне [{lo}-{hi}]")
    else:
        fail(f"{name}: {price:.2f} вне диапазона [{lo}-{hi}]")

print("\n=== 4. CSV запись + flush ===")
test_csv = ROOT / "_verify_test.csv"
try:
    with open(test_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        row = [datetime.now().isoformat(timespec="seconds")]
        for name in ITEM_KEYS:
            p, d = results.get(name, (None, None))
            row.extend([p if p else "", d or ""])
        w.writerow(row)
        f.flush()
        os.fsync(f.fileno())

    with open(test_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) == 1 and rows[0]["Steam_Price"]:
        ok(f"CSV запись + flush: Steam_Price={rows[0]['Steam_Price']}")
    else:
        fail("CSV: данные не записались")
except Exception as exc:
    fail(f"CSV: {exc}")
finally:
    test_csv.unlink(missing_ok=True)

print("\n=== 5. Dashboard _read_csv ===")
try:
    # подменяем CSV_PATH временно через monkeypatch
    import dashboard as dash_mod
    import config as cfg_mod

    real_csv = cfg_mod.CSV_PATH
    tmp = ROOT / "_verify_dash.csv"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for i in range(3):
            w.writerow([
                f"2026-06-08T20:0{i}:00",
                1600 + i, "steam", 800 + i, "rbx1k", 200 + i, "rbx100",
            ])

    cfg_mod.CSV_PATH = str(tmp)
    dash_mod.CSV_PATH = str(tmp)
    data = dash_mod._read_csv()
    cfg_mod.CSV_PATH = real_csv
    dash_mod.CSV_PATH = real_csv

    if len(data["Timestamp"]) == 3 and len(data["Steam_Price"]) == 3:
        ok(f"_read_csv: {len(data['Timestamp'])} точек, Steam={data['Steam_Price']}")
    else:
        fail(f"_read_csv: неверные данные {data}")
except Exception as exc:
    fail(f"_read_csv: {exc}")
finally:
    tmp.unlink(missing_ok=True)

print("\n=== 6. PNG экспорт (Agg backend) ===")
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.plot([1, 2, 3], [2000, 2100, 2050], label="TG")
    ax.plot([1, 2, 3], [1600, 1650, 1620], label="Steam")
    ax.plot([1, 2, 3], [800, 850, 820], label="Roblox")
    ax.legend()
    png_path = ROOT / "_verify_chart.png"
    fig.savefig(png_path, dpi=120)
    plt.close(fig)
    if png_path.exists() and png_path.stat().st_size > 1000:
        ok(f"PNG сохранён ({png_path.stat().st_size} байт)")
    else:
        fail("PNG не создан или слишком маленький")
    png_path.unlink(missing_ok=True)
except Exception as exc:
    fail(f"PNG: {exc}")

print("\n=== 7. Fetch loop (2 цикла, ~10 сек) ===")
try:
    from funpay_monitor import _fetch_all, _format_price

    for cycle in range(2):
        t0 = time.monotonic()
        res, errs = _fetch_all()
        elapsed = time.monotonic() - t0
        all_prices = [res.get(k, (None,))[0] for k in ITEM_KEYS]
        if all(p is not None and p > 0 for p in all_prices):
            ok(
                f"цикл {cycle + 1} ({elapsed:.1f}s): "
                f"Steam={_format_price(all_prices[0])} "
                f"RBX1k={_format_price(all_prices[1])} "
                f"RBX100={_format_price(all_prices[2])}"
            )
        else:
            fail(f"цикл {cycle + 1}: не все цены получены: {all_prices}, errs={errs}")
        if cycle == 0:
            time.sleep(2)
except Exception as exc:
    fail(f"fetch loop: {exc}")

print("\n" + "=" * 50)
print(f"Итого: {passed} OK, {len(errors)} FAIL")
if errors:
    print("\nОшибки:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
else:
    print("Все проверки пройдены.")
    sys.exit(0)
