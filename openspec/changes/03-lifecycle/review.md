# Phase 3 review: child tickets

- Frappe lifecycle: HD Ticket field is added through `create_custom_fields`; validation, deletion, after-commit jobs and native `.save()` are used. No manual commits, direct child status writes, core monkey patches, or raw SQL.
- Permissions: creation/list RPCs are POST/GET and agent-gated; parent read permission is rechecked; a `has_permission` hook blocks all non-agent reads of child documents. Member identity fields are blank on child records and portal payloads explicitly remove relationship fields.
- Integrity: no self-parent, nesting, existing-ticket reparenting, orphan-producing parent delete, or premature parent resolution. Parent and child creation/deletion paths lock the parent row to serialize relationship changes. Parent auto-resolution is manager-configurable in MCX Escalation Settings and queued only after the child transaction commits; retries are idempotent.
- Verification: fresh synthetic MariaDB install plus two migrations; intake, lifecycle, reopening, and child flows pass. Ruff and `git diff --check` pass. Frappe Semgrep 1.189.0 with the bench-root rules scanned all seven changed Python files and returned zero findings. Email HTML parser emits known CSS 2.1 warnings.
- Scope: this review accepts only the child-ticket slice. Approval-request queue, incident/problem/change records, business-hours L1-L5 escalation tiers, and controlled-clock tests remain open.


## Business-hour escalation review

- Fresh isolated lifecycle acceptance: PASS (activation, intake, reopen, child-ticket, and escalation flows).
- Escalation coverage: weekday/weekend elapsed-time calculation, break and holiday exclusions, level progression, missing-recipient failure, no duplicate progression at the same clock time, L5 repeat notification, and recovery reset.
- Pure business-calendar and escalation-level unit tests: 9 passed.
- Ruff: all changed Python files passed.
- Frappe Semgrep: 39 rules, 8 Python files, 0 findings.
- 100x properties: escalation step, holiday exclusion, and integrated lifecycle escalation all hold at sampled level; seeded defects fail in `verify/red/`.
- Review corrections: made existing singleton demo seeding idempotent and non-overwriting; guarded optional native escalation DocType; used canonical Helpdesk `Standard` SLA and Contact fields; retained legacy interval behavior when the new business-hour setting is unset.
- `mcx.site` remains unchanged. Approval workflow and distinct ITIL records remain open.
