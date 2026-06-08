MONITOR_ITEMS = {
    "Steam Card 20$": "https://funpay.com/lots/1086/",
    "Roblox 1000 Robux": "https://funpay.com/lots/1264/",
    "Roblox 100 Robux": "https://funpay.com/lots/1264/",
}

ITEM_FILTERS: dict[str, dict] = {
    "Steam Card 20$": {
        "match": r"^USD, Подарочная карта, 20(?:\s|$)",
    },
    "Roblox 1000 Robux": {
        "match": r"^1000 робук",
    },
    "Roblox 100 Robux": {
        "match": r"^100 робук",
    },
}

CSV_COLUMNS = [
    "Timestamp",
    "Steam_Price", "Steam_Desc",
    "Roblox1000_Price", "Roblox1000_Desc",
    "Roblox100_Price", "Roblox100_Desc",
]

ITEM_KEYS = ["Steam Card 20$", "Roblox 1000 Robux", "Roblox 100 Robux"]

POLL_INTERVAL_SEC = 5
DASHBOARD_REFRESH_SEC = 7
PNG_SAVE_INTERVAL_SEC = 300
ERROR_PAUSE_SEC = 15

CSV_PATH = "funpay_live_stat.csv"
PNG_PATH = "live_market_chart.png"

REQUEST_TIMEOUT = 20

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
