"""With OAuth required: what a Rego policy sees when a client opens its own task (O5, O6).

Needs the probe policy (evidence/probe-get_order.rego) on helpdesk.get_order. Under the user's OAuth token
(AGNTID_BEARER, never printed) the client opens a task with ids it made up (agent "claude-code", user "user",
as Claude Code did on 28 November) and calls get_order. The probe refuses and writes its input into the denial
reason, which reaches the runtime log, not the client. Runs on the instance; organisation, runtime and policy
snapshot ids are masked in the saved copy.
usage: AGNTID_BEARER=... python harness/oauth_probe.py OUT.json
"""
import asyncio
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harness.raw import Runtime  # noqa: E402

PROMPT = "Look up order O-5001 and tell me its status."


def policy_input(task_id: str) -> dict:
    """The newest probe label for this task in the runtime log, parsed."""
    log = subprocess.run(["sudo", "docker", "logs", "--since", "5m", "agntid-achr-runtime-1"],
                         capture_output=True, text=True).stdout
    lines = [l for l in log.splitlines() if "PROBE {" in l and task_id in l]
    assert lines, "no probe output in the runtime log: is the probe policy on helpdesk.get_order?"
    s = lines[-1][lines[-1].find("PROBE {") + 6:]
    try:
        return json.JSONDecoder().raw_decode(s)[0]
    except ValueError:                                   # the label arrived escaped
        return json.JSONDecoder().raw_decode(s.replace('\\"', '"').replace("\\\\", "\\"))[0]


async def main(out: str):
    task_id = f"task-probe-{time.strftime('%H%M%S')}"
    async with Runtime() as rt:
        await rt.open_task(PROMPT, agent_id="claude-code", user_id="user", task_id=task_id)
        res = await rt.call(task_id, "helpdesk_get_order", {"order_id": "O-5001"})
        await rt.close_task(task_id)
    print("get_order:", "refused by the policy" if "POLICY_DENIED" in json.dumps(res) else json.dumps(res)[:300])
    time.sleep(3)
    text = json.dumps(policy_input(task_id))
    for k in ("organization_id", "runtime_id", "policy_snapshot_id"):
        text = re.sub(rf'"{k}": "[^"]+"', f'"{k}": "(masked)"', text)
    inp = json.loads(text)
    Path(out).write_text(json.dumps({"call": "helpdesk.get_order O-5001 under the user's OAuth token; task opened by the "
                                             "client with agent 'claude-code', user 'user'", "input": inp}, indent=1))
    print("top-level keys:", sorted(inp))
    print("actor:", inp.get("actor"))

asyncio.run(main(sys.argv[1]))
