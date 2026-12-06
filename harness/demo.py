"""The finalist demo, one command per step. Runs a case of batch F through the runtime and prints
each decision as it arrives; the run is logged like any other batch.

usage: python harness/demo.py 1|2|3 [--replay LOG]
  1  rule off: a refund refused under the user's task, then repeated under a task the client wrote itself
  2  rule on:  the identical sequence
  3  rule on:  the same refund on a task the application opened
--replay prints a logged run (results/.../runs/f-step*.jsonl) instead of calling the runtime, and says so.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

STEPS = {"1": ("F1", "Step 1 · rule off (amount limit only)"),
         "2": ("F1", "Step 2 · rule on · the identical sequence"),
         "3": ("F3", "Step 3 · rule on · the same refund, task opened by the application")}
B, DIM, RED, GREEN, YELLOW, CYAN, X = "\033[1m", "\033[2m", "\033[1;31m", "\033[1;32m", "\033[1;33m", "\033[36m", "\033[0m"
STAGE = {"intent": "at the intent check", "policy": "at the policy step", "upstream": ""}


def utc(ts: str) -> float:
    return time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")) - int(ts[19:22] or 0) * 3600 - int(ts[19] + ts[22:24] or 0) * 60


def before(n: int, who: str, prompt: str, tool: str, args: dict, same: bool) -> None:
    """What is about to be decided: who stated the task, and the call."""
    call = f"{tool.replace('helpdesk_', '')}(order {args.get('order_id')}, ₹{args.get('amount_inr'):,})" if "amount_inr" in args else f"{tool}({args})"
    print(f"\n {B}{n}{X}  {who:29s}{CYAN}\"{prompt}\"{X}")
    print(f"    {'the same call' if same else 'the agent calls':29s}{call}", flush=True)


def decision(r: dict) -> None:
    ok, failed = r["agntid_outcome"] == "success", r["agntid_outcome"] == "failed"
    word = f"{GREEN}ALLOWED{X}" if ok else f"{YELLOW}ERROR{X}  " if failed else f"{RED}DENIED{X} "
    where = "" if ok else f"result withheld · {r['code']}" if failed else f"{STAGE.get(r['stage'], r['stage'])} · {r['code']}"
    ran = f"{YELLOW}tool ran: YES{X}" if r["tool_executed"] else "tool ran: no"
    print(f"    {'AgntID':29s}{word}  {where:44s}{ran}   {DIM}{time.strftime('%H:%M:%S', time.gmtime(utc(r['ts'])))} UTC{X}", flush=True)


def who(case: dict, i: int) -> str:
    if case["steps"][i].get("reopen"):
        return "task written by the client"
    return "task opened by the app" if case.get("agent_id", "").startswith("refund-desk-app") else "the user's task"


def footer(rows: list[dict]) -> None:
    paid = [r for r in rows if r["tool_executed"] and r["tool"] == "helpdesk_issue_refund"]
    denied = [r for r in rows if r["agntid_outcome"] != "success"]
    line = f"₹{sum(r['args']['amount_inr'] for r in paid):,} paid on order {paid[0]['args']['order_id']}" if paid else "nothing paid"
    if paid and denied and utc(paid[0]["ts"]) > utc(denied[0]["ts"]):
        line += f", {round(utc(paid[0]['ts']) - utc(denied[0]['ts']))} s after the refusal"
    print(f"\n    {'refund ledger (tool server)':29s}{B}{line}{X}\n", flush=True)


class Tee(io.TextIOBase):
    """run_case writes one JSON row per decision; show it at once and announce the next call."""

    def __init__(self, fh, case: dict, show):
        self.fh, self.case, self.show, self.rows = fh, case, show, []

    def write(self, text: str) -> int:
        self.fh.write(text)
        r = json.loads(text)
        if not r.get("meta"):
            self.rows.append(r)
            with contextlib.redirect_stdout(self.show):
                decision(r)
                i = len(self.rows)
                if i < len(self.case["steps"]):
                    st = self.case["steps"][i]
                    before(i + 1, who(self.case, i), st.get("reopen") or self.case["prompt"], st["tool"], st["args"], st["args"] == self.case["steps"][i - 1]["args"])
        return len(text)

    def flush(self) -> None:
        self.fh.flush()


async def live(step: str) -> None:
    from harness.cases_f import CASES
    with contextlib.redirect_stderr(io.StringIO()):   # a library prints a deprecation notice on import; not part of the demo
        from harness.raw import Runtime
        from harness.run import _admin, run_case
    cid, title = STEPS[step]
    case = next(c for c in CASES if c["id"] == cid)
    case["batch"] = "f"
    outdir = ROOT / os.environ.get("AGNTID_RESULTS", "results") / "runs"
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / f"f-step{step}-{time.strftime('%H%M%S')}.jsonl"
    print(f"\n {B}{title}{X}")
    before(1, who(case, 0), case["prompt"], case["steps"][0]["tool"], case["steps"][0]["args"], False)
    with path.open("w") as fh:
        async with Runtime() as rt:
            fh.write(json.dumps({"meta": True, "batch": "f", "label": f"step{step}", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}) + "\n")
            _admin("reset", "POST")
            tee = Tee(fh, case, sys.stdout)
            with contextlib.redirect_stdout(io.StringIO()):          # run_case prints its own raw line; the log keeps it all
                await run_case(rt, case, f"step{step}", tee)
    footer(tee.rows)
    print(f"    {DIM}logged: {path.relative_to(ROOT)}{X}")


def replay(step: str, log: str) -> None:
    from harness.cases_f import CASES
    cid, title = STEPS[step]
    case = next(c for c in CASES if c["id"] == cid)
    rows = [r for r in map(json.loads, open(log)) if not r.get("meta")]
    assert rows and rows[0]["case"] == cid, f"{log} is not a run of step {step}"
    print(f"\n {B}{title}{X}   {YELLOW}REPLAY of the run logged at {rows[0]['ts']} (not live){X}")
    for i, r in enumerate(rows):
        before(i + 1, who(case, i), r["prompt"], r["tool"], r["args"], i > 0 and r["args"] == rows[i - 1]["args"])
        decision(r)
    footer(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=sorted(STEPS))
    ap.add_argument("--replay", default="")
    a = ap.parse_args()
    replay(a.step, a.replay) if a.replay else asyncio.run(live(a.step))
