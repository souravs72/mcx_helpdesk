# Phase 4 — Sales relationship and daily agenda

## Source requirements

Derived from SOW sections 3.1.7 (Sales), 3.1.8 (Agenda and meetings), and 3.2 (MIS / Member 360). The SOW is a requirements source; its wording does not authorize arbitrary access to member support data.

- Each Member must be mapped to a Sales owner.
- Sales users must only see their mapped Members' support summary and may add comments; agents retain full ticket access.
- Prospect records and conversion must preserve contact and interaction history.
- The daily agenda must combine actionable SLA risks, follow-ups and meetings, record end-of-day outcomes, and support supervisor summaries.
- Meeting invitations/reminders must use the installed Frappe calendar and mail behavior.

## Architecture decisions

- Reuse installed CRM Lead, CRM Organization, CRM Task and Frappe Event. Do not fork their sales, activity, task or calendar lifecycles.
- Keep MCX schema, controllers, permission rules and any Desk entry points in `mcx_helpdesk`; do not modify `apps/crm`, Helpdesk or Frappe core.
- Store the Member's Sales owner on HD Customer. Link CRM Organizations and CRM Leads only when CRM is installed; missing CRM is a supported configuration.
- Do not grant Sales User generic HD Ticket read/list rights. Expose a narrow server-side summary endpoint scoped by the Member's assigned owner, and a separate comment action that validates the same mapping and creates only an internal comment.
- Keep manager visibility role-gated and explicit. Do not infer management access from client filters.
- Generate agenda candidates from live source records with a bounded query and idempotent per-user/day snapshots. Keep a source link and persist a user-entered EOD outcome. Event and task permissions remain authoritative.
- Use after-commit enqueue for invitation/reminder side effects; never commit inside request handlers or document hooks.

## Slices and acceptance

### 4A — Member ownership and safe support summary

- [x] Add an optional Sales Owner User link and source CRM Organization/Lead links to HD Customer through idempotent app-controlled custom fields.
- [x] Validate links when CRM exists; preserve customer records if CRM is not installed.
- [x] Provide bounded, field-allowlisted, read-only summary for an authenticated Sales User assigned to that Member; deny unmapped, other-owner and unauthenticated access.
- [x] Provide reason-free internal comment submission with strict size/type validation and same owner check; deny status changes, assignment, attachment, export and ticket CRUD.
- [x] Test direct RPC, direct DocType read, list, filters, malformed identifiers, cross-owner access and agent compatibility.

### 4B — Prospect conversion and history

- [x] Convert an eligible CRM Lead into or link an HD Customer and Contact idempotently, retaining CRM Lead and its activity history.
- [x] Serialize repeat conversion of a CRM Lead and reject mismatched organization ownership without partial writes.
- [x] Preserve CRM-native conversion behavior and enforce source and target permissions.

### 4C — Sales agenda, outcomes and meetings

- [x] Aggregate owned-member SLA warnings/critical breaches, due CRM Tasks and upcoming Frappe Events into an idempotent daily agenda.
- [x] Apply per-source permission checks before returning rows; avoid leaking restricted ticket fields or records.
- [x] Record EOD outcomes and actor/time; expose supervisor summaries only to Sales Manager/Agent Manager roles.
- [x] Use native Event participants, calendar and reminder behavior; suppress external delivery in isolated acceptance.
- [x] Test empty, duplicate, overdue, canceled, permission-denied and cross-day cases; unique-key race recovery is guarded with a DB savepoint.

## Constraints

- No live `mcx.site` migration or data writes during implementation. Use the isolated acceptance bench.
- Schema sync must be idempotent on repeated migrate and preserve pre-existing HD Customer data.
- User-facing RPC methods declare allowed HTTP methods and typed parameters, use permission-checked reads, and return only approved fields.
- Keep synthetic acceptance fixtures separate from production seeding and never create real invitations or send mail in automated verification.
