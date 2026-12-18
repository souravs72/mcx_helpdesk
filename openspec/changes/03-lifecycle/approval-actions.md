# Approval-gated ticket actions

## Scope

Complete the lifecycle acceptance for agent reassignment, close, and revoke. Require a reason for these actions. When the lifecycle settings enable close or revoke approval, leave the ticket unchanged while a request is pending, require a different authorized approver, and record the decision against the ticket. Keep reopening on the existing native Helpdesk status and SLA path.

## Design

- Add `MCX Lifecycle Settings` as a Single DocType with independent close, revoke, and reassignment approval switches and one approver role. Defaults remain disabled on regular sites; opted-in demo setup enables the switches once without overwriting manager choices.
- Add `MCX Ticket Approval` as an immutable audit record with ticket, action, target status, source status, reason, requester, decision, approver and timestamps. Only the lifecycle API may create or decide a record. Direct edits and deletion are denied.
- Add POST-only, typed APIs for requesting actions and approving/rejecting requests. Check Helpdesk agent roles, ticket permissions, configured approver role, pending state, no self-approval, and stale source status. Lock the ticket row while making decisions.
- Gate direct `HD Ticket.status` changes in the document hook whenever the relevant approval switch is enabled. Accepted actions still use native `HD Ticket.save()` so Frappe lifecycle hooks and SLA processing run.
- Reassignment requires a reason and uses Helpdesk assignment APIs. A private ticket note provides the audit trail.
- Restrict approval records to their requester and configured approvers. Agent list queries are filtered to the current requester; approvers can review the full queue.
- Keep member replies and Helpdesk native automated status transitions intact.

## Acceptance checks

- A pending request leaves the ticket unchanged and is idempotent per ticket/action.
- Direct status edits cannot bypass configured approval.
- A different authorized manager can approve; unauthorized, self, duplicate, and stale decisions fail safely.
- Rejection leaves ticket state unchanged and stores the decision reason.
- Every completed close, revoke, or reassignment leaves one private reasoned note and an immutable approval/audit record where approval was configured.
- Repeat migrations preserve existing settings, and demo defaults seed only on explicit demo opt-in.

## Frappe constraints

Use `frappe.get_doc(..., for_update=True)`, typed `@frappe.whitelist(methods=["POST"])` functions, server-side role and document permission checks, native document saves, no manual commits, and per-request transaction boundaries. Test in the isolated lifecycle bench only.

## Review result

- Status: accepted for this lifecycle slice; distinct incident/problem/change records remain open in Phase 3.
- Fresh isolated install, two migrations, intake, reopen, approval, child-ticket, and escalation acceptance: PASS.
- Approval flow covers pending idempotency, direct status and native assignment bypass denial, unauthorized and self-approval denial, rejection reason, close/revoke/reassign outcomes, stale source state, and requester/approver list visibility.
- Ruff: all changed Python files pass. Frappe Semgrep: 40 rules on 12 production Python files, 0 findings. A broader scan of synthetic tests surfaces only expected `frappe.set_user` impersonation warnings.
- 100x: sampled approval invariant passes; a disposable mutation that disables `_approval_required()` fails acceptance at the pending-request assertion. All five tracked properties hold.
- Frappe review: typed POST endpoints, ticket and role permission checks, row locks, `HD Ticket.save()` lifecycle, idempotent settings seeding, no raw SQL writes or manual commits.
- `mcx.site` was not changed. gstack review scripts were unavailable in this environment, so this slice was reviewed against installed Frappe skills and the 100x checks.
