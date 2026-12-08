"""Minimal JSON-Schema (draft-07 subset) validator, so the system has no
dependency on the `jsonschema` package.

Supported keywords: type, required, properties, additionalProperties (bool or
schema), items, enum, const, minimum, maximum, minLength, maxLength, pattern,
minItems, maxItems, uniqueItems, anyOf, oneOf, $ref (local "#/definitions/x").
Anything else is ignored, so keep schemas inside this subset.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "null": type(None),
}


def _is_type(value: Any, t: str) -> bool:
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    py = _TYPES.get(t)
    return isinstance(value, py) if py else True


def _resolve(ref: str, root: Dict[str, Any]) -> Dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"only local $ref supported: {ref}")
    node: Any = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def validate(data: Any, schema: Dict[str, Any], root: Dict[str, Any] = None, path: str = "$") -> List[str]:
    root = root or schema
    errs: List[str] = []
    if "$ref" in schema:
        return validate(data, _resolve(schema["$ref"], root), root, path)

    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        if not any(_is_type(data, x) for x in types):
            return [f"{path}: expected {t}, got {type(data).__name__}"]

    if "enum" in schema and data not in schema["enum"]:
        errs.append(f"{path}: {data!r} not in {schema['enum']}")
    if "const" in schema and data != schema["const"]:
        errs.append(f"{path}: must equal {schema['const']!r}")

    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            errs.append(f"{path}: {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errs.append(f"{path}: {data} > maximum {schema['maximum']}")

    if isinstance(data, str):
        if "minLength" in schema and len(data) < schema["minLength"]:
            errs.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and len(data) > schema["maxLength"]:
            errs.append(f"{path}: longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errs.append(f"{path}: does not match /{schema['pattern']}/")

    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errs.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errs.append(f"{path}: more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            seen = [repr(x) for x in data]
            if len(seen) != len(set(seen)):
                errs.append(f"{path}: items not unique")
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(data):
                errs += validate(item, schema["items"], root, f"{path}[{i}]")

    if isinstance(data, dict):
        for req in schema.get("required", []):
            if req not in data:
                errs.append(f"{path}: missing required '{req}'")
        props = schema.get("properties", {})
        addl = schema.get("additionalProperties", True)
        for k, v in data.items():
            if k in props:
                errs += validate(v, props[k], root, f"{path}.{k}")
            elif addl is False:
                errs.append(f"{path}: unexpected property '{k}'")
            elif isinstance(addl, dict):
                errs += validate(v, addl, root, f"{path}.{k}")

    if "anyOf" in schema:
        if all(validate(data, s, root, path) for s in schema["anyOf"]):
            errs.append(f"{path}: matches none of anyOf")
    if "oneOf" in schema:
        n = sum(1 for s in schema["oneOf"] if not validate(data, s, root, path))
        if n != 1:
            errs.append(f"{path}: matches {n} of oneOf (need exactly 1)")
    return errs
