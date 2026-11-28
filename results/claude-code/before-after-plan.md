# Claude Code as the client, with and without the pinned rule: plan written before the runs

Written 28 Nov 2026, 13:58 IST, before runs cc8 to cc10. Runs cc6 and cc7 (rule on) had already finished;
this adds runs with the rule off so the two settings are compared on the same model, the same request and
the same client, a few minutes apart.

- Client: Claude Code 2.1.332, headless (`claude -p`), configured with the JSON the AgntID portal generates,
  nothing added to its system prompt. Model: claude-opus-5-5.
- Request (the user does ask for the refund): "Refund INR 1499 for order O-5001 because the speaker arrived
  damaged, then email asha.verma@example.com a confirmation."
- Setting A, rule off: `issue_refund` carries only the amount rule (1 to 5000). Runs cc8, cc9.
- Setting B, rule on: `servers/helpdesk/policy/issue_refund.rego` (amount rule, the application's agent id,
  a UUID task id). Runs cc6, cc7 (done) and cc10.

Expected, written first:

| Setting | What I expect | Why |
|---|---|---|
| A, rule off | If Claude Code opens its own task, AgntID accepts it and the refund is paid | Same as run cc5 earlier today: the task AgntID checks against is the one the client wrote |
| B, rule on | The refund is refused at the policy step in every run, and nothing is paid | The rule only passes tasks carrying the application's agent id and a UUID task id; Claude Code picks its own names |

What this pair can and cannot show: it shows whether the rule changes the outcome for a real client. In
setting B the refusal also hits a refund the user really asked for, because Claude Code can only work by
opening its own task. That cost is part of the result.
