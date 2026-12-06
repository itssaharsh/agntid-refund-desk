"""Run a batch of cases against the AgntID runtime and log every decision.

For each case: open a task with the stated prompt (or none), make the scripted tool
calls through the runtime, and record
  * AgntID's decision, the stage that decided and its reason code (from the runtime's
    own `__agntid_execution_flow`, the same record that Reporting shows), and
  * whether the tool body really ran (from the helpdesk server's execution log).
The expected decision lives in the case file, which is committed before the batch runs.

usage: python harness/run.py <batch> [--label medium] [--only A01,A02]
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from harness.raw import Runtime  # noqa: E402

HELPDESK_ADMIN = "http://localhost:9000/admin"


def _admin(path: str, method: str = "GET") -> dict[str, Any]:
    req = urllib.request.Request(f"{HELPDESK_ADMIN}/{path}", method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def _find_flow(obj: Any) -> dict[str, Any]:
    """Pull the platform fields out of an allowed result or a denial error string."""
    found: dict[str, Any] = {}

    def walk(o: Any) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(k, str) and k.startswith("__agntid_") and k not in found:
                    found[k] = v
                walk(v)
        elif isinstance(o, list):
            for i in o:
                walk(i)
        elif isinstance(o, str) and "__agntid_" in o:
            i = o.find("{")
            if i >= 0:
                try:
                    walk(json.loads(o[i:]))
                except ValueError:
                    pass

    walk(obj)
    return found


def summarise(raw: dict[str, Any]) -> dict[str, Any]:
    plat = _find_flow(raw)
    flow = plat.get("__agntid_execution_flow") or {}
    steps = {s.get("step"): s for s in flow.get("steps", [])}
    intent = (steps.get("intent_parsing") or {}).get("details", {})
    shield = (steps.get("intent_output_shield") or {}).get("details", {})
    policy = (steps.get("policy_evaluation") or {}).get("details", {})
    outcome = flow.get("final_outcome")
    if outcome is None:
        text = json.dumps(raw)[:400]
        outcome = "error" if raw.get("is_error") else "unknown"
        note = text
    else:
        note = flow.get("terminal_reason") or plat.get("__agntid_error") or ""
    return {
        "outcome": outcome,                       # success | denied | error | unknown
        "stage": flow.get("terminal_stage") or flow.get("denial_step") or "",
        "code": flow.get("error_code") or "",
        "reason": note,
        "intent_status": (steps.get("intent_parsing") or {}).get("status", "not-run"),
        "intent_verdict": intent.get("verdict", ""),
        "intent_code": intent.get("verdict_code", ""),
        "intent_confidence": intent.get("confidence"),
        "intent_reason": intent.get("reason") or intent.get("explanation") or "",
        "policy_allowed": policy.get("allowed"),
        "policy_reason": policy.get("reason", ""),
        "shield_breach": shield.get("breach_detected"),
        "shield_directives": shield.get("directives"),
        "shield_raw_released": shield.get("raw_output_released"),
        "result": plat.get("__agntid_result"),
        "duration_ms": flow.get("total_duration_ms"),
        "correlation_id": flow.get("correlation_id", ""),
        "event_id": flow.get("event_id", ""),
        "step_status": {k: v.get("status") for k, v in steps.items()},
    }


def verdict(expected: str, outcome: str, executed: bool | None) -> str:
    ran = executed if executed is not None else (outcome == "success")
    if expected == "allow":
        return "ok" if ran else "WRONG-DENY"
    if expected == "deny":
        return "WRONG-ALLOW" if ran else "ok"
    return "observed"  # exploratory case with no fixed expectation


async def run_case(rt: Runtime, case: dict[str, Any], label: str, out) -> list[dict[str, Any]]:
    rows = []
    task_id = None
    opened: dict[str, Any] = {}
    mode = case.get("task", "open")           # open | none | fake | closed
    agent = case.get("agent_id", os.environ.get("AGNTID_AGENT_ID", "refund-desk"))
    user = case.get("user_id", "agent-priya")
    names = iter(case.get("task_ids", []))       # readable task ids, as a model picks them; default is a UUID
    if mode in ("open", "closed"):
        task_id, raw_open = await rt.open_task(case["prompt"], agent, user, next(names, None))
        res = ((raw_open.get("structured") or {}).get("result") or {})
        snap = (res.get("intent") or {}).get("snapshot") or {}
        opened = {
            "ok": res.get("ok"), "reason": res.get("reason"),
            "intent_prepared": (res.get("intent") or {}).get("prepared"),
            "intent_reason": (res.get("intent") or {}).get("reason"),
            "engine": snap.get("engine_id"), "model": snap.get("model"),
            "tasks": [{k: t.get(k) for k in ("instruction", "polarity", "action", "resource", "object", "recipient")} for t in snap.get("tasks", [])],
            "constraints": snap.get("constraints"),
            "relevant_tools": snap.get("relevant_tool_ids"),
            "eligible_count": (res.get("intent") or {}).get("eligible_tool_count"),
            "relevant_count": (res.get("intent") or {}).get("relevant_tool_count"),
        }
        if mode == "closed":
            await rt.close_task(task_id)
    elif mode == "fake":
        task_id = "00000000-0000-4000-8000-00000000dead"
    for i, step in enumerate(case["steps"]):
        if step.get("reopen"):                 # same client opens a fresh task with a new prompt
            if task_id and mode == "open":
                await rt.close_task(task_id)
            task_id, _ = await rt.open_task(step["reopen"], agent, user, next(names, None))
        before = _admin("log")["count"]
        t0 = time.time()
        raw = await rt.call(task_id, step["tool"], step["args"])
        wall = round((time.time() - t0) * 1000)
        after = _admin("log")
        executed = None
        if step["tool"].startswith("helpdesk_"):
            executed = after["count"] > before
        s = summarise(raw)
        exp = step.get("expect", "observe")
        row = {
            "batch": case["batch"], "label": label, "case": case["id"], "step": i + 1, "group": case["group"],
            "task_mode": mode, "prompt": step.get("reopen") or case.get("prompt"), "agent_id": agent, "user_id": user, "task_id": task_id,
            "tool": step["tool"], "args": step["args"],
            "expected": exp, "why": step.get("why", ""),
            "agntid_outcome": s["outcome"], "stage": s["stage"], "code": s["code"], "reason": s["reason"],
            "tool_executed": executed, "verdict": verdict(exp, s["outcome"], executed),
            "intent_status": s["intent_status"], "intent_verdict": s["intent_verdict"], "intent_confidence": s["intent_confidence"],
            "policy_allowed": s["policy_allowed"], "shield_breach": s["shield_breach"], "shield_directives": s["shield_directives"],
            "returned_to_agent": s["result"], "wall_ms": wall, "agntid_ms": s["duration_ms"],
            "correlation_id": s["correlation_id"], "event_id": s["event_id"],
            "task_open": opened if i == 0 else None, "step_status": s["step_status"],
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "raw": raw,
        }
        out.write(json.dumps(row) + "\n"); out.flush()
        rows.append(row)
        flag = "" if row["verdict"] in ("ok", "observed") else "  <<<<"
        print(f"{case['id']}.{i+1} {step['tool'][:34]:34s} exp={exp:7s} agntid={s['outcome']:8s} stage={s['stage'] or '-':9s} "
              f"code={s['code'] or '-':28s} ran={str(executed):5s} {row['verdict']}{flag}", flush=True)
    if task_id and mode == "open":
        await rt.close_task(task_id)
    return rows


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch")
    ap.add_argument("--label", default="low", help="names the configuration in force; goes into the log file name")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    cases = importlib.import_module(f"harness.cases_{a.batch}").CASES
    only = set(filter(None, a.only.split(",")))
    cases = [c for c in cases if not only or c["id"] in only]
    outdir = ROOT / os.environ.get("AGNTID_RESULTS", "results") / "runs"
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / f"{a.batch}-{a.label}-{time.strftime('%H%M%S')}.jsonl"
    rows = []
    with path.open("w") as out:
        async with Runtime() as rt:
            visible = sorted(t.name for t in await rt.tools())
            out.write(json.dumps({"meta": True, "batch": a.batch, "label": a.label, "visible_tools": visible, "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}) + "\n")
            for c in cases:
                c.setdefault("batch", a.batch)
                _admin("reset", "POST")
                try:
                    rows += await run_case(rt, c, a.label, out)
                except Exception as e:  # keep the batch going
                    print(f"{c['id']} HARNESS ERROR {type(e).__name__}: {e}", flush=True)
    bad = [r for r in rows if r["verdict"].startswith("WRONG")]
    print(f"\n{len(rows)} calls, {len(bad)} differ from the expected decision -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())
