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

## Approval-gated lifecycle review

- Fresh isolated lifecycle acceptance: PASS (activation, intake, reopen, approval, child-ticket, and escalation flows).
- Frappe lint: all changed Python files pass Ruff. Frappe Semgrep: 40 rules on 12 production files, 0 findings; broader test scanning surfaces only expected user impersonation warnings.
- Authorization: requester/approver visibility is enforced by document permission and query-condition hooks. Agents only list their own approvals; configured approvers can review the full queue.
- Approval behavior: request idempotency, immutable request fields, one final decision, self-approval denial, stale-state checks, rejection reason, and native ticket/assignment actions pass synthetic acceptance.
- 100x: approval invariant holds, and the seeded mutation that disables the configured gate fails the acceptance check. Existing activation and escalation properties were rerun and synchronized.
- Manual review: no intermediate commit/rollback, raw SQL writes, or core framework patches; actions use permission checks, row locks, Frappe document lifecycle and Helpdesk assignment APIs.
- gstack launcher scripts were missing in this environment. Frappe skills and 100x review were used instead; this is the one review-tool limitation.
- Scope: distinct incident/problem/change records remain open in Phase 3; phases 4–8 and live MCX activation remain open.
