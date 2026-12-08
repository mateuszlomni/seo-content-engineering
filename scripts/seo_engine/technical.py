"""Technical SEO pre-publication checks.

Every check is labelled:
  PASS / WARN / FAIL      verified locally from the files we have
  PENDING_PRODUCTION      cannot be verified without the live/staging URL
                          (indexability in GSC, rendering, CWV, sitemap entry…)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from .common import EXIT_BLOCKED, EXIT_OK, emit, load_json, load_yaml, meta_block, read_text, write_json
from .inventory import parse_page

HREFLANG_RE = re.compile(r"^([a-z]{2})(-[A-Z]{2})?$|^x-default$")
DEPRECATED_RICH = {
    "FAQPage": "FAQ rich results deprecated by Google (no longer shown from 7 May 2026; docs removed June 2026)",
    "HowTo": "HowTo rich results were deprecated by Google in 2023",
}
REQUIRED_PROPS = {
    "Article": ["headline", "author", "datePublished"],
    "BlogPosting": ["headline", "author", "datePublished"],
    "NewsArticle": ["headline", "author", "datePublished"],
    "BreadcrumbList": ["itemListElement"],
    "Product": ["name"],
    "Organization": ["name", "url"],
}


class Report:
    def __init__(self):
        self.checks: List[Dict[str, Any]] = []

    def add(self, check: str, status: str, detail: str = "", how: str = ""):
        self.checks.append({"check": check, "status": status, "detail": detail, **({"how_to_verify": how} if how else {})})

    def summary(self):
        s = {k: 0 for k in ("PASS", "WARN", "FAIL", "PENDING_PRODUCTION")}
        for c in self.checks:
            s[c["status"]] += 1
        return s


def headings(md: str) -> List[tuple]:
    out = []
    in_code = False
    for line in md.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        m = re.match(r"^(#{1,6})\s+(.+)", line)
        if m and not in_code:
            out.append((len(m.group(1)), m.group(2).strip()))
    return out


def check(meta: Dict[str, Any], md: str, cfg: Dict[str, Any], inventory: Optional[Dict[str, Any]] = None,
          html: Optional[str] = None, brief: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    R = Report()
    domain = cfg["brand"]["domain"]
    host = urlparse(domain).hostname
    inv_pages = (inventory or {}).get("pages", [])
    inv_urls = {p["url"].rstrip("/") for p in inv_pages}

    # title / description
    t = meta.get("title") or ""
    if not t:
        R.add("title", "FAIL", "missing <title>")
    else:
        R.add("title", "WARN" if len(t) > 65 else "PASS", f"{len(t)} chars (Google: no limit, truncates to device width)")
        dup = [p["url"] for p in inv_pages if (p.get("title") or "").strip().lower() == t.strip().lower()]
        if dup:
            R.add("title_unique", "FAIL", f"same title as {dup[:3]}")
        if brief and brief["primary_keyword"].lower() not in t.lower():
            R.add("title_keyword", "WARN", "primary keyword not literally present")
    d = meta.get("meta_description") or ""
    R.add("meta_description", "FAIL" if not d else ("WARN" if not 70 <= len(d) <= 165 else "PASS"), f"{len(d)} chars")

    # URL / slug
    url = meta.get("url") or ""
    slug = meta.get("slug") or ""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        R.add("slug", "FAIL", f"slug '{slug}' must be lowercase ascii words joined by hyphens")
    else:
        R.add("slug", "WARN" if len(slug) > 75 else "PASS", f"{len(slug)} chars")
    if url:
        if urlparse(url).hostname != host:
            R.add("url_host", "FAIL", f"{url} not on {host}")
        if url.rstrip("/") in inv_urls and not meta.get("is_update"):
            R.add("url_collision", "FAIL", f"{url} already exists in inventory (set is_update=true for CONTENT_UPDATE)")

    # canonical / robots
    can = meta.get("canonical")
    if not can:
        R.add("canonical", "FAIL", "missing canonical")
    elif not can.startswith("https://") or urlparse(can).hostname != host:
        R.add("canonical", "FAIL", f"canonical {can} must be absolute https on {host}")
    elif url and can.rstrip("/") != url.rstrip("/"):
        R.add("canonical", "WARN", "canonical points to a different URL — intended?")
    else:
        R.add("canonical", "PASS")
    robots = (meta.get("robots") or "index,follow").lower()
    R.add("robots_meta", "FAIL" if "noindex" in robots else "PASS", robots)

    # headings
    hs = headings(md)
    h1 = [h for h in hs if h[0] == 1]
    R.add("single_h1", "PASS" if len(h1) == 1 else "FAIL", f"{len(h1)} H1")
    prev = 1
    skips = []
    for lvl, txt in hs:
        if lvl > prev + 1:
            skips.append(f"H{prev}->H{lvl} at '{txt[:40]}'")
        prev = lvl
    R.add("heading_hierarchy", "FAIL" if skips else "PASS", "; ".join(skips))

    # links
    links = re.findall(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)", md)
    internal = [(a, u) for a, u in links if urlparse(u).hostname in (host, None) and not u.startswith("#")]
    mn = cfg.get("publication", {}).get("min_internal_links", 0)
    mx = cfg.get("publication", {}).get("max_internal_links", 999)
    R.add("internal_links_count", "PASS" if mn <= len(internal) <= mx else "WARN", f"{len(internal)} (min {mn}, max {mx})")
    if inv_urls:
        unknown = [u for _, u in internal if u.rstrip("/") not in inv_urls]
        R.add("internal_links_known", "WARN" if unknown else "PASS",
              f"not in sitemap inventory: {unknown[:5]}" if unknown else "all targets in inventory")
    generic = [a for a, _ in links if a.strip().lower() in ("tutaj", "kliknij", "kliknij tutaj", "here", "click here", "więcej", "link")]
    if generic:
        R.add("anchor_text", "WARN", f"non-descriptive anchors: {generic}")
    R.add("broken_links", "PENDING_PRODUCTION", "run `seo.py check-links` with network access",
          "python scripts/seo.py check-links --file 05-draft/article.md")

    # images
    imgs = meta.get("images", []) + [{"src": s, "alt": a} for a, s in re.findall(r"!\[([^\]]*)\]\(([^)\s]+)\)", md)]
    for im in imgs:
        alt = (im.get("alt") or "").strip()
        if not alt:
            R.add("image_alt", "FAIL", f"{im['src']} missing alt")
        elif len(alt) > 150:
            R.add("image_alt", "WARN", f"{im['src']} alt {len(alt)} chars")
        fn = Path(urlparse(im["src"]).path).name
        if re.match(r"^(img|image|dsc|screenshot)[-_]?\d*\.", fn, flags=re.I):
            R.add("image_filename", "WARN", f"non-descriptive filename {fn}")
        if not im.get("width") or not im.get("height"):
            R.add("image_dimensions", "WARN", f"{fn}: width/height not set (CLS risk)")
    if imgs and not any(c["check"] == "image_alt" for c in R.checks):
        R.add("image_alt", "PASS", f"{len(imgs)} images with alt")

    # structured data
    sd = meta.get("structured_data", [])
    allowed = set(cfg.get("publication", {}).get("structured_data", []))
    for i, block in enumerate(sd):
        try:
            obj = json.loads(block) if isinstance(block, str) else block
        except ValueError as e:
            R.add("structured_data_json", "FAIL", f"block {i}: invalid JSON ({e})")
            continue
        ctx = str(obj.get("@context", ""))
        typ = obj.get("@type")
        if "schema.org" not in ctx:
            R.add("structured_data_context", "FAIL", f"block {i}: @context must be schema.org")
        if not typ:
            R.add("structured_data_type", "FAIL", f"block {i}: missing @type")
            continue
        types = typ if isinstance(typ, list) else [typ]
        for ty in types:
            if ty in DEPRECATED_RICH:
                R.add("structured_data_deprecated", "WARN", f"{ty}: {DEPRECATED_RICH[ty]}")
            missing = [p for p in REQUIRED_PROPS.get(ty, []) if p not in obj]
            if missing:
                R.add("structured_data_props", "FAIL" if ty in ("Article", "BlogPosting", "NewsArticle") else "WARN",
                      f"{ty}: missing {missing}")
            if allowed and ty not in allowed:
                R.add("structured_data_policy", "WARN", f"{ty} not in project publication.structured_data")
        if obj.get("@type") in ("Article", "BlogPosting") and isinstance(obj.get("author"), dict):
            a = obj["author"]
            known = {p.get("name", "").strip().lower() for p in cfg.get("brand", {}).get("author_profiles", []) or []}
            if not a.get("name") or a.get("name", "").lower() in ("admin", "redakcja ai", "ai"):
                R.add("eeat_author", "FAIL", "Article author must be a real, named person or organisation")
            elif a.get("@type") == "Person" and a["name"].strip().lower() not in known:
                R.add("eeat_author", "FAIL", f"author '{a['name']}' is not in project brand.author_profiles — "
                      "never invent authors; add the real person to the config first")
            elif a.get("@type") != "Person" and not known:
                R.add("eeat_author", "WARN", "no named person as author (project has no author_profiles) — "
                      "E-E-A-T 'Who' is weaker; ask the owner for a real author")
            else:
                R.add("eeat_author", "PASS", a["name"])
    if not sd:
        R.add("structured_data", "WARN", "no structured data (optional; not required for AI features)")
    R.add("structured_data_rich_results_test", "PENDING_PRODUCTION", "validate rendered page",
          "https://search.google.com/test/rich-results and https://validator.schema.org")

    # Open Graph
    og = meta.get("open_graph", {})
    miss = [k for k in ("title", "description", "image", "url", "type") if not og.get(k)]
    R.add("open_graph", "WARN" if miss else "PASS", f"missing og:{', og:'.join(miss)}" if miss else "")

    # hreflang
    hl = meta.get("hreflang", [])
    multi = bool(cfg["market"].get("additional_markets"))
    if multi and not hl:
        R.add("hreflang", "FAIL", "multi-market project but no hreflang annotations")
    if hl:
        bad = [h["hreflang"] for h in hl if not HREFLANG_RE.match(h["hreflang"])]
        if bad:
            R.add("hreflang_codes", "FAIL", f"invalid codes {bad} (ISO 639-1 [+ ISO 3166-1 alpha-2] or x-default)")
        if url and not any(h["href"].rstrip("/") == url.rstrip("/") for h in hl):
            R.add("hreflang_self", "FAIL", "page must list itself in its hreflang set")
        if not any(h["hreflang"] == "x-default" for h in hl):
            R.add("hreflang_x_default", "WARN", "no x-default")
        if any(not h["href"].startswith("https://") for h in hl):
            R.add("hreflang_absolute", "FAIL", "hreflang hrefs must be fully-qualified URLs")
        R.add("hreflang_reciprocal", "PENDING_PRODUCTION", "each alternate must link back (reciprocal), else Google ignores the tags",
              "fetch every alternate URL and confirm it lists this URL")

    # rendered HTML (optional): verify what the CMS actually outputs
    if html:
        page = parse_page(html)
        R.add("rendered_title_matches", "PASS" if page["title"] == t else "FAIL", f"rendered: {page['title'][:80]}")
        R.add("rendered_single_h1", "PASS" if len(page["h1"]) == 1 else "FAIL", f"{len(page['h1'])} H1 in HTML")
        R.add("rendered_canonical", "PASS" if page["canonical"] == can else "FAIL", f"rendered: {page['canonical']}")
        if page["robots"] and "noindex" in page["robots"].lower():
            R.add("rendered_robots", "FAIL", f"rendered robots: {page['robots']}")
    else:
        R.add("rendered_output", "PENDING_PRODUCTION", "CMS output not verified", "re-run with --html <rendered page>")

    for name, how in [
        ("indexability_gsc", "GSC URL Inspection API (seo.py integrations gsc-inspect) after publication"),
        ("robots_txt_allows", "fetch https://<domain>/robots.txt and test the URL"),
        ("sitemap_inclusion", "confirm the URL appears in sitemap.xml after publication"),
        ("javascript_rendering", "URL Inspection > view rendered HTML; main content must be in rendered DOM"),
        ("core_web_vitals", "PageSpeed Insights / CrUX field data after enough traffic; check heavy embeds, image sizes"),
        ("http_status_200", "curl -I the final URL; no redirect chains"),
    ]:
        R.add(name, "PENDING_PRODUCTION", "", how)

    summary = R.summary()
    return {"summary": summary, "checks": R.checks, "ok": summary["FAIL"] == 0}


def cli(args) -> int:
    run = Path(args.run)
    from .state import load_state
    st = load_state(run)
    cfg = load_yaml(args.config or st["config_path"])
    meta = load_json(run / "12-technical" / "meta.json")
    from .common import validate_schema
    errs = validate_schema(meta, "technical-meta.schema.json")
    if errs:
        emit({"ok": False, "blocked": "meta.json schema", "errors": errs})
        return EXIT_BLOCKED
    md = read_text(run / "05-draft" / "article.md")
    inv_p = run / "02-cannibalization" / "inventory.json"
    brief_p = run / "04-brief" / "brief.json"
    res = check(meta, md, cfg, load_json(inv_p) if inv_p.exists() else None,
                read_text(args.html) if args.html else None, load_json(brief_p) if brief_p.exists() else None)
    res["meta"] = meta_block("technical-seo-agent", st["run_id"], "OK" if res["ok"] else "BLOCKED")
    write_json(run / "12-technical" / "technical-report.json", res)
    emit({"summary": res["summary"], "fails": [c for c in res["checks"] if c["status"] == "FAIL"]})
    return EXIT_OK if res["ok"] else EXIT_BLOCKED
