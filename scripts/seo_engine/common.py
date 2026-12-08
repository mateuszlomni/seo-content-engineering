"""Shared helpers: IO, hashing, YAML/JSON loading, schema validation, exit codes.

Python 3.9+, stdlib only except PyYAML (needed for *.yaml configs).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parents[2]          # skill root
SCHEMAS = ROOT / "schemas"
CONFIGS = ROOT / "configs"

# Exit codes shared by every command, so the orchestrator can branch on them.
EXIT_OK = 0
EXIT_WARN = 0            # warnings never fail a command
EXIT_BLOCKED = 2         # a gate / validation rule blocks the workflow
EXIT_NEEDS_HUMAN = 3     # cannot continue without a human decision
EXIT_USAGE = 64


class GateError(Exception):
    """Raised when a hard rule blocks the workflow."""


# --------------------------------------------------------------------------- IO

def load_yaml(path) -> Any:
    try:
        import yaml  # type: ignore
    except ImportError:  # pragma: no cover
        sys.stderr.write("PyYAML is required: pip install -r requirements.txt\n")
        raise
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_json(path) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_any(path) -> Any:
    p = str(path)
    if p.endswith((".yaml", ".yml")):
        return load_yaml(p)
    return load_json(p)


def write_json(path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def append_jsonl(path, record) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_text(path) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def today() -> _dt.date:
    return _dt.date.today()


def parse_date(value: str) -> _dt.date:
    return _dt.date.fromisoformat(value[:10])


def emit(result: Dict[str, Any], out: Optional[str] = None) -> None:
    """Print a JSON result to stdout and optionally write it to a file."""
    if out:
        write_json(out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


# ----------------------------------------------------------------- text utils

_PL_MAP = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def ascii_fold(text: str) -> str:
    text = text.translate(_PL_MAP)
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


WORD_RE = re.compile(r"[0-9A-Za-zÀ-ž]+", re.UNICODE)

STOPWORDS = set(
    """a aby ale albo bo by być co czy dla do gdy i ich ile im in jak jako jest je
    jego jej już ma mają może na nad nie niż o od oraz po pod przez przy się są ta
    tak tam te tego tej to tu ty u w we z za ze że który która które których
    the a an and or of to in on for with is are be by as at from how what why""".split()
)


def tokens(text: str) -> List[str]:
    return [t.lower() for t in WORD_RE.findall(text or "")]


def stem(token: str, length: int = 5) -> str:
    """Crude prefix stemmer. Polish is highly inflected; a prefix of 5 letters
    groups most inflections (pompa/pompy/pompą -> pompa/pompy...). It is a
    heuristic and is labelled as such in every report that uses it."""
    t = ascii_fold(token.lower())
    return t[:length] if len(t) > length else t


def stems(text: str, drop_stopwords: bool = True) -> List[str]:
    return [stem(t) for t in tokens(text) if not (drop_stopwords and t in STOPWORDS)]


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def containment(needle: Iterable[str], hay: Iterable[str]) -> float:
    """Share of `needle` stems found in `hay` (asymmetric)."""
    sn, sh = set(needle), set(hay)
    if not sn:
        return 0.0
    return len(sn & sh) / len(sn)


def slugify(text: str) -> str:
    t = ascii_fold(text.lower())
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return re.sub(r"-{2,}", "-", t)


# ------------------------------------------------------------ schema checking

def validate_schema(data: Any, schema_name: str) -> List[str]:
    from .minischema import validate

    schema = load_json(SCHEMAS / schema_name)
    return validate(data, schema)


def require_schema(data: Any, schema_name: str, label: str) -> None:
    errors = validate_schema(data, schema_name)
    if errors:
        raise GateError(f"{label} does not match {schema_name}: " + "; ".join(errors[:15]))


def meta_block(agent: str, run_id: str, status: str = "OK", inputs: Optional[List[str]] = None,
               blockers: Optional[List[str]] = None, data_gaps: Optional[List[str]] = None) -> Dict[str, Any]:
    """Standard hand-off envelope (see references/handoff-contracts.md)."""
    return {
        "agent": agent,
        "run_id": run_id,
        "created_at": now_iso(),
        "status": status,
        "inputs": inputs or [],
        "blockers": blockers or [],
        "data_gaps": data_gaps or [],
    }


def env_present(*names: str) -> bool:
    return all(os.environ.get(n) for n in names)
