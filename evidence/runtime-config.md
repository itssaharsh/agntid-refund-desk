# The configuration these results were produced on

Recorded 28 November 2026, 14:25 to 14:35 IST, read from the AgntID portal and from the machine the runtime runs on. Account, organisation and runtime identifiers are left out of this file. Nothing here is a secret.

## Runtime

| | |
|---|---|
| Runtime version | 2.0.0, build 132, branch `main`, commit `c113fde12003`, build date 20 November 2026 |
| Image | `ghcr.io/agntid-ai/achr-runtime:main`, digest `sha256:05c3971ccc4df7d9a96118f0774d6dcae2bd072747fd69f6a15f5fb67f89c519` |
| How it runs | AgntID's Docker Compose file from the Quick Start, unchanged (`/opt/agntid/docker-compose.yml`, service `achr-runtime`, `restart: unless-stopped`); UI on 8080, MCP proxy on 8082 |
| Host | one cloud VM (Ubuntu, 2 vCPU, 8 GB); only SSH is open in its firewall, from two addresses; ports 8080 and 8082 were reached through an SSH tunnel |
| State in the portal | Active, Healthy, Connected; setup 5 of 5; taxonomy schema v1 |
| Update intervals | policy 30 s, health 60 s, commands 5 s (defaults) |

## Protection settings

| Setting | Value | Changed from the Quick Start? |
|---|---|---|
| Protection profile | **Low** (ALL_TOOLS) for batches T, I, A, R, C, S, M, N; Medium and High only for the profile batches (finding 3) and High for finding 4 | yes, per batch |
| Intent protection | **Managed by AgntID** (engine `contextual`; intent checks and Tool Intelligence through AgntID's cloud relay) | no |
| Client access (Operations → Security) | **Unauthenticated**; no OAuth credential configured. The Access Dashboard shows "Open auth: role filtering is bypassed" | no |
| Role grants | defaults (`role_reader`, `role_writer`, `role_admin`); not in effect under open auth | no |
| CLI enforcement | off | no |
| Simulation | disabled | no |
| ML assist for tool classification | not configured | no |

## Tool servers

| | |
|---|---|
| Customer MCP server | `helpdesk`, Streamable HTTP, `http://helpdesk:9000/mcp` on the runtime's Docker network; 13 tools; catalog revision 5 applied |
| How it runs | `docker run -d --name helpdesk --network agntid_default -p 127.0.0.1:9000:9000 helpdesk-mcp` (image built from `servers/helpdesk/`), restart policy `unless-stopped` |
| AgntID's demo servers | off (they were on for the first batches; runs made after they were detached carry `nodemo` in their label, and every later label) |
| Action review | all 13 helpdesk actions approved (`results/classifications-after-change.json`) |
| Label corrected by hand | `draft_reply`: operation OTHER → WRITE (finding 3) |

## Policies on helpdesk actions

| Action | Policy |
|---|---|
| `issue_refund` | until about 13:46 IST: one visual input rule, `amount_inr` Range 1 to 5000 (runs labelled `cap5000`). From about 13:47 IST: the custom Rego in [`servers/helpdesk/policy/issue_refund.rego`](../servers/helpdesk/policy/issue_refund.rego) (runs labelled `pinned`), switched back to the amount-only rule for two Claude Code runs (cc8, cc9) and then on again. Checked at 14:33 IST: the policy in the portal is identical to the file in this repository |
| `delete_customer` | default policy until about 14:25 IST; from then the custom Rego in [`servers/helpdesk/policy/delete_customer.rego`](../servers/helpdesk/policy/delete_customer.rego) (runs labelled `pinned2tools`) |
| `get_order` | default policy. A probe policy that reads the Rego input was attached for one call (`evidence/rego-policy-input.json`) and the original was restored |
| the other 10 actions | default policy, never edited |

## To rebuild it

1. Follow AgntID's Quick Start to a connected runtime and keep intent protection on "Managed by AgntID".
2. Build and start the helpdesk server on the runtime's Docker network and attach it (README, "Set up from scratch", steps 2 and 3).
3. Access Control → Advanced: approve all 13 actions; set `draft_reply`'s operation to WRITE and approve it again. Turn the demo servers off.
4. Set the profile to Low.
5. Access Policies → helpdesk → `issue_refund` → Advanced (Rego): paste `servers/helpdesk/policy/issue_refund.rego`, Validate, Save. Do the same for `delete_customer` with `servers/helpdesk/policy/delete_customer.rego`. The runtime picks each up within its 30-second policy interval.
6. Leave Operations → Security at "Unauthenticated" to match these results.
