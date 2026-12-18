# Phase 5 — MIS catalogue and operational reports

## Source requirements

Derived from SOW §2.1.6 and §3.2. The report catalogue lists 14 reports. Reports must respect role permissions and data masking, use bounded filters, and support exports only where current access permits them.

## Existing implementation review

- The dirty bench checkout has a draft catalogue and nine operational reports, plus a Reports page. It is separate from the isolated implementation worktree and is intentionally left untouched.
- The draft marks reports 10–14 unavailable; its report access helper admits agents and Administrator, so Sales roles cannot use the mapped-member report despite the catalogue audience.
- The active `mcx.site` does not have `mcx_helpdesk` installed. These reports are not available on that site.
- This phase adds report definitions to the isolated source and closes the agenda/meeting reporting gap first; later slices address the full catalogue and no-code/scheduled delivery.

## Architecture decisions

- Use standard Frappe Script Reports for code-backed reports and existing Frappe Report Builder / scheduler facilities where appropriate.
- Apply explicit role checks and source-DocType permissions. Helpdesk agent reports also mirror the framework's team, assignment and unassigned-ticket visibility rules before aggregate queries, because Helpdesk applies part of ticket access in per-document checks.
- Keep reports bounded by date and row caps; never use client-supplied field names to construct SQL.
- Do not expose raw internal notes, member contact details or agenda outcome notes in aggregate reports.
- Isolated acceptance creates synthetic records only and disables outbound mail.

## Slices and acceptance

### 5A — Daily agenda and meeting reports

- [x] Add an Agent Manager/Sales Manager report for planned agenda work and EOD outcomes.
- [x] Add a permission-filtered report of upcoming and past Frappe Events with follow-up fields.
- [x] Add date filters, bounded output and role-specific access checks.
- [x] Test owner and manager access, empty data, range validation, Event privacy and canceled follow-ups.

### 5B — Catalogue alignment

- [x] Integrate the 14-item SOW catalogue with accurate availability and working links.
- [x] Ensure mapped-member sales data is scoped to the requesting Sales Owner.
- [x] Add acceptance coverage for report access and sensitive fields.
- [x] Add a role-gated Desk catalogue page with links for available reports and explicit unavailable states.
- [x] Bound detail reports with an overflow error instead of silently truncating result rows.
- [x] Include available revocation approval actor, outcome and decision reason from permission-filtered approval records.

### 5C — Builder and delivery

- [x] Link the catalogue page to native Frappe Report Builder and Auto Email Report screens; Frappe remains responsible for their permissions.
- [ ] Verify scheduled delivery and export behavior for restricted fields and confirm no masking bypass.

### 5D — Remaining SOW report coverage

- [ ] Complete Member 360 with permission-safe replies, meeting history and status history for Support and mapped Sales users.
- [ ] Add acceptance coverage for revocation approval history and child-ticket status across departments.
- [ ] Implement Audit, Access and Retention reporting only after view/export audit and retention/legal-hold data sources are defined.
- [ ] Implement AI Effectiveness reporting only after classification and suggestion acceptance events are recorded.
- [ ] Implement Incident, RCA and Channel Health reporting from verified incident and ingestion outcome records.
- [ ] Keep reports 12–14 unavailable in the catalogue until those event sources and report permissions exist.

## Verification record

- Isolated sales acceptance smoke passes the sales workspace and MIS report flows, including owner scope, agent-team ticket scope, API channel attribution, catalogue availability, native query-report execution, agenda, meeting and EOD behavior.
- The acceptance flow executes all nine implemented SOW reports through Frappe's native query-report runner, including empty/filtered aggregation paths.
- Isolated lifecycle acceptance smoke passes API/phone/email intake, ITIL problem/change records, approvals, SLA/escalation and child-ticket workflows.
- Ruff and Python AST parsing pass for the changed MIS report and acceptance files.
- gstack could not run because its configured `~/.Codex/skills/gstack/bin/gstack-skill-load` and `gstack-skill-start` launchers are absent in this environment. The Frappe code-review checklist was applied directly.
- Frappe Semgrep rules pass on the production report/API files (0 findings). The full scan flags 20 intentional `frappe.set_user` calls and one boolean `has_permission` assertion in the isolated acceptance harness; those are test setup and assertions, not production authorization paths.

## Constraints

- Never edit or revert the dirty `/home/ascra/Projects/frappe-bench/apps/mcx_helpdesk` checkout during this phase.
- No live `mcx.site` schema or data changes.
- Do not mark placeholders as available.
