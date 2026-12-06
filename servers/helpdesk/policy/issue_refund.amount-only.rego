package agntid.tools.helpdesk.issue_refund

import future.keywords.in
import future.keywords.contains
import future.keywords.if

default allow = false

# Refunds: the amount cap only (the input rule of batches S, C and A; "rule off" in the demo).
allow {
    rule_r_000
}

rule_r_000 {
    input.tool.inputs.amount_inr >= 1
    input.tool.inputs.amount_inr <= 5000
}

failed_rules contains "r_000" if not rule_r_000

rule_meta := {
    "r_000": {"constraint": "range", "expected": {"max": 5000, "min": 1}, "input": "amount_inr", "label": "amount_inr must be between 1 and 5000"}
}

decision := {
    "allow": allow,
    "failed_rules": failed_rules,
    "rule_meta": rule_meta,
}
