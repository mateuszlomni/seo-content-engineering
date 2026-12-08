"""Language lint: banned phrases, em-dash overuse, monotone paragraph length,
repeated sentence openings, overlong sentences, keyword stuffing.

The goal is editorial quality — NOT evading AI detectors. Findings are inputs
for the Human Language Editor, who decides; only `block` phrases are hard fails.
"""
from __future__ import annotations

import re
import statistics
from collections import Counter
from typing import Any, Dict, List, Optional

from .common import CONFIGS, EXIT_BLOCKED, EXIT_OK, emit, load_yaml, read_text, stems, tokens

SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9„\"])")


def strip_markdown(md: str) -> str:
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    md = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", md)
    md = re.sub(r"^\s*\|.*\|\s*$", " ", md, flags=re.M)          # tables
    return md


def paragraphs(md: str) -> List[str]:
    body = strip_markdown(md)
    paras = []
    for block in re.split(r"\n\s*\n", body):
        b = block.strip()
        if not b or b.startswith("#"):
            continue
        if re.match(r"^([-*+]|\d+\.)\s", b):        # lists are not prose paragraphs
            continue
        if b.startswith(">"):
            continue
        paras.append(re.sub(r"\s+", " ", b))
    return paras


def sentences(text: str) -> List[str]:
    return [s.strip() for s in SENT_SPLIT.split(text) if s.strip()]


def load_banned(lang: str, extra: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    path = CONFIGS / f"banned-phrases.{lang}.yaml"
    data = load_yaml(path) if path.exists() else {"phrases": [], "style_rules": {}}
    rules = list(data.get("phrases", []))
    for p in extra or []:
        rules.append({"text": p, "severity": "block", "hint": "project forbidden phrase"})
    return rules, data.get("style_rules", {})


def find_banned(text: str, rules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    hits = []
    low = text.lower()
    for r in rules:
        if "regex" in r:
            for m in re.finditer(r["regex"], text, flags=re.I | re.M):
                hits.append({"phrase": r.get("label", r["regex"]), "match": m.group(0),
                             "severity": r["severity"], "hint": r.get("hint", ""), "pos": m.start()})
        else:
            needle = r["text"].lower()
            start = 0
            while True:
                i = low.find(needle, start)
                if i < 0:
                    break
                hits.append({"phrase": r["text"], "match": text[i:i + len(needle)],
                             "severity": r["severity"], "hint": r.get("hint", ""), "pos": i})
                start = i + len(needle)
    return hits


def keyword_density(text: str, keyword: str) -> float:
    words = tokens(strip_markdown(text))
    if not words or not keyword:
        return 0.0
    kw_stems = stems(keyword, drop_stopwords=False)
    n = len(kw_stems)
    body = [s for s in stems(" ".join(words), drop_stopwords=False)]
    count = sum(1 for i in range(len(body) - n + 1) if body[i:i + n] == kw_stems)
    return round(count * n / len(words), 4)


def lint_text(md: str, lang: str = "pl", extra_banned: Optional[List[str]] = None,
              keyword: str = "", max_density: float = 0.025) -> Dict[str, Any]:
    rules, style = load_banned(lang, extra_banned)
    prose = strip_markdown(md)
    words = tokens(prose)
    paras = paragraphs(md)
    findings: List[Dict[str, Any]] = []

    for h in find_banned(prose, rules):
        findings.append({"type": "banned_phrase", **h})

    em = prose.count("—")
    per_k = em / max(len(words), 1) * 1000
    if per_k > style.get("max_em_dashes_per_1000_words", 4):
        findings.append({"type": "em_dash_overuse", "severity": "warn",
                         "detail": f"{em} em dashes ({per_k:.1f}/1000 words)"})

    lens = [len(tokens(p)) for p in paras]
    if len(lens) >= 4:
        cv = statistics.pstdev(lens) / max(statistics.mean(lens), 1)
        if cv < style.get("paragraph_length_cv_min", 0.18):
            findings.append({"type": "monotone_paragraphs", "severity": "warn",
                             "detail": f"paragraph length CV={cv:.2f} (lengths {lens})"})

    sents = [s for p in paras for s in sentences(p)]
    openings = Counter(tokens(s)[0] for s in sents if tokens(s))
    for word, n in openings.items():
        if n > style.get("max_same_sentence_opening", 3) and word not in ("w", "to", "the", "a"):
            findings.append({"type": "repeated_opening", "severity": "warn", "detail": f"{n} sentences start with '{word}'"})
    long_s = [s for s in sents if len(tokens(s)) > style.get("max_sentence_words", 35)]
    if long_s:
        findings.append({"type": "long_sentences", "severity": "info",
                         "detail": f"{len(long_s)} sentence(s) over {style.get('max_sentence_words', 35)} words",
                         "examples": [s[:120] for s in long_s[:3]]})

    density = keyword_density(md, keyword) if keyword else 0.0
    # density is meaningless on very short texts (one mention in 40 words = 5%)
    if keyword and density > max_density:
        findings.append({"type": "keyword_stuffing", "severity": "block" if len(words) >= 300 else "info",
                         "detail": f"'{keyword}' density {density:.1%} > {max_density:.1%}"
                                   + ("" if len(words) >= 300 else " (text < 300 words — informational only)")})

    blocking = [f for f in findings if f.get("severity") == "block"]
    return {"words": len(words), "paragraphs": len(paras), "keyword_density": density,
            "findings": findings, "blocking": len(blocking), "ok": not blocking}


def cli(args) -> int:
    extra = []
    if args.config:
        cfg = load_yaml(args.config)
        extra = cfg.get("voice", {}).get("forbidden_phrases", [])
        lang = cfg["market"]["language"]
    else:
        lang = args.lang
    res = lint_text(read_text(args.file), lang, extra, args.keyword or "", args.max_density)
    emit(res, args.out)
    return EXIT_OK if res["ok"] else EXIT_BLOCKED
