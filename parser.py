"""Парсинг страниц FunPay (/lots/ и /chips/).

FunPay отдаёт лоты в DOM с сортировкой по возрастанию цены
(заголовок колонки: div.tc-price.sort.ascending).
Первый подходящий под фильтр лот = минимальная цена на странице.
"""

from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup


def _parse_price_value(price_div) -> float | None:
    """Извлечь цену из div.tc-price."""
    raw_ds = price_div.get("data-s")
    if raw_ds is not None:
        try:
            val = float(str(raw_ds).replace(",", ".").replace("\xa0", ""))
            if val > 0:
                return val
        except ValueError:
            pass

    text = price_div.get_text(" ", strip=True).replace("\xa0", " ")
    match = re.search(r"(\d[\d\s.,]*)", text)
    if not match:
        return None
    try:
        return float(match.group(1).replace(" ", "").replace(",", "."))
    except ValueError:
        return None


def _matches_filter(desc: str, item_filter: dict[str, Any] | None) -> bool:
    if not item_filter:
        return True
    desc_lower = desc.lower()
    for exc in item_filter.get("exclude", ()):
        if exc.lower() in desc_lower:
            return False
    pattern = item_filter.get("match")
    if pattern and not re.search(pattern, desc, re.IGNORECASE):
        return False
    return True


def _is_page_sorted_by_price(soup: BeautifulSoup) -> bool:
    """Проверить, что FunPay отдал страницу с сортировкой по цене (возр.)."""
    header = soup.select_one("div.tc-price[data-sort-field='tc-price']")
    if not header:
        return False
    classes = header.get("class", [])
    return "sort" in classes and "ascending" in classes


def parse_min_offer(
    html: str,
    item_filter: dict[str, Any] | None = None,
) -> tuple[float | None, str | None]:
    """Найти лот с минимальной ценой среди подходящих под фильтр.

    Если страница отсортирована по цене (стандарт FunPay) - берём первый
    подходящий лот в DOM-порядке. Иначе - полный перебор с sort().
    """
    soup = BeautifulSoup(html, "lxml")
    items = soup.select("a.tc-item")
    if not items:
        return None, None

    min_price_threshold = float(item_filter.get("min_price", 0)) if item_filter else 0.0
    sorted_by_price = _is_page_sorted_by_price(soup)

    matched: list[tuple[float, str]] = []

    for item in items:
        price_div = item.select_one("div.tc-price")
        desc_div = item.select_one("div.tc-desc-text")
        if not price_div:
            continue

        desc = desc_div.get_text(strip=True) if desc_div else ""
        if not _matches_filter(desc, item_filter):
            continue

        price = _parse_price_value(price_div)
        if price is None or price <= min_price_threshold:
            continue

        if sorted_by_price:
            # DOM уже отсортирован: первый подходящий = самый дешёвый
            return price, desc or None

        matched.append((price, desc or ""))

    if not matched:
        return None, None

    matched.sort(key=lambda x: x[0])
    return matched[0][0], matched[0][1]
