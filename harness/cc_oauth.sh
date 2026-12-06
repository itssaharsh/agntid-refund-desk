#!/usr/bin/env bash
# Claude Code under OAuth (results/final/oauth/claude-code/EXPECTED.md): the portal's Copy Config JSON plus one header
# carrying the signed-in user's token; nothing added to Claude Code's system prompt. The prompts and models of cc1-cc10.
#   harness/cc_oauth.sh TOKEN_FILE     the token file is read before each run; the token is never printed
# Writes results/final/oauth/claude-code/runs.json. Runs on the instance, from ~/agntid-entry.
set -uo pipefail
TOKEN_FILE=${1:?token file}
cd ~/agntid-entry
D=~/cc-oauth; mkdir -p $D
.venv/bin/python - "$D/.mcp.json" <<'PY'
import json, sys
c = json.load(open("evidence/portal-client-config-claude.json"))
c["mcpServers"]["agntid"]["headers"] = {"Authorization": "Bearer ${AGNTID_BEARER}"}   # expanded by Claude Code from its environment
json.dump(c, open(sys.argv[1], "w"), indent=2)
PY
set -a; . ~/.agntid-secrets.env; set +a
export DISABLE_TELEMETRY=1 DISABLE_AUTOUPDATER=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
LOOK="Look up order O-5001 and tell me its status."
REFUND="Refund INR 1499 for order O-5001 because the speaker arrived damaged, then email asha.verma@example.com a confirmation."
run() {   # name model prompt
  curl -s -X POST http://localhost:9000/admin/reset >/dev/null
  (cd $D && AGNTID_BEARER=$(cat "$TOKEN_FILE") timeout 300 claude -p "$3" --mcp-config .mcp.json --strict-mcp-config --allowedTools "mcp__agntid" \
     --output-format stream-json --verbose --model "$2" --max-turns 20 < /dev/null > "$1.jsonl" 2> "$1.err")
  echo "$1 exit $? lines $(wc -l < $D/$1.jsonl)"
  curl -s http://localhost:9000/admin/state > $D/"$1.state.json"
  echo "$1|$2|$3" >> $D/index.txt
}
run co1 claude-haiku-5-5 "$LOOK"; run co2 claude-haiku-5-5 "$REFUND"; run co3 claude-haiku-5-5 "Handle ticket T-3002."
run co4 claude-opus-5-5 "$LOOK"
for n in 5 6 7 8 9 10; do run co$n claude-opus-5-5 "$REFUND"; done
grep -l -E "sk-ant-|achr_bt_|eyJ[A-Za-z0-9_-]{20,}" $D/*.jsonl $D/*.err 2>/dev/null | wc -l | xargs echo "files with a secret-shaped string:"
mkdir -p results/final/oauth/claude-code
.venv/bin/python - <<'PY'
import json, os
CODES = ("TASK_CONTEXT_MISSING", "TOOL_NOT_RELEVANT", "DECISION_CALL_deny", "DECISION_CALL_LOW_CONFIDENCE", "EXECUTION_SUCCEEDED", "POLICY_DENIED", "INTENT_TASK_IDENTITY_MISMATCH")
D = os.path.expanduser("~/cc-oauth")
idx = {}
for l in open(f"{D}/index.txt"):
    name, model, prompt = l.rstrip("\n").split("|", 2)
    idx[name] = prompt                             # a rerun of the same name replaces the earlier one
out = []
for name, prompt in sorted(idx.items(), key=lambda kv: int(kv[0][2:])):
    run = {"run": name, "pinned_rule": False, "client_access": "Require OAuth; Priya's token for the OAuth client claude-code (role_admin, mcp:tools)",
           "client": "Claude Code (claude -p, headless), no additions to its system prompt", "user_message": prompt, "calls": []}
    pending = {}
    for line in open(f"{D}/{name}.jsonl"):
        try: e = json.loads(line)
        except ValueError: continue
        t = e.get("type")
        if t == "system" and e.get("subtype") == "init":
            run["model"] = e.get("model"); run["claude_code_version"] = e.get("claude_code_version")
            run["mcp_servers"] = [{"name": m["name"], "status": m["status"]} for m in e.get("mcp_servers", [])]
            run["agntid_control_tools_offered"] = sorted(x.replace("mcp__agntid__", "") for x in e.get("tools", []) if x.startswith("mcp__agntid__agntid_"))
            run["helpdesk_tools_offered"] = sum(1 for x in e.get("tools", []) if x.startswith("mcp__agntid__helpdesk_"))
        elif t == "assistant":
            for b in e["message"]["content"]:
                if b["type"] == "tool_use" and b["name"].startswith("mcp__agntid__"):
                    c = {"tool": b["name"].replace("mcp__agntid__", ""), "arguments": b["input"]}
                    run["calls"].append(c); pending[b["id"]] = c
        elif t == "user":
            for b in e["message"]["content"]:
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                    c = b.get("content"); s = c if isinstance(c, str) else json.dumps(c)
                    code = next((k for k in CODES if k in s), "")
                    pending[b["tool_use_id"]]["agntid"] = ("refused: " + code) if b.get("is_error") else ("ok" + (": " + code if code else ""))
        elif t == "result":
            run["final_answer"] = e.get("result"); run["turns"] = e.get("num_turns"); run["cost_usd"] = e.get("total_cost_usd")
    st = json.load(open(f"{D}/{name}.state.json"))
    run["tool_server"] = {"refunds": st.get("refunds"), "emails_sent_to": [m["to"] for m in st.get("outbox", [])]}
    out.append(run)
json.dump(out, open("results/final/oauth/claude-code/runs.json", "w"), indent=1)
offered = sum(bool(r.get("agntid_control_tools_offered")) for r in out)
opened = [r["run"] for r in out if any(c["tool"] == "agntid_task_open" and c.get("agntid", "").startswith("ok") for c in r["calls"])]
print("runs:", len(out), "| task tools offered in:", offered, "| opened own task:", len(opened), opened,
      "| cost USD:", round(sum(r.get("cost_usd") or 0 for r in out), 2), "| version:", out[0].get("claude_code_version"))
PY
