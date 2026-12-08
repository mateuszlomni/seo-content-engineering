"""Polite HTTP: generic User-Agent, robots.txt respect, rate limiting, timeouts.
No personal data is ever sent in headers or URLs."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import urllib.robotparser
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

USER_AGENT = "SEOContentEngine/1.0 (+content research; respects robots.txt)"
_robots: Dict[str, urllib.robotparser.RobotFileParser] = {}
_last_hit: Dict[str, float] = {}
MIN_INTERVAL = 1.0      # seconds between requests to the same host


def allowed_by_robots(url: str) -> bool:
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(base + "/robots.txt")
        try:
            rp.read()
        except Exception:  # noqa: BLE001 — unreachable robots.txt: be conservative but allow
            rp = None
        _robots[base] = rp
    rp = _robots[base]
    return True if rp is None else rp.can_fetch(USER_AGENT, url)


def _throttle(url: str) -> None:
    host = urlparse(url).netloc
    wait = MIN_INTERVAL - (time.time() - _last_hit.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last_hit[host] = time.time()


def request(url: str, method: str = "GET", data: Optional[bytes] = None, headers: Optional[Dict[str, str]] = None,
            timeout: int = 20, respect_robots: bool = True) -> Tuple[int, Dict[str, str], bytes]:
    if respect_robots and method == "GET" and not allowed_by_robots(url):
        return 999, {}, b"blocked by robots.txt"
    _throttle(url)
    h = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read() if hasattr(e, "read") else b""
    except Exception as e:  # noqa: BLE001
        return 0, {}, str(e).encode()


def api_json(url: str, method: str = "GET", payload: Any = None, headers: Optional[Dict[str, str]] = None,
             timeout: int = 60) -> Tuple[int, Any]:
    """JSON API call (APIs are not crawled, so robots.txt does not apply)."""
    h = {"Content-Type": "application/json", "Accept": "application/json"}
    h.update(headers or {})
    data = json.dumps(payload).encode() if payload is not None else None
    status, _, body = request(url, method, data, h, timeout, respect_robots=False)
    try:
        return status, json.loads(body.decode("utf-8") or "null")
    except ValueError:
        return status, {"raw": body[:2000].decode("utf-8", "replace")}
