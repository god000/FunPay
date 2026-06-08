"""FunPay Live Price Monitor.

Сбор минимальных цен с трёх страниц FunPay каждые 5 секунд.
Запись в funpay_live_stat.csv (append + flush).
График - на главном потоке, сбор цен - в фоновом.

Запуск:
    python funpay_monitor.py
"""

from __future__ import annotations

import csv
import os
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from config import (
    CSV_COLUMNS,
    CSV_PATH,
    ERROR_PAUSE_SEC,
    ITEM_FILTERS,
    ITEM_KEYS,
    MONITOR_ITEMS,
    POLL_INTERVAL_SEC,
)
from dashboard import run_dashboard
from fetcher import fetch_page
from parser import parse_min_offer


def _init_csv(path: str) -> None:
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(CSV_COLUMNS)


def _reset_csv(path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(CSV_COLUMNS)


def _fetch_all() -> tuple[dict[str, tuple[float | None, str | None]], list[str]]:
    results: dict[str, tuple[float | None, str | None]] = {}
    errors: list[str] = []
    html_cache: dict[str, str] = {}

    def _load(name: str, url: str) -> tuple[str, str]:
        if url not in html_cache:
            html_cache[url] = fetch_page(url)
        filt = ITEM_FILTERS.get(name)
        price, desc = parse_min_offer(html_cache[url], item_filter=filt)
        return name, (price, desc)

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(_load, name, url): name
            for name, url in MONITOR_ITEMS.items()
        }
        for future in as_completed(futures):
            name = futures[future]
            try:
                item_name, data = future.result()
                results[item_name] = data
            except Exception as exc:
                results[name] = (None, None)
                errors.append(f"{name}: {exc}")
    return results, errors


def _format_price(price: float | None) -> str:
    return f"{price:.2f}" if price is not None else "-"


def _fetch_loop(stop_event: threading.Event, writer: csv.writer, csv_file) -> None:
    while not stop_event.is_set():
        cycle_start = time.monotonic()
        try:
            results, errors = _fetch_all()

            ts = datetime.now().isoformat(timespec="seconds")
            row: list = [ts]
            for name in ITEM_KEYS:
                price, desc = results.get(name, (None, None))
                row.append(round(price, 2) if price is not None else "")
                row.append(desc or "")

            writer.writerow(row)
            csv_file.flush()

            steam = _format_price(results.get(ITEM_KEYS[0], (None, None))[0])
            rbx1k = _format_price(results.get(ITEM_KEYS[1], (None, None))[0])
            rbx100 = _format_price(results.get(ITEM_KEYS[2], (None, None))[0])
            print(f"{ts} - Steam: {steam} - RBX1k: {rbx1k} - RBX100: {rbx100}", flush=True)
            for err in errors:
                print(f"Предупреждение - {err}", flush=True)

        except Exception as exc:
            print(f"Предупреждение - ошибка сети или блокировка: {exc}", flush=True)
            deadline = time.monotonic() + ERROR_PAUSE_SEC
            while time.monotonic() < deadline and not stop_event.is_set():
                time.sleep(0.5)
            continue

        elapsed = time.monotonic() - cycle_start
        sleep_for = max(0.0, POLL_INTERVAL_SEC - elapsed)
        if sleep_for > 0 and not stop_event.is_set():
            time.sleep(sleep_for)


def _parse_duration(argv: list[str]) -> int | None:
    for i, arg in enumerate(argv):
        if arg == "--duration" and i + 1 < len(argv):
            return int(argv[i + 1])
    return None


def main() -> None:
    headless = "--headless" in sys.argv
    reset = "--reset" in sys.argv
    duration_sec = _parse_duration(sys.argv)

    if reset:
        _reset_csv(CSV_PATH)
    else:
        _init_csv(CSV_PATH)

    stop_event = threading.Event()

    def _shutdown(signum=None, frame=None) -> None:  # noqa: ANN001
        print("\nОстановка...", flush=True)
        stop_event.set()

    signal.signal(signal.SIGINT, _shutdown)
    if sys.platform == "win32":
        signal.signal(signal.SIGBREAK, _shutdown)

    if duration_sec:
        def _auto_stop() -> None:
            time.sleep(duration_sec)
            print(f"\nАвто-остановка через {duration_sec} сек.", flush=True)
            stop_event.set()

        threading.Thread(target=_auto_stop, daemon=True, name="autostop").start()

    if headless:
        print("FunPay Live Monitor (headless) - график НЕ откроется.", flush=True)
        print("Для live-графика: python -u funpay_monitor.py  или start_live.bat", flush=True)
    else:
        print("FunPay Live Monitor - ищите окно «FunPay Live Monitor».", flush=True)
    print(f"CSV: {CSV_PATH} | Ctrl+C для остановки", flush=True)
    print("-" * 60, flush=True)

    with open(CSV_PATH, "a", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)

        if headless:
            _fetch_loop(stop_event, writer, csv_file)
        else:
            fetch_thread = threading.Thread(
                target=_fetch_loop,
                args=(stop_event, writer, csv_file),
                daemon=True,
                name="fetcher",
            )
            fetch_thread.start()
            try:
                run_dashboard(stop_event)
            finally:
                stop_event.set()
                fetch_thread.join(timeout=5)

    print("Мониторинг остановлен.", flush=True)


if __name__ == "__main__":
    main()
