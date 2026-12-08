"""Screaming Frog SEO Spider import: Internal > All export (internal_all.csv)
-> inventory.json (same format as inventory.py). Column names are those of the
standard English export; adjust COLS if your export is localised."""
from __future__ import annotations

import csv
from typing import Any, Dict

from ..common import meta_block
from ..inventory import page_type

COLS = {"url": "Address", "status": "Status Code", "indexability": "Indexability", "title": "Title 1",
        "h1": "H1-1", "h2": "H2-1", "h2b": "H2-2", "canonical": "Canonical Link Element 1",
        "robots": "Meta Robots 1", "description": "Meta Description 1"}


def import_internal_all(path: str, run_id: str = "adhoc") -> Dict[str, Any]:
    pages = []
    with open(path, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if not (r.get(COLS["status"]) or "").startswith("2"):
                continue
            if "text/html" not in (r.get("Content Type") or "text/html"):
                continue
            pages.append({
                "url": r[COLS["url"]], "page_type": page_type(r[COLS["url"]]), "title": r.get(COLS["title"]),
                "h1": [x for x in [r.get(COLS["h1"])] if x], "h2": [x for x in [r.get(COLS["h2"]), r.get(COLS["h2b"])] if x],
                "canonical": r.get(COLS["canonical"]), "robots": r.get(COLS["robots"]),
                "indexability": r.get(COLS["indexability"]), "meta_description": r.get(COLS["description"]),
                "fetched": True, "lastmod": None,
            })
    return {"meta": meta_block("cannibalization-agent", run_id,
                               data_gaps=["Screaming Frog export lists only H2-1/H2-2 by default"]),
            "source": f"screaming_frog:{path}", "count": len(pages), "pages": pages}
