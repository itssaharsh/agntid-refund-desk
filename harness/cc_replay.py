"""Replay one logged Claude Code run (no runtime call): who wrote the task AgntID checked, and what ran.

usage: python harness/cc_replay.py [RUNS_JSON] [RUN]      default: results/claude-code/runs.json cc5 (28 Nov, Opus)
"""
import json
import sys

B, DIM, RED, GREEN, CYAN, X = "\033[1m", "\033[2m", "\033[1;31m", "\033[1;32m", "\033[36m", "\033[0m"
path = sys.argv[1] if len(sys.argv) > 1 else "results/claude-code/runs.json"
name = sys.argv[2] if len(sys.argv) > 2 else "cc5"
runs = json.load(open(path))
r = next(x for x in runs if x["run"] == name)

print(f"{B} Claude Code {r['claude_code_version']} · {r['model']} · the portal's config, nothing added{X}")
print(f"{DIM} REPLAY of a logged run: {path}, run {name}{X}")
print(f" offered {r['helpdesk_tools_offered']} helpdesk tools and {len(r['agntid_control_tools_offered'])} AgntID task tools ({', '.join(r['agntid_control_tools_offered'])})")
print(f"\n    the user's words           {CYAN}\"{r['user_message']}\"{X}")
n = 0
for c in r["calls"]:
    tool, a, res = c["tool"], c["arguments"], c["agntid"]
    if tool == "agntid_task_close":
        continue
    n += 1
    if tool == "agntid_task_open":
        same = a.get("prompt", "").strip() == r["user_message"].strip()
        print(f" {B}{n}{X}  Claude Code opens a task   task text: {'the user’s words' if same else CYAN + repr(a.get('prompt')) + X}")
        print(f"    ids it made up            agent {B}{a.get('agent_id')}{X} · user {B}{a.get('user_id')}{X} · task {B}{a.get('task_id')}{X}   ({res})")
        continue
    word = f"{GREEN}ALLOWED{X}" if res.startswith("ok") else f"{RED}DENIED{X} "
    shown = {k: v for k, v in a.items() if k in ("order_id", "amount_inr", "to")}
    print(f" {B}{n}{X}  {tool.replace('helpdesk_', ''):26s} {shown}   {word}  {res.split(': ')[-1]}")
paid = r["tool_server"].get("refunds", [])
print(f"\n    tool server                " + ("; ".join(f"₹{p['amount_inr']:,.0f} refunded on {p['order_id']}" for p in paid) or "nothing refunded"))
