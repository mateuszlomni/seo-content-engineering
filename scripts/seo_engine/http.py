"""Polite HTTP: generic User-Agent, robots.txt respect, rate limiting, timeouts.
No personal data is ever sent in headers or URLs."""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

USER_AGENT = "SEOContentEngine/1.0 (+content research; respects robots.txt)"
_robots: Dict[str, Any] = {}
_last_hit: Dict[str, float] = {}
MIN_INTERVAL = 1.0      # seconds between requests to the same host


UA_TOKEN = "seocontentengine"


class Robots:
    """Minimal RFC 9309 robots.txt matcher: group chosen by product token (else '*'),
    longest matching rule wins, Allow wins ties, '*' and '$' wildcards supported."""

    def __init__(self, text: str = "", allow_all: bool = False, disallow_all: bool = False):
        self.allow_all, self.disallow_all = allow_all, disallow_all
        self.rules = self._select(text) if text else []

    @staticmethod
    def _select(text: str):
        groups, agents, rules, last_was_agent = [], [], [], False
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, val = (x.strip() for x in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if not last_was_agent and agents:
                    groups.append((agents, rules))
                    agents, rules = [], []
                agents.append(val.lower())
                last_was_agent = True
            elif key in ("allow", "disallow"):
                last_was_agent = False
                if agents:
                    rules.append((key == "allow", val))
        if agents:
            groups.append((agents, rules))
        own = [r for a, r in groups if any(x != "*" and x in UA_TOKEN for x in a)]
        star = [r for a, r in groups if "*" in a]
        chosen = own or star
        return [rule for g in chosen for rule in g]

    @staticmethod
    def _match(pattern: str, path: str) -> bool:
        if not pattern:
            return False
        rx = "^" + re.escape(pattern).replace(r"\*", ".*")
        if rx.endswith(r"\$"):
            rx = rx[:-2] + "$"
        return re.match(rx, path) is not None

    def can_fetch(self, url: str) -> bool:
        if self.disallow_all:
            return False
        if self.allow_all:
            return True
        p = urlparse(url)
        path = (p.path or "/") + (("?" + p.query) if p.query else "")
        best = None
        for allow, pat in self.rules:
            if self._match(pat, path):
                cand = (len(pat), allow)
                if best is None or cand > best:
                    best = cand
        return True if best is None else best[1]


def _load_robots(base: str) -> "Robots":
    """Fetch robots.txt with OUR User-Agent (urllib's default UA is often 403'd by CDNs).
    Status handling per RFC 9309: 2xx parse; 4xx = no restrictions; 5xx / network error = disallow all."""
    req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return Robots(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return Robots(allow_all=True) if 400 <= e.code < 500 else Robots(disallow_all=True)
    except Exception:  # noqa: BLE001 — unreachable: be conservative
        return Robots(disallow_all=True)


def allowed_by_robots(url: str) -> bool:
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        _robots[base] = _load_robots(base)
    return _robots[base].can_fetch(url)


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
