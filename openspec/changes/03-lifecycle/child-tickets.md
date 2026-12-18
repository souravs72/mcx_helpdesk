# Child tickets: isolated, conditional lifecycle

## Accepted behavior

- A Helpdesk agent with read access to a parent may create a child for an active Helpdesk department, including another department.
- Child tickets are internal work records: they do not inherit customer, contact, requester, or parent description data.
- Only agents and system administrators can read or list child records. A normal member's parent detail response contains neither child summaries nor parent links.
- A ticket may not be its own parent, a child of a child, or be moved/re-parented after creation. A parent with children cannot be deleted.
- A parent cannot be resolved while any child remains unresolved. Resolving the last child can resolve the parent only when the “Resolve Parent After All Children” option is enabled in MCX Escalation Settings. This uses normal Helpdesk save lifecycle and records a private Info comment.
- SLA ownership and status of each ticket remain with native Helpdesk. Parent closure does not bulk-change children.

## Design choices

The branch had no child-ticket API or lifecycle handler even though the SOW expects cross-department work. The existing original checkout contained a candidate implementation that monkey-patched Helpdesk permission/query behavior and used `db.set_value` to close every child when a parent closed. That candidate is not adopted. This implementation uses Frappe's `has_permission` hook, HD Ticket document events, explicit agent APIs, a protected Link field and an after-commit queued parent resolution. Customer visibility is additionally protected by leaving member identity fields blank on children. No runtime patch to Helpdesk is required.

## Verification evidence required

On fresh synthetic MariaDB: cross-team child created by a Trading agent routes to Logistics; customer fields remain blank; member cannot read or create/list child; the member's parent detail omits child links; parent close and delete fail while work remains; child resolution leaves the parent open by default; enabling the Desk settings option permits parent resolution through the normal controller; repeat resolution is idempotent. Run repeated migration after installing the parent field to prove upgrade safety.

## Remaining phase 3 work

This slice does not provide approval-request workflows, incident/problem/change records, business-hours L1-L5 escalations, or deterministic clock-based escalation tests. These remain explicit phase gates.
