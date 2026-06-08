# FunPay Live Monitor

Мониторинг минимальных цен на FunPay: Steam Card 20$, Roblox 1000 и 100 Robux.

## Установка (другой компьютер)

```bash
git clone https://github.com/god000/FunPay.git
cd FunPay
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
```

## Запуск

**С live-графиком (окно matplotlib):**
```bash
python -u funpay_monitor.py
```
или двойной клик `start_live.bat` (Windows).

**Только сбор в CSV (без окна):**
```bash
python -u funpay_monitor.py --headless
```

**Очистить CSV и начать заново:**
```bash
python -u funpay_monitor.py --headless --reset
```

**Статичный график из CSV:**
```bash
python show_chart.py
```

## Файлы данных

- `funpay_live_stat.csv` — история цен (создаётся автоматически, в git не попадает)
- `live_market_chart.png` — снимок графика

## Товары и страницы FunPay

| Товар | URL |
|-------|-----|
| Steam Card 20$ USD | https://funpay.com/lots/1086/ |
| Roblox 1000 Robux | https://funpay.com/lots/1264/ |
| Roblox 100 Robux | https://funpay.com/lots/1264/ |

Настройки в `config.py`.
