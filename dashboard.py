"""Live-график цен на главном потоке (без мигания).

Matplotlib GUI на Windows должен работать в main thread.
Обновление через FuncAnimation + set_data() вместо ax.clear().
"""

from __future__ import annotations

import csv
import os
import threading
import time
from datetime import datetime

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.animation import FuncAnimation

from config import (
    CSV_PATH,
    DASHBOARD_REFRESH_SEC,
    PNG_PATH,
    PNG_SAVE_INTERVAL_SEC,
)

_COLORS = {
    "Steam_Price": "#70AD47",
    "Roblox1000_Price": "#ED7D31",
    "Roblox100_Price": "#FFC000",
}
_LABELS = {
    "Steam_Price": "Steam Card 20$",
    "Roblox1000_Price": "Roblox 1000 R$",
    "Roblox100_Price": "Roblox 100 R$",
}
_MIN_PLOT_PRICE = {
    "Steam_Price": 500,
    "Roblox1000_Price": 200,
    "Roblox100_Price": 50,
}


def _read_csv() -> dict[str, list]:
    data: dict[str, list] = {
        k: [] for k in ("Timestamp", "Steam_Price", "Roblox1000_Price", "Roblox100_Price")
    }
    if not os.path.exists(CSV_PATH):
        return data
    try:
        with open(CSV_PATH, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    ts = datetime.fromisoformat(row["Timestamp"])
                except (KeyError, ValueError):
                    continue
                data["Timestamp"].append(ts)
                for col in ("Steam_Price", "Roblox1000_Price", "Roblox100_Price"):
                    raw = row.get(col, "")
                    try:
                        val = float(raw)
                        if val < _MIN_PLOT_PRICE[col]:
                            data[col].append(None)
                        else:
                            data[col].append(val)
                    except (ValueError, TypeError):
                        data[col].append(None)
    except OSError:
        pass
    return data


def run_dashboard(stop_event: threading.Event) -> None:
    """Запустить live-график в главном потоке (блокирует до закрытия окна)."""
    fig, ax = plt.subplots(figsize=(12, 5))
    manager = fig.canvas.manager
    manager.set_window_title("FunPay Live Monitor")
    # вывести окно на передний план (Windows)
    try:
        win = manager.window
        win.wm_attributes("-topmost", 1)
        win.after(800, lambda: win.wm_attributes("-topmost", 0))
    except Exception:
        pass

    lines: dict[str, plt.Line2D] = {}
    for col, color in _COLORS.items():
        line, = ax.plot([], [], color=color, label=_LABELS[col], linewidth=1.8, marker="o", markersize=3)
        lines[col] = line

    ax.set_title("FunPay - ожидание данных...", fontsize=11)
    ax.set_xlabel("Время")
    ax.set_ylabel("Цена, руб.")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

    waiting_text = ax.text(
        0.5, 0.5, "Ожидание данных...",
        ha="center", va="center", transform=ax.transAxes, fontsize=14,
    )

    last_png_save = time.monotonic()

    def _update(_frame: int) -> list:
        nonlocal last_png_save

        if stop_event.is_set():
            plt.close(fig)
            return list(lines.values())

        data = _read_csv()
        has_data = False
        all_ts: list[datetime] = []
        col_prices: dict[str, list[float]] = {c: [] for c in lines}

        for col, line in lines.items():
            pairs = [
                (t, p) for t, p in zip(data["Timestamp"], data[col])
                if p is not None
            ]
            if pairs:
                ts_vals, p_vals = zip(*pairs)
                line.set_data(list(ts_vals), list(p_vals))
                all_ts.extend(ts_vals)
                col_prices[col] = list(p_vals)
                has_data = True
            else:
                line.set_data([], [])

        waiting_text.set_visible(not has_data)

        if has_data and all_ts:
            from datetime import timedelta
            t_min, t_max = min(all_ts), max(all_ts)
            if t_min == t_max:
                pad = timedelta(minutes=2)
                ax.set_xlim(t_min - pad, t_max + pad)
            else:
                pad = (t_max - t_min) * 0.02 or timedelta(seconds=30)
                ax.set_xlim(t_min - pad, t_max + pad)

            # каждая линия - свой диапазон Y, чтобы движение было видно
            all_plot_prices = [p for vals in col_prices.values() for p in vals]
            if all_plot_prices:
                ymin, ymax = min(all_plot_prices), max(all_plot_prices)
                if ymin == ymax:
                    margin = max(ymin * 0.02, 15)
                    ax.set_ylim(ymin - margin, ymax + margin)
                else:
                    margin = max((ymax - ymin) * 0.08, 10)
                    ax.set_ylim(ymin - margin, ymax + margin)

            last_ts = max(all_ts).strftime("%H:%M:%S")
            n_pts = len(all_ts)
            latest = " | ".join(
                f"{_LABELS[c].split()[0]}: {col_prices[c][-1]:.0f}"
                for c in lines if col_prices[c]
            )
            ax.set_title(
                f"FunPay - мин. цены (руб.) | {n_pts} тчк | {last_ts} | {latest}",
                fontsize=11,
            )
            fig.canvas.draw_idle()

        now = time.monotonic()
        if now - last_png_save >= PNG_SAVE_INTERVAL_SEC:
            try:
                fig.savefig(PNG_PATH, dpi=120)
                last_png_save = now
            except OSError:
                pass

        return list(lines.values())

    def _on_close(_event) -> None:
        stop_event.set()

    fig.canvas.mpl_connect("close_event", _on_close)

    anim = FuncAnimation(
        fig,
        _update,
        interval=DASHBOARD_REFRESH_SEC * 1000,
        blit=False,
        cache_frame_data=False,
    )
    fig._funpay_anim = anim  # держим ссылку, иначе анимация удаляется

    plt.tight_layout()
    plt.show(block=True)
