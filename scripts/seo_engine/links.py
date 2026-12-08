"""Link checker (HEAD, falls back to GET). Offline-safe: network errors are
reported as status 0, never silently treated as OK."""
from __future__ import annotations

import re
from typing import Any, Dict, List

from .common import EXIT_BLOCKED, EXIT_OK, emit, read_text
from .http import request

MD_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\((https?://[^)\s]+)\)")


def extract_links(md: str) -> List[Dict[str, str]]:
    return [{"anchor": a, "url": u} for a, u in MD_LINK.findall(md)]


def check_urls(urls: List[str]) -> Dict[str, Dict[str, Any]]:
    out = {}
    for u in urls:
        status, headers, _ = request(u, "HEAD", respect_robots=False)
        if status in (0, 403, 405, 429, 501) or status >= 500:
            status, headers, _ = request(u, "GET", respect_robots=False)
        out[u] = {"status": status, "ok": 200 <= status < 400,
                  "redirect": headers.get("Location") if 300 <= status < 400 else None}
    return out


def cli(args) -> int:
    links = extract_links(read_text(args.file))
    res = check_urls(sorted({l["url"] for l in links}))
    broken = {u: r for u, r in res.items() if not r["ok"]}
    emit({"checked": len(res), "broken": broken, "ok": not broken}, args.out)
    return EXIT_OK if not broken else EXIT_BLOCKED
