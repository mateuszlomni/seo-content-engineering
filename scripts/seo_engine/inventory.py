"""Site inventory: sitemap.xml (incl. sitemap index, .gz) -> URL list, then
optional page fetch -> title / H1 / H2 / canonical / robots / lang.

Sources: live sitemap URL, local sitemap file, or a Screaming Frog CSV export
(see integrations/screaming_frog.py). Output: inventory.json.
"""
from __future__ import annotations

import gzip
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional

from .common import EXIT_OK, emit, meta_block, read_text
from .http import request

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def _read(src: str) -> bytes:
    if re.match(r"^https?://", src):
        status, _, body = request(src)
        if status != 200:
            raise RuntimeError(f"sitemap fetch failed {src}: HTTP {status}")
    else:
        body = Path(src).read_bytes()
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    return body


def parse_sitemap(src: str, max_depth: int = 3, _depth: int = 0) -> List[Dict[str, Any]]:
    root = ET.fromstring(_read(src))
    tag = root.tag.replace(NS, "")
    urls: List[Dict[str, Any]] = []
    if tag == "sitemapindex" and _depth < max_depth:
        for sm in root.findall(f"{NS}sitemap"):
            loc = sm.findtext(f"{NS}loc")
            if loc:
                child = loc.strip()
                if not re.match(r"^https?://", src):     # local index: resolve children next to it
                    child = str(Path(src).parent / Path(child).name)
                urls += parse_sitemap(child, max_depth, _depth + 1)
    elif tag == "urlset":
        for u in root.findall(f"{NS}url"):
            urls.append({"url": (u.findtext(f"{NS}loc") or "").strip(),
                         "lastmod": (u.findtext(f"{NS}lastmod") or "").strip() or None})
    return urls


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.h2 = "", [], []
        self.canonical = self.robots = self.lang = self.description = None
        self.hreflang: List[Dict[str, str]] = []
        self._cur: Optional[str] = None
        self._buf: List[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag in ("title", "h1", "h2"):
            self._cur, self._buf = tag, []
        if tag == "link" and (a.get("rel") or "").lower() == "canonical":
            self.canonical = a.get("href")
        if tag == "link" and (a.get("rel") or "").lower() == "alternate" and a.get("hreflang"):
            self.hreflang.append({"hreflang": a["hreflang"], "href": a.get("href", "")})
        if tag == "meta" and (a.get("name") or "").lower() == "robots":
            self.robots = a.get("content")
        if tag == "meta" and (a.get("name") or "").lower() == "description":
            self.description = a.get("content")

    def handle_data(self, data):
        if self._cur:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if tag == self._cur:
            text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            if tag == "title":
                self.title = text
            elif tag == "h1":
                self.h1.append(text)
            else:
                self.h2.append(text)
            self._cur = None


def parse_page(html: str) -> Dict[str, Any]:
    p = _PageParser()
    p.feed(html)
    return {"title": p.title, "h1": p.h1, "h2": p.h2, "canonical": p.canonical, "robots": p.robots,
            "lang": p.lang, "meta_description": p.description, "hreflang": p.hreflang}


def page_type(url: str) -> str:
    u = url.lower()
    for key, t in (("/blog/", "article"), ("/poradnik", "article"), ("/artykul", "article"), ("/news", "article"),
                   ("/produkt", "product"), ("/product", "product"), ("/p/", "product"),
                   ("/kategoria", "category"), ("/category", "category"), ("/c/", "category"),
                   ("/uslug", "service"), ("/service", "service"), ("/oferta", "service")):
        if key in u:
            return t
    return "other"


def build_inventory(sitemap: str, fetch_pages: bool = False, limit: int = 500, url_filter: str = "",
                    run_id: str = "adhoc") -> Dict[str, Any]:
    urls = parse_sitemap(sitemap)
    if url_filter:
        urls = [u for u in urls if re.search(url_filter, u["url"])]
    urls = urls[:limit]
    pages = []
    gaps = []
    for u in urls:
        rec = {"url": u["url"], "lastmod": u["lastmod"], "page_type": page_type(u["url"]),
               "title": None, "h1": [], "h2": [], "fetched": False}
        if fetch_pages:
            status, _, body = request(u["url"])
            rec["http_status"] = status
            if status == 200:
                rec.update(parse_page(body.decode("utf-8", "replace")))
                rec["fetched"] = True
            else:
                gaps.append(f"{u['url']}: HTTP {status}")
        pages.append(rec)
    if not fetch_pages:
        gaps.append("pages not fetched: only URL slugs available for overlap analysis (use --fetch)")
    return {"meta": meta_block("cannibalization-agent", run_id, data_gaps=gaps),
            "source": sitemap, "count": len(pages), "pages": pages}


def load_html_dir(directory: str) -> Dict[str, Dict[str, Any]]:
    """Offline mode/tests: map url -> parsed page from saved *.html files with a
    <link rel=canonical> giving their URL."""
    out = {}
    for p in Path(directory).glob("*.html"):
        parsed = parse_page(read_text(p))
        if parsed["canonical"]:
            out[parsed["canonical"]] = parsed
    return out


def cli(args) -> int:
    inv = build_inventory(args.sitemap, args.fetch, args.limit, args.filter or "", args.run_id or "adhoc")
    if args.html_dir:
        offline = load_html_dir(args.html_dir)
        for rec in inv["pages"]:
            if rec["url"] in offline:
                rec.update(offline[rec["url"]])
                rec["fetched"] = True
        inv["meta"]["data_gaps"] = [g for g in inv["meta"]["data_gaps"] if not g.startswith("pages not fetched")]
    emit({"count": inv["count"], "data_gaps": inv["meta"]["data_gaps"], "written": args.out}, None)
    if args.out:
        from .common import write_json
        write_json(args.out, inv)
    return EXIT_OK
