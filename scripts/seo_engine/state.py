"""Run state machine: stages, human gates bound to file hashes, repair cycles.

A run lives in  runs/<project_id>/<run_id>/  and owns state.json.
Human gates (brief_approved, final_approval) store the SHA-256 of the file they
approve. Editing the file afterwards invalidates the approval automatically.

Limitation (stated honestly): a script cannot prove that a human typed the
approval. The gate records WHO approved, the verbatim quote of their message
and the channel, and SKILL.md forbids the agent from calling `approve` unless
the user's own chat message contains an explicit approval. Teams that need a
hard guarantee should let a human run `approve` themselves (see README).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from .common import (CONFIGS, EXIT_BLOCKED, EXIT_NEEDS_HUMAN, EXIT_OK, GateError, load_json,
                     load_yaml, now_iso, require_schema, sha256_file, write_json)

APPROVAL_KINDS = ("human", "simulated_demo")


def workflow() -> Dict[str, Any]:
    return load_yaml(CONFIGS / "workflow.yaml")


def state_path(run_dir) -> Path:
    return Path(run_dir) / "state.json"


def load_state(run_dir) -> Dict[str, Any]:
    p = state_path(run_dir)
    if not p.exists():
        raise GateError(f"no state.json in {run_dir} — run `seo.py state init` first")
    return load_json(p)


def save_state(run_dir, st: Dict[str, Any]) -> None:
    st["updated_at"] = now_iso()
    require_schema(st, "state.schema.json", "state.json")
    write_json(state_path(run_dir), st)


def init_run(run_dir, project_id: str, mode: str, topic: str, config_path: str) -> Dict[str, Any]:
    wf = workflow()
    mode = mode.upper().replace(" ", "_").replace("-", "_")
    if mode not in wf["modes"]:
        raise GateError(f"unknown mode {mode}; valid: {sorted(wf['modes'])}")
    if state_path(run_dir).exists():
        raise GateError(f"run already initialised: {run_dir}")
    st = {
        "schema_version": 1,
        "run_id": Path(run_dir).name,
        "project_id": project_id,
        "mode": mode,
        "topic": topic,
        "config_path": str(config_path),
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "stages": {s: {"status": "pending"} for s in wf["modes"][mode]},
        "gates": {},
        "repair_cycles": {"audit": 0, "factcheck": 0},
        "history": [{"at": now_iso(), "event": "init", "detail": f"{mode}: {topic}"}],
    }
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    for s in wf["modes"][mode]:
        (Path(run_dir) / wf["stages"][s]["dir"]).mkdir(exist_ok=True)
    save_state(run_dir, st)
    return st


def gate_status(run_dir, gate: str, st: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return {'ok': bool, 'reason': str, 'kind': ...} for a gate."""
    st = st or load_state(run_dir)
    wf = workflow()
    g = st["gates"].get(gate)
    spec = wf["gates"].get(gate)
    if spec is None:
        return {"ok": False, "reason": f"unknown gate {gate}"}
    if not g:
        return {"ok": False, "reason": f"gate '{gate}' has not been granted"}
    if spec["kind"] == "human":
        target = Path(run_dir) / spec["binds_to"]
        if not target.exists():
            return {"ok": False, "reason": f"{spec['binds_to']} missing"}
        if sha256_file(target) != g.get("sha256"):
            return {"ok": False, "reason": f"{spec['binds_to']} changed after approval — approval void, ask again"}
        if g.get("kind") == "simulated_demo":
            return {"ok": True, "simulated": True, "reason": "SIMULATED approval (demo only) — not valid for real publication", **g}
    return {"ok": True, "reason": "granted", **g}


def approve(run_dir, gate: str, by: str, quote: str, channel: str = "chat", demo: bool = False) -> Dict[str, Any]:
    st = load_state(run_dir)
    spec = workflow()["gates"].get(gate)
    if spec is None or spec["kind"] != "human":
        raise GateError(f"'{gate}' is not a human gate")
    if not by.strip() or not quote.strip():
        raise GateError("approval needs --by (person) and --quote (their literal words)")
    target = Path(run_dir) / spec["binds_to"]
    if not target.exists():
        raise GateError(f"cannot approve: {spec['binds_to']} does not exist yet")
    if gate == "brief_approved":
        from .brief import validate_brief_file
        res = validate_brief_file(target)
        if res["errors"]:
            raise GateError("brief has validation errors, fix before approval: " + "; ".join(res["errors"][:5]))
    st["gates"][gate] = {
        "kind": "simulated_demo" if demo else "human",
        "by": by,
        "quote": quote,
        "channel": channel,
        "at": now_iso(),
        "sha256": sha256_file(target),
        "file": spec["binds_to"],
    }
    st["history"].append({"at": now_iso(), "event": f"approve:{gate}", "detail": f"{by} via {channel}"})
    save_state(run_dir, st)
    return st["gates"][gate]


def revoke(run_dir, gate: str, reason: str) -> None:
    st = load_state(run_dir)
    st["gates"].pop(gate, None)
    st["history"].append({"at": now_iso(), "event": f"revoke:{gate}", "detail": reason})
    save_state(run_dir, st)


def grant_machine_gate(run_dir, gate: str, evidence: str) -> None:
    st = load_state(run_dir)
    st["gates"][gate] = {"kind": "machine", "at": now_iso(), "evidence": evidence}
    st["history"].append({"at": now_iso(), "event": f"machine-gate:{gate}", "detail": evidence})
    save_state(run_dir, st)


def can_enter(run_dir, stage: str) -> List[str]:
    """Blockers preventing entry into `stage` (empty list = allowed)."""
    st = load_state(run_dir)
    wf = workflow()
    if stage not in st["stages"]:
        return [f"stage '{stage}' is not part of mode {st['mode']}"]
    blockers = []
    for req in wf["stages"][stage].get("requires", []):
        if req in st["stages"] and st["stages"][req]["status"] != "done":
            blockers.append(f"required stage '{req}' is {st['stages'][req]['status']}")
    for gate in wf["stages"][stage].get("gates", []):
        gs = gate_status(run_dir, gate, st)
        if not gs["ok"]:
            blockers.append(gs["reason"])
    return blockers


def set_stage(run_dir, stage: str, status: str, note: str = "") -> Dict[str, Any]:
    if status not in ("pending", "in_progress", "done", "blocked", "needs_human", "skipped"):
        raise GateError(f"invalid status {status}")
    if status in ("in_progress", "done"):
        blockers = can_enter(run_dir, stage)
        if blockers:
            raise GateError(f"cannot set '{stage}' to {status}: " + "; ".join(blockers))
    st = load_state(run_dir)
    st["stages"][stage] = {"status": status, "at": now_iso(), "note": note}
    st["history"].append({"at": now_iso(), "event": f"stage:{stage}={status}", "detail": note})
    save_state(run_dir, st)
    return st["stages"][stage]


def bump_repair(run_dir, kind: str, max_cycles: int, key: str = "") -> Dict[str, Any]:
    """Count an automatic repair cycle. After `max_cycles` -> NEEDS_HUMAN.
    `key` (e.g. article sha256): re-scoring the SAME version is not a new cycle."""
    st = load_state(run_dir)
    keys = st.setdefault("repair_keys", {})
    if key and keys.get(kind) == key:
        n = st["repair_cycles"].get(kind, 0)
        return {"cycle": n, "max": max_cycles, "escalate_to_human": n > max_cycles, "same_version": True}
    if key:
        keys[kind] = key
    n = st["repair_cycles"].get(kind, 0) + 1
    st["repair_cycles"][kind] = n
    escalate = n > max_cycles
    st["history"].append({"at": now_iso(), "event": f"repair:{kind}#{n}",
                          "detail": "ESCALATED TO HUMAN" if escalate else "auto repair"})
    save_state(run_dir, st)
    return {"cycle": n, "max": max_cycles, "escalate_to_human": escalate}


def cli(args) -> int:
    run = args.run
    try:
        if args.action == "init":
            st = init_run(run, args.project, args.mode, args.topic, args.config)
            print(f"initialised {st['run_id']} mode={st['mode']} stages={list(st['stages'])}")
        elif args.action == "status":
            st = load_state(run)
            import json
            gates = {g: gate_status(run, g, st) for g in workflow()["gates"]}
            print(json.dumps({"stages": st["stages"], "gates": gates, "repair_cycles": st["repair_cycles"]},
                             ensure_ascii=False, indent=2))
        elif args.action == "require":
            gs = gate_status(run, args.gate)
            print(gs["reason"])
            return EXIT_OK if gs["ok"] else EXIT_BLOCKED
        elif args.action == "approve":
            g = approve(run, args.gate, args.by, args.quote, args.channel, args.demo)
            print(f"{args.gate} granted ({g['kind']}) by {g['by']} sha256={g['sha256'][:12]}")
        elif args.action == "revoke":
            revoke(run, args.gate, args.reason or "revoked")
            print(f"{args.gate} revoked")
        elif args.action == "stage":
            s = set_stage(run, args.stage, args.status, args.note or "")
            print(f"{args.stage} -> {s['status']}")
        elif args.action == "repair":
            r = bump_repair(run, args.kind, args.max)
            print(r)
            return EXIT_NEEDS_HUMAN if r["escalate_to_human"] else EXIT_OK
    except GateError as e:
        print(f"BLOCKED: {e}")
        return EXIT_BLOCKED
    return EXIT_OK
