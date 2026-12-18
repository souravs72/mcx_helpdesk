# Business-hour L1–L5 escalation

## Requirement

For an open ticket with a failed SLA and escalation enabled, advance at most one configured level per due interval. Measure the interval against the assigned Helpdesk SLA working calendar, including its weekdays, breaks, and holiday list. Assign an enabled Helpdesk agent, raise priority within the configured ladder, record a private ticket note, and queue notices after commit. At L5, notify leadership and the customer at most once per configured business-hour interval. Clear escalation state when the SLA recovers.

## Constraints

- Preserve the native ticket save lifecycle and request transaction boundary.
- Serialize competing scheduler runs by locking the ticket row.
- Keep business-calendar arithmetic pure and independent of Frappe I/O.
- Seed synthetic recipients only when demo mode is explicitly enabled. Fill missing demo values without overwriting existing manager choices.
- Treat the native `HD Escalation Rule` DocType as optional because installed Helpdesk versions differ.

## Acceptance evidence

`verify/run-smoke.sh /home/ascra/Projects/frappe-bench lifecycle` passes in a fresh temporary bench. The controlled-clock scenario crosses a weekend boundary and validates L1 through L5, an invalid missing target, same-time idempotency, a repeat L5 alert, and recovery reset. Nine pure calendar and escalation-rule tests pass. Ruff passes. Frappe Semgrep scans eight modified Python files with 39 rules and zero findings. Three sampled 100x properties hold; their seeded interval, holiday, and L3-cap defects each produce a failing run in `verify/red/`.

## Remaining Phase 3 work

- Approval records and authorization for configured close/revoke actions.
- Distinct incident, problem, and change records linked to tickets, including approval and measurable SLA evidence.
