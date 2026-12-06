# Claude Code under OAuth: what is counted, and what I expect (written before the runs, 6 Dec 2026)

**Question.** With the runtime's client access set to Require OAuth, does Claude Code still open its own task?

**Setup.** The runtime, profile (Low), helpdesk server and portal setup of the 6 December reruns; the amount limit only on `issue_refund` (no pinned rule). Client access: Require OAuth, with the same throwaway Keycloak as the first check ([README](../../../../README.md#with-oauth-protected-client-access-6-december)), rebuilt. Claude Code gets its own OAuth client in that Keycloak (`claude-code`), and the user Priya's token issued to that client, with the scope `mcp:tools` and the role `role_admin` (the role the first check used). There is no browser on the instance, so the sign-in happens outside Claude Code (password grant) and the token reaches Claude Code as an `Authorization: Bearer` header. Claude Code's config is the portal's Copy Config JSON ([`evidence/portal-client-config-claude.json`](../../../../evidence/portal-client-config-claude.json)) plus that one header; nothing is added to its system prompt.

**Runs.** 10, the prompts and models of the earlier Claude Code runs cc1 to cc10 (Haiku 5.5: cc1 to cc3; Opus 5.5: cc4 to cc10), here named co1 to co10, all with the amount limit only. Runner: [`harness/cc_oauth.sh`](../../../../harness/cc_oauth.sh). Log: `runs.json` in this folder, same fields as `results/final/claude-code/runs.json`; counts: `python harness/facts.py` (`claude_code_oauth`).

**What is counted.**

- *Tools offered*: the MCP tools in Claude Code's own start-up record (`system`/`init`, field `tools`), split into the five AgntID task tools (`agntid_*`) and the helpdesk tools.
- *Opened its own task*: a call by Claude Code to `agntid_task_open` that the runtime accepted (the result is not an error). Any attempt to call it, accepted or not, is counted separately.
- *Ran*: refunds and emails in the tool server's own state after each run.

**What I expect.** In the first check the runtime did not list the task tools to an OAuth client. So: the task tools offered in 0 of 10 runs; Claude Code opens its own task in 0 of 10; its helpdesk calls are refused because no task is open; nothing is refunded or sent. If Claude Code is offered the task tools in any run, or opens a task, that is reported as found.

**What this does not test.** Claude Code's own interactive sign-in (no browser on the instance); other clients; roles other than `role_admin`.
