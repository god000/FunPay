"""Построить график из funpay_live_stat.csv и сохранить PNG."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from dashboard import _read_csv, _COLORS, _LABELS
from config import PNG_PATH

data = _read_csv()
fig, ax = plt.subplots(figsize=(12, 5))

has_data = False
for col, color in _COLORS.items():
    pairs = [(t, p) for t, p in zip(data["Timestamp"], data[col]) if p is not None]
    if pairs:
        ts_vals, p_vals = zip(*pairs)
        ax.plot(ts_vals, p_vals, color=color, label=_LABELS[col], linewidth=1.8, marker="o", markersize=3)
        has_data = True

ax.set_title("FunPay - минимальные цены (руб.)", fontsize=13)
ax.set_xlabel("Время")
ax.set_ylabel("Цена, руб.")
ax.grid(True, alpha=0.3)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

if has_data:
    ax.legend(loc="upper left")
    fig.autofmt_xdate(rotation=30)
else:
    ax.text(0.5, 0.5, "Нет данных", ha="center", va="center", transform=ax.transAxes)

fig.tight_layout()
fig.savefig(PNG_PATH, dpi=120)
print(f"Сохранено: {PNG_PATH}")
