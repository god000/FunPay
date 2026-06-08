"""HTTP-клиент с двухэтапным обходом Cloudflare.

План A: requests + User-Agent.
План B1: cloudscraper (при статусе 403 / 503).
План B2: curl_cffi с imitate=chrome (если B1 не дал результат).
"""

import time

import requests

from config import REQUEST_TIMEOUT, USER_AGENT

_HEADERS = {
    "User-Agent": USER_AGENT,
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

# Опциональные зависимости — отсутствие не роняет скрипт
try:
    import cloudscraper as _cloudscraper
    _CLOUDSCRAPER_AVAILABLE = True
except ImportError:
    _CLOUDSCRAPER_AVAILABLE = False

try:
    from curl_cffi import requests as _curl_requests
    _CURL_CFFI_AVAILABLE = True
except ImportError:
    _CURL_CFFI_AVAILABLE = False

_CF_STATUSES = {403, 503}
_MIN_HTML_LEN = 1000


def _is_ok(resp) -> bool:
    return resp.status_code == 200 and len(resp.text) > _MIN_HTML_LEN


def _with_cache_bust(url: str) -> str:
    """Добавить timestamp, чтобы не получать закэшированную страницу."""
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}_={int(time.time() * 1000)}"


def fetch_page(url: str, *, cache_bust: bool = True) -> str:
    """Вернуть HTML страницы или выбросить исключение при полном провале."""
    if cache_bust:
        url = _with_cache_bust(url)

    # --- Plan A ---
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=REQUEST_TIMEOUT)
        if _is_ok(resp):
            return resp.text
        if resp.status_code not in _CF_STATUSES:
            raise RuntimeError(f"HTTP {resp.status_code} для {url}")
        # статус CF — переходим к плану B
        cf_status = resp.status_code
    except requests.RequestException as exc:
        raise RuntimeError(f"requests failed: {exc}") from exc

    # --- Plan B1: cloudscraper ---
    if _CLOUDSCRAPER_AVAILABLE:
        try:
            scraper = _cloudscraper.create_scraper()
            resp = scraper.get(url, headers=_HEADERS, timeout=REQUEST_TIMEOUT)
            if _is_ok(resp):
                return resp.text
        except Exception:
            pass

    # --- Plan B2: curl_cffi ---
    if _CURL_CFFI_AVAILABLE:
        try:
            resp = _curl_requests.get(
                url,
                headers=_HEADERS,
                impersonate="chrome",
                timeout=REQUEST_TIMEOUT,
            )
            if _is_ok(resp):
                return resp.text
        except Exception:
            pass

    raise RuntimeError(
        f"Cloudflare заблокировал запрос (статус {cf_status}), "
        "все планы обхода исчерпаны"
    )
