# Distinct incident, problem, and change records

## SOW trace

Sections 2.1 and 3.1 require distinct incidents, service requests, problems, changes, and knowledge records. Problems link related incidents for RCA; changes follow an approval process; ticket SLAs remain measurable. Section 3.2 requires an incident/RCA/channel-health MIS view.

## Design

- Keep Helpdesk `HD Ticket` as the incident and service-request work item. Add a controlled `MCX Work Record Type` value (`Incident` or `Service Request`) without overloading Helpdesk's issue taxonomy or SLA fields.
- Add `MCX Problem` with root-cause status and a child table of related incident tickets. Reject duplicate and missing links; derive measurable response and resolution evidence from the linked tickets' native SLA fields.
- Add `MCX Change Request` with risk, implementation and rollback plans, affected ticket/problem links, lifecycle status, requester, decision reason, and approver. Only a different Agent Manager or System Manager can approve/reject a pending change. Rejected or unauthorized decisions leave the change unchanged.
- Use Frappe metadata, controller validation and document lifecycle. Keep permissions server-side, approval decisions transactional and track-changes enabled. Demo records are deterministic and seeded only when demo mode is explicitly enabled.
- Leave detailed preliminary/full RCA timers and corrective/preventive action tracking for the SOW's Phase 7 RCA slice; this proposal only establishes the distinct Problem record and links.

## Acceptance

- A ticket can be recorded explicitly as Incident or Service Request without changing its issue type, department routing or SLA.
- An agent can create a Problem and link one or more incidents; duplicates and non-ticket references are rejected. Linked ticket SLA values remain queryable for evidence.
- A change request remains pending until an authorized, non-requesting manager decides it. Direct approval-state edits fail. The decision and reason are traceable on the record.
- Demo seeding is idempotent and opt-in. Fresh install plus two migrations preserve pre-existing data.
- Synthetic role-based acceptance covers permitted and denied reads/actions. Ruff, Frappe Semgrep, `git diff --check`, and sampled 100x property checks pass.

## Review result

- Fresh isolated lifecycle acceptance: PASS, including a fresh install, two repeat migrations, the role-based approval flow, child-ticket flow, escalation flow and twice-run demo seed.
- Frappe checks: Ruff passes. Frappe Semgrep ran 39 Python rules across 21 touched Python files. No findings outside seven `frappe.set_user` warnings in explicit synthetic seeding and role-based tests. The seed requires the synthetic Agent identity for independent manager approval and restores the prior identity in `finally`.
- Approval integrity: a disposable mutation removing the Change Request status guard failed acceptance at the expected direct-edit denial.
- No writes were made to mcx.site; all integration checks used the isolated synthetic site.
- Scope: SOW request/knowledge are represented by the existing HD Ticket / HD Article models. Detailed RCA deadlines and actions remain Phase 7. Controlled-clock escalation and proactive-alert boundaries are now covered in Phase 3.
