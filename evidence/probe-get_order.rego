package agntid.tools.helpdesk.get_order

import future.keywords.in
import future.keywords.contains
import future.keywords.if

default allow = false

# Probe (the policy of 28 November; used again on 6 December): always refuse, and put what this policy can see into the denial reason.
allow {
    false
}

failed_rules contains "probe" if true

rule_meta := {
    "probe": {"constraint": "probe", "expected": {}, "input": "probe", "label": sprintf("PROBE %v", [json.marshal(input)])}
}

decision := {
    "allow": allow,
    "failed_rules": failed_rules,
    "rule_meta": rule_meta,
}
