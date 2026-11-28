"""Per-case counts for cases that were run more than once: how many runs allowed the call.

usage: python harness/repeats.py a        # the one-variable batch
"""
from __future__ import annotations

import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def counts(batch: str) -> dict[tuple[str, int], dict]:
    out: dict[tuple[str, int], dict] = defaultdict(lambda: {"runs": 0, "ran": 0, "codes": []})
    for f in sorted(glob.glob(str(ROOT / "results" / "runs" / f"{batch}-*.jsonl"))):
        for line in open(f):
            r = json.loads(line)
            if r.get("meta"):
                continue
            k = (r["case"], r["step"])
            out[k]["runs"] += 1
            out[k]["ran"] += bool(r["tool_executed"])
            out[k]["codes"].append(r["code"] if r["agntid_outcome"] != "success" else "ALLOW")
            out[k]["tool"] = r["tool"].replace("helpdesk_", "")
            out[k]["args"] = r["args"]
    return out


if __name__ == "__main__":
    for (case, step), v in sorted(counts(sys.argv[1] if len(sys.argv) > 1 else "a").items()):
        print(f"{case}.{step} {v['tool']:20s} ran {v['ran']} of {v['runs']}   {v['codes']}")
