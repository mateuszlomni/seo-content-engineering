"""WordPress REST API — creates DRAFT posts (Application Passwords auth).
Publishing is only possible when project config allows it AND the final human
approval gate is satisfied (enforced in gate.export)."""
from __future__ import annotations

import base64
import os
from typing import Any, Dict

from ..http import api_json


def create_post(site: str, title: str, markdown_body: str, slug: str, excerpt: str, status: str = "draft") -> Dict[str, Any]:
    user, pwd = os.environ.get("WP_USERNAME"), os.environ.get("WP_APP_PASSWORD")
    if not (site and user and pwd):
        return {"ok": False, "reason": "wordpress_url / WP_USERNAME / WP_APP_PASSWORD missing"}
    if status not in ("draft", "pending", "private", "publish"):
        return {"ok": False, "reason": f"invalid status {status}"}
    html = markdown_to_basic_html(markdown_body)
    auth = base64.b64encode(f"{user}:{pwd}".encode()).decode()
    code, data = api_json(f"{site.rstrip('/')}/wp-json/wp/v2/posts", "POST",
                          {"title": title, "content": html, "slug": slug, "excerpt": excerpt, "status": status},
                          {"Authorization": f"Basic {auth}"})
    if code not in (200, 201):
        return {"ok": False, "reason": f"WordPress HTTP {code}: {str(data)[:300]}"}
    return {"ok": True, "id": data.get("id"), "status": data.get("status"), "link": data.get("link")}


def markdown_to_basic_html(md: str) -> str:
    """Minimal converter (headings, paragraphs, lists, links, bold, tables as pre).
    For production use the CMS's own Markdown support or a vetted library."""
    import html as h
    import re
    out, list_open = [], False
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = block.splitlines()
        if all(re.match(r"^\s*[-*]\s", l) for l in lines):
            items = "".join("<li>" + _inline(re.sub(r"^\s*[-*]\s", "", l)) + "</li>" for l in lines)
            out.append(f"<ul>{items}</ul>")
            continue
        if lines[0].startswith("|"):
            out.append("<pre>" + h.escape(block) + "</pre>")
            continue
        m = re.match(r"^(#{2,6})\s+(.*)", lines[0])
        if m and len(lines) == 1:
            n = len(m.group(1))
            out.append(f"<h{n}>{_inline(m.group(2))}</h{n}>")
            continue
        out.append(f"<p>{_inline(' '.join(lines))}</p>")
    return "\n".join(out)


def _inline(t: str) -> str:
    import html as h
    import re
    t = h.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
